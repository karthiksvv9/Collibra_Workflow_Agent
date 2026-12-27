from __future__ import annotations

import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from fastapi.testclient import TestClient

from src.agents.groovy_compiler import GroovyCompiler
from src.api.server import app
from src.collibra.deployer import validate_package_for_collibra
from src.core.config import settings
from src.workflow.bpmn import COLLIBRA_API_V2_TARGET_NS, BpmnModel
from src.workflow.examples_generator import get_all_governance_examples
from src.workflow.form import FormModel
from src.workflow.simulator import WorkflowSimulator
from tests.test_collibra_readiness_and_deploy import _MockCollibraState, _start_mock_collibra_server


REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "examples"


def test_examples_directory_contains_all_20_scenarios_and_metadata() -> None:
    specs = get_all_governance_examples()
    assert len(specs) == 20

    master_readme = EXAMPLES_DIR / "README.md"
    assert master_readme.exists(), "examples/README.md must exist"
    master_text = master_readme.read_text(encoding="utf-8")

    for spec in specs:
        folder_name = f"{spec.number:02d}_{spec.slug}"
        folder = EXAMPLES_DIR / folder_name
        pid = spec.package.process.process_id
        assert folder.is_dir(), f"Missing scenario folder: {folder}"
        assert folder_name in master_text, f"examples/README.md missing link to {folder_name}"
        assert (folder / f"{pid}.zip").is_file()
        assert (folder / f"{pid}.bpmn").is_file()
        assert (folder / f"{pid}.app").is_file()
        assert (folder / "README.md").is_file()
        report_path = folder / "readiness-report.json"
        assert report_path.is_file()
        saved_report = json.loads(report_path.read_text(encoding="utf-8"))
        assert saved_report["ready"] is True, f"{folder_name} saved readiness report not ready"
        assert saved_report["api_v2_compliant"] is True
        assert saved_report["blocking_issues"] == []
        assert saved_report["warnings"] == []

        groovy_files = list((folder / "scripts").glob("*.groovy"))
        assert len(groovy_files) >= 1, f"{folder_name} must include Groovy scripts"
        form_files = list((folder / "forms").glob("*.form"))
        assert len(form_files) == len(spec.package.forms)


def test_all_20_examples_pass_collibra_readiness_groovy_compile_and_import() -> None:
    specs = get_all_governance_examples()
    compiler = GroovyCompiler(settings.groovy)
    client = TestClient(app)

    for spec in specs:
        folder_name = f"{spec.number:02d}_{spec.slug}"
        pid = spec.package.process.process_id
        zip_path = EXAMPLES_DIR / folder_name / f"{pid}.zip"
        assert zip_path.exists(), f"Missing ZIP: {zip_path}"

        # 1. Live Collibra upload-readiness + real OpenJDK 17 / Groovy 4.0.32 API v2 compilation
        report = validate_package_for_collibra(
            zip_path,
            zip_path.name,
            compiler=compiler,
            require_groovy_compile=True,
        )
        assert report.ready is True, f"{folder_name} failed readiness: {report.blocking_issues}"
        assert report.api_v2_compliant is True
        assert report.target_namespace == COLLIBRA_API_V2_TARGET_NS
        assert report.process_id == pid
        assert report.blocking_issues == [], f"{folder_name} blocking: {report.blocking_issues}"
        assert report.warnings == [], f"{folder_name} warnings: {report.warnings}"

        # 2. Verify flat Collibra archive structure & authentic Flowable Design 3110 .form files
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
            assert all("/" not in n and "\\" not in n for n in names), f"{folder_name} ZIP is not flat: {names}"
            assert sum(n.endswith(".bpmn") for n in names) == 1
            assert sum(n.endswith(".app") for n in names) == 1
            assert sum(n.endswith(".form") for n in names) == len(spec.package.forms)

            bpmn_member = next(n for n in names if n.endswith(".bpmn"))
            root = ET.fromstring(archive.read(bpmn_member))
            assert root.attrib.get("targetNamespace") == COLLIBRA_API_V2_TARGET_NS

            for form_member in [n for n in names if n.endswith(".form")]:
                form_payload = json.loads(archive.read(form_member).decode("utf-8"))
                assert form_payload["metadata"]["flowableDesignVersion"] == 3110
                assert form_payload["metadata"]["modelType"] == "form"
                assert form_payload["rows"]
                assert form_payload["outcomes"]

        # 3. Verify round-trip import through the Collibra Workflow Agent API
        with zip_path.open("rb") as fh:
            imp_res = client.post("/api/workflow/import", files={"file": (zip_path.name, fh, "application/zip")})
        assert imp_res.status_code == 200, f"{folder_name} import failed: {imp_res.text}"
        imp = imp_res.json()
        assert imp["appModel"]["importDiagnostics"]["missingForms"] == []
        assert imp["appModel"]["importDiagnostics"]["embeddedScripts"] == report.script_count


def test_all_20_examples_pass_multi_path_simulation() -> None:
    specs = get_all_governance_examples()
    simulator = WorkflowSimulator()

    for spec in specs:
        folder_name = f"{spec.number:02d}_{spec.slug}"
        pid = spec.package.process.process_id
        zip_path = EXAMPLES_DIR / folder_name / f"{pid}.zip"
        assert len(spec.simulation_cases) >= 2, f"{folder_name} should verify at least 2 paths"

        with zipfile.ZipFile(zip_path) as archive:
            bpmn_xml = archive.read(f"{pid}.bpmn").decode("utf-8")
            model = BpmnModel.from_xml(bpmn_xml)
            forms = [
                FormModel.from_json(archive.read(name).decode("utf-8"))
                for name in archive.namelist()
                if name.endswith(".form")
            ]

        for case in spec.simulation_cases:
            res = simulator.simulate(model, forms, case["variables"])
            assert not res.errors, f"{folder_name} / {case['name']} errors: {res.errors}"
            assert res.steps, f"{folder_name} / {case['name']} produced no steps"
            actual_end = res.steps[-1].node_id
            assert actual_end == case["expected_end"], (
                f"{folder_name} / {case['name']}: expected end '{case['expected_end']}', "
                f"got '{actual_end}' (path={[s.node_id for s in res.steps]})"
            )


def test_governance_examples_auto_upload_to_mock_collibra() -> None:
    specs = get_all_governance_examples()
    # Deploy all 5 user-requested core scenarios plus representative complex enterprise scenarios
    selected_numbers = {1, 2, 3, 4, 5, 15, 20}
    selected = [s for s in specs if s.number in selected_numbers]

    state = _MockCollibraState(fail_first_deploy=False)
    server, base_url = _start_mock_collibra_server(state)
    try:
        client = TestClient(app)
        for spec in selected:
            folder_name = f"{spec.number:02d}_{spec.slug}"
            pid = spec.package.process.process_id
            zip_path = EXAMPLES_DIR / folder_name / f"{pid}.zip"

            res = client.post(
                "/api/collibra/deploy",
                json={
                    "zipPath": str(zip_path),
                    "autoEnable": True,
                    "collibra": {
                        "baseUrl": base_url,
                        "username": "admin",
                        "password": "secret",
                        "authType": "basic",
                    },
                },
            )
            assert res.status_code == 200, f"{folder_name} deploy failed: {res.text}"
            payload = res.json()
            assert payload["ok"] is True, f"{folder_name} deploy error: {payload}"
            assert payload["primary"]["deployed"] is True
            assert payload["primary"]["enabled"] is True
            assert payload["primary"]["process_id"] == pid

        assert len(state.deploy_calls) == len(selected)
        assert len(state.patch_calls) == len(selected)
    finally:
        server.shutdown()
        server.server_close()
