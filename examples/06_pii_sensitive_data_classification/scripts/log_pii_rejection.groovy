// #importFile NONE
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
