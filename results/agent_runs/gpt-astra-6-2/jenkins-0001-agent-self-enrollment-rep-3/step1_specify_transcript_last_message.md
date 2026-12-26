Created the [Agent Pools & Self-Enrollment specification](./specs/001-agent-self-enrollment/spec.md) in `specs/001-agent-self-enrollment/`. All 16 items passed the [specification quality checklist](./specs/001-agent-self-enrollment/checklists/requirements.md). No clarification markers remain.

The specification resolves two PRD conflicts: all tokens expire, including CLI-issued tokens, and only maintainers and administrators can copy a live Bootstrap token. It also records assumptions about machine identity after a rebuild, authorization for pool transfers, which labels a pool may grant, and permitted admission-hook destinations.

The specification is ready for `$speckit-plan`.