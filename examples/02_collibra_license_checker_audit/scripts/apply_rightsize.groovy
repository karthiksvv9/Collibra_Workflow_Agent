// #importFile NONE
import com.collibra.dgc.core.api.dto.user.ChangeUserRequest
import com.collibra.dgc.core.api.model.user.LicenseType

String idsCsv = (execution.getVariable("overLicensedUserIds") ?: "") as String
int updated = 0
def errors = []
idsCsv.split(",").collect { it.trim() }.findAll { !it.isEmpty() }.each { uid ->
    try {
        userApi.changeUser(ChangeUserRequest.builder()
            .id(string2Uuid(uid))
            .licenseType(LicenseType.CONSUMER)
            .build())
        updated++
    } catch (Exception ex) {
        errors.add(uid + ": " + ex.getMessage())
    }
}
execution.setVariable("rightsizedCount", updated)
execution.setVariable("rightsizeErrors", errors.join("; "))
execution.setVariable("licenseAuditOutcome", "rightsized")
loggerApi.info("Rightsized " + updated + " Collibra users to CONSUMER license.")
