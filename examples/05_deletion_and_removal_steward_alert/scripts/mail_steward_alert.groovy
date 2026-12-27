// #importFile NONE
String stewardExpr = (execution.getVariable("stewardUserExpression") ?: "{role(Data Steward)}") as String
def recipients = users.getUserIds(stewardExpr)
if (recipients && !recipients.isEmpty()) {
    mail.sendMails(recipients, "workflow-notification", null, execution)
    execution.setVariable("stewardMailSent", true)
} else {
    loggerApi.warn("No steward recipients resolved for deletion alert expression: " + stewardExpr)
    execution.setVariable("stewardMailSent", false)
}
