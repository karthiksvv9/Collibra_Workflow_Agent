// #importFile NONE
import com.collibra.dgc.core.api.dto.activitystream.FindActivitiesRequest
import com.collibra.dgc.core.api.dto.user.FindUsersRequest
import com.collibra.dgc.core.api.model.user.LicenseType

int days = Integer.parseInt((execution.getVariable("inactivityThresholdDays") ?: "60").toString())
int minActs = Integer.parseInt((execution.getVariable("minActivitiesRequired") ?: "3").toString())
long cutoffMillis = System.currentTimeMillis() - (days * 24L * 60L * 60L * 1000L)

def allUsers = userApi.findUsers(FindUsersRequest.builder().includeDisabled(false).limit(1000).build()).getResults() ?: []
def rarelyVisitingIds = []
def rarelyVisitingNames = []

allUsers.each { u ->
    def effective = userApi.getUserEffectiveLicenseType(u.getId())
    if (effective != LicenseType.AUTHOR) {
        return
    }
    def acts = activityStreamApi.getActivities(FindActivitiesRequest.builder()
        .performedByUserId(u.getId())
        .startDate(cutoffMillis)
        .limit(minActs + 1)
        .build()).getResults() ?: []
    if (acts.size() < minActs) {
        rarelyVisitingIds.add(u.getId().toString())
        rarelyVisitingNames.add((u.getUserName() ?: u.getId().toString()) + " (" + acts.size() + " actions in " + days + "d)")
    }
}

boolean candidatesFound = !rarelyVisitingIds.isEmpty()
execution.setVariable("rarelyVisitingUserIds", rarelyVisitingIds.join(","))
execution.setVariable("rarelyVisitingCount", rarelyVisitingIds.size())
execution.setVariable("inactivitySummary", candidatesFound ? ("Rarely visiting AUTHOR users: " + rarelyVisitingNames.join("; ")) : "All AUTHOR users meet activity threshold.")
execution.setVariable("downgradeCandidatesFound", candidatesFound)
if (candidatesFound) {
    def firstUser = userApi.getUser(string2Uuid(rarelyVisitingIds[0]))
    String uname = firstUser ? firstUser.getUserName() : "admin"
    execution.setVariable("targetInactiveUserExpression", "{user(" + uname + ")}")
}
loggerApi.info("Inactive user license scan found " + rarelyVisitingIds.size() + " rarely visiting AUTHOR user(s).")
