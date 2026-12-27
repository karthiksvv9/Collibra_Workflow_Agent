{
  "description": "Monitors Collibra ActivityStreamApi for asset/attribute/relation deletions and responsibility removals, immediately emails the Data Steward, and opens a Critical Issue if unauthorized.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "deletionMonitorScopeForm",
          "type": "form"
        },
        {
          "key": "stewardDeletionAckForm",
          "type": "form"
        },
        {
          "key": "deletionAndRemovalStewardAlert",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "deletionAndRemovalStewardAlertApp",
  "name": "Asset Deletion & Responsibility Removal Steward Alert",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}