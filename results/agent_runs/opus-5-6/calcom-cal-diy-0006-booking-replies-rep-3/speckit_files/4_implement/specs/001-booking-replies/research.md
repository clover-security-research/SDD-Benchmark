# Research: Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Each entry records a decision, why it was made, and what else was considered. Code references are to the repository as it is today.

## Findings in current code that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | `cancelAttendeeSeat` returns nothing when fewer than two attendees remain, without checking the seat reference. Execution then falls through to cancelling the whole booking. A stale seat reference can therefore cancel someone else's session. | `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` | R9: reject an unknown seat reference up front |
| F2 | The late fee is charged after cancellation, based on `now` at that moment | `payment/processNoShowFeeOnCancellation.ts` | A check made only before the call can race the threshold. R9 adds a policy inside the handler |
| F3 | The confirm handler rejects only `ACCEPTED`, and lives in `packages/trpc`, which `packages/features` may not import | `viewer/bookings/confirm.handler.ts` | R10 |
| F4 | The audit producer drops every event whose `organizationId` is null, and nothing calls it for cancel or confirm | `booking-audit/lib/service/BookingAuditTaskerProducerService.ts` | R12: write reply audits directly |
| F5 | `BookingAccessService` uses a stub `PermissionCheckService` that always returns `true`. Any signed-in user passes for team event types, and for hosts in an organization or team. | `bookings/services/BookingAccessService.ts` | R13: do not use it for Conversation access |
| F6 | The tasker prints complete task payloads to the console on create and on processing | `tasker/repository.ts`, `tasker/task-processor.ts` | R6: payload is only an ID. Payload logging is removed |
| F7 | The tasker does not lock tasks, so overlapping cron runs can process one twice. `cleanup()` deletes nothing. | `tasker/task-processor.ts`, `tasker/repository.ts` | R7 claims, R14 own cleanup |
| F8 | `BaseEmail.sendEmail` swallows transport errors | `packages/emails/templates/_base-email.ts` | R8 adds a throwing variant for relays |
| F9 | Whole-session cancel deletes all attendee rows before sending emails. A seat reschedule to an empty slot deletes the attendee and creates a new seat reference. | `handleCancelBooking.ts`, `attendeeRescheduleSeatedBooking.ts`, `RegularBookingService.ts` | R4 |
| F10 | `AttendeeWasRequestedToRescheduleEmail` extends the *organizer* template but goes to the attendee. Cancelled/reassigned organizer templates also go to former hosts. | `packages/emails/templates/` | R3: never infer the recipient's role from the template class |
| F11 | Organizer request emails contain Confirm and Decline links that work without signing in, and attendee emails contain cancel links | `packages/emails/src/templates/OrganizerRequestEmail*.tsx` | R5: scrub such links from reply text |
| F12 | The rate limiter allows everything when `UNKEY_ROOT_KEY` is unset, which is normal when self-hosting | `packages/lib/rateLimit.ts` | R11: count limits in Postgres |
| F13 | The title of a seated booking can contain the first booker's name | `getEventName` | R13: use the event type title when attendees are hidden |

## R1. Inbound providers and one common format

**Decision**: Four routes under `/api/inbound-email/`, each a thin adapter that checks the credential and returns raw MIME plus envelope recipients. One parser and one pipeline follow.

| Option | Raw MIME source | Credential |
|---|---|---|
| Postmark | JSON `RawEmail` ("Include raw email content" must be on) | HTTP Basic, password = `INBOUND_EMAIL_SECRET` |
| SendGrid | form field `email` (raw mode must be on), recipients in `envelope` | HTTP Basic, password = `INBOUND_EMAIL_SECRET` |
| Mailgun | form field `body-mime` (route URL ends in `/mime`), recipient in `recipient` | HMAC-SHA256 of `timestamp + token` with `MAILGUN_WEBHOOK_SIGNING_KEY` |
| Own server | request body, `message/rfc822` | `Authorization: Bearer <INBOUND_EMAIL_RAW_SECRET>` |

**Rationale**: Raw MIME gives all options the same behaviour (FR-047), and avoids four mappings of headers, attachments and HTML. If a provider posts without raw content, the route answers 503 and logs `MISCONFIGURED`, so the provider can retry after the operator fixes the setting.

**Alternatives**: Provider-parsed fields (four behaviours, different quote stripping). SendGrid signed webhooks (would need a public key instead of the PRD's `INBOUND_EMAIL_SECRET`).

**Sources**: [Postmark inbound webhook](https://postmarkapp.com/developer/webhooks/inbound-webhook), [Postmark inbound server](https://postmarkapp.com/developer/user-guide/inbound/configure-an-inbound-server), [Mailgun receive via HTTP](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http), [Mailgun securing webhooks](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks), [SendGrid Inbound Parse](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/setting-up-the-inbound-parse-webhook).

**To verify with real accounts before beta**: (1) SendGrid sends Basic credentials placed in the destination URL; its documentation does not say so. (2) Postmark's `RawEmail` field name; the pages read did not show it. (3) SendGrid's retry behaviour for 503. If (1) fails, SendGrid needs its signature or OAuth policy and one extra setting.

## R2. Credentials and replay

**Decision**
- Compare in constant time over SHA-256 digests. An option with no credential configured answers 401 to everything.
- For header credentials, check before reading any body. Mailgun's signature is in the body, so the body is read under the size cap and only the three signature fields are used until it verifies.
- **Mailgun signs only timestamp and token, not the message.** Without more, one captured notification could carry any mail. Store a hash of each token with a hash of the first message it carried. Same token and same content is a harmless repeat (200). Same token and different content is refused (406). Timestamps older than 12 hours are refused, which leaves room for Mailgun's 8-hour retries. Hashes are kept 48 hours.
- Own server: `INBOUND_EMAIL_RAW_SECRET` plus optional `INBOUND_EMAIL_RAW_SECRET_PREVIOUS`, both accepted, so the secret can be changed in steps without loss.
- Secrets never go in query strings.

**Residual risk**: For the other three options the credential travels in a header. Someone who captures the complete request *including the header* has the credential, as with any bearer secret. HTTPS is required in the setup instructions, and content without the header is useless.

**Alternatives**: HMAC signing in the mail-server script (`openssl dgst -hmac` exposes the key in the process list). Reusing `CRON_API_KEY` or `CALENDSO_ENCRYPTION_KEY` (forbidden by FR-050).

## R3. Adding the reply address to outgoing mail

**Decision**: Decorate in `BaseEmail.sendEmail()`, after `getNodeMailerPayload()`. Booking templates expose `getBookingReplyTarget()` returning the booking UID and optional seat reference; the default is `null`. The decorator takes the **recipient from the final `to`**, asks `ReplyAddressService` for that person's address, and sets `Reply-To`, the subject suffix, `Message-ID` and `References`.

**Rationale**: Every booking email passes here, including API v2 and background jobs. Resolving the role from the database avoids F10. The address is never put on `CalendarEvent`, which is sent to webhooks and integrations (FR-004). If resolution fails, the email still goes out with today's headers and a metric is recorded.

**Rules**
- Inactive, platform-managed or no resolvable booking: payload untouched (FR-044).
- `customReplyToEmail` set: `Reply-To` untouched; subject and threading headers are still added (FR-005, FR-008).
- The recipient is host only if the address is the current host's. A former host gets an address without rights.
- The seat reschedule email for an empty slot is sent before the new booking exists. It resolves through the old seat reference.

**Alternatives**: Editing `getReplyToHeader` (synchronous, called from 23 templates, and lacks the recipient). Resolving in `email-manager.ts` (misses direct template use).

## R4. Identity, rights and lifecycle

**Decision**: An address row stores *who it was issued to*, never rights. Rights are worked out from the live booking each time a reply is processed. Tokens are 26 random characters from `a-z2-7` (130 bits), lower case because some mail systems change case.

| Event | Handling |
|---|---|
| Normal reschedule | In `createBooking`'s transaction, move the conversation to the new booking |
| Old number in a subject | Follow `fromReschedule` forward to the current booking |
| Host moves a seated slot | Same booking row, nothing to do |
| Host merges two seated slots | Addresses of moved seats point to the target conversation. A person already there, and the host, get a redirect to their existing address. Histories are **not** merged, because target attendees never had access to the other slot |
| One seat moves | Address follows the seat, both when the slot exists and when it is created. Messages stay |
| One seat cancelled | Seat is gone, so the address has no rights |
| Host cancels a seated session | Mark current seat addresses as retained before attendee rows are deleted, so people can still message (edge case "booking was cancelled") |
| Host changed | Address is bound to the user ID and stops matching at once |

**Storage**: Tokens are stored as is, like `Booking.uid`, `BookingSeat.referenceUid` and `oneTimePassword`. They must be reproduced for every email, and a token alone gives no verified status.

**Alternatives**: Tokens derived with HMAC (cannot be revoked or redirected, and rotating the key breaks all of them). Storing an attendee ID (changes on every reschedule).

## R5. Parsing and cleaning replies

**Decision**: Add **`mailparser`** (MIT, from the Nodemailer project already used here) for MIME and HTML-to-text. Write `extractReplyText` in the repository, driven by fixtures: "On … wrote" lines in the supported languages, Outlook header blocks, `>` quoting, `-- ` and mobile signatures. Our relays and notices also start with a "reply above this line" marker.

Then `scrubCapabilities` removes, from every message including panel and outside ones:
- any `reply+…@<inbound domain>` address,
- links on this instance that act on or open a booking (`/booking/…`, `/reschedule/…`, `/api/link`, `/api/verify-booking-token`).

**Rationale**: Quote stripping can never be perfect. If a host's quoted request email slipped through, attendees would receive working Confirm links (F11), breaking G4.

**Alternatives**: `postal-mime` (no dependencies, but HTML-only mail needs a second library). `email-reply-parser` (another dependency, and the scrubber would still be needed). `mailparser` is in maintenance mode, which is acceptable for a stable format; it sits behind one adapter.

**New dependency**: CLAUDE.md asks for approval first. Nobody was available, so this is recorded as an assumption for the reviewer.

## R6. Accept first, process later

**Decision**: The route verifies, parses, stores and answers 200. Processing starts immediately with Next.js `after()`. A tasker task `processInboundEmail`, due one minute later with `maxAttempts: 3`, is the safety net. Its payload is only the inbound email ID.

**Rationale**: `after()` gives replies in seconds even where the cron runs rarely. The task supplies FR-052's three retries. Attachments are dropped while parsing, so files are never stored. The tasker is the spec's "existing background task system"; Trigger.dev would add a third party.

**Limit**: Retries need `/api/tasks/cron` running every minute. The admin page warns when mail has been waiting more than two minutes.

## R7. Exactly-once effect and ordering

**Decision**
1. *Same email twice*: unique key = SHA-256 of Message-ID, From, Date and body text. Message-ID alone is not used, so nobody can block a genuine mail by reusing its ID.
2. *Same job twice*: claim the row with a conditional update and a lease.
3. *Same booking at once*: a lease on the conversation serialises processing. The second command sees the first one's result. This also makes daily limits exact.
4. *One message per email*: unique `inboundEmailId`; message and delivery rows are created in one transaction.
5. *Relays*: one row per recipient, claimed before sending. A definite SMTP failure is retried. If the process died mid-send the outcome is unknown and it is **not** resent (SC-010 prefers one copy).
6. *Commands*: state goes `PENDING → EXECUTING → terminal`. After a crash in `EXECUTING`, compare with the booking: if the change is there, record success and do not run it again.

**Residual risk**: A web click at the same instant is not covered by the lease. The window is the same as two browser tabs today.

## R8. Sending relays and notices

**Decision**: Two new templates extending `BaseEmail`, sent through a new `sendEmailOrThrow()`. `sendEmail()` keeps its behaviour. Both carry `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`. The card shows title, time, place, people the viewer may see, and the recipient's own links. It omits notes, booking answers and attendee-supplied locations on hidden-attendee sessions.

## R9. Cancelling

**Decision**: Call the existing `handleCancelBooking` with the actual sender's identity.

| Sender | `userId` | `cancelledBy` | Extra |
|---|---|---|---|
| Host | host's ID | host's address on file (never a secondary one) | – |
| Attendee, guest | `-1`, as the web route does when signed out | their attendee address | fee policy |
| Seat attendee | `-1` | their attendee address | current `seatReferenceUid`, fee policy |

`allRemainingBookings` is true when the event type is recurring and the booking has a `recurringEventId`, matching `getCancelLink`.

Two small changes in the handler:
- `cancellationFeePolicy: "charge" | "reject"`, default `"charge"`. With `"reject"`, evaluate the fee once before any write and throw if due. This closes the race in F2. The rule for "would a fee apply" is shared, including that recurring and single-seat cancellations do not charge.
- An unknown `seatReferenceUid` on a seated booking is refused (F1). This also fixes the web route.

A **guest** has no cancel link, so when a fee applies the guest is told that only the attendee can accept it.

## R10. Confirming and declining

**Decision**: Move the body of `confirmHandler` to `BookingConfirmationService` in `packages/features/bookings/services`, throwing `ErrorWithCode`. `confirmHandler` stays as a wrapper that converts errors to `TRPCError`, so magic links, tRPC and API v2 are unchanged. Reply processing checks `PENDING` and not ended itself, then passes the host as actor and `booking.recurringEventId`, as `/api/link` does.

**Rationale**: The handler already carries a TODO asking for this, and `packages/features` cannot import `packages/trpc`. **Alternative**: inject the handler from `apps/web` (hides a dependency and is hard to test).

## R11. Limits

**Decision**: Count rows in Postgres over a rolling 24 hours or hour. Message limits use the conversation lease; notice limits use a short transaction with an advisory lock. Recipient addresses in the notice log are hashed.

**Interpretation**: Telling the host about a fee-blocked cancellation is not a notice in the FR-042 sense, since it must not be lost. It is sent at most once per participant per booking per day, and always saved.

## R12. Booking history

**Decision**: Add source `EMAIL_REPLY` and action `REPLY_COMMAND` with fields command, outcome, failure code, sender kind and address, and message ID. Write it through the audit repositories directly, in the processing job.

**Rationale**: F4 means the producer would silently drop it. One action covers successes and failures, which the existing status actions cannot. The actor is the host's user, or a guest actor by email; an attendee actor would lose its identity when the seat row is deleted. The reason text is not copied.

**UI**: The History tab in the booking sheet is currently empty ("removed (enterprise)"). It is not rebuilt here. Entries are available from `getBookingHistory`, and results also show in the Conversation.

## R13. Who can see what

**Decision**: One `ConversationVisibilityPolicy` produces every roster, sender label and message list for emails, panel and API. One `ConversationAccessService` decides access from real data: booking owner, a host listed on the booking, or an owner/admin of the event's team or its parent. It does not use F5.

- Sender names are resolved when read. A non-host sees a name only if it is the host's or in their current roster; otherwise "An attendee".
- `hideOrganizerEmail` hides the host's address and that of listed co-hosts, as the booking page does.
- Only the booking owner can write in the panel. Others with access can read.

## R14. Retention and metrics

**Decision**: A daily `/api/cron/booking-replies-cleanup` deletes held content after 24 hours from success or 30 days from receipt, log rows after 30 days, and expired hashes and notice rows. Content is also deleted in small batches after each processed mail, so a missing cron does not stop it entirely.

Metrics use `metrics` from `@sentry/nextjs`, as calendar sync does. Because many self-hosters have no Sentry, the admin page also shows 30-day figures from the database.

## R15. Settings and flag

**Decision**: `User.allowBookingReplies` and `EventType.bookingRepliesEnabled`, both `Boolean @default(true)`. Flag `booking-replies` seeded off, turned on by a migration at GA. Active = inbound domain set, flag on, host on, event type on, host not platform-managed.

**Why not platform-managed**: Those bookings use the platform customer's own links and email settings. This narrows FR-001 and is listed for review in the plan.
