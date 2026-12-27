// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.relation.FindRelationsRequest

def assetUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def outgoing = relationApi.findRelations(FindRelationsRequest.builder().sourceId(assetUuid).limit(200).build()).getResults() ?: []
def incoming = relationApi.findRelations(FindRelationsRequest.builder().targetId(assetUuid).limit(200).build()).getResults() ?: []
int totalDeps = outgoing.size() + incoming.size()
execution.setVariable("dependencyCount", totalDeps)
execution.setVariable("impactSummary", "Found " + totalDeps + " linked relations (outgoing=" + outgoing.size() + ", incoming=" + incoming.size() + ").")
loggerApi.info("Retirement impact scan for " + assetUuid + ": dependencies=" + totalDeps)
