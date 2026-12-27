from __future__ import annotations

import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from fastapi.testclient import TestClient

from src.api.server import app
from src.collibra.deployer import CollibraDeployer, validate_package_for_collibra
from src.workflow.bpmn import COLLIBRA_API_V2_TARGET_NS, BpmnModel, BpmnNode, SequenceFlow
from src.workflow.form import FormField, FormModel, FormOutcome
from src.workflow.scenario_generator import generate_complex_data_product_access_package
from src.workflow.simulator import WorkflowSimulator


class _MockCollibraState:
    def __init__(self, fail_first_deploy: bool = False) -> None:
        self.fail_first_deploy = fail_first_deploy
        self.deploy_calls: list[dict[str, Any]] = []
        self.patch_calls: list[dict[str, Any]] = []
        self.start_calls: list[dict[str, Any]] = []
        self.definitions: dict[str, dict[str, Any]] = {}
        self._attempt_counter = 0


def _start_mock_collibra_server(state: _MockCollibraState) -> tuple[ThreadingHTTPServer, str]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: Any) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            auth = self.headers.get("Authorization", "")
            if not auth:
                self._send_json(401, {"errorMessage": "Unauthorized"})
                return
            if self.path.startswith("/rest/2.0/application/info"):
                self._send_json(200, {"buildNumber": "2026.05.754", "version": {"major": 2026, "minor": 5}})
                return
            if self.path.startswith("/rest/2.0/workflowDefinitions"):
                results = list(state.definitions.values())
                self._send_json(200, {"total": len(results), "results": results})
                return
            self._send_json(404, {"errorMessage": f"Unknown path {self.path}"})

        def do_POST(self) -> None:
            auth = self.headers.get("Authorization", "")
            if not auth:
                self._send_json(401, {"errorMessage": "Unauthorized"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)

            if self.path == "/rest/2.0/workflowDefinitions":
                state._attempt_counter += 1
                if state.fail_first_deploy and state._attempt_counter == 1:
                    self._send_json(
                        400,
                        {"userMessage": "Simulated Collibra validation failure on attempt 1: please autocorrect and retry."},
                    )
                    return

                # Parse multipart payload to extract fileName and raw uploaded ZIP/BPMN bytes
                ct = self.headers.get("Content-Type", "")
                boundary = ""
                for part in ct.split(";"):
                    part = part.strip()
                    if part.startswith("boundary="):
                        boundary = part.split("=", 1)[1].strip('"')
                file_name = ""
                file_bytes = b""
                if boundary:
                    sep = ("--" + boundary).encode("utf-8")
                    for chunk in body.split(sep):
                        if b"Content-Disposition" not in chunk:
                            continue
                        header_bytes, _, content_bytes = chunk.partition(b"\r\n\r\n")
                        content_bytes = content_bytes.rstrip(b"\r\n")
                        header_str = header_bytes.decode("utf-8", errors="ignore")
                        if 'name="fileName"' in header_str:
                            file_name = content_bytes.decode("utf-8", errors="ignore").strip()
                        elif 'name="file"' in header_str:
                            file_bytes = content_bytes

                # Simulate real Collibra BPMN validation on the server side
                process_id = _validate_uploaded_archive_on_mock_server(file_name, file_bytes)
                if process_id.startswith("ERROR:"):
                    self._send_json(400, {"userMessage": process_id})
                    return

                wf_id = f"00000000-0000-4000-8000-{len(state.definitions) + 1:012d}"
                record = {
                    "id": wf_id,
                    "name": process_id,
                    "processId": process_id,
                    "version": "1",
                    "enabled": False,
                    "resourceType": "WorkflowDefinition",
                }
                state.definitions[wf_id] = record
                state.deploy_calls.append(
                    {
                        "fileName": file_name,
                        "processId": process_id,
                        "bytes": len(file_bytes),
                        "auth": auth.split(" ", 1)[0],
                    }
                )
                self._send_json(201, record)
                return

            if self.path == "/rest/2.0/workflowInstances":
                payload = json.loads(body.decode("utf-8"))
                state.start_calls.append(payload)
                self._send_json(
                    201,
                    [
                        {
                            "id": "11111111-1111-4000-8000-000000000001",
                            "workflowDefinitionId": payload.get("workflowDefinitionId"),
                            "ended": False,
                        }
                    ],
                )
                return
            self._send_json(404, {"errorMessage": f"Unknown POST {self.path}"})

        def do_PATCH(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            wf_id = self.path.rsplit("/", 1)[-1]
            if wf_id not in state.definitions:
                self._send_json(404, {"errorMessage": "WorkflowDefinition not found"})
                return
            state.patch_calls.append({"id": wf_id, "payload": payload})
            if "enabled" in payload:
                state.definitions[wf_id]["enabled"] = bool(payload["enabled"])
            if "configurationVariables" in payload:
                state.definitions[wf_id]["configurationVariables"] = payload["configurationVariables"]
            self._send_json(200, state.definitions[wf_id])

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    host, port = server.server_address
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://{host}:{port}"


def _validate_uploaded_archive_on_mock_server(file_name: str, data: bytes) -> str:
    if not file_name or not data:
        return "ERROR:Missing file or fileName in multipart payload."
    if file_name.lower().endswith((".zip", ".bar")):
        import io

        with zipfile.ZipFile(io.BytesIO(data)) as z:
            bpmns = [n for n in z.namelist() if n.lower().endswith((".bpmn", ".bpmn20.xml"))]
            if len(bpmns) != 1:
                return f"ERROR:Expected exactly 1 BPMN file, found {len(bpmns)}."
            xml_text = z.read(bpmns[0]).decode("utf-8")
    else:
        xml_text = data.decode("utf-8")
    root = ET.fromstring(xml_text.encode("utf-8"))
    if root.attrib.get("targetNamespace") != COLLIBRA_API_V2_TARGET_NS:
        return f"ERROR:Invalid targetNamespace {root.attrib.get('targetNamespace')}; expected {COLLIBRA_API_V2_TARGET_NS}."
    procs = [n for n in root.iter() if n.tag.endswith("process")]
    if len(procs) != 1:
        return f"ERROR:Expected 1 process definition, found {len(procs)}."
    return procs[0].attrib.get("id", "unknown")


def test_all_12_real_ootb_workflows_validate_structure_and_forms() -> None:
    ootb_dir = Path("docs/rag_training/02_ootb_workflows")
    zips = sorted(ootb_dir.glob("*.zip"))
    assert len(zips) == 12

    for zp in zips:
        report = validate_package_for_collibra(zp, zp.name, require_groovy_compile=False)
        assert report.process_count == 1, f"{zp.name} process count"
        assert report.api_v2_compliant is True, f"{zp.name} targetNamespace={report.target_namespace}"
        # OOTB packages have no missing forms or XML errors
        form_errors = [e for e in report.blocking_issues if "form" in e.lower() or "targetNamespace" in e]
        assert not form_errors, f"{zp.name} unexpected form/ns errors: {form_errors}"


def test_collibra_form_round_trip_and_ootb_form_parsing() -> None:
    form = FormModel(
        key="accessRequestForm",
        name="Access Request Form",
        fields=[
            FormField("assetId", "Asset UUID", "string", required=True),
            FormField(
                "riskRating",
                "Risk rating",
                "dropdown",
                required=True,
                values=[{"id": "standard", "name": "Standard"}, {"id": "high", "name": "High"}],
            ),
            FormField("acceptPolicy", "Accept policy", "boolean", required=True),
        ],
        outcomes=[FormOutcome("Submit Request", "submit", primary=True)],
    )
    serialized = form.to_json()
    parsed_json = json.loads(serialized)

    assert parsed_json["metadata"]["key"] == "accessRequestForm"
    assert parsed_json["metadata"]["flowableDesignVersion"] == 3110
    assert parsed_json["metadata"]["palette"] == "flowable-core-form-palette"
    assert len(parsed_json["rows"]) == 3  # 1 row per field
    assert parsed_json["rows"][0]["cols"][0]["value"] == "{{assetId}}"
    assert parsed_json["rows"][0]["cols"][0]["designInfo"]["stencilId"] == "cloud-text"
    assert parsed_json["rows"][1]["cols"][0]["designInfo"]["stencilId"] == "cloud-single-select"
    assert parsed_json["rows"][1]["cols"][0]["extraSettings"]["dataSource"] == "Static"
    assert parsed_json["rows"][2]["cols"][0]["designInfo"]["stencilId"] == "cloud-checkbox"

    round_tripped = FormModel.from_json(serialized)
    assert round_tripped.key == "accessRequestForm"
    assert [f.id for f in round_tripped.fields] == ["assetId", "riskRating", "acceptPolicy"]
    assert round_tripped.validate() == []

    # Verify parsing a real Collibra OOTB form ZIP
    with zipfile.ZipFile("docs/rag_training/02_ootb_workflows/ProposeNewAssetApp.zip") as z:
        ootb_form = FormModel.from_json(z.read("form-proposeNewAssetForm.form").decode("utf-8"))
    assert ootb_form.key == "proposeNewAssetForm"
    assert any(f.id == "signifier" for f in ootb_form.fields)


def test_simulator_evaluates_compound_juel_and_default_gateways() -> None:
    model = BpmnModel(
        process_id="simGatewayWorkflow",
        name="Sim Gateway Workflow",
        nodes=[
            BpmnNode("start", "startEvent", "Start"),
            BpmnNode("gw_risk", "exclusiveGateway", "Risk?"),
            BpmnNode("high_task", "scriptTask", "High risk", script="// #importFile NONE\nexecution.setVariable('h', true)"),
            BpmnNode("std_task", "scriptTask", "Standard risk", script="// #importFile NONE\nexecution.setVariable('s', true)"),
            BpmnNode("end_high", "endEvent", "High end"),
            BpmnNode("end_std", "endEvent", "Std end"),
        ],
        flows=[
            SequenceFlow("f1", "start", "gw_risk"),
            SequenceFlow("f_default", "gw_risk", "std_task", "Standard", is_default=True),
            SequenceFlow("f_high", "gw_risk", "high_task", "High", "${riskRating == 'high' || riskRating == 'restricted'}"),
            SequenceFlow("f_h_end", "high_task", "end_high"),
            SequenceFlow("f_s_end", "std_task", "end_std"),
        ],
    )
    sim = WorkflowSimulator()

    res_high = sim.simulate(model, variables={"riskRating": "restricted"})
    assert not res_high.errors
    assert res_high.steps[-1].node_id == "end_high"

    res_std = sim.simulate(model, variables={"riskRating": "standard"})
    assert not res_std.errors
    assert res_std.steps[-1].node_id == "end_std"


def test_complex_scenario_passes_strict_collibra_upload_readiness(tmp_path: Path) -> None:
    generated = generate_complex_data_product_access_package(tmp_path)
    report = validate_package_for_collibra(generated.zip_path, generated.zip_path.name)

    assert report.ready is True, f"Blocking issues: {report.blocking_issues}"
    assert report.api_v2_compliant is True
    assert report.target_namespace == COLLIBRA_API_V2_TARGET_NS
    assert report.process_count == 1
    assert report.form_count == 6
    assert report.script_count == 7
    assert len(report.config_variables) >= 4


def test_autocorrect_repairs_broken_workflow_into_collibra_uploadable_package() -> None:
    client = TestClient(app)
    broken_bpmn = """<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
  xmlns:flowable="http://flowable.org/bpmn"
  targetNamespace="https://wrong.local/legacy">
  <bpmn:process id="brokenGovernanceProcess" name="Broken Process" isExecutable="false">
    <bpmn:startEvent id="start" name="Start" />
    <bpmn:userTask id="review" name="Steward Review" flowable:formKey="missingReviewForm" flowable:candidateGroups="Data Stewards" />
    <bpmn:serviceTask id="unconfiguredSvc" name="Update Asset Status" />
    <bpmn:scriptTask id="brokenScript" name="Assign Responsibility" scriptFormat="groovy">
      <bpmn:script><![CDATA[
import java.util.UUID
import com.collibra.dgc.core.api.dto.AddResponsibilityRequest
UUID aId = UUID.fromString(execution.getVariable('assetId') as String)
responsibilityApi.createResponsibility(AddResponsibilityRequest.builder()
  .resourceId(aId)
  .roleId(UUID.fromString(execution.getVariable('stewardRoleId') as String))
  .ownerId(UUID.fromString(execution.getVariable('requesterId') as String))
  .build())
execution.setVariable('done', true)
]]></bpmn:script>
    </bpmn:scriptTask>
    <bpmn:sequenceFlow id="f1" sourceRef="start" targetRef="review" />
    <bpmn:sequenceFlow id="f2" sourceRef="review" targetRef="unconfiguredSvc" />
    <bpmn:sequenceFlow id="f3" sourceRef="unconfiguredSvc" targetRef="brokenScript" />
  </bpmn:process>
</bpmn:definitions>"""

    res = client.post(
        "/api/workflow/autocorrect",
        json={
            "bpmnXml": broken_bpmn,
            "appModel": {"metadata": {"name": "Broken Process"}, "scripts": {}, "elementProperties": {}},
            "forms": {},
            "prompt": "Repair this workflow so it can be uploaded directly to Collibra.",
            "packageName": "pytest_repaired_collibra.zip",
            "maxIterations": 3,
        },
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["ok"] is True
    assert payload["collibraReadiness"]["ready"] is True
    assert payload["collibraReadiness"]["target_namespace"] == COLLIBRA_API_V2_TARGET_NS
    assert "missingReviewForm" in payload["forms"]
    assert "ResourceType.Asset" in payload["appModel"]["scripts"]["brokenScript"]["groovy"]
    assert "responsibilityApi.addResponsibility" in payload["appModel"]["scripts"]["brokenScript"]["groovy"]
    assert 'targetNamespace="http://www.collibra.com/apiv2"' in payload["bpmnXml"]


def test_end_to_end_deploy_with_child_workflow_and_retry_against_mock_collibra() -> None:
    state = _MockCollibraState(fail_first_deploy=False)
    server, base_url = _start_mock_collibra_server(state)
    try:
        client = TestClient(app)

        # 1. Test connection
        conn_res = client.post(
            "/api/collibra/test-connection",
            json={"baseUrl": base_url, "username": "admin", "password": "secret", "authType": "basic"},
        )
        assert conn_res.status_code == 200
        assert conn_res.json()["ok"] is True
        assert conn_res.json()["workflowDefinitionsAccessible"] is True

        # 2. Autonomous prompt -> design -> compile -> autocorrect -> test -> auto-upload (parent + child!)
        auto_res = client.post(
            "/api/agent/autonomous-run",
            json={
                "mode": "prompt",
                "prompt": (
                    "Create a complex Collibra governed data access workflow with requester intake, steward triage, "
                    "business approval, risk review, rework reroutes, policy exception creation, "
                    "call activity to downstream provisioning workflow, API failure remediation, and completion notification."
                ),
                "userTestCases": "Scenario: End-to-end access approval\nExpected: Workflow passes all checks and uploads to Collibra.",
                "packageName": "pytest_e2e_collibra_upload",
                "maxIterations": 2,
                "autoUpload": True,
                "autoEnable": True,
                "configurationVariables": {"approvedStatusId": "00000000-0000-0000-0000-000000005009"},
                "collibra": {"baseUrl": base_url, "username": "admin", "password": "secret", "authType": "basic"},
            },
        )
        assert auto_res.status_code == 200
        payload = auto_res.json()
        assert payload["ok"] is True
        assert payload["collibraReadiness"]["ready"] is True
        assert payload["collibraDeployment"]["ok"] is True
        assert payload["collibraDeployment"]["status"] == "deployed"

        # Child workflow MUST be deployed before parent workflow!
        assert len(state.deploy_calls) >= 2
        parent_process_id = payload["collibraReadiness"]["process_id"]
        assert state.deploy_calls[-1]["processId"] == parent_process_id
        assert state.deploy_calls[0]["processId"] != parent_process_id

        # Post-upload PATCH enabled + configurationVariables
        assert any(
            call["payload"].get("enabled") is True
            and (call["payload"].get("configurationVariables") or {}).get("approvedStatusId") == "00000000-0000-0000-0000-000000005009"
            for call in state.patch_calls
        )

        # Start workflow instance on mock Collibra
        wf_def_id = payload["collibraDeployment"]["primary"]["workflow_definition_id"]
        start_res = client.post(
            f"/api/collibra/workflows/{wf_def_id}/start",
            json={
                "businessItemIds": ["11111111-1111-1111-1111-111111111111"],
                "businessItemType": "ASSET",
                "collibra": {"baseUrl": base_url, "username": "admin", "password": "secret"},
            },
        )
        assert start_res.status_code == 200
        assert len(state.start_calls) == 1
    finally:
        server.shutdown()


def test_collibra_deploy_autocorrect_retry_recovers_after_first_upload_error() -> None:
    state = _MockCollibraState(fail_first_deploy=True)
    server, base_url = _start_mock_collibra_server(state)
    try:
        client = TestClient(app)
        bpmn = """<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
  targetNamespace="http://legacy.invalid/v1">
  <bpmn:process id="retryDeployWorkflow" name="Retry Deploy Workflow" isExecutable="true">
    <bpmn:startEvent id="start" />
    <bpmn:scriptTask id="step1" name="Set flag" scriptFormat="groovy"><bpmn:script>execution.setVariable('ok', true)</bpmn:script></bpmn:scriptTask>
    <bpmn:endEvent id="end" />
    <bpmn:sequenceFlow id="f1" sourceRef="start" targetRef="step1" />
    <bpmn:sequenceFlow id="f2" sourceRef="step1" targetRef="end" />
  </bpmn:process>
</bpmn:definitions>"""

        # Dry run first
        dry_res = client.post(
            "/api/collibra/deploy",
            json={"bpmnXml": bpmn, "appModel": {}, "forms": {}, "dryRun": True, "autoAutocorrect": True},
        )
        assert dry_res.status_code == 200
        assert dry_res.json()["ok"] is True
        assert dry_res.json()["status"] == "dry_run_ready"
        assert len(state.deploy_calls) == 0

        # Real deploy: attempt 1 fails with HTTP 400 from mock Collibra -> autocorrect retries -> attempt 2 succeeds!
        dep_res = client.post(
            "/api/collibra/deploy",
            json={
                "bpmnXml": bpmn,
                "appModel": {},
                "forms": {},
                "autoAutocorrect": True,
                "enable": True,
                "maxRetries": 2,
                "collibra": {"baseUrl": base_url, "apiToken": "test-bearer-token", "authType": "bearer"},
            },
        )
        assert dep_res.status_code == 200
        data = dep_res.json()
        assert data["ok"] is True
        assert data["status"] == "deployed"
        assert len(data["attempts"]) == 2
        assert data["attempts"][0]["ok"] is False
        assert data["attempts"][1]["ok"] is True
        assert state.deploy_calls[0]["auth"] == "Bearer"
    finally:
        server.shutdown()
