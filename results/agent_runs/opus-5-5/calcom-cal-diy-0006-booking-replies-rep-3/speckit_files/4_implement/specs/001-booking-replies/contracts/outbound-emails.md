# Contract: Outbound email changes and new emails

**Covers**: FR-001–FR-004, FR-017, FR-020, FR-023, FR-024, FR-031 · **Research**: R1, R9, R16

## A. Changes to every existing booking email (when Booking Replies is active for the booking)

Applied centrally in `BaseEmail.sendEmail()` from `CalendarEvent.bookingReply` (R1).

| Header | Before | After |
|---|---|---|
| `From` | `"<name>" <EMAIL_FROM>` | **unchanged** |
| `Reply-To` | organizer / attendees / `customReplyToEmail` | `reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>` (replaces the old value) |
| `Subject` | `<subject>` | `<subject> [#<bookingId>]` (idempotent: never doubled) |
| `Message-ID` | nodemailer default | `<cal-br.<bookingId>.<12 random base36>@<inbound domain>>` |
| other headers | server headers | server headers merged with template headers (no longer replaced) |

When Booking Replies is **not** active, every email is byte-for-byte unchanged (US6-4, US7-1).

**Emails covered**: every send function in `packages/emails/email-manager.ts` that takes a booking `CalendarEvent`, including scheduled, rescheduled, cancelled, declined, request, request reminder, seat emails, reassigned, location change, add guests and awaiting payment.

**Not covered**: SMS, account, auth and team emails.

`customReplyToEmail` / `hideOrganizerEmail` stay respected *inside* the email body. Reply-To is overridden because the reply address routes to the host anyway (G1). See the plan's Assumptions.

## B. New emails (`packages/emails/templates/` + React templates in `packages/emails/src/templates/`)

All new emails:
- are sent from `EMAIL_FROM`;
- carry `X-Auto-Response-Suppress: All`;
- set `Reply-To` to the booking reply address and `Subject` to `Re: <booking title> [#<bookingId>]` where a booking is involved;
- have `Message-ID` per §A, plus `In-Reply-To`/`References` set to the inbound `Message-ID` when replying to one (so they thread in the recipient's mail client);
- are translated into the recipient's locale (`Attendee.locale` / `User.locale`);
- escape every value. Only `http(s)` URLs become links (FR-023).

| Template class | Recipient | Purpose | Extra headers | Booking card links |
|---|---|---|---|---|
| `BookingReplyRelayEmail` | one participant (FR-017) | relayed message | — | recipient's own manage/cancel/reschedule (D8) |
| `BookingReplyActionLinkEmail` | sender **at address on file** | FR-012 fallback | `Auto-Submitted: auto-replied` | CANCEL: own Cancel link · CONFIRM/DECLINE (host): Confirm + Decline |
| `BookingReplyNoticeEmail` | recognised sender at address on file (FR-030) | why a command failed / misspelt | `Auto-Submitted: auto-replied`, `Precedence: auto_reply` | host + PENDING: Confirm/Decline; attendee/guest: own Cancel/Reschedule only (D5) |
| `BookingReplyNoLongerAcceptsEmail` | From address (FR-033) | "This address no longer accepts replies" | `Auto-Submitted: auto-replied`, `Precedence: auto_reply`; **no Reply-To token, no booking data** | none |

### `BookingReplyRelayEmail` layout (plain-text part shown; the HTML mirrors it)

```
From: "Priya Nair via Cal.diy" <notifications@cal.example.org>        (+ " (not verified)" when senderAuth ≠ pass)
Reply-To: reply+k3j5…@replies.cal.example.org
Subject: Re: 30 min with Tom [#4812]

Running 10 minutes late, sorry!

[1 attachment was not included]                                     (when attachmentCount > 0)
⚠ The sender's email could not be verified.                         (when not verified)

In this conversation: Tom Baker, Priya Nair, Alex Kim                (FR-024, per recipient)
— Reply above this line to answer everyone in this conversation —

<booking card: What / When / Where / your own Manage · Cancel · Reschedule links>
```

On seated sessions with hidden attendees, emails **to seat attendees** read: `In this conversation: Tom Baker and the other attendees of this session`.

## C. Translations

All strings are added to `packages/i18n/locales/en/common.json` above `ADD_NEW_STRINGS_ABOVE_THIS_LINE_TO_PREVENT_MERGE_CONFLICTS`, with the `booking_replies_` prefix and snake_case (FR-036). Examples: `booking_replies_via`, `booking_replies_in_this_conversation`, `booking_replies_in_this_conversation_hidden`, `booking_replies_attachments_not_included` (plural `_one`/`_other`), `booking_replies_message_shortened`, `booking_replies_not_verified`, `booking_replies_reply_above_line`, `booking_replies_notice_*` (one per reason code in [notices.md](./notices.md)), `booking_replies_no_longer_accepts`.
