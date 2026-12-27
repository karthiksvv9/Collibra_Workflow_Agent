# 10. Orphaned Asset Owner Discovery & Assignment

- **Category:** Stewardship
- **Process ID:** `orphanedAssetOwnerAssignment`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`orphanedAssetOwnerAssignment.zip`](./orphanedAssetOwnerAssignment.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Scans a domain for assets with no direct Owner responsibility via AssetApi + ResponsibilityApi, routes the list to the Community Manager, and bulk-assigns the chosen active owner.

## Collibra API v2 Bindings Used

`assetApi`, `responsibilityApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Catalog Admin, Community Manager, Collibra Automation
- **User Tasks (1):** `select_owner` (Community manager assigns owner)
- **Groovy Script Tasks (2):** `scan_orphans` (Find assets without direct owner), `apply_owner` (Assign Owner responsibilities)
- **End Events (2):** `end_no_orphans` (All assets owned), `end_assigned` (Owners assigned)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `communityManagerExpression` | Community Manager Expression | `string` | `{role(Community Manager)}` | No |

## Package Contents

- [`orphanedAssetOwnerAssignment.zip`](./orphanedAssetOwnerAssignment.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`orphanedAssetOwnerAssignment.bpmn`](./orphanedAssetOwnerAssignment.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`orphanedAssetOwnerAssignment.app`](./orphanedAssetOwnerAssignment.app) — Collibra Flowable Design app manifest
- [`forms/form-orphanScanForm.form`](./forms/form-orphanScanForm.form) — Orphaned Asset Scan (Flowable Design 3110 JSON)
- [`forms/form-assignOrphanOwnerForm.form`](./forms/form-assignOrphanOwnerForm.form) — Assign Owner to Orphaned Assets (Flowable Design 3110 JSON)
- [`scripts/scan_orphans.groovy`](./scripts/scan_orphans.groovy) — Find assets without direct owner
- [`scripts/apply_owner.groovy`](./scripts/apply_owner.groovy) — Assign Owner responsibilities
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| All assets already owned | `end_no_orphans` | `end_no_orphans` | PASS | `start_orphan` -> `scan_orphans` -> `gw_orphans` -> `end_no_orphans` |
| Orphaned assets assigned owner | `end_assigned` | `end_assigned` | PASS | `start_orphan` -> `scan_orphans` -> `gw_orphans` -> `select_owner` -> `apply_owner` -> `end_assigned` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/10_orphaned_asset_owner_assignment/orphanedAssetOwnerAssignment.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/10_orphaned_asset_owner_assignment/orphanedAssetOwnerAssignment.zip" \
  -F "fileName=orphanedAssetOwnerAssignment.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/10_orphaned_asset_owner_assignment/orphanedAssetOwnerAssignment.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
