---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's Testing section and the repository's 80% coverage rule both require them. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with its neighbours (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task belongs to
- FR, SC, R and F numbers refer to spec.md (FR, SC) and research.md (R, F)

## Path Conventions

- Paths are relative to the repository root.
- `BR/` stands for `packages/features/booking-replies/`.
- Unit tests sit next to the source as `*.test.ts`; integration tests are named `*.integration-test.ts`.

## Rules for every task

- **Data model**: a citation such as `BookingMessage.text` means the field as defined in [data-model.md](./data-model.md), which is the only source for types and constraints.
- **Security**: the seven points under "Security requirements for implementation" in plan.md apply throughout.
- **Repository rules**: Prisma only in repositories, `select` not `include`, services through DI, `ErrorWithCode` outside tRPC, UI and email text in `packages/i18n/locales/en/common.json`.
- **Logs**: never log message text, reply addresses or credentials. Task payloads carry ids only (F5).

---

## Phase 1: Setup

**Purpose**: Dependencies and configuration

- [ ] T001 Add `postal-mime` 4.3.0, `email-reply-parser` 3.0.1, `busboy` 1.6.0 (with its types) and `node-html-parser` 6.1.13 to `packages/features/package.json` and update `yarn.lock` (R8)
- [ ] T002 [P] Declare the six variables from contracts/configuration.md in `.env.example` and `turbo.json`, and `BOOKING_REPLIES_DOMAIN` in `apps/api/v2/.env.example`
- [ ] T003 [P] Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts`

---

## Phase 2: Foundational

**Purpose**: Storage, reply addresses, and the check for whether the feature is active

**⚠️ CRITICAL**: No user story can start until this phase is complete, except T070 (see Dependencies)

### Schema

These tasks edit one file, so do them in order.

- [ ] T004 Add to existing models in `packages/prisma/schema.prisma`, as defined in data-model.md: `User.allowBookingReplies`, `EventType.bookingRepliesEnabled`, the `Booking.conversation` relation, and the enum values `BookingAuditSource.EMAIL_REPLY` and `BookingAuditAction.EMAIL_COMMAND`
- [ ] T005 Add `BookingConversation` and `BookingReplyAddress` to `packages/prisma/schema.prisma` with their keys, indexes and cascades. Fields as defined in data-model.md: `BookingConversation.id`, `BookingConversation.bookingId`, `BookingConversation.mergedIntoId`, `BookingConversation.firstReplyAt`, `BookingConversation.limitNoticeSentAt`, `BookingConversation.createdAt`, `BookingConversation.updatedAt`; `BookingReplyAddress.id`, `BookingReplyAddress.token`, `BookingReplyAddress.conversationId`, `BookingReplyAddress.role`, `BookingReplyAddress.userId`, `BookingReplyAddress.attendeeId`, `BookingReplyAddress.participantKey`, `BookingReplyAddress.email`
- [ ] T006 Add `BookingMessage` and `BookingMessageDelivery` to `packages/prisma/schema.prisma` with their keys, indexes and cascades. Fields as defined in data-model.md: `BookingMessage.id`, `BookingMessage.conversationId`, `BookingMessage.source`, `BookingMessage.senderKind`, `BookingMessage.verified`, `BookingMessage.senderName`, `BookingMessage.senderEmail`, `BookingMessage.senderUserId`, `BookingMessage.senderAttendeeId`, `BookingMessage.text`, `BookingMessage.truncated`, `BookingMessage.droppedAttachments`, `BookingMessage.visibility`, `BookingMessage.command`, `BookingMessage.commandOutcome`, `BookingMessage.commandFailureCode`, `BookingMessage.relayStatus`, `BookingMessage.dedupeKey`, `BookingMessage.createdAt`; `BookingMessageDelivery.messageId`, `BookingMessageDelivery.recipientKey`, `BookingMessageDelivery.status`, `BookingMessageDelivery.attempts`, `BookingMessageDelivery.sentAt`
- [ ] T007 Add `InboundEmail`, `BookingReplyNotice` and `BookingReplyDailyStat` to `packages/prisma/schema.prisma` with their keys and indexes. Fields as defined in data-model.md: `InboundEmail.id`, `InboundEmail.provider`, `InboundEmail.deliveryKey`, `InboundEmail.receivedAt`, `InboundEmail.fromEmail`, `InboundEmail.maskedRecipients`, `InboundEmail.subject`, `InboundEmail.authResults`, `InboundEmail.status`, `InboundEmail.matchMethod`, `InboundEmail.bookingId`, `InboundEmail.errorCode`, `InboundEmail.attempts`, `InboundEmail.leaseUntil`, `InboundEmail.content`; `BookingReplyNotice.inboundEmailId`, `BookingReplyNotice.recipientEmail`, `BookingReplyNotice.code`, `BookingReplyNotice.status`, `BookingReplyNotice.createdAt`; `BookingReplyDailyStat.day`, `BookingReplyDailyStat.metric`, `BookingReplyDailyStat.count`
- [ ] T008 Create three migrations in `packages/prisma/migrations/`: audit enum values on their own, then tables and columns, then a seed for the disabled `booking-replies` flag. Run `yarn prisma generate`

### Repositories

- [ ] T009 [P] Implement conversation and address access, including row locking for limits and re-pointing addresses, in `BR/repositories/PrismaBookingConversationRepository.ts`
- [ ] T010 [P] Implement message and delivery access, including insert-once by `BookingMessage.dedupeKey` and conditional delivery status changes, in `BR/repositories/PrismaBookingMessageRepository.ts`
- [ ] T011 [P] Implement insert-once by `InboundEmail.deliveryKey`, lease claiming by conditional update, status changes and content clearing in `BR/repositories/PrismaInboundEmailRepository.ts`. List queries must never select `InboundEmail.content`
- [ ] T012 [P] Implement notice access with an advisory lock per address for the limit check in `BR/repositories/PrismaBookingReplyNoticeRepository.ts`
- [ ] T013 [P] Implement atomic increment and range reads in `BR/repositories/PrismaBookingReplyStatRepository.ts`
- [ ] T014 Write integration tests for all five repositories in `BR/repositories/repositories.integration-test.ts`: duplicate inserts, two workers claiming one lease, an expired lease, parallel limit checks, cascade on booking deletion

### Addresses, configuration and availability

- [ ] T015 [P] Implement parsing of the domain, provider and credential lists, warnings for invalid entries, and the limits from data-model.md, with tests, in `BR/lib/config.ts` and `BR/lib/config.test.ts`
- [ ] T016 [P] Implement creating, parsing (ignoring case) and masking of reply addresses (R1), with tests, in `BR/lib/replyAddress.ts` and `BR/lib/replyAddress.test.ts`
- [ ] T017 [P] Implement creating and parsing our Message-ID with booking id and scope (R6), with tests, in `BR/lib/messageId.ts` and `BR/lib/messageId.test.ts`
- [ ] T018 Implement the active check with every condition in R3 in `BR/services/BookingRepliesAvailabilityService.ts`, with a test per condition in `BR/services/BookingRepliesAvailabilityService.test.ts`
- [ ] T019 Implement `ensure` (conversation and one address per participant), address resolution as in data-model.md, and moving the conversation along a `fromReschedule` chain (R4) in `BR/services/BookingConversationService.ts`
- [ ] T020 Test `BR/services/BookingConversationService.ts` in `BR/services/BookingConversationService.integration-test.ts`: stable addresses, bookings older than the feature (FR-006), changed host, removed attendee, chain of two reschedules, parallel `ensure` calls
- [ ] T021 Add tokens, modules and containers for the repositories and services above in `BR/di/`, and register the tokens in `packages/features/di/tokens.ts`. Later tasks that add a service also add its module here

**Checkpoint**: Addresses can be created and resolved. Nothing a user can see has changed.

---

## Phase 3: User Story 1 - Reply with a message (Priority: P1) 🎯 MVP

**Goal**: A participant's reply reaches the others by email and appears in the Conversation.

**Independent Test**: Quickstart scenarios 1, 2, 3, 13, 14 and 15, using the mail server method.

**Scope of this story**

- One inbound method, the operator's own mail server, because it can be tested locally without an account. Story 8 adds the other three.
- An outside sender writing to a personal address already reaches the host only. Story 5 adds replies without a personal address.
- On seated events, messages go to the host only and seat attendees see no Conversation until Story 4. This prevents a leak in the meantime.

### Tests for User Story 1

- [ ] T022 [P] [US1] Add redacted reply samples from Gmail, Outlook, Apple Mail and mobile clients in `BR/lib/__fixtures__/`, and write tests for quotes, signatures, HTML-only and bottom-posted replies in `BR/lib/parseReply.test.ts`
- [ ] T023 [P] [US1] Write sanitiser tests in `BR/lib/sanitizeMessage.test.ts`: every action link type in R8, links wrapped by Safe Links, reply addresses, control characters, cutting at the length limit
- [ ] T024 [P] [US1] Write tests for every rule in R14, including `X-Auto-Response-Suppress` alone not counting, in `BR/lib/isAutomaticEmail.test.ts`
- [ ] T025 [P] [US1] Write signature tests in `BR/inbound/MailServerAdapter.test.ts`: valid, changed body, changed recipient, expired, missing, second secret in the list, not configured
- [ ] T026 [P] [US1] Write tests in `BR/services/ReplySenderResolver.test.ts`: verified participant, host's verified and unverified secondary email, host's From on an attendee's address, two From addresses, person who left the booking
- [ ] T027 [P] [US1] Write tests for visibility and sender labels for every viewer type, and for the seated restriction above, in `BR/services/BookingConversationPresenter.test.ts`
- [ ] T028 [P] [US1] Write a test in `packages/emails/templates/booking-reply-headers.test.ts` that finds every booking template, so a new one cannot be missed. Check the recipient's own address when active, identical headers when inactive, and no address when target and recipient differ
- [ ] T029 [P] [US1] Write tests for every response in contracts/inbound-webhooks.md in `apps/web/app/api/webhooks/inbound-email/[...provider]/__tests__/route.test.ts`
- [ ] T030 [P] [US1] Write integration tests in `BR/services/InboundEmailProcessingService.integration-test.ts`: same delivery twice, two workers at once, retry after a failure at each step, content cleared at the end, 51st message saved but not emailed

### Outgoing email

- [ ] T031 [US1] Implement `BR/services/BookingReplyEnvelopeService.ts`: return reply-to, subject suffix, Message-ID and headers for a recipient, or `null` when inactive (contracts/emails.md)
- [ ] T032 [US1] Add `getBookingReplyTarget()`, the recipient safety check, the fallback to today's headers, subject clean-up after decoding (F4), and a sending variant that throws (F3) to `packages/emails/templates/_base-email.ts` (R2)
- [ ] T033 [US1] Override `getBookingReplyTarget()` in `attendee-scheduled-email.ts`, `organizer-scheduled-email.ts` (co-hosts use their own attendee address), `attendee-was-requested-to-reschedule-email.ts` (F2) and the four `*-daily-video-download-*-email.ts` files, all in `packages/emails/templates/`

### Receiving

- [ ] T034 [P] [US1] Implement reading a body up to the R13 limit without buffering more, with tests, in `BR/inbound/readLimitedBody.ts` and `BR/inbound/readLimitedBody.test.ts`
- [ ] T035 [US1] Define `verify()`, `normalize()` and `NormalizedInboundEmail` in `BR/inbound/InboundEmailAdapter.ts`, and select an adapter by path in `BR/inbound/InboundEmailAdapterFactory.ts`
- [ ] T036 [US1] Implement the mail server signature check and raw email parsing with `postal-mime` in `BR/inbound/MailServerAdapter.ts`
- [ ] T037 [US1] Implement storing and queueing, duplicate detection, and re-creating a missing task in `BR/services/InboundEmailIntakeService.ts` (R9). Mask recipients before storing `InboundEmail.maskedRecipients`
- [ ] T038 [US1] Implement the endpoint, with the check order and responses in contracts/inbound-webhooks.md, in `apps/web/app/api/webhooks/inbound-email/[...provider]/route.ts`
- [ ] T039 [P] [US1] Write the delivery script in `scripts/inbound-email/deliver.mjs` (R12). Test it in `BR/inbound/deliver.test.ts`, because Vitest does not collect tests from `scripts/`: exit codes, a secret file readable by everyone, no secret in output

### Processing and relay

- [ ] T040 [P] [US1] Implement extraction of the new text (R8) in `BR/lib/parseReply.ts`
- [ ] T041 [P] [US1] Implement the sanitiser, including the limit for `BookingMessage.text` and setting `BookingMessage.truncated`, in `BR/lib/sanitizeMessage.ts`
- [ ] T042 [P] [US1] Implement detection of automatic mail and bounces (R14) in `BR/lib/isAutomaticEmail.ts`
- [ ] T043 [US1] Implement matching by one personal address and the verified check (R5) in `BR/services/ReplySenderResolver.ts`. Anything else is unmatched for now
- [ ] T044 [P] [US1] Define the Conversation DTOs from contracts/trpc.md in `packages/lib/dto/BookingConversationDto.ts`
- [ ] T045 [US1] Implement what each viewer may see, with sender labels from contracts/emails.md and the seated restriction above, in `BR/services/BookingConversationPresenter.ts` (R15)
- [ ] T046 [US1] Create the relayed email in `packages/emails/templates/booking-reply-relay-email.ts` and `packages/emails/src/templates/BookingReplyRelayEmail.tsx`: text, notes on cut text and dropped attachments, booking card per recipient, "In this conversation" line, automatic-mail headers. Export it from `packages/emails/src/templates/index.ts` and send it from `packages/emails/booking-reply-email-service.ts`
- [ ] T047 [US1] Implement one email per recipient in `BR/services/BookingMessageRelayService.ts`: never to the sender, skip addresses without a mailbox, the 50-message limit under a lock, and the delivery states in data-model.md
- [ ] T048 [US1] Implement the steps in plan.md "Processing one reply", without commands and notices, in `BR/services/InboundEmailProcessingService.ts`. Each step must be safe to repeat
- [ ] T049 [US1] Register `processInboundEmail` in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, with its handler in `packages/features/tasker/tasks/processInboundEmail.ts`. Set `maxAttempts` above our own 4 tries (R9)

### Conversation views

- [ ] T050 [US1] Implement `viewer.bookings.getConversation` for the owner and signed-in attendees in `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts` and `getConversation.schema.ts`, with tests in `getConversation.handler.test.ts`. Add it to `_router.tsx` in the same folder
- [ ] T051 [US1] Build the shared message list in `apps/web/modules/booking-replies/components/ConversationMessageList.tsx`, rendering text as plain text, with a test in `ConversationMessageList.test.tsx`
- [ ] T052 [US1] Build a read-only panel in `apps/web/modules/booking-replies/components/ConversationPanel.tsx` and show it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [ ] T053 [US1] Add `conversation` to `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and show it in `bookings-single-view.tsx`. The owner is `session.user.id === booking.userId` (F15). Seated bookings return `null` for everyone else until Story 4
- [ ] T054 [US1] Add quickstart scenario 1 to `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: Two people can hold a conversation by replying. This is the MVP; keep the flag off for real hosts.

---

## Phase 4: User Story 2 - Cancel by reply (Priority: P1)

**Goal**: CANCEL has the same effect as the sender's own Cancel link.

**Independent Test**: Quickstart scenarios 4 to 7, comparing each result with the button.

### Tests for User Story 2

- [ ] T055 [P] [US2] Write tests in `BR/lib/parseCommand.test.ts`: case, trailing punctuation, reason from the first line only, keyword later in the text, "Cancel my last note"
- [ ] T056 [P] [US2] Write tests for the CANCEL column of FR-014 and for each related failure code in `BR/services/BookingReplyCommandService.test.ts`, including a seat removed just before the command runs (F11) and a retry that finds `PENDING`
- [ ] T057 [P] [US2] Write parity tests (SC-005) in `BR/services/cancelParity.integration-test.ts`: command and button on identical bookings for host, attendee, guest and seat attendee. Compare status, emails, webhooks, refund and late-cancellation fee

### Implementation for User Story 2

- [ ] T058 [US2] Implement reading the keyword and reason in `BR/lib/parseCommand.ts`
- [ ] T059 [US2] Implement CANCEL in `BR/services/BookingReplyCommandService.ts` with the calls in R7. Pass the host's `userId` only for a verified host (F10), and check the seat immediately before cancelling (F11). For recurring bookings use the scope from the Message-ID and do nothing if it is unknown
- [ ] T060 [US2] Support the new source and action in `packages/features/booking-audit/`: `lib/types/actionSource.ts`, `lib/types/bookingAuditTask.ts`, `lib/repository/IBookingAuditRepository.ts`, new `lib/actions/EmailCommandAuditActionService.ts` with a test in `lib/actions/__tests__/`, and `lib/service/BookingAuditActionServiceRegistry.ts`. Data as in R10, without message text
- [ ] T061 [US2] Record every attempted command through the audit repositories, not the queue (F13), in `BR/services/BookingReplyCommandService.ts`
- [ ] T062 [US2] Create the notice email in `packages/emails/templates/booking-reply-notice-email.ts` and `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`, with text for each `BookingMessage.commandFailureCode`. It reuses the relay card, which shows Confirm and Decline only to the host while pending. Send it from `packages/emails/booking-reply-email-service.ts`
- [ ] T063 [US2] Implement notices to a verified participant's address on file, once per inbound email and within the daily limit, in `BR/services/BookingReplyNoticeService.ts`, with tests in `BookingReplyNoticeService.test.ts`
- [ ] T064 [US2] Add the command step to `BR/services/InboundEmailProcessingService.ts`: save `BookingMessage.commandOutcome` as `PENDING` first, then run it. A command that is not allowed becomes a message plus a notice. Set `BookingMessage.visibility` by the rules in data-model.md
- [ ] T065 [US2] Show command entries and their outcome in `apps/web/modules/booking-replies/components/ConversationMessageList.tsx`
- [ ] T066 [US2] Add quickstart scenarios 4 and 5 to `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: Cancelling by reply works for hosts, attendees, guests and seats.

---

## Phase 5: User Story 3 - Confirm or decline by reply (Priority: P1)

**Goal**: The host, and only the host, can answer a request by reply.

**Independent Test**: Quickstart scenarios 8 and 9, plus the same attempts as an attendee and as an outside address. Scenario 10 must also leave the booking pending.

### Tests for User Story 3

- [ ] T067 [P] [US3] Extend `BR/services/BookingReplyCommandService.test.ts` with the CONFIRM / DECLINE column of FR-014, every booking status, an ended booking (F8), another host of the same event (F9), and an unpaid booking
- [ ] T068 [P] [US3] Write parity tests (SC-005) for confirm and decline, single and recurring, in `BR/services/confirmParity.integration-test.ts`
- [ ] T069 [P] [US3] Write forged-sender tests (SC-003) in `BR/services/forgedSender.integration-test.ts`: host in From on an attendee's address, bare address with a booking number, another participant's address

### Implementation for User Story 3

- [ ] T070 [US3] Move the logic of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/services/BookingConfirmService.ts` without changing behaviour, using `ErrorWithCode`. Add its module and container in `packages/features/bookings/di/`
- [ ] T071 [US3] Reduce `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` to a wrapper that returns today's errors. `confirm.handler.test.ts` must pass unchanged
- [ ] T072 [US3] Add CONFIRM and DECLINE to `BR/services/BookingReplyCommandService.ts`: only `booking.userId`, only while pending and not ended, with the call in R7
- [ ] T073 [US3] Add quickstart scenario 8 to `apps/web/playwright/booking-replies.e2e.ts`

**Checkpoint**: All three commands work, and forged attempts change nothing.

---

## Phase 6: User Story 4 - One thread per workshop session (Priority: P2)

**Goal**: A session shares one Conversation without revealing hidden attendees. The host can also write from the panel.

**Independent Test**: Quickstart scenarios 11 and 12, with Show attendees off and then on.

### Tests for User Story 4

- [ ] T074 [P] [US4] Write privacy tests (SC-004) in `BR/services/hiddenAttendees.test.ts`. Search relayed emails, DTOs and command entries for other attendees' names, addresses and count, with Show attendees off and on, and with the host's email hidden
- [ ] T075 [P] [US4] Write tests for seat changes in `BR/services/seatReschedule.integration-test.ts`: move to an existing session, move to a new session, host moves the session, host merges two sessions, seat cancelled
- [ ] T076 [P] [US4] Write tests in `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.test.ts`: not the owner, empty, too long, inactive, repeated `clientMessageId`, action links removed

### Implementation for User Story 4

- [ ] T077 [US4] Replace the seated restriction in `BR/services/BookingConversationPresenter.ts` with the hidden-attendee rules in R15 and contracts/emails.md, including replacing the sender's own details in the text
- [ ] T078 [US4] Build each seat attendee's card and links from their own seat (F16) in `packages/emails/templates/booking-reply-relay-email.ts`, and add the "other attendees" wording to `packages/emails/src/templates/BookingReplyRelayEmail.tsx`
- [ ] T079 [US4] Relay to every seat in the session in `BR/services/BookingMessageRelayService.ts`
- [ ] T080 [US4] Add `rebindSeat` and `merge` to `BR/services/BookingConversationService.ts` (R4)
- [ ] T081 [US4] Call `rebindSeat` in `packages/features/bookings/lib/service/RegularBookingService.ts` once the new seat exists, and `merge` in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`. A failure here must not fail the reschedule
- [ ] T082 [US4] Show a seat attendee's view in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` only if the seat link belongs to this booking (F14, FR-025)
- [ ] T083 [US4] Implement `viewer.bookings.sendConversationMessage` in `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.ts` and `sendConversationMessage.schema.ts`, and add it to `_router.tsx`. Store the client id as `BookingMessage.dedupeKey`
- [ ] T084 [US4] Register `relayBookingMessage` in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, with its handler in `packages/features/tasker/tasks/relayBookingMessage.ts`
- [ ] T085 [US4] Add a message box that states who will receive the message to `apps/web/modules/booking-replies/components/ConversationPanel.tsx`
- [ ] T086 [US4] Add quickstart scenarios 11 and 12 to `apps/web/playwright/booking-replies.e2e.ts`, checking the page source as well

**Checkpoint**: Sessions share one thread, and hidden attendees stay hidden.

---

## Phase 7: User Story 5 - Replies from other addresses (Priority: P2)

**Goal**: Replies without a usable personal address still reach the host, clearly labelled, with no permissions.

**Independent Test**: Quickstart scenario 10, plus a reply from an unknown address and one with no match.

### Tests for User Story 5

- [ ] T087 [P] [US5] Extend `BR/services/ReplySenderResolver.test.ts`: number only, reference only, address that conflicts with the number, two addresses for one booking, two for different bookings, number of a rescheduled booking
- [ ] T088 [P] [US5] Write tests in `BR/services/outsideSender.integration-test.ts`: only the host receives the message, it is absent from the booking page, and the 11th outside message is not emailed while participants still can write

### Implementation for User Story 5

- [ ] T089 [US5] Add matching by booking number, then by Message-ID reference, and the rule for several addresses to `BR/services/ReplySenderResolver.ts` (R5). Set `InboundEmail.matchMethod`
- [ ] T090 [US5] Add the "unverified" label, and the note that answers go to the people on the booking, to `BR/services/BookingConversationPresenter.ts` and `packages/emails/src/templates/BookingReplyRelayEmail.tsx`
- [ ] T091 [US5] Add the separate limit for outside and unverified senders to `BR/services/BookingMessageRelayService.ts` (FR-032)

**Checkpoint**: Every reply that can be matched reaches at least the host.

---

## Phase 8: User Story 6 - Clear help when a reply cannot be used (Priority: P2)

**Goal**: The sender learns what went wrong, and nobody else learns anything.

**Independent Test**: Quickstart scenarios 16 and 17. Trigger each failure as host, attendee and outside address, and compare the notices.

### Tests for User Story 6

- [ ] T092 [P] [US6] Extend `BR/lib/parseCommand.test.ts` with near misses: one letter added, missing, wrong or swapped, two errors, and more than one line
- [ ] T093 [P] [US6] Extend `BR/services/BookingReplyNoticeService.test.ts` with every row of the Notices table in contracts/emails.md, identical text for real and guessed booking numbers, and the 4th notice in a day
- [ ] T094 [P] [US6] Write tests in `BR/services/automaticMail.integration-test.ts` that automatic replies, bounces and our own emails cause no message, command or email

### Implementation for User Story 6

- [ ] T095 [US6] Add near-miss detection to `BR/lib/parseCommand.ts` (FR-030)
- [ ] T096 [US6] Add the generic notice, the "no longer accepts replies" notice, and answering unverified claims only at the participant's address on file to `BR/services/BookingReplyNoticeService.ts`, with their text in `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`
- [ ] T097 [US6] Send these notices for near misses, commands from outside or unverified senders, unmatched replies and inactive bookings in `BR/services/InboundEmailProcessingService.ts`. Save nothing for the last two (FR-031)
- [ ] T098 [US6] Tell the host once a day that the relay limit was reached, using `BookingConversation.limitNoticeSentAt`, in `BR/services/BookingMessageRelayService.ts`

**Checkpoint**: No command fails silently.

---

## Phase 9: User Story 7 - Host controls (Priority: P2)

**Goal**: Hosts can turn the feature off everywhere or for one event type.

**Independent Test**: Quickstart scenarios 18 and 19.

### Tests for User Story 7

- [ ] T099 [P] [US7] Write tests in `packages/trpc/server/routers/viewer/me/updateProfile.handler.test.ts` that the host setting is saved and returned
- [ ] T100 [P] [US7] Write tests in `BR/services/hostControls.integration-test.ts`: each setting off, one event type off, and a custom reply-to. Check new emails and replies to old ones

### Implementation for User Story 7

- [ ] T101 [US7] Save `User.allowBookingReplies` through `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts` and `updateProfile.handler.ts`. Return it from `get.handler.ts` in the same folder, with whether the feature is available to this user, selecting it in `packages/features/users/repositories/UserRepository.ts`
- [ ] T102 [US7] Add **Let people reply to booking emails** to `apps/web/modules/settings/my-account/general-view.tsx`, hidden while the feature is unavailable
- [ ] T103 [US7] Carry `EventType.bookingRepliesEnabled` through loading, saving and duplicating, next to `disableCancelling`, in `packages/features/eventtypes/repositories/eventTypeRepository.ts`, `packages/features/eventtypes/lib/types.ts`, `packages/features/eventtypes/lib/defaultEvents.ts`, `packages/lib/server/eventTypeSelect.ts`, `packages/lib/test/builder.ts`, `packages/prisma/zod-utils.ts`, `packages/trpc/server/routers/viewer/eventTypes/types.ts` and `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts`
- [ ] T104 [US7] Add **Booking Replies** to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`: locked for managed children, disabled with an explanation while a custom reply-to is set, hidden while unavailable

**Checkpoint**: Hosts have a way out.

---

## Phase 10: User Story 8 - Set up and troubleshoot inbound email (Priority: P2)

**Goal**: An operator can connect any supported method and see what arrives.

**Independent Test**: Quickstart scenarios 14, 20 and 21, and its per-provider check.

### Tests for User Story 8

- [ ] T105 [P] [US8] Write tests in `BR/inbound/PostmarkAdapter.test.ts`: wrong credentials rejected before the body is read, second credential accepted, not configured
- [ ] T106 [P] [US8] Write tests in `BR/inbound/MailgunAdapter.test.ts`: changed body, expired timestamp, second key, not configured, 406 for oversized mail
- [ ] T107 [P] [US8] Write tests in `BR/inbound/SendgridAdapter.test.ts`: changed body, expired timestamp, second key, not configured, original bytes preserved for non-ASCII mail
- [ ] T108 [P] [US8] Write tests in `packages/trpc/server/routers/viewer/admin/bookingReplies/bookingReplies.test.ts`: non-admins refused, no credential or part of one returned, no content or full reply address in the list
- [ ] T109 [P] [US8] Write tests for authorisation and each retention period in `apps/web/app/api/cron/inbound-emails-cleanup/__tests__/route.test.ts`

### Implementation for User Story 8

- [ ] T110 [P] [US8] Implement `BR/inbound/PostmarkAdapter.ts` (R11)
- [ ] T111 [P] [US8] Implement `BR/inbound/MailgunAdapter.ts` for the `/json` route (R11)
- [ ] T112 [P] [US8] Implement `BR/inbound/SendgridAdapter.ts` with `busboy` and raw MIME (R11)
- [ ] T113 [US8] Register the three adapters in `BR/inbound/InboundEmailAdapterFactory.ts` and extend the route tests to all four methods
- [ ] T114 [US8] Increment the `BookingReplyDailyStat.metric` counters in `BR/services/InboundEmailIntakeService.ts`, `BR/services/InboundEmailProcessingService.ts`, `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/services/BookingConfirmService.ts`. Count each booking's first reply once using `BookingConversation.firstReplyAt`. A counter failure must not fail the action
- [ ] T115 [US8] Define the admin DTOs in `packages/lib/dto/BookingRepliesAdminDto.ts` and implement setup status, warnings (including old queued emails) and counters in `BR/services/BookingRepliesAdminService.ts`
- [ ] T116 [US8] Implement `getSetup` and `listInboundEmails` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts` and its handlers, and add the router to `packages/trpc/server/routers/viewer/admin/_router.ts`
- [ ] T117 [US8] Build the admin view in `apps/web/modules/settings/admin/booking-replies-view.tsx`: domain, provider, status per method, warnings, counters and the last 50 emails
- [ ] T118 [US8] Write setup instructions for Postmark, Mailgun, SendGrid, Postfix and Exim in `apps/web/modules/settings/admin/components/InboundEmailInstructions.tsx`. Include credential rotation, the every-minute scheduler, request size limits on hosting platforms and Node 18+ for the script
- [ ] T119 [US8] Add the page with its own admin check in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`, and a menu entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [ ] T120 [US8] Implement the retention job from data-model.md in `apps/web/app/api/cron/inbound-emails-cleanup/route.ts` and schedule it daily in `apps/web/vercel.json`
- [ ] T121 [US8] Add quickstart scenario 21 to `apps/web/playwright/booking-replies.e2e.ts`
- [ ] T122 [US8] Send a genuine reply with a 20 MB attachment through real Postmark, Mailgun and SendGrid accounts. Save redacted headers and bodies in `BR/inbound/__fixtures__/`, use them in the adapter tests, and record the results for the points marked **Verify** in `specs/001-booking-replies/research.md`. **Needs a person with provider accounts and a public URL**

**Checkpoint**: All eight stories work. The flag may now be turned on for real hosts.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T123 [P] Write a test in `BR/services/dataLeak.integration-test.ts` that message text and reply addresses never appear in logs, `Task` rows, webhook payloads or `CalendarEvent`, and that `InboundEmail.content` is cleared (FR-003, FR-044, quickstart 22)
- [ ] T124 [P] Check that all new text uses keys in `packages/i18n/locales/en/common.json` and that emails use the recipient's language (FR-047)
- [ ] T125 [P] Check that emails sent from API v2 carry reply addresses, and that `packages/platform/libraries/` still builds with the new imports in `packages/emails/templates/_base-email.ts`
- [ ] T126 Run the existing seat, cancel and confirm tests in `packages/features/bookings/` and `packages/trpc/server/routers/viewer/bookings/`; they must pass unchanged
- [ ] T127 Run `yarn type-check:ci --force`, `yarn biome check --write` on changed files, and the automated checks in `specs/001-booking-replies/quickstart.md`
- [ ] T128 Go through all 22 scenarios in `specs/001-booking-replies/quickstart.md` and record any deviation in the PR

---

## Dependencies & Execution Order

### Phases

- **Setup** has no dependencies. **Foundational** needs Setup and blocks every story.
- T070 and T071 are a pure refactoring. They need nothing else and can be merged first.
- **Polish** needs all stories.

### Stories

Every story needs the receiving and relay path built in Story 1. After that, most can proceed side by side.

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3
                            │       └→ US6 (also needs US5)
                            ├→ US4
                            ├→ US5
                            ├→ US7
                            └→ US8 (counters in T114 also need US3)
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | — |
| US2 | US1 | commands arrive through the processing service |
| US3 | US2 | extends the command service and uses its notices |
| US4 | US1 | lifts the seated restriction |
| US5 | US1 | extends the sender resolver |
| US6 | US2, US5 | extends notices to outside and unverified senders |
| US7 | US1 | the settings are already read by T018; this story lets hosts change them |
| US8 | US1; US3 for T114 only | adds adapters to the existing endpoint |

US2 scenario 6 completes in two later steps. An outside sender's CANCEL already reaches the host as a message, but an unverified reply reaches the host only from US5, and outside senders are told only from US6. The booking is protected from the start.

### Within a story

Tests first, then libraries, services, wiring, and UI. Several stories edit `InboundEmailProcessingService.ts`, `BookingConversationPresenter.ts`, `BookingMessageRelayService.ts` and `booking-replies.e2e.ts`. Coordinate those edits when stories run side by side.

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001, FR-004, FR-035 | T028, T031 to T033 |
| FR-002, FR-003, FR-006 | T016, T019, T020, T080, T123 |
| FR-005 | T043, T089 |
| FR-007, FR-008, FR-009 | T043, T069; authentication results stored by T037 |
| FR-010, FR-011, FR-013 | T040, T041, T046 |
| FR-012, FR-030 | T058, T095 |
| FR-014, FR-015 | T059, T064, T072, T091 |
| FR-016, FR-017 | T059, T072, T057, T068 |
| FR-018 | T067, T072 |
| FR-019 | T060, T061 |
| FR-020, FR-025 | T050 to T053, T082 |
| FR-021, FR-022, FR-023 | T046, T047, T078, T079 |
| FR-024 | T045, T077, T074 |
| FR-026, FR-027 | T079 to T085 |
| FR-028 | T042, T046, T094 |
| FR-029, FR-031, FR-033 | T062, T063, T096, T097 |
| FR-032 | T047, T091, T098 |
| FR-034 | T018, T101 to T104 |
| FR-036 | T003, T008, T018 |
| FR-037 | T115 to T119 |
| FR-038, FR-039, FR-040, FR-041 | T015, T036, T039, T110 to T113, T118 |
| FR-042 | T011, T037, T047, T048, T049 |
| FR-043 | T034, T038, T122 |
| FR-044, FR-045 | T048, T120, T123 |
| FR-046 | T013, T114, T115 |
| FR-047 | T124 |

---

## Parallel Examples

| Phase | Can run together |
|---|---|
| Setup | T002, T003 |
| Foundational | T009 to T013; then T015, T016, T017 |
| US1 | all tests T022 to T030; then T034, T039, T040, T041, T042, T044 |
| US2 | T055, T056, T057 |
| US3 | T067, T068, T069, while T070 proceeds |
| US4 | T074, T075, T076 |
| US5 | T087, T088 |
| US6 | T092, T093, T094 |
| US7 | T099, T100; then host setting (T101, T102) beside event type setting (T103, T104) |
| US8 | T105 to T109; then T110, T111, T112 |
| Polish | T123, T124, T125 |

---

## Implementation Strategy

### MVP

Setup, Foundational and User Story 1. Validate with quickstart scenarios 1, 2, 3, 13, 14 and 15 on a test instance.

### Incremental delivery

1. MVP: people can talk by replying.
2. US2 and US3: commands. This completes the P1 stories.
3. US4 and US5: workshops and other addresses.
4. US6, US7 and US8: help, host controls, providers and admin page.
5. Polish, then the phased rollout.

**Do not turn the flag on for real hosts before US4 to US8 are done.** Until then hosts cannot switch the feature off, failed raw content is not deleted on time, and some failures are silent.

### Pull requests

The plan's ten PRs, split so that each should stay within 500 lines and 10 code files. Tests go in the same PR as the code they cover. If a slice still grows too large, split it again.

| PR | Tasks | Plan PR |
|---|---|---|
| A | T070, T071 | 1 |
| B | T002, T003, T004 to T008 | 2 |
| C | T009 to T014 | 2 |
| D | T015 to T021 | 3 |
| E | T031 to T033, with T028 | 4 |
| F | T001, T034 to T039, with T025 and T029 | 5 |
| G | T040 to T045, with T022 to T024, T026 and T027 | 6 |
| H | T046 to T049, with T030 | 7 |
| I | T050 to T054 | 9 |
| J | US2 parsing, command and history: T055 to T061 | 8 |
| K | US2 notices and wiring: T062 to T066 | 7, 8 |
| L | US3 without PR A | 8 |
| M | US4 sessions: T077 to T082, with T074 and T075 | 3, 7, 9 |
| N | US4 host messages: T083 to T086, with T076 | 9 |
| O | US5 | 6, 7 |
| P | US6 | 7 |
| Q | US7 | 10 |
| R | US8 adapters: T110 to T113, with their tests, then T122 | 5 |
| S | US8 counters, admin and cleanup: T114 to T121, with their tests | 10 |
| T | Polish | — |

---

## Decisions made while creating these tasks

Nobody was available to ask, so these were decided here:

1. **Story 1 supports only the operator's own mail server.** The plan builds all four adapters in one PR. Building one first gives an MVP that can be tested locally; the endpoint and interface do not change when the others are added.
2. **Seated events are restricted to the host until Story 4**, so that no intermediate version reveals hidden attendees.
3. **Notices start in Story 2**, because its scenario 5 requires the sender to be told why. Story 6 extends them.
4. **Points under "Needs review" in plan.md still need approval** before the PR concerned is merged, in particular the schema (PR B) and the dependencies (PR F).
