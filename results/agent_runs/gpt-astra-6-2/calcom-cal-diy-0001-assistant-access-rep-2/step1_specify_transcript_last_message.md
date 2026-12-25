Created the [Assistant Access specification](specs/001-assistant-access/spec.md) in `specs/001-assistant-access/`. All 16 items in the [quality checklist](specs/001-assistant-access/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

One assumption resolves a conflict in the PRD. A signed-out click in a shared chat channel cannot identify the person who clicked. The specification attributes that decision to the shared notification link. Signed-in assistant actions identify both the assistant and the principal.

The specification also records the four v1 scope decisions: individual confirmations, a fixed 07:00 local digest, access levels without per-event-type hiding, and deferred booking creation on behalf of a principal.