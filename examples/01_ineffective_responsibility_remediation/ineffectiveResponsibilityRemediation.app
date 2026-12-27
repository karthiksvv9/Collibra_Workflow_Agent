{
  "description": "Collibra Ineffective Responsibility Remediation workflow (API v2). Detects ineffective responsibilities (disabled/deactivated users, empty user groups, or missing mandatory roles), routes findings to the Data Governance Steward, validates and collects replacement owner acceptance, supports escalation via escalationProcess and Community Manager override, remediates via ResponsibilityApi, logs audit comments via CommentApi, and notifies stakeholders.\n\nMaster prompt: Create an Ineffective Responsib",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "ineffectiveResponsibilityIntakeForm",
          "type": "form"
        },
        {
          "key": "ineffectiveStewardReviewForm",
          "type": "form"
        },
        {
          "key": "ownerAcceptanceForm",
          "type": "form"
        },
        {
          "key": "communityManagerDecisionForm",
          "type": "form"
        },
        {
          "key": "technicalRemediationForm",
          "type": "form"
        },
        {
          "key": "ineffectiveResponsibilityRemediation",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "ineffectiveResponsibilityRemediationApp",
  "name": "Ineffective Responsibility Remediation",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}