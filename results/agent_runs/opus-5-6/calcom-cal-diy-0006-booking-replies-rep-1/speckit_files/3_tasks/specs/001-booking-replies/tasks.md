# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan sets a testing focus for each slice, and `agents/rules/testing-coverage-requirements.md` requires 80% coverage of new code.

**Organization**: Tasks are grouped by user story. Stories 2–8 build on the inbound pipeline from Story 1 (see [Dependencies](#dependencies--execution-order)).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files) once the tasks it names as dependencies are done
- **[Story]**: The user story in spec.md that the task serves
- `R1`–`R18` refer to sections of research.md; `FR-…` and `SC-…` to spec.md
- "data-model.md `Entity.field`" points to the canonical constraint for that field. Read it there; it is not repeated here.

## Path conventions

`BR/` is short for `packages/features/booking-replies/`. All other paths start at the repository root. Unit tests are `*.test.ts` (`TZ=UTC yarn test <path>`). Tests that need a database are `*.integration-test.ts` (`VITEST_MODE=integration yarn test <path>`).

## Rules for every task

- Keep the six [rules that must not be weakened](./plan.md#rules-that-must-not-be-weakened).
- Prisma only in repositories, with `select`. Services get their dependencies through DI and throw `ErrorWithCode`. No imports from `@calcom/trpc` or `apps/web` in `packages/features`.
- Never log message text, reply tokens, credentials or full reply addresses.

---

## Phase 1: Setup

**Purpose**: Slice skeleton, configuration names and dependencies

- [ ] T001 Create the slice skeleton: `BR/di/tokens.ts` with `BOOKING_REPLIES_DI_TOKENS`, spread into `packages/features/di/tokens.ts`, following `packages/features/bookings/di/tokens.ts`
- [ ] T002 [P] Add the reply domain, provider and four credential variables listed in contracts/trpc-and-ui.md and contracts/inbound-http.md to `.env.example` (with short comments) and to `globalEnv` in `turbo.json`
- [ ] T003 [P] Add `postal-mime`, `email-reply-parser` and `html-to-text` (plus types if needed) with exact versions to `packages/features/package.json` and update `yarn.lock`; choose releases at least a week old that support Node 22 (R12)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, and the visibility policy that every story shares

**⚠️ CRITICAL**: No story can be finished before this phase is complete. The only story work that can start earlier is the confirm refactor (T056 to T058).

### Schema

- [ ] T004 In `packages/prisma/schema.prisma`, add the `bookingRepliesEnabled` columns on `User` and `EventType` and the back-relations from "Changes to existing models". Add `BookingConversation` per data-model.md `BookingConversation.id`, data-model.md `BookingConversation.bookingId`, data-model.md `BookingConversation.threadKey` and data-model.md `BookingConversation.createdAt`. Add `BookingReplyAddress` per data-model.md `BookingReplyAddress.id`, data-model.md `BookingReplyAddress.token`, data-model.md `BookingReplyAddress.conversationId`, data-model.md `BookingReplyAddress.kind`, data-model.md `BookingReplyAddress.userId`, data-model.md `BookingReplyAddress.attendeeId`, data-model.md `BookingReplyAddress.isCurrent` and data-model.md `BookingReplyAddress.createdAt`
- [ ] T005 In `packages/prisma/schema.prisma`, add `BookingMessage` per data-model.md `BookingMessage.id`, data-model.md `BookingMessage.conversationId`, data-model.md `BookingMessage.inboundEmailId`, data-model.md `BookingMessage.clientRequestId`, data-model.md `BookingMessage.origin`, data-model.md `BookingMessage.senderKind`, data-model.md `BookingMessage.classification`, data-model.md `BookingMessage.senderUserId`, data-model.md `BookingMessage.senderAttendeeId`, data-model.md `BookingMessage.senderName`, data-model.md `BookingMessage.senderEmail`, data-model.md `BookingMessage.visibility`, data-model.md `BookingMessage.text`, data-model.md `BookingMessage.truncated`, data-model.md `BookingMessage.droppedAttachmentCount`, data-model.md `BookingMessage.command`, data-model.md `BookingMessage.commandState`, data-model.md `BookingMessage.commandResultCode`, data-model.md `BookingMessage.relayState` and data-model.md `BookingMessage.createdAt`. Add `BookingMessageDelivery` per data-model.md `BookingMessageDelivery.id`, data-model.md `BookingMessageDelivery.messageId`, data-model.md `BookingMessageDelivery.recipientKey`, data-model.md `BookingMessageDelivery.status`, data-model.md `BookingMessageDelivery.attempts` and data-model.md `BookingMessageDelivery.updatedAt`
- [ ] T006 In `packages/prisma/schema.prisma`, add `InboundEmail` per data-model.md `InboundEmail.id`, data-model.md `InboundEmail.dedupeKey`, data-model.md `InboundEmail.provider`, data-model.md `InboundEmail.receivedAt`, data-model.md `InboundEmail.fromAddress`, data-model.md `InboundEmail.maskedRecipients`, data-model.md `InboundEmail.subject`, data-model.md `InboundEmail.authResults`, data-model.md `InboundEmail.status`, data-model.md `InboundEmail.matchMethod`, data-model.md `InboundEmail.classification`, data-model.md `InboundEmail.bookingId`, data-model.md `InboundEmail.errorCode`, data-model.md `InboundEmail.attempts` and data-model.md `InboundEmail.leaseUntil`. Add `InboundEmailContent` per data-model.md `InboundEmailContent.inboundEmailId` and data-model.md `InboundEmailContent.content`. Add `BookingReplyCounter` per data-model.md `BookingReplyCounter.scope`, data-model.md `BookingReplyCounter.key`, data-model.md `BookingReplyCounter.day` and data-model.md `BookingReplyCounter.count`. Add the new `BookingAuditAction` and `BookingAuditSource` values
- [ ] T007 Create the additive migration `packages/prisma/migrations/<timestamp>_add_booking_replies/migration.sql` and run `yarn prisma generate`. Write by hand the parts Prisma cannot express: the check constraint and the two partial unique indexes described below the table in data-model.md `BookingReplyAddress` (depends on T004, T005, T006)
- [ ] T008 [P] Add `"booking-replies"` to `AppFlags` in `packages/features/flags/config.ts` and to every exhaustive list of flags the type checker reports. Seed the disabled row in `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql`, following `agents/rules/data-prisma-feature-flags.md`

### Shared building blocks

- [ ] T009 [P] Create `BR/lib/config.ts` with `BR/lib/config.test.ts`: read the reply domain, selected provider and credentials; treat short Postmark and mail-server secrets as not configured (contracts/inbound-http.md); report per route only whether a credential is configured; never expose a value in errors
- [ ] T010 [P] Create `BR/lib/replyAddressText.ts` with `BR/lib/replyAddressText.test.ts`: build and parse `reply+<token>@<domain>` without regard to letter case, mask an address for logs, and remove from a text any reply address and any host address passed in (R3, R15, FR-004, FR-029)
- [ ] T011 [P] Create the zod schemas and types from contracts/trpc-and-ui.md in `packages/lib/dto/BookingConversationDto.ts` and `packages/lib/dto/BookingRepliesOverviewDto.ts`. The participant schema must be strict, so an added address field fails validation
- [ ] T012 [P] Create `BR/repositories/PrismaBookingConversationRepository.ts` and its interface: get or create the Conversation of a booking; insert a current address, ignoring a conflict, then re-read it; find an address by token with the ids needed for the validity table in data-model.md; accept a transaction client (depends on T007)
- [ ] T013 [P] Create `BR/repositories/PrismaBookingMessageRepository.ts` and its interface: create a message together with its delivery rows in one transaction, look it up by inbound email or client request id, list by Conversation, update command state, and claim a delivery with a conditional update (depends on T007)
- [ ] T014 [P] Create `BR/repositories/PrismaInboundEmailRepository.ts` and its interface: store log entry, content and `processBookingReply` task row in one transaction, returning "repeat" on a duplicate key; claim and renew the lease; schedule a retry; set a final status and delete the content in one transaction (R9, R10; depends on T007)
- [ ] T015 [P] Create `BR/repositories/PrismaBookingReplyCounterRepository.ts` and its interface: an atomic conditional upsert that says whether the limit allowed the increment, a combined increment for `relay` plus `relay-untrusted` that applies both or neither, and unlimited counting; UTC days (R17; depends on T007)
- [ ] T016 [P] Create `BR/repositories/PrismaBookingReplyContextRepository.ts` and its interface: by booking id or uid, return the owner (account email, verified secondary emails, `userPrimaryEmail`, locale, setting, platform-managed flag), attendees with their seat references, event type options (setting, custom reply-to, hidden organizer email, seats, Show attendees, recurring, metadata), status and times. Select only these fields (depends on T007)
- [ ] T017 Write `BR/repositories/repositories.integration-test.ts`: the check constraint, one current address per person under parallel inserts, repeated `dedupeKey` under parallel stores, a single winner for a parallel claim, counters that never exceed their limit in parallel, and deletion of everything with the booking (FR-051) (depends on T012, T013, T014, T015, T016)
- [ ] T018 [P] Write `BR/lib/ConversationVisibilityPolicy.test.ts` as a table over viewer × sender × (not seated, seated with Show attendees, hidden-attendee session) × visibility, covering labels, recipients, "In this conversation" and message lists. Serialize every non-host result and assert it contains no email address and no hidden name (FR-027, FR-029, FR-030, SC-004)
- [ ] T019 Implement `BR/lib/ConversationVisibilityPolicy.ts` without I/O, per the visibility table in data-model.md, the labels in contracts/email.md and R15. Include the rule that text of a carried-out command is shown to the host only (depends on T011, T018)
- [ ] T020 Add `BR/di/*.module.ts` files for the five repositories and bind them to the tokens from T001, following `packages/features/bookings/di/BookingAttendeeRepository.module.ts` (depends on T012, T013, T014, T015, T016)

**Checkpoint**: The schema migrates on an existing database, repositories pass their integration tests, and nothing has changed for users.

---

## Phase 3: User Story 1 - Reply to a booking email and reach the other person (Priority: P1) 🎯 MVP

**Goal**: Booking emails carry personal reply addresses; replies through the operator's own mail server are relayed and shown in the Conversation.

**Independent Test**: With only the mail-server route configured, run quickstart scenarios 1, 2, 11, 15 and 21.

**Limits until later stories**: commands arrive as ordinary messages (US2, US3); messages from outside senders are saved as host-only and shown in the panel, but not yet emailed (US6); seated booking pages show a Conversation to the host only (US4).

### Tests for User Story 1

> Write these first and see them fail.

- [ ] T021 [P] [US1] Write `packages/emails/templates/_base-email.test.ts`: with no domain, payloads of representative attendee, organizer, video and reschedule-request templates equal snapshots taken **before** any change and no reply query runs; `deliver()` reports `sent`, `skipped` and `failed`; `sendEmail()` still swallows send errors; the `INTEGRATION_TEST_MODE` branch sees the final payload (R1, R11, FR-040)
- [ ] T022 [P] [US1] Write `BR/services/BookingReplyAddressService.test.ts`: each condition for being active (R16), stable addresses, seat lookup, no address when several attendees share an email and no seat is known, validity after reassignment and removal, and an unchanged payload when the lookup throws (FR-001 to FR-007)
- [ ] T023 [P] [US1] Write `BR/lib/ReplyTextParser.test.ts` with raw emails in `BR/lib/__fixtures__/`: Gmail, Outlook and Apple Mail quotes, HTML only, Latin-1, signature, quote only, text below the quote, keyword and reason, "Please cancel", "Cancel my last note", near misses, and overlong text (FR-013 to FR-015, FR-035)
- [ ] T024 [P] [US1] Write `BR/inbound/handleInboundRequest.test.ts` against contracts/inbound-http.md: the order of checks, every response row, nothing parsed or logged before the credential passes, a body that exceeds its declared size, and a repeat answered 200 without a second task
- [ ] T025 [P] [US1] Write `BR/inbound/deliver-reply.test.ts`, which runs `scripts/booking-replies/deliver-reply.sh` against a local HTTP server: exit codes, refusal of a world-readable config and of recipients with spaces or line breaks, HTTPS rule, and neither secret nor reply address in the arguments of the `curl` process or in output (FR-048)
- [ ] T026 [P] [US1] Write `packages/features/bookings/lib/handleNewBooking/test/reschedule-conversation.integration-test.ts`: a whole-booking reschedule moves the Conversation and re-points attendee addresses by email, twice in a row; a removed attendee's address stops working; a booking without a Conversation reschedules as before (R4 case 1)
- [ ] T027 [P] [US1] Write `BR/services/InboundReplyProcessor.integration-test.ts`: attendee to host and back, guests each get one email and the sender none, attachment note, automatic mail ignored, two bookings' addresses in one email, an unknown address, 10 parallel deliveries of one email, a crash between steps, and retries ending in `FAILED` with content deleted (FR-016, FR-017, FR-049, SC-009)
- [ ] T028 [P] [US1] Write `BR/services/ReplyRelayService.test.ts`: search each full rendered email for other people's reply addresses, personal links and hidden organizer addresses; recipient removed before sending; phone-only and reply-domain addresses skipped; `SENDING` left by a crash not sent again; limits of 50 and 5 with one host notice (FR-028, FR-029, FR-037, FR-038)
- [ ] T029 [P] [US1] Write `BR/services/ConversationQueryService.test.ts`: only the booking's owner gets the host DTO, a co-host is refused, the page view of a non-seated booking has no address or host-only message, and a seated booking gives `null` to everyone but the owner

### Implementation: outgoing addresses

- [ ] T030 [US1] In `packages/emails/templates/_base-email.ts`, split out `deliver()` returning `sent`, `skipped` or `failed`, keeping the behaviour of `sendEmail()`, and build the final payload in one place for both the send and the `INTEGRATION_TEST_MODE` branch (R11; depends on T021)
- [ ] T031 [US1] Implement `BR/services/BookingReplyAddressService.ts` with its module and `BR/di/BookingReplyAddressService.container.ts`: whether replies are active for a booking (R16), issue an address by the rules in contracts/email.md "Finding the recipient's record", resolve a token with the validity check at that moment, and return `replyTo`, subject suffix and `References` for an email. Generate tokens per data-model.md `BookingReplyAddress.token` and issue only addresses satisfying data-model.md `BookingReplyAddress.isCurrent` (depends on T022, T009, T010, T020)
- [ ] T032 [US1] In `packages/emails/templates/_base-email.ts`, add `getBookingReplyRecipient()` (default `null`) and apply the result of `BookingReplyAddressService` to the final payload. Return before any query when no domain is set, load the service with a dynamic import, and on any error send today's email and count it (R1; depends on T030, T031)
- [ ] T033 [US1] Implement `getBookingReplyRecipient()` in `packages/emails/templates/attendee-scheduled-email.ts`, `organizer-scheduled-email.ts`, the four `*-daily-video-download-*-email.ts` templates and `attendee-was-requested-to-reschedule-email.ts` (which goes to the attendee although it extends the organizer class). Organizer copies to team members use their attendee record (R1; depends on T032)
- [ ] T034 [US1] Add `BR/services/ConversationMoveService.ts` (move a Conversation and re-point addresses by email, using a given transaction client) and call it inside the `saveBooking` transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, only where `originalBookingUpdateDataForCancellation` is set. Never decide this from `fromReschedule` (R4; depends on T026, T020)

### Implementation: receiving

- [ ] T035 [P] [US1] Implement `BR/lib/ReplyTextParser.ts`: new text only, plain text, keyword, reason, near miss, and shortening per data-model.md `BookingMessage.text` and data-model.md `BookingMessage.truncated`; remove reply addresses before anything is returned (R12; depends on T023, T003, T010)
- [ ] T036 [P] [US1] Create `BR/inbound/types.ts` (`NormalizedInboundEmail` and `InboundAdapter`, from contracts/inbound-http.md), `BR/inbound/parseRawEmail.ts` (`postal-mime`; attachments counted and dropped; several From addresses treated as none) and `BR/lib/isAutomaticEmail.ts` (R13), each with a `.test.ts` beside it (depends on T003, T009)
- [ ] T037 [US1] Implement `BR/inbound/handleInboundRequest.ts`: the shared order of checks, constant-time comparison, a bounded body read, refusal counts by route and reason, and storage through the inbound repository. Compute data-model.md `InboundEmail.dedupeKey` as R9 describes and fill data-model.md `InboundEmail.maskedRecipients`, data-model.md `InboundEmail.subject` and data-model.md `InboundEmail.authResults` with masked values only (depends on T024, T036, T014, T015)
- [ ] T038 [P] [US1] Write `scripts/booking-replies/deliver-reply.sh` in POSIX shell per contracts/inbound-http.md "Own mail server script" (depends on T025)

### Implementation: matching, saving and relaying

- [ ] T039 [US1] Implement `BR/services/ReplyMatchingService.ts` with `BR/services/ReplyMatchingService.test.ts` for replies to personal addresses: resolve the tokens, detect several bookings, compare the From address with the participant's own addresses ignoring letter case, and classify as `VERIFIED` or `OUTSIDE`. Unverified secondary emails never count (FR-008 to FR-010; depends on T031, T016)
- [ ] T040 [US1] Implement `BR/services/ConversationService.ts` with `BR/services/ConversationService.test.ts`: save a reply once per data-model.md `BookingMessage.inboundEmailId`; take participant names from the booking per data-model.md `BookingMessage.senderName`; set data-model.md `BookingMessage.visibility` and data-model.md `BookingMessage.relayState`; remove host addresses from host text as R15 requires; create one delivery per recipient, unique by data-model.md `BookingMessageDelivery.recipientKey` (depends on T019, T013)
- [ ] T041 [US1] Add the strings for relayed messages, notices, the Conversation section and the booking number to `packages/i18n/locales/en/common.json`
- [ ] T042 [US1] Implement `BR/lib/buildBookingCard.ts` with `BR/lib/buildBookingCard.test.ts`: a `CalendarEvent` for exactly one recipient, with only their own seat and links and without Confirm or Decline links. On every seated event include only the recipient as attendee until T080 (contracts/email.md, FR-028; depends on T016)
- [ ] T043 [US1] Create the relayed message email in `packages/emails/templates/booking-reply-message-email.ts` and `packages/emails/src/templates/BookingReplyMessageEmail.tsx`, exported from `packages/emails/src/templates/index.ts` as `renderEmail` needs: HTML with escaped text plus plain text, headers against auto-replies, reuse of `BaseScheduledEmail` (contracts/email.md; depends on T032, T041, T042)
- [ ] T044 [US1] Create the notice email in `packages/emails/templates/booking-reply-notice-email.ts` and `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`, exported from `packages/emails/src/templates/index.ts`, with the variants "address closed", "one booking at a time" and "daily limit reached" from contracts/email.md (depends on T043)
- [ ] T045 [US1] Implement `BR/services/ReplyNoticeService.ts` with `BR/services/ReplyNoticeService.test.ts`: send the three variants, limit them through the `notice` and `limit-notice` scopes of data-model.md `BookingReplyCounter.scope`, never write to the reply domain, and never quote the incoming email (FR-036 to FR-038; depends on T044, T015)
- [ ] T046 [US1] Implement `BR/services/ReplyRelayService.ts`: check limits, then send pending deliveries in batches of 10 using `deliver()`, re-checking each recipient just before sending, with states and retries per data-model.md `BookingMessageDelivery.status` and data-model.md `BookingMessageDelivery.attempts`. Messages from outside senders are saved but not relayed until T096 (R11; depends on T028, T040, T043, T045)
- [ ] T047 [US1] Implement `BR/services/InboundReplyProcessor.ts` with its module and `BR/di/InboundReplyProcessor.container.ts`, running the steps of plan.md "Architecture" with claims, lease renewal and retries after 1, 5 and 15 minutes; transitions follow data-model.md `InboundEmail.status`, data-model.md `InboundEmail.attempts` and data-model.md `InboundEmail.leaseUntil`; errors are recorded as codes per data-model.md `InboundEmail.errorCode` (depends on T027, T039, T035, T046, T014)

### Implementation: connecting the route and the background task

- [ ] T048 [US1] Add the mail-server adapter `BR/inbound/mailServerAdapter.ts` and the route `apps/web/app/api/booking-replies/inbound/mail-server/route.ts`, which answers first and starts processing with Next.js `after()` (R10; depends on T037, T047)
- [ ] T049 [US1] Register `processBookingReply` with a payload holding only the log entry id in `packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasks/processBookingReply.ts`. The handler loads the processor by dynamic import; retry timing belongs to the processor, not to `tasksConfig` (R10; depends on T047)

### Implementation: showing the Conversation

- [ ] T050 [US1] Implement `BR/services/ConversationQueryService.ts` with its module and `BR/di/ConversationQueryService.container.ts`: host DTO for the owner only, participant DTO for the booking page, both built by the visibility policy and parsed by the schemas from T011 (R15; depends on T029, T019, T031, T013)
- [ ] T051 [US1] Add `viewer.bookings.getConversation` in `packages/trpc/server/routers/viewer/bookings/getConversation.schema.ts`, `getConversation.handler.ts` and `_router.tsx` in the same folder (contracts/trpc-and-ui.md; depends on T050)
- [ ] T052 [US1] Create `apps/web/modules/bookings/hooks/useBookingConversation.ts` and `apps/web/modules/bookings/components/BookingConversation.tsx` with `BookingConversation.test.tsx` beside it: render messages as text nodes with line breaks kept, plus host-only, shortened, attachment and over-limit markers. Show it to the booking's owner in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` (depends on T051, T041)
- [ ] T053 [US1] Load the participant DTO in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and show it read-only in `apps/web/modules/bookings/views/bookings-single-view.tsx`. "Host" is `booking.userId`; do not reuse `isLoggedInUserHost`. For seated events pass `null` unless the viewer is the owner (R15; depends on T050, T052)
- [ ] T054 [P] [US1] Show the booking number, for example `#48213`, to the host in `apps/web/components/booking/BookingListItem.tsx` (FR-006; depends on T041)
- [ ] T055 [US1] Write `apps/web/playwright/booking-replies.e2e.ts`: post a raw email to the mail-server route, then see the message in the details sheet and on the booking page (depends on T048, T049, T053)

**Checkpoint**: Story 1 works end to end on an instance with its own mail server. Keep the flag off for real users.

---

## Phase 4: User Story 2 - The host confirms or declines a request by reply (Priority: P1)

**Goal**: A verified host confirms or declines a waiting request by reply; nobody else can.

**Independent Test**: Quickstart scenarios 3 to 6 and 19 (scenario 5 also needs matching by number, T095).

### Preparatory refactor (can start at any time)

- [ ] T056 [P] [US2] Write `packages/trpc/server/routers/viewer/bookings/confirm.handler.characterization.test.ts` against today's code: confirm, decline, unpaid shortcut, recurring series, refund on decline, wrong user, already confirmed, wrong recurring id, and the exact `TRPCError` codes. The existing `confirm.handler.test.ts` is skipped, so it protects nothing
- [ ] T057 [US2] Move the logic of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` unchanged into `packages/features/bookings/services/BookingConfirmationService.ts`, with a module and `packages/features/bookings/di/BookingConfirmationService.container.ts`. Move its direct Prisma calls to `packages/features/bookings/repositories/BookingRepository.ts` and throw `ErrorWithCode` (R6; depends on T056)
- [ ] T058 [US2] Reduce `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` to a wrapper with the same signature that maps errors back to the same `TRPCError` codes and messages, as `apps/web/app/api/link/route.ts`, `apps/web/app/api/verify-booking-token/route.ts` and API v2 rely on them. T056 and both route tests must pass unmodified (depends on T057)

### Tests for User Story 2

- [ ] T059 [P] [US2] Write `BR/services/ReplyCommandService.test.ts`: the permission table in FR-018 for every sender class and booking type, forged From on each address type, stale host address after reassignment, visibility of each outcome, and a retry that finds `STARTED` and does not run the command again (SC-003, SC-005)
- [ ] T060 [P] [US2] Write `packages/features/bookings/services/BookingConfirmationService.integration-test.ts` for `requirePending`: cancelled, declined, confirmed and ended bookings stay unchanged; two parallel confirms give one winner; a cancel while the calendar event is being created is never overwritten; failure after the claim restores `PENDING`; recurring series claims only pending, future occurrences; results without the option are unchanged

### Implementation: command framework (shared with User Story 3)

- [ ] T061 [US2] Add the new action and source to `packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts`, `lib/types/actionSource.ts`, `lib/types/bookingAuditTask.ts`, `lib/service/BookingAuditActionServiceRegistry.ts` and `lib/service/BookingAuditTaskConsumer.ts` in `packages/features/booking-audit/`. Create `lib/actions/EmailCommandAttemptedAuditActionService.ts` there with a test in `lib/actions/__tests__/`, and add its display strings to `packages/i18n/locales/en/common.json` (R7)
- [ ] T062 [US2] Implement `packages/features/booking-audit/lib/service/EmailCommandAuditService.ts` with a test in `lib/service/__tests__/`: resolve the actor before the command runs, then write directly through `IBookingAuditRepository` without the queue or its organization check, with exactly the data listed in R7 (FR-025; depends on T061)
- [ ] T063 [US2] Extend `packages/emails/templates/booking-reply-notice-email.ts`, `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`, `BR/services/ReplyNoticeService.ts` and `packages/i18n/locales/en/common.json` with the command notice for verified senders, the near-miss hint, and the short notice for outside and unverified senders, which has no booking details, links or buttons (contracts/email.md, FR-033, FR-035; depends on T045)
- [ ] T064 [US2] Implement `BR/services/ReplyCommandService.ts`: permission table, handling as a message plus notice when not allowed, saving the state before the service call, recovery by comparing the booking with the intended result, and audit. Record the outcome per data-model.md `BookingMessage.commandState` and data-model.md `BookingMessage.commandResultCode`. Until T073, treat CANCEL as an ordinary message (R11; depends on T059, T062, T063, T040)
- [ ] T065 [US2] Call `ReplyCommandService` from `BR/services/InboundReplyProcessor.ts` before saving an ordinary message, and show carried-out commands ("Confirmed by reply from …") through `BR/lib/ConversationVisibilityPolicy.ts` and `apps/web/modules/bookings/components/BookingConversation.tsx` (depends on T064, T047, T052)

### Implementation: confirm and decline

- [ ] T066 [US2] Add the optional `requirePending` mode to `packages/features/bookings/services/BookingConfirmationService.ts` with a conditional claim in `packages/features/bookings/repositories/BookingRepository.ts`. Pass the claimed ids to `packages/features/bookings/lib/handleConfirmation.ts`, which then must not write `status`. For DECLINE, claim before the refund; if the refund itself throws, return the claimed row from `REJECTED` to `PENDING`, and leave it declined if only a later email or webhook fails (R6; depends on T060, T057)
- [ ] T067 [US2] In `BR/services/ReplyCommandService.ts`, run CONFIRM and DECLINE for a verified host with `requirePending`, the owner's id, the booking's `recurringEventId` as the Confirm link passes it, and the reason; map each failure to its code in data-model.md "Command outcomes" (FR-024; depends on T066, T065)
- [ ] T068 [US2] Create the "Finish the action" email in `packages/emails/templates/booking-reply-finish-action-email.ts` and `packages/emails/src/templates/BookingReplyFinishActionEmail.tsx`, exported from `packages/emails/src/templates/index.ts`, and send it from `BR/services/ReplyNoticeService.ts`: Confirm and Decline buttons, only to the host's address on file and only while the booking is waiting (FR-020, FR-034; depends on T063)
- [ ] T069 [US2] Write `BR/services/confirmByReply.integration-test.ts`: run quickstart scenarios 3, 4, 6 and 19 through the processor, and compare the final state, emails, references and webhooks with the Confirm and Decline buttons (depends on T067, T068)

**Checkpoint**: Hosts can confirm and decline by reply. No forged or unverified reply changes a booking.

---

## Phase 5: User Story 3 - Cancel by reply (Priority: P1)

**Goal**: CANCEL works for every verified participant with exactly that person's rights, and never charges a fee without consent.

**Independent Test**: Quickstart scenarios 7, 8 and 9, plus an ordinary booking.

### Tests for User Story 3

- [ ] T070 [P] [US3] Write `packages/features/bookings/lib/handleCancelBooking/test/rejectIfCancellationFeeApplies.test.ts`: inside and outside the fee window, host, last seat against one of several seats, recurring series, crossing the threshold during the request, and nothing written, sent or triggered when refused (R5)
- [ ] T071 [P] [US3] Write `BR/services/cancelByReply.integration-test.ts`: attendee, guest, seat attendee, two seats held by one person, host, outside and unverified senders, across single, seated, recurring, paid and card-hold bookings; compare each result with the same person's Cancel link; include cancelling disabled, reason missing, already cancelled and ended (FR-021 to FR-023, SC-005)

### Implementation for User Story 3

- [ ] T072 [US3] Add `rejectIfCancellationFeeApplies` to `CancelBookingMeta` in `packages/features/bookings/lib/dto/BookingCancel.d.ts` and to the input of `packages/features/bookings/lib/handleCancelBooking.ts`, not to the public `bookingCancelSchema`. Check it after the existing validations and before webhooks, seat removal or any write, only for a cancellation that would reach the fee step; raise a typed error; skip the later fee step when the check passed. Share the decision logic with `packages/features/bookings/lib/payment/processNoShowFeeOnCancellation.ts` (R5; depends on T070)
- [ ] T073 [US3] In `BR/services/ReplyCommandService.ts`, run CANCEL through `BookingCancelService` with the identity table in R5, including `allRemainingBookings` for recurring bookings. Refuse when a seat attendee's seat reference is missing; map errors to their codes; mark a seat cancellation as host-only (depends on T071, T072, T065)
- [ ] T074 [US3] Extend `BR/services/ReplyNoticeService.ts`, `packages/emails/templates/booking-reply-notice-email.ts`, `packages/emails/templates/booking-reply-finish-action-email.ts`, their components in `packages/emails/src/templates/` and `packages/i18n/locales/en/common.json`: the sender's own Cancel link when a fee applies, and the claimed attendee's own Cancel link (one per seat) sent to the address on file (FR-020, FR-023; depends on T068, T073)

**Checkpoint**: All P1 stories work. Do not switch the flag on for beta users before US7 is also done.

---

## Phase 6: User Story 4 - One conversation for a workshop session (Priority: P2)

**Goal**: One Conversation per time slot, with hidden attendees kept hidden everywhere.

**Independent Test**: Quickstart scenarios 10, 12 and 13 on two seated events, one with Show attendees on and one off.

### Tests for User Story 4

- [ ] T075 [P] [US4] Write `BR/services/seatedConversation.integration-test.ts`: 20 seats, messages from host and attendee, Show attendees on and off. Search every full email and the serialized page props for each name, address and seat link the viewer should not have (FR-030, SC-004)
- [ ] T076 [P] [US4] Write `packages/features/bookings/lib/handleSeats/test/seated-conversation-reschedule.integration-test.ts`: a session moved to a free slot, a session merged into an occupied one with and without an existing Conversation there, duplicate attendees whose old address still works as an alias, and a single attendee who moves and gets a new address (R4 cases 2 and 3)
- [ ] T077 [P] [US4] Extend `BR/services/ConversationQueryService.test.ts`: valid seat link, a seat link of another session, no link, a co-host, and a cancelled seat (FR-031)

### Implementation for User Story 4

- [ ] T078 [US4] Add merging to `BR/services/ConversationMoveService.ts` and call it from `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` before attendees are moved or deleted. Turn the array transaction there into an interactive one so that all of it succeeds or fails together. Keep folded addresses as aliases per data-model.md `BookingReplyAddress.isCurrent` (R4 case 2; depends on T076, T034)
- [ ] T079 [US4] In `BR/services/ConversationQueryService.ts`, build the view for a seat link only if the seat's `bookingId` equals this booking's id, else return `null`; pass the seat reference from `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` (depends on T077, T053)
- [ ] T080 [US4] In `BR/lib/buildBookingCard.ts`, list the other attendees when Show attendees is on and only the recipient when it is off (depends on T042)
- [ ] T081 [US4] In `packages/emails/src/templates/BookingReplyMessageEmail.tsx`, `apps/web/modules/bookings/components/BookingConversation.tsx` and `packages/i18n/locales/en/common.json`, add "An attendee" and the hidden-session explanation from contracts/email.md "Labels" (depends on T075, T080, T079)
- [ ] T082 [US4] Make `BR/services/ReplyRelayService.ts` resumable for hundreds of recipients: renew the processing lease between batches and continue only with pending deliveries after a restart. Cover it in `BR/services/ReplyRelayService.test.ts` with 300 recipients (depends on T046)

**Checkpoint**: Seated sessions share one Conversation and the leak checks pass.

---

## Phase 7: User Story 5 - Connect the operator's own mail setup (Priority: P2)

**Goal**: All four mail options work, and an admin can set one up and check it from one page.

**Independent Test**: Quickstart scenarios 16, 17 and 18 for each route, and the cleanup check.

### Tests for User Story 5

- [ ] T083 [P] [US5] Write `BR/inbound/adapters.test.ts` with request fixtures in `BR/inbound/__fixtures__/` built from the providers' documentation: valid, missing, wrong and unconfigured credentials, a changed body, times 14 and 16 minutes and 25 hours away, a late retry never seen before and one already accepted, each provider's "do not retry" status, and the same reply giving the same normalized email on every route (FR-044 to FR-047)
- [ ] T084 [P] [US5] Write `BR/services/BookingRepliesAdminService.test.ts`: no credential, token or message text in the output, at most 50 entries, and refusal counts by route (FR-043)
- [ ] T085 [P] [US5] Write `BR/services/BookingReplyCleanupService.integration-test.ts` for each row of "Retention" in data-model.md, including counters that are kept and Conversations that remain (FR-050)

### Implementation for User Story 5

- [ ] T086 [US5] Add the signed-time rules to `BR/inbound/handleInboundRequest.ts`: accept within 15 minutes, accept up to 24 hours only if never accepted, refuse everything else (R9; depends on T083, T037)
- [ ] T087 [P] [US5] Implement `BR/inbound/postmarkAdapter.ts` and `apps/web/app/api/booking-replies/inbound/postmark/route.ts`; a wrong credential answers 401, never 403 (R8; depends on T086, T048)
- [ ] T088 [P] [US5] Implement `BR/inbound/mailgunAdapter.ts` and `apps/web/app/api/booking-replies/inbound/mailgun-json/route.ts`, JSON mode only (R8; depends on T086, T048)
- [ ] T089 [P] [US5] Implement `BR/inbound/sendgridAdapter.ts` and `apps/web/app/api/booking-replies/inbound/sendgrid/route.ts`: verify the signature over the untouched bytes, then read the raw MIME field (R8; depends on T086, T048)
- [ ] T090 [US5] Implement `BR/services/BookingRepliesAdminService.ts` with its module and container, and add `viewer.admin.bookingReplies.getOverview` in `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts` and `getOverview.handler.ts`, registered in `packages/trpc/server/routers/viewer/admin/_router.ts` with `authedAdminProcedure` (depends on T084, T009, T014, T015)
- [ ] T091 [US5] Create `apps/web/modules/settings/admin/booking-replies-view.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/bookingReplies/page.tsx`, link it in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, and add strings to `packages/i18n/locales/en/common.json`: overview, last 50 emails, and setup steps for the four options, including SendGrid's security policy, Mailgun's `json` URL, Postfix with one recipient per delivery, and Vercel's request limit (R8, R18, FR-043, SC-008; depends on T090, T087, T088, T089)
- [ ] T092 [US5] Implement `BR/services/BookingReplyCleanupService.ts`, `apps/web/app/api/cron/booking-replies-cleanup/route.ts` (same key check as `calendar-subscriptions-cleanup`) and a daily entry in `apps/web/vercel.json`; also run one small batch from `BR/services/InboundReplyProcessor.ts` (depends on T085, T047)

**Checkpoint**: Each route accepts only authenticated mail, and switching providers loses no replies.

---

## Phase 8: User Story 6 - Replies from someone else, or without the reply address (Priority: P2)

**Goal**: Such replies still reach the host, clearly marked, and give nobody any rights.

**Independent Test**: Quickstart scenarios 5, 14 and 20.

### Tests for User Story 6

- [ ] T093 [P] [US6] Extend `BR/services/ReplyMatchingService.test.ts`: number in the subject, thread only, both, an invalid address together with a valid number, a stranger with a guessed number, a number that does not exist, and an attendee address on an inactive booking. Assert that the last four give the same result to the sender (FR-008 to FR-011, FR-036)
- [ ] T094 [P] [US6] Write `BR/services/hostOnlyReplies.integration-test.ts`: only the host receives and sees outside and unverified messages, the daily limit of 10 leaves room for verified senders, and "Finish the action" goes only to the address on file (FR-020, FR-027, FR-037)

### Implementation for User Story 6

- [ ] T095 [US6] Extend `BR/services/ReplyMatchingService.ts`: without a usable address, match by booking number, then by thread key; classify a participant as `UNVERIFIED` and refuse everyone else. Record data-model.md `InboundEmail.matchMethod` and data-model.md `InboundEmail.classification` (depends on T093, T039)
- [ ] T096 [US6] Add the host-only variant to `packages/emails/templates/booking-reply-message-email.ts`, `packages/emails/src/templates/BookingReplyMessageEmail.tsx` and `packages/i18n/locales/en/common.json` ("not on this booking" with the sender's address, "sender not verified", and how to post from the panel when the sender claims to be the host), and relay these messages in `BR/services/ReplyRelayService.ts` under the `relay-untrusted` limit (depends on T094, T046)
- [ ] T097 [US6] In `BR/services/ReplyCommandService.ts`, answer a command from an unverified sender with "Finish the action" instead of the short notice, when the claimed participant could use that command, with the code `CONFIRMATION_LINK_SENT` (contracts/email.md; depends on T095, T074)

**Checkpoint**: No reply from a person on the booking is lost, and booking numbers cannot be used to reach hosts.

---

## Phase 9: User Story 7 - Hosts and event types can turn replies off (Priority: P3)

**Goal**: Hosts control Booking Replies in general and for each event type.

**Independent Test**: The settings part of quickstart scenario 18.

### Tests for User Story 7

- [ ] T098 [P] [US7] Write `apps/web/playwright/booking-replies-settings.e2e.ts`: both toggles keep their value, and the event type toggle is disabled with an explanation when a custom reply-to address is set or the host setting is off (FR-039, FR-041)
- [ ] T099 [P] [US7] Write `BR/services/repliesTurnedOff.integration-test.ts`: with each setting off, new emails equal today's, and a reply to an older email gets only the generic notice and saves nothing (FR-036, FR-040)

### Implementation for User Story 7

- [ ] T100 [US7] Add optional `bookingRepliesEnabled` to `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts`, `updateProfile.handler.ts` and `get.handler.ts` in the same folder, and the toggle to `apps/web/modules/settings/my-account/general-view.tsx`, with strings in `packages/i18n/locales/en/common.json` (depends on T004)
- [ ] T101 [US7] Carry `bookingRepliesEnabled` through the event type files that list `customReplyToEmail` by hand: `packages/features/eventtypes/repositories/eventTypeRepository.ts`, `packages/features/eventtypes/lib/types.ts`, `packages/features/eventtypes/lib/defaultEvents.ts`, `packages/lib/server/eventTypeSelect.ts`, `packages/prisma/zod-utils.ts`, `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts`, `packages/trpc/server/routers/viewer/eventTypes/types.ts` and `packages/trpc/server/routers/viewer/eventTypes/heavy/duplicate.handler.ts`. Extend `duplicate.handler.test.ts` and `update.handler.test.ts` in that last folder (depends on T004)
- [ ] T102 [US7] Add the **Booking Replies** toggle, locked for managed event types like the setting beside it, to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, with strings in `packages/i18n/locales/en/common.json` (depends on T098, T101, T100)

**Checkpoint**: Hosts can opt out. Together with the P1 stories this allows a beta.

---

## Phase 10: User Story 8 - Write from the Conversation panel (Priority: P3)

**Goal**: The host writes from the panel, with the same result as an email reply.

**Independent Test**: Post from the panel and compare the emails with those for a host reply; then try as another user.

### Tests for User Story 8

- [ ] T103 [P] [US8] Write `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.test.ts`: owner only, inactive booking refused, text limits, rate limit, repeated request id, a request id from another Conversation refused, and "CANCEL" posted as plain text (FR-032)

### Implementation for User Story 8

- [ ] T104 [US8] Add panel posts to `BR/services/ConversationService.ts` and its test, idempotent per data-model.md `BookingMessage.clientRequestId`, using the same relay and limits as a host reply (depends on T040, T046)
- [ ] T105 [US8] Add `viewer.bookings.sendConversationMessage` in `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.schema.ts`, `sendConversationMessage.handler.ts` and `_router.tsx` in the same folder, with `checkRateLimitAndThrowError` (contracts/trpc-and-ui.md; depends on T103, T104)
- [ ] T106 [US8] Add the message box to `apps/web/modules/bookings/components/BookingConversation.tsx` and `apps/web/modules/bookings/hooks/useBookingConversation.ts`, keeping one request id until a send succeeds, with strings in `packages/i18n/locales/en/common.json` and a case in `apps/web/playwright/booking-replies.e2e.ts` (depends on T105, T052)

**Checkpoint**: All stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T107 [P] Count the FR-052 figures under the `metric` scope of data-model.md `BookingReplyCounter.scope` in `BR/services/BookingReplyMetricsService.ts`, called from the processor, relay and command services. Also count all confirmations and cancellations in `packages/features/bookings/services/BookingConfirmationService.ts` and `packages/features/bookings/lib/handleCancelBooking.ts` as the totals for the shares; do this only while a reply domain is set, and never let a counting error affect the booking
- [ ] T108 [P] Write the operator guide `BR/README.md`: setup of the four options, migration between providers, rotating credentials, limits, retention, and SQL for the FR-052 figures
- [ ] T109 [P] Write `BR/logging.test.ts`: capture all log output during success, refusal and failure runs, and assert that it contains no message text, token, full reply address or credential (FR-048, FR-050)
- [ ] T110 Review the finished code against the six rules in plan.md "Rules that must not be weakened" and the forgery set in "Testing focus"; add any missing case to `BR/services/ReplyCommandService.test.ts`
- [ ] T111 Run `yarn type-check:ci --force`, `yarn biome check .` and the unit and integration tests of `packages/features/booking-replies`, `packages/features/bookings`, `packages/features/booking-audit` and `packages/emails`; fix what they report
- [ ] T112 Run all scenarios in `specs/001-booking-replies/quickstart.md`, including the cleanup check, and fix what fails
- [ ] T113 **Needs a person with provider accounts**: do the "Provider check, before beta" in `specs/001-booking-replies/quickstart.md`, and replace the fixtures in `BR/inbound/__fixtures__/` with sanitized real deliveries. Until then the three provider routes are not proven (R8)

---

## Dependencies & Execution Order

### Phases

```text
Setup ─> Foundational ─> US1 ─> US2 ─> US3 ─> last task of US6
                          │      ▲
                          │      └── confirm refactor (can start at any time)
                          ├─> US4
                          ├─> US5
                          ├─> US6 (all but its last task)
                          ├─> US7
                          └─> US8

All chosen stories ─> Polish
```

- **US1** needs only Setup and Foundational.
- **US2** needs US1, because a command arrives through its pipeline.
- **US3** needs the command framework of US2 (T061 to T065) and its "Finish the action" email (T068). It does not need confirm or decline to work.
- **US4, US5 and US8** need only US1. **US7** needs only the schema, plus US1 to have a visible effect.
- **US6** needs US1; T097 also needs US3.
- Within a phase, ids follow a workable order. No task depends on a later id.

### Within each story

Tests first, then repositories and pure code, services, routes and procedures, and finally screens. Tasks that change `packages/i18n/locales/en/common.json` are never parallel to each other.

### Delivery as pull requests

The plan's 15 slices stay the unit of delivery, each under 500 lines and 10 code files. Split a slice further when it would exceed that; the splits below are expected.

| Plan PR | Tasks |
|---|---|
| 1 | T056, T057, T058 |
| 2 | T001, T002, T004–T008; then T009–T011; then T012–T017, T020 |
| 3 | T021, T030 |
| 4 | T022, T031, T032, T033 |
| 5 | T026, T034; then T076, T078 |
| 6 | T003, T023, T035 |
| 7 | T024, T025, T036, T037, T038 |
| 8 | T018, T019, T039, T040; then T093, T095 |
| 9 | T041–T046 with T028; T027, T047, T048, T049; then T094, T096; then T075, T080, T081, T082 |
| 10 | T029, T050–T055; then T077, T079; then US8 |
| 11 | 11a: T059, T061–T065. 11b: US3 |
| 12 | T060, T066–T069; T097 after 11b |
| 13 | T083, T086–T089 |
| 14 | T098, T099, T100; then T101, T102 |
| 15 | T084, T090, T091; then T085, T092, T107, T108, T109 |

---

## Parallel Examples

**Foundational**, after T007: T012, T013, T014, T015 and T016 together.

**User Story 1**: all tests (T021 to T029) together. Then three tracks: outgoing (T030 to T034), receiving (T035, T036, T038), and T041 with T042.

**User Story 2**: the refactor (T056 to T058) during US1; then T059 with T060.

**User Story 3**: T070 with T071.

**User Story 4**: T075, T076 and T077; then T078, T079, T080 and T082 touch different files.

**User Story 5**: T083, T084 and T085; then the three providers T087, T088 and T089.

**User Story 6**: T093 with T094; then T095 with T096.

**User Story 7**: T098 with T099; then T100 with T101.

**User Story 8**: T103 while T104 is being built.

**Across stories**, once US1 is done: US2, US4, US5, US7 and US8 can go to different people.

---

## Implementation Strategy

### MVP first

1. Finish Setup and Foundational, then User Story 1.
2. Stop and check Story 1 with quickstart scenarios 1, 2, 11, 15 and 21 on a test instance with its own mail server.
3. This is a demo, not a beta: commands are not carried out and hosts cannot opt out yet.

### Then, in order

1. **US2 and US3** complete the P1 stories.
2. **US7** comes before its priority suggests, because the plan forbids a beta without the opt-out.
3. **US6 and US4** before design partners with forwarded mail or workshops join.
4. **US5** before operators who use Postmark, Mailgun or SendGrid join.
5. **US8 and Polish** before GA.

---

## Notes

### Approvals still needed

The plan lists three "ask first" items: new dependencies (T003), schema changes (T004 to T008) and changes across several packages. They do not block writing the code, but a maintainer must approve them before those PRs merge. Name them in the PR descriptions.

### Decisions made while writing these tasks

Nobody was available to ask, so these need a reviewer's eye:

1. **The visibility policy is foundational**, although hidden attendees belong to US4. This way no earlier story can leak a name.
2. **US1 fails closed** where a later story adds the full behaviour: seated booking pages show nothing to non-owners, and outside messages are not emailed.
3. **The command framework and audit entry are built in US2**, not in the plan's PR 11 together with CANCEL, because US2 comes first. PR 11 is therefore split, and the merge order is 11a, 12, 11b.
4. **New tests come before the confirm refactor** (T056). The plan relies on existing confirm tests, but `confirm.handler.test.ts` is skipped in this repository.
5. **A failed refund on DECLINE returns the booking to waiting.** Research R6 describes the way back only for CONFIRM. This matches the Decline button, where a failed refund also leaves the booking waiting.
6. **The fee option is not part of the public cancel schema**, so API callers cannot set it.
7. **All confirmations and cancellations are counted** while a reply domain is set (T107), since the shares in FR-052 and SC-006 need totals.
