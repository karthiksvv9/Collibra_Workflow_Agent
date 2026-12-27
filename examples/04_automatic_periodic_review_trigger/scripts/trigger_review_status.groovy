// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.ChangeAssetRequest
import com.collibra.dgc.core.api.dto.workflow.StartWorkflowInstancesRequest
import com.collibra.dgc.core.api.model.workflow.WorkflowBusinessItemType

String idsCsv = (execution.getVariable("overdueAssetIds") ?: "") as String
String underReviewStatus = (execution.getVariable("underReviewStatusId") ?: "00000000-0000-0000-0000-000000005020") as String
String wfDefId = (execution.getVariable("reviewWorkflowDefId") ?: "") as String

def uuids = idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.collect { string2Uuid(it) }
uuids.each { aid ->
    assetApi.changeAsset(ChangeAssetRequest.builder()
        .id(aid)
        .statusId(string2Uuid(underReviewStatus.trim()))
        .build())
}
if (wfDefId.trim() && !uuids.isEmpty()) {
    workflowInstanceApi.startWorkflowInstances(StartWorkflowInstancesRequest.builder()
        .workflowDefinitionId(string2Uuid(wfDefId.trim()))
        .businessItemIds(uuids)
        .businessItemType(WorkflowBusinessItemType.ASSET)
        .sendNotification(true)
        .build())
    execution.setVariable("downstreamReviewWorkflowStarted", true)
} else {
    execution.setVariable("downstreamReviewWorkflowStarted", false)
}
loggerApi.info("Set " + uuids.size() + " overdue assets to Under Review.")
