# 04. Automatic Periodic Asset Review Trigger

- **Category:** Certification & Review
- **Process ID:** `automaticPeriodicReviewTrigger`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`automaticPeriodicReviewTrigger.zip`](./automaticPeriodicReviewTrigger.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 3 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Scans a target domain for assets whose last certification exceeds N days, moves them to Under Review, optionally launches downstream WorkflowInstanceApi review instances, and lets stewards recertify or flag remediation.

## Collibra API v2 Bindings Used

`assetApi`, `attributeApi`, `workflowInstanceApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Governance Scheduler, Data Steward, Collibra Automation
- **User Tasks (1):** `steward_recertify` (Steward recertifies overdue assets)
- **Groovy Script Tasks (3):** `scan_stale_assets` (Find assets due for review), `trigger_review_status` (Set Under Review & launch workflows), `finalize_recertification` (Update status & record review date)
- **End Events (2):** `end_none_due` (No assets overdue), `end_reviewed` (Periodic review completed)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `reviewCycleDays` | Review Cycle Days | `string` | `180` | No |
| `underReviewStatusId` | Under Review Status UUID | `string` | `00000000-0000-0000-0000-000000005020` | No |
| `approvedStatusId` | Approved Status UUID | `string` | `00000000-0000-0000-0000-000000005009` | No |
| `lastReviewDateAttributeTypeId` | Last Review Audit Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003116` | No |
| `stewardUserExpression` | Steward Candidate Expression | `string` | `{role(Data Steward)}` | No |

## Package Contents

- [`automaticPeriodicReviewTrigger.zip`](./automaticPeriodicReviewTrigger.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`automaticPeriodicReviewTrigger.bpmn`](./automaticPeriodicReviewTrigger.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`automaticPeriodicReviewTrigger.app`](./automaticPeriodicReviewTrigger.app) — Collibra Flowable Design app manifest
- [`forms/form-periodicReviewConfigForm.form`](./forms/form-periodicReviewConfigForm.form) — Automatic Review Trigger Settings (Flowable Design 3110 JSON)
- [`forms/form-stewardRecertificationForm.form`](./forms/form-stewardRecertificationForm.form) — Periodic Asset Recertification (Flowable Design 3110 JSON)
- [`scripts/scan_stale_assets.groovy`](./scripts/scan_stale_assets.groovy) — Find assets due for review
- [`scripts/trigger_review_status.groovy`](./scripts/trigger_review_status.groovy) — Set Under Review & launch workflows
- [`scripts/finalize_recertification.groovy`](./scripts/finalize_recertification.groovy) — Update status & record review date
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| No overdue assets | `end_none_due` | `end_none_due` | PASS | `start_auto_review` -> `scan_stale_assets` -> `gw_overdue_found` -> `end_none_due` |
| Overdue assets recertified | `end_reviewed` | `end_reviewed` | PASS | `start_auto_review` -> `scan_stale_assets` -> `gw_overdue_found` -> `trigger_review_status` -> `steward_recertify` -> `finalize_recertification` -> `end_reviewed` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/04_automatic_periodic_review_trigger/automaticPeriodicReviewTrigger.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/04_automatic_periodic_review_trigger/automaticPeriodicReviewTrigger.zip" \
  -F "fileName=automaticPeriodicReviewTrigger.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/04_automatic_periodic_review_trigger/automaticPeriodicReviewTrigger.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
