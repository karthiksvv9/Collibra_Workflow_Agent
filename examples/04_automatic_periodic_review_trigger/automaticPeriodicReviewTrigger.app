{
  "description": "Detects assets past their certification cycle, transitions them to Under Review, optionally starts downstream approval instances via WorkflowInstanceApi, and records recertification evidence.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "periodicReviewConfigForm",
          "type": "form"
        },
        {
          "key": "stewardRecertificationForm",
          "type": "form"
        },
        {
          "key": "automaticPeriodicReviewTrigger",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "automaticPeriodicReviewTriggerApp",
  "name": "Automatic Periodic Asset Review Trigger",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}