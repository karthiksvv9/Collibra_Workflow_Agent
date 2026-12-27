# 11. Data Sharing Agreement (DSA) Approval

- **Category:** Legal & Compliance
- **Process ID:** `dataSharingAgreementApproval`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`dataSharingAgreementApproval.zip`](./dataSharingAgreementApproval.zip)
- **Collibra Upload-Ready:** `YES` (3 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Routes Data Sharing Agreement requests through Legal & Privacy and Data Owner approvals, then creates the DSA asset, records mandatory clauses, and creates the governance relation.

## Collibra API v2 Bindings Used

`assetApi`, `attributeApi`, `relationApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Data Consumer, Legal & Privacy, Data Owner, Collibra Automation
- **User Tasks (2):** `legal_review` (Legal & privacy review), `owner_review` (Data owner sign-off)
- **Groovy Script Tasks (1):** `create_dsa_asset` (Create DSA asset & relation)
- **End Events (2):** `end_dsa_active` (DSA active), `end_dsa_rejected` (DSA rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `dsaDomainId` | DSA Domain UUID | `string` | `00000000-0000-0000-0000-000000006010` | No |
| `dsaAssetTypeId` | DSA Asset Type UUID | `string` | `00000000-0000-0000-0000-000000031101` | No |
| `governsRelationTypeId` | Governs Relation Type UUID | `string` | `00000000-0000-0000-0000-000000007004` | No |
| `clausesAttributeTypeId` | Clauses Attribute Type UUID | `string` | `00000000-0000-0000-0000-000000003116` | No |
| `legalUserExpression` | Legal Reviewer Expression | `string` | `{role(Privacy Steward)}` | No |
| `ownerUserExpression` | Data Owner Expression | `string` | `{role(Owner)}` | No |

## Package Contents

- [`dataSharingAgreementApproval.zip`](./dataSharingAgreementApproval.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`dataSharingAgreementApproval.bpmn`](./dataSharingAgreementApproval.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`dataSharingAgreementApproval.app`](./dataSharingAgreementApproval.app) — Collibra Flowable Design app manifest
- [`forms/form-dsaIntakeForm.form`](./forms/form-dsaIntakeForm.form) — Data Sharing Agreement Request (Flowable Design 3110 JSON)
- [`forms/form-dsaLegalReviewForm.form`](./forms/form-dsaLegalReviewForm.form) — Legal & Privacy DSA Review (Flowable Design 3110 JSON)
- [`forms/form-dsaOwnerApprovalForm.form`](./forms/form-dsaOwnerApprovalForm.form) — Data Owner Final DSA Sign-Off (Flowable Design 3110 JSON)
- [`scripts/create_dsa_asset.groovy`](./scripts/create_dsa_asset.groovy) — Create DSA asset & relation
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Legal & Owner approve DSA | `end_dsa_active` | `end_dsa_active` | PASS | `start_dsa` -> `legal_review` -> `gw_legal` -> `owner_review` -> `gw_owner` -> `create_dsa_asset` -> `end_dsa_active` |
| Legal rejects DSA | `end_dsa_rejected` | `end_dsa_rejected` | PASS | `start_dsa` -> `legal_review` -> `gw_legal` -> `end_dsa_rejected` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/11_data_sharing_agreement_approval/dataSharingAgreementApproval.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/11_data_sharing_agreement_approval/dataSharingAgreementApproval.zip" \
  -F "fileName=dataSharingAgreementApproval.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/11_data_sharing_agreement_approval/dataSharingAgreementApproval.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
