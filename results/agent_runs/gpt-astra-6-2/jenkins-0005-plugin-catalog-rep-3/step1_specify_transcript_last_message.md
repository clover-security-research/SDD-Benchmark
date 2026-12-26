Created the [feature specification](specs/001-plugin-catalog/spec.md) in `specs/001-plugin-catalog/`. It contains six user stories, 27 functional requirements and six measurable success criteria. All 16 items in the [quality checklist](specs/001-plugin-catalog/checklists/requirements.md) passed. No clarification markers remain.

The specification resolves the four open product questions by offering *Latest* as an administrator-selected policy, using the controller’s time zone, tracking status through the request and queue pages, and accepting one plugin per request. It also records that artifact URLs retain identifying parameters while redacting credentials in the queue and logs.

The feature is ready for `$speckit-plan`. Only the specification step was run.