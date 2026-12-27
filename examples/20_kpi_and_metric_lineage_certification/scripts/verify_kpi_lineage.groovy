// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.relation.FindRelationsRequest

def kpiUuid = string2Uuid((execution.getVariable("assetId") as String).trim())
def relations = relationApi.findRelations(FindRelationsRequest.builder().targetId(kpiUuid).limit(100).build()).getResults() ?: []
boolean hasLineage = !relations.isEmpty()
execution.setVariable("kpiLineagePresent", hasLineage)
execution.setVariable("lineageAuditSummary", hasLineage ? ("Verified " + relations.size() + " upstream source relation(s).") : "No upstream source lineage linked to this KPI.")
