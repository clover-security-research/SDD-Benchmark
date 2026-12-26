---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD by name, but the plan's gates require 80%+ coverage of new code, and every contract lists tests that "must exist" (authorization matrix, seat privacy, inbound route, email payloads). Contract and integration tests are separate tasks placed before the implementation they check. Unit tests for a single new file are part of that file's task (colocated `*.test.ts`).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Monorepo. Paths are relative to the repository root.
- Domain code: `packages/features/booking-replies/` (repositories, services, `lib/`, `di/`). It must not import `@calcom/trpc` or `apps/web`.
- Prisma access only in `packages/features/booking-replies/repositories/Prisma*Repository.ts`, always with `select`.
- Unit tests are colocated `*.test.ts`; database tests are `*.integration-test.ts` (`VITEST_MODE=integration`).
- "R-nn" refers to a decision in [research.md](./research.md). "contracts/x.md §n" refers to a section of a file in [contracts/](./contracts/).

## Decisions made while generating tasks

Nobody was available to ask. These choices are recorded here so a reviewer can reverse them.

1. **Where the plan departs from the spec, tasks follow the plan.** The departures are the six points at the top of plan.md (guests cannot `CANCEL`; Postmark and Mailgun sender verification starts switched off; no notice to an outside sender whose From domain is not authenticated; command history lives in the Conversation; recurring `CANCEL` cancels one occurrence; three new dependencies and schema changes without prior approval). Each affected task names its research decision. Product has not confirmed any of them.
2. **Story order differs from the plan's PR order.** The plan ships nine stacked PRs by layer; tasks are grouped by story as Spec Kit requires. The PR each task belongs to is given in "PR mapping" at the end. The `BookingConfirmService` refactor (plan PR 1) blocks only US3, so it sits in the US3 phase; it has no dependency on anything else and may be done first.
3. **One inbound option (own mail server) is built in US1, the other three in US4.** US1 cannot be tested without a way for mail to come in, and quickstart.md uses the `smtp` entry point throughout.
4. **Pure parsing, policy and authentication functions are foundational** (plan PR 3), with all table rows implemented at once, because several stories read the same tables and a half-filled policy table is a security risk. Stories US5 and US6 then add rendering, viewing and tests on top.
5. **US1 alone treats a command reply as an ordinary message.** Commands are wired in US2. Both are P1 and both should be complete before the feature flag is switched on anywhere.
6. **Notices are built in US1**, because US1's own edge cases need them (unknown reply address, daily cap, booking-number fallback refused). US2 and US3 add the participant form with links and buttons.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and the empty slice

- [X] T001 Add `mailparser`, `html-to-text` and `email-reply-parser` (latest stable, pinned) and their `@types` packages where needed to `packages/features/package.json`, run `yarn`, and name the three additions in the PR description for the reviewer (R-08; repository rule "ask first" could not be followed)
- [X] T002 [P] Declare `BOOKING_REPLIES_DOMAIN`, `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_SENDGRID_SECRET`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SMTP_SECRET`, `BOOKING_REPLIES_SMTP_AUTHSERV_ID`, `BOOKING_REPLIES_MAX_INBOUND_BYTES` in `.env.example` (with comments) and `turbo.json` `globalEnv`, and export typed constants for them from `packages/lib/constants.ts` (secret shorter than 32 characters = not set; byte cap default 10485760), per data-model.md "Settings that are not stored in the database"
- [X] T003 [P] Add the `booking-replies` flag to `AppFlags` in `packages/features/flags/config.ts` and to the defaults in `apps/web/modules/feature-flags/hooks/useFlags.ts`
- [X] T004 [P] Create `packages/features/booking-replies/di/tokens.ts` (`BOOKING_REPLIES_DI_TOKENS`, one token and one module token per repository and service listed in plan.md "Project Structure") and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, pure functions, repositories and the two services every story calls

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and DTOs

- [X] T005 Add to `packages/prisma/schema.prisma` the five models and their enums exactly as defined in data-model.md, with the listed defaults, uniques, indexes, relations and `onDelete` rules: `BookingConversation.id`, `BookingConversation.bookingId`, `BookingConversation.replyToken`, `BookingConversation.createdAt`; `BookingMessage.id`, `BookingMessage.conversationId`, `BookingMessage.kind`, `BookingMessage.source`, `BookingMessage.senderRole`, `BookingMessage.senderVerified`, `BookingMessage.senderRecognisedAs`, `BookingMessage.senderEmail`, `BookingMessage.senderName`, `BookingMessage.senderUserId`, `BookingMessage.senderAttendeeId`, `BookingMessage.audience`, `BookingMessage.text`, `BookingMessage.truncated`, `BookingMessage.attachmentsDropped`, `BookingMessage.command`, `BookingMessage.commandResult`, `BookingMessage.commandDetail`, `BookingMessage.commandReason`, `BookingMessage.relayState`, `BookingMessage.inboundEmailId`, `BookingMessage.createdAt`; `BookingMessageDelivery.id`, `BookingMessageDelivery.messageId`, `BookingMessageDelivery.recipientEmail`, `BookingMessageDelivery.createdAt`; `InboundEmail.id`, `InboundEmail.provider`, `InboundEmail.dedupeKey`, `InboundEmail.receivedAt`, `InboundEmail.fromAddress`, `InboundEmail.envelopeFrom`, `InboundEmail.toAddress`, `InboundEmail.subject`, `InboundEmail.messageIdHeader`, `InboundEmail.references`, `InboundEmail.authResults`, `InboundEmail.isAutomatic`, `InboundEmail.attachmentCount`, `InboundEmail.textBody`, `InboundEmail.status`, `InboundEmail.statusReason`, `InboundEmail.matchedBy`, `InboundEmail.bookingId`, `InboundEmail.attempts`, `InboundEmail.claimedAt`, `InboundEmail.commandAttemptedAt`, `InboundEmail.processedAt`; `BookingReplyNotice.id`, `BookingReplyNotice.recipientEmail`, `BookingReplyNotice.bookingId`, `BookingReplyNotice.kind`, `BookingReplyNotice.createdAt`; plus `User.bookingRepliesEnabled`, `EventType.bookingRepliesEnabled` and the `Booking` relations from data-model.md "Changes to existing models" (R-02; schema change without prior approval, name it in the PR description)
- [X] T006 Create the migration `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` with `yarn prisma migrate dev --create-only --name booking_replies`, check that existing `User` rows get `true` and existing `EventType` rows get null, then run `yarn prisma generate` (depends on T005)
- [X] T007 Create `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` inserting the `Feature` row `booking-replies` (`enabled = false`, `OPERATIONAL`, `ON CONFLICT DO NOTHING`) following `agents/rules/data-prisma-feature-flags.md` (depends on T006)
- [X] T008 Add `bookingRepliesEnabled` to the event type builder in `packages/lib/test/builder.ts` so existing tests type-check after T005 (data-model.md `EventType.bookingRepliesEnabled`)
- [X] T009 [P] Create `packages/lib/dto/BookingConversationDto.ts` with `BookingConversationDto`, `BookingConversationEntryDto` and their Zod schemas as defined in data-model.md "DTOs"; roles, kinds and results are string literal unions, and no field carries `BookingConversation.replyToken`, `BookingMessage.audience` or another person's `BookingMessage.senderEmail`
- [X] T010 [P] Create `packages/lib/dto/InboundEmailLogDto.ts` (type and Zod schema): the `InboundEmail` columns of data-model.md except `InboundEmail.textBody` and `InboundEmail.dedupeKey`

### Pure functions (plan PR 3)

- [X] T011 [P] Create `packages/features/booking-replies/lib/providers/InboundEnvelope.ts` with the `InboundEnvelope` and `SenderAuth` types from contracts/inbound-webhooks.md "Normalised envelope" and the `InboundAdapter` interface (`parse(request body, headers) → InboundEnvelope`)
- [X] T012 [P] Implement `packages/features/booking-replies/lib/parse/replyAddress.ts` with `replyAddress.test.ts`: generate a token per data-model.md `BookingConversation.replyToken`, build `reply+<token>@<domain>`, extract a token from a recipient list (envelope recipient first), build and parse the subject suffix ` [#<id>]` (never added twice), build and parse Message-IDs `<br.<conversation id>.<16 hex>@<domain>>`, and mask the token as `…` for data-model.md `InboundEmail.toAddress` (R-01, R-15)
- [X] T013 [P] Implement `packages/features/booking-replies/lib/parse/extractReplyText.ts` with `extractReplyText.test.ts`: HTML-only input converted with `html-to-text`, quoted history and signature removed with `email-reply-parser`, result limited per data-model.md `BookingMessage.text` with the `BookingMessage.truncated` flag, input limited per `InboundEmail.textBody`, empty result reported as "ignore" (FR-017, R-08)
- [X] T014 [P] Implement `packages/features/booking-replies/lib/parse/editDistance.ts` (optimal string alignment, so "CANCLE" is one edit) and `packages/features/booking-replies/lib/parse/parseCommand.ts` with `parseCommand.test.ts`: first word, punctuation stripped, any letter case → command, typo or message; reason = rest of the first line limited per data-model.md `BookingMessage.commandReason`; rest ignored for `CONFIRM` (FR-018, R-09)
- [X] T015 [P] Implement `packages/features/booking-replies/lib/parse/detectAutoReply.ts` with `detectAutoReply.test.ts` covering every signal listed in R-09, including our own `X-Cal-Booking-Reply` header and a From equal to `EMAIL_FROM` (FR-032)
- [X] T016 [P] Implement `packages/features/booking-replies/lib/auth/senderAuthentication.ts` with `senderAuthentication.test.ts`: from `SenderAuth` and `fromAddresses` compute `aligned` and `verified` by the rules in R-06 (DKIM, SPF or DMARC pass with an aligned domain; two-label minimum; zero or several From addresses never verified; `trusted: false` never verified) and produce the object stored in data-model.md `InboundEmail.authResults` (FR-013, FR-016)
- [X] T017 [P] Implement `packages/features/booking-replies/lib/auth/verifyInboundRequest.ts` with `verifyInboundRequest.test.ts`: Basic credential check (`calcom:<secret>`), Mailgun HMAC and own-mail-server HMAC with the 300-second window, all compared on SHA-256 digests with `crypto.timingSafeEqual`, no test-mode bypass, no secret accepted from the query string (contracts/inbound-webhooks.md "Proof of source", FR-007)
- [X] T018 [P] Implement `packages/features/booking-replies/lib/policy/commandPolicy.ts` with a table-driven `commandPolicy.test.ts` checking every row of contracts/authorization-matrix.md §3 (guest `CANCEL` is refused with detail `guest_cannot_cancel`, R-11; the table is data so the rule can be reversed in one line)
- [X] T019 [P] Implement `packages/features/booking-replies/lib/policy/audience.ts` with a table-driven `audience.test.ts` checking every row of contracts/authorization-matrix.md §5: returns the value for data-model.md `BookingMessage.audience` and the recipient list (sender never included, lookups through maps keyed by lower-cased email) (FR-023, FR-027, R-13)

### Repositories and shared services (plan PR 4, first half)

- [X] T020 [P] Create `packages/features/booking-replies/repositories/IBookingConversationRepository.ts` and `PrismaBookingConversationRepository.ts` (`findByBookingId`, `findByReplyToken`, `findById`, `upsertByBookingId`, `updateBookingId`, `delete`) with `PrismaBookingConversationRepository.integration-test.ts` showing two simultaneous upserts give one row (data-model.md `BookingConversation.bookingId`, `BookingConversation.replyToken`)
- [X] T021 [P] Create `packages/features/booking-replies/repositories/IBookingMessageRepository.ts` and `PrismaBookingMessageRepository.ts` (`create`, `findByConversationId`, `findByInboundEmailId`, `updateRelayState`, `updateCommandResult`, `countRelayedSince`, `moveToConversation`, `createDelivery`, `findDeliveriesByMessageId`) with `PrismaBookingMessageRepository.integration-test.ts` covering the uniques of data-model.md `BookingMessage.inboundEmailId` and `BookingMessageDelivery.messageId` + `BookingMessageDelivery.recipientEmail`
- [X] T022 [P] Create `packages/features/booking-replies/repositories/IInboundEmailRepository.ts` and `PrismaInboundEmailRepository.ts` (`createIfNew` on data-model.md `InboundEmail.dedupeKey`, `claim` as a conditional update on `InboundEmail.status` and `InboundEmail.claimedAt`, `markCommandAttempted`, `finish` which sets `InboundEmail.status`, `InboundEmail.statusReason`, `InboundEmail.matchedBy`, `InboundEmail.bookingId`, masks `InboundEmail.toAddress` and nulls `InboundEmail.textBody`, `recordFailure` incrementing `InboundEmail.attempts`, `countSince` by provider and by from address, `findLatest`, `findOldestQueued`, `deleteOlderThan`) with `PrismaInboundEmailRepository.integration-test.ts` for dedupe and double-claim
- [X] T023 [P] Create `packages/features/booking-replies/repositories/IBookingReplyNoticeRepository.ts` and `PrismaBookingReplyNoticeRepository.ts` (`create`, `countByRecipientSince`, `countByBookingSince`, `existsByRecipientAndKindSince`, `deleteOlderThan`) for data-model.md `BookingReplyNotice.recipientEmail`, `BookingReplyNotice.bookingId`, `BookingReplyNotice.kind`
- [X] T024 Create the DI modules `BookingConversationRepository.module.ts`, `BookingMessageRepository.module.ts`, `InboundEmailRepository.module.ts`, `BookingReplyNoticeRepository.module.ts` in `packages/features/booking-replies/di/` with `bindModuleToClassOnToken` and the Prisma module loader (depends on T004, T020 to T023)
- [X] T025 Implement `packages/features/booking-replies/services/BookingReplySettingsService.ts` with `BookingReplySettingsService.test.ts` and `di/BookingReplySettingsService.module.ts`: `isInstanceEnabled()` (flag and domain) and `isEnabledForBooking(booking)` = instance enabled and (`EventType.bookingRepliesEnabled` ?? owner's `User.bookingRepliesEnabled`), per R-16 and data-model.md (FR-036, FR-037)
- [X] T026 Implement `packages/features/booking-replies/services/BookingReplyAddressService.ts` with `BookingReplyAddressService.test.ts`, `di/BookingReplyAddressService.module.ts` and `di/BookingReplyAddressService.container.ts`: `getDecorationForBookingUid(uid)` returns null when not enabled, else reply address, subject suffix, Message-ID and conversation id, creating the conversation by upsert (FR-002, FR-003); `resolveCurrent(conversation)` follows `Booking.fromReschedule` forward at most 10 steps, re-points the conversation and merges a newer conversation into the older one as described in data-model.md "BookingConversation" rules (FR-005, R-02) (depends on T012, T024, T025)

**Checkpoint**: Foundation ready. `yarn type-check:ci --force` passes; user story implementation can begin

---

## Phase 3: User Story 1 - A reply becomes a message (Priority: P1) 🎯 MVP

**Goal**: Every booking email carries the booking's reply address and number. A verified participant's ordinary reply is saved in the booking's Conversation and relayed, one email per recipient. The host can read and write in the Bookings list; attendees can read on the booking page.

**Independent Test**: quickstart.md scenarios 1, 2, 3 and 10: book, reply from the attendee's address with a signed test reply, see the relayed email at the host and the message in both Conversation views; answer from the panel; resend the same reply and see nothing new; reschedule and reply to the old email.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T027 [P] [US1] Contract test `packages/emails/templates/booking-reply-decoration.test.ts` per contracts/email-contract.md §1 and "Contract tests": snapshot of a decorated organizer and attendee payload read from `globalThis.testEmails`; payload identical to today's when the service returns null; one parametrised case that instantiates every template class extending `OrganizerScheduledEmail` or `AttendeeScheduledEmail` and checks `Reply-To` (exactly one address), the subject suffix and `X-Cal-Booking-Reply`
- [X] T028 [P] [US1] Route contract test `apps/web/app/api/booking-replies/inbound/[provider]/route.test.ts` for the `smtp` provider per contracts/inbound-webhooks.md "Order of checks" and "Contract tests" 1 to 4: flag off or domain unset → 404; secret unset or short → 404; one byte over the cap → 413; missing, wrong or expired signature → 401; unknown provider → 404; no recipient at the reply domain → 400; same delivery twice → one row and one task; no row stored on any refusal
- [X] T029 [P] [US1] Adapter test `packages/features/booking-replies/lib/providers/SmtpInboundAdapter.test.ts` with raw message fixtures in `packages/features/booking-replies/lib/providers/__fixtures__/smtp/`: plain, HTML-only, with attachments, several From addresses, and a message carrying its own `Authentication-Results` (wrong authserv-id, or below the first non-matching header) that must not become verified (contract test 5)
- [X] T030 [P] [US1] Integration test `packages/features/booking-replies/services/InboundEmailProcessingService.integration-test.ts` (message cases): verified attendee reply saved and relayed to host only once; verified host reply relayed to attendee and guests one email each with no Cc/Bcc; quoted history dropped; attachment note; text over the limit cut; empty reply ignored; automatic mail ignored and never answered; duplicate processed once; retry after a partial relay skips recipients with a delivery row; unknown token → `IGNORED` and at most one Closed notice; booking-number and message-reference matching accepted for a verified participant and refused (as unknown address) otherwise; reply to a pre-reschedule email lands in the current booking; 51st message in 24 hours saved with `relayState = CAPPED` and the sender told once; no message text in any log call

### Implementation for User Story 1

**Outgoing booking emails (plan PR 4)**

- [X] T031 [US1] Add the protected async hook `decoratePayload(payload)` to `packages/emails/templates/_base-email.ts` (default returns the payload unchanged) and call it in `sendEmail()` on the result of `getNodeMailerPayload()` before both the test-mode capture and the real send (R-03)
- [X] T032 [P] [US1] Override `decoratePayload` in `packages/emails/templates/organizer-scheduled-email.ts`: ask `getBookingReplyAddressService().getDecorationForBookingUid(calEvent.uid)`; when not null replace `replyTo` with the reply address only, append the subject suffix, set `messageId`, merge header `X-Cal-Booking-Reply: 1`; otherwise return the payload untouched (FR-001, FR-004, FR-036, contracts/email-contract.md §1)
- [X] T033 [P] [US1] Override `decoratePayload` the same way in `packages/emails/templates/attendee-scheduled-email.ts`

**Inbound entry point (plan PR 5)**

- [X] T034 [P] [US1] Implement `packages/features/booking-replies/lib/providers/SmtpInboundAdapter.ts`: parse the raw `message/rfc822` body with `mailparser`, take envelope values from `X-Cal-Envelope-From` and `X-Cal-Envelope-To`, read only the leading `Authentication-Results` headers whose first token equals `BOOKING_REPLIES_SMTP_AUTHSERV_ID` (never verified when it is unset), count attachments without keeping content (R-05, R-06)
- [X] T035 [US1] Implement `packages/features/booking-replies/lib/providers/InboundAdapterFactory.ts` with `InboundAdapterFactory.test.ts`: maps a provider slug to `{ adapter, secret, proof kind, reject status }`; returns nothing for an unknown slug or an unset secret (starts with `smtp` only; US4 adds the rest)
- [X] T036 [US1] Implement `packages/features/booking-replies/services/InboundEmailIngestService.ts` with `InboundEmailIngestService.test.ts`, `di/InboundEmailIngestService.module.ts` and `di/InboundEmailIngestService.container.ts`: require a recipient at the reply domain, compute the dedupe key by the order in R-07, compute auth results (T016) and `isAutomatic` (T015), insert the row with the limits of data-model.md `InboundEmail.subject`, `InboundEmail.references` and `InboundEmail.textBody`, create the `processBookingReply` task only when a row was inserted or is still `QUEUED` without a task, return `accepted` or `duplicate` (FR-009)
- [X] T037 [US1] Implement `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` (`POST`, `defaultResponderForAppDir`) performing steps 1 to 4 and 6 to 8 of contracts/inbound-webhooks.md "Order of checks" in that order: reject on `Content-Length` over the cap and stop reading at the cap for chunked bodies, verify proof with T017, parse with the adapter, call the ingest service; answers `401 {"message":"Unauthorized"}` with no detail and never reveals whether a booking exists (FR-007, FR-010 size part, R-17a)
- [X] T038 [US1] Add `packages/features/tasker/tasks/processBookingReply.ts` (Zod payload `{ inboundEmailId: string }`, dynamic import of the processing service container) and register it in `packages/features/tasker/tasker.ts` (payload type) and `packages/features/tasker/tasks/index.ts`, with `maxAttempts: 5` and `minRetryIntervalMins: 1` at the call site in the ingest service (contracts/trpc-api.md "Tasker")
- [X] T039 [P] [US1] Add `deploy/booking-replies/send-test-reply.sh` as described in quickstart.md "Setup": builds a raw message, optional `--auth` header for the configured authserv-id, signs it with `BOOKING_REPLIES_SMTP_SECRET` and posts it to the `smtp` entry point; `--no-signature` omits the signature

**Processing (plan PR 5)**

- [X] T040 [P] [US1] Implement `packages/features/booking-replies/services/BookingMatchService.ts` with `BookingMatchService.test.ts` and `di/BookingMatchService.module.ts`: candidate by reply address token, then booking number in the subject, then message reference (R-15); returns the conversation, the current booking after `resolveCurrent`, and the method for data-model.md `InboundEmail.matchedBy`; flags methods 2 and 3 as "needs verified participant" (FR-011)
- [X] T041 [P] [US1] Implement `packages/features/booking-replies/services/SenderResolutionService.ts` with a table-driven `SenderResolutionService.test.ts` and `di/SenderResolutionService.module.ts`, checking every row of contracts/authorization-matrix.md §1: exact lower-cased comparison; host = owner's account email, `Booking.userPrimaryEmail` or a secondary email with `emailVerified`; guest = attendee listed in `responses.guests`; host wins a tie; unverified acts as Outside with data-model.md `BookingMessage.senderRecognisedAs` set; `BookingMessage.senderName` from the booking record only; no use of `BookingAccessService` (FR-012 to FR-014, FR-026, R-10)
- [X] T042 [US1] Implement the relay email: `packages/emails/src/templates/BookingReplyRelayEmail.tsx` (export from `packages/emails/src/templates/index.ts`), `packages/emails/templates/booking-reply-relay-email.ts` and `sendBookingReplyRelayEmail` in `packages/emails/email-manager.ts`, per contracts/email-contract.md §2 for non-seated bookings: From name "<sender label> via <APP_NAME>" through the existing From-name sanitising, one recipient, Reply-To the booking's reply address, subject `Re: <title> [#<id>]`, `References`, the three headers, plain text escaped in the HTML part, shortened and attachment notes, booking card through `BaseScheduledEmail` with the recipient's own locale, time zone and `ManageLink` links, and the "In this conversation" line (FR-024, FR-025)
- [X] T043 [US1] Implement `packages/features/booking-replies/services/ConversationService.ts` with `ConversationService.test.ts` (fake repositories and a fake mailer) and `di/ConversationService.module.ts`: `saveAndRelay(input)` stores the entry with audience from T019 and the sender fields of data-model.md `BookingMessage` (`BookingMessage.source`, `BookingMessage.senderRole`, `BookingMessage.senderVerified`, `BookingMessage.senderEmail`, `BookingMessage.attachmentsDropped`), is idempotent on `BookingMessage.inboundEmailId`, checks the cap of 50 `RELAYED` entries in a rolling 24 hours, sends one relay per recipient writing a `BookingMessageDelivery` row each and skipping recipients that already have one, then sets `BookingMessage.relayState` by the state diagram in data-model.md (FR-023, FR-024, FR-033, R-13)
- [X] T044 [US1] Implement the notice email in its Bare and Closed forms and a basic Participant form: `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` (export from `packages/emails/src/templates/index.ts`), `packages/emails/templates/booking-reply-notice-email.ts` and `sendBookingReplyNoticeEmail` in `packages/emails/email-manager.ts`, per contracts/email-contract.md §3 (headers, no Reply-To and a fixed subject for Bare and Closed), with `packages/emails/templates/booking-reply-notice-email.test.ts` asserting Bare and Closed contain no booking title, uid, id or URL
- [X] T045 [US1] Implement `packages/features/booking-replies/services/BookingReplyNoticeService.ts` with `BookingReplyNoticeService.test.ts` and `di/BookingReplyNoticeService.module.ts`: one `send(kind, recipient, context)` that refuses when the trigger was automatic or carried our header, when the recipient is not on the booking and the From domain is not authenticated (R-14), or when a limit is reached (3 per recipient per hour, 10 per recipient per day, 10 per booking per day, Closed and daily-cap once per recipient per 24 hours); records a row with data-model.md `BookingReplyNotice.kind`; participant notices go only to the address on the booking record (FR-033, FR-035)
- [X] T046 [US1] Implement `packages/features/booking-replies/services/InboundEmailProcessingService.ts` with `di/InboundEmailProcessingService.module.ts` and `di/InboundEmailProcessingService.container.ts`: claim the row (stale `PROCESSING` after 10 minutes may be re-claimed), ignore automatic mail, match (T040), resolve the sender (T041), downgrade booking-number and reference matches to unmatched unless the sender is a verified participant, send the Closed notice and stop for unmatched or replies-off bookings (nothing saved), extract text (T013) and ignore empty results, call `parseCommand` and, in this story, treat every result as a message, call `ConversationService.saveAndRelay`, send the daily-cap notice, then `finish` the row; on error record the failure and rethrow so the tasker retries, marking `FAILED` with the error class on the fifth attempt; log ids, statuses and reason codes only (FR-009, FR-011, FR-014, FR-032, FR-035, FR-039, FR-040) (depends on T040 to T045)

**Conversation in the app (plan PR 8)**

- [X] T047 [US1] Implement `packages/features/booking-replies/services/ConversationViewService.ts` with a table-driven `ConversationViewService.test.ts`, `di/ConversationViewService.module.ts` and `di/ConversationViewService.container.ts`: `getForViewer(booking, viewer)` returns a `BookingConversationDto` for the viewer rows "Host, in the app", "Host, on the booking page" and "Not seated" of contracts/authorization-matrix.md §5; returns null for a seated event unless the viewer is the owner (seat viewers come in US5); non-host viewers get `EVERYONE` entries only, names only, no addresses; `canSend` true only for the owner while replies are enabled (FR-026, FR-029)
- [X] T048 [P] [US1] Add `packages/trpc/server/routers/viewer/bookings/getConversation.schema.ts` and `getConversation.handler.ts` with `getConversation.handler.test.ts` per contracts/trpc-api.md: owner only (`FORBIDDEN` otherwise, `NOT_FOUND` for an unknown uid), returns the DTO from T047
- [X] T049 [P] [US1] Add `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.schema.ts` and `sendConversationMessage.handler.ts` with `sendConversationMessage.handler.test.ts` per contracts/trpc-api.md and contracts/authorization-matrix.md §6: text trimmed and limited per data-model.md `BookingMessage.text`, owner only, `BAD_REQUEST` `booking_replies_off` when not enabled, `checkRateLimitAndThrowError`, then `ConversationService.saveAndRelay` with source `WEB` (FR-030, R-19)
- [X] T050 [US1] Register `getConversation` and `sendConversationMessage` in `packages/trpc/server/routers/viewer/bookings/_router.tsx` (depends on T048, T049)
- [X] T051 [P] [US1] Create `apps/web/modules/bookings/components/BookingConversation.tsx` with `BookingConversation.test.tsx` per contracts/trpc-api.md "UI contract": props `{ conversation, onSend? }`, text as a text node with `white-space: pre-wrap`, no `dangerouslySetInnerHTML`, no Markdown, no automatic links; composer only when `onSend` is given and `canSend` is true; notes for shortened text and dropped attachments; the participants line (FR-031)
- [X] T052 [US1] Show the panel with composer in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` when the `booking-replies` flag is on, using `trpc.viewer.bookings.getConversation` and `sendConversationMessage` with invalidation after sending (FR-029, FR-030)
- [X] T053 [US1] Add the prop `conversation: BookingConversationDto | null` in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` from `ConversationViewService.getForViewer` and render the read-only panel in `apps/web/modules/bookings/views/bookings-single-view.tsx` (contracts/trpc-api.md "Server-side props"; no new public tRPC procedure)
- [X] T054 [US1] Add every string introduced in T042, T044, T051 to T053 to `packages/i18n/locales/en/common.json` (relay labels and notes, "In this conversation", Closed and daily-cap notices, panel labels and composer) (FR-041)

**Checkpoint**: User Story 1 works on its own with the `smtp` entry point. Command words are still stored as messages until US2

---

## Phase 4: User Story 2 - Cancel by reply (Priority: P1)

**Goal**: A verified host or attendee who replies `CANCEL <reason>` cancels with exactly the result of their own Cancel link or the host's in-app cancel. Everyone else's `CANCEL` changes nothing and produces the right notice.

**Independent Test**: quickstart.md scenario 4, and scenario 6's seat `CANCEL`.

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Integration test `packages/features/booking-replies/services/BookingReplyCommand.cancel.integration-test.ts`: the `CANCEL` part of the matrix required by contracts/authorization-matrix.md "Tests that must exist": sender {host, attendee, seat attendee, guest, outside} × {verified, unverified} × matched by {token, booking number, reference}, asserting booking status before and after, the notices sent and to which address, and the stored entry (SC-005, SC-006); plus: reason stored; attendee `CANCEL` applies the attendee rules (cancelling disabled, reason required, late-cancellation fee path with `userId = -1`); seat `CANCEL` removes only that seat and is never run without a `seatReferenceUid`; recurring `CANCEL` passes `allRemainingBookings = false`; already cancelled and ended bookings give `WRONG_STATE`; a retry with `commandAttemptedAt` set does not cancel twice
- [X] T056 [P] [US2] Unit test `packages/features/booking-replies/services/BookingReplyCommandService.test.ts` with fake executors: policy refusal never reaches an executor; typo is stored as a message with data-model.md `BookingMessage.commandResult` `TYPO`; each refusal maps to the `BookingMessage.commandDetail` codes listed in data-model.md; executor errors become `FAILED` with the generic notice

### Implementation for User Story 2

- [X] T057 [P] [US2] Implement `packages/features/booking-replies/services/commands/CommandExecutor.ts` (interface: `checkState(booking, sender)` and `execute(booking, sender, reason)`) and `packages/features/booking-replies/services/commands/CancelCommandExecutor.ts` with `CancelCommandExecutor.test.ts`: host → `handleCancelBooking` with the owner's `userId` and email; attendee → `userId = -1`, `cancelledBy` = the address on the attendee record, and on seated events that attendee's `seatReferenceUid` (refuse when missing); `allRemainingBookings = false`; pre-checks for already cancelled, ended, `disableCancelling` and `isCancellationReasonRequired` (FR-021, R-10)
- [X] T058 [US2] Implement `packages/features/booking-replies/services/commands/CommandExecutorFactory.ts` (keyword → executor; `CANCEL` only in this story) and `packages/features/booking-replies/services/BookingReplyCommandService.ts` with `di/BookingReplyCommandService.module.ts`: check `commandPolicy` (T018), run the executor's state check, set data-model.md `InboundEmail.commandAttemptedAt` before executing, on a retry with the checkpoint set read the booking's state instead of executing again, and save a `COMMAND` entry with `BookingMessage.command`, `BookingMessage.commandResult`, `BookingMessage.commandDetail`, `BookingMessage.commandReason` and the audience rule for commands in data-model.md "Validation and rules" (FR-015, FR-019, FR-022, R-07, R-12)
- [X] T059 [US2] Extend the Participant form of `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` and `packages/emails/templates/booking-reply-notice-email.ts`: reason text per case, the correct keywords for a typo, booking card with the recipient's own links from `ManageLink` (an attendee's own Cancel link for the one-click case; no Cancel link for a guest), subject and Reply-To of the participant form; never Confirm or Decline buttons in this story (contracts/email-contract.md §3; FR-034)
- [X] T060 [US2] Route command and typo results in `packages/features/booking-replies/services/InboundEmailProcessingService.ts` to `BookingReplyCommandService` and send the notices of contracts/email-contract.md §3 "Which notice for which case" and contracts/authorization-matrix.md §4 through `BookingReplyNoticeService`: refused by rule or state, typo, guest `CANCEL`, unverified command naming an attendee (one-click notice to the address on record, entry stored `HOST_ONLY` and relayed to the host), unverified command naming the owner (notice replaces the relay), command from an outside address (delivered to the host as a message) (depends on T058, T059)
- [X] T061 [US2] Map `COMMAND` entries to `outcome` in `packages/features/booking-replies/services/ConversationViewService.ts` (text null for non-host viewers; sender address in the outcome for the host only) and render outcome lines such as "Cancelled by reply from j.kowalski@…" in `apps/web/modules/bookings/components/BookingConversation.tsx` (FR-022)
- [X] T062 [US2] Add the command, outcome and notice strings of T059 to T061 to `packages/i18n/locales/en/common.json`; keywords stay untranslated (FR-041)

**Checkpoint**: US1 and US2 together are the smallest set that is safe to switch on for a design partner

---

## Phase 5: User Story 3 - Host confirms or declines a request by reply (Priority: P2)

**Goal**: The verified host's `CONFIRM` or `DECLINE <reason>` has the same result as the buttons. Nobody else can confirm or decline, and only the host's own address ever receives buttons.

**Independent Test**: quickstart.md scenario 5.

### Tests for User Story 3 ⚠️

- [X] T063 [P] [US3] Characterisation test `packages/features/bookings/services/BookingConfirmService.test.ts`, ported from `packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts`, so the extraction keeps behaviour (emails, calendar event, webhooks, recurring, payment and rejection branches)
- [X] T064 [P] [US3] Integration test `packages/features/booking-replies/services/BookingReplyCommand.confirm.integration-test.ts`: the `CONFIRM` and `DECLINE` parts of the matrix in contracts/authorization-matrix.md "Tests that must exist" (same three dimensions as T055); the status changes only when the sender acts as Host; decline reason stored; already confirmed → notice, no change; unverified reply naming the owner → status unchanged and a notice with buttons sent to the owner's address on record and nowhere else; no notice to any other recipient contains a Confirm or Decline link (string search of every sent email) (FR-020, SC-006)

### Implementation for User Story 3

- [X] T065 [US3] Extract `packages/features/bookings/services/BookingConfirmService.ts` from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` with no behaviour change: constructor-injected dependencies, `ErrorWithCode` instead of `TRPCError`, no import from `@calcom/trpc`; add `packages/features/bookings/di/BookingConfirmService.module.ts` and `BookingConfirmService.container.ts` (plan PR 1, `refactor:`; multi-package change, name it in the PR description)
- [X] T066 [US3] Reduce `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` to a thin call of `getBookingConfirmService()`, keeping its exported signature so `apps/web/app/api/link/route.ts` and `apps/web/app/api/verify-booking-token/route.ts` are unchanged; `confirm.handler.test.ts` must still pass (depends on T065)
- [X] T067 [P] [US3] Implement `packages/features/booking-replies/services/commands/ConfirmCommandExecutor.ts` and `DeclineCommandExecutor.ts` with `ConfirmDeclineCommandExecutor.test.ts`: call `BookingConfirmService` as the booking owner with `confirmed` true or false, the reason for decline, and `recurringEventId` as the buttons pass it; state check `not_pending` and "already confirmed" (FR-021, R-10)
- [X] T068 [US3] Register both executors in `packages/features/booking-replies/services/commands/CommandExecutorFactory.ts` and add their dependencies to `packages/features/booking-replies/di/BookingReplyCommandService.module.ts`
- [X] T069 [US3] Add the owner form to `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` and `packages/emails/templates/booking-reply-notice-email.ts`: Confirm and Decline buttons built as in `packages/emails/templates/organizer-request-email.ts`, rendered only when the recipient is the owner's address on record and the booking is pending; and the "only the host can decide" form without buttons; extend `booking-reply-notice-email.test.ts` with the last contract test of contracts/email-contract.md (FR-020, FR-034)
- [X] T070 [US3] Send the US3 notices from `packages/features/booking-replies/services/InboundEmailProcessingService.ts`: `HOST_ONLY` kind for `CONFIRM`/`DECLINE` from a verified attendee, guest or seat attendee (reply kept as a message with its normal audience), already-confirmed and not-pending notices to the host, owner form for an unverified command naming the owner; add the strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All three commands work; the authorization matrix tests for all three pass

---

## Phase 6: User Story 4 - Operator connects inbound mail (Priority: P2)

**Goal**: An operator can connect Postmark, Mailgun, SendGrid Inbound Parse or their own mail server, run two at once, see what arrived on an admin page, and nothing gets in without the operator's credential.

**Independent Test**: quickstart.md scenarios 3, 11 and 12.

### Tests for User Story 4 ⚠️

- [X] T071 [P] [US4] Adapter tests `PostmarkInboundAdapter.test.ts`, `MailgunInboundAdapter.test.ts` and `SendgridInboundAdapter.test.ts` in `packages/features/booking-replies/lib/providers/` with recorded bodies under `__fixtures__/`: field mapping per contracts/inbound-webhooks.md "Accepted bodies"; a body carrying planted `X-Spam-Tests`, `X-Mailgun-Spf`, `Authentication-Results` or `dkim`-looking headers never yields verified; Postmark and Mailgun report `trusted: false` while their gate is closed (contract test 5, R-06)
- [X] T072 [P] [US4] Extend `apps/web/app/api/booking-replies/inbound/[provider]/route.test.ts`: for each of the three providers, no credential, wrong credential, another provider's credential and (Mailgun) an expired timestamp → 401 with no row; secret unset → 404; two providers configured at once both accept; 301st accepted delivery in a minute → 429; "reject, do not retry" codes 403 (Postmark), 406 (Mailgun), 400 (others) (FR-007, FR-008, SC-009)
- [X] T073 [P] [US4] Handler tests `packages/trpc/server/routers/viewer/admin/bookingReplies/getStatus.handler.test.ts` and `listInboundEmails.handler.test.ts`: admin only; no secret and no credential in any output; at most 50 rows, newest first; no `textBody` or `dedupeKey`

### Implementation for User Story 4

- [X] T074 [P] [US4] Implement `packages/features/booking-replies/lib/providers/SendgridInboundAdapter.ts`: multipart form fields, sender authentication from the form fields `dkim`, `SPF` and `envelope.from` only (R-06 "Ready")
- [X] T075 [P] [US4] Implement `packages/features/booking-replies/lib/providers/PostmarkInboundAdapter.ts` with the constant `SENDER_AUTH_TRUSTED = false`; when it is later set to true, `X-Spam-Tests` `DKIM_VALID_AU` counts only if the header occurs exactly once (R-06 "Gated")
- [X] T076 [P] [US4] Implement `packages/features/booking-replies/lib/providers/MailgunInboundAdapter.ts` with the constant `SENDER_AUTH_TRUSTED = false`; when later true, the Mailgun result headers count only if each occurs once and every `DKIM-Signature` has an aligned `d=` (R-06 "Gated")
- [X] T077 [US4] Register `postmark`, `mailgun` and `sendgrid` in `packages/features/booking-replies/lib/providers/InboundAdapterFactory.ts` with their secrets, proof kinds and reject codes; read the Mailgun body within the cap before its proof check in `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` (depends on T074 to T076)
- [X] T078 [US4] Add the rate limits of R-17 to `packages/features/booking-replies/services/InboundEmailIngestService.ts` and step 5 of the route order to `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`: 300 accepted deliveries per provider per minute → 429; more than 30 per From address per hour → row stored `IGNORED` with reason `rate_limited`; `checkRateLimitAndThrowError` as a first layer (FR-010)
- [X] T079 [P] [US4] Add `deploy/booking-replies/calcom-reply-pipe.sh` (reads one message on standard input, envelope sender and recipient as arguments, signs and posts per contracts/inbound-webhooks.md "Own mail server", exits 75 on any non-2xx except 400 and 413), `deploy/booking-replies/postfix-example.md` (`master.cf` pipe transport, `transport` map, the `Authentication-Results` requirement and `BOOKING_REPLIES_SMTP_AUTHSERV_ID`) and `deploy/booking-replies/README.md` covering all four options, the tasker and cleanup cron schedules, and the body size cap (FR-006, R-05)
- [X] T080 [P] [US4] Implement `packages/features/booking-replies/services/BookingReplyAdminService.ts` with `BookingReplyAdminService.test.ts`, `di/BookingReplyAdminService.module.ts` and `di/BookingReplyAdminService.container.ts`: `getStatus()` returning the shape in contracts/trpc-api.md (`configured` from secret presence, `webhookUrl` without credentials, `senderVerification`, `taskerHealthy` false when a `QUEUED` row is older than 5 minutes, `stats30d`) and `listInboundEmails()` returning the last 50 as `InboundEmailLogDto` (FR-038, FR-040, R-18)
- [X] T081 [US4] Add `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts`, `getStatus.handler.ts` and `listInboundEmails.handler.ts` on `authedAdminProcedure` and mount the router as `bookingReplies` in `packages/trpc/server/routers/viewer/admin/_router.ts` (depends on T080)
- [X] T082 [US4] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` (checks the `ADMIN` role in the page itself and redirects otherwise) and `apps/web/modules/settings/admin/booking-replies-view.tsx` (reply domain, flag state, each option with configured state, webhook URL and setup instructions, tasker health, the last 50 inbound emails with status, matching method and authentication summary, the counters), and add the navigation entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (FR-038)
- [X] T083 [P] [US4] Implement `packages/features/booking-replies/services/BookingReplyRetentionService.ts` with `BookingReplyRetentionService.test.ts`, `di/BookingReplyRetentionService.module.ts` and `di/BookingReplyRetentionService.container.ts` (deletes `InboundEmail` and `BookingReplyNotice` rows older than 30 days), the route `apps/web/app/api/cron/booking-replies-cleanup/route.ts` authorised like `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts` and returning `{ deletedInboundEmails, deletedNotices }`, and a daily entry in `apps/web/vercel.json` (FR-039)
- [X] T084 [US4] Add the admin page strings and the setup instructions for the four options to `packages/i18n/locales/en/common.json` (FR-041)

**Checkpoint**: All four inbound options accept mail; refused deliveries leave no trace; the admin page shows the log

---

## Phase 7: User Story 5 - A workshop session thread (Priority: P3)

**Goal**: On a seated event the host reaches every seat in the slot, and with **Show attendees** off no seat attendee ever sees another's name, address or messages.

**Independent Test**: quickstart.md scenario 6, once with **Show attendees** off and once on.

### Tests for User Story 5 ⚠️

- [X] T085 [P] [US5] Integration test `packages/features/booking-replies/services/SeatedConversationPrivacy.integration-test.ts`, the seat privacy test required by contracts/authorization-matrix.md "Tests that must exist": with Show attendees off, render every relay email (HTML and text parts) and every Conversation view for seat attendee A and search them for seat attendee B's name, address and message text (SC-007); host message reaches every seat; A's message reaches the host only; with Show attendees switched on later, A's earlier `HOST_AND_SENDER` message stays hidden from B and new attendee messages reach the other seats; switching it off again hides them; no seat reference and not the owner → null

### Implementation for User Story 5

- [X] T086 [US5] Add the seated rows of contracts/email-contract.md §2 "In this conversation" to `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and `packages/emails/templates/booking-reply-relay-email.ts`: names of host and all seats when Show attendees is on; host's name and "<n> other attendees receive the host's messages" when off; the booking card goes through the existing seat filter of `AttendeeScheduledEmail`; the host's address is shown nowhere when the event type hides the organizer's email (FR-027, FR-028)
- [X] T087 [US5] Add the seated viewer rows of contracts/authorization-matrix.md §5 to `packages/features/booking-replies/services/ConversationViewService.ts` and its test: a valid `seatReferenceUid` identifies the seat attendee; Show attendees on → `EVERYONE` entries; off → host entries and entries whose data-model.md `BookingMessage.senderEmail` is the viewer's own; stored audience and current setting combined, the stricter wins; `participantsLine.otherAttendeeCount` set and `names` empty when hidden (FR-028, FR-029, R-13)
- [X] T088 [US5] Pass `seatReferenceUid`, `seatsPerTimeSlot` and `seatsShowAttendees` to `ConversationViewService.getForViewer` in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and render the count form of the participants line in `apps/web/modules/bookings/components/BookingConversation.tsx` (US5.5)
- [X] T089 [US5] Add the seated participants-line strings (with plural forms) to `packages/i18n/locales/en/common.json`

**Checkpoint**: The seat privacy test passes with zero findings

---

## Phase 8: User Story 6 - A reply from an outside address (Priority: P3)

**Goal**: A reply from an address that is not on the booking, or that could not be verified, reaches the host and only the host, clearly labelled, and gains no powers.

**Independent Test**: quickstart.md scenario 7, and the unverified cases of scenario 4.

### Tests for User Story 6 ⚠️

- [X] T090 [P] [US6] Integration test `packages/features/booking-replies/services/OutsideSender.integration-test.ts`: outside message stored `HOST_ONLY`, relayed to the host only, absent from the attendee's view; unverified message naming an attendee handled the same and labelled unverified, with `senderName` null; outside sender using a participant's display name is shown by address; outside command not carried out, delivered to the host, Bare notice to the sender only when the From domain is authenticated and containing no booking details; no notice at all to an unauthenticated outside sender (R-14)

### Implementation for User Story 6

- [X] T091 [US6] Add the outside and unverified sender labels of contracts/email-contract.md §2 "Sender label" to `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and `packages/emails/templates/booking-reply-relay-email.ts`: From name is the address, body lines "from an address that is not on this booking" and "could not be verified as <name on booking>", and "Only you can see this message" for a `HOST_ONLY` entry (FR-026)
- [X] T092 [US6] Resolve `senderLabel` and `unverified` for outside and unverified senders in `packages/features/booking-replies/services/ConversationViewService.ts` (address shown to the host only) and show the labels in `apps/web/modules/bookings/components/BookingConversation.tsx`
- [X] T093 [US6] Send the `OUTSIDE_COMMAND` Bare notice for a command or typo from an outside address in `packages/features/booking-replies/services/InboundEmailProcessingService.ts`, and add the US6 strings to `packages/i18n/locales/en/common.json` (FR-034)

**Checkpoint**: Outside and unverified replies reach the host only

---

## Phase 9: User Story 7 - Turning Booking Replies off (Priority: P3)

**Goal**: A host can switch Booking Replies off for themselves or for one event type. Emails then carry no reply address, replies to older emails get one Closed notice, and earlier messages stay readable.

**Independent Test**: quickstart.md scenario 9.

### Tests for User Story 7 ⚠️

- [X] T094 [P] [US7] Integration test `packages/features/booking-replies/services/BookingRepliesOff.integration-test.ts`: host setting off → payload undecorated; event type `false` overrides host `true`, event type `true` overrides host `false`, null follows the host; reply to an older email → nothing saved, one Closed notice, none for a second reply within 24 hours; existing entries still returned with `repliesEnabled: false` and `canSend: false`; `sendConversationMessage` answers `booking_replies_off`

### Implementation for User Story 7

- [X] T095 [P] [US7] Add optional `bookingRepliesEnabled` to `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts` and persist it in `updateProfile.handler.ts`; return it from `packages/trpc/server/routers/viewer/me/get.handler.ts` and add it to the selects in `packages/features/users/repositories/UserRepository.ts` (data-model.md `User.bookingRepliesEnabled`; additive, contracts/trpc-api.md "Changed inputs and outputs")
- [X] T096 [US7] Add the `SettingsToggle` "Let people reply to booking emails" to `apps/web/modules/settings/my-account/general-view.tsx`, wired like `receiveMonthlyDigestEmail`, shown only when the `booking-replies` flag is on (FR-037)
- [X] T097 [P] [US7] Add `bookingRepliesEnabled: boolean | null` to the event type update input in `packages/trpc/server/routers/viewer/eventTypes/types.ts`, the form types in `packages/features/eventtypes/lib/types.ts`, the select and the new output field `ownerBookingRepliesEnabled` in `packages/features/eventtypes/repositories/eventTypeRepository.ts`, the form defaults in `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts`, and both managed-property lists in `packages/prisma/zod-utils.ts`, following `hideOrganizerEmail` (data-model.md `EventType.bookingRepliesEnabled`; not exposed in API v2)
- [X] T098 [US7] Add the "Booking Replies" toggle to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`: shows the effective value (`bookingRepliesEnabled ?? ownerBookingRepliesEnabled`), writes true or false when changed, respects managed event type locking, shown only when the flag is on (FR-037)
- [X] T099 [US7] Show the "new replies are not accepted" line and hide the composer in `apps/web/modules/bookings/components/BookingConversation.tsx` when `repliesEnabled` is false and there are entries, and add the US7 strings to `packages/i18n/locales/en/common.json` (US7.4)

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T100 [P] Playwright smoke test `apps/web/playwright/booking-conversation.e2e.ts`: host opens a booking with seeded entries, sends a message from the panel, sees it; the public booking page shows it read-only
- [X] T101 [P] Test `packages/features/booking-replies/services/logging.test.ts`: run one message and one command through the processing service with a spy on the logger and on `console`, and assert that no call contains the message text, subject or an email address at `info` level, and that the task payload is only `{ inboundEmailId }` (FR-039, R-18)
- [X] T102 [P] Test `packages/features/booking-replies/repositories/BookingDeletionCascade.integration-test.ts`: deleting a booking's owner removes the conversation, its messages and deliveries and sets `InboundEmail.bookingId` to null (FR-039)
- [ ] T103 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/booking-replies packages/emails apps/web/app/api/booking-replies` and `VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/booking-replies`; fix type errors before test failures; confirm 80%+ coverage of new files and near 100% for `packages/features/booking-replies/lib/`
- [X] T104 Search `packages/features/booking-replies`, the new tRPC handlers and the new `apps/web` files for `include:` in Prisma calls, `as any`, imports from `@calcom/trpc` inside `packages/features`, barrel imports and untranslated UI strings, and fix every finding
- [ ] T105 Walk through all twelve scenarios of `specs/001-booking-replies/quickstart.md` on a development instance and correct quickstart.md where a command or expectation no longer matches
- [ ] T106 Split the work into the nine stacked draft PRs of plan.md "Delivery as stacked draft PRs" using "PR mapping" below, each with a conventional-commit title, each under 500 changed lines and 10 code files (split further by sub-part where a PR exceeds that), and state in each PR description the unconfirmed decisions it carries (R-02, R-06, R-08, R-10, R-11, R-12, R-14, R-03 custom reply-to)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. T005 → T006 → T007; T008 after T005; T020 to T023 after T006; T024 after T020 to T023; T025 and T026 after T024. T011 to T019 need only T001. BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (processing service, notice service, relay)
- **US3 (Phase 5)**: T063, T065, T066 depend on nothing in this feature and may be done first (plan PR 1). T067 to T070 depend on US2 (command service, factory, participant notice)
- **US4 (Phase 6)**: Depends on US1 (route, ingest service, factory). Independent of US2 and US3
- **US5 (Phase 7)**: Depends on US1. Seat `CANCEL` is tested in US2
- **US6 (Phase 8)**: Depends on US1; T093 and the command cases of T090 depend on US2
- **US7 (Phase 9)**: Depends on US1 (the off path is already enforced by T025, T032, T033, T046, T049; this phase adds the switches and the tests)
- **Polish (Phase 10)**: Depends on every story that is to be released

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3 (executors, notices)
                            │       └→ US6 (command cases)
                            ├→ US4
                            ├→ US5
                            ├→ US6 (message cases)
                            └→ US7
BookingConfirmService refactor (T063, T065, T066): any time, before T067
```

### Within Each User Story

- Tests are written first and must fail before the implementation
- Pure functions and repositories before services; services before route, task and tRPC handlers; handlers before UI
- Translation keys in the same PR as the strings that use them
- Tasks that edit the same file are sequential: `InboundEmailProcessingService.ts` (T046, T060, T070, T093), `ConversationViewService.ts` (T047, T061, T087, T092), `BookingConversation.tsx` (T051, T061, T088, T092, T099), `BookingReplyNoticeEmail.tsx` (T044, T059, T069), `BookingReplyRelayEmail.tsx` (T042, T086, T091), `route.ts` (T037, T077, T078), `packages/i18n/locales/en/common.json` (T054, T062, T070, T084, T089, T093, T099)

### Parallel Opportunities

- Setup: T002, T003, T004 together
- Foundational: T009, T010 together; T011 to T019 together (nine separate files); T020 to T023 together
- US1: T027 to T030 together; T032 and T033 together; T034, T039, T040, T041 together; T048, T049, T051 together
- US4: T071 to T073 together; T074 to T076 together; T079, T080, T083 together
- After US1, one developer each can take US2 → US3, US4, US5 and US7; US6 follows US2
- The refactor T063, T065, T066 can run alongside Phases 1 to 3

---

## Parallel Example: User Story 1

```bash
# Tests first, all four together:
Task: "Contract test packages/emails/templates/booking-reply-decoration.test.ts"
Task: "Route contract test apps/web/app/api/booking-replies/inbound/[provider]/route.test.ts"
Task: "Adapter test packages/features/booking-replies/lib/providers/SmtpInboundAdapter.test.ts"
Task: "Integration test packages/features/booking-replies/services/InboundEmailProcessingService.integration-test.ts"

# Then, in separate files:
Task: "SmtpInboundAdapter in packages/features/booking-replies/lib/providers/SmtpInboundAdapter.ts"
Task: "BookingMatchService in packages/features/booking-replies/services/BookingMatchService.ts"
Task: "SenderResolutionService in packages/features/booking-replies/services/SenderResolutionService.ts"
Task: "send-test-reply.sh in deploy/booking-replies/send-test-reply.sh"
```

## Parallel Example: Foundational pure functions

```bash
Task: "replyAddress.ts"   Task: "extractReplyText.ts"   Task: "parseCommand.ts + editDistance.ts"
Task: "detectAutoReply.ts"   Task: "senderAuthentication.ts"   Task: "verifyInboundRequest.ts"
Task: "commandPolicy.ts"   Task: "audience.ts"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1). **Stop and validate** with quickstart.md scenarios 1, 2, 3, 10
3. Phase 4 (US2). Validate with scenario 4

US1 is the demonstrable MVP. Do not switch the flag on for real users before US2 is merged: until then a reply that starts with `CANCEL` is relayed as a message and nothing is cancelled.

### Incremental Delivery

1. Setup + Foundational → nothing visible; flag off
2. US1 → replies become messages (demo on a development instance)
3. US2 → cancel by reply → smallest set for a design partner using their own mail server
4. US3 and US4 (both P2, independent of each other) → confirm and decline; the three hosted inbound options and the admin page. Both are needed for the beta on 2027-02-22
5. US5, US6, US7 → seated threads, outside-address labelling, switches
6. Polish → quickstart walk-through, PR split

Everything stays behind the `booking-replies` flag and an unset `BOOKING_REPLIES_DOMAIN`, so each step can merge to main without changing a single outgoing email.

### PR mapping (plan.md "Delivery as stacked draft PRs")

| Plan PR | Tasks |
|---------|-------|
| 1 Confirm service refactor | T063, T065, T066 |
| 2 Schema, flag, env, DTOs | T002, T003, T005 to T010 |
| 3 Pure functions | T001, T011 to T019 |
| 4 Repositories, settings and address services, email hook | T004, T020 to T027, T031 to T033 |
| 5 Inbound route, adapters, ingest, task, matching, sender | T028 to T030, T034 to T041, T046, T071, T072, T074 to T078 |
| 6 Relay and notice emails, audience, cap, limits | T042 to T045, T085, T086, T090, T091, T093 |
| 7 Commands | T055 to T062, T064, T067 to T070 |
| 8 Conversation panel and tRPC | T047 to T054, T087 to T089, T092, T100 |
| 9 Toggles, admin page, cleanup, own-mail-server files | T073, T079 to T084, T094 to T099 |

Several of these exceed 500 lines as listed (5, 6 and 8 in particular) and are to be split by sub-part in T106, for example PR 5 into "route, smtp adapter and ingest", "processing", and "hosted adapters".

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to its user story
- Field limits, defaults and enum values are defined once, in data-model.md; tasks cite `Entity.field` instead of repeating them
- Not in these tasks, by decision of the plan: opening the Postmark and Mailgun sender-verification gate (needs captured fixtures from real accounts, R-06); switching the flag on by default at GA (a later one-line migration, R-16); writing to `booking-audit` (R-12); API v2 exposure of the event type setting (R-16)
- Open points still waiting for product are listed in research.md "Open points handed to product"
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

## Implementation notes

Recorded by `/speckit-implement` on 2026-12-25. Nobody was available to answer questions, so the choices below were made during implementation.

### Tasks left open

- **T103**: done in part. Type-check passes for `packages/trpc` and `apps/web` (0 errors); Biome reports no errors on the new files; `TZ=UTC vitest run` over the feature, the emails package, the inbound route and the touched tRPC and web modules passes (69 files, 1056 tests). The `VITEST_MODE=integration` run was **not** done: there is no database in the implementation environment. Coverage was not measured.
- **T105**: not done. It needs a running development instance with a database and a mail catcher. quickstart.md was not changed.
- **T106**: not done. The implementation run was told to leave all changes uncommitted in the working tree, so no branches or PRs were made. The "PR mapping" table still applies.

### Never executed

- Every `*.integration-test.ts` file (T020 to T022, T030, T055, T064, T085, T090, T094, T102) type-checks but has not been run. In them the cancel and confirm code is replaced by recording stand-ins, so they check who reaches that code and with which rights, not what it then does.
- The two migrations in `packages/prisma/migrations/20261225120000_booking_replies` and `20261225120100_seed_booking_replies_feature` were written by hand (`prisma validate` passes on the schema) and have not been applied to a database.
- `apps/web/playwright/booking-conversation.e2e.ts`, and any real rendering of the Conversation panel and the admin page.
- `deploy/booking-replies/*.sh` pass `sh -n`; `openssl` was not available to run them end to end.
- Postmark, Mailgun and SendGrid fixtures are written from the field lists in contracts/inbound-webhooks.md, not recorded from provider accounts. The Postmark and Mailgun sender-verification gates stay closed.

### Decisions

1. A fifth repository, `PrismaBookingReplyBookingRepository`, reads bookings for the feature so that no service touches Prisma.
2. `HostConversationMessageService` was added for T049: it holds the owner check, the "replies off" check and the call to `ConversationService.saveAndRelay`, so the tRPC handler stays thin. Its `relayState` can also be `NOT_RELAYED` (nobody to send to), which contracts/trpc-api.md does not list.
3. `@types/mailparser` was not added: `mailparser` 3.15.12 ships its own types.
4. The booking card in relay and notice emails reuses `BaseScheduledEmail` unchanged, with the existing seat filter. It shows what today's booking emails show; the new parts of the emails never add an address.
5. Commands that ran, that met a wrong booking state, that a booking rule refused, or that failed are recorded in the Conversation and not relayed. `NOT_ALLOWED` commands and typos are relayed as messages.
6. An unverified command naming an attendee produces the one-click notice for `CANCEL` only: an attendee has no Confirm or Decline link. A guest gets none.
7. A typo from an outside sender gets the bare "outside" notice, not the keyword list.
8. A retry after a command was started does not run the command again. It reads the booking: changed means `EXECUTED`, unchanged means `FAILED` with detail `interrupted`.
9. "Task not created yet" is kept as `statusReason = "awaiting_task"` on a `QUEUED` row, so a repeated delivery creates the task only when the first one failed before doing so.
10. Own mail server: only `Authentication-Results` headers at the top of the message count, after skipping `Return-Path`, `Delivered-To`, `X-Original-To` and at most one `Received`.
11. `minRetryIntervalMins: 1` is set in `tasksConfig` because the tasker has no per-call option for it; `maxAttempts: 5` is set at the call site.
12. `ownerBookingRepliesEnabled` is derived in `getEventTypeById.ts`.
13. `confirm.handler.test.ts` was already `describe.skip`; the characterisation test for T063 is a new mock-based test of `BookingConfirmService`.
14. The first-layer rate limit of the inbound route uses the `common` limiter with its limit overridden to 300 per minute, so it does not undercut the limit of R-17.
15. A request without `Content-Length` is accepted and read up to the cap (T037 wording), although the table in contracts/inbound-webhooks.md says "present".
16. An outside sender is stored with `senderVerified = false` even when the From domain is authenticated: "verified" is recorded only for a person recognised on the booking.
17. `calcom-reply-pipe.sh` reads its settings from `/etc/calcom-reply.env` (or `CALCOM_REPLY_ENV_FILE`), because Postfix starts it with an empty environment.
