# Collibra Governance Workflow Examples (20 Working Scenarios)

This folder contains **20 end-to-end, upload-ready Collibra API v2 governance workflows** built with the Collibra Workflow Agent.
Every single scenario has been:

- **Packaged as a flat Collibra `.zip`** (`<processId>.bpmn` + `<processId>.app` + Flowable Design 3110 `form-*.form` files) with `targetNamespace="http://www.collibra.com/apiv2"`.
- **Compiled against the real Collibra 2026.05 Core API v2 JAR** (`dgc-core-2026.05.754-apiv2.jar` + Apache Groovy 4.0.32 on OpenJDK 17) — **41 Groovy scripts verified with 0 compile errors and 0 warnings**.
- **Validated with `validate_package_for_collibra`** — **20/20 packages upload-ready** (45 forms).
- **Multi-path simulated** via `WorkflowSimulator` — **44/44 business paths verified**.

## Scenario Index

| # | Scenario | Category | Process ID | Key Collibra APIs | Forms | Scripts | Uploadable ZIP |
| --- | --- | --- | --- | --- | :---: | :---: | --- |
| 01 | [Ineffective Responsibility Remediation](./01_ineffective_responsibility_remediation/README.md) | Stewardship | `ineffectiveResponsibilityRemediation` | `responsibilityApi`, `userApi`, `commentApi`, `mail` +2 | 5 | 6 | [`ineffectiveResponsibilityRemediation.zip`](./01_ineffective_responsibility_remediation/ineffectiveResponsibilityRemediation.zip) |
| 02 | [Collibra License Checker & Compliance Audit](./02_collibra_license_checker_audit/README.md) | License Governance | `collibraLicenseCheckerAudit` | `userApi`, `mail`, `users`, `loggerApi` | 2 | 3 | [`collibraLicenseCheckerAudit.zip`](./02_collibra_license_checker_audit/collibraLicenseCheckerAudit.zip) |
| 03 | [Rarely Visiting User License Downgrade](./03_inactive_user_license_downgrade/README.md) | License Optimization | `inactiveUserLicenseDowngrade` | `userApi`, `activityStreamApi`, `mail`, `users` +1 | 3 | 2 | [`inactiveUserLicenseDowngrade.zip`](./03_inactive_user_license_downgrade/inactiveUserLicenseDowngrade.zip) |
| 04 | [Automatic Periodic Asset Review Trigger](./04_automatic_periodic_review_trigger/README.md) | Certification & Review | `automaticPeriodicReviewTrigger` | `assetApi`, `attributeApi`, `workflowInstanceApi`, `loggerApi` | 2 | 3 | [`automaticPeriodicReviewTrigger.zip`](./04_automatic_periodic_review_trigger/automaticPeriodicReviewTrigger.zip) |
| 05 | [Asset Deletion & Responsibility Removal Steward Alert](./05_deletion_and_removal_steward_alert/README.md) | Audit & Protection | `deletionAndRemovalStewardAlert` | `activityStreamApi`, `mail`, `users`, `issueApi` +1 | 2 | 3 | [`deletionAndRemovalStewardAlert.zip`](./05_deletion_and_removal_steward_alert/deletionAndRemovalStewardAlert.zip) |
| 06 | [PII & Sensitive Data Classification Governance](./06_pii_sensitive_data_classification/README.md) | Privacy & Compliance | `piiSensitiveDataClassification` | `assetApi`, `attributeApi`, `commentApi`, `loggerApi` | 2 | 2 | [`piiSensitiveDataClassification.zip`](./06_pii_sensitive_data_classification/piiSensitiveDataClassification.zip) |
| 07 | [Business Glossary Term Certification](./07_business_glossary_term_certification/README.md) | Business Glossary | `businessGlossaryTermCertification` | `attributeApi`, `assetApi`, `commentApi`, `votingSubProcess` | 2 | 2 | [`businessGlossaryTermCertification.zip`](./07_business_glossary_term_certification/businessGlossaryTermCertification.zip) |
| 08 | [Data Quality Breach & Validation Triage](./08_data_quality_breach_issue_triage/README.md) | Data Quality | `dataQualityBreachIssueTriage` | `validationApi`, `issueApi`, `commentApi`, `loggerApi` | 2 | 3 | [`dataQualityBreachIssueTriage.zip`](./08_data_quality_breach_issue_triage/dataQualityBreachIssueTriage.zip) |
| 09 | [Asset Retirement & Lineage Impact Governance](./09_asset_retirement_and_deprecation/README.md) | Lifecycle Governance | `assetRetirementAndDeprecation` | `relationApi`, `assetApi`, `commentApi`, `loggerApi` | 2 | 2 | [`assetRetirementAndDeprecation.zip`](./09_asset_retirement_and_deprecation/assetRetirementAndDeprecation.zip) |
| 10 | [Orphaned Asset Owner Discovery & Assignment](./10_orphaned_asset_owner_assignment/README.md) | Stewardship | `orphanedAssetOwnerAssignment` | `assetApi`, `responsibilityApi`, `loggerApi` | 2 | 2 | [`orphanedAssetOwnerAssignment.zip`](./10_orphaned_asset_owner_assignment/orphanedAssetOwnerAssignment.zip) |
| 11 | [Data Sharing Agreement (DSA) Approval](./11_data_sharing_agreement_approval/README.md) | Legal & Compliance | `dataSharingAgreementApproval` | `assetApi`, `attributeApi`, `relationApi`, `loggerApi` | 3 | 1 | [`dataSharingAgreementApproval.zip`](./11_data_sharing_agreement_approval/dataSharingAgreementApproval.zip) |
| 12 | [Domain & Sub-Community Onboarding](./12_domain_and_community_onboarding/README.md) | Operating Model | `domainCommunityOnboarding` | `domainApi`, `responsibilityApi`, `loggerApi` | 2 | 1 | [`domainCommunityOnboarding.zip`](./12_domain_and_community_onboarding/domainCommunityOnboarding.zip) |
| 13 | [Metadata Schema Drift Impact Review](./13_metadata_schema_drift_impact_review/README.md) | Technical Metadata | `metadataSchemaDriftImpactReview` | `relationApi`, `mail`, `users`, `issueApi` +1 | 2 | 2 | [`metadataSchemaDriftImpactReview.zip`](./13_metadata_schema_drift_impact_review/metadataSchemaDriftImpactReview.zip) |
| 14 | [Reference Data Code Value Change Control](./14_reference_data_code_value_change/README.md) | Reference Data | `referenceDataCodeValueChange` | `assetApi`, `attributeApi`, `relationApi` | 2 | 1 | [`referenceDataCodeValueChange.zip`](./14_reference_data_code_value_change/referenceDataCodeValueChange.zip) |
| 15 | [AI Model & Training Dataset Risk Approval](./15_ai_model_and_dataset_risk_approval/README.md) | AI Governance | `aiModelDatasetRiskApproval` | `assetApi`, `attributeApi`, `relationApi` | 2 | 1 | [`aiModelDatasetRiskApproval.zip`](./15_ai_model_and_dataset_risk_approval/aiModelDatasetRiskApproval.zip) |
| 16 | [Data Retention Policy Exception](./16_data_retention_policy_exception/README.md) | Risk & Retention | `dataRetentionPolicyException` | `attributeApi`, `commentApi` | 2 | 1 | [`dataRetentionPolicyException.zip`](./16_data_retention_policy_exception/dataRetentionPolicyException.zip) |
| 17 | [Duplicate Asset Detection & Consolidation](./17_duplicate_asset_detection_and_merge/README.md) | Catalog Hygiene | `duplicateAssetDetectionMerge` | `assetApi`, `relationApi`, `commentApi` | 2 | 2 | [`duplicateAssetDetectionMerge.zip`](./17_duplicate_asset_detection_and_merge/duplicateAssetDetectionMerge.zip) |
| 18 | [User Group Membership Provisioning & Removal](./18_user_group_membership_governance/README.md) | Access & RBAC | `userGroupMembershipGovernance` | `userGroupApi`, `loggerApi` | 2 | 1 | [`userGroupMembershipGovernance.zip`](./18_user_group_membership_governance/userGroupMembershipGovernance.zip) |
| 19 | [Tag Taxonomy Standardization & Merge](./19_tag_taxonomy_standardization_merge/README.md) | Catalog Hygiene | `tagTaxonomyStandardizationMerge` | `tagApi`, `loggerApi` | 2 | 1 | [`tagTaxonomyStandardizationMerge.zip`](./19_tag_taxonomy_standardization_merge/tagTaxonomyStandardizationMerge.zip) |
| 20 | [Executive KPI & Metric Lineage Certification](./20_kpi_and_metric_lineage_certification/README.md) | Executive Analytics | `kpiMetricLineageCertification` | `relationApi`, `assetApi`, `attributeApi`, `ratingApi` | 2 | 2 | [`kpiMetricLineageCertification.zip`](./20_kpi_and_metric_lineage_certification/kpiMetricLineageCertification.zip) |

## Folder Structure (Per Scenario)

```text
examples/<NN>_<scenario_slug>/
├── <processId>.zip          # Upload this directly into Collibra (Settings -> Workflows -> Definitions)
├── <processId>.bpmn         # BPMN 2.0 XML (http://www.collibra.com/apiv2)
├── <processId>.app          # Flowable Design app manifest
├── forms/                   # Authentic Collibra Flowable Design 3110 .form JSON files
├── scripts/                 # Extracted Groovy scripts compiled against dgc-core-2026.05.754-apiv2.jar
├── readiness-report.json    # Machine-readable validation & Groovy compilation output
└── README.md                # Business flow, configuration variables, simulation paths, and upload commands
```

## Regenerating & Testing All 20 Scenarios

```bash
# Regenerate all 20 examples and run real Groovy compilation + Collibra readiness + simulation checks
python -m src.workflow.examples_generator

# Run automated end-to-end test suite (readiness, import round-trip, simulation, mock Collibra auto-upload)
pytest -v tests/test_governance_examples.py
```
