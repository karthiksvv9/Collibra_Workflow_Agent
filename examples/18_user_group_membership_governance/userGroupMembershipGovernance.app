{
  "description": "Governs Collibra User Group additions and removals via UserGroupApi.",
  "extension": {
    "design": {
      "childModels": [
        {
          "key": "groupMembershipRequestForm",
          "type": "form"
        },
        {
          "key": "groupOwnerApprovalForm",
          "type": "form"
        },
        {
          "key": "userGroupMembershipGovernance",
          "type": "bpmn"
        }
      ]
    }
  },
  "flowApp": false,
  "groupsAccess": null,
  "icon": "glyphicon-asterisk",
  "key": "userGroupMembershipGovernanceApp",
  "name": "User Group Membership Provisioning & Removal",
  "paletteDefinitionCategory": "core",
  "theme": "theme-1",
  "url": null,
  "usersAccess": null
}