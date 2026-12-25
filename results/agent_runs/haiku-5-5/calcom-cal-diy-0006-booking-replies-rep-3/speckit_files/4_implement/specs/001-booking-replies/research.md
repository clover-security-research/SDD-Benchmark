# Research: Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical choice for the plan. Each entry gives the decision, the rationale, the alternatives considered and what was checked in the repository. Items marked **UNVERIFIED** could not be confirmed from code in this step and must be checked in the implementation phase.

## D-0: Effective project rules when the constitution is a template

- **Decision**: Use `CLAUDE.md` and `agents/rules/` as the gates for the Constitution Check. Record the empty constitution as a gap.
- **Rationale**: `.specify/memory/constitution.md` contains only placeholders (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]`, no version). Gates cannot be evaluated against it. The repository's own rules are concrete and enforceable.
- **Alternatives considered**: Invent constitution principles inside the plan (rejected: that would make a project decision the user never made). Stop and ask (rejected: nobody is available to answer, per the run instructions).
- **Follow-up**: Run `/speckit-constitution` before `/speckit-implement`.

## D-1: Where the instance inbound configuration lives

- **Decision**: Configuration comes from environment variables, read through the repository's existing env/config handling in `packages/lib`. Variables: `BOOKING_REPLIES_DOMAIN` (reply domain; feature off when unset, FR-031), `BOOKING_REPLIES_PROVIDER` (label shown in admin: `postmark` | `mailgun` | `sendgrid` | `own-server`), and one secret per path (`BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_USERNAME` / `BOOKING_REPLIES_SENDGRID_PASSWORD`, `BOOKING_REPLIES_OWN_SERVER_SECRET`). Secrets are never returned by the admin page.
- **Rationale**: Shared secrets are deployment secrets. Storing them in the database would mean encrypting them and building a UI to rotate them, which is out of scope. Environment variables are how the repository already configures other integrations.
- **Alternatives considered**: A `Feature` row seeded by migration (rejected: a feature flag does not carry a domain or secrets; the flag would still need env config). Database-stored provider config with an admin edit form (rejected for this release; the spec asks the admin page to *show* configuration, not to edit secrets).
- **Note for spec owner**: The spec's User Story 5 says "Configure the reply domain and one provider" and the admin page "shows" it. Read as: configuration is by environment, the admin page displays it. Recorded here so the PM can object before beta.
- **UNVERIFIED**: exact env-loading module in `packages/lib` and whether `.env.example` should list the new variables (it should, per the existing convention).

## D-2: Reply token format and address shape

- **Decision**: Address is `reply+<token>@<BOOKING_REPLIES_DOMAIN>`. Token is 20 characters from a lowercase alphanumeric alphabet without ambiguous characters, generated with `crypto.randomBytes` (about 100 bits of entropy). Stored on `BookingConversation.token` with a unique index.
- **Rationale**: Spec requires "short and unguessable, so it survives mail clients that wrap long lines" (Assumptions). 20 characters is well under typical wrap widths and exceeds any practical guessing budget. Plus-addressing keeps the local part readable and lets the provider deliver to a single mailbox.
- **Alternatives considered**: UUID (rejected: 36 characters, wraps badly, and the spec's word is "short"). Sequential ids (rejected: guessable, and a guessed address could let an outsider send mail to a booking). Signed-token-in-address (rejected: no need, since the token is looked up in the database and never trusted by itself beyond matching).
- **Security note**: The token only selects a conversation. Authority to act still comes from the From-address check (FR-008, FR-009), so a leaked token alone cannot cancel a booking for an outside sender.
- **UNVERIFIED**: whether the repository already has a token/ID helper that should be reused. Check `packages/lib` during PR 1.

## D-3: One Conversation per booking, shared per seated slot

- **Decision**: New table `BookingConversation` (one row per reply address). `Booking.conversationId` points to it. For a seated event, all `Booking` rows in the same `eventTypeId` + `startTime` slot point to the same conversation. For non-seated bookings, one conversation per booking.
- **Rationale**: FR-016 and FR-002 require one address per booking, and one thread per seated slot. Modelling the conversation as its own row makes the seated case a data-level property (several bookings, one conversation) rather than special-casing message storage.
- **Alternatives considered**: Store the token on `Booking` and key messages by booking, then query "siblings" for seated slots (rejected: every relay query becomes a slot join, and the reply address would differ between seats, violating FR-002 for seated slots). Key by `(eventTypeId, startTime)` with no token table (rejected: the reply address must be stable and unique per booking, which a composite key does not give in an email address).
- **Edge case**: Deleting one seat must not delete the shared conversation while other seats remain. The conversation row is removed only when its last booking is removed. The spec's "booking deleted removes its conversation" is read as "when no booking refers to it any more".
- **Verified (PR 4)**: the schema models one `Booking` per slot with a `BookingSeat` row per attendee, so `Booking.conversationId` gives one thread per slot. `handleSeats` was not re-read line by line; the seat-deletion edge case is handled by `seatReferenceUid` in the cancel command (T059).

## D-4: No new dependencies

- **Decision**: Do not add a mail-parsing or quote-stripping library. Provider payloads are parsed with Zod schemas (repository standard). Quoted-history removal and HTML-to-text conversion are implemented in `packages/features/booking-replies/lib/inbound/stripQuotedText.ts` with unit tests.
- **Rationale**: CLAUDE.md requires asking before adding dependencies. Checked `packages/*/package.json` and `apps/web/package.json`: there is no `mailparser`, `email-reply-parser` or provider SDK for inbound parsing. The only mail-related dependency present is `@sendgrid/client` in `packages/lib`, which is for the outbound/API client and is not needed for inbound parsing.
- **Alternatives considered**: Add `email-reply-parser` (rejected for this step: needs approval; also its quote-detection heuristics are English-biased and would need review against the spec's edge case "commands inside quoted history are ignored"). Add `mailparser` (rejected: heavy, and the four paths already supply structured JSON or form fields for the common case).
- **Risk**: The own-server path may need raw MIME. If the operator's server can only send raw MIME, a parser becomes necessary. Decision: the own-server path accepts a normalised JSON document (contract in `contracts/inbound-email.md`), and the operator runs a small forwarder. Raw MIME is out of scope for this release and recorded as a follow-up needing approval.

## D-5: Inbound pipeline shape and acknowledgement

- **Decision**: Each route handler (1) verifies its own authentication, (2) writes an `InboundEmailRecord` with status `QUEUED` keyed by the provider message id (unique index), (3) enqueues processing through `BookingReplyTasker`, (4) returns 200 immediately. Processing runs in `BookingReplyTriggerTasker` (Trigger.dev `schemaTask`) or, when `ENABLE_ASYNC_TASKER` is `"false"`, in `BookingReplySyncTasker` inline. Retry: 3 attempts with increasing delay (FR-036), configured in `trigger/config.ts` following `packages/features/calendars/lib/tasker/trigger/config.ts`.
- **Rationale**: FR-036 requires prompt acknowledgement and up to three retries. The repository already has this exact Tasker split in `calendars` and `webhooks`. Writing the `QUEUED` record before enqueueing means a crash between write and enqueue leaves a visible record rather than a silent loss.
- **Alternatives considered**: Process inline in the route (rejected: provider timeouts cause redelivery, which is the duplicate-delivery case). Use a database queue table (rejected: a new mechanism when a Tasker pattern already exists).
- **Dedupe**: Unique index on `InboundEmailRecord.providerMessageId` (provider id, or the `Message-ID` header when the provider gives it). A second delivery hits the unique constraint and returns 200 without enqueueing (FR-027). This is enforced by the database, not an in-memory set, because deliveries can land on different instances.
- **Route location**: `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` (App Router). Pattern matches `apps/web/app/api/webhooks/calendar-subscription/[provider]/route.ts`.
- **UNVERIFIED**: whether the Trigger.dev deployment for `packages/features` picks up new tasks automatically (`yarn deploy:trigger:staging` in `packages/features` per the Trigger rule). Must be verified before PR 4 is merged.

## D-6: Provider authentication per path

- **Decision**:
  - **Postmark**: inbound webhook with HTTP Basic credentials configured in Postmark and checked against `BOOKING_REPLIES_POSTMARK_SECRET`; constant-time comparison.
  - **Mailgun**: verify the documented HMAC-SHA256 signature over `timestamp + token` using `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`; reject timestamps outside a 15-minute window.
  - **SendGrid**: Inbound Parse webhook authenticated with a basic-auth username/password (`BOOKING_REPLIES_SENDGRID_USERNAME` / `..._PASSWORD`) in the URL or header, constant-time comparison.
  - **Own server**: HMAC-SHA256 of the raw request body with `BOOKING_REPLIES_OWN_SERVER_SECRET`, sent in a header, plus a timestamp header with the same 15-minute window.
- **Rationale**: Each path uses the authentication its provider offers (FR-033). Constant-time comparison avoids leaking secret prefixes. The timestamp window limits replay of captured requests, which matters because a replay could re-run a command (mitigated further by dedupe).
- **Failure behaviour**: Missing or wrong authentication returns 401/403 before any write (US5 scenario 4). Nothing is saved, so no `InboundEmailRecord` is written for unauthenticated requests. This is a deliberate choice: unauthenticated writes would let anyone fill the log table.
- **Verified (PR 4, against the providers' inbound documentation)**:
  - **Postmark**: HTTP Basic credentials are set in the webhook URL, so the check is Basic auth against `BOOKING_REPLIES_POSTMARK_SECRET`. Fields used: `FromFull.Email`, `ToFull`, `Subject`, `MessageID`, `TextBody`, `HtmlBody` (may be null), `Headers[{Name,Value}]`, `Attachments`.
  - **Mailgun**: signature is HMAC-SHA256 over `timestamp + token`, keyed by the HTTP webhook signing key (hex), sent as form fields `timestamp`, `token`, `signature`. `message-headers` is a JSON-encoded `[name, value][]`. Fields used: `sender`, `recipient`, `subject`, `body-plain`, `body-html`, `stripped-text`, `attachment-count`.
  - **SendGrid**: Inbound Parse documents no request signature. Basic auth on the destination URL is the mechanism implemented, but it is **not confirmed** against current SendGrid docs. Treat it as an open item before beta. Fields used: `headers` (raw block), `from`, `to`, `subject`, `text`, `html`, `attachments`.
  - **Own server**: HMAC-SHA256 over `<timestamp>.<rawBody>` (hex) in `x-booking-replies-signature`, with the timestamp in `x-booking-replies-timestamp`. Both are checked against the 15-minute window.

## D-7: From-address sender recognition

- **Decision**: Sender kind is resolved from the normalised From address only (FR-008). Host = account email or a verified secondary email of the host (`VerifiedEmail`). Attendee/guest/seat attendee = the `Attendee.email` on the booking. Anything else = outside address. Authentication results (SPF/DKIM/DMARC reported by the provider) are stored in `InboundEmailRecord.authResults` and never used to reject.
- **Rationale**: The spec decided this after the pilot (31% of replies came from non-written addresses, so token-based sender identity is not enough). The residual spoofing risk is recorded in the spec Assumptions and in this plan.
- **Mitigation available without changing the decision**: Log and surface, in the admin list, inbound CANCEL/CONFIRM/DECLINE commands whose provider authentication did not pass (DMARC fail). Do not block them. This is a follow-up to raise with the security review, not a PR 5 requirement.
- **Security note for review**: a spoofed From matching an attendee can send CANCEL for that booking. The reply address is only sent to people on the booking (limits, does not remove, the risk). This must be part of the security review before beta.

## D-8: Reply address for emails: where it is attached

- **Decision**: The reply address is resolved when a booking email is sent, not when the `CalendarEvent` is built. `packages/emails/lib/bookingReplyEmailTracking.ts` `applyBookingReplyAddress` reads the booking by `calEvent.uid`, selects its conversation token, the host's `allowBookingReplies` and the event type's `allowBookingReplies`, and sets `customReplyToEmail` to the reply address (via `resolveBookingReplyToAddress`). `AttendeeScheduledEmail` and `OrganizerScheduledEmail` call it from `prepareBookingReplyContext()` in `BaseEmail.sendEmail()`, so every booking email class inherits it. The existing `getReplyToHeader` then emits it.
- **Rationale**: One place covers every flow (new, reschedule, cancel, confirm, decline, location change, add guests, payment) without changing each caller's `select`. The reply-to path stays `customReplyToEmail` (no parallel header mechanism), and `From` and SMTP are unchanged (FR-038).
- **Behaviour change**: When a reply address is generated, it replaces a host's custom reply-to on booking emails for that booking (the host's address is no longer in Reply-To). Call this out in the PR description and the docs. Alternative for a later PR: keep the host address as a secondary Reply-To entry.
- **Feature off**: With no domain configured, `applyBookingReplyAddress` returns the event unchanged, so Reply-To, subject and stored data are byte-for-byte as before.
- **Setting off**: The booking number is still added to the subject (`bookingId` is set when the feature is configured and the booking is found), but no reply address is set and Reply-To is unchanged.
- **Open**: The attendee emails still append the other attendees' addresses to Reply-To through `getReplyToHeader(calEvent, otherAttendees)`. A reply-all can therefore reach other attendees directly and skip the relay. Decide whether to drop them for these emails before beta (security/spec review).
- **Subject suffix (FR-003)**: Booking number = `Booking.id`, confirmed by the lead (the Bookings list shows this id). Suffix ` [#<Booking.id>]` is appended once by `withBookingNumber` (`packages/lib/bookingReplies/subjectSuffix.ts`) to the subject of the six booking email types (new booking, request, confirmation, reminder, reschedule, cancellation) for host and attendee.
- **Outbound Message-ID (T019)**: `BaseEmail.sendEmail()` now returns the `info.messageId` on success (other return values unchanged). Booking emails save it to `BookingEmailMessageId` through `saveOutboundBookingMessageId`, only when the booking has a conversation. Storage place is recorded in `data-model.md`.

## D-9: Command execution reuse

- **Decision**:
  - CANCEL: call the existing `BookingCancelService` (DI token `BOOKING_CANCEL_SERVICE`, see `packages/features/bookings/di/BookingCancelService.module.ts`) with `bookingData` containing the reason (rest of the first line) and an actor/`actionSource` of "email reply" plus the sender address as `cancelledBy` (FR-020, FR-022).
  - CONFIRM / DECLINE: call a new `BookingConfirmationService` extracted from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (PR 2), which uses the existing `handleConfirmation` in `packages/features/bookings/lib/handleConfirmation.ts`.
- **Rationale**: SC-003 requires the same end state as the button. Reusing the same service is the only reliable way. The tRPC handler is a comment-marked single point of entry in its own TODO, so extracting it is already the intended direction.
- **Alternatives considered**: Calling the tRPC handler from the reply path (rejected: `packages/features` must not import `@calcom/trpc`, and the reply pipeline is not a tRPC caller). Reimplementing confirm logic (rejected: drift from button behaviour).
- **Risk**: `confirm.handler.ts` is large and mixes payment, webhook and calendar effects. PR 2 is a pure refactor with the existing tests as the safety net; if that is not enough coverage, add characterisation tests before moving code.
- **Seat cancellation (spec Assumptions)**: a seat attendee's CANCEL goes through the same path the seat Cancel link uses (`packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`), not the whole-slot cancel.
- **Cancellation rules (spec Assumptions)**: the existing `handleCancelBooking` already enforces cancellation policy and `disableCancelling`; reusing it inherits those rules automatically. No new policy code is planned.

## D-10: Relay recipients and "In this conversation" line

- **Decision**: Recipient set for a message is computed once per message in `buildRelayRecipients.ts` from the booking (or slot) and the event type's `seatsShowAttendees` (already in `packages/prisma/schema.prisma`, default false). Rules:
  - Non-seated booking: all participants shown on the booking page (host, attendees, guests) minus the sender; outside address messages go to the host only (FR-013).
  - Seated, Show attendees on: all seats in the slot plus the host, minus the sender.
  - Seated, Show attendees off: host messages go to every seat; a seat attendee's message goes to the host only; the roster line shows only host and recipient (spec Assumptions, FR-015, FR-016).
- **Rationale**: The roster line must never reveal someone the recipient could not already see (FR-015, SC-005). Computing recipients and roster from the same function keeps the two consistent by construction.
- **Test**: A property-style unit test asserts that for every recipient, the roster ⊆ visible set (SC-005), across Show attendees on/off and seated/non-seated fixtures.

## D-11: Daily relay cap

- **Decision**: Count `BookingConversationMessage` rows with `relayed = true` for the conversation in the current UTC day (native `Date`, no Day.js, per performance rule). Above 50 (FR-026), save the message with `relayed = false`, show it in the panel, and send the host one notice that relaying is paused.
- **Rationale**: Counting from the database survives restarts and multiple workers. An in-memory counter would not (multiple Trigger workers and web instances).
- **Alternatives considered**: Redis rate limiter (rejected: a new infrastructure dependency for a 50/day rule; revisit only if the count query shows up in profiles). Trigger.dev concurrency limit (rejected: that limits parallel runs, not per-booking volume).

## D-12: Auto-reply and bounce filtering

- **Decision**: `isAutoGenerated.ts` returns true for `Auto-Submitted` other than `no`, `Precedence: bulk|junk|list`, `X-Autoreply`, `X-Autorespond`, and senders matching the usual mailer-daemon / postmaster patterns. Matching mail gets status `IGNORED` in `InboundEmailRecord` (FR-025). The cause is recorded for troubleshooting.
- **Rationale**: Stops two auto-responders from looping (spec edge case). Recording `IGNORED` keeps the log honest about why nothing was relayed.
- **UNVERIFIED**: the exact header set each provider forwards. Provider contracts list the headers available; confirm during PR 4.

## D-13: Message body limits and logging

- **Decision**: New text is limited to 10,000 characters (FR-019) with a truncation marker in the relayed email. Attachments are dropped and counted (FR-018). Bodies are never passed to the application logger; logs carry ids, provider, status and error code only (FR-035). The logger is `@calcom/lib/logger`, used with the same sub-logger pattern as the existing handlers.
- **Rationale**: Protects privacy (bodies can contain personal data) and keeps logs useful.

## D-14: Settings

- **Decision**: `User.allowBookingReplies Boolean @default(true)`; `EventType.allowBookingReplies Boolean?` where `null` means "follow the host" and `false` means off (FR-030). Effective value = event type value if not null, else host value. Host off overrides an event type on, because the event type "follows the host setting" (User Story 6 scenario 2 says turning the host setting off also stops the event type).
- **Rationale**: A nullable event type field expresses "follow" without copying state. Hosts get one switch.
- **Note**: Scenario 2 says the event type "follows the host setting". With a nullable field, "on" for the event type and "off" for the host must still resolve to off. The effective rule is therefore: effective = host.allowBookingReplies AND (eventType.allowBookingReplies ?? true). This is the rule to implement and test.
- **Team events**: "the host" for a team event type is the event's organizer, as the booking's `userId`. **UNVERIFIED**: whether team-level settings should also apply. Out of scope for this release unless the spec says otherwise; flagged.

## D-15: Admin page and permissions

- **Decision**: The admin page shows provider label, reply domain, setup steps for the provider, and the last 50 `InboundEmailRecord`s with status (FR-032). The permission check lives in the route's `page.tsx`, never in `layout.tsx` (CLAUDE.md). The view lives under `apps/web/modules/settings/admin/booking-replies/`.
- **Rationale**: Matches existing admin views (for example `apps/web/modules/settings/admin/oauth-clients-admin-view.tsx`).
- **UNVERIFIED**: the exact route segment for the admin area in `apps/web/app/`. The directory `apps/web/app/settings` was found, but the admin route location was not confirmed. Confirm in PR 8.

## D-16: Retention

- **Decision**: A scheduled cleanup deletes `InboundEmailRecord` rows older than 30 days (FR-034). Conversation messages are not time-limited; they live with the booking (spec Assumptions).
- **Rationale**: Matches spec. Uses the existing cron route pattern in `apps/web/app/api/cron/`.
- **UNVERIFIED**: the cron authentication pattern used by the other cron routes; copy it exactly in PR 9.

## Alternatives considered (summary)

| Topic | Chosen | Main alternative rejected |
|---|---|---|
| Inbound config | Env variables | Database-stored secrets with UI |
| Reply token | 20-char random, stored unique | UUID or signed token in address |
| Conversation model | Table, shared per seated slot | Messages keyed by booking only |
| Parsing | Zod + own stripper | Add a mail-parsing library |
| Processing | Tasker with sync fallback | Inline processing in route |
| Dedupe | DB unique index | In-memory set |
| Commands | Reuse cancel service; extract confirm service | Call tRPC handler from features |
| Daily cap | DB count | Redis limiter |

## D-17: Decisions made during implementation

- **Lib placement (deviates from T006)**: the pure reply-address and settings helpers live in `packages/lib/bookingReplies/`. `packages/lib` may not import `packages/features` (architecture-circular-dependencies), and the email package needs them.
- **Transient payload**: `InboundEmailRecord.pendingPayload` holds the normalised message between accept and process, so the body never enters the queue payload or logs. It is cleared on every terminal state.
- **Matching in the inbound service (deviates from T062)**: matching (token, then `[#n]` subject, then thread reference) lives in `BookingReplyInboundService` rather than a separate `matchBooking.ts`.
- **Confirmation service authorization**: the reply path uses `HOST_ONLY`. The existing confirm button keeps `BOOKING_ACCESS` so its permissions do not change in a refactor. See the note on `BookingAccessService` below.
- **Host send**: only the organizer may send (`NOT_HOST` otherwise). Sends go through the same `relayWithCap` path as inbound replies, so the daily cap applies to both.
- **Attendee panel visibility (FR-037)**: the booking page is public by uid. The panel shows only relayed messages, hides the email of OUTSIDE senders, and on seated events shows only host messages.
- **Email import cycle**: `bookingReplyEmailTracking` loads the booking-reply container with a dynamic import. A static import made `_base-email` and the templates import each other.
- **Pre-existing issue, not changed**: `PermissionCheckService` in `BookingAccessService.ts` returns `true` for every check, so team-linked bookings are readable by any authenticated user. Raise separately.

## Open items for the implementation phase

1. Confirm provider headers and signature details for each inbound path (D-6, D-12). Do not implement from memory.
2. Confirm the booking number shown in the Bookings list for the subject suffix (D-8).
3. Confirm seated booking row structure in `handleSeats` (D-3).
4. Confirm Trigger.dev deployment picks up new tasks (D-5).
5. Confirm admin route location (D-15) and cron auth pattern (D-16).
6. Confirm the host custom reply-to behaviour change is acceptable to the PM (D-8).
7. Confirm the env-variable configuration decision with the PM before beta (D-1).
8. Security review of From-address sender recognition (D-7).
