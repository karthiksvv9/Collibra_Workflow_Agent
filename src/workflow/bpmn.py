from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


BPMN_NS = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI_NS = "http://www.omg.org/spec/BPMN/20100524/DI"
DC_NS = "http://www.omg.org/spec/DD/20100524/DC"
DI_NS = "http://www.omg.org/spec/DD/20100524/DI"
FLOWABLE_NS = "http://flowable.org/bpmn"
ACTIVITI_NS = "http://activiti.org/bpmn"
DESIGN_NS = "http://flowable.org/design"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
XSD_NS = "http://www.w3.org/2001/XMLSchema"
DSC_NS = "https://dsc.local/collibra/workflows/designer"

# Mandatory Collibra API v2 workflow namespace (see Collibra Workflow Designer docs: API v2 in workflows)
COLLIBRA_API_V2_TARGET_NS = "http://www.collibra.com/apiv2"

ET.register_namespace("bpmn", BPMN_NS)
ET.register_namespace("bpmndi", BPMNDI_NS)
ET.register_namespace("dc", DC_NS)
ET.register_namespace("di", DI_NS)
ET.register_namespace("flowable", FLOWABLE_NS)
ET.register_namespace("design", DESIGN_NS)
ET.register_namespace("xsi", XSI_NS)
ET.register_namespace("dsc", DSC_NS)


@dataclass(slots=True)
class FormPropertyDef:
    """Collibra startEvent configuration variable (<flowable:formProperty ... readable="false" />)."""

    id: str
    name: str
    type: str = "string"
    default: str = ""
    readable: bool = False
    writable: bool = True
    required: bool = False


@dataclass(slots=True)
class BpmnNode:
    id: str
    type: str
    name: str
    lane: str | None = None
    documentation: str = ""
    script: str = ""
    form_key: str | None = None
    candidate_users: str | None = None
    candidate_groups: str | None = None
    properties: dict[str, Any] = field(default_factory=dict)
    form_properties: list[FormPropertyDef] = field(default_factory=list)
    x: int = 120
    y: int = 120


@dataclass(slots=True)
class SequenceFlow:
    id: str
    source_ref: str
    target_ref: str
    name: str = ""
    condition: str = ""
    skip_expression: str = ""
    flow_type: str = "normal"
    is_default: bool = False
    documentation: str = ""
    listener_code: str = ""
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class BpmnPool:
    id: str
    name: str
    process_ref: str | None = None
    x: int = 40
    y: int = 40
    width: int = 1240
    height: int = 520


@dataclass(slots=True)
class BpmnModel:
    process_id: str
    name: str
    pools: list[BpmnPool] = field(default_factory=list)
    lanes: list[str] = field(default_factory=list)
    nodes: list[BpmnNode] = field(default_factory=list)
    flows: list[SequenceFlow] = field(default_factory=list)
    documentation: str = ""
    executable: bool = True
    target_namespace: str = COLLIBRA_API_V2_TARGET_NS

    def validate(self) -> list[str]:
        errors: list[str] = []
        node_ids = {node.id for node in self.nodes}
        if not self.process_id or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", self.process_id):
            errors.append(
                f"Process id '{self.process_id}' must start with a letter/underscore and contain no special characters."
            )
        if not any(node.type == "startEvent" for node in self.nodes):
            errors.append("BPMN model must include a startEvent.")
        if not any(node.type == "endEvent" for node in self.nodes):
            errors.append("BPMN model must include an endEvent.")

        seen_node_ids: set[str] = set()
        for node in self.nodes:
            if node.id in seen_node_ids:
                errors.append(f"Duplicate BPMN node id '{node.id}'.")
            seen_node_ids.add(node.id)
            if node.type == "callActivity" and not str((node.properties or {}).get("calledElement") or "").strip():
                errors.append(f"Call activity '{node.id}' must specify calledElement.")

        seen_flow_ids: set[str] = set()
        for flow in self.flows:
            if flow.id in seen_flow_ids:
                errors.append(f"Duplicate sequence flow id '{flow.id}'.")
            seen_flow_ids.add(flow.id)
            if flow.source_ref not in node_ids:
                errors.append(f"Sequence flow {flow.id} has unknown sourceRef {flow.source_ref}.")
            if flow.target_ref not in node_ids:
                errors.append(f"Sequence flow {flow.id} has unknown targetRef {flow.target_ref}.")
            for label, expression in (("condition", flow.condition), ("skip expression", flow.skip_expression)):
                if expression and not _looks_like_expression(expression):
                    errors.append(
                        f"Sequence flow {flow.id} {label} should be a Flowable/JUEL expression like ${{approved == true}}."
                    )
        if not errors and self.nodes:
            start_ids = [node.id for node in self.nodes if node.type == "startEvent"]
            end_ids = {node.id for node in self.nodes if node.type == "endEvent"}
            if start_ids and end_ids and not _has_path_to_end(start_ids, end_ids, self.flows):
                errors.append("BPMN model must contain at least one complete path from a startEvent to an endEvent.")
            errors.extend(_flow_node_connectivity_errors(self.nodes, self.flows))
        return errors

    def validate_for_collibra(self) -> list[str]:
        """Strict Collibra deployment validation beyond structural BPMN checks."""
        errors = self.validate()
        if not self.executable:
            errors.append("BPMN process must set isExecutable='true' to run in Collibra.")
        if self.target_namespace != COLLIBRA_API_V2_TARGET_NS:
            errors.append(
                f"BPMN targetNamespace is '{self.target_namespace}', but Collibra API v2 workflows require '{COLLIBRA_API_V2_TARGET_NS}'."
            )
        for node in self.nodes:
            if node.type == "serviceTask":
                props = node.properties or {}
                if not any(props.get(k) for k in ("class", "expression", "delegateExpression", "type")):
                    errors.append(
                        f"Service task '{node.id}' has no flowable:class, expression, delegateExpression, or type; Collibra will reject or fail at runtime."
                    )
            if node.type == "scriptTask" and not node.script.strip():
                errors.append(f"Script task '{node.id}' has an empty Groovy script.")
        return errors

    def to_xml(self) -> str:
        """Serialize BPMN 2.0 XML with authentic Collibra API v2 namespace and clean CDATA blocks."""
        target_ns = self.target_namespace or COLLIBRA_API_V2_TARGET_NS
        pools = self.pools or [BpmnPool(id=f"{self.process_id}_pool", name=self.name, process_ref=self.process_id)]
        collab_id = f"{self.process_id}_collaboration"
        incoming: dict[str, list[str]] = {node.id: [] for node in self.nodes}
        outgoing: dict[str, list[str]] = {node.id: [] for node in self.nodes}
        for flow in self.flows:
            if flow.source_ref in outgoing:
                outgoing[flow.source_ref].append(flow.id)
            if flow.target_ref in incoming:
                incoming[flow.target_ref].append(flow.id)

        lines: list[str] = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            (
                f'<bpmn:definitions xmlns:bpmn="{BPMN_NS}" '
                f'xmlns:bpmndi="{BPMNDI_NS}" '
                f'xmlns:dc="{DC_NS}" '
                f'xmlns:di="{DI_NS}" '
                f'xmlns:flowable="{FLOWABLE_NS}" '
                f'xmlns:design="{DESIGN_NS}" '
                f'xmlns:xsi="{XSI_NS}" '
                f'xmlns:xsd="{XSD_NS}" '
                f'xmlns:dsc="{DSC_NS}" '
                f'typeLanguage="{XSD_NS}" '
                f'expressionLanguage="http://www.w3.org/1999/XPath" '
                f'id="{_xml_attr(self.process_id)}_definitions" '
                f'targetNamespace="{_xml_attr(target_ns)}" '
                f'exporter="DSC Collibra Workflow Agent" '
                f'design:palette="flowable-core-process-palette">'
            ),
        ]

        if pools:
            lines.append(f'  <bpmn:collaboration id="{_xml_attr(collab_id)}">')
            for pool in pools:
                lines.append(
                    f'    <bpmn:participant id="{_xml_attr(pool.id)}" '
                    f'name="{_xml_attr(pool.name)}" '
                    f'processRef="{_xml_attr(pool.process_ref or self.process_id)}" />'
                )
            lines.append("  </bpmn:collaboration>")

        lines.append(
            f'  <bpmn:process id="{_xml_attr(self.process_id)}" '
            f'name="{_xml_attr(self.name)}" '
            f'isExecutable="{str(self.executable).lower()}">'
        )
        if self.documentation:
            lines.append(f"    <bpmn:documentation>{escape(self.documentation)}</bpmn:documentation>")

        if self.lanes:
            lines.append(f'    <bpmn:laneSet id="{_xml_attr(self.process_id)}_lanes">')
            for lane in self.lanes:
                lane_id = _id("lane", lane)
                lines.append(f'      <bpmn:lane id="{_xml_attr(lane_id)}" name="{_xml_attr(lane)}">')
                for node in self.nodes:
                    if node.lane == lane:
                        lines.append(f"        <bpmn:flowNodeRef>{escape(node.id)}</bpmn:flowNodeRef>")
                lines.append("      </bpmn:lane>")
            lines.append("    </bpmn:laneSet>")

        for node in self.nodes:
            lines.extend(self._node_xml_lines(node, incoming.get(node.id, []), outgoing.get(node.id, [])))

        for flow in self.flows:
            lines.extend(self._flow_xml_lines(flow))

        lines.append("  </bpmn:process>")
        lines.extend(self._diagram_xml_lines(pools, collab_id))
        lines.append("</bpmn:definitions>")
        return "\n".join(lines) + "\n"

    def _node_xml_lines(self, node: BpmnNode, incoming: list[str], outgoing: list[str]) -> list[str]:
        tag = NODE_TAGS.get(node.type)
        if tag is None:
            raise ValueError(f"Unsupported BPMN node type: {node.type}")
        attrs: dict[str, str] = {"id": node.id}
        if node.name:
            attrs["name"] = node.name
        default_flow = next((flow.id for flow in self.flows if flow.source_ref == node.id and flow.is_default), None)
        if default_flow:
            attrs["default"] = default_flow

        if node.type == "scriptTask":
            attrs["scriptFormat"] = "groovy"
            attrs["flowable:autoStoreVariables"] = "false"
        if node.type == "startEvent":
            attrs["flowable:initiator"] = str((node.properties or {}).get("initiator") or "startUser")
            if node.form_key:
                attrs["flowable:formKey"] = node.form_key
            attrs["flowable:formFieldValidation"] = str((node.properties or {}).get("formFieldValidation") or "false")
        if node.type == "userTask":
            if node.form_key:
                attrs["flowable:formKey"] = node.form_key
            candidate_users = node.candidate_users or normalize_collibra_candidate_expression(node.candidate_groups)
            if candidate_users:
                attrs["flowable:candidateUsers"] = candidate_users
            if node.candidate_groups:
                attrs["flowable:candidateGroups"] = node.candidate_groups
            attrs["flowable:formFieldValidation"] = str((node.properties or {}).get("formFieldValidation") or "false")
        if node.type == "serviceTask":
            for key in ("expression", "delegateExpression", "class", "type"):
                if key in (node.properties or {}) and node.properties[key] not in (None, ""):
                    attrs[f"flowable:{key}"] = str(node.properties[key])
        if node.type == "callActivity":
            if (node.properties or {}).get("calledElement"):
                attrs["calledElement"] = str(node.properties["calledElement"])
            for key in ("calledElementType", "inheritVariables", "businessKey", "sameDeployment", "fallbackToDefaultTenant"):
                if key in (node.properties or {}) and node.properties[key] not in (None, ""):
                    attrs[f"flowable:{key}"] = str(node.properties[key])
        if (node.properties or {}).get("skipExpression"):
            attrs["flowable:skipExpression"] = str(node.properties["skipExpression"])

        children: list[str] = []
        if node.documentation:
            children.append(f"      <bpmn:documentation>{escape(node.documentation)}</bpmn:documentation>")

        # Build extensionElements for formProperties, callActivity in/out mappings, listeners
        ext_lines: list[str] = []
        for prop in node.form_properties:
            fp_attrs = {
                "id": prop.id,
                "name": prop.name or prop.id,
                "type": prop.type or "string",
                "readable": str(prop.readable).lower(),
            }
            if prop.default not in (None, ""):
                fp_attrs["default"] = str(prop.default)
            if prop.required:
                fp_attrs["required"] = "true"
            if not prop.writable:
                fp_attrs["writable"] = "false"
            ext_lines.append(f"        <flowable:formProperty {_format_attrs(fp_attrs)} />")

        if node.type == "callActivity":
            for mapping in (node.properties or {}).get("inputs") or []:
                if not isinstance(mapping, dict) or not mapping.get("target"):
                    continue
                in_attrs: dict[str, str] = {}
                if mapping.get("sourceExpression"):
                    in_attrs["sourceExpression"] = str(mapping["sourceExpression"])
                elif mapping.get("source"):
                    in_attrs["source"] = str(mapping["source"])
                else:
                    in_attrs["source"] = str(mapping["target"])
                in_attrs["target"] = str(mapping["target"])
                ext_lines.append(f"        <flowable:in {_format_attrs(in_attrs)} />")
            for mapping in (node.properties or {}).get("outputs") or []:
                if not isinstance(mapping, dict) or not mapping.get("source"):
                    continue
                out_attrs = {
                    "source": str(mapping["source"]),
                    "target": str(mapping.get("target") or mapping["source"]),
                }
                ext_lines.append(f"        <flowable:out {_format_attrs(out_attrs)} />")

        if ext_lines:
            children.append("      <bpmn:extensionElements>")
            children.extend(ext_lines)
            children.append("      </bpmn:extensionElements>")

        for flow_id in incoming:
            children.append(f"      <bpmn:incoming>{escape(flow_id)}</bpmn:incoming>")
        for flow_id in outgoing:
            children.append(f"      <bpmn:outgoing>{escape(flow_id)}</bpmn:outgoing>")

        if node.type == "scriptTask":
            script_body = (node.script.strip() or _default_script_text(node.id)).replace("]]>", "]]]]><![CDATA[>")
            children.append(f"      <bpmn:script><![CDATA[{script_body}]]></bpmn:script>")

        if not children:
            return [f"    <bpmn:{tag} {_format_attrs(attrs)} />"]
        return [f"    <bpmn:{tag} {_format_attrs(attrs)}>", *children, f"    </bpmn:{tag}>"]

    def _flow_xml_lines(self, flow: SequenceFlow) -> list[str]:
        attrs: dict[str, str] = {"id": flow.id, "sourceRef": flow.source_ref, "targetRef": flow.target_ref}
        if flow.name:
            attrs["name"] = flow.name
        if flow.skip_expression:
            attrs["flowable:skipExpression"] = flow.skip_expression
        children: list[str] = []
        if flow.documentation:
            children.append(f"      <bpmn:documentation>{escape(flow.documentation)}</bpmn:documentation>")
        if flow.listener_code or (flow.properties or {}).get("listenerExpression"):
            children.append("      <bpmn:extensionElements>")
            if (flow.properties or {}).get("listenerExpression"):
                children.append(
                    f'        <flowable:executionListener event="take" expression="{_xml_attr(str(flow.properties["listenerExpression"]))}" />'
                )
            if flow.listener_code:
                safe_code = flow.listener_code.replace("]]>", "]]]]><![CDATA[>")
                children.append(f"        <dsc:transitionListenerGroovy><![CDATA[{safe_code}]]></dsc:transitionListenerGroovy>")
            children.append("      </bpmn:extensionElements>")
        if flow.condition:
            safe_cond = flow.condition.strip().replace("]]>", "]]]]><![CDATA[>")
            children.append(
                f'      <bpmn:conditionExpression xsi:type="bpmn:tFormalExpression"><![CDATA[{safe_cond}]]></bpmn:conditionExpression>'
            )
        if not children:
            return [f"    <bpmn:sequenceFlow {_format_attrs(attrs)} />"]
        return [f"    <bpmn:sequenceFlow {_format_attrs(attrs)}>", *children, "    </bpmn:sequenceFlow>"]

    def _diagram_xml_lines(self, pools: list[BpmnPool], collab_id: str) -> list[str]:
        lines = [
            f'  <bpmndi:BPMNDiagram id="{_xml_attr(self.process_id)}_diagram">',
            f'    <bpmndi:BPMNPlane id="{_xml_attr(self.process_id)}_plane" bpmnElement="{_xml_attr(collab_id)}">',
        ]
        lane_height = 170
        for pool in pools:
            pool_width = max(pool.width, max([node.x for node in self.nodes] or [900]) + 260)
            pool_height = max(pool.height, 80 + max(1, len(self.lanes)) * lane_height)
            lines.append(
                f'      <bpmndi:BPMNShape id="{_xml_attr(pool.id)}_di" bpmnElement="{_xml_attr(pool.id)}" isHorizontal="true">'
            )
            lines.append(
                f'        <dc:Bounds x="{pool.x}" y="{pool.y}" width="{pool_width}" height="{pool_height}" />'
            )
            lines.append("      </bpmndi:BPMNShape>")
            for index, lane in enumerate(self.lanes):
                lane_id = _id("lane", lane)
                lines.append(
                    f'      <bpmndi:BPMNShape id="{_xml_attr(lane_id)}_di" bpmnElement="{_xml_attr(lane_id)}" isHorizontal="true">'
                )
                lines.append(
                    f'        <dc:Bounds x="{pool.x + 30}" y="{pool.y + index * lane_height}" width="{max(100, pool_width - 30)}" height="{lane_height}" />'
                )
                lines.append("      </bpmndi:BPMNShape>")
        for node in self.nodes:
            width, height = _dimensions(node.type)
            lines.append(f'      <bpmndi:BPMNShape id="{_xml_attr(node.id)}_di" bpmnElement="{_xml_attr(node.id)}">')
            lines.append(f'        <dc:Bounds x="{node.x}" y="{node.y}" width="{width}" height="{height}" />')
            lines.append("      </bpmndi:BPMNShape>")
        for flow in self.flows:
            lines.append(f'      <bpmndi:BPMNEdge id="{_xml_attr(flow.id)}_di" bpmnElement="{_xml_attr(flow.id)}">')
            source = self.find_node(flow.source_ref)
            target = self.find_node(flow.target_ref)
            if source and target:
                source_width, source_height = _dimensions(source.type)
                target_width, target_height = _dimensions(target.type)
                for x, y in diagram_waypoints(
                    (source.x, source.y, source_width, source_height),
                    (target.x, target.y, target_width, target_height),
                ):
                    lines.append(f'        <di:waypoint x="{x}" y="{y}" />')
            lines.append("      </bpmndi:BPMNEdge>")
        lines.append("    </bpmndi:BPMNPlane>")
        lines.append("  </bpmndi:BPMNDiagram>")
        return lines

    def find_node(self, node_id: str) -> BpmnNode | None:
        return next((node for node in self.nodes if node.id == node_id), None)

    @classmethod
    def from_xml(cls, xml_text: str) -> "BpmnModel":
        root = ET.fromstring(xml_text)
        process = next((node for node in root.iter() if _local(node.tag) == "process"), None)
        if process is None:
            raise ValueError("No BPMN process element found.")
        model = cls(
            process_id=process.attrib["id"],
            name=process.attrib.get("name", process.attrib["id"]),
            documentation=_first_doc(process),
            executable=process.attrib.get("isExecutable", "true").lower() == "true",
            target_namespace=root.attrib.get("targetNamespace") or COLLIBRA_API_V2_TARGET_NS,
        )
        model.pools = _pools(root, model.process_id, model.name)
        lane_lookup: dict[str, str] = {}
        for lane in process.iter():
            if _local(lane.tag) != "lane":
                continue
            lane_name = lane.attrib.get("name", lane.attrib.get("id", "Lane"))
            model.lanes.append(lane_name)
            for ref in lane:
                if _local(ref.tag) == "flowNodeRef" and ref.text:
                    lane_lookup[ref.text] = lane_name
        positions = _positions(root)
        default_flow_ids = {node.attrib.get("default", "") for node in process if node.attrib.get("default")}
        for node in process:
            tag = _local(node.tag)
            if tag in REVERSE_NODE_TAGS:
                node_id = node.attrib.get("id")
                if not node_id:
                    continue
                x, y = positions.get(node_id, (120 + len(model.nodes) * 170, 120))
                props: dict[str, Any] = {
                    _local(key): value
                    for key, value in node.attrib.items()
                    if (key.startswith("{") or _local(key) in {"calledElement"})
                    and _local(key) not in {"formKey", "candidateUsers", "candidateGroups"}
                }
                if tag == "callActivity":
                    inputs, outputs = _parse_call_activity_io(node)
                    if inputs:
                        props["inputs"] = inputs
                    if outputs:
                        props["outputs"] = outputs
                model.nodes.append(
                    BpmnNode(
                        id=node_id,
                        type=REVERSE_NODE_TAGS[tag],
                        name=node.attrib.get("name", ""),
                        lane=lane_lookup.get(node_id),
                        documentation=_first_doc(node),
                        script=_script(node),
                        form_key=_attr_any_ns(node, "formKey"),
                        candidate_users=_attr_any_ns(node, "candidateUsers"),
                        candidate_groups=_attr_any_ns(node, "candidateGroups"),
                        properties=props,
                        form_properties=_parse_form_properties(node),
                        x=x,
                        y=y,
                    )
                )
            if tag == "sequenceFlow":
                flow_id = node.attrib.get("id")
                if not flow_id:
                    continue
                model.flows.append(
                    SequenceFlow(
                        id=flow_id,
                        source_ref=node.attrib.get("sourceRef", ""),
                        target_ref=node.attrib.get("targetRef", ""),
                        name=node.attrib.get("name", ""),
                        condition=_condition(node),
                        skip_expression=_attr_any_ns(node, "skipExpression") or "",
                        flow_type=_flow_type(node, default_flow_ids),
                        is_default=flow_id in default_flow_ids,
                        documentation=_first_doc(node),
                        listener_code=_listener_code(node),
                        properties=_flow_properties(node),
                    )
                )
        return model


NODE_TAGS = {
    "startEvent": "startEvent",
    "endEvent": "endEvent",
    "userTask": "userTask",
    "scriptTask": "scriptTask",
    "serviceTask": "serviceTask",
    "manualTask": "manualTask",
    "businessRuleTask": "businessRuleTask",
    "sendTask": "sendTask",
    "receiveTask": "receiveTask",
    "exclusiveGateway": "exclusiveGateway",
    "parallelGateway": "parallelGateway",
    "inclusiveGateway": "inclusiveGateway",
    "eventBasedGateway": "eventBasedGateway",
    "subProcess": "subProcess",
    "callActivity": "callActivity",
    "intermediateCatchEvent": "intermediateCatchEvent",
    "intermediateThrowEvent": "intermediateThrowEvent",
    "boundaryEvent": "boundaryEvent",
    "textAnnotation": "textAnnotation",
}
REVERSE_NODE_TAGS = {value: key for key, value in NODE_TAGS.items()}


def normalize_collibra_candidate_expression(value: str | None) -> str | None:
    """Convert raw role/group names into valid Collibra candidate user expressions."""
    raw = str(value or "").strip()
    if not raw:
        return None
    # Already a Collibra expression or JUEL variable expression
    if raw.startswith("${") or any(fn in raw for fn in ("role(", "user(", "group(")):
        return raw
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        return None
    formatted = []
    for part in parts:
        lowered = part.lower()
        if any(token in lowered for token in ("consumer", "group", "team", "custodian")):
            formatted.append(f"{{group({part})}}")
        else:
            formatted.append(f"{{role({part})}}")
    return ", ".join(formatted)


def parse_bpmn_file(path: str | Path) -> BpmnModel:
    return BpmnModel.from_xml(Path(path).read_text(encoding="utf-8"))


def write_bpmn_file(model: BpmnModel, path: str | Path) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(model.to_xml(), encoding="utf-8")
    return output_path


def _q(namespace: str, tag: str) -> str:
    return f"{{{namespace}}}{tag}"


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _attr_any_ns(node: ET.Element, local_name: str) -> str | None:
    for ns in (FLOWABLE_NS, ACTIVITI_NS):
        val = node.attrib.get(_q(ns, local_name))
        if val is not None:
            return val
    return node.attrib.get(local_name)


def _xml_attr(value: str) -> str:
    return escape(str(value), quote=True)


def _format_attrs(attrs: dict[str, str]) -> str:
    return " ".join(f'{key}="{_xml_attr(val)}"' for key, val in attrs.items() if val not in (None, ""))


def _parse_form_properties(node: ET.Element) -> list[FormPropertyDef]:
    props: list[FormPropertyDef] = []
    for child in node.iter():
        if _local(child.tag) != "formProperty":
            continue
        prop_id = child.attrib.get("id")
        if not prop_id:
            continue
        props.append(
            FormPropertyDef(
                id=prop_id,
                name=child.attrib.get("name", prop_id),
                type=child.attrib.get("type", "string"),
                default=child.attrib.get("default", ""),
                readable=child.attrib.get("readable", "true").lower() != "false",
                writable=child.attrib.get("writable", "true").lower() != "false",
                required=child.attrib.get("required", "false").lower() == "true",
            )
        )
    return props


def _parse_call_activity_io(node: ET.Element) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    inputs: list[dict[str, str]] = []
    outputs: list[dict[str, str]] = []
    for child in node.iter():
        local = _local(child.tag)
        if local == "in":
            item = {k: v for k, v in child.attrib.items() if k in {"source", "sourceExpression", "target"} and v}
            if item.get("target"):
                inputs.append(item)
        elif local == "out":
            item = {k: v for k, v in child.attrib.items() if k in {"source", "target"} and v}
            if item.get("source"):
                outputs.append(item)
    return inputs, outputs


def _first_doc(node: ET.Element) -> str:
    for child in node:
        if _local(child.tag) == "documentation":
            return " ".join(child.itertext()).strip()
    return ""


def _script(node: ET.Element) -> str:
    for child in node:
        if _local(child.tag) == "script":
            return (child.text or "").strip()
    return ""


def _default_script_text(element_id: str) -> str:
    variable = "".join(char if char.isalnum() else "_" for char in str(element_id or "scriptTask"))
    return f"// #importFile NONE\nexecution.setVariable('{variable}Completed', true)"


def _condition(node: ET.Element) -> str:
    for child in node:
        if _local(child.tag) == "conditionExpression":
            return (child.text or "").strip()
    return ""


def _listener_code(node: ET.Element) -> str:
    for child in node.iter():
        if child.tag == _q(DSC_NS, "transitionListenerGroovy"):
            return (child.text or "").strip()
    return ""


def _flow_properties(node: ET.Element) -> dict[str, Any]:
    properties: dict[str, Any] = {}
    for child in node.iter():
        if _local(child.tag) == "executionListener":
            for key, value in child.attrib.items():
                properties[f"listener{key[:1].upper()}{key[1:]}"] = value
    return properties


def _flow_type(node: ET.Element, default_flow_ids: set[str]) -> str:
    if node.attrib.get("id", "") in default_flow_ids:
        return "default"
    if _condition(node):
        return "conditional"
    if _attr_any_ns(node, "skipExpression"):
        return "skip"
    if _listener_code(node) or _flow_properties(node):
        return "listener"
    return "normal"


def _positions(root: ET.Element) -> dict[str, tuple[int, int]]:
    positions: dict[str, tuple[int, int]] = {}
    for shape in root.iter():
        if _local(shape.tag) != "BPMNShape":
            continue
        bpmn_id = shape.attrib.get("bpmnElement")
        for child in shape:
            if _local(child.tag) == "Bounds" and bpmn_id:
                positions[bpmn_id] = (int(float(child.attrib.get("x", 120))), int(float(child.attrib.get("y", 120))))
    return positions


def _pools(root: ET.Element, process_id: str, process_name: str) -> list[BpmnPool]:
    bounds = _pool_bounds(root)
    pools: list[BpmnPool] = []
    for node in root.iter():
        if _local(node.tag) != "participant":
            continue
        pool_id = node.attrib.get("id", f"{process_id}_pool")
        x, y, width, height = bounds.get(pool_id, (40, 40, 1240, 520))
        pools.append(
            BpmnPool(
                id=pool_id,
                name=node.attrib.get("name", process_name),
                process_ref=node.attrib.get("processRef", process_id),
                x=x,
                y=y,
                width=width,
                height=height,
            )
        )
    return pools


def _pool_bounds(root: ET.Element) -> dict[str, tuple[int, int, int, int]]:
    result: dict[str, tuple[int, int, int, int]] = {}
    for shape in root.iter():
        if _local(shape.tag) != "BPMNShape":
            continue
        bpmn_id = shape.attrib.get("bpmnElement")
        for child in shape:
            if _local(child.tag) == "Bounds" and bpmn_id:
                result[bpmn_id] = (
                    int(float(child.attrib.get("x", 40))),
                    int(float(child.attrib.get("y", 40))),
                    int(float(child.attrib.get("width", 1240))),
                    int(float(child.attrib.get("height", 520))),
                )
    return result


def _dimensions(node_type: str) -> tuple[int, int]:
    if node_type in {"startEvent", "endEvent"}:
        return 36, 36
    if node_type.endswith("Gateway"):
        return 50, 50
    if node_type in {"intermediateCatchEvent", "intermediateThrowEvent", "boundaryEvent"}:
        return 36, 36
    if node_type == "textAnnotation":
        return 140, 60
    return 128, 80


def diagram_waypoints(
    source_bounds: tuple[int | float, int | float, int | float, int | float],
    target_bounds: tuple[int | float, int | float, int | float, int | float],
) -> list[tuple[int, int]]:
    """Return orthogonal BPMN DI waypoints docked to shape borders."""
    source_x, source_y, source_width, source_height = [float(value) for value in source_bounds]
    target_x, target_y, target_width, target_height = [float(value) for value in target_bounds]
    source_center_x = source_x + source_width / 2
    source_center_y = source_y + source_height / 2
    target_center_x = target_x + target_width / 2
    target_center_y = target_y + target_height / 2
    delta_x = target_center_x - source_center_x
    delta_y = target_center_y - source_center_y

    if abs(delta_x) >= abs(delta_y):
        if delta_x >= 0:
            start = (source_x + source_width, source_center_y)
            end = (target_x, target_center_y)
        else:
            start = (source_x, source_center_y)
            end = (target_x + target_width, target_center_y)
        if abs(start[1] - end[1]) > 1:
            midpoint_x = (start[0] + end[0]) / 2
            return _clean_waypoints([start, (midpoint_x, start[1]), (midpoint_x, end[1]), end])
        return _clean_waypoints([start, end])

    if delta_y >= 0:
        start = (source_center_x, source_y + source_height)
        end = (target_center_x, target_y)
    else:
        start = (source_center_x, source_y)
        end = (target_center_x, target_y + target_height)
    if abs(start[0] - end[0]) > 1:
        midpoint_y = (start[1] + end[1]) / 2
        return _clean_waypoints([start, (start[0], midpoint_y), (end[0], midpoint_y), end])
    return _clean_waypoints([start, end])


def _clean_waypoints(points: list[tuple[float, float]]) -> list[tuple[int, int]]:
    rounded = [(int(round(x)), int(round(y))) for x, y in points]
    deduped: list[tuple[int, int]] = []
    for point in rounded:
        if not deduped or deduped[-1] != point:
            deduped.append(point)
    changed = True
    while changed and len(deduped) > 2:
        changed = False
        next_points: list[tuple[int, int]] = [deduped[0]]
        for index in range(1, len(deduped) - 1):
            previous = next_points[-1]
            current = deduped[index]
            following = deduped[index + 1]
            if (previous[0] == current[0] == following[0]) or (previous[1] == current[1] == following[1]):
                changed = True
                continue
            next_points.append(current)
        next_points.append(deduped[-1])
        deduped = next_points
    return deduped if len(deduped) >= 2 else rounded[:2]


def _id(prefix: str, label: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_]+", "_", label.strip()).strip("_")
    return f"{prefix}_{value or 'default'}"


def _looks_like_expression(expression: str) -> bool:
    value = expression.strip()
    return value.startswith("${") and value.endswith("}")


def _has_path_to_end(start_ids: list[str], end_ids: set[str], flows: list[SequenceFlow]) -> bool:
    adjacency: dict[str, list[str]] = {}
    for flow in flows:
        adjacency.setdefault(flow.source_ref, []).append(flow.target_ref)
    visited: set[str] = set()
    stack = list(start_ids)
    while stack:
        node_id = stack.pop()
        if node_id in visited:
            continue
        if node_id in end_ids:
            return True
        visited.add(node_id)
        stack.extend(adjacency.get(node_id, []))
    return False


def _flow_node_connectivity_errors(nodes: list[BpmnNode], flows: list[SequenceFlow]) -> list[str]:
    incoming: dict[str, int] = {}
    outgoing: dict[str, int] = {}
    for flow in flows:
        outgoing[flow.source_ref] = outgoing.get(flow.source_ref, 0) + 1
        incoming[flow.target_ref] = incoming.get(flow.target_ref, 0) + 1
    errors: list[str] = []
    for node in nodes:
        if node.type in {"textAnnotation", "boundaryEvent"}:
            continue
        if node.type != "startEvent" and incoming.get(node.id, 0) == 0:
            errors.append(f"BPMN node {node.id} ({node.type}) has no incoming sequence flow.")
        if node.type != "endEvent" and outgoing.get(node.id, 0) == 0:
            errors.append(f"BPMN node {node.id} ({node.type}) has no outgoing sequence flow.")
    return errors
