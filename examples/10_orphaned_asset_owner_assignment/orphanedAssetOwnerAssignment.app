{
  "description": "Finds assets missing direct Owner responsibility in a domain and assigns a validated owner via ResponsibilityApi.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "orphanScanForm",
          "type": "form"
        },
        {
          "key": "assignOrphanOwnerForm",
          "type": "form"
        },
        {
          "key": "orphanedAssetOwnerAssignment",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "orphanedAssetOwnerAssignmentApp",
  "name": "Orphaned Asset Owner Discovery & Assignment",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}