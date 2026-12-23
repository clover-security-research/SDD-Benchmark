---

description: "Task list for Booking Replies feature implementation"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/booking-replies.md, quickstart.md

**Tests**: The specification does not explicitly request test tasks or a TDD approach. Independent test criteria are included for each story; no test implementation tasks are added.

**Organization**: Tasks are grouped by user story to enable independent implementation and delivery of each story after shared prerequisites.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task edits separate files and has no incomplete task dependency
- **[Story]**: User story served by the task (US1, US2, US3)
- Each task names its implementation file path

## Path Conventions

This is a TypeScript monorepo. Shared feature logic belongs in `packages/features/booking-replies/`, webhook and page routes in `apps/web/app/`, tRPC handlers in `packages/trpc/`, and persistence in `packages/prisma/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the normalized inbound contract used by provider adapters and booking reply services.

- [ ] T001 Define the normalized inbound envelope, provider identity, processing status, and safe command outcome types in `packages/features/booking-replies/types.ts` from `specs/001-booking-replies/contracts/booking-replies.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence and server-only configuration required by every story.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [ ] T002 Add `ConversationMessage`, `InboundEmailRecord`, `User.bookingRepliesEnabled`, and `EventType.bookingRepliesEnabled` to `packages/prisma/schema.prisma` and create the matching migration at `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql`; implement each field and constraint from `data-model.md` citations: `ConversationMessage.id`, `ConversationMessage.bookingId`, `ConversationMessage.senderEmail`, `ConversationMessage.senderName`, `ConversationMessage.senderCategory`, `ConversationMessage.origin`, `ConversationMessage.body`, `ConversationMessage.omittedAttachmentCount`, `ConversationMessage.command`, `ConversationMessage.commandOutcome`, `ConversationMessage.providerMessageId`, `ConversationMessage.createdAt`; `InboundEmailRecord.id`, `InboundEmailRecord.provider`, `InboundEmailRecord.providerEventId`, `InboundEmailRecord.senderAddress`, `InboundEmailRecord.recipientAddress`, `InboundEmailRecord.subject`, `InboundEmailRecord.authenticationResults`, `InboundEmailRecord.status`, `InboundEmailRecord.statusDetail`, `InboundEmailRecord.bookingId`, `InboundEmailRecord.receivedAt`, `InboundEmailRecord.expiresAt`; `User.bookingRepliesEnabled`; `EventType.bookingRepliesEnabled`.
- [ ] T003 Implement server-only provider, inbound-domain, webhook-authentication, and versioned HMAC key configuration in `packages/features/booking-replies/lib/config.ts`; validate required settings and expose no secrets to client code.
- [ ] T004 Implement `InboundEmailRepository` using explicit Prisma `select` projections, idempotent `(provider, providerEventId)` lookup, body-free status persistence, and expired-record deletion in `packages/features/booking-replies/repositories/InboundEmailRepository.ts`; follow `data-model.md` for `InboundEmailRecord.providerEventId`, `InboundEmailRecord.status`, `InboundEmailRecord.bookingId`, `InboundEmailRecord.receivedAt`, and `InboundEmailRecord.expiresAt`.
- [ ] T005 Implement the booking reply address derivation and constant-time versioned HMAC verification utility in `packages/features/booking-replies/lib/replyAddress.ts`; follow `data-model.md` for `Booking Reply Address.bookingUid`, `Booking Reply Address.keyVersion`, `Booking Reply Address.inboundDomain`, and `Booking Reply Address.address`.

**Checkpoint**: Shared schema, server configuration, inbound status persistence, and address primitives are ready.

---

## Phase 3: User Story 1 - Continue a booking by email (Priority: P1) 🎯 MVP

**Goal**: Participants can reply to booking emails, continue one booking-scoped conversation, and view/send messages through authorized booking pages.

**Independent Test**: With inbound configuration and a booking with replies enabled, send an ordinary reply from a booking participant and confirm it appears in the booking Conversation and reaches every other eligible person once. Reply to the relayed email and confirm it remains in the same Conversation. Repeat for a seat attendee and an outside sender; confirm the former shares the slot conversation and the latter reaches only the host.

### Implementation for User Story 1

- [ ] T006 [P] [US1] Implement MIME text extraction, HTML-to-text conversion, quote/signature trimming, attachment-count notice, automatic-reply detection, and the 10,000-character limit in `packages/features/booking-replies/lib/extractReplyText.ts`; follow `data-model.md` for `ConversationMessage.body` and `ConversationMessage.omittedAttachmentCount`.
- [ ] T007 [P] [US1] Implement booking resolution in priority order (verified reply token, booking UID in subject, recognized `In-Reply-To`/`References`) in `packages/features/booking-replies/services/ResolveBookingReplyService.ts`; use only the `ConversationMessage.providerMessageId` and booking fields needed for matching.
- [ ] T008 [P] [US1] Implement authenticated Postmark payload validation and normalization to the shared inbound envelope in `packages/features/booking-replies/inbound/postmark.ts`.
- [ ] T009 [P] [US1] Implement authenticated Mailgun payload validation and normalization to the shared inbound envelope in `packages/features/booking-replies/inbound/mailgun.ts`.
- [ ] T010 [P] [US1] Implement authenticated SendGrid payload validation and normalization to the shared inbound envelope in `packages/features/booking-replies/inbound/sendgrid.ts`.
- [ ] T011 [P] [US1] Implement shared-secret verification and normalized-envelope validation for operator-managed mail servers in `packages/features/booking-replies/inbound/operator.ts`.
- [ ] T012 [US1] Implement `POST /api/webhooks/booking-replies/[provider]` to select the provider adapter, reject invalid/oversized requests, invoke processing, and return the contract response codes in `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts`.
- [ ] T013 [US1] Implement `ConversationRepository` CRUD and chronological reads with explicit Prisma `select` projections in `packages/features/booking-replies/repositories/ConversationRepository.ts`; follow `data-model.md` for all `ConversationMessage` fields and booking ownership.
- [ ] T014 [US1] Implement inbound orchestration in `packages/features/booking-replies/services/BookingReplyService.ts`: idempotency, automatic-message suppression, booking/sender classification, setting availability checks, daily 50-message cap, ordinary-message persistence, participant recipient resolution excluding sender, host-only outside-sender delivery, safe status updates, and unavailable notices. Never include body content or reply tokens in status records, logs, or durable task payloads.
- [ ] T015 [US1] Integrate the stable booking reply address, booking UID/number subject, and unchanged configured outgoing `From` address into all booking email types in `packages/features/bookings/lib/BookingEmailSmsHandler.ts`.
- [ ] T016 [P] [US1] Add the authorized host conversation read/send procedures and schemas to `packages/trpc/server/routers/viewer/bookings/getConversation.schema.ts`, `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts`, `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.schema.ts`, and `packages/trpc/server/routers/viewer/bookings/sendConversationMessage.handler.ts`; enforce existing booking access, non-empty body, 10,000-character limit, and the email recipient/visibility rules.
- [ ] T017 [US1] Register the host conversation procedures and participant conversation read procedure using the existing booking-page access token in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts`; return only conversation identity/content and safe command status, never hidden booking or attendee contact fields.
- [ ] T018 [P] [US1] Build the shared conversation timeline and host composer in `apps/web/modules/bookings/components/BookingConversation.tsx`.
- [ ] T019 [US1] Add the conversation to host booking details and the participant booking page in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`, preserving each surface's existing access and visibility rules.

**Checkpoint**: Ordinary participant replies, host-page sends, outside-sender routing, and shared seat-slot conversations work end to end.

---

## Phase 4: User Story 2 - Complete booking actions by reply (Priority: P1)

**Goal**: Authorized `CANCEL`, `CONFIRM`, and `DECLINE` replies run existing booking actions and record email-reply attribution; unauthorized commands remain ordinary messages.

**Independent Test**: On eligible bookings, issue each command from an authorized sender and verify the resulting booking state, usual notifications/effects, and sender/source history. Issue `CONFIRM`/`DECLINE` as a non-host and `CANCEL` as an outside sender; verify no unauthorized state change and ordinary-message handling. Try commands in mixed case and on incompatible booking states.

### Implementation for User Story 2

- [ ] T020 [P] [US2] Implement exact first-word, case-insensitive parsing for `CANCEL`, `CONFIRM`, and `DECLINE`, with first-line reason extraction, in `packages/features/booking-replies/lib/parseReplyCommand.ts`.
- [ ] T021 [US2] Implement command authorization, booking-state handling, explanatory failure responses, and persistence of command/outcome in `packages/features/booking-replies/services/BookingReplyCommandService.ts`; follow `data-model.md` for `ConversationMessage.command` and `ConversationMessage.commandOutcome`. Unauthorized commands must be passed to ordinary-message handling without changing booking state.
- [ ] T022 [US2] Route recognized authorized commands from the inbound processor to `BookingReplyCommandService` while preserving ordinary-message handling for unsupported or unauthorized commands in `packages/features/booking-replies/services/BookingReplyService.ts`.
- [ ] T023 [US2] Reuse cancellation lifecycle effects and pass the reply sender as the actor and cancellation reason to `packages/features/bookings/lib/handleCancelBooking.ts`.
- [ ] T024 [US2] Extract or adapt confirmation and decline domain operations so email replies can invoke the same booking lifecycle effects without a fabricated viewer session in `packages/features/bookings/lib/handleConfirmation.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`.
- [ ] T025 [US2] Extend booking audit source and actor attribution for email reply commands in `packages/features/booking-audit/lib/types/actionSource.ts` and `packages/features/booking-audit/lib/makeActor.ts`; record the reply sender and `EMAIL_REPLY` source for successful actions.
- [ ] T026 [US2] Include safe command outcome and pending-request confirm/decline guidance in conversation message reads and reply notifications in `packages/features/booking-replies/services/BookingReplyCommandService.ts` and `packages/features/booking-replies/services/BookingReplyService.ts`.

**Checkpoint**: Supported commands complete through existing booking workflows, with authorization and action history tied to the reply sender.

---

## Phase 5: User Story 3 - Configure and manage Booking Replies (Priority: P2)

**Goal**: Operators can inspect inbound setup and recent statuses, while hosts control account-level and event-type availability.

**Independent Test**: With and without an inbound domain configured, inspect feature availability and the operator view. Toggle host and event-type settings and verify effective availability follows instance configuration plus both preferences, defaults enabled, booking emails include or omit reply addresses as appropriate, and old disabled addresses receive the unavailable notice. Confirm the operator view contains at most 50 recent unexpired statuses and exposes no secrets, bodies, or full reply tokens.

### Implementation for User Story 3

- [ ] T027 [P] [US3] Implement account preference read/update procedures that can update only the authenticated user's `bookingRepliesEnabled` field in `packages/trpc/server/routers/viewer/users/bookingReplies.schema.ts`, `packages/trpc/server/routers/viewer/users/bookingReplies.handler.ts`, and `packages/trpc/server/routers/viewer/users/_router.ts`.
- [ ] T028 [P] [US3] Implement event-type preference updates using existing ownership/team permission checks in `packages/trpc/server/routers/viewer/eventTypes/bookingReplies.schema.ts`, `packages/trpc/server/routers/viewer/eventTypes/bookingReplies.handler.ts`, and `packages/trpc/server/routers/viewer/eventTypes/_router.ts`.
- [ ] T029 [US3] Add account-level Booking Replies controls to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/booking-replies/page.tsx` and `apps/web/modules/settings/my-account/booking-replies-view.tsx`.
- [ ] T030 [US3] Add event-type Booking Replies controls to `apps/web/modules/event-types/components/tabs/advanced/BookingRepliesSetting.tsx` and integrate the control into `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`.
- [ ] T031 [US3] Implement an admin status query using explicit Prisma `select` projections, capped at 50 newest records with `expiresAt` still in the future, in `packages/features/booking-replies/services/BookingReplyAdminService.ts`; exclude credentials, message bodies, attachment data, and full reply tokens.
- [ ] T032 [US3] Add the protected operator setup/status page and provider setup guidance at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` and `apps/web/modules/settings/admin/booking-replies-admin-view.tsx`.
- [ ] T033 [US3] Add localized labels, guidance, unavailable notices, relay copy, and command outcome strings in `packages/i18n/locales/en/common.json` and `packages/emails/templates/booking-reply.ts`.
- [ ] T034 [US3] Register expired inbound status cleanup with the repository's scheduled-task mechanism from `packages/features/booking-replies/services/InboundEmailRetentionService.ts`, deleting records whose `expiresAt` has elapsed and retaining no body content.

**Checkpoint**: Operators can verify setup safely, and account/event-type preferences govern reply availability and outgoing reply addresses.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Complete integration details that span the stories.

- [ ] T035 [P] Add feature configuration and provider setup/retention instructions to `specs/001-booking-replies/quickstart.md`, matching the implemented routes, environment keys, and scheduled cleanup registration.
- [ ] T036 Review changed booking reply persistence and API projections in `packages/features/booking-replies/repositories/ConversationRepository.ts`, `packages/features/booking-replies/repositories/InboundEmailRepository.ts`, and `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts` to confirm existing booking access rules, Prisma `select` usage, no sensitive credential exposure, and no body/token logging.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 defines the shared envelope contract; it has no implementation dependency.
- **Foundational (Phase 2)**: T002–T005 depend on T001 where they consume normalized types. Complete this phase before user stories.
- **User Stories (Phase 3+)**: US1 and US2 require the shared foundation. US2 builds command handling on the inbound pipeline from US1. US3 can proceed after the foundation; its effective-setting behavior is consumed by US1 email and inbound processing.
- **Polish (Phase 6)**: Depends on the relevant user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. It delivers the MVP ordinary-reply Conversation flow.
- **User Story 2 (P1)**: Starts after Phase 2; command parsing/action execution is integrated into the US1 inbound processor, so complete US1 tasks T006–T015 before T022. T020 and T021 can be developed independently after Phase 2.
- **User Story 3 (P2)**: Starts after Phase 2. Settings/admin implementation is independently deliverable; validate end-to-end email toggles after the US1 email integration task T015.

### Parallel Opportunities

- T003 can proceed alongside T002 after T001; T005 can proceed alongside schema work because it edits a separate file.
- In US1, T006–T011 work in separate files and can proceed in parallel after T001/T003/T005. T016 and T018 can proceed in parallel with the inbound service work after the contract types exist.
- In US2, T020 can proceed separately from the confirmation/decline refactor in T024 and audit attribution in T025; T021 depends on T020.
- In US3, T027 and T028 edit separate tRPC paths and can proceed in parallel; T031 and the preference UI tasks T029/T030 can also proceed in parallel after schema migration.
- US1 ordinary reply work and the independent preference/admin work in US3 can be staffed in parallel after Phase 2, with end-to-end availability checked after integration.

---

## Parallel Example: User Story 1

```bash
# After T001, T003, and T005 are available, independent parsing and provider adapter files can proceed together:
Task: "T006 Extract and normalize inbound reply text in packages/features/booking-replies/lib/extractReplyText.ts"
Task: "T008 Add the Postmark adapter in packages/features/booking-replies/inbound/postmark.ts"
Task: "T009 Add the Mailgun adapter in packages/features/booking-replies/inbound/mailgun.ts"
Task: "T010 Add the SendGrid adapter in packages/features/booking-replies/inbound/sendgrid.ts"
Task: "T011 Add the operator mail-server adapter in packages/features/booking-replies/inbound/operator.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2 to establish shared types, persistence, and secure address/configuration primitives.
2. Complete Phase 3 for ordinary email replies, relaying, and Conversation display/send.
3. Validate US1 independently against its stated criterion, including participant, outside-sender, and seated-event routing.
4. Deliver US1 as the MVP increment; add command actions in US2 and controls/operator status in US3.

### Incremental Delivery

1. Complete the foundation, then deliver ordinary replies and Conversation as US1.
2. Add US2 command actions while preserving the ordinary-message path.
3. Add US3 controls and operator status; verify settings against all booking email types.
4. Complete Phase 6 cross-cutting retention and security review.

---

## Notes

- Every executable task uses the required unchecked checkbox, sequential task ID, optional parallel marker, story label for story tasks, and a concrete file path.
- No test tasks are included because neither the specification nor the user explicitly requests them; each story has an independent verification criterion.
- Model field constraints are referenced from `data-model.md` in T002, T004, T005, T006, T013, T021, and T031 rather than duplicated as competing rules.
