// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest
import com.collibra.dgc.core.api.model.ResourceType

String resourceIdRaw = (execution.getVariable("assetId") ?: "") as String
String newOwnerRaw = (execution.getVariable("proposedNewOwnerId") ?: "") as String
String roleIdRaw = (execution.getVariable("targetRoleId") ?: execution.getVariable("mandatoryRoleId") ?: "") as String
String resTypeName = (execution.getVariable("targetResourceTypeName") ?: "Asset") as String
String idsCsv = (execution.getVariable("ineffectiveResponsibilityIds") ?: "") as String

try {
    if (!resourceIdRaw.trim() || !newOwnerRaw.trim() || !roleIdRaw.trim()) {
        throw new IllegalArgumentException("assetId, proposedNewOwnerId, and targetRoleId are required for reassignment.")
    }
    ResourceType resType = ResourceType.fromString(resTypeName) ?: ResourceType.Asset
    def added = responsibilityApi.addResponsibility(AddResponsibilityRequest.builder()
        .resourceId(string2Uuid(resourceIdRaw.trim()))
        .resourceType(resType)
        .roleId(string2Uuid(roleIdRaw.trim()))
        .ownerId(string2Uuid(newOwnerRaw.trim()))
        .build())

    def toRemove = idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.collect { string2Uuid(it) }
    if (!toRemove.isEmpty()) {
        responsibilityApi.removeResponsibilities(toRemove)
    }

    execution.setVariable("newResponsibilityId", added ? added.getId().toString() : "")
    execution.setVariable("removedResponsibilityCount", toRemove.size())
    execution.setVariable("apiRemediationSucceeded", true)
    execution.setVariable("apiErrorMessage", "")
    execution.setVariable("finalRemediationStatus", "reassigned")
} catch (Exception ex) {
    execution.setVariable("apiRemediationSucceeded", false)
    execution.setVariable("apiErrorMessage", ex.getMessage() ?: "Responsibility reassignment failed.")
    loggerApi.warn("Reassignment failed for resource " + resourceIdRaw + ": " + ex.getMessage())
}
