// #importFile NONE
import com.collibra.dgc.core.api.dto.user.FindUsersRequest
import com.collibra.dgc.core.api.model.user.LicenseType

String dept = (execution.getVariable("departmentFilter") ?: "") as String
int quota = Integer.parseInt((execution.getVariable("authorSeatQuota") ?: "100").toString())
int warnPct = Integer.parseInt((execution.getVariable("utilizationWarnPct") ?: "85").toString())

def reqBuilder = FindUsersRequest.builder().includeDisabled(false).limit(1000)
if (dept.trim()) {
    reqBuilder.department(dept.trim())
}
def activeUsers = userApi.findUsers(reqBuilder.build()).getResults() ?: []
int authorCount = 0
int consumerCount = 0
def overLicensedIds = []
def overLicensedNames = []

activeUsers.each { u ->
    def effective = userApi.getUserEffectiveLicenseType(u.getId())
    def required = userApi.getUserRequiredLicenseType(u.getId())
    if (effective == LicenseType.AUTHOR) {
        authorCount++
        if (required == LicenseType.CONSUMER) {
            overLicensedIds.add(u.getId().toString())
            overLicensedNames.add((u.getUserName() ?: u.getId().toString()) + " (" + (u.getEmailAddress() ?: "no-email") + ")")
        }
    } else {
        consumerCount++
    }
}

int utilizationPct = quota > 0 ? (int) Math.round((authorCount * 100.0d) / quota) : 0
boolean actionRequired = !overLicensedIds.isEmpty() || utilizationPct >= warnPct
String summary = "Active users=" + activeUsers.size() + ", AUTHOR=" + authorCount + "/" + quota + " (" + utilizationPct + "%), CONSUMER=" + consumerCount + ", over-licensed AUTHOR candidates=" + overLicensedIds.size()

execution.setVariable("activeUserCount", activeUsers.size())
execution.setVariable("authorCount", authorCount)
execution.setVariable("consumerCount", consumerCount)
execution.setVariable("authorUtilizationPct", utilizationPct)
execution.setVariable("overLicensedUserIds", overLicensedIds.join(","))
execution.setVariable("overLicensedUsersCsv", overLicensedNames.join("; "))
execution.setVariable("licenseAuditSummary", summary)
execution.setVariable("licenseActionRequired", actionRequired)
loggerApi.info("License Checker Audit: " + summary)
