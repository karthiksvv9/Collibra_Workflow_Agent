# 17. Duplicate Asset Detection & Consolidation

- **Category:** Catalog Hygiene
- **Process ID:** `duplicateAssetDetectionMerge`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`duplicateAssetDetectionMerge.zip`](./duplicateAssetDetectionMerge.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Searches for duplicate assets via AssetApi.findAssets (MatchMode.ANYWHERE), confirms canonical survivor with the Business Owner, links survivor to duplicate, and sets the duplicate to Obsolete.

## Collibra API v2 Bindings Used

`assetApi`, `relationApi`, `commentApi`

## Swimlanes & Workflow Structure

- **Lanes:** Catalog Steward, Business Owner, Collibra Automation
- **User Tasks (1):** `confirm_merge` (Owner confirms survivor asset)
- **Groovy Script Tasks (2):** `find_dups` (Search matching assets), `apply_merge` (Link survivor & mark duplicate Obsolete)
- **End Events (3):** `end_unique` (No duplicates), `end_distinct` (Confirmed distinct), `end_merged` (Duplicate consolidated)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `replacesRelationTypeId` | Replaces Relation Type UUID | `string` | `00000000-0000-0000-0000-000000007004` | No |
| `obsoleteStatusId` | Obsolete Status UUID | `string` | `00000000-0000-0000-0000-000000005011` | No |
| `ownerUserExpression` | Business Owner Expression | `string` | `{role(Owner)}` | No |

## Package Contents

- [`duplicateAssetDetectionMerge.zip`](./duplicateAssetDetectionMerge.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`duplicateAssetDetectionMerge.bpmn`](./duplicateAssetDetectionMerge.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`duplicateAssetDetectionMerge.app`](./duplicateAssetDetectionMerge.app) — Collibra Flowable Design app manifest
- [`forms/form-duplicateSearchForm.form`](./forms/form-duplicateSearchForm.form) — Search Potential Duplicate Assets (Flowable Design 3110 JSON)
- [`forms/form-duplicateMergeDecisionForm.form`](./forms/form-duplicateMergeDecisionForm.form) — Confirm Canonical Asset & Merge (Flowable Design 3110 JSON)
- [`scripts/find_dups.groovy`](./scripts/find_dups.groovy) — Search matching assets
- [`scripts/apply_merge.groovy`](./scripts/apply_merge.groovy) — Link survivor & mark duplicate Obsolete
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Unique asset | `end_unique` | `end_unique` | PASS | `start_dup` -> `find_dups` -> `gw_dups` -> `end_unique` |
| Duplicate consolidated | `end_merged` | `end_merged` | PASS | `start_dup` -> `find_dups` -> `gw_dups` -> `confirm_merge` -> `gw_merge` -> `apply_merge` -> `end_merged` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/17_duplicate_asset_detection_and_merge/duplicateAssetDetectionMerge.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/17_duplicate_asset_detection_and_merge/duplicateAssetDetectionMerge.zip" \
  -F "fileName=duplicateAssetDetectionMerge.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/17_duplicate_asset_detection_and_merge/duplicateAssetDetectionMerge.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
