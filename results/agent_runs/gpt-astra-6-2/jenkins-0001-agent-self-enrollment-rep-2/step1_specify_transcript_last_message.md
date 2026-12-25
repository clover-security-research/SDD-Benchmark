Created the [feature specification](specs/001-agent-self-enrollment/spec.md) in `specs/001-agent-self-enrollment/`. All 16 [quality checklist](specs/001-agent-self-enrollment/checklists/requirements.md) items passed. No clarification markers remain.

The spec records two decisions that resolve conflicting PRD requirements. All tokens expire within seven days, including CLI-issued tokens. Readers can view Bootstrap examples, while only pool maintainers and administrators can copy a live token.

It also records assumptions that affect delegated authority. Returning hosts must prove identity independently of their name, pool transfers require source authorization, and administrators bound the labels and hook destinations each pool may use.

The specification is ready for `$speckit-plan`.