// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest
import com.collibra.dgc.core.api.dto.instance.rating.AddRatingRequest

def kpiUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
assetApi.changeAsset(ChangeAssetRequest.builder()
    .id(kpiUuid)
    .statusId(string2Uuid((execution.getVariable("approvedStatusId") as String).trim()))
    .build())
attributeApi.addAttribute(AddAttributeRequest.builder()
    .assetId(kpiUuid)
    .typeId(string2Uuid((execution.getVariable("formulaAttributeTypeId") as String).trim()))
    .value((execution.getVariable("formulaSummary") ?: "") as String)
    .build())
ratingApi.addRating(AddRatingRequest.builder()
    .assetId(kpiUuid)
    .rating(1.0d)
    .review("Certified Executive Gold KPI: " + (execution.getVariable("certificationNotes") ?: ""))
    .build())
execution.setVariable("kpiGoldCertified", true)
