Created the [Access Requests specification](./specs/001-access-requests/spec.md) in `specs/001-access-requests/`. It covers six user journeys, 16 functional requirements, and five measurable outcomes. All 16 [quality checklist](./specs/001-access-requests/checklists/requirements.md) items passed. No clarification markers remain.

The specification records four consequential assumptions. Requesters cannot approve their own requests. Folder-routed org elevation requires explicit org-admin delegation. Request cards respect the viewer’s existing visibility. Slack actions that cannot be verified direct the approver to sign in.

For v1, the specification defers copying a colleague’s access, Microsoft Teams actions, approval-time duration changes, and digest emails.

The specification is ready for `$speckit-plan`.