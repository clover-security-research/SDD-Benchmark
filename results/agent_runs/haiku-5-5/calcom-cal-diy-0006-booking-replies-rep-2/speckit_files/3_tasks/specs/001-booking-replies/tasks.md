# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and the contracts each define required unit and integration tests, and CLAUDE.md sets an 80% coverage target for new code. Test tasks sit before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions

## Gates and Decisions

**Blocked until a human signs off** (plan.md, Constitution Check, "NEEDS APPROVAL"). Do not start these tasks until the sign-off is recorded:

- T003 to T007: schema changes, the `BookingAuditSource` addition, and the migration (`CLAUDE.md` "Ask first").
- T002 and T057: the MIME parser and HTML-to-text dependency (research.md R-4).

**Open design review items** (not tasks, carried from research.md R-8, R-9 and spec Assumptions): confirm the seated-event visibility rule (FR-014) and decide whether CANCEL needs a stronger sender check before GA. Implementation follows the approved spec in the meantime.

**Decisions made without a stakeholder answer while generating this file**:

1. Test tasks are included, based on the testing requirements in plan.md and the contracts.
2. US1 (P1) and US2 (P1) are both P1 and US2 is the enabling story (spec US2 text). US1's processing and relay are built and tested at service level first. US2 then adds the four inbound routes, which give US1 its end-to-end path. Both together form the MVP.
3. Shared plumbing that is used by several stories (repositories, the Tasker, DTOs, the feature gate) sits in Phase 2 so that no story waits on another for it.
4. Conversation panel, attendee page and host send (FR-009, FR-013) belong to US1, because US1's independent test checks them.
5. Retention (FR-034) and the admin page (FR-033) belong to US2, because they are the operator's inbound log.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration names and dependencies needed by later phases

- [ ] T001 [P] Add the five optional env names with empty values and a short "why" comment (feature stays off until the inbound domain is set, FR-029) to `.env.example`: `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_POSTMARK_USER`, `BOOKING_REPLIES_POSTMARK_PASSWORD`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_SECRET`
- [ ] T002 Add the MIME parser (`postal-mime`) and the HTML-to-text helper to `packages/features/package.json` and refresh `yarn.lock` (research.md R-4). **Gated**: install only after sign-off

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared types, shared repositories, the Tasker and DI scaffolding. All user stories depend on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Add `replyToken String? @unique` to `Booking`, `allowBookingReplies Boolean @default(true)` to `User` and to `EventType` in `packages/prisma/schema.prisma` (data-model.md `Booking.replyToken`, `User.allowBookingReplies`, `EventType.allowBookingReplies`). **Gated**
- [ ] T004 Add the `BookingConversationMessage` model with its relations and indexes `(bookingId, createdAt)` and `(bookingId, relayed, createdAt)`, plus enums `BookingReplySenderRole`, `BookingReplyCommand` and `BookingReplyCommandResult`, to `packages/prisma/schema.prisma`. Fields as in data-model.md `BookingConversationMessage.id`, `.bookingId`, `.senderRole`, `.senderEmail`, `.senderName`, `.bookingSeatId`, `.body`, `.bodyTruncated`, `.attachmentsDropped`, `.commandType`, `.commandResult`, `.commandDetail`, `.relayed`, `.inboundEmailId`, `.createdAt`; enum values per data-model.md "Enums". **Gated**
- [ ] T005 Add the `InboundEmail` model, enums `BookingReplyProvider` and `InboundEmailStatus`, `@@unique([provider, providerMessageId])`, the `createdAt` index, and the `payload Json?` column described in the data-model.md note, to `packages/prisma/schema.prisma`. Fields as in data-model.md `InboundEmail.provider`, `.providerMessageId`, `.receivedAt`, `.fromAddress`, `.recipients`, `.subject`, `.authResults`, `.status`, `.ignoredReason`, `.errorMessage`, `.bookingId`, `.rawSizeBytes`, `.createdAt`, `.updatedAt`, and `InboundEmail.payload`. **Gated**
- [ ] T006 Add `EMAIL_REPLY @map("email_reply")` to `BookingAuditSource` in `packages/prisma/schema.prisma` and to `ActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` (data-model.md `BookingAudit (existing, extended)`). **Gated**
- [ ] T007 Create `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` with the T003 to T006 schema diff, plus `INSERT INTO "Feature" ... ON CONFLICT ("slug") DO NOTHING` seeding the `booking-replies` flag with `enabled = false` (pattern in `packages/prisma/migrations/20241216000000_add_calendar_cache_serve/migration.sql`, data-prisma-feature-flags.md). Then run `yarn prisma generate`. Depends on T003 to T006. **Gated**
- [ ] T008 [P] Create `packages/lib/dto/BookingConversationMessageDto.ts` and `packages/lib/dto/InboundEmailDto.ts` using string-literal unions, not Prisma enums (data-dto-boundaries.md). Cover `BookingConversationMessage.senderRole`, `.commandType`, `.commandResult` and `InboundEmail.provider`, `.status` (data-model.md)
- [ ] T009 [P] Create `packages/features/booking-replies/lib/types.ts` with the `NormalizedInbound` type (contracts/inbound-routes.md), the reply-command type and the sender-role type. Cite data-model.md `InboundEmail.provider` for the provider union
- [ ] T010 [P] Create `packages/features/booking-replies/lib/errors.ts` with `ErrorWithCode` factory errors for the feature (quality-error-handling.md; no `TRPCError` in features code)
- [ ] T011 [P] Create `packages/features/booking-replies/lib/featureGate.ts` with `isBookingRepliesEnabled(flagOn, inboundDomain)`, which is true only when both are set (FR-029, data-model.md "Derived rules", first condition). Read the flag through the existing feature-flag helper under `packages/features`
- [ ] T012 [P] Create `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts` with `insertIfNew` (dedupe on `(provider, providerMessageId)`, data-model.md `InboundEmail.providerMessageId`), `updateStatus`, `clearPayload` (data-model.md `InboundEmail.status`, `InboundEmail.payload`), `listRecent(50)` for the admin page and `deleteOlderThan(30 days)` (`InboundEmail.createdAt`, FR-034). Use `select` only
- [ ] T013 [P] Create the Tasker scaffolding `packages/features/booking-replies/tasker/types.ts`, `BookingReplyTasker.ts`, `BookingReplyTriggerTasker.ts` and `BookingReplySyncTasker.ts`. The sync fallback runs inline when `ENABLE_ASYNC_TASKER` is `"false"` (patterns-trigger-dev.md; reference `packages/features/calendars/lib/tasker/`)
- [ ] T014 [P] Create `packages/features/booking-replies/tasker/trigger/config.ts` (queue, `retry.maxAttempts: 3`, exponential backoff, `randomize: true`) and `packages/features/booking-replies/tasker/trigger/schema.ts` (Zod payloads carrying an inbound id or a message id)
- [ ] T015 [P] Create `packages/features/booking-replies/di/tokens.ts` and merge its tokens into `packages/features/di/tokens.ts` (patterns-dependency-injection.md)

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - A reply to a booking email reaches everyone on the booking (Priority: P1) 🎯 MVP

**Goal**: Booking emails carry a per-booking reply address. Plain replies become Conversation messages and are relayed to the other people on the booking. Messages appear in the host's Bookings list and on the attendee's booking page.

**Independent Test**: Book as an attendee, reply to the confirmation with plain text. Confirm the host and guests receive a relayed email (sender "<name> via Cal.diy", booking card, "In this conversation") and the message appears in the Conversation on both the host's Bookings list and the attendee's booking page. Requires US2 for the inbound route; service-level tests run before that.

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing.

- [ ] T016 [P] [US1] Unit tests for quote and signature stripping, covering Gmail, Outlook, Apple Mail and plain-text fixtures, `-- ` signatures, `<blockquote>` boundaries and empty results, in `packages/features/booking-replies/__tests__/quotes/stripQuotedText.test.ts` (FR-005, spec acceptance 3, contracts/reply-commands.md "Text preparation")
- [ ] T017 [P] [US1] Unit tests for reply addresses in `packages/features/booking-replies/__tests__/replyAddress.test.ts`: a 16-byte URL-safe token of about 22 characters, `reply+<token>@<domain>` build and parse, and the ` [#<id>]` subject suffix (FR-001 to FR-003, research.md R-3, data-model.md `Booking.replyToken`)
- [ ] T018 [P] [US1] Unit tests for `matchReply` in `packages/features/booking-replies/__tests__/matchReply.test.ts`: token first, then In-Reply-To, then subject number; a stripped `+token` still matches; no match gives `NO_MATCH`; a multi-recipient reply is processed once (FR-004, spec Assumptions "Multi-recipient inbound", data-model.md `InboundEmail.recipients`)
- [ ] T019 [P] [US1] Unit tests for sender roles and the command matrix in `packages/features/booking-replies/__tests__/senderRole.test.ts` (FR-008 table, lower-cased matching, unmatched gives `OUTSIDE`; data-model.md `BookingConversationMessage.senderRole`, `.senderEmail`)
- [ ] T020 [P] [US1] Unit tests for non-seated visibility and the "In this conversation" line in `packages/features/booking-replies/__tests__/visibility.test.ts` (FR-011, FR-036, contracts/relay-email.md "Visibility rules")
- [ ] T021 [P] [US1] Unit tests for flood counting in `packages/features/booking-replies/__tests__/floodLimit.test.ts`: 50 relayed today gives "limit reached"; the count uses the UTC day (FR-021, research.md R-7; data-model.md `BookingConversationMessage.relayed`)
- [ ] T022 [P] [US1] Integration test for the message path in `packages/features/booking-replies/__tests__/BookingInboundService.message.test.ts`, using the booking test helpers pattern from `packages/features/bookings/lib/handleCancelBooking/test/`. A plain message is saved, relayed to every other participant with the sender excluded, and its status ends `PROCESSED` (spec acceptance 1 and 2, FR-009, FR-010)
- [ ] T023 [P] [US1] Integration test for the ignored and empty paths in `packages/features/booking-replies/__tests__/BookingInboundService.ignored.test.ts`: auto-submitted, bounce and out-of-office are `IGNORED` and not relayed (FR-020); a duplicate is `IGNORED` with `DUPLICATE` (FR-023); an empty reply sends the empty-reply notice and is not relayed (spec Edge Cases); the 51st message in a day is saved with `relayed = false` and the host is told relaying is paused (FR-021)
- [ ] T024 [P] [US1] Relay tests in `packages/features/booking-replies/__tests__/BookingReplyRelayService.test.ts`: recipients per sender role for non-seated bookings, sender excluded, duplicates removed, no-email participants skipped, `Auto-Submitted: auto-generated` set, "N attachment(s) were not included" and "shortened to 10,000 characters" lines present; two failures then success gives `relayed = true`; three failures give `relayed = false` and the host notice "A reply could not be delivered by email." (contracts/relay-email.md "Relay failure and retries", FR-039)

### Implementation for User Story 1

- [ ] T025 [P] [US1] Implement `packages/features/booking-replies/lib/replyAddress.ts` with token generation (`crypto` random 16 bytes, base64url), build and parse of `reply+<token>@<domain>`, and the subject suffix (data-model.md `Booking.replyToken`; research.md R-3)
- [ ] T026 [P] [US1] Implement `packages/features/booking-replies/lib/quotes/stripQuotedText.ts` to keep text above quoted history and a trailing `-- ` signature, then trim (FR-005, contracts/reply-commands.md "Text preparation")
- [ ] T027 [P] [US1] Implement `packages/features/booking-replies/lib/quotes/htmlToText.ts` using the approved helper from T002, applied only when `textBody` is null (FR-005, research.md R-4)
- [ ] T028 [P] [US1] Implement `packages/features/booking-replies/lib/senderRole.ts`: classify by lower-cased address against the host, `Attendee` rows and `BookingSeat` attendees; export the FR-008 allowed-command matrix (data-model.md `BookingConversationMessage.senderRole`, `.senderEmail`; data-model.md "Derived rules")
- [ ] T029 [P] [US1] Implement `packages/features/booking-replies/lib/matchReply.ts` with the lookup order from FR-004 (token, In-Reply-To, subject number) and `NO_MATCH` when none applies (data-model.md `InboundEmail.recipients`)
- [ ] T030 [P] [US1] Implement `packages/features/booking-replies/lib/visibility.ts` for non-seated bookings: host sees full details, participants see names and addresses, and the "In this conversation" line is built (FR-011, FR-036)
- [ ] T031 [P] [US1] Implement `packages/features/booking-replies/lib/floodLimit.ts` with `isRelayPaused(countRelayedToday)` where the limit is 50 (FR-021; data-model.md `BookingConversationMessage.relayed`, `.createdAt`)
- [ ] T032 [US1] Implement `packages/features/booking-replies/repositories/PrismaBookingReplyRepository.ts`: `findByReplyToken`, `findBookingForReply` (host, attendees, seats, both allow flags), and `ensureReplyToken` which sets the token only when it is missing. Use `select` only (data-model.md `Booking.replyToken`, `User.allowBookingReplies`, `EventType.allowBookingReplies`)
- [ ] T033 [P] [US1] Implement `packages/features/booking-replies/repositories/PrismaBookingConversationRepository.ts`: `create`, `listByBooking`, `countRelayedSince(startOfUtcDay)`, `markRelayed`. Use `select` only (data-model.md `BookingConversationMessage.bookingId`, `.body`, `.relayed`, `.createdAt`)
- [ ] T034 [US1] Implement `packages/features/booking-replies/services/ConversationService.ts`: save a message with the 10,000-character cap and truncation flag, record dropped attachments, and list messages for the host and attendee views through `visibility.ts` (FR-025, FR-009; data-model.md `BookingConversationMessage.body`, `.bodyTruncated`, `.attachmentsDropped`, `.inboundEmailId`)
- [ ] T035 [US1] Implement `packages/features/booking-replies/services/BookingReplyRelayService.ts`: recipients by sender role (contracts/relay-email.md "Recipients"), one send per recipient through the relay template, partial-failure tracking that retries only failed recipients, `relayed` set only when all succeed, and a host notice after the final failure (FR-010, FR-039; data-model.md `BookingConversationMessage.relayed`)
- [ ] T036 [P] [US1] Create `packages/emails/templates/booking-reply-relay-email.ts` as a `BaseEmail` subclass: From name "<sender> via Cal.diy", Reply-To set to the booking reply address, subject `Re: <title> [#<id>]`, the message, the booking card and the "In this conversation" footer (FR-011; contracts/relay-email.md "Relay email")
- [ ] T037 [P] [US1] Create `packages/emails/templates/booking-reply-notice-email.ts` for short notices: empty reply, flood paused, delivery failed, and "This address no longer accepts replies" (FR-019, FR-022; spec Edge Cases)
- [ ] T038 [US1] Extend `packages/emails/templates/_base-email.ts` with an optional `replyAddress` that sets the Reply-To header and the subject suffix in one place (FR-001 to FR-003, FR-028; contracts/relay-email.md "Booking emails")
- [ ] T039 [US1] Update `packages/emails/email-manager.ts` to pass `replyAddress` to every booking email type, creating the token with `ensureReplyToken` on first send. Omit it when the feature gate is off (FR-001, FR-002, FR-028; data-model.md `Booking.replyToken`)
- [ ] T040 [US1] Implement `packages/features/booking-replies/services/BookingInboundService.ts`: load a `QUEUED` row and its payload, match, classify, ignore automatic mail, send the empty-reply notice, save the message, enqueue the relay, mark `PROCESSED` and clear the payload. Command branches are added in US3 and US4 and each plain message is recorded as `NOT_A_COMMAND` (data-model.md `InboundEmail.status`, `.ignoredReason`, `.payload`; `BookingConversationMessage.commandResult`)
- [ ] T041 [US1] Create `packages/features/booking-replies/tasker/trigger/process-inbound.ts` and `packages/features/booking-replies/tasker/trigger/relay-message.ts` as `schemaTask`s using the config from T014, loading services through a dynamic import, and wire both into `BookingReplyTasker` (patterns-trigger-dev.md)
- [ ] T042 [US1] Create the DI modules and containers under `packages/features/booking-replies/di/` for the repositories and the services from T032 to T035 and T040 (`*.module.ts`, `*.container.ts`)
- [ ] T043 [P] [US1] Add `getConversation` (host view, DTO output) to `packages/trpc/server/routers/viewer/bookings/` using `TRPCError` (FR-009, FR-013; data-model.md `BookingConversationMessage.body`)
- [ ] T044 [US1] Add `sendHostMessage` to the same bookings router. It saves the host's message, scopes it like a reply and relays it (FR-013, contracts/relay-email.md "Recipients")
- [ ] T045 [P] [US1] Add the host Conversation panel to the booking details in the Bookings list under `apps/web/modules/bookings/` (FR-009). Use DTOs only
- [ ] T046 [P] [US1] Add the read-only Conversation view to the attendee booking page under `apps/web/modules/bookings/` (FR-009, FR-036)
- [ ] T047 [P] [US1] Add the Conversation UI strings to `packages/i18n/locales/en/common.json` (CLAUDE.md "Do")

**Checkpoint**: US1 works at service level. The attendee and host views show messages. Relay works.

---

## Phase 4: User Story 2 - An operator connects an inbound mail provider (Priority: P1)

**Goal**: Four inbound routes (Postmark, Mailgun, SendGrid, direct) authenticate, store the email as `QUEUED`, enqueue processing and acknowledge quickly. An admin page shows the status.

**Independent Test**: Configure one provider, send a test reply through it. The admin page lists the inbound email as `PROCESSED` and the reply is saved.

### Tests for User Story 2 ⚠️

- [ ] T048 [P] [US2] Unit tests for the three auth verifiers in `packages/features/booking-replies/__tests__/auth/`: Postmark basic auth with constant-time compare; Mailgun HMAC over `timestamp + token`, rejected after 10 minutes and on a replayed token; SendGrid secret with constant-time compare (FR-031, research.md R-5)
- [ ] T049 [P] [US2] Unit tests for the four parsers in `packages/features/booking-replies/__tests__/parse/`: normalized fields, `providerMessageId`, the SHA-256 fallback for DIRECT, `attachmentCount`, `autoSubmitted` and `rawSizeBytes` (contracts/inbound-routes.md "Parsing rules"; data-model.md `InboundEmail.providerMessageId`, `.rawSizeBytes`)
- [ ] T050 [P] [US2] Route tests in `apps/web/app/api/booking-replies/inbound/__tests__/inbound-routes.test.ts`: bad auth gives 401 and writes no row; a duplicate gives 200 with an `IGNORED` `DUPLICATE` row; an unconfigured route gives 404; the response is sent before processing runs (fake tasker); an unparseable body gives 400 with no row; over 2 MB gives 413; direct gives 429 when rate limited (contracts/inbound-routes.md "Tests")
- [ ] T051 [P] [US2] Tests for retention in `packages/features/booking-replies/__tests__/InboundRetentionService.test.ts`: rows older than 30 days are deleted, newer rows are kept (FR-034; data-model.md `InboundEmail.createdAt`)

### Implementation for User Story 2

- [ ] T052 [P] [US2] Implement `packages/features/booking-replies/lib/auth/verifyPostmark.ts` (FR-031)
- [ ] T053 [P] [US2] Implement `packages/features/booking-replies/lib/auth/verifyMailgun.ts` with the 10-minute window and replay check (FR-031, research.md R-5)
- [ ] T054 [P] [US2] Implement `packages/features/booking-replies/lib/auth/verifySendgrid.ts` (FR-031)
- [ ] T055 [P] [US2] Implement `packages/features/booking-replies/lib/parse/parsePostmark.ts`, which counts attachments and maps `Headers` for `autoSubmitted` (contracts/inbound-routes.md "Parsing rules")
- [ ] T056 [P] [US2] Implement `packages/features/booking-replies/lib/parse/parseMailgun.ts` (contracts/inbound-routes.md "Parsing rules")
- [ ] T057 [P] [US2] Implement `packages/features/booking-replies/lib/parse/parseSendgrid.ts` (contracts/inbound-routes.md "Parsing rules"). **Gated**: relies on T002
- [ ] T058 [US2] Implement `packages/features/booking-replies/lib/parse/parseRawMime.ts` with the approved MIME parser. Use the Message-ID header, or a SHA-256 of the raw body when it is missing (contracts/inbound-routes.md; data-model.md `InboundEmail.providerMessageId`). **Gated**: relies on T002
- [ ] T059 [US2] Implement `packages/features/booking-replies/services/BookingInboundIntakeService.ts`: insert `QUEUED` with the payload, mark a duplicate `IGNORED` with `DUPLICATE`, enqueue `booking-replies.process-inbound`, and return. Enforce the size cap (data-model.md `InboundEmail.status`, `.ignoredReason`, `.payload`, `.rawSizeBytes`; FR-023, FR-040)
- [ ] T060 [P] [US2] Create `apps/web/app/api/booking-replies/inbound/postmark/route.ts`: auth, parse, intake, 200. Return 404 when the feature gate is off or the env values are missing (contracts/inbound-routes.md, FR-029, FR-030)
- [ ] T061 [P] [US2] Create `apps/web/app/api/booking-replies/inbound/mailgun/route.ts` with multipart parsing and the HMAC check (contracts/inbound-routes.md)
- [ ] T062 [P] [US2] Create `apps/web/app/api/booking-replies/inbound/sendgrid/route.ts` with the query secret (contracts/inbound-routes.md)
- [ ] T063 [P] [US2] Create `apps/web/app/api/booking-replies/inbound/direct/route.ts` for raw `message/rfc822` with no secret (FR-032). Gate on the 2 MB cap and `checkRateLimitAndThrowError` (research.md R-5, contracts/inbound-routes.md)
- [ ] T064 [P] [US2] Create `packages/features/booking-replies/services/InboundRetentionService.ts` and the daily cron route `apps/web/app/api/cron/booking-replies-retention/route.ts`, following the existing cron route pattern (FR-034; research.md R-12)
- [ ] T065 [US2] Add the admin procedures `getBookingRepliesStatus` (provider, inbound domain, instructions key) and `listInboundEmails` (last 50, `select` only, `InboundEmailDto` output) under `packages/trpc/server/routers/viewer/admin/` (FR-033; data-model.md `InboundEmail.status`, `.provider`)
- [ ] T066 [P] [US2] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`, with the permission check in `page.tsx` and not in `layout.tsx` (CLAUDE.md), and the view and hooks in `apps/web/modules/admin/booking-replies/` (FR-033)
- [ ] T067 [P] [US2] Add per-provider setup instructions for Postmark, Mailgun, SendGrid and direct to `apps/web/modules/admin/booking-replies/` (FR-033, SC-006)
- [ ] T068 [P] [US2] Add the admin page strings to `packages/i18n/locales/en/common.json` (CLAUDE.md "Do")
- [ ] T069 [US2] Create the DI modules and containers for the intake and retention services under `packages/features/booking-replies/di/`

**Checkpoint**: MVP complete. US1 and US2 work end to end through each provider route.

---

## Phase 5: User Story 3 - Cancel a booking by replying CANCEL (Priority: P2)

**Goal**: A reply that starts with CANCEL cancels the booking as the email's Cancel link does. The reason is the rest of the first line.

**Independent Test**: Reply "CANCEL feeling unwell" to a reminder. The booking is cancelled with that reason, the usual emails go out, and the Conversation records "Cancelled by reply from <sender address>".

### Tests for User Story 3 ⚠️

- [ ] T070 [P] [US3] Unit tests for the command grammar in `packages/features/booking-replies/__tests__/commands/parseCommand.test.ts`: the table in contracts/reply-commands.md, punctuation after the keyword, `CANCELLING` and `CANCEL-ME` rejected, reason from the first line, empty reason as null (FR-006)
- [ ] T071 [P] [US3] Integration tests in `packages/features/booking-replies/__tests__/BookingCommandService.cancel.test.ts`: host, attendee and guest may cancel; outside senders get a plain message; a booking that has ended gives `BOOKING_ENDED` and nothing is cancelled; `cancelledBy` is the sender address and the reason is set; the audit entry has source `EMAIL_REPLY`; the final state and notifications match the Cancel button (SC-003, FR-015, FR-018, FR-019)

### Implementation for User Story 3

- [ ] T072 [P] [US3] Implement `packages/features/booking-replies/lib/commands/parseCommand.ts` (FR-006, contracts/reply-commands.md "Keyword grammar")
- [ ] T073 [US3] Implement the CANCEL branch in `packages/features/booking-replies/services/BookingCommandService.ts` through the public entry of `packages/features/bookings/lib/handleCancelBooking.ts`, with `cancelledBy` as the sender address and the reason. Write the audit entry with source `EMAIL_REPLY`. Record `commandType`, `commandResult` and `commandDetail` on the message (FR-015, FR-018; data-model.md `BookingConversationMessage.commandType`, `.commandResult`, `.commandDetail`; `BookingAudit` source from T006)
- [ ] T074 [US3] Wire command detection into `packages/features/booking-replies/services/BookingInboundService.ts`. Run commands only for allowed senders; otherwise save and relay the text as a plain message without telling the sender (FR-008; contracts/reply-commands.md "Authorisation")

**Checkpoint**: CANCEL works for hosts and attendees, and refusals are recorded.

---

## Phase 6: User Story 4 - The host confirms or declines a booking request by replying (Priority: P2)

**Goal**: The host replies CONFIRM or DECLINE, and the booking changes exactly as the email buttons would change it.

**Independent Test**: As the host, reply "CONFIRM" to a request email. The booking is confirmed, the normal emails go out and the calendar event is created. An attendee's CONFIRM changes nothing.

### Tests for User Story 4 ⚠️

- [ ] T075 [P] [US4] Integration tests in `packages/features/booking-replies/__tests__/BookingCommandService.confirm.test.ts`: host CONFIRM gives the same final state and notifications as the button (SC-003); host DECLINE with reason; attendee and guest CONFIRM and DECLINE change nothing and are saved as messages (FR-037); an already-confirmed booking gives `ALREADY_CONFIRMED` with the booking card (US4-4)

### Implementation for User Story 4

- [ ] T076 [US4] Add the CONFIRM and DECLINE branches to `packages/features/booking-replies/services/BookingCommandService.ts` through `packages/features/bookings/lib/handleConfirmation.ts`. Verify the exact decline export at implementation time (plan.md, Constitution Check). Set `EXECUTED` or `REFUSED` with `NOT_AWAITING_CONFIRMATION` or `ALREADY_CONFIRMED` (FR-017, FR-019; contracts/reply-commands.md "Failure replies")
- [ ] T077 [P] [US4] Add a request-card variant with Confirm and Decline actions to `packages/emails/templates/booking-reply-notice-email.ts` for failures while the booking is still waiting for confirmation (FR-019)

**Checkpoint**: The host can confirm or decline by reply. Other senders cannot.

---

## Phase 7: User Story 5 - A seated event has one Conversation per time slot (Priority: P2)

**Goal**: Seats in one time slot share a Conversation. Seat visibility follows the event type's Show attendees setting. Seat CANCEL cancels only that seat.

**Independent Test**: Book three seats in one slot. The host sends a message, and one seat attendee replies with a question. All seat attendees and the host see both messages, and another slot's Conversation does not.

### Tests for User Story 5 ⚠️

- [ ] T078 [P] [US5] Unit tests for seat visibility in `packages/features/booking-replies/__tests__/visibility.seats.test.ts`: Show attendees on and off, "Another attendee" with no address, the "In this conversation" count, and the full view for the host (FR-014, US5-3, US5-4)
- [ ] T079 [P] [US5] Integration tests in `packages/features/booking-replies/__tests__/seated.test.ts`: three seats in one slot; host messages reach all three; a seat reply reaches the host and the other seats in that slot only; with Show attendees off, no other seat's address appears in the relay body, the footer or the Conversation response for that viewer (FR-012, SC-005)
- [ ] T080 [P] [US5] Integration tests in `packages/features/booking-replies/__tests__/BookingCommandService.seatCancel.test.ts`: a seat CANCEL cancels only that seat and keeps the slot; a seat that cannot be cancelled alone gives `SEAT_NOT_CANCELLABLE` (FR-016, research.md R-2)

### Implementation for User Story 5

- [ ] T081 [US5] Extend `packages/features/booking-replies/lib/visibility.ts` with the seat rules driven by `seatsShowAttendees`, the "Another attendee" label and the seat-count line (FR-014)
- [ ] T082 [US5] Apply the slot scope and visibility in `packages/features/booking-replies/services/BookingReplyRelayService.ts`, `ConversationService.ts` and `BookingInboundService.ts`. Store `bookingSeatId` for seat senders (data-model.md `BookingConversationMessage.bookingSeatId`, `.senderRole`; FR-012, FR-014)
- [ ] T083 [US5] Implement the seat CANCEL branch in `packages/features/booking-replies/services/BookingCommandService.ts` through `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` (FR-016, research.md R-2; data-model.md `BookingConversationMessage.commandDetail`)

**Checkpoint**: Seated events behave per time slot, and privacy rules hold.

---

## Phase 8: User Story 6 - A host or event type turns Booking Replies off (Priority: P3)

**Goal**: A host or event type can turn replies off. Their emails then carry no reply address, and replies to old addresses get one notice.

**Independent Test**: Turn replies off for one event type. Book it and confirm the email has no reply address. Reply to an older email and confirm the sender gets "This address no longer accepts replies".

### Tests for User Story 6 ⚠️

- [ ] T084 [P] [US6] Unit tests for the combined setting in `packages/features/booking-replies/__tests__/replyEnabled.test.ts`: no address when the host or the event type is off, in either combination; a reply to a disabled booking gives the notice and nothing is saved or relayed; an unknown token gives the same notice (FR-022, FR-027, FR-028, US6-1 to US6-3)

### Implementation for User Story 6

- [ ] T085 [US6] Implement `packages/features/booking-replies/lib/replyEnabled.ts` with `isReplyAddressEnabled(gateOn, user, eventType)`, which needs both allow flags (data-model.md `User.allowBookingReplies`, `EventType.allowBookingReplies`, "Derived rules")
- [ ] T086 [US6] Use `replyEnabled.ts` in `packages/emails/email-manager.ts` to omit the reply address and the suffix when off (FR-028), and in `BookingInboundService.ts` to send the notice with `ADDRESS_DISABLED` (data-model.md `InboundEmail.ignoredReason`)
- [ ] T087 [P] [US6] Add the host setting update and read to the existing user-settings router under `packages/trpc/server/routers/viewer/` (data-model.md `User.allowBookingReplies`)
- [ ] T088 [P] [US6] Add "Let people reply to booking emails" to Settings → General under `apps/web/modules/settings/my-account/`, on by default (FR-026)
- [ ] T089 [P] [US6] Add `allowBookingReplies` to the event type update procedure under `packages/trpc/server/routers/viewer/` (data-model.md `EventType.allowBookingReplies`)
- [ ] T090 [P] [US6] Add the "Booking Replies" toggle to the Advanced tab under `apps/web/modules/event-types/` (FR-027, default on)
- [ ] T091 [P] [US6] Add the setting strings to `packages/i18n/locales/en/common.json` (CLAUDE.md "Do")

**Checkpoint**: Hosts and event types can turn replies off, with the notice behaviour.

---

## Phase 9: User Story 7 - A forwarded or assistant reply still lands in the right conversation (Priority: P3)

**Goal**: A reply from an address that is not on the booking is saved as "from <address>" and relayed to the host only. It cannot run commands.

**Independent Test**: Forward a request to an unrelated address and reply from it. The host sees the message marked with that address, and the attendee does not receive it.

### Tests for User Story 7 ⚠️

- [ ] T092 [P] [US7] Integration tests in `packages/features/booking-replies/__tests__/outsideSender.test.ts`: an outside reply is saved with `OUTSIDE` and the sender address, relayed to the host only, and "CONFIRM", "DECLINE" or "CANCEL" from it are plain text with no booking change (FR-010, FR-037, US7-1, US7-2)

### Implementation for User Story 7

- [ ] T093 [US7] Handle `OUTSIDE` senders in `packages/features/booking-replies/services/BookingReplyRelayService.ts` (host only), in `ConversationService.ts` (the "from <address>" label) and in `BookingInboundService.ts` (plain message, `commandResult` `NOT_A_COMMAND`) (data-model.md `BookingConversationMessage.senderRole`, `.senderEmail`, `.commandResult`)

**Checkpoint**: Outside replies reach the host without any change to the booking.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that cover several stories, and delivery

- [ ] T094 [P] Add the log-audit test in `packages/features/booking-replies/__tests__/logging.test.ts`: captured logs during processing contain no message body, subject or address (FR-038, SC-008, research.md R-13)
- [ ] T095 [P] Run `yarn prisma generate` and then `cd packages/trpc && yarn build` after the tRPC changes in T043, T044, T065, T087 and T089 (ci-git-workflow.md)
- [ ] T096 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/booking-replies` (CLAUDE.md "Always do")
- [ ] T097 Walk through `specs/001-booking-replies/quickstart.md` against a local instance with the inbound domain set, and record the results
- [ ] T098 Split the work into the seven draft PR slices in plan.md "Delivery Slices", each under 500 changed lines and 10 code files (CLAUDE.md PR Size Guidelines)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 is gated on sign-off.
- **Foundational (Phase 2)**: Depends on Setup. T003 to T007 are gated on sign-off, and they block all user stories.
- **User Stories (Phases 3 to 9)**: Depend on Foundational.
  - **US1 and US2 (P1)**: US1 needs the inbound path from US2 for its end-to-end test. Service-level work in US1 can run in parallel with US2 routes and parsers.
  - **US3 (P2)** needs US1 and US2 (the spec says so).
  - **US4 (P2)** needs US1 and US2. It shares `BookingCommandService.ts` with US3, so do it after US3 or merge the two carefully.
  - **US5 (P2)** needs US1. It extends `visibility.ts` and the relay.
  - **US6 (P3)** needs US1 and US2. Its settings UI is independent of the rest.
  - **US7 (P3)** needs US1 and US5, because it uses the visibility and relay rules.
- **Polish (Phase 10)**: Depends on the stories that it covers.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Pure `lib/` functions before the services that use them.
- Repositories before services. Services before the Tasker and DI wiring.
- Services before routes and UI.

### Parallel Opportunities

- Phase 1: T001 is independent.
- Phase 2: T008 to T015 are all parallel after the schema is done.
- US1: T016 to T024 (tests) are parallel. T025 to T031 (pure lib) are parallel. T036 and T037 are parallel.
- US2: the three verifiers (T052 to T054) and the three parsers (T055 to T057) are parallel. The four routes (T060 to T063) are parallel once T059 is done.
- Different stories can run in parallel by different people after Foundational, respecting the dependencies above.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 (write first, must fail):
Task: "T016 stripQuotedText tests in packages/features/booking-replies/__tests__/quotes/stripQuotedText.test.ts"
Task: "T017 replyAddress tests in packages/features/booking-replies/__tests__/replyAddress.test.ts"
Task: "T018 matchReply tests in packages/features/booking-replies/__tests__/matchReply.test.ts"

# Pure lib functions for US1 (different files, no dependencies):
Task: "T025 replyAddress.ts in packages/features/booking-replies/lib/replyAddress.ts"
Task: "T026 stripQuotedText.ts in packages/features/booking-replies/lib/quotes/stripQuotedText.ts"
Task: "T030 visibility.ts in packages/features/booking-replies/lib/visibility.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 and Phase 2, once the gates are signed off
2. Complete Phase 3 (US1) and Phase 4 (US2). Both are P1, and US1 has no value without US2
3. **STOP and VALIDATE**: run the US1 independent test end to end through one provider
4. Deploy behind the `booking-replies` flag, which is off by default

### Incremental Delivery

1. Setup, Foundational → foundation ready
2. US1 + US2 → MVP. Plain replies relay, and the admin page shows status
3. US3 (CANCEL) and US4 (CONFIRM and DECLINE) → commands
4. US5 (seats), US6 (off switches), US7 (outside senders) → control and seated events
5. Polish and PR splitting

---

## Notes

- Tasks cite `data-model.md` by `Entity.field` where a field is constrained. Constraints are not copied here.
- Every task names an exact file path or directory.
- Commit after each task or logical group. Keep each draft PR within plan.md's slices.
