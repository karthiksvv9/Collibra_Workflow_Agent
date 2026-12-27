{
  "description": "Triggers Collibra ValidationApi checks, logs Urgent Data Quality Issues via IssueApi on breach, and tracks Technical Steward remediation.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "dqBreachIntakeForm",
          "type": "form"
        },
        {
          "key": "dqRemediationForm",
          "type": "form"
        },
        {
          "key": "dataQualityBreachIssueTriage",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "dataQualityBreachIssueTriageApp",
  "name": "Data Quality Breach & Validation Triage",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}