// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest
import com.collibra.dgc.core.api.model.ResourceType

String idsCsv = (execution.getVariable("orphanAssetIds") ?: "") as String
def ownerUuid = string2Uuid((execution.getVariable("assignedOwnerId") as String).trim())
def roleUuid = string2Uuid((execution.getVariable("ownerRoleId") as String).trim())
int assigned = 0
idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.each { aid ->
    responsibilityApi.addResponsibility(AddResponsibilityRequest.builder()
        .resourceId(string2Uuid(aid))
        .resourceType(ResourceType.Asset)
        .roleId(roleUuid)
        .ownerId(ownerUuid)
        .build())
    assigned++
}
execution.setVariable("assignedOrphanCount", assigned)
loggerApi.info("Assigned owner " + ownerUuid + " to " + assigned + " orphaned asset(s).")
