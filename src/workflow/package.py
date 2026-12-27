from __future__ import annotations

import io
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from src.workflow.bpmn import BpmnModel, parse_bpmn_file
from src.workflow.form import FormModel


@dataclass(slots=True)
class WorkflowPackage:
    process: BpmnModel
    forms: list[FormModel] = field(default_factory=list)
    app_name: str = "Generated Collibra Workflow"

    def validate(self) -> list[str]:
        errors = self.process.validate()
        for form in self.forms:
            errors.extend(form.validate())
        form_keys = {form.key for form in self.forms}
        for node in self.process.nodes:
            if node.form_key and node.form_key not in form_keys:
                errors.append(f"User task {node.id} references missing form {node.form_key}.")
        return errors

    def validate_for_collibra(self) -> list[str]:
        errors = self.process.validate_for_collibra()
        for form in self.forms:
            errors.extend(form.validate())
        form_keys = {form.key for form in self.forms}
        for node in self.process.nodes:
            if node.form_key and node.form_key not in form_keys:
                errors.append(f"Task {node.id} references missing form {node.form_key}.")
        return errors

    def build_zip_bytes(self) -> bytes:
        process_key = _safe_model_key(self.process.process_id)
        manifest = {
            "key": _safe_model_key(f"{process_key}App"),
            "name": self.app_name,
            "description": self.process.documentation[:500] if self.process.documentation else "",
            "theme": "theme-1",
            "icon": "glyphicon-asterisk",
            "usersAccess": None,
            "groupsAccess": None,
            "flowApp": False,
            "url": None,
            "paletteDefinitionCategory": "core",
            "extension": {
                "design": {
                    "childModels": [
                        *[{"key": _safe_model_key(form.key), "type": "form"} for form in self.forms],
                        {"key": process_key, "type": "bpmn"},
                    ]
                }
            },
        }
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(f"{self.process.process_id}.bpmn", self.process.to_xml())
            for form in self.forms:
                archive.writestr(f"form-{form.key}.form", form.to_json())
            archive.writestr(f"{self.process.process_id}.app", json.dumps(manifest, indent=2, sort_keys=True))
        return buffer.getvalue()

    def export_zip(self, output_path: str | Path) -> Path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(self.build_zip_bytes())
        return output

    @classmethod
    def import_file(cls, path: str | Path) -> "WorkflowPackage":
        input_path = Path(path)
        if input_path.suffix.lower() in {".bpmn", ".xml"}:
            return cls(process=parse_bpmn_file(input_path), forms=[], app_name=input_path.stem)
        if input_path.suffix.lower() not in {".zip", ".bar"}:
            raise ValueError("WorkflowPackage.import_file supports .bpmn, .bpmn20.xml, .bar, and .zip files.")
        forms: list[FormModel] = []
        process: BpmnModel | None = None
        app_name = input_path.stem
        with zipfile.ZipFile(input_path) as archive:
            for name in archive.namelist():
                lower = name.lower()
                text = archive.read(name).decode("utf-8", errors="ignore")
                if lower.endswith((".bpmn", ".bpmn20.xml")):
                    process = BpmnModel.from_xml(text)
                elif lower.endswith(".form"):
                    forms.append(FormModel.from_json(text))
                elif lower.endswith(".app"):
                    try:
                        manifest = json.loads(text)
                        app_name = manifest.get("name") or manifest.get("appName") or app_name
                    except json.JSONDecodeError:
                        pass
        if process is None:
            raise ValueError("No .bpmn process found in ZIP package.")
        return cls(process=process, forms=forms, app_name=app_name)


def _safe_model_key(value: str) -> str:
    key = "".join(char if char.isalnum() or char in "_-" else "_" for char in str(value)).strip("_")
    if not key:
        return "workflow"
    if not key[0].isalpha():
        key = f"workflow_{key}"
    return key
