// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.domain.AddDomainRequest
import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest
import com.collibra.dgc.core.api.model.ResourceType

def parentComm = string2Uuid((execution.getVariable("parentCommunityId") as String).trim())
def domainType = string2Uuid((execution.getVariable("defaultDomainTypeId") as String).trim())
def stewardId = string2Uuid((execution.getVariable("initialStewardId") as String).trim())
def stewardRole = string2Uuid((execution.getVariable("stewardRoleId") as String).trim())

def createdDomain = domainApi.addDomain(AddDomainRequest.builder()
    .name((execution.getVariable("newDomainName") as String).trim())
    .description((execution.getVariable("domainDescription") ?: "") as String)
    .communityId(parentComm)
    .typeId(domainType)
    .build())

responsibilityApi.addResponsibility(AddResponsibilityRequest.builder()
    .resourceId(createdDomain.getId())
    .resourceType(ResourceType.Domain)
    .roleId(stewardRole)
    .ownerId(stewardId)
    .build())

execution.setVariable("createdDomainId", createdDomain.getId().toString())
loggerApi.info("Onboarded new Collibra domain " + createdDomain.getId() + " with steward " + stewardId)
