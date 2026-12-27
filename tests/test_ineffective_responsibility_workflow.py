from __future__ import annotations

import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from fastapi.testclient import TestClient

from src.api.server import app
from src.collibra.deployer import validate_package_for_collibra
from src.workflow.bpmn import COLLIBRA_API_V2_TARGET_NS, BpmnModel
from src.workflow.form import FormModel
from src.workflow.simulator import WorkflowSimulator
from tests.test_collibra_readiness_and_deploy import _MockCollibraState, _start_mock_collibra_server


PROMPT = (
    "Create an Ineffective Responsibility Remediation workflow for Collibra. "
    "Scan asset, domain, or community responsibilities via ResponsibilityApi and UserApi to detect disabled/inactive users, "
    "empty user groups, or missing mandatory roles. Route findings to the Data Governance Steward to reassign to a validated "
    "active owner with owner acceptance, remove ineffective responsibilities, escalate via EscalationProcessApp.zip "
    "to a Community Manager, or dismiss. Handle API failures via technical remediation, record an audit comment via CommentApi, "
    "and notify stakeholders."
)


def test_ineffective_responsibility_workflow_end_to_end_build_simulate_and_upload() -> None:
    state = _MockCollibraState(fail_first_deploy=False)
    server, base_url = _start_mock_collibra_server(state)
    try:
        client = TestClient(app)

        # 1. Run full Autonomous Agent pipeline from prompt + auto-upload to mock Collibra
        res = client.post(
            "/api/agent/autonomous-run",
            json={
                "mode": "prompt",
                "prompt": PROMPT,
                "userTestCases": (
                    "Scenario: All responsibilities effective\n"
                    "Expected: Scan finds no ineffective responsibilities and finishes at All responsibilities effective.\n\n"
                    "Scenario: Reassign disabled user to active owner\n"
                    "Expected: Steward selects reassign, proposed owner accepts, ResponsibilityApi adds new owner and removes ineffective record, audit comment recorded.\n\n"
                    "Scenario: Escalate to Community Manager\n"
                    "Expected: Steward escalates via escalationProcess callActivity and Community Manager overrides."
                ),
                "packageName": "pytest_ineffective_responsibility",
                "maxIterations": 2,
                "autoUpload": True,
                "autoEnable": True,
                "configurationVariables": {
                    "mandatoryRoleId": "00000000-0000-0000-0000-000000005040",
                    "stewardUserExpression": "{role(Data Steward)}",
                },
                "collibra": {"baseUrl": base_url, "username": "admin", "password": "secret", "authType": "basic"},
            },
        )
        assert res.status_code == 200
        payload = res.json()

        assert payload["ok"] is True
        assert payload["status"] == "passed"
        assert payload["quality"]["summary"]["blockingIssues"] == 0
        assert payload["cases"]["summary"]["failedCases"] == 0
        assert payload["collibraReadiness"]["ready"] is True
        assert payload["collibraReadiness"]["api_v2_compliant"] is True
        assert payload["collibraReadiness"]["process_id"] == "ineffectiveResponsibilityRemediation"
        assert payload["collibraReadiness"]["target_namespace"] == COLLIBRA_API_V2_TARGET_NS
        assert payload["collibraReadiness"]["form_count"] == 5
        assert payload["collibraReadiness"]["script_count"] == 6
        assert len(payload["collibraReadiness"]["config_variables"]) >= 5

        # 2. Verify ZIP contents match Collibra flat package spec & re-imports cleanly
        zip_path = Path(payload["zipPath"])
        assert zip_path.exists()
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
            assert all("/" not in n and "\\" not in n for n in names)
            assert sum(n.endswith(".bpmn") for n in names) == 1
            assert sum(n.endswith(".app") for n in names) == 1
            assert sum(n.endswith(".form") for n in names) == 5
            bpmn_xml = archive.read(next(n for n in names if n.endswith(".bpmn"))).decode("utf-8")
            root = ET.fromstring(bpmn_xml.encode("utf-8"))
            assert root.attrib["targetNamespace"] == COLLIBRA_API_V2_TARGET_NS
            # Verify all forms are valid Collibra Flowable Design 3110 JSON
            for form_member in [n for n in names if n.endswith(".form")]:
                form_data = json.loads(archive.read(form_member).decode("utf-8"))
                assert form_data["metadata"]["flowableDesignVersion"] == 3110
                assert form_data["metadata"]["modelType"] == "form"
                assert form_data["rows"]
                assert form_data["outcomes"]

        with zip_path.open("rb") as fh:
            imp_res = client.post("/api/workflow/import", files={"file": (zip_path.name, fh, "application/zip")})
        assert imp_res.status_code == 200
        imp = imp_res.json()
        assert imp["appModel"]["importDiagnostics"]["missingForms"] == []
        assert imp["appModel"]["importDiagnostics"]["embeddedScripts"] == 6

        # 3. Verify multi-path simulation across ALL 5 business routes
        model = BpmnModel.from_xml(bpmn_xml)
        forms = [FormModel.from_json(json.dumps(f.get("raw") or f)) for f in payload["forms"].values()]
        sim = WorkflowSimulator()
        base_vars = {
            "assetId": "11111111-1111-1111-1111-111111111111",
            "targetResourceTypeName": "Asset",
            "stewardJustification": "Assigned user left organization.",
            "managerNotes": "Approved reassignment by community manager.",
            "technicalNotes": "Resolved transient API error.",
            "retryConfirmed": True,
        }

        # Path A: All responsibilities effective -> end_all_effective
        r_eff = sim.simulate(model, forms, {**base_vars, "ineffectiveFound": False})
        assert not r_eff.errors and r_eff.steps[-1].node_id == "end_all_effective"

        # Path B: Ineffective found -> Steward reassign -> Valid owner -> Owner accepts -> API ok -> end_remediated
        r_reassign = sim.simulate(
            model,
            forms,
            {
                **base_vars,
                "ineffectiveFound": True,
                "remediationAction": "reassign",
                "proposedOwnerValid": True,
                "ownerAcceptanceDecision": "accept",
                "apiRemediationSucceeded": True,
            },
        )
        assert not r_reassign.errors and r_reassign.steps[-1].node_id == "end_remediated"
        assert "reassign_responsibility" in [s.node_id for s in r_reassign.steps]
        assert "record_audit_and_notify" in [s.node_id for s in r_reassign.steps]

        # Path C: Ineffective found -> Steward remove_only -> API ok -> end_remediated
        r_remove = sim.simulate(
            model,
            forms,
            {
                **base_vars,
                "ineffectiveFound": True,
                "remediationAction": "remove_only",
                "apiRemediationSucceeded": True,
            },
        )
        assert not r_remove.errors and r_remove.steps[-1].node_id == "end_remediated"
        assert "remove_ineffective_responsibilities" in [s.node_id for s in r_remove.steps]

        # Path D: Ineffective found -> Escalate -> call_escalation_workflow -> Manager force assigns -> end_remediated
        r_esc = sim.simulate(
            model,
            forms,
            {
                **base_vars,
                "ineffectiveFound": True,
                "remediationAction": "escalate",
                "managerDecision": "assign_owner",
                "apiRemediationSucceeded": True,
            },
        )
        assert not r_esc.errors and r_esc.steps[-1].node_id == "end_remediated"
        assert "call_escalation_workflow" in [s.node_id for s in r_esc.steps]
        assert "community_manager_override" in [s.node_id for s in r_esc.steps]

        # Path E: Ineffective found -> Steward dismiss -> end_dismissed
        r_dismiss = sim.simulate(
            model,
            forms,
            {
                **base_vars,
                "ineffectiveFound": True,
                "remediationAction": "dismiss",
            },
        )
        assert not r_dismiss.errors and r_dismiss.steps[-1].node_id == "end_dismissed"

        # 4. Verify auto-upload deployed child escalationProcess FIRST, then parent ineffectiveResponsibilityRemediation, and enabled + patched config vars
        assert payload["collibraDeployment"]["ok"] is True
        assert payload["collibraDeployment"]["status"] == "deployed"
        deployed_ids = [c["processId"] for c in state.deploy_calls]
        assert "escalationProcess" in deployed_ids
        assert deployed_ids[-1] == "ineffectiveResponsibilityRemediation"
        assert deployed_ids.index("escalationProcess") < deployed_ids.index("ineffectiveResponsibilityRemediation")
        assert any(call["payload"].get("enabled") is True for call in state.patch_calls)
    finally:
        server.shutdown()
