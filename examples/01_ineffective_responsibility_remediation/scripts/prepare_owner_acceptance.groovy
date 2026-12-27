// #importFile NONE
String proposedOwnerRaw = (execution.getVariable("proposedNewOwnerId") ?: "") as String
if (!proposedOwnerRaw.trim()) {
    execution.setVariable("proposedOwnerValid", false)
    execution.setVariable("ownerValidationMessage", "No replacement owner was selected.")
    loggerApi.warn("Proposed new owner is empty; routing back to Data Governance Steward.")
} else {
    try {
        def candidateUser = userApi.getUser(string2Uuid(proposedOwnerRaw.trim()))
        boolean active = candidateUser != null && candidateUser.isEnabled() && (candidateUser.isActivated() == null || candidateUser.isActivated())
        if (active && candidateUser.getUserName()) {
            execution.setVariable("proposedOwnerValid", true)
            execution.setVariable("proposedNewOwnerUsername", candidateUser.getUserName())
            execution.setVariable("proposedOwnerUserExpression", "{user(" + candidateUser.getUserName() + ")}")
            execution.setVariable("ownerValidationMessage", "Validated active replacement owner: " + candidateUser.getUserName())
        } else {
            execution.setVariable("proposedOwnerValid", false)
            execution.setVariable("ownerValidationMessage", "Selected replacement owner is disabled or not activated.")
            loggerApi.warn("Selected replacement owner " + proposedOwnerRaw + " is inactive.")
        }
    } catch (Exception ex) {
        execution.setVariable("proposedOwnerValid", false)
        execution.setVariable("ownerValidationMessage", "Could not resolve proposed owner: " + ex.getMessage())
        loggerApi.warn("Failed to validate proposed owner " + proposedOwnerRaw + ": " + ex.getMessage())
    }
}
