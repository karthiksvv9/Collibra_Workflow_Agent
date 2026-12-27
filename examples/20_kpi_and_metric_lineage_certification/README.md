# 20. Executive KPI & Metric Lineage Certification

- **Category:** Executive Analytics
- **Process ID:** `kpiMetricLineageCertification`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`kpiMetricLineageCertification.zip`](./kpiMetricLineageCertification.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Validates upstream lineage relations on an Executive KPI via RelationApi, routes to Finance/BI Owner for Gold certification, updates status/formula attributes, and records a certification rating via RatingApi.

## Collibra API v2 Bindings Used

`relationApi`, `assetApi`, `attributeApi`, `ratingApi`

## Swimlanes & Workflow Structure

- **Lanes:** BI / Analytics Author, Finance / BI Owner, Collibra Automation
- **User Tasks (1):** `owner_certify_kpi` (Finance/BI owner certifies KPI)
- **Groovy Script Tasks (2):** `verify_kpi_lineage` (Verify upstream lineage relations), `stamp_gold_kpi` (Approve KPI, save formula & rating)
- **End Events (3):** `end_missing_lineage` (Blocked - missing lineage), `end_kpi_certified` (Gold KPI certified), `end_kpi_rejected` (Certification rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `approvedStatusId` | Approved Status UUID | `string` | `00000000-0000-0000-0000-000000005009` | No |
| `formulaAttributeTypeId` | Formula Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003116` | No |
| `kpiOwnerUserExpression` | Finance/BI Owner Expression | `string` | `{role(Owner)}` | No |

## Package Contents

- [`kpiMetricLineageCertification.zip`](./kpiMetricLineageCertification.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`kpiMetricLineageCertification.bpmn`](./kpiMetricLineageCertification.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`kpiMetricLineageCertification.app`](./kpiMetricLineageCertification.app) — Collibra Flowable Design app manifest
- [`forms/form-kpiCertificationIntakeForm.form`](./forms/form-kpiCertificationIntakeForm.form) — Request Executive KPI Certification (Flowable Design 3110 JSON)
- [`forms/form-kpiOwnerSignoffForm.form`](./forms/form-kpiOwnerSignoffForm.form) — Executive KPI Owner Certification (Flowable Design 3110 JSON)
- [`scripts/verify_kpi_lineage.groovy`](./scripts/verify_kpi_lineage.groovy) — Verify upstream lineage relations
- [`scripts/stamp_gold_kpi.groovy`](./scripts/stamp_gold_kpi.groovy) — Approve KPI, save formula & rating
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Missing lineage blocked | `end_missing_lineage` | `end_missing_lineage` | PASS | `start_kpi` -> `verify_kpi_lineage` -> `gw_lineage_ok` -> `end_missing_lineage` |
| Gold KPI certified | `end_kpi_certified` | `end_kpi_certified` | PASS | `start_kpi` -> `verify_kpi_lineage` -> `gw_lineage_ok` -> `owner_certify_kpi` -> `gw_kpi_ok` -> `stamp_gold_kpi` -> `end_kpi_certified` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/20_kpi_and_metric_lineage_certification/kpiMetricLineageCertification.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/20_kpi_and_metric_lineage_certification/kpiMetricLineageCertification.zip" \
  -F "fileName=kpiMetricLineageCertification.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/20_kpi_and_metric_lineage_certification/kpiMetricLineageCertification.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
