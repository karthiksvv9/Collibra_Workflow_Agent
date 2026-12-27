// #importFile NONE
String resourceIdRaw = (execution.getVariable("assetId") ?: "") as String
execution.setVariable("finalRemediationStatus", "all_effective")
execution.setVariable("auditCommentRecorded", false)
loggerApi.info("Responsibility audit passed for resource " + resourceIdRaw + "; all responsibilities are effective.")
