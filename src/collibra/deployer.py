from __future__ import annotations

import io
import json
import os
import re
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable
from xml.etree import ElementTree as ET

import requests
from requests import RequestException

from src.agents.groovy_compiler import GroovyCompiler
from src.agents.standards import CollibraGroovyStandards
from src.core.config import CollibraInstanceConfig, Settings, settings
from src.workflow.bpmn import COLLIBRA_API_V2_TARGET_NS, BpmnModel
from src.workflow.form import FormModel


@dataclass(slots=True)
class UploadReadinessReport:
    ready: bool
    file_name: str
    process_id: str = ""
    process_name: str = ""
    target_namespace: str = ""
    api_v2_compliant: bool = False
    process_count: int = 0
    form_count: int = 0
    script_count: int = 0
    called_elements: list[str] = field(default_factory=list)
    config_variables: list[dict[str, str]] = field(default_factory=list)
    blocking_issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    script_results: dict[str, dict[str, Any]] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DeploymentRecord:
    file_name: str
    process_id: str
    deployed: bool
    dry_run: bool = False
    workflow_definition_id: str = ""
    version: str = ""
    enabled: bool | None = None
    collibra_url: str = ""
    http_status: int | None = None
    response: dict[str, Any] = field(default_factory=dict)
    patch_response: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    readiness: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DeploymentResult:
    ok: bool
    status: str
    message: str
    dry_run: bool = False
    primary: DeploymentRecord | None = None
    children: list[DeploymentRecord] = field(default_factory=list)
    attempts: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "status": self.status,
            "message": self.message,
            "dryRun": self.dry_run,
            "primary": self.primary.as_dict() if self.primary else None,
            "children": [c.as_dict() for c in self.children],
            "attempts": self.attempts,
        }


class CollibraDeployError(RuntimeError):
    """Raised when Collibra REST API v2 rejects or fails a deployment request."""

    def __init__(self, message: str, status_code: int | None = None, payload: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


def validate_package_for_collibra(
    package_source: str | Path | bytes,
    file_name: str = "workflow.zip",
    *,
    compiler: GroovyCompiler | None = None,
    require_groovy_compile: bool = True,
) -> UploadReadinessReport:
    """Run the full Collibra upload-readiness gate on a .zip, .bar, .bpmn, or .bpmn20.xml package."""
    if isinstance(package_source, (str, Path)):
        path = Path(package_source)
        file_name = file_name or path.name
        if not path.exists():
            return UploadReadinessReport(
                ready=False,
                file_name=file_name,
                blocking_issues=[f"Workflow package file not found: {path}"],
            )
        raw_bytes = path.read_bytes()
    else:
        raw_bytes = bytes(package_source)

    report = UploadReadinessReport(ready=False, file_name=file_name)
    lower_name = file_name.lower()
    active_compiler = compiler or GroovyCompiler(settings.groovy)
    standards = CollibraGroovyStandards()

    bpmn_entries: list[tuple[str, str]] = []
    form_entries: dict[str, tuple[str, str]] = {}
    app_entries: list[tuple[str, str]] = []

    if lower_name.endswith((".zip", ".bar")):
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as archive:
                for info in archive.infolist():
                    member = info.filename.replace("\\", "/")
                    if not member or member.endswith("/"):
                        continue
                    if member.startswith("/") or ".." in Path(member).parts:
                        report.blocking_issues.append(f"Unsafe ZIP member path: {info.filename}")
                        continue
                    text = archive.read(info.filename).decode("utf-8", errors="replace")
                    ml = member.lower()
                    if ml.endswith((".bpmn", ".bpmn20.xml")):
                        bpmn_entries.append((member, text))
                    elif ml.endswith(".form"):
                        key = _extract_form_key(text, member)
                        form_entries[key] = (member, text)
                    elif ml.endswith(".app"):
                        app_entries.append((member, text))
                    elif ml.endswith((".json", ".groovy", ".md")):
                        report.warnings.append(
                            f"Non-Collibra sidecar file '{member}' is bundled in archive; Collibra expects only .bpmn, .form, and .app files."
                        )
        except zipfile.BadZipFile as exc:
            report.blocking_issues.append(f"Invalid ZIP/BAR archive: {exc}")
            return report
    elif lower_name.endswith((".bpmn", ".bpmn20.xml", ".xml")):
        bpmn_entries.append((file_name, raw_bytes.decode("utf-8", errors="replace")))
    else:
        report.blocking_issues.append(
            f"Unsupported Collibra workflow upload extension for '{file_name}'. Use .zip, .bar, .bpmn, or .bpmn20.xml."
        )
        return report

    if not bpmn_entries:
        report.blocking_issues.append("No BPMN process file (.bpmn or .bpmn20.xml) found in upload package.")
        return report

    # Collibra REST API v2 strictly rejects archives with more than one process definition
    total_processes = 0
    primary_model: BpmnModel | None = None
    primary_root: ET.Element | None = None
    for member, xml_text in bpmn_entries:
        try:
            root = ET.fromstring(xml_text.lstrip("\ufeff").strip().encode("utf-8"))
        except ET.ParseError as exc:
            report.blocking_issues.append(f"BPMN XML parse error in '{member}': {exc}")
            continue
        procs = [n for n in root.iter() if _xml_local(n.tag) == "process"]
        total_processes += len(procs)
        if primary_root is None:
            primary_root = root
        try:
            model = BpmnModel.from_xml(xml_text.lstrip("\ufeff").strip())
            if primary_model is None:
                primary_model = model
        except Exception as exc:
            report.blocking_issues.append(f"Could not parse BPMN process in '{member}': {exc}")

    report.process_count = total_processes
    if total_processes == 0:
        report.blocking_issues.append("BPMN file contains no <process> definition.")
        return report
    if total_processes > 1:
        report.blocking_issues.append(
            f"Collibra REST API v2 forbids deploying >1 process definition per archive (found {total_processes}). Split child workflows into separate ZIPs."
        )

    if primary_model is None:
        return report

    report.process_id = primary_model.process_id
    report.process_name = primary_model.name
    report.target_namespace = primary_model.target_namespace
    report.api_v2_compliant = primary_model.target_namespace == COLLIBRA_API_V2_TARGET_NS

    # Collibra BPMN & API v2 structural checks
    report.blocking_issues.extend(primary_model.validate_for_collibra())

    # Check empty conditionExpressions directly in XML
    if primary_root is not None:
        for node in primary_root.iter():
            if _xml_local(node.tag) == "conditionExpression" and not "".join(node.itertext()).strip():
                report.blocking_issues.append("BPMN contains an empty <conditionExpression> element.")
            if _xml_local(node.tag) == "scriptTask":
                script_el = next((c for c in node if _xml_local(c.tag) == "script"), None)
                if script_el is None or not "".join(script_el.itertext()).strip():
                    report.blocking_issues.append(
                        f"Script task '{node.attrib.get('id', '?')}' has an empty or missing <script> element."
                    )

    # Extract configuration variables and calledElement dependencies
    for node in primary_model.nodes:
        if node.type == "startEvent":
            for prop in node.form_properties:
                if not prop.readable:
                    report.config_variables.append(
                        {"id": prop.id, "name": prop.name, "type": prop.type, "default": prop.default}
                    )
        if node.type == "callActivity":
            called = str((node.properties or {}).get("calledElement") or "").strip()
            if called and called not in report.called_elements:
                report.called_elements.append(called)

    # Validate forms & form references
    report.form_count = len(form_entries)
    for form_key, (member, text) in form_entries.items():
        try:
            parsed = json.loads(text)
            if not isinstance(parsed, dict):
                report.blocking_issues.append(f"Form '{member}' is not a JSON object.")
                continue
            meta = parsed.get("metadata") if isinstance(parsed.get("metadata"), dict) else {}
            if not meta.get("key") and not parsed.get("key"):
                report.blocking_issues.append(f"Form '{member}' is missing metadata.key.")
            if "rows" not in parsed:
                report.warnings.append(
                    f"Form '{member}' uses flat fields instead of Collibra Flowable Design rows/cols layout."
                )
            form_model = FormModel.from_json(text)
            for err in form_model.validate():
                report.blocking_issues.append(f"Form '{member}': {err}")
        except json.JSONDecodeError as exc:
            report.blocking_issues.append(f"Form '{member}' contains invalid JSON: {exc}")

    for node in primary_model.nodes:
        if node.form_key and node.form_key not in form_entries:
            report.blocking_issues.append(
                f"Element '{node.id}' references flowable:formKey='{node.form_key}', which is missing from the archive."
            )

    # Validate .app manifest(s)
    if len(app_entries) > 1:
        report.blocking_issues.append(f"Archive contains {len(app_entries)} .app manifests; Collibra expects at most 1.")
    for member, text in app_entries:
        try:
            manifest = json.loads(text)
            if not isinstance(manifest, dict):
                report.blocking_issues.append(f"App manifest '{member}' is not a JSON object.")
                continue
            if not manifest.get("key"):
                report.blocking_issues.append(f"App manifest '{member}' is missing 'key'.")
            child_models = ((manifest.get("extension") or {}).get("design") or {}).get("childModels") or []
            bpmn_children = [m for m in child_models if isinstance(m, dict) and m.get("type") == "bpmn"]
            if len(bpmn_children) > 1:
                report.blocking_issues.append(
                    f"App manifest '{member}' declares {len(bpmn_children)} BPMN childModels; Collibra allows 1 per app."
                )
            if bpmn_children and bpmn_children[0].get("key") != primary_model.process_id:
                report.warnings.append(
                    f"App manifest BPMN key '{bpmn_children[0].get('key')}' differs from BPMN process id '{primary_model.process_id}'."
                )
        except json.JSONDecodeError as exc:
            report.blocking_issues.append(f"App manifest '{member}' is invalid JSON: {exc}")

    # Validate and compile all Groovy script tasks
    script_nodes = [node for node in primary_model.nodes if node.type == "scriptTask"]
    report.script_count = len(script_nodes)
    for node in script_nodes:
        script = node.script.strip()
        if not script:
            continue
        if require_groovy_compile:
            comp = active_compiler.compile_script(script)
            report.script_results[node.id] = {
                "ok": comp.ok,
                "skipped": comp.skipped,
                "stderr": comp.stderr,
                "standards": [asdict(i) for i in comp.standards],
            }
            if not comp.ok:
                detail = comp.stderr or "; ".join(i.message for i in comp.standards if i.severity == "error")
                report.blocking_issues.append(f"Script '{node.id}' failed compile/standards check: {detail}")
        else:
            lint = standards.lint(script)
            report.script_results[node.id] = {
                "ok": lint.passed,
                "skipped": True,
                "stderr": "",
                "standards": [asdict(i) for i in lint.issues],
            }
            if not lint.passed:
                detail = "; ".join(i.message for i in lint.issues if i.severity == "error")
                report.blocking_issues.append(f"Script '{node.id}' failed Collibra standards check: {detail}")

    report.ready = len(report.blocking_issues) == 0
    return report


class CollibraDeployer:
    """Client for uploading, configuring, enabling, and verifying workflows in Collibra via REST API v2."""

    def __init__(self, config: Settings = settings, compiler: GroovyCompiler | None = None) -> None:
        self.settings = config
        self.compiler = compiler or GroovyCompiler(config.groovy)

    def resolved_connection(self, override: dict[str, Any] | None = None) -> dict[str, Any]:
        cfg: CollibraInstanceConfig = self.settings.collibra.instance
        ov = override or {}
        base_url = str(ov.get("baseUrl") or ov.get("base_url") or os.getenv("COLLIBRA_BASE_URL") or cfg.base_url or "").strip().rstrip("/")
        auth_type = str(ov.get("authType") or ov.get("auth_type") or cfg.auth_type or "basic").strip().lower()
        username = str(ov.get("username") or os.getenv("COLLIBRA_USERNAME") or cfg.username or "").strip()
        password = str(
            ov.get("password")
            or (os.getenv(cfg.password_env, "") if cfg.password_env else "")
            or cfg.password
            or ""
        ).strip()
        api_token = str(
            ov.get("apiToken")
            or ov.get("api_token")
            or (os.getenv(cfg.api_token_env, "") if cfg.api_token_env else "")
            or cfg.api_token
            or ""
        ).strip()
        verify_ssl = bool(ov["verifySsl"]) if "verifySsl" in ov else (bool(ov["verify_ssl"]) if "verify_ssl" in ov else cfg.verify_ssl)
        timeout = int(ov.get("timeoutSeconds") or ov.get("timeout_seconds") or cfg.timeout_seconds or 60)
        return {
            "base_url": base_url,
            "auth_type": auth_type,
            "username": username,
            "password": password,
            "api_token": api_token,
            "verify_ssl": verify_ssl,
            "timeout": timeout,
        }

    def public_config_status(self) -> dict[str, Any]:
        conn = self.resolved_connection()
        cfg = self.settings.collibra.instance
        has_creds = bool(conn["api_token"]) if conn["auth_type"] == "bearer" else bool(conn["username"] and conn["password"])
        return {
            "configured": bool(conn["base_url"] and has_creds),
            "baseUrl": conn["base_url"],
            "authType": conn["auth_type"],
            "usernameConfigured": bool(conn["username"]),
            "credentialsConfigured": has_creds,
            "verifySsl": conn["verify_ssl"],
            "autoUpload": cfg.auto_upload,
            "autoEnable": cfg.auto_enable,
            "autoAutocorrectBeforeUpload": cfg.auto_autocorrect_before_upload,
            "maxUploadRetries": cfg.max_upload_retries,
            "passwordEnv": cfg.password_env,
            "apiTokenEnv": cfg.api_token_env,
        }

    def test_connection(self, override: dict[str, Any] | None = None) -> dict[str, Any]:
        conn = self.resolved_connection(override)
        self._assert_connection_configured(conn)
        info_resp = self._request("GET", "/rest/2.0/application/info", conn)
        defs_resp = self._request("GET", "/rest/2.0/workflowDefinitions", conn, params={"limit": 1})
        return {
            "ok": True,
            "baseUrl": conn["base_url"],
            "applicationInfo": info_resp,
            "workflowDefinitionsAccessible": True,
            "existingWorkflowCount": defs_resp.get("total") if isinstance(defs_resp, dict) else None,
        }

    def list_workflow_definitions(
        self,
        *,
        process_id: str | None = None,
        name: str | None = None,
        limit: int = 50,
        override: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        conn = self.resolved_connection(override)
        self._assert_connection_configured(conn)
        params: dict[str, Any] = {"limit": max(1, min(200, int(limit)))}
        if name:
            params["name"] = name
        if process_id:
            params["processId"] = process_id
        data = self._request("GET", "/rest/2.0/workflowDefinitions", conn, params=params)
        return {"ok": True, "baseUrl": conn["base_url"], "data": data}

    def update_workflow_definition(
        self,
        workflow_definition_id: str,
        *,
        enabled: bool | None = None,
        configuration_variables: dict[str, Any] | None = None,
        name: str | None = None,
        description: str | None = None,
        business_item_resource_type: str | None = None,
        exclusivity: str | None = None,
        guest_user_accessible: bool | None = None,
        registered_user_accessible: bool | None = None,
        override: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        conn = self.resolved_connection(override)
        self._assert_connection_configured(conn)
        body: dict[str, Any] = {}
        if enabled is not None:
            body["enabled"] = bool(enabled)
        if configuration_variables:
            body["configurationVariables"] = {str(k): str(v) for k, v in configuration_variables.items()}
        if name:
            body["name"] = name
        if description is not None:
            body["description"] = description
        if business_item_resource_type:
            body["businessItemResourceType"] = business_item_resource_type
        if exclusivity:
            body["exclusivity"] = exclusivity
        if guest_user_accessible is not None:
            body["guestUserAccessible"] = bool(guest_user_accessible)
        if registered_user_accessible is not None:
            body["registeredUserAccessible"] = bool(registered_user_accessible)
        return self._request("PATCH", f"/rest/2.0/workflowDefinitions/{workflow_definition_id}", conn, json_body=body)

    def start_workflow_instance(
        self,
        workflow_definition_id: str,
        *,
        business_item_ids: list[str] | None = None,
        business_item_type: str | None = None,
        form_properties: dict[str, str] | None = None,
        send_notification: bool = False,
        override: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        conn = self.resolved_connection(override)
        self._assert_connection_configured(conn)
        body: dict[str, Any] = {
            "workflowDefinitionId": workflow_definition_id,
            "sendNotification": bool(send_notification),
        }
        if business_item_ids:
            body["businessItemIds"] = list(business_item_ids)
        if business_item_type:
            body["businessItemType"] = business_item_type
        if form_properties:
            body["formProperties"] = {str(k): str(v) for k, v in form_properties.items()}
        return self._request("POST", "/rest/2.0/workflowInstances", conn, json_body=body)

    def deploy_package(
        self,
        package_source: str | Path | bytes,
        file_name: str,
        *,
        related_packages: list[tuple[str, bytes] | Path | str] | None = None,
        enable: bool | None = None,
        configuration_variables: dict[str, Any] | None = None,
        name: str | None = None,
        description: str | None = None,
        business_item_resource_type: str | None = None,
        dry_run: bool = False,
        skip_validation: bool = False,
        override: dict[str, Any] | None = None,
    ) -> DeploymentResult:
        """Validate and upload child workflows first, then the primary workflow, to Collibra REST API v2."""
        conn = self.resolved_connection(override)
        auto_enable = self.settings.collibra.instance.auto_enable if enable is None else bool(enable)

        # Normalize primary bytes
        primary_bytes = Path(package_source).read_bytes() if isinstance(package_source, (str, Path)) else bytes(package_source)
        primary_readiness = validate_package_for_collibra(primary_bytes, file_name, compiler=self.compiler)

        # Normalize child packages (deployed BEFORE parent so calledElement keys resolve immediately)
        normalized_children: list[tuple[str, bytes, UploadReadinessReport]] = []
        for item in related_packages or []:
            if isinstance(item, (str, Path)):
                cpath = Path(item)
                cname = cpath.name
                cbytes = cpath.read_bytes()
            else:
                cname, cbytes = item[0], bytes(item[1])
            creadiness = validate_package_for_collibra(cbytes, cname, compiler=self.compiler)
            normalized_children.append((cname, cbytes, creadiness))

        # Gate on readiness unless explicitly skipped
        if not skip_validation:
            blocking = list(primary_readiness.blocking_issues)
            for cname, _, creadiness in normalized_children:
                blocking.extend(f"[{cname}] {err}" for err in creadiness.blocking_issues)
            if blocking:
                primary_rec = DeploymentRecord(
                    file_name=file_name,
                    process_id=primary_readiness.process_id,
                    deployed=False,
                    dry_run=dry_run,
                    error="Upload blocked by Collibra readiness validation: " + "; ".join(blocking[:6]),
                    readiness=primary_readiness.as_dict(),
                )
                return DeploymentResult(
                    ok=False,
                    status="validation_failed",
                    message=primary_rec.error,
                    dry_run=dry_run,
                    primary=primary_rec,
                    children=[
                        DeploymentRecord(
                            file_name=cname,
                            process_id=cread.process_id,
                            deployed=False,
                            dry_run=dry_run,
                            error="; ".join(cread.blocking_issues),
                            readiness=cread.as_dict(),
                        )
                        for cname, _, cread in normalized_children
                    ],
                )

        if dry_run:
            child_recs = [
                DeploymentRecord(
                    file_name=cname,
                    process_id=cread.process_id,
                    deployed=False,
                    dry_run=True,
                    enabled=auto_enable,
                    collibra_url=f"{conn['base_url']}/rest/2.0/workflowDefinitions" if conn["base_url"] else "",
                    readiness=cread.as_dict(),
                )
                for cname, _, cread in normalized_children
            ]
            primary_rec = DeploymentRecord(
                file_name=file_name,
                process_id=primary_readiness.process_id,
                deployed=False,
                dry_run=True,
                enabled=auto_enable,
                collibra_url=f"{conn['base_url']}/rest/2.0/workflowDefinitions" if conn["base_url"] else "",
                readiness=primary_readiness.as_dict(),
            )
            return DeploymentResult(
                ok=True,
                status="dry_run_ready",
                message=(
                    f"Dry run passed: '{primary_readiness.process_id}' "
                    f"(+ {len(child_recs)} child workflow(s)) is validated and ready to upload to Collibra."
                ),
                dry_run=True,
                primary=primary_rec,
                children=child_recs,
            )

        self._assert_connection_configured(conn)
        child_records: list[DeploymentRecord] = []
        for cname, cbytes, cread in normalized_children:
            rec = self._upload_single(
                cbytes,
                cname,
                cread,
                conn=conn,
                enable=auto_enable,
                configuration_variables=None,
                name=None,
                description=None,
                business_item_resource_type=None,
            )
            child_records.append(rec)
            if not rec.deployed:
                return DeploymentResult(
                    ok=False,
                    status="child_deploy_failed",
                    message=f"Child workflow '{cname}' failed to deploy to Collibra: {rec.error}",
                    dry_run=False,
                    primary=DeploymentRecord(
                        file_name=file_name,
                        process_id=primary_readiness.process_id,
                        deployed=False,
                        error="Skipped primary upload because child workflow deployment failed.",
                        readiness=primary_readiness.as_dict(),
                    ),
                    children=child_records,
                )

        primary_record = self._upload_single(
            primary_bytes,
            file_name,
            primary_readiness,
            conn=conn,
            enable=auto_enable,
            configuration_variables=configuration_variables,
            name=name,
            description=description,
            business_item_resource_type=business_item_resource_type or self.settings.collibra.instance.default_business_item_resource_type or None,
        )
        ok = primary_record.deployed
        return DeploymentResult(
            ok=ok,
            status="deployed" if ok else "deploy_failed",
            message=(
                f"Workflow '{primary_record.process_id}' (id={primary_record.workflow_definition_id}, version={primary_record.version}) "
                f"uploaded to Collibra"
                + (f" after {len(child_records)} child workflow(s)." if child_records else ".")
                if ok
                else f"Upload to Collibra failed: {primary_record.error}"
            ),
            dry_run=False,
            primary=primary_record,
            children=child_records,
        )

    def deploy_with_autocorrect(
        self,
        build_and_repair_fn: Callable[[str], tuple[bytes, str, list[tuple[str, bytes]]]],
        *,
        enable: bool | None = None,
        configuration_variables: dict[str, Any] | None = None,
        name: str | None = None,
        description: str | None = None,
        business_item_resource_type: str | None = None,
        dry_run: bool = False,
        max_retries: int | None = None,
        override: dict[str, Any] | None = None,
    ) -> DeploymentResult:
        """Upload loop that feeds validation or Collibra API errors back into autocorrect and retries."""
        retries = max(0, int(self.settings.collibra.instance.max_upload_retries if max_retries is None else max_retries))
        attempts: list[dict[str, Any]] = []
        last_error = ""
        last_result: DeploymentResult | None = None
        for attempt in range(1, retries + 2):
            pkg_bytes, pkg_name, children = build_and_repair_fn(last_error)
            result = self.deploy_package(
                pkg_bytes,
                pkg_name,
                related_packages=children,
                enable=enable,
                configuration_variables=configuration_variables,
                name=name,
                description=description,
                business_item_resource_type=business_item_resource_type,
                dry_run=dry_run,
                override=override,
            )
            attempts.append(
                {
                    "attempt": attempt,
                    "ok": result.ok,
                    "status": result.status,
                    "message": result.message,
                }
            )
            result.attempts = attempts
            last_result = result
            if result.ok:
                return result
            last_error = result.message
            if result.primary and result.primary.http_status in {401, 403}:
                # Do not retry authentication/permission errors
                break
        assert last_result is not None
        return last_result

    def _upload_single(
        self,
        package_bytes: bytes,
        file_name: str,
        readiness: UploadReadinessReport,
        *,
        conn: dict[str, Any],
        enable: bool,
        configuration_variables: dict[str, Any] | None,
        name: str | None,
        description: str | None,
        business_item_resource_type: str | None,
    ) -> DeploymentRecord:
        content_type = "application/zip" if file_name.lower().endswith((".zip", ".bar")) else "application/xml"
        try:
            resp_json, status_code = self._request_with_status(
                "POST",
                "/rest/2.0/workflowDefinitions",
                conn,
                files={"file": (file_name, package_bytes, content_type)},
                data={"fileName": file_name},
            )
        except CollibraDeployError as exc:
            return DeploymentRecord(
                file_name=file_name,
                process_id=readiness.process_id,
                deployed=False,
                http_status=exc.status_code,
                error=str(exc),
                readiness=readiness.as_dict(),
            )

        wf_id = str(resp_json.get("id") or "") if isinstance(resp_json, dict) else ""
        version = str(resp_json.get("version") or "") if isinstance(resp_json, dict) else ""
        enabled_val = resp_json.get("enabled") if isinstance(resp_json, dict) else None
        patch_resp: dict[str, Any] = {}

        needs_patch = bool(
            wf_id
            and (
                (enable and enabled_val is not True)
                or configuration_variables
                or name
                or description is not None
                or business_item_resource_type
            )
        )
        if needs_patch:
            try:
                patch_resp = self.update_workflow_definition(
                    wf_id,
                    enabled=True if enable else None,
                    configuration_variables=configuration_variables,
                    name=name,
                    description=description,
                    business_item_resource_type=business_item_resource_type,
                    override={
                        "baseUrl": conn["base_url"],
                        "authType": conn["auth_type"],
                        "username": conn["username"],
                        "password": conn["password"],
                        "apiToken": conn["api_token"],
                        "verifySsl": conn["verify_ssl"],
                        "timeoutSeconds": conn["timeout"],
                    },
                )
                if isinstance(patch_resp, dict) and "enabled" in patch_resp:
                    enabled_val = patch_resp["enabled"]
            except CollibraDeployError as exc:
                return DeploymentRecord(
                    file_name=file_name,
                    process_id=readiness.process_id,
                    deployed=True,
                    workflow_definition_id=wf_id,
                    version=version,
                    enabled=enabled_val,
                    collibra_url=f"{conn['base_url']}/settings/workflows/definitions/{wf_id}" if wf_id else "",
                    http_status=status_code,
                    response=resp_json if isinstance(resp_json, dict) else {},
                    error=f"Uploaded successfully (id={wf_id}), but post-upload PATCH failed: {exc}",
                    readiness=readiness.as_dict(),
                )

        return DeploymentRecord(
            file_name=file_name,
            process_id=str((resp_json or {}).get("processId") or readiness.process_id),
            deployed=True,
            workflow_definition_id=wf_id,
            version=version,
            enabled=enabled_val,
            collibra_url=f"{conn['base_url']}/settings/workflows/definitions/{wf_id}" if wf_id else "",
            http_status=status_code,
            response=resp_json if isinstance(resp_json, dict) else {},
            patch_response=patch_resp if isinstance(patch_resp, dict) else {},
            readiness=readiness.as_dict(),
        )

    def _assert_connection_configured(self, conn: dict[str, Any]) -> None:
        if not conn["base_url"]:
            raise CollibraDeployError(
                "Collibra base_url is not configured. Set collibra.instance.base_url in config.yaml, "
                "COLLIBRA_BASE_URL env var, or provide baseUrl in the deploy request."
            )
        if conn["auth_type"] == "bearer":
            if not conn["api_token"]:
                raise CollibraDeployError(
                    f"Collibra Bearer API token is missing. Set {self.settings.collibra.instance.api_token_env} or pass apiToken."
                )
        else:
            if not conn["username"] or not conn["password"]:
                raise CollibraDeployError(
                    f"Collibra Basic Auth credentials are missing. Set username and {self.settings.collibra.instance.password_env} "
                    "or pass username/password in the deploy request."
                )

    def _request(
        self,
        method: str,
        path: str,
        conn: dict[str, Any],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> Any:
        payload, _ = self._request_with_status(
            method, path, conn, params=params, json_body=json_body, files=files, data=data
        )
        return payload

    def _request_with_status(
        self,
        method: str,
        path: str,
        conn: dict[str, Any],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> tuple[Any, int]:
        url = f"{conn['base_url']}/{path.lstrip('/')}"
        headers: dict[str, str] = {"Accept": "application/json"}
        auth = None
        if conn["auth_type"] == "bearer":
            headers["Authorization"] = f"Bearer {conn['api_token']}"
        else:
            auth = (conn["username"], conn["password"])
        if json_body is not None:
            headers["Content-Type"] = "application/json"

        if not conn["verify_ssl"]:
            try:
                import urllib3

                urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            except Exception:
                pass

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                auth=auth,
                params=params,
                json=json_body,
                files=files,
                data=data,
                timeout=conn["timeout"],
                verify=conn["verify_ssl"],
            )
        except RequestException as exc:
            raise CollibraDeployError(f"Collibra HTTP connection failed ({url}): {_redact_secrets(str(exc))}") from exc

        status_code = int(getattr(response, "status_code", 200))
        try:
            body = response.json() if response.text else {}
        except Exception:
            body = {"raw": response.text[:1000]}

        if status_code >= 400:
            err_msg = _extract_collibra_error_message(body, status_code)
            raise CollibraDeployError(
                f"Collibra API {method} {path} returned HTTP {status_code}: {err_msg}",
                status_code=status_code,
                payload=body,
            )
        return body, status_code


def _extract_collibra_error_message(body: Any, status_code: int) -> str:
    if isinstance(body, dict):
        for key in ("userMessage", "message", "errorMessage", "titleMessage", "error"):
            val = body.get(key)
            if val:
                return _redact_secrets(str(val))
    return _redact_secrets(str(body)[:800]) or f"HTTP {status_code}"


def _redact_secrets(text: str) -> str:
    cleaned = re.sub(r"Bearer\s+[^\s,'\")]+", "Bearer ***", str(text or ""))
    cleaned = re.sub(r"Basic\s+[^\s,'\")]+", "Basic ***", cleaned)
    return cleaned[:1000]


def _extract_form_key(text: str, member: str) -> str:
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            meta = parsed.get("metadata") if isinstance(parsed.get("metadata"), dict) else {}
            if meta.get("key"):
                return str(meta["key"])
            if parsed.get("key"):
                return str(parsed["key"])
    except json.JSONDecodeError:
        pass
    stem = Path(member.replace("\\", "/")).stem
    return stem.removeprefix("form-")


def _xml_local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag.split(":", 1)[-1]
