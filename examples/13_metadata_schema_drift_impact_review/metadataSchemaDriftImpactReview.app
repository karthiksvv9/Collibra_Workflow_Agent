{
  "description": "Assesses breaking schema drift against downstream relations, emails stewards, and creates Blocking governance issues when needed.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "schemaDriftEventForm",
          "type": "form"
        },
        {
          "key": "driftResolutionForm",
          "type": "form"
        },
        {
          "key": "metadataSchemaDriftImpactReview",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "metadataSchemaDriftImpactReviewApp",
  "name": "Metadata Schema Drift Impact Review",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}