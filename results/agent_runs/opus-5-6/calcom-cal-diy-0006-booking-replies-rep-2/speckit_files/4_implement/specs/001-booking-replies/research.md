# Research: Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this repository and the providers' public documentation. Statements marked **Verify** come from a secondary or incomplete source and must be checked against a real delivery during implementation.

## Findings in the existing code that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | `CalendarEvent` is spread into webhook payloads | `handleCancelBooking.ts`, `cancelAttendeeSeat.ts`, `confirm.handler.ts` | Reply addresses must never be put on `CalendarEvent` |
| F2 | `AttendeeWasRequestedToRescheduleEmail` extends `OrganizerScheduledEmail` but is sent to the attendee | `packages/emails/templates/` | Inheriting the organizer's reply target would give an attendee the host's address. Needs an override and a safety check (R2) |
| F3 | `BaseEmail.sendEmail` catches and logs SMTP errors, so callers cannot see a failure | `_base-email.ts` | Relays need a variant that throws, or retries cannot work |
| F4 | `BaseEmail.sendEmail` HTML-decodes the subject | `_base-email.ts` | Encoded line breaks can reappear. Subject clean-up must run after decoding |
| F5 | The Tasker logs whole task rows, including payload and `lastError`, and never deletes tasks | `tasker/repository.ts`, `task-processor.ts` | Payloads carry ids only; errors carry codes only |
| F6 | The Tasker does not lock tasks, so overlapping cron runs can process the same one twice | `tasker/repository.ts` | We need our own lease on each inbound email |
| F7 | `confirmHandler` lives in `packages/trpc`, which `packages/features` may not import | `confirm.handler.ts` (has a TODO to make it a service) | Extract a service first |
| F8 | `confirmHandler` rejects only `ACCEPTED`. It would accept cancelled, rejected or past bookings | `confirm.handler.ts` | FR-018 needs its own `PENDING` and end-time checks |
| F9 | `confirmHandler` lets other hosts of the event confirm | `BookingAccessService.ts` | "Only the booking owner" must be checked before calling it |
| F10 | Cancelling treats the caller as host if `userId` **or** `cancelledBy` matches the host. The no-show fee looks only at `userId` | `handleCancelBooking.ts`, `processNoShowFeeOnCancellation.ts` | Pass the host's `userId` only for a verified host, and nothing for anyone else |
| F11 | With fewer than two attendees, `cancelAttendeeSeat` returns early and the whole booking is cancelled, without checking the seat | `cancelAttendeeSeat.ts` | Check that the seat is still on the booking immediately before cancelling |
| F12 | Cancelling a whole seated session deletes its attendees before the emails are sent; seat cancellation does the same for one attendee | `handleCancelBooking.ts`, `cancelAttendeeSeat.ts` | Address rows need soft references and must outlive the attendee |
| F13 | The audit producer and consumer skip bookings with no organisation. cal.diy has none, and nothing outside `booking-audit` calls the producer | `BookingAuditTaskerProducerService.ts`, `BookingAuditTaskConsumer.ts` | Using the queue would silently record nothing (R10) |
| F14 | The booking page looks up `seatReferenceUid` without checking that it belongs to the booking | `apps/web/lib/booking.ts` | The Conversation needs its own check (FR-025) |
| F15 | The page's `isLoggedInUserHost` is also true for other hosts of the event | `bookings-single-view.getServerSideProps.tsx` | Do not use it to decide who sees host-only messages |
| F16 | `getBookingUrl` leaves out the seat for standard bookings | `CalEventParser.ts` | Relayed emails to seat attendees must build the link with the seat uid |
| F17 | A regular reschedule creates a new booking with new attendees, linked by `fromReschedule`. Seat moves update the same attendee row, or delete it and create a new one | `createBooking.ts`, `handleSeats/reschedule/**` | See R4 |
| F18 | Email Confirm links always act on the whole series; Cancel links depend on `calEvent.recurringEvent` in that email | `api/link/route.ts`, `getCancelLink` | See R7 |
| F19 | The Next.js proxy matcher does not cover `/api/webhooks/*` | `apps/web/proxy.ts` | Its body handling does not affect inbound deliveries. Keep it that way |

## R1. Personal reply address

- **Decision**: `r<token>@<inbound-domain>`, where the token is 160 random bits in lowercase base32 (32 characters). One row per participant per Conversation, stored in plain text.
- **Rationale**: Mail systems may lowercase the local part, so the alphabet must be case-insensitive. The length is far below the 64-character limit. The same address must be re-sent in every email, so a one-way hash cannot be stored. The existing `Booking.oneTimePassword` and seat `referenceUid` carry comparable power and are stored the same way.
- **Alternatives considered**: a signed stateless address (cannot survive a reschedule or be revoked); plus-addressing (some mail servers do not support it); one address per booking (rejected in the spec, departure 1).

## R2. Adding the address to outgoing email

- **Decision**: `BaseEmail` gets an overridable `getBookingReplyTarget()` returning `null` by default. `AttendeeScheduledEmail`, `OrganizerScheduledEmail` and the four daily-video templates override it; subclasses inherit. `AttendeeWasRequestedToRescheduleEmail` overrides it again (F2). `sendEmail()` passes the target to `BookingReplyEnvelopeService`, which returns the `replyTo`, subject suffix, `messageId` and headers, or `null` when the feature is inactive.
- **Safety check**: if the target's email differs from the payload's `to`, no reply address is added and an error is logged without addresses.
- **Fallback**: if the lookup fails, the email goes out with today's headers. A booking email is never lost because of this feature.
- **Team members**: a co-host is saved as an attendee on the booking, so an organizer email with `teamMember` uses that attendee's address, never the host's.
- **Rationale**: one place covers all templates, reminders, API v2 and the optional email tasker, and existing bookings get addresses on their next email (FR-006).
- **Alternatives considered**: a field on `CalendarEvent` (leaks to webhooks, F1); editing about 25 templates (easy to miss one); changing `getReplyToHeader` (it does not know the recipient).

## R3. When the feature is active

- **Decision**: active only if all are true: the inbound domain is set; the `booking-replies` flag is on globally or for the host; the host setting is on; the event type setting is on (treated as on when there is no event type); there is no custom reply-to address; the booking is not from a platform OAuth client.
- **Platform clients**: their links are passed in per request and not stored on the booking, so a relayed card could not reproduce them (FR-023). They keep today's behaviour. This narrows FR-001 and is listed in the plan for review.
- The same check runs on inbound mail, so switching off takes effect on replies to old emails.

## R4. Conversations and reschedules

- **Decision**: a `BookingConversation` row belongs to the *current* booking.
  - **Regular reschedule**: when a conversation is needed for a booking with `fromReschedule`, the previous conversation is moved to it and attendee addresses are re-pointed by email. Inbound mail follows the same chain forward, so an old booking number reaches the current booking.
  - **Seat moved to an existing session**: the attendee row's `bookingId` changes. An address resolves through its attendee, so it follows automatically.
  - **Seat moved to a new session**: the attendee is deleted and recreated. `RegularBookingService` calls `rebindSeat` after the new seat exists.
  - **Host merges two sessions**: `combineTwoSeatedBookings` calls `merge`, which moves the messages and sets `mergedIntoId`.
- **Rationale**: moving lazily covers every regular reschedule path without a hook in each. Only the two seat cases lack enough stored data and need one.
- **Alternatives considered**: a conversation shared by `iCalUID` (not reliably set); copying messages (duplicates).

## R5. Recognising the sender

- **Decision**: collect inbound-domain recipients from the envelope and the To/Cc headers.
  1. Exactly one known token → that address row. More than one → unverified; use the booking only if all resolve to the same one.
  2. No known token → booking number at the end of the subject → unverified.
  3. Otherwise → `In-Reply-To`/`References` carrying our Message-ID → unverified.
- **Added during implementation**: an unknown but well-formed reply address ends the search; steps 2 and 3 only apply without one. Otherwise anybody could reach a host with an invented address and a guessed booking number. The answer is the same whether or not that booking exists.
- With one token, the sender is verified only if **all** hold: the participant is still on the current booking; there is exactly one From address; and it equals one of *that* participant's addresses, ignoring case. Otherwise the sender is an outside address.
- **People who left** (removed attendee, cancelled seat, former host) are outside addresses, so their reply still reaches the host.
- Only the host's account email and *verified* secondary emails count.
- Authentication results are stored for troubleshooting and never used in a decision (FR-008, FR-009).

## R6. Our Message-ID

- **Decision**: `<br.<bookingId>.<scope>.<random>@<inbound-domain>>`, where scope is `one` or `series`. Postmark needs the `X-PM-KeepID: true` header to keep it.
- **Rationale**: gives reference matching and the recurring scope without a table of every sent email. It grants nothing, exactly like the booking number, so it needs no signature.
- **Limit**: some SMTP services replace the Message-ID. Personal addresses are unaffected; for recurring bookings see R7.

## R7. Commands

- **Decision**: extract `BookingConfirmService` into `packages/features/bookings`, with `confirmHandler` as a thin wrapper that keeps its current errors. Cancel uses the existing `BookingCancelService`. `BookingReplyCommandService` checks permissions and state first, then calls them as follows:

| Sender | Call |
|---|---|
| Host, CANCEL | `userId` = host, `cancelledBy` = host email, no seat |
| Attendee or guest, CANCEL | no `userId`, `cancelledBy` = their email |
| Seat attendee, CANCEL | as attendee, plus their current `seatReferenceUid` |
| Host, CONFIRM or DECLINE | host as user, `recurringEventId` from the booking (F18), `emailsEnabled: true` |

- **Recurring CANCEL**: `series` sets `allRemainingBookings`. If the replied-to email's scope is unknown and the booking is recurring, nothing is done and the sender gets the links.
- **Failure reasons** are stable codes (see [data-model.md](./data-model.md)), not the services' English messages.
- **Retries**: the outcome is stored as `PENDING` before the call. If a retry finds `PENDING`, it compares the booking with the expected result and records success instead of repeating the command.
- **Known limit**: a crash after the cancel service has sent its webhooks but before it saves the cancellation can repeat those webhooks. That window already exists when a user retries the Cancel button.

## R8. Reading replies

- **Decision**: three libraries plus a small HTML step:
  - `postal-mime` 4.3.0 for raw email (Postfix, Exim, SendGrid): no dependencies.
  - `email-reply-parser` 3.0.1 to drop quotes and signatures: no dependencies, requires Node 22 or later.
  - `node-html-parser` 6.1.13 to drop known quote containers (Gmail, Outlook, Apple Mail, Yahoo, Thunderbird) before converting HTML to text. Already in the lockfile.
  - `busboy` 1.6.0 for SendGrid's multipart body. Already in the lockfile.
- **Order**: decode → choose text, or HTML converted to text → strip quotes and signature → read the command → sanitise → cut at 10,000 characters.
- **Sanitiser**: removes control characters, any address on the inbound domain, and any link to this instance that acts on a booking (`/api/link`, `/api/verify-booking-token`, `/booking/*`, `/reschedule/*`), including links wrapped by scanners such as Safe Links. This runs even if quote stripping misses something (FR-011).
- Input to the quote parser is capped at 200,000 characters to bound regular-expression cost.
- **Alternatives considered**: `mailparser` (seven dependencies); providers' own stripped text (differs per provider, absent for own servers); our own quote parser (years of edge cases).

## R9. Queue, retries and duplicates

- **Decision**: the webhook stores an `InboundEmail` row and creates a `processInboundEmail` task holding only its id. The row holds the real state:
  - a 5-minute lease claimed with a conditional update (F6);
  - its own attempt count: 1 try plus 3 retries. The task has a higher `maxAttempts`, because losing the race for a lease also uses up a task attempt.
- **Three layers against duplicates**: unique `deliveryKey` (same delivery), unique message hash per conversation (same email delivered once per recipient), and unique `(messageId, recipientKey)` per relayed email.
- **Relay sending**: a delivery row goes to `SENDING` before SMTP and `SENT` after. A caught error allows a retry. A row left in `SENDING` by a crash is not re-sent: one rare missing email is preferred to a duplicate, as FR-042 requires.
- **Limits** are counted inside a transaction that locks the conversation row. Notice limits use an advisory lock per address. Otherwise parallel replies could exceed them.
- **Timing**: `/api/tasks/cron` must run every minute to meet SC-002. This is already configured for Vercel; other operators must schedule it, and the admin page says so.

## R10. Booking history

- **Decision**: add source `EMAIL_REPLY` and action `EMAIL_COMMAND`, and write through the audit *repositories* directly, not the queue (F13). The booking owner can already view these logs.
- **Data**: command, outcome, reason code, sender address, whether verified. Message text is not included.
- The actor is the user for the host, the attendee for participants, and a guest for everyone else. A seat attendee whose seat was just cancelled is recorded as a guest, because the attendee row is gone.

## R11. Proof of source per inbound method

| Method | Proof | Covers content | Freshness | Rejection status |
|---|---|---|---|---|
| Postmark | Basic auth in the webhook URL. Postmark offers no signature | No | None available; duplicates caught by `MessageID` | 401 |
| Mailgun | HMAC-SHA256 in headers over timestamp + whole body | Yes | 12 h | 401 |
| SendGrid | ECDSA signature over timestamp + raw body, through a security policy | Yes | 73 h | 401 |
| Own server | HMAC-SHA256 over timestamp, nonce, envelope and body hash | Yes | 5 min | 401 |

- **Mailgun**: use a route URL ending in `/json`. Its signature covers the whole body, whereas the form variant signs only a timestamp and token, so a captured signature could be reused with different content. **Verify** the exact bytes with a real delivery.
- **Why 401 and not 403**: Postmark stops retrying on 403, so a mistake during rotation would lose replies. Mailgun retries for 8 hours and SendGrid for 72 hours on any other error. Mailgun treats 406 as final, so it is used only for oversized mail.
- **Freshness windows** exceed each provider's retry period, because it is not documented whether retries are re-signed. Replays inside the window are caught by `deliveryKey`, whose rows are kept for 30 days.
- **SendGrid**: requires "POST the raw, full MIME message". The form body is decoded as Latin-1 so the original bytes survive. **Verify** key encoding and signed bytes; the documentation refers to the Event Webhook for both.
- **Rotation** (FR-041): each credential variable accepts a comma-separated list, and any entry is accepted.
- Comparisons are constant-time. Credentials are checked before the body is parsed.

## R12. Delivery script for Postfix and Exim

- **Decision**: one dependency-free Node.js file, `scripts/inbound-email/deliver.mjs`. It reads the message on stdin and the secret from a file.
- **Rationale**: keeps to the repository's language. A shell script would have to pass the secret to `openssl` as an argument, where other users of the server can see it (FR-041).
- It refuses to run if the secret file is readable by everyone. On network errors, 401, 429 or 5xx it exits with 75 so the mail server queues and retries; each retry is signed afresh.
- **Cost**: the mail server needs Node 18 or later. Python was considered and is more often preinstalled, but would add a language to the repository.

## R13. Size limit

- **Decision**: 40 MB per request, enforced while reading, answered with 413 (406 for Mailgun). Attachments are counted and discarded, never stored. Stored text is capped at 512 KB.
- **Rationale**: a 25 MB email grows by about a third in base64, to roughly 34 MB.
- **Limit**: hosts with their own request cap, such as Vercel functions, reject large mail earlier. The admin page mentions this.

## R14. Automatic replies and loops

- **Decision**: ignore mail with `Auto-Submitted` other than `no`, `Precedence: bulk/junk/auto_reply`, `X-Autoreply`, an empty return path, `multipart/report`, a mailer-daemon sender, or our own sending address or marker header. `X-Auto-Response-Suppress` alone is not treated as automatic, since it is a request to others.
- Relays and notices carry `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All` and `X-Cal-Booking-Reply: 1`.

## R15. Who sees what

- **Decision**: one `BookingConversationPresenter` turns stored messages into what a given viewer may see. Relayed emails, the booking page and the host panel all use it, so hidden-attendee rules exist in one place.
- **Hidden-attendee sessions**: other seat attendees see "An attendee". The sender's own email, phone number and full name are also replaced in the text they receive. This is best effort: people can still identify themselves in other words.
- **Seat attendee commands** are visible to the host and that person only.
- **Booking page**: rendered on the server; host-only messages are never sent to the browser unless the signed-in user is the booking's owner.

## R16. Measurement

- **Decision**: a small daily counter table, incremented when an email, command, cancellation or confirmation completes.
- **Rationale**: log rows are deleted after 30 days, and neither the time nor the channel of a cancellation or confirmation is stored today, so shares could not be computed later.
- **Limit**: counting starts when the feature is deployed.

## Sources

- [Postmark inbound webhook](https://postmarkapp.com/developer/webhooks/inbound-webhook) and [webhooks overview](https://postmarkapp.com/developer/webhooks/webhooks-overview)
- [Mailgun: receiving messages over HTTP](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http)
- [SendGrid: securing Inbound Parse webhooks](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks), [Inbound Parse setup](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/setting-up-the-inbound-parse-webhook) and [retry logic](https://support.sendgrid.com/hc/en-us/articles/46513815674395-Understanding-Inbound-Parse-Webhook-Retry-Logic)
