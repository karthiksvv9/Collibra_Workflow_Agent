# 12. Domain & Sub-Community Onboarding

- **Category:** Operating Model
- **Process ID:** `domainCommunityOnboarding`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`domainCommunityOnboarding.zip`](./domainCommunityOnboarding.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Provisions new Collibra Domains under a parent Community after Governance Architect review and automatically assigns the initial Data Steward responsibility.

## Collibra API v2 Bindings Used

`domainApi`, `responsibilityApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Business Sponsor, Governance Architect, Collibra Automation
- **User Tasks (1):** `architect_review` (Architect validates operating model)
- **Groovy Script Tasks (1):** `provision_domain` (Create Domain & assign steward)
- **End Events (2):** `end_onboarded` (Domain onboarded), `end_rejected` (Request rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `defaultDomainTypeId` | Domain Type UUID | `string` | `00000000-0000-0000-0000-000000030001` | No |
| `stewardRoleId` | Data Steward Role UUID | `string` | `00000000-0000-0000-0000-000000005040` | No |
| `architectUserExpression` | Architect Expression | `string` | `{role(Community Manager)}` | No |

## Package Contents

- [`domainCommunityOnboarding.zip`](./domainCommunityOnboarding.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`domainCommunityOnboarding.bpmn`](./domainCommunityOnboarding.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`domainCommunityOnboarding.app`](./domainCommunityOnboarding.app) — Collibra Flowable Design app manifest
- [`forms/form-domainOnboardForm.form`](./forms/form-domainOnboardForm.form) — New Domain / Community Request (Flowable Design 3110 JSON)
- [`forms/form-architectApproveDomainForm.form`](./forms/form-architectApproveDomainForm.form) — Operating Model Architect Review (Flowable Design 3110 JSON)
- [`scripts/provision_domain.groovy`](./scripts/provision_domain.groovy) — Create Domain & assign steward
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Domain approved & provisioned | `end_onboarded` | `end_onboarded` | PASS | `start_domain` -> `architect_review` -> `gw_arch` -> `provision_domain` -> `end_onboarded` |
| Domain rejected | `end_rejected` | `end_rejected` | PASS | `start_domain` -> `architect_review` -> `gw_arch` -> `end_rejected` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/12_domain_and_community_onboarding/domainCommunityOnboarding.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/12_domain_and_community_onboarding/domainCommunityOnboarding.zip" \
  -F "fileName=domainCommunityOnboarding.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/12_domain_and_community_onboarding/domainCommunityOnboarding.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
