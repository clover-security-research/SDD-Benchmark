Created the [feature specification](./specs/001-compliance-export-ediscovery/spec.md) in `specs/001-compliance-export-ediscovery/`. All 16 items in the [requirements checklist](./specs/001-compliance-export-ediscovery/checklists/requirements.md) passed. No clarification markers remain.

The specification records three scope decisions worth reviewing before implementation:

- A custodian’s records include their authored channel messages and every DM they participated in. Selecting specific channels excludes DMs.
- Account deletion preserves held evidence until the last applicable hold is released. Custodians receive no closure notification.
- Routine token polling stays out of ordinary audit listings. Substantive automated actions remain attributable to the issuing operator in the compliance history.

The specification is ready for `$speckit-plan`. Only the specification step was run.