# 06. PII & Sensitive Data Classification Governance

- **Category:** Privacy & Compliance
- **Process ID:** `piiSensitiveDataClassification`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`piiSensitiveDataClassification.zip`](./piiSensitiveDataClassification.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Routes PII/PCI/PHI sensitivity classifications to the Privacy Officer, applies classification attributes and governance tags via AttributeApi and AssetApi, or logs a rejection comment.

## Collibra API v2 Bindings Used

`assetApi`, `attributeApi`, `commentApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Data Engineer / Requester, Privacy Officer, Collibra Automation
- **User Tasks (1):** `privacy_review` (Privacy officer reviews classification)
- **Groovy Script Tasks (2):** `apply_pii_tags` (Apply classification attribute & tags), `log_pii_rejection` (Record rejection comment)
- **End Events (2):** `end_classified` (Classified & tagged), `end_rejected` (Proposal rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `classificationAttributeTypeId` | Classification Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003116` | No |
| `approvedStatusId` | Approved Status UUID | `string` | `00000000-0000-0000-0000-000000005009` | No |
| `privacyOfficerUserExpression` | Privacy Officer Expression | `string` | `{role(Privacy Steward)}` | No |

## Package Contents

- [`piiSensitiveDataClassification.zip`](./piiSensitiveDataClassification.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`piiSensitiveDataClassification.bpmn`](./piiSensitiveDataClassification.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`piiSensitiveDataClassification.app`](./piiSensitiveDataClassification.app) — Collibra Flowable Design app manifest
- [`forms/form-piiProposalForm.form`](./forms/form-piiProposalForm.form) — PII Classification Proposal (Flowable Design 3110 JSON)
- [`forms/form-privacyOfficerDecisionForm.form`](./forms/form-privacyOfficerDecisionForm.form) — Privacy Officer Classification Review (Flowable Design 3110 JSON)
- [`scripts/apply_pii_tags.groovy`](./scripts/apply_pii_tags.groovy) — Apply classification attribute & tags
- [`scripts/log_pii_rejection.groovy`](./scripts/log_pii_rejection.groovy) — Record rejection comment
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| PII approved & tagged | `end_classified` | `end_classified` | PASS | `start_pii` -> `privacy_review` -> `gw_pii_approved` -> `apply_pii_tags` -> `end_classified` |
| PII proposal rejected | `end_rejected` | `end_rejected` | PASS | `start_pii` -> `privacy_review` -> `gw_pii_approved` -> `log_pii_rejection` -> `end_rejected` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/06_pii_sensitive_data_classification/piiSensitiveDataClassification.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/06_pii_sensitive_data_classification/piiSensitiveDataClassification.zip" \
  -F "fileName=piiSensitiveDataClassification.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/06_pii_sensitive_data_classification/piiSensitiveDataClassification.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
