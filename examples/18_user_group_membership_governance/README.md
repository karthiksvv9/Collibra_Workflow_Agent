# 18. User Group Membership Provisioning & Removal

- **Category:** Access & RBAC
- **Process ID:** `userGroupMembershipGovernance`
- **Target Namespace:** `http://www.collibra.com/apiv2` (Collibra API v2)
- **Uploadable Package:** [`userGroupMembershipGovernance.zip`](./userGroupMembershipGovernance.zip)
- **Collibra Upload-Ready:** `YES` (2 forms, 1 Groovy scripts compiled against Collibra 2026.05 API v2 JAR, 0 blocking issues, 0 warnings)

## Business Overview

Manages audited requests to add or remove users from Collibra User Groups with Group Owner approval and automated execution via UserGroupApi.

## Collibra API v2 Bindings Used

`userGroupApi`, `loggerApi`

## Swimlanes & Workflow Structure

- **Lanes:** Requester, Group Owner / Admin, Collibra Automation
- **User Tasks (1):** `owner_approve_group` (Group owner approves request)
- **Groovy Script Tasks (1):** `apply_group_change` (Update Collibra user group)
- **End Events (2):** `end_updated` (Membership updated), `end_rejected` (Request rejected)

## Configuration Variables

| Variable ID | Label | Type | Default | Required |
| --- | --- | --- | --- | --- |
| `groupOwnerUserExpression` | Group Owner Expression | `string` | `{role(Sysadmin)}` | No |

## Package Contents

- [`userGroupMembershipGovernance.zip`](./userGroupMembershipGovernance.zip) — Flat Collibra workflow ZIP ready for direct upload
- [`userGroupMembershipGovernance.bpmn`](./userGroupMembershipGovernance.bpmn) — BPMN 2.0 process definition (`http://www.collibra.com/apiv2`)
- [`userGroupMembershipGovernance.app`](./userGroupMembershipGovernance.app) — Collibra Flowable Design app manifest
- [`forms/form-groupMembershipRequestForm.form`](./forms/form-groupMembershipRequestForm.form) — Collibra User Group Access Request (Flowable Design 3110 JSON)
- [`forms/form-groupOwnerApprovalForm.form`](./forms/form-groupOwnerApprovalForm.form) — Group Owner Approval (Flowable Design 3110 JSON)
- [`scripts/apply_group_change.groovy`](./scripts/apply_group_change.groovy) — Update Collibra user group
- [`readiness-report.json`](./readiness-report.json) — Automated Collibra readiness & Groovy compiler report

## Verified Simulation Paths

| Scenario | Expected End Event | Actual End Event | Status | Path |
| --- | --- | --- | --- | --- |
| Add to group approved | `end_updated` | `end_updated` | PASS | `start_group` -> `owner_approve_group` -> `gw_group_ok` -> `apply_group_change` -> `end_updated` |
| Group request rejected | `end_rejected` | `end_rejected` | PASS | `start_group` -> `owner_approve_group` -> `gw_group_ok` -> `end_rejected` |

## Direct Upload to Collibra

### Option 1 — Collibra Workflow UI
1. Open **Settings -> Workflows -> Definitions** in Collibra.
2. Click **Upload a file** and select `examples/18_user_group_membership_governance/userGroupMembershipGovernance.zip`.
3. Configure any instance-specific UUIDs (role IDs, domain IDs, status IDs, or asset type IDs) under **Configuration Variables**, then enable the workflow.

### Option 2 — Collibra Core REST API v2 (`curl`)
```bash
curl -u "$COLLIBRA_USERNAME:$COLLIBRA_PASSWORD" \
  -X POST "$COLLIBRA_BASE_URL/rest/2.0/workflowDefinitions" \
  -F "file=@examples/18_user_group_membership_governance/userGroupMembershipGovernance.zip" \
  -F "fileName=userGroupMembershipGovernance.zip"
```

### Option 3 — Collibra Workflow Agent Auto-Upload API
```bash
curl -X POST "http://127.0.0.1:8000/api/collibra/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "zipPath": "examples/18_user_group_membership_governance/userGroupMembershipGovernance.zip",
    "autoEnable": true,
    "collibra": {
      "baseUrl": "https://your-tenant.collibra.com",
      "username": "admin",
      "password": "<password>",
      "authType": "basic"
    }
  }'
```
