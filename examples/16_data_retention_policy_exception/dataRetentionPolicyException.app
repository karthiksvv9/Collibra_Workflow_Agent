{
  "description": "Governs time-bound data retention policy exceptions with Legal/Compliance ruling and audit attribute stamping.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "retentionExceptionForm",
          "type": "form"
        },
        {
          "key": "retentionComplianceReviewForm",
          "type": "form"
        },
        {
          "key": "dataRetentionPolicyException",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "dataRetentionPolicyExceptionApp",
  "name": "Data Retention Policy Exception",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}