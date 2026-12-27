// #importFile NONE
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
