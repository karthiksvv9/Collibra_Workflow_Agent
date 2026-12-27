# 09. Asset Retirement & Lineage Impact Governance

- **Category:** Lifecycle Governance
- **Process ID:** `assetRetirementAndDeprecation`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`assetRetirementAndDeprecation.zip`](./assetRetirementAndDeprecation.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Inspects upstream and downstream relations via RelationApi before deprecating an asset, requires Data Owner impact sign-off, and updates status to Obsolete with audit commentary.

## Collibra API v2 Bindings Used

`relationApi`, `assetApi`, `commentApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Requester, Data Owner, Collibra Automation
- **User Tasks (1):** `owner_signoff` (Owner reviews impact & approves)
- **Groovy Script Tasks (2):** `scan_impact` (Check downstream relations), `apply_retirement` (Set Obsolete status & log comment)
- **End Events (2):** `end_retired` (Asset retired), `end_kept_active` (Kept active)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `obsoleteStatusId` | Obsolete Status UUID | `string` | `00000000-0000-0000-0000-000000005011` | No |
| `ownerUserExpression` | Data Owner Expression | `string` | `{role(Owner)}` | No |

## Package Contents

- [`assetRetirementAndDeprecation.zip`](./assetRetirementAndDeprecation.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`assetRetirementAndDeprecation.bpmn`](./assetRetirementAndDeprecation.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`assetRetirementAndDeprecation.app`](./assetRetirementAndDeprecation.app) — Collibra Flowable Design app manifest
- [`forms/form-retirementRequestForm.form`](./forms/form-retirementRequestForm.form) — Request Asset Retirement (Flowable Design 3110 JSON)
- [`forms/form-retirementImpactApprovalForm.form`](./forms/form-retirementImpactApprovalForm.form) — Downstream Impact & Retirement Approval (Flowable Design 3110 JSON)
- [`scripts/scan_impact.groovy`](./scripts/scan_impact.groovy) — Check downstream relations
- [`scripts/apply_retirement.groovy`](./scripts/apply_retirement.groovy) — Set Obsolete status & log comment
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Retirement approved | `end_retired` | `end_retired` | PASS | `start_retire` -> `scan_impact` -> `owner_signoff` -> `gw_retire_ok` -> `apply_retirement` -> `end_retired` |
| Retirement rejected | `end_kept_active` | `end_kept_active` | PASS | `start_retire` -> `scan_impact` -> `owner_signoff` -> `gw_retire_ok` -> `end_kept_active` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/09_asset_retirement_and_deprecation/assetRetirementAndDeprecation.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/09_asset_retirement_and_deprecation/assetRetirementAndDeprecation.zip" \
  -F "fileName=assetRetirementAndDeprecation.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/09_asset_retirement_and_deprecation/assetRetirementAndDeprecation.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
