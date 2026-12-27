// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.instance.attribute.AddAttributeRequest

String idsCsv = (execution.getVariable("overdueAssetIds") ?: "") as String
String decision = (execution.getVariable("recertificationDecision") ?: "recertify") as String
String approvedStatus = (execution.getVariable("approvedStatusId") ?: "00000000-0000-0000-0000-000000005009") as String
String attrTypeId = (execution.getVariable("lastReviewDateAttributeTypeId") ?: "") as String
String notes = (execution.getVariable("reviewNotes") ?: "Periodic review completed.") as String

def uuids = idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.collect { string2Uuid(it) }
if ("recertify".equalsIgnoreCase(decision)) {
    uuids.each { aid ->
        assetApi.changeAsset(ChangeAssetRequest.builder()
            .id(aid)
            .statusId(string2Uuid(approvedStatus.trim()))
            .build())
        if (attrTypeId.trim()) {
            attributeApi.addAttribute(AddAttributeRequest.builder()
                .assetId(aid)
                .typeId(string2Uuid(attrTypeId.trim()))
                .value("Recertified on " + new Date().toString() + ": " + notes)
                .build())
        }
    }
}
execution.setVariable("recertificationCompleted", true)
loggerApi.info("Periodic review finalized with decision=" + decision + " for " + uuids.size() + " asset(s).")
