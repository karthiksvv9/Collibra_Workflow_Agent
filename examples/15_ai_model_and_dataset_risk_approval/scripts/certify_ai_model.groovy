// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest

def modelUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def datasetUuid = string2Uuid((execution.getVariable("trainingDatasetId") as String).trim())

relationApi.addRelation(AddRelationRequest.builder()
    .sourceId(modelUuid)
    .targetId(datasetUuid)
    .typeId(string2Uuid((execution.getVariable("trainedOnRelationTypeId") as String).trim()))
    .build())

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(modelUuid)
    .typeId(string2Uuid((execution.getVariable("aiRiskAttributeTypeId") as String).trim()))
    .value("Tier=" + execution.getVariable("aiRiskTier") + " | Controls=" + (execution.getVariable("ethicsConditions") ?: "Standard"))
    .build())

assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(modelUuid)
    .statusId(string2Uuid((execution.getVariable("approvedStatusId") as String).trim()))
    .build())
execution.setVariable("aiModelCertified", true)
