{
  "description": "AI Model governance workflow routing Limited/High-risk models through AI Ethics Committee review and linking training dataset lineage.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "aiModelIntakeForm",
          "type": "form"
        },
        {
          "key": "aiEthicsReviewForm",
          "type": "form"
        },
        {
          "key": "aiModelDatasetRiskApproval",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "aiModelDatasetRiskApprovalApp",
  "name": "AI Model & Training Dataset Risk Approval",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}