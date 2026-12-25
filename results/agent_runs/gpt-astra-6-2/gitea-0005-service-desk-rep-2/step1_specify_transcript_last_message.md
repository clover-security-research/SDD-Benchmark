Created the [Gitea Service Desk specification](./specs/001-service-desk/spec.md) in `specs/001-service-desk`. All 16 [quality checklist](./specs/001-service-desk/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification resolves all four PRD questions: only agents can edit titles, outbound mail uses the desk name, waiting requests stay open until acted on, and the tab is named **Desk**.

It also records two privacy decisions for planning. An unconfirmed sender needs an existing participant’s confirmation before receiving request history. Failed image downloads expose the URL and available status to agents while omitting raw response excerpts.