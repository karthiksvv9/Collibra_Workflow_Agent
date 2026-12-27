# 15. AI Model & Training Dataset Risk Approval

- **Category:** AI Governance
- **Process ID:** `aiModelDatasetRiskApproval`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`aiModelDatasetRiskApproval.zip`](./aiModelDatasetRiskApproval.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Fast-tracks minimal-risk AI models while routing limited/high-risk models through AI Risk & Ethics review, linking training dataset lineage via RelationApi and recording risk controls.

## Collibra API v2 Bindings Used

`assetApi`, `attributeApi`, `relationApi`

## Swimlanes & Workflow Structure

- **Lanes:** ML Engineer, AI Risk & Ethics Committee, Collibra Automation
- **User Tasks (1):** `ethics_review` (AI Risk & Ethics review)
- **Groovy Script Tasks (1):** `certify_ai_model` (Link training data & certify model)
- **End Events (2):** `end_ai_approved` (AI model certified), `end_ai_rejected` (AI model blocked)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `trainedOnRelationTypeId` | Trained-On Relation Type UUID | `string` | `00000000-0000-0000-0000-000000007004` | No |
| `aiRiskAttributeTypeId` | AI Risk Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003116` | No |
| `approvedStatusId` | Approved Status UUID | `string` | `00000000-0000-0000-0000-000000005009` | No |
| `aiEthicsUserExpression` | AI Risk Committee Expression | `string` | `{role(Privacy Steward)}` | No |

## Package Contents

- [`aiModelDatasetRiskApproval.zip`](./aiModelDatasetRiskApproval.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`aiModelDatasetRiskApproval.bpmn`](./aiModelDatasetRiskApproval.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`aiModelDatasetRiskApproval.app`](./aiModelDatasetRiskApproval.app) — Collibra Flowable Design app manifest
- [`forms/form-aiModelIntakeForm.form`](./forms/form-aiModelIntakeForm.form) — AI Model Governance Intake (Flowable Design 3110 JSON)
- [`forms/form-aiEthicsReviewForm.form`](./forms/form-aiEthicsReviewForm.form) — AI Risk & Ethics Approval (Flowable Design 3110 JSON)
- [`scripts/certify_ai_model.groovy`](./scripts/certify_ai_model.groovy) — Link training data & certify model
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Minimal risk fast-track certified | `end_ai_approved` | `end_ai_approved` | PASS | `start_ai` -> `gw_ai_tier` -> `certify_ai_model` -> `end_ai_approved` |
| High risk model approved by committee | `end_ai_approved` | `end_ai_approved` | PASS | `start_ai` -> `gw_ai_tier` -> `ethics_review` -> `gw_ethics_ok` -> `certify_ai_model` -> `end_ai_approved` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/15_ai_model_and_dataset_risk_approval/aiModelDatasetRiskApproval.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/15_ai_model_and_dataset_risk_approval/aiModelDatasetRiskApproval.zip" \
  -F "fileName=aiModelDatasetRiskApproval.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/15_ai_model_and_dataset_risk_approval/aiModelDatasetRiskApproval.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
