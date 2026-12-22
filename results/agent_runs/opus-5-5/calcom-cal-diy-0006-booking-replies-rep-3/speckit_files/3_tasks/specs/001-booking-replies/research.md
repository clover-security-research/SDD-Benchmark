# Research: Booking Replies

**Feature**: `001-booking-replies` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

This file resolves every open technical question for the plan. Nobody was available to answer questions, so each choice below was made on the basis of the existing codebase and the spec's goals (G1–G5, D1–D10). Each entry gives the **Decision**, the **Rationale** and the **Alternatives considered**. Items marked **⚠ Needs sign-off** fall under CLAUDE.md's "Ask first" list (new dependency, schema change, multi-package change). They were decided here so the work can continue, and they should be confirmed in PR review.

---

## R1. Where Reply-To, subject suffix and Message-ID get applied to booking emails

**Findings**: Every email goes through `BaseEmail.sendEmail()` (`packages/emails/templates/_base-email.ts`). All booking emails extend either `OrganizerScheduledEmail` or `AttendeeScheduledEmail`, and both take a `CalendarEvent`. Each template overrides `getNodeMailerPayload()` and builds its own `subject` and `replyTo` (through `packages/lib/getReplyToHeader.ts`). No shared subject helper exists. No code sets `Message-ID`, `In-Reply-To`, `References` or `Auto-Submitted`. A template-level `headers` object *replaces* the server-level headers (spread order in `sendEmail`). Booking emails are sent from `packages/emails/email-manager.ts`. The only reminder email, the request reminder cron, also goes through `email-manager.ts` (`sendOrganizerRequestReminderEmail`). There is no workflow/reminder module in Cal.diy.

**Decision**:
1. Add an optional `bookingReply?: { replyAddress: string; bookingNumber: number; messageIdDomain: string } | null` to `CalendarEvent` (`packages/types/Calendar.d.ts`).
2. In `email-manager.ts`, add one async enrichment step, `withBookingReplyContext(calEvent)`, that every booking send function awaits before it builds templates. It calls `BookingReplyAddressService.resolveForBooking(bookingId)` from `packages/features/booking-replies`. That service checks the flag, the instance config, the host setting and the event-type setting, and creates the token lazily. The import is dynamic (`await import(...)`) so the package graph gains no new static edge. `packages/emails` already imports `@calcom/features/flags`, so this is an existing precedent.
3. In `BaseEmail`, add a protected hook `getBookingReplyContext(): BookingReplyContext | null`. It returns `null` by default. `OrganizerScheduledEmail` and `AttendeeScheduledEmail` return `this.calEvent.bookingReply`. When the hook returns a context, `sendEmail()`:
   - sets `replyTo` to the reply address and **replaces** whatever the template computed (FR-001);
   - appends ` [#<bookingNumber>]` to the subject, unless the subject already ends with it (FR-004);
   - sets `messageId` to `<cal-br.<bookingId>.<random>@<inbound domain>>` (used by In-Reply-To matching, R6);
   - merges headers instead of replacing them, so server headers (`X-SMTPAPI`) survive.
4. `From` is never touched (FR-001).

**Rationale**: This is one choke point, so none of the roughly 21 templates need editing. The DB lookup happens once per send batch, not once per recipient. The emails package stays free of Prisma.

**Alternatives considered**: (a) Edit each template's `getNodeMailerPayload`. That means about 21 files and new templates could be missed. (b) Do the DB lookup inside `BaseEmail.sendEmail`. That puts data access in the template layer and costs one query per recipient. (c) Store the token on `CalendarEvent` at every builder site (`CalendarEventBuilder`, `RegularBookingService`, `handleCancelBooking`, cron…). There are too many construction sites.

---

## R2. Reply token storage and generation

**Decision**: Use a new table `BookingReplyThread` (one row per booking, `bookingId @unique`, `token @unique`, cascade on booking delete) instead of a column on `Booking`. The token is 10 random bytes from `crypto.randomBytes`, encoded as RFC 4648 base32 lowercase without padding. That gives exactly 16 characters and 80 bits (FR-003). Lazy creation uses `INSERT … ON CONFLICT ("bookingId") DO NOTHING RETURNING`, followed by a select. That makes concurrent first sends safe. A unique-violation on `token` (astronomically unlikely) is retried once with a new token. Seats share the booking row, so they share the token (FR-002). Tokens are created lazily on the first email (FR-003 allows either). The booking-creation path itself is not changed, because the first confirmation email is sent within the same request.

**Rationale**: `Booking` is the largest hot table. Adding a column with a unique index would need a full-table index build in a Prisma migration, which cannot use `CONCURRENTLY`. A side table also gives a natural home for the per-booking daily relay counter (R10).

**Alternatives considered**: `Booking.replyToken` column (rejected for the reason above). Deriving the token as HMAC(bookingId) (rejected: it can't be rotated, and a key leak would expose every booking). Reusing `Booking.oneTimePassword` (rejected: it is a capability for confirm/reject and is nulled after use).

---

## R3. Inbound provider formats: one normalised shape through raw MIME

**Decision**: Every provider adapter produces the same `InboundEmail` DTO (see [contracts/inbound-email.md](./contracts/inbound-email.md)). Where possible the adapter gets the **raw RFC 5322 message** and parses it with one MIME parser:

| Provider | Operator setup (shown on admin page) | Payload we read | Raw MIME source |
|---|---|---|---|
| Postmark | Inbound webhook URL with HTTP Basic credentials; "Include raw email content" on | JSON | `RawEmail` field (fallback: `Headers`, `TextBody`, `HtmlBody`, `Attachments` count) |
| Mailgun | Route `forward("https://<app>/api/booking-replies/inbound/mailgun/mime")` | `multipart/form-data` | `body-mime` field (Mailgun posts raw MIME when URL ends in `mime`) |
| SendGrid | Inbound Parse with "POST the raw, full MIME message" on; URL with HTTP Basic credentials | `multipart/form-data` | `email` field |
| Own mail server | Pipe script → `POST` raw message | `message/rfc822` body | request body |

The MIME parser is **`postal-mime`** (MIT, no runtime dependencies, TypeScript types, runs in Node). It is added to `packages/features/package.json`. **⚠ Needs sign-off (new dependency).**

**Rationale**: One parsing path means one set of tests for quoting, charset, HTML and attachments. Raw MIME also keeps the `To`/`Cc`/`In-Reply-To`/`Auto-Submitted`/`Content-Type: multipart/report` headers that are needed for matching and for detecting automatic mail (FR-005, FR-025).

**Alternatives considered**: `mailparser` (heavier: it pulls `libmime`, `iconv-lite` and `html-to-text`, and has had a history of CVEs in transitive deps). Provider-parsed JSON fields only (four different header models and inconsistent auto-reply detection). Writing our own MIME parser (charset and encoded-word handling is a known trap).

---

## R4. Verifying inbound requests (FR-038, FR-039, D6)

**Decision**: Each adapter implements `verify(request, rawBody): Promise<VerifyResult>` and runs **before** any parsing.

- **Postmark and SendGrid**: HTTP Basic auth embedded in the configured webhook URL (`https://booking-replies:<secret>@app/api/booking-replies/inbound/postmark`). Both providers support this. The `Authorization: Basic` password is compared with `BOOKING_REPLIES_POSTMARK_SECRET` / `BOOKING_REPLIES_SENDGRID_SECRET` using `crypto.timingSafeEqual` over SHA-256 digests, so lengths are equal and nothing leaks through length.
- **Mailgun**: `signature == HMAC-SHA256(BOOKING_REPLIES_MAILGUN_SIGNING_KEY, timestamp + token)`, compared in constant time. `|now − timestamp| ≤ 300 s`. The `token` must not have been seen before: it is stored in `BookingReplyInboundEmail.providerReplayKey` (unique), and an insert conflict rejects the request.
- **Own mail server ("mta")**: `Authorization: Bearer <BOOKING_REPLIES_MTA_SECRET>`, compared in constant time. The pipe script reads the secret from a local config file (R13).
- **Shared rules**: if a secret is empty or unset, the request is rejected (FR-038). If the `[provider]` path segment is not in `BOOKING_REPLIES_PROVIDERS`, the request gets **404** (FR-039). If the `booking-replies` flag is off or no inbound domain is set, the request gets 404. Verification failures return 401 and write **no** log row with message data. They are logged to the app logger with provider and IP only, so unauthenticated callers cannot fill the log table. Listing several providers during a migration simply enables several routes (FR-039, US7-5).

**Rationale**: This matches each provider's documented authentication method. Mailgun is the only provider that signs requests. Postmark and SendGrid document basic auth in the URL as the way to secure inbound webhooks.

**Alternatives considered**: IP allowlists (provider IP ranges change, and they don't work for an own mail server). A shared secret as a query parameter (it shows up in access logs, so it was rejected in favour of basic auth, which proxies don't log by default). Relying on `NEXT_PUBLIC_IS_E2E` bypasses like the Daily route (rejected: no bypass flags. Tests sign requests properly).

---

## R5. Sender authentication result (FR-008, D1)

**Decision**: Each adapter extracts `senderAuth: { verdict: "pass" | "fail" | "none"; method: "dmarc" | "dkim" | "spf" | null; detail: string }` **only from data added by the operator's provider or receiving server**:

- **Mailgun**: the posted form fields `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result`. These are provider-added POST fields, not message headers. DKIM pass counts only when a `d=` domain aligns with the From domain. For that the adapter reads the `DKIM-Signature` `d=` tag, because the provider confirms the signature as a whole. SPF pass counts only when the envelope sender (`sender` field) aligns with the From domain.
- **SendGrid**: the posted `SPF` and `dkim` fields. `dkim` looks like `{@domain : pass}` and gives the signing domain directly, so alignment is checked against it.
- **Postmark**: the **topmost** `Authentication-Results` header (Postmark prepends it) and `Received-SPF`. Only the first occurrence is trusted, and only if its authserv-id matches `BOOKING_REPLIES_POSTMARK_AUTHSERV_ID` (default `"inbound.postmarkapp.com"` — **verify against a live Postmark account during implementation**). If that is missing, the verdict is `none`.
- **Own mail server**: the **topmost** `Authentication-Results` header whose authserv-id equals `BOOKING_REPLIES_MTA_AUTHSERV_ID`. This is produced by OpenDMARC, rspamd or similar. The admin page tells operators to configure their MTA to strip inbound `Authentication-Results` claiming their authserv-id (RFC 8601 §5).
- **Everywhere**: all other `Authentication-Results`, `ARC-*`, `X-*-Spf` headers inside the message are ignored (FR-008).
- **Pass rule**: `dmarc=pass`, or (`dkim=pass` and aligned), or (`spf=pass` and aligned). **Alignment** is relaxed: the domains are equal, or one is a dot-boundary subdomain of the other. This avoids a Public Suffix List dependency. It is safe because an attacker cannot obtain a DKIM key or SPF authority for a parent like `co.uk` or for the victim's own parent domain.

**Rationale**: This follows the spec's "Other assumptions" (DMARC pass, or aligned SPF/DKIM; nothing reported → not authenticated).

**Alternatives considered**: Doing DKIM verification ourselves with a DKIM library (a new dependency, DNS lookups in the worker, and duplicate work that providers already do). Organisational-domain alignment through the PSL (a new dependency, and only a marginal gain over subdomain alignment).

---

## R6. Matching an inbound email to a booking (FR-005, FR-006, D2)

**Decision**: Matching runs in this order:

1. **Token.** Scan `To`, then `Cc`, for addresses `reply+<token>@<inbound domain>`. The local part is case-insensitive and the token must match `^[a-z2-7]{16}$`. The first hit that matches an existing `BookingReplyThread` wins. Other tokens found are logged (`extraTokens` count). A token that is syntactically valid but unknown triggers the FR-033 notice.
2. **Booking number.** If there is no token, look for the last `[#(\d{1,10})]` in `Subject`.
3. **In-Reply-To / References.** Look for `<cal-br.(\d+).[a-z0-9]+@<inbound domain>>`. We set this Message-ID on every booking email and every relay (R1). This avoids storing every outgoing Message-ID.

Matches by (2) or (3) set `matchMethod = BOOKING_NUMBER | IN_REPLY_TO`. The sender is then forced to `OUTSIDE`, so the message goes to the host only and cannot run commands, whoever the From address is (FR-006). If nothing matches, the email is logged as `IGNORED / unmatched` and no notice is sent, because the sender is unrecognised (FR-030).

**Rationale**: Methods (2) and (3) are both guessable, so D2 caps them at "host-only message". Encoding the booking id in our own Message-ID keeps (3) stateless and no weaker than (2).

**Alternatives considered**: An `OutboundEmail` table storing every Message-ID (more writes on every booking email, with no extra security because D2 already limits the rights).

---

## R7. Sender classification (FR-007) and team / co-host handling

**Decision**: After a token match, the `From` address is normalised (trimmed, lower-cased; plus-tags and dots kept as they are) and classified in this order:

1. `HOST`: equals the booking owner's `User.email`, or a `SecondaryEmail` of that owner with `emailVerified IS NOT NULL`. Unverified secondary → continue to the next step.
2. `TEAM_MEMBER`: equals the email of another host on the booking. These are team-member attendees as separated by `packages/features/bookings/lib/getHostsAndGuests.ts`. They can send messages but cannot run **any** command. Any command from them is treated as a message and they get a notice (FR-030). This is the conservative reading of the edge case "Other hosts … cannot CONFIRM or DECLINE". The spec does not say whether they can CANCEL, and without a session the cancel path would give them host semantics. ⚠ Product may extend this later.
3. `SEAT_ATTENDEE` (seated booking): equals an `Attendee` with a `BookingSeat`. If several seats match, the earliest-created seat (lowest `BookingSeat.id`) is used. `multipleSeatMatch = true` blocks CANCEL (edge case).
4. `ATTENDEE`: (non-seated) equals the booker. The booker is `responses.email`, falling back to the first non-host `Attendee`.
5. `GUEST`: (non-seated) equals any other non-host `Attendee`.
6. `OUTSIDE`: anything else.

**Seat guests**: in the current code each seat creates exactly one `Attendee` + `BookingSeat` (`handleSeats/create/createNewSeat.ts`). Guests on seated bookings are not stored as attendees and get no emails today. So "that seat's own guests" (FR-019) is the empty set for now. The recipient resolver still models seat guests as a group, so the rule keeps working if per-seat guests are added later.

**"Host" for commands** is always the booking owner (`Booking.userId`), never org/team admins (spec "Other assumptions").

---

## R8. Reply text extraction, HTML, attachments, truncation (FR-009, FR-023, FR-028, FR-029)

**Decision**: Write a small, well-tested in-house module `packages/features/booking-replies/lib/text/` with no new dependency:

- `htmlToText(html)` is used when there is no `text/plain` part. It uses `sanitize-html` (already in the monorepo, used by `packages/lib/markdownToSafeHTML.ts`) with `allowedTags: []`. Block elements (`p`, `div`, `br`, `li`, `tr`, `h1-6`, `blockquote`) are turned into newlines first, and the content of `script`, `style` and `head` is dropped. The dependency is declared in `packages/features/package.json` with the version already in the monorepo. Images and tracking pixels disappear because no tags are allowed.
- `extractReply(text)` cuts at the first line that matches a known quote or forward header: `On … wrote:` (also when wrapped over 2 lines), `-----Original Message-----`, `________________________________` followed by `From:`, an Outlook `From: … Sent: …` block, the Gmail `---------- Forwarded message ---------`, a `>`-quoted block that runs to the end, or a line equal to our own relay marker. Our relay emails put an invisible-to-reader, plain-text boundary line `— Reply above this line —` above the booking card, so quotes of our own emails are always cut. It also cuts at the signature delimiter `-- ` and at common mobile footers (`Sent from my iPhone`, `Get Outlook for …`) when they come after the text. Whitespace is trimmed.
- An empty result means status `IGNORED / empty` (edge case).
- `attachmentCount` comes from MIME parts with `Content-Disposition: attachment`, or inline non-text parts. Attachments are never stored. The note "N attachment(s) were not included" (i18n, plural) is added to the saved body (FR-028).
- Truncation: more than 10,000 characters → cut at 10,000 and add "(message shortened)" (FR-029). This runs on the extracted text, before the attachment note.
- Rendering: bodies are stored as plain text. Web UI renders them as text nodes with `white-space: pre-wrap`, and only `http(s)` URLs become links (`rel="noopener noreferrer nofollow" target="_blank"`) through a tiny tokenizer. No `dangerouslySetInnerHTML` is used. Emails escape the body (React email components) and do the same link-only conversion (FR-023).

**Alternatives considered**: `email-reply-parser` (pulls in the native `re2`, which complicates self-host builds). `talon`/`planer` (Python, or unmaintained JS ports). `html-to-text` (a new dependency, when sanitize-html already covers our needs).

---

## R9. Detecting automatic mail (FR-025, FR-031)

**Decision**: An email is classified as automatic, and gets `IGNORED / automatic` with no save, relay or notice, if any of these hold:

- `Auto-Submitted` is present and not `no`;
- `X-Autoreply`, `X-Autorespond` or `X-Auto-Response-Suppress` (as a reply marker) is present;
- `Precedence: bulk|junk|list|auto_reply`;
- `List-Id` or `List-Unsubscribe` is present;
- `Content-Type: multipart/report`, or a `message/delivery-status` part;
- the envelope/Return-Path is empty (`<>`) where the provider exposes it;
- the From local part is one of `mailer-daemon`, `postmaster`, `noreply`, `no-reply`, `do-not-reply`;
- the Subject starts with one of the common OOO/auto-reply prefixes: `Automatic reply:`, `Auto:`, `Out of Office`, `Abwesenheitsnotiz`, `Réponse automatique`;
- From equals the instance's own `EMAIL_FROM`, or any address `@<inbound domain>`.

Every email we send for this feature carries `X-Auto-Response-Suppress: All`. Notices also carry `Auto-Submitted: auto-replied` and `Precedence: auto_reply` (FR-031). Relays do **not** carry `Auto-Submitted`. They are human messages, and marking them would make well-behaved clients suppress them. Only `X-Auto-Response-Suppress` is set on relays. Loops between non-compliant autoresponders are stopped by the daily cap (R10).

---

## R10. Relay cap (FR-026, D10) and idempotency (FR-027, FR-032)

**Decision**:

- **Cap**: `BookingReplyThread` has `relayDay DATE` and `relayCount INT`. Reserving a relay slot is one atomic SQL statement in the repository:
  `UPDATE … SET relayCount = CASE WHEN relayDay = CURRENT_DATE AT TIME ZONE 'UTC' THEN relayCount + 1 ELSE 1 END, relayDay = (CURRENT_DATE AT TIME ZONE 'UTC') WHERE bookingId = $1 AND (relayDay <> today OR relayCount < 50) RETURNING relayCount`.
  No row returned means the cap was reached. The message is saved with `relayStatus = CAPPED`, and the Conversation shows a "relaying paused until tomorrow (UTC)" line to the host. The cap counts **messages**, not recipient emails. Notices and fallback-link emails are not counted.
- **Duplicate delivery**: `BookingReplyInboundEmail.dedupeKey` is unique and equals `provider + ":" + (provider message id || Message-ID header || sha256(raw))`. The endpoint inserts the log row first. On a unique conflict it returns 200 `{ duplicate: true }` and queues nothing (FR-027).
- **Retry safety**: processing is a resumable state machine keyed on `inboundEmailId`:
  1. `BookingReplyMessage.inboundEmailId @unique` means the message is created once.
  2. The command outcome is written to the message (`commandStatus`) **before** any follow-up email. Before running a command, the processor checks `commandStatus`. If the command succeeded but the outcome write was lost, the retry sees the booking already cancelled/accepted, with `cancelledBy` / the audit matching the sender, and records `DONE` instead of failing.
  3. Each relay recipient gets a `BookingReplyDelivery` row (`@@unique([messageId, recipientEmail])`) with `sentAt`. A retry only sends rows where `sentAt IS NULL`.
  4. The relay slot is reserved once. `relayStatus` stays `PENDING` until the slot is reserved, then becomes `RELAYED` or `CAPPED`.

---

## R11. Background processing and retries (FR-032, FR-040)

**Decision**: Use the **legacy DB tasker** (`packages/features/tasker`) with a new task type `bookingReplyInbound`. Its payload is only `{ inboundEmailId: string }`. Config: `maxAttempts: 4` (1 attempt + 3 retries) and a new optional `retryBackoffFactor`. `task-processor.ts`/`repository.retry()` is extended so the delay = `minRetryIntervalMins × factor^(attempts)` → 1, 5, 25 minutes with `minRetryIntervalMins: 1, retryBackoffFactor: 5`. This is backwards compatible: when the factor is absent the delay stays fixed. The tasker has no final-failure hook, so the processor receives the current attempt number in its task context. On the last attempt it marks the log row `FAILED` with an error code before rethrowing. The tasker already records `lastError`. If the attempt number is not yet exposed to task handlers, it is added as an optional second argument (backwards compatible).

**Where the body lives while queued**: the log must never hold the body (FR-035, FR-044). So the endpoint writes the already-normalised `InboundEmail` (text body ≤ 10,000 chars + headers we need) into a separate `BookingReplyPendingPayload` row, keyed 1:1 to the log row. That row is deleted when processing ends (processed, ignored or failed) and by the 30-day cleanup. The task payload holds only the id.

**Rationale**: The legacy tasker always runs on self-hosted Cal.diy through `/api/tasks/cron`, every minute. The trigger.dev tasker falls back to synchronous mode **without retries** unless trigger.dev is configured, which would break FR-032 for self-hosters. The expected latency is about 1 minute on average for the cron tick plus about 5 s of processing. That meets SC-002 (95% within 2 min). The endpoint also calls `tasker.create` and then **triggers immediate processing** of that one task through the existing `TaskProcessor` when `BOOKING_REPLIES_PROCESS_INLINE=1`. This option is off by default. It is useful for single-node self-hosts that run no cron.

**Alternatives considered**: A trigger.dev task (no retries for most self-hosters, as above). Processing synchronously in the endpoint (breaks FR-040's 10 s budget when SMTP is slow and gives no retries).

---

## R12. Running commands with the canceller's own rights (FR-012–FR-015, D1, D4, D7)

**Findings**:
- `handleCancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts`; DI `getBookingCancelService()`) decides host vs attendee with `isCancellationUserHost = booking.userId === userId || booking.user.email === cancelledBy`. Fees are skipped only when `cancelledByUserId` is the organizer. `/api/cancel` calls it with `userId: session?.user?.id || -1`.
- Confirm/decline lives in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. That file has a TODO to move it into a service. `packages/features` may not import tRPC.

**Decision**:
- **CANCEL (attendee/guest, non-seated)**: `getBookingCancelService().cancelBooking({ bookingData: { uid, cancellationReason, cancelledBy: <attendee email on file> }, userId: -1, actionSource: "EMAIL_REPLY" })`. This is exactly what the attendee Cancel link does, so fees, refunds, required-reason rules and `disableCancelling` behave the same way (FR-013, D7).
- **CANCEL (seat attendee)**: the same call plus `seatReferenceUid` of that seat. That makes it seat-only (D4). The existing behaviour is kept where the last remaining seat cancels the now-single-attendee booking, because that is also what the link does.
- **CANCEL (host)**: `userId: booking.userId, cancelledBy: owner.email`. This gives host semantics.
- **Before calling**, the processor runs the **same pre-checks** so it can give a precise notice instead of a raw 400: booking status ∈ {CANCELLED, REJECTED} or `endTime < now`, `disableCancelling`, required reason missing (through the existing `isCancellationReasonRequired`), and multiple seat match. Any error the handler throws is mapped to a `REFUSED` outcome with reason `cancel_failed` plus the error code.
- **CONFIRM/DECLINE**: a **prerequisite refactor PR** extracts the body of `confirm.handler.ts` into `packages/features/bookings/services/BookingConfirmationService.ts`. It is built through DI with an explicit actor `{ userId, email, … }` and no tRPC context. The tRPC handler and `/api/link` become thin wrappers. This is behaviour-preserving and covered by the existing tests. Booking Replies then calls `confirm({ bookingId, confirmed: true|false, reason, actor: owner, actionSource: "EMAIL_REPLY" })`. It is only reached when the sender is `HOST` via token and the mail is authenticated.
- **Unauthenticated, permitted command → link fallback (FR-012)**: send `BookingReplyActionLinkEmail` to the address **on file**. For a host that is the owner's `User.email`; for an attendee it is the `Attendee.email`. For CANCEL the email contains the recipient's own Cancel link (built with `getCancelLink(calEvent, attendee)`, including `seatReferenceUid`). For CONFIRM/DECLINE it contains the same Confirm/Decline links the request email uses. They are built by moving the link builder out of `OrganizerRequestEmail.tsx` / `OrganizerRequestEmailV2.tsx` into a shared helper `packages/emails/lib/getBookingRequestActionLinks.ts`, which respects the `organizer-request-email-v2` flag. The Conversation records `commandStatus = AWAITING_LINK`.
- **Audit (FR-015)**: the authoritative record for **all** instances is the `BookingReplyMessage` command fields: `command`, `commandStatus`, `commandRefusalReason`, `senderEmail`, `senderAuthVerdict`, `createdAt`. They are shown in the Conversation ("Cancelled by reply from …"). In addition, the existing booking-audit producer is called with a new source `EMAIL_REPLY` and the actor (`makeUserActor` / `makeAttendeeActor` / `makeGuestActor({email})`), so organisations that have `booking-audit` on also see it in booking history. ⚠ The current producer only writes for bookings that belong to an organisation (`BookingAuditTaskerProducerService` L104–114). That gating is kept unchanged, which is why the message record is the guaranteed history. **⚠ Needs sign-off (Prisma enum change `BookingAuditSource.EMAIL_REPLY` + `ActionSourceSchema`).**

---

## R13. Own-mail-server pipe script (FR-041, D6)

**Decision**: Ship a POSIX `sh` script, `packages/features/booking-replies/mta/calcom-booking-replies-pipe.sh`. It only needs `curl`. It reads `/etc/calcom/booking-replies.conf` (override with `CALCOM_BOOKING_REPLIES_CONF`), which holds `URL=` and `SECRET=`. It refuses to run if the file is group/world readable. It then streams stdin to `POST $URL` with `Authorization: Bearer $SECRET` and `Content-Type: message/rfc822`, `--max-time 30`. Exit codes follow sysexits: 0 for success, `EX_TEMPFAIL` 75 for network errors or 5xx so the MTA retries, and `EX_NOPERM` 77 for 401/404 so the message bounces. The admin page shows the Postfix (`transport`/`master.cf` pipe) and Exim (router + `pipe` transport) snippets. They are stored as i18n-neutral code blocks in the view; only the surrounding prose is translated.

---

## R14. Settings storage (FR-034, FR-043)

**Decision**:
- `User.bookingRepliesEnabled Boolean @default(true)` and `EventType.bookingRepliesEnabled Boolean @default(true)` are new columns. Other user and event-type booleans (`receiveMonthlyDigestEmail`, `hideOrganizerEmail`) are columns too, not metadata. Postgres ≥ 11 adds a constant default without rewriting the table. **⚠ Needs sign-off (schema change).**
- Instance config is read from env in `packages/features/booking-replies/lib/config.ts`. Only server code reads it, and secrets never leave the server.
  - `BOOKING_REPLIES_INBOUND_DOMAIN`
  - `BOOKING_REPLIES_PROVIDERS` (comma list of `postmark,mailgun,sendgrid,mta`)
  - `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_POSTMARK_AUTHSERV_ID`
  - `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`
  - `BOOKING_REPLIES_SENDGRID_SECRET`
  - `BOOKING_REPLIES_MTA_SECRET`, `BOOKING_REPLIES_MTA_AUTHSERV_ID`
  - `BOOKING_REPLIES_PROCESS_INLINE`
  - Each is added to `.env.example` and `turbo.json` `globalEnv`.
- Operational flag `booking-replies`: add it to `AppFlags` (`packages/features/flags/config.ts`) and seed it with migration `…_seed_booking_replies_feature` (`enabled=false`, `OPERATIONAL`).
- **Active for a booking** = flag enabled globally ∧ inbound domain set ∧ ≥ 1 provider listed ∧ `user.bookingRepliesEnabled` ∧ (`eventType?.bookingRepliesEnabled ?? true`). Bookings without an event type follow the host setting only.
- The event-type toggle is shown as off and disabled, with a "follows your account setting" hint, when the host setting is off (US6-3). It is also listed in `allManagedEventTypeProps` so managed event types can lock it.

---

## R15. Conversation visibility and the public booking page (FR-016, FR-021, D3, D9, G5)

**Findings**: Attendees on `/booking/[uid]` are not authenticated. Knowing the booking `uid` (or `seatReferenceUid` for seats) is the capability. The host is identified by session. Seated bookings without `seatReferenceUid` and without a session already return `notFound`.

**Decision**: Store an **audience** on each message at save time, the same audience that was used for relaying. Visibility is then the same filter for email and for the page:

| `audience` | Who it was relayed to | Who sees it on the page |
|---|---|---|
| `EVERYONE` | non-seated: all participants except sender; seated: host messages to all seats | owner; anyone with the booking uid (non-seated) or any seat (seated, host messages) |
| `SEAT_GROUP` (+ `seatReferenceUid`) | seated, hidden attendees: host + that seat's group | owner; the viewer holding that `seatReferenceUid` |
| `SESSION` | seated, `seatsShowAttendees = true`: host + all seats | owner; any seat viewer |
| `HOST_ONLY` | outside address / no-token match | owner only (session) |

- The viewer context is resolved server-side in `bookings-single-view.getServerSideProps.tsx`: `{ isOwner, seatReferenceUid | null }`. A logged-in non-owner who has booking access sees all non-`HOST_ONLY` messages, except that `SEAT_GROUP` messages also require the matching seat.
- `senderEmail` is shown only to the owner, or when the sender is the viewer themself, or when the event type would already show that person's email to this viewer. It is never shown for other seat attendees when hidden (G5). Otherwise only the display name and the sender kind are shown.
- **No public write path.** Attendees and guests post by replying to email. Only the owner writes from the panel through an authed tRPC mutation (FR-022). This adds no new unauthenticated mutation surface.
- The reply token is **never** included in page props or API responses. It only appears in emails to people on the booking.

---

## R16. Relay recipients and the "In this conversation" line (FR-017–FR-020, FR-024, D3, D8)

**Decision**: A pure function `resolveRecipients({ booking, sender, seatsShowAttendees })` returns `{ audience, recipients: Recipient[] }`. Each `Recipient` carries `{ email, name, kind, attendeeId?, seatReferenceUid?, locale, timeZone }`. It excludes the sender, using the same normalised comparison. A second pure function, `conversationLineFor(recipient, recipients, sender)`, builds the FR-024 line. It lists only people the recipient could already see. For a seat attendee on a hidden session it is the literal "<host> and the other attendees of this session", without names. Each relay email builds a per-recipient `CalendarEvent` view, so the booking card uses **that recipient's** cancel/reschedule links through `getCancelLink`/`getRescheduleLink` with their own `seatReferenceUid` (D8). Sends happen one email per recipient (FR-017), with no shared To/Cc.

**Display name cleaning (FR-020)** uses a new `cleanReplySenderName(name, email)` in `packages/features/booking-replies/lib/`. Its output is then still passed through the existing `packages/emails/lib/sanitizeDisplayName.ts`, which `BaseEmail.sendEmail` applies to every From header. The new function strips CR/LF and control characters, removes anything that looks like an email address or URL, collapses whitespace and cuts to 64 characters. If the result case-insensitively contains `APP_NAME`, "cal.com", "cal.diy", "support", "admin" or "noreply", or the result is empty, it falls back to the local part of the address. The From header becomes `"<clean> via <APP_NAME>" <EMAIL_FROM>`. When the sender was not authenticated, a "(not verified)" suffix is added to the display name and a banner line to the body.

---

## R17. Notices (FR-030, FR-033, D5)

**Decision**: There is one email template `BookingReplyNoticeEmail` with a `reason` code (i18n key per reason). Only the classifier result decides who receives it: `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `TEAM_MEMBER` via token, at their on-file address. `OUTSIDE`, no-token matches and automatic mail never get a notice.
- Confirm/Decline buttons are rendered **only** when `recipient.kind === HOST && booking.status === PENDING`.
- Attendee and guest notices carry only that person's own Cancel/Reschedule links.
- `BookingReplyNoLongerAcceptsEmail` (FR-033) has **no booking data**. It goes to the From address of non-automatic mail for unknown tokens or disabled bookings, throttled by `BookingReplySenderNotice (senderEmail, day)` with a primary key on both. `INSERT … ON CONFLICT DO NOTHING` returning nothing means it was already sent today.
- The misspelt-command notice ("CONFRIM") uses Damerau–Levenshtein distance ≤ 2 against the three keywords, on the first word only.

---

## R18. Admin page, log retention (FR-035, FR-042), routing and PR split

**Decision**:
- The page is at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`. It checks `UserPermissionRole.ADMIN` **in `page.tsx`** (CLAUDE.md), in addition to the layout guard. The view is `apps/web/modules/settings/admin/booking-replies-view.tsx`. It has a nav entry in `SettingsLayoutAppDirClient.tsx`. Data comes from a new `authedAdminProcedure` `viewer.admin.bookingReplies.getStatus`, which never returns secrets: only `configured: boolean` per provider.
- **Cleanup**: a new cron `apps/web/app/api/cron/booking-replies-cleanup/route.ts`, scheduled `"30 3 * * *"` in `apps/web/vercel.json`. It deletes `BookingReplyInboundEmail` rows older than 30 days (cascading to pending payloads), plus `BookingReplySenderNotice` rows older than 2 days. Auth follows the existing cron pattern (`CRON_API_KEY` / `CRON_SECRET`).
- The inbound route is `apps/web/app/api/booking-replies/inbound/[provider]/[[...format]]/route.ts`. The optional `format` segment allows Mailgun's `/mime` suffix. Each provider is still its own URL (FR-037). `apps/web/proxy.ts`'s matcher does not touch `/api/booking-replies`. The body is read through a size-capped stream reader of **25 MB** (`413` above that), and the endpoint answers within the provider timeout. It does parse + insert + enqueue only, with a target p95 < 2 s (FR-040).
- **PR sequence**: the feature is far larger than the 500-line / 10-file limit, so it ships in dependency order (see plan.md → Complexity Tracking).
