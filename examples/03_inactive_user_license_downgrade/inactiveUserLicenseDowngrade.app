{
  "description": "Identifies rarely visiting Collibra AUTHOR users via ActivityStreamApi, confirms usage, and downgrades to CONSUMER via UserApi.changeUser.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "inactiveLicenseScanForm",
          "type": "form"
        },
        {
          "key": "userRetainLicenseForm",
          "type": "form"
        },
        {
          "key": "licenseAdminApprovalForm",
          "type": "form"
        },
        {
          "key": "inactiveUserLicenseDowngrade",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "inactiveUserLicenseDowngradeApp",
  "name": "Rarely Visiting User License Downgrade",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}