Created [the Gitea Service Desk specification](specs/001-service-desk/spec.md) in `specs/001-service-desk/`. All 16 items in the [requirements checklist](specs/001-service-desk/checklists/requirements.md) passed. The spec is ready for `$speckit-plan`.

The spec resolves all four PRD questions. Agents can edit request titles, outgoing mail uses the desk name, waiting requests stay open until someone closes them, and the tab is named **Desk**.

It also records the decisions needed to reconcile issue integration with customer confidentiality. Desk permissions apply to issue views and integrations, email commands require verified agent authorization, and escalation gives agents visibility into the linked issue’s status without granting engineering repository access.