# Contract: Outbound Booking Emails and Relay Emails

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (D-8, D-10)

This describes what Cal.diy sends. Outgoing transport is unchanged (FR-038). Only the headers and the subject suffix change for booking emails, and one new email type (the relay) is added.

## Booking emails (existing types, changed headers)

Applies to: new booking, request, confirmation, reminder, reschedule and cancellation emails to host and attendees (FR-001).

| Element | Before | After |
|---|---|---|
| `From` | Instance sending address | Unchanged (FR-001) |
| `Reply-To` | Organizer email or `customReplyToEmail` (via `getReplyToHeader`) | `reply+<token>@<BOOKING_REPLIES_DOMAIN>` when the feature is configured and the effective setting is on (research D-8) |
| Subject | Existing subject | Existing subject with ` [#<booking number>]` appended (FR-003). **UNVERIFIED**: which field is the booking number shown in the Bookings list. |
| Body | Existing body | Unchanged in this release. A one-line instruction ("Reply to this email to ...") is **not** added here; it is a copy decision for the PM and would need translations in `packages/i18n/locales/en/common.json`. |

When the feature is off (no domain configured, or effective setting off), no reply address is set, and the existing `Reply-To` behaviour is kept. Booking emails must not carry a reply address for a booking whose setting is off (US6 scenario 1).

Every email for the same booking carries the same reply address (FR-002).

## Relay email (new)

Template: `packages/emails/src/templates/BookingReplyRelayEmail.tsx`, sent through the existing email sending path.

| Element | Value |
|---|---|
| `From` display name | `<sender name> via Cal.diy` (FR-014). When the sender name is unknown, use `<sender address> via Cal.diy`. |
| `From` address | Instance sending address (unchanged) |
| `Reply-To` | The booking's reply address (FR-014) |
| `To` | Each recipient from `buildRelayRecipients`, one message per recipient (so each recipient's roster is their own) |
| Subject | `Re: <booking title> [#<booking number>]` |
| Body: message | The new text of the reply, at most 10,000 characters (FR-019) |
| Body: truncation note | Shown only when truncated (FR-019) |
| Body: attachments note | Shown when `attachmentsDropped > 0`: "N attachment(s) were not included." (FR-018) |
| Body: booking details | Title, time, location, and links (FR-014) |
| Body: roster line | "In this conversation: ..." listing only people the recipient could already see on the booking page (FR-015). For seated Show attendees off, only host and recipient (spec Assumptions). |
| Body: outside sender | For messages from an outside address, a line "Forwarded by an address that is not on this booking: <address>" (US4 scenario 1). Sent to the host only. |
| Body: paused note | Shown when `relayPausedByCap` is true and sent to the host instead of recipients (FR-026). |

Relay emails for messages from an outside address go to the host only (FR-013).

Relay emails must not show anyone's address that the recipient could not already see (FR-015, SC-005).

## Notice emails (new)

Template: `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`.

| Kind | Trigger | Recipient | Content |
|---|---|---|---|
| `NO_LONGER_ACCEPTS_REPLIES` | Reply to unknown token, or booking's host has replies off (FR-024) | Sender | Exactly: "This address no longer accepts replies." Nothing else from the booking. |
| `COMMAND_FAILED` | Command cannot be carried out (FR-023) | Sender | What went wrong, plus the booking card from the original request. When sender is the host and booking is awaiting confirmation: Confirm and Decline actions (FR-023). Attendees get no action buttons. |
| `RELAY_PAUSED` | Daily cap reached (FR-026) | Host | Relaying paused for this booking today; messages are saved and visible in the Conversation. |

All notice text is UI-facing and must be added to `packages/i18n/locales/en/common.json` (CLAUDE.md). Failure reasons are stored as stable codes (`data-model.md`) and mapped to translation keys.

## Non-changes

- Sending address, SMTP and the existing email provider are unchanged (FR-038).
- Existing emails that are not booking emails (for example team invites, account verification) keep their current headers.
- Calendar invitations (ICS) are unchanged.
