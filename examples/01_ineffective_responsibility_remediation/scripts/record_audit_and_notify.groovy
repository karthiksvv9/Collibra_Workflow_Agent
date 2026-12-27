// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

String resourceIdRaw = (execution.getVariable("assetId") ?: "") as String
String resTypeName = (execution.getVariable("targetResourceTypeName") ?: "Asset") as String
String finalStatus = (execution.getVariable("finalRemediationStatus") ?: "remediated") as String
String summary = (execution.getVariable("ineffectiveSummary") ?: "") as String
String notes = (execution.getVariable("stewardJustification") ?: execution.getVariable("managerNotes") ?: "Remediation applied.") as String

if (resourceIdRaw.trim()) {
    ResourceType resType = ResourceType.fromString(resTypeName) ?: ResourceType.Asset
    commentApi.addComment(AddCommentRequest.builder()
        .baseResourceId(string2Uuid(resourceIdRaw.trim()))
        .baseResourceType(resType)
        .content("Ineffective Responsibility Remediation (" + finalStatus + "): " + summary + " | Notes: " + notes)
        .build())
}

def initiatorName = execution.getVariable("startUser")
if (initiatorName) {
    def recipientIds = users.getUserIds("{user(" + initiatorName + ")}")
    if (recipientIds && !recipientIds.isEmpty()) {
        mail.sendMails(recipientIds, "workflow-notification", null, execution)
    }
}
execution.setVariable("auditCommentRecorded", true)
execution.setVariable("notificationSent", true)
loggerApi.info("Ineffective responsibility remediation completed with status=" + finalStatus)
