// #importFile NONE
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
