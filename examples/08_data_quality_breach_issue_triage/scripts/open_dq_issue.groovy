// #importFile NONE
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
