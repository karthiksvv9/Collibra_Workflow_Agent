# 08. Data Quality Breach & Validation Triage

- **Category:** Data Quality
- **Process ID:** `dataQualityBreachIssueTriage`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`dataQualityBreachIssueTriage.zip`](./dataQualityBreachIssueTriage.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 3 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Runs Collibra ValidationApi rules against an asset, automatically opens an Urgent Data Quality Issue via IssueApi when quality falls below threshold, and tracks Technical Steward remediation and audit closure.

## Collibra API v2 Bindings Used

`validationApi`, `issueApi`, `commentApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** DQ Monitor, Technical Steward, Collibra Automation
- **User Tasks (1):** `steward_fix_dq` (Technical steward remediates breach)
- **Groovy Script Tasks (3):** `run_validation` (Run Collibra validation rules), `open_dq_issue` (Create Urgent DQ Issue), `close_dq_audit` (Record DQ resolution comment)
- **End Events (2):** `end_dq_passed` (Quality passed), `end_dq_resolved` (Breach triaged & closed)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `dqIssueTypeId` | Data Issue Type UUID | `string` | `00000000-0000-0000-0000-000000031001` | No |
| `issueCommunityId` | Issue Community UUID | `string` | `00000000-0000-0000-0000-000000006001` | No |
| `technicalStewardExpression` | Technical Steward Expression | `string` | `{role(Technical Steward)}` | No |

## Package Contents

- [`dataQualityBreachIssueTriage.zip`](./dataQualityBreachIssueTriage.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`dataQualityBreachIssueTriage.bpmn`](./dataQualityBreachIssueTriage.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`dataQualityBreachIssueTriage.app`](./dataQualityBreachIssueTriage.app) — Collibra Flowable Design app manifest
- [`forms/form-dqBreachIntakeForm.form`](./forms/form-dqBreachIntakeForm.form) — Data Quality Validation Trigger (Flowable Design 3110 JSON)
- [`forms/form-dqRemediationForm.form`](./forms/form-dqRemediationForm.form) — Technical Steward DQ Remediation (Flowable Design 3110 JSON)
- [`scripts/run_validation.groovy`](./scripts/run_validation.groovy) — Run Collibra validation rules
- [`scripts/open_dq_issue.groovy`](./scripts/open_dq_issue.groovy) — Create Urgent DQ Issue
- [`scripts/close_dq_audit.groovy`](./scripts/close_dq_audit.groovy) — Record DQ resolution comment
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Quality meets SLA | `end_dq_passed` | `end_dq_passed` | PASS | `start_dq` -> `run_validation` -> `gw_dq_breach` -> `end_dq_passed` |
| Quality breach opens issue & resolves | `end_dq_resolved` | `end_dq_resolved` | PASS | `start_dq` -> `run_validation` -> `gw_dq_breach` -> `open_dq_issue` -> `steward_fix_dq` -> `close_dq_audit` -> `end_dq_resolved` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/08_data_quality_breach_issue_triage/dataQualityBreachIssueTriage.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/08_data_quality_breach_issue_triage/dataQualityBreachIssueTriage.zip" \
  -F "fileName=dataQualityBreachIssueTriage.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/08_data_quality_breach_issue_triage/dataQualityBreachIssueTriage.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
