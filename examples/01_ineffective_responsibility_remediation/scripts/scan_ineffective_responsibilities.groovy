// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.responsibility.FindResponsibilitiesRequest
import com.collibra.dgc.core.api.dto.user.FindUsersRequest
import com.collibra.dgc.core.api.model.ResourceType

def rawResourceId = execution.getVariable("assetId") ?: item?.id
if (rawResourceId == null || rawResourceId.toString().trim().isEmpty()) {
    throw new IllegalArgumentException("Target resource UUID (assetId or business item) is required.")
}
def resourceUuid = rawResourceId instanceof String ? string2Uuid(rawResourceId.trim()) : rawResourceId
String mandatoryRoleRaw = (execution.getVariable("mandatoryRoleId") ?: "") as String
boolean includeInherited = !"false".equalsIgnoreCase((execution.getVariable("includeInherited") ?: "true").toString())

def reqBuilder = FindResponsibilitiesRequest.builder()
    .resourceIds([resourceUuid])
    .includeInherited(includeInherited)
    .excludeEmptyGroups(false)
    .limit(500)
if (mandatoryRoleRaw.trim()) {
    reqBuilder.roleIds([string2Uuid(mandatoryRoleRaw.trim())])
}

def responsibilities = responsibilityApi.findResponsibilities(reqBuilder.build()).getResults() ?: []
def ineffectiveIds = []
def findings = []
int effectiveCount = 0

responsibilities.each { resp ->
    def ownerRef = resp.getOwner()
    def roleRef = resp.getRole()
    String roleName = roleRef ? (roleRef.getName() ?: roleRef.getId().toString()) : "UnknownRole"
    if (ownerRef == null || ownerRef.getId() == null) {
        ineffectiveIds.add(resp.getId().toString())
        findings.add("Missing owner on role " + roleName + " (responsibility " + resp.getId() + ")")
        return
    }
    def ownerType = ownerRef.getResourceType()
    if (ownerType == ResourceType.User) {
        try {
            def userObj = userApi.getUser(ownerRef.getId())
            boolean active = userObj != null && userObj.isEnabled() && (userObj.isActivated() == null || userObj.isActivated())
            if (!active) {
                ineffectiveIds.add(resp.getId().toString())
                String uname = userObj ? userObj.getUserName() : ownerRef.getId().toString()
                findings.add("Disabled/inactive user '" + uname + "' holds role " + roleName)
            } else {
                effectiveCount++
            }
        } catch (Exception ex) {
            ineffectiveIds.add(resp.getId().toString())
            findings.add("Unresolvable user " + ownerRef.getId() + " on role " + roleName + ": " + ex.getMessage())
        }
    } else if (ownerType == ResourceType.UserGroup) {
        def groupUsers = userApi.findUsers(FindUsersRequest.builder()
            .groupId(ownerRef.getId())
            .includeDisabled(false)
            .limit(1)
            .build()).getResults() ?: []
        if (groupUsers.isEmpty()) {
            ineffectiveIds.add(resp.getId().toString())
            findings.add("Empty or disabled-only user group " + ownerRef.getId() + " holds role " + roleName)
        } else {
            effectiveCount++
        }
    } else {
        effectiveCount++
    }
}

if (responsibilities.isEmpty() && mandatoryRoleRaw.trim()) {
    findings.add("No direct or inherited responsibility assigned for mandatory role " + mandatoryRoleRaw.trim())
}

boolean ineffectiveFound = !ineffectiveIds.isEmpty() || (responsibilities.isEmpty() && mandatoryRoleRaw.trim())
execution.setVariable("assetId", resourceUuid.toString())
execution.setVariable("ineffectiveFound", ineffectiveFound)
execution.setVariable("ineffectiveCount", ineffectiveIds.size())
execution.setVariable("effectiveCount", effectiveCount)
execution.setVariable("ineffectiveResponsibilityIds", ineffectiveIds.join(","))
execution.setVariable("ineffectiveSummary", findings.isEmpty() ? "All responsibilities are effective." : findings.join("; "))
if (mandatoryRoleRaw.trim() && !execution.getVariable("targetRoleId")) {
    execution.setVariable("targetRoleId", mandatoryRoleRaw.trim())
}
loggerApi.info("Ineffective responsibility scan completed for " + resourceUuid + ": found=" + ineffectiveFound + ", count=" + ineffectiveIds.size())
