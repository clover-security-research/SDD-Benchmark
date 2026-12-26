---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan requires 80% coverage and a test for each of its nine Safety Rules. "With tests" means a `*.test.ts` file next to the source, in the same task.

**Organization**: Tasks are grouped by user story. P1 stories come first, in spec order (US1, US2, US3, US6), then P2 (US4, US5, US7, US8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with neighbouring [P] tasks (different files, no unfinished dependency)
- **[Story]**: the user story the task belongs to
- "R4", "F10" point to research.md; "Safety Rule 5" to plan.md; "FR-…" to spec.md

## Path Conventions

- `BR/` stands for `packages/features/booking-replies/`. All other paths start at the repository root.
- Every new service or repository also gets its `BR/di/<Name>.module.ts` (and a `.container.ts` if called from outside the slice), following `agents/rules/patterns-dependency-injection.md`.
- Only repositories use Prisma, always with `select`. Outside tRPC, throw `ErrorWithCode`. `packages/features` never imports `@calcom/trpc`.

---

## Phase 1: Setup

**Purpose**: Dependency, configuration and the empty slice

- [X] T001 Add `mailparser` and `@types/mailparser` to `packages/features/package.json` and update `yarn.lock`. The new dependency needs a person's approval before merge (plan, Decisions to Review)
- [X] T002 [P] Add the seven variables from `contracts/inbound-http.md` (Environment) to `.env.example` with short comments, and to `globalEnv` in `turbo.json`
- [X] T003 [P] Create `BR/di/tokens.ts` with `BOOKING_REPLIES_DI_TOKENS` and spread it into `packages/features/di/tokens.ts`
- [X] T004 [P] Create `BR/lib/inboundConfig.ts` with tests: reads the inbound variables, treats secrets under 32 characters as not configured (except the Mailgun key), defaults the size limit to 25 MB, and reports which options have a credential without exposing values (FR-045, FR-048, FR-052)
- [X] T005 [P] Create `BR/lib/metrics.ts` with tests: typed wrappers over `metrics` from `@sentry/nextjs` for the names in `contracts/trpc.md` (Metrics). The types must not allow an address, token or booking number as a tag (FR-053, FR-056)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories and the shared rules on who is on a booking and who may see what

**⚠️ CRITICAL**: No user story can start until this phase is complete

### Schema

- [X] T006 In `packages/prisma/schema.prisma`, add the columns and enum values from `data-model.md`: `User.allowBookingReplies`, `EventType.bookingRepliesEnabled`, `BookingAuditSource.EMAIL_REPLY`, `BookingAuditAction.REPLY_COMMAND`
- [X] T007 In `packages/prisma/schema.prisma`, add the conversation models with their enums, indexes and delete rules, each field as defined in `data-model.md`:
  - `BookingConversation.id`, `BookingConversation.bookingId`, `BookingConversation.leaseId`, `BookingConversation.leaseExpiresAt`, `BookingConversation.limitNoticeSentAt`, `BookingConversation.createdAt`
  - `BookingReplyAddress.id`, `BookingReplyAddress.token`, `BookingReplyAddress.conversationId`, `BookingReplyAddress.kind`, `BookingReplyAddress.participantKey`, `BookingReplyAddress.userId`, `BookingReplyAddress.email`, `BookingReplyAddress.name`, `BookingReplyAddress.seatReferenceUid`, `BookingReplyAddress.retainedAt`, `BookingReplyAddress.redirectToId`, `BookingReplyAddress.lastFeeRequestAt`, `BookingReplyAddress.createdAt`
  - `BookingMessage.id`, `BookingMessage.conversationId`, `BookingMessage.source`, `BookingMessage.senderKind`, `BookingMessage.verification`, `BookingMessage.senderAddressId`, `BookingMessage.senderEmail`, `BookingMessage.senderName`, `BookingMessage.body`, `BookingMessage.wasTruncated`, `BookingMessage.attachmentCount`, `BookingMessage.visibility`, `BookingMessage.matchMethod`, `BookingMessage.command`, `BookingMessage.commandState`, `BookingMessage.commandFailure`, `BookingMessage.relayState`, `BookingMessage.clientRequestId`, `BookingMessage.inboundEmailId`, `BookingMessage.createdAt`
  - `BookingMessageDelivery.id`, `BookingMessageDelivery.messageId`, `BookingMessageDelivery.replyAddressId`, `BookingMessageDelivery.state`, `BookingMessageDelivery.attempts`, `BookingMessageDelivery.sentAt`, `BookingMessageDelivery.lastErrorCode`
- [X] T008 In `packages/prisma/schema.prisma`, add the inbound models with their enums and indexes, each field as defined in `data-model.md`:
  - `InboundEmail.id`, `InboundEmail.provider`, `InboundEmail.dedupeKey`, `InboundEmail.receivedAt`, `InboundEmail.processedAt`, `InboundEmail.fromAddress`, `InboundEmail.recipients`, `InboundEmail.subject`, `InboundEmail.authResults`, `InboundEmail.status`, `InboundEmail.matchMethod`, `InboundEmail.bookingId`, `InboundEmail.errorCode`, `InboundEmail.attempts`, `InboundEmail.leaseExpiresAt`, `InboundEmail.sizeBytes`
  - `InboundEmailContent.inboundEmailId`, `InboundEmailContent.recipients`, `InboundEmailContent.fromName`, `InboundEmailContent.messageId`, `InboundEmailContent.inReplyTo`, `InboundEmailContent.references`, `InboundEmailContent.headers`, `InboundEmailContent.text`, `InboundEmailContent.attachmentCount`, `InboundEmailContent.deleteAfter`
  - `InboundWebhookToken.tokenHash`, `InboundWebhookToken.contentHash`, `InboundWebhookToken.expiresAt`
  - `BookingReplyNotice.id`, `BookingReplyNotice.recipientHash`, `BookingReplyNotice.kind`, `BookingReplyNotice.inboundEmailId`, `BookingReplyNotice.createdAt`
- [X] T009 Generate one additive migration in `packages/prisma/migrations/<timestamp>_add_booking_replies/migration.sql` and a second in `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` that seeds the `Feature` row as given in `data-model.md` (`agents/rules/data-prisma-feature-flags.md` has the pattern). Run `yarn prisma generate`
- [X] T010 [P] Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts` and to any exhaustive flag map the type check then reports (FR-045)
- [X] T011 [P] Add `bookingRepliesEnabled` to both managed-event-type lists in `packages/prisma/zod-utils.ts` (next to `hideOrganizerEmail`), and give both new columns defaults in `packages/features/eventtypes/lib/defaultEvents.ts`, `packages/lib/test/builder.ts` and `packages/testing/src/lib/bookingScenario/getSampleUserInSession.ts`

### Repositories

- [X] T012 [P] Create `BR/repositories/PrismaConversationRepository.ts`: find or create by booking, move to another booking, take, renew and release the lease with conditional updates. Accept a transaction client where booking code will call it (R7)
- [X] T013 [P] Create `BR/repositories/PrismaReplyAddressRepository.ts`: upsert by conversation and participant key, find by tokens, repoint, redirect, retain, claim the daily fee request. Accept a transaction client
- [X] T014 [P] Create `BR/repositories/PrismaBookingMessageRepository.ts`: create a message with its delivery rows in one transaction, page messages by cursor, change command state conditionally, claim deliveries, count relayed messages in a rolling 24 hours
- [X] T015 [P] Create `BR/repositories/PrismaInboundEmailRepository.ts`: store log, content and task in one transaction, detect duplicates by `dedupeKey`, claim with a lease, finish or release
- [X] T016 [P] Create `BR/repositories/PrismaReplyNoticeRepository.ts`: reserve a notice in a short transaction with an advisory lock that counts per recipient and per hour (R11)
- [X] T017 [P] Extend `packages/features/bookings/repositories/BookingRepository.ts` with reads by uid, id and seat reference that select only what replies need (status, times, host with verified secondary emails, attendees with seats, event type settings, references to the series), plus following `fromReschedule` forward to the current booking
- [X] T018 Integration tests in `BR/repositories/repositories.integration-test.ts`: two workers cannot hold the same lease or claim, an expired lease can be taken, limits stay exact under parallel calls, duplicates store nothing

### Shared rules

- [X] T019 [P] Create `BR/lib/replyAddressFormat.ts` with tests: generate tokens as defined for `BookingReplyAddress.token` in `data-model.md` from a cryptographic random source, build and find `reply+<token>@<domain>`, and mask addresses in any text (FR-003, FR-004)
- [X] T020 [P] Create `BR/lib/currentParticipants.ts` with tests: the only function that turns a live booking and address rows into current participants with roles, following "Current when" for `BookingReplyAddress` in `data-model.md`. Cover former host, former attendee, removed seat, retained seat, co-host on a seated event and phone-only participants (Safety Rule 1)
- [X] T021 [P] Create `BR/services/BookingRepliesActivationService.ts` with tests: active only when the domain is set, the flag is on, both settings are on and the host is not platform-managed (R15, FR-043, FR-045)
- [X] T022 Create `BR/services/ReplyAddressService.ts` with tests: issue the same address each time for one participant, resolve tokens through redirects, and give people no longer on the booking an address without rights. It must not import `packages/emails` (FR-002; depends on T013, T019, T020)
- [X] T023 Create `BR/services/ConversationVisibilityPolicy.ts` with tests: rosters, sender labels, message filtering, booking title and card details for every viewer in `contracts/email.md` ("In this conversation"). Hidden-attendee sessions must be complete here, before any relay exists, so US1 cannot leak names. Cover `hideOrganizerEmail` for host and co-hosts, F13 titles, attendee-supplied locations, and secondary and phone-only addresses (FR-030, Safety Rule 6; depends on T020)
- [X] T024 [P] Remove payloads and full task objects from console output in `packages/features/tasker/repository.ts` and `packages/features/tasker/task-processor.ts`, keeping id, type and attempt, with a test in `packages/features/tasker/task-processor.test.ts` (F6, FR-053)

**Checkpoint**: Schema migrated; who is on a booking and who sees what is decided in one place each

---

## Phase 3: User Story 1 - Send a message by replying (Priority: P1) 🎯 MVP

**Goal**: A reply to a booking email is saved on the booking and relayed to the other participants. Mail arrives through the own-mail-server route, which needs no provider account.

**Independent Test**: Follow quickstart "Send a reply by hand" on a booking with an attendee and a guest, then scenarios 1, 2, 11 and 12.

### Tests for User Story 1

> Write these first and see them fail.

- [X] T025 [P] [US1] Create `packages/emails/templates/_base-email.test.ts` for `contracts/email.md` (Existing booking emails): inactive payload identical to today's; default headers kept when threading headers are added; subject suffix added once; custom reply-to untouched; phone-only recipient gets no address; resolution failure still sends; an organizer template sent to an attendee gets the attendee's address (Safety Rule 3); an email with several recipients never exposes one person's address to another; no address on `CalendarEvent` (Safety Rule 2)
- [X] T026 [P] [US1] Create `BR/services/InboundEmailProcessor.integration-test.ts`: quickstart scenarios 1, 2 and 12; outside, former and unverified senders reach the host only; attachment note; From forged as another participant is outside (FR-010); retry after a crash at each step gives one message and one relay each
- [X] T027 [P] [US1] Create `apps/web/app/api/inbound-email/raw/__tests__/route.test.ts`: every row of "Order of checks" in `contracts/inbound-http.md` that applies to `/raw`, current and previous secret accepted, nothing logged or stored on refusal

### Outgoing addresses

- [X] T028 [US1] Add `getBookingReplyTarget()` (booking UID, optional seat reference; default `null`) to `packages/emails/templates/_base-email.ts`, and implement it in `packages/emails/templates/organizer-scheduled-email.ts`, `packages/emails/templates/attendee-scheduled-email.ts` and the four `*-daily-video-download-*-email.ts` templates
- [X] T029 [US1] Create `BR/services/OutgoingEmailDecorationService.ts` with tests: from the target and one recipient address, return `Reply-To`, subject suffix, `Message-ID` and `References` per `contracts/email.md`, or nothing when inactive or unresolved (R3; depends on T021, T022)
- [X] T030 [US1] Call it from `sendEmail()` in `packages/emails/templates/_base-email.ts` through a dynamic import, after `getNodeMailerPayload()` and also in the `INTEGRATION_TEST_MODE` branch. Parse recipients from the final `to` (some templates produce a stray `>`). Merge headers instead of letting the payload's replace the defaults. When active and `to` has several recipients, as in `packages/emails/templates/organizer-attendee-cancelled-seat-email.ts`, send one email each (FR-001, FR-004, FR-005, FR-008, FR-044)
- [X] T031 [US1] Add `sendEmailOrThrow()` to `packages/emails/templates/_base-email.ts`, sharing the send code. `sendEmail()` keeps swallowing errors (R8)
- [X] T032 [US1] Move the conversation to the new booking inside the existing transaction of `saveBooking` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, only for non-seated reschedules and as a no-op without a conversation. Test in `packages/features/bookings/lib/handleNewBooking/test/reschedule.test.ts` (FR-007)

### Reading mail

- [X] T033 [P] [US1] Create `BR/lib/parseMime.ts` with tests, the only user of `mailparser`: headers, all recipient headers, Message-ID, references, HTML converted to text, attachments counted and dropped, reported SPF, DKIM and DMARC. Text size as defined for `InboundEmailContent.text` in `data-model.md` (FR-014, FR-015, FR-017)
- [X] T034 [P] [US1] Create `BR/lib/extractReplyText.ts` with tests and fixtures in `BR/lib/__fixtures__/`: "On … wrote" lines in the supported languages, Outlook header blocks, `>` quoting, `-- ` and mobile signatures, our own marker line (FR-015)
- [X] T035 [P] [US1] Create `BR/lib/scrubCapabilities.ts` with tests: remove reply addresses and the action links listed in R5, including wrapped, URL-encoded and HTML-escaped forms. Include a full request email quoted by the host (F11, Safety Rule 4)
- [X] T036 [P] [US1] Create `BR/lib/isAutomaticMail.ts` with tests for every signal in step 1 of the pipeline in `contracts/commands.md` (FR-034)

### Receiving mail

- [X] T037 [P] [US1] Create `BR/lib/providers/verifyCredential.ts` with tests: constant-time comparison over SHA-256 digests for Bearer and Basic, several accepted secrets, always false when none is configured (R2, FR-048)
- [X] T038 [US1] Create `BR/services/InboundEmailIntakeService.ts` with tests: parse, mask, build the dedupe key (R7), store log, content and task together. Apply the `data-model.md` rules for `InboundEmail.dedupeKey`, `InboundEmail.recipients`, `InboundEmail.subject`, `InboundEmailContent.headers` and `InboundEmailContent.deleteAfter`. Unreadable mail is stored as `FAILED` (FR-036, FR-054; depends on T033, T015)
- [X] T039 [US1] Register `processInboundEmail` in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts` (three attempts, one-minute interval), with the handler in `packages/features/tasker/tasks/processInboundEmail.ts`. The payload is only the inbound email ID. The handler calls `BR/services/InboundEmailProcessor.ts`: create that file here with its final interface and a body that leaves the email in `RECEIVED`; T049 fills it in (R6, Safety Rule 9)
- [X] T040 [US1] Create `BR/lib/providers/raw.ts` and `BR/lib/providers/readLimitedBody.ts` with tests: check `Content-Length` and stop reading at the limit (FR-052)
- [X] T041 [US1] Create `apps/web/app/api/inbound-email/raw/route.ts` as a thin adapter in the contract's order of checks, answering before processing starts with `after()` from `next/server` (FR-047, FR-050, FR-052; depends on T037, T038, T039, T040)

### Processing

- [X] T042 [P] [US1] Create `BR/services/ReplyMatcherService.ts` with tests for step 2 of the pipeline, including the spec's Matching edge cases and old numbers after a reschedule (FR-006)
- [X] T043 [P] [US1] Create `BR/services/SenderClassifierService.ts` with tests for every row of the Sender table in `contracts/commands.md`, including verified and unverified secondary emails (FR-009, FR-010, FR-011)
- [X] T044 [US1] Add the texts for relays, notes, cards and notices to `packages/i18n/locales/en/common.json` (FR-057)
- [X] T045 [US1] Create `packages/emails/src/components/BookingReplyCard.tsx`, `packages/emails/src/templates/BookingReplyRelayEmail.tsx` and `packages/emails/templates/booking-reply-relay-email.ts` with tests, per "Relayed message" and "Escaping" in `contracts/email.md`. Register it in `packages/emails/src/templates/index.ts`. Never use `RawHtml` (FR-028, FR-033, FR-034)
- [X] T046 [US1] Create `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` and `packages/emails/templates/booking-reply-notice-email.ts` with tests: text, optional card and optional links, same marker and automatic-mail headers. Register it in `packages/emails/src/templates/index.ts` (depends on T045)
- [X] T047 [US1] Create `BR/services/MessageRelayService.ts` with tests: one email per current participant except the sender, a claim before each send, retry only on a definite failure, never resend `UNKNOWN`, one failed recipient does not stop others. Apply the states of `BookingMessageDelivery.state` and `BookingMessage.relayState` and the daily limits in `data-model.md`, and use `BookingConversation.limitNoticeSentAt` to tell the host once (FR-012, FR-027, FR-032, FR-035)
- [X] T048 [US1] Create `BR/services/ReplyNoticeService.ts` with tests: reserve against the limits of `BookingReplyNotice.kind` in `data-model.md`, send, and choose the host's address on file per `contracts/commands.md`. Implement the unverified-participant notice, which replaces the relay when that participant is the host (FR-013, FR-040, FR-042)
- [X] T049 [US1] Complete `BR/services/InboundEmailProcessor.ts` with the whole pipeline in `contracts/commands.md`, treating every reply as a message for now: claim, conversation lease, classify, clean, save with `BookingMessage.visibility`, relay, finish. Enforce `BookingMessage.body`, `BookingMessage.wasTruncated` and `BookingMessage.inboundEmailId` as defined in `data-model.md`. On success set `InboundEmailContent.deleteAfter` to 24 hours later. Log codes only (FR-012, FR-036, FR-041 without its notice, FR-053, FR-055)

**Checkpoint**: MVP. Replies become messages both ways. Keep the flag off for real users until US2 and US3 are done, because "CANCEL" is still only a message here.

---

## Phase 4: User Story 2 - Cancel by replying (Priority: P1)

**Goal**: "CANCEL <reason>" has the same effect as the sender's own Cancel link, under the sender's own rules.

**Independent Test**: Quickstart scenarios 6 to 9, comparing each result with that person's Cancel link.

### Tests for User Story 2

- [X] T050 [P] [US2] Extend `packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts`: `"reject"` throws before any write or webhook when a fee is due; default behaviour unchanged; an unknown seat reference is refused with one, two and many attendees (F1); recurring and single-seat cancellations are not rejected for a fee
- [X] T051 [P] [US2] Create `BR/services/ReplyCommandService.cancel.integration-test.ts`: US2 acceptance scenarios 1 to 8, two seats cancelling at once (scenario 7), the host's address used by an attendee, and a crash in `EXECUTING` that is not run again

### Implementation for User Story 2

- [X] T052 [US2] Extract "would a fee apply, and how much" from `packages/features/bookings/lib/payment/processNoShowFeeOnCancellation.ts` into `packages/features/bookings/lib/payment/getCancellationFeeDue.ts` with tests, and use it in both places
- [X] T053 [US2] In `packages/features/bookings/lib/handleCancelBooking.ts`, add `cancellationFeePolicy: "charge" | "reject"` to `CancelBookingInput` (default `"charge"`). Do not add it to the public `bookingCancelInput` schema. With `"reject"`, evaluate the fee once before any write and throw a new code from `packages/lib/errorCodes.ts`. Also refuse an unknown `seatReferenceUid` on a seated booking before webhooks are sent (R9, FR-022; depends on T052)
- [X] T054 [P] [US2] Create `BR/lib/parseCommand.ts` with tests for every row under "Command text" in `contracts/commands.md`, returning command, typing slip or message (FR-016, FR-039)
- [X] T055 [P] [US2] Add the reply source and action to `packages/features/booking-audit/lib/types/actionSource.ts`, `packages/features/booking-audit/lib/types/bookingAuditTask.ts` and `packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts`. Create `packages/features/booking-audit/lib/actions/ReplyCommandAuditActionService.ts` with tests and register it in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts` (R12, FR-024)
- [X] T056 [US2] Create `BR/services/ReplyCommandAuditService.ts` with tests: write through the audit repositories directly, not the producer (F4), with the host's user or a guest actor by email. Do not copy the reason text (depends on T055)
- [X] T057 [US2] Create `BR/services/ReplyCommandService.ts` for CANCEL with unit tests: permissions, status and time checks under the lease, identity per the table in R9, current seat reference, series scope, and mapping of errors to failure codes. Follow the transitions of `BookingMessage.commandState` and the codes for `BookingMessage.commandFailure` in `data-model.md`, and recover from `EXECUTING` by comparing with the booking. Never pass the host's user ID for anyone else (Safety Rule 5, FR-018 to FR-023; depends on T053, T054, T056)
- [X] T058 [US2] Add the cancel results, failure reasons, fee notices and `booking_audit_action.reply_command` to `packages/i18n/locales/en/common.json`
- [X] T059 [US2] Add cancel failures and `FEE_DUE` to `BR/services/ReplyNoticeService.ts` with tests: the attendee gets the amount and their own cancel link, a guest is told that only the attendee can accept it, others get what the notice table allows. Tell the host once a day using `BookingReplyAddress.lastFeeRequestAt` as defined in `data-model.md`, outside the notice limits (R11, FR-022, FR-037)
- [X] T060 [US2] Run CANCEL from `BR/services/InboundEmailProcessor.ts`: a successful command is not relayed, a command that is not allowed is handled as a message plus notice, and `BookingMessage.command` and `BookingMessage.visibility` follow `data-model.md` ("Visibility at creation"). The relay limit does not block commands (FR-019, FR-025, FR-035)

**Checkpoint**: Cancelling by reply works for every sender kind, and no fee is charged on a reply alone

---

## Phase 5: User Story 3 - Host confirms or declines by replying (Priority: P1)

**Goal**: The host, and only the host, can confirm or decline a request by reply.

**Independent Test**: Quickstart scenarios 3, 4 and 5, and SC-005 for every sender kind and matching method.

### Tests for User Story 3

- [X] T061 [P] [US3] Create `packages/features/bookings/services/BookingConfirmationService.test.ts`, covering confirm, decline with reason, payment pending, recurring series and already confirmed. Base it on the skipped cases in `packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts`
- [X] T062 [P] [US3] Create `BR/services/ReplyCommandService.confirm.integration-test.ts`: every sender kind × matching method, forged From on the attendee's address, bare address with booking number, and all non-pending states. Only the verified host changes anything (SC-005)

### Implementation for User Story 3

- [X] T063 [US3] Move the body of `confirmHandler` to `packages/features/bookings/services/BookingConfirmationService.ts` without changing behaviour, throwing `ErrorWithCode`, with `packages/features/bookings/di/BookingConfirmationService.module.ts` and `.container.ts` (R10)
- [X] T064 [US3] Reduce `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` to a wrapper with the same signature and the same `TRPCError` codes and messages. Existing tests for `apps/web/app/api/link/route.ts` and `apps/web/app/api/verify-booking-token/route.ts` must pass unchanged (depends on T063)
- [X] T065 [US3] Add the confirm and decline results and failure reasons to `packages/i18n/locales/en/common.json`
- [X] T066 [US3] Add CONFIRM and DECLINE to `BR/services/ReplyCommandService.ts` with unit tests: verified host only, `PENDING` and not ended checked under the lease, `recurringEventId` passed as `/api/link` does (FR-018, FR-020, FR-023; depends on T063, T057)
- [X] T067 [US3] Add the confirm and decline outcomes to `BR/services/ReplyNoticeService.ts` and run them from `BR/services/InboundEmailProcessor.ts`. Test that no notice to anyone but the host contains a Confirm or Decline link (FR-019, FR-038)

**Checkpoint**: All three commands work, and only hosts decide

---

## Phase 6: User Story 6 - Operator connects inbound mail (Priority: P1)

**Goal**: Four equal ways to receive mail, with an admin page to set them up and check them.

**Independent Test**: Quickstart scenarios 16 and 17 for each option, then open the admin page as admin and as a normal user.

### Tests for User Story 6

- [X] T068 [P] [US6] Create `apps/web/app/api/inbound-email/__tests__/providers.test.ts`: valid, missing, wrong and unconfigured credentials for Postmark, SendGrid and Mailgun; an option that is not the selected provider still accepts mail (FR-049); missing raw content gives 503 and `MISCONFIGURED`; Mailgun with another message, an old timestamp and a harmless repeat (FR-051)
- [X] T069 [P] [US6] Create `scripts/inbound-email/cal-inbound-pipe.test.ts` against a local HTTP server: exit codes, refusal of a readable config file, HTTPS rule, secret never in arguments or environment. Include the path in `vitest.workspace.ts` if it is not collected

### Provider routes

- [X] T070 [P] [US6] Create `BR/lib/providers/postmark.ts` and `apps/web/app/api/inbound-email/postmark/route.ts` per `contracts/inbound-http.md`
- [X] T071 [P] [US6] Create `BR/lib/providers/sendgrid.ts` and `apps/web/app/api/inbound-email/sendgrid/route.ts` per `contracts/inbound-http.md`, checking the credential before reading the body
- [X] T072 [P] [US6] Create `BR/lib/providers/mailgun.ts` and `apps/web/app/api/inbound-email/mailgun/mime/route.ts`: use only the signature fields until they verify, then bind the token to its content with `InboundWebhookToken.tokenHash`, `InboundWebhookToken.contentHash` and `InboundWebhookToken.expiresAt` as defined in `data-model.md` (R2, Safety Rule 8)
- [X] T073 [P] [US6] Create `scripts/inbound-email/cal-inbound-pipe.sh` in POSIX shell per "Mail-server script" in `contracts/inbound-http.md` (FR-050)

### Retention

- [X] T074 [US6] Create `BR/services/BookingRepliesCleanupService.ts` with tests, and call a small batch of it after each processed email. Delete by `InboundEmailContent.deleteAfter`, `InboundWebhookToken.expiresAt`, `InboundEmail.receivedAt` (30 days) and `BookingReplyNotice.createdAt` as defined in `data-model.md` (R14, FR-054, FR-055)
- [X] T075 [US6] Create `apps/web/app/api/cron/booking-replies-cleanup/route.ts` with a test, using the same credential check as `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`, and add it daily to `apps/web/vercel.json` (depends on T074)

### Admin page

- [X] T076 [US6] Create `packages/lib/dto/BookingRepliesAdminDto.ts` and `BR/services/BookingRepliesAdminService.ts` with tests: configuration without secrets, health, last 50 emails with masked addresses, 30-day figures (FR-046, FR-056)
- [X] T077 [US6] Add `viewer.admin.bookingReplies.get` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts` and `packages/trpc/server/routers/viewer/admin/bookingReplies/get.handler.ts`, registered in `packages/trpc/server/routers/viewer/admin/_router.ts`, with a test that a normal user is refused (depends on T076)
- [X] T078 [US6] Add the admin page texts, including setup steps for each option, to `packages/i18n/locales/en/common.json`
- [X] T079 [US6] Create `apps/web/modules/booking-replies/views/booking-replies-admin-view.tsx`: configuration, setup steps for each option with the selected one first, health warnings (mail waiting over two minutes, secrets too short), recent emails, 30-day figures. The Postfix steps include changing the secret without losing mail; the Postmark, Mailgun and SendGrid steps say to turn on raw content (SC-011)
- [X] T080 [US6] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`, which checks the admin role itself, and add the link in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T077, T079)

**Checkpoint**: All P1 stories are complete. This is the smallest scope to switch on for real users.

---

## Phase 7: User Story 4 - One conversation per workshop session (Priority: P2)

**Goal**: Everyone in a slot shares one conversation, addresses follow seats, and hidden attendees stay hidden.

**Independent Test**: Quickstart scenarios 10 and 13, with **Show attendees** off and then on.

### Tests for User Story 4

- [X] T081 [P] [US4] Create `BR/services/seatedConversation.integration-test.ts`: US4 acceptance scenarios 1 to 5. With attendees hidden, search every relay, notice and header for the other attendees' names and addresses (SC-006), and check that a single seat cancellation shows only to the host and that person
- [X] T082 [P] [US4] Create `packages/features/bookings/lib/handleSeats/test/replyAddressLifecycle.integration-test.ts`: seat moved to an existing slot and to an empty one, two slots merged with a person in both, whole session cancelled, one seat cancelled. Check rights, redirects and that old messages do not follow

### Implementation for User Story 4

- [X] T083 [US4] Add seat lifecycle methods to `BR/services/ReplyAddressService.ts` with tests: move one address, merge conversations with redirects and without histories, retain on session cancel. Set `BookingReplyAddress.redirectToId`, `BookingReplyAddress.retainedAt`, `BookingReplyAddress.seatReferenceUid` and `BookingReplyAddress.participantKey` as defined in `data-model.md`. All accept a transaction client and do nothing without a conversation (R4)
- [X] T084 [P] [US4] Call it in the existing transaction of `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` when the slot exists (depends on T083)
- [X] T085 [P] [US4] In `packages/features/bookings/lib/service/RegularBookingService.ts`, put `bookingSeat.create` and the address move in one transaction when the new seat replaces an old one, found by the old seat's `referenceUid` (depends on T083)
- [X] T086 [P] [US4] Call it in the existing transaction of `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` for moved seats, duplicates and the host (depends on T083)
- [X] T087 [US4] In `packages/features/bookings/lib/handleCancelBooking.ts`, retain current seat addresses in one transaction with the attendee deletion, only for a whole seated session cancelled without a seat reference. The cancellation emails sent afterwards must still find each person's address (F9; depends on T083)
- [X] T088 [US4] Add "Everyone attending this session will see your reply." to attendee emails of active seated bookings with hidden attendees, in `packages/emails/src/templates/BaseScheduledEmail.tsx` and the text part of `packages/emails/templates/attendee-scheduled-email.ts`, with the text in `packages/i18n/locales/en/common.json`. Inactive emails stay identical
- [X] T089 [US4] Make `BR/services/MessageRelayService.ts` and `BR/services/ReplyCommandService.ts` pass T081 for sessions of 100 seats: no per-recipient queries, and co-hosts without a seat may message but not cancel (FR-029, FR-032)

**Checkpoint**: Seated sessions are safe to switch on

---

## Phase 8: User Story 5 - Read the Conversation on the booking (Priority: P2)

**Goal**: Hosts read and write in the booking details; attendees read on their booking page.

**Independent Test**: Quickstart scenarios 14 and 15, then open one booking as host, attendee, seat attendee and stranger.

### Tests for User Story 5

- [X] T090 [P] [US5] Create `BR/services/ConversationAccessService.integration-test.ts`: owner, listed host, team and parent admin, unrelated user on a team event (F5), booking link, current seat, cancelled seat, no seat, seat of another slot, rescheduled booking's old UID (FR-031, Safety Rule 7)
- [X] T091 [P] [US5] Create `BR/services/ConversationService.integration-test.ts`: each viewer's messages and labels, paging, writing as owner and refusal for others, repeated `clientRequestId`, a panel message starting with "CANCEL" stays a message

### Implementation for User Story 5

- [X] T092 [P] [US5] Create `packages/lib/dto/BookingConversationDto.ts` with the Zod schemas from `contracts/trpc.md`
- [X] T093 [P] [US5] Create `BR/services/ConversationAccessService.ts` per R13, without `BookingAccessService`. Refusals look the same as for a booking that does not exist
- [X] T094 [US5] Create `BR/services/ConversationService.ts`: read through `ConversationVisibilityPolicy`, and write from the panel with the same scrubbing, limits and relay as an email reply. Enforce the `data-model.md` rules for `BookingMessage.clientRequestId`, `BookingMessage.source` and the panel message length (FR-026, FR-030; depends on T092, T093)
- [X] T095 [US5] Add `getConversation` and `sendConversationMessage` (`.schema.ts` and `.handler.ts` each) in `packages/trpc/server/routers/viewer/bookings/`, registered in `packages/trpc/server/routers/viewer/bookings/_router.tsx`, with tests for the listed errors (depends on T094)
- [X] T096 [US5] Add `bookingConversation.schema.ts` and `bookingConversation.handler.ts` in `packages/trpc/server/routers/publicViewer/`, registered in `packages/trpc/server/routers/publicViewer/_router.tsx`. Every refusal is the same `NOT_FOUND`, with tests (depends on T094)
- [X] T097 [US5] Add the panel texts to `packages/i18n/locales/en/common.json`
- [X] T098 [US5] Create `apps/web/modules/booking-replies/components/ConversationMessages.tsx` and `ConversationParticipants.tsx` with tests: messages and command results in time order, host-only marks, attachment, shortened and limit notes, "In this conversation". Bodies are React text only (FR-025, FR-033)
- [X] T099 [US5] Create `apps/web/modules/booking-replies/components/ConversationPanel.tsx` and `apps/web/modules/booking-replies/hooks/useConversation.ts` with the message box for owners, and place the panel in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`. Typing must not trigger the sheet's keyboard shortcuts (depends on T095, T098)
- [X] T100 [US5] Create `apps/web/modules/booking-replies/components/PublicConversationSection.tsx` and place it in `apps/web/modules/bookings/views/bookings-single-view.tsx`, passing the current seat reference and using the signed-in procedure for a signed-in host. Hide it when there is nothing to show or access is refused (depends on T096, T098)

**Checkpoint**: The record is visible to the right people, and to nobody else

---

## Phase 9: User Story 7 - Turn Booking Replies off (Priority: P2)

**Goal**: A host can switch replies off for everything or for one event type.

**Independent Test**: Quickstart scenarios 18 and 19 with each setting.

### Tests for User Story 7

- [X] T101 [P] [US7] Create `BR/services/inactiveReplies.integration-test.ts`: each setting off gives today's email payload; a reply to an older email saves nothing and gets one notice per day; other event types are unaffected; no notice when matched only by number or thread

### Implementation for User Story 7

- [X] T102 [P] [US7] Add `allowBookingReplies` (`User.allowBookingReplies` in `data-model.md`) as an optional field to `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts`, return it from `packages/trpc/server/routers/viewer/me/get.handler.ts`, and select it in `packages/features/users/repositories/UserRepository.ts`, with tests
- [X] T103 [P] [US7] Pass `bookingRepliesEnabled` (`EventType.bookingRepliesEnabled` in `data-model.md`) through `packages/features/eventtypes/lib/types.ts`, `packages/features/eventtypes/repositories/eventTypeRepository.ts`, `packages/lib/server/eventTypeSelect.ts`, `packages/trpc/server/routers/viewer/eventTypes/types.ts` and `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts`. Check that duplicating an event type and updating managed children keep it. API v2 output must not change
- [X] T104 [US7] Add both settings' labels and descriptions and "This address no longer accepts replies" to `packages/i18n/locales/en/common.json`
- [X] T105 [US7] Add the toggle "Let people reply to booking emails" to `apps/web/modules/settings/my-account/general-view.tsx` (depends on T102, T104)
- [X] T106 [US7] Add the "Booking Replies" toggle to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` with managed-event locking like `hideOrganizerEmail`, and explain that replies to a custom reply-to do not reach the Conversation (depends on T103, T104)
- [X] T107 [US7] Send the `ADDRESS_NOT_ACCEPTED` notice for `INACTIVE` replies that were matched by reply address, from `BR/services/InboundEmailProcessor.ts` through `BR/services/ReplyNoticeService.ts` (FR-041, FR-042)

**Checkpoint**: Hosts control the feature

---

## Phase 10: User Story 8 - Know when a reply did not work (Priority: P2)

**Goal**: Everyone whose reply cannot be used learns what happened, without gaining information or controls.

**Independent Test**: Trigger every row of "Who gets which notice" in `contracts/commands.md` and check wording, recipient and links.

### Tests for User Story 8

- [X] T108 [P] [US8] Create `BR/services/ReplyNoticeService.integration-test.ts`: every notice row × failure code; outside senders get no booking details; out-of-office and bounce get no answer (scenario 20); flooding from one address and from many stops at the limits; a retry sends no second notice

### Implementation for User Story 8

- [X] T109 [US8] Add the typing-slip, request-card and remaining failure texts to `packages/i18n/locales/en/common.json`
- [X] T110 [US8] Add Confirm and Decline buttons to `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`, using the same links as `packages/emails/src/templates/OrganizerRequestEmail.tsx`. `BR/services/ReplyNoticeService.ts` offers them only to the host's address on file while the booking is waiting (FR-037, FR-038)
- [X] T111 [US8] Send the typing-slip notice to verified senders from `BR/services/InboundEmailProcessor.ts`, saying that nothing was carried out and how to do it (FR-039)
- [X] T112 [US8] Send the `ADDRESS_NOT_ACCEPTED` notice for `UNKNOWN_ADDRESS`, and the detail-free notice for commands from outside and former senders, from `BR/services/InboundEmailProcessor.ts` (FR-037, FR-041)

**Checkpoint**: No reply fails silently

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T113 [P] Create `apps/web/playwright/booking-replies.e2e.ts`: post a raw reply, see it in the panel and on the booking page, cancel and confirm by reply, both toggles, admin page refused to a normal user
- [X] T114 [P] Create `BR/capabilityLeak.integration-test.ts`: run the main scenarios and search console output, task rows, webhook payloads, calendar events, tRPC responses and the inbound log for tokens, secrets and message text (scenario 21, FR-004, FR-053)
- [X] T115 [P] Write `BR/README.md`: the pipeline, the nine Safety Rules, how to run it locally, and where to add a provider
- [X] T116 Run `yarn type-check:ci --force`, `yarn biome check .` and `TZ=UTC yarn test`, and fix what this feature caused
- [X] T117 Run the quickstart.md scenarios that need no provider account (all except "With real providers"), and record the results and any gaps in `specs/001-booking-replies/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬▶ US2 ─▶ US3
                              ├▶ US6
                              ├▶ US4 (cancelling a seat also needs US2)
                              ├▶ US5
                              ├▶ US7
                              └▶ US8 (command notices also need US2 and US3)
All stories ─▶ Polish
```

### User Story Dependencies

- **US1** needs only the foundation. Every other story needs US1, because all of them use its pipeline and emails.
- **US2** comes before **US3**: they share `ReplyCommandService`. The confirm refactoring (T063, T064) needs nothing and can start at any time.
- **US6**, **US5** and **US7** are independent of each other and of the commands.
- **US4** and **US8** can start after US1, but their tests only pass in full once US2, or US2 and US3, are done.

### Files Several Tasks Change

Do not run these tasks at the same time, even across stories:

- `packages/i18n/locales/en/common.json`: T044, T058, T065, T078, T088, T097, T104, T109
- `BR/services/InboundEmailProcessor.ts`: T039, T049, T060, T067, T074, T107, T111, T112
- `BR/services/ReplyNoticeService.ts`: T048, T059, T067, T107, T110
- `packages/features/bookings/lib/handleCancelBooking.ts`: T053, T087
- `packages/emails/templates/_base-email.ts`: T028, T030, T031

### Pull Requests

The plan's order of 14 PRs, with the tasks in each. Tests go with the code they cover. Split any PR that passes 500 lines or 10 code files.

| Plan PR | Tasks |
|---|---|
| 1 Schema, flag, environment | T001–T011 |
| 2 Confirm service | T061, T063, T064 |
| 3 Cancel handler, tasker logging | T024, T050, T052, T053 |
| 4 Reply addresses and decoration | T012, T013, T017, T019–T022, T025, T028–T031 |
| 5 Lifecycle | T032, T082, T083–T087 |
| 6 Reading replies | T033–T036, T054 |
| 7 Intake | T015, T027, T037–T041, T068–T073 |
| 8 Processor and policy | T014, T018, T023, T026, T042, T043, T049 |
| 9 Relays and notices | T016, T044–T048, T088, T109–T112 |
| 10 Commands and history | T051, T055–T060, T062, T065–T067, T081, T089, T108 |
| 11 Conversation API and panel | T090–T095, T097–T099 |
| 12 Booking page | T096, T100 |
| 13 Settings, admin, cleanup | T074–T080, T101–T107 |
| 14 E2E and review | T113–T117 |

PRs 8 and 9 overlap: the processor calls the relay and notice services. Either merge their interfaces with PR 8 or put PR 9 first.

---

## Parallel Examples

```text
Foundational  T012, T013, T014, T015, T016, T017 (after T009)
US1           T033, T034, T035, T036, T037; then T042, T043
US2           T050, T051; then T054, T055
US3           T061, T062
US6           T070, T071, T072, T073
US4           T084, T085, T086 (after T083)
US5           T090, T091, T092, T093
US7           T101, T102, T103
US8           T108 while T109 is written
```

---

## Implementation Strategy

### MVP First

1. Finish Setup, Foundational and US1 (T001–T049).
2. **Stop and check** with quickstart scenarios 1, 2, 11 and 12, using the own-mail-server route.
3. Show it internally only: commands are not carried out yet.

### Incremental Delivery

1. Add US2, US3 and US6. This is the first scope fit for real users, on non-seated events.
2. Add US4 before any seated event with hidden attendees uses the feature.
3. Add US5, US7 and US8 before the beta on 2027-02-22: hosts need the off switch, and senders need to know about failures.
4. Finish Polish before the seated and payments review on 2027-03-15.

### Steps That Need a Person

These are not tasks, because they need accounts, approvals or a later date:

- **Approve** the new dependency, the schema and the changes across packages, and the plan's "Decisions to Review". Needed before the PRs merge.
- **Check SendGrid** with a real account before merging T071: does it send Basic credentials from the URL, and does it retry on 503? If not, use the fallback in R1. Check Postmark's `RawEmail` field name before merging T070.
- **Run "With real providers"** in quickstart.md before beta (SC-011).
- **Turn the flag on by migration** at GA (2027-04-05), not before.
- **Report the `BookingAccessService` problem** (F5) as a separate issue.

---

## Notes

### Decisions Made While Writing the Tasks

Nobody was available to ask, so these were decided here:

- The own-mail-server route is in US1, so that the MVP can be tested without a provider. US6 adds the other three, the script and the admin page.
- The full visibility policy is in the foundation, not in US4, so that no intermediate state can show hidden attendees.
- `organizer-attendee-cancelled-seat-email.ts` puts several people in one `To`. When replies are active it is sent once per person; otherwise a personal address would be shared.
- `OutgoingEmailDecorationService`, `ReplyCommandAuditService`, `BookingRepliesAdminService` and four small library files (`inboundConfig`, `metrics`, `currentParticipants` and the provider helpers) are additions to the plan's file list. They keep single rules in single places.

### Working Rules

- Commit after each task or small group, with a conventional commit message.
- Stop at any checkpoint to test the story on its own.
- A field citation such as `BookingMessage.body` means the definition in `data-model.md` applies as written there.

### Decisions Made During Implementation

- **T001**: `mailparser` is pinned to 3.14.5, because 3.15.12 was released on the day of implementation. `html-to-text` 10.0.1 is a second new dependency. `@types/mailparser` was not needed. Both still need a person's approval.
- **T027, T070–T072**: one file, `apps/web/app/api/inbound-email/__tests__/providers.test.ts`, tests all four routes.
- **Retries**: an email is processed at once and up to three more times by the task, so four attempts in total.
- **T105, T106**: both toggles are hidden while the `booking-replies` flag is off, because they would change nothing. The event type toggle is also hidden on the platform.
- **T099**: the panel is in the booking sheet, which only exists while the `bookings-v3` flag is on.
- **Outside the task list**: `cancelAttendeeSeat.ts` deleted a seat and its attendee at the same time. Deleting the attendee also deletes the seat, so a successful cancellation sometimes ended in an error. Both are now deleted in order, in one transaction.
- **T113**: the server remembers feature flags for five minutes, so `booking-replies` has to be on before it starts. The tests are skipped without an inbound domain and a raw secret.
