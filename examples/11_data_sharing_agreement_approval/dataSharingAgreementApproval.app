{
  "description": "Two-stage Legal + Data Owner approval that registers a Data Sharing Agreement asset and links it to the source data product.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "dsaIntakeForm",
          "type": "form"
        },
        {
          "key": "dsaLegalReviewForm",
          "type": "form"
        },
        {
          "key": "dsaOwnerApprovalForm",
          "type": "form"
        },
        {
          "key": "dataSharingAgreementApproval",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "dataSharingAgreementApprovalApp",
  "name": "Data Sharing Agreement (DSA) Approval",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}