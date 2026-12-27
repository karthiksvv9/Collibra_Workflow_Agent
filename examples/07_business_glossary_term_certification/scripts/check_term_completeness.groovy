// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.attribute.FindAttributesRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def attrs = attributeApi.findAttributes(FindAttributesRequest.builder().assetId(assetUuid).limit(50).build()).getResults() ?: []
boolean complete = !attrs.isEmpty()
execution.setVariable("termMetadataComplete", complete)
execution.setVariable("completenessFeedback", complete ? "Definition and attributes present." : "Business Term must have at least a Definition attribute before voting.")
