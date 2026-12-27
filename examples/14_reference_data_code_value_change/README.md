# 14. Reference Data Code Value Change Control

- **Category:** Reference Data
- **Process ID:** `referenceDataCodeValueChange`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`referenceDataCodeValueChange.zip`](./referenceDataCodeValueChange.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Controls Reference Data Code Value additions and crosswalk mappings with Reference Data Steward approval before creating assets, descriptions, and relations.

## Collibra API v2 Bindings Used

`assetApi`, `attributeApi`, `relationApi`

## Swimlanes & Workflow Structure

- **Lanes:** Requester, Reference Data Steward, Collibra Automation
- **User Tasks (1):** `steward_approve_code` (Reference Data Steward approves)
- **Groovy Script Tasks (1):** `publish_code` (Create Code Value & crosswalk)
- **End Events (2):** `end_published` (Code value published), `end_rejected` (Code change rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `codeValueAssetTypeId` | Code Value Asset Type UUID | `string` | `00000000-0000-0000-0000-000000031002` | No |
| `descriptionAttributeTypeId` | Description Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003114` | No |
| `crosswalkRelationTypeId` | Crosswalk Relation Type UUID | `string` | `00000000-0000-0000-0000-000000007004` | No |
| `refDataStewardExpression` | Ref Data Steward Expression | `string` | `{role(Data Steward)}` | No |

## Package Contents

- [`referenceDataCodeValueChange.zip`](./referenceDataCodeValueChange.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`referenceDataCodeValueChange.bpmn`](./referenceDataCodeValueChange.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`referenceDataCodeValueChange.app`](./referenceDataCodeValueChange.app) — Collibra Flowable Design app manifest
- [`forms/form-codeValueChangeForm.form`](./forms/form-codeValueChangeForm.form) — Propose Code Value (Flowable Design 3110 JSON)
- [`forms/form-codeValueApprovalForm.form`](./forms/form-codeValueApprovalForm.form) — Reference Data Steward Approval (Flowable Design 3110 JSON)
- [`scripts/publish_code.groovy`](./scripts/publish_code.groovy) — Create Code Value & crosswalk
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Code value published | `end_published` | `end_published` | PASS | `start_code` -> `steward_approve_code` -> `gw_code_ok` -> `publish_code` -> `end_published` |
| Code value rejected | `end_rejected` | `end_rejected` | PASS | `start_code` -> `steward_approve_code` -> `gw_code_ok` -> `end_rejected` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/14_reference_data_code_value_change/referenceDataCodeValueChange.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/14_reference_data_code_value_change/referenceDataCodeValueChange.zip" \
  -F "fileName=referenceDataCodeValueChange.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/14_reference_data_code_value_change/referenceDataCodeValueChange.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
