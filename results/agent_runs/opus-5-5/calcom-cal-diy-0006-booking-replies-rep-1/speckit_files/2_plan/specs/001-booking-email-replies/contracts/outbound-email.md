# Contract: Outbound email (headers, relayed messages, notices, confirmation requests)

**Covers**: FR-001 to FR-004, FR-012, FR-019, FR-021 to FR-023, FR-027, FR-029, US5-1.

## 1. Headers on every booking email (when enabled for the booking)

Applied in `BaseEmail.sendEmail()` (and its `INTEGRATION_TEST_MODE` branch) when `getBookingReplyContext()` returns a `CalendarEvent` with a `bookingId` and `resolveBookingReplyHeaders()` returns a value:

| Header | Value | Rule |
|---|---|---|
| `From` | unchanged (`EMAIL_FROM`, display name as today) | FR-001: the sender stays the same |
| `Reply-To` | `reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>` | **Replaces** any existing Reply-To, including `customReplyToEmail` and the attendee lists |
| `Subject` | `<existing subject> [#<booking.id>]` | Not appended if `[#<id>]` is already present (idempotent) |
| `Message-ID` | `<b.<threadKey>.<nanoid(12)>@<inbound domain>>` | Used for thread matching (R6) |

When not enabled (FR-034 false, no `bookingId`, the inbound domain is unset, or the flag is off), all four headers are byte-for-byte what they are today (US6-3).

`resolveBookingReplyHeaders` never throws into the send path. If anything fails, it logs and falls back to today's behaviour, so outgoing booking email is never blocked by this feature.

## 2. Relayed message email: `BookingReplyRelayEmail`

- **Envelope and headers**:
  - `From: "<sanitizeRelayDisplayName(sender)> via Cal.diy" <EMAIL_FROM>`. "Cal.diy" is `APP_NAME`.
  - `To` is exactly one recipient; one email is sent per recipient (FR-019).
  - The headers from §1 apply, so `Reply-To` is the booking address and the subject gets the suffix.
  - Subject: `t("booking_reply_relay_subject", { name, title })`, e.g. `Priya Nair: Intro call [#48213]`.
- **Body** (HTML and text), in this order:
  1. `--- t("booking_reply_reply_above_line") ---` marker, which is used for quote stripping.
  2. If the sender is unverified: badge `t("booking_reply_sender_not_verified")`.
  3. If the sender is an outside address: `t("booking_reply_from_outside_address", { email })`.
  4. The message text as escaped plain text, with newlines turned into `<br>`.
  5. If attachments were dropped: `t("booking_reply_attachments_not_included", { count })`.
  6. **Booking card**: title, time in the recipient's time zone, location, and `ManageLink` built for the recipient. Attendee recipients get their own cancel/reschedule links (with `seatReferenceUid` for seat attendees); the host gets the organizer links. No Confirm/Decline buttons appear in relays.
  7. **"In this conversation"**: built from `ConversationParticipantsDto` for that recipient (FR-021). With "Show attendees" off on a seated event, this is `t("booking_reply_in_conversation_limited", { host, count })`.
- **Recipients** are chosen by `ConversationVisibilityService.relayRecipients(message)`. The sender and anyone already in `relayedTo` are excluded.

## 3. Notice email: `BookingReplyNoticeEmail`

| Reason key | Sent to | May include |
|---|---|---|
| `no_longer_accepts_replies` | From address (no booking context exists) | Short text only. No booking card, no reply address. |
| `cancel_not_allowed`, `booking_ended`, `reason_required`, `already_cancelled` | Sender's **address on record** (FR-027) | Booking card with that person's own links |
| `already_confirmed`, `already_declined`, `not_pending` | Host account email | Booking card |
| `near_miss_keyword` | Address on record | Explanation of the `CANCEL` / `CONFIRM` / `DECLINE` keywords. Only the keywords that person may use are listed. |
| `host_broadcast_needs_panel` | Host account email | Link to the booking's Conversation panel (FR-022) |

- Every notice first passes `ReplyNoticeService.shouldSend(scopeKey, recipient)`, which is the throttle from FR-029. Notices are never sent when `isAutoReply`.
- Confirm/Decline buttons appear only when **all** of these hold: the recipient is the host's account email, `booking.status === PENDING`, and the reason concerns CONFIRM/DECLINE. They reuse the existing `verify-booking-token` links.
- The "address on record" is not the inbound From address unless the two are equal. For a weak match or an unverified sender claiming to be someone on the booking, the notice goes to that person's recorded address.

## 4. Confirmation request email: `BookingReplyActionRequestEmail` (FR-012)

- **To**: the `PendingReplyAction.recipientEmail` only, which is the host's account email or the attendee record's email.
- **Subject**: `t("booking_reply_action_request_subject", { action, title })`, with the suffix from §1.
- **Body**:
  - what was received: action, reason, the From address it came from, why it needs confirmation (`unverified_sender` | `weak_match`);
  - a single button "Confirm <action>" linking to `${WEBAPP_URL}/booking-replies/action/<token>`;
  - an expiry note (72 h);
  - "If you didn't send this, ignore this email."

## 5. One-click confirmation endpoints

| Method / path | Purpose |
|---|---|
| `GET /booking-replies/action/[token]` (page, `apps/web/app/(booking-page-wrapper)/booking-replies/action/[token]/page.tsx`) | Looks up `sha256(token)`. Shows the action, booking title and time, and one button. Expired or used tokens show `t("booking_reply_action_link_expired")`. **No state change on GET.** |
| `POST /api/booking-replies/action` body `{ token, csrfToken }` | Validates CSRF (existing `validateCsrfToken`) and is rate-limited per IP hash. Marks the action used atomically, then runs `ReplyCommandService.execute` with the stored actor. Response: `200 { ok: true, outcome }` or `400 { ok: false, reason }`. The page then redirects to `/booking/<uid>` (adding `?seatReferenceUid=` for a seat attendee). |
