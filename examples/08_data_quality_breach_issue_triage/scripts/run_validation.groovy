// #importFile NONE
import com.collibra.dgc.core.api.dto.validation.ValidateInJobRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
int threshold = Integer.parseInt((execution.getVariable("dqThresholdPct") ?: "95").toString())
int score = Integer.parseInt((execution.getVariable("observedScorePct") ?: "100").toString())
validationApi.validateInJob(ValidateInJobRequest.builder().assetIds([assetUuid]).sendNotification(false).build())
boolean breach = score < threshold
execution.setVariable("dqBreachDetected", breach)
loggerApi.info("DQ validation triggered for " + assetUuid + ": score=" + score + ", threshold=" + threshold)
