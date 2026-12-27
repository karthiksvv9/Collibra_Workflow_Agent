// #importFile NONE
import com.collibra.dgc.core.api.dto.user.ChangeUserRequest
import com.collibra.dgc.core.api.model.user.LicenseType

String idsCsv = (execution.getVariable("rarelyVisitingUserIds") ?: "") as String
String action = (execution.getVariable("adminDowngradeDecision") ?: "downgrade_consumer") as String
int processed = 0
idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.each { uid ->
    def builder = ChangeUserRequest.builder().id(string2Uuid(uid))
    if ("disable_user".equalsIgnoreCase(action)) {
        builder.enabled(false)
    } else {
        builder.licenseType(LicenseType.CONSUMER)
    }
    userApi.changeUser(builder.build())
    processed++
}
execution.setVariable("processedLicenseUsers", processed)
execution.setVariable("downgradeApplied", true)
def recipients = users.getUserIds((execution.getVariable("licenseAdminUserExpression") ?: "{role(Sysadmin)}") as String)
if (recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
}
loggerApi.info("Applied license action '" + action + "' to " + processed + " rarely visiting user(s).")
