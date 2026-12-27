// #importFile NONE
import com.collibra.dgc.core.api.dto.tag.MergeTagsRequest

def fromUuid = string2Uuid((execution.getVariable("fromTagId") as String).trim())
def toUuid = string2Uuid((execution.getVariable("toTagId") as String).trim())
tagApi.mergeTags(MergeTagsRequest.builder().fromId(fromUuid).toId(toUuid).build())
execution.setVariable("tagsMerged", true)
loggerApi.info("Merged deprecated tag " + fromUuid + " into canonical tag " + toUuid)
