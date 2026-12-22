Created the [Account Move specification](specs/001-account-move/spec.md) in `specs/001-account-move` and registered it as the active Spec Kit feature. All 16 items in the [requirements checklist](specs/001-account-move/checklists/requirements.md) passed. No clarification markers remain.

The spec records the decisions made where the PRD was ambiguous: signup verification requires trusted evidence, restoring admin or lock status requires destination admin approval, private-network pulls require an approved source, and reports accept fresh input when retained bundles are unavailable. Version 1 includes event-type translations and imports webhooks disabled.

The specification is ready for `$speckit-plan`.