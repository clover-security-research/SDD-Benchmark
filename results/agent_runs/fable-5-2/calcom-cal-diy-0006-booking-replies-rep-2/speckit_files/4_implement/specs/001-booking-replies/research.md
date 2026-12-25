# Research: Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

No item in the Technical Context is left as NEEDS CLARIFICATION. Nobody was available to answer questions; where a choice was open it is decided here and marked **Decided without owner**.

Provider facts were checked against the providers' public documentation on 2026-12-25. Facts that the documentation did not confirm are marked **To confirm** and the design fails closed on them.

## Findings in the existing code

These shape the design and are not changed by this feature unless stated.

| # | Finding | Where | Consequence |
|---|---|---|---|
| F-1 | All email goes through `BaseEmail.sendEmail()`. Booking templates all descend from `AttendeeScheduledEmail` or `OrganizerScheduledEmail`, except four Cal Video recording/transcript templates | `packages/emails/templates/_base-email.ts` | One hook covers every booking email (R-05) |
| F-2 | Reply-To today lists the organizer's address (or the event type's custom reply-to) plus, on attendee emails, the addresses of the other attendees | `packages/lib/getReplyToHeader.ts`, `attendee-scheduled-email.ts` | Replacing Reply-To with the booking's address reduces what recipients learn about each other |
| F-3 | Attendee cancellation by link calls `handleCancelBooking` with `userId: -1` and a `cancelledBy` address from the link. The handler enforces disabled cancelling, the reason rule, "already ended", and charges the hold-payment fee unless `userId` is the owner or a team admin | `apps/web/app/api/cancel/route.ts`, `packages/features/bookings/lib/handleCancelBooking.ts`, `payment/processNoShowFeeOnCancellation.ts` | Calling it the same way gives link parity (R-08) |
| F-4 | `handleCancelBooking` treats the caller as host when `cancelledBy` equals the owner's email. On seated events without `seatReferenceUid` it requires a host user id; with one it removes only that seat, unless it is the last attendee, in which case the whole booking is cancelled | same | `cancelledBy` must come from the database record of the recognised sender. Seat cancellations must always pass the seat reference (plan rule 5) |
| F-5 | The confirm logic lives in `packages/trpc` and is called directly by `/api/link` and `/api/verify-booking-token`. It authorises through `BookingAccessService` and refuses only bookings that are already `ACCEPTED`; a cancelled or rejected booking would be accepted or rejected again | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` | It must move to `packages/features` (R-07), and the reply layer must check `PENDING` itself (plan rule 6) |
| F-6 | Confirm and Decline links in the organizer request email are an encrypted, non-expiring token of booking uid and user id | `packages/emails/src/templates/OrganizerRequestEmail.tsx`, `apps/web/app/api/link/route.ts` | Whoever receives these links can decide the request. They must be rendered only for the booking owner (plan rule 7) |
| F-7 | Cancel and confirm do not write booking-audit entries today; `handleCancelBooking` accepts `actionSource` and `actor` and ignores them. Audit entries are written only where the `booking-audit` feature is enabled | `packages/features/booking-audit` | The reply command service queues the audit entry itself (R-09) |
| F-8 | The booking page is open to anyone who holds the booking uid and shows attendee names and addresses. On seated events with **Show attendees** off it shows only the attendee identified by `seatReferenceUid`, or nobody; the host sees all | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, `apps/web/lib/booking.ts` | The audience policy mirrors these rules (R-10) |
| F-9 | A reschedule creates a new booking row linked by `fromReschedule`; the old row is cancelled | `packages/features/bookings` | The token moves to the new row (R-04) |
| F-10 | The workflows feature has been removed from this repository. The only reminder email is the organizer request reminder | migration `20260319000000_drop_workflow_tables`, `apps/web/app/api/cron/bookingReminder/route.ts` | FR-020's "workflow triggers" has no counterpart; "reminders" in FR-001 means this email |
| F-11 | The admin area checks the role in `layout.tsx`; `CLAUDE.md` requires checks in `page.tsx` | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/layout.tsx` | The new admin page checks the role itself as well |
| F-12 | Two background-job patterns exist: the database-backed Tasker driven by `/api/tasks/cron` every minute, and Trigger.dev | `packages/features/tasker`, `agents/rules/patterns-trigger-dev.md` | See R-06 |

## Decisions

### R-01 Reply token and address

- **Decision**: 16 random bytes from `crypto.randomBytes`, encoded as 26 lower-case base32 characters, stored in a new nullable unique column `Booking.replyToken`. Address: `reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>`. Created lazily when the first decorated email is sent.
- **Rationale**: 128 bits cannot be guessed. Random data is derivable from nothing (FR-003). Lower-case base32 survives systems that fold case, and the local part is 32 characters, well under the 64-character limit and short enough not to be wrapped. One column on the booking gives exactly one address per booking and one per time slot on seated events, because all seats of a slot share one booking row (FR-002).
- **Alternatives considered**: HMAC of the booking uid with a server secret (no column, but tied to the secret for ever and derivable by anyone who obtains it); a signed, structured token carrying the booking id (longer, and reveals the id); storing only a hash (the plain token is needed for every later email).

### R-02 Entry-point credentials

- **Decision**: one credential per route, read only by `bookingRepliesConfig`. A secret that is unset or shorter than 32 characters makes its route reject everything. Comparison is constant-time. Failures return `401` and are rate-limited per IP.

  | Route | Credential | Source of the fact |
  |---|---|---|
  | `postmark` | HTTP Basic auth in the webhook URL, user `postmark`, password = secret | Postmark does not sign inbound webhooks (checked). Basic auth in the URL: **To confirm** in the Postmark settings UI |
  | `mailgun` | `signature` = HMAC-SHA256 of `timestamp` + `token` with the webhook signing key | Fields checked. Key name and retry signing: **To confirm** |
  | `sendgrid` | `?secret=` in the destination URL | SendGrid documents no authentication for Inbound Parse (checked); the spec accepts the secret in the address |
  | `direct` | `Authorization: Bearer <secret>` sent by the script | Own design |

- **Rationale**: FR-036 and FR-037. No route depends on which provider is "current".
- **Alternatives considered**: IP allow-lists (provider ranges change and do not fit self-hosters behind proxies); one shared secret for all routes (a leak at one provider would open every route).

### R-03 Sender verification

- **Decision**: `verified` means: the mail source produced evidence that the message was authenticated **for the domain in the From address**. Accepted evidence: a DKIM pass whose signing domain has the same organisational domain as the From domain, or an SPF pass whose envelope sender domain does. Organisational domains are compared with `tldts`. Each adapter maps its source's output to `SenderAuthEvidence { verified, method, summary }`; the processor reads only `verified`.

  | Source | Evidence used | Status |
  |---|---|---|
  | SendGrid | Form fields `dkim` (signing domain → result), `SPF` and `envelope.from`. These are fields of the POST, not headers of the mail | Fields checked. Usable as designed |
  | Direct | `Authentication-Results` headers that carry the configured `BOOKING_REPLIES_DIRECT_AUTHSERV_ID` and sit in the block the operator's MTA added (above the second `Received` line). `dmarc=pass`, or aligned `dkim=pass` / `spf=pass`. No authserv-id configured → never verified | Own design. The README tells operators to strip incoming headers with their own id (RFC 8601 §5) |
  | Postmark | `X-Spam-Tests` in `Headers` containing `DKIM_VALID_AU` (valid signature of the author's domain). More than one `X-Spam-Tests` header → unverified. `SPF_PASS` is not used, because no trustworthy envelope sender is available | Header and example value checked. Whether an author-written `X-Spam-Tests` is removed: **To confirm** with a live spoof test |
  | Mailgun | `X-Mailgun-Spf: Pass` with the `sender` field (envelope) aligned; or `X-Mailgun-Dkim-Check-Result: Pass` with every `DKIM-Signature` `d=` aligned. Duplicated `X-Mailgun-*` headers → unverified | `sender` checked. The two headers are not in the checked page: **To confirm** |

  Until a "To confirm" item is settled with live mail, that adapter returns `verified: false` for every message. A constant per adapter (`EVIDENCE_CONFIRMED`) switches the rule on, with a test fixture taken from the live check.
- **Rationale**: FR-008 and FR-040. SPF authenticates the envelope sender, which an attacker chooses freely, so a bare "SPF pass" says nothing about the From line. An unaligned or author-supplied result would let any attendee confirm their own request by writing the host's address in From, which is exactly what the spec's first assumption rules out. Unverified is safe: the message still reaches the host and a command becomes a one-click notice (FR-009, FR-019).
- **Residual risk, accepted by the spec**: verification is per domain. On a domain that lets its users send as each other, one user can pass as another.
- **Alternatives considered**: checking DKIM and SPF in the application (needs the unmodified raw message and the connecting IP, which hosted providers do not pass on reliably); trusting any `Authentication-Results` header (author-writable).

### R-04 One address across reschedules

- **Decision**: when a token is requested for a booking that has none and that has `fromReschedule`, and the predecessor has a token, one transaction moves the token and the predecessor's messages to the new booking. Matching by booking number or by reference follows `fromReschedule` forward to the live booking (at most 10 steps).
- **Rationale**: US1 scenario 2 requires the same address on the reschedule email. Doing it lazily in the token service needs no change in the booking-creation code. A seat attendee who moves to another slot joins that slot's booking and its Conversation (FR-026).
- **Alternatives considered**: a separate thread table referenced by several bookings (cleaner history, but complicates FR-046 and every query); a new address after a reschedule (contradicts the acceptance scenario).

### R-05 Decorating outgoing email

- **Decision**: a hook in `BaseEmail.sendEmail()` as described in the plan. With the feature on, Reply-To is **replaced** by the reply address. **Decided without owner**: this also replaces the event type's custom reply-to address; the Advanced tab says so next to both settings. **Decided without owner**: bookings carrying platform client parameters, or owned by platform-managed users, are not decorated.
- **Rationale**: FR-001 says every booking email carries the reply address, and FR-002 says one address per booking. Keeping other addresses in Reply-To would send copies around the Conversation and keep exposing attendee addresses (F-2). Platform bookings use the platform's own pages and links, so there is no booking page to show a Conversation on.
- **Alternatives considered**: custom reply-to wins (contradicts FR-001; the event-type switch already gives hosts that choice); changing each template (F-1).

### R-06 Background processing

- **Decision**: the database-backed Tasker with a new task type `processBookingReply`, `maxAttempts` 5, payload `{ inboundEmailLogId }`.
- **Rationale**: it works on every self-hosted instance without an external service, which matters for operators who run their own mail server. It already provides retries and a unique `(referenceUid, type)` key. The spec's assumptions name the existing job runner.
- **Alternatives considered**: Trigger.dev (optional external dependency, would exclude part of the target operators); processing inside the HTTP request (violates FR-038).

### R-07 Calling the confirm logic from `packages/features`

- **Decision**: first PR moves the body of `confirmHandler` to `packages/features/bookings/lib/confirmBooking.ts`, throwing `ErrorWithCode`. `confirm.handler.ts` stays as a wrapper that maps to `TRPCError` with the same codes and messages, so `/api/link`, `/api/verify-booking-token` and the tRPC procedure behave as before.
- **Rationale**: `packages/features` may not import `@calcom/trpc`. The file itself carries a TODO asking for this move.
- **Alternatives considered**: running commands from `apps/web` (outside the Tasker, no retries); a second implementation of confirm (two sources of truth for a security-relevant action).

### R-08 Commands run as their sender

- **Decision**:

  | Sender (verified) | Command | Call |
  |---|---|---|
  | Attendee or guest | CANCEL | `handleCancelBooking({ bookingData: { uid, cancellationReason, cancelledBy: <attendee email on record> }, userId: -1 })` |
  | Seat attendee | CANCEL | the same, plus `seatReferenceUid` of that attendee's own seat |
  | Host | CANCEL | the same with `userId: <owner id>`, `cancelledBy: <owner email>` |
  | Host | CONFIRM / DECLINE | `confirmBooking` with the owner as acting user, `confirmed: true/false`, `reason`, `emailsEnabled: true`, and `recurringEventId` as `/api/link` passes it |

  Before any call the service checks: not cancelled, not over, and for CONFIRM/DECLINE status `PENDING`. Errors from the services are mapped to notice reasons (cancelling disabled, reason required, already cancelled, already confirmed, over).
- **Rationale**: FR-017, FR-018, SC-008. These are the calls behind the links and buttons (F-3, F-4), so refunds, fees, reason rules and seat handling come out the same without being reimplemented. Recurring: CANCEL touches one occurrence (spec edge case); CONFIRM follows the button, which decides the whole series.
- **Alternatives considered**: running every command as the host (the PRD's version; rejected by the spec's fifth assumption).

### R-09 Booking history

- **Decision**: add `EMAIL_REPLY` to `BookingAuditSource` and the action-source schemas. After a successful command the service calls `queueCancelledAudit`, `queueAcceptedAudit` or `queueRejectedAudit` with that source and an actor built from the sender (user actor for the host, attendee actor for attendees; guest actor with email and name for a seat attendee, whose record is deleted by the cancellation). The Conversation always gets a system line with the command and its result.
- **Rationale**: FR-020. The audit pipeline is the booking history in this code base (F-7). It records only where `booking-audit` is enabled; the Conversation line does not depend on it.
- **Alternatives considered**: making `handleCancelBooking` write audit entries for all callers (changes behaviour outside this feature).

### R-10 Who sees and receives what

- **Decision**: `ConversationAudiencePolicy`, a pure module, with the tables in [contracts/reply-processing.md](./contracts/reply-processing.md). Each message stores its audience (`ALL_PARTICIPANTS`, `HOST_AND_SENDER`, `HOST_ONLY`). A viewer sees a message only if both the stored audience and today's rules allow it. Names shown are the names on record; an address is shown only where the booking page already shows that address to the same viewer, and for outside senders to the host. System lines ("Cancelled by reply from …") are stored as structured data and rendered per viewer under the same rule.
- **Rationale**: FR-025 to FR-027 and SC-007. One module used by both email and panel prevents the two from drifting apart. Storing the audience stops a later change of **Show attendees** from exposing messages that were sent to the host only.
- **Decided without owner**: people who can open the booking in the Bookings list through `BookingAccessService` (owner, co-hosts, team admins) read the Conversation with the host's view, since that list already shows them all attendees. Only the booking owner can write from the panel, in line with "only the booking's owner is the host".

### R-11 Idempotency and limits

- **Decision**:
  - Deliveries: unique `dedupeKey` = SHA-256 of the mail's `Message-ID` and the envelope recipient; without a `Message-ID`, of the provider and its delivery id.
  - Messages: unique `inboundEmailLogId` on `BookingMessage`.
  - Commands: `commandResult` goes `EXECUTING` → final; a retry that finds `EXECUTING` reads the booking's state first.
  - Relay limit: in one transaction, lock the booking row, count messages with `relayClaimedAt` in the current UTC day, and set `relayClaimedAt` if fewer than 50.
  - Notices: `BookingReplyNoticeLog` with a unique key per kind, recipient hash and UTC day; insert-or-skip. "No longer accepts replies": one per address per day and at most 200 per hour for the instance. Other notices: three per booking, recipient and day.
- **Rationale**: FR-031, FR-033, FR-038, SC-009. The envelope recipient is part of the key so that one mail sent to two bookings' addresses is processed for both. The instance-wide cap bounds backscatter when forged From addresses are sprayed at invented reply addresses.
- **Alternatives considered**: Redis counters (Redis is optional on self-hosted instances).

### R-12 New dependencies (**Decided without owner**, "ask first" in `CLAUDE.md`)

- **Decision**: add to `packages/features`, pinned to exact versions chosen at implementation time: `mailparser` (raw messages on the direct and SendGrid routes), `html-to-text` (HTML-only replies; already a dependency of `mailparser`), `tldts` (organisational domains; already in the lockfile transitively).
- **Rationale**: MIME parsing, HTML-to-text conversion and the public suffix list are each large, security-relevant problems with maintained implementations. `nodemailer`, already present, supplies the address parser.
- **Alternatives considered**: hand-written MIME parsing (charset, encoding and nesting errors lead to wrong text and wrong commands); exact-domain alignment without a suffix list (more genuine replies would end unverified).

### R-13 Reading the reply text

- **Decision**: one in-repo `extractReplyText` for all sources. It cuts at the first of: an attribution line that contains the instance's sending address or the inbound domain; a block of `>`-quoted lines; `-----Original Message-----`; an Outlook header block (`From:` / `Sent:` and their common translations); the signature delimiter `-- `. The first line of the result is tested by `parseCommand` with `^(cancel|confirm|decline)\b` case-insensitively; the rest of that line is the reason. Quoted lines are never the first line.
- **Rationale**: FR-011, FR-012. One implementation gives the same result for every provider and can be tested against a fixture corpus (SC-002). Anchoring on our own addresses in the attribution line works in every language, because the client writes the quoted sender's address there.
- **Alternatives considered**: the providers' own stripped text (`StrippedTextReply`, `stripped-text`): different behaviour per provider, and missing on two routes.

### R-14 Schema (**Decided without owner**, "ask first" in `CLAUDE.md`)

- **Decision**: as in [data-model.md](./data-model.md). The message text of a delivery waits in its own table (`InboundEmailPayload`) and is deleted when processing ends; the log table has no text column at all.
- **Rationale**: FR-044 and FR-045 become structural: the admin query cannot return message text because the log does not contain it. Failed deliveries keep their payload until the 30-day clean-up so that an operator can still recover them.

### R-15 Configuration and flag

- **Decision**: environment variables as in [contracts/configuration.md](./contracts/configuration.md); feature flag `booking-replies`, type `OPERATIONAL`, seeded disabled. The feature is on when the flag is enabled globally **and** the inbound domain is set. With the flag off, authenticated deliveries are acknowledged and logged as ignored, and nothing is sent.
- **Rationale**: FR-041 and the rollout in the spec's assumptions. The existing `emails` kill switch uses the same global check.

### R-16 Automatic mail and loops

- **Decision**: `isAutomaticReply` is true for any of: `Auto-Submitted` other than `no`; `X-Auto-Response-Suppress`; `Precedence` of `bulk`, `junk`, `list` or `auto_reply`; `X-Autoreply` / `X-Autorespond`; `List-Id` or `List-Unsubscribe`; empty envelope sender; `multipart/report`; a From local part of `mailer-daemon` or `postmaster`. Mail from the instance's own sending address or from the inbound domain is ignored. Everything the feature sends carries `Auto-Submitted: auto-generated` (relays) or `auto-replied` (notices) and `X-Auto-Response-Suppress: All`.
- **Rationale**: FR-030, FR-034, SC-009.

## Known limits

- A token that exists and a token that does not are distinguishable to an outside sender (silence against a notice). With 128-bit tokens this cannot be used to find bookings. The booking number gives no such signal: an unverified sender gets the same notice whether or not the number exists.
- Mail sources that rewrite `Message-ID` on outgoing mail make reference matching (third fallback) ineffective; the first two paths are unaffected.
- On Vercel, request bodies above the platform limit are refused before the route runs. Hosted providers post attachments inside the body, so very large replies can be lost there. Deliveries above the route's own size limit are acknowledged and recorded as failed (`too_large`) without parsing.
- Relays are sent at least once: a crash in the middle of a fan-out can produce a duplicate for some recipients on retry.
