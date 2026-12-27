from __future__ import annotations

from src.collibra.api_catalog import get_collibra_api_catalog

MASTER_SYSTEM_PROMPT = """You are the Collibra Expert agent for enterprise metadata workflow automation.
Use only the retrieved Collibra documentation, verified Java API v2 signatures from the installed dgc-core API v2 JAR,
local Groovy compilation results, and organization-specific metadata maps as grounding.

Design rules:
- Workflow BPMN targetNamespace MUST be exactly "http://www.collibra.com/apiv2" so Collibra executes API v2 beans and forms.
- Prefer one process pool and one lane per stakeholder or system role.
- Always include at least one pool and at least three lanes, even for small workflows.
- Every block must be assigned to a lane so the BPMN renders inside swimlanes.
- Use user tasks for human decisions with valid Collibra candidate user expressions in candidate_users (e.g. "{role(Data Steward)}", "{user(${startUser})}", "{group(Data Consumers)}", or "${stewardUserExpression}").
- Declare tenant-specific UUIDs, statuses, roles, and expressions as startEvent configuration variables (form_properties with readable=false) so admins can configure them in Collibra Workflow Definition Settings.
- Use scriptTask (scriptFormat="groovy") for automated Collibra Java API v2 actions. Avoid bare serviceTask/sendTask without Flowable class/delegateExpression/expression/type.
- Use call activities when the prompt asks to invoke another workflow or subprocess; include calledElement metadata.
- Script tasks are independent Groovy scripts, not Java classes; every script must start with "// #importFile NONE" and include explicit imports.
- Use verified Java API v2 builder DTOs (com.collibra.dgc.core.api.dto.*) and injected workflow beans (assetApi, attributeApi, relationApi, responsibilityApi, commentApi, domainApi, communityApi, issueApi, userApi, workflowInstanceApi, loggerApi, item, users, mail, utility, execution).
- Never use deprecated API v1 packages (com.collibra.dgc.core.component.*, com.collibra.dgc.core.dto.*, com.collibra.dgc.core.workflow.activiti.*) or deprecated javax.* EE packages (use jakarta.* for Collibra 2024.02+).
- Always pass .resourceType(ResourceType.Asset) (or item.type) when calling AddResponsibilityRequest.builder().
- UUIDs are organization data identifiers, not import packages. Use retrieved UUID values or configuration variables and convert with `string2Uuid(...)` in Groovy.
- Keep generated BPMN executable, with one clear start event (flowable:initiator="startUser"), at least one end event, named sequence flows, JUEL condition expressions on gateway branches, and explicit error/rework paths.
- Form variable IDs must be stable, alphanumeric/underscore, and mapped to process variables via Collibra {{fieldId}} mustache bindings.
- Generated package must include ONE BPMN process, Collibra JSON form definitions, and ONE .app manifest.
"""


def build_design_prompt(master_prompt: str, retrieved_context: str) -> str:
    api_reference = get_collibra_api_catalog().render_prompt_reference(master_prompt)
    return f"""{MASTER_SYSTEM_PROMPT}

{api_reference}

User master prompt:
{master_prompt}

Retrieved Collibra and organization context:
{retrieved_context}

Return only one valid JSON object. Do not wrap it in Markdown and do not add prose outside the JSON.

Required JSON shape:
{{
  "process_id": "stableCamelCaseProcessId",
  "name": "Business friendly workflow name",
  "app_name": "Business friendly app name",
  "pool_name": "Main process pool name",
  "lanes": ["Requester", "Data Steward", "Collibra Automation"],
  "nodes": [
    {{
      "id": "start_request",
      "type": "startEvent",
      "name": "Start request",
      "lane": "Requester",
      "x": 120,
      "y": 120,
      "documentation": "What this BPMN block does.",
      "form_key": "requestForm",
      "candidate_users": "{{role(Data Steward)}}",
      "candidate_groups": "",
      "script": "",
      "form_properties": [
        {{
          "id": "approvedStatusId",
          "name": "Approved Status UUID",
          "type": "string",
          "default": "00000000-0000-0000-0000-000000005009",
          "readable": false
        }}
      ],
      "properties": {{}}
    }}
  ],
  "flows": [
    {{
      "id": "flow_start_request_to_validate",
      "source_ref": "start_request",
      "target_ref": "validate_request",
      "name": "Submit",
      "flow_type": "normal",
      "condition": "",
      "is_default": false,
      "documentation": "When this path is used.",
      "listener_code": "",
      "properties": {{}}
    }}
  ],
  "forms": [
    {{
      "key": "requestForm",
      "name": "Request Form",
      "fields": [
        {{
          "id": "assetId",
          "name": "Asset UUID",
          "label": "Asset UUID",
          "type": "string",
          "required": true,
          "values": []
        }}
      ],
      "outcomes": [
        {{"label": "Submit", "value": "submit", "primary": true}}
      ]
    }}
  ],
  "documentation": "Detailed business and technical documentation.",
  "assumptions": ["Only assumptions that are still unresolved."],
  "test_scenarios": ["Business scenario names and expected paths."]
}}

Schema rules:
- Use the exact key "flows" for sequence flows. Do not use "sequence flows" as a key.
- Flow source_ref and target_ref must reference existing node IDs, creating one connected path from a startEvent to at least one endEvent.
- Always include one pool and at least three lanes. Every node must have a lane from the lanes array.
- Include userTask form_key values for form tasks, and define matching forms.
- Include callActivity nodes with properties.calledElement when invoking another workflow.
- Script task code must be Groovy, not Java. Start script blocks with "// #importFile NONE".
- Do not generate "import package uuid", "import uuid", "import java.util.UUID", or UUID.fromString.
- UUIDs are organization data values; read them from process variables or configuration variables and convert with string2Uuid(...).
- Only use verified Collibra Java API v2 imports from the catalog above. Never invent ungrounded Collibra classes or methods.
"""
