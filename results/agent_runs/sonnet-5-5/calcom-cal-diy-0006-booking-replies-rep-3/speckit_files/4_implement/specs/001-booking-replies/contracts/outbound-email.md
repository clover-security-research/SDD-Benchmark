# Contract: Outbound email changes

## Booking emails (all organizer/attendee templates, incl. reminders)
- `Reply-To: reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>` when `BookingReplySettingsService.isEnabledForBooking` is true; otherwise unchanged (FR-001, FR-006). `From` unchanged.
- Subject ends with ` [#<booking.id>]` only when a reply address is issued. Helper: `packages/emails/lib/getReplyToAndSubjectSuffix.ts` shared by templates; unit tested for one-address-per-booking (FR-002).
- Lazy token creation happens in the helper's caller path before the email payload is built.

## Relay email
- From: `"<sender name> via Cal.diy" <EMAIL_FROM>`; Reply-To: booking address; Subject: `<sender name> via Cal.diy: <first line, ≤100 chars>`.
- Body: escaped plain text message; booking card; "In this conversation: …" line from `BookingConversationService.getParticipantsLabelFor(recipient)` (FR-027).
- One email per recipient; never to the sender; OUTSIDE messages to host only.

## Notices (FR-015, FR-026, FR-030)
- Types: `no_longer_accepts_replies`, `command_not_permitted`, `command_failed`, `command_unverified`, `booking_moved`.
- Header `Auto-Submitted: auto-generated`; at most one per sender per booking per day; outside senders get no booking details; only a verified host on a pending booking gets the card with Confirm/Decline links.
