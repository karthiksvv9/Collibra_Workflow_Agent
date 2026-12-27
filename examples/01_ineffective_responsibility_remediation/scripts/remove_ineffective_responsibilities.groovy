// #importFile NONE
String idsCsv = (execution.getVariable("ineffectiveResponsibilityIds") ?: "") as String
try {
    def toRemove = idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.collect { string2Uuid(it) }
    if (!toRemove.isEmpty()) {
        responsibilityApi.removeResponsibilities(toRemove)
    }
    execution.setVariable("removedResponsibilityCount", toRemove.size())
    execution.setVariable("apiRemediationSucceeded", true)
    execution.setVariable("apiErrorMessage", "")
    execution.setVariable("finalRemediationStatus", "removed")
} catch (Exception ex) {
    execution.setVariable("apiRemediationSucceeded", false)
    execution.setVariable("apiErrorMessage", ex.getMessage() ?: "Failed to remove ineffective responsibilities.")
    loggerApi.warn("Removal of ineffective responsibilities failed: " + ex.getMessage())
}
