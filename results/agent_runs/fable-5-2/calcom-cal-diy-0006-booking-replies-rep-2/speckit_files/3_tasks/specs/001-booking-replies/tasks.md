---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan has a testing strategy with one row per area, and the repository requires tests for new code (`agents/rules/testing-coverage-requirements.md`). Test tasks come first in each story and must fail before the implementation tasks start.

**Organization**: Tasks are grouped by user story. The plan's ten delivery steps (PRs) are layered; the table "Plan delivery steps and tasks" at the end maps them to tasks.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Every description names the files to create or change

## Path Conventions

- Feature slice: `packages/features/booking-replies/` (`lib/`, `repositories/`, `services/`, `di/`, tests in `__tests__/` next to the code)
- Entry points: `apps/web/app/api/`, `packages/trpc/server/routers/`, `packages/emails/`, `apps/web/modules/`
- All UI strings: `packages/i18n/locales/en/common.json`
- "contracts/x.md" means `specs/001-booking-replies/contracts/x.md`; "plan rule N" means item N of "Design rules that must survive into tasks and code" in plan.md; "R-nn" means a decision in research.md

## Rules for every task

- Repository rules apply: `select` only in Prisma, Prisma only in repositories, `ErrorWithCode` outside tRPC routers, no `as any`, no barrel imports, no import of `@calcom/trpc` from `packages/features`, DI through `moduleLoader` modules and containers.
- No task may write a secret, a reply token, a message body or a mail subject to an application log (plan rule 13, FR-045).
- The `booking-replies` flag stays disabled until every story that is to ship has been merged. Where a story leaves a behaviour for a later story, the task names the interim behaviour; it never changes a booking and never widens who sees or receives a message.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and the empty feature slice

- [ ] T001 Add `mailparser`, `html-to-text` and `tldts` (exact versions, plus `@types/mailparser` and `@types/html-to-text` as dev dependencies) to `packages/features/package.json` and update `yarn.lock` (R-12)
- [ ] T002 [P] Add the seven `BOOKING_REPLIES_*` variables of contracts/configuration.md, empty, to `.env.example` and to the env list in `turbo.json`
- [ ] T003 Create `packages/features/booking-replies/di/tokens.ts` with `BOOKING_REPLIES_DI_TOKENS` (one token and one module token per repository and service listed in plan.md "Project Structure") and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [ ] T004 [P] Implement `packages/features/booking-replies/lib/bookingRepliesConfig.ts` with test `packages/features/booking-replies/lib/__tests__/bookingRepliesConfig.test.ts`: the only reader of the variables from T002; a secret shorter than 32 characters counts as unset; exposes `isRouteConfigured(provider)` and never a value, prefix or length to callers outside the provider adapters

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, feature flag, the pure library with both decision modules, and the settings lookup. This is plan delivery steps 2 and 3.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and flag

- [ ] T005 Change existing models in `packages/prisma/schema.prisma` as defined in data-model.md: `Booking.replyToken`, `Booking.messages`, `User.allowBookingReplies`, `EventType.bookingRepliesEnabled`, `Attendee.messages`, and the value `BookingAuditSource.EMAIL_REPLY`
- [ ] T006 Add model `BookingMessage` with its indexes and the enums `BookingMessageSource`, `BookingMessageSenderKind`, `BookingMessageAudience`, `BookingReplyCommand`, `BookingReplyCommandResult` to `packages/prisma/schema.prisma`, as defined in data-model.md for `BookingMessage.id`, `BookingMessage.uid`, `BookingMessage.bookingId`, `BookingMessage.source`, `BookingMessage.senderKind`, `BookingMessage.senderUserId`, `BookingMessage.attendeeId`, `BookingMessage.senderEmail`, `BookingMessage.senderName`, `BookingMessage.senderVerified`, `BookingMessage.claimedSenderKind`, `BookingMessage.audience`, `BookingMessage.body`, `BookingMessage.truncated`, `BookingMessage.droppedAttachmentCount`, `BookingMessage.command`, `BookingMessage.commandResult`, `BookingMessage.commandFailureCode`, `BookingMessage.inboundEmailLogId`, `BookingMessage.mailMessageId`, `BookingMessage.relayClaimedAt`, `BookingMessage.relayedAt`, `BookingMessage.createdAt`
- [ ] T007 Add models `InboundEmailLog` and `InboundEmailPayload` with their indexes and the enums `InboundEmailProvider`, `InboundEmailStatus` to `packages/prisma/schema.prisma`, as defined in data-model.md for `InboundEmailLog.id`, `InboundEmailLog.provider`, `InboundEmailLog.receivedAt`, `InboundEmailLog.dedupeKey`, `InboundEmailLog.fromAddress`, `InboundEmailLog.recipients`, `InboundEmailLog.subject`, `InboundEmailLog.authSummary`, `InboundEmailLog.senderVerified`, `InboundEmailLog.status`, `InboundEmailLog.statusReason`, `InboundEmailLog.errorCode`, `InboundEmailLog.bookingId`, `InboundEmailLog.processedAt`, `InboundEmailPayload.inboundEmailLogId`, `InboundEmailPayload.payload`, `InboundEmailPayload.createdAt`; the log model gets no column for message text
- [ ] T008 Add model `BookingReplyNoticeLog` and the enum `BookingReplyNoticeKind` to `packages/prisma/schema.prisma`, as defined in data-model.md for `BookingReplyNoticeLog.id`, `BookingReplyNoticeLog.key`, `BookingReplyNoticeLog.kind`, `BookingReplyNoticeLog.createdAt`
- [ ] T009 Create the schema migration `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` for T005 to T008 and run `yarn prisma generate`; every new column is nullable or has the default given in data-model.md
- [ ] T010 [P] Create the flag seed migration `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` as described in data-model.md "Feature flag" and `agents/rules/data-prisma-feature-flags.md`
- [ ] T011 [P] Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts` and to every exhaustive `AppFlags` map that the type check then reports
- [ ] T012 [P] Create `packages/lib/dto/BookingMessageDto.ts` with `BookingMessageDto`, `ConversationViewDto` and `ConversationMessageViewDto` as in contracts/trpc-api.md "DTOs", using string literal unions and no Prisma import

### Pure library (each task: write the test file first, then the module)

- [ ] T013 [P] Implement `packages/features/booking-replies/lib/replyToken.ts` with `lib/__tests__/replyToken.test.ts`: generates a value that satisfies data-model.md `Booking.replyToken` from `crypto.randomBytes` (R-01), and validates the format of a candidate token
- [ ] T014 [P] Implement `packages/features/booking-replies/lib/replyAddress.ts` with `lib/__tests__/replyAddress.test.ts`: builds `reply+<token>@<inbound domain>`, extracts a token from an address only when the domain is the inbound domain (case-insensitive), and redacts the token for logs in the form shown in data-model.md `InboundEmailLog.recipients`
- [ ] T015 [P] Implement `packages/features/booking-replies/lib/messageIds.ts` with `lib/__tests__/messageIds.test.ts`: builds `<br.<booking id>.<random>@<inbound domain>>` and parses a booking id from such an id only when the domain is the inbound domain
- [ ] T016 [P] Implement `packages/features/booking-replies/lib/parsing/parseSubjectBookingNumber.ts` with `lib/parsing/__tests__/parseSubjectBookingNumber.test.ts`: reads `[#<n>]` from a subject
- [ ] T017 [P] Implement `packages/features/booking-replies/lib/parsing/extractReplyText.ts` with `lib/parsing/__tests__/extractReplyText.test.ts` and a fixture corpus in `lib/parsing/__tests__/fixtures/` (Gmail, Outlook, Apple Mail, mobile clients, several languages, HTML-only): cut rules of R-13, HTML to text through `html-to-text`, result limited as data-model.md `BookingMessage.body` requires with the flag of `BookingMessage.truncated`, per contracts/reply-processing.md section 7
- [ ] T018 [P] Implement `packages/features/booking-replies/lib/parsing/parseCommand.ts` with `lib/parsing/__tests__/parseCommand.test.ts`: a command only when the first word is exactly CANCEL, CONFIRM or DECLINE in any letter case; the rest of the first line is the reason; misspelt keywords, keywords that are not first and quoted lines give no command (FR-012)
- [ ] T019 [P] Implement `packages/features/booking-replies/lib/parsing/isAutomaticReply.ts` with `lib/parsing/__tests__/isAutomaticReply.test.ts`: the conditions of R-16, reading only `automaticMailHeaders`, the envelope sender and the From local part
- [ ] T020 [P] Implement `packages/features/booking-replies/lib/auth/domainAlignment.ts` with `lib/auth/__tests__/domainAlignment.test.ts`: organisational-domain match with `tldts`; unparsable or public-suffix-only input is never aligned
- [ ] T021 [P] Create `packages/features/booking-replies/lib/providers/types.ts`: `NormalizedInboundEmail` and `SenderAuthEvidence` exactly as in contracts/inbound-http.md, a Zod schema for reading data-model.md `InboundEmailPayload.payload` back, and the `InboundProviderAdapter` interface (`authenticate(request, rawBody)`, `parse(...)`)
- [ ] T022 [P] Implement `packages/features/booking-replies/lib/policy/resolveReplyAction.ts` with `lib/policy/__tests__/resolveReplyAction.test.ts`: the table of contracts/reply-processing.md section 4, returning `message`, `execute` or `notice-to-claimed-person`; the test covers every cell for 5 sender kinds × verified/unverified × 3 commands + plain text and asserts that no input other than a verified `HOST` yields `execute` for CONFIRM or DECLINE (plan rule 4, FR-014 to FR-016, SC-005)
- [ ] T023 [P] Implement `packages/features/booking-replies/lib/policy/ConversationAudiencePolicy.ts` with `lib/policy/__tests__/ConversationAudiencePolicy.test.ts`: the four tables of contracts/reply-processing.md section 6 (stored audience and relay recipients, what a viewer may read as a repository filter description, how a sender is shown, the "In this conversation" key and values); the stored value is data-model.md `BookingMessage.audience` and a viewer needs both the stored audience and the current rule; recipient sets are built with maps keyed by attendee id or lower-cased email; the test matrix covers bookings without seats, seated with Show attendees off and on, hidden organizer email, outside sender, removed attendee and a setting changed after sending (plan rules 8 and 9, FR-022 to FR-027, SC-007)

### Shared data access and settings

- [ ] T024 Add `findReplyContextByUid`, `findReplyContextByReplyToken`, `findByIdIncludeParticipants`, `findRescheduledSuccessorUid`, `setReplyTokenIfNull` and `moveReplyToken` to `packages/features/bookings/repositories/BookingRepository.ts` as listed in data-model.md "Repositories", with a test in `packages/features/bookings/repositories/__tests__/BookingRepository.replyContext.test.ts`; `Booking.replyToken` (data-model.md) is selected only by these methods and `setReplyTokenIfNull` leaves a concurrent winner's value in place
- [ ] T025 Implement `packages/features/booking-replies/services/BookingRepliesSettingsService.ts` with `di/BookingRepliesSettingsService.module.ts`, `di/BookingRepliesSettingsService.container.ts` and `services/__tests__/BookingRepliesSettingsService.test.ts`: `isFeatureOn()` (global flag and inbound domain) and `resolveForBookingUid(uid)` implementing "Feature on for this booking" of contracts/outbound-email.md section 1 from data-model.md `User.allowBookingReplies` and `EventType.bookingRepliesEnabled`; the event-type setting cannot switch the feature on while the owner's setting is off; platform bookings are off (R-05)

**Checkpoint**: Foundation ready. `yarn type-check:ci --force` passes and the tests of T004 and T013 to T025 pass.

---

## Phase 3: User Story 1 - A reply reaches the other people on the booking (Priority: P1) 🎯 MVP

**Goal**: Booking emails carry the booking's reply address and number. A verified reply sent to that address through the `direct` entry point becomes a Conversation message, is relayed to the other people on the booking, and is shown in the Bookings list and on the booking page.

**Independent Test**: quickstart.md scenarios A, B (steps 1 and 2) and C: book an event, reply from the attendee's address through `deliver`, and check the relayed email, the Conversation in both places, the duplicate delivery and the rejected credentials.

**Interim behaviour in this phase** (replaced by the tasks named): a reply for which `resolveReplyAction` returns `execute` or `notice-to-claimed-person` is saved as a message for the host only and changes nothing on the booking (T066, T074, T076); an unmatched reply is logged and gets no answer (T099); on an event type with seats, messages are relayed to the host only and nobody but the booking owner gets a Conversation (T081, T082).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T026 [P] [US1] Decoration test in `packages/emails/templates/__tests__/base-email-booking-reply.test.ts`: feature off → the mailer payload deep-equals today's; on → `replyTo`, subject suffix and `messageId` per contracts/outbound-email.md section 1 and unchanged `from`; the same address for attendee, organizer, reschedule and cancellation emails and after a reschedule; a failing decorator leaves the email unchanged and sent
- [ ] T027 [P] [US1] Adapter test in `packages/features/booking-replies/lib/providers/__tests__/DirectInboundAdapter.test.ts` with `.eml` fixtures in `lib/providers/__tests__/fixtures/direct/`: Bearer credential accepted only when right, rejected when the secret is missing or short; `verified` per the `direct` row of contracts/inbound-http.md (aligned DKIM and DMARC pass; SPF pass with a foreign envelope domain does not; an `Authentication-Results` with another authserv-id, below the second `Received` line, or author-written does not; no authserv-id configured → never); a From line without exactly one mailbox gives `from: null`
- [ ] T028 [P] [US1] Route test in `apps/web/app/api/booking-replies/inbound/[provider]/__tests__/route.test.ts`: unknown provider → 404; missing, wrong or unconfigured credential → 401 and no row in any table (SC-006); valid → one `InboundEmailLog` row with redacted recipients, one payload row, one task; the same delivery twice → one row and one task; the response body is identical for a matched and an unmatched delivery; storing fails → 500
- [ ] T029 [P] [US1] Processor scenario tests in `packages/features/booking-replies/services/__tests__/InboundEmailProcessorService.message.test.ts`: US1 acceptance scenarios 3 to 6, rows 1 to 4, 7 and 8 of contracts/reply-processing.md section 1, a reply to a relayed email lands in the same Conversation, sender not relayed to themselves, one email per recipient, a retried task creates no second message and no second relay (section 8)
- [ ] T030 [P] [US1] Render test in `packages/emails/src/templates/__tests__/BookingReplyRelayEmail.test.tsx`: markup in a body and in a sender name comes out escaped; the From display name has no CR, LF, quotes or angle brackets; a relay to an attendee contains no Confirm or Decline link and, with hidden organizer email, no host address; headers of contracts/outbound-email.md section 2; attachment and cut notes
- [ ] T031 [P] [US1] tRPC tests in `packages/trpc/server/routers/viewer/bookings/getConversation.handler.test.ts` and `packages/trpc/server/routers/publicViewer/getBookingConversation.handler.test.ts`: no booking access → `FORBIDDEN`, the same as for a missing booking; the public query returns `{ available: false }` for a missing booking and for a seated booking without the owner's session, and the participant view otherwise

### Implementation for User Story 1

**Outgoing email (plan delivery step 4)**

- [ ] T032 [P] [US1] Implement `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` (`create`, `findByInboundEmailLogId`, `findManyByBookingId` taking the visibility filter from T023, `markRelayed`, `reassignToBooking`) with `di/BookingMessageRepository.module.ts`, returning `BookingMessageDto`; creation is idempotent on data-model.md `BookingMessage.inboundEmailLogId`
- [ ] T033 [US1] Implement `packages/features/booking-replies/services/BookingReplyTokenService.ts` with `di/BookingReplyTokenService.module.ts` and `services/__tests__/BookingReplyTokenService.test.ts`: `getOrCreate(bookingId)` sets data-model.md `Booking.replyToken` lazily through T013 and T024; for a booking created by a reschedule it moves the predecessor's token and messages in one transaction (R-04); concurrent calls end with one token
- [ ] T034 [US1] Implement `packages/features/booking-replies/services/BookingReplyEmailDecorator.ts` with `di/BookingReplyEmailDecorator.module.ts` and `di/BookingReplyEmailDecorator.container.ts`: `decorate(payload, { bookingUid })` returns the payload untouched when T025 says off, otherwise applies contracts/outbound-email.md section 1; any error is logged without the token and the untouched payload is returned
- [ ] T035 [US1] Add `protected getBookingReplyContext(): { bookingUid: string } | null` (default `null`) to `BaseEmail` in `packages/emails/templates/_base-email.ts` and call the decorator of T034 after `getNodeMailerPayload()` on the normal path and on the `INTEGRATION_TEST_MODE` path
- [ ] T036 [P] [US1] Override `getBookingReplyContext()` with `this.calEvent.uid` in `packages/emails/templates/attendee-scheduled-email.ts` and `packages/emails/templates/organizer-scheduled-email.ts`
- [ ] T037 [P] [US1] Override `getBookingReplyContext()` in `packages/emails/templates/attendee-daily-video-download-recording-email.ts`, `attendee-daily-video-download-transcript-email.ts`, `organizer-daily-video-download-recording-email.ts` and `organizer-daily-video-download-transcript-email.ts`

**Entry point and ingestion (plan delivery step 5, `direct` route)**

- [ ] T038 [P] [US1] Implement `packages/features/booking-replies/lib/auth/parseAuthenticationResults.ts` with `lib/auth/__tests__/parseAuthenticationResults.test.ts`: RFC 8601 parsing of one header value into authserv-id and method results; malformed input gives no results
- [ ] T039 [US1] Implement `packages/features/booking-replies/lib/providers/DirectInboundAdapter.ts`: constant-time Bearer check over SHA-256 digests against `BOOKING_REPLIES_DIRECT_SECRET`; parse `message/rfc822` with `mailparser`; From through `nodemailer/lib/addressparser` (plan rule 3); envelope from `X-Envelope-To` and `X-Envelope-From`; evidence per the `direct` row of contracts/inbound-http.md using T020 and T038; attachments counted, never kept
- [ ] T040 [US1] Implement `packages/features/booking-replies/lib/providers/InboundProviderFactory.ts`: returns the adapter for a path segment or `null`; registers `direct` only (the other three are added in T108); it never reads `BOOKING_REPLIES_PROVIDER`
- [ ] T041 [P] [US1] Implement `packages/features/booking-replies/repositories/PrismaInboundEmailLogRepository.ts` (`createWithPayload` in one transaction, `findByDedupeKey`, `findPayloadById`, `updateStatus`, `deletePayload`) with `di/InboundEmailLogRepository.module.ts`; `findPayloadById` is the only method that selects data-model.md `InboundEmailPayload.payload`
- [ ] T042 [US1] Implement `packages/features/booking-replies/services/InboundEmailIngestService.ts` with `di/InboundEmailIngestService.module.ts` and `di/InboundEmailIngestService.container.ts`: authenticate, parse, compute data-model.md `InboundEmailLog.dedupeKey` (contracts/inbound-http.md "Deduplication"), write `InboundEmailLog.recipients`, `InboundEmailLog.subject`, `InboundEmailLog.authSummary` and `InboundEmailLog.senderVerified` as data-model.md defines them, create the task `processBookingReply` with `{ inboundEmailLogId }` and `referenceUid` = log id; on a duplicate key make sure the task exists; nothing is written before authentication succeeds
- [ ] T043 [US1] Implement `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`: the order of work, size limit, responses and IP rate limit for failed credentials of contracts/inbound-http.md; the query string is removed from anything logged; no booking work in the request (plan rule 12)
- [ ] T044 [US1] Register the task type `processBookingReply` (`maxAttempts` 5, R-06) in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, and add `packages/features/tasker/tasks/processBookingReply.ts` as a thin wrapper that validates the payload with Zod and calls the processor container of T051

**Processing and relay (plan delivery step 6)**

- [ ] T045 [US1] Implement `packages/features/booking-replies/services/BookingReplyMatcher.ts` with `di/BookingReplyMatcher.module.ts` and `services/__tests__/BookingReplyMatcher.test.ts`: step 1 of contracts/reply-processing.md section 2 (token in the envelope recipient, then in To and Cc at the inbound domain); steps 2 and 3 are added in T096
- [ ] T046 [US1] Implement `packages/features/booking-replies/services/SenderRecognitionService.ts` with `di/SenderRecognitionService.module.ts` and `services/__tests__/SenderRecognitionService.test.ts`: both tables of contracts/reply-processing.md section 3, from the participants of T024 only; produces the values of data-model.md `BookingMessage.senderKind`, `BookingMessage.claimedSenderKind`, `BookingMessage.senderName`, `BookingMessage.senderEmail`, `BookingMessage.senderUserId` and `BookingMessage.attendeeId`; host wins over attendee; a display name from the mail is never used
- [ ] T047 [US1] Implement `packages/features/booking-replies/services/ConversationService.ts` with `di/ConversationService.module.ts` and `di/ConversationService.container.ts`: `addMessage` stores the message with the audience from T023 and enforces the "Validation" rules under data-model.md `BookingMessage`; `getForViewer(booking, viewer)` is the only producer of `ConversationViewDto` and returns only rows the policy filter lets the query load; viewers in this phase: host view (owner or Bookings-list access) and participant view of a booking without seats
- [ ] T048 [P] [US1] Create `packages/emails/src/templates/BookingReplyRelayEmail.tsx`, export it from `packages/emails/src/templates/index.ts`, and add its strings to `packages/i18n/locales/en/common.json`: body order of contracts/outbound-email.md section 2 (message text as a text node, notes for data-model.md `BookingMessage.truncated` and `BookingMessage.droppedAttachmentCount`, the recipient's own booking card built from the components their booking emails use, the "In this conversation" line); the template has no code path that renders Confirm or Decline links (plan rules 7 and 14)
- [ ] T049 [US1] Create `packages/emails/templates/booking-reply-relay-email.ts` (a `BaseEmail` subclass that returns `null` from `getBookingReplyContext()` and sets every field and header of contracts/outbound-email.md section 2 itself) and a `sendBookingReplyRelayEmail` function in `packages/emails/email-manager.ts`; one recipient per email, no `cc` or `bcc`
- [ ] T050 [US1] Implement `packages/features/booking-replies/services/ConversationRelayService.ts` with `di/ConversationRelayService.module.ts`: recipients from T023 with addresses read from the database at sending time (plan rule 10), one email per distinct address, never to the sender, sets data-model.md `BookingMessage.relayedAt` when the fan-out finished and skips when it is already set
- [ ] T051 [US1] Implement `packages/features/booking-replies/services/InboundEmailProcessorService.ts` with `di/InboundEmailProcessorService.module.ts` and `di/InboundEmailProcessorService.container.ts`: the fixed order of plan.md "Processing" steps 1 to 8 and 10 for the `message` outcome, using T019, T045, T046, T017, T018, T022, T047 and T050; sets data-model.md `InboundEmailLog.status`, `InboundEmailLog.statusReason`, `InboundEmailLog.errorCode`, `InboundEmailLog.bookingId` and `InboundEmailLog.processedAt`, and deletes the payload except on `FAILED`; applies the interim behaviour stated at the top of this phase

**Conversation in the product (read side of plan delivery step 8)**

- [ ] T052 [P] [US1] Add `packages/trpc/server/routers/viewer/bookings/getConversation.schema.ts` and `getConversation.handler.ts` and register the query in `packages/trpc/server/routers/viewer/bookings/_router.tsx`, per contracts/trpc-api.md (access through `BookingAccessService`, host view)
- [ ] T053 [P] [US1] Add `packages/trpc/server/routers/publicViewer/getBookingConversation.schema.ts` and `getBookingConversation.handler.ts` and register the query in `packages/trpc/server/routers/publicViewer/_router.tsx`: the server decides the viewer; in this phase a seated booking gives `{ available: false }` to everyone but the signed-in owner; rate limit by IP hash
- [ ] T054 [US1] Create `apps/web/modules/bookings/components/conversation/ConversationPanel.tsx`, `ConversationMessageList.tsx` and `useBookingConversation.ts`, with strings in `packages/i18n/locales/en/common.json`: bodies and names as text nodes only, hidden when `available` is false, a note when `enabled` is false, the "In this conversation" line translated from its key and values (contracts/trpc-api.md "UI contract")
- [ ] T055 [US1] Show the Conversation section in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` through `viewer.bookings.getConversation`
- [ ] T056 [US1] Show the read-only Conversation in `apps/web/modules/bookings/views/bookings-single-view.tsx` through `publicViewer.getBookingConversation`

**Checkpoint**: User Story 1 works on its own through the `direct` route (quickstart.md A, B steps 1 and 2, C).

---

## Phase 4: User Story 2 - An attendee cancels by replying (Priority: P2)

**Goal**: A verified CANCEL from an attendee, guest, seat attendee or the host cancels with exactly the outcome of that person's own cancel link or button. An unverified CANCEL changes nothing and sends the claimed person their own cancel link.

**Independent Test**: quickstart.md scenario D.

### Tests for User Story 2 ⚠️

- [ ] T057 [P] [US2] Unit test in `packages/features/booking-replies/services/__tests__/ReplyCommandService.cancel.test.ts` with `handleCancelBooking` mocked: the arguments equal the rows of contracts/reply-processing.md section 5 "Calls" for attendee, guest, seat attendee (own `seatReferenceUid`; none found → refused, no call) and host; none of the "Never passed" arguments is ever set; the state checks refuse before the call; service errors map to the failure codes
- [ ] T058 [P] [US2] Integration test in `packages/features/booking-replies/services/__tests__/ReplyCommandService.cancel.integration.test.ts` with the `bookingScenario` helpers: the outcome of a CANCEL by reply equals the outcome of the same person's cancel link for a plain event, cancelling disabled, reason required, a hold-payment fee, a seated event (only that seat goes) and a recurring booking (only that occurrence) (SC-008)
- [ ] T059 [P] [US2] Processor tests in `packages/features/booking-replies/services/__tests__/InboundEmailProcessorService.cancel.test.ts`: US2 acceptance scenarios 1 to 5; the FR-019 notice goes to the address on record and never to an address taken from the mail; a failed command sends the sender a notice with the reason; a retried task that finds `EXECUTING` reads the booking's state and does not cancel twice; notices are limited to three per booking, recipient and day

### Implementation for User Story 2

- [ ] T060 [P] [US2] Add `EMAIL_REPLY` to the action-source schemas in `packages/features/booking-audit/lib/types/actionSource.ts`, matching data-model.md `BookingAuditSource.EMAIL_REPLY`
- [ ] T061 [P] [US2] Implement `packages/features/booking-replies/repositories/PrismaBookingReplyNoticeRepository.ts` (`tryCreate`, `countSince`) with `di/BookingReplyNoticeRepository.module.ts`: `tryCreate` reports whether the row with data-model.md `BookingReplyNoticeLog.key` could be inserted; recipient addresses are stored only inside that key's hash
- [ ] T062 [US2] Add `updateCommandResult` to `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` for data-model.md `BookingMessage.command`, `BookingMessage.commandResult` and `BookingMessage.commandFailureCode`
- [ ] T063 [P] [US2] Create `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` (exported from `packages/emails/src/templates/index.ts`), `packages/emails/templates/booking-reply-notice-email.ts`, a `sendBookingReplyNoticeEmail` function in `packages/emails/email-manager.ts`, and strings in `packages/i18n/locales/en/common.json`, for the kinds `COMMAND_UNVERIFIED` and `COMMAND_FAILED` of contracts/outbound-email.md section 4: the recipient's own booking card and own links, the reason text per failure code, the headers of that section, no quote of the inbound mail; in this phase the template has no Confirm or Decline links at all
- [ ] T064 [US2] Implement `packages/features/booking-replies/services/ReplyNoticeService.ts` with `di/ReplyNoticeService.module.ts`: `sendCommandUnverified` and `sendCommandFailed`, each sending only if T061 inserted its row for data-model.md `BookingReplyNoticeLog.kind`, with the recipient address and language read from the database (plan rule 10)
- [ ] T065 [US2] Implement `packages/features/booking-replies/services/ReplyCommandService.ts` with `di/ReplyCommandService.module.ts` for CANCEL: fresh read of the booking, state checks and calls of contracts/reply-processing.md section 5 (plan rule 5, R-08), message marked `EXECUTING` before the call and final after it, `queueCancelledAudit` with source `EMAIL_REPLY` and the actor of R-09 after success; CONFIRM and DECLINE are not handled here yet
- [ ] T066 [US2] Extend `packages/features/booking-replies/services/InboundEmailProcessorService.ts`: outcome `execute` for CANCEL calls T065 (plan.md "Processing" step 9) and sends `COMMAND_FAILED` on refusal; outcome `notice-to-claimed-person` for CANCEL saves the text as an outside message for the host and sends `COMMAND_UNVERIFIED`; when the claimed person is the host, relay and notice are one email; CONFIRM and DECLINE keep the interim behaviour of Phase 3
- [ ] T067 [US2] Render command results as system lines: map data-model.md `BookingMessage.command` and `BookingMessage.commandResult` to `kind: "system"` in `packages/features/booking-replies/services/ConversationService.ts` under the audience rules of contracts/reply-processing.md section 5 "After the call", show them in `apps/web/modules/bookings/components/conversation/ConversationMessageList.tsx`, and add the strings ("Cancelled by reply from …" and one per failure code) to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 and 2 both work (quickstart.md D).

---

## Phase 5: User Story 3 - A host confirms or declines a request by replying (Priority: P2)

**Goal**: A verified CONFIRM or DECLINE from the booking owner on a `PENDING` booking has the outcome of the Confirm or Decline button. Nobody else can confirm or decline, by reply or through anything the feature sends.

**Independent Test**: quickstart.md scenario E, all four rows and the repeated CONFIRM.

### Tests for User Story 3 ⚠️

- [ ] T068 [P] [US3] Characterisation test in `packages/features/bookings/lib/confirmBooking.test.ts`, written against the current behaviour of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (confirm, reject with reason, already accepted, no access, recurring) so that T072 can be shown to change nothing
- [ ] T069 [P] [US3] Unit test in `packages/features/booking-replies/services/__tests__/ReplyCommandService.confirm.test.ts` with `confirmBooking` mocked: called only for a verified owner on a `PENDING` booking that is not over; `already_cancelled`, `booking_over`, `already_confirmed` and `not_pending` are refused before the service is called (plan rule 6); arguments as in contracts/reply-processing.md section 5 "Calls"
- [ ] T070 [P] [US3] Processor tests in `packages/features/booking-replies/services/__tests__/InboundEmailProcessorService.confirm.test.ts`: US3 acceptance scenarios 1 to 5; CONFIRM and DECLINE from an attendee, a guest, a seat attendee, an outside address and an unverified host address leave the status unchanged (SC-005); the unverified-host notice goes to the owner's account email from the database and to nobody else
- [ ] T071 [P] [US3] Render test in `packages/emails/src/templates/__tests__/BookingReplyNoticeEmail.test.tsx`: Confirm and Decline links appear only when the recipient is the booking owner and the status is `PENDING` (contracts/outbound-email.md section 3); never for an attendee, guest or seat attendee recipient, and never on a booking that is not `PENDING`

### Implementation for User Story 3

- [ ] T072 [US3] Move the body of `confirmHandler` from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` to `packages/features/bookings/lib/confirmBooking.ts`, throwing `ErrorWithCode`; leave the handler as a wrapper that maps to `TRPCError` with the same codes and messages, so that the tRPC procedure, `/api/link` and `/api/verify-booking-token` behave as before (plan delivery step 1, R-07; a `refactor(bookings)` PR of its own that can merge before any other task)
- [ ] T073 [P] [US3] Create `packages/emails/lib/getConfirmDeclineLinks.ts` and use it in `packages/emails/src/templates/OrganizerRequestEmail.tsx` with unchanged output; it is the only builder of these links (plan rule 7)
- [ ] T074 [US3] Add CONFIRM and DECLINE to `packages/features/booking-replies/services/ReplyCommandService.ts`: the state checks and calls of contracts/reply-processing.md section 5 through T072, `recurringEventId` as `/api/link` passes it (R-08), `queueAcceptedAudit` or `queueRejectedAudit` with source `EMAIL_REPLY` after success
- [ ] T075 [US3] Add the Confirm and Decline block to `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` and `packages/features/booking-replies/services/ReplyNoticeService.ts` under contracts/outbound-email.md section 3: the service decides from the database (recipient is the owner's account email, status is `PENDING`) and the template renders the block only from that decision, using T073
- [ ] T076 [US3] Extend `packages/features/booking-replies/services/InboundEmailProcessorService.ts`: `execute` for CONFIRM and DECLINE calls T074; `notice-to-claimed-person` for a claimed host sends the notice of T075 to the host's address on record; this removes the last interim behaviour for commands; add the system-line strings for confirmed, declined, `already_confirmed` and `not_pending` to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 to 3 work (quickstart.md E).

---

## Phase 6: User Story 4 - One thread for a workshop session (Priority: P3)

**Goal**: On a seated event the Conversation is per time slot and respects **Show attendees**. The host can write from the Conversation panel.

**Independent Test**: quickstart.md scenario F and scenario B step 3.

### Tests for User Story 4 ⚠️

- [ ] T077 [P] [US4] Relay tests in `packages/features/booking-replies/services/__tests__/ConversationRelayService.seated.test.ts`: US4 acceptance scenarios 1, 2 and 4; with Show attendees off, no email to a seat attendee contains another seat attendee's name, address or message in any header or body (SC-007); each seat recipient's card carries their own seat reference links
- [ ] T078 [P] [US4] Viewer tests in `packages/features/booking-replies/services/__tests__/ConversationService.seated.test.ts` and additions to `packages/trpc/server/routers/publicViewer/getBookingConversation.handler.test.ts`: every row of "What a viewer may read" in contracts/reply-processing.md section 6 and of the viewer table in contracts/trpc-api.md; a `seatReferenceUid` of another booking counts as absent; a message sent to the host only stays hidden after Show attendees is switched on; the repository is asked only for rows the seat viewer may read
- [ ] T079 [P] [US4] tRPC test in `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.test.ts`: a non-owner gets `FORBIDDEN`; Booking Replies off for the booking gives `BAD_REQUEST`; body length limits; a body starting with CANCEL is a message and changes nothing

### Implementation for User Story 4

- [ ] T080 [US4] Extend `findManyByBookingId` in `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` so that the seat-viewer rule (host messages with audience `ALL_PARTICIPANTS` plus the viewer's own, by data-model.md `BookingMessage.attendeeId` and `BookingMessage.audience`) is part of the `where` clause (plan rule 9)
- [ ] T081 [US4] Extend `packages/features/booking-replies/services/ConversationService.ts`: resolve the seat-attendee viewer from a `seatReferenceUid` of this booking, apply the seated rows of T023 in `addMessage` and `getForViewer`, and remove the Phase 3 restriction for seated bookings
- [ ] T082 [US4] Extend `packages/features/booking-replies/services/ConversationRelayService.ts`: seated recipients per T023 (the host's messages to every seat of the slot; a seat attendee's message to the host only, or to the host and the other seats when Show attendees is on), each relay built with that recipient's own seat reference; remove the Phase 3 restriction
- [ ] T083 [US4] Accept `seatReferenceUid` in `packages/trpc/server/routers/publicViewer/getBookingConversation.schema.ts` and `getBookingConversation.handler.ts` with the full viewer table of contracts/trpc-api.md, and pass the page's seat reference from `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [ ] T084 [US4] Add the seated "In this conversation" lines of contracts/reply-processing.md section 6 to `packages/i18n/locales/en/common.json` and render them in `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and `apps/web/modules/bookings/components/conversation/ConversationPanel.tsx`; other attendees' names appear only in the host's own view
- [ ] T085 [US4] Add `sendHostMessage` to `packages/features/booking-replies/services/ConversationService.ts` (source `WEB`, sender kind `HOST`, relayed like a host reply, per the "Validation" rules under data-model.md `BookingMessage`) and the mutation `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.schema.ts` and `sendConversationMessage.handler.ts`, registered in `packages/trpc/server/routers/viewer/bookings/_router.tsx`, per contracts/trpc-api.md (owner only, `checkRateLimitAndThrowError` keyed by user)
- [ ] T086 [US4] Create `apps/web/modules/bookings/components/conversation/ConversationComposeBox.tsx` and `useSendConversationMessage.ts`, shown in `ConversationPanel.tsx` only when `canPost` is true, with strings in `packages/i18n/locales/en/common.json`
- [ ] T087 [US4] Playwright flow in `apps/web/playwright/booking-conversation.e2e.ts`: the host sends a message from the panel and sees it in the Conversation

**Checkpoint**: User Stories 1 to 4 work (quickstart.md F, B step 3).

---

## Phase 7: User Story 5 - A reply from someone who is not on the booking (Priority: P3)

**Goal**: A reply from an outside address reaches the host only, clearly labelled, and gains no reach and no rights.

**Independent Test**: quickstart.md scenario G.

### Tests for User Story 5 ⚠️

- [ ] T088 [P] [US5] Processor tests in `packages/features/booking-replies/services/__tests__/InboundEmailProcessorService.outside.test.ts`: US5 acceptance scenarios 1 to 3; a reply from a different alias of a person on the booking is outside; an outside address is never the recipient of any email for a reply that matched a booking (plan rule 11); the message is absent from every attendee view
- [ ] T089 [P] [US5] Render tests added to `packages/emails/src/templates/__tests__/BookingReplyRelayEmail.test.tsx`: the host's relay shows the sender's address, the label "not on this booking", "could not be verified" when a claimed person was kept, and never the display name from the mail

### Implementation for User Story 5

- [ ] T090 [US5] Map outside senders in `packages/features/booking-replies/services/ConversationService.ts` to `sender.notOnBooking`, `sender.unverified`, `sender.email` (host view only) and `sender.name: null`, from data-model.md `BookingMessage.senderKind`, `BookingMessage.claimedSenderKind` and `BookingMessage.senderVerified`
- [ ] T091 [P] [US5] Add the outside-sender line, the address as the "via Cal.diy" sender name and the outside "In this conversation" line of contracts/reply-processing.md section 6 to `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and `packages/emails/templates/booking-reply-relay-email.ts`, with strings in `packages/i18n/locales/en/common.json`
- [ ] T092 [P] [US5] Show the "not on this booking" and "could not be verified" labels in `apps/web/modules/bookings/components/conversation/ConversationMessageList.tsx`, with strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 to 5 work (quickstart.md G).

---

## Phase 8: User Story 6 - Replies that cannot be used (Priority: P3)

**Goal**: Fallback matching for verified participants, silence for automatic mail, one neutral notice for unmatched replies and for bookings with the feature off, and the daily relay limit.

**Independent Test**: quickstart.md scenario H, every row.

**Needs from User Story 2**: T061, T063 and T064 (notice repository, notice email, notice service).

### Tests for User Story 6 ⚠️

- [ ] T093 [P] [US6] Matcher tests added to `packages/features/booking-replies/services/__tests__/BookingReplyMatcher.test.ts`: steps 2 and 3 of contracts/reply-processing.md section 2 stand only for a verified host or attendee of that booking; a token that does not resolve falls through; the reschedule chain is followed for at most 10 steps; a deleted booking is unmatched
- [ ] T094 [P] [US6] Throttle tests in `packages/features/booking-replies/services/__tests__/ReplyNoticeService.noLongerAccepts.test.ts`: one notice per address per UTC day, at most 200 per hour for the instance, none to an address at the inbound domain or to the instance's own sending address, none in answer to automatic mail
- [ ] T095 [P] [US6] Processor tests in `packages/features/booking-replies/services/__tests__/InboundEmailProcessorService.unusable.test.ts`: US6 acceptance scenarios 1 to 6; the notice for an existing and for an invented booking number is identical; rows 5 and 6 of contracts/reply-processing.md section 1 save nothing; the 51st message of a UTC day is saved and not relayed (SC-009)

### Implementation for User Story 6

- [ ] T096 [US6] Add steps 2 and 3 to `packages/features/booking-replies/services/BookingReplyMatcher.ts` using T016, T015 and `findRescheduledSuccessorUid` of T024; the match is confirmed by T046 before it is returned (FR-006)
- [ ] T097 [P] [US6] Add the kind `NO_LONGER_ACCEPTS` to `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` and `packages/emails/templates/booking-reply-notice-email.ts` with the string in `packages/i18n/locales/en/common.json`: the fixed text only, the instance's default language, a plain subject, no booking data, no link, no reply address (contracts/outbound-email.md section 4)
- [ ] T098 [US6] Add `sendNoLongerAccepts(fromAddress)` to `packages/features/booking-replies/services/ReplyNoticeService.ts` with the limits of R-11 through `tryCreate` and `countSince` of T061
- [ ] T099 [US6] Extend `packages/features/booking-replies/services/InboundEmailProcessorService.ts`: rows 5 and 6 of contracts/reply-processing.md section 1 call T098 (replaces the Phase 3 silence); the notice is never sent for a reply that matched a booking with the feature on
- [ ] T100 [US6] Add `claimRelaySlot` to `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` (row lock on the booking, count of data-model.md `BookingMessage.relayClaimedAt` in the current UTC day computed with native `Date`, set if fewer than 50) and call it in `packages/features/booking-replies/services/ConversationRelayService.ts` before any email is sent, for replies and for panel messages (FR-031)

**Checkpoint**: User Stories 1 to 6 work (quickstart.md H).

---

## Phase 9: User Story 7 - Hosts and operators control the feature (Priority: P3)

**Goal**: Host and event-type switches, the three hosted-provider entry points, the admin page, the clean-up job and the delivery script for the operator's own mail server.

**Independent Test**: quickstart.md scenarios I and J and the clean-up check; scenario C repeated for each provider route.

### Tests for User Story 7 ⚠️

- [ ] T101 [P] [US7] Adapter tests in `packages/features/booking-replies/lib/providers/__tests__/PostmarkInboundAdapter.test.ts`, `MailgunInboundAdapter.test.ts` and `SendgridInboundAdapter.test.ts` with recorded fixtures in `lib/providers/__tests__/fixtures/`: each credential of contracts/inbound-http.md accepted only when right and rejected when the secret is missing or short; the Mailgun timestamp window; evidence per provider row, including that an author-written `Authentication-Results`, `X-Spam-Tests` or `X-Mailgun-*` header and duplicated evidence headers never verify; with `EVIDENCE_CONFIRMED` false the Postmark and Mailgun adapters never verify
- [ ] T102 [P] [US7] Route tests added to `apps/web/app/api/booking-replies/inbound/[provider]/__tests__/route.test.ts`: US7 acceptance scenarios 4 to 6 for all four providers; every configured route accepts deliveries whatever `BOOKING_REPLIES_PROVIDER` says (FR-037); the SendGrid secret is in no log line
- [ ] T103 [P] [US7] tRPC test in `packages/trpc/server/routers/viewer/admin/getBookingRepliesOverview.handler.test.ts`: a non-admin is refused; the output has the shape of contracts/trpc-api.md and contains no secret, no part or length of one, no reply token and no message text; at most 50 entries, newest first
- [ ] T104 [P] [US7] Clean-up test in `apps/web/app/api/cron/booking-replies-cleanup/__tests__/route.test.ts`: refused without the cron credential; log rows with payloads and notice rows older than 30 days are deleted and newer ones stay; deleting a booking removes its messages (FR-046)

### Implementation for User Story 7

**Entry points for hosted providers (rest of plan delivery step 5)**

- [ ] T105 [P] [US7] Implement `packages/features/booking-replies/lib/providers/PostmarkInboundAdapter.ts`: Basic credential, JSON fields and evidence rule of contracts/inbound-http.md, guarded by a constant `EVIDENCE_CONFIRMED = false` (R-03)
- [ ] T106 [P] [US7] Implement `packages/features/booking-replies/lib/providers/MailgunInboundAdapter.ts`: HMAC signature with timestamp window, form fields and evidence rule of contracts/inbound-http.md, guarded by a constant `EVIDENCE_CONFIRMED = false` (R-03)
- [ ] T107 [P] [US7] Implement `packages/features/booking-replies/lib/providers/SendgridInboundAdapter.ts`: `?secret=` credential, raw `email` parsed with `mailparser`, evidence from the `dkim`, `SPF` and `envelope` form fields only (contracts/inbound-http.md)
- [ ] T108 [US7] Register the three adapters in `packages/features/booking-replies/lib/providers/InboundProviderFactory.ts`

**Host and event-type settings (plan delivery step 9)**

- [ ] T109 [P] [US7] Add `allowBookingReplies` (data-model.md `User.allowBookingReplies`) to `packages/trpc/server/routers/viewer/me/get.handler.ts`, `updateProfile.schema.ts` (optional) and `updateProfile.handler.ts`, and to the user selects these handlers use
- [ ] T110 [US7] Add the switch "Let people reply to booking emails" to `apps/web/modules/settings/my-account/general-view.tsx` with strings in `packages/i18n/locales/en/common.json`
- [ ] T111 [P] [US7] Add `bookingRepliesEnabled` (data-model.md `EventType.bookingRepliesEnabled`) to `packages/trpc/server/routers/viewer/eventTypes/types.ts`, `heavy/update.handler.ts`, the event-type selects and form types the web app uses (`packages/features/eventtypes/lib/types.ts`), and `allManagedEventTypeProps` in `packages/prisma/zod-utils.ts`; not to API v1 or v2 inputs or outputs
- [ ] T112 [US7] Add the "Booking Replies" switch to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` with strings in `packages/i18n/locales/en/common.json`: disabled with an explanation while the host's setting is off, and a note next to it and next to the custom reply-to setting that the reply address replaces the custom reply-to (R-05)

**Administration (plan delivery step 10)**

- [ ] T113 [P] [US7] Create `packages/lib/dto/InboundEmailLogDto.ts` (contracts/trpc-api.md) and add `findLatest` (never the payload) and `deleteOlderThan` to `packages/features/booking-replies/repositories/PrismaInboundEmailLogRepository.ts`, and `deleteOlderThan` to `PrismaBookingReplyNoticeRepository.ts`, retention counted from data-model.md `InboundEmailLog.receivedAt` and `BookingReplyNoticeLog.createdAt`
- [ ] T114 [US7] Implement `packages/features/booking-replies/services/InboundEmailLogService.ts` with `di/InboundEmailLogService.module.ts` and `di/InboundEmailLogService.container.ts`: `getOverview()` (flag, domain, provider, per-route URL without credential and `configured` flag from T004, last 50 entries) and `deleteExpired()` (30 days)
- [ ] T115 [US7] Add `packages/trpc/server/routers/viewer/admin/getBookingRepliesOverview.schema.ts` and `getBookingRepliesOverview.handler.ts` and register the query with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [ ] T116 [US7] Create `apps/web/modules/settings/admin/booking-replies-view.tsx` with strings in `packages/i18n/locales/en/common.json`: provider, inbound domain, routes with `configured` yes or no, the per-provider instructions of contracts/configuration.md with `<secret>` as a placeholder, and the log table; subjects and addresses as text nodes
- [ ] T117 [US7] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` with its own admin-role check, and add the navigation entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [ ] T118 [P] [US7] Create `apps/web/app/api/cron/booking-replies-cleanup/route.ts` (authorised like `apps/web/app/api/cron/bookingReminder/route.ts`, calls `deleteExpired()`, answers `{"ok":true}`) and add a daily entry to `apps/web/vercel.json`
- [ ] T119 [P] [US7] Write `deploy/booking-replies/cal-inbound-pipe.sh` to the contract in contracts/configuration.md "Delivery script" (POSIX `sh`, `curl`, settings from `/etc/cal-booking-replies.conf`, exit codes `0` and `75`, no content or secret on output)
- [ ] T120 [P] [US7] Write `deploy/booking-replies/README.md` covering the five points listed in contracts/configuration.md (DNS, Postfix, Exim, authentication results with a fixed authserv-id, a test with `swaks` or `sendmail`)
- [ ] T121 [US7] Playwright flow in `apps/web/playwright/booking-replies-admin.e2e.ts`: the admin page loads for an admin and is refused for a normal user

**Checkpoint**: All user stories work (quickstart.md I, J, clean-up check).

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories

- [ ] T122 [P] Redaction test in `packages/features/booking-replies/services/__tests__/logRedaction.test.ts`: run ingestion and processing of one message, one command and one rejected delivery with the logger captured and assert that no log line contains a secret, a reply token, the body or the subject (FR-045, plan rule 13)
- [ ] T123 Run `yarn type-check:ci --force` and fix every error, also in files this feature did not touch
- [ ] T124 Run `yarn biome check --write .` and fix what it reports in the files of this feature
- [ ] T125 Run `TZ=UTC yarn vitest run packages/features/booking-replies packages/emails packages/features/bookings/lib/confirmBooking.test.ts apps/web/app/api/booking-replies apps/web/app/api/cron/booking-replies-cleanup` and add tests in the matching `__tests__/` directories until new code has at least 80% coverage
- [ ] T126 Walk through `specs/001-booking-replies/quickstart.md` scenarios A to J and the clean-up check on a local instance and fix what differs from the expected results
- [ ] T127 Check the points under "Open points for the PRD authors" in `specs/001-booking-replies/plan.md` against the code: `EVIDENCE_CONFIRMED` is still `false` in `PostmarkInboundAdapter.ts` and `MailgunInboundAdapter.ts` (to be switched on only with a fixture from a live spoof test, R-03), platform bookings are not decorated, and each open point is repeated in the description of the PR that implements it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every user story
- **User Story 1 (Phase 3)**: needs Foundational; every later story builds on its processor, relay and Conversation
- **User Stories 2 to 7 (Phases 4 to 9)**: need User Story 1, with the extra dependencies below
- **Polish (Phase 10)**: needs every story that is to ship

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P2)**: US1
- **US3 (P2)**: US1 and US2 (extends `ReplyCommandService`, `ReplyNoticeService` and the notice email from T063 to T065). T072 and T073 depend on nothing and can merge at any time, T072 first of all as the plan asks
- **US4 (P3)**: US1. Independent of US2 and US3
- **US5 (P3)**: US1. Independent of US2 to US4
- **US6 (P3)**: US1, and T061, T063, T064 from US2
- **US7 (P3)**: US1 for T105 to T108 and T113 to T118. T109 to T112, T119 and T120 need only Foundational

### Within Each User Story

- Tests first; they fail before the implementation tasks begin
- Repositories before services, services before the processor, the processor before entry points that call it, tRPC before UI
- Tasks that change the same file run in ID order: `InboundEmailProcessorService.ts` (T051, T066, T076, T099), `ConversationService.ts` (T047, T067, T081, T085, T090), `ConversationRelayService.ts` (T050, T082, T100), `PrismaBookingMessageRepository.ts` (T032, T062, T080, T100), `ReplyCommandService.ts` (T065, T074), `ReplyNoticeService.ts` (T064, T075, T098), `BookingReplyNoticeEmail.tsx` (T063, T075, T097), `BookingReplyRelayEmail.tsx` (T048, T084, T091), `packages/prisma/schema.prisma` (T005 to T008), `packages/i18n/locales/en/common.json` (every task that adds strings)

### Plan delivery steps and tasks

Each step is one PR within the repository's limits (500 lines, 10 code files); a step that would exceed them is split along the task boundaries shown.

| Plan step | Tasks |
|---|---|
| 1 `refactor(bookings)` confirm logic | T068, T072 |
| 2 `feat(prisma)` schema, flag | T005 to T011, T060 |
| 3 pure library | T001, T003, T004, T012 to T023 |
| 4 settings, token, decoration | T024 to T026, T032 to T037 |
| 5 adapters, route, ingestion, env | T002, T027, T028, T038 to T044, then T101, T102, T105 to T108 |
| 6 processor, matching, sender, messages, relay | T029, T030, T045 to T051, then T088 to T100 |
| 7 commands, notices, audit | T057 to T059, T061 to T067, T069 to T071, T073 to T076 |
| 8 Conversation panel, tRPC | T031, T052 to T056, T077 to T087 |
| 9 host and event-type switches | T109 to T112 |
| 10 admin page, clean-up, script | T103, T104, T113 to T121 |

### Parallel Opportunities

- Phase 1: T002 and T004 beside T001 and T003
- Phase 2: T010 to T012 after T009; T013 to T023 all in parallel with each other and with the schema tasks
- US1: the six test tasks together; then the outgoing chain (T032 to T037), the ingestion chain (T038 to T044) and the relay template (T048) in parallel; T052 and T053 in parallel once T047 exists
- US4, US5 and the settings and script tasks of US7 (T109 to T112, T119, T120) can run beside US2 and US3 with separate people, subject to the same-file order above
- US7: T105 to T107 in parallel; T109 and T111 in parallel; T118 to T120 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Decoration test in packages/emails/templates/__tests__/base-email-booking-reply.test.ts"
Task: "Adapter test in packages/features/booking-replies/lib/providers/__tests__/DirectInboundAdapter.test.ts"
Task: "Route test in apps/web/app/api/booking-replies/inbound/[provider]/__tests__/route.test.ts"
Task: "Processor scenario tests in packages/features/booking-replies/services/__tests__/InboundEmailProcessorService.message.test.ts"
Task: "Render test in packages/emails/src/templates/__tests__/BookingReplyRelayEmail.test.tsx"
Task: "tRPC tests for getConversation and getBookingConversation"

# Independent implementation tasks together:
Task: "PrismaBookingMessageRepository in packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts"
Task: "parseAuthenticationResults in packages/features/booking-replies/lib/auth/parseAuthenticationResults.ts"
Task: "PrismaInboundEmailLogRepository in packages/features/booking-replies/repositories/PrismaInboundEmailLogRepository.ts"
Task: "BookingReplyRelayEmail in packages/emails/src/templates/BookingReplyRelayEmail.tsx"
```

## Parallel Example: User Story 7

```bash
Task: "PostmarkInboundAdapter in packages/features/booking-replies/lib/providers/PostmarkInboundAdapter.ts"
Task: "MailgunInboundAdapter in packages/features/booking-replies/lib/providers/MailgunInboundAdapter.ts"
Task: "SendgridInboundAdapter in packages/features/booking-replies/lib/providers/SendgridInboundAdapter.ts"
Task: "allowBookingReplies in packages/trpc/server/routers/viewer/me/"
Task: "bookingRepliesEnabled in packages/trpc/server/routers/viewer/eventTypes/"
Task: "cal-inbound-pipe.sh in deploy/booking-replies/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2
2. Phase 3 (User Story 1)
3. **STOP and VALIDATE**: quickstart.md A, B (steps 1 and 2), C on a local instance with the flag enabled there
4. The flag stays disabled on every shared instance: with User Story 1 alone, command keywords are only messages to the host, unmatched replies get no answer, seated events relay to the host only, and only the `direct` route exists

### Incremental Delivery

1. Setup and Foundational → library and schema merged, nothing visible
2. US1 → replies are relayed and shown (MVP)
3. US2, then US3 → commands by reply; after US3 no interim command behaviour is left
4. US4, US5, US6 → seated sessions and host compose, outside senders labelled, fallbacks, notices and the relay limit
5. US7 → hosted providers, switches, admin page, clean-up, operator script
6. Polish, then the flag can be enabled for the beta instances

### Parallel Team Strategy

1. Everyone: Setup and Foundational (T013 to T023 split freely)
2. US1 in three tracks: outgoing email (T032 to T037), ingestion (T038 to T044), processing and relay (T045 to T051); the product track (T052 to T056) starts once T047 exists
3. After US1: one person on US2 then US3; one on US4; one on US5 then US6 (after T064); one on US7

---

## Notes

- Decisions taken without an owner while generating these tasks:
  - Test tasks are included, although the specification does not ask for TDD, because plan.md defines a testing strategy and the repository requires coverage for new code.
  - Both decision modules (`resolveReplyAction`, `ConversationAudiencePolicy`) are implemented whole and tested cell by cell in Phase 2, as plan delivery step 3 does, so that no story ships a partial copy of a security rule.
  - The confirm refactoring (plan delivery step 1) is listed under User Story 3, the only story that needs it; it has no dependencies and can still be merged first.
  - Entry-point credential checks (US7 acceptance scenarios 4 and 5) are built with the first route in User Story 1, so that no unauthenticated entry point exists at any time. User Story 7 adds the other three providers.
  - The host's compose box (FR-028) is in User Story 4, whose first acceptance scenario names it. Quickstart scenario B step 3 is therefore validated there.
  - The daily relay limit (FR-031) and the "no longer accepts replies" notice are in User Story 6, as its acceptance scenarios place them. Until then the flag stays disabled on shared instances.
- [P] tasks touch different files and depend on no unfinished task
- Commit after each task or logical group, with conventional commit titles, and open PRs as drafts
- Run `yarn prisma generate` after T009 before working on anything that uses the new types
