// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String obsoleteStatusId = (execution.getVariable("obsoleteStatusId") ?: "00000000-0000-0000-0000-000000005011") as String
String reason = (execution.getVariable("retirementReason") ?: "Retired via governance workflow") as String
assetApi.changeAsset(ChangeAssetRequest.builder().id(assetUuid).statusId(string2Uuid(obsoleteStatusId.trim())).build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Asset Retired/Deprecated: " + reason)
    .build())
execution.setVariable("assetRetired", true)
