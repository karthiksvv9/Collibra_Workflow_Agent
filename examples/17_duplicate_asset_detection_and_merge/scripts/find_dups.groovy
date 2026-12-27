// #importFile NONE
import com.collibra.dgc.core.api.dto.MatchMode
import com.collibra.dgc.core.api.dto.instance.asset.FindAssetsRequest

String candidateId = (execution.getVariable("assetId") as String).trim()
String keyword = (execution.getVariable("searchTerm") as String).trim()
def matches = assetApi.findAssets(FindAssetsRequest.builder()
    .name(keyword)
    .nameMatchMode(MatchMode.ANYWHERE)
    .limit(50)
    .build()).getResults() ?: []
def others = matches.findAll { it.getId().toString() != candidateId }
execution.setVariable("duplicateCount", others.size())
execution.setVariable("duplicatesFound", !others.isEmpty())
execution.setVariable("duplicateSummary", others.collect { it.getName() + " (" + it.getId() + ")" }.join("; "))
