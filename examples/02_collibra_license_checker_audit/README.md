# 02. Collibra License Checker & Compliance Audit

- **Category:** License Governance
- **Process ID:** `collibraLicenseCheckerAudit`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`collibraLicenseCheckerAudit.zip`](./collibraLicenseCheckerAudit.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 3 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Checks all active users' effective vs required license types (AUTHOR vs CONSUMER) against seat quotas, flags over-licensed accounts, and lets License Owners approve bulk right-sizing or notification.

## Collibra API v2 Bindings Used

`userApi`, `mail`, `users`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Platform Admin, License Governance Owner, Collibra Automation
- **User Tasks (1):** `review_licenses` (Review license findings)
- **Groovy Script Tasks (3):** `scan_licenses` (Check effective vs required licenses), `apply_rightsize` (Downgrade over-licensed to CONSUMER), `notify_license_report` (Send license compliance report)
- **End Events (2):** `end_license_compliant` (Licenses compliant), `end_license_remediated` (Audit & optimization complete)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `authorSeatQuota` | Author License Seat Quota | `string` | `100` | No |
| `utilizationWarnPct` | Utilization Warning Percent | `string` | `85` | No |
| `licenseOwnerUserExpression` | License Owner Expression | `string` | `{role(Sysadmin)}` | No |

## Package Contents

- [`collibraLicenseCheckerAudit.zip`](./collibraLicenseCheckerAudit.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`collibraLicenseCheckerAudit.bpmn`](./collibraLicenseCheckerAudit.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`collibraLicenseCheckerAudit.app`](./collibraLicenseCheckerAudit.app) — Collibra Flowable Design app manifest
- [`forms/form-licenseAuditTriggerForm.form`](./forms/form-licenseAuditTriggerForm.form) — License Audit Scope (Flowable Design 3110 JSON)
- [`forms/form-licenseReviewDecisionForm.form`](./forms/form-licenseReviewDecisionForm.form) — License Optimization Review (Flowable Design 3110 JSON)
- [`scripts/scan_licenses.groovy`](./scripts/scan_licenses.groovy) — Check effective vs required licenses
- [`scripts/apply_rightsize.groovy`](./scripts/apply_rightsize.groovy) — Downgrade over-licensed to CONSUMER
- [`scripts/notify_license_report.groovy`](./scripts/notify_license_report.groovy) — Send license compliance report
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Compliant within quota | `end_license_compliant` | `end_license_compliant` | PASS | `start_license_audit` -> `scan_licenses` -> `gw_license_action` -> `end_license_compliant` |
| Right-size over-licensed users | `end_license_remediated` | `end_license_remediated` | PASS | `start_license_audit` -> `scan_licenses` -> `gw_license_action` -> `review_licenses` -> `gw_license_decision` -> `apply_rightsize` -> `notify_license_report` -> `end_license_remediated` |
| Notify license managers only | `end_license_remediated` | `end_license_remediated` | PASS | `start_license_audit` -> `scan_licenses` -> `gw_license_action` -> `review_licenses` -> `gw_license_decision` -> `notify_license_report` -> `end_license_remediated` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/02_collibra_license_checker_audit/collibraLicenseCheckerAudit.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/02_collibra_license_checker_audit/collibraLicenseCheckerAudit.zip" \
  -F "fileName=collibraLicenseCheckerAudit.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/02_collibra_license_checker_audit/collibraLicenseCheckerAudit.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
