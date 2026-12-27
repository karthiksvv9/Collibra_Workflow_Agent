// #importFile NONE
import com.collibra.dgc.core.api.dto.usergroup.AddUsersToUserGroupRequest
import com.collibra.dgc.core.api.dto.usergroup.RemoveUsersFromUserGroupRequest

def userUuid = string2Uuid((execution.getVariable("targetUserId") as String).trim())
def groupUuid = string2Uuid((execution.getVariable("targetGroupId") as String).trim())
String action = (execution.getVariable("membershipAction") ?: "add") as String

if ("remove".equalsIgnoreCase(action)) {
    userGroupApi.removeUsersFromUserGroup(RemoveUsersFromUserGroupRequest.builder()
        .userGroupId(groupUuid)
        .userIds([userUuid])
        .build())
} else {
    userGroupApi.addUsersToUserGroup(AddUsersToUserGroupRequest.builder()
        .userGroupId(groupUuid)
        .userIds([userUuid])
        .build())
}
execution.setVariable("groupMembershipUpdated", true)
loggerApi.info("Group membership action '" + action + "' executed for user " + userUuid + " in group " + groupUuid)
