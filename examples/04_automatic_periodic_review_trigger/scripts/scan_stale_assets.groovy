// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.FindAssetsRequest
import com.collibra.dgc.core.api.dto.instance.attribute.FindAttributesRequest

String domainIdRaw = (execution.getVariable("domainId") ?: "") as String
int cycleDays = Integer.parseInt((execution.getVariable("reviewCycleDays") ?: "180").toString())
String lastReviewAttrType = (execution.getVariable("lastReviewDateAttributeTypeId") ?: "") as String
long expiryCutoff = System.currentTimeMillis() - (cycleDays * 24L * 60L * 60L * 1000L)

def assets = assetApi.findAssets(FindAssetsRequest.builder()
    .domainId(string2Uuid(domainIdRaw.trim()))
    .limit(500)
    .build()).getResults() ?: []

def overdueIds = []
def overdueNames = []
assets.each { asset ->
    boolean due = true
    if (lastReviewAttrType.trim()) {
        def attrs = attributeApi.findAttributes(FindAttributesRequest.builder()
            .assetId(asset.getId())
            .typeIds([string2Uuid(lastReviewAttrType.trim())])
            .limit(5)
            .build()).getResults() ?: []
        if (!attrs.isEmpty() && attrs[0].getLastModifiedOn() != null && attrs[0].getLastModifiedOn() > expiryCutoff) {
            due = false
        }
    } else if (asset.getLastModifiedOn() != null && asset.getLastModifiedOn() > expiryCutoff) {
        due = false
    }
    if (due) {
        overdueIds.add(asset.getId().toString())
        overdueNames.add(asset.getName() + " (" + asset.getId() + ")")
    }
}

execution.setVariable("overdueAssetIds", overdueIds.join(","))
execution.setVariable("overdueAssetCount", overdueIds.size())
execution.setVariable("overdueAssetsSummary", overdueNames.isEmpty() ? "No assets overdue for review." : overdueNames.join("; "))
execution.setVariable("overdueReviewsFound", !overdueIds.isEmpty())
loggerApi.info("Automatic Review Trigger scanned domain " + domainIdRaw + ": overdue=" + overdueIds.size())
