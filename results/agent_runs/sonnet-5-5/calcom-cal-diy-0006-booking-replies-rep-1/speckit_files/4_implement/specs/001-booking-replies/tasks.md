---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (inbound-http.md, trpc.md, email-format.md, configuration.md), quickstart.md

**Tests**: Included. plan.md (Testing) commits to Vitest unit tests per service and per route, one test per command path, and spec SC-004/SC-005/SC-007 are security and redaction guarantees that need automated tests. Run with `TZ=UTC yarn vitest run <path>`.

**Organization**: Grouped by user story. Per plan.md the work ships as an ordered series of layered PRs (each under ~500 lines / 10 files, behind the `booking-replies` flag): PR1 = Phase 1+2 schema/flag/settings plumbing, PR2 = reply address + subject (US1 outgoing part), PR3 = ingestion (Direct route in US1, other routes in US7), PR4 = processing + relay (US1), PR5 = commands (US2, US3), PR6 = Conversation UI (US4), PR7 = admin page + script + docs (US7). Phase 10 closes with the checks.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1..US7, matching spec.md
- `data-model.md` is the canonical source for field constraints; tasks cite `data-model.md` `Entity.field` instead of repeating them.

## Path Conventions

Monorepo paths from plan.md: `packages/features/booking-replies/` (vertical slice), `apps/web/app/api/inbound-email/`, `packages/trpc/server/routers/viewer/bookingReplies/`, `apps/web/modules/booking-replies/`, `packages/emails/`, `packages/prisma/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, config surface and skeleton.

- [X] T001 Add `mailparser`, `html-to-text` and their `@types/*` packages to `packages/features/package.json` and update `yarn.lock` (decision recorded in research.md R-09; call out in PR description because new dependencies are an "ask first" item)
- [X] T002 [P] Add the new variables from contracts/configuration.md (`BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER`, `POSTMARK_INBOUND_SECRET`, `MAILGUN_SIGNING_KEY`, `SENDGRID_INBOUND_SECRET`, `BOOKING_REPLIES_DIRECT_TRUSTED_CIDRS`, `BOOKING_REPLIES_DIRECT_AUTHSERV_ID`) with short comments to `.env.example`, and declare them in `turbo.json` `globalEnv`/the repo's env allow-list if one exists
- [X] T003 [P] Create the directory skeleton from plan.md under `packages/features/booking-replies/` (`di/`, `repositories/`, `services/`, `lib/providers/`, `tasker/`) with `lib/constants.ts` holding shared constants (10,000 char limit, 50 relays/day, 30-day retention, 3 attempts, notice rate limit)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag, DTOs, repositories, DI, task registration and shared services every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Extend `packages/prisma/schema.prisma`: `Booking.replyToken` plus `messages`/`inboundEmails` relations, models `BookingMessage` and `InboundEmail`, and enums `BookingMessageSenderRole`, `BookingMessageCommand`, `BookingMessageSource`, `InboundEmailProvider`, `InboundEmailStatus`, `InboundEmailMatchMethod`. Fields, types, nullability, indexes and delete behaviour follow `data-model.md` `Booking.replyToken`, `BookingMessage.bookingId`, `BookingMessage.senderRole`, `BookingMessage.body`, `BookingMessage.command`, `BookingMessage.source`, `BookingMessage.inboundEmailId`, `BookingMessage.relayedAt`, `InboundEmail.provider`, `InboundEmail.dedupeKey`, `InboundEmail.receivedAt`, `InboundEmail.subject`, `InboundEmail.authResults`, `InboundEmail.status`, `InboundEmail.matchMethod`, `InboundEmail.bookingId`, `InboundEmail.rawPayload`
- [X] T005 Create migration `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` for T004 and seed the `booking-replies` Feature row (`enabled=false`, `OPERATIONAL`) per `agents/rules/data-prisma-feature-flags.md`; then run `yarn prisma generate`
- [X] T006 [P] Add `"booking-replies"` to `AppFlags` in `packages/features/flags/config.ts`
- [X] T007 [P] Extend `userMetadata` and `eventTypeMetaDataSchema` with optional boolean `bookingReplies` in `packages/prisma/zod-utils.ts` (settings semantics: `data-model.md` "Settings (no new columns)")
- [X] T008 [P] Add `"EMAIL_REPLY"` to `ActionSourceSchema`/`ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts`; check whether the stored audit source is a Postgres enum and, if so, add its value to the T005 migration (research.md R-04)
- [X] T009 [P] Create DTOs with Zod schemas in `packages/lib/dto/BookingMessageDto.ts` (`BookingMessageViewDto`, `ParticipantsLineDto`, string-literal unions for role/command/source) and `packages/lib/dto/InboundEmailDto.ts` (`InboundMailDto` per contracts/inbound-http.md, `InboundEmailLogDto` without body or `rawPayload`)
- [X] T010 [P] Create `PrismaBookingMessageRepository` in `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` (create, list by booking ordered by `createdAt`, count relayed in last 24 h, mark relayed; `select` only, no business logic)
- [X] T011 [P] Create `PrismaInboundEmailRepository` in `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts` (insert returning conflict on `InboundEmail.dedupeKey`, update status/match/error and null `InboundEmail.rawPayload`, list latest 50 excluding `rawPayload`, delete older than 30 days, null leftover `rawPayload`)
- [X] T012 [P] Add booking lookups to the existing `BookingRepository` (`packages/features/bookings/repositories/BookingRepository.ts`): `findByReplyToken`, `findById` for subject matching, `findByIdIncludeParticipants` (host, attendees, seats, event type `seatsShowAttendees`/metadata), and `setReplyToken` (only if null)
- [X] T013 Create DI tokens and modules/containers following `agents/rules/patterns-dependency-injection.md`: `packages/features/booking-replies/di/tokens.ts` (+ spread into `packages/features/di/tokens.ts`), `PrismaBookingMessageRepository.module.ts`, `PrismaInboundEmailRepository.module.ts`; service modules/containers are added next to each service in later tasks
- [X] T014 [P] Implement `BookingReplyAddressService` in `packages/features/booking-replies/services/BookingReplyAddressService.ts`: lazy `Booking.replyToken` creation (random generation and format per `data-model.md` `Booking.replyToken`, research.md R-01), build/parse `reply+<token>@<domain>`, and `isEnabled(booking)` = flag ∧ `BOOKING_REPLIES_INBOUND_DOMAIN` ∧ host setting ≠ false ∧ event-type setting ≠ false (FR-001, FR-002, FR-023, FR-025); DI module + container
- [X] T015 [P] Implement `parseAuthResults.ts` in `packages/features/booking-replies/lib/parseAuthResults.ts` producing `{spf,dkim,dmarc,alignedDomain}` and `isCorroborated()` per research.md R-07 (FR-020); only trusts a Direct `Authentication-Results` whose authserv-id equals `BOOKING_REPLIES_DIRECT_AUTHSERV_ID`
- [X] T016 [P] Implement `ReplyParserService` in `packages/features/booking-replies/services/ReplyParserService.ts`: HTML→text, quote/signature stripping (`>`, "On … wrote:", "Am … schrieb:", Outlook headers, `-- `, our relay separator line), truncation flag at the limit in `data-model.md` `BookingMessage.body`, attachment count, and command detection (first word CANCEL/CONFIRM/DECLINE, case-insensitive, trailing punctuation tolerated, rest of first line = reason; FR-006, FR-007)
- [X] T017 [P] Implement `SenderIdentityService` in `packages/features/booking-replies/services/SenderIdentityService.ts`: role resolution by From address (host account email or verified secondary email = HOST; attendee/guest/seat attendee emails; else OUTSIDE; other team members = OUTSIDE; FR-008) returning `{role,email,attendeeId?,seatReferenceUid?,corroborated}` with roles per `data-model.md` `BookingMessage.senderRole`, plus the permission matrix (FR-009); DI module + container
- [X] T018 Implement `BookingMatcherService` in `packages/features/booking-replies/services/BookingMatcherService.ts`: match by token in To/Cc, then `[#id]` in subject, then References/In-Reply-To; record the method (values per `data-model.md` `InboundEmail.matchMethod`; FR-004); depends on T012
- [X] T019 Implement `BookingConversationService` in `packages/features/booking-replies/services/BookingConversationService.ts`: `getVisibilityContext(booking, viewer)` (hidden attendees → "An attendee" and host + count, R-11, FR-016), list/post messages, daily relay cap query (FR-019); DI module + container; depends on T010, T012
- [X] T020 Register tasker types `processInboundEmail` and `relayBookingMessage` (payload = row id / message id + recipient only, no bodies) in `packages/features/tasker/tasker.ts` and create empty handler files `packages/features/tasker/tasks/processInboundEmail.ts` and `packages/features/tasker/tasks/relayBookingMessage.ts` that lazily import the services via the DI containers; enqueue with `maxAttempts: 3` (FR-024, R-06)
- [X] T021 [P] Unit tests for foundational pieces: `ReplyParserService.test.ts` (quotes, signatures, HTML-only, truncation, command edge cases such as "Please cancel" = message), `parseAuthResults.test.ts`, `SenderIdentityService.test.ts` (permission matrix, team member = outside), `BookingMatcherService.test.ts`, `BookingConversationService.test.ts` (hidden-attendee redaction), all beside their sources under `packages/features/booking-replies/`

**Checkpoint**: Schema, flag, repositories, shared services and task registration exist; user stories can begin.

---

## Phase 3: User Story 1 - Reply to a booking email and reach the other side (Priority: P1) 🎯 MVP

**Goal**: Every booking email carries one reply address and `[#id]`; a reply becomes a Conversation message relayed to the other people on the booking.

**Independent Test**: Quickstart steps 1–2: Reply-To and subject on the confirmation email; post a reply to the Direct route; host gets the relayed email and the stored message; host replies and the attendee gets it; sender never receives their own copy.

### Tests for User Story 1

- [X] T022 [P] [US1] Unit test for the shared Reply-To/subject helper in `packages/lib/getReplyToHeader.test.ts` (reply address replaces other Reply-To values only when enabled; `customReplyToEmail` keeps priority when disabled) and subject-suffix test in `packages/emails/lib/__tests__/bookingSubject.test.ts`
- [X] T023 [P] [US1] Unit test for `BookingReplyProcessorService` plain-message path in `packages/features/booking-replies/services/BookingReplyProcessorService.test.ts` (attendee→host, host→attendee, guests copied, sender excluded, no other recipient saves without error, duplicate delivery processed once)
- [X] T024 [P] [US1] Route test for the Direct route in `apps/web/app/api/inbound-email/direct/route.test.ts` (IP inside/outside `BOOKING_REPLIES_DIRECT_TRUSTED_CIDRS`, empty CIDRs rejects, 413, duplicate returns 200 without queueing)

### Implementation for User Story 1

- [X] T025 [US1] Extend `packages/lib/getReplyToHeader.ts` so that when replies are enabled the header is only the booking reply address (research.md R-10); add optional `bookingReplyAddress` and `bookingId` to `CalendarEvent` (`packages/types/Calendar.d.ts`) and populate them where events are built (via `BookingReplyAddressService.getOrCreateAddress`)
- [X] T026 [US1] Add a shared subject helper appending ` [#<booking id>]` and use it in all organizer and attendee booking email templates in `packages/emails/templates/*-email.ts` (scheduled, rescheduled, cancelled, request, declined, reminder, etc.; not workflow-authored emails; FR-003); depends on T025
- [X] T027 [US1] Implement `InboundEmailIngestService` in `packages/features/booking-replies/services/InboundEmailIngestService.ts`: compute `InboundEmail.dedupeKey` (Message-ID, else hash fallback, R-13), insert log row with `InboundEmail.status` QUEUED and `InboundEmail.rawPayload`, skip silently when the instance is off (200 ignored), enqueue `processInboundEmail`; DI module + container
- [X] T028 [P] [US1] Implement the Direct provider mapper `packages/features/booking-replies/lib/providers/direct.ts` (raw MIME via `mailparser` → `InboundMailDto`, optional `x-envelope-to`, authserv-id handling via T015)
- [X] T029 [US1] Implement Direct verification (client IP via `packages/lib/getIP.ts` against trusted CIDRs, fail closed) in `packages/features/booking-replies/services/InboundEmailVerificationService.ts` and the thin route `apps/web/app/api/inbound-email/direct/route.ts` (verify before parse, 10 MB limit, `200 {"ok":true}` per contracts/inbound-http.md); DI module + container
- [X] T030 [US1] Create `booking-message-email.ts` and `BookingMessageEmail.tsx` in `packages/emails/templates/` and `packages/emails/src/templates/` per contracts/email-format.md (From `"<name> via Cal.diy"` with sanitised display name, stored `Message-ID`, `Auto-Submitted`/`X-Auto-Response-Suppress`, subject with first 80 chars and `[#id]`, plain-escaped body, attachment note, separator line, booking details, "In this conversation" line, no action buttons) and add `sendBookingMessage` to `packages/emails/email-manager.ts`
- [X] T031 [US1] Implement `BookingReplyProcessorService` (plain-message path) in `packages/features/booking-replies/services/BookingReplyProcessorService.ts`: ignore auto-replies/bounces (FR-019), match (T018), identify sender (T017), apply the booking-number/reference-only rule (FR-005), parse (T016), store a message, enqueue one `relayBookingMessage` per recipient (everyone except sender; OUTSIDE senders → host only; seats share the slot; FR-015), update `InboundEmail.status`/`matchMethod`, null `InboundEmail.rawPayload` when finished; DI module + container
- [X] T032 [US1] Implement the handlers in `packages/features/tasker/tasks/processInboundEmail.ts` and `packages/features/tasker/tasks/relayBookingMessage.ts` (relay sets `BookingMessage.relayedAt`, honours the 50/day cap from T019, marks `InboundEmail.status` FAILED with a short `InboundEmail.error` after the third attempt)

**Checkpoint**: US1 works end to end via the Direct route and is independently testable (MVP).

---

## Phase 4: User Story 2 - Cancel a booking by replying (Priority: P1)

**Goal**: "CANCEL [reason]" from a verified person on the booking cancels it exactly like the email button.

**Independent Test**: Quickstart step 3: `CANCEL feeling unwell` with passing authentication cancels with that reason, normal emails go out, history shows source email reply; the same without authentication does not cancel and notifies the address on file.

### Tests for User Story 2

- [X] T033 [P] [US2] Command-permission and verification matrix test in `packages/features/booking-replies/services/BookingReplyCommandService.test.ts` for CANCEL (token match required, corroboration required, booking-number match never executes, seat attendee cancels own seat only, host cancels whole slot, ended/already cancelled/`disableCancelling`/reason-required refusals, unverified command not stored as a message)

### Implementation for User Story 2

- [X] T034 [US2] Implement CANCEL in `packages/features/booking-replies/services/BookingReplyCommandService.ts` by calling the existing `BookingCancelService`/`handleCancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts`) with `cancelledBy` = sender, `seatReferenceUid` for seat attendees and `actionSource: "EMAIL_REPLY"`; pre-checks exist only to produce precise sender notices (research.md R-03); record `BookingMessage.command` and `BookingMessage.commandOutcome` (FR-010, FR-011, FR-012); DI module + container
- [X] T035 [US2] Wire commands into `BookingReplyProcessorService` (`packages/features/booking-replies/services/BookingReplyProcessorService.ts`): execute only when matched by token and the sender is corroborated and permitted (FR-020); otherwise do not execute, do not publish as a message, and hand over to the notice path (T038/T041)
- [X] T036 [US2] Ensure the audit producer accepts the sender's email as a guest-style actor for `EMAIL_REPLY` (`packages/features/booking-audit/lib/makeActor.ts` and the cancel audit call) so history shows "Cancelled by reply from <address>"

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Confirm or decline a booking request by replying (Priority: P1)

**Goal**: Host-only CONFIRM / DECLINE [reason] behaves exactly like the buttons.

**Independent Test**: Quickstart step 4: host `CONFIRM` confirms and creates the calendar event; attendee, guest, seat attendee or outside `CONFIRM`/`DECLINE` changes nothing; host `CONFIRM` on an already confirmed booking is told so.

### Tests for User Story 3

- [X] T037 [P] [US3] Extend `BookingReplyCommandService.test.ts` with the CONFIRM/DECLINE matrix (host only, pending only, already confirmed, non-host refused and not published) and add `packages/features/bookings/lib/BookingConfirmService.test.ts` asserting the extracted service keeps the outcomes covered by the existing `confirm.handler.test.ts`

### Implementation for User Story 3

- [X] T038 [US3] Extract the body of `confirmHandler` in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/lib/BookingConfirmService.ts` (pure refactor; the handler becomes a thin caller; DI module + container; research.md R-03) and keep `confirm.handler.test.ts` passing
- [X] T039 [US3] Implement CONFIRM and DECLINE (with reason) in `BookingReplyCommandService.ts` through `BookingConfirmService`, host-only per FR-013, `actionSource: "EMAIL_REPLY"`, audit and `BookingMessage.commandOutcome` as in T034

**Checkpoint**: US1–US3 work independently.

---

## Phase 6: User Story 4 - Shared Conversation on the booking, including seated sessions (Priority: P2)

**Goal**: Conversation panel for hosts (booking details) and attendees (booking page), host can write from the panel, seats share one Conversation without leaking identities.

**Independent Test**: Quickstart step 5 and spec US4 independent test: 3-seat event with "Show attendees" off, no email or panel exposes another attendee; booking page without a valid seat reference and not host shows no Conversation.

### Tests for User Story 4

- [X] T040 [P] [US4] Router tests in `packages/trpc/server/routers/viewer/bookingReplies/listMessages.handler.test.ts` and `postMessage.handler.test.ts` (access by `bookingUid` + `seatReferenceUid` or host session, hidden-attendee redaction in `BookingMessageViewDto`, `senderEmail` only for host and outside addresses, host-only posting, panel post relays per FR-015) and a relay-email redaction test in `packages/emails/templates/__tests__/booking-message-email.test.ts` (SC-005)

### Implementation for User Story 4

- [X] T041 [US4] Create the tRPC router `packages/trpc/server/routers/viewer/bookingReplies/_router.tsx` with `listMessages` and `postMessage` handlers and zod schemas (input text limits per `data-model.md` `BookingMessage.body`; contracts/trpc.md), register it in the viewer router, and throw `ErrorWithCode` from services
- [X] T042 [P] [US4] Create `apps/web/modules/booking-replies/hooks/useBookingConversation.ts` (tRPC query/mutation) and `apps/web/modules/booking-replies/components/ConversationPanel.tsx` (messages in order, sender label, command outcome, truncation and attachment notes, "In this conversation" line, host composer; plain-text rendering only; direct imports from `@calcom/ui/components/*`)
- [X] T043 [US4] Render the panel in the host's booking details under `apps/web/modules/bookings/views/` and on the attendee booking page `apps/web/app/(booking-page-wrapper)/booking/[uid]/` (only with host session or valid seat reference; no account required for attendees; permission checks in `page.tsx`)
- [X] T044 [US4] Add all new UI strings (panel, relay email, notices, settings, admin) to `packages/i18n/locales/en/common.json` (FR-027)

**Checkpoint**: Conversation visible and writable; SC-005 covered.

---

## Phase 7: User Story 5 - Clear feedback when a reply cannot be acted on (Priority: P2)

**Goal**: Senders are told why a command failed; unknown/disabled addresses get one notice; auto-replies and loops are suppressed.

**Independent Test**: Spec US5 independent test: typo `CANCLE`, `CONFIRM` on confirmed booking, unknown token, out-of-office, 51st relay in a day.

### Tests for User Story 5

- [X] T045 [P] [US5] `BookingReplyNoticeService.test.ts` and `BookingReplyProcessorService` additions: typo command, failed host CONFIRM includes Confirm/Decline buttons only in the host's notice, outsiders get no booking details, unverified command notice goes to the address on file (never the From address), unknown/disabled token gets one rate-limited notice, auto-reply ignored, 51st relay saved but not relayed (SC-004, SC-007)

### Implementation for User Story 5

- [X] T046 [US5] Create `booking-reply-notice-email.ts` and `BookingReplyNoticeEmail.tsx` in `packages/emails/templates/` and `packages/emails/src/templates/` (variants: command failed, unverified command, unavailable; contracts/email-format.md) and add `sendBookingReplyNotice` to `packages/emails/email-manager.ts`
- [X] T047 [US5] Implement `BookingReplyNoticeService` in `packages/features/booking-replies/services/BookingReplyNoticeService.ts`: reason texts, recipient selection per FR-017/FR-020, buttons only for HOST while the booking awaits confirmation (FR-013), per-address rate limiting with `packages/lib/rateLimit.ts` (FR-018); DI module + container
- [X] T048 [US5] Hook notices into `BookingReplyProcessorService.ts`: unrecognised or failed commands, unverified commands, unknown token or disabled host/event type, daily-cap behaviour (save, skip relay), loop and auto-response suppression (`Auto-Submitted`, `Precedence`, `X-Auto-Response-Suppress`, bounces)

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 - Replies from any address and trusted matching (Priority: P2)

**Goal**: Replies from aliases or with a stripped tag still land, without granting power over a booking.

**Independent Test**: Spec US6 independent test: outside address reaches host only; stripped-tag reply from the attendee with `[#id]` joins the Conversation; neither runs a command; stranger matched by number is logged and ignored.

### Tests for User Story 6

- [X] T049 [P] [US6] Add cases to `BookingReplyProcessorService.test.ts` and `BookingMatcherService.test.ts`: OUTSIDE sender via token → host only; number/reference match with recognised sender → added; number/reference match with stranger → IGNORED and not stored; command on a non-token match → not executed; failing SPF/DKIM/DMARC plain message still accepted with results only in `InboundEmail.authResults`

### Implementation for User Story 6

- [X] T050 [US6] Verify and, where missing, complete in `BookingReplyProcessorService.ts` and `SenderIdentityService.ts`: FR-005 ignore rule with `InboundEmail.status` IGNORED and a short `InboundEmail.error`, outside-sender display "from sam@…" for the host, authentication kept only in the log for plain messages, and no body or text in logs

**Checkpoint**: All matching and identity rules covered.

---

## Phase 9: User Story 7 - Hosts and operators control and troubleshoot the feature (Priority: P3)

**Goal**: Host and event-type switches, the other three inbound routes, the admin page, the pipe script and log retention.

**Independent Test**: Quickstart steps 7–8: each route accepts only its legitimate source; the admin page shows provider, domain, instructions and the last 50 rows without bodies; turning the host setting off removes Reply-To and old replies get the unavailable notice.

### Tests for User Story 7

- [X] T051 [P] [US7] Route tests for `postmark/[secret]`, `mailgun`, `sendgrid/[secret]` under `apps/web/app/api/inbound-email/*/route.test.ts` (unset secret rejects, wrong secret, bad HMAC, stale timestamp >5 min, token replay deduped, provider retries return 200 without requeue, instance-off returns 200 ignored) plus a cleanup-route test in `apps/web/app/api/cron/inbound-email-cleanup/route.test.ts`
- [X] T052 [P] [US7] Router tests for `updateHostSetting`, `admin.getStatus`, `admin.listInboundEmails` in `packages/trpc/server/routers/viewer/bookingReplies/*.test.ts` (non-admin rejected; response has no bodies or `rawPayload`; limit ≤ 50)

### Implementation for User Story 7

- [X] T053 [P] [US7] Postmark: `packages/features/booking-replies/lib/providers/postmark.ts` and `apps/web/app/api/inbound-email/postmark/[secret]/route.ts` (constant-time secret compare; headers → auth results per R-07)
- [X] T054 [P] [US7] Mailgun: `packages/features/booking-replies/lib/providers/mailgun.ts` and `apps/web/app/api/inbound-email/mailgun/route.ts` (HMAC-SHA256 of timestamp+token, 5 min freshness, multipart parsing)
- [X] T055 [P] [US7] SendGrid: `packages/features/booking-replies/lib/providers/sendgrid.ts` and `apps/web/app/api/inbound-email/sendgrid/[secret]/route.ts` (parsed and raw `email` modes via `mailparser`, `SPF`/`dkim` fields)
- [X] T056 [US7] Extend `InboundEmailVerificationService.ts` with Postmark, Mailgun and SendGrid checks (fail closed when the secret is unset; all four routes always active regardless of `BOOKING_REPLIES_PROVIDER`; FR-021, FR-022); depends on T053–T055 for wiring
- [X] T057 [P] [US7] Host setting: `updateHostSetting` procedure plus toggle "Let people reply to booking emails" (default on) in `apps/web/app/(use-page-wrapper)/settings/my-account/general` and its view under `apps/web/modules/settings/` (FR-025)
- [X] T058 [P] [US7] Event-type setting "Booking Replies" (default on, follows host) in the Advanced tab under `apps/web/modules/event-types/` saved through the existing event-type update mutation as `metadata.bookingReplies` (FR-025)
- [X] T059 [US7] Admin procedures `admin.getStatus` and `admin.listInboundEmails` (`authedAdminProcedure`, DTO without bodies) in `packages/trpc/server/routers/viewer/bookingReplies/` and the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` with provider-specific instructions, endpoints, and the last 50 rows (status, from/to, match method; FR-026)
- [X] T060 [P] [US7] Retention job `apps/web/app/api/cron/inbound-email-cleanup/route.ts` (deletes rows older than 30 days, nulls leftover `InboundEmail.rawPayload`) and `.github/workflows/cron-inboundEmailCleanup.yml` modelled on `cron-bookingReminder.yml`
- [X] T061 [P] [US7] Operator script `scripts/booking-replies/cal-inbound-pipe.sh` (reads stdin, POSTs `message/rfc822` to the Direct URL, no key in the script) and Postfix/Exim setup text shown on the admin page (contracts/configuration.md)

**Checkpoint**: All stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T062 [P] Security pass: grep that no log line or error contains message bodies or `rawPayload`; confirm every new Prisma query uses `select`; confirm no `as any` and no `@calcom/trpc` import in `packages/features/booking-replies`
- [X] T063 [P] Documentation: add a Booking Replies setup page under `docs/` (provider setup for Postmark/Mailgun/SendGrid/Direct, env variables, behaviour change for Reply-To in research.md R-10)
- [X] T064 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/booking-replies packages/trpc/server/routers/viewer/bookingReplies packages/emails packages/features/bookings`; fix failures
- [ ] T065 Walk through every manual step in `specs/001-booking-replies/quickstart.md` and record any deviation
  - Not performed: the manual quickstart walkthrough needs a live inbound mail provider, which this environment lacks. Automated tests cover the same flows; `tsc`, the trpc build and vitest pass.

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) → Foundational (Phase 2) → all user stories → Polish.
- US1 delivers the processor, ingest service, relay email, and the Direct route that all later stories extend.
- US2 depends on US1 (processor, token match). US3 depends on US2's `BookingReplyCommandService` file (T034 before T039) and on T038.
- US4 depends on Foundational and on US1's messages existing; the panel itself is independent of the commands.
- US5 depends on US1 and on US2/US3 for failed-command paths (T035 calls into T047/T048).
- US6 depends on US1 (verification of rules already built into the processor).
- US7 depends on Foundational; routes T053–T055 need T027/T029 from US1.

### Within Each Story

Tests first (expect failure), then repositories/services, then routes/UI.

### Parallel Opportunities

- Phase 2: T006–T012, T014–T017, T021 are independent files.
- US1: T022–T024 together; T028 alongside T027.
- US7: T053–T055, T057, T058, T060, T061 together.
- After US1, US4 and US7 can be staffed in parallel with US2/US3.

---

## Parallel Example: User Story 7

```bash
Task: "Postmark provider + route in packages/features/booking-replies/lib/providers/postmark.ts"
Task: "Mailgun provider + route in packages/features/booking-replies/lib/providers/mailgun.ts"
Task: "SendGrid provider + route in packages/features/booking-replies/lib/providers/sendgrid.ts"
Task: "Operator script in scripts/booking-replies/cal-inbound-pipe.sh"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2.
2. Phase 3 (US1), with the flag off by default and the Direct route.
3. Validate with quickstart steps 1–2, then stop and demo.

### Incremental Delivery

US1 (relay) → US2 (cancel) → US3 (confirm/decline) → US4 (Conversation UI) → US5 (notices) → US6 (trusted matching) → US7 (providers, settings, admin). Each increment stays behind the `booking-replies` flag, and commands (US2/US3) must not ship without the authentication gate (T015, T035).

---

## Notes

- Commands are never reachable by booking-number or reference match (FR-020); this is covered by T033, T035 and T049.
- All new text must go to `en/common.json` (T044).
- Mark `[P]` tasks as parallel only when they touch different files; tasks that edit `BookingReplyProcessorService.ts` (T031, T035, T048, T050) and `BookingReplyCommandService.ts` (T034, T039) are sequential.
