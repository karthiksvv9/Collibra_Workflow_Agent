# 13. Metadata Schema Drift Impact Review

- **Category:** Technical Metadata
- **Process ID:** `metadataSchemaDriftImpactReview`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`metadataSchemaDriftImpactReview.zip`](./metadataSchemaDriftImpactReview.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Assesses downstream lineage impact on breaking schema changes via RelationApi, alerts stewards via Mail bean, and opens Blocking Issues via IssueApi when release impact is unacceptable.

## Collibra API v2 Bindings Used

`relationApi`, `mail`, `users`, `issueApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Ingestion / CI Trigger, Technical Steward, Collibra Automation
- **User Tasks (1):** `steward_drift_review` (Technical steward reviews drift)
- **Groovy Script Tasks (2):** `analyze_drift` (Check downstream lineage & alert), `open_drift_issue` (Open Blocking schema issue)
- **End Events (3):** `end_low_impact` (Additive drift logged), `end_accepted` (Drift accepted), `end_blocked` (Blocker issue created)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `issueTypeId` | Issue Type UUID | `string` | `00000000-0000-0000-0000-000000031001` | No |
| `issueCommunityId` | Issue Community UUID | `string` | `00000000-0000-0000-0000-000000006001` | No |
| `technicalStewardExpression` | Technical Steward Expression | `string` | `{role(Technical Steward)}` | No |

## Package Contents

- [`metadataSchemaDriftImpactReview.zip`](./metadataSchemaDriftImpactReview.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`metadataSchemaDriftImpactReview.bpmn`](./metadataSchemaDriftImpactReview.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`metadataSchemaDriftImpactReview.app`](./metadataSchemaDriftImpactReview.app) — Collibra Flowable Design app manifest
- [`forms/form-schemaDriftEventForm.form`](./forms/form-schemaDriftEventForm.form) — Schema Drift Event (Flowable Design 3110 JSON)
- [`forms/form-driftResolutionForm.form`](./forms/form-driftResolutionForm.form) — Schema Drift Sign-Off (Flowable Design 3110 JSON)
- [`scripts/analyze_drift.groovy`](./scripts/analyze_drift.groovy) — Check downstream lineage & alert
- [`scripts/open_drift_issue.groovy`](./scripts/open_drift_issue.groovy) — Open Blocking schema issue
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Low-impact additive drift | `end_low_impact` | `end_low_impact` | PASS | `start_drift` -> `analyze_drift` -> `gw_drift_review` -> `end_low_impact` |
| Breaking drift opens blocker issue | `end_blocked` | `end_blocked` | PASS | `start_drift` -> `analyze_drift` -> `gw_drift_review` -> `steward_drift_review` -> `gw_drift_decision` -> `open_drift_issue` -> `end_blocked` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/13_metadata_schema_drift_impact_review/metadataSchemaDriftImpactReview.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/13_metadata_schema_drift_impact_review/metadataSchemaDriftImpactReview.zip" \
  -F "fileName=metadataSchemaDriftImpactReview.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/13_metadata_schema_drift_impact_review/metadataSchemaDriftImpactReview.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
