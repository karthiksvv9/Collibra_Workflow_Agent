// #importFile NONE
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
