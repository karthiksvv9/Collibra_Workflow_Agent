# 01. Ineffective Responsibility Remediation

- **Category:** Stewardship
- **Process ID:** `ineffectiveResponsibilityRemediation`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`ineffectiveResponsibilityRemediation.zip`](./ineffectiveResponsibilityRemediation.zip)
- **Collibra Upload-Ready:** `YES` (5 forms, 6 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Scans asset, domain, or community responsibilities via ResponsibilityApi and UserApi to detect disabled/deactivated users, empty user groups, or missing mandatory roles; routes to Data Governance Steward for validated replacement owner acceptance, removal, or escalation via escalationProcess; remediates via ResponsibilityApi and logs an audit comment via CommentApi.

## Collibra API v2 Bindings Used

`responsibilityApi`, `userApi`, `commentApi`, `mail`, `users`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Initiator / Governance Admin, Data Governance Steward, Proposed New Owner, Escalation / Community Manager, Collibra Automation
- **User Tasks (4):** `steward_review_remediation` (Steward review & remediation decision), `proposed_owner_accept` (Proposed owner acceptance), `community_manager_override` (Community manager override decision), `technical_remediation` (Technical steward remediation)
- **Groovy Script Tasks (6):** `scan_ineffective_responsibilities` (Scan ineffective responsibilities), `log_no_action_audit` (Log effective audit and notify), `prepare_owner_acceptance` (Validate proposed owner), `reassign_responsibility` (Assign new owner & remove ineffective), `remove_ineffective_responsibilities` (Remove ineffective responsibilities), `record_audit_and_notify` (Record audit comment & notify)
- **Sub-Workflow Calls (1):** `call_escalation_workflow` -> `escalationProcess`
- **End Events (3):** `end_all_effective` (All responsibilities effective), `end_remediated` (Ineffective responsibility remediated), `end_dismissed` (Dismissed / no change)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `mandatoryRoleId` | Mandatory Governance Role UUID | `string` | `00000000-0000-0000-0000-000000005040` | No |
| `includeInherited` | Include Inherited Responsibilities | `string` | `true` | No |
| `targetResourceTypeName` | Target Resource Type (Asset, Domain, Community) | `string` | `Asset` | No |
| `stewardUserExpression` | Data Steward Candidate Expression | `string` | `{role(Data Steward)}` | No |
| `communityManagerUserExpression` | Community Manager Candidate Expression | `string` | `{role(Community Manager)}` | No |
| `technicalStewardUserExpression` | Technical Steward Candidate Expression | `string` | `{role(Technical Steward)}` | No |

## Package Contents

- [`ineffectiveResponsibilityRemediation.zip`](./ineffectiveResponsibilityRemediation.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`ineffectiveResponsibilityRemediation.bpmn`](./ineffectiveResponsibilityRemediation.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`ineffectiveResponsibilityRemediation.app`](./ineffectiveResponsibilityRemediation.app) — Collibra Flowable Design app manifest
- [`forms/form-ineffectiveResponsibilityIntakeForm.form`](./forms/form-ineffectiveResponsibilityIntakeForm.form) — Ineffective Responsibility Audit Intake (Flowable Design 3110 JSON)
- [`forms/form-ineffectiveStewardReviewForm.form`](./forms/form-ineffectiveStewardReviewForm.form) — Ineffective Responsibility Steward Review (Flowable Design 3110 JSON)
- [`forms/form-ownerAcceptanceForm.form`](./forms/form-ownerAcceptanceForm.form) — Proposed Owner Responsibility Acceptance (Flowable Design 3110 JSON)
- [`forms/form-communityManagerDecisionForm.form`](./forms/form-communityManagerDecisionForm.form) — Community Manager Escalation Override (Flowable Design 3110 JSON)
- [`forms/form-technicalRemediationForm.form`](./forms/form-technicalRemediationForm.form) — Technical Steward API Remediation (Flowable Design 3110 JSON)
- [`scripts/scan_ineffective_responsibilities.groovy`](./scripts/scan_ineffective_responsibilities.groovy) — Scan ineffective responsibilities
- [`scripts/log_no_action_audit.groovy`](./scripts/log_no_action_audit.groovy) — Log effective audit and notify
- [`scripts/prepare_owner_acceptance.groovy`](./scripts/prepare_owner_acceptance.groovy) — Validate proposed owner
- [`scripts/reassign_responsibility.groovy`](./scripts/reassign_responsibility.groovy) — Assign new owner & remove ineffective
- [`scripts/remove_ineffective_responsibilities.groovy`](./scripts/remove_ineffective_responsibilities.groovy) — Remove ineffective responsibilities
- [`scripts/record_audit_and_notify.groovy`](./scripts/record_audit_and_notify.groovy) — Record audit comment & notify
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| All responsibilities effective | `end_all_effective` | `end_all_effective` | PASS | `start_ineffective_check` -> `scan_ineffective_responsibilities` -> `gw_ineffective_found` -> `log_no_action_audit` -> `end_all_effective` |
| Reassign disabled owner to active replacement | `end_remediated` | `end_remediated` | PASS | `start_ineffective_check` -> `scan_ineffective_responsibilities` -> `gw_ineffective_found` -> `steward_review_remediation` -> `gw_remediation_action` -> `prepare_owner_acceptance` -> `gw_proposed_owner_valid` -> `proposed_owner_accept` -> `gw_owner_accepted` -> `reassign_responsibility` -> `gw_api_remediation_ok` -> `record_audit_and_notify` -> `end_remediated` |
| Escalate to Community Manager and remove ineffective record | `end_remediated` | `end_remediated` | PASS | `start_ineffective_check` -> `scan_ineffective_responsibilities` -> `gw_ineffective_found` -> `steward_review_remediation` -> `gw_remediation_action` -> `call_escalation_workflow` -> `community_manager_override` -> `gw_manager_decision` -> `remove_ineffective_responsibilities` -> `gw_api_remediation_ok` -> `record_audit_and_notify` -> `end_remediated` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/01_ineffective_responsibility_remediation/ineffectiveResponsibilityRemediation.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/01_ineffective_responsibility_remediation/ineffectiveResponsibilityRemediation.zip" \
  -F "fileName=ineffectiveResponsibilityRemediation.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/01_ineffective_responsibility_remediation/ineffectiveResponsibilityRemediation.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
