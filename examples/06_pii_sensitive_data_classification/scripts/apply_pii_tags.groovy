// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.AddAssetTagsRequest
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
String sensitivity = (execution.getVariable("proposedSensitivity") ?: "PII-High") as String
String attrTypeId = (execution.getVariable("classificationAttributeTypeId") ?: "00000000-0000-0000-0000-000000003116") as String
String approvedStatusId = (execution.getVariable("approvedStatusId") ?: "00000000-0000-0000-0000-000000005009") as String

attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(assetUuid)
    .typeId(string2Uuid(attrTypeId.trim()))
    .value(sensitivity)
    .build())
assetApi.addAssetTags(AddAssetTagsRequest.builder()
    .assetId(assetUuid)
    .tagNames([sensitivity, "privacy-governed"])
    .build())
assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(assetUuid)
    .statusId(string2Uuid(approvedStatusId.trim()))
    .build())
execution.setVariable("piiClassificationApplied", true)
loggerApi.info("Applied sensitivity classification " + sensitivity + " to asset " + assetUuid)
