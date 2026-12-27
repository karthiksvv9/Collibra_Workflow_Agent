{
  "description": "Audits effective vs required Collibra user licenses and rightsizes over-provisioned AUTHOR accounts.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "licenseAuditTriggerForm",
          "type": "form"
        },
        {
          "key": "licenseReviewDecisionForm",
          "type": "form"
        },
        {
          "key": "collibraLicenseCheckerAudit",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "collibraLicenseCheckerAuditApp",
  "name": "Collibra License Checker & Compliance Audit",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}