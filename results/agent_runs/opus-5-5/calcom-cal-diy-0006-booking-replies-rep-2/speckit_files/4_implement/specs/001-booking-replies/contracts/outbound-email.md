# Contract: Outbound email (booking emails, relays, notices)

**Feature**: `001-booking-replies` | Requirements: FR-001 – FR-004, FR-019 – FR-021, FR-024 – FR-026 | Research: R2, R9, R15, R16

## 1. Decoration of existing booking emails

**Hook**: `BaseEmail.applyBookingReplies(payload)` (`packages/emails/templates/_base-email.ts`) is a no-op by default. It is overridden in `OrganizerScheduledEmail` and `AttendeeScheduledEmail`, so every subclass inherits it: request, request reminder, rescheduled, cancelled, declined, location change, add guests, cancelled seat, awaiting payment, updated, reassigned, requested-to-reschedule.

**Service call** (lazy import):

```ts
getBookingRepliesOutboundService().getEmailDecoration({
  bookingUid: string,
  recipientEmail: string,
  recipientRole: "ORGANIZER" | "ATTENDEE",
  seatReferenceUid?: string,   // when calEvent.attendeeSeatId / seat context is present
}): Promise<EmailDecoration | null>

type EmailDecoration = {
  replyTo: string;             // "reply+<token>@<inbound domain>"
  subjectSuffix: string;       // " [#<booking.id>]"
  headers: Record<string, string>; // { "Message-ID": "<cal.<bookingId>.<mac16>.<rand>@<inbound domain>>" }
};
```

**Rules**

| Condition | Effect |
|---|---|
| Feature inactive for the booking (research R12), or the recipient cannot be mapped to a participant | Returns `null`. The payload is untouched, byte-identical to today (acceptance 6.1). |
| `recipientRole = ORGANIZER` and the recipient is the booking owner | Host token. |
| `recipientRole = ORGANIZER` and the recipient is a team member (`teamMember` set) | Returns `null` for that email, so it keeps today's Reply-To. Co-hosts get no token (R15). |
| `recipientRole = ATTENDEE` | That attendee's token, looked up by `(bookingId, attendee email)`, with the seat's attendee when `seatReferenceUid` is given. |

When a decoration is returned:

- `payload.replyTo` is **replaced** with `decoration.replyTo`.
- `payload.subject` gets the suffix appended unless it already contains `[#<id>]`.
- `payload.headers` = `{ ...getMailerOptions().headers, ...payload.headers, ...decoration.headers }`. This is a merge; the defaults are never dropped.
- `payload.from` is unchanged (FR-001).

## 2. Relay email: `BookingReplyRelayEmail`

Files: `packages/emails/templates/booking-reply-relay-email.ts` and `packages/emails/src/templates/BookingReplyRelayEmail.tsx`. It is sent once per recipient, with no shared To or Cc (FR-019).

| Field | Value |
|---|---|
| From | `"<senderLabel> via <APP_NAME>" <EMAIL_FROM>`. `senderLabel` comes from `visibility.senderLabel(message, recipient)`: the stored participant name, the bare address for OUTSIDE (host recipients only), or the localised "An attendee" for hidden seat attendees. |
| To | The recipient's address on the booking (owner email, or `Attendee.email`). |
| Reply-To | The recipient's own token address. |
| Subject | `Re: <event title> [#<booking.id>]`. The `Re:` prefix is not localised, following RFC 5322 convention. |
| In-Reply-To / References | The deterministic thread anchor `<cal.<bookingId>.<mac16>.thread@<domain>>`, also used as the first email's `References`, so clients thread. |
| Message-ID | New `<cal.<bookingId>.<mac16>.<rand>@<domain>>`. |
| `X-Cal-Booking-Reply` | `relay` |

Body sections, in this order:

1. The sender line.
2. The message text, HTML-escaped, inside a `white-space: pre-wrap` block, with notes for "N attachments were not included" and "message truncated".
3. **Booking card**: title, when, where, and **only the recipient's own** links via `ManageLink` rules (their cancel/reschedule; the host gets the booking link). Never another participant's links, and never Confirm/Decline.
4. **"In this conversation"**: `visibility.participantLine(recipient)`.
5. Footer: "Reply to this email to answer everyone in this conversation" (or "… to answer the host" when the recipient is an attendee and FR-019 limits who they reach; recipients see whom they can reach).

The plain-text part mirrors the HTML.

## 3. Notice email: `BookingReplyNoticeEmail`

Files: `packages/emails/templates/booking-reply-notice-email.ts` and `src/templates/BookingReplyNoticeEmail.tsx`. It is sent to the **From address** of the inbound email, at most 5 per sender per 24 h. Headers: `Auto-Submitted: auto-replied`, `X-Cal-Booking-Reply: notice`. No Reply-To token, except the TYPO and COMMAND_REFUSED variants to a verified participant, which keep that participant's own token so they can retry.

| Variant | Trigger | Booking card | Action links |
|---|---|---|---|
| `NO_LONGER_ACCEPTS` | Unknown token, unmatched, or feature inactive (FR-024) | **None.** Fixed text "This address no longer accepts replies". Reveals nothing about any booking. | none |
| `FALLBACK_COMMAND` | Command keyword in a reply matched by subject or In-Reply-To (D2) | none | none. The text says "reply directly to one of your booking emails". |
| `COMMAND_REFUSED` | Command refused (matrix or state) | Title and time only. Shown only if the sender is a verified participant (`HOST`/`ATTENDEE`/`GUEST`/`SEAT_ATTENDEE`). OUTSIDE senders get the reason only. | See the link rules below. |
| `TYPO` | Misspelt keyword (D9) | as COMMAND_REFUSED | as COMMAND_REFUSED |

Every variant except `NO_LONGER_ACCEPTS` lists the exact keywords: `CANCEL <reason>`, `CONFIRM`, `DECLINE <reason>`.

**Link rules (FR-025, D6), enforced in `NoticeService`, with unit tests for every sender kind**

| Sender kind | Booking status | Links allowed |
|---|---|---|
| HOST (verified via host token + From) | PENDING | Confirm / Decline one-click buttons (existing `OrganizerRequestEmail` token builder) plus the booking link |
| HOST | other | booking link |
| ATTENDEE / GUEST / SEAT_ATTENDEE | any | only that participant's own cancel/reschedule links, using the same builders as their booking emails (`getCancelLink`, `buildStandardCancelLink`, `ManageLink` rules, including `disableCancelling`/`disableRescheduling`) |
| OUTSIDE | any | **none** |

## 4. Rate limits applied to outbound mail (FR-026)

| Limit | Value | Effect when exceeded |
|---|---|---|
| Relayed messages per booking | 50 per rolling 24 h | Message is saved and visible to the host. No relay. Log reason `BOOKING_RELAY_LIMIT`. |
| Inbound replies per sender address | 20 per rolling hour | Dropped silently. `IGNORED/SENDER_RATE_LIMIT`. |
| Notices per sender address | 5 per rolling 24 h | No notice. Processing is otherwise unchanged. |
