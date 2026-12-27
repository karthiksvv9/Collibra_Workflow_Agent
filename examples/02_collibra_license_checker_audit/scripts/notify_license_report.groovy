// #importFile NONE
String summary = (execution.getVariable("licenseAuditSummary") ?: "License audit completed.") as String
String expr = (execution.getVariable("licenseOwnerUserExpression") ?: "{role(Sysadmin)}") as String
def recipients = users.getUserIds(expr)
if (recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
}
execution.setVariable("licenseNotificationSent", true)
loggerApi.info("Sent license audit notification: " + summary)
