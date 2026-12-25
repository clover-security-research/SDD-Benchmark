Created the [Booking Replies specification](./specs/001-booking-replies/spec.md) in `specs/001-booking-replies/`. All 16 items in the [requirements checklist](./specs/001-booking-replies/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

Three assumptions resolve conflicts in the PRD:

- A sender’s From address identifies their claimed role. If their authority to act is uncertain, they must confirm through their recorded mailbox or an existing authorized booking action.
- When seat attendees are hidden, the host can reach the whole slot, but each attendee’s reply stays private between that attendee and the host.
- A missing token permits fallback to the booking number or parent email. An explicitly unknown token receives the generic closure notice.