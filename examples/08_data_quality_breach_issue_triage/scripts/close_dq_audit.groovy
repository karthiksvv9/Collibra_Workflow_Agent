// #importFile NONE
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
