Created the [Gitea Service Desk specification](./specs/001-service-desk/spec.md) in `specs/001-service-desk/`. It covers all 19 numbered PRD requirements and six independently testable user journeys. All 16 [quality checklist](./specs/001-service-desk/checklists/requirements.md) items passed. No clarification markers remain.

The specification resolves the four open product questions: agents edit request titles, outgoing mail uses the desk name, waiting requests stay open until explicitly closed, and the repository tab is named **Desk**. It also records a privacy assumption: when a forwarded invitation cannot be verified, an existing participant must confirm the colleague before they receive request history or future updates.

Ready for `$speckit-plan`.