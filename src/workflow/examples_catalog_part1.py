from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.agents.workflow_agent import _ineffective_responsibility_forms, _ineffective_responsibility_scripts
from src.workflow.bpmn import BpmnModel, BpmnNode, BpmnPool, FormPropertyDef, SequenceFlow
from src.workflow.form import FormField, FormModel, FormOutcome
from src.workflow.package import WorkflowPackage


@dataclass(slots=True)
class GovernanceExampleSpec:
    number: int
    slug: str
    category: str
    title: str
    summary: str
    apis_used: list[str]
    package: WorkflowPackage
    simulation_cases: list[dict[str, Any]] = field(default_factory=list)


def _pool(process_id: str, name: str, lanes: list[str], nodes: list[BpmnNode]) -> BpmnPool:
    width = max([n.x for n in nodes] or [1200]) + 280
    height = 100 + max(1, len(lanes)) * 175
    return BpmnPool(id=f"{process_id}_pool", name=name, process_ref=process_id, width=width, height=height)


def build_examples_part1() -> list[GovernanceExampleSpec]:
    return [
        _ex01_ineffective_responsibility(),
        _ex02_license_checker(),
        _ex03_inactive_user_license_downgrade(),
        _ex04_automatic_review_trigger(),
        _ex05_deletion_and_removal_steward_alert(),
        _ex06_pii_sensitive_data_classification(),
        _ex07_business_glossary_term_certification(),
        _ex08_data_quality_breach_issue_triage(),
        _ex09_asset_retirement_and_deprecation(),
        _ex10_orphaned_asset_owner_assignment(),
    ]


def _ex01_ineffective_responsibility() -> GovernanceExampleSpec:
    from src.agents.workflow_agent import CollibraWorkflowAgent

    agent = CollibraWorkflowAgent.__new__(CollibraWorkflowAgent)
    pkg = agent._ineffective_responsibility_design(
        "Create an Ineffective Responsibility Remediation workflow in Collibra.",
        "Official Collibra ResponsibilityApi & UserApi v2 reference.",
    )
    return GovernanceExampleSpec(
        number=1,
        slug="ineffective_responsibility_remediation",
        category="Stewardship",
        title="Ineffective Responsibility Remediation",
        summary=(
            "Scans asset, domain, or community responsibilities via ResponsibilityApi and UserApi to detect "
            "disabled/deactivated users, empty user groups, or missing mandatory roles; routes to Data Governance "
            "Steward for validated replacement owner acceptance, removal, or escalation via escalationProcess; "
            "remediates via ResponsibilityApi and logs an audit comment via CommentApi."
        ),
        apis_used=["responsibilityApi", "userApi", "commentApi", "mail", "users", "loggerApi"],
        package=pkg,
        simulation_cases=[
            {
                "name": "All responsibilities effective",
                "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "targetResourceTypeName": "Asset", "ineffectiveFound": False},
                "expected_end": "end_all_effective",
            },
            {
                "name": "Reassign disabled owner to active replacement",
                "variables": {
                    "assetId": "11111111-1111-1111-1111-111111111111",
                    "targetResourceTypeName": "Asset",
                    "ineffectiveFound": True,
                    "remediationAction": "reassign",
                    "stewardJustification": "Previous owner left company.",
                    "proposedOwnerValid": True,
                    "ownerAcceptanceDecision": "accept",
                    "apiRemediationSucceeded": True,
                },
                "expected_end": "end_remediated",
            },
            {
                "name": "Escalate to Community Manager and remove ineffective record",
                "variables": {
                    "assetId": "11111111-1111-1111-1111-111111111111",
                    "targetResourceTypeName": "Asset",
                    "ineffectiveFound": True,
                    "remediationAction": "escalate",
                    "stewardJustification": "No active steward available.",
                    "managerDecision": "remove_only",
                    "managerNotes": "Authorized cleanup.",
                    "apiRemediationSucceeded": True,
                },
                "expected_end": "end_remediated",
            },
        ],
    )


def _ex02_license_checker() -> GovernanceExampleSpec:
    pid = "collibraLicenseCheckerAudit"
    name = "Collibra License Checker & Compliance Audit"
    lanes = ["Platform Admin", "License Governance Owner", "Collibra Automation"]
    forms = [
        FormModel(
            key="licenseAuditTriggerForm",
            name="License Audit Scope",
            description="Configure scope and threshold for Collibra Author/Consumer license utilization check.",
            fields=[
                FormField("departmentFilter", "Department Filter (leave blank for all)", "string", False),
                FormField("authorSeatQuota", "Licensed Author Seat Quota", "integer", True, default="100"),
                FormField("utilizationWarnPct", "Warning Threshold (%)", "integer", True, default="85"),
            ],
            outcomes=[FormOutcome("Run License Audit", "run_audit", primary=True)],
        ),
        FormModel(
            key="licenseReviewDecisionForm",
            name="License Optimization Review",
            description="Review users whose effective AUTHOR license exceeds their required CONSUMER license.",
            fields=[
                FormField("licenseAuditSummary", "Audit Summary", "multilineText", False, writable=False),
                FormField("overLicensedUsersCsv", "Over-Licensed Users (AUTHOR -> CONSUMER candidates)", "multilineText", False, writable=False),
                FormField(
                    "licenseDecision",
                    "Governance Action",
                    "dropdown",
                    True,
                    values=[
                        {"id": "apply_rightsize", "name": "Right-size Over-Licensed Users to CONSUMER"},
                        {"id": "notify_only", "name": "Notify License Managers Only"},
                    ],
                ),
                FormField("adminApprovalNotes", "Approval Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Decision", "submit", primary=True)],
        ),
    ]
    scan_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.user.FindUsersRequest
import com.collibra.dgc.core.api.model.user.LicenseType

String dept = (execution.getVariable("departmentFilter") ?: "") as String
int quota = Integer.parseInt((execution.getVariable("authorSeatQuota") ?: "100").toString())
int warnPct = Integer.parseInt((execution.getVariable("utilizationWarnPct") ?: "85").toString())

def reqBuilder = FindUsersRequest.builder().includeDisabled(false).limit(1000)
if (dept.trim()) {
    reqBuilder.department(dept.trim())
}
def activeUsers = userApi.findUsers(reqBuilder.build()).getResults() ?: []
int authorCount = 0
int consumerCount = 0
def overLicensedIds = []
def overLicensedNames = []

activeUsers.each { u ->
    def effective = userApi.getUserEffectiveLicenseType(u.getId())
    def required = userApi.getUserRequiredLicenseType(u.getId())
    if (effective == LicenseType.AUTHOR) {
        authorCount++
        if (required == LicenseType.CONSUMER) {
            overLicensedIds.add(u.getId().toString())
            overLicensedNames.add((u.getUserName() ?: u.getId().toString()) + " (" + (u.getEmailAddress() ?: "no-email") + ")")
        }
    } else {
        consumerCount++
    }
}

int utilizationPct = quota > 0 ? (int) Math.round((authorCount * 100.0d) / quota) : 0
boolean actionRequired = !overLicensedIds.isEmpty() || utilizationPct >= warnPct
String summary = "Active users=" + activeUsers.size() + ", AUTHOR=" + authorCount + "/" + quota + " (" + utilizationPct + "%), CONSUMER=" + consumerCount + ", over-licensed AUTHOR candidates=" + overLicensedIds.size()

execution.setVariable("activeUserCount", activeUsers.size())
execution.setVariable("authorCount", authorCount)
execution.setVariable("consumerCount", consumerCount)
execution.setVariable("authorUtilizationPct", utilizationPct)
execution.setVariable("overLicensedUserIds", overLicensedIds.join(","))
execution.setVariable("overLicensedUsersCsv", overLicensedNames.join("; "))
execution.setVariable("licenseAuditSummary", summary)
execution.setVariable("licenseActionRequired", actionRequired)
loggerApi.info("License Checker Audit: " + summary)
"""
    rightsize_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.user.ChangeUserRequest
import com.collibra.dgc.core.api.model.user.LicenseType

String idsCsv = (execution.getVariable("overLicensedUserIds") ?: "") as String
int updated = 0
def errors = []
idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.each { uid ->
    try {
        userApi.changeUser(ChangeUserRequest.builder()
            .id(string2Uuid(uid))
            .licenseType(LicenseType.CONSUMER)
            .build())
        updated++
    } catch (Exception ex) {
        errors.add(uid + ": " + ex.getMessage())
    }
}
execution.setVariable("rightsizedCount", updated)
execution.setVariable("rightsizeErrors", errors.join("; "))
execution.setVariable("licenseAuditOutcome", "rightsized")
loggerApi.info("Rightsized " + updated + " Collibra users to CONSUMER license.")
"""
    notify_script = """// #importFile NONE
String summary = (execution.getVariable("licenseAuditSummary") ?: "License audit completed.") as String
String expr = (execution.getVariable("licenseOwnerUserExpression") ?: "{role(Sysadmin)}") as String
def recipients = users.getUserIds(expr)
if (recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
}
execution.setVariable("licenseNotificationSent", true)
loggerApi.info("Sent license audit notification: " + summary)
"""
    nodes = [
        BpmnNode(
            "start_license_audit",
            "startEvent",
            "Start license audit",
            "Platform Admin",
            form_key="licenseAuditTriggerForm",
            form_properties=[
                FormPropertyDef("authorSeatQuota", "Author License Seat Quota", "string", "100", readable=False),
                FormPropertyDef("utilizationWarnPct", "Utilization Warning Percent", "string", "85", readable=False),
                FormPropertyDef("licenseOwnerUserExpression", "License Owner Expression", "string", "{role(Sysadmin)}", readable=False),
            ],
            x=90,
            y=105,
        ),
        BpmnNode("scan_licenses", "scriptTask", "Check effective vs required licenses", "Collibra Automation", script=scan_script, x=250, y=450),
        BpmnNode("gw_license_action", "exclusiveGateway", "Over-licensed or near quota?", "Collibra Automation", x=480, y=465),
        BpmnNode("review_licenses", "userTask", "Review license findings", "License Governance Owner", form_key="licenseReviewDecisionForm", candidate_users="${licenseOwnerUserExpression}", x=650, y=280),
        BpmnNode("gw_license_decision", "exclusiveGateway", "Apply right-sizing?", "License Governance Owner", x=870, y=295),
        BpmnNode("apply_rightsize", "scriptTask", "Downgrade over-licensed to CONSUMER", "Collibra Automation", script=rightsize_script, x=1040, y=450),
        BpmnNode("notify_license_report", "scriptTask", "Send license compliance report", "Collibra Automation", script=notify_script, x=1260, y=450),
        BpmnNode("end_license_compliant", "endEvent", "Licenses compliant", "Platform Admin", x=870, y=105),
        BpmnNode("end_license_remediated", "endEvent", "Audit & optimization complete", "Platform Admin", x=1490, y=105),
    ]
    flows = [
        SequenceFlow("f_start_scan", "start_license_audit", "scan_licenses"),
        SequenceFlow("f_scan_gw", "scan_licenses", "gw_license_action"),
        SequenceFlow("f_action_review", "gw_license_action", "review_licenses", "Action required", "${licenseActionRequired == true}"),
        SequenceFlow("f_compliant_end", "gw_license_action", "end_license_compliant", "Within threshold", "${licenseActionRequired != true}", is_default=True),
        SequenceFlow("f_review_gw", "review_licenses", "gw_license_decision"),
        SequenceFlow("f_apply_rightsize", "gw_license_decision", "apply_rightsize", "Right-size", "${licenseDecision == 'apply_rightsize'}"),
        SequenceFlow("f_notify_only", "gw_license_decision", "notify_license_report", "Notify only", "${licenseDecision != 'apply_rightsize'}", is_default=True),
        SequenceFlow("f_rightsize_notify", "apply_rightsize", "notify_license_report"),
        SequenceFlow("f_notify_end", "notify_license_report", "end_license_remediated"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Audits effective vs required Collibra user licenses and rightsizes over-provisioned AUTHOR accounts.")
    return GovernanceExampleSpec(
        number=2,
        slug="collibra_license_checker_audit",
        category="License Governance",
        title=name,
        summary="Checks all active users' effective vs required license types (AUTHOR vs CONSUMER) against seat quotas, flags over-licensed accounts, and lets License Owners approve bulk right-sizing or notification.",
        apis_used=["userApi", "mail", "users", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Compliant within quota", "variables": {"authorSeatQuota": "100", "utilizationWarnPct": "85", "licenseActionRequired": False}, "expected_end": "end_license_compliant"},
            {"name": "Right-size over-licensed users", "variables": {"authorSeatQuota": "100", "utilizationWarnPct": "85", "licenseActionRequired": True, "licenseDecision": "apply_rightsize", "adminApprovalNotes": "Approved seat reclamation."}, "expected_end": "end_license_remediated"},
            {"name": "Notify license managers only", "variables": {"authorSeatQuota": "100", "utilizationWarnPct": "85", "licenseActionRequired": True, "licenseDecision": "notify_only", "adminApprovalNotes": "Keep current seats for Q4."}, "expected_end": "end_license_remediated"},
        ],
    )


def _ex03_inactive_user_license_downgrade() -> GovernanceExampleSpec:
    pid = "inactiveUserLicenseDowngrade"
    name = "Rarely Visiting User License Downgrade"
    lanes = ["License Administrator", "Inactive User", "User Manager / Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="inactiveLicenseScanForm",
            name="Inactive User License Scan Config",
            fields=[
                FormField("inactivityThresholdDays", "Inactivity Window (Days)", "integer", True, default="60"),
                FormField("minActivitiesRequired", "Minimum Activities in Window", "integer", True, default="3"),
                FormField("exemptUserGroupId", "Exempt VIP / Admin Group UUID (optional)", "string", False),
            ],
            outcomes=[FormOutcome("Scan Inactive Users", "scan", primary=True)],
        ),
        FormModel(
            key="userRetainLicenseForm",
            name="Confirm Active Author License Need",
            description="You have rarely visited Collibra recently. Confirm whether you still require an AUTHOR license.",
            fields=[
                FormField("inactivitySummary", "Your Observed Collibra Activity", "multilineText", False, writable=False),
                FormField(
                    "userRetentionChoice",
                    "Do you still need an AUTHOR license?",
                    "dropdown",
                    True,
                    values=[
                        {"id": "keep_author", "name": "Yes - Retain AUTHOR License (justify below)"},
                        {"id": "downgrade_consumer", "name": "No - Downgrade me to CONSUMER"},
                    ],
                ),
                FormField("retentionJustification", "Business Justification (if keeping AUTHOR)", "multilineText", False),
            ],
            outcomes=[FormOutcome("Submit Response", "submit", primary=True)],
        ),
        FormModel(
            key="licenseAdminApprovalForm",
            name="License Downgrade Final Approval",
            fields=[
                FormField("inactivitySummary", "Rarely Visiting Users Summary", "multilineText", False, writable=False),
                FormField("retentionJustification", "User Justification", "multilineText", False, writable=False),
                FormField(
                    "adminDowngradeDecision",
                    "Final License Action",
                    "dropdown",
                    True,
                    values=[
                        {"id": "downgrade_consumer", "name": "Downgrade to CONSUMER License"},
                        {"id": "disable_user", "name": "Disable Dormant Account"},
                        {"id": "grant_exemption", "name": "Approve Exemption (Keep AUTHOR)"},
                    ],
                ),
                FormField("adminNotes", "Administrator Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Execute Decision", "execute", primary=True)],
        ),
    ]
    scan_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.activitystream.FindActivitiesRequest
import com.collibra.dgc.core.api.dto.user.FindUsersRequest
import com.collibra.dgc.core.api.model.user.LicenseType

int days = Integer.parseInt((execution.getVariable("inactivityThresholdDays") ?: "60").toString())
int minActs = Integer.parseInt((execution.getVariable("minActivitiesRequired") ?: "3").toString())
long cutoffMillis = System.currentTimeMillis() - (days * 24L * 60L * 60L * 1000L)

def allUsers = userApi.findUsers(FindUsersRequest.builder().includeDisabled(false).limit(1000).build()).getResults() ?: []
def rarelyVisitingIds = []
def rarelyVisitingNames = []

allUsers.each { u ->
    def effective = userApi.getUserEffectiveLicenseType(u.getId())
    if (effective != LicenseType.AUTHOR) {
        return
    }
    def acts = activityStreamApi.getActivities(FindActivitiesRequest.builder()
        .performedByUserId(u.getId())
        .startDate(cutoffMillis)
        .limit(minActs + 1)
        .build()).getResults() ?: []
    if (acts.size() < minActs) {
        rarelyVisitingIds.add(u.getId().toString())
        rarelyVisitingNames.add((u.getUserName() ?: u.getId().toString()) + " (" + acts.size() + " actions in " + days + "d)")
    }
}

boolean candidatesFound = !rarelyVisitingIds.isEmpty()
execution.setVariable("rarelyVisitingUserIds", rarelyVisitingIds.join(","))
execution.setVariable("rarelyVisitingCount", rarelyVisitingIds.size())
execution.setVariable("inactivitySummary", candidatesFound ? ("Rarely visiting AUTHOR users: " + rarelyVisitingNames.join("; ")) : "All AUTHOR users meet activity threshold.")
execution.setVariable("downgradeCandidatesFound", candidatesFound)
if (candidatesFound) {
    def firstUser = userApi.getUser(string2Uuid(rarelyVisitingIds[0]))
    String uname = firstUser ? firstUser.getUserName() : "admin"
    execution.setVariable("targetInactiveUserExpression", "{user(" + uname + ")}")
}
loggerApi.info("Inactive user license scan found " + rarelyVisitingIds.size() + " rarely visiting AUTHOR user(s).")
"""
    downgrade_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.user.ChangeUserRequest
import com.collibra.dgc.core.api.model.user.LicenseType

String idsCsv = (execution.getVariable("rarelyVisitingUserIds") ?: "") as String
String action = (execution.getVariable("adminDowngradeDecision") ?: "downgrade_consumer") as String
int processed = 0
idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.each { uid ->
    def builder = ChangeUserRequest.builder().id(string2Uuid(uid))
    if ("disable_user".equalsIgnoreCase(action)) {
        builder.enabled(false)
    } else {
        builder.licenseType(LicenseType.CONSUMER)
    }
    userApi.changeUser(builder.build())
    processed++
}
execution.setVariable("processedLicenseUsers", processed)
execution.setVariable("downgradeApplied", true)
def recipients = users.getUserIds((execution.getVariable("licenseAdminUserExpression") ?: "{role(Sysadmin)}") as String)
if (recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
}
loggerApi.info("Applied license action '" + action + "' to " + processed + " rarely visiting user(s).")
"""
    nodes = [
        BpmnNode(
            "start_inactive_scan",
            "startEvent",
            "Start rarely-visiting license scan",
            "License Administrator",
            form_key="inactiveLicenseScanForm",
            form_properties=[
                FormPropertyDef("inactivityThresholdDays", "Inactivity Window Days", "string", "60", readable=False),
                FormPropertyDef("minActivitiesRequired", "Minimum Activities Threshold", "string", "3", readable=False),
                FormPropertyDef("licenseAdminUserExpression", "License Admin Candidate Expression", "string", "{role(Sysadmin)}", readable=False),
            ],
            x=90,
            y=105,
        ),
        BpmnNode("scan_rarely_visiting", "scriptTask", "Find rarely visiting AUTHOR users", "Collibra Automation", script=scan_script, x=250, y=620),
        BpmnNode("gw_candidates_found", "exclusiveGateway", "Inactive AUTHORs found?", "Collibra Automation", x=480, y=635),
        BpmnNode("confirm_with_user", "userTask", "User confirms license need", "Inactive User", form_key="userRetainLicenseForm", candidate_users="${targetInactiveUserExpression}", x=650, y=280),
        BpmnNode("gw_user_choice", "exclusiveGateway", "User wants to keep?", "Inactive User", x=870, y=295),
        BpmnNode("admin_approval", "userTask", "License admin reviews justification", "User Manager / Steward", form_key="licenseAdminApprovalForm", candidate_users="${licenseAdminUserExpression}", x=1040, y=450),
        BpmnNode("gw_admin_decision", "exclusiveGateway", "Downgrade or exempt?", "User Manager / Steward", x=1260, y=465),
        BpmnNode("execute_downgrade", "scriptTask", "Downgrade to CONSUMER / disable", "Collibra Automation", script=downgrade_script, x=1440, y=620),
        BpmnNode("end_no_inactive", "endEvent", "All users active", "License Administrator", x=650, y=105),
        BpmnNode("end_exempted", "endEvent", "Exemption granted", "License Administrator", x=1440, y=105),
        BpmnNode("end_downgraded", "endEvent", "License downgraded", "License Administrator", x=1670, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_inactive_scan", "scan_rarely_visiting"),
        SequenceFlow("f2", "scan_rarely_visiting", "gw_candidates_found"),
        SequenceFlow("f3", "gw_candidates_found", "confirm_with_user", "Inactive users found", "${downgradeCandidatesFound == true}"),
        SequenceFlow("f4", "gw_candidates_found", "end_no_inactive", "None found", "${downgradeCandidatesFound != true}", is_default=True),
        SequenceFlow("f5", "confirm_with_user", "gw_user_choice"),
        SequenceFlow("f6", "gw_user_choice", "admin_approval", "Requests retention", "${userRetentionChoice == 'keep_author'}"),
        SequenceFlow("f7", "gw_user_choice", "execute_downgrade", "Agrees to downgrade", "${userRetentionChoice != 'keep_author'}", is_default=True),
        SequenceFlow("f8", "admin_approval", "gw_admin_decision"),
        SequenceFlow("f9", "gw_admin_decision", "end_exempted", "Exempt", "${adminDowngradeDecision == 'grant_exemption'}"),
        SequenceFlow("f10", "gw_admin_decision", "execute_downgrade", "Downgrade / Disable", "${adminDowngradeDecision != 'grant_exemption'}", is_default=True),
        SequenceFlow("f11", "execute_downgrade", "end_downgraded"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Identifies rarely visiting Collibra AUTHOR users via ActivityStreamApi, confirms usage, and downgrades to CONSUMER via UserApi.changeUser.")
    return GovernanceExampleSpec(
        number=3,
        slug="inactive_user_license_downgrade",
        category="License Optimization",
        title=name,
        summary="Queries ActivityStreamApi for AUTHOR users with fewer than N actions over the last 60 days, prompts the user to confirm license need, allows admin exemption review, and automatically downgrades unused AUTHOR licenses to CONSUMER (or disables dormant users).",
        apis_used=["userApi", "activityStreamApi", "mail", "users", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "No inactive users", "variables": {"inactivityThresholdDays": "60", "minActivitiesRequired": "3", "downgradeCandidatesFound": False}, "expected_end": "end_no_inactive"},
            {"name": "User accepts downgrade directly", "variables": {"inactivityThresholdDays": "60", "minActivitiesRequired": "3", "downgradeCandidatesFound": True, "userRetentionChoice": "downgrade_consumer"}, "expected_end": "end_downgraded"},
            {"name": "User requests retention and admin grants exemption", "variables": {"inactivityThresholdDays": "60", "minActivitiesRequired": "3", "downgradeCandidatesFound": True, "userRetentionChoice": "keep_author", "adminDowngradeDecision": "grant_exemption", "adminNotes": "Quarterly board reporter."}, "expected_end": "end_exempted"},
        ],
    )


def _ex04_automatic_review_trigger() -> GovernanceExampleSpec:
    pid = "automaticPeriodicReviewTrigger"
    name = "Automatic Periodic Asset Review Trigger"
    lanes = ["Governance Scheduler", "Data Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="periodicReviewConfigForm",
            name="Automatic Review Trigger Settings",
            fields=[
                FormField("domainId", "Target Domain UUID", "string", True),
                FormField("reviewCycleDays", "Certification Expiry Window (Days)", "integer", True, default="180"),
                FormField("reviewWorkflowDefId", "Downstream Review Workflow Definition UUID (optional)", "string", False),
            ],
            outcomes=[FormOutcome("Trigger Review Sweep", "trigger", primary=True)],
        ),
        FormModel(
            key="stewardRecertificationForm",
            name="Periodic Asset Recertification",
            fields=[
                FormField("overdueAssetsSummary", "Assets Due for Periodic Review", "multilineText", False, writable=False),
                FormField(
                    "recertificationDecision",
                    "Recertification Outcome",
                    "dropdown",
                    True,
                    values=[
                        {"id": "recertify", "name": "Recertify & Reset Next Review Date"},
                        {"id": "needs_update", "name": "Flag for Metadata Remediation"},
                    ],
                ),
                FormField("reviewNotes", "Review Evidence / Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Complete Review", "complete", primary=True)],
        ),
    ]
    scan_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.FindAssetsRequest
import com.collibra.dgc.core.api.dto.instance.attribute.FindAttributesRequest

String domainIdRaw = (execution.getVariable("domainId") ?: "") as String
int cycleDays = Integer.parseInt((execution.getVariable("reviewCycleDays") ?: "180").toString())
String lastReviewAttrType = (execution.getVariable("lastReviewDateAttributeTypeId") ?: "") as String
long expiryCutoff = System.currentTimeMillis() - (cycleDays * 24L * 60L * 60L * 1000L)

def assets = assetApi.findAssets(FindAssetsRequest.builder()
    .domainId(string2Uuid(domainIdRaw.trim()))
    .limit(500)
    .build()).getResults() ?: []

def overdueIds = []
def overdueNames = []
assets.each { asset ->
    boolean due = true
    if (lastReviewAttrType.trim()) {
        def attrs = attributeApi.findAttributes(FindAttributesRequest.builder()
            .assetId(asset.getId())
            .typeIds([string2Uuid(lastReviewAttrType.trim())])
            .limit(5)
            .build()).getResults() ?: []
        if (!attrs.isEmpty() && attrs[0].getLastModifiedOn() != null && attrs[0].getLastModifiedOn() > expiryCutoff) {
            due = false
        }
    } else if (asset.getLastModifiedOn() != null && asset.getLastModifiedOn() > expiryCutoff) {
        due = false
    }
    if (due) {
        overdueIds.add(asset.getId().toString())
        overdueNames.add(asset.getName() + " (" + asset.getId() + ")")
    }
}

execution.setVariable("overdueAssetIds", overdueIds.join(","))
execution.setVariable("overdueAssetCount", overdueIds.size())
execution.setVariable("overdueAssetsSummary", overdueNames.isEmpty() ? "No assets overdue for review." : overdueNames.join("; "))
execution.setVariable("overdueReviewsFound", !overdueIds.isEmpty())
loggerApi.info("Automatic Review Trigger scanned domain " + domainIdRaw + ": overdue=" + overdueIds.size())
"""
    trigger_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.workflow.StartWorkflowInstancesRequest
import com.collibra.dgc.core.api.model.workflow.WorkflowBusinessItemType

String idsCsv = (execution.getVariable("overdueAssetIds") ?: "") as String
String underReviewStatus = (execution.getVariable("underReviewStatusId") ?: "00000000-0000-0000-0000-000000005020") as String
String wfDefId = (execution.getVariable("reviewWorkflowDefId") ?: "") as String

def uuids = idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.collect { string2Uuid(it) }
uuids.each { aid ->
    assetApi.changeAsset(ChangeAssetRequest.builder()
        .id(aid)
        .statusId(string2Uuid(underReviewStatus.trim()))
        .build())
}
if (wfDefId.trim() && !uuids.isEmpty()) {
    workflowInstanceApi.startWorkflowInstances(StartWorkflowInstancesRequest.builder()
        .workflowDefinitionId(string2Uuid(wfDefId.trim()))
        .businessItemIds(uuids)
        .businessItemType(WorkflowBusinessItemType.ASSET)
        .sendNotification(true)
        .build())
    execution.setVariable("downstreamReviewWorkflowStarted", true)
} else {
    execution.setVariable("downstreamReviewWorkflowStarted", false)
}
loggerApi.info("Set " + uuids.size() + " overdue assets to Under Review.")
"""
    finalize_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest

String idsCsv = (execution.getVariable("overdueAssetIds") ?: "") as String
String decision = (execution.getVariable("recertificationDecision") ?: "recertify") as String
String approvedStatus = (execution.getVariable("approvedStatusId") ?: "00000000-0000-0000-0000-000000005009") as String
String attrTypeId = (execution.getVariable("lastReviewDateAttributeTypeId") ?: "") as String
String notes = (execution.getVariable("reviewNotes") ?: "Periodic review completed.") as String

def uuids = idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.collect { string2Uuid(it) }
if ("recertify".equalsIgnoreCase(decision)) {
    uuids.each { aid ->
        assetApi.changeAsset(ChangeAssetRequest.builder()
            .id(aid)
            .statusId(string2Uuid(approvedStatus.trim()))
            .build())
        if (attrTypeId.trim()) {
            attributeApi.addAttribute(AddAttributeRequest.builder()
                .assetId(aid)
                .typeId(string2Uuid(attrTypeId.trim()))
                .value("Recertified on " + new Date().toString() + ": " + notes)
                .build())
        }
    }
}
execution.setVariable("recertificationCompleted", true)
loggerApi.info("Periodic review finalized with decision=" + decision + " for " + uuids.size() + " asset(s).")
"""
    nodes = [
        BpmnNode(
            "start_auto_review",
            "startEvent",
            "Start periodic review sweep",
            "Governance Scheduler",
            form_key="periodicReviewConfigForm",
            form_properties=[
                FormPropertyDef("reviewCycleDays", "Review Cycle Days", "string", "180", readable=False),
                FormPropertyDef("underReviewStatusId", "Under Review Status UUID", "string", "00000000-0000-0000-0000-000000005020", readable=False),
                FormPropertyDef("approvedStatusId", "Approved Status UUID", "string", "00000000-0000-0000-0000-000000005009", readable=False),
                FormPropertyDef("lastReviewDateAttributeTypeId", "Last Review Audit Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003116", readable=False),
                FormPropertyDef("stewardUserExpression", "Steward Candidate Expression", "string", "{role(Data Steward)}", readable=False),
            ],
            x=90,
            y=105,
        ),
        BpmnNode("scan_stale_assets", "scriptTask", "Find assets due for review", "Collibra Automation", script=scan_script, x=250, y=450),
        BpmnNode("gw_overdue_found", "exclusiveGateway", "Overdue assets found?", "Collibra Automation", x=480, y=465),
        BpmnNode("trigger_review_status", "scriptTask", "Set Under Review & launch workflows", "Collibra Automation", script=trigger_script, x=650, y=450),
        BpmnNode("steward_recertify", "userTask", "Steward recertifies overdue assets", "Data Steward", form_key="stewardRecertificationForm", candidate_users="${stewardUserExpression}", x=890, y=280),
        BpmnNode("finalize_recertification", "scriptTask", "Update status & record review date", "Collibra Automation", script=finalize_script, x=1120, y=450),
        BpmnNode("end_none_due", "endEvent", "No assets overdue", "Governance Scheduler", x=650, y=105),
        BpmnNode("end_reviewed", "endEvent", "Periodic review completed", "Governance Scheduler", x=1350, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_auto_review", "scan_stale_assets"),
        SequenceFlow("f2", "scan_stale_assets", "gw_overdue_found"),
        SequenceFlow("f3", "gw_overdue_found", "trigger_review_status", "Overdue found", "${overdueReviewsFound == true}"),
        SequenceFlow("f4", "gw_overdue_found", "end_none_due", "All up to date", "${overdueReviewsFound != true}", is_default=True),
        SequenceFlow("f5", "trigger_review_status", "steward_recertify"),
        SequenceFlow("f6", "steward_recertify", "finalize_recertification"),
        SequenceFlow("f7", "finalize_recertification", "end_reviewed"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Detects assets past their certification cycle, transitions them to Under Review, optionally starts downstream approval instances via WorkflowInstanceApi, and records recertification evidence.")
    return GovernanceExampleSpec(
        number=4,
        slug="automatic_periodic_review_trigger",
        category="Certification & Review",
        title=name,
        summary="Scans a target domain for assets whose last certification exceeds N days, moves them to Under Review, optionally launches downstream WorkflowInstanceApi review instances, and lets stewards recertify or flag remediation.",
        apis_used=["assetApi", "attributeApi", "workflowInstanceApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "No overdue assets", "variables": {"domainId": "11111111-1111-1111-1111-111111111111", "reviewCycleDays": "180", "overdueReviewsFound": False}, "expected_end": "end_none_due"},
            {"name": "Overdue assets recertified", "variables": {"domainId": "11111111-1111-1111-1111-111111111111", "reviewCycleDays": "180", "overdueReviewsFound": True, "recertificationDecision": "recertify", "reviewNotes": "Verified accurate."}, "expected_end": "end_reviewed"},
        ],
    )


def _ex05_deletion_and_removal_steward_alert() -> GovernanceExampleSpec:
    pid = "deletionAndRemovalStewardAlert"
    name = "Asset Deletion & Responsibility Removal Steward Alert"
    lanes = ["Event / Monitor Trigger", "Data Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="deletionMonitorScopeForm",
            name="Deletion & Removal Alert Scope",
            fields=[
                FormField("contextResourceId", "Monitored Community/Domain/Asset UUID", "string", True),
                FormField("lookbackHours", "Activity Lookback Window (Hours)", "integer", True, default="24"),
            ],
            outcomes=[FormOutcome("Check Deletions", "check", primary=True)],
        ),
        FormModel(
            key="stewardDeletionAckForm",
            name="Steward Deletion / Removal Verification",
            fields=[
                FormField("deletionAlertSummary", "Detected Deletions / Removals", "multilineText", False, writable=False),
                FormField(
                    "deletionVerification",
                    "Was this deletion / removal authorized?",
                    "dropdown",
                    True,
                    values=[
                        {"id": "authorized", "name": "Authorized - Acknowledge & Close"},
                        {"id": "unauthorized", "name": "Unauthorized - Open Governance Incident Issue"},
                    ],
                ),
                FormField("stewardAssessment", "Steward Assessment & Recovery Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Verification", "submit", primary=True)],
        ),
    ]
    detect_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.activitystream.ActivityFilterCategory
import com.collibra.dgc.core.api.dto.activitystream.FindActivitiesRequest
import com.collibra.dgc.core.api.model.activitystream.ActivityType

String contextIdRaw = (execution.getVariable("contextResourceId") ?: item?.id?.toString() ?: "") as String
int hours = Integer.parseInt((execution.getVariable("lookbackHours") ?: "24").toString())
long sinceMillis = System.currentTimeMillis() - (hours * 60L * 60L * 1000L)

def reqBuilder = FindActivitiesRequest.builder()
    .activityType(ActivityType.DELETE)
    .categories([
        ActivityFilterCategory.RESPONSIBILITY,
        ActivityFilterCategory.RELATION,
        ActivityFilterCategory.ATTRIBUTE,
        ActivityFilterCategory.OTHERS,
    ] as Set)
    .startDate(sinceMillis)
    .limit(200)
if (contextIdRaw.trim()) {
    reqBuilder.contextId(string2Uuid(contextIdRaw.trim()))
}

def deletedEvents = activityStreamApi.getActivities(reqBuilder.build()).getResults() ?: []
def summaries = deletedEvents.collect { act ->
    String actor = act.getUser() ? act.getUser().getUserName() : "unknown"
    "[" + act.getActivityType() + "] by " + actor + ": " + (act.getDescription() ?: "Resource/responsibility removed")
}

boolean alertNeeded = !deletedEvents.isEmpty()
execution.setVariable("deletionCount", deletedEvents.size())
execution.setVariable("deletionAlertSummary", alertNeeded ? summaries.take(15).join("; ") : "No unauthorized deletions or removals detected.")
execution.setVariable("deletionDetected", alertNeeded)
loggerApi.info("Deletion/removal monitor found " + deletedEvents.size() + " DELETE event(s).")
"""
    mail_script = """// #importFile NONE
String stewardExpr = (execution.getVariable("stewardUserExpression") ?: "{role(Data Steward)}") as String
def recipients = users.getUserIds(stewardExpr)
if (recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
    execution.setVariable("stewardMailSent", true)
} else {
    loggerApi.warn("No steward recipients resolved for deletion alert expression: " + stewardExpr)
    execution.setVariable("stewardMailSent", false)
}
"""
    incident_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.issue.AddIssueRequest

String issueTypeId = (execution.getVariable("governanceIssueTypeId") ?: "00000000-0000-0000-0000-000000031001") as String
String communityId = (execution.getVariable("issueCommunityId") ?: "00000000-0000-0000-0000-000000006001") as String
String summary = (execution.getVariable("deletionAlertSummary") ?: "Unauthorized deletion detected") as String
String notes = (execution.getVariable("stewardAssessment") ?: "Steward flagged unauthorized deletion/removal.") as String

def issue = issueApi.addIssue(AddIssueRequest.builder()
    .name("Unauthorized Deletion / Responsibility Removal Alert")
    .description(summary + " | Steward Notes: " + notes)
    .typeId(string2Uuid(issueTypeId.trim()))
    .responsibleCommunityId(string2Uuid(communityId.trim()))
    .priority("Critical")
    .build())
execution.setVariable("createdIncidentIssueId", issue ? issue.getId().toString() : "")
loggerApi.info("Opened Critical governance incident issue for unauthorized deletion.")
"""
    nodes = [
        BpmnNode(
            "start_deletion_alert",
            "startEvent",
            "Start deletion/removal monitor",
            "Event / Monitor Trigger",
            form_key="deletionMonitorScopeForm",
            form_properties=[
                FormPropertyDef("lookbackHours", "Lookback Window Hours", "string", "24", readable=False),
                FormPropertyDef("stewardUserExpression", "Steward Notification Expression", "string", "{role(Data Steward)}", readable=False),
                FormPropertyDef("governanceIssueTypeId", "Data Issue Asset Type UUID", "string", "00000000-0000-0000-0000-000000031001", readable=False),
                FormPropertyDef("issueCommunityId", "Responsible Issue Community UUID", "string", "00000000-0000-0000-0000-000000006001", readable=False),
            ],
            x=90,
            y=105,
        ),
        BpmnNode("detect_deletions", "scriptTask", "Query DELETE activities & removals", "Collibra Automation", script=detect_script, x=250, y=450),
        BpmnNode("gw_deletion_found", "exclusiveGateway", "Deletion or removal detected?", "Collibra Automation", x=480, y=465),
        BpmnNode("mail_steward_alert", "scriptTask", "Email Data Steward immediately", "Collibra Automation", script=mail_script, x=650, y=450),
        BpmnNode("steward_verify_deletion", "userTask", "Steward verifies authorization", "Data Steward", form_key="stewardDeletionAckForm", candidate_users="${stewardUserExpression}", x=890, y=280),
        BpmnNode("gw_deletion_authorized", "exclusiveGateway", "Authorized?", "Data Steward", x=1110, y=295),
        BpmnNode("open_incident_issue", "scriptTask", "Log Critical governance issue", "Collibra Automation", script=incident_script, x=1280, y=450),
        BpmnNode("end_no_deletions", "endEvent", "No deletions found", "Event / Monitor Trigger", x=650, y=105),
        BpmnNode("end_acknowledged", "endEvent", "Deletion acknowledged", "Event / Monitor Trigger", x=1280, y=105),
        BpmnNode("end_incident_logged", "endEvent", "Recovery incident logged", "Event / Monitor Trigger", x=1510, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_deletion_alert", "detect_deletions"),
        SequenceFlow("f2", "detect_deletions", "gw_deletion_found"),
        SequenceFlow("f3", "gw_deletion_found", "mail_steward_alert", "Detected", "${deletionDetected == true}"),
        SequenceFlow("f4", "gw_deletion_found", "end_no_deletions", "Clean", "${deletionDetected != true}", is_default=True),
        SequenceFlow("f5", "mail_steward_alert", "steward_verify_deletion"),
        SequenceFlow("f6", "steward_verify_deletion", "gw_deletion_authorized"),
        SequenceFlow("f7", "gw_deletion_authorized", "open_incident_issue", "Unauthorized", "${deletionVerification == 'unauthorized'}"),
        SequenceFlow("f8", "gw_deletion_authorized", "end_acknowledged", "Authorized", "${deletionVerification != 'unauthorized'}", is_default=True),
        SequenceFlow("f9", "open_incident_issue", "end_incident_logged"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Monitors Collibra ActivityStreamApi for asset/attribute/relation deletions and responsibility removals, immediately emails the Data Steward, and opens a Critical Issue if unauthorized.")
    return GovernanceExampleSpec(
        number=5,
        slug="deletion_and_removal_steward_alert",
        category="Audit & Protection",
        title=name,
        summary="Detects asset, attribute, relation deletions or user responsibility removals via ActivityStreamApi, immediately triggers an alert email to the Data Steward, and automatically logs a Critical recovery Issue via IssueApi if unauthorized.",
        apis_used=["activityStreamApi", "mail", "users", "issueApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "No deletions detected", "variables": {"contextResourceId": "11111111-1111-1111-1111-111111111111", "lookbackHours": "24", "deletionDetected": False}, "expected_end": "end_no_deletions"},
            {"name": "Unauthorized removal triggers Critical issue", "variables": {"contextResourceId": "11111111-1111-1111-1111-111111111111", "lookbackHours": "24", "deletionDetected": True, "deletionVerification": "unauthorized", "stewardAssessment": "Steward removed by mistake."}, "expected_end": "end_incident_logged"},
            {"name": "Authorized deletion acknowledged", "variables": {"contextResourceId": "11111111-1111-1111-1111-111111111111", "lookbackHours": "24", "deletionDetected": True, "deletionVerification": "authorized", "stewardAssessment": "Planned cleanup."}, "expected_end": "end_acknowledged"},
        ],
    )


def _ex06_pii_sensitive_data_classification() -> GovernanceExampleSpec:
    pid = "piiSensitiveDataClassification"
    name = "PII & Sensitive Data Classification Governance"
    lanes = ["Data Engineer / Requester", "Privacy Officer", "Collibra Automation"]
    forms = [
        FormModel(
            key="piiProposalForm",
            name="PII Classification Proposal",
            fields=[
                FormField("assetId", "Column / Data Asset UUID", "string", True),
                FormField("proposedSensitivity", "Proposed Classification", "dropdown", True, values=[{"id": "PII-High", "name": "PII - High"}, {"id": "PCI", "name": "PCI"}, {"id": "PHI", "name": "PHI"}, {"id": "Internal", "name": "Internal"}]),
                FormField("maskingRequired", "Dynamic Masking Required?", "boolean", False),
                FormField("evidenceNotes", "Sample / Regex Detection Evidence", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Classification", "submit", primary=True)],
        ),
        FormModel(
            key="privacyOfficerDecisionForm",
            name="Privacy Officer Classification Review",
            fields=[
                FormField("privacyDecision", "Privacy Decision", "dropdown", True, values=[{"id": "approve", "name": "Approve & Enforce"}, {"id": "reject", "name": "Reject"}]),
                FormField("privacyNotes", "Privacy Officer Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Confirm", "confirm", primary=True)],
        ),
    ]
    apply_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.AddAssetTagsRequest
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String sensitivity = (execution.getVariable("proposedSensitivity") ?: "PII-High") as String
String attrTypeId = (execution.getVariable("classificationAttributeTypeId") ?: "00000000-0000-0000-0000-000000003116") as String
String approvedStatusId = (execution.getVariable("approvedStatusId") ?: "00000000-0000-0000-0000-000000005009") as String

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(assetUuid)
    .typeId(string2Uuid(attrTypeId.trim()))
    .value(sensitivity)
    .build())
assetApi.addAssetTags(AddAssetTagsRequest.builder()
    .assetId(assetUuid)
    .tagNames([sensitivity, "privacy-governed"])
    .build())
assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(assetUuid)
    .statusId(string2Uuid(approvedStatusId.trim()))
    .build())
execution.setVariable("piiClassificationApplied", true)
loggerApi.info("Applied sensitivity classification " + sensitivity + " to asset " + assetUuid)
"""
    reject_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String notes = (execution.getVariable("privacyNotes") ?: "Classification proposal rejected.") as String
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("PII Classification Rejected: " + notes)
    .build())
execution.setVariable("piiClassificationApplied", false)
"""
    nodes = [
        BpmnNode("start_pii", "startEvent", "Propose PII classification", "Data Engineer / Requester", form_key="piiProposalForm", form_properties=[
            FormPropertyDef("classificationAttributeTypeId", "Classification Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003116", readable=False),
            FormPropertyDef("approvedStatusId", "Approved Status UUID", "string", "00000000-0000-0000-0000-000000005009", readable=False),
            FormPropertyDef("privacyOfficerUserExpression", "Privacy Officer Expression", "string", "{role(Privacy Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("privacy_review", "userTask", "Privacy officer reviews classification", "Privacy Officer", form_key="privacyOfficerDecisionForm", candidate_users="${privacyOfficerUserExpression}", x=300, y=280),
        BpmnNode("gw_pii_approved", "exclusiveGateway", "Approved?", "Privacy Officer", x=530, y=295),
        BpmnNode("apply_pii_tags", "scriptTask", "Apply classification attribute & tags", "Collibra Automation", script=apply_script, x=710, y=450),
        BpmnNode("log_pii_rejection", "scriptTask", "Record rejection comment", "Collibra Automation", script=reject_script, x=710, y=560),
        BpmnNode("end_classified", "endEvent", "Classified & tagged", "Data Engineer / Requester", x=960, y=105),
        BpmnNode("end_rejected", "endEvent", "Proposal rejected", "Data Engineer / Requester", x=960, y=200),
    ]
    flows = [
        SequenceFlow("f1", "start_pii", "privacy_review"),
        SequenceFlow("f2", "privacy_review", "gw_pii_approved"),
        SequenceFlow("f3", "gw_pii_approved", "apply_pii_tags", "Approve", "${privacyDecision == 'approve'}"),
        SequenceFlow("f4", "gw_pii_approved", "log_pii_rejection", "Reject", "${privacyDecision != 'approve'}", is_default=True),
        SequenceFlow("f5", "apply_pii_tags", "end_classified"),
        SequenceFlow("f6", "log_pii_rejection", "end_rejected"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Governs PII/PCI/PHI classification proposals with Privacy Officer sign-off, attribute stamping, and tag enforcement.")
    return GovernanceExampleSpec(
        number=6,
        slug="pii_sensitive_data_classification",
        category="Privacy & Compliance",
        title=name,
        summary="Routes PII/PCI/PHI sensitivity classifications to the Privacy Officer, applies classification attributes and governance tags via AttributeApi and AssetApi, or logs a rejection comment.",
        apis_used=["assetApi", "attributeApi", "commentApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "PII approved & tagged", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "proposedSensitivity": "PII-High", "evidenceNotes": "SSN pattern matched", "privacyDecision": "approve", "privacyNotes": "Confirmed PII."}, "expected_end": "end_classified"},
            {"name": "PII proposal rejected", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "proposedSensitivity": "Internal", "evidenceNotes": "False positive", "privacyDecision": "reject", "privacyNotes": "Synthetic ID only."}, "expected_end": "end_rejected"},
        ],
    )


def _ex07_business_glossary_term_certification() -> GovernanceExampleSpec:
    pid = "businessGlossaryTermCertification"
    name = "Business Glossary Term Certification"
    lanes = ["Term Author", "Business Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="termCertIntakeForm",
            name="Submit Business Term for Certification",
            fields=[
                FormField("assetId", "Business Term Asset UUID", "string", True),
                FormField("businessContext", "Business Usage Context", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit for Certification", "submit", primary=True)],
        ),
        FormModel(
            key="termReworkForm",
            name="Fix Missing Term Attributes",
            fields=[
                FormField("completenessFeedback", "Missing Mandatory Attributes", "multilineText", False, writable=False),
                FormField("reworkNotes", "Updates Applied", "multilineText", True),
            ],
            outcomes=[FormOutcome("Resubmit Term", "resubmit", primary=True)],
        ),
    ]
    check_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.attribute.FindAttributesRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def attrs = attributeApi.findAttributes(FindAttributesRequest.builder().assetId(assetUuid).limit(50).build()).getResults() ?: []
boolean complete = !attrs.isEmpty()
execution.setVariable("termMetadataComplete", complete)
execution.setVariable("completenessFeedback", complete ? "Definition and attributes present." : "Business Term must have at least a Definition attribute before voting.")
"""
    certify_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String statusId = (execution.getVariable("approvedStatusId") ?: "00000000-0000-0000-0000-000000005009") as String
assetApi.changeAsset(ChangeAssetRequest.builder().id(assetUuid).statusId(string2Uuid(statusId.trim())).build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Business Term certified via voting approval.")
    .build())
execution.setVariable("termCertified", true)
"""
    nodes = [
        BpmnNode("start_term_cert", "startEvent", "Start term certification", "Term Author", form_key="termCertIntakeForm", form_properties=[
            FormPropertyDef("approvedStatusId", "Approved Status UUID", "string", "00000000-0000-0000-0000-000000005009", readable=False),
            FormPropertyDef("stewardUserExpression", "Voter Expression", "string", "{role(Business Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("check_term_completeness", "scriptTask", "Check definition completeness", "Collibra Automation", script=check_script, x=250, y=450),
        BpmnNode("gw_complete", "exclusiveGateway", "Metadata complete?", "Collibra Automation", x=470, y=465),
        BpmnNode("author_rework", "userTask", "Author completes definition", "Term Author", form_key="termReworkForm", candidate_users="{user(${startUser})}", x=620, y=105),
        BpmnNode("call_voting", "callActivity", "Steward voting approval", "Business Steward", properties={"calledElement": "votingSubProcess", "calledElementType": "key", "inheritVariables": "true", "fallbackToDefaultTenant": "true", "inputs": [{"source": "stewardUserExpression", "target": "voterUserExpression"}, {"sourceExpression": "${'Vote to certify this Business Term.'}", "target": "decisionInfo"}], "outputs": [{"source": "votingResult", "target": "votingResult"}]}, x=670, y=280),
        BpmnNode("gw_voted", "exclusiveGateway", "Vote approved?", "Business Steward", x=900, y=295),
        BpmnNode("certify_term", "scriptTask", "Set Approved status & log audit", "Collibra Automation", script=certify_script, x=1080, y=450),
        BpmnNode("end_certified", "endEvent", "Term certified", "Term Author", x=1310, y=105),
        BpmnNode("end_not_approved", "endEvent", "Certification rejected", "Term Author", x=1080, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_term_cert", "check_term_completeness"),
        SequenceFlow("f2", "check_term_completeness", "gw_complete"),
        SequenceFlow("f3", "gw_complete", "call_voting", "Complete", "${termMetadataComplete == true}"),
        SequenceFlow("f4", "gw_complete", "author_rework", "Incomplete", "${termMetadataComplete != true}", is_default=True),
        SequenceFlow("f5", "author_rework", "check_term_completeness", "Resubmit"),
        SequenceFlow("f6", "call_voting", "gw_voted"),
        SequenceFlow("f7", "gw_voted", "certify_term", "Approved", "${votingResult == true}"),
        SequenceFlow("f8", "gw_voted", "end_not_approved", "Rejected", "${votingResult != true}", is_default=True),
        SequenceFlow("f9", "certify_term", "end_certified"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Validates Business Term completeness, runs votingSubProcess with Business Stewards, and certifies approved terms.")
    return GovernanceExampleSpec(
        number=7,
        slug="business_glossary_term_certification",
        category="Business Glossary",
        title=name,
        summary="Checks Business Term attribute completeness, loops back to the author if incomplete, invokes Collibra's votingSubProcess for multi-steward voting, and stamps Approved status + audit comment.",
        apis_used=["attributeApi", "assetApi", "commentApi", "votingSubProcess"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Complete term approved by vote", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "businessContext": "Enterprise KPI", "termMetadataComplete": True, "votingResult": True}, "expected_end": "end_certified"},
            {"name": "Vote rejected", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "businessContext": "Draft", "termMetadataComplete": True, "votingResult": False}, "expected_end": "end_not_approved"},
        ],
    )


def _ex08_data_quality_breach_issue_triage() -> GovernanceExampleSpec:
    pid = "dataQualityBreachIssueTriage"
    name = "Data Quality Breach & Validation Triage"
    lanes = ["DQ Monitor", "Technical Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="dqBreachIntakeForm",
            name="Data Quality Validation Trigger",
            fields=[
                FormField("assetId", "Asset UUID to Validate", "string", True),
                FormField("dqThresholdPct", "Minimum Quality Score (%)", "integer", True, default="95"),
                FormField("observedScorePct", "Observed Quality Score (%)", "integer", True, default="88"),
            ],
            outcomes=[FormOutcome("Run Validation & Triage", "run", primary=True)],
        ),
        FormModel(
            key="dqRemediationForm",
            name="Technical Steward DQ Remediation",
            fields=[
                FormField("createdDqIssueId", "Opened Collibra Issue UUID", "string", False, writable=False),
                FormField("remediationStatus", "Remediation Status", "dropdown", True, values=[{"id": "fixed", "name": "Fixed - Re-validate"}, {"id": "deferred", "name": "Defer with Waiver"}]),
                FormField("rootCauseNotes", "Root Cause & Fix Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Fix", "submit", primary=True)],
        ),
    ]
    validate_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.validation.ValidateInJobRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
int threshold = Integer.parseInt((execution.getVariable("dqThresholdPct") ?: "95").toString())
int score = Integer.parseInt((execution.getVariable("observedScorePct") ?: "100").toString())
validationApi.validateInJob(ValidateInJobRequest.builder().assetIds([assetUuid]).sendNotification(false).build())
boolean breach = score < threshold
execution.setVariable("dqBreachDetected", breach)
loggerApi.info("DQ validation triggered for " + assetUuid + ": score=" + score + ", threshold=" + threshold)
"""
    issue_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.issue.AddIssueRequest

String issueTypeId = (execution.getVariable("dqIssueTypeId") ?: "00000000-0000-0000-0000-000000031001") as String
String communityId = (execution.getVariable("issueCommunityId") ?: "00000000-0000-0000-0000-000000006001") as String
String assetId = (execution.getVariable("assetId") ?: "") as String
def issue = issueApi.addIssue(AddIssueRequest.builder()
    .name("Data Quality Breach on Asset " + assetId)
    .description("Observed score fell below configured DQ threshold.")
    .typeId(string2Uuid(issueTypeId.trim()))
    .responsibleCommunityId(string2Uuid(communityId.trim()))
    .priority("Urgent")
    .build())
execution.setVariable("createdDqIssueId", issue ? issue.getId().toString() : "")
"""
    close_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String notes = (execution.getVariable("rootCauseNotes") ?: "Data quality verified within SLA.") as String
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Data Quality Triage Closed: " + notes)
    .build())
execution.setVariable("dqTriageClosed", true)
"""
    nodes = [
        BpmnNode("start_dq", "startEvent", "Start DQ check", "DQ Monitor", form_key="dqBreachIntakeForm", form_properties=[
            FormPropertyDef("dqIssueTypeId", "Data Issue Type UUID", "string", "00000000-0000-0000-0000-000000031001", readable=False),
            FormPropertyDef("issueCommunityId", "Issue Community UUID", "string", "00000000-0000-0000-0000-000000006001", readable=False),
            FormPropertyDef("technicalStewardExpression", "Technical Steward Expression", "string", "{role(Technical Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("run_validation", "scriptTask", "Run Collibra validation rules", "Collibra Automation", script=validate_script, x=250, y=450),
        BpmnNode("gw_dq_breach", "exclusiveGateway", "DQ breach?", "Collibra Automation", x=480, y=465),
        BpmnNode("open_dq_issue", "scriptTask", "Create Urgent DQ Issue", "Collibra Automation", script=issue_script, x=660, y=450),
        BpmnNode("steward_fix_dq", "userTask", "Technical steward remediates breach", "Technical Steward", form_key="dqRemediationForm", candidate_users="${technicalStewardExpression}", x=890, y=280),
        BpmnNode("close_dq_audit", "scriptTask", "Record DQ resolution comment", "Collibra Automation", script=close_script, x=1120, y=450),
        BpmnNode("end_dq_passed", "endEvent", "Quality passed", "DQ Monitor", x=660, y=105),
        BpmnNode("end_dq_resolved", "endEvent", "Breach triaged & closed", "DQ Monitor", x=1350, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_dq", "run_validation"),
        SequenceFlow("f2", "run_validation", "gw_dq_breach"),
        SequenceFlow("f3", "gw_dq_breach", "open_dq_issue", "Breach", "${dqBreachDetected == true}"),
        SequenceFlow("f4", "gw_dq_breach", "end_dq_passed", "Within SLA", "${dqBreachDetected != true}", is_default=True),
        SequenceFlow("f5", "open_dq_issue", "steward_fix_dq"),
        SequenceFlow("f6", "steward_fix_dq", "close_dq_audit"),
        SequenceFlow("f7", "close_dq_audit", "end_dq_resolved"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Triggers Collibra ValidationApi checks, logs Urgent Data Quality Issues via IssueApi on breach, and tracks Technical Steward remediation.")
    return GovernanceExampleSpec(
        number=8,
        slug="data_quality_breach_issue_triage",
        category="Data Quality",
        title=name,
        summary="Runs Collibra ValidationApi rules against an asset, automatically opens an Urgent Data Quality Issue via IssueApi when quality falls below threshold, and tracks Technical Steward remediation and audit closure.",
        apis_used=["validationApi", "issueApi", "commentApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Quality meets SLA", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "dqThresholdPct": "95", "observedScorePct": "99", "dqBreachDetected": False}, "expected_end": "end_dq_passed"},
            {"name": "Quality breach opens issue & resolves", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "dqThresholdPct": "95", "observedScorePct": "82", "dqBreachDetected": True, "remediationStatus": "fixed", "rootCauseNotes": "Fixed null ingestion."}, "expected_end": "end_dq_resolved"},
        ],
    )


def _ex09_asset_retirement_and_deprecation() -> GovernanceExampleSpec:
    pid = "assetRetirementAndDeprecation"
    name = "Asset Retirement & Lineage Impact Governance"
    lanes = ["Requester", "Data Owner", "Collibra Automation"]
    forms = [
        FormModel(
            key="retirementRequestForm",
            name="Request Asset Retirement",
            fields=[
                FormField("assetId", "Asset UUID to Retire", "string", True),
                FormField("retirementReason", "Reason for Retirement", "multilineText", True),
                FormField("sunsetDate", "Target Sunset Date", "date", True),
            ],
            outcomes=[FormOutcome("Request Retirement", "request", primary=True)],
        ),
        FormModel(
            key="retirementImpactApprovalForm",
            name="Downstream Impact & Retirement Approval",
            fields=[
                FormField("impactSummary", "Downstream Dependencies Found", "multilineText", False, writable=False),
                FormField("ownerRetirementDecision", "Retirement Approval", "dropdown", True, values=[{"id": "approve", "name": "Approve Retirement"}, {"id": "reject", "name": "Keep Active"}]),
                FormField("ownerNotes", "Owner Sign-off Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Decision", "submit", primary=True)],
        ),
    ]
    impact_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.relation.FindRelationsRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def outgoing = relationApi.findRelations(FindRelationsRequest.builder().sourceId(assetUuid).limit(200).build()).getResults() ?: []
def incoming = relationApi.findRelations(FindRelationsRequest.builder().targetId(assetUuid).limit(200).build()).getResults() ?: []
int totalDeps = outgoing.size() + incoming.size()
execution.setVariable("dependencyCount", totalDeps)
execution.setVariable("impactSummary", "Found " + totalDeps + " linked relations (outgoing=" + outgoing.size() + ", incoming=" + incoming.size() + ").")
loggerApi.info("Retirement impact scan for " + assetUuid + ": dependencies=" + totalDeps)
"""
    retire_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String obsoleteStatusId = (execution.getVariable("obsoleteStatusId") ?: "00000000-0000-0000-0000-000000005011") as String
String reason = (execution.getVariable("retirementReason") ?: "Retired via governance workflow") as String
assetApi.changeAsset(ChangeAssetRequest.builder().id(assetUuid).statusId(string2Uuid(obsoleteStatusId.trim())).build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Asset Retired/Deprecated: " + reason)
    .build())
execution.setVariable("assetRetired", true)
"""
    nodes = [
        BpmnNode("start_retire", "startEvent", "Start retirement", "Requester", form_key="retirementRequestForm", form_properties=[
            FormPropertyDef("obsoleteStatusId", "Obsolete Status UUID", "string", "00000000-0000-0000-0000-000000005011", readable=False),
            FormPropertyDef("ownerUserExpression", "Data Owner Expression", "string", "{role(Owner)}", readable=False),
        ], x=90, y=105),
        BpmnNode("scan_impact", "scriptTask", "Check downstream relations", "Collibra Automation", script=impact_script, x=250, y=450),
        BpmnNode("owner_signoff", "userTask", "Owner reviews impact & approves", "Data Owner", form_key="retirementImpactApprovalForm", candidate_users="${ownerUserExpression}", x=480, y=280),
        BpmnNode("gw_retire_ok", "exclusiveGateway", "Retirement approved?", "Data Owner", x=710, y=295),
        BpmnNode("apply_retirement", "scriptTask", "Set Obsolete status & log comment", "Collibra Automation", script=retire_script, x=890, y=450),
        BpmnNode("end_retired", "endEvent", "Asset retired", "Requester", x=1120, y=105),
        BpmnNode("end_kept_active", "endEvent", "Kept active", "Requester", x=890, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_retire", "scan_impact"),
        SequenceFlow("f2", "scan_impact", "owner_signoff"),
        SequenceFlow("f3", "owner_signoff", "gw_retire_ok"),
        SequenceFlow("f4", "gw_retire_ok", "apply_retirement", "Approve", "${ownerRetirementDecision == 'approve'}"),
        SequenceFlow("f5", "gw_retire_ok", "end_kept_active", "Reject", "${ownerRetirementDecision != 'approve'}", is_default=True),
        SequenceFlow("f6", "apply_retirement", "end_retired"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Analyzes incoming/outgoing relations via RelationApi before retiring an asset to Obsolete status.")
    return GovernanceExampleSpec(
        number=9,
        slug="asset_retirement_and_deprecation",
        category="Lifecycle Governance",
        title=name,
        summary="Inspects upstream and downstream relations via RelationApi before deprecating an asset, requires Data Owner impact sign-off, and updates status to Obsolete with audit commentary.",
        apis_used=["relationApi", "assetApi", "commentApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Retirement approved", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "retirementReason": "Replaced by v2 warehouse", "sunsetDate": "2027-01-31", "ownerRetirementDecision": "approve", "ownerNotes": "Consumers migrated."}, "expected_end": "end_retired"},
            {"name": "Retirement rejected", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "retirementReason": "Cleanup", "sunsetDate": "2027-01-31", "ownerRetirementDecision": "reject", "ownerNotes": "Still used by Finance."}, "expected_end": "end_kept_active"},
        ],
    )


def _ex10_orphaned_asset_owner_assignment() -> GovernanceExampleSpec:
    pid = "orphanedAssetOwnerAssignment"
    name = "Orphaned Asset Owner Discovery & Assignment"
    lanes = ["Catalog Admin", "Community Manager", "Collibra Automation"]
    forms = [
        FormModel(
            key="orphanScanForm",
            name="Orphaned Asset Scan",
            fields=[
                FormField("domainId", "Domain UUID to Audit", "string", True),
                FormField("ownerRoleId", "Owner Role UUID", "string", True, default="00000000-0000-0000-0000-000000005040"),
            ],
            outcomes=[FormOutcome("Scan Domain", "scan", primary=True)],
        ),
        FormModel(
            key="assignOrphanOwnerForm",
            name="Assign Owner to Orphaned Assets",
            fields=[
                FormField("orphanAssetsSummary", "Assets Missing Owner", "multilineText", False, writable=False),
                FormField("assignedOwnerId", "Select Active Owner", "user", True),
                FormField("assignmentNotes", "Assignment Justification", "multilineText", True),
            ],
            outcomes=[FormOutcome("Assign Owner", "assign", primary=True)],
        ),
    ]
    scan_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.FindAssetsRequest
import com.collibra.dgc.core.api.dto.instance.responsibility.FindResponsibilitiesRequest

def domainUuid = string2Uuid((execution.getVariable("domainId") as String).trim())
def ownerRoleUuid = string2Uuid((execution.getVariable("ownerRoleId") as String).trim())
def assets = assetApi.findAssets(FindAssetsRequest.builder().domainId(domainUuid).limit(500).build()).getResults() ?: []
def orphanIds = []
def orphanNames = []

assets.each { a ->
    def resps = responsibilityApi.findResponsibilities(FindResponsibilitiesRequest.builder()
        .resourceIds([a.getId()])
        .roleIds([ownerRoleUuid])
        .includeInherited(false)
        .limit(1)
        .build()).getResults() ?: []
    if (resps.isEmpty()) {
        orphanIds.add(a.getId().toString())
        orphanNames.add(a.getName())
    }
}
execution.setVariable("orphanAssetIds", orphanIds.join(","))
execution.setVariable("orphanAssetsSummary", orphanNames.isEmpty() ? "All assets have direct owners." : orphanNames.join(", "))
execution.setVariable("orphansFound", !orphanIds.isEmpty())
"""
    assign_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest
import com.collibra.dgc.core.api.model.ResourceType

String idsCsv = (execution.getVariable("orphanAssetIds") ?: "") as String
def ownerUuid = string2Uuid((execution.getVariable("assignedOwnerId") as String).trim())
def roleUuid = string2Uuid((execution.getVariable("ownerRoleId") as String).trim())
int assigned = 0
idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.each { aid ->
    responsibilityApi.addResponsibility(AddResponsibilityRequest.builder()
        .resourceId(string2Uuid(aid))
        .resourceType(ResourceType.Asset)
        .roleId(roleUuid)
        .ownerId(ownerUuid)
        .build())
    assigned++
}
execution.setVariable("assignedOrphanCount", assigned)
loggerApi.info("Assigned owner " + ownerUuid + " to " + assigned + " orphaned asset(s).")
"""
    nodes = [
        BpmnNode("start_orphan", "startEvent", "Start orphan asset scan", "Catalog Admin", form_key="orphanScanForm", form_properties=[
            FormPropertyDef("communityManagerExpression", "Community Manager Expression", "string", "{role(Community Manager)}", readable=False),
        ], x=90, y=105),
        BpmnNode("scan_orphans", "scriptTask", "Find assets without direct owner", "Collibra Automation", script=scan_script, x=250, y=450),
        BpmnNode("gw_orphans", "exclusiveGateway", "Orphans found?", "Collibra Automation", x=480, y=465),
        BpmnNode("select_owner", "userTask", "Community manager assigns owner", "Community Manager", form_key="assignOrphanOwnerForm", candidate_users="${communityManagerExpression}", x=660, y=280),
        BpmnNode("apply_owner", "scriptTask", "Assign Owner responsibilities", "Collibra Automation", script=assign_script, x=900, y=450),
        BpmnNode("end_no_orphans", "endEvent", "All assets owned", "Catalog Admin", x=660, y=105),
        BpmnNode("end_assigned", "endEvent", "Owners assigned", "Catalog Admin", x=1130, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_orphan", "scan_orphans"),
        SequenceFlow("f2", "scan_orphans", "gw_orphans"),
        SequenceFlow("f3", "gw_orphans", "select_owner", "Orphans found", "${orphansFound == true}"),
        SequenceFlow("f4", "gw_orphans", "end_no_orphans", "All owned", "${orphansFound != true}", is_default=True),
        SequenceFlow("f5", "select_owner", "apply_owner"),
        SequenceFlow("f6", "apply_owner", "end_assigned"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Finds assets missing direct Owner responsibility in a domain and assigns a validated owner via ResponsibilityApi.")
    return GovernanceExampleSpec(
        number=10,
        slug="orphaned_asset_owner_assignment",
        category="Stewardship",
        title=name,
        summary="Scans a domain for assets with no direct Owner responsibility via AssetApi + ResponsibilityApi, routes the list to the Community Manager, and bulk-assigns the chosen active owner.",
        apis_used=["assetApi", "responsibilityApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "All assets already owned", "variables": {"domainId": "11111111-1111-1111-1111-111111111111", "ownerRoleId": "00000000-0000-0000-0000-000000005040", "orphansFound": False}, "expected_end": "end_no_orphans"},
            {"name": "Orphaned assets assigned owner", "variables": {"domainId": "11111111-1111-1111-1111-111111111111", "ownerRoleId": "00000000-0000-0000-0000-000000005040", "orphansFound": True, "assignedOwnerId": "22222222-2222-2222-2222-222222222222", "assignmentNotes": "Assigned domain lead."}, "expected_end": "end_assigned"},
        ],
    )
