{
  "description": "Validates Business Term completeness, runs votingSubProcess with Business Stewards, and certifies approved terms.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "termCertIntakeForm",
          "type": "form"
        },
        {
          "key": "termReworkForm",
          "type": "form"
        },
        {
          "key": "businessGlossaryTermCertification",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "businessGlossaryTermCertificationApp",
  "name": "Business Glossary Term Certification",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}