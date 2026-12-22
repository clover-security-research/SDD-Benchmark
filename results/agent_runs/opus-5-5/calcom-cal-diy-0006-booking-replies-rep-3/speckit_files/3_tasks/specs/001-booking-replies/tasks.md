---

description: "Task list for Booking Replies implementation"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing, gate G-12) requires unit tests for every pure module, `*.integration-test.ts` for endpoint → processor flows, a Playwright E2E suite, and ≥ 80% coverage of new code (`agents/rules/testing-coverage-requirements.md`). Run all Vitest suites with `TZ=UTC`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Shared plumbing that every story needs (schema, reply addresses on outgoing mail, inbound endpoints, background processing skeleton) is in Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Field constraints are cited as `data-model.md` `Entity.field`; data-model.md is the canonical source and is not repeated here

## Path Conventions

Yarn/Turbo monorepo (plan.md → Project Structure). New vertical slice: `packages/features/booking-replies/` (abbreviated below as `BR/` only inside prose; every task gives the full path). Unit tests sit next to their source as `*.test.ts`; DB integration tests are `*.integration-test.ts`.

## Decisions made while generating tasks (nobody available to ask)

- **TD1 – Tests included**: plan.md mandates them (G-12), so every story phase has test tasks written before implementation.
- **TD2 – Reply addresses, inbound endpoints for all four providers, the pipe script and the processor skeleton are Foundational**: spec US7 says "the route for each provider is needed by Story 1", and every story's independent test sends a reply through a route. US7 keeps only the admin page, cleanup cron and operator docs.
- **TD3 – Automatic-mail detection is Foundational**: the endpoint contract (contracts/inbound-endpoints.md step 5) stores automatic mail as `IGNORED/automatic` at intake, so it must exist before any reply is processed. US5 owns its end-to-end verification.
- **TD4 – The relay cap slot reservation is part of US1's RelayService** (data-model relay state machine `PENDING → RELAYED | CAPPED`); US5 adds the host-visible "relaying paused" line and the cap tests.
- **TD5 – `BookingReplyNoticeService` and `BookingReplyNoticeEmail` are introduced in US2** (first story whose acceptance scenarios need a notice, US2-7). US3 and US5 add reason codes to them; US5 adds the FR-033 "no longer accepts replies" email and throttle.
- **TD6 – Seat-only CANCEL lives in US2** (it is acceptance scenario US2-4); seated relay audiences and visibility live in US4.
- **TD7 – Instance-configured hint for the event-type toggle**: `viewer.me.get` returns an extra boolean `bookingRepliesAvailable` (flag on ∧ instance configured) so `EventAdvancedTab.tsx` can hide the toggle when the instance is not configured (contracts/trpc-and-ui.md) without a new procedure.
- **TD8 – The Conversation UI is delivered with US1** (acceptance scenarios US1-1 and US1-6 require it), even though plan.md's PR sequence puts the UI in PR 10. The PR sequence remains valid: the US1 phase can be split across PRs 7 and 10.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, env, flag and slice skeleton

- [ ] T001 Add `postal-mime` (new dependency, ⚠ needs sign-off per research.md R3) and declare the monorepo's existing `sanitize-html` version in `packages/features/package.json`, then run `yarn` to update `yarn.lock`
- [ ] T002 [P] Add `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDERS`, `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_POSTMARK_AUTHSERV_ID`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_SECRET`, `BOOKING_REPLIES_MTA_SECRET`, `BOOKING_REPLIES_MTA_AUTHSERV_ID`, `BOOKING_REPLIES_PROCESS_INLINE` with explanatory comments to `.env.example` (research.md R14)
- [ ] T003 [P] Add the same `BOOKING_REPLIES_*` variables to `globalEnv` in `turbo.json`
- [ ] T004 [P] Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts` (FR-043)
- [ ] T005 [P] Create the slice's DI token map `BOOKING_REPLIES_DI_TOKENS` (repository, service and module symbols for every class listed in plan.md → Source Code) in `packages/features/booking-replies/di/tokens.ts` and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, pure parsing libraries, repositories, reply addresses on outgoing mail, authenticated inbound endpoints and the background processing skeleton. Every user story depends on these.

**⚠ CRITICAL**: No user story work can begin until this phase is complete.

### Schema & migrations (plan PR 1; ⚠ schema change needs sign-off, research.md R14)

- [ ] T006 Add the 10 Prisma enums listed in data-model.md §9 (`BookingReplyMessageSource`, `BookingReplyMatchMethod`, `BookingReplySenderKind`, `BookingReplySenderAuth`, `BookingReplyAudience`, `BookingReplyCommand`, `BookingReplyCommandStatus`, `BookingReplyRelayStatus`, `BookingReplyProvider`, `BookingReplyInboundStatus`) with `@map("snake_case")` values to `packages/prisma/schema.prisma`
- [ ] T007 Add models to `packages/prisma/schema.prisma` exactly as defined in data-model.md: `BookingReplyThread` (§1: `BookingReplyThread.bookingId`, `.token`, `.relayDay`, `.relayCount`), `BookingReplyMessage` (§2: all fields incl. `BookingReplyMessage.inboundEmailId`, `.senderName`, `.body`, `.commandReason`, and `@@index([bookingId, createdAt])`), `BookingReplyDelivery` (§3: `BookingReplyDelivery.messageId`, `.recipientEmail`, `@@unique([messageId, recipientEmail])`), `BookingReplyInboundEmail` (§4: `BookingReplyInboundEmail.dedupeKey`, `.providerReplayKey`, `.subject`, `.senderAuthDetail`, both indexes), `BookingReplyPendingPayload` (§5: `BookingReplyPendingPayload.inboundEmailId`) and `BookingReplySenderNotice` (§6: `@@id([senderEmail, day])`); add the back-relations on `Booking` (depends on T006)
- [ ] T008 Add `User.bookingRepliesEnabled` and `EventType.bookingRepliesEnabled` (data-model.md §7) and `EMAIL_REPLY @map("email_reply")` to `enum BookingAuditSource` (data-model.md §8) in `packages/prisma/schema.prisma` (depends on T007)
- [ ] T009 Create migration `packages/prisma/migrations/<ts>_add_booking_replies_tables/migration.sql` for the enums and six tables from T006–T007 (data-model.md §10.1)
- [ ] T010 Create migration `packages/prisma/migrations/<ts>_add_booking_replies_settings/migration.sql` for the two settings columns (data-model.md §10.2)
- [ ] T011 Create migration `packages/prisma/migrations/<ts>_add_email_reply_booking_audit_source/migration.sql` for the enum value (data-model.md §10.3)
- [ ] T012 [P] Create migration `packages/prisma/migrations/<ts>_seed_booking_replies_feature/migration.sql` inserting the `Feature` row from data-model.md §8 with `ON CONFLICT ("slug") DO NOTHING` (pattern: `agents/rules/data-prisma-feature-flags.md`)
- [ ] T013 Run `yarn prisma generate` and confirm the new client types compile (`packages/prisma`)
- [ ] T014 [P] Add `EMAIL_REPLY` to `ActionSourceSchema` and `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` (data-model.md §8)

### DTOs (data-model.md → DTOs; string-literal unions, no Prisma enums)

- [ ] T015 [P] Create `BookingReplyMessageDto` plus the string-literal union types mirroring the data-model enums (`BookingReplySenderKindDto`, `BookingReplyAudienceDto`, `BookingReplyCommandDto`, `BookingReplyCommandStatusDto`, `BookingReplyRelayStatusDto`, …) and its zod schema in `packages/lib/dto/bookingReplies/BookingReplyMessageDto.ts`; `senderEmail` is nullable per data-model.md DTOs and the DTO never contains the token, `inboundEmailId` or provider ids
- [ ] T016 [P] Create `BookingReplyInboundEmailLogDto` (admin projection of `BookingReplyInboundEmail`, no body by construction) in `packages/lib/dto/bookingReplies/BookingReplyInboundEmailLogDto.ts`
- [ ] T017 [P] Create `BookingReplyStatusDto` (`{ instanceEnabled, flagEnabled, inboundDomain, providers: { id, configured, routeUrl }[] }`, never secrets) in `packages/lib/dto/bookingReplies/BookingReplyStatusDto.ts`

### Pure libraries — tests first

- [ ] T018 [P] Write unit tests for env parsing, provider list parsing (unknown ids dropped, empty ⇒ not configured) and `isInstanceConfigured` in `packages/features/booking-replies/lib/config.test.ts`
- [ ] T019 [P] Write unit tests for token format and length (`data-model.md` `BookingReplyThread.token`) and for reply-address building/parsing (`reply+<token>@<domain>`, case-insensitive local part) in `packages/features/booking-replies/lib/token.test.ts`
- [ ] T020 [P] Write unit tests for every automatic-mail rule in research.md R9 (Auto-Submitted, X-Autoreply, Precedence, List-Id, multipart/report, empty Return-Path, daemon local parts, OOO subject prefixes, own `EMAIL_FROM` and `@<inbound domain>` senders) in `packages/features/booking-replies/lib/automaticMail.test.ts`
- [ ] T021 [P] Write unit tests for sender-auth verdicts per provider (Mailgun fields, SendGrid `dkim`/`SPF`, Postmark and MTA topmost `Authentication-Results` with authserv-id check, forged lower headers ignored, relaxed alignment incl. dot-boundary subdomains and `evil-example.org` ≠ `example.org`) in `packages/features/booking-replies/lib/senderAuth.test.ts`
- [ ] T022 [P] Write unit tests for HTML → text (block elements → newlines, script/style/head dropped, images removed, no markup survives) in `packages/features/booking-replies/lib/text/htmlToText.test.ts`
- [ ] T023 [P] Write unit tests for reply extraction (all quote/forward headers in research.md R8 incl. 2-line `On … wrote:`, our `— Reply above this line —` marker, `-- ` signature, mobile footers, empty result) in `packages/features/booking-replies/lib/text/extractReply.test.ts`
- [ ] T024 [P] Write unit tests for the link tokenizer (only `http(s)` URLs become link tokens, everything else stays text) in `packages/features/booking-replies/lib/text/linkify.test.ts`
- [ ] T025 [P] Write unit tests for command parsing (FR-010: first word only, case-insensitive, reason = rest of first line for CANCEL/DECLINE, "Hi,\nCANCEL" is a message) in `packages/features/booking-replies/lib/parseCommand.test.ts`
- [ ] T026 [P] Write unit tests for booking matching order (token in To then Cc, extra tokens counted, unknown-but-valid token, last `[#id]` in subject, `cal-br.<id>.<rand>@<domain>` In-Reply-To/References, none) in `packages/features/booking-replies/lib/matchBooking.test.ts`
- [ ] T027 [P] Write unit tests for sender classification order (research.md R7: host account email, verified vs unverified secondary email, team member, seat attendee with earliest seat + `multipleSeatMatch`, booker attendee, guest, outside, host-and-attendee ⇒ host, plus-tags not normalised) in `packages/features/booking-replies/lib/classifySender.test.ts`
- [ ] T028 [P] Write unit tests for MIME normalisation into `InboundEmail` (charset/encoded-word subjects, To/Cc/In-Reply-To/References extraction, HTML-only body, attachment counting, 10,000-char truncation flag) using `.eml` fixtures in `packages/features/booking-replies/inbound/__fixtures__/` from `packages/features/booking-replies/inbound/parseMime.test.ts`

### Pure libraries — implementation

- [ ] T029 [P] Implement env → instance config (`inboundDomain`, `providers`, per-provider secrets, authserv-ids, `processInline`; secrets server-only) in `packages/features/booking-replies/lib/config.ts` (research.md R14)
- [ ] T030 [P] Implement token generation (`crypto.randomBytes(10)` → RFC 4648 lowercase base32, no padding) and reply-address build/parse helpers in `packages/features/booking-replies/lib/token.ts` per `data-model.md` `BookingReplyThread.token`
- [ ] T031 [P] Define the `ZInboundEmail` zod schema and `InboundEmail` type exactly as contracts/inbound-email.md in `packages/features/booking-replies/inbound/types.ts`
- [ ] T032 [P] Implement `detectAutomaticMail(headers, from, config)` returning `{ isAutomatic, reason }` in `packages/features/booking-replies/lib/automaticMail.ts` (research.md R9, FR-025)
- [ ] T033 [P] Implement `computeSenderAuth(...)` returning `{ verdict, method, detail }` with relaxed alignment in `packages/features/booking-replies/lib/senderAuth.ts` (research.md R5, FR-008); `detail` fits `data-model.md` `BookingReplyInboundEmail.senderAuthDetail`
- [ ] T034 [P] Implement `htmlToText` with `sanitize-html` (`allowedTags: []`) in `packages/features/booking-replies/lib/text/htmlToText.ts` (research.md R8)
- [ ] T035 [P] Implement `extractReply` in `packages/features/booking-replies/lib/text/extractReply.ts` and export the relay boundary marker constant used by the relay email (research.md R8)
- [ ] T036 [P] Implement the link tokenizer `linkify(text): Array<{ type: "text" | "link"; value: string }>` in `packages/features/booking-replies/lib/text/linkify.ts` (FR-023)
- [ ] T037 [P] Implement `parseCommand(text)` returning `{ command, reason } | null` in `packages/features/booking-replies/lib/parseCommand.ts`; trim `reason` to `data-model.md` `BookingReplyMessage.commandReason`
- [ ] T038 [P] Implement `matchBooking(email, config)` returning `{ method, token?, bookingId?, extraTokens }` in `packages/features/booking-replies/lib/matchBooking.ts` (research.md R6, FR-005); methods map to `data-model.md` `BookingReplyMatchMethod` values
- [ ] T039 [P] Implement `classifySender(fromEmail, bookingProjection)` returning `{ kind, userId?, attendeeId?, seatReferenceUid?, multipleSeatMatch }` with `Map`/`Set` lookups in `packages/features/booking-replies/lib/classifySender.ts` (research.md R7, FR-007); kinds are `data-model.md` `BookingReplyMessage.senderKind`
- [ ] T040 Implement `parseMime(raw)` (postal-mime wrapper → headers, text, html, attachment count) and `normaliseInboundEmail(...)` (applies `htmlToText`, `extractReply`, 10,000-char truncation, `detectAutomaticMail`, lower-cases addresses, subject ≤ 998 per `data-model.md` `BookingReplyInboundEmail.subject`) in `packages/features/booking-replies/inbound/parseMime.ts` (depends on T031–T035)

### Repositories & DI (instance methods, `prismaClient` injected, `select` only)

- [ ] T041 [P] Implement `BookingReplyThreadRepository` with `findOrCreateByBookingId(bookingId, generateToken)` (`INSERT … ON CONFLICT ("bookingId") DO NOTHING RETURNING` + select, one retry on token unique violation) and `findByToken(token)` in `packages/features/booking-replies/repositories/BookingReplyThreadRepository.ts` (research.md R2; `data-model.md` `BookingReplyThread.bookingId`, `BookingReplyThread.token`)
- [ ] T042 [P] Implement `BookingReplyInboundEmailRepository` with `createQueued({ log, payload })` and `createIgnored(log)` (dedupe conflict on `data-model.md` `BookingReplyInboundEmail.dedupeKey` ⇒ `duplicate`; conflict on `BookingReplyInboundEmail.providerReplayKey` ⇒ `replay`), `findPendingPayload(id)` (`data-model.md` `BookingReplyPendingPayload.payload`), `markTerminal(id, { status, statusReason, matchMethod, bookingId, error })` that also deletes the pending payload (`data-model.md` `BookingReplyInboundEmail.status`, `BookingReplyInboundEmail.statusReason`, `BookingReplyInboundEmail.error`), in `packages/features/booking-replies/repositories/BookingReplyInboundEmailRepository.ts`
- [ ] T043 [P] Implement `BookingReplyMessageRepository` with `createFromInbound(data)` (idempotent on `data-model.md` `BookingReplyMessage.inboundEmailId`, returns existing row on conflict), `findByInboundEmailId`, `updateCommandOutcome`, `updateRelayStatus`, `listByBookingId({ bookingId, cursor, take })` ordered by `createdAt` in `packages/features/booking-replies/repositories/BookingReplyMessageRepository.ts`
- [ ] T044 [P] Implement `BookingReplyBookingRepository.findByIdIncludeParticipants(bookingId)` selecting only: booking id/uid/status/startTime/endTime/userId/title/responses/eventTypeId, owner `email`, `locale`, `timeZone`, `name`, `bookingRepliesEnabled`, owner `secondaryEmails` with `emailVerified`, attendees with `bookingSeat` (`id`, `referenceUid`), event type `bookingRepliesEnabled`, `seatsShowAttendees`, `disableCancelling`, and host user emails (for `TEAM_MEMBER`) in `packages/features/booking-replies/repositories/BookingReplyBookingRepository.ts`
- [ ] T045 Create DI modules with `bindModuleToClassOnToken` and `prisma` dep for the four repositories in `packages/features/booking-replies/di/BookingReplyThreadRepository.module.ts`, `packages/features/booking-replies/di/BookingReplyInboundEmailRepository.module.ts`, `packages/features/booking-replies/di/BookingReplyMessageRepository.module.ts`, `packages/features/booking-replies/di/BookingReplyBookingRepository.module.ts` (depends on T005, T041–T044)
- [ ] T046 Write repository integration tests (lazy token creation under concurrency, dedupe/replay conflicts, payload deleted on terminal state, message idempotency) in `packages/features/booking-replies/repositories/BookingReplyRepositories.integration-test.ts`

### Reply addresses on outgoing booking emails (FR-001–FR-004; plan PR 3)

- [ ] T047 [P] Add `bookingReply?: BookingReplyContext | null` (`{ replyAddress, bookingNumber, messageIdDomain }`) to `CalendarEvent` in `packages/types/Calendar.d.ts` (research.md R1)
- [ ] T048 [P] Write unit tests for `BookingReplyAddressService.resolveForBooking` (inactive when flag off / no domain / no providers / user setting off / event-type setting off; null event type follows user setting; creates token lazily once) in `packages/features/booking-replies/services/BookingReplyAddressService.test.ts`
- [ ] T049 Implement `BookingReplyAddressService` (`isActiveForBooking(projection)` = research.md R14 effective state using `data-model.md` `User.bookingRepliesEnabled` and `EventType.bookingRepliesEnabled`; `resolveForBooking(bookingId)` → `BookingReplyContext | null`) in `packages/features/booking-replies/services/BookingReplyAddressService.ts`, with `packages/features/booking-replies/di/BookingReplyAddressService.module.ts` and `packages/features/booking-replies/di/BookingReplyAddressService.container.ts`
- [ ] T050 [P] Write unit tests for the `BaseEmail` hook (Reply-To replaced, ` [#<id>]` appended once and never doubled, Message-ID `<cal-br.<id>.<12 base36>@<domain>>`, server headers merged not replaced, `From` untouched, payload byte-identical when the hook returns null) in `packages/emails/templates/_base-email.test.ts`
- [ ] T051 Add the protected `getBookingReplyContext()` hook (default `null`) and apply Reply-To / subject suffix / Message-ID / header merge in `sendEmail()` in `packages/emails/templates/_base-email.ts` (contracts/outbound-emails.md §A)
- [ ] T052 [P] Override `getBookingReplyContext()` to return `this.calEvent.bookingReply ?? null` in `packages/emails/templates/organizer-scheduled-email.ts`
- [ ] T053 [P] Override `getBookingReplyContext()` to return `this.calEvent.bookingReply ?? null` in `packages/emails/templates/attendee-scheduled-email.ts`
- [ ] T054 Add `withBookingReplyContext(calEvent)` (dynamic `await import` of the AddressService container, failure-tolerant: logs and returns the event unchanged) and await it at the top of every booking send function listed in contracts/outbound-emails.md §A in `packages/emails/email-manager.ts`

### Authenticated inbound endpoints (FR-037–FR-041; plan PR 5)

- [ ] T055 [P] Write unit tests for the Postmark adapter (Basic-auth verify, empty secret ⇒ reject, `RawEmail` path and fallback fields) in `packages/features/booking-replies/inbound/adapters/PostmarkInboundAdapter.test.ts`
- [ ] T056 [P] Write unit tests for the Mailgun adapter (HMAC verify, ±300 s window, replay key exposed, `body-mime` parsing, provider SPF/DKIM fields) in `packages/features/booking-replies/inbound/adapters/MailgunInboundAdapter.test.ts`
- [ ] T057 [P] Write unit tests for the SendGrid adapter (Basic-auth verify, raw `email` field, `dkim`/`SPF` fields) in `packages/features/booking-replies/inbound/adapters/SendGridInboundAdapter.test.ts`
- [ ] T058 [P] Write unit tests for the MTA adapter (Bearer verify, `message/rfc822` and `application/octet-stream`, MTA authserv-id) in `packages/features/booking-replies/inbound/adapters/MtaInboundAdapter.test.ts`
- [ ] T059 [P] Create the `InboundProviderAdapter` interface (`verify(request, rawBody)`, `normalise(request, rawBody)`, `replayKey?`) and a constant-time `safeEqualSecret` helper (SHA-256 digests + `timingSafeEqual`, empty ⇒ false) in `packages/features/booking-replies/inbound/adapters/InboundProviderAdapter.ts`
- [ ] T060 [P] Implement `PostmarkInboundAdapter` in `packages/features/booking-replies/inbound/adapters/PostmarkInboundAdapter.ts` (research.md R3–R5)
- [ ] T061 [P] Implement `MailgunInboundAdapter` in `packages/features/booking-replies/inbound/adapters/MailgunInboundAdapter.ts`; its `token` feeds `data-model.md` `BookingReplyInboundEmail.providerReplayKey`
- [ ] T062 [P] Implement `SendGridInboundAdapter` in `packages/features/booking-replies/inbound/adapters/SendGridInboundAdapter.ts`
- [ ] T063 [P] Implement `MtaInboundAdapter` in `packages/features/booking-replies/inbound/adapters/MtaInboundAdapter.ts`
- [ ] T064 Implement `InboundProviderAdapterFactory.forProvider(id)` (only place with provider branching) in `packages/features/booking-replies/inbound/InboundProviderAdapterFactory.ts` (depends on T060–T063)
- [ ] T065 Implement `InboundEndpointService.handle({ provider, format, request, readBody })` following contracts/inbound-endpoints.md steps 1–7 (gate ⇒ 404, 25 MB cap ⇒ 413, verify ⇒ 401, normalise ⇒ 400, log + payload + `tasker.create("bookingReplyInbound", { inboundEmailId })` in one transaction, automatic ⇒ `IGNORED/automatic` with no payload/task, duplicate ⇒ 200, replay ⇒ 401; logs only provider/ip/reason) writing `data-model.md` `BookingReplyInboundEmail.dedupeKey`, `BookingReplyInboundEmail.toEmails`, `BookingReplyInboundEmail.senderAuthVerdict` in `packages/features/booking-replies/inbound/InboundEndpointService.ts`, plus `packages/features/booking-replies/di/InboundEndpointService.module.ts` and `.container.ts` (depends on T042, T064, T069)
- [ ] T066 Create the thin route handler (Node runtime, `dynamic = "force-dynamic"`, size-capped stream reader, `checkRateLimitAndThrowError` with `booking-replies:{provider}:{ip}` at 600/min, HTTP mapping from contracts/inbound-endpoints.md → Responses, optional inline processing when `BOOKING_REPLIES_PROCESS_INLINE=1`) in `apps/web/app/api/booking-replies/inbound/[provider]/[[...format]]/route.ts`
- [ ] T067 [P] Write the POSIX `sh` pipe script (config file `URL=`/`SECRET=`, refuses group/world-readable config with exit 78, `curl --max-time 30` with `Authorization: Bearer` and `Content-Type: message/rfc822`, exit 0/75/77/78 per contracts/inbound-endpoints.md, never prints secret or message) in `packages/features/booking-replies/mta/calcom-booking-replies-pipe.sh` (FR-041, research.md R13)
- [ ] T068 Write endpoint integration tests (each provider signed OK ⇒ 200 queued; unlisted provider / flag off ⇒ 404; bad or empty secret ⇒ 401; Mailgun replay ⇒ 401; >25 MB ⇒ 413; duplicate ⇒ 200 duplicate and one task; automatic ⇒ ignored; log row has no body) in `packages/features/booking-replies/inbound/InboundEndpointService.integration-test.ts`

### Background processing skeleton (FR-032; plan PR 6)

- [ ] T069 Add optional `retryBackoffFactor` to task config and pass the current attempt number to task handlers as an optional second argument (delay = `minRetryIntervalMins × factor^attempts`, unchanged when absent) in `packages/features/tasker/tasker.ts`, `packages/features/tasker/task-processor.ts` and `packages/features/tasker/repository.ts`, with tests in `packages/features/tasker/task-processor.test.ts` (research.md R11)
- [ ] T070 Register task types `bookingReplyInbound` (payload `{ inboundEmailId }`, `maxAttempts: 4`, `minRetryIntervalMins: 1`, `retryBackoffFactor: 5`) and `bookingReplyRelay` (payload `{ messageId }`) in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`
- [ ] T071 [P] Write unit tests for the processor skeleton (payload missing ⇒ FAILED/payload_missing; unmatched ⇒ IGNORED/unmatched, no notice; booking deleted ⇒ FAILED/booking_deleted; inactive ⇒ IGNORED/disabled; no-token match forces `OUTSIDE`; empty text ⇒ IGNORED/empty; last attempt error ⇒ FAILED + payload deleted + rethrow) in `packages/features/booking-replies/services/BookingReplyInboundProcessor.test.ts`
- [ ] T072 Implement `BookingReplyInboundProcessor.process(inboundEmailId, attempt)` skeleton per contracts/inbound-email.md pipeline up to "parse command" (load payload, match, deleted, active, classify, force `OUTSIDE` when match ≠ TOKEN per `data-model.md` `BookingReplyMessage.senderKind`, empty, mark `PROCESSED` and delete payload, final-attempt `FAILED`) with extension points `handleMessage` / `handleCommand` / `onUnknownTokenOrDisabled` left as no-ops, in `packages/features/booking-replies/services/BookingReplyInboundProcessor.ts`, plus `packages/features/booking-replies/di/BookingReplyInboundProcessor.module.ts` and `.container.ts`
- [ ] T073 Create the task handler that loads the processor container dynamically and calls `process(payload.inboundEmailId, attempt)` in `packages/features/tasker/tasks/bookingReplyInbound.ts`

**Checkpoint**: Booking emails carry the reply address when active and are unchanged otherwise; signed inbound mail is verified, logged without bodies, queued and matched/classified. User stories can now start.

---

## Phase 3: User Story 1 - Replies become a shared Conversation (Priority: P1) 🎯 MVP

**Goal**: A reply (or a host message in the web panel) is saved to the booking's Conversation, relayed as one email per allowed recipient with their own booking card, and shown in the host's booking sheet and on the attendee booking page.

**Independent Test**: Configure one provider; book host + attendee + guest; pipe a reply from the attendee. Host and guest each get one relay email, attendee none; message visible in the host sheet and on `/booking/<uid>` (quickstart.md scenarios 2–6).

### Tests for User Story 1 ⚠️ write first, ensure they fail

- [ ] T074 [P] [US1] Write unit tests for `cleanReplySenderName` (CR/LF and control chars stripped, emails/URLs removed, 64-char cap, platform-impersonation words ⇒ local-part fallback, empty ⇒ local part) in `packages/features/booking-replies/lib/cleanReplySenderName.test.ts`
- [ ] T075 [P] [US1] Write unit tests for non-seated `resolveRecipients` (host/attendee/guest messages go to everyone else; outside ⇒ host only with `HOST_ONLY`; sender excluded by normalised email; no duplicates) in `packages/features/booking-replies/lib/resolveRecipients.test.ts`
- [ ] T076 [P] [US1] Write unit tests for `conversationLineFor` on non-seated bookings (lists only people the recipient can already see) in `packages/features/booking-replies/lib/conversationLine.test.ts`
- [ ] T077 [P] [US1] Write unit tests for `BookingReplyRelayService` (slot reserved once, deliveries created per recipient, only `sentAt IS NULL` rows resent on retry, `RELAYED` vs `CAPPED`, per-recipient own links, "(not verified)" suffix and banner) in `packages/features/booking-replies/services/BookingReplyRelayService.test.ts`
- [ ] T078 [P] [US1] Write unit tests for `BookingReplyConversationService` (owner sees all; non-owner never sees `HOST_ONLY`; `senderEmail` masked per research.md R15; `postFromWebApp` rejects non-owner and inactive booking; never parses commands) in `packages/features/booking-replies/services/BookingReplyConversationService.test.ts`
- [ ] T079 [P] [US1] Write tRPC handler tests for `getConversation` (access check, output shape) and `sendConversationMessage` (owner only, body 1..10000 trimmed, disabled ⇒ BAD_REQUEST) in `packages/trpc/server/routers/viewer/bookings/getConversation.handler.test.ts` and `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.test.ts`
- [ ] T080 [US1] Write the integration test endpoint → processor → message + deliveries for the US1 scenarios (attendee reply relayed to host and guests only; host reply relayed to attendee and guest; outside sender host-only; quoted history stripped; attachment note; reprocessing the same task sends nothing twice) in `packages/features/booking-replies/services/BookingReplyMessageFlow.integration-test.ts`

### Implementation for User Story 1

- [ ] T081 [P] [US1] Implement `cleanReplySenderName(name, email, appName)` in `packages/features/booking-replies/lib/cleanReplySenderName.ts` (research.md R16); output fits `data-model.md` `BookingReplyMessage.senderName`
- [ ] T082 [P] [US1] Implement `resolveRecipients({ booking, sender, seatsShowAttendees })` for non-seated bookings and outside senders, returning `{ audience, recipients }` with `{ email, name, kind, attendeeId?, seatReferenceUid?, locale, timeZone }` in `packages/features/booking-replies/lib/resolveRecipients.ts` (FR-017, FR-018; `data-model.md` `BookingReplyMessage.audience`); leave a seated branch that throws `ErrorWithCode` until US4
- [ ] T083 [P] [US1] Implement `conversationLineFor(recipient, recipients, sender)` for non-seated bookings in `packages/features/booking-replies/lib/conversationLine.ts` (FR-024)
- [ ] T084 [P] [US1] Add `reserveRelaySlot(bookingId)` (single atomic `UPDATE … RETURNING` from research.md R10) to `packages/features/booking-replies/repositories/BookingReplyThreadRepository.ts` per `data-model.md` `BookingReplyThread.relayDay` and `BookingReplyThread.relayCount`
- [ ] T085 [P] [US1] Add delivery methods `createDeliveries(messageId, recipients)` (skip duplicates), `listUnsentDeliveries(messageId)`, `markDeliverySent(id)`, `markDeliveryError(id, code)` and `createFromWebApp(data)` to `packages/features/booking-replies/repositories/BookingReplyMessageRepository.ts` per `data-model.md` `BookingReplyDelivery.recipientEmail`, `BookingReplyDelivery.recipientKind`, `BookingReplyDelivery.sentAt`, `BookingReplyDelivery.error`; `createFromWebApp` enforces the `data-model.md` `BookingReplyMessage.source` = `WEB_APP` validation rule
- [ ] T086 [P] [US1] Create the React relay template (escaped body with link-only conversion via `linkify`, attachment note, "not verified" banner, "In this conversation" line, `— Reply above this line —` marker, booking card with the recipient's own links) in `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and export it from `packages/emails/src/templates/index.ts`
- [ ] T087 [US1] Create `BookingReplyRelayEmail` extending `BaseEmail` (From display `"<clean> via <APP_NAME>"` + " (not verified)", Reply-To reply address, subject `Re: <title> [#<id>]`, Message-ID per contracts/outbound-emails.md §A, `In-Reply-To`/`References` when replying to an inbound Message-ID, `X-Auto-Response-Suppress: All`, recipient locale) in `packages/emails/templates/booking-reply-relay-email.ts` (depends on T086)
- [ ] T088 [US1] Add `sendBookingReplyRelayEmail({ calEvent, recipient, message, conversationLine })` to `packages/emails/email-manager.ts`
- [ ] T089 [US1] Implement `BookingReplyRelayService.relay(messageId)` (resolve recipients, reserve slot once, set `data-model.md` `BookingReplyMessage.relayStatus`, create deliveries, build a per-recipient `CalendarEvent` with that recipient's cancel/reschedule links via `getCancelLink`/`getRescheduleLink` (D8), send one email each, mark sent) in `packages/features/booking-replies/services/BookingReplyRelayService.ts`, plus `packages/features/booking-replies/di/BookingReplyRelayService.module.ts` and `.container.ts`
- [ ] T090 [US1] Implement the processor's `handleMessage`: create the message via `createFromInbound` with `data-model.md` `BookingReplyMessage.body` (extracted text + "(message shortened)" + plural attachment note via i18n), `BookingReplyMessage.attachmentCount`, `BookingReplyMessage.truncated`, `BookingReplyMessage.senderAuthVerdict`, `BookingReplyMessage.matchMethod`, `BookingReplyMessage.providerMessageId`, `BookingReplyMessage.audience` from `resolveRecipients`, then call the RelayService; until US2 a parsed command is handled as a plain message, in `packages/features/booking-replies/services/BookingReplyInboundProcessor.ts`
- [ ] T091 [US1] Create the `bookingReplyRelay` task handler calling `BookingReplyRelayService.relay(payload.messageId)` in `packages/features/tasker/tasks/bookingReplyRelay.ts`
- [ ] T092 [US1] Implement `BookingReplyConversationService` (`listForViewer({ bookingId, viewer: { userId | null, isOwner, seatReferenceUid | null } })` → `{ enabled, canWrite, messages: BookingReplyMessageDto[] }` with audience filtering for `EVERYONE` / `HOST_ONLY`; `postFromWebApp({ bookingUid, userId, body })` creating a `WEB_APP` message and enqueueing `bookingReplyRelay`) in `packages/features/booking-replies/services/BookingReplyConversationService.ts`, plus `packages/features/booking-replies/di/BookingReplyConversationService.module.ts` and `.container.ts` (research.md R15, FR-016, FR-021, FR-022)
- [ ] T093 [P] [US1] Add zod input `{ bookingUid, cursor? }` and the handler (access via `BookingAccessService.doesUserIdHaveAccessToBooking`, calls the ConversationService) in `packages/trpc/server/routers/viewer/bookings/getConversation.schema.ts` and `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts`
- [ ] T094 [P] [US1] Add zod input `{ bookingUid, body }` (trimmed, 1..10000) and the handler (rate limit 30/min/user, owner check, calls `postFromWebApp`) in `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.schema.ts` and `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.ts`
- [ ] T095 [US1] Register `getConversation` (query) and `sendConversationMessage` (mutation) in `packages/trpc/server/routers/viewer/bookings/_router.tsx`
- [ ] T096 [P] [US1] Create the shared message list item (sender name, kind badge, email when present, time, "not verified" badge, "from {email} (not on this booking)" for outside, body as text nodes with `whitespace-pre-wrap` and `linkify` links with `rel="noopener noreferrer nofollow"`) in `apps/web/modules/bookings/components/BookingConversationMessage.tsx`
- [ ] T097 [US1] Create the host panel (lists messages via `trpc.viewer.bookings.getConversation`, textarea + Send via `sendConversationMessage` when `canWrite`, invalidates on success) in `apps/web/modules/bookings/components/BookingConversation.tsx` and mount it as a `Section` in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [ ] T098 [US1] Resolve the viewer (`isOwner`, `seatReferenceUid`) server-side and add the `conversation` prop (null when no thread and no messages; token never included) in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`
- [ ] T099 [US1] Create the read-only attendee panel with the hint "Reply to any email about this booking to add a message" in `apps/web/modules/bookings/components/BookingConversationReadOnly.tsx` and render it in `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [ ] T100 [US1] Add US1 strings (`booking_replies_via`, `booking_replies_in_this_conversation`, `booking_replies_attachments_not_included_one/_other`, `booking_replies_message_shortened`, `booking_replies_not_verified`, `booking_replies_reply_above_line`, panel labels, hint, outside-sender line) above the `ADD_NEW_STRINGS_ABOVE_THIS_LINE…` marker in `packages/i18n/locales/en/common.json`
- [ ] T101 [US1] Add Playwright scenarios for US1 (signed `mta` fixture reply relayed to host + guest; message visible in host sheet and booking page; host posts from the panel) in `apps/web/playwright/booking-replies.e2e.ts` with fixtures in `apps/web/playwright/fixtures/booking-replies/`

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Cancel by reply (Priority: P1)

**Goal**: `CANCEL <reason>` cancels exactly like the sender's own Cancel link (host, attendee/guest, or own seat), with authenticated mail; otherwise a one-click Cancel link goes to the address on file. Refusals get a notice; every outcome is recorded.

**Independent Test**: Attendee pipes `cancel feeling unwell` with trusted `dmarc=pass` ⇒ booking cancelled with that reason, normal cancellation emails, "Cancelled by reply from …" line (quickstart.md scenarios 7–10).

### Tests for User Story 2 ⚠️

- [ ] T102 [P] [US2] Write unit tests for the CANCEL path of `BookingReplyCommandService` (permission matrix rows for CANCEL in contracts/inbound-email.md; host ⇒ `userId: booking.userId`; attendee/guest ⇒ `userId: -1, cancelledBy: on-file email`; seat ⇒ `seatReferenceUid`; `multiple_seats`; pre-checks `booking_ended`/`booking_cancelled`/`booking_rejected`/`cancelling_disabled`/`reason_required`; unauthenticated ⇒ `AWAITING_LINK` + link email; handler `ErrorWithCode` ⇒ `REFUSED/cancel_failed`, not retried; retry finding the booking already cancelled by this sender ⇒ `DONE`) in `packages/features/booking-replies/services/BookingReplyCommandService.test.ts`
- [ ] T103 [P] [US2] Write unit tests for `BookingReplyNoticeService` recipient targeting (recognised senders only, at the address on file; `OUTSIDE` and no-token never; attendee notices carry only own Cancel/Reschedule links) in `packages/features/booking-replies/services/BookingReplyNoticeService.test.ts`
- [ ] T104 [US2] Write the integration test for CANCEL by reply (authenticated attendee cancel with reason; lowercase `cancel`; host cancel; one seat of three; unauthenticated ⇒ link email and booking unchanged; disabled cancelling ⇒ notice) in `packages/features/booking-replies/services/BookingReplyCancelFlow.integration-test.ts`

### Implementation for User Story 2

- [ ] T105 [P] [US2] Create the React and class templates for the action-link email, CANCEL variant (recipient's own Cancel link incl. `seatReferenceUid`, `Auto-Submitted: auto-replied`, `X-Auto-Response-Suppress: All`) in `packages/emails/src/templates/BookingReplyActionLinkEmail.tsx` and `packages/emails/templates/booking-reply-action-link-email.ts`
- [ ] T106 [P] [US2] Create the React and class templates for the notice email (`reason` code ⇒ i18n key from contracts/notices.md, booking card with the recipient's own links, `Auto-Submitted: auto-replied`, `Precedence: auto_reply`, `X-Auto-Response-Suppress: All`) in `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` and `packages/emails/templates/booking-reply-notice-email.ts`
- [ ] T107 [US2] Add `sendBookingReplyActionLinkEmail(...)` and `sendBookingReplyNoticeEmail(...)` to `packages/emails/email-manager.ts` and export both templates from `packages/emails/src/templates/index.ts` (depends on T105, T106)
- [ ] T108 [US2] Implement `BookingReplyNoticeService.sendCommandNotice({ booking, sender, reason })` (FR-030, D5; reasons `not_permitted`, `booking_ended`, `booking_cancelled`, `booking_rejected`, `cancelling_disabled`, `reason_required`, `multiple_seats` with each seat's Cancel link, `cancel_failed`) in `packages/features/booking-replies/services/BookingReplyNoticeService.ts`, plus `packages/features/booking-replies/di/BookingReplyNoticeService.module.ts` and `.container.ts`
- [ ] T109 [US2] Implement `BookingReplyCommandService.handle({ message, booking, sender, command })` CANCEL path: permission check, pre-checks via `isCancellationReasonRequired`, write `PENDING` then outcome to `data-model.md` `BookingReplyMessage.commandStatus` / `BookingReplyMessage.commandRefusalReason` / `BookingReplyMessage.commandReason` before any follow-up email, call `getBookingCancelService().cancelBooking(...)` with the canceller's own rights and `actionSource: "EMAIL_REPLY"` (research.md R12, D4, D7), link fallback when `senderAuth ≠ pass`, notices on refusal, in `packages/features/booking-replies/services/BookingReplyCommandService.ts`, plus `packages/features/booking-replies/di/BookingReplyCommandService.module.ts` and `.container.ts`
- [ ] T110 [US2] Call the existing booking-audit producer with source `EMAIL_REPLY` and `makeUserActor` / `makeAttendeeActor` / `makeGuestActor({ email })` for every CANCEL outcome (done, awaiting link, refused) from `packages/features/booking-replies/services/BookingReplyCommandService.ts` (FR-015)
- [ ] T111 [US2] Implement the processor's `handleCommand` dispatch per contracts/inbound-email.md: permitted command ⇒ CommandService and `relayStatus = NOT_RELAYED` for done/awaiting; not-permitted or refused ⇒ relayed like a message (+ notice when recognised), in `packages/features/booking-replies/services/BookingReplyInboundProcessor.ts`
- [ ] T112 [P] [US2] Create the system-line component for command outcomes (`Cancelled by reply from {email}`, seat variant, awaiting confirmation, refused — host view only) per contracts/notices.md → Conversation system lines in `apps/web/modules/bookings/components/BookingConversationSystemLine.tsx` and render it from `apps/web/modules/bookings/components/BookingConversationMessage.tsx`
- [ ] T113 [US2] Add US2 strings (`booking_replies_cancelled_by_reply`, `booking_replies_seat_cancelled_by_reply`, `booking_replies_cancel_awaiting_confirmation`, `booking_replies_command_refused`, `booking_replies_action_link_*`, `booking_replies_notice_not_permitted`, `_booking_ended`, `_booking_cancelled`, `_booking_rejected`, `_cancelling_disabled`, `_reason_required`, `_multiple_seats`, `_action_failed`) to `packages/i18n/locales/en/common.json`
- [ ] T114 [US2] Add Playwright scenarios for US2 (authenticated attendee CANCEL with reason; unauthenticated CANCEL ⇒ action-link email) in `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Host confirms or declines a request by reply (Priority: P1)

**Goal**: Only the booking owner, with authenticated mail and a token match, can CONFIRM/DECLINE; the result is identical to the request email's buttons. Everyone else's attempt is a message (+ notice without buttons); a forged host gets the buttons at the host's account email.

**Independent Test**: Event requiring confirmation; host pipes `CONFIRM` (authenticated) ⇒ ACCEPTED with normal emails/calendar event; attendee and outside `CONFIRM` ⇒ still PENDING (quickstart.md scenarios 11–13).

### Tests for User Story 3 ⚠️

- [ ] T115 [P] [US3] Write unit tests for the extracted `BookingConfirmationService` covering the behaviours tested today through `confirm.handler.ts` (confirm, reject with reason, recurring, paid, already-handled) in `packages/features/bookings/services/BookingConfirmationService.test.ts`
- [ ] T116 [P] [US3] Write unit tests for `getBookingRequestActionLinks` (same Confirm/Decline URLs as today for both the v1 and v2 request emails) in `packages/emails/lib/getBookingRequestActionLinks.test.ts`
- [ ] T117 [P] [US3] Extend `packages/features/booking-replies/services/BookingReplyCommandService.test.ts` with CONFIRM/DECLINE cases (host + auth ⇒ `confirm(...)` with `actor: owner`; non-host ⇒ message + `host_only` notice without buttons; `TEAM_MEMBER` ⇒ `host_only`; forged host ⇒ `AWAITING_LINK` and link email to `User.email`; `already_confirmed`; `not_pending`; `confirm_failed`)
- [ ] T118 [US3] Write the integration test for CONFIRM/DECLINE by reply (host confirm, host decline with reason, attendee and outside attempts leave PENDING, unauthenticated host ⇒ buttons to account email) in `packages/features/booking-replies/services/BookingReplyConfirmFlow.integration-test.ts`

### Implementation for User Story 3

- [ ] T119 [US3] Extract the body of `confirm.handler.ts` into `BookingConfirmationService.confirm({ bookingId, confirmed, reason, actor, actionSource })` with no tRPC context, throwing `ErrorWithCode`, in `packages/features/bookings/services/BookingConfirmationService.ts`, plus `packages/features/bookings/di/BookingConfirmationService.module.ts` and `packages/features/bookings/di/BookingConfirmationService.container.ts` (research.md R12; behaviour-preserving)
- [ ] T120 [US3] Make `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` a thin wrapper around `BookingConfirmationService` keeping its exported signature (gate G-13), and run the existing confirm handler tests
- [ ] T121 [P] [US3] Switch `apps/web/app/api/link/route.ts` to call `BookingConfirmationService` instead of the tRPC caller
- [ ] T122 [P] [US3] Switch `apps/web/app/api/verify-booking-token/route.ts` to call `BookingConfirmationService` instead of the tRPC caller
- [ ] T123 [US3] Move the Confirm/Decline link builder out of `packages/emails/src/templates/OrganizerRequestEmail.tsx` and `packages/emails/src/templates/OrganizerRequestEmailV2.tsx` into `packages/emails/lib/getBookingRequestActionLinks.ts` (respects the `organizer-request-email-v2` flag) and use it from both templates
- [ ] T124 [US3] Add the CONFIRM/DECLINE variant (Confirm + Decline buttons from `getBookingRequestActionLinks`, only ever sent to the owner's account email) to `packages/emails/src/templates/BookingReplyActionLinkEmail.tsx` and `packages/emails/templates/booking-reply-action-link-email.ts`
- [ ] T125 [US3] Render Confirm/Decline buttons in notices only when `recipient.kind === HOST ∧ booking.status === PENDING` in `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`
- [ ] T126 [US3] Implement the CONFIRM/DECLINE path in `packages/features/booking-replies/services/BookingReplyCommandService.ts` (only `HOST` via token; pre-checks `already_confirmed` / `not_pending` / ended / cancelled / rejected; authenticated ⇒ `getBookingConfirmationService().confirm({ …, actor: owner, actionSource: "EMAIL_REPLY" })`; otherwise link email; outcome in `data-model.md` `BookingReplyMessage.commandStatus` and `BookingReplyMessage.commandRefusalReason`; audit with `EMAIL_REPLY`)
- [ ] T127 [US3] Add `host_only`, `already_confirmed`, `not_pending` and `confirm_failed` handling to `packages/features/booking-replies/services/BookingReplyNoticeService.ts`
- [ ] T128 [US3] Add confirm/decline system lines ("Confirmed by reply from {email}", "Declined by reply from {email}", "Confirmation requested by reply, awaiting confirmation") to `apps/web/modules/bookings/components/BookingConversationSystemLine.tsx`
- [ ] T129 [US3] Add US3 strings (`booking_replies_confirmed_by_reply`, `booking_replies_declined_by_reply`, `booking_replies_confirm_awaiting_confirmation`, `booking_replies_notice_host_only`, `_already_confirmed`, `_not_pending`) to `packages/i18n/locales/en/common.json`
- [ ] T130 [US3] Add Playwright scenarios for US3 (host CONFIRM; attendee CONFIRM stays PENDING) in `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: All P1 stories work independently.

---

## Phase 6: User Story 4 - One thread per seated session (Priority: P2)

**Goal**: Host messages reach every seat; seat-attendee messages go to the whole session only when "Show attendees" is on; with hidden attendees nobody learns about other seats (D3, G5).

**Independent Test**: Seated event, "Show attendees" off, 3 seats; host message reaches all three; seat 1's message reaches only the host; seat 2's page doesn't show it; seat emails say "<host> and the other attendees of this session" (quickstart.md scenarios 14–15).

### Tests for User Story 4 ⚠️

- [ ] T131 [P] [US4] Extend `packages/features/booking-replies/lib/resolveRecipients.test.ts` with seated cases (host ⇒ every seat as `EVERYONE`; shown attendees ⇒ `SESSION`; hidden ⇒ `SEAT_GROUP` host + own seat guests only; 20 seats, no O(n²))
- [ ] T132 [P] [US4] Extend `packages/features/booking-replies/lib/conversationLine.test.ts` with the hidden-session line (no names or addresses of other seats) and the shown-session line
- [ ] T133 [P] [US4] Extend `packages/features/booking-replies/services/BookingReplyConversationService.test.ts` with seat viewers (`SEAT_GROUP` only for the matching `seatReferenceUid`, `SESSION` for any seat, other seat attendees' emails never shown when hidden)
- [ ] T134 [US4] Write the seated integration test (hidden: seat message host-only and invisible to other seats; shown: whole session; host broadcast: separate email per seat with each seat's own links) in `packages/features/booking-replies/services/BookingReplySeatedFlow.integration-test.ts`

### Implementation for User Story 4

- [ ] T135 [US4] Implement the seated branches of `resolveRecipients` per FR-019 / research.md R15–R16, setting `data-model.md` `BookingReplyMessage.audience` and `BookingReplyMessage.seatReferenceUid` (seat guests modelled as an empty group, research.md R7) in `packages/features/booking-replies/lib/resolveRecipients.ts`
- [ ] T136 [US4] Implement the hidden/shown session variants of `conversationLineFor` in `packages/features/booking-replies/lib/conversationLine.ts`
- [ ] T137 [US4] Build per-seat `CalendarEvent` views (seat's own `seatReferenceUid` links, no other seat's attendee data when hidden) for relays in `packages/features/booking-replies/services/BookingReplyRelayService.ts`
- [ ] T138 [US4] Apply `SESSION` / `SEAT_GROUP` visibility and seat-aware `senderEmail` masking in `listForViewer` in `packages/features/booking-replies/services/BookingReplyConversationService.ts`
- [ ] T139 [US4] Pass the viewer's `seatReferenceUid` from the booking page URL into `listForViewer` in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`
- [ ] T140 [US4] Add `booking_replies_in_this_conversation_hidden` and seat kind badge strings to `packages/i18n/locales/en/common.json`
- [ ] T141 [US4] Add a Playwright scenario for a hidden-attendee seated session in `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: Seated sessions follow FR-019/FR-021/FR-024 without new visibility.

---

## Phase 7: User Story 5 - Replies that can't be used are handled safely (Priority: P2)

**Goal**: Auto-replies, bounces, typos, unknown/disabled addresses, duplicates and loops are handled without spam and without losing real replies.

**Independent Test**: Pipe an OOO reply, a bounce, an unknown token, `CONFRIM`, and 51 messages in a day to one booking; each produces the expected outcome (quickstart.md scenarios 16–20).

### Tests for User Story 5 ⚠️

- [ ] T142 [P] [US5] Extend `packages/features/booking-replies/lib/parseCommand.test.ts` with near-miss detection (Damerau–Levenshtein ≤ 2 on the first word only: `CONFRIM`, `CANCLE`, `DECILNE`; ordinary words not flagged)
- [ ] T143 [P] [US5] Extend `packages/features/booking-replies/services/BookingReplyNoticeService.test.ts` with the FR-033 notice (one per address per UTC day; never for automatic mail; body has no booking data) and the `misspelt_command` notice (buttons only for host ∧ PENDING)
- [ ] T144 [US5] Write the safety integration test (automatic fixtures ⇒ `IGNORED/automatic`, nothing saved or sent; 51st message ⇒ `CAPPED`, saved, not relayed; unknown token ⇒ one notice, second same-day reply ⇒ none; disabled host ⇒ notice; duplicate delivery processed once; command on ended booking ⇒ notice; failing send retried and final attempt ⇒ `FAILED`) in `packages/features/booking-replies/services/BookingReplySafety.integration-test.ts`

### Implementation for User Story 5

- [ ] T145 [US5] Add `isNearMissCommand(firstWord)` (Damerau–Levenshtein ≤ 2, research.md R17) to `packages/features/booking-replies/lib/parseCommand.ts`
- [ ] T146 [P] [US5] Create the React and class templates for the "This address no longer accepts replies" email (no booking data, no token Reply-To, `Auto-Submitted: auto-replied`, `Precedence: auto_reply`) in `packages/emails/src/templates/BookingReplyNoLongerAcceptsEmail.tsx` and `packages/emails/templates/booking-reply-no-longer-accepts-email.ts`, and add `sendBookingReplyNoLongerAcceptsEmail(...)` to `packages/emails/email-manager.ts`
- [ ] T147 [P] [US5] Add `claimSenderNotice(senderEmail, day)` (`INSERT … ON CONFLICT DO NOTHING`, returns whether inserted) to `packages/features/booking-replies/repositories/BookingReplyInboundEmailRepository.ts` per `data-model.md` `BookingReplySenderNotice.senderEmail` and `BookingReplySenderNotice.day`
- [ ] T148 [US5] Add `sendNoLongerAccepts({ senderEmail, automatic })` (throttled via `claimSenderNotice`) and `misspelt_command` handling to `packages/features/booking-replies/services/BookingReplyNoticeService.ts`
- [ ] T149 [US5] Wire `onUnknownTokenOrDisabled` to `sendNoLongerAccepts` (`IGNORED/unknown_token`, `IGNORED/disabled`) and the misspelt keyword path (save + relay as message + notice to recognised sender) in `packages/features/booking-replies/services/BookingReplyInboundProcessor.ts`
- [ ] T150 [US5] Return `relayPausedToday` (owner only, from `data-model.md` `BookingReplyThread.relayDay` / `BookingReplyThread.relayCount`) from `listForViewer` in `packages/features/booking-replies/services/BookingReplyConversationService.ts` and include it in `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts`
- [ ] T151 [US5] Render the "Relaying paused until tomorrow (UTC)" line for `CAPPED` messages and `relayPausedToday` (host view only) in `apps/web/modules/bookings/components/BookingConversationSystemLine.tsx` and `apps/web/modules/bookings/components/BookingConversation.tsx`
- [ ] T152 [US5] Add US5 strings (`booking_replies_no_longer_accepts`, `booking_replies_notice_misspelt_command`, `booking_replies_relay_paused`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Unusable replies never loop, spam or get lost.

---

## Phase 8: User Story 6 - Hosts control the feature (Priority: P2)

**Goal**: An account toggle and an event-type toggle (both default on) turn reply addresses off; replies to older emails then get the FR-033 notice.

**Independent Test**: Turn the account toggle off ⇒ new booking emails have no reply address and replies to old ones get the notice; turn it on and one event type off ⇒ only that event type loses the address (quickstart.md scenario 1).

### Tests for User Story 6 ⚠️

- [ ] T153 [P] [US6] Extend `packages/trpc/server/routers/viewer/me/get.handler.test.ts` to assert `bookingRepliesEnabled` and `bookingRepliesAvailable` (TD7) are returned
- [ ] T154 [P] [US6] Write a test that `updateProfile` persists `bookingRepliesEnabled` in `packages/trpc/server/routers/viewer/me/updateProfile.handler.test.ts`

### Implementation for User Story 6

- [ ] T155 [P] [US6] Add optional `bookingRepliesEnabled: z.boolean()` to `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts` (`data-model.md` `User.bookingRepliesEnabled`)
- [ ] T156 [P] [US6] Select `bookingRepliesEnabled` in the relevant `UserRepository` selects in `packages/features/users/repositories/UserRepository.ts`
- [ ] T157 [US6] Return `bookingRepliesEnabled` and `bookingRepliesAvailable` (flag ∧ instance configured, TD7) from `packages/trpc/server/routers/viewer/me/get.handler.ts` (depends on T156)
- [ ] T158 [US6] Add the "Let people reply to booking emails" `SettingsToggle` (default on) to `apps/web/modules/settings/my-account/general-view.tsx`
- [ ] T159 [P] [US6] Add optional `bookingRepliesEnabled` to the event-type update input in `packages/trpc/server/routers/viewer/eventTypes/types.ts` (`data-model.md` `EventType.bookingRepliesEnabled`)
- [ ] T160 [P] [US6] Select `bookingRepliesEnabled` in event-type selects in `packages/features/eventtypes/repositories/eventTypeRepository.ts` and `packages/lib/server/eventTypeSelect.ts`
- [ ] T161 [P] [US6] Add `bookingRepliesEnabled` to the form defaults in `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts`
- [ ] T162 [P] [US6] Add `bookingRepliesEnabled` to `allManagedEventTypeProps` in `packages/prisma/zod-utils.ts`
- [ ] T163 [US6] Add the `Controller name="bookingRepliesEnabled"` + `SettingsToggle` (pattern of `hideOrganizerEmail`; disabled and shown off with a "follows your account setting" hint when the user setting is off; hidden when `bookingRepliesAvailable` is false) in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`
- [ ] T164 [US6] Add US6 strings (`booking_replies_user_setting_title`, `booking_replies_user_setting_description`, `booking_replies_event_type_setting_title`, `booking_replies_event_type_setting_description`, `booking_replies_follows_account_setting`) to `packages/i18n/locales/en/common.json`
- [ ] T165 [US6] Add a Playwright scenario toggling the account setting off and checking the next booking email has no reply address in `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: Hosts can opt out at account and event-type level.

---

## Phase 9: User Story 7 - Operators set up inbound mail and troubleshoot it (Priority: P3)

**Goal**: Instance admins see the configured providers, domain, per-provider setup steps (incl. Postfix/Exim snippets) and the last 50 inbound emails; logs expire after 30 days.

**Independent Test**: As admin, open Settings → Admin → Booking Replies with each provider configured in turn; details match; last 50 inbound emails listed with status; non-admins are denied (quickstart.md scenarios 21–24; endpoint auth and provider migration in 21–22 are already delivered by Phase 2 and re-verified here).

### Tests for User Story 7 ⚠️

- [ ] T166 [P] [US7] Write unit tests for `BookingReplyAdminService.getStatus` (instance off when no domain; per-provider `configured` and route URL; last 50 desc; no secrets, bodies or payloads) in `packages/features/booking-replies/services/BookingReplyAdminService.test.ts`
- [ ] T167 [P] [US7] Write a test for the cleanup cron (auth required; deletes inbound log rows > 30 days and sender notices > 2 days, keeps newer ones) in `apps/web/app/api/cron/booking-replies-cleanup/route.test.ts`

### Implementation for User Story 7

- [ ] T168 [P] [US7] Add `listRecent(limit)` (select → `BookingReplyInboundEmailLogDto`, ordered by `receivedAt` desc), `deleteOlderThan(date)` and `deleteSenderNoticesOlderThan(date)` to `packages/features/booking-replies/repositories/BookingReplyInboundEmailRepository.ts` (`data-model.md` `BookingReplyInboundEmail.receivedAt`, `BookingReplySenderNotice.day`)
- [ ] T169 [US7] Implement `BookingReplyAdminService.getStatus()` → `{ status: BookingReplyStatusDto; recent: BookingReplyInboundEmailLogDto[] }` in `packages/features/booking-replies/services/BookingReplyAdminService.ts`, plus `packages/features/booking-replies/di/BookingReplyAdminService.module.ts` and `.container.ts`
- [ ] T170 [US7] Add the `authedAdminProcedure` handler in `packages/trpc/server/routers/viewer/admin/bookingReplies/getStatus.handler.ts` and register `bookingReplies.getStatus` in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [ ] T171 [US7] Create the admin page with the `UserPermissionRole.ADMIN` check in `page.tsx` in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`
- [ ] T172 [US7] Create the admin view (status, providers, route URLs, per-provider setup steps for Postmark/Mailgun/SendGrid/own mail server, Postfix and Exim pipe snippets as code blocks, advice to strip inbound `Authentication-Results` with the operator's authserv-id, table of the last 50 inbound emails) in `apps/web/modules/settings/admin/booking-replies-view.tsx`
- [ ] T173 [US7] Add the `{ name: "booking_replies", href: "/settings/admin/booking-replies" }` admin nav entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [ ] T174 [US7] Create the cleanup cron (existing `CRON_API_KEY` / `CRON_SECRET` auth pattern) in `apps/web/app/api/cron/booking-replies-cleanup/route.ts` and schedule `"30 3 * * *"` in `apps/web/vercel.json` (FR-042)
- [ ] T175 [US7] Add US7 strings (`booking_replies` nav label, admin page headings, status labels, per-provider setup prose, table column headers, "Booking Replies is off for this instance") to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T176 [P] Audit every new logger call in `packages/features/booking-replies/` and `apps/web/app/api/booking-replies/` to confirm no message bodies or secrets are logged (FR-044) and fix any that are
- [ ] T177 [P] Confirm the reply token never appears in tRPC outputs or page props by adding assertions to `packages/features/booking-replies/services/BookingReplyConversationService.test.ts`
- [ ] T178 Run `TZ=UTC yarn vitest run packages/features/booking-replies packages/emails/templates --coverage` and add tests until new code in `packages/features/booking-replies/` is ≥ 80% covered
- [ ] T179 Run `yarn type-check:ci --force` and `yarn biome check --write .` from the repository root and fix all findings
- [ ] T180 Walk through every scenario in `specs/001-booking-replies/quickstart.md` against a local instance using the `mta` route and record results in the PR description
- [ ] T181 Split the work into the draft PR sequence from plan.md → Delivery sequence (each ≤ 500 lines / ≤ 10 code files, conventional-commit titles) and list the ⚠ sign-off items (postal-mime, schema, multi-package change, Postmark authserv-id default) in each relevant PR body

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
  - Schema T006 → T007 → T008 → T009–T011 (T012 parallel) → T013; everything touching Prisma types waits for T013
  - Pure-lib tests T018–T028 → implementations T029–T040
  - Repositories T041–T044 → DI T045 → T046
  - Outbound T047 → T049; T050 → T051 → T052/T053 → T054
  - Inbound T055–T058 → T059–T063 → T064 → T065 (also needs T042, T069) → T066 → T068
  - Tasker T069 → T070 → T072 → T073
- **US1 (Phase 3)**: Depends on Phase 2 only
- **US2 (Phase 4)**: Depends on Phase 2; integrates with US1's processor (`handleMessage` for refused commands) and message list item. Can start after Phase 2 if T090 and T096 land first
- **US3 (Phase 5)**: Depends on Phase 2 and on US2's CommandService, NoticeService and email templates (T105–T109). The `BookingConfirmationService` extraction (T115, T119–T123) has no feature dependency and can start right after Setup
- **US4 (Phase 6)**: Depends on US1 (resolveRecipients, RelayService, ConversationService)
- **US5 (Phase 7)**: Depends on US1 (relay) and US2 (NoticeService)
- **US6 (Phase 8)**: Depends only on Phase 2 (columns + AddressService); can run in parallel with US1–US5
- **US7 (Phase 9)**: Depends only on Phase 2 (log table, config); can run in parallel with US1–US6
- **Polish (Phase 10)**: Depends on all desired stories

### User Story Dependency Graph

```text
Setup ─► Foundational ─┬─► US1 (P1, MVP) ─┬─► US4 (P2)
                       │                  └─► US2 (P1) ─┬─► US3 (P1)
                       │                                └─► US5 (P2)
                       ├─► US6 (P2)   (independent)
                       └─► US7 (P3)   (independent)
BookingConfirmationService extraction (T115, T119–T123) ─► US3
```

### Within Each User Story

- Tests are written first and must fail before implementation
- Pure libs → repositories → services → tRPC/route → UI → i18n → E2E
- Edits to the same file (`BookingReplyInboundProcessor.ts`, `email-manager.ts`, `common.json`, `booking-replies.e2e.ts`) are sequential across stories

### Parallel Opportunities

- Setup: T002–T005
- Foundational: all pure-lib tests T018–T028, then implementations T029–T039; repositories T041–T044; adapter tests T055–T058 and adapters T060–T063; T047, T050, T052/T053; pipe script T067
- US1: T074–T079 tests; T081–T086 implementation; T093/T094; T096
- US2: T102/T103; T105/T106; T112
- US3: T115–T117; T121/T122
- US4: T131–T133
- US5: T142/T143; T146/T147
- US6: T153/T154; T155, T156, T159–T162
- US7: T166/T167; T168
- Different developers: US6 and US7 in parallel with US1; the confirmation-service extraction in parallel with Phase 2

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Unit tests for cleanReplySenderName in packages/features/booking-replies/lib/cleanReplySenderName.test.ts"
Task: "Unit tests for non-seated resolveRecipients in packages/features/booking-replies/lib/resolveRecipients.test.ts"
Task: "Unit tests for conversationLineFor in packages/features/booking-replies/lib/conversationLine.test.ts"
Task: "Unit tests for BookingReplyRelayService in packages/features/booking-replies/services/BookingReplyRelayService.test.ts"
Task: "Unit tests for BookingReplyConversationService in packages/features/booking-replies/services/BookingReplyConversationService.test.ts"

# Pure modules and repository additions together:
Task: "Implement cleanReplySenderName in packages/features/booking-replies/lib/cleanReplySenderName.ts"
Task: "Implement resolveRecipients in packages/features/booking-replies/lib/resolveRecipients.ts"
Task: "Implement conversationLineFor in packages/features/booking-replies/lib/conversationLine.ts"
Task: "Add reserveRelaySlot in packages/features/booking-replies/repositories/BookingReplyThreadRepository.ts"
Task: "Add delivery methods in packages/features/booking-replies/repositories/BookingReplyMessageRepository.ts"
Task: "Create React relay template in packages/emails/src/templates/BookingReplyRelayEmail.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "CANCEL path tests in packages/features/booking-replies/services/BookingReplyCommandService.test.ts"
Task: "Notice targeting tests in packages/features/booking-replies/services/BookingReplyNoticeService.test.ts"
Task: "Action-link email templates in packages/emails/src/templates/BookingReplyActionLinkEmail.tsx + packages/emails/templates/booking-reply-action-link-email.ts"
Task: "Notice email templates in packages/emails/src/templates/BookingReplyNoticeEmail.tsx + packages/emails/templates/booking-reply-notice-email.ts"
```

## Parallel Example: User Story 3

```bash
Task: "BookingConfirmationService tests in packages/features/bookings/services/BookingConfirmationService.test.ts"
Task: "getBookingRequestActionLinks tests in packages/emails/lib/getBookingRequestActionLinks.test.ts"
Task: "Switch apps/web/app/api/link/route.ts to BookingConfirmationService"
Task: "Switch apps/web/app/api/verify-booking-token/route.ts to BookingConfirmationService"
```

## Parallel Example: User Story 4

```bash
Task: "Seated resolveRecipients tests in packages/features/booking-replies/lib/resolveRecipients.test.ts"
Task: "Hidden-session line tests in packages/features/booking-replies/lib/conversationLine.test.ts"
Task: "Seat viewer tests in packages/features/booking-replies/services/BookingReplyConversationService.test.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Near-miss tests in packages/features/booking-replies/lib/parseCommand.test.ts"
Task: "FR-033 notice tests in packages/features/booking-replies/services/BookingReplyNoticeService.test.ts"
Task: "No-longer-accepts email templates in packages/emails/src/templates/BookingReplyNoLongerAcceptsEmail.tsx"
Task: "claimSenderNotice in packages/features/booking-replies/repositories/BookingReplyInboundEmailRepository.ts"
```

## Parallel Example: User Story 6

```bash
Task: "updateProfile schema field in packages/trpc/server/routers/viewer/me/updateProfile.schema.ts"
Task: "UserRepository selects in packages/features/users/repositories/UserRepository.ts"
Task: "Event-type input in packages/trpc/server/routers/viewer/eventTypes/types.ts"
Task: "Event-type selects in packages/features/eventtypes/repositories/eventTypeRepository.ts"
Task: "Form default in packages/platform/atoms/event-types/hooks/useEventTypeForm.ts"
Task: "Managed props in packages/prisma/zod-utils.ts"
```

## Parallel Example: User Story 7

```bash
Task: "Admin service tests in packages/features/booking-replies/services/BookingReplyAdminService.test.ts"
Task: "Cleanup cron test in apps/web/app/api/cron/booking-replies-cleanup/route.test.ts"
Task: "Repository list/cleanup methods in packages/features/booking-replies/repositories/BookingReplyInboundEmailRepository.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (schema, reply addresses, endpoints, processor skeleton)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1–6 with the `mta` route
5. Demo behind the `booking-replies` flag (off by default)

### Incremental Delivery

1. Setup + Foundational → reply addresses on mail, inbound accepted and logged
2. + US1 → Conversation and relay (MVP)
3. + US2 → CANCEL by reply
4. + US3 → CONFIRM/DECLINE by reply (all P1 done → beta candidate)
5. + US4 → seated sessions; + US5 → safety; + US6 → settings UI (GA requirements)
6. + US7 → admin page and log retention
7. Each increment ships as the draft PRs from plan.md → Delivery sequence, each ≤ 500 lines / ≤ 10 code files

### Parallel Team Strategy

1. Team completes Setup + Foundational together (one developer may start the `BookingConfirmationService` extraction in parallel)
2. Then: Developer A → US1 then US4; Developer B → US2 then US3 then US5; Developer C → US6 and US7

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a spec user story for traceability
- `packages/features` must never import `@calcom/trpc`; Prisma only in repositories; `select` not `include`; `ErrorWithCode` outside tRPC; no `as any`; direct (non-barrel) imports
- Commit after each task or logical group with conventional-commit messages
- Stop at any checkpoint to validate a story on its own
