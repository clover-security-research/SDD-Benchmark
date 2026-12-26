Created the [Legal Hold and eDiscovery specification](./specs/001-legal-hold-ediscovery/spec.md) in `specs/001-legal-hold-ediscovery/`. All 16 [quality checklist](./specs/001-legal-hold-ediscovery/checklists/requirements.md) items passed. No clarification markers remain.

The specification resolves the PRD’s four open questions: use **Case** in the interface, ship CSV load files, continue reminders during absences, and retain closed cases until an owner or instance admin explicitly deletes them. It also makes one preservation rule explicit: releasing a custodian from one case cannot interrupt another case’s hold.

The specification is ready for `$speckit-plan`. Only the specification step was run.