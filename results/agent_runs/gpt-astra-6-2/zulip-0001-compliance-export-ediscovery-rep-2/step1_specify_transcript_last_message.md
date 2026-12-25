Created the [Compliance Export & eDiscovery specification](./specs/001-compliance-export-ediscovery/spec.md) in `specs/001-compliance-export-ediscovery/`. All 16 items in the [requirements checklist](./specs/001-compliance-export-ediscovery/checklists/requirements.md) passed. No clarification markers remain.

The specification resolves both open PRD questions. **Held evidence survives custodian account deletion until the last applicable hold is released**, and custodians receive no notification when a matter closes. It also records assumptions about channel and DM scope, incremental exports, and what counts as confirmed delivery.

The specification is ready for `$speckit-plan`. Only the specification step was run.