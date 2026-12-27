// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.FindAssetsRequest
import com.collibra.dgc.core.api.dto.instance.responsibility.FindResponsibilitiesRequest

def domainUuid = string2Uuid((execution.getVariable("domainId") as String).trim())
def ownerRoleUuid = string2Uuid((execution.getVariable("ownerRoleId") as String).trim())
def assets = assetApi.findAssets(FindAssetsRequest.builder().domainId(domainUuid).limit(500).build()).getResults() ?: []
def orphanIds = []
def orphanNames = []

assets.each { a ->
    def resps = responsibilityApi.findResponsibilities(FindResponsibilitiesRequest.builder()
        .resourceIds([a.getId()])
        .roleIds([ownerRoleUuid])
        .includeInherited(false)
        .limit(1)
        .build()).getResults() ?: []
    if (resps.isEmpty()) {
        orphanIds.add(a.getId().toString())
        orphanNames.add(a.getName())
    }
}
execution.setVariable("orphanAssetIds", orphanIds.join(","))
execution.setVariable("orphanAssetsSummary", orphanNames.isEmpty() ? "All assets have direct owners." : orphanNames.join(", "))
execution.setVariable("orphansFound", !orphanIds.isEmpty())
