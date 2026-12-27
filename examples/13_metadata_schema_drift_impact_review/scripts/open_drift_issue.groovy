// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.issue.AddIssueRequest

def issue = issueApi.addIssue(AddIssueRequest.builder()
    .name("Breaking Schema Drift Blocker - " + execution.getVariable("assetId"))
    .description((execution.getVariable("driftDetails") ?: "") + " | " + (execution.getVariable("resolutionNotes") ?: ""))
    .typeId(string2Uuid((execution.getVariable("issueTypeId") as String).trim()))
    .responsibleCommunityId(string2Uuid((execution.getVariable("issueCommunityId") as String).trim()))
    .priority("Blocking")
    .build())
execution.setVariable("driftBlockerIssueId", issue ? issue.getId().toString() : "")
