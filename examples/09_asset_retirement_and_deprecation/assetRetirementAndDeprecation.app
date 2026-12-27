{
  "description": "Analyzes incoming/outgoing relations via RelationApi before retiring an asset to Obsolete status.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "retirementRequestForm",
          "type": "form"
        },
        {
          "key": "retirementImpactApprovalForm",
          "type": "form"
        },
        {
          "key": "assetRetirementAndDeprecation",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "assetRetirementAndDeprecationApp",
  "name": "Asset Retirement & Lineage Impact Governance",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}