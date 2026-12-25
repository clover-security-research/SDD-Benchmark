# Research: Booking Replies

**Feature**: `001-booking-replies` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point below was decided by the planner and is recorded here. Decisions marked **Review** change shared code, add a dependency or touch the schema, which the repository's rules list under "ask first"; a maintainer should confirm them before the matching PR is merged.

Findings come from reading this checkout. File paths are relative to the repository root.

## 1. Findings in the existing code that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | Almost every booking email class extends `AttendeeScheduledEmail` or `OrganizerScheduledEmail`; four recording/transcript emails extend `BaseEmail` directly and hold a `calEvent`. All are sent through `BaseEmail.sendEmail()`. | `packages/emails/templates/*.ts`, `_base-email.ts` | One hook in `BaseEmail` plus six overrides covers every booking email, including the request reminder (D1). |
| F2 | Reply-To is built today by `getReplyToHeader`: the organizer's email (or the event type's `customReplyToEmail`) plus, on attendee emails, the other attendees' addresses. | `packages/lib/getReplyToHeader.ts`, `attendee-scheduled-email.ts:50` | The booking reply address replaces this header when the feature applies (D2). |
| F3 | No code sets `Message-ID`, `In-Reply-To` or `References` today. Nodemailer's send result is discarded. | `_base-email.ts:74-97` | A Message-ID that can be recognised later has to be set by this feature (D5). |
| F4 | `handleCancelBooking` has no caller check beyond the booking uid. Host and attendee differ only by its inputs: `userId` (host: skips the no-show fee, may cancel a whole seated booking), `cancelledBy` (decides which "reason required" rule applies) and `seatReferenceUid` (cancels one seat). | `packages/features/bookings/lib/handleCancelBooking.ts:146-190`, `payment/processNoShowFeeOnCancellation.ts:22` | A reply command must pass exactly the inputs that the sender's own Cancel link produces (D9). |
| F5 | Confirm and decline live in `confirmHandler` inside `packages/trpc`. The email buttons call it from `apps/web/app/api/link/route.ts` and `api/verify-booking-token/route.ts`. Its permission check is `BookingAccessService.doesUserIdHaveAccessToBooking`. | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts:167` | `packages/features` may not import `@calcom/trpc` (Biome rule, `biome.json:320`). The call is injected from `apps/web` (D10). |
| F6 | `BookingAccessService` uses a local `PermissionCheckService` stub whose `checkPermission()` always returns `true`. For a booking whose event type has a `teamId`, every signed-in user passes the check. | `packages/features/bookings/services/BookingAccessService.ts:6-11,85-95` | Pre-existing. It would expose every Conversation on team event types to any signed-in user who knows the booking uid (D13, R1). |
| F7 | The booking audit trail exists (`BookingAudit`, producer service, sources `WEBAPP`, `MAGIC_LINK`, …) but cancel and confirm do not write to it in this checkout, and the producer skips bookings without an organization or with the `booking-audit` flag off. | `packages/features/booking-audit/**`, `BookingAuditTaskerProducerService.ts:103-115` | The feature queues the audit entry itself and also keeps its own durable record in the Conversation (D11). |
| F8 | The internal tasker logs full task payloads, retries at a fixed interval or on the next tick, and is run every minute by `/api/tasks/cron`. | `packages/features/tasker/repository.ts:52`, `task-processor.ts:12-33`, `apps/web/vercel.json` | Task payloads carry only an id; increasing delays are scheduled by the feature (D7). |
| F9 | `checkRateLimitAndThrowError` allows everything when `UNKEY_ROOT_KEY` is unset and when the rate-limit service errors. | `packages/lib/rateLimit.ts:36-56` | Limits that the spec makes mandatory are counted in the database (D15). |
| F10 | The public booking page treats the booking uid as the secret. On a non-seated booking anyone with the uid sees every attendee's name and email. On a seated booking the viewer is identified only by `seatReferenceUid`; without it and without being the signed-in host, attendees are hidden unless **Show attendees** is on. The `email` query parameter is never verified. | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:65-190`, `apps/web/lib/booking.ts:136-221` | Defines "what the reader can already see" for FR-025 and FR-026 (D12, D14). |
| F11 | The only booking-details view for signed-in users is `BookingDetailsSheet`, shown when the `bookings-v3` flag is on. Without it, rows in the Bookings list link to the public booking page. | `apps/web/modules/bookings/components/BookingListContainer.tsx:220`, `BookingDetailsSheet.tsx` | The host panel is added to the sheet (D13, R4). |
| F12 | Admin pages check the admin role in `(admin-layout)/layout.tsx`. The repository guide says permission checks belong in `page.tsx`. | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/layout.tsx:16-24`, `CLAUDE.md` | The new admin page checks the role itself, and its data comes from `authedAdminProcedure` (D17). |
| F13 | No MIME parser, HTML-to-text converter or reply-quote parser is a dependency of `packages/features` or `packages/lib`. | all `package.json` files | Two small dependencies are added; quote stripping is written in-house (D6). |
| F14 | Workflows and their reminder emails are not part of this checkout (`packages/features/ee` does not exist). "Reminders" here means `OrganizerRequestReminderEmail`. | `apps/web/app/api/cron/bookingReminder/route.ts` | No workflow email code needs changing. |

## 2. Decisions

### D1. Where the reply address is attached

- **Decision**: `BaseEmail` gets a hook, `getBookingReplyTarget()`, that returns `null` by default. `AttendeeScheduledEmail`, `OrganizerScheduledEmail` and the four recording/transcript emails override it to return their `calEvent`'s `uid` and `bookingId`. `sendEmail()` calls `BookingReplyAddressService.resolveForEmail(target)` and, when it returns a value, sets `replyTo`, appends ` [#<booking id>]` to the subject and sets `messageId`. This happens before the `INTEGRATION_TEST_MODE` capture so tests see the final payload.
- **Rationale**: One place covers every booking email (F1). The sender (`from`) is not touched (FR-001).
- **Alternatives considered**: Adding the address to `CalendarEvent` where it is built: more than 20 build sites, easy to miss one. Editing each `send*` function in `email-manager.ts`: about 20 edits and the reminder cron would still be separate.

### D2. The booking reply address replaces the existing Reply-To

- **Decision**: When Booking Replies applies to an email, `replyTo` is the booking reply address only. The organizer's address, other attendees' addresses and the event type's `customReplyToEmail` are no longer put in Reply-To for that email. The event type's advanced tab shows a hint next to **Booking Replies** saying it takes the place of a custom reply-to address.
- **Rationale**: FR-001 and FR-002 need one address. Several Reply-To addresses would send each reply both to the Conversation and directly to people, and today's header already shows attendees each other's addresses.
- **Alternatives considered**: Keeping `customReplyToEmail` when set: the booking would silently have no reply address although both switches are on.

### D3. Address format and token

- **Decision**: `<local>+<token>@<domain>`, where `<domain>` is `BOOKING_REPLY_DOMAIN`, `<local>` is `BOOKING_REPLY_LOCAL_PART` (default `reply`) and `<token>` is 16 random bytes from `crypto.randomBytes`, written as 26 lower-case base32 characters (`a-z2-7`). The bare address `<local>@<domain>` is the one used for User Story 7.
- **Rationale**: 128 bits cannot be guessed (FR-003). Lower-case base32 survives clients that change letter case. The local part is 32 characters with the default, well under the 64-character limit and short enough not to be wrapped.
- **Alternatives considered**: A signed booking id (HMAC): reveals the booking number, which FR-003 forbids. The booking uid: it is the key to the booking page.

### D4. Where the token is stored

- **Decision**: A new table `BookingReplyAddress` (`bookingId` unique, `token` unique), created the first time an email is sent for a booking. A concurrent create that hits the unique constraint re-reads the row.
- **Rationale**: FR-002 asks for lazy creation for old bookings. A separate table avoids a new column and unique index on `Booking`, the largest table, and keeps the token out of the many existing `Booking` selects.
- **Alternatives considered**: `Booking.replyToken` column: simpler lookup, but a migration on `Booking` and a risk of the token leaking through an existing `select`.
- **Note**: The token is stored as is, because the same address must be written into every later email. It lets its holder post a message, never run a command (D8).

### D5. Finding the booking

- **Decision**, in FR-005 order:
  1. Any recipient field (To, Cc, Bcc, envelope recipient, provider "original recipient") holds an address on `BOOKING_REPLY_DOMAIN` with a token. If several different tokens appear, the first one in To, then Cc order that exists is used.
  2. The subject ends with `[#<digits>]` (trailing whitespace allowed).
  3. `In-Reply-To`, then `References`, holds a Message-ID issued by this instance.
- Message-IDs issued by this feature are `<m.<booking id>.<12 random hex>.<signature>@<BOOKING_REPLY_DOMAIN>>`. The signature is the first 16 hex characters of HMAC-SHA256 over `"<booking id>.<random>"` with a key derived from `CALENDSO_ENCRYPTION_KEY` and the label `booking-reply-message-id`. Step 3 accepts only IDs whose signature checks out. Nothing is stored per email.
- Matches from steps 2 and 3 are kept only when the sender is recognised (D8) and the sender check passes (D8). Otherwise the reply is treated as matching no booking (FR-006).
- **Rationale**: No table of sent Message-IDs is needed. The booking number in the ID reveals nothing the subject does not already show.
- **Alternatives considered**: Storing every sent Message-ID: a write per email and a second retention job.
- **Known limit**: Some sending services replace the Message-ID (Amazon SES does). On those, step 3 never matches and steps 1 and 2 still work.

### D6. Reading the reply

- **Decision**:
  - Raw MIME (own mail server path) is parsed with `postal-mime`. HTML-only bodies are converted with `html-to-text` (links kept as plain URLs, no formatting). Both are added to `packages/features`. **Review**: new dependencies.
  - New text is separated from quoted history and signature by an in-house pure function, `extractReplyText`. It cuts at the first of: a line starting with `>`; an "On … wrote:" line (English and the patterns of the common clients); `-----Original Message-----`; an Outlook `From:`/`Sent:` block; the signature delimiter `-- `; a line `Sent from my …`. Provider-supplied "stripped" fields are not used, so all four paths behave the same.
  - Attachments are never read or stored; only their count is kept.
  - Text is cut at 10,000 characters and flagged as shortened.
  - A command is recognised only from the first word of the first non-empty line (`CANCEL`, `CONFIRM`, `DECLINE`, any case, followed by end of line, whitespace or punctuation). A near miss is a first word at Damerau-Levenshtein distance 1 from a keyword.
- **Rationale**: The same result on every path is easier to test and explain. `email-reply-parser` would be a third dependency for about 100 lines of logic.
- **Alternatives considered**: `mailparser` (heavier, many transitive dependencies). Using Postmark's `StrippedTextReply` and Mailgun's `stripped-text` where present (different results per provider).

### D7. Queueing, retries and repeat deliveries

- **Decision**:
  - The inbound route authenticates, stores an `InboundEmail` row (the log entry, no text) and an `InboundEmailPayload` row (the text, deleted when processing ends), creates a tasker task `processInboundEmail` with payload `{ inboundEmailId }`, and returns 200. No booking logic runs in the request.
  - `InboundEmail.dedupeKey` is unique: SHA-256 of the provider name, the Message-ID header and the sorted recipient list; when there is no Message-ID, of the provider's own id or of the body. A second delivery with the same key is answered 200 and not stored (FR-032).
  - The task handler claims the row (`lockedAt`), processes it and never throws for a retryable failure. Instead it increments `attempts` and creates a new task scheduled 1, 5 and 15 minutes later; after the third retry the row is marked `FAILED` (FR-039).
  - A command is run at most once: `commandStartedAt` is written before the cancel or confirm call. A retry that finds it set does not run the command again; it reads the booking's status to record the outcome.
  - Each relay recipient has its own row with a status, so a retry sends only what was not sent.
- **Rationale**: Uses the existing background jobs (F8) without putting text or addresses into task payloads, which are logged (FR-042).
- **Alternatives considered**: Trigger.dev tasks: optional in this repository and off by default. `after()` in the route: no retries.

### D8. Recognising the sender and the sender check

- **Recognition (FR-007)**: The From header must hold exactly one address. It is compared, ignoring case, with: the booking owner's `User.email`, `Booking.userPrimaryEmail` and the owner's `SecondaryEmail` rows where `emailVerified` is set → **host**; else the `Attendee.email` values of the booking → **attendee** (role `GUEST` when the address is not the booker's address in `Booking.responses`, on a non-seated booking); else **outside address**. Host wins when an address is both. Display names in From are ignored (FR-024).
- **Sender check (FR-017)**: each inbound adapter turns what its mail path reports into one boolean, `verifiedFromDomain`, with the evidence kept in the log:

  | Path | Counts as verified |
  |---|---|
  | SendGrid | Form field `dkim` lists the From domain with `pass`, or form field `SPF` is `pass` and the domain of `envelope.from` equals the From domain. |
  | Postmark | Header `X-Spam-Tests` appears exactly once and contains `DKIM_VALID_AU`. |
  | Mailgun | Header `X-Mailgun-Spf` appears exactly once with `Pass` and the domain of the form field `sender` equals the From domain; or `X-Mailgun-Dkim-Check-Result` appears exactly once with `Pass` and the message has exactly one `DKIM-Signature` whose `d=` equals the From domain. |
  | Own mail server | An `Authentication-Results` header whose authserv-id equals `BOOKING_REPLY_SMTP_AUTHSERV_ID` (only the topmost such header) reports `dmarc=pass` with `header.from` equal to the From domain, or `dkim=pass` with `header.d` equal to it, or `spf=pass` with the `smtp.mailfrom` domain equal to it. |

  Domains are compared for exact equality, ignoring case. Anything missing, repeated or unparsable counts as not verified.
- **Rationale**: A result that does not tie the message to the From domain (plain "SPF pass" for some other envelope domain) proves nothing about the From line. "Exactly once" stops a sender from adding a look-alike header of their own.
- **Alternatives considered**: Organizational-domain ("relaxed") alignment: needs the Public Suffix List, another dependency; it can be added later and only raises the share of commands that work without the extra click. Verifying DKIM ourselves from the raw message: only the own-server path has the raw message.
- **To confirm during implementation** (the planner could read the public payload documentation but not test live accounts): the exact header names Mailgun adds, and that Postmark and Mailgun do not pass through a sender-supplied copy of those headers as the only copy. The quickstart has a forged-header test for each path; a path that fails it must report `verifiedFromDomain = false` always until fixed.

### D9. CANCEL by reply

- **Decision**: `BookingReplyCommandService` calls `handleCancelBooking` with the inputs that person's own Cancel link produces:

  | Sender | Call |
  |---|---|
  | Host | `userId` = owner id, `cancelledBy` = owner email, `uid`, reason. |
  | Attendee or guest, not seated | no `userId`, `cancelledBy` = attendee email on record, `uid`, reason. |
  | Seat attendee | as above plus `seatReferenceUid` of the `BookingSeat` for that attendee row. Two seats under the same address: the command fails with a notice. |

  `allRemainingBookings` and `cancelSubsequentBookings` are never set. `skipCancellationReasonValidation` is never set. The handler's own errors (already cancelled, ended, cancelling disabled, reason required) are mapped to command outcomes and notices.
- **Rationale**: FR-014 and FR-015. Passing the host's `userId` for an attendee would waive the no-show fee and allow cancelling a whole seated slot (F4).

### D10. CONFIRM and DECLINE by reply

- **Decision**: The feature defines a port, `BookingRequestDecisionPort.decide({ bookingId, hostUserId, confirmed, reason })`, in `packages/features/booking-replies`. `apps/web/lib/booking-replies/registerBookingRequestDecisionPort.ts` implements it by calling `confirmHandler` exactly as `apps/web/app/api/link/route.ts` does (same context fields, `recurringEventId` from the booking, `emailsEnabled: true`) and registers it. `apps/web/app/api/tasks/cron/route.ts` imports that file. If nothing is registered the command fails closed and is retried.
- Before calling the port, the command service checks: the sender is recognised as the host, where host means `booking.userId` only; the sender check passed; the booking is `PENDING`. `confirmHandler`'s wider access check (F6) is therefore never the only guard.
- **Rationale**: FR-013 and FR-014 with the dependency direction the repository enforces (F5).
- **Alternatives considered**: Moving `confirmHandler` into `packages/features` first: a 487-line move plus its tests, a separate refactor larger than a whole PR budget. Calling `/api/link` over HTTP from the job: depends on the instance reaching itself and reports errors through a redirect URL.

### D11. Recording commands

- **Decision**: Add `EMAIL_REPLY` to the `BookingAuditSource` enum and to `ActionSourceSchema`, and an optional `emailReplyFrom` to `BookingAuditContextSchema`. After a command is carried out the command service queues the matching audit entry (`queueCancelledAudit`, `queueAcceptedAudit`, `queueRejectedAudit`) with a user actor for the host or an attendee actor for an attendee. The same fact is always written as a `COMMAND` entry in the Conversation with the sender's address.
- **Rationale**: FR-018. The audit producer drops entries for bookings without an organization or with `booking-audit` off (F7); the Conversation entry is the record that always exists.
- **Review**: enum change in `schema.prisma`.

### D12. Who receives a relayed message, and what they are shown

`computeRelayPlan` is one pure function that returns, for a message, the list of recipients and, for each recipient, the people they may be shown. Everything that sends or displays uses it.

| Booking | Sender | Recipients |
|---|---|---|
| Not seated | Host | every attendee row |
| Not seated | Attendee or guest | host, every other attendee row |
| Seated, any | Host | every attendee row with a seat |
| Seated, Show attendees on | Seat attendee | host, every other seat attendee |
| Seated, Show attendees off | Seat attendee | host only |
| Any | Outside address | host only |

- The host is reached at `Booking.userPrimaryEmail`, else the owner's account email, as organizer emails are today. The sender never receives their own message. Addresses are de-duplicated ignoring case.
- "In this conversation" line for a recipient: names of the other people who will receive that recipient's reply and whom the recipient can already see on their booking page (F10); the rest as a count ("and 3 others"). With Show attendees off a seat attendee sees "Your reply goes to <host name>". On the relay of an outside address's message the host sees that a reply goes to the people on the booking and not to the outside address.
- The host's email address is never printed. Where `hideOrganizerEmail` is on, team members' addresses are not printed either, as in `WhoInfo.tsx`.
- Sender shown as: name on record for host and attendees; for an outside address, the address itself with "not on this booking".
- The booking card is rendered with the same components and the same per-recipient `CalendarEvent` shaping that the recipient's own booking emails use (`CalendarEventBuilder.fromBooking`; for seats, `attendees = [recipient]` and `attendeeSeatId` when Show attendees is off). Manage links are left out when the booking is cancelled or has ended.
- **Rationale**: FR-020 to FR-025.

### D13. The Conversation for signed-in users

- **Decision**: A Conversation section in `BookingDetailsSheet`. `viewer.bookings.getConversation` returns every entry and is guarded by the same call `getBookingDetails` uses, `BookingAccessService.doesUserIdHaveAccessToBooking`. `viewer.bookings.sendMessage` requires `booking.userId === ctx.user.id`.
- **Prerequisite (R1)**: The stub in `BookingAccessService` (F6) is replaced by a real membership check (team role in `fallbackRoles`) in its own small PR before the read procedure ships. **Review**: this tightens an existing check that confirm, booking details and report handlers also use.
- **Rationale**: FR-026 asks for "exactly the people who can already open that booking's details". Using the same service keeps that true by construction; fixing the stub keeps it from meaning "any signed-in user".

### D14. The Conversation on the booking page

- **Decision**: `viewer.public.bookingConversation({ bookingUid, seatReferenceUid? })`. The server works out the viewer itself:

  | Case | Shown |
  |---|---|
  | Not seated | entries whose sender is not an outside address |
  | Seated, valid `seatReferenceUid` of this booking | entries that seat's attendee sent or is a recipient of |
  | Seated, signed-in host | entries whose sender is not an outside address |
  | Seated, neither | nothing |

  Entries carry the sender's name on record and role, never an email address. The page shows no compose box in this version.
- **Rationale**: FR-026 and F10. On a non-seated booking every non-outside message was relayed to everyone on it, so "sent or was relayed" is the same set for every participant, and the page already shows those people.
- **Alternatives considered**: Asking the viewer to prove their email first: the booking page has no such step today, and FR-026 says to use the page's existing means of access.

### D15. Limits

- **Decision**: Both mandatory limits are counted in PostgreSQL inside a transaction that takes a `pg_advisory_xact_lock` on the booking id or on a hash of the address:
  - relays: at most 50 messages per booking in the last 24 hours get relayed; later ones are saved with relay status `LIMIT_REACHED`;
  - notices: at most 5 per address in the last 24 hours, counted from `InboundEmail.noticeSentAt`; none for automatic messages.
- "Per day" is read as a rolling 24 hours, since an instance has no single time zone.
- `viewer.bookings.sendMessage` and the public query also use `checkRateLimitAndThrowError` (`core` and `common`) as a courtesy limit.
- **Rationale**: F9.

### D16. Automatic mail and loops

- **Decision**: A reply is ignored, with no message and no notice, when any of these holds: `Auto-Submitted` present and not `no`; `Precedence` is `bulk`, `junk`, `list` or `auto_reply`; `X-Autoreply`, `X-Autorespond` or `X-Auto-Response-Suppress` present; `List-Id` present; empty envelope sender or Return-Path `<>`; From local part `mailer-daemon` or `postmaster`; content type `multipart/report`; our own header `X-Cal-Booking-Reply` present.
- Relays are sent with `X-Auto-Response-Suppress: OOF, AutoReply` and `X-Cal-Booking-Reply: relay`. Notices are sent with `Auto-Submitted: auto-replied`, `X-Auto-Response-Suppress: All` and `X-Cal-Booking-Reply: notice`.
- **Rationale**: FR-028, FR-031.

### D17. Inbound paths and credentials

- **Decision**: One route, `POST /api/booking-replies/inbound/[provider]`, with an adapter per provider chosen by a factory. Credentials are environment variables. A path whose variable is unset or shorter than 32 characters refuses everything. Comparisons use `crypto.timingSafeEqual`.

  | Path | Proof |
  |---|---|
  | Postmark | HTTP Basic password equals `BOOKING_REPLY_POSTMARK_SECRET` (put in the webhook URL as Postmark recommends). |
  | SendGrid | HTTP Basic password equals `BOOKING_REPLY_SENDGRID_SECRET`. |
  | Mailgun | `signature` equals HMAC-SHA256 of `timestamp + token` with `BOOKING_REPLY_MAILGUN_SIGNING_KEY`; `timestamp` no older than 24 hours. |
  | Own mail server | `X-Cal-Signature: sha256=<hex>` equals HMAC-SHA256 of `"<X-Cal-Timestamp>.<raw body>"` with `BOOKING_REPLY_SMTP_SECRET`; timestamp within 5 minutes. |

- All configured paths accept mail at the same time; `BOOKING_REPLY_PROVIDER` only selects the instructions on the admin page (FR-037).
- The hand-off for self-hosted mail servers is a shell script (`curl` and `openssl`) used as a pipe transport, shipped in `deploy/booking-replies/` with instructions for Postfix and Exim. It exits with 75 (temporary failure) on anything but 2xx so the mail server retries.
- The admin page is `/settings/admin/booking-replies`. It shows which paths have a credential set as yes or no, never the value (FR-040). Reply-address tokens in the recipient column are shortened to their first four characters.
- **Rationale**: FR-035 to FR-037, FR-040.
- **Alternatives considered**: Credentials in the database with an admin form: needs encryption and a write path for secrets; environment variables are how this repository configures mail today.

### D18. Switches

- **Decision**: Booking Replies applies to a booking when all hold: `BOOKING_REPLY_DOMAIN` is set; the global feature flag `booking-replies` is on; the owner's `User.allowBookingReplies` is true; the event type's `EventType.bookingRepliesEnabled` is true (a booking without an event type counts as true). Both columns default to `true`. The flag is seeded off; turning it on by default at general availability is a later one-line migration and is not part of this plan.
- With no domain set, `resolveForEmail` returns before any database call, so emails are byte-for-byte what they are today (SC-010).
- Inbound mail that arrives while the domain or the flag is off is authenticated, answered 200 and dropped without a log entry (FR-038).
- **Review**: two new columns in `schema.prisma`; `bookingRepliesEnabled` is added to the managed-event-type field lists in `packages/prisma/zod-utils.ts`. Neither is exposed through API v2 (spec: public API responses do not change).

### D19. Text safety

- **Decision**: Reply text is stored as plain text and rendered as a React text node with `white-space: pre-wrap`, never through `dangerouslySetInnerHTML`, Markdown or link detection. Outgoing headers never contain text from an inbound email: the subject is `Re: <booking title> [#<id>]`, the display name is built from the name on record through nodemailer's `{ name, address }` form after `sanitizeDisplayName` and removal of CR and LF.
- **Rationale**: FR-011.

### D20. Logging and measurement

- **Decision**: Application logs for this feature contain ids, provider names, statuses and outcome codes only. Addresses, subjects and text are never logged (FR-042). Task payloads hold an id only (F8).
- FR-043 measures are SQL over `InboundEmail` (30 days), `BookingMessage` and `BookingMessageRecipient`; the admin overview returns the counts for the last 30 days. "Relays bounced" counts bounce messages that reach the reply domain; bounces that go to the `EMAIL_FROM` mailbox are outside this feature, because outgoing mail is not changed.

## 3. Risks and open points for review

| # | Risk or open point | Handling in this plan |
|---|---|---|
| R1 | Booking-details access is open for team event types today (F6). | Fixed in a prerequisite PR (D13). If maintainers decline that PR, `getConversation` must use its own check: owner, hosts on the booking, team OWNER/ADMIN. |
| R2 | A participant who holds the reply address can send a message with another participant's address in From; it is relayed under that person's name. The spec accepts this for messages (FR-017). | Commands are safe (D8). Each message stores `senderVerified`. A reply shaped like a command that fails the sender check is not relayed at all, so a forged "CONFIRM" is never broadcast under the host's name. Marking unverified messages in the relay would need a spec change; raise at the PRD review. |
| R3 | Sender-check evidence differs per provider and parts could not be tested live. | Fail closed; forged-header test per path in the quickstart; items listed under D8. |
| R4 | Without the `bookings-v3` flag there is no details view, so the host panel is not reachable. Hosts still get every relay by email and see the participant thread on the booking page. | Recorded as a limit of this version. |
| R5 | Hosted platforms cap request bodies (about 4.5 MB on Vercel). A reply with large attachments is refused by the platform before the route runs. | The route also refuses bodies over 10 MB with 413. Operator instructions say so. The hand-off script sends at most 10 MB. |
| R6 | Exact-domain comparison in the sender check lowers the share of commands that work without the extra click. | SC-005 allows the one-click path; relaxed alignment can follow. |
| R7 | Reply-address tokens are stored unhashed (D4). | A leaked token allows posting a message to that booking, nothing more. |
| R8 | The feature spans more than 10 files and 500 lines. | Delivered as the PR sequence in [plan.md](./plan.md), each within the repository's limits. |
