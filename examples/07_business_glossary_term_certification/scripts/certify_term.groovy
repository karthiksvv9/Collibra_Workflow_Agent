// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.model.ResourceType

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String statusId = (execution.getVariable("approvedStatusId") ?: "00000000-0000-0000-0000-000000005009") as String
assetApi.changeAsset(ChangeAssetRequest.builder().id(assetUuid).statusId(string2Uuid(statusId.trim())).build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(assetUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Business Term certified via voting approval.")
    .build())
execution.setVariable("termCertified", true)
