---

description: "Implementation task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/inbound-email.md`, `quickstart.md`

**Tests**: No test-authoring tasks are included because the feature specification does not explicitly request tests. Each story has an independent verification criterion below.

**Organization**: Tasks are grouped by the four user stories in `spec.md`, in priority order. Shared database and configuration prerequisites are in the Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits a different file and has no incomplete-task dependency.
- **[Story]**: Maps a task to a user story in `spec.md`.
- Every task names its implementation file path.

## Path Conventions

This is a Yarn/Turbo TypeScript monorepo. Paths below are repository-relative and follow the project structure in `plan.md`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the selected MIME parser dependency and expose server-only inbound configuration independently from outgoing mail.

- [ ] T001 [P] Add `postal-mime` at version 4.0.8 or later to `packages/features/package.json` for bounded RFC822 parsing.
- [ ] T002 [P] Add validated server-only `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_INBOUND_METHOD`, and `BOOKING_REPLIES_INBOUND_WEBHOOK_SECRET` settings to `packages/lib/serverConfig.ts`, keeping them separate from `EMAIL_SERVER` and `EMAIL_FROM`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create persistence and shared feature availability rules used by inbound processing, conversation views, and operations.

- [ ] T003 Add the Booking Replies Prisma models and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261221000000_booking_replies/migration.sql`. Use `specs/001-booking-replies/data-model.md` as the canonical definition for every field: `BookingReplyConversation.id`, `BookingReplyConversation.bookingId`, `BookingReplyConversation.replyTokenHash`, `BookingReplyConversation.createdAt`, `BookingReplyConversation.disabledAt`, `BookingReplyConversation.lastMessageAt`; `BookingReplyMessage.id`, `BookingReplyMessage.conversationId`, `BookingReplyMessage.senderEmail`, `BookingReplyMessage.senderName`, `BookingReplyMessage.senderRole`, `BookingReplyMessage.source`, `BookingReplyMessage.body`, `BookingReplyMessage.omittedAttachmentCount`, `BookingReplyMessage.relayStatus`, `BookingReplyMessage.command`, `BookingReplyMessage.commandOutcome`, `BookingReplyMessage.createdAt`, `BookingReplyMessage.inboundReceiptHash`; `BookingReplyDailyRelayCounter.conversationId`, `BookingReplyDailyRelayCounter.utcDate`, `BookingReplyDailyRelayCounter.reservedCount`; `BookingReplyDelivery.id`, `BookingReplyDelivery.idempotencyKey`, `BookingReplyDelivery.conversationMessageId`, `BookingReplyDelivery.recipientAddress`, `BookingReplyDelivery.deliveryType`, `BookingReplyDelivery.status`, `BookingReplyDelivery.attemptCount`, `BookingReplyDelivery.lastFailureCode`, `BookingReplyDelivery.createdAt`, `BookingReplyDelivery.sentAt`; `BookingReplyEmailReference.id`, `BookingReplyEmailReference.conversationId`, `BookingReplyEmailReference.messageId`, `BookingReplyEmailReference.createdAt`; `BookingReplyInboundReceipt.id`, `BookingReplyInboundReceipt.receiptHash`, `BookingReplyInboundReceipt.receivedAt`, `BookingReplyInboundReceipt.outcome`; `BookingReplyInboundLog.id`, `BookingReplyInboundLog.receiptHash`, `BookingReplyInboundLog.senderAddress`, `BookingReplyInboundLog.recipientAddress`, `BookingReplyInboundLog.subject`, `BookingReplyInboundLog.authenticationResults`, `BookingReplyInboundLog.status`, `BookingReplyInboundLog.bookingUid`, `BookingReplyInboundLog.failureCode`, `BookingReplyInboundLog.failureDetail`, `BookingReplyInboundLog.createdAt`; `User.bookingRepliesEnabled`; and `EventType.bookingRepliesEnabled`. Preserve the specified uniqueness, indexes, relations, defaults, nullability, enums, and deletion behavior.
- [ ] T004 [P] Implement bounded Prisma repositories with explicit `select` projections for conversations, messages, routing references, idempotency receipts, delivery rows, and inbound status records in `packages/features/booking-replies/repositories/BookingReplyRepository.ts`.
- [ ] T005 [P] Implement effective instance, host, and event-type availability resolution in `packages/features/booking-replies/services/BookingReplySettingsService.ts`; require valid inbound configuration, apply event-type inheritance, and preserve the host-level opt-in gate.

**Checkpoint**: Persistence, safe configuration access, and feature availability rules are ready for story implementation.

---

## Phase 3: User Story 1 - Reply to a booking email (Priority: P1) 🎯 MVP

**Goal**: Accept ordinary replies into one booking conversation and relay eligible messages without leaking content or repeating delivery effects.

**Independent Test**: Send ordinary text to an enabled booking's reply address and verify a single plain-text conversation entry and one relay to each intended recipient except the sender. Verify outside senders reach only the host, fallback routing works, duplicate delivery has no repeated effects, and an over-limit message is not partially delivered.

### Implementation for User Story 1

- [ ] T006 [P] [US1] Add stable per-booking Reply-To generation and booking UID subject behavior to `packages/emails/email-manager.ts` and `packages/emails/templates/attendee-scheduled-email.ts`; create the conversation lazily on an eligible send and reuse its token-derived address across booking emails.
- [ ] T007 [P] [US1] Implement bounded MIME parsing, readable HTML-to-text conversion, quote removal, attachment counting without retaining bytes, and whole-message 10,000-character validation in `packages/features/booking-replies/lib/parseInboundReply.ts`.
- [ ] T008 [US1] Implement the `POST /api/email/booking-replies/v1/inbound` boundary in `apps/web/app/api/email/booking-replies/v1/inbound/route.ts`; validate the v1 envelope, request and decoded MIME limits, timestamp window, HMAC-SHA256 signature with constant-time comparison, and configured adapter before parsing.
- [ ] T009 [US1] Implement inbound routing and atomic receipt claiming in `packages/features/booking-replies/services/InboundBookingReplyService.ts`; match token hash, booking UID subject, then exact known `In-Reply-To`/`References`, normalize sender identity, ignore automatic replies and bounces, and ensure duplicate receipts cannot repeat effects.
- [ ] T010 [US1] Persist accepted ordinary messages and body-free inbound status records in `packages/features/booking-replies/repositories/BookingReplyRepository.ts`; record routing outcome and safe diagnostics while keeping bodies only in conversation messages.
- [ ] T011 [US1] Implement recipient selection, outside-sender host-only delivery, sender exclusion, attachment-count notices, UTC daily quota reservation, and idempotent delivery intents in `packages/features/booking-replies/services/BookingReplyDeliveryService.ts`.
- [ ] T012 [US1] Implement retryable delivery-intent dispatch and fixed unavailable/oversize notices without copying message bodies into delivery rows in `packages/features/booking-replies/services/BookingReplyDeliveryWorker.ts` and `packages/features/tasker/tasks/bookingReplies.ts`.

**Checkpoint**: An enabled booking accepts, stores, and relays ordinary replies under the routing, privacy, idempotency, and quota rules.

---

## Phase 4: User Story 2 - Manage a booking by replying (Priority: P1)

**Goal**: Apply authorized `CANCEL`, `CONFIRM`, and `DECLINE` commands through existing booking lifecycle behavior and report safe outcomes.

**Independent Test**: On a pending request, send host `CONFIRM` and `DECLINE` replies in separate cases and verify the established booking outcomes, notifications, and sender-address history. Send an authorized cancellation with a reason, then verify unauthorized commands become ordinary messages and incompatible states receive an explanatory notice without changing the booking.

### Implementation for User Story 2

- [ ] T013 [P] [US2] Implement exact first-word, case-insensitive command parsing and sender-role permission resolution in `packages/features/booking-replies/lib/parseBookingReplyCommand.ts`.
- [ ] T014 [US2] Implement command orchestration in `packages/features/booking-replies/services/BookingReplyCommandService.ts`; call the established cancellation and confirmation lifecycle services, permit `CONFIRM`/`DECLINE` only for a verified host on a pending request, and treat unauthorized commands as ordinary messages.
- [ ] T015 [P] [US2] Extend booking audit actor/source handling so each successful email command records the exact sender address even when optional organization audit views are disabled in `packages/features/booking-audit/lib/types/actionSource.ts` and `packages/features/booking-audit/lib/service/ActorStrategies.ts`.
- [ ] T016 [US2] Connect command results to inbound processing and persist successful command metadata with the conversation message in `packages/features/booking-replies/services/InboundBookingReplyService.ts` and `packages/features/booking-replies/repositories/BookingReplyRepository.ts`.
- [ ] T017 [US2] Add idempotent command-result and incompatible-state notices, including working confirm/decline actions for a request still awaiting confirmation, in `packages/features/booking-replies/services/BookingReplyDeliveryService.ts`.

**Checkpoint**: Authorized commands use normal booking side effects; unauthorized or unavailable commands never alter booking state.

---

## Phase 5: User Story 3 - Keep a shared booking conversation (Priority: P1)

**Goal**: Let hosts and people already authorized for the booking page read the shared conversation, and let hosts send messages from booking details.

**Independent Test**: Send a host message from booking details and verify it appears in the host and participant conversation and is relayed under the same recipient rules. Open a public booking page for a seated booking and verify seats share one conversation while hidden attendee details remain hidden.

### Implementation for User Story 3

- [ ] T018 [P] [US3] Add authenticated host conversation read/send procedures with booking ownership checks in `packages/trpc/server/routers/viewer/bookings/bookingReplies.ts` and register them in `packages/trpc/server/routers/viewer/bookings/_router.tsx`.
- [ ] T019 [P] [US3] Extend the existing public booking page data loader to resolve the conversation only through its current booking UID/seat access path and apply existing attendee visibility rules in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`.
- [ ] T020 [P] [US3] Build the shared conversation timeline and host composer using existing Cal.diy UI components in `apps/web/modules/booking-replies/components/BookingConversation.tsx` and `apps/web/modules/booking-replies/components/BookingConversationComposer.tsx`.
- [ ] T021 [US3] Integrate the conversation and host composer into booking details in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`; submit host messages through the shared delivery service with the same sender exclusion and visibility rules as email replies.
- [ ] T022 [US3] Render the shared conversation in the attendee booking page without adding a new public lookup path in `apps/web/modules/bookings/views/BookingConversationView.tsx` and `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`.
- [ ] T023 [US3] Add translated conversation, sender, attachment-count, and composer labels to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Host and participant views show the same booking conversation while preserving current booking access and attendee privacy.

---

## Phase 6: User Story 4 - Set up and manage Booking Replies (Priority: P2)

**Goal**: Give operators setup guidance and delivery status, and let hosts control global and event-type availability when instance inbound configuration is valid.

**Independent Test**: Configure one supported hosted or self-hosted inbound method, enable a host and event type, verify a generated reply address can receive a test message, inspect the newest 50 body-free delivery statuses, then disable replies and verify an older address returns only the generic unavailable notice.

### Implementation for User Story 4

- [ ] T024 [US4] Add host-level and event-type Booking Replies setting procedures with validation against instance configuration in `packages/trpc/server/routers/viewer/bookings/bookingReplies.ts` and `packages/features/booking-replies/services/BookingReplySettingsService.ts`.
- [ ] T025 [US4] Add host and event-type enable/disable controls that reflect instance availability and host-level gating in `apps/web/modules/booking-replies/components/BookingRepliesSettings.tsx`; mount the host control in `apps/web/modules/settings/my-account/general-view.tsx` and the event-type control in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`.
- [ ] T026 [P] [US4] Implement an administrator-only status query returning the configured inbound method/domain and 50 newest body-free inbound statuses in `packages/trpc/server/routers/viewer/admin/bookingReplies.ts`.
- [ ] T027 [US4] Build the admin Booking Replies page with separate hosted-provider and self-hosted mail-server guidance, safe configuration display, and recent delivery statuses in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`.
- [ ] T028 [P] [US4] Preserve disabled conversation token mappings and route disabled or unknown addresses to one generic idempotent unavailable notice in `packages/features/booking-replies/services/InboundBookingReplyService.ts` and `packages/features/booking-replies/services/BookingReplyDeliveryService.ts`.
- [ ] T029 [US4] Register scheduled deletion of inbound diagnostic and delivery status records older than 30 days while retaining body-free receipt hashes in `packages/features/tasker/tasks/bookingReplies.ts` and `packages/features/tasker/tasks/index.ts`.
- [ ] T030 [US4] Add translated setting labels, setup instructions, status labels, and safe error copy to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Operators can configure and inspect inbound delivery safely; host and event-type switches follow effective availability rules.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Keep cross-cutting security and operations behavior aligned across all four stories.

- [ ] T031 Review inbound request handling and diagnostics in `apps/web/app/api/email/booking-replies/v1/inbound/route.ts` and `packages/features/booking-replies/services/InboundBookingReplyService.ts` to ensure raw MIME, bodies, attachment bytes, unredacted headers, and signing secrets never reach application logs or admin responses.
- [ ] T032 Document the configured request and decoded-MIME size limits and supported inbound setup steps in `specs/001-booking-replies/quickstart.md` so they match the limits enforced by `apps/web/app/api/email/booking-replies/v1/inbound/route.ts` and the guidance shown by the admin page.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 are independent and can start immediately.
- **Foundational (Phase 2)**: Starts after Setup; T003 blocks all stories. T004 and T005 depend on T003 and can proceed in parallel.
- **User Stories (Phases 3–6)**: All depend on Foundational completion.
- **Polish (Phase 7)**: Depends on the story implementations being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; establishes inbound routing, message persistence, and delivery used by other stories.
- **User Story 2 (P1)**: Starts after Phase 2; command handling integrates with the inbound pipeline from US1, so complete T009–T012 before T016.
- **User Story 3 (P1)**: Starts after Phase 2; reads messages created by US1 and shares its delivery service for host sends. T021 depends on T011; the read-only page and timeline tasks can proceed independently after T004.
- **User Story 4 (P2)**: Starts after Phase 2; controls use T005 and inbound status uses T009/T010. T024 follows T018 because both extend the same host bookings router. Disabling behavior in T028 integrates with US1 routing.

### Within Each User Story

- For US1, T006 and T007 can proceed independently; T008 precedes inbound service processing (T009), which precedes persistence and delivery integration (T010–T012).
- For US2, T013 can proceed independently; T014/T015 precede orchestration in T016, followed by notices in T017.
- For US3, T018, T019, and T020 can proceed in parallel after Phase 2; integrations T021 and T022 depend on their endpoints/components and US1 message services as applicable; T023 follows the UI copy inventory.
- For US4, T026 can proceed after Phase 2; T024 follows T018, T025 follows T024, T027 follows T026, and T030 follows the UI copy inventory. T028 depends on US1 routing and delivery; T029 depends on the inbound diagnostic and delivery records.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- After T003, T004 and T005 can be implemented in parallel if the schema is stable.
- In US1, T006 and T007 can run in parallel; UI and email template files are separate from parser files.
- In US3, the protected host endpoint, public page loader, and conversation components can be developed in parallel before integration.
- In US4, T026 and T028 can proceed in parallel after US1 routing is complete; the settings UI follows T024, and the admin page follows T026.

---

## Parallel Example: User Story 1

```text
Task: "Add stable per-booking Reply-To generation and booking UID subject behavior in packages/emails/email-manager.ts and packages/emails/templates/attendee-scheduled-email.ts"
Task: "Implement bounded MIME parsing and reply extraction in packages/features/booking-replies/lib/parseInboundReply.ts"
```

## Parallel Example: User Story 3

```text
Task: "Add authenticated host conversation procedures in packages/trpc/server/routers/viewer/bookings/bookingReplies.ts"
Task: "Extend the public booking page data loader in apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx"
Task: "Build the conversation timeline and composer in apps/web/modules/booking-replies/components/"
```

## Parallel Example: User Story 2

```text
Task: "Implement exact command parsing and sender-role permission resolution in packages/features/booking-replies/lib/parseBookingReplyCommand.ts"
Task: "Extend email command actor/source handling in packages/features/booking-audit/lib/types/actionSource.ts and packages/features/booking-audit/lib/service/ActorStrategies.ts"
```

## Parallel Example: User Story 4

```text
# After User Story 1 routing and delivery are complete:
Task: "Implement the administrator-only status query in packages/trpc/server/routers/viewer/admin/bookingReplies.ts"
Task: "Preserve disabled reply mappings and send the generic unavailable notice in packages/features/booking-replies/services/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete Phase 3, User Story 1, to make booking email replies route into the conversation and relay to intended recipients.
3. Verify the US1 independent test criteria before expanding scope.

### Incremental Delivery

1. Complete shared schema, configuration, and repository foundations.
2. Deliver US1 ordinary replies as the first value increment.
3. Add US2 email commands using the same authenticated inbound processing path.
4. Add US3 host and participant conversation views.
5. Add US4 operator setup/status tools and host/event-type controls.
6. Complete the cross-cutting security and operator documentation tasks.

### Parallel Team Strategy

1. Complete Phase 1 and stabilize the Phase 2 schema/repository contracts.
2. After Phase 2, assign US1 inbound processing, US3 read views, and the US4 admin status surface to separate contributors where their files do not overlap.
3. Implement US2 command integration after the inbound service interfaces from US1 are stable; finish US4 host-setting procedures after the shared host router task in US3.

