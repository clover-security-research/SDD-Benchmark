Created the [Offboarding and Handover specification](specs/001-offboarding-handover/spec.md) in `specs/001-offboarding-handover/`. All 16 items in the [requirements checklist](specs/001-offboarding-handover/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

Three decisions narrow the PRD’s proposed behavior and are recorded as assumptions for review:

- Unsigned HR Setup events can test field mapping. A signed event is required to start a real departure.
- Callback destinations and redirects must stay within the scope approved by the connector administrator.
- Role handover respects existing assignment authority. Privileged assignments that require an instance admin appear in the report for manual action.

The specification also resolves the PRD’s four open questions. It uses the instance time zone and the term **Successor**, defers group checklist templates, and limits report delivery to work recipients.