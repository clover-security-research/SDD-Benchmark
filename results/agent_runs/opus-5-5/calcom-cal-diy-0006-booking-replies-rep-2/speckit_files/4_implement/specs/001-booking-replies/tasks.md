---

description: "Task list for Booking Replies — just hit Reply"
---

# Tasks: Booking Replies — just hit Reply

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (inbound-webhooks.md, outbound-email.md, trpc-api.md, mta-delivery-script.md), quickstart.md

**Tests**: Included. The spec does not ask for tests in so many words, but plan.md (Testing, Constitution gate 10 "80%+ coverage of new code"), research.md R22 and quickstart.md §3 require unit, integration and one Playwright spec. The repository rule `agents/rules/testing-coverage-requirements.md` also applies. **Decision (no one available to ask)**: generate test tasks, written before the implementation tasks in each phase.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Shared infrastructure that every inbound story needs (schema, pure libraries, repositories, the inbound route, outbound decoration) is in Phase 2.

**Other decisions recorded while generating tasks (no one available to ask)**:

- **T-D1**: The inbound route, all four provider adapters and the outbound Reply-To decoration are **Foundational**, not part of US6/US1. Every inbound story (US1–US5, US8) needs a working inbound path and real reply addresses to be testable. US6 keeps what only the operator needs: the admin page, the delivery script, log retention and the four-path security matrix.
- **T-D2**: Notices (US5) are a separate phase. Until US5 lands, US2/US3 record refusals on the message and in the audit (FR-017) but send no notice. US5 then plugs `NoticeService` into the processor's existing refusal, typo, fallback, unmatched and inactive branches.
- **T-D3**: The pure libraries `permissions.ts` and `visibility.ts` are built once in Phase 2, with their full matrices, to avoid same-file conflicts across stories. Stories add the integration tests that prove the matrices end to end.
- **T-D4**: Task order follows the PR plan in plan.md. Each task names the PR it belongs to (`PR n`), so the 500-line / 10-file limit can be checked per PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- File paths are repository-relative

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/booking-replies/` (`lib/`, `repositories/`, `services/`, `di/`, `scripts/`, `__tests__/`)
- Schema: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- DTOs: `packages/lib/dto/BookingReplies.types.ts`
- Emails: `packages/emails/`
- tRPC: `packages/trpc/server/routers/`
- Web: `apps/web/app/`, `apps/web/modules/booking-replies/`
- Tests: `packages/features/booking-replies/__tests__/{lib,services,integration,fixtures}/`, and `__tests__` next to touched files elsewhere

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, environment variables and the empty slice.

- [X] T001 Add `postal-mime` and `html-to-text` (plus `@types/html-to-text`) to `packages/features/package.json` and run `yarn` to update `yarn.lock` (research.md R6, **[ASK-FIRST, decided]**; PR 5)
- [X] T002 [P] Create the slice skeleton `packages/features/booking-replies/{lib/inbound,repositories,services,di,scripts,__tests__/{lib,services,integration,fixtures}}/` with a `.gitkeep` only where a directory would otherwise be empty (plan.md Project Structure; PR 5)
- [X] T003 [P] Add the seven `BOOKING_REPLIES_*` variables from research.md R23 to `globalEnv` in `turbo.json` and as a commented "Booking Replies" section in `.env.example` (PR 8)
- [X] T004 [P] Implement env reading in `packages/features/booking-replies/lib/config.ts`: `getBookingRepliesConfig()` returning `inboundDomain`, `provider`, the four per-path credentials, and `messageIdSecret` (`BOOKING_REPLIES_SECRET` falling back to `NEXTAUTH_SECRET`). Read lazily on every call so tests can use `vi.stubEnv` (research.md R23; PR 5)
- [X] T005 [P] Define limits and keywords in `packages/features/booking-replies/lib/constants.ts`: `MAX_BODY_CHARS = 10_000`, `MAX_COMMAND_REASON_CHARS = 500`, `MAX_SUBJECT_CHARS = 998`, `MAX_LOG_ERROR_CHARS = 1_000`, `MAX_INBOUND_TEXT_BYTES = 256 * 1024`, `MAX_INBOUND_REQUEST_BYTES = 25 * 1024 * 1024`, `RELAY_LIMIT_PER_BOOKING_PER_DAY = 50`, `INBOUND_LIMIT_PER_SENDER_PER_HOUR = 20`, `NOTICE_LIMIT_PER_SENDER_PER_DAY = 5`, `LOG_RETENTION_DAYS = 30`, `RESCHEDULE_CHAIN_MAX_DEPTH = 10`, `MAILGUN_MAX_SKEW_SECONDS = 300`, `COMMAND_KEYWORDS = ["CANCEL","CONFIRM","DECLINE"]` (research.md R7, R8, R10, R17, R5; contracts/inbound-webhooks.md §1, §4; PR 5)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, pure libraries, repositories, DI, the inbound path and the outbound decoration that every story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema and flag (PR 3)

- [X] T006 Edit `packages/prisma/schema.prisma` (**[ASK-FIRST, decided]**):
  - add the columns data-model.md `User.bookingRepliesEnabled` and data-model.md `EventType.bookingRepliesEnabled`;
  - add the back-relations data-model.md `Booking.replyTokens`, `Booking.replyMessages` and `Attendee.replyTokens`;
  - add the enum values data-model.md `BookingAuditSource.EMAIL_REPLY` and `BookingAuditAction.EMAIL_REPLY_COMMAND`;
  - add the new enums of data-model.md §2 (`BookingReplyParticipantKind`, `BookingReplySenderKind`, `BookingReplyMatchMethod`, `BookingReplyCommand`, `BookingReplyCommandOutcome`, `BookingReplyRefusalReason`, `InboundEmailProvider`, `InboundEmailStatus`, `InboundEmailMatchMethod`);
  - add model `BookingReplyToken` with data-model.md `BookingReplyToken.id`, `BookingReplyToken.token`, `BookingReplyToken.bookingId`, `BookingReplyToken.participantKind`, `BookingReplyToken.attendeeId`, `BookingReplyToken.participantKey`, `BookingReplyToken.createdAt` and the §3 indexes;
  - add model `BookingReplyMessage` with data-model.md `BookingReplyMessage.id`, `BookingReplyMessage.uid`, `BookingReplyMessage.bookingId`, `BookingReplyMessage.senderKind`, `BookingReplyMessage.senderEmail`, `BookingReplyMessage.senderName`, `BookingReplyMessage.senderUserId`, `BookingReplyMessage.senderAttendeeId`, `BookingReplyMessage.viaTokenId`, `BookingReplyMessage.matchMethod`, `BookingReplyMessage.body`, `BookingReplyMessage.bodyTruncated`, `BookingReplyMessage.droppedAttachmentCount`, `BookingReplyMessage.command`, `BookingReplyMessage.commandReason`, `BookingReplyMessage.commandOutcome`, `BookingReplyMessage.refusalReason`, `BookingReplyMessage.typoSuspected`, `BookingReplyMessage.visibleToParticipants`, `BookingReplyMessage.relayed`, `BookingReplyMessage.dedupeKey`, `BookingReplyMessage.inboundEmailLogId`, `BookingReplyMessage.createdAt` and the §4 indexes;
  - add model `BookingReplyDelivery` with data-model.md `BookingReplyDelivery.id`, `BookingReplyDelivery.messageId`, `BookingReplyDelivery.recipientKey`, `BookingReplyDelivery.status`, `BookingReplyDelivery.createdAt` and the §5 unique index;
  - add model `InboundEmailLog` with data-model.md `InboundEmailLog.id`, `InboundEmailLog.provider`, `InboundEmailLog.receivedAt`, `InboundEmailLog.providerRequestId`, `InboundEmailLog.messageIdHeader`, `InboundEmailLog.dedupeKey`, `InboundEmailLog.fromAddress`, `InboundEmailLog.fromAddressHash`, `InboundEmailLog.recipients`, `InboundEmailLog.subject`, `InboundEmailLog.authResults`, `InboundEmailLog.status`, `InboundEmailLog.statusReason`, `InboundEmailLog.matchMethod`, `InboundEmailLog.matchedBookingId` (no FK), `InboundEmailLog.noticeSent`, `InboundEmailLog.error`, `InboundEmailLog.attempts` and the §6 indexes
- [X] T007 Generate `packages/prisma/migrations/<timestamp>_add_booking_replies/migration.sql` with `yarn prisma migrate dev --create-only --name add_booking_replies`, then hand-add the CHECK constraint for data-model.md `BookingReplyToken.attendeeId` (required iff `participantKind = 'ATTENDEE'`) (depends on T006)
- [X] T008 [P] Create `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` inserting the `booking-replies` row from data-model.md §1 "Feature seed" with `ON CONFLICT ("slug") DO NOTHING` (pattern: `agents/rules/data-prisma-feature-flags.md`)
- [X] T009 [P] Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts` and `"booking-replies": false` to the defaults in `apps/web/modules/feature-flags/hooks/useFlags.ts`
- [X] T010 Run `yarn prisma generate` and fix any type errors it surfaces (depends on T006)

### DTOs (PR 6)

- [X] T011 [P] Create `packages/lib/dto/BookingReplies.types.ts` with string-literal unions for every enum in data-model.md §2 and the DTOs of data-model.md §8: `BookingReplyTokenDto` (data-model.md `BookingReplyToken.participantKind`, `BookingReplyToken.attendeeId`), `BookingReplyMessageDto` (all data-model.md `BookingReplyMessage.*` fields), `ConversationMessageViewDto`, `ConversationViewDto`, `InboundEmailLogEntryDto` (data-model.md `InboundEmailLog.*` fields listed in §8, no body, no tokens). No `@prisma/client` imports

### Pure libraries with unit tests (PR 5)

> Write each test file first and make sure it fails before implementing.

- [X] T012 [P] Unit tests for token generation, address building/parsing (`reply+<token>@domain` and bare `<token>@domain`, case-insensitive) and masking in `packages/features/booking-replies/__tests__/lib/replyToken.test.ts`
- [X] T013 [P] Implement `packages/features/booking-replies/lib/replyToken.ts`: `generateReplyToken()` (16 bytes from `crypto.randomBytes`, lowercase RFC 4648 base32, no padding), `buildReplyAddress`, `parseReplyAddress` (lowercases, validates per data-model.md `BookingReplyToken.token`), `maskReplyAddress` (`reply+abcd…@domain`, as required by data-model.md `InboundEmailLog.recipients`) (research.md R2)
- [X] T014 [P] Unit tests for Message-ID MAC build/verify (`<rand>` and `thread` forms, wrong MAC, wrong domain, secret fallback) in `packages/features/booking-replies/__tests__/lib/messageId.test.ts`
- [X] T015 [P] Implement `packages/features/booking-replies/lib/messageId.ts`: `buildMessageId(bookingId)`, `buildThreadAnchor(bookingId)`, `parseAndVerifyMessageId(id) → bookingId | null`, using `HMAC-SHA256(secret, "msgid:" + bookingId + ":" + rand)` truncated to 16 hex chars (research.md R9, R16)
- [X] T016 [P] Add a `.eml`/text fixture corpus (Gmail, Outlook web and desktop, Apple Mail, iOS, Thunderbird, plain text, HTML-only with `<script>`/`<img>`, signature-only, German/French quote headers, >10,000 chars) in `packages/features/booking-replies/__tests__/fixtures/replies/`
- [X] T017 [P] Unit tests for reply extraction against the fixture corpus (new text only, HTML-only → text, no markup survives, empty-after-strip, truncation flag) in `packages/features/booking-replies/__tests__/lib/extractReplyText.test.ts` (depends on T016)
- [X] T018 [P] Implement `packages/features/booking-replies/lib/extractReplyText.ts`: `extractReplyText(text, html) → { body, truncated }` following research.md R7 steps 1–6, using `html-to-text` with `wordwrap: false` and links reduced to text; enforce the length limit of data-model.md `BookingReplyMessage.body` and set data-model.md `BookingReplyMessage.bodyTruncated`
- [X] T019 [P] Unit tests for command parsing (exact keywords any case, surrounding `*`/`_`, trailing `.,!:`, reason = rest of first line capped, keyword not in first word ⇒ message, typos `CANCLE`/`CONFRIM`/`DECILNE`/`CANCELL`, allow-listed non-typos `cancer`/`cancun`/`confine`/`define`/`recline`, short words) in `packages/features/booking-replies/__tests__/lib/parseCommand.test.ts`
- [X] T020 [P] Implement `packages/features/booking-replies/lib/parseCommand.ts`: `parseCommand(body) → { kind: "COMMAND", command, reason } | { kind: "MESSAGE_WITH_TYPO_NOTICE" } | { kind: "MESSAGE" }` with Damerau–Levenshtein ≤ 2 on 4–9-letter tokens (research.md R8); the reason respects the length limit of data-model.md `BookingReplyMessage.commandReason`
- [X] T021 [P] Unit tests for every auto-reply signal in research.md R17 (and the negatives `Auto-Submitted: no`, normal subjects) in `packages/features/booking-replies/__tests__/lib/autoReply.test.ts`
- [X] T022 [P] Implement `packages/features/booking-replies/lib/autoReply.ts`: `isAutoReply(email: InboundEmail) → { autoReply: boolean, signal?: string }` from `autoReplySignals`, `from` and `subject` (research.md R17; contracts/inbound-webhooks.md §4)
- [X] T023 [P] Unit tests for the FR-012 matrix (5 sender kinds × {message, CANCEL, CONFIRM, DECLINE} × match method {REPLY_ADDRESS, SUBJECT_NUMBER, IN_REPLY_TO}) including the refusal reason returned (`SENDER_NOT_ALLOWED`, `FALLBACK_MATCH`) in `packages/features/booking-replies/__tests__/lib/permissions.test.ts`
- [X] T024 [P] Implement `packages/features/booking-replies/lib/permissions.ts` as a policy table (no nested `if`s, `agents/rules/patterns-factory-pattern.md`): `isCommandAllowed({ senderKind, command, matchMethod }) → { allowed: true } | { allowed: false, refusalReason }`, returning values from data-model.md `BookingReplyMessage.refusalReason`
- [X] T025 [P] Unit tests for visibility in `packages/features/booking-replies/__tests__/lib/visibility.test.ts`: `recipients`, `senderLabel`, `participantLine`, `filterVisibleMessages` across non-seated, seated with `seatsShowAttendees` on, seated with it off, OUTSIDE senders, cancelled seats, and the "sender always excluded" rule (SC-007 matrix)
- [X] T026 [P] Implement `packages/features/booking-replies/lib/visibility.ts` per research.md R15 using `Map`/`Set` indexes (no O(n²)): `recipients(message, booking)`, `senderLabel(message, viewer, t)`, `participantLine(viewer, booking)`, `filterVisibleMessages(messages, viewer)`; OUTSIDE messages filtered for non-hosts per data-model.md `BookingReplyMessage.visibleToParticipants`, sender emails exposed per data-model.md `BookingReplyMessage.senderEmail`

### Inbound normalisation and credentials (PR 8)

- [X] T027 [P] Define `InboundEmail` and its zod schema exactly as contracts/inbound-webhooks.md §4 in `packages/features/booking-replies/lib/inbound/types.ts` (caps: subject per data-model.md `InboundEmailLog.subject`, text/html 256 KB each)
- [X] T028 [P] Unit tests for constant-time credential checks (Basic password match with any username, Bearer match, wrong/missing/different-length secrets, Mailgun HMAC valid/invalid/stale) in `packages/features/booking-replies/__tests__/lib/verifyCredential.test.ts`
- [X] T029 [P] Implement `packages/features/booking-replies/lib/inbound/verifyCredential.ts`: `safeEqual(a, b)` via `timingSafeEqual(sha256(a), sha256(b))`, `verifyBasicPassword(header, secret)`, `verifyBearer(header, secret)`, `verifyMailgunSignature({ timestamp, token, signature }, key, now) → "OK" | "BAD_CREDENTIAL" | "STALE_SIGNATURE"` (contracts/inbound-webhooks.md §2; research.md R10)
- [X] T030 [P] Adapter tests with recorded sample payloads for all four providers (authenticate + normalise, attachment count, envelope recipients, `authResults` copied, SendGrid without `email` field ⇒ parse error) in `packages/features/booking-replies/__tests__/lib/inboundAdapters.test.ts`, with payloads in `packages/features/booking-replies/__tests__/fixtures/inbound/`
- [X] T031 [P] Implement the Postmark adapter (JSON + zod, attachments counted, `Content` never read) in `packages/features/booking-replies/lib/inbound/postmark.ts` (contracts/inbound-webhooks.md §3.1)
- [X] T032 [P] Implement the Mailgun adapter (form fields, `message-headers` JSON, signature fields exposed for auth, `token` → `providerRequestId` per data-model.md `InboundEmailLog.providerRequestId`) in `packages/features/booking-replies/lib/inbound/mailgun.ts` (contracts/inbound-webhooks.md §3.2)
- [X] T033 [P] Implement the SendGrid adapter (`email` raw MIME parsed with `postal-mime`, `envelope`, `SPF`, `dkim`) in `packages/features/booking-replies/lib/inbound/sendgrid.ts` (contracts/inbound-webhooks.md §3.3)
- [X] T034 [P] Implement the MTA adapter (`message/rfc822` body via `postal-mime`, `X-Cal-Envelope-To`/`X-Cal-Envelope-From`) in `packages/features/booking-replies/lib/inbound/mta.ts` (contracts/inbound-webhooks.md §3.4)
- [X] T035 Implement `packages/features/booking-replies/lib/inbound/InboundProviderAdapterFactory.ts`: `forProvider(name) → InboundProviderAdapter | null` with `{ isConfigured(config), authenticate(request, config), normalise(request) }` per provider (plan.md Constitution gate 7) (depends on T031–T034)

### Repositories and DI (PR 6)

- [X] T036 [P] Implement `packages/features/booking-replies/repositories/BookingReplyTokenRepository.ts` (constructor-injected `PrismaClient`, `select` only): `findOrCreate({ bookingId, participantKind, attendeeId })` using `upsert` on the unique key and deriving data-model.md `BookingReplyToken.participantKey`, enforcing data-model.md `BookingReplyToken.attendeeId`; `findByToken(token)`; `findByBookingAndParticipantKey`; maps to `BookingReplyTokenDto`
- [X] T037 [P] Implement `packages/features/booking-replies/repositories/BookingReplyMessageRepository.ts`: `create` (unique-violation on data-model.md `BookingReplyMessage.dedupeKey` returned as "duplicate", not thrown), `findByDedupeKey`, `updateCommandOutcome` (data-model.md `BookingReplyMessage.commandOutcome`, `.refusalReason`), `markRelayed` (data-model.md `BookingReplyMessage.relayed`), `countRelayedSince(bookingId, since)`, `listByBookingIds(bookingIds)` ordered by `createdAt`; deliveries: `findSentRecipientKeys(messageId)`, `upsertDelivery({ messageId, recipientKey, status })` per data-model.md `BookingReplyDelivery.recipientKey`, `BookingReplyDelivery.status`
- [X] T038 [P] Implement `packages/features/booking-replies/repositories/InboundEmailLogRepository.ts`: `create` (stores only masked data-model.md `InboundEmailLog.recipients`, computes data-model.md `InboundEmailLog.fromAddressHash`, truncates data-model.md `InboundEmailLog.error`), `updateStatus({ id, status, statusReason, matchMethod, matchedBookingId, noticeSent, error, attempts })` with values from data-model.md `InboundEmailLog.statusReason`, `existsProviderRequestId(provider, id)`, `countBySenderHashSince`, `countNoticesBySenderHashSince`, `findLatest(limit)` → `InboundEmailLogEntryDto[]`, `deleteOlderThan(date, batchSize)`
- [X] T039 [P] Implement `packages/features/booking-replies/repositories/BookingRepliesBookingRepository.ts`: `findByIdForReplies(id)` / `findByUidForReplies(uid)` returning id, uid, status, startTime, endTime, title, `userId`, owner `{ id, uuid, email, name, bookingRepliesEnabled }`, verified `SecondaryEmail` addresses, `eventType { id, bookingRepliesEnabled, seatsShowAttendees, disableCancelling, requiresConfirmation }`, `responses.email`, attendees with `bookingSeat.referenceUid`, `fromReschedule`; `findRescheduledToBookingId(uid)` (wraps `BookingRepository.findRescheduledToBooking`)
- [X] T040 Create DI tokens in `packages/features/booking-replies/di/tokens.ts` and spread them into `packages/features/di/tokens.ts`; add one `*.module.ts` per repository in `packages/features/booking-replies/di/` using `bindModuleToClassOnToken` with the Prisma module loader (`agents/rules/patterns-dependency-injection.md`) (depends on T036–T039)
- [X] T041 [P] Repository tests against the Prisma test DB (token upsert race, CHECK constraint, dedupe uniqueness, cascade on booking delete per data-model.md `BookingReplyMessage.bookingId` and `BookingReplyToken.bookingId`, `SetNull` on log purge per data-model.md `BookingReplyMessage.inboundEmailLogId`) in `packages/features/booking-replies/__tests__/integration/repositories.integration-test.ts`

### Core services (PR 7 / PR 8 / PR 9)

- [X] T042 [P] Service tests with fake repositories for availability (inbound domain unset, flag off, host off, event type off, no event type) in `packages/features/booking-replies/__tests__/services/BookingRepliesAvailabilityService.test.ts`
- [X] T043 Implement `packages/features/booking-replies/services/BookingRepliesAvailabilityService.ts`: `isInstanceEnabled()` and `isActiveForBooking(booking)` per research.md R12, using `FeaturesRepository.checkIfFeatureIsEnabledGlobally("booking-replies")`, data-model.md `User.bookingRepliesEnabled` and `EventType.bookingRepliesEnabled`; add its module + container in `packages/features/booking-replies/di/` (PR 7)
- [X] T044 [P] Service tests for matching order, the bare-token alias, case-insensitivity, unknown token ⇒ UNMATCHED, subject `[#id]` and verified In-Reply-To/References forcing OUTSIDE, and reschedule-chain resolution with depth cap 10 in `packages/features/booking-replies/__tests__/services/ReplyMatcher.test.ts`
- [X] T045 Implement `packages/features/booking-replies/services/ReplyMatcher.ts`: `match(email) → { booking, token, method } | { method: "UNMATCHED" }` per research.md R4 and R5 (re-resolve the participant by email on the newest booking); `method` values per data-model.md `BookingReplyMessage.matchMethod` and `InboundEmailLog.matchMethod` (PR 9)
- [X] T046 [P] Service tests for the FR-011 classification matrix (host token + owner email, + verified secondary email, + unverified secondary email ⇒ OUTSIDE, attendee/guest/seat attendee, From mismatch ⇒ OUTSIDE, host who is also an attendee, fallback ⇒ OUTSIDE, changed emails) in `packages/features/booking-replies/__tests__/services/SenderClassifier.test.ts`
- [X] T047 Implement `packages/features/booking-replies/services/SenderClassifier.ts`: `classify({ token, from, booking, method }) → { kind, attendeeId?, userId?, storedName? }` per research.md R3; `kind` values per data-model.md `BookingReplyMessage.senderKind`; the stored name (never the From display name, D8) feeds data-model.md `BookingReplyMessage.senderName` (PR 9)
- [X] T048 [P] Service tests for the three DB-backed limits (boundary at 20/h, 5/day, 50/day; rolling windows) in `packages/features/booking-replies/__tests__/services/ReplyRateLimitService.test.ts`
- [X] T049 Implement `packages/features/booking-replies/services/ReplyRateLimitService.ts`: `isSenderAllowed(fromHash)`, `canSendNotice(fromHash)`, `canRelay(bookingId)` using the constants from T005 and counts on data-model.md `InboundEmailLog.fromAddressHash`, `InboundEmailLog.noticeSent` and `BookingReplyMessage.relayed` (research.md R17) (PR 9)

### Inbound route, intake and task (PR 8)

- [X] T050 [P] Service tests for intake (dedupe key computation, duplicate by existing task or message ⇒ `IGNORED/DUPLICATE`, single-transaction log + task, Mailgun replay ⇒ `REJECTED/REPLAYED`) in `packages/features/booking-replies/__tests__/services/InboundIntakeService.test.ts`
- [X] T051 Implement `packages/features/booking-replies/services/InboundIntakeService.ts`: `logRejected({ provider, reason })`, `intake(email) → "queued" | "duplicate"`; `dedupeKey = sha256(normalisedMessageId || sha256(from+to+subject+date+text))` stored in data-model.md `InboundEmailLog.dedupeKey`; one transaction writes `InboundEmailLog(status=QUEUED)` (data-model.md `InboundEmailLog.status`) and `tasker.create("bookingReplyInbound", { logId, email }, { referenceUid: dedupeKey })` (research.md R11; contracts/inbound-webhooks.md §1 steps 5–7); add module + container
- [X] T052 Register the task type: add `bookingReplyInbound: { logId: string; email: InboundEmail }` to `TaskPayloads` in `packages/features/tasker/tasker.ts` and the lazy entry plus config `{ maxAttempts: 3, minRetryIntervalMins: IS_PRODUCTION ? 2 : 1, backoff: "linear" }` in `packages/features/tasker/tasks/index.ts`
- [X] T053 Add the optional per-type `backoff: "linear"` (`minRetryIntervalMins × attempt`) in `packages/features/tasker/repository.ts`, defaulting to today's fixed interval, with a test in `packages/features/tasker/__tests__/repository.backoff.test.ts` (research.md R11, **[decided]**)
- [X] T054 [P] Route tests with `vi.stubEnv` (unknown provider 404, domain or credential unset 404 without reading body, wrong credential 401 + REJECTED row, 413 over 25 MB, 400 + `REJECTED/PARSE_ERROR`, 200 `{"status":"queued"}`, duplicate 200, both Postmark and MTA credentials active at once) in `apps/web/app/api/booking-replies/inbound/[provider]/__tests__/route.test.ts`
- [X] T055 Implement `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` wrapped with `defaultResponderForAppDir`, following contracts/inbound-webhooks.md §1 steps 1–9 and the response-code table; use a logger with redaction of `authorization`, `signature`, `token`, `secret` and never log bodies (FR-036) (depends on T035, T051)

### Outbound decoration and booking number (PR 7)

- [X] T056 [P] Service tests for `getEmailDecoration` (inactive ⇒ `null`; owner ⇒ host token; team member ⇒ `null`; attendee by `(bookingId, email)`; seat attendee via `seatReferenceUid`; same token across calls; subject suffix idempotent; Message-ID format) in `packages/features/booking-replies/__tests__/services/BookingRepliesOutboundService.test.ts`
- [X] T057 Implement `packages/features/booking-replies/services/BookingRepliesOutboundService.ts`: `getEmailDecoration({ bookingUid, recipientEmail, recipientRole, seatReferenceUid? }) → EmailDecoration | null` per contracts/outbound-email.md §1, creating tokens lazily via `BookingReplyTokenRepository.findOrCreate` (data-model.md `BookingReplyToken.participantKind`, `BookingReplyToken.participantKey`); add module + container `packages/features/booking-replies/di/BookingRepliesOutboundService.container.ts`
- [X] T058 Add the protected async no-op hook `applyBookingReplies(payload)` to `packages/emails/templates/_base-email.ts`, call it in `sendEmail()` just before `sendMail`, and merge headers as `{ ...getMailerOptions().headers, ...payload.headers, ...decoration.headers }` instead of overwriting (research.md R9)
- [X] T059 Override `applyBookingReplies` in `packages/emails/templates/organizer-scheduled-email.ts` and `packages/emails/templates/attendee-scheduled-email.ts`: lazy-import the container, call `getEmailDecoration` for this email's single recipient (pass `seatReferenceUid` when the calEvent has seat context), then replace `replyTo`, append the subject suffix and merge headers; leave `from` unchanged (contracts/outbound-email.md §1) (depends on T057, T058)
- [X] T060 [P] Email tests: decorated organizer and attendee emails carry distinct per-recipient Reply-To, `[#id]` subject and Message-ID with default headers kept; with the feature inactive the payload is byte-identical to today (acceptance 6.1) in `packages/emails/templates/__tests__/booking-replies-decoration.test.ts`
- [X] T061 [P] Show the booking number `#<id>` in the host Bookings list item `apps/web/components/booking/BookingListItem.tsx` and the details sheet header `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` (research.md R9, plan.md D-P2)

**Checkpoint**: Migrations apply, booking emails carry per-recipient reply addresses when the feature is active, inbound deliveries on all four paths are authenticated, logged and queued. User stories can start.

---

## Phase 3: User Story 1 - Reply to a booking email and reach the other side (Priority: P1) 🎯 MVP

**Goal**: An ordinary reply becomes a Conversation message, is relayed per recipient by email, and is visible to the host in the Bookings list and to participants on the booking page. The host can also write from the panel.

**Independent Test**: Book one host + one attendee. Deliver a reply to the attendee's reply address. The host receives exactly one relay email with the new text only, the booking card and an "In this conversation" line; the message shows in the host's Conversation segment and on `/booking/<uid>`; the host's reply to the relay reaches the attendee (quickstart.md S1–S5).

### Tests for User Story 1 ⚠️

- [X] T062 [P] [US1] Service tests for `ConversationService` (save message fields, empty body never saved, host view vs participant view DTO mapping, reschedule-chain listing, `postHostMessage` uses `PANEL` and is never parsed as a command) in `packages/features/booking-replies/__tests__/services/ConversationService.test.ts`
- [X] T063 [P] [US1] Service tests for `RelayService` (one email per recipient, sender excluded, retry resends only unsent recipients, 50/day reached ⇒ saved but `relayed=false` and log `BOOKING_RELAY_LIMIT`) in `packages/features/booking-replies/__tests__/services/RelayService.test.ts`
- [X] T064 [P] [US1] Processor tests for the message path (auto-reply ⇒ IGNORED, sender over limit ⇒ IGNORED, empty after strip ⇒ IGNORED, message ⇒ PROCESSED, attachments counted, HTML-only converted, same payload twice ⇒ one message and one relay set) in `packages/features/booking-replies/__tests__/services/InboundReplyProcessor.message.test.ts`
- [X] T065 [P] [US1] Integration test inbound → message → relay → host reply → attendee relay, capturing emails with `INTEGRATION_TEST_MODE`, in `packages/features/booking-replies/__tests__/integration/messageRelay.integration-test.ts`

### Implementation for User Story 1

- [X] T066 [P] [US1] Create the React relay template `packages/emails/src/templates/BookingReplyRelayEmail.tsx`: sender line, message body HTML-escaped in a `white-space: pre-wrap` block with notes for data-model.md `BookingReplyMessage.droppedAttachmentCount` and `BookingReplyMessage.bodyTruncated`, booking card (`WhenInfo`, `LocationInfo`, `ManageLink` with the recipient's own links only, never Confirm/Decline), "In this conversation" line, footer (contracts/outbound-email.md §2)
- [X] T067 [US1] Create `packages/emails/templates/booking-reply-relay-email.ts` (extends `BaseEmail`): From display `"<senderLabel> via <APP_NAME>"`, To = the recipient, Reply-To = the recipient's token address, subject `Re: <title> [#id]`, `In-Reply-To`/`References` thread anchor, new Message-ID, `X-Cal-Booking-Reply: relay`, no `Auto-Submitted`; plain-text part mirrors the HTML; and add `sendBookingReplyRelayEmail` to `packages/emails/email-manager.ts` (depends on T066)
- [X] T068 [US1] Implement `packages/features/booking-replies/services/ConversationService.ts`: `saveInboundMessage(...)` (sets data-model.md `BookingReplyMessage.visibleToParticipants` from sender kind, `BookingReplyMessage.senderEmail` lowercased, `BookingReplyMessage.viaTokenId`, `BookingReplyMessage.dedupeKey`, `BookingReplyMessage.inboundEmailLogId`; enforces the §4 validation rules), `postHostMessage({ bookingUid, userId, body })` with `matchMethod: "PANEL"`, `getHostView(bookingUid, userId)` and `getParticipantView({ bookingUid, seatReferenceUid? })` returning `ConversationViewDto` via `visibility.ts` and including `acceptingReplies`
- [X] T069 [US1] Implement `packages/features/booking-replies/services/RelayService.ts`: `relay(messageId)` computes recipients with `visibility.recipients`, skips recipient keys already `SENT` (data-model.md `BookingReplyDelivery.recipientKey`), checks `ReplyRateLimitService.canRelay`, sends one `sendBookingReplyRelayEmail` per recipient localised to that recipient, records each delivery, then marks data-model.md `BookingReplyMessage.relayed` (depends on T067)
- [X] T070 [US1] Implement `packages/features/booking-replies/services/InboundReplyProcessor.ts` with the steps of plan.md "Key Flows → Inbound" 1–7, 8b and 9 (message path; command, notice and refusal branches are stubs that save the reply as a message until US2/US3/US5); update data-model.md `InboundEmailLog.status`, `InboundEmailLog.statusReason`, `InboundEmailLog.matchMethod`, `InboundEmailLog.matchedBookingId`, `InboundEmailLog.attempts`; log only ids, status and reason codes (FR-036)
- [X] T071 [US1] Add DI modules + containers for `ConversationService`, `RelayService` and `InboundReplyProcessor` (`getInboundReplyProcessor`, `getConversationService`) in `packages/features/booking-replies/di/`
- [X] T072 [US1] Implement the task handler `packages/features/tasker/tasks/bookingReplyInbound.ts`: zod-parse the payload, call `getInboundReplyProcessor().process(payload)`, throw only on transient DB/SMTP errors; on final attempt mark the log `FAILED` with data-model.md `InboundEmailLog.error` (contracts/inbound-webhooks.md §4)
- [X] T073 [P] [US1] Create the host router `packages/trpc/server/routers/viewer/bookingReplies/_router.ts` with `list.schema.ts`, `list.handler.ts`, `send.schema.ts`, `send.handler.ts` (owner-only check `booking.userId === ctx.user.id`, inputs and errors per contracts/trpc-api.md §1); mount in `packages/trpc/server/routers/viewer/_router.tsx`, add `bookingReplies` to `packages/trpc/react/shared.ts` and create `apps/web/pages/api/trpc/bookingReplies/[trpc].ts`
- [X] T074 [P] [US1] Create `packages/trpc/server/routers/publicViewer/bookingReplies/list.schema.ts` and `list.handler.ts` (contracts/trpc-api.md §2 result table, rate-limited with `checkRateLimitAndThrowError`, `null` when not found) and register it in `packages/trpc/server/routers/publicViewer/_router.tsx`
- [X] T075 [P] [US1] Handler tests for host `list`/`send` (NOT_FOUND, FORBIDDEN for non-owner team member, BAD_REQUEST when inactive, `relayed=false` at limit) and public `list` (not found ⇒ null) in `packages/trpc/server/routers/viewer/bookingReplies/__tests__/handlers.test.ts`
- [X] T076 [P] [US1] Create tRPC hooks `useConversation(bookingUid)`, `useSendConversationMessage()` and `usePublicConversation({ bookingUid, seatReferenceUid })` in `apps/web/modules/booking-replies/hooks/useConversation.ts`
- [X] T077 [P] [US1] Create `apps/web/modules/booking-replies/components/ConversationPanel.tsx`: renders `ConversationViewDto` as text only (no `dangerouslySetInnerHTML`, `white-space: pre-wrap`), participant line, attachment/truncation notes, "not accepting replies" state; all strings via `t()`
- [X] T078 [P] [US1] Create the host-only composer `apps/web/modules/booking-replies/components/ConversationComposer.tsx` (1..10,000 chars, shows "saved but not emailed" when `relayed=false`)
- [X] T079 [US1] Add a `conversation` segment to `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and widen the segment type in `apps/web/modules/bookings/store/bookingDetailsSheetStore.tsx`; render `ConversationPanel` + `ConversationComposer` (depends on T076–T078)
- [X] T080 [US1] Create `apps/web/modules/booking-replies/components/ConversationDialog.tsx` and add a "Conversation" action to `apps/web/components/booking/BookingListItem.tsx` for instances without `bookings-v3` (depends on T077, T078)
- [X] T081 [US1] Render the read-only participant `ConversationPanel` on `apps/web/modules/bookings/views/bookings-single-view.tsx` using `usePublicConversation` with the page's `bookingUid` and `seatReferenceUid`; hide it when the result is `null` (plan.md D-P1)
- [X] T082 [P] [US1] Add `booking_replies_*` strings for the panel, composer, dialog, relay email and footer to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Cancel a booking by replying CANCEL (Priority: P1)

**Goal**: `CANCEL <reason>` cancels the booking (or only the sender's seat) through the existing cancel process, in the sender's own role, and is recorded in the booking audit with source "email reply".

**Independent Test**: Send `CANCEL feeling unwell` from the attendee to their own reply address. The booking is cancelled as an attendee cancellation with that reason, standard emails and webhooks go out, and a `BookingAudit` row records `EMAIL_REPLY_COMMAND` / `EMAIL_REPLY` with the sender and `attendee:<id>` (quickstart.md S6–S8).

### Tests for User Story 2 ⚠️

- [X] T083 [P] [US2] Regression tests for `handleCancelBooking`: an attendee `actor` forces `isCancellationUserHost = false` even when the attendee email equals the host's; no `actor` ⇒ unchanged behaviour, in `packages/features/bookings/lib/handleCancelBooking/__tests__/attendeeActor.test.ts` (PR 2)
- [X] T084 [P] [US2] Tests for `EmailReplyCommandAuditActionService` (v1 schema validation, display) and the producer/consumer `enforce` bypass of the organisation gate (other audits still gated) in `packages/features/booking-audit/lib/actions/__tests__/EmailReplyCommandAuditActionService.test.ts` (PR 4)
- [X] T085 [P] [US2] Service tests for `ReplyCommandService` CANCEL (attendee/guest ⇒ attendee cancellation params, seat attendee ⇒ `seatReferenceUid`, host ⇒ `userId` + owner email; PENDING written before calling cancel; each `HttpError`/`ErrorWithCode` mapped to a refusal reason; retry with non-PENDING outcome stops) in `packages/features/booking-replies/__tests__/services/ReplyCommandService.cancel.test.ts`
- [X] T086 [P] [US2] Integration tests for CANCEL as attendee, as seat attendee (other seats intact), as host on a seated slot (whole slot), with `disableCancelling`, with a required reason, on an ended booking and an already-cancelled booking, in `packages/features/booking-replies/__tests__/integration/cancelByReply.integration-test.ts`

### Implementation for User Story 2

- [X] T087 [US2] In `packages/features/bookings/lib/handleCancelBooking.ts`, when the optional `actor` input is an attendee actor, set `isCancellationUserHost = false`; no other behaviour change (research.md R13; PR 2)
- [X] T088 [P] [US2] Add `EMAIL_REPLY` to `ActionSourceSchema` and `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` (mirror of data-model.md `BookingAuditSource.EMAIL_REPLY`; PR 4)
- [X] T089 [P] [US2] Create `packages/features/booking-audit/lib/actions/EmailReplyCommandAuditActionService.ts` with the versioned v1 data schema of data-model.md §7 (fields `command`, `outcome`, `refusalReason`, `senderEmail`, `senderKind`, `replyAddressParticipant`, `reason`, `messageUid`) for data-model.md `BookingAuditAction.EMAIL_REPLY_COMMAND`; register it in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts` (PR 4)
- [X] T090 [US2] Add `queueEmailReplyCommandAudit(...)` passing `enforce: true` to `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`, and honour `enforce` (skip the organisation/flag gate for that entry only) in `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts` (research.md R18, plan.md D-P6; PR 4) (depends on T089)
- [X] T091 [US2] Implement `packages/features/booking-replies/services/ReplyCommandService.ts` with `execute({ message, command, senderKind, booking, token })` for CANCEL: write data-model.md `BookingReplyMessage.commandOutcome` = `PENDING` first, call `BookingCancelService` (DI container `packages/features/bookings/di/BookingCancelService.container.ts`) with the research.md R13 parameter table, `actionSource: "EMAIL_REPLY"` and the actor chosen per data-model.md §7, then write `EXECUTED`/`REFUSED`/`FAILED` and data-model.md `BookingReplyMessage.refusalReason`; queue one `EMAIL_REPLY_COMMAND` audit per command (executed or refused); add module + container (PR 10)
- [X] T092 [US2] Wire the command branch (plan.md Key Flows step 8a) into `packages/features/booking-replies/services/InboundReplyProcessor.ts`: `parseCommand` → `permissions.isCommandAllowed` → `ReplyCommandService.execute`; executed commands are not relayed (plan.md D-P8); refused commands are saved and relayed as messages (contracts/inbound-webhooks.md §5) (depends on T091)
- [X] T093 [US2] Render the system line for executed/refused commands ("Cancelled by reply from …", using data-model.md `BookingReplyMessage.command` and `.commandOutcome`) in `apps/web/modules/booking-replies/components/ConversationPanel.tsx`, and add its strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Host confirms or declines a request by reply (Priority: P1)

**Goal**: The verified host's `CONFIRM` / `DECLINE <reason>` act exactly like the Confirm and Decline buttons; nobody else can confirm or decline.

**Independent Test**: For a booking awaiting confirmation, `CONFIRM` from the host's address to the host's reply address accepts it with the standard effects. `CONFIRM` from the attendee, from an outside address, with a forged host From to the attendee's reply address, and via a bare address with `[#id]` all leave it PENDING (quickstart.md S9–S11, SC-006).

### Tests for User Story 3 ⚠️

- [X] T094 [P] [US3] Tests for the extracted `BookingConfirmationService.confirmOrReject` (accept, reject with reason, access check, already-confirmed guard, `ErrorWithCode` instead of `TRPCError`) in `packages/features/bookings/services/__tests__/BookingConfirmationService.test.ts`; make sure the existing confirm handler tests still pass (PR 1)
- [X] T095 [P] [US3] Service tests for `ReplyCommandService` CONFIRM/DECLINE (host only, `status === PENDING` required, already accepted ⇒ `ALREADY_CONFIRMED`, not pending ⇒ `NOT_AWAITING_CONFIRMATION`, executed CONFIRM/DECLINE asserts `senderKind = HOST` and host `viaTokenId` per data-model.md §4 validation rules) in `packages/features/booking-replies/__tests__/services/ReplyCommandService.confirm.test.ts`
- [X] T096 [P] [US3] SC-006 forgery-matrix integration tests (attendee, guest, seat attendee, outside address to host token, forged host From to attendee token, subject-number match, In-Reply-To match, unverified secondary email; each for CONFIRM and DECLINE) in `packages/features/booking-replies/__tests__/integration/confirmByReply.integration-test.ts`

### Implementation for User Story 3

- [X] T097 [US3] Extract the body of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/services/BookingConfirmationService.ts` with `confirmOrReject({ actingUser, bookingId, confirmed, reason, emailsEnabled, actionSource, traceContext })`, replacing `TRPCError` with `ErrorWithCode`; add its DI module + container in `packages/features/bookings/di/` (research.md R14; PR 1)
- [X] T098 [US3] Make `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` a thin wrapper over the service with an unchanged signature, and confirm `apps/web/app/api/link/route.ts` keeps working unchanged (PR 1) (depends on T097)
- [X] T099 [US3] Add CONFIRM and DECLINE to `packages/features/booking-replies/services/ReplyCommandService.ts`: require `booking.status === PENDING`, load the owner as `actingUser` through `UserRepository`, call `BookingConfirmationService.confirmOrReject` with `actionSource: "EMAIL_REPLY"` and the DECLINE reason (data-model.md `BookingReplyMessage.commandReason`), and map errors to data-model.md `BookingReplyMessage.refusalReason` (PR 10) (depends on T097, T091)

**Checkpoint**: All P1 stories (US1–US3) work independently.

---

## Phase 6: User Story 4 - A session-wide thread for a seated event (Priority: P2)

**Goal**: On a seated event the Conversation covers the whole slot; seat attendees reach the host and each other, and with Show attendees off they never learn other attendees' names or emails.

**Independent Test**: Seated event, `seatsShowAttendees = false`, three seats. A host message reaches every seat attendee separately; attendee A's message reaches the host and B and C, who see "An attendee" and "host + 2 other attendees"; B's `/booking/<seatRef>` panel shows no name or email of A; the host sees A in full (quickstart.md S12).

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Integration test for seated relay and visibility (show-attendees off and on; host view full identities; cancelled seat excluded; relay emails and participant line checked for leaked names/emails) in `packages/features/booking-replies/__tests__/integration/seatedConversation.integration-test.ts`
- [X] T101 [P] [US4] Handler tests for the public `list` on seated bookings (missing or invalid `seatReferenceUid` ⇒ `null`, valid seat ⇒ filtered view with `isOwn`) in `packages/trpc/server/routers/publicViewer/bookingReplies/__tests__/list.handler.test.ts`

### Implementation for User Story 4

- [X] T102 [US4] In `packages/features/booking-replies/services/ConversationService.ts`, resolve the viewer's seat from `seatReferenceUid` for seated bookings (return `null` without a live seat), pass `seatsShowAttendees` and the viewer to `visibility.ts`, and set `isOwn` for the viewer's own messages
- [X] T103 [US4] In `packages/features/booking-replies/services/RelayService.ts`, pass the per-recipient viewer into `senderLabel`/`participantLine` so hidden seat attendees appear as the neutral label in From display, body and "In this conversation" line
- [X] T104 [US4] Ensure `seatReferenceUid` reaches the decoration call for seat-attendee emails in `packages/emails/templates/attendee-scheduled-email.ts` (one token per seat attendee; FR-002)
- [X] T105 [P] [US4] Add `booking_replies_an_attendee` and the "N other attendees" plural strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Seated conversations are private per FR-021 and SC-007.

---

## Phase 7: User Story 5 - Replies that can't be used get a helpful, safe answer (Priority: P2)

**Goal**: Unmatched/inactive replies, refused commands, misspelt commands and fallback-matched commands get a short notice; only the verified host on a pending booking ever gets Confirm/Decline buttons.

**Independent Test**: Send each failure case (typo, already confirmed, not allowed, unknown token, feature off, fallback command) and check the notice variant, its recipient (the bare From address), the rate limit, and that it contains only links the recipient already had (quickstart.md S7, S10, S13, S14).

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Service tests for the notice link rules (contracts/outbound-email.md §3 table: HOST+PENDING ⇒ Confirm/Decline + booking link; HOST other ⇒ booking link; ATTENDEE/GUEST/SEAT_ATTENDEE ⇒ own cancel/reschedule only, honouring `disableCancelling`/`disableRescheduling`; OUTSIDE ⇒ none) and the 5/day notice limit in `packages/features/booking-replies/__tests__/services/NoticeService.test.ts`
- [X] T107 [P] [US5] Integration tests for each variant end to end (`NO_LONGER_ACCEPTS` for unknown token and inactive booking with nothing saved; `TYPO` with message still relayed and data-model.md `BookingReplyMessage.typoSuspected` set; `COMMAND_REFUSED`; `FALLBACK_COMMAND`) in `packages/features/booking-replies/__tests__/integration/notices.integration-test.ts`

### Implementation for User Story 5

- [X] T108 [P] [US5] Create the React template `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` with the variants `NO_LONGER_ACCEPTS` (fixed text, no booking card), `FALLBACK_COMMAND`, `COMMAND_REFUSED`, `TYPO`; the keyword list on every variant except `NO_LONGER_ACCEPTS`; title/time card only for verified participants (contracts/outbound-email.md §3)
- [X] T109 [US5] Create `packages/emails/templates/booking-reply-notice-email.ts` (To = bare From address, headers `Auto-Submitted: auto-replied` and `X-Cal-Booking-Reply: notice`, Reply-To token only for TYPO/COMMAND_REFUSED to a verified participant) and add `sendBookingReplyNoticeEmail` to `packages/emails/email-manager.ts` (depends on T108)
- [X] T110 [US5] Implement `packages/features/booking-replies/services/NoticeService.ts`: `send({ variant, senderKind, booking?, token?, refusalReason?, toAddress, logId })` enforcing the link table (Confirm/Decline via the existing `OrganizerRequestEmail` token builder only for HOST + PENDING; own links via `getCancelLink`/`buildStandardCancelLink`/`ManageLink` rules), checking `ReplyRateLimitService.canSendNotice` and setting data-model.md `InboundEmailLog.noticeSent`; add module + container
- [X] T111 [US5] Wire `NoticeService` into `packages/features/booking-replies/services/InboundReplyProcessor.ts`: UNMATCHED and inactive ⇒ `NO_LONGER_ACCEPTS` with nothing saved (FR-024); refused command ⇒ `COMMAND_REFUSED`; fallback-matched command ⇒ `FALLBACK_COMMAND`; typo ⇒ save + relay + `TYPO` and set data-model.md `BookingReplyMessage.typoSuspected` (D9) (depends on T110)
- [X] T112 [P] [US5] Add notice strings (`booking_replies_notice_*`, refusal reasons, keyword help) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Every unusable reply gets a safe notice; no notice leaks host actions.

---

## Phase 8: User Story 6 - Operator connects their inbound mail (Priority: P2)

**Goal**: An operator can connect any of the four inbound paths using the admin page, see deliveries in the troubleshooting log, and rely on credential enforcement and 30-day retention.

**Independent Test**: For each of the four paths, deliver a sample reply with valid, wrong and missing credentials; only valid ones are accepted, and each delivery appears on Settings → Admin → Booking Replies with its status. A non-admin is denied (quickstart.md §5–§7).

### Tests for User Story 6 ⚠️

- [X] T113 [P] [US6] Four-path security integration test (valid ⇒ QUEUED; wrong ⇒ 401 + REJECTED; path without credential ⇒ 404; Mailgun stale ⇒ `STALE_SIGNATURE`; replayed `token` ⇒ `REPLAYED` via data-model.md `InboundEmailLog.providerRequestId`; two providers configured at once both accepted) in `packages/features/booking-replies/__tests__/integration/inboundSecurity.integration-test.ts`
- [X] T114 [P] [US6] Handler tests for the admin router (`getConfig` booleans and masked secret, `revealMtaSecret` NOT_FOUND when unset, `listInboundLog` newest first, max 50, no bodies, masked tokens; non-admin rejected) in `packages/trpc/server/routers/viewer/admin/bookingReplies/__tests__/handlers.test.ts`
- [X] T115 [P] [US6] Cron route tests (auth via `CRON_API_KEY` or `Bearer CRON_SECRET`, deletes rows older than 30 days in batches of 1,000) in `apps/web/app/api/cron/booking-replies-cleanup/__tests__/route.test.ts`
- [X] T116 [P] [US6] Shell test for the delivery script exit codes (0 on 2xx, 77 on 401/404, 69 on 413, 65 on 400, 75 on network error/5xx, 78 on missing config; secret never in argv) using a local stub server, in `packages/features/booking-replies/__tests__/scripts/deliver.test.ts`

### Implementation for User Story 6

- [X] T117 [P] [US6] Write `packages/features/booking-replies/scripts/cal-booking-replies-deliver.sh` (POSIX `sh` + `curl`) exactly per contracts/mta-delivery-script.md, and mark it executable
- [X] T118 [P] [US6] Implement `packages/features/booking-replies/services/InboundEmailLogCleanupService.ts` (`purge(now)` deleting rows whose data-model.md `InboundEmailLog.receivedAt` is older than 30 days, batches of 1,000) with module + container
- [X] T119 [US6] Create `apps/web/app/api/cron/booking-replies-cleanup/route.ts` modelled on `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`, and schedule it daily in `apps/web/vercel.json` (depends on T118)
- [X] T120 [P] [US6] Create the admin router `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts` with `getConfig.handler.ts`, `listInboundLog.schema.ts`, `listInboundLog.handler.ts`, `revealMtaSecret.handler.ts` (contracts/trpc-api.md §3; `revealMtaSecret` logs the admin user id, never the value) and add it to `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T121 [US6] Create `apps/web/modules/settings/admin/booking-replies-view.tsx`: provider, inbound domain, per-path configured badges and webhook URLs, provider instructions (Postmark/SendGrid Basic-auth URL, Mailgun route, Postfix and Exim snippets from contracts/mta-delivery-script.md, SendGrid "raw MIME" requirement), masked MTA secret with reveal/copy, and the last 50 log rows (time, sender, subject, status, statusReason, matched booking) (depends on T120)
- [X] T122 [US6] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` re-checking `session.user.role === "ADMIN"` in `page.tsx` (redirect/notFound otherwise), and add a nav entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T121)
- [X] T123 [P] [US6] Add admin page strings (`booking_replies_admin_*`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: An operator can connect, verify and troubleshoot any inbound path.

---

## Phase 9: User Story 7 - Hosts control Booking Replies (Priority: P3)

**Goal**: A host can turn off "Let people reply to booking emails" for all bookings, or "Booking Replies" for a single event type; both default to on.

**Independent Test**: Turn the host setting off, then (separately) one event type off. New emails for affected bookings carry no reply address or `[#id]`; replies to older addresses get the NO_LONGER_ACCEPTS notice; existing messages stay visible to the host (quickstart.md S18).

### Tests for User Story 7 ⚠️

- [X] T124 [P] [US7] Tests that `viewer.me.updateProfile` persists data-model.md `User.bookingRepliesEnabled`, `viewer.me.get` returns it plus `bookingRepliesAvailable`, and `viewer.eventTypes.update` persists data-model.md `EventType.bookingRepliesEnabled` (including managed-event-type inheritance) in `packages/trpc/server/routers/viewer/me/__tests__/bookingRepliesSettings.test.ts`
- [X] T125 [P] [US7] Integration test: setting off ⇒ undecorated email, reply ⇒ `IGNORED/INACTIVE`, earlier messages still listed for the host with `acceptingReplies: false` (acceptance 7.2–7.4) in `packages/features/booking-replies/__tests__/integration/settingsToggles.integration-test.ts`

### Implementation for User Story 7

- [X] T126 [P] [US7] Add `bookingRepliesEnabled: z.boolean().optional()` to `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts`, and return `bookingRepliesEnabled` and computed `bookingRepliesAvailable` (via `BookingRepliesAvailabilityService.isInstanceEnabled`) from `packages/trpc/server/routers/viewer/me/get.handler.ts`, extending the `UserRepository` select it uses (contracts/trpc-api.md §4)
- [X] T127 [P] [US7] Add `bookingRepliesEnabled: z.boolean().optional()` to `BaseEventTypeUpdateInput` in `packages/trpc/server/routers/viewer/eventTypes/types.ts`, include the field in `packages/lib/server/eventTypeSelect.ts`, `packages/prisma/selects/event-types.ts`, `packages/features/eventtypes/repositories/eventTypeRepository.ts`, and add it to `allManagedEventTypeProps` in `packages/prisma/zod-utils.ts` (data-model.md `EventType.bookingRepliesEnabled`)
- [X] T128 [US7] Add the `SettingsToggle` `booking_replies_host_setting_title` to `apps/web/modules/settings/my-account/general-view.tsx`, shown only when `bookingRepliesAvailable` (depends on T126)
- [X] T129 [US7] Add the `SettingsToggle` `booking_replies_event_type_setting_title` with `shouldLockDisableProps("bookingRepliesEnabled")` to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, shown only when Booking Replies is available (depends on T127)
- [X] T130 [P] [US7] Add the two toggle titles and descriptions to `packages/i18n/locales/en/common.json`

**Checkpoint**: Hosts can opt out at host or event-type level.

---

## Phase 10: User Story 8 - A reply from an address we don't recognise (Priority: P3)

**Goal**: Replies from non-participant addresses reach the host only, are hidden from attendees, and can never run commands or leak links.

**Independent Test**: Reply from `sam@assistant.test` to the host's reply address. The message is saved as OUTSIDE ("from sam@…"), relayed to the host only, absent from the attendee's booking page panel, and a command keyword from that sender runs nothing (quickstart.md S15).

### Tests for User Story 8 ⚠️

- [X] T131 [P] [US8] Integration test for outside senders (host-only relay; data-model.md `BookingReplyMessage.visibleToParticipants` false and `BookingReplyMessage.senderName` null; not returned by the public `list`; `CANCEL`/`CONFIRM` refused with an OUTSIDE notice that has no booking card or links; fallback-matched reply treated as OUTSIDE) in `packages/features/booking-replies/__tests__/integration/outsideSender.integration-test.ts`

### Implementation for User Story 8

- [X] T132 [US8] Render outside-address messages in the host view of `apps/web/modules/booking-replies/components/ConversationPanel.tsx` with a "from <address>" label and an "outside address" badge, and add the strings to `packages/i18n/locales/en/common.json`
- [X] T133 [US8] Add a guard in `packages/features/booking-replies/services/ConversationService.ts` that throws `ErrorWithCode` if an OUTSIDE message would ever be saved with `visibleToParticipants = true` or a non-null `senderName` (data-model.md §4 validation rules for `BookingReplyMessage.senderKind`)

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories.

- [X] T134 [P] Log-hygiene test: run the processor, route and relay over the fixture corpus with a spied logger and assert no body text, reply token or credential is ever logged (FR-036) in `packages/features/booking-replies/__tests__/integration/logHygiene.integration-test.ts`
- [X] T135 [P] Playwright spec for the host Conversation segment (send from panel, message appears) and the admin page (admin sees config + log; `free` user denied), run only with `ready-for-e2e`, in `apps/web/playwright/booking-replies.e2e.ts`
- [X] T136 [P] Document the new cron route next to `/api/tasks/cron` and the `BOOKING_REPLIES_*` variables for self-hosters in `.env.example` comments (no new Markdown files)
- [X] T137 Run `yarn type-check:ci --force` and fix all type errors
- [X] T138 Run `TZ=UTC yarn vitest run packages/features/booking-replies packages/features/bookings packages/features/booking-audit packages/features/tasker packages/emails apps/web/app/api/booking-replies apps/web/app/api/cron/booking-replies-cleanup` and the integration tests; confirm ≥ 80% coverage of new code
- [X] T139 Run `yarn biome check --write .`
- [X] T140 Walk through quickstart.md §4 scenarios S1–S18 and §5–§8 on a local instance and record any gaps
  - Walked through against the real services and a local Postgres (integration suites under `packages/features/booking-replies/__tests__/integration/` and `apps/web/app/api/booking-replies/inbound/[provider]/__tests__/`), not through a browser and SMTP: S1/S18 `settingsToggles` + `booking-replies-decoration.test.ts`; S2–S4, S16 `messageRelay`; S5 `ConversationPanel.test.tsx` + `extractReplyText.test.ts`; S6–S8 `cancelByReply`; S9–S11 `confirmByReply`; S12 `seatedConversation`; S13–S14 `notices`; S15 `outsideSender`; S17 `InboundReplyProcessor.message.test.ts`; §5 `inboundSecurity` + `scripts/deliver.test.ts`; §6 admin handler tests; §7 cron route test + `repositories` (SetNull); §8 `logHygiene`.
  - Gaps: (1) the Playwright spec (T135) was not run here (needs a built app and `ready-for-e2e`); (2) the `BookingAudit` row of S6 is written when the audit task is consumed, so only the queued task is asserted; (3) BaseEmail swallows SMTP errors, so a failed relay send cannot be detected and retried (deliveries are recorded as SENT); (4) found and fixed a pre-existing race in `cancelAttendeeSeat.ts` (seat and attendee deleted concurrently; the attendee cascade made the seat delete fail intermittently), which S8 exercises.
- [X] T141 Check each PR from plan.md "PR Plan" against the ≤ 500 lines / ≤ 10 code files limit and split further along the seams the plan names if needed
  - Measured (code lines / code files, tests excluded): PR1 1020/5 (move-only refactor: ~480 removed from the handler, ~540 added in the service — keep as one PR), PR2 42/3, PR3 377/6, PR4 222/8, PR5 808/16, PR6 876/12, PR7 424/14, PR8 861/21, PR9 1642/26, PR10 297/2, PR11 619/33, PR12 546/15.
  - Further split: PR5 → 5a token/messageId/subject/links/config, 5b extractReplyText/parseCommand/autoReply, 5c permissions/visibility/participants/dedupe/format/translations; PR6 → 6a DTOs + token/message repositories, 6b log/booking repositories + DI; PR7 → 7a BaseEmail hook + decoration, 7b Outbound/Availability services + `#id` UI; PR8 → 8a provider adapters + credential checks, 8b route + intake + tasker task/backoff + env; PR9 → 9a matcher/classifier/rate limit, 9b conversation + relay + relay template, 9c notices + notice template, 9d processor + DI; PR11 → 11a tRPC host/public routers + hooks, 11b panel/composer/dialog + sheet/list/booking page, 11c settings toggles + i18n; PR12 → 12a admin router/page/view/nav, 12b MTA script + cleanup cron.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **US1 (Phase 3)**: Depends on Foundational. It is the MVP and supplies `InboundReplyProcessor`, `ConversationService`, `RelayService` and the panel that later stories extend.
- **US2 (Phase 4)**: Depends on Foundational and on US1's `InboundReplyProcessor` (T070). T083/T087 (PR 2) and T084/T088–T090 (PR 4) can start right after Phase 2.
- **US3 (Phase 5)**: Depends on Foundational and on `ReplyCommandService` from US2 (T091). T094/T097/T098 (PR 1) have no dependency on any other task and can start immediately after Setup.
- **US4 (Phase 6)**: Depends on US1 (`ConversationService`, `RelayService`, public `list`).
- **US5 (Phase 7)**: Depends on US1 (processor). Its refusal and fallback branches are meaningful once US2/US3 exist, but its unmatched, inactive and typo branches are testable with US1 alone.
- **US6 (Phase 8)**: Depends on Foundational only (route, adapters, log repository). Can run in parallel with US1.
- **US7 (Phase 9)**: Depends on Foundational only (columns, availability service, decoration). The "notice" part of acceptance 7.2 needs US5.
- **US8 (Phase 10)**: Depends on US1. The command-refusal notice part needs US5.
- **Polish (Phase 11)**: Depends on all desired stories.

### User Story Completion Order

```text
Setup → Foundational ─┬─► US1 (MVP) ─┬─► US2 ─► US3
                      │              ├─► US4
                      │              ├─► US5
                      │              └─► US8
                      ├─► US6
                      └─► US7
PR 1 (T094, T097, T098) and PR 2 (T083, T087) can be prepared in parallel from the start.
```

### Within Each User Story

- Tests are written first and must fail before implementation.
- Templates → services → processor wiring → tRPC → UI.
- Each story is complete before moving to the next priority when working alone.

### Parallel Opportunities

- Phase 1: T002–T005.
- Phase 2: all pure-library test/impl pairs (T012–T026), the four adapters (T031–T034), the four repositories (T036–T039), T008/T009/T011.
- After Phase 2: US1 and US6 and US7 in parallel; PR 1 and PR 2 preparatory refactors at any time.
- Within US1: T066, T073, T074, T076–T078, T082.
- Within US6: T117, T118, T120, T123.

---

## Parallel Example: Phase 2 pure libraries

```bash
Task: "Unit tests for token generation in packages/features/booking-replies/__tests__/lib/replyToken.test.ts"
Task: "Unit tests for Message-ID MAC in packages/features/booking-replies/__tests__/lib/messageId.test.ts"
Task: "Unit tests for command parsing in packages/features/booking-replies/__tests__/lib/parseCommand.test.ts"
Task: "Unit tests for auto-reply signals in packages/features/booking-replies/__tests__/lib/autoReply.test.ts"
Task: "Unit tests for the FR-012 matrix in packages/features/booking-replies/__tests__/lib/permissions.test.ts"
Task: "Unit tests for visibility in packages/features/booking-replies/__tests__/lib/visibility.test.ts"
```

## Parallel Example: User Story 1

```bash
Task: "ConversationService tests in packages/features/booking-replies/__tests__/services/ConversationService.test.ts"
Task: "RelayService tests in packages/features/booking-replies/__tests__/services/RelayService.test.ts"
Task: "Relay React template in packages/emails/src/templates/BookingReplyRelayEmail.tsx"
Task: "Host router in packages/trpc/server/routers/viewer/bookingReplies/_router.ts"
Task: "Public list in packages/trpc/server/routers/publicViewer/bookingReplies/list.handler.ts"
Task: "ConversationPanel in apps/web/modules/booking-replies/components/ConversationPanel.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "handleCancelBooking actor regression tests in packages/features/bookings/lib/handleCancelBooking/__tests__/attendeeActor.test.ts"
Task: "EmailReplyCommandAuditActionService tests in packages/features/booking-audit/lib/actions/__tests__/EmailReplyCommandAuditActionService.test.ts"
Task: "Add EMAIL_REPLY in packages/features/booking-audit/lib/types/actionSource.ts"
Task: "Create packages/features/booking-audit/lib/actions/EmailReplyCommandAuditActionService.ts"
```

## Parallel Example: User Story 6

```bash
Task: "Delivery script in packages/features/booking-replies/scripts/cal-booking-replies-deliver.sh"
Task: "InboundEmailLogCleanupService in packages/features/booking-replies/services/InboundEmailLogCleanupService.ts"
Task: "Admin router in packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1: Setup.
2. Phase 2: Foundational (critical; blocks all stories).
3. Phase 3: User Story 1.
4. **Stop and validate** with quickstart.md S1–S5 and S16–S17. Keep the `booking-replies` flag off in production until US2, US3 and US5 land, because replies starting with a keyword are only saved as messages until then.

### Incremental Delivery

1. Setup + Foundational → reply addresses on emails, inbound accepted and logged.
2. US1 → messages and relay (MVP).
3. US2 + US3 → commands by reply (all P1 stories, SC-006 matrix).
4. US5 → safe notices; US4 → seated privacy; US6 → operator admin page and script.
5. US7 + US8 → opt-outs and outside senders.
6. Polish → e2e, log hygiene, quickstart walk-through.

### Mapping to the PR plan (plan.md)

| PR | Tasks |
|---|---|
| 1 `refactor(bookings): extract BookingConfirmationService` | T094, T097, T098 |
| 2 `feat(bookings): honour attendee actor` | T083, T087 |
| 3 schema, migrations, flag | T006–T010 |
| 4 booking-audit source/action | T084, T088–T090 |
| 5 pure reply libraries | T001, T002, T004, T005, T012–T026 |
| 6 repositories, DTOs, DI | T011, T036–T041 |
| 7 reply addresses on booking emails | T042, T043, T056–T061 |
| 8 inbound route and adapters | T003, T027–T035, T050–T055 |
| 9 process replies, relay and notices | T044–T049, T062–T082 (backend part), T106–T112 (split relay vs notices if over limit) |
| 10 commands by reply | T085, T086, T091–T093, T095, T096, T099 |
| 11 conversation panel and settings toggles | T073–T081 (UI/tRPC part), T100–T105, T124–T133 |
| 12 admin page, script, cleanup | T113–T123, T135 |

### Parallel Team Strategy

1. The team completes Setup + Foundational together; one developer starts PR 1 and PR 2 immediately.
2. Then: Developer A takes US1 → US4 → US8; Developer B takes US2 → US3 → US5; Developer C takes US6 → US7.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of restating them.
- Commit after each task or logical group, with conventional commit messages; open PRs as drafts.
- Never log bodies, tokens or credentials (FR-036); never use `as any`; use `select`, not `include`.
