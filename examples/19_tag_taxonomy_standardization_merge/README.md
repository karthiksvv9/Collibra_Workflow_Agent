# 19. Tag Taxonomy Standardization & Merge

- **Category:** Catalog Hygiene
- **Process ID:** `tagTaxonomyStandardizationMerge`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`tagTaxonomyStandardizationMerge.zip`](./tagTaxonomyStandardizationMerge.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Eliminates tag sprawl by routing synonym tag consolidation requests to a Taxonomy Steward and executing TagApi.mergeTags upon approval.

## Collibra API v2 Bindings Used

`tagApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Catalog User, Taxonomy Steward, Collibra Automation
- **User Tasks (1):** `steward_review_tag` (Taxonomy steward reviews merge)
- **Groovy Script Tasks (1):** `execute_tag_merge` (Merge tags via TagApi)
- **End Events (2):** `end_tag_merged` (Tags standardized), `end_tag_rejected` (Merge rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `taxonomyStewardExpression` | Taxonomy Steward Expression | `string` | `{role(Data Steward)}` | No |

## Package Contents

- [`tagTaxonomyStandardizationMerge.zip`](./tagTaxonomyStandardizationMerge.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`tagTaxonomyStandardizationMerge.bpmn`](./tagTaxonomyStandardizationMerge.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`tagTaxonomyStandardizationMerge.app`](./tagTaxonomyStandardizationMerge.app) — Collibra Flowable Design app manifest
- [`forms/form-tagMergeProposalForm.form`](./forms/form-tagMergeProposalForm.form) — Propose Tag Merge / Standardization (Flowable Design 3110 JSON)
- [`forms/form-taxonomyStewardReviewForm.form`](./forms/form-taxonomyStewardReviewForm.form) — Taxonomy Steward Tag Approval (Flowable Design 3110 JSON)
- [`scripts/execute_tag_merge.groovy`](./scripts/execute_tag_merge.groovy) — Merge tags via TagApi
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Tags merged | `end_tag_merged` | `end_tag_merged` | PASS | `start_tag` -> `steward_review_tag` -> `gw_tag_ok` -> `execute_tag_merge` -> `end_tag_merged` |
| Tag merge rejected | `end_tag_rejected` | `end_tag_rejected` | PASS | `start_tag` -> `steward_review_tag` -> `gw_tag_ok` -> `end_tag_rejected` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/19_tag_taxonomy_standardization_merge/tagTaxonomyStandardizationMerge.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/19_tag_taxonomy_standardization_merge/tagTaxonomyStandardizationMerge.zip" \
  -F "fileName=tagTaxonomyStandardizationMerge.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/19_tag_taxonomy_standardization_merge/tagTaxonomyStandardizationMerge.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
