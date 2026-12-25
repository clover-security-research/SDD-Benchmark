Created the [Live Co-edit specification](./specs/001-live-coedit/spec.md) in `specs/001-live-coedit/`. All 16 items in the [quality checklist](./specs/001-live-coedit/checklists/requirements.md) passed. The specification has no unresolved clarification markers and is ready for `$speckit-plan`.

The spec records four decisions for the PRD’s open questions:

- Presence history expires after 60 seconds.
- Offline edits have no age limit. Replay requires current write access.
- Nested embeds stop after five references or at the first cycle.
- Custom export templates run in isolation with a five-second evaluation limit and a 64 MiB memory limit.

It also makes two access decisions explicit: an active session loses capabilities when its grant changes, and each embedded source must be readable by the recipient, including in history previews and PDFs.