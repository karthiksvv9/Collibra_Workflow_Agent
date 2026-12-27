{
  "description": "Governs PII/PCI/PHI classification proposals with Privacy Officer sign-off, attribute stamping, and tag enforcement.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "piiProposalForm",
          "type": "form"
        },
        {
          "key": "privacyOfficerDecisionForm",
          "type": "form"
        },
        {
          "key": "piiSensitiveDataClassification",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "piiSensitiveDataClassificationApp",
  "name": "PII & Sensitive Data Classification Governance",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}