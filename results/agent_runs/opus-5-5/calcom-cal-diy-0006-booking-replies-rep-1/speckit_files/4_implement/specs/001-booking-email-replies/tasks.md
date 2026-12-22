---

description: "Task list for Booking Replies — just hit Reply"
---

# Tasks: Booking Replies — just hit Reply

**Input**: Design documents from `/specs/001-booking-email-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (inbound-channels.md, outbound-email.md, trpc-procedures.md), quickstart.md

**Tests**: Included. The spec has no explicit TDD request, but quickstart.md ("Automated checks") lists the suites the implementation must contain: the visibility matrix (SC-006), the command rights matrix (SC-005), the spoofing suite (SC-007), the loop suite (SC-008), parser fixtures, and the no-bodies-in-logs check. The repository also requires ≥ 80% coverage of new code (plan G12). *Decision recorded here because nobody was available to ask:* test tasks are generated for every story, written before the implementation they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. The plan's delivery PRs (plan.md → "Delivery PR sequence") are noted on each phase. Where a story spans PRs, keep each PR under 500 changed lines and 10 code files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7 from spec.md)
- Every task names the exact file path(s) it changes

## Path Conventions

Yarn/Turbo monorepo (plan.md → "Project Structure"):

- Feature slice: `packages/features/booking-replies/` (lib, services, repositories, di, tasker, scripts)
- Emails: `packages/emails/templates/` (classes) and `packages/emails/src/templates/` (React)
- tRPC: `packages/trpc/server/routers/`
- Web: `apps/web/app/` (routes/pages) and `apps/web/modules/` (tRPC-using UI)
- Schema: `packages/prisma/schema.prisma`, migrations in `packages/prisma/migrations/`
- Test files sit next to the code under `__tests__/` unless stated otherwise; run with `TZ=UTC yarn vitest run <path>`

## Cross-cutting rules for every task

- Prisma only in `packages/features/booking-replies/repositories/*` (and existing repositories), always with `select`.
- `packages/features` never imports `@calcom/trpc`; services throw `ErrorWithCode`, routers rely on `errorConversionMiddleware`.
- Services use DI (`bindModuleToClassOnToken` + container getters), never static methods or `new` at call sites.
- No `as any`; `import type` for types; no barrel imports.
- Message bodies never reach the logger or `InboundEmailLog` (FR-036).
- All UI and email strings go through `t()` with keys in `packages/i18n/locales/en/common.json`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and empty slice scaffolding (PR 2 / PR 4 prerequisites)

- [X] T001 Add runtime dependencies `postal-mime` and `email-reply-parser`, and add the already-locked `sanitize-html` (plus `@types/sanitize-html` as a dev dependency if missing) to `packages/features/package.json`; run `yarn` to update `yarn.lock` (research R7; flag the two new dependencies for reviewer sign-off in the PR description per plan Complexity Tracking)
- [X] T002 [P] Document `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_POSTMARK_USER`, `BOOKING_REPLIES_POSTMARK_PASSWORD`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_KEY`, `BOOKING_REPLIES_MTA_SECRET`, `BOOKING_REPLIES_MTA_AUTHSERV_ID` in `.env.example` and register them in the `globalEnv` list of `turbo.json` (research R4, quickstart.md Prerequisites)
- [X] T003 [P] Create `packages/features/booking-replies/di/tokens.ts` exporting `BOOKING_REPLIES_DI_TOKENS` (a service token and a module token for each of the five repositories and each service listed in plan.md → Project Structure) and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T004 [P] Add every i18n key listed in contracts/trpc-procedures.md §5 (including one `booking_reply_refused_<reason>` key per notice reason in research R20 and the `booking_replies_admin_*` keys used by the admin page) with English copy to `packages/i18n/locales/en/common.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, outbound reply headers, and the common inbound pipeline with one channel (the own-mail-server channel, used by every quickstart scenario). Corresponds to plan PR 2, PR 3 and the shared half of PR 4.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema, flag and audit source (PR 2)

- [X] T005 Add the new enums (`BookingReplySenderRole`, `BookingReplyMatchedBy`, `BookingReplyMessageKind`, `BookingReplyCommand`, `BookingReplyCommandResult`, `BookingReplyRelayStatus`, `InboundEmailChannel`, `InboundEmailStatus`, `PendingReplyActionType`), `BookingAuditSource.EMAIL_REPLY`, and the models to `packages/prisma/schema.prisma`, exactly as defined in data-model.md: `BookingReplyAddress.id`, `.bookingId`, `.token`, `.threadKey`, `.createdAt`; `BookingReplyMessage.id`, `.bookingId`, `.kind`, `.senderRole`, `.senderEmail`, `.senderName`, `.senderUserId`, `.attendeeId`, `.bookingSeatId`, `.senderVerified`, `.matchedBy`, `.body`, `.omittedAttachmentCount`, `.command`, `.commandReason`, `.commandResult`, `.commandResultDetail`, `.hostOnly`, `.relayStatus`, `.relayedTo`, `.relayedAt`, `.inboundMessageIdHash`, `.inboundEmailLogId`, `.createdAt` (plus its two indexes); `InboundEmailLog.id`, `.channel`, `.receivedAt`, `.fromAddress`, `.toAddresses`, `.subject`, `.messageIdHash`, `.providerNonce`, `.authResults`, `.status`, `.statusReason`, `.bookingId`, `.matchedBy`, `.error`, `.attempts`, `.updatedAt` (plus its three indexes, no body column); `PendingReplyAction.id`, `.tokenHash`, `.bookingId`, `.action`, `.reason`, `.actorRole`, `.attendeeId`, `.recipientEmail`, `.sourceMessageId`, `.expiresAt`, `.usedAt`, `.createdAt` (plus `@@index([expiresAt])`); `BookingReplyNoticeThrottle.scopeKey`, `.recipientHash`, `.lastSentAt` (composite id and index); the columns `User.bookingRepliesEnabled` and `EventType.bookingRepliesEnabled`; and the `Booking` back-relations (data-model.md → "Changes to existing models")
- [X] T006 Generate the migration with `yarn prisma migrate dev --create-only --name add_booking_replies` into `packages/prisma/migrations/<ts>_add_booking_replies/migration.sql`, review the SQL (cascades on `BookingReplyAddress.bookingId`, `BookingReplyMessage.bookingId`, `PendingReplyAction.bookingId`; no FK on `InboundEmailLog.bookingId`, `BookingReplyMessage.senderUserId`, `BookingReplyMessage.attendeeId` per data-model.md), then run `yarn prisma generate`
- [X] T007 [P] Create the seed migration `packages/prisma/migrations/<ts>_seed_booking_replies_feature/migration.sql` inserting the `booking-replies` `Feature` row (`OPERATIONAL`, `enabled = false`, `ON CONFLICT ("slug") DO NOTHING`) per `agents/rules/data-prisma-feature-flags.md`
- [X] T008 [P] Add `"booking-replies"` to `AppFlags` in `packages/features/flags/config.ts` and to `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts` (research R16)
- [X] T009 [P] Add `"EMAIL_REPLY"` to `ActionSourceSchema` and `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` (data-model.md → `BookingAuditSource.EMAIL_REPLY`)

### Shared helpers and types

- [X] T010 [P] Write tests for constant-time comparison (equal, different, different lengths, empty) in `packages/lib/crypto/safeCompare.test.ts`
- [X] T011 [P] Implement `safeCompare(a, b)` (SHA-256 both inputs, then `crypto.timingSafeEqual`; no imports from features) in `packages/lib/crypto/safeCompare.ts` (research R4)
- [X] T012 [P] Define zod schemas and inferred types `SenderClassification`, `ParsedReply`, `ConversationMessageDto`, `ConversationParticipantsDto` with string-literal unions (no Prisma types) in `packages/features/booking-replies/lib/types.ts` (data-model.md → "Non-persistent domain types")
- [X] T013 [P] Define the `InboundEmail` zod schema (all fields and limits from contracts/inbound-channels.md → "Normalised InboundEmail") in `packages/features/booking-replies/lib/inbound/InboundEmail.ts`
- [X] T014 [P] Write tests for token/threadKey generation (format, uniqueness, CSPRNG source), reply address and Message-ID formatting, token/threadKey extraction regexes (case-insensitive, rejects threadKey as token), and idempotent `[#id]` subject suffix in `packages/features/booking-replies/lib/__tests__/replyAddress.test.ts`
- [X] T015 [P] Implement `replyAddress.ts` in `packages/features/booking-replies/lib/replyAddress.ts`: `generateReplyToken()` producing values valid for data-model.md `BookingReplyAddress.token`, `generateThreadKey()` for data-model.md `BookingReplyAddress.threadKey`, `formatReplyAddress`, `formatBareReplyAddress`, `formatMessageId` (`<b.<threadKey>.<nanoid(12)>@domain>`), `appendBookingNumberSuffix`, `extractReplyToken`, `extractThreadKey`, `extractBookingNumber` (last `[#n]` wins) per research R3/R6 and contracts/inbound-channels.md → "Matching rules"

### Repositories and DI (PR 2)

- [X] T016 Implement `BookingReplyAddressRepository` in `packages/features/booking-replies/repositories/BookingReplyAddressRepository.ts` with `createIfAbsent({ bookingId, token, threadKey })` (upsert keyed on data-model.md `BookingReplyAddress.bookingId`), `findByToken` (case-insensitive match on `BookingReplyAddress.token`), `findByThreadKey`, `findByBookingId`, and `findByBookingIdIncludeVisibilityFields(bookingId)` returning, via `select`, the booking's id/uid/status/startTime/endTime/title/recurringEventId/userId, organizer email + name + uuid + verified secondary emails + `bookingRepliesEnabled`, attendees with `bookingSeat` (`id`, `referenceUid`, `data`), and event type `id`, `seatsPerTimeSlot`, `seatsShowAttendees`, `disableCancelling`, `bookingRepliesEnabled` (never `credential.key`)
- [X] T017 [P] Implement `BookingReplyMessageRepository` in `packages/features/booking-replies/repositories/BookingReplyMessageRepository.ts` with `create` (returns `null` on a unique violation of data-model.md `BookingReplyMessage.inboundMessageIdHash`), `findByBookingId({ bookingId, before?, take })` ordered by `createdAt`, `findById`, `countRelayedSince({ bookingId, since })` (non-host-only rows with `BookingReplyMessage.relayedAt` ≥ since), `updateRelayState({ id, relayStatus, relayedTo, relayedAt })` and `updateCommandResult`, writing values that satisfy data-model.md `BookingReplyMessage.relayStatus`, `.relayedTo`, `.commandResult`, `.commandResultDetail`
- [X] T018 [P] Implement `InboundEmailLogRepository` in `packages/features/booking-replies/repositories/InboundEmailLogRepository.ts` with `create` (returns a conflict marker on a unique violation of data-model.md `InboundEmailLog.providerNonce`), `updateStatus({ id, status, statusReason, bookingId, matchedBy, error, attempts })` (truncate per data-model.md `InboundEmailLog.error`), `existsFinishedWithMessageIdHash(hash, excludeId)` (status PROCESSED or IGNORED, data-model.md `InboundEmailLog.messageIdHash`), `listRecent({ take, status? })` (no body fields exist), `deleteReceivedBefore(date)`, and `markStaleQueuedAsFailed(olderThan)`; persist `fromAddress`, `toAddresses`, `subject`, `authResults` as constrained by data-model.md `InboundEmailLog.fromAddress`, `.toAddresses`, `.subject`, `.authResults`
- [X] T019 [P] Implement `PendingReplyActionRepository` in `packages/features/booking-replies/repositories/PendingReplyActionRepository.ts` with `create`, `findByTokenHash` (data-model.md `PendingReplyAction.tokenHash`), `markUsedIfValid(tokenHash, now)` (conditional update `usedAt IS NULL AND expiresAt > now`, data-model.md `PendingReplyAction.usedAt` and `PendingReplyAction.expiresAt`), and `deleteExpiredOrUsedBefore(date)`
- [X] T020 [P] Implement `BookingReplyNoticeThrottleRepository` in `packages/features/booking-replies/repositories/BookingReplyNoticeThrottleRepository.ts` with `touchIfOlderThan({ scopeKey, recipientHash, window })` as the atomic `INSERT … ON CONFLICT DO UPDATE … WHERE lastSentAt < now() - interval RETURNING 1` via `$executeRaw` (research R13; data-model.md `BookingReplyNoticeThrottle.scopeKey`, `.recipientHash`, `.lastSentAt`) and `deleteOlderThan(date)`
- [X] T021 Create one `*.module.ts` per repository (each `bindModuleToClassOnToken` with the Prisma module loader as `dep`) in `packages/features/booking-replies/di/` (`BookingReplyAddressRepository.module.ts`, `BookingReplyMessageRepository.module.ts`, `InboundEmailLogRepository.module.ts`, `PendingReplyActionRepository.module.ts`, `BookingReplyNoticeThrottleRepository.module.ts`)

### Outbound reply headers (PR 3; FR-001–FR-004, FR-034)

- [X] T022 [P] Write tests for `BookingRepliesEnablementService.isEnabledForBooking` (all four conditions of FR-034, no event type falls back to the host setting, 60 s flag memoisation) in `packages/features/booking-replies/services/__tests__/BookingRepliesEnablementService.test.ts`
- [X] T023 Implement `BookingRepliesEnablementService` (inbound domain set ∧ `booking-replies` flag on ∧ data-model.md `User.bookingRepliesEnabled` ∧ (data-model.md `EventType.bookingRepliesEnabled` ?? true), flag result memoised 60 s) in `packages/features/booking-replies/services/BookingRepliesEnablementService.ts`, plus `packages/features/booking-replies/di/BookingRepliesEnablementService.module.ts` and `BookingRepliesEnablementService.container.ts`
- [X] T024 [P] Write tests for `resolveBookingReplyHeaders` (returns `null` when disabled or no `bookingId`; creates the address lazily on first send (FR-003); returns the same address on repeated calls; returns `null` and logs when the repository throws) in `packages/features/booking-replies/lib/outbound/__tests__/resolveBookingReplyHeaders.test.ts`
- [X] T025 Implement `resolveBookingReplyHeaders(calEvent)` returning `{ replyTo, subjectSuffix, messageId } | null`, never throwing, in `packages/features/booking-replies/lib/outbound/resolveBookingReplyHeaders.ts` (contracts/outbound-email.md §1, research R1)
- [X] T026 Add `protected getBookingReplyContext(): CalendarEvent | null` (default `null`) to `BaseEmail` and apply the resolved headers in `sendEmail()`, including the `INTEGRATION_TEST_MODE` branch: replace Reply-To, append ` [#id]` unless present, set `Message-ID`; leave everything byte-for-byte unchanged when the resolver returns `null`, in `packages/emails/templates/_base-email.ts`
- [X] T027 [P] Override `getBookingReplyContext()` to return `this.calEvent` in `packages/emails/templates/organizer-scheduled-email.ts` and `packages/emails/templates/attendee-scheduled-email.ts`
- [X] T028 [P] Write template tests asserting Reply-To, subject suffix and Message-ID on an organizer and an attendee scheduled email when enabled, and unchanged headers when disabled (US6-3), in `packages/emails/templates/__tests__/booking-reply-headers.test.ts`

### Common inbound pipeline (shared part of PR 4; FR-008, FR-009, FR-028, FR-038–FR-041)

- [X] T029 [P] Add fixtures to `packages/features/booking-replies/lib/__tests__/fixtures/`: `plain-reply.eml`, `gmail-reply.eml`, `outlook-reply.eml`, `apple-mail-reply.eml`, `html-only-with-attachment.eml` (includes a `<script>` tag), `marker-reply.eml` (uses the "Reply above this line" marker), `auto-reply.eml` (`Auto-Submitted: auto-replied`), `forged-auth-results.eml` (an `Authentication-Results` header with a foreign authserv-id), plus placeholders for the provider samples used in US7
- [X] T030 [P] Write fixture-driven tests for `extractReplyText` (Gmail/Outlook/Apple Mail quote stripping, signature stripping, our marker, localized "On … wrote:", HTML→text with no markup surviving, 10,000-character truncation with flag, attachment count passthrough) in `packages/features/booking-replies/lib/parsing/__tests__/extractReplyText.test.ts`
- [X] T031 [P] Implement `extractReplyText({ text, html, attachmentCount })` → `{ replyText, truncated, omittedAttachmentCount }` using `email-reply-parser`, our marker cut, the "On … wrote:" rule and `sanitize-html` with `allowedTags: []` after block→newline conversion, capped so the result fits data-model.md `BookingReplyMessage.body`, in `packages/features/booking-replies/lib/parsing/extractReplyText.ts` (research R7)
- [X] T032 [P] Write tests for auto-reply detection (every signal in research R7, plus a normal reply → false) in `packages/features/booking-replies/lib/inbound/__tests__/autoReply.test.ts`
- [X] T033 [P] Implement `detectAutoReply(headers, envelopeFrom, contentType)` → `{ isAutoReply, reason }` in `packages/features/booking-replies/lib/inbound/autoReply.ts`
- [X] T034 [P] Write tests for `Authentication-Results` parsing and alignment (DMARC pass → verified; aligned SPF/DKIM pass → verified; unaligned pass → unverified; subdomain alignment; authserv-id filter that ignores forged headers (FR-041); missing data → unverified; `raw` capped at 4 KB) in `packages/features/booking-replies/lib/inbound/__tests__/authResults.test.ts`
- [X] T035 [P] Implement `parseAuthenticationResults`, `isAligned`, and `buildAuthResults` producing `InboundEmail.authResults` and values valid for data-model.md `InboundEmailLog.authResults` in `packages/features/booking-replies/lib/inbound/authResults.ts` (research R5)
- [X] T036 [P] Implement `authenticateChannel.ts` in `packages/features/booking-replies/lib/inbound/authenticateChannel.ts`: `isChannelConfigured(channel)` from env, and per-channel credential checks for Basic (Postmark), HMAC-SHA256 + 300 s window (Mailgun), path key (SendGrid), Bearer (MTA), all through `safeCompare` from `packages/lib/crypto/safeCompare.ts` (FR-039, FR-040)
- [X] T037 [P] Write tests for `authenticateChannel` (unconfigured → `not_configured`; wrong/missing credentials → `unauthorized`; Mailgun stale timestamp; valid → ok) in `packages/features/booking-replies/lib/inbound/__tests__/authenticateChannel.test.ts`
- [X] T038 Implement `MtaInboundAdapter` (parse `message/rfc822` with `postal-mime`, add `X-Cal-Envelope-Recipient` to recipients, auth results only from headers whose authserv-id equals `BOOKING_REPLIES_MTA_AUTHSERV_ID`, then `extractReplyText`, `detectAutoReply`, and `InboundEmail` validation) in `packages/features/booking-replies/lib/inbound/adapters/MtaInboundAdapter.ts`
- [X] T039 Implement `InboundChannelAdapterFactory` (maps `InboundEmailChannel` → adapter; MTA registered here, the other three added in US7) in `packages/features/booking-replies/lib/inbound/InboundChannelAdapterFactory.ts`

### Background processing (Tasker, PR 4; FR-038)

- [X] T040 [P] Define the `IBookingRepliesTasker` interface and `ProcessInboundEmailPayload` (`{ logId, email: InboundEmail }`) in `packages/features/booking-replies/lib/tasker/types.ts`, following `packages/features/calendars/lib/tasker/types.ts`
- [X] T041 [P] Create Trigger.dev config (queue `booking-replies`, concurrency 10, retry `{ maxAttempts: 4, factor: 2, minTimeoutInMs: 5000, maxTimeoutInMs: 60000, randomize: true, outOfMemory: { machine: "medium-1x" } }`) and the payload zod schema reusing `InboundEmail` in `packages/features/booking-replies/lib/tasker/trigger/config.ts` and `packages/features/booking-replies/lib/tasker/trigger/schema.ts` (research R11)
- [X] T042 Implement `BookingRepliesTaskService.processInboundEmail(payload)` delegating to the processing service (stub that marks the log `PROCESSED` until US1 wires the real service; on final failure sets data-model.md `InboundEmailLog.status` to FAILED with `error` and `attempts`) in `packages/features/booking-replies/lib/tasker/BookingRepliesTaskService.ts`
- [X] T043 Implement the `schemaTask` `booking-replies.process-inbound-email` (dynamic import of the task-service container inside `run`) in `packages/features/booking-replies/lib/tasker/trigger/process-inbound-email.ts`, and register the tasker directory in `packages/features/trigger.config.ts`
- [X] T044 [P] Implement `BookingRepliesTriggerTasker` (calls `.trigger()`) in `packages/features/booking-replies/lib/tasker/BookingRepliesTriggerTasker.ts`
- [X] T045 [P] Implement `BookingRepliesSyncTasker` (in-process, up to 3 retries with 2 s / 8 s / 30 s backoff, then FAILED) in `packages/features/booking-replies/lib/tasker/BookingRepliesSyncTasker.ts`
- [X] T046 Implement `BookingRepliesTasker` (Tasker subclass choosing async vs sync like `CalendarsTasker.ts`) and its DI module/container in `packages/features/booking-replies/lib/tasker/BookingRepliesTasker.ts` and `packages/features/booking-replies/di/BookingRepliesTasker.module.ts`, `packages/features/booking-replies/di/BookingRepliesTasker.container.ts`
- [X] T047 [P] Write tests for `BookingRepliesSyncTasker` retry/backoff and FAILED marking (fake timers) in `packages/features/booking-replies/lib/tasker/__tests__/BookingRepliesSyncTasker.test.ts`

### Shared route handler and MTA route (PR 4)

- [X] T048 Implement the shared inbound request handler (configured? → 404; authenticate → 401 with only `{ channel, reason }` logged; 10 MB size guard → 413; normalise via factory; insert `QUEUED` `InboundEmailLog` with metadata only (data-model.md `InboundEmailLog.fromAddress`, `.toAddresses`, `.subject`, `.messageIdHash`, `.authResults`); parse error → `FAILED`/`parse_error` and 200 (400 for MTA); dispatch through `BookingRepliesTasker` inside `after()`; return `200 { ok: true }`) in `apps/web/app/api/booking-replies/inbound/_lib/handleInboundRequest.ts` (contracts/inbound-channels.md steps 1–7). Compute `messageIdHash` as SHA-256 of the normalised Message-ID or the fallback fingerprint from research R12
- [X] T049 Implement the own-mail-server route `POST` (Node runtime, wrapped in `defaultResponderForAppDir`, raw body read) in `apps/web/app/api/booking-replies/inbound/mta/route.ts`
- [X] T050 [P] Write route tests for the MTA channel (404 unconfigured, 401 wrong/missing secret with no log row, 413 oversize, 400 unparseable, 200 with a `QUEUED` row and a dispatch, forged `Authentication-Results` ignored) modelled on `apps/web/app/api/cron/calendar-subscriptions-cleanup/__tests__`, in `apps/web/app/api/booking-replies/inbound/mta/__tests__/route.test.ts`

**Checkpoint**: Booking emails carry the reply address and `[#id]` when enabled, and MTA-delivered replies are authenticated, logged and dispatched. User story work can begin.

---

## Phase 3: User Story 1 - A reply becomes a message in the booking's Conversation (Priority: P1) 🎯 MVP

**Goal**: A plain reply to a booking email is saved in the booking's Conversation, relayed one email per recipient, and shown in the host's booking sheet and on the attendee booking page; the signed-in host can post from the panel; outside senders reach the host only. (Plan PR 5 and the US1 part of PR 7.)

**Independent Test**: With the MTA channel and the flag on, book an event with one guest, reply from the attendee with plain text, and check that the host and guest each get a "<Name> via Cal.diy" email with a working reply address and booking card, that the attendee gets nothing, that the message is in both Conversation views, and that the host's reply (by email or from the panel) reaches the attendee and the guest (quickstart scenarios 2–5).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T051 [P] [US1] Write tests for `sanitizeRelayDisplayName` (CR/LF and control chars, quotes, `<>`, `@`, forged "via Cal.diy"/"via APP_NAME", fallback to local part, 64-char cap) in `packages/features/booking-replies/lib/parsing/__tests__/sanitizeRelayDisplayName.test.ts`
- [X] T052 [P] [US1] Write tests for token matching (token in To/Cc/envelope, case-insensitive, unknown token → unmatched with `token:<sha256>` scope, threadKey never accepted as a token) in `packages/features/booking-replies/services/__tests__/BookingMatcherService.test.ts`
- [X] T053 [P] [US1] Write tests for sender classification (organizer email, verified secondary email, attendee, guest, outside, case-insensitive, host wins when also an attendee, verified flag passthrough) in `packages/features/booking-replies/services/__tests__/SenderClassifierService.test.ts`
- [X] T054 [P] [US1] Write the non-seated part of the visibility matrix (one-on-one; one-on-one with guests: relay recipients exclude the sender, outside/weak → host-only, panel views, participants DTO) in `packages/features/booking-replies/services/__tests__/ConversationVisibilityService.test.ts`
- [X] T055 [P] [US1] Write tests for relaying (one email per recipient, `relayedTo` hashes prevent double-sends on retry, host-only messages, 50/day UTC cap → `SKIPPED_DAILY_LIMIT` and log reason, retries exhausted → `FAILED`) in `packages/features/booking-replies/services/__tests__/ConversationRelayService.test.ts`
- [X] T056 [P] [US1] Write tests for the message path of `InboundReplyProcessingService` (auto-reply → IGNORED/auto_reply with no notice; duplicate `messageIdHash` → IGNORED/duplicate; unique-violation on insert → stop; empty text → IGNORED/empty; unmatched → one throttled notice and PROCESSED/unmatched; disabled booking → notice and PROCESSED/disabled; outside sender → saved host-only; attachments count saved; logger calls never receive `replyText`) in `packages/features/booking-replies/services/__tests__/InboundReplyProcessingService.test.ts`
- [X] T057 [P] [US1] Write tests for `ReplyNoticeService` (one notice per sender per scope per 24 h, never for auto-replies, `no_longer_accepts_replies` has no reply address and no booking card) in `packages/features/booking-replies/services/__tests__/ReplyNoticeService.test.ts`
- [X] T058 [P] [US1] Write template tests for the relay email (From display name "<name> via Cal.diy", single recipient, marker line, unverified badge, outside-address line, escaped text with `<br>`, attachments line, recipient-specific `ManageLink`, "In this conversation", no Confirm/Decline buttons, booking Reply-To and suffix) in `packages/emails/templates/__tests__/booking-reply-relay-email.test.ts`
- [X] T059 [P] [US1] Write handler tests for `viewer.bookings.replies.list` / `post` (access via `BookingAccessService`, `canPost` only for `booking.userId`, `FORBIDDEN` for others, `BAD_REQUEST booking_replies_disabled`, post saves `matchedBy = WEB` and relays) in `packages/trpc/server/routers/viewer/bookings/replies/__tests__/replies.handler.test.ts`

### Implementation for User Story 1

- [X] T060 [P] [US1] Implement `sanitizeRelayDisplayName(name, email)` producing values for data-model.md `BookingReplyMessage.senderName` in `packages/features/booking-replies/lib/parsing/sanitizeRelayDisplayName.ts` (research R19)
- [X] T061 [P] [US1] Implement `BookingMatcherService.match(email)` with the token step only (returns `{ booking, matchedBy: "TOKEN" } | { unmatched, scopeKey }`, values for data-model.md `BookingReplyMessage.matchedBy` and `InboundEmailLog.matchedBy`) using `BookingReplyAddressRepository` in `packages/features/booking-replies/services/BookingMatcherService.ts`
- [X] T062 [P] [US1] Implement `SenderClassifierService.classify(booking, email)` → `SenderClassification` (FR-007, host wins; fills data-model.md `BookingReplyMessage.senderRole`, `.senderEmail` lower-cased, `.senderUserId`, `.attendeeId`, `.bookingSeatId`, `.senderVerified`) in `packages/features/booking-replies/services/SenderClassifierService.ts`
- [X] T063 [P] [US1] Implement the pure `ConversationVisibilityService` with `isHostOnly(message, booking)`, `relayRecipients(message, booking)`, `visibleTo(viewer, messages, booking)` and `participantsFor(viewer, booking)` covering host → everyone, outside/weak → host only, and non-seated everyone-except-sender, using `Map`/`Set` lookups (no O(n²)); output sets data-model.md `BookingReplyMessage.hostOnly` at save time, in `packages/features/booking-replies/services/ConversationVisibilityService.ts` (research R14; seated rules are added in US4)
- [X] T064 [P] [US1] Create the React template `BookingReplyRelayEmail.tsx` (marker, unverified badge, outside-address line, escaped text, attachments line, booking card reusing `WhenInfo`/`LocationInfo`/`ManageLink`, "In this conversation") in `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and export it from `packages/emails/src/templates/index.ts`
- [X] T065 [US1] Implement `BookingReplyRelayEmail extends BaseEmail` (one recipient, From `"<sanitized> via <APP_NAME>" <EMAIL_FROM>`, subject `booking_reply_relay_subject`, overrides `getBookingReplyContext()`) in `packages/emails/templates/booking-reply-relay-email.ts` (contracts/outbound-email.md §2)
- [X] T066 [P] [US1] Create the React template `BookingReplyNoticeEmail.tsx` and class `BookingReplyNoticeEmail extends BaseEmail` supporting reason `no_longer_accepts_replies` (no reply address, no booking card) with an extensible reason → content map, in `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`, `packages/emails/templates/booking-reply-notice-email.ts`, and the export in `packages/emails/src/templates/index.ts` (contracts/outbound-email.md §3)
- [X] T067 [US1] Implement `ReplyNoticeService.send({ reason, scopeKey, recipient, booking?, isAutoReply })` using `BookingReplyNoticeThrottleRepository.touchIfOlderThan` (24 h, `sha256(lower(email))` per data-model.md `BookingReplyNoticeThrottle.recipientHash`) in `packages/features/booking-replies/services/ReplyNoticeService.ts`
- [X] T068 [US1] Implement `ConversationRelayService.relay(message, booking)` (recipients from `ConversationVisibilityService`, skip hashes already in data-model.md `BookingReplyMessage.relayedTo`, daily cap via `countRelayedSince` at UTC midnight, state transitions for data-model.md `BookingReplyMessage.relayStatus` and `BookingReplyMessage.relayedAt` exactly as in data-model.md "State transitions (relayStatus)", log `daily_relay_limit`) in `packages/features/booking-replies/services/ConversationRelayService.ts` (FR-019, FR-023, FR-030)
- [X] T069 [US1] Implement `InboundReplyProcessingService.process({ logId, email })` steps 1–5, 7, 8b and 9 from plan.md "Inbound pipeline" (auto-reply, duplicate, empty, match, disabled/unmatched notice, classify, insert message with data-model.md `BookingReplyMessage.kind` = MESSAGE, `.body`, `.omittedAttachmentCount`, `.inboundMessageIdHash`, `.inboundEmailLogId`, then relay; update data-model.md `InboundEmailLog.status`, `.statusReason`, `.bookingId`, `.matchedBy`), logging ids/statuses/hashes only, in `packages/features/booking-replies/services/InboundReplyProcessingService.ts`
- [X] T070 [US1] Create DI modules and containers for `BookingMatcherService`, `SenderClassifierService`, `ConversationVisibilityService`, `ConversationRelayService`, `ReplyNoticeService`, `InboundReplyProcessingService` in `packages/features/booking-replies/di/` (one `*.module.ts` each, `InboundReplyProcessingService.container.ts`)
- [X] T071 [US1] Replace the stub in `packages/features/booking-replies/lib/tasker/BookingRepliesTaskService.ts` with a call to `InboundReplyProcessingService.process` from its container
- [X] T072 [US1] Implement `ConversationService` (`listForHost({ bookingUid, userId })`, `postAsHost({ bookingUid, userId, text })` saving `matchedBy = WEB`, `senderRole = HOST`, `senderVerified = true` per data-model.md `BookingReplyMessage.matchedBy` and `.senderVerified` then relaying, `listForViewer({ bookingUid, seatReferenceUid?, viewerUserId? })`; maps rows to `ConversationMessageDto` through zod) plus DI module/container in `packages/features/booking-replies/services/ConversationService.ts` and `packages/features/booking-replies/di/ConversationService.module.ts`, `packages/features/booking-replies/di/ConversationService.container.ts`
- [X] T073 [US1] Add `list.schema.ts`, `list.handler.ts`, `post.schema.ts` (text 1..10,000 trimmed), `post.handler.ts` (core rate limit per user) and `_router.ts` in `packages/trpc/server/routers/viewer/bookings/replies/`, and merge it as `replies` into `packages/trpc/server/routers/viewer/bookings/_router.tsx` (contracts/trpc-procedures.md §1)
- [X] T074 [US1] Add `bookingReplies.schema.ts` and `bookingReplies.handler.ts` (read-only, core rate limit per IP hash, host view for a signed-in organizer, booker-side view on non-seated events) in `packages/trpc/server/routers/publicViewer/` and lazy-register `bookingReplies` in `packages/trpc/server/routers/publicViewer/_router.tsx` (contracts/trpc-procedures.md §2; seat handling is completed in US4)
- [X] T075 [P] [US1] Create tRPC hooks `useHostConversation.ts` and `usePublicConversation.ts` in `apps/web/modules/booking-replies/hooks/`
- [X] T076 [P] [US1] Create `ConversationMessage.tsx` (plain-text rendering, sender display, unverified note, attachments line, system-line slot), `InThisConversation.tsx` and `PostMessageForm.tsx` in `apps/web/modules/booking-replies/components/`, importing UI from `@calcom/ui/components/*` directly
- [X] T077 [US1] Create `ConversationPanel.tsx` (message list, participants line, optional post form when `canPost`, disabled state when `enabled` is false) in `apps/web/modules/booking-replies/components/ConversationPanel.tsx`
- [X] T078 [US1] Add the `"conversation"` segment to `apps/web/modules/bookings/store/bookingDetailsSheetStore.tsx` and render `ConversationPanel` with `useHostConversation` under it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [X] T079 [US1] Render a read-only `ConversationPanel` with `usePublicConversation` (passing `seatReferenceUid` from the page URL when present) in `apps/web/modules/bookings/views/bookings-single-view.tsx`

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP, plan PR 5 + US1 half of PR 7).

---

## Phase 4: User Story 2 - Cancel a booking by replying CANCEL (Priority: P1)

**Goal**: A reply whose first word is CANCEL cancels the booking (or only the sender's seat) with exactly the effects of that person's own Cancel link, with confirmation by link when unverified or weakly matched, refusal notices, and a history entry. (Plan PR 6.)

**Independent Test**: Reply "CANCEL feeling unwell" from a verified attendee and compare the booking row and email set with a cancellation through the attendee's Cancel link; repeat unverified (confirmation request to the attendee's address on record, GET changes nothing, POST cancels, second use expired), from a seat attendee (only that seat removed), from an outside address (message only), and on a `disableCancelling` event type (notice, throttled) — quickstart scenarios 5–9.

### Tests for User Story 2 ⚠️

- [X] T080 [P] [US2] Write tests for `parseCommand` (first word any case with trailing `:`/`.`/`!`, reason = rest of first line for CANCEL/DECLINE, CONFIRM ignores trailing text, keyword in the middle → message, near miss `CANCLE` → `nearMissKeyword`, words outside 4–9 chars never near-miss, "RESCHEDULE" → message) in `packages/features/booking-replies/lib/parsing/__tests__/parseCommand.test.ts`
- [X] T081 [P] [US2] Write the CANCEL half of the command rights matrix (role × match type × verified → EXECUTED / CONFIRMATION_REQUESTED / NOT_PERMITTED, and where any email goes; outside never gets a link) in `packages/features/booking-replies/services/__tests__/ReplyCommandService.cancel.test.ts`
- [X] T082 [P] [US2] Write tests for `CancelByReplyExecutor` (attendee → `handleCancelBooking` with no `userId`, `cancelledBy` = attendee record email, `seatReferenceUid` for seats; host → `userId` = `booking.userId`; `allRemainingBookings` never set; each thrown `HttpError` mapped to `cancel_not_allowed` / `booking_ended` / `reason_required` / `already_cancelled`) in `packages/features/booking-replies/services/executors/__tests__/CancelByReplyExecutor.test.ts`
- [X] T083 [P] [US2] Write tests for `PendingReplyActionService` (link sent only to the address on record, never the From address; token stored as hash only; 72 h expiry; single use; business rules re-run at execution) in `packages/features/booking-replies/services/__tests__/PendingReplyActionService.test.ts`
- [X] T084 [P] [US2] Write route tests for `POST /api/booking-replies/action` (CSRF required, unknown/used/expired → 400, valid → executes once, second call → 400) in `apps/web/app/api/booking-replies/action/__tests__/route.test.ts`

### Implementation for User Story 2

- [X] T085 [P] [US2] Implement `parseCommand(text)` → `Pick<ParsedReply, "command" | "nearMissKeyword">` with Damerau-Levenshtein ≤ 2 near-miss detection in `packages/features/booking-replies/lib/parsing/parseCommand.ts` (research R8; reason stored as data-model.md `BookingReplyMessage.commandReason`)
- [X] T086 [P] [US2] Implement `CancelByReplyExecutor.execute({ booking, actor, reason })` calling `handleCancelBooking` from `packages/features/bookings/lib/handleCancelBooking.ts` with the inputs in research R9 and `actionSource: "EMAIL_REPLY"`, mapping errors to notice reasons, in `packages/features/booking-replies/services/executors/CancelByReplyExecutor.ts`
- [X] T087 [US2] Implement `ReplyCommandService` in `packages/features/booking-replies/services/ReplyCommandService.ts`: `isPermitted(role, command)` per the plan's rights table, dispatch on command type to the registered executor (no flags threaded through), direct execution only when `matchedBy === TOKEN && verified`, otherwise `PendingReplyActionService.request`, refusal → `ReplyNoticeService` to the address on record, write the outcome to data-model.md `BookingReplyMessage.commandResult` and `.commandResultDetail` (an i18n key), and queue `BookingAudit` with `source: "EMAIL_REPLY"` and the `emailReply` context via `getBookingAuditProducerService()` (research R9/R10); plus its DI module in `packages/features/booking-replies/di/ReplyCommandService.module.ts`
- [X] T088 [P] [US2] Create the React template and class for the confirmation request email (action, reason, From address it came from, why — `unverified_sender` | `weak_match`, one "Confirm <action>" button to `${WEBAPP_URL}/booking-replies/action/<token>`, 72 h note, "ignore if not you") in `packages/emails/src/templates/BookingReplyActionRequestEmail.tsx`, `packages/emails/templates/booking-reply-action-request-email.ts`, and the export in `packages/emails/src/templates/index.ts` (contracts/outbound-email.md §4)
- [X] T089 [US2] Implement `PendingReplyActionService` (`request(...)` creates a 32-byte URL token, stores only data-model.md `PendingReplyAction.tokenHash`, sets `PendingReplyAction.actorRole`, `.attendeeId`, `.recipientEmail` (address on record), `.sourceMessageId`, `.expiresAt` = now + 72 h, and sends the request email; `describe(token)` for the page; `execute(token)` → `markUsedIfValid` then `ReplyCommandService.executeAction` with the stored actor) plus DI module/container in `packages/features/booking-replies/services/PendingReplyActionService.ts`, `packages/features/booking-replies/di/PendingReplyActionService.module.ts`, `packages/features/booking-replies/di/PendingReplyActionService.container.ts`
- [X] T090 [US2] Add notice reasons `cancel_not_allowed`, `booking_ended`, `reason_required`, `already_cancelled`, `near_miss_keyword` (booking card with the recipient's own links; keyword help lists only the keywords that person may use) to `packages/emails/templates/booking-reply-notice-email.ts` and `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`
- [X] T091 [US2] Extend `InboundReplyProcessingService` with steps 6 and 8a (parse command, insert with data-model.md `BookingReplyMessage.kind` = COMMAND and `.command`, `.commandReason`; permitted → `ReplyCommandService` and `relayStatus = NOT_RELAYED`; `NOT_PERMITTED` → relay as a message with no action links; near miss → `near_miss_keyword` notice) in `packages/features/booking-replies/services/InboundReplyProcessingService.ts`
- [X] T092 [US2] Create the confirmation page (looks up `sha256(token)` in `page.tsx`, shows action/booking title/time and one button posting with a CSRF token; expired/used → `booking_reply_action_link_expired`; no state change on GET; redirect to `/booking/<uid>` with `?seatReferenceUid=` for seat attendees after success) in `apps/web/app/(booking-page-wrapper)/booking-replies/action/[token]/page.tsx`
- [X] T093 [US2] Implement `POST /api/booking-replies/action` (`validateCsrfToken`, rate limit per IP hash, `PendingReplyActionService.execute`, `200 { ok, outcome }` / `400 { ok: false, reason }`) in `apps/web/app/api/booking-replies/action/route.ts`
- [X] T094 [US2] Render command system lines ("Cancelled by reply from …", "Confirmation requested …", "CANCEL refused: …") from `command`/`commandResult`/`commandResultDetail` in `apps/web/modules/booking-replies/components/ConversationMessage.tsx`, and include the sender's own command lines in `ConversationService.listForViewer` in `packages/features/booking-replies/services/ConversationService.ts`

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Host confirms or declines a booking request by reply (Priority: P1)

**Goal**: A verified host CONFIRM / "DECLINE reason" on a pending booking has exactly the effect of the request email's buttons; anyone else's CONFIRM/DECLINE is a message with no action links; spoofed host commands go for confirmation to the host's account email only. (Plan PR 1 + the confirm half of PR 6.)

**Independent Test**: On an event type that requires confirmation, send verified `CONFIRM` from the host (booking `ACCEPTED` with the usual emails and calendar event), `DECLINE not available that week` on a second booking (`REJECTED` with that reason), `CONFIRM` from the attendee (still `PENDING`, relayed to the host, no links to the attendee), and an unauthenticated `CONFIRM` from the host's address (still `PENDING`, request only to the host's account email) — quickstart scenarios 10–12.

### Tests for User Story 3 ⚠️

- [X] T095 [P] [US3] Port the behaviour assertions of `packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts` to service-level tests (confirm, reject with reason, recurring, payment-pending branch, `ErrorWithCode` codes) in `packages/features/bookings/services/__tests__/BookingConfirmationService.test.ts`
- [X] T096 [P] [US3] Write the CONFIRM/DECLINE half of the command rights matrix (host verified token → EXECUTED; host unverified or weak → CONFIRMATION_REQUESTED to the account email; attendee/guest/outside → NOT_PERMITTED relayed as message with no links; non-pending → `already_confirmed` / `already_declined` / `not_pending` notice to the host) in `packages/features/booking-replies/services/__tests__/ReplyCommandService.confirm.test.ts`
- [X] T097 [P] [US3] Write template tests that Confirm/Decline buttons appear in notices only when the recipient is the host's account email and the booking is `PENDING` in `packages/emails/templates/__tests__/booking-reply-notice-email.test.ts`

### Implementation for User Story 3

- [X] T098 [US3] Extract the body of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `BookingConfirmationService.confirm({ bookingId, confirmed, reason, recurringEventId, actor, actionSource })`, throwing `ErrorWithCode` instead of `TRPCError`, in `packages/features/bookings/services/BookingConfirmationService.ts` (research R9; no behaviour change)
- [X] T099 [US3] Make `confirmHandler` a thin wrapper over `BookingConfirmationService` in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, keeping `confirm.handler.test.ts` green
- [X] T100 [P] [US3] Delegate to `BookingConfirmationService` in `apps/web/app/api/link/route.ts` and `apps/web/app/api/verify-booking-token/route.ts`, then run their existing tests
- [X] T101 [US3] Implement `ConfirmByReplyExecutor.execute({ booking, actor, confirmed, reason })` calling `BookingConfirmationService.confirm` with the host as actor, `recurringEventId: booking.recurringEventId` and `actionSource: "EMAIL_REPLY"`, mapping non-pending states to `already_confirmed` / `already_declined` / `not_pending`, in `packages/features/booking-replies/services/executors/ConfirmByReplyExecutor.ts`
- [X] T102 [US3] Register `ConfirmByReplyExecutor` for CONFIRM and DECLINE in `ReplyCommandService` (HOST only; PendingReplyAction CONFIRM/DECLINE require data-model.md `PendingReplyAction.actorRole` = HOST and set `PendingReplyAction.action`, `.reason`) and queue accepted/rejected audits, in `packages/features/booking-replies/services/ReplyCommandService.ts` and `packages/features/booking-replies/di/ReplyCommandService.module.ts`
- [X] T103 [US3] Add notice reasons `already_confirmed`, `already_declined`, `not_pending` sent to the host's account email, with Confirm/Decline buttons reusing the existing `verify-booking-token` links only when the booking is still `PENDING`, in `packages/emails/templates/booking-reply-notice-email.ts` and `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`

**Checkpoint**: All P1 stories (US1–US3) are independently functional.

---

## Phase 6: User Story 4 - A workshop thread for a seated time slot (Priority: P2)

**Goal**: Host messages reach every seat in a slot; with "Show attendees" off, attendee messages go to the host only and nobody learns another attendee's identity; with it on, the slot is a full group thread. (Plan PR 5/PR 7 seated parts.)

**Independent Test**: Seated event, "Show attendees" off, three seats: the host posts from the panel and every seat gets it; attendee 1's reply goes to the host only; seat 2's booking page shows host messages only and "In this conversation" shows the host plus "3 attendees"; an unauthenticated host email reply is delivered host-only with the `host_broadcast_needs_panel` notice. Repeat with "Show attendees" on — quickstart scenarios 14–15.

### Tests for User Story 4 ⚠️

- [X] T104 [P] [US4] Add the seated cases to the visibility matrix (Show attendees on/off × sender host/seat attendee/seat guest × viewer host/same seat/other seat/anonymous slot viewer; relay recipients, panel view, participants line; ambiguous guest treated as its own seat) (SC-006) in `packages/features/booking-replies/services/__tests__/ConversationVisibilityService.seated.test.ts`
- [X] T105 [P] [US4] Write tests for FR-022 (unverified host email on a seated slot → host-only + `host_broadcast_needs_panel` notice; verified host email → all seats; web post → all seats) in `packages/features/booking-replies/services/__tests__/InboundReplyProcessingService.seated.test.ts`
- [X] T106 [P] [US4] Write handler tests for `viewer.public.bookingReplies.list` with `seatReferenceUid` (foreign seat → `NOT_FOUND`, seat view filtering, no `seatReferenceUid` on a seated event → host messages only, `onlyHostSeesYourMessages`) in `packages/trpc/server/routers/publicViewer/__tests__/bookingReplies.handler.test.ts`

### Implementation for User Story 4

- [X] T107 [US4] Add the seated rules to `ConversationVisibilityService` (seat-group mapping from `bookingSeat` and `BookingSeat.data.responses.guests`, ambiguous guest = own seat; Show attendees off: attendee messages host-only, panel = host messages + own seat; participants DTO with `attendees: null` and `attendeeCount`; Show attendees on: everyone except sender) in `packages/features/booking-replies/services/ConversationVisibilityService.ts` (research R14; uses data-model.md `BookingReplyMessage.bookingSeatId` and `.hostOnly`)
- [X] T108 [US4] Apply FR-022 in `InboundReplyProcessingService` (unverified host message on a seated slot → `hostOnly` and `host_broadcast_needs_panel` notice to the host's account email) in `packages/features/booking-replies/services/InboundReplyProcessingService.ts`, and add that notice reason (link to the booking's Conversation panel) to `packages/emails/templates/booking-reply-notice-email.ts`
- [X] T109 [US4] Resolve the viewer from `seatReferenceUid` (must belong to the booking, else `NOT_FOUND`), the anonymous slot viewer, and `onlyHostSeesYourMessages` in `ConversationService.listForViewer` in `packages/features/booking-replies/services/ConversationService.ts` and pass it through in `packages/trpc/server/routers/publicViewer/bookingReplies.handler.ts`
- [X] T110 [P] [US4] Show the `booking_reply_only_host_sees_your_messages` notice in `apps/web/modules/booking-replies/components/ConversationPanel.tsx` and the limited "host + N attendees" form in `apps/web/modules/booking-replies/components/InThisConversation.tsx`
- [X] T111 [P] [US4] Render `booking_reply_in_conversation_limited` in the relay email when `participants.attendees` is `null` in `packages/emails/src/templates/BookingReplyRelayEmail.tsx`

**Checkpoint**: Seated slots behave per FR-021/FR-022/FR-024 with no new visibility.

---

## Phase 7: User Story 5 - Replies still land when the reply address is mangled (Priority: P2)

**Goal**: Replies without a usable token are matched by the `[#n]` booking number in the subject or by a thread reference, as weak matches (host-only relays, commands always via confirmation). Hosts can see "Booking #n". (Plan PR 5 matcher steps + PR 7 header line.)

**Independent Test**: Send to the bare reply address with subject `Re: … [#<id>]`, and separately with only `In-Reply-To: <b.<threadKey>.…>`; both land in the right Conversation with `matchedBy` BOOKING_NUMBER / THREAD, relayed to the host only, and a verified `CANCEL` sent this way produces a confirmation request — quickstart scenario 13.

### Tests for User Story 5 ⚠️

- [X] T112 [P] [US5] Add booking-number and thread tests (token beats number beats thread; last `[#n]` wins; nonexistent or disabled booking → unmatched/disabled; `In-Reply-To` before `References`, newest reference first; foreign domain ignored; both weak) in `packages/features/booking-replies/services/__tests__/BookingMatcherService.weak.test.ts`
- [X] T113 [P] [US5] Write an end-to-end service test that a weak match is saved host-only and a verified weak `CANCEL` becomes `CONFIRMATION_REQUESTED` in `packages/features/booking-replies/services/__tests__/InboundReplyProcessingService.weak.test.ts`

### Implementation for User Story 5

- [X] T114 [US5] Add steps 2 (booking number via `extractBookingNumber` → `findByBookingIdIncludeVisibilityFields`) and 3 (thread via `extractThreadKey` → `findByThreadKey`) to `BookingMatcherService`, returning `matchedBy` BOOKING_NUMBER / THREAD (data-model.md `BookingReplyMatchedBy` values on `BookingReplyMessage.matchedBy`), in `packages/features/booking-replies/services/BookingMatcherService.ts`
- [X] T115 [US5] Show a "Booking #n" line (`booking_number` key) in the header of `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` (research R2)

**Checkpoint**: Mangled replies land in the right Conversation with reduced trust.

---

## Phase 8: User Story 6 - Host and operator controls (Priority: P2)

**Goal**: Hosts and event types can opt out; instance admins get a Booking Replies page with channels, domain, setup steps and the last 50 inbound log rows; log rows are purged after 30 days. (Plan PR 8 + PR 9 admin/cron.)

**Independent Test**: Turn off the host setting — new emails have no booking Reply-To or suffix, and a reply to an older email gets one "no longer accepts replies" notice. Open Settings → Admin → Booking Replies as admin (no bodies or secrets) and as a non-admin (denied). Back-date log rows and run the cleanup cron — quickstart scenarios 16, 17 and 22.

### Tests for User Story 6 ⚠️

- [X] T116 [P] [US6] Write handler tests for `viewer.admin.bookingReplies.getConfig` (booleans only, SendGrid URL placeholder, never a secret value) and `listInboundLog` (50 newest, optional status filter, no body fields, non-admin `FORBIDDEN`) in `packages/trpc/server/routers/viewer/admin/bookingReplies/__tests__/bookingReplies.handler.test.ts`
- [X] T117 [P] [US6] Write tests for `BookingRepliesMaintenanceService` (deletes `InboundEmailLog` > 30 days, used/expired `PendingReplyAction` > 30 days, throttle rows > 30 days; sweeps `QUEUED` > 15 min to FAILED/`worker_lost`) in `packages/features/booking-replies/services/__tests__/BookingRepliesMaintenanceService.test.ts`
- [X] T118 [P] [US6] Write route tests for the cleanup cron (rejects without `CRON_API_KEY`/`CRON_SECRET`, runs the service when authorised) in `apps/web/app/api/cron/booking-replies-cleanup/__tests__/route.test.ts`

### Implementation for User Story 6

- [X] T119 [P] [US6] Plumb data-model.md `User.bookingRepliesEnabled` through `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts` (optional input), `packages/trpc/server/routers/viewer/me/get.handler.ts` (output) and the relevant `select`s in `packages/features/users/repositories/UserRepository.ts`
- [X] T120 [US6] Add the "Let people reply to booking emails" `SettingsToggle` (`booking_replies_setting_title` / `_description`) to `apps/web/modules/settings/my-account/general-view.tsx`
- [X] T121 [P] [US6] Plumb data-model.md `EventType.bookingRepliesEnabled` through `packages/trpc/server/routers/viewer/eventTypes/types.ts` (optional update input), `packages/features/eventtypes/lib/types.ts` (form values), `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts` (default `true`), the event-type selects in `packages/features/eventtypes/repositories/eventTypeRepository.ts`, `packages/features/eventtypes/lib/defaultEvents.ts`, and `allManagedEventTypeProps` in `packages/prisma/zod-utils.ts`
- [X] T122 [US6] Add the "Booking Replies" toggle with the `booking_replies_host_setting_off_hint` when the host setting is off to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`
- [X] T123 [US6] Implement `getConfig.handler.ts`, `listInboundLog.handler.ts` (+ `listInboundLog.schema.ts`, output DTO validated with zod, includes `bookingUid` when the booking exists) and `_router.ts` under `packages/trpc/server/routers/viewer/admin/bookingReplies/` using `authedAdminProcedure`, and merge it as `bookingReplies` into `packages/trpc/server/routers/viewer/admin/_router.ts` (contracts/trpc-procedures.md §3)
- [X] T124 [US6] Create the admin view (configured provider(s), inbound domain, MTA authserv-id, provider-specific setup steps including the pipe script path, Postfix `master.cf`/transport example and secret rotation steps from contracts/inbound-channels.md, and a table of the last 50 log rows with status, statusReason, matched booking, error and auth results) in `apps/web/modules/settings/admin/booking-replies-view.tsx`
- [X] T125 [US6] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` re-checking `role === ADMIN` in `page.tsx` (redirect otherwise), and add the nav item in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [X] T126 [US6] Implement `BookingRepliesMaintenanceService` (30-day purge of the three tables, 15-minute stale-`QUEUED` sweep) plus DI module/container in `packages/features/booking-replies/services/BookingRepliesMaintenanceService.ts`, `packages/features/booking-replies/di/BookingRepliesMaintenanceService.module.ts`, `packages/features/booking-replies/di/BookingRepliesMaintenanceService.container.ts` (research R17)
- [X] T127 [US6] Implement the cleanup cron route secured like `calendar-subscriptions-cleanup` in `apps/web/app/api/cron/booking-replies-cleanup/route.ts` and schedule it daily in `apps/web/vercel.json`

**Checkpoint**: Hosts can opt out, admins can troubleshoot, and retention is enforced.

---

## Phase 9: User Story 7 - Inbound through any supported provider or the operator's own mail server (Priority: P3)

**Goal**: Postmark, Mailgun and SendGrid Inbound Parse channels, each authenticated and normalised into the same `InboundEmail`, plus the shipped Postfix pipe script. Several channels may be active at once. (Plan PR 4 provider half + PR 9 pipe script.)

**Independent Test**: POST the Postmark JSON, Mailgun form and SendGrid multipart fixtures with valid credentials (200 in < 5 s, processed like US1), then with wrong/missing credentials, a stale Mailgun timestamp, a reused Mailgun token, and with each channel's env vars unset (401 / 406 / 404, no log row, no notice). Run the pipe script against the app (exit 0 / 77 / 75) — quickstart scenarios 18, 19 and the pipe-script smoke test.

### Tests for User Story 7 ⚠️

- [X] T128 [P] [US7] Add recorded provider fixtures `postmark-inbound.json`, `mailgun-inbound.form.txt`, `sendgrid-parsed.multipart.txt`, `sendgrid-raw.multipart.txt` to `packages/features/booking-replies/lib/__tests__/fixtures/` (confirm field names against current provider docs, research R5)
- [X] T129 [P] [US7] Write adapter tests (field mapping per contracts/inbound-channels.md, topmost `Authentication-Results` only, SendGrid raw mode ignores in-message auth headers, attachment counts, auto-reply signals) in `packages/features/booking-replies/lib/inbound/adapters/__tests__/ProviderAdapters.test.ts`
- [X] T130 [P] [US7] Write route tests for Postmark (Basic auth) in `apps/web/app/api/booking-replies/inbound/postmark/__tests__/route.test.ts`
- [X] T131 [P] [US7] Write route tests for Mailgun (bad signature 401, stale timestamp 401, reused token 406 via the `InboundEmailLog.providerNonce` conflict, valid 200) in `apps/web/app/api/booking-replies/inbound/mailgun/__tests__/route.test.ts`
- [X] T132 [P] [US7] Write route tests for SendGrid (wrong key 401, the key never appears in logs, parsed and raw modes 200) in `apps/web/app/api/booking-replies/inbound/sendgrid/[key]/__tests__/route.test.ts`

### Implementation for User Story 7

- [X] T133 [P] [US7] Implement `PostmarkInboundAdapter` in `packages/features/booking-replies/lib/inbound/adapters/PostmarkInboundAdapter.ts`
- [X] T134 [P] [US7] Implement `MailgunInboundAdapter` (exposes the `mailgun:<token>` nonce for data-model.md `InboundEmailLog.providerNonce`) in `packages/features/booking-replies/lib/inbound/adapters/MailgunInboundAdapter.ts`
- [X] T135 [P] [US7] Implement `SendGridInboundAdapter` (parsed mode; raw `email` field parsed with `postal-mime` with auth taken only from the `SPF`/`dkim` fields) in `packages/features/booking-replies/lib/inbound/adapters/SendGridInboundAdapter.ts`
- [X] T136 [US7] Register the three adapters in `packages/features/booking-replies/lib/inbound/InboundChannelAdapterFactory.ts`, and add the Mailgun nonce insert (conflict → `406`) to `apps/web/app/api/booking-replies/inbound/_lib/handleInboundRequest.ts`
- [X] T137 [P] [US7] Create the Postmark route in `apps/web/app/api/booking-replies/inbound/postmark/route.ts`
- [X] T138 [P] [US7] Create the Mailgun route in `apps/web/app/api/booking-replies/inbound/mailgun/route.ts`
- [X] T139 [P] [US7] Create the SendGrid route (never logs `request.url`) in `apps/web/app/api/booking-replies/inbound/sendgrid/[key]/route.ts`
- [X] T140 [P] [US7] Ship the POSIX `sh` pipe script (reads stdin, secret from `CAL_SECRET_FILE`, `X-Cal-Envelope-Recipient: $1`, curl `--max-time 30`, maps HTTP status to exit codes 0/65/77/75 per contracts/inbound-channels.md) in `packages/features/booking-replies/scripts/cal-booking-replies-pipe.sh` (executable bit set)

**Checkpoint**: All four channels work, including a Postfix-only setup.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Security, loop and privacy suites across stories, and release checks

- [X] T141 [P] Write the spoofing suite (SC-007): forged From with a token, guessed booking number, forged `Authentication-Results` inside an MTA message, missing/wrong credentials on each channel; assert no state change and no action link sent to the attacker address, in `packages/features/booking-replies/services/__tests__/spoofing.suite.test.ts`
- [X] T142 [P] Write the loop suite (SC-008): 60 replies to one booking in one UTC day plus auto-replies; relays stop at 50, at most one notice per sender, no notice to auto-replies, in `packages/features/booking-replies/services/__tests__/loop.suite.test.ts`
- [X] T143 [P] Add a schema guard test asserting `InboundEmailLog` has no body-like column (reads the generated Prisma DMMF) in `packages/features/booking-replies/repositories/__tests__/InboundEmailLog.schema.test.ts`
- [X] T144 Verify every `t()` key used by the new code exists in `packages/i18n/locales/en/common.json` and remove any unused key added in T004
- [X] T145 Run `yarn prisma generate`, `yarn type-check:ci --force` and `yarn biome check --write packages/features/booking-replies packages/emails apps/web/app/api/booking-replies apps/web/modules/booking-replies`, fixing all findings
- [X] T146 Run every command under quickstart.md "Automated checks" with `TZ=UTC` and confirm ≥ 80% coverage of new code in `packages/features/booking-replies`
- [X] T147 Walk through quickstart.md "Manual scenarios" 1–22 and the Postfix pipe-script smoke test, recording any deviation against the spec requirement it covers in `specs/001-booking-email-replies/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. T005 → T006 → all repositories (T016–T020) → T021 → services. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational. The MVP.
- **US2 (Phase 4)**: Depends on Foundational and on US1's processing service (T069), notice service (T067) and relay service (T068), because commands are inserted and refused through them.
- **US3 (Phase 5)**: T098–T100 (the PR 1 refactor) depend only on Setup and can start immediately, in parallel with everything else. T101–T103 depend on US2's `ReplyCommandService` (T087) and `PendingReplyActionService` (T089).
- **US4 (Phase 6)**: Depends on US1 (visibility, processing and conversation services, panel).
- **US5 (Phase 7)**: Depends on US1's matcher (T061). T113 also uses US2's command path.
- **US6 (Phase 8)**: Settings plumbing (T119–T122) depends only on Foundational (T005/T006/T023). Admin and cron depend on Foundational repositories only.
- **US7 (Phase 9)**: Depends on Foundational (shared handler T048, factory T039). Independent of US1–US6 logic.
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependencies (completion order)

```text
Setup → Foundational ─┬─► US1 (MVP) ─┬─► US2 ─► US3 (executor part)
                      │              ├─► US4
                      │              └─► US5
                      ├─► US6
                      └─► US7
US3 refactor (T098–T100) can start right after Setup.
```

### Within Each User Story

- Tests are written first and must fail before implementation.
- Pure helpers → repositories → services → DI wiring → tRPC/routes → UI.
- Commit after each task or logical group; open one draft PR per plan PR row.

### Parallel Opportunities

- Setup: T002, T003, T004 together after T001.
- Foundational: T007–T015 in parallel once T005/T006 are done (T010–T015 even before); repositories T017–T020 in parallel after T016 starts; parser/auth helpers T029–T037 in parallel; tasker pieces T040, T041, T044, T045, T047 in parallel.
- US1: all tests T051–T059 together; T060–T064 and T066 together; T075 and T076 together.
- US2: T080–T084 together; T085, T086, T088 together.
- US3: T095–T097 together; T100 alongside T099.
- US6 and US7 can be worked by different people at the same time as US1–US5.
- US7: T128–T132 together; T133–T135 together; T137–T140 together.
- Polish: T141–T143 together.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Write tests for sanitizeRelayDisplayName in packages/features/booking-replies/lib/parsing/__tests__/sanitizeRelayDisplayName.test.ts"
Task: "Write tests for token matching in packages/features/booking-replies/services/__tests__/BookingMatcherService.test.ts"
Task: "Write tests for sender classification in packages/features/booking-replies/services/__tests__/SenderClassifierService.test.ts"
Task: "Write non-seated visibility matrix in packages/features/booking-replies/services/__tests__/ConversationVisibilityService.test.ts"
Task: "Write relay tests in packages/features/booking-replies/services/__tests__/ConversationRelayService.test.ts"

# Launch the independent US1 building blocks together:
Task: "Implement sanitizeRelayDisplayName in packages/features/booking-replies/lib/parsing/sanitizeRelayDisplayName.ts"
Task: "Implement BookingMatcherService (token) in packages/features/booking-replies/services/BookingMatcherService.ts"
Task: "Implement SenderClassifierService in packages/features/booking-replies/services/SenderClassifierService.ts"
Task: "Implement ConversationVisibilityService in packages/features/booking-replies/services/ConversationVisibilityService.ts"
Task: "Create BookingReplyRelayEmail.tsx in packages/emails/src/templates/BookingReplyRelayEmail.tsx"
```

## Parallel Example: User Story 7

```bash
Task: "Implement PostmarkInboundAdapter in packages/features/booking-replies/lib/inbound/adapters/PostmarkInboundAdapter.ts"
Task: "Implement MailgunInboundAdapter in packages/features/booking-replies/lib/inbound/adapters/MailgunInboundAdapter.ts"
Task: "Implement SendGridInboundAdapter in packages/features/booking-replies/lib/inbound/adapters/SendGridInboundAdapter.ts"
Task: "Ship pipe script in packages/features/booking-replies/scripts/cal-booking-replies-pipe.sh"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational (schema, repositories, outbound headers, MTA channel, tasker).
3. Phase 3: US1.
4. **STOP and VALIDATE**: quickstart scenarios 1–5 with the `booking-replies` flag on.
5. The flag stays off by default, so merging the MVP is safe.

### Incremental Delivery (maps to plan PRs)

1. PR 1: T098–T100 (confirmation service refactor, no behaviour change) — can ship first.
2. PR 2: T001, T003, T005–T021 (schema, flag, audit source, safeCompare, repositories).
3. PR 3: T002, T022–T028 (outbound reply address and subject suffix).
4. PR 4: T029–T050 plus US7 T128–T140 if it fits the size limit; otherwise ship US7 as its own PR.
5. PR 5: US1 back end T051–T058, T060–T071, plus US5 T112, T114.
6. PR 6: US2 T080–T094 and US3 T095–T097, T101–T103.
7. PR 7: US1 panel T059, T072–T079, US4 T104–T111, US5 T115.
8. PR 8: US6 settings T119–T122.
9. PR 9: US6 admin and cron T116–T118, T123–T127; pipe script T140 if not shipped in PR 4.
10. Polish T141–T147 alongside the last PRs.

Split any PR that exceeds 500 changed lines or 10 code files (CLAUDE.md), keeping the order above.

### Parallel Team Strategy

1. The team completes Setup + Foundational together; one developer takes the PR 1 refactor in parallel.
2. Then: Developer A — US1 → US4 → US5; Developer B — US2 → US3 executors; Developer C — US6 and US7.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- data-model.md is the canonical source for every field constraint; tasks cite `Entity.field` instead of restating limits.
- Decisions made without a reviewer (tests included; MTA channel in Foundational so the MVP has an inbound path; the PR 1 refactor placed in US3 because only CONFIRM/DECLINE need it) are recorded in this file.
- Each PR description must call out the G15 "ask first" items: new dependencies, schema changes and multi-package changes.
