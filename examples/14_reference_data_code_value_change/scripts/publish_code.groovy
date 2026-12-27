// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest

String code = (execution.getVariable("codeValue") as String).trim()
def domainUuid = string2Uuid((execution.getVariable("codeSetDomainId") as String).trim())
def codeTypeUuid = string2Uuid((execution.getVariable("codeValueAssetTypeId") as String).trim())
def descAttrType = string2Uuid((execution.getVariable("descriptionAttributeTypeId") as String).trim())

def created = assetApi.addAsset(AddAssetRequest.builder()
    .name(code)
    .displayName(code)
    .domainId(domainUuid)
    .typeId(codeTypeUuid)
    .build())

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(created.getId())
    .typeId(descAttrType)
    .value((execution.getVariable("codeDescription") ?: "") as String)
    .build())

String targetId = (execution.getVariable("mappedTargetAssetId") ?: "") as String
if (targetId.trim()) {
    relationApi.addRelation(AddRelationRequest.builder()
        .sourceId(created.getId())
        .targetId(string2Uuid(targetId.trim()))
        .typeId(string2Uuid((execution.getVariable("crosswalkRelationTypeId") as String).trim()))
        .build())
}
execution.setVariable("publishedCodeAssetId", created.getId().toString())
