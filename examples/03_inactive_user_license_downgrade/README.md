# 03. Rarely Visiting User License Downgrade

- **Category:** License Optimization
- **Process ID:** `inactiveUserLicenseDowngrade`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`inactiveUserLicenseDowngrade.zip`](./inactiveUserLicenseDowngrade.zip)
- **Collibra Upload-Ready:** `YES` (3 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Queries ActivityStreamApi for AUTHOR users with fewer than N actions over the last 60 days, prompts the user to confirm license need, allows admin exemption review, and automatically downgrades unused AUTHOR licenses to CONSUMER (or disables dormant users).

## Collibra API v2 Bindings Used

`userApi`, `activityStreamApi`, `mail`, `users`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** License Administrator, Inactive User, User Manager / Steward, Collibra Automation
- **User Tasks (2):** `confirm_with_user` (User confirms license need), `admin_approval` (License admin reviews justification)
- **Groovy Script Tasks (2):** `scan_rarely_visiting` (Find rarely visiting AUTHOR users), `execute_downgrade` (Downgrade to CONSUMER / disable)
- **End Events (3):** `end_no_inactive` (All users active), `end_exempted` (Exemption granted), `end_downgraded` (License downgraded)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `inactivityThresholdDays` | Inactivity Window Days | `string` | `60` | No |
| `minActivitiesRequired` | Minimum Activities Threshold | `string` | `3` | No |
| `licenseAdminUserExpression` | License Admin Candidate Expression | `string` | `{role(Sysadmin)}` | No |

## Package Contents

- [`inactiveUserLicenseDowngrade.zip`](./inactiveUserLicenseDowngrade.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`inactiveUserLicenseDowngrade.bpmn`](./inactiveUserLicenseDowngrade.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`inactiveUserLicenseDowngrade.app`](./inactiveUserLicenseDowngrade.app) — Collibra Flowable Design app manifest
- [`forms/form-inactiveLicenseScanForm.form`](./forms/form-inactiveLicenseScanForm.form) — Inactive User License Scan Config (Flowable Design 3110 JSON)
- [`forms/form-userRetainLicenseForm.form`](./forms/form-userRetainLicenseForm.form) — Confirm Active Author License Need (Flowable Design 3110 JSON)
- [`forms/form-licenseAdminApprovalForm.form`](./forms/form-licenseAdminApprovalForm.form) — License Downgrade Final Approval (Flowable Design 3110 JSON)
- [`scripts/scan_rarely_visiting.groovy`](./scripts/scan_rarely_visiting.groovy) — Find rarely visiting AUTHOR users
- [`scripts/execute_downgrade.groovy`](./scripts/execute_downgrade.groovy) — Downgrade to CONSUMER / disable
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| No inactive users | `end_no_inactive` | `end_no_inactive` | PASS | `start_inactive_scan` -> `scan_rarely_visiting` -> `gw_candidates_found` -> `end_no_inactive` |
| User accepts downgrade directly | `end_downgraded` | `end_downgraded` | PASS | `start_inactive_scan` -> `scan_rarely_visiting` -> `gw_candidates_found` -> `confirm_with_user` -> `gw_user_choice` -> `execute_downgrade` -> `end_downgraded` |
| User requests retention and admin grants exemption | `end_exempted` | `end_exempted` | PASS | `start_inactive_scan` -> `scan_rarely_visiting` -> `gw_candidates_found` -> `confirm_with_user` -> `gw_user_choice` -> `admin_approval` -> `gw_admin_decision` -> `end_exempted` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/03_inactive_user_license_downgrade/inactiveUserLicenseDowngrade.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/03_inactive_user_license_downgrade/inactiveUserLicenseDowngrade.zip" \
  -F "fileName=inactiveUserLicenseDowngrade.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/03_inactive_user_license_downgrade/inactiveUserLicenseDowngrade.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
