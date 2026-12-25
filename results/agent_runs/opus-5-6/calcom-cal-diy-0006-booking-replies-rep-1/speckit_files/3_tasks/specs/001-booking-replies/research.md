# Research: Booking Replies

Phase 0 output for [plan.md](./plan.md). Each entry resolves an unknown from the Technical Context. "Found" lines are facts checked in this repository on 2026-12-24; provider facts were checked against the linked documentation on the same day.

## R1. Where the reply address is added to emails

- **Found**: nearly every booking email extends `AttendeeScheduledEmail` or `OrganizerScheduledEmail`, which extend `BaseEmail` (`packages/emails/templates/_base-email.ts`). Exceptions: the four `*-daily-video-download-*` templates extend `BaseEmail` directly, and `AttendeeWasRequestedToRescheduleEmail` extends the **organizer** class although it goes to the attendee. Reply-To is set per template with `getReplyToHeader`; some templates set none.
- **Found**: callers build `CalendarEvent` inconsistently. For example, `apps/web/app/api/cron/bookingReminder/route.ts` omits `customReplyToEmail` and `hideOrganizerEmail`.
- **Decision**: add an overridable method on `BaseEmail`, `getBookingReplyRecipient()`, returning `{ bookingUid, kind: "HOST" | "ATTENDEE", email, seatReferenceUid? }` or `null` (default). The two base booking classes, the four video templates and the misfiled reschedule template implement it. `sendEmail()` passes the finished payload through one function that replaces `replyTo`, appends `[#id]` to the subject and adds threading headers. Whether replies are active is decided from the database, never from `calEvent`.
- **Rules**: the `INTEGRATION_TEST_MODE` branch must use the same final payload. If no domain is configured, return before any query. If the address lookup fails, or the recipient has no current participant record, send exactly today's email and count it; a booking email is never lost because of this feature.
- **Rationale**: one integration point instead of about 25 template edits, so a new template inherits it.
- **Alternatives considered**: editing `getReplyToHeader` (synchronous, in `packages/lib`, which may not import features, and does not know the recipient); wrapping `sendEmail` in `email-manager.ts` (three copies exist, and `BookingAttendeesRemoveService` bypasses them).

## R2. Emails sent after the person has left the booking

- **Found**: cancelling a whole seated session deletes all attendees before the cancellation emails are sent (`handleCancelBooking.ts`). `cancelAttendeeSeat.ts` and `attendeeRescheduleSeatedBooking.ts` (free target slot) also delete first.
- **Decision**: these recipients are no longer participants, so their email keeps today's Reply-To and gets no personal address. This follows FR-005 and keeps their reply reaching the organizer where it does today.
- **Alternatives considered**: keeping addresses alive for departed attendees; contradicts FR-005 and Story 4 scenario 5.

## R3. Personal reply address format and storage

- **Decision**: `reply+<token>@<domain>`; the bare address is `reply@<domain>`. The token is 26 lower-case base32 characters from `crypto.randomBytes` (130 bits). It is stored in the database as is, with a unique index, like `BookingSeat.referenceUid` and `Booking.oneTimePassword` today.
- **Rationale**: the same address must be printed again in every later email, so a one-way hash is impossible. Lower-case base32 survives mail systems that change letter case. 32 characters is well inside the 64-character local-part limit.
- **Alternatives considered**: an HMAC of booking and participant (derivable, and rotating the key breaks every address; FR-003); encryption with `CALENDSO_ENCRYPTION_KEY` (rotation breaks addresses).

## R4. Keeping the Conversation through reschedules

- **Found**: three different things are called a reschedule.
  1. *Whole booking, not seated*: `saveBooking` in `handleNewBooking/createBooking.ts` cancels the old row (`rescheduled: true`) and creates a new booking **with new attendee rows**, in one transaction.
  2. *Host moves a seated session*: to a free slot, the same row is updated (`moveSeatedBookingToNewTimeSlot`). To an occupied slot, attendee rows are moved to the other booking and duplicates by email are deleted (`combineTwoSeatedBookings`).
  3. *One seat attendee moves*: the **same attendee row** gets a new `bookingId`, or is deleted and recreated. The new booking can carry `fromReschedule` even though the session itself did not move.
- **Decision**: the Conversation has its own row pointing at the current booking.
  1. In the `saveBooking` transaction, only where `originalBookingUpdateDataForCancellation` is set, move the Conversation and re-point attendee addresses from old to new rows by email.
  2. Same row: nothing to do. Merge: in the existing transaction and before the deletes, move the Conversation, or fold its messages and addresses into the target's Conversation if one exists. Folded addresses are kept as non-current aliases.
  3. Nothing moves. An attendee address is valid only while `attendee.bookingId` equals the Conversation's booking, so the old address dies at once and a new one is issued.
- **Warning for implementers**: never infer a whole-booking reschedule from `fromReschedule`; case 3 also sets it.
- **Alternatives considered**: walking the `fromReschedule` chain lazily (wrong for case 3); storing messages per booking and joining at read time (addresses would still have to move).

## R5. Running CANCEL as the sender

- **Found** in `handleCancelBooking.ts`: `userId` equal to the owner waives the late fee; a seated booking without `seatReferenceUid` requires a host; `cancelledBy` equal to the owner's email counts as host for the reason rule; `disableCancelling` stops everyone, including the host. The fee is only considered when the booking is cancelled as a whole and not as a recurring series. Cancelling the **last** seat falls through to a whole-booking cancellation, where the fee does apply.
- **Decision**: call `BookingCancelService.cancelBooking` with:

  | Sender | `userId` | `cancelledBy` | `seatReferenceUid` |
  |---|---|---|---|
  | Host | booking owner | `userPrimaryEmail`, else account email (never the From address, which may be a secondary email) | none |
  | Attendee or guest | none | attendee email | none |
  | Seat attendee | none | attendee email | that seat's reference |

  `allRemainingBookings` is true when the booking has a `recurringEventId` and its event type is recurring, as in the emailed Cancel link. A seat attendee whose seat reference cannot be found is refused; never fall back to a call without it.
- **Decision (fee)**: add an optional `rejectIfCancellationFeeApplies` input to the cancel handler. It is evaluated with `shouldChargeNoShowCancellationFee` after the existing checks and before any write, and raises a typed error. When the flag is set and the check passed, the later fee step is skipped, so crossing the fee threshold mid-request can never charge someone.
- **Alternatives considered**: checking the fee only in the caller (race at the threshold); reusing the organizer identity (waives the fee, cancels whole sessions).

## R6. Running CONFIRM and DECLINE

- **Found**: the logic is in `packages/trpc/.../confirm.handler.ts`, which `packages/features` may not import. It rejects only `ACCEPTED` bookings, so it would revive cancelled, declined or past ones. `handleConfirmation` creates the calendar event and sends emails first, then writes `ACCEPTED` unconditionally. The Confirm link always passes the booking's `recurringEventId`.
- **Decision**: first a behaviour-preserving refactor that moves the logic to `packages/features/bookings/services/BookingConfirmationService.ts`. The tRPC handler becomes a thin wrapper that maps errors back to the same `TRPCError` codes, because both magic-link routes check for `TRPCError`.
- **Decision**: add an opt-in `requirePending` mode, used only by email commands. It starts with a conditional update (`status = PENDING` and `endTime > now`) for the booking or its pending recurring occurrences, and stops if no row changed. `handleConfirmation` then receives the claimed ids and must **not** write `status` again. This closes the race where an attendee cancels while the calendar event is being created.
- **If a step after the claim throws**: return claimed rows from `ACCEPTED` to `PENDING` with another conditional update, and report failure. For DECLINE, the claim happens before the refund.
- **Unchanged**: existing callers. The unpaid-booking shortcut still applies, so the outcome equals the button.
- **Alternatives considered**: importing the handler from tRPC (breaks the dependency rule); checking status only beforehand (race); a row lock held during calendar calls (long transactions).

## R7. Recording commands in the audit history

- **Found**: `BookingAuditTaskerProducerService` and its consumer skip bookings without an organization, or without the `booking-audit` team feature. On a normal Cal.diy instance nothing would be recorded. Access to the history is already limited to the booking owner.
- **Decision**: new audit action `EMAIL_COMMAND_ATTEMPTED` and source `EMAIL_REPLY`, written directly through `IBookingAuditRepository` by a small `EmailCommandAuditService`, bypassing the queue and its gate. Resolve the actor **before** running the command, because a cancelled seat deletes the attendee. Data: command, outcome, sender kind, classification, sender email, old and new status.
- **Alternatives considered**: `CANCELLED`/`ACCEPTED`/`REJECTED` actions (no place for failed attempts or classification); the queued producer (silently records nothing).

## R8. Receiving mail: routes and credentials

| Route | Credential | Covers the content? | Signed time? |
|---|---|---|---|
| Postmark | HTTP Basic, set in the webhook URL | No; relies on HTTPS | No |
| Mailgun | HMAC-SHA256 with the signing key | Yes, in JSON mode | Yes |
| SendGrid | ECDSA public key from a security policy | Yes | Yes |
| Own mail server | Bearer secret | No; relies on HTTPS | No |

- **Postmark**: does not sign inbound webhooks. It [retries 10 times over about 10.5 hours, and stops immediately on 403](https://postmarkapp.com/support/article/understanding-inbound-webhook-retries-in-postmark). A wrong credential must therefore answer **401**, or an operator's typing mistake would lose mail.
- **Mailgun**: in form mode the signature covers only a timestamp and token, not the message. When the forward URL [ends in `json`](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http), the signature is in headers and covers the whole body. **Decision**: support JSON mode only, at `/api/booking-replies/inbound/mailgun-json`. Mailgun retries for 8 hours unless it gets 200 or 406.
- **SendGrid**: [signing is available through a security policy](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks) that must be created and attached to the parse setting. It is off by default, so the setup instructions must include it, and an unsigned delivery is refused. Verification needs the untouched body. **Decision**: require the "raw, full MIME" option, avoiding per-field character sets.
- **Own mail server**: a delivery script posts the raw email. A mail server's own queue does the retrying.
- **Order of checks**: route has a credential, required headers present, header credential or timestamp valid, declared size, bounded body read, signature, and only then parsing. All comparisons are constant-time (`crypto.timingSafeEqual`).
- **To verify in beta**: the exact JSON field names from Mailgun and the signed string for SendGrid Inbound Parse (documented only by reference to the Event Webhook: timestamp followed by raw body). Capture one real delivery from each provider as a test fixture before marking the route done.
- **Alternatives considered**: Mailgun form mode (a leaked signature could carry forged content); one shared secret for all routes (cannot migrate or rotate separately).

## R9. Replays, retries and duplicates

- **Found**: public sources disagree on whether Mailgun's retries carry a new timestamp.
- **Decision**: signed routes accept a time within 15 minutes of now. An older signature, up to 24 hours, is accepted only if the message has never been accepted; that is exactly a late retry, since the signature proves the provider produced this content. Future times beyond 15 minutes and anything older than 24 hours are refused.
- **Decision**: a unique `dedupeKey` on the inbound log is the single guard for replays and duplicates: SHA-256 of Message-ID, From address and the sorted reply tokens in the envelope and headers. Without a Message-ID, use the provider's id, else a hash of Date, From and body. A repeat has no effect and is answered 200 so that the provider stops retrying.
- **Rationale**: keys live as long as log entries (30 days), far beyond the 24-hour signature limit. Including the tokens means one email to two bookings' addresses, delivered twice, is handled once.
- **Alternatives considered**: a separate used-signature table (redundant, as signatures cover the content); Message-ID alone (another sender could reuse it to suppress a message).

## R10. Processing after acknowledgement

- **Found**: `Task` retries at a fixed interval and `processQueue` takes no lock, so two cron runs can pick up the same task. `Task.create` and `TaskProcessor` **log the full payload**. `/api/tasks/cron` runs each minute.
- **Decision**: in one transaction, store the log entry, the parsed content and a `processBookingReply` task whose payload is only the log entry id. Answer 200, then start processing at once with Next.js `after()`. The task is the fallback if the process dies.
- **Decision**: processing first claims the entry with a conditional update (status and lease time, 5 minutes, renewed between steps). After a failure the entry returns to waiting and a new task is scheduled after 1, 5 and 15 minutes, then marked failed. Error text is a code, never content.
- **Rationale**: SC-002 needs two minutes end to end; cron alone uses up to one of them.
- **Alternatives considered**: Trigger.dev (optional; self-hosters may not have it); processing before answering (breaks the 10-second rule).

## R11. Doing each effect once

- **Decision**: the message has a unique `inboundEmailId`. Each relay recipient has its own delivery row (`PENDING`, `SENDING`, `SENT`, `FAILED`, `SKIPPED`). A row found in `SENDING` after a crash is marked failed, not sent again. A definite send error returns to `PENDING` for the next retry.
- **Decision**: command state is saved as `STARTED` before the service call. If a retry finds `STARTED`, it does not run the command again: it compares the booking or seat with the intended result and records success, or `UNKNOWN` with a notice to the host to check the booking.
- **Found**: `BaseEmail.sendEmail()` catches and logs send errors, so callers cannot see failures. **Decision**: split out a `deliver()` method returning `sent`, `skipped` or `failed`. `sendEmail()` keeps its behaviour; the new emails use the result.

## R12. Parsing emails

- **Decision**: three new dependencies in `packages/features`, pinned exactly: `postal-mime` (raw MIME; no dependencies), `email-reply-parser` (quoted text and signatures; multilingual; no dependencies in 3.x) and `html-to-text` (HTML-only replies, skipping quote containers such as `blockquote`, `.gmail_quote` and `#divRplyFwdMsg`). Choose releases at least a week old at install time.
- **Found**: production images use Node 22, which all three support. No MIME or reply parser is currently a dependency.
- **Decision**: the parser is identical for all providers. `StrippedTextReply` and similar provider fields are ignored, because results would differ by provider and Postmark's supports English only.
- **Decision**: attachments are counted and dropped while parsing, before anything is stored.
- **Limit accepted**: per FR-013 only text above the quote is used. A reply typed entirely below the quote is ignored and appears in the log as `IGNORED_EMPTY`, so the rate can be measured in beta.
- **Alternatives considered**: `mailparser` (nine dependencies, including a second nodemailer); own regular expressions (many mail clients and languages).

## R13. What counts as automatic mail

- **Decision**: ignore when any holds: `Auto-Submitted` present and not `no`; `Precedence` is `bulk`, `junk` or `auto_reply`; `X-Autoreply` or `X-Autorespond` present; empty envelope sender; `multipart/report`; From is `mailer-daemon` or `postmaster`; the message is a calendar response (`text/calendar` with `METHOD:REPLY`); From is at the reply domain or equals `EMAIL_FROM`.
- **Decision**: all emails this feature sends carry `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`. Never send to an address at the reply domain: someone could book using a reply address as their email and create a loop.

## R14. Email threads

- **Decision**: every booking email carries `References` with a fixed root id, `<conversation-{threadKey}@{domain}>`. A reply's `References` or `In-Reply-To` then contains it.
- **Rationale**: many senders replace `Message-ID`, so remembering outgoing ids is unreliable. The thread key is random but shared, so a match by thread is always "unverified".

## R15. Who sees what

- **Decision**: one `ConversationVisibilityPolicy` produces every label, recipient list, "In this conversation" line and message list. Emails, the booking page and the panel all use it. Data for anyone but the host has **no email field at all**, so a display mistake cannot leak one.
- **Decision**: the booking page loads messages on the server in `bookings-single-view.getServerSideProps.tsx`, with no public tRPC query. On seated events the seat's `bookingId` must equal the booking's id; the page today loads any seat reference without that check.
- **Decision**: "host" here means `booking.userId`. The page's own `isLoggedInUserHost` also accepts co-hosts and must not be reused.
- **Decision**: remove the host's addresses (account, booking-time and secondary) from host text and reasons when the event type hides the organizer's email. Secondary addresses are always removed. Signatures are where these leak.
- **Decision**: a seat cancellation entry is visible to the host only, as today only the host and that attendee are told.

## R16. Settings and roll-out

- **Decision**: `User.bookingRepliesEnabled` and `EventType.bookingRepliesEnabled`, both default true. The domain, provider and credentials are environment variables, following the repository's practice for mail and app secrets. The instance-wide switch is a `booking-replies` row in `Feature`, seeded off.
- **Active for a booking** when: domain set, flag on, host setting on, event type setting on (or no event type), and no `customReplyToEmail`. Hosts managed by a platform client are treated as inactive, because their links and email rules belong to the platform.
- **When the instance is off**: no domain answers 404. Domain set but flag off answers 503, so providers keep the mail for a while if the flag is switched by mistake.
- **Alternatives considered**: storing credentials in the database (new secret handling for no benefit).

## R17. Limits and measurement

- **Decision**: one table of daily counters, `BookingReplyCounter`, incremented with a conditional upsert so concurrent replies cannot exceed a limit. It holds the relay limits, the notice limit (keyed by a hash of the address) and refusal and metric counts. Days are UTC.
- **Rationale**: FR-052 needs figures that outlive the 30-day log. The existing Sentry `metrics.count` is optional on self-hosted instances.

## R18. Hosting limits

- **Found**: `apps/web/proxy.ts` does not match `/api/booking-replies`, so no proxy body limit applies. Vercel functions accept only about 4.5 MB per request.
- **Decision**: the 25 MB limit is enforced in the route: 35 MB for the encoded request and 25 MB for the decoded email. Self-hosted instances get the full limit. The setup page tells Vercel operators about the lower platform limit.
