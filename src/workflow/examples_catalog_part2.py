from __future__ import annotations

from src.workflow.bpmn import BpmnModel, BpmnNode, BpmnPool, FormPropertyDef, SequenceFlow
from src.workflow.examples_catalog_part1 import GovernanceExampleSpec, _pool
from src.workflow.form import FormField, FormModel, FormOutcome
from src.workflow.package import WorkflowPackage


def build_examples_part2() -> list[GovernanceExampleSpec]:
    return [
        _ex11_data_sharing_agreement_approval(),
        _ex12_domain_and_community_onboarding(),
        _ex13_metadata_schema_drift_impact_review(),
        _ex14_reference_data_code_value_change(),
        _ex15_ai_model_and_dataset_risk_approval(),
        _ex16_data_retention_policy_exception(),
        _ex17_duplicate_asset_detection_and_merge(),
        _ex18_user_group_membership_governance(),
        _ex19_tag_taxonomy_standardization_merge(),
        _ex20_kpi_and_metric_lineage_certification(),
    ]


def _ex11_data_sharing_agreement_approval() -> GovernanceExampleSpec:
    pid = "dataSharingAgreementApproval"
    name = "Data Sharing Agreement (DSA) Approval"
    lanes = ["Data Consumer", "Legal & Privacy", "Data Owner", "Collibra Automation"]
    forms = [
        FormModel(
            key="dsaIntakeForm",
            name="Data Sharing Agreement Request",
            fields=[
                FormField("agreementName", "DSA Title", "string", True),
                FormField("sourceAssetId", "Source Data Product UUID", "string", True),
                FormField("consumerOrgName", "Receiving Organization / Team", "string", True),
                FormField("expiryDate", "Agreement Expiry Date", "date", True),
            ],
            outcomes=[FormOutcome("Submit DSA", "submit", primary=True)],
        ),
        FormModel(
            key="dsaLegalReviewForm",
            name="Legal & Privacy DSA Review",
            fields=[
                FormField("legalDecision", "Legal Decision", "dropdown", True, values=[{"id": "approve", "name": "Approve"}, {"id": "reject", "name": "Reject"}]),
                FormField("legalClauses", "Mandatory Clauses / Conditions", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Legal Review", "submit", primary=True)],
        ),
        FormModel(
            key="dsaOwnerApprovalForm",
            name="Data Owner Final DSA Sign-Off",
            fields=[
                FormField("ownerDecision", "Owner Decision", "dropdown", True, values=[{"id": "approve", "name": "Sign & Activate"}, {"id": "reject", "name": "Reject"}]),
                FormField("ownerNotes", "Owner Sign-off Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Finalize DSA", "finalize", primary=True)],
        ),
    ]
    create_dsa_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest

String title = (execution.getVariable("agreementName") as String).trim()
def dsaDomain = string2Uuid((execution.getVariable("dsaDomainId") as String).trim())
def dsaType = string2Uuid((execution.getVariable("dsaAssetTypeId") as String).trim())
def sourceUuid = string2Uuid((execution.getVariable("sourceAssetId") as String).trim())
def relType = string2Uuid((execution.getVariable("governsRelationTypeId") as String).trim())
def clausesAttrType = string2Uuid((execution.getVariable("clausesAttributeTypeId") as String).trim())

def dsaAsset = assetApi.addAsset(AddAssetRequest.builder()
    .name(title)
    .displayName(title)
    .domainId(dsaDomain)
    .typeId(dsaType)
    .build())

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(dsaAsset.getId())
    .typeId(clausesAttrType)
    .value((execution.getVariable("legalClauses") ?: "Standard DSA clauses") as String)
    .build())

relationApi.addRelation(AddRelationRequest.builder()
    .sourceId(dsaAsset.getId())
    .targetId(sourceUuid)
    .typeId(relType)
    .build())

execution.setVariable("createdDsaAssetId", dsaAsset.getId().toString())
loggerApi.info("Created & linked Data Sharing Agreement asset " + dsaAsset.getId())
"""
    nodes = [
        BpmnNode("start_dsa", "startEvent", "Request DSA", "Data Consumer", form_key="dsaIntakeForm", form_properties=[
            FormPropertyDef("dsaDomainId", "DSA Domain UUID", "string", "00000000-0000-0000-0000-000000006010", readable=False),
            FormPropertyDef("dsaAssetTypeId", "DSA Asset Type UUID", "string", "00000000-0000-0000-0000-000000031101", readable=False),
            FormPropertyDef("governsRelationTypeId", "Governs Relation Type UUID", "string", "00000000-0000-0000-0000-000000007004", readable=False),
            FormPropertyDef("clausesAttributeTypeId", "Clauses Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003116", readable=False),
            FormPropertyDef("legalUserExpression", "Legal Reviewer Expression", "string", "{role(Privacy Steward)}", readable=False),
            FormPropertyDef("ownerUserExpression", "Data Owner Expression", "string", "{role(Owner)}", readable=False),
        ], x=90, y=105),
        BpmnNode("legal_review", "userTask", "Legal & privacy review", "Legal & Privacy", form_key="dsaLegalReviewForm", candidate_users="${legalUserExpression}", x=280, y=280),
        BpmnNode("gw_legal", "exclusiveGateway", "Legal approved?", "Legal & Privacy", x=500, y=295),
        BpmnNode("owner_review", "userTask", "Data owner sign-off", "Data Owner", form_key="dsaOwnerApprovalForm", candidate_users="${ownerUserExpression}", x=680, y=450),
        BpmnNode("gw_owner", "exclusiveGateway", "Owner approved?", "Data Owner", x=900, y=465),
        BpmnNode("create_dsa_asset", "scriptTask", "Create DSA asset & relation", "Collibra Automation", script=create_dsa_script, x=1080, y=620),
        BpmnNode("end_dsa_active", "endEvent", "DSA active", "Data Consumer", x=1310, y=105),
        BpmnNode("end_dsa_rejected", "endEvent", "DSA rejected", "Data Consumer", x=900, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_dsa", "legal_review"),
        SequenceFlow("f2", "legal_review", "gw_legal"),
        SequenceFlow("f3", "gw_legal", "owner_review", "Approved", "${legalDecision == 'approve'}"),
        SequenceFlow("f4", "gw_legal", "end_dsa_rejected", "Rejected", "${legalDecision != 'approve'}", is_default=True),
        SequenceFlow("f5", "owner_review", "gw_owner"),
        SequenceFlow("f6", "gw_owner", "create_dsa_asset", "Approved", "${ownerDecision == 'approve'}"),
        SequenceFlow("f7", "gw_owner", "end_dsa_rejected", "Rejected", "${ownerDecision != 'approve'}", is_default=True),
        SequenceFlow("f8", "create_dsa_asset", "end_dsa_active"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Two-stage Legal + Data Owner approval that registers a Data Sharing Agreement asset and links it to the source data product.")
    return GovernanceExampleSpec(
        number=11,
        slug="data_sharing_agreement_approval",
        category="Legal & Compliance",
        title=name,
        summary="Routes Data Sharing Agreement requests through Legal & Privacy and Data Owner approvals, then creates the DSA asset, records mandatory clauses, and creates the governance relation.",
        apis_used=["assetApi", "attributeApi", "relationApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Legal & Owner approve DSA", "variables": {"agreementName": "Finance-Analytics DSA 2027", "sourceAssetId": "11111111-1111-1111-1111-111111111111", "consumerOrgName": "BI Team", "expiryDate": "2027-12-31", "legalDecision": "approve", "legalClauses": "No re-distribution.", "ownerDecision": "approve", "ownerNotes": "Approved."}, "expected_end": "end_dsa_active"},
            {"name": "Legal rejects DSA", "variables": {"agreementName": "External Export DSA", "sourceAssetId": "11111111-1111-1111-1111-111111111111", "consumerOrgName": "Vendor", "expiryDate": "2027-12-31", "legalDecision": "reject", "legalClauses": "Missing DPA."}, "expected_end": "end_dsa_rejected"},
        ],
    )


def _ex12_domain_and_community_onboarding() -> GovernanceExampleSpec:
    pid = "domainCommunityOnboarding"
    name = "Domain & Sub-Community Onboarding"
    lanes = ["Business Sponsor", "Governance Architect", "Collibra Automation"]
    forms = [
        FormModel(
            key="domainOnboardForm",
            name="New Domain / Community Request",
            fields=[
                FormField("parentCommunityId", "Parent Community UUID", "string", True),
                FormField("newDomainName", "Proposed Domain Name", "string", True),
                FormField("domainDescription", "Domain Scope & Purpose", "multilineText", True),
                FormField("initialStewardId", "Initial Data Steward", "user", True),
            ],
            outcomes=[FormOutcome("Submit Onboarding Request", "submit", primary=True)],
        ),
        FormModel(
            key="architectApproveDomainForm",
            name="Operating Model Architect Review",
            fields=[
                FormField("architectDecision", "Architect Decision", "dropdown", True, values=[{"id": "approve", "name": "Approve & Provision"}, {"id": "reject", "name": "Reject"}]),
                FormField("architectNotes", "Operating Model Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Review", "submit", primary=True)],
        ),
    ]
    provision_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.domain.AddDomainRequest
import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest
import com.collibra.dgc.core.api.model.ResourceType

def parentComm = string2Uuid((execution.getVariable("parentCommunityId") as String).trim())
def domainType = string2Uuid((execution.getVariable("defaultDomainTypeId") as String).trim())
def stewardId = string2Uuid((execution.getVariable("initialStewardId") as String).trim())
def stewardRole = string2Uuid((execution.getVariable("stewardRoleId") as String).trim())

def createdDomain = domainApi.addDomain(AddDomainRequest.builder()
    .name((execution.getVariable("newDomainName") as String).trim())
    .description((execution.getVariable("domainDescription") ?: "") as String)
    .communityId(parentComm)
    .typeId(domainType)
    .build())

responsibilityApi.addResponsibility(AddResponsibilityRequest.builder()
    .resourceId(createdDomain.getId())
    .resourceType(ResourceType.Domain)
    .roleId(stewardRole)
    .ownerId(stewardId)
    .build())

execution.setVariable("createdDomainId", createdDomain.getId().toString())
loggerApi.info("Onboarded new Collibra domain " + createdDomain.getId() + " with steward " + stewardId)
"""
    nodes = [
        BpmnNode("start_domain", "startEvent", "Request new domain", "Business Sponsor", form_key="domainOnboardForm", form_properties=[
            FormPropertyDef("defaultDomainTypeId", "Domain Type UUID", "string", "00000000-0000-0000-0000-000000030001", readable=False),
            FormPropertyDef("stewardRoleId", "Data Steward Role UUID", "string", "00000000-0000-0000-0000-000000005040", readable=False),
            FormPropertyDef("architectUserExpression", "Architect Expression", "string", "{role(Community Manager)}", readable=False),
        ], x=90, y=105),
        BpmnNode("architect_review", "userTask", "Architect validates operating model", "Governance Architect", form_key="architectApproveDomainForm", candidate_users="${architectUserExpression}", x=300, y=280),
        BpmnNode("gw_arch", "exclusiveGateway", "Approved?", "Governance Architect", x=530, y=295),
        BpmnNode("provision_domain", "scriptTask", "Create Domain & assign steward", "Collibra Automation", script=provision_script, x=720, y=450),
        BpmnNode("end_onboarded", "endEvent", "Domain onboarded", "Business Sponsor", x=960, y=105),
        BpmnNode("end_rejected", "endEvent", "Request rejected", "Business Sponsor", x=720, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_domain", "architect_review"),
        SequenceFlow("f2", "architect_review", "gw_arch"),
        SequenceFlow("f3", "gw_arch", "provision_domain", "Approve", "${architectDecision == 'approve'}"),
        SequenceFlow("f4", "gw_arch", "end_rejected", "Reject", "${architectDecision != 'approve'}", is_default=True),
        SequenceFlow("f5", "provision_domain", "end_onboarded"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Governs Collibra operating model expansion by creating approved Domains and assigning initial Data Stewards.")
    return GovernanceExampleSpec(
        number=12,
        slug="domain_and_community_onboarding",
        category="Operating Model",
        title=name,
        summary="Provisions new Collibra Domains under a parent Community after Governance Architect review and automatically assigns the initial Data Steward responsibility.",
        apis_used=["domainApi", "responsibilityApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Domain approved & provisioned", "variables": {"parentCommunityId": "11111111-1111-1111-1111-111111111111", "newDomainName": "Finance ESG Glossary", "domainDescription": "ESG terms", "initialStewardId": "22222222-2222-2222-2222-222222222222", "architectDecision": "approve", "architectNotes": "Fits taxonomy."}, "expected_end": "end_onboarded"},
            {"name": "Domain rejected", "variables": {"parentCommunityId": "11111111-1111-1111-1111-111111111111", "newDomainName": "Dup Domain", "domainDescription": "Dup", "initialStewardId": "22222222-2222-2222-2222-222222222222", "architectDecision": "reject", "architectNotes": "Use existing domain."}, "expected_end": "end_rejected"},
        ],
    )


def _ex13_metadata_schema_drift_impact_review() -> GovernanceExampleSpec:
    pid = "metadataSchemaDriftImpactReview"
    name = "Metadata Schema Drift Impact Review"
    lanes = ["Ingestion / CI Trigger", "Technical Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="schemaDriftEventForm",
            name="Schema Drift Event",
            fields=[
                FormField("assetId", "Impacted Table / Dataset UUID", "string", True),
                FormField("driftType", "Drift Severity", "dropdown", True, values=[{"id": "breaking", "name": "Breaking (Column Dropped / Type Changed)"}, {"id": "additive", "name": "Additive (New Column)"}]),
                FormField("driftDetails", "Schema Diff Details", "multilineText", True),
            ],
            outcomes=[FormOutcome("Analyze Impact", "analyze", primary=True)],
        ),
        FormModel(
            key="driftResolutionForm",
            name="Schema Drift Sign-Off",
            fields=[
                FormField("downstreamImpactCount", "Downstream Linked Assets", "integer", False, writable=False),
                FormField("driftResolution", "Resolution", "dropdown", True, values=[{"id": "accept_drift", "name": "Accept Schema Update"}, {"id": "open_blocker", "name": "Block Release & Open Issue"}]),
                FormField("resolutionNotes", "Technical Steward Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Sign-Off", "submit", primary=True)],
        ),
    ]
    analyze_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.relation.FindRelationsRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def downstream = relationApi.findRelations(FindRelationsRequest.builder().sourceId(assetUuid).limit(300).build()).getResults() ?: []
String driftType = (execution.getVariable("driftType") ?: "additive") as String
boolean needsReview = "breaking".equalsIgnoreCase(driftType) || !downstream.isEmpty()
execution.setVariable("downstreamImpactCount", downstream.size())
execution.setVariable("driftReviewRequired", needsReview)
def recipients = users.getUserIds((execution.getVariable("technicalStewardExpression") ?: "{role(Technical Steward)}") as String)
if (needsReview && recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
}
"""
    issue_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.issue.AddIssueRequest

def issue = issueApi.addIssue(AddIssueRequest.builder()
    .name("Breaking Schema Drift Blocker - " + execution.getVariable("assetId"))
    .description((execution.getVariable("driftDetails") ?: "") + " | " + (execution.getVariable("resolutionNotes") ?: ""))
    .typeId(string2Uuid((execution.getVariable("issueTypeId") as String).trim()))
    .responsibleCommunityId(string2Uuid((execution.getVariable("issueCommunityId") as String).trim()))
    .priority("Blocking")
    .build())
execution.setVariable("driftBlockerIssueId", issue ? issue.getId().toString() : "")
"""
    nodes = [
        BpmnNode("start_drift", "startEvent", "Schema drift detected", "Ingestion / CI Trigger", form_key="schemaDriftEventForm", form_properties=[
            FormPropertyDef("issueTypeId", "Issue Type UUID", "string", "00000000-0000-0000-0000-000000031001", readable=False),
            FormPropertyDef("issueCommunityId", "Issue Community UUID", "string", "00000000-0000-0000-0000-000000006001", readable=False),
            FormPropertyDef("technicalStewardExpression", "Technical Steward Expression", "string", "{role(Technical Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("analyze_drift", "scriptTask", "Check downstream lineage & alert", "Collibra Automation", script=analyze_script, x=250, y=450),
        BpmnNode("gw_drift_review", "exclusiveGateway", "Review required?", "Collibra Automation", x=480, y=465),
        BpmnNode("steward_drift_review", "userTask", "Technical steward reviews drift", "Technical Steward", form_key="driftResolutionForm", candidate_users="${technicalStewardExpression}", x=660, y=280),
        BpmnNode("gw_drift_decision", "exclusiveGateway", "Open blocker?", "Technical Steward", x=890, y=295),
        BpmnNode("open_drift_issue", "scriptTask", "Open Blocking schema issue", "Collibra Automation", script=issue_script, x=1060, y=450),
        BpmnNode("end_low_impact", "endEvent", "Additive drift logged", "Ingestion / CI Trigger", x=660, y=105),
        BpmnNode("end_accepted", "endEvent", "Drift accepted", "Ingestion / CI Trigger", x=1060, y=105),
        BpmnNode("end_blocked", "endEvent", "Blocker issue created", "Ingestion / CI Trigger", x=1290, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_drift", "analyze_drift"),
        SequenceFlow("f2", "analyze_drift", "gw_drift_review"),
        SequenceFlow("f3", "gw_drift_review", "steward_drift_review", "Review required", "${driftReviewRequired == true}"),
        SequenceFlow("f4", "gw_drift_review", "end_low_impact", "Low impact", "${driftReviewRequired != true}", is_default=True),
        SequenceFlow("f5", "steward_drift_review", "gw_drift_decision"),
        SequenceFlow("f6", "gw_drift_decision", "open_drift_issue", "Block", "${driftResolution == 'open_blocker'}"),
        SequenceFlow("f7", "gw_drift_decision", "end_accepted", "Accept", "${driftResolution != 'open_blocker'}", is_default=True),
        SequenceFlow("f8", "open_drift_issue", "end_blocked"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Assesses breaking schema drift against downstream relations, emails stewards, and creates Blocking governance issues when needed.")
    return GovernanceExampleSpec(
        number=13,
        slug="metadata_schema_drift_impact_review",
        category="Technical Metadata",
        title=name,
        summary="Assesses downstream lineage impact on breaking schema changes via RelationApi, alerts stewards via Mail bean, and opens Blocking Issues via IssueApi when release impact is unacceptable.",
        apis_used=["relationApi", "mail", "users", "issueApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Low-impact additive drift", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "driftType": "additive", "driftDetails": "Added optional col", "driftReviewRequired": False}, "expected_end": "end_low_impact"},
            {"name": "Breaking drift opens blocker issue", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "driftType": "breaking", "driftDetails": "Dropped customer_id", "driftReviewRequired": True, "driftResolution": "open_blocker", "resolutionNotes": "Breaks regulatory report."}, "expected_end": "end_blocked"},
        ],
    )


def _ex14_reference_data_code_value_change() -> GovernanceExampleSpec:
    pid = "referenceDataCodeValueChange"
    name = "Reference Data Code Value Change Control"
    lanes = ["Requester", "Reference Data Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="codeValueChangeForm",
            name="Propose Code Value",
            fields=[
                FormField("codeSetDomainId", "Code Set Domain UUID", "string", True),
                FormField("codeValue", "Code Value", "string", True),
                FormField("codeDescription", "Code Meaning / Description", "multilineText", True),
                FormField("mappedTargetAssetId", "Crosswalk Target Code UUID (optional)", "string", False),
            ],
            outcomes=[FormOutcome("Submit Code Value", "submit", primary=True)],
        ),
        FormModel(
            key="codeValueApprovalForm",
            name="Reference Data Steward Approval",
            fields=[
                FormField("codeApprovalDecision", "Decision", "dropdown", True, values=[{"id": "approve", "name": "Approve & Publish"}, {"id": "reject", "name": "Reject"}]),
                FormField("stewardNotes", "Review Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Decision", "submit", primary=True)],
        ),
    ]
    publish_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest

String code = (execution.getVariable("codeValue") as String).trim()
def domainUuid = string2Uuid((execution.getVariable("codeSetDomainId") as String).trim())
def codeTypeUuid = string2Uuid((execution.getVariable("codeValueAssetTypeId") as String).trim())
def descAttrType = string2Uuid((execution.getVariable("descriptionAttributeTypeId") as String).trim())

def created = assetApi.addAsset(AddAssetRequest.builder()
    .name(code)
    .displayName(code)
    .domainId(domainUuid)
    .typeId(codeTypeUuid)
    .build())

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(created.getId())
    .typeId(descAttrType)
    .value((execution.getVariable("codeDescription") ?: "") as String)
    .build())

String targetId = (execution.getVariable("mappedTargetAssetId") ?: "") as String
if (targetId.trim()) {
    relationApi.addRelation(AddRelationRequest.builder()
        .sourceId(created.getId())
        .targetId(string2Uuid(targetId.trim()))
        .typeId(string2Uuid((execution.getVariable("crosswalkRelationTypeId") as String).trim()))
        .build())
}
execution.setVariable("publishedCodeAssetId", created.getId().toString())
"""
    nodes = [
        BpmnNode("start_code", "startEvent", "Propose code value", "Requester", form_key="codeValueChangeForm", form_properties=[
            FormPropertyDef("codeValueAssetTypeId", "Code Value Asset Type UUID", "string", "00000000-0000-0000-0000-000000031002", readable=False),
            FormPropertyDef("descriptionAttributeTypeId", "Description Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003114", readable=False),
            FormPropertyDef("crosswalkRelationTypeId", "Crosswalk Relation Type UUID", "string", "00000000-0000-0000-0000-000000007004", readable=False),
            FormPropertyDef("refDataStewardExpression", "Ref Data Steward Expression", "string", "{role(Data Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("steward_approve_code", "userTask", "Reference Data Steward approves", "Reference Data Steward", form_key="codeValueApprovalForm", candidate_users="${refDataStewardExpression}", x=300, y=280),
        BpmnNode("gw_code_ok", "exclusiveGateway", "Approved?", "Reference Data Steward", x=530, y=295),
        BpmnNode("publish_code", "scriptTask", "Create Code Value & crosswalk", "Collibra Automation", script=publish_script, x=720, y=450),
        BpmnNode("end_published", "endEvent", "Code value published", "Requester", x=960, y=105),
        BpmnNode("end_rejected", "endEvent", "Code change rejected", "Requester", x=720, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_code", "steward_approve_code"),
        SequenceFlow("f2", "steward_approve_code", "gw_code_ok"),
        SequenceFlow("f3", "gw_code_ok", "publish_code", "Approve", "${codeApprovalDecision == 'approve'}"),
        SequenceFlow("f4", "gw_code_ok", "end_rejected", "Reject", "${codeApprovalDecision != 'approve'}", is_default=True),
        SequenceFlow("f5", "publish_code", "end_published"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Governs Reference Data Code Value creation, description attributes, and optional crosswalk relation publishing.")
    return GovernanceExampleSpec(
        number=14,
        slug="reference_data_code_value_change",
        category="Reference Data",
        title=name,
        summary="Controls Reference Data Code Value additions and crosswalk mappings with Reference Data Steward approval before creating assets, descriptions, and relations.",
        apis_used=["assetApi", "attributeApi", "relationApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Code value published", "variables": {"codeSetDomainId": "11111111-1111-1111-1111-111111111111", "codeValue": "ISO-IN", "codeDescription": "India", "codeApprovalDecision": "approve", "stewardNotes": "Valid ISO code."}, "expected_end": "end_published"},
            {"name": "Code value rejected", "variables": {"codeSetDomainId": "11111111-1111-1111-1111-111111111111", "codeValue": "BAD", "codeDescription": "Invalid", "codeApprovalDecision": "reject", "stewardNotes": "Not ISO compliant."}, "expected_end": "end_rejected"},
        ],
    )


def _ex15_ai_model_and_dataset_risk_approval() -> GovernanceExampleSpec:
    pid = "aiModelDatasetRiskApproval"
    name = "AI Model & Training Dataset Risk Approval"
    lanes = ["ML Engineer", "AI Risk & Ethics Committee", "Collibra Automation"]
    forms = [
        FormModel(
            key="aiModelIntakeForm",
            name="AI Model Governance Intake",
            fields=[
                FormField("assetId", "AI Model Asset UUID", "string", True),
                FormField("trainingDatasetId", "Primary Training Dataset UUID", "string", True),
                FormField("aiRiskTier", "EU AI Act / Internal Risk Tier", "dropdown", True, values=[{"id": "minimal", "name": "Minimal Risk"}, {"id": "limited", "name": "Limited Risk"}, {"id": "high", "name": "High Risk"}]),
                FormField("modelCardSummary", "Model Purpose & Bias Controls", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit AI Model", "submit", primary=True)],
        ),
        FormModel(
            key="aiEthicsReviewForm",
            name="AI Risk & Ethics Approval",
            fields=[
                FormField("ethicsDecision", "Committee Decision", "dropdown", True, values=[{"id": "approve", "name": "Approve for Production"}, {"id": "reject", "name": "Reject / Hold"}]),
                FormField("ethicsConditions", "Risk Controls & Monitoring Conditions", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Decision", "submit", primary=True)],
        ),
    ]
    certify_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest

def modelUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def datasetUuid = string2Uuid((execution.getVariable("trainingDatasetId") as String).trim())

relationApi.addRelation(AddRelationRequest.builder()
    .sourceId(modelUuid)
    .targetId(datasetUuid)
    .typeId(string2Uuid((execution.getVariable("trainedOnRelationTypeId") as String).trim()))
    .build())

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(modelUuid)
    .typeId(string2Uuid((execution.getVariable("aiRiskAttributeTypeId") as String).trim()))
    .value("Tier=" + execution.getVariable("aiRiskTier") + " | Controls=" + (execution.getVariable("ethicsConditions") ?: "Standard"))
    .build())

assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(modelUuid)
    .statusId(string2Uuid((execution.getVariable("approvedStatusId") as String).trim()))
    .build())
execution.setVariable("aiModelCertified", true)
"""
    nodes = [
        BpmnNode("start_ai", "startEvent", "Submit AI model", "ML Engineer", form_key="aiModelIntakeForm", form_properties=[
            FormPropertyDef("trainedOnRelationTypeId", "Trained-On Relation Type UUID", "string", "00000000-0000-0000-0000-000000007004", readable=False),
            FormPropertyDef("aiRiskAttributeTypeId", "AI Risk Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003116", readable=False),
            FormPropertyDef("approvedStatusId", "Approved Status UUID", "string", "00000000-0000-0000-0000-000000005009", readable=False),
            FormPropertyDef("aiEthicsUserExpression", "AI Risk Committee Expression", "string", "{role(Privacy Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("gw_ai_tier", "exclusiveGateway", "High/Limited risk?", "Collibra Automation", x=270, y=465),
        BpmnNode("ethics_review", "userTask", "AI Risk & Ethics review", "AI Risk & Ethics Committee", form_key="aiEthicsReviewForm", candidate_users="${aiEthicsUserExpression}", x=460, y=280),
        BpmnNode("gw_ethics_ok", "exclusiveGateway", "Committee approved?", "AI Risk & Ethics Committee", x=690, y=295),
        BpmnNode("certify_ai_model", "scriptTask", "Link training data & certify model", "Collibra Automation", script=certify_script, x=880, y=450),
        BpmnNode("end_ai_approved", "endEvent", "AI model certified", "ML Engineer", x=1120, y=105),
        BpmnNode("end_ai_rejected", "endEvent", "AI model blocked", "ML Engineer", x=880, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_ai", "gw_ai_tier"),
        SequenceFlow("f2", "gw_ai_tier", "certify_ai_model", "Minimal risk fast-track", "${aiRiskTier == 'minimal'}"),
        SequenceFlow("f3", "gw_ai_tier", "ethics_review", "Limited / High risk", "${aiRiskTier != 'minimal'}", is_default=True),
        SequenceFlow("f4", "ethics_review", "gw_ethics_ok"),
        SequenceFlow("f5", "gw_ethics_ok", "certify_ai_model", "Approved", "${ethicsDecision == 'approve'}"),
        SequenceFlow("f6", "gw_ethics_ok", "end_ai_rejected", "Rejected", "${ethicsDecision != 'approve'}", is_default=True),
        SequenceFlow("f7", "certify_ai_model", "end_ai_approved"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="AI Model governance workflow routing Limited/High-risk models through AI Ethics Committee review and linking training dataset lineage.")
    return GovernanceExampleSpec(
        number=15,
        slug="ai_model_and_dataset_risk_approval",
        category="AI Governance",
        title=name,
        summary="Fast-tracks minimal-risk AI models while routing limited/high-risk models through AI Risk & Ethics review, linking training dataset lineage via RelationApi and recording risk controls.",
        apis_used=["assetApi", "attributeApi", "relationApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Minimal risk fast-track certified", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "trainingDatasetId": "22222222-2222-2222-2222-222222222222", "aiRiskTier": "minimal", "modelCardSummary": "Internal search ranking"}, "expected_end": "end_ai_approved"},
            {"name": "High risk model approved by committee", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "trainingDatasetId": "22222222-2222-2222-2222-222222222222", "aiRiskTier": "high", "modelCardSummary": "Credit scoring", "ethicsDecision": "approve", "ethicsConditions": "Monthly fairness drift audit."}, "expected_end": "end_ai_approved"},
        ],
    )


def _ex16_data_retention_policy_exception() -> GovernanceExampleSpec:
    pid = "dataRetentionPolicyException"
    name = "Data Retention Policy Exception"
    lanes = ["Data Owner", "Legal / Compliance", "Collibra Automation"]
    forms = [
        FormModel(
            key="retentionExceptionForm",
            name="Request Retention Exception",
            fields=[
                FormField("assetId", "Data Asset / Domain UUID", "string", True),
                FormField("requestedExtensionMonths", "Requested Extension (Months)", "integer", True, default="12"),
                FormField("legalHoldReason", "Regulatory / Business Justification", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Exception", "submit", primary=True)],
        ),
        FormModel(
            key="retentionComplianceReviewForm",
            name="Legal & Compliance Exception Review",
            fields=[
                FormField("complianceDecision", "Decision", "dropdown", True, values=[{"id": "approve", "name": "Grant Time-Bound Exception"}, {"id": "reject", "name": "Deny Exception"}]),
                FormField("compensatingControls", "Required Controls & Purge Deadline", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Ruling", "submit", primary=True)],
        ),
    ]
    record_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String details = "Retention Exception (" + execution.getVariable("requestedExtensionMonths") + "m): " + (execution.getVariable("compensatingControls") ?: "")
attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(assetUuid)
    .typeId(string2Uuid((execution.getVariable("exceptionAttributeTypeId") as String).trim()))
    .value(details)
    .build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Approved " + details)
    .build())
execution.setVariable("retentionExceptionLogged", true)
"""
    nodes = [
        BpmnNode("start_ret_exc", "startEvent", "Request retention exception", "Data Owner", form_key="retentionExceptionForm", form_properties=[
            FormPropertyDef("exceptionAttributeTypeId", "Exception Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003116", readable=False),
            FormPropertyDef("complianceUserExpression", "Compliance Officer Expression", "string", "{role(Privacy Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("compliance_review", "userTask", "Legal/Compliance evaluates exception", "Legal / Compliance", form_key="retentionComplianceReviewForm", candidate_users="${complianceUserExpression}", x=300, y=280),
        BpmnNode("gw_exc_ok", "exclusiveGateway", "Exception granted?", "Legal / Compliance", x=530, y=295),
        BpmnNode("record_exception", "scriptTask", "Stamp exception attribute & audit", "Collibra Automation", script=record_script, x=720, y=450),
        BpmnNode("end_granted", "endEvent", "Exception granted", "Data Owner", x=960, y=105),
        BpmnNode("end_denied", "endEvent", "Exception denied", "Data Owner", x=720, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_ret_exc", "compliance_review"),
        SequenceFlow("f2", "compliance_review", "gw_exc_ok"),
        SequenceFlow("f3", "gw_exc_ok", "record_exception", "Granted", "${complianceDecision == 'approve'}"),
        SequenceFlow("f4", "gw_exc_ok", "end_denied", "Denied", "${complianceDecision != 'approve'}", is_default=True),
        SequenceFlow("f5", "record_exception", "end_granted"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Governs time-bound data retention policy exceptions with Legal/Compliance ruling and audit attribute stamping.")
    return GovernanceExampleSpec(
        number=16,
        slug="data_retention_policy_exception",
        category="Risk & Retention",
        title=name,
        summary="Tracks formal requests to extend data retention past standard purge schedules, routes to Legal/Compliance, and stamps approved compensating controls via AttributeApi and CommentApi.",
        apis_used=["attributeApi", "commentApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Exception granted", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "requestedExtensionMonths": "12", "legalHoldReason": "Tax audit hold", "complianceDecision": "approve", "compensatingControls": "Encrypted cold archive."}, "expected_end": "end_granted"},
            {"name": "Exception denied", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "requestedExtensionMonths": "36", "legalHoldReason": "Convenience", "complianceDecision": "reject", "compensatingControls": "Purge on schedule."}, "expected_end": "end_denied"},
        ],
    )


def _ex17_duplicate_asset_detection_and_merge() -> GovernanceExampleSpec:
    pid = "duplicateAssetDetectionMerge"
    name = "Duplicate Asset Detection & Consolidation"
    lanes = ["Catalog Steward", "Business Owner", "Collibra Automation"]
    forms = [
        FormModel(
            key="duplicateSearchForm",
            name="Search Potential Duplicate Assets",
            fields=[
                FormField("assetId", "Candidate Asset UUID", "string", True),
                FormField("searchTerm", "Name / Keyword to Match", "string", True),
            ],
            outcomes=[FormOutcome("Scan Duplicates", "scan", primary=True)],
        ),
        FormModel(
            key="duplicateMergeDecisionForm",
            name="Confirm Canonical Asset & Merge",
            fields=[
                FormField("duplicateSummary", "Potential Duplicates Found", "multilineText", False, writable=False),
                FormField("mergeDecision", "Action", "dropdown", True, values=[{"id": "consolidate", "name": "Deprecate Duplicate & Link to Survivor"}, {"id": "distinct", "name": "Keep Separate (Not Duplicate)"}]),
                FormField("survivorAssetId", "Canonical Survivor Asset UUID", "string", False),
                FormField("mergeNotes", "Consolidation Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Apply Decision", "apply", primary=True)],
        ),
    ]
    find_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.MatchMode
import com.collibra.dgc.core.api.dto.instance.asset.FindAssetsRequest

String candidateId = (execution.getVariable("assetId") as String).trim()
String keyword = (execution.getVariable("searchTerm") as String).trim()
def matches = assetApi.findAssets(FindAssetsRequest.builder()
    .name(keyword)
    .nameMatchMode(MatchMode.ANYWHERE)
    .limit(50)
    .build()).getResults() ?: []
def others = matches.findAll { it.getId().toString() != candidateId }
execution.setVariable("duplicateCount", others.size())
execution.setVariable("duplicatesFound", !others.isEmpty())
execution.setVariable("duplicateSummary", others.collect { it.getName() + " (" + it.getId() + ")" }.join("; "))
"""
    merge_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest
import com.collibra.dgc.core.api.model.ResourceType

def dupUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String survivorRaw = (execution.getVariable("survivorAssetId") ?: "") as String
if (survivorRaw.trim()) {
    relationApi.addRelation(AddRelationRequest.builder()
        .sourceId(string2Uuid(survivorRaw.trim()))
        .targetId(dupUuid)
        .typeId(string2Uuid((execution.getVariable("replacesRelationTypeId") as String).trim()))
        .build())
}
assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(dupUuid)
    .statusId(string2Uuid((execution.getVariable("obsoleteStatusId") as String).trim()))
    .build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(dupUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Consolidated duplicate into survivor " + survivorRaw + ": " + (execution.getVariable("mergeNotes") ?: ""))
    .build())
execution.setVariable("duplicateConsolidated", true)
"""
    nodes = [
        BpmnNode("start_dup", "startEvent", "Check for duplicates", "Catalog Steward", form_key="duplicateSearchForm", form_properties=[
            FormPropertyDef("replacesRelationTypeId", "Replaces Relation Type UUID", "string", "00000000-0000-0000-0000-000000007004", readable=False),
            FormPropertyDef("obsoleteStatusId", "Obsolete Status UUID", "string", "00000000-0000-0000-0000-000000005011", readable=False),
            FormPropertyDef("ownerUserExpression", "Business Owner Expression", "string", "{role(Owner)}", readable=False),
        ], x=90, y=105),
        BpmnNode("find_dups", "scriptTask", "Search matching assets", "Collibra Automation", script=find_script, x=250, y=450),
        BpmnNode("gw_dups", "exclusiveGateway", "Duplicates found?", "Collibra Automation", x=480, y=465),
        BpmnNode("confirm_merge", "userTask", "Owner confirms survivor asset", "Business Owner", form_key="duplicateMergeDecisionForm", candidate_users="${ownerUserExpression}", x=660, y=280),
        BpmnNode("gw_merge", "exclusiveGateway", "Consolidate?", "Business Owner", x=890, y=295),
        BpmnNode("apply_merge", "scriptTask", "Link survivor & mark duplicate Obsolete", "Collibra Automation", script=merge_script, x=1080, y=450),
        BpmnNode("end_unique", "endEvent", "No duplicates", "Catalog Steward", x=660, y=105),
        BpmnNode("end_distinct", "endEvent", "Confirmed distinct", "Catalog Steward", x=1080, y=105),
        BpmnNode("end_merged", "endEvent", "Duplicate consolidated", "Catalog Steward", x=1310, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_dup", "find_dups"),
        SequenceFlow("f2", "find_dups", "gw_dups"),
        SequenceFlow("f3", "gw_dups", "confirm_merge", "Matches found", "${duplicatesFound == true}"),
        SequenceFlow("f4", "gw_dups", "end_unique", "Unique", "${duplicatesFound != true}", is_default=True),
        SequenceFlow("f5", "confirm_merge", "gw_merge"),
        SequenceFlow("f6", "gw_merge", "apply_merge", "Consolidate", "${mergeDecision == 'consolidate'}"),
        SequenceFlow("f7", "gw_merge", "end_distinct", "Keep distinct", "${mergeDecision != 'consolidate'}", is_default=True),
        SequenceFlow("f8", "apply_merge", "end_merged"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Detects potential duplicate Collibra assets, confirms canonical survivor with Business Owner, links them via RelationApi, and retires the duplicate.")
    return GovernanceExampleSpec(
        number=17,
        slug="duplicate_asset_detection_and_merge",
        category="Catalog Hygiene",
        title=name,
        summary="Searches for duplicate assets via AssetApi.findAssets (MatchMode.ANYWHERE), confirms canonical survivor with the Business Owner, links survivor to duplicate, and sets the duplicate to Obsolete.",
        apis_used=["assetApi", "relationApi", "commentApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Unique asset", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "searchTerm": "Revenue", "duplicatesFound": False}, "expected_end": "end_unique"},
            {"name": "Duplicate consolidated", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "searchTerm": "Revenue", "duplicatesFound": True, "mergeDecision": "consolidate", "survivorAssetId": "22222222-2222-2222-2222-222222222222", "mergeNotes": "Merged into golden term."}, "expected_end": "end_merged"},
        ],
    )


def _ex18_user_group_membership_governance() -> GovernanceExampleSpec:
    pid = "userGroupMembershipGovernance"
    name = "User Group Membership Provisioning & Removal"
    lanes = ["Requester", "Group Owner / Admin", "Collibra Automation"]
    forms = [
        FormModel(
            key="groupMembershipRequestForm",
            name="Collibra User Group Access Request",
            fields=[
                FormField("targetUserId", "Target User", "user", True),
                FormField("targetGroupId", "Target User Group", "group", True),
                FormField("membershipAction", "Action", "dropdown", True, values=[{"id": "add", "name": "Add to Group"}, {"id": "remove", "name": "Remove from Group"}]),
                FormField("businessReason", "Business Justification", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Request", "submit", primary=True)],
        ),
        FormModel(
            key="groupOwnerApprovalForm",
            name="Group Owner Approval",
            fields=[
                FormField("groupApprovalDecision", "Decision", "dropdown", True, values=[{"id": "approve", "name": "Approve"}, {"id": "reject", "name": "Reject"}]),
                FormField("approverNotes", "Approver Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Decision", "submit", primary=True)],
        ),
    ]
    apply_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.usergroup.AddUsersToUserGroupRequest
import com.collibra.dgc.core.api.dto.usergroup.RemoveUsersFromUserGroupRequest

def userUuid = string2Uuid((execution.getVariable("targetUserId") as String).trim())
def groupUuid = string2Uuid((execution.getVariable("targetGroupId") as String).trim())
String action = (execution.getVariable("membershipAction") ?: "add") as String

if ("remove".equalsIgnoreCase(action)) {
    userGroupApi.removeUsersFromUserGroup(RemoveUsersFromUserGroupRequest.builder()
        .userGroupId(groupUuid)
        .userIds([userUuid])
        .build())
} else {
    userGroupApi.addUsersToUserGroup(AddUsersToUserGroupRequest.builder()
        .userGroupId(groupUuid)
        .userIds([userUuid])
        .build())
}
execution.setVariable("groupMembershipUpdated", true)
loggerApi.info("Group membership action '" + action + "' executed for user " + userUuid + " in group " + groupUuid)
"""
    nodes = [
        BpmnNode("start_group", "startEvent", "Request group change", "Requester", form_key="groupMembershipRequestForm", form_properties=[
            FormPropertyDef("groupOwnerUserExpression", "Group Owner Expression", "string", "{role(Sysadmin)}", readable=False),
        ], x=90, y=105),
        BpmnNode("owner_approve_group", "userTask", "Group owner approves request", "Group Owner / Admin", form_key="groupOwnerApprovalForm", candidate_users="${groupOwnerUserExpression}", x=300, y=280),
        BpmnNode("gw_group_ok", "exclusiveGateway", "Approved?", "Group Owner / Admin", x=530, y=295),
        BpmnNode("apply_group_change", "scriptTask", "Update Collibra user group", "Collibra Automation", script=apply_script, x=720, y=450),
        BpmnNode("end_updated", "endEvent", "Membership updated", "Requester", x=960, y=105),
        BpmnNode("end_rejected", "endEvent", "Request rejected", "Requester", x=720, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_group", "owner_approve_group"),
        SequenceFlow("f2", "owner_approve_group", "gw_group_ok"),
        SequenceFlow("f3", "gw_group_ok", "apply_group_change", "Approve", "${groupApprovalDecision == 'approve'}"),
        SequenceFlow("f4", "gw_group_ok", "end_rejected", "Reject", "${groupApprovalDecision != 'approve'}", is_default=True),
        SequenceFlow("f5", "apply_group_change", "end_updated"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Governs Collibra User Group additions and removals via UserGroupApi.")
    return GovernanceExampleSpec(
        number=18,
        slug="user_group_membership_governance",
        category="Access & RBAC",
        title=name,
        summary="Manages audited requests to add or remove users from Collibra User Groups with Group Owner approval and automated execution via UserGroupApi.",
        apis_used=["userGroupApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Add to group approved", "variables": {"targetUserId": "11111111-1111-1111-1111-111111111111", "targetGroupId": "22222222-2222-2222-2222-222222222222", "membershipAction": "add", "businessReason": "New steward", "groupApprovalDecision": "approve", "approverNotes": "Approved."}, "expected_end": "end_updated"},
            {"name": "Group request rejected", "variables": {"targetUserId": "11111111-1111-1111-1111-111111111111", "targetGroupId": "22222222-2222-2222-2222-222222222222", "membershipAction": "add", "businessReason": "Temp", "groupApprovalDecision": "reject", "approverNotes": "Not needed."}, "expected_end": "end_rejected"},
        ],
    )


def _ex19_tag_taxonomy_standardization_merge() -> GovernanceExampleSpec:
    pid = "tagTaxonomyStandardizationMerge"
    name = "Tag Taxonomy Standardization & Merge"
    lanes = ["Catalog User", "Taxonomy Steward", "Collibra Automation"]
    forms = [
        FormModel(
            key="tagMergeProposalForm",
            name="Propose Tag Merge / Standardization",
            fields=[
                FormField("fromTagId", "Deprecated / Synonym Tag UUID", "string", True),
                FormField("toTagId", "Standard Canonical Tag UUID", "string", True),
                FormField("mergeRationale", "Standardization Rationale", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Tag Merge", "submit", primary=True)],
        ),
        FormModel(
            key="taxonomyStewardReviewForm",
            name="Taxonomy Steward Tag Approval",
            fields=[
                FormField("tagMergeDecision", "Decision", "dropdown", True, values=[{"id": "merge", "name": "Approve & Merge Tags"}, {"id": "reject", "name": "Reject Merge"}]),
                FormField("taxonomyNotes", "Steward Notes", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Decision", "submit", primary=True)],
        ),
    ]
    merge_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.tag.MergeTagsRequest

def fromUuid = string2Uuid((execution.getVariable("fromTagId") as String).trim())
def toUuid = string2Uuid((execution.getVariable("toTagId") as String).trim())
tagApi.mergeTags(MergeTagsRequest.builder().fromId(fromUuid).toId(toUuid).build())
execution.setVariable("tagsMerged", true)
loggerApi.info("Merged deprecated tag " + fromUuid + " into canonical tag " + toUuid)
"""
    nodes = [
        BpmnNode("start_tag", "startEvent", "Propose tag merge", "Catalog User", form_key="tagMergeProposalForm", form_properties=[
            FormPropertyDef("taxonomyStewardExpression", "Taxonomy Steward Expression", "string", "{role(Data Steward)}", readable=False),
        ], x=90, y=105),
        BpmnNode("steward_review_tag", "userTask", "Taxonomy steward reviews merge", "Taxonomy Steward", form_key="taxonomyStewardReviewForm", candidate_users="${taxonomyStewardExpression}", x=300, y=280),
        BpmnNode("gw_tag_ok", "exclusiveGateway", "Merge approved?", "Taxonomy Steward", x=530, y=295),
        BpmnNode("execute_tag_merge", "scriptTask", "Merge tags via TagApi", "Collibra Automation", script=merge_script, x=720, y=450),
        BpmnNode("end_tag_merged", "endEvent", "Tags standardized", "Catalog User", x=960, y=105),
        BpmnNode("end_tag_rejected", "endEvent", "Merge rejected", "Catalog User", x=720, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_tag", "steward_review_tag"),
        SequenceFlow("f2", "steward_review_tag", "gw_tag_ok"),
        SequenceFlow("f3", "gw_tag_ok", "execute_tag_merge", "Merge", "${tagMergeDecision == 'merge'}"),
        SequenceFlow("f4", "gw_tag_ok", "end_tag_rejected", "Reject", "${tagMergeDecision != 'merge'}", is_default=True),
        SequenceFlow("f5", "execute_tag_merge", "end_tag_merged"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Governs catalog tag hygiene by merging synonym/unapproved tags into canonical tags via TagApi.mergeTags.")
    return GovernanceExampleSpec(
        number=19,
        slug="tag_taxonomy_standardization_merge",
        category="Catalog Hygiene",
        title=name,
        summary="Eliminates tag sprawl by routing synonym tag consolidation requests to a Taxonomy Steward and executing TagApi.mergeTags upon approval.",
        apis_used=["tagApi", "loggerApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Tags merged", "variables": {"fromTagId": "11111111-1111-1111-1111-111111111111", "toTagId": "22222222-2222-2222-2222-222222222222", "mergeRationale": "Duplicate pii/PII tags", "tagMergeDecision": "merge", "taxonomyNotes": "Keep PII."}, "expected_end": "end_tag_merged"},
            {"name": "Tag merge rejected", "variables": {"fromTagId": "11111111-1111-1111-1111-111111111111", "toTagId": "22222222-2222-2222-2222-222222222222", "mergeRationale": "Test", "tagMergeDecision": "reject", "taxonomyNotes": "Distinct concepts."}, "expected_end": "end_tag_rejected"},
        ],
    )


def _ex20_kpi_and_metric_lineage_certification() -> GovernanceExampleSpec:
    pid = "kpiMetricLineageCertification"
    name = "Executive KPI & Metric Lineage Certification"
    lanes = ["BI / Analytics Author", "Finance / BI Owner", "Collibra Automation"]
    forms = [
        FormModel(
            key="kpiCertificationIntakeForm",
            name="Request Executive KPI Certification",
            fields=[
                FormField("assetId", "KPI / Metric Asset UUID", "string", True),
                FormField("formulaSummary", "Calculation Formula Summary", "multilineText", True),
            ],
            outcomes=[FormOutcome("Check Lineage & Submit", "submit", primary=True)],
        ),
        FormModel(
            key="kpiOwnerSignoffForm",
            name="Executive KPI Owner Certification",
            fields=[
                FormField("lineageAuditSummary", "Upstream Lineage Verification", "multilineText", False, writable=False),
                FormField("kpiDecision", "Certification Decision", "dropdown", True, values=[{"id": "certify", "name": "Certify Gold KPI"}, {"id": "rework", "name": "Reject / Fix Lineage"}]),
                FormField("certificationNotes", "Owner Sign-off Statement", "multilineText", True),
            ],
            outcomes=[FormOutcome("Submit Sign-Off", "submit", primary=True)],
        ),
    ]
    lineage_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.relation.FindRelationsRequest

def kpiUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def relations = relationApi.findRelations(FindRelationsRequest.builder().targetId(kpiUuid).limit(100).build()).getResults() ?: []
boolean hasLineage = !relations.isEmpty()
execution.setVariable("kpiLineagePresent", hasLineage)
execution.setVariable("lineageAuditSummary", hasLineage ? ("Verified " + relations.size() + " upstream source relation(s).") : "No upstream source lineage linked to this KPI.")
"""
    certify_script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.rating.AddRatingRequest

def kpiUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(kpiUuid)
    .statusId(string2Uuid((execution.getVariable("approvedStatusId") as String).trim()))
    .build())
attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(kpiUuid)
    .typeId(string2Uuid((execution.getVariable("formulaAttributeTypeId") as String).trim()))
    .value((execution.getVariable("formulaSummary") ?: "") as String)
    .build())
ratingApi.addRating(AddRatingRequest.builder()
    .assetId(kpiUuid)
    .rating(1.0d)
    .review("Certified Executive Gold KPI: " + (execution.getVariable("certificationNotes") ?: ""))
    .build())
execution.setVariable("kpiGoldCertified", true)
"""
    nodes = [
        BpmnNode("start_kpi", "startEvent", "Submit KPI for certification", "BI / Analytics Author", form_key="kpiCertificationIntakeForm", form_properties=[
            FormPropertyDef("approvedStatusId", "Approved Status UUID", "string", "00000000-0000-0000-0000-000000005009", readable=False),
            FormPropertyDef("formulaAttributeTypeId", "Formula Attribute Type UUID", "string", "00000000-0000-0000-0000-000000003116", readable=False),
            FormPropertyDef("kpiOwnerUserExpression", "Finance/BI Owner Expression", "string", "{role(Owner)}", readable=False),
        ], x=90, y=105),
        BpmnNode("verify_kpi_lineage", "scriptTask", "Verify upstream lineage relations", "Collibra Automation", script=lineage_script, x=250, y=450),
        BpmnNode("gw_lineage_ok", "exclusiveGateway", "Upstream lineage exists?", "Collibra Automation", x=480, y=465),
        BpmnNode("owner_certify_kpi", "userTask", "Finance/BI owner certifies KPI", "Finance / BI Owner", form_key="kpiOwnerSignoffForm", candidate_users="${kpiOwnerUserExpression}", x=660, y=280),
        BpmnNode("gw_kpi_ok", "exclusiveGateway", "Certified?", "Finance / BI Owner", x=890, y=295),
        BpmnNode("stamp_gold_kpi", "scriptTask", "Approve KPI, save formula & rating", "Collibra Automation", script=certify_script, x=1080, y=450),
        BpmnNode("end_missing_lineage", "endEvent", "Blocked - missing lineage", "BI / Analytics Author", x=660, y=105),
        BpmnNode("end_kpi_certified", "endEvent", "Gold KPI certified", "BI / Analytics Author", x=1310, y=105),
        BpmnNode("end_kpi_rejected", "endEvent", "Certification rejected", "BI / Analytics Author", x=1080, y=105),
    ]
    flows = [
        SequenceFlow("f1", "start_kpi", "verify_kpi_lineage"),
        SequenceFlow("f2", "verify_kpi_lineage", "gw_lineage_ok"),
        SequenceFlow("f3", "gw_lineage_ok", "owner_certify_kpi", "Lineage verified", "${kpiLineagePresent == true}"),
        SequenceFlow("f4", "gw_lineage_ok", "end_missing_lineage", "Missing lineage", "${kpiLineagePresent != true}", is_default=True),
        SequenceFlow("f5", "owner_certify_kpi", "gw_kpi_ok"),
        SequenceFlow("f6", "gw_kpi_ok", "stamp_gold_kpi", "Certify", "${kpiDecision == 'certify'}"),
        SequenceFlow("f7", "gw_kpi_ok", "end_kpi_rejected", "Reject", "${kpiDecision != 'certify'}", is_default=True),
        SequenceFlow("f8", "stamp_gold_kpi", "end_kpi_certified"),
    ]
    model = BpmnModel(pid, name, [_pool(pid, name, lanes, nodes)], lanes, nodes, flows, documentation="Certifies Executive KPIs by verifying upstream lineage relations, obtaining BI/Finance Owner sign-off, stamping formula attributes, and awarding a verified rating.")
    return GovernanceExampleSpec(
        number=20,
        slug="kpi_and_metric_lineage_certification",
        category="Executive Analytics",
        title=name,
        summary="Validates upstream lineage relations on an Executive KPI via RelationApi, routes to Finance/BI Owner for Gold certification, updates status/formula attributes, and records a certification rating via RatingApi.",
        apis_used=["relationApi", "assetApi", "attributeApi", "ratingApi"],
        package=WorkflowPackage(model, forms, name),
        simulation_cases=[
            {"name": "Missing lineage blocked", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "formulaSummary": "SUM(rev)", "kpiLineagePresent": False}, "expected_end": "end_missing_lineage"},
            {"name": "Gold KPI certified", "variables": {"assetId": "11111111-1111-1111-1111-111111111111", "formulaSummary": "SUM(net_rev)/COUNT(cust)", "kpiLineagePresent": True, "kpiDecision": "certify", "certificationNotes": "Matches audited GL."}, "expected_end": "end_kpi_certified"},
        ],
    )
