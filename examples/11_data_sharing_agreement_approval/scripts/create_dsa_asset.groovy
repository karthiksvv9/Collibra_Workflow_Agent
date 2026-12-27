// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest

String title = (execution.getVariable("agreementName") as String).trim()
def dsaDomain = string2Uuid((execution.getVariable("dsaDomainId") as String).trim())
def dsaType = string2Uuid((execution.getVariable("dsaAssetTypeId") as String).trim())
def sourceUuid = string2Uuid((execution.getVariable("sourceAssetId") as String).trim())
def relType = string2Uuid((execution.getVariable("governsRelationTypeId") as String).trim())
def clausesAttrType = string2Uuid((execution.getVariable("clausesAttributeTypeId") as String).trim())

def dsaAsset = assetApi.addAsset(AddAssetRequest.builder()
    .name(title)
    .displayName(title)
    .domainId(dsaDomain)
    .typeId(dsaType)
    .build())

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(dsaAsset.getId())
    .typeId(clausesAttrType)
    .value((execution.getVariable("legalClauses") ?: "Standard DSA clauses") as String)
    .build())

relationApi.addRelation(AddRelationRequest.builder()
    .sourceId(dsaAsset.getId())
    .targetId(sourceUuid)
    .typeId(relType)
    .build())

execution.setVariable("createdDsaAssetId", dsaAsset.getId().toString())
loggerApi.info("Created & linked Data Sharing Agreement asset " + dsaAsset.getId())
