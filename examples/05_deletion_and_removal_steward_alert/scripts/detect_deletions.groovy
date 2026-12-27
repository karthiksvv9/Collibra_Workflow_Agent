// #importFile NONE
import com.collibra.dgc.core.api.dto.activitystream.ActivityFilterCategory
import com.collibra.dgc.core.api.dto.activitystream.FindActivitiesRequest
import com.collibra.dgc.core.api.model.activitystream.ActivityType

String contextIdRaw = (execution.getVariable("contextResourceId") ?: item?.id?.toString() ?: "") as String
int hours = Integer.parseInt((execution.getVariable("lookbackHours") ?: "24").toString())
long sinceMillis = System.currentTimeMillis() - (hours * 60L * 60L * 1000L)

def reqBuilder = FindActivitiesRequest.builder()
    .activityType(ActivityType.DELETE)
    .categories([
        ActivityFilterCategory.RESPONSIBILITY,
        ActivityFilterCategory.RELATION,
        ActivityFilterCategory.ATTRIBUTE,
        ActivityFilterCategory.OTHERS,
    ] as Set)
    .startDate(sinceMillis)
    .limit(200)
if (contextIdRaw.trim()) {
    reqBuilder.contextId(string2Uuid(contextIdRaw.trim()))
}

def deletedEvents = activityStreamApi.getActivities(reqBuilder.build()).getResults() ?: []
def summaries = deletedEvents.collect { act ->
    String actor = act.getUser() ? act.getUser().getUserName() : "unknown"
    "[" + act.getActivityType() + "] by " + actor + ": " + (act.getDescription() ?: "Resource/responsibility removed")
}

boolean alertNeeded = !deletedEvents.isEmpty()
execution.setVariable("deletionCount", deletedEvents.size())
execution.setVariable("deletionAlertSummary", alertNeeded ? summaries.take(15).join("; ") : "No unauthorized deletions or removals detected.")
execution.setVariable("deletionDetected", alertNeeded)
loggerApi.info("Deletion/removal monitor found " + deletedEvents.size() + " DELETE event(s).")
