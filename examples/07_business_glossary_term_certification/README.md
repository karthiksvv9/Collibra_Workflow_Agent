# 07. Business Glossary Term Certification

- **Category:** Business Glossary
- **Process ID:** `businessGlossaryTermCertification`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`businessGlossaryTermCertification.zip`](./businessGlossaryTermCertification.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 2 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Checks Business Term attribute completeness, loops back to the author if incomplete, invokes Collibra's votingSubProcess for multi-steward voting, and stamps Approved status + audit comment.

## Collibra API v2 Bindings Used

`attributeApi`, `assetApi`, `commentApi`, `votingSubProcess`

## Swimlanes & Workflow Structure

- **Lanes:** Term Author, Business Steward, Collibra Automation
- **User Tasks (1):** `author_rework` (Author completes definition)
- **Groovy Script Tasks (2):** `check_term_completeness` (Check definition completeness), `certify_term` (Set Approved status & log audit)
- **Sub-Workflow Calls (1):** `call_voting` -> `votingSubProcess`
- **End Events (2):** `end_certified` (Term certified), `end_not_approved` (Certification rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `approvedStatusId` | Approved Status UUID | `string` | `00000000-0000-0000-0000-000000005009` | No |
| `stewardUserExpression` | Voter Expression | `string` | `{role(Business Steward)}` | No |

## Package Contents

- [`businessGlossaryTermCertification.zip`](./businessGlossaryTermCertification.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`businessGlossaryTermCertification.bpmn`](./businessGlossaryTermCertification.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`businessGlossaryTermCertification.app`](./businessGlossaryTermCertification.app) — Collibra Flowable Design app manifest
- [`forms/form-termCertIntakeForm.form`](./forms/form-termCertIntakeForm.form) — Submit Business Term for Certification (Flowable Design 3110 JSON)
- [`forms/form-termReworkForm.form`](./forms/form-termReworkForm.form) — Fix Missing Term Attributes (Flowable Design 3110 JSON)
- [`scripts/check_term_completeness.groovy`](./scripts/check_term_completeness.groovy) — Check definition completeness
- [`scripts/certify_term.groovy`](./scripts/certify_term.groovy) — Set Approved status & log audit
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Complete term approved by vote | `end_certified` | `end_certified` | PASS | `start_term_cert` -> `check_term_completeness` -> `gw_complete` -> `call_voting` -> `gw_voted` -> `certify_term` -> `end_certified` |
| Vote rejected | `end_not_approved` | `end_not_approved` | PASS | `start_term_cert` -> `check_term_completeness` -> `gw_complete` -> `call_voting` -> `gw_voted` -> `end_not_approved` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/07_business_glossary_term_certification/businessGlossaryTermCertification.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/07_business_glossary_term_certification/businessGlossaryTermCertification.zip" \
  -F "fileName=businessGlossaryTermCertification.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/07_business_glossary_term_certification/businessGlossaryTermCertification.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
