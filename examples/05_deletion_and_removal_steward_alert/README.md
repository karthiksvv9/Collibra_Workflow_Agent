# 05. Asset Deletion & Responsibility Removal Steward Alert

- **Category:** Audit & Protection
- **Process ID:** `deletionAndRemovalStewardAlert`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`deletionAndRemovalStewardAlert.zip`](./deletionAndRemovalStewardAlert.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 3 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Detects asset, attribute, relation deletions or user responsibility removals via ActivityStreamApi, immediately triggers an alert email to the Data Steward, and automatically logs a Critical recovery Issue via IssueApi if unauthorized.

## Collibra API v2 Bindings Used

`activityStreamApi`, `mail`, `users`, `issueApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Event / Monitor Trigger, Data Steward, Collibra Automation
- **User Tasks (1):** `steward_verify_deletion` (Steward verifies authorization)
- **Groovy Script Tasks (3):** `detect_deletions` (Query DELETE activities & removals), `mail_steward_alert` (Email Data Steward immediately), `open_incident_issue` (Log Critical governance issue)
- **End Events (3):** `end_no_deletions` (No deletions found), `end_acknowledged` (Deletion acknowledged), `end_incident_logged` (Recovery incident logged)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `lookbackHours` | Lookback Window Hours | `string` | `24` | No |
| `stewardUserExpression` | Steward Notification Expression | `string` | `{role(Data Steward)}` | No |
| `governanceIssueTypeId` | Data Issue Asset Type UUID | `string` | `00000000-0000-0000-0000-000000031001` | No |
| `issueCommunityId` | Responsible Issue Community UUID | `string` | `00000000-0000-0000-0000-000000006001` | No |

## Package Contents

- [`deletionAndRemovalStewardAlert.zip`](./deletionAndRemovalStewardAlert.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`deletionAndRemovalStewardAlert.bpmn`](./deletionAndRemovalStewardAlert.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`deletionAndRemovalStewardAlert.app`](./deletionAndRemovalStewardAlert.app) — Collibra Flowable Design app manifest
- [`forms/form-deletionMonitorScopeForm.form`](./forms/form-deletionMonitorScopeForm.form) — Deletion & Removal Alert Scope (Flowable Design 3110 JSON)
- [`forms/form-stewardDeletionAckForm.form`](./forms/form-stewardDeletionAckForm.form) — Steward Deletion / Removal Verification (Flowable Design 3110 JSON)
- [`scripts/detect_deletions.groovy`](./scripts/detect_deletions.groovy) — Query DELETE activities & removals
- [`scripts/mail_steward_alert.groovy`](./scripts/mail_steward_alert.groovy) — Email Data Steward immediately
- [`scripts/open_incident_issue.groovy`](./scripts/open_incident_issue.groovy) — Log Critical governance issue
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| No deletions detected | `end_no_deletions` | `end_no_deletions` | PASS | `start_deletion_alert` -> `detect_deletions` -> `gw_deletion_found` -> `end_no_deletions` |
| Unauthorized removal triggers Critical issue | `end_incident_logged` | `end_incident_logged` | PASS | `start_deletion_alert` -> `detect_deletions` -> `gw_deletion_found` -> `mail_steward_alert` -> `steward_verify_deletion` -> `gw_deletion_authorized` -> `open_incident_issue` -> `end_incident_logged` |
| Authorized deletion acknowledged | `end_acknowledged` | `end_acknowledged` | PASS | `start_deletion_alert` -> `detect_deletions` -> `gw_deletion_found` -> `mail_steward_alert` -> `steward_verify_deletion` -> `gw_deletion_authorized` -> `end_acknowledged` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/05_deletion_and_removal_steward_alert/deletionAndRemovalStewardAlert.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/05_deletion_and_removal_steward_alert/deletionAndRemovalStewardAlert.zip" \
  -F "fileName=deletionAndRemovalStewardAlert.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/05_deletion_and_removal_steward_alert/deletionAndRemovalStewardAlert.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
