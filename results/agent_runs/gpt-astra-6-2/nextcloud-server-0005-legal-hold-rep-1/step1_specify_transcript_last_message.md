Created the [Legal Hold and eDiscovery specification](./specs/001-legal-hold-ediscovery/spec.md) in `specs/001-legal-hold-ediscovery/`. All 16 [quality checklist](./specs/001-legal-hold-ediscovery/checklists/requirements.md) items passed. No clarification markers remain.

The spec resolves the PRD’s four open questions: use **Case** in the interface, ship CSV load files, continue reminders during absences, and retain closed cases read-only until an owner or instance admin explicitly deletes them.

It also records that preservation continues until the **last active hold** is released, item references require case-scoped authorization, and instance admins control which internal delivery endpoints are eligible.

The specification is ready for `$speckit-plan`.