{
  "description": "Governs catalog tag hygiene by merging synonym/unapproved tags into canonical tags via TagApi.mergeTags.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "tagMergeProposalForm",
          "type": "form"
        },
        {
          "key": "taxonomyStewardReviewForm",
          "type": "form"
        },
        {
          "key": "tagTaxonomyStandardizationMerge",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "tagTaxonomyStandardizationMergeApp",
  "name": "Tag Taxonomy Standardization & Merge",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}