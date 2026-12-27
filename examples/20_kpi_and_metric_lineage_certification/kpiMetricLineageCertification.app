{
  "description": "Certifies Executive KPIs by verifying upstream lineage relations, obtaining BI/Finance Owner sign-off, stamping formula attributes, and awarding a verified rating.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "kpiCertificationIntakeForm",
          "type": "form"
        },
        {
          "key": "kpiOwnerSignoffForm",
          "type": "form"
        },
        {
          "key": "kpiMetricLineageCertification",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "kpiMetricLineageCertificationApp",
  "name": "Executive KPI & Metric Lineage Certification",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}