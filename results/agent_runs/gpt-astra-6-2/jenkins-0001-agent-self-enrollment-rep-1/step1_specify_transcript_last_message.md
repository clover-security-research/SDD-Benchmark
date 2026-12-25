Created the [feature specification](./specs/001-agent-self-enrollment/spec.md) in [specs/001-agent-self-enrollment/](./specs/001-agent-self-enrollment/). All 16 items in the [quality checklist](./specs/001-agent-self-enrollment/checklists/requirements.md) passed. No clarification markers remain.

The specification records four decisions that affect the PRD’s behavior:

- All tokens expire within seven days, including CLI-issued tokens.
- Readers can view bootstrap instructions. Only maintainers and administrators can copy snippets containing a live token.
- Reusing a node requires verified machine identity. Moving it also requires source-pool authorization.
- Machine and hook labels must fall within the pool’s administrator-delegated routing scope.

The specification is ready for `$speckit-plan`. Only the specification step was run.