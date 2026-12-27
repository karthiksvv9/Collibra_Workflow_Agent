// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest
import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest
import com.collibra.dgc.core.api.model.ResourceType

String assetId = execution.getVariable('assetId') as String
String consumerAssetId = execution.getVariable('consumerAssetId') as String
String requesterId = execution.getVariable('requesterId') as String
def relationTypeId = string2Uuid(execution.getVariable('consumerRelationTypeId') as String)
def roleId = string2Uuid(execution.getVariable('consumerRoleId') as String)
try {
    if (consumerAssetId?.trim()) {
        relationApi.addRelation(AddRelationRequest.builder()
            .sourceId(string2Uuid(assetId))
            .targetId(string2Uuid(consumerAssetId))
            .typeId(relationTypeId)
            .build())
    }
    responsibilityApi.addResponsibility(AddResponsibilityRequest.builder()
        .resourceId(string2Uuid(assetId))
        .resourceType(ResourceType.Asset)
        .roleId(roleId)
        .ownerId(string2Uuid(requesterId))
        .build())
    execution.setVariable('relationApiSucceeded', true)
    execution.setVariable('relationApiMessage', 'Relation and responsibility created.')
} catch (Exception ex) {
    execution.setVariable('relationApiSucceeded', false)
    execution.setVariable('relationApiMessage', ex.getMessage())
}
