{
  "description": "Detects potential duplicate Collibra assets, confirms canonical survivor with Business Owner, links them via RelationApi, and retires the duplicate.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "duplicateSearchForm",
          "type": "form"
        },
        {
          "key": "duplicateMergeDecisionForm",
          "type": "form"
        },
        {
          "key": "duplicateAssetDetectionMerge",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "duplicateAssetDetectionMergeApp",
  "name": "Duplicate Asset Detection & Consolidation",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}