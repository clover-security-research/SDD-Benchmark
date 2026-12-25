Created the [Account Move specification](./specs/001-account-move/spec.md) in `specs/001-account-move/`. It covers export, all four import paths, same-domain booking links, retry behavior and measurable beta outcomes.

All 16 [specification quality checks](./specs/001-account-move/checklists/requirements.md) passed. No clarification markers remain.

The spec records three decisions that affect account access and ownership. Skipping email verification requires trusted evidence beyond an editable bundle. Restoring administrator privileges requires destination-admin confirmation. A booking UID already owned by another destination user is skipped and reported.

The specification is ready for `$speckit-plan`. Only the specification step was run.