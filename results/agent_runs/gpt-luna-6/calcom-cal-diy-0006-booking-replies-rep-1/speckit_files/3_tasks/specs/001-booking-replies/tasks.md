---
description: "Task list for implementing Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: `plan.md`, `spec.md`; also use `research.md`, `data-model.md`, `contracts/`, and `quickstart.md` as implementation references.

**Tests**: The specification defines independent validation criteria but does not explicitly request test-writing tasks, so this task list contains no test tasks. Validate each story against its Independent Test below and the scenarios in `quickstart.md`.

**Organization**: Tasks are grouped by user story. The shared schema and normalized provider boundary are foundational; matching is implemented before message presentation and relay because accepted inbound mail relies on safe booking resolution.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature module's shared types before implementing the provider and persistence layers.

- [ ] T001 Define normalized inbound-email, sender-role, command, and processing-status types in `packages/features/booking-replies/lib/types.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the persistence primitives required by every user story.

- [ ] T002 Add reply-address, conversation-message, and outbound-thread-reference Prisma models in `packages/prisma/schema.prisma`, following `specs/001-booking-replies/data-model.md` for `BookingReplyAddress.id`, `BookingReplyAddress.bookingUid`, `BookingReplyAddress.token`, `BookingReplyAddress.createdAt`, `ConversationMessage.id`, `ConversationMessage.bookingUid`, `ConversationMessage.senderEmail`, `ConversationMessage.senderName`, `ConversationMessage.senderRole`, `ConversationMessage.body`, `ConversationMessage.source`, `ConversationMessage.provider`, `ConversationMessage.providerMessageId`, `ConversationMessage.command`, `ConversationMessage.commandOutcome`, `ConversationMessage.attachmentCount`, `ConversationMessage.createdAt`, `BookingReplyThreadReference.id`, `BookingReplyThreadReference.bookingUid`, `BookingReplyThreadReference.messageId`, and `BookingReplyThreadReference.createdAt`.
- [ ] T003 Add body-free inbound email and daily relay counter Prisma models in `packages/prisma/schema.prisma`, following `specs/001-booking-replies/data-model.md` for `InboundEmailRecord.id`, `InboundEmailRecord.provider`, `InboundEmailRecord.providerMessageId`, `InboundEmailRecord.senderAddress`, `InboundEmailRecord.destinationAddress`, `InboundEmailRecord.subject`, `InboundEmailRecord.receivedAt`, `InboundEmailRecord.status`, `InboundEmailRecord.bookingUid`, `InboundEmailRecord.errorSummary`, `InboundEmailRecord.createdAt`, `BookingDailyRelayCounter.bookingUid`, `BookingDailyRelayCounter.utcDate`, `BookingDailyRelayCounter.relayedCount`, and `BookingDailyRelayCounter.updatedAt`.
- [ ] T004 Add the host and event-type reply settings to `packages/prisma/schema.prisma`, following `specs/001-booking-replies/data-model.md` for `User.bookingRepliesEnabled` and `EventType.bookingRepliesEnabled`.
- [ ] T005 Create the Prisma migration for the Booking Replies models, indexes, uniqueness rules, relations, and settings in `packages/prisma/migrations/` and regenerate Prisma client types.
- [ ] T006 Implement select-based persistence methods for reply addresses, conversation messages, thread references, inbound records, settings, and atomic daily relay reservations in `packages/features/booking-replies/repositories/BookingRepliesRepository.ts`.
- [ ] T007 Implement the shared accepted-message persistence and sender-role attribution path used by inbound email in `packages/features/booking-replies/services/ConversationMessageService.ts`.
- [ ] T008 Implement effective reply availability from inbound configuration, host setting, and nullable event override in `packages/features/booking-replies/services/BookingRepliesSettingsService.ts`.

**Checkpoint**: The schema and repository layer support idempotent inbound processing and the shared conversation; story work can begin.

---

## Phase 3: User Story 3 - Find a reply on the correct booking (Priority: P1)

**Goal**: Authenticate supported inbound providers and resolve replies only when their booking can be identified safely.

**Independent Test**: Submit messages with a valid reply token, a booking UID in the subject, and a known thread reference; verify each resolves to the intended booking. Submit conflicting, ambiguous, and unmatchable messages and verify none is attached to an unrelated booking.

### Implementation for User Story 3

- [ ] T009 [P] [US3] Implement the Postmark adapter and request authentication using server-only configuration in `packages/features/booking-replies/lib/providers/PostmarkAdapter.ts`.
- [ ] T010 [P] [US3] Implement the Mailgun adapter and raw-request signature validation using server-only configuration in `packages/features/booking-replies/lib/providers/MailgunAdapter.ts`.
- [ ] T011 [P] [US3] Implement the SendGrid adapter and request validation using server-only configuration in `packages/features/booking-replies/lib/providers/SendGridAdapter.ts`.
- [ ] T012 [P] [US3] Implement the normalized custom-forwarder adapter with constant-time shared-secret validation in `packages/features/booking-replies/lib/providers/CustomAdapter.ts`.
- [ ] T013 [US3] Implement ordered token, subject UID, and known-thread-reference matching with conflict and ambiguity rejection in `packages/features/booking-replies/services/BookingReplyMatcher.ts`.
- [ ] T014 [US3] Implement reply-body extraction, quoted-history removal, HTML-to-text conversion, attachment counting, 10,000-character truncation, and automatic/bounce filtering in `packages/features/booking-replies/lib/parseInboundEmail.ts`.
- [ ] T015 [US3] Implement inbound receipt idempotency, body-free status persistence, safe matching, unavailable-address handling, and durable message-ID handoff in `packages/features/booking-replies/services/InboundEmailService.ts`.
- [ ] T016 [US3] Add `POST /api/webhooks/booking-replies/{provider}` to authenticate and normalize each provider request before calling `InboundEmailService` in `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts`.

**Checkpoint**: Provider retries are idempotent, authenticated payloads follow the required matching order, and unsafe or disabled addresses do not create booking messages or actions.

---

## Phase 4: User Story 1 - Continue a booking conversation by email (Priority: P1)

**Goal**: Show ordinary email replies and host-authored messages in the booking conversation, then relay them to permitted recipients.

**Independent Test**: Reply to a booking email and send a message from the host Conversation; verify both appear for authorized booking viewers and are individually relayed to permitted recipients except the sender. Verify outside senders reach only the host and seated bookings use the shared time-slot conversation.

### Implementation for User Story 1

- [ ] T017 [US1] Complete `ConversationMessageService` with host-authored message creation, visibility-aware recipient selection, and booking-scoped relay reservation in `packages/features/booking-replies/services/ConversationMessageService.ts`.
- [ ] T018 [US1] Implement asynchronous relay delivery by persisted conversation-message ID through the existing tasker pattern in `packages/features/booking-replies/services/ConversationRelayTasker.ts`.
- [ ] T019 [P] [US1] Create the booking conversation relay email template with booking summary, reply path, attachment notice, and visibility-aware participant details in `packages/emails/templates/booking-conversation-message-email.ts`.
- [ ] T020 [US1] Create or retrieve one stable opaque reply token per booking, add the reply address and booking UID subject to booking emails, and persist outbound Message-ID thread references in `packages/emails/email-manager.ts`.
- [ ] T021 [US1] Add host-authorized conversation read and host-message procedures with existing booking access checks in `packages/trpc/server/routers/viewer/bookings/conversation.ts`.
- [ ] T022 [US1] Integrate conversation data and message submission into the host booking details UI in `apps/web/modules/bookings/components/BookingConversation.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`.
- [ ] T023 [US1] Load authorized conversation messages on the participant booking page without broadening existing UID, seat-reference, or session access in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and `apps/web/modules/bookings/views/bookings-single-view.tsx`.
- [ ] T024 [US1] Add translated labels, empty states, sender details, and attachment notices for the Conversation UI in `packages/i18n/locales/en/common.json`.

**Checkpoint**: Accepted ordinary replies and host-authored messages are visible under existing booking permissions and relayed using the same recipient and visibility rules.

---

## Phase 5: User Story 2 - Complete booking actions by replying (Priority: P1)

**Goal**: Execute authorized CANCEL, CONFIRM, and DECLINE email commands through existing booking lifecycle behavior and record their outcomes.

**Independent Test**: Send each supported command from an authorized role for a compatible booking; verify booking state, actor/audit context, and normal follow-up communications. Verify unauthorized commands remain messages and incompatible commands produce an explanatory reply with working controls when confirmation is pending.

### Implementation for User Story 2

- [ ] T025 [US2] Parse exact first-word command syntax and optional cancellation/decline reasons in `packages/features/booking-replies/lib/parseBookingReplyCommand.ts`.
- [ ] T026 [US2] Implement role authorization and delegate CANCEL, CONFIRM, and DECLINE to shared booking lifecycle services, passing a seat attendee's reference UID for seat-specific cancellation, while recording command outcomes in `packages/features/booking-replies/services/BookingReplyCommandService.ts`.
- [ ] T027 [US2] Add actionable command failure responses with booking summary and pending-booking Confirm/Decline controls in `packages/features/booking-replies/services/BookingReplyCommandResponseService.ts`.
- [ ] T028 [US2] Connect durable inbound message handoff to command execution and relay the recorded result through `packages/features/booking-replies/services/ConversationRelayTasker.ts`.

**Checkpoint**: Only permitted senders can change booking state, and all command outcomes use existing lifecycle effects and are recorded in the conversation/audit trail.

---

## Phase 6: User Story 4 - Control and understand booking replies (Priority: P2)

**Goal**: Let hosts manage global and event-level availability and let administrators inspect effective provider setup and recent body-free outcomes.

**Independent Test**: Toggle host and event-type settings, verify inheritance and explicit overrides, and verify no address is advertised without inbound configuration. As an administrator, inspect provider/domain guidance and confirm at most 50 recent statuses appear without message bodies or reply tokens.

### Implementation for User Story 4

- [ ] T029 [US4] Add host and event-type setting read/update procedures using existing account and event-type permissions in `packages/trpc/server/routers/viewer/bookings/bookingRepliesSettings.ts`.
- [ ] T030 [US4] Add host-only global setting read/update actions in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/general/actions.ts` and expose the control in `apps/web/modules/settings/my-account/general-view.tsx`.
- [ ] T031 [US4] Add event-type reply override read/update behavior using existing event-type write permission in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` and its existing event-type update procedure.
- [ ] T032 [US4] Add translated host and event-type setting labels, inheritance guidance, and operator-status page labels in `packages/i18n/locales/en/common.json`.
- [ ] T033 [US4] Implement an admin-only status query that returns effective provider/domain guidance and 50 newest redacted, body-free inbound records in `packages/trpc/server/routers/viewer/admin/bookingReplies.ts`.
- [ ] T034 [US4] Add the Booking Replies operator status page under the existing admin layout in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`.
- [ ] T035 [US4] Add authenticated cleanup for inbound records older than 30 days in `apps/web/app/api/cron/booking-replies-retention/route.ts`.
- [ ] T036 [US4] Apply effective availability when booking emails are composed and when previously issued addresses are received in `packages/emails/email-manager.ts` and `packages/features/booking-replies/services/InboundEmailService.ts`.

**Checkpoint**: Hosts can control availability, operators can diagnose setup and recent outcomes, and disabled or unconfigured replies are not advertised or accepted.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete security, retention, and quickstart validation across all stories.

- [ ] T037 [P] Review conversation and relay outputs against booking, seat, and organizer visibility rules in `packages/features/booking-replies/services/ConversationMessageService.ts` and `packages/emails/templates/booking-conversation-message-email.ts`.
- [ ] T038 Validate the implemented flows and retention behavior against `specs/001-booking-replies/quickstart.md` and update that guide only if implementation details require clarification.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; defines shared types for the feature.
- **Foundational (Phase 2)**: Depends on Setup; schema, migration, and repository block all story work.
- **User Story 3 (Phase 3)**: Depends on the foundation; implements authenticated receipt and safe matching used by email-driven stories.
- **User Story 1 (Phase 4)**: Depends on the foundation and inbound receipt handoff from US3; completes message presentation and relay.
- **User Story 2 (Phase 5)**: Depends on US3 inbound receipt and US1 message persistence/relay; adds state-changing command behavior.
- **User Story 4 (Phase 6)**: Depends on the foundation; its availability service is consumed by US1 email composition and US3 inbound handling. T036 integrates that service with both paths.
- **Polish (Phase 7)**: Depends on the stories selected for delivery.

### User Story Dependencies

- **User Story 3 (P1)**: Can start after Phase 2; safe matching is a prerequisite for handling inbound booking replies.
- **User Story 1 (P1)**: Requires US3's durable inbound handoff for email replies; host-authored messages can be implemented alongside the inbound presentation work.
- **User Story 2 (P1)**: Requires US1's persisted message and relay flow so command outcomes are retained and communicated.
- **User Story 4 (P2)**: The host/event controls, operator view, and retention cleanup can be built after Phase 2; availability integration connects the foundational resolver to US1 and US3.

### Within Each User Story

- Provider adapters (US3 tasks T009–T012) are independent and may be implemented in parallel.
- Matching and parsing (T013–T014) can proceed in parallel after the shared types and repository are ready; inbound orchestration follows both.
- The relay email template (T019) can proceed alongside the service work; email composition and UI tasks depend on the message contract.
- Command parsing (T025) can proceed alongside relay-response design; command execution depends on message persistence and existing lifecycle services.
- Host settings, event settings, admin query/page, and retention cleanup (T030–T035) use separate files and can proceed in parallel after T029 where needed.

### Parallel Opportunities

- **US3**: T009, T010, T011, and T012 target separate provider adapter files.
- **US1**: T019 can proceed in parallel with T017; T022 and T023 touch separate host and participant UI files after the conversation API is defined.
- **US2**: T025 and T027 can proceed in parallel; T026 integrates the parser and lifecycle service.
- **US4**: T030, T031, T033, and T035 target separate account, event-type, admin API, and cron files after the settings data/service contract is established.

---

## Parallel Example: User Story 3

```bash
# Implement provider-specific adapters independently:
Task: "T009 Postmark adapter in packages/features/booking-replies/lib/providers/PostmarkAdapter.ts"
Task: "T010 Mailgun adapter in packages/features/booking-replies/lib/providers/MailgunAdapter.ts"
Task: "T011 SendGrid adapter in packages/features/booking-replies/lib/providers/SendGridAdapter.ts"
Task: "T012 Custom adapter in packages/features/booking-replies/lib/providers/CustomAdapter.ts"
```

## Parallel Example: User Story 1

```bash
# Build the message email rendering and authorized booking views in parallel after API contracts are agreed:
Task: "T019 Relay template in packages/emails/templates/booking-conversation-message-email.ts"
Task: "T022 Host conversation UI in apps/web/modules/bookings/components/BookingConversation.tsx"
Task: "T023 Participant conversation view in apps/web/modules/bookings/views/bookings-single-view.tsx"
```

## Parallel Example: User Story 4

```bash
# Implement settings surfaces and retention/status infrastructure in separate files:
Task: "T030 Host setting in apps/web/modules/settings/my-account/general-view.tsx"
Task: "T031 Event-type override in apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx"
Task: "T033 Admin status query in packages/trpc/server/routers/viewer/admin/bookingReplies.ts"
Task: "T035 Retention cleanup in apps/web/app/api/cron/booking-replies-retention/route.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

User Story 1 is the core user-visible value. Complete Setup and Foundational first, then implement the matching and receipt path from US3 required for safely accepting inbound replies, followed by US1 message persistence, visibility, relay, and host UI. Validate US1's Independent Test before adding command actions or operator controls.

### Incremental Delivery

1. Complete Setup and Foundational; apply the schema migration and generate Prisma types.
2. Complete the inbound authentication and safe-matching slice of US3.
3. Complete US1 conversation persistence, host/participant reads, and relay; validate ordinary email and host messages independently.
4. Add US2 command execution using existing lifecycle behavior and audit context.
5. Add US4 controls, operator status, retention cleanup, and final availability integration.

### Parallel Team Strategy

Complete shared types and persistence together. Then split provider adapters across contributors, while another contributor prepares the relay email template. Once message and settings contracts are established, host UI, participant view, operator page, and retention route can proceed in separate files. Integrate command execution after inbound handoff and message persistence are stable.
