# 16. Data Retention Policy Exception

- **Category:** Risk & Retention
- **Process ID:** `dataRetentionPolicyException`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`dataRetentionPolicyException.zip`](./dataRetentionPolicyException.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Tracks formal requests to extend data retention past standard purge schedules, routes to Legal/Compliance, and stamps approved compensating controls via AttributeApi and CommentApi.

## Collibra API v2 Bindings Used

`attributeApi`, `commentApi`

## Swimlanes & Workflow Structure

- **Lanes:** Data Owner, Legal / Compliance, Collibra Automation
- **User Tasks (1):** `compliance_review` (Legal/Compliance evaluates exception)
- **Groovy Script Tasks (1):** `record_exception` (Stamp exception attribute & audit)
- **End Events (2):** `end_granted` (Exception granted), `end_denied` (Exception denied)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `exceptionAttributeTypeId` | Exception Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003116` | No |
| `complianceUserExpression` | Compliance Officer Expression | `string` | `{role(Privacy Steward)}` | No |

## Package Contents

- [`dataRetentionPolicyException.zip`](./dataRetentionPolicyException.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`dataRetentionPolicyException.bpmn`](./dataRetentionPolicyException.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`dataRetentionPolicyException.app`](./dataRetentionPolicyException.app) — Collibra Flowable Design app manifest
- [`forms/form-retentionExceptionForm.form`](./forms/form-retentionExceptionForm.form) — Request Retention Exception (Flowable Design 3110 JSON)
- [`forms/form-retentionComplianceReviewForm.form`](./forms/form-retentionComplianceReviewForm.form) — Legal & Compliance Exception Review (Flowable Design 3110 JSON)
- [`scripts/record_exception.groovy`](./scripts/record_exception.groovy) — Stamp exception attribute & audit
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Exception granted | `end_granted` | `end_granted` | PASS | `start_ret_exc` -> `compliance_review` -> `gw_exc_ok` -> `record_exception` -> `end_granted` |
| Exception denied | `end_denied` | `end_denied` | PASS | `start_ret_exc` -> `compliance_review` -> `gw_exc_ok` -> `end_denied` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/16_data_retention_policy_exception/dataRetentionPolicyException.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/16_data_retention_policy_exception/dataRetentionPolicyException.zip" \
  -F "fileName=dataRetentionPolicyException.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/16_data_retention_policy_exception/dataRetentionPolicyException.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
