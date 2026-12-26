Created the [Booking Replies specification](./specs/001-booking-replies/spec.md) in `specs/001-booking-replies/`. All 16 items in the [quality checklist](./specs/001-booking-replies/checklists/requirements.md) passed. The specification has no unresolved clarification markers and is ready for `$speckit-plan`.

Three assumptions materially affect the user experience:

- A booking-changing command requires evidence of the sender’s authority beyond the From address. This may require one verification click.
- In workshops with hidden attendees, the host can broadcast to every seat. Each attendee’s question and the host’s direct answer stay private to that attendee and the host.
- Misspelled commands are delivered as ordinary messages, following the PRD’s exact-keyword rule.

Only the specification step was performed.