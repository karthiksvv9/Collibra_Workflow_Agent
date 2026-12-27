from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


# Real Collibra Flowable Design stencil mappings verified across all 12 Collibra OOTB workflow apps
COLLIBRA_STENCIL_MAP: dict[str, tuple[str, str, list[str]]] = {
    "text": ("cloud-text", "text", ["cloud-text", "Component"]),
    "string": ("cloud-text", "text", ["cloud-text", "Component"]),
    "str": ("cloud-text", "text", ["cloud-text", "Component"]),
    "textarea": ("cloud-multiline-text", "multilineText", ["cloud-multiline-text", "Component"]),
    "multiline": ("cloud-multiline-text", "multilineText", ["cloud-multiline-text", "Component"]),
    "multilinetext": ("cloud-multiline-text", "multilineText", ["cloud-multiline-text", "Component"]),
    "multi-line-text": ("cloud-multiline-text", "multilineText", ["cloud-multiline-text", "Component"]),
    "richtext": ("cloud-rich-text", "richText", ["cloud-rich-text", "Component"]),
    "rich-text": ("cloud-rich-text", "richText", ["cloud-rich-text", "Component"]),
    "date": ("cloud-date", "date", ["cloud-date", "Component"]),
    "datetime": ("cloud-date", "date", ["cloud-date", "Component"]),
    "boolean": ("cloud-checkbox", "boolean", ["cloud-checkbox", "Component"]),
    "bool": ("cloud-checkbox", "boolean", ["cloud-checkbox", "Component"]),
    "checkbox": ("cloud-checkbox", "boolean", ["cloud-checkbox", "Component"]),
    "dropdown": ("cloud-single-select", "select", ["cloud-single-select", "Component"]),
    "select": ("cloud-single-select", "select", ["cloud-single-select", "Component"]),
    "enum": ("cloud-single-select", "select", ["cloud-single-select", "Component"]),
    "choice": ("cloud-single-select", "select", ["cloud-single-select", "Component"]),
    "radio": ("cloud-radio", "radio", ["cloud-radio", "Component"]),
    "multiselect": ("cloud-multi-select", "select", ["cloud-multi-select", "Component"]),
    "integer": ("cloud-text", "text", ["cloud-text", "Component"]),
    "int": ("cloud-text", "text", ["cloud-text", "Component"]),
    "number": ("cloud-text", "text", ["cloud-text", "Component"]),
    "long": ("cloud-text", "text", ["cloud-text", "Component"]),
    "asset": ("collibra-asset", "asset", ["base-component", "Component"]),
    "assettype": ("collibra-assetType", "assetType", ["base-component", "Component"]),
    "domain": ("collibra-domain", "domain", ["base-component", "Component"]),
    "domaintype": ("collibra-domainType", "domainType", ["base-component", "Component"]),
    "community": ("collibra-community", "community", ["base-component", "Component"]),
    "user": ("collibra-user", "user", ["base-component", "Component"]),
    "group": ("collibra-group", "group", ["base-component", "Component"]),
    "role": ("collibra-role", "role", ["base-component", "Component"]),
    "roleincommunity": ("collibra-roleInCommunity", "roleInCommunity", ["base-component", "Component"]),
}

_BINDING_RE = re.compile(r"^\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}$")


@dataclass(slots=True)
class FormField:
    id: str
    name: str
    type: str = "string"
    required: bool = False
    label: str = ""
    readable: bool = True
    writable: bool = True
    default: Any = None
    values: list[dict[str, str]] = field(default_factory=list)


@dataclass(slots=True)
class FormOutcome:
    label: str
    value: str
    primary: bool = False
    visible: str = ""
    enabled: str = ""
    navigation_url: str = ""
    ignore_payload: bool = False
    ignore_validation: bool = False

    def to_collibra_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "value": self.value,
            "visible": self.visible,
            "enabled": self.enabled,
            "navigationUrl": self.navigation_url,
            "ignorePayload": self.ignore_payload,
            "ignoreValidation": self.ignore_validation,
            "primary": self.primary,
        }


@dataclass(slots=True)
class FormModel:
    key: str
    name: str
    fields: list[FormField] = field(default_factory=list)
    outcomes: list[FormOutcome] = field(default_factory=list)
    description: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        seen: set[str] = set()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", self.key or ""):
            errors.append(
                f"Form key '{self.key}' must start with a letter and contain only letters, numbers, underscores, or hyphens."
            )
        for field_item in self.fields:
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", field_item.id):
                errors.append(
                    f"Form field id '{field_item.id}' must start with a letter and contain only letters, numbers, and underscores."
                )
            if field_item.id in seen:
                errors.append(f"Duplicate form field id '{field_item.id}'.")
            seen.add(field_item.id)
        return errors

    def to_collibra_dict(self) -> dict[str, Any]:
        """Serialize to authentic Collibra Workflow Designer (Flowable Design 3110) .form JSON."""
        outcomes = self.outcomes or [FormOutcome(label="Submit", value="submit", primary=True)]
        rows = [{"cols": [collibra_form_col_from_field(f)]} for f in self.fields]
        return {
            "outcomes": [o.to_collibra_dict() for o in outcomes],
            "rows": rows,
            "metadata": {
                "key": self.key,
                "name": self.name or self.key,
                "description": self.description or "",
                "version": "1",
                "modelType": "form",
                "flowableDesignVersion": 3110,
                "palette": "flowable-core-form-palette",
            },
        }

    def to_json(self) -> str:
        return json.dumps(self.to_collibra_dict(), indent=2, sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "FormModel":
        data = json.loads(text)
        metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        key = str(metadata.get("key") or data.get("key") or "form")
        name = str(metadata.get("name") or data.get("name") or key)
        description = str(metadata.get("description") or data.get("description") or "")

        raw_fields: list[dict[str, Any]] = []
        if isinstance(data.get("fields"), list) and data["fields"]:
            raw_fields = [f for f in data["fields"] if isinstance(f, dict)]
        elif isinstance(data.get("rows"), list):
            for row in data["rows"]:
                if isinstance(row, dict) and isinstance(row.get("cols"), list):
                    for col in row["cols"]:
                        if isinstance(col, dict):
                            raw_fields.append(col)

        fields = [form_field_from_mapping(f) for f in raw_fields]
        outcomes = [
            FormOutcome(
                label=str(o.get("label") or o.get("name") or o.get("value") or "Submit"),
                value=str(o.get("value") or o.get("id") or ""),
                primary=bool(o.get("primary", False)),
                visible=str(o.get("visible") or ""),
                enabled=str(o.get("enabled") or ""),
                navigation_url=str(o.get("navigationUrl") or ""),
                ignore_payload=bool(o.get("ignorePayload", False)),
                ignore_validation=bool(o.get("ignoreValidation", False)),
            )
            for o in (data.get("outcomes") or [])
            if isinstance(o, dict)
        ]
        return cls(key=key, name=name, fields=fields, outcomes=outcomes, description=description)


def collibra_stencil_for_type(field_type: str) -> tuple[str, str, list[str]]:
    raw = str(field_type or "text").strip()
    if raw.startswith(("cloud-", "collibra-")):
        inferred = raw.split("-", 1)[1]
        return raw, inferred, [raw, "Component"]
    key = re.sub(r"[^a-z0-9-]+", "", raw.lower())
    if key in COLLIBRA_STENCIL_MAP:
        return COLLIBRA_STENCIL_MAP[key]
    compact = key.replace("-", "")
    return COLLIBRA_STENCIL_MAP.get(compact, ("cloud-text", "text", ["cloud-text", "Component"]))


def collibra_form_col_from_field(field_item: FormField) -> dict[str, Any]:
    stencil_id, collibra_type, super_ids = collibra_stencil_for_type(field_item.type)
    extra_settings: dict[str, Any] = {}
    if stencil_id == "cloud-rich-text":
        extra_settings = {"textFormat": "html", "minRows": 1, "useSpellCheck": False}
    elif stencil_id == "cloud-date":
        extra_settings = {"enableTime": False, "storeWithoutTime": True, "calendarStartDay": "monday"}
    elif stencil_id in {"cloud-single-select", "cloud-multi-select", "cloud-radio"}:
        items = [
            {
                "text": str(v.get("text") or v.get("label") or v.get("name") or v.get("value") or v.get("id") or ""),
                "value": str(v.get("value") or v.get("id") or v.get("name") or v.get("label") or ""),
            }
            for v in (field_item.values or [])
            if isinstance(v, dict)
        ]
        extra_settings = {
            "enableAutocomplete": False,
            "tagsEnabled": False,
            "preselectAll": False,
            "dataSource": "Static",
            "items": items,
        }
    elif stencil_id.startswith("collibra-"):
        extra_settings = {"storage": "Id"}

    col: dict[str, Any] = {
        "designInfo": {"stencilSuperIds": super_ids, "stencilId": stencil_id},
        "value": f"{{{{{field_item.id}}}}}",
        "ignore": False,
        "visible": bool(field_item.readable),
        "enabled": bool(field_item.writable),
        "isRequired": bool(field_item.required),
        "size": 12,
        "label": field_item.label or field_item.name or field_item.id,
        "id": field_item.id,
        "type": collibra_type,
    }
    if field_item.default not in (None, ""):
        col["defaultValue"] = str(field_item.default)
    if extra_settings:
        col["extraSettings"] = extra_settings
    return col


def form_field_from_mapping(field_data: dict[str, Any]) -> FormField:
    # Prefer {{variableName}} binding when importing Collibra OOTB forms whose DOM id is e.g. "rich-text1"
    raw_value = field_data.get("value")
    bound_var = ""
    if isinstance(raw_value, str):
        match = _BINDING_RE.match(raw_value.strip())
        if match:
            bound_var = match.group(1)

    raw_id = str(bound_var or field_data.get("id") or field_data.get("key") or field_data.get("name") or "field").strip()
    field_id = re.sub(r"[^A-Za-z0-9_]+", "_", raw_id).strip("_") or "field"
    if field_id[0].isdigit():
        field_id = f"field_{field_id}"

    label = str(field_data.get("label") or field_data.get("name") or field_id)
    extra_settings = field_data.get("extraSettings") if isinstance(field_data.get("extraSettings"), dict) else {}
    values = field_data.get("values")
    if not isinstance(values, list):
        if isinstance(extra_settings.get("items"), list):
            values = [
                {"id": str(item.get("value") or ""), "name": str(item.get("text") or item.get("value") or "")}
                for item in extra_settings["items"]
                if isinstance(item, dict)
            ]
        elif isinstance(extra_settings.get("values"), list):
            values = extra_settings["values"]
        else:
            values = []

    default_val = field_data.get("defaultValue")
    if default_val is None:
        default_val = field_data.get("default")
    if default_val is None and not bound_var and raw_value not in (None, ""):
        default_val = raw_value

    return FormField(
        id=field_id,
        name=str(field_data.get("name") or label or field_id),
        type=str(field_data.get("type") or (field_data.get("designInfo") or {}).get("stencilId") or "string"),
        required=_coerce_bool(field_data.get("required", field_data.get("isRequired", False))),
        label=label,
        readable=_coerce_bool(field_data.get("readable", field_data.get("visible", True))),
        writable=_coerce_bool(field_data.get("writable", field_data.get("enabled", True))),
        default=default_val,
        values=[value for value in values if isinstance(value, dict)],
    )


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() not in {"", "0", "false", "no", "off"}
    return bool(value)


def write_form_file(form: FormModel, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(form.to_json(), encoding="utf-8")
    return output
