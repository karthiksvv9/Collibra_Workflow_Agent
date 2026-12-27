// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.comment.AddCommentRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest
import com.collibra.dgc.core.api.model.ResourceType

def dupUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String survivorRaw = (execution.getVariable("survivorAssetId") ?: "") as String
if (survivorRaw.trim()) {
    relationApi.addRelation(AddRelationRequest.builder()
        .sourceId(string2Uuid(survivorRaw.trim()))
        .targetId(dupUuid)
        .typeId(string2Uuid((execution.getVariable("replacesRelationTypeId") as String).trim()))
        .build())
}
assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(dupUuid)
    .statusId(string2Uuid((execution.getVariable("obsoleteStatusId") as String).trim()))
    .build())
commentApi.addComment(AddCommentRequest.builder()
    .baseResourceId(dupUuid)
    .baseResourceType(ResourceType.Asset)
    .content("Consolidated duplicate into survivor " + survivorRaw + ": " + (execution.getVariable("mergeNotes") ?: ""))
    .build())
execution.setVariable("duplicateConsolidated", true)
