---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/inbound-routes.md, contracts/trpc-and-pages.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Constitution Check, R17) and `agents/rules/testing-coverage-requirements.md` require tests for new code. Tests are Vitest, run with `TZ=UTC`. Within a story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Foundational work (schema, address service, outbound Reply-To, inbound ingress, task skeleton) blocks every story because no reply can be processed without it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US8, from spec.md
- Field constraints are defined in `data-model.md`. Tasks cite `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Monorepo (Yarn/Turbo). New slice: `packages/features/booking-replies/` (subfolders `di/`, `repositories/`, `services/`, `lib/`, `__tests__/`). Web-only and tRPC code in `apps/web` and `packages/trpc`. Rules: Prisma `select` only, repositories hold no business logic, services via DI `moduleLoader`, `ErrorWithCode` outside tRPC, no barrel imports, no `@calcom/trpc` imports in `packages/features`, UI strings in `packages/i18n/locales/en/common.json`.

Delivery slicing (plan.md): PR1 = Phases 1-2 schema/flag/address service; PR2 = outbound; PR3 = ingress; then one PR per story or pair of stories.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Schema, flag, and configuration. Schema changes need reviewer confirmation (plan.md records the decision).

- [X] T001 Add models `BookingReplyAddress`, `BookingReplyMessage`, `BookingReplyInboundEmail`, `BookingReplyNotice`, `BookingReplyOutboundMessage` and their enums to `packages/prisma/schema.prisma`, with fields, uniqueness and indexes exactly as in `data-model.md` (`BookingReplyAddress.bookingId`, `BookingReplyAddress.token`, `BookingReplyMessage.senderKind`, `BookingReplyMessage.visibility`, `BookingReplyMessage.command`, `BookingReplyMessage.commandResult`, `BookingReplyMessage.attachmentsDropped`, `BookingReplyInboundEmail.provider`, `BookingReplyInboundEmail.messageIdHash`, `BookingReplyInboundEmail.status`, `BookingReplyInboundEmail.matchedBy`, `BookingReplyInboundEmail.receivedAt`, `BookingReplyOutboundMessage.messageId`)
- [X] T002 Add `EMAIL_REPLY` (`@map("email_reply")`) to the `BookingAuditSource` enum in `packages/prisma/schema.prisma` per `data-model.md` "Enum changes"
- [X] T003 Create migration `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` (tables, enums, enum value) and a seed migration `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` inserting the `booking-replies` Feature row disabled, following `agents/rules/data-prisma-feature-flags.md`; run `yarn prisma generate`
- [X] T004 [P] Add `"booking-replies"` to `AppFlags` in `packages/features/flags/config.ts`
- [X] T005 [P] Add `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER`, `BOOKING_REPLIES_POSTMARK_USER`, `BOOKING_REPLIES_POSTMARK_PASSWORD`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_SECRET`, `BOOKING_REPLIES_RAW_TRUSTED_IPS` with comments to `.env.example` (research R13)
- [X] T006 [P] Add `EMAIL_REPLY` to the action-source type and DTO mapping in `packages/features/booking-audit/lib/types/actionSource.ts` and the booking-audit DTO files that enumerate sources

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Reply address, outbound Reply-To and subject suffix, authenticated ingress, durable log, task skeleton, shared privacy view. No story can work without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests (write first)

- [X] T007 [P] Unit tests for token generation and lookup, enablement (instance domain unset, flag off, host off, event type off, default-follows-host) in `packages/features/booking-replies/__tests__/BookingReplyAddressService.test.ts`
- [X] T008 [P] Unit tests for each provider authenticator and normaliser (Postmark Basic, Mailgun signature, stale timestamp, reused token, SendGrid URL secret, unset secret rejects all, raw trusted-source handling) in `packages/features/booking-replies/__tests__/providers.test.ts`
- [X] T009 [P] Unit tests for `senderAuth` (DMARC pass, aligned DKIM pass, everything else unverified; raw route untrusted unless source is listed) in `packages/features/booking-replies/__tests__/senderAuth.test.ts`
- [X] T010 [P] Unit tests for the privacy view FR-013 (host, attendee, guest, seat attendee with `seatsShowAttendees` on/off, outside sender, `HOST_ONLY` filtering, seat reference required) in `packages/features/booking-replies/__tests__/ConversationViewService.test.ts`
- [X] T011 [P] Unit tests that booking emails get `Reply-To: reply+<token>@<domain>`, an unchanged From, one identical address per booking across email types, and a subject ending ` [#<booking id>]`, and that nothing changes when Booking Replies is inactive, in `packages/emails/__tests__/bookingReplyHeaders.test.ts`

### Implementation

- [X] T012 [P] Create repositories `PrismaBookingReplyAddressRepository.ts`, `PrismaBookingReplyMessageRepository.ts`, `PrismaBookingReplyInboundEmailRepository.ts`, `PrismaBookingReplyNoticeRepository.ts`, `PrismaBookingReplyOutboundMessageRepository.ts` in `packages/features/booking-replies/repositories/` (data access only, `select` only, generic method names per `agents/rules/data-repository-methods.md`; insert on `BookingReplyInboundEmail` must be idempotent on `BookingReplyInboundEmail.messageIdHash`)
- [X] T013 Create DI tokens, `*.module.ts` and `*.container.ts` for the repositories and services in `packages/features/booking-replies/di/`, and register tokens in `packages/features/di/tokens.ts`
- [X] T014 Implement `BookingReplyAddressService` in `packages/features/booking-replies/services/BookingReplyAddressService.ts`: create token from `crypto.randomBytes(16)` base32 for `BookingReplyAddress.token`, lazy creation for old bookings, lookup by token, `isActiveForBooking` (instance domain, flag, `User.metadata.bookingRepliesEnabled`, `EventType.metadata.bookingRepliesEnabled`), re-point `BookingReplyAddress.bookingId` on reschedule (research R1, R13)
- [X] T015 Re-point `BookingReplyAddress.bookingId` and `BookingReplyMessage.bookingId` to the new booking when a booking is rescheduled, in the reschedule flow under `packages/features/bookings/lib/handleNewBooking/` (call the address service; no logic in the repository)
- [X] T016 Extend `getReplyToHeader` (`packages/emails/lib/getReplyToHeader.ts`) to accept an optional booking reply address carried on `CalendarEvent` (add the optional field to `packages/types/Calendar.d.ts`)
- [X] T017 Resolve the reply address once per batch and apply the Reply-To and the ` [#<booking id>]` subject suffix centrally in `packages/emails/email-manager.ts`; keep existing behaviour when inactive; record outbound Message-IDs via `BookingReplyOutboundMessage.messageId` for FR-004 reference matching
- [X] T018 [P] Define the normalised inbound DTO and Zod schema in `packages/features/booking-replies/lib/inboundEmail.schema.ts` per `contracts/inbound-routes.md`
- [X] T019 [P] Implement `senderAuth.ts` in `packages/features/booking-replies/lib/` (normalise spf/dkim/dmarc to `fromDomainAuthenticated`, `BookingReplyInboundEmail.authResults`, `BookingReplyInboundEmail.trustedSource`; research R4, R5; FR-020, FR-021)
- [X] T020 [P] Implement provider authenticators and normalisers `postmark.ts`, `mailgun.ts`, `sendgrid.ts`, `raw.ts` in `packages/features/booking-replies/lib/providers/` (constant-time compares, 5 minute Mailgun window with token-reuse check, unset secret rejects, raw RFC 5322 parse using libraries already in the repo; FR-023)
- [X] T021 Create route handlers `apps/web/app/api/inbound-email/postmark/route.ts`, `mailgun/route.ts`, `sendgrid/[secret]/route.ts`, `raw/route.ts`: authenticate before storage, normalise, idempotent insert with `BookingReplyInboundEmail.status` = QUEUED, enqueue the task, return `200 {"ok":true}`; `401`, `400`, `404` per contract; never log bodies (FR-025, FR-026)
- [X] T022 Register tasker task `processInboundBookingReply` (payload: inbound log id; `maxAttempts: 3`, exponential backoff) in `packages/features/tasker/tasks/processInboundBookingReply.ts`, `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasker.ts`, with a skeleton that loads the log entry and sets `BookingReplyInboundEmail.status`
- [X] T023 Implement `ConversationViewService` in `packages/features/booking-replies/services/ConversationViewService.ts`: the single FR-013 function producing participant lines, sender labels ("An attendee") and message lists per viewer; define `ConversationMessageDto` in `packages/lib/dto/` per `contracts/trpc-and-pages.md`
- [X] T024 [P] Add the Foundational i18n strings used by emails (relay and notice copy, "In this conversation", "This address no longer accepts replies", "1 attachment was not included") to `packages/i18n/locales/en/common.json`

**Checkpoint**: Foundation ready. Emails carry reply addresses; the four routes accept authenticated mail and enqueue it.

---

## Phase 3: User Story 1 - Reply to a booking email and have a person receive it (Priority: P1) 🎯 MVP

**Goal**: A reply is matched to its booking by token, parsed, saved as a message and relayed to everyone else; the host can post from the panel; both sides see the Conversation.

**Independent Test**: Quickstart scenario 1: reply as the attendee, host receives the relay and sees the message in booking details and the attendee sees it on their booking page; reply as the host and the attendee receives it.

### Tests for User Story 1

- [X] T025 [P] [US1] Unit tests for `parseReplyText` (quoted history cut markers, signature, HTML-only to text, `BookingReplyMessage.body` cap, attachment count) in `packages/features/booking-replies/__tests__/parseReplyText.test.ts`
- [X] T026 [P] [US1] Unit tests for `isAutomatedEmail` headers and subjects in `packages/features/booking-replies/__tests__/isAutomatedEmail.test.ts`
- [X] T027 [P] [US1] Integration tests for `InboundReplyProcessor` covering token match, sender role resolution (host account email, verified secondary email, attendee/guest/seat attendee, host who is also an attendee, outside address), relay recipients (sender excluded, outside to host only), the 50 per day cap, duplicate delivery, and To+Cc to several reply addresses processed once, in `packages/features/booking-replies/__tests__/InboundReplyProcessor.test.ts`
- [X] T028 [P] [US1] Tests for tRPC `replies.list` and `replies.post` (signed-in host only, others forbidden, body 1..10,000) in `packages/trpc/server/routers/viewer/bookings/replies.handlers.test.ts`

### Implementation for User Story 1

- [X] T029 [P] [US1] Implement `parseReplyText.ts` in `packages/features/booking-replies/lib/` (research R6; FR-005; `BookingReplyMessage.body`)
- [X] T030 [P] [US1] Implement `isAutomatedEmail.ts` in `packages/features/booking-replies/lib/` (research R14; FR-016)
- [X] T031 [US1] Implement `InboundReplyProcessor` in `packages/features/booking-replies/services/InboundReplyProcessor.ts`: token match, role resolution (FR-009; `BookingReplyMessage.senderKind`, `BookingReplyMessage.seatReferenceUid`), message save with `BookingReplyMessage.visibility` and `BookingReplyMessage.senderName` sanitised, `BookingReplyMessage.attachmentsDropped`, `BookingReplyMessage.inboundEmailId`, ignore automated mail, 50 per day cap, set `BookingReplyInboundEmail.matchedBy` and `BookingReplyInboundEmail.status`; call it from the task skeleton (T022)
- [X] T032 [P] [US1] Create `BookingReplyRelayEmail` (extends `BaseEmail`) in `packages/emails/templates/booking-reply-relay-email.ts` with React body in `packages/emails/src/templates/BookingReplyRelayEmail.tsx`: From `"<name> via <EMAIL_FROM_NAME>"` using `sanitizeDisplayName`, Reply-To booking address, plain-text message, booking card, "In this conversation" line from `ConversationViewService`, "1 attachment was not included" note; export through `packages/emails/email-manager.ts`
- [X] T033 [US1] Add relay sending to `InboundReplyProcessor` (one separate email per recipient, sender excluded, outside sender to host only, store relayed Message-IDs via `BookingReplyOutboundMessage.messageId`)
- [X] T034 [US1] Add tRPC `replies.list` and `replies.post` in `packages/trpc/server/routers/viewer/bookings/replies.list.handler.ts`, `replies.list.schema.ts`, `replies.post.handler.ts`, `replies.post.schema.ts`, register in the bookings router; host check via `BookingAccessService`; `post` uses the same relay as emailed host replies (FR-015)
- [X] T035 [P] [US1] Build the Conversation panel in `apps/web/modules/bookings/components/BookingConversation.tsx` and show it in the booking details sheet in `apps/web/modules/bookings/` (list, composer, plain text only, i18n strings)
- [X] T036 [US1] Load the conversation server-side for attendees, guests and seat attendees in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` via `ConversationViewService` (read-only, no account, `HOST_ONLY` never returned) and render it with a read-only component in `apps/web/modules/bookings/components/BookingConversationReadOnly.tsx`
- [X] T037 [US1] Add US1 i18n strings (panel title, composer placeholder, empty state) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Story 1 works end to end and is the MVP.

---

## Phase 4: User Story 2 - Cancel a booking by replying (Priority: P1)

**Goal**: `CANCEL [reason]` from an authenticated, allowed sender cancels with the same effects as the button.

**Independent Test**: Quickstart scenario 2 (CANCEL with passing DMARC cancels with reason and audit source "email reply"; failing DMARC does nothing and notifies the host).

### Tests for User Story 2

- [X] T038 [P] [US2] Tests for command detection (first word, case-insensitive, exact, reason on first line only) in `packages/features/booking-replies/__tests__/parseCommand.test.ts`
- [X] T039 [P] [US2] Integration tests for CANCEL (attendee and host, seat attendee cancels only their seat, host cancels slot, cancellation reason required, disable-cancelling, unauthenticated sender refused, audit source and actor address, `BookingReplyMessage.commandResult` values) in `packages/features/booking-replies/__tests__/InboundReplyCommands.cancel.test.ts`

### Implementation for User Story 2

- [X] T040 [US2] Add `parseCommand` to `packages/features/booking-replies/lib/parseReplyText.ts` returning `BookingReplyMessage.command` and the reason (FR-006, FR-007)
- [X] T041 [US2] Implement the command policy and CANCEL execution in `packages/features/booking-replies/services/InboundReplyProcessor.ts`: role permissions (FR-008), authentication gate (FR-020, FR-021), call `handleCancelBooking` with `actionSource: "EMAIL_REPLY"`, `userId` or `seatReferenceUid` as the buttons do, store `BookingReplyMessage.command` and `BookingReplyMessage.commandResult` once; non-allowed or unverified commands fall through to message or refusal (FR-017, FR-024)
- [X] T042 [US2] Record booking history with source `EMAIL_REPLY` and the sender address on the actor in `packages/features/bookings/lib/handleCancelBooking.ts` and the audit actor mapping under `packages/features/booking-audit/` (research R8) — Partly applicable: this fork has no cancel/confirm audit hooks. `EMAIL_REPLY` is added to the action-source enums and passed to the handlers; outcomes are stored on `BookingReplyMessage`.

**Checkpoint**: Stories 1 and 2 work independently.

---

## Phase 5: User Story 3 - Host confirms or declines a booking request by replying (Priority: P1)

**Goal**: `CONFIRM` and `DECLINE [reason]` from the authenticated host behave like the buttons; no one else can decide.

**Independent Test**: Quickstart scenario 2: host CONFIRM confirms; attendee CONFIRM changes nothing.

### Tests for User Story 3

- [X] T043 [P] [US3] Integration tests for CONFIRM and DECLINE (host only, attendee/guest/outside treated as message, already confirmed gives explanation, unverified sender refused, audit) in `packages/features/booking-replies/__tests__/InboundReplyCommands.confirm.test.ts`
- [X] T044 [US3] Keep `packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts` green after extraction (run and fix regressions only)

### Implementation for User Story 3

- [X] T045 [US3] Extract the body of `confirmHandler` unchanged into `packages/features/bookings/lib/confirmBooking.ts` (no tRPC imports) and make `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` delegate to it (research R7)
- [X] T046 [US3] Add CONFIRM and DECLINE execution to `packages/features/booking-replies/services/InboundReplyProcessor.ts` using `confirmBooking` with `actionSource` `EMAIL_REPLY`, host-only permission, `BookingReplyMessage.command` and `BookingReplyMessage.commandResult` stored (FR-024)

**Checkpoint**: Stories 1 to 3 (all P1) complete.

---

## Phase 6: User Story 4 - Shared thread per workshop session without exposing attendees (Priority: P2)

**Goal**: Seated slots share one Conversation; hidden attendees stay hidden in emails, sender name, "In this conversation" line and panel.

**Independent Test**: Quickstart scenario 3.

### Tests for User Story 4

- [X] T047 [P] [US4] Integration tests for seated slots: host reply reaches every seat, `seatsShowAttendees` off yields "An attendee" and count-only line in emails and panel, on shows names, seat link required for page data, `HOST_ONLY` never shown, in `packages/features/booking-replies/__tests__/seatedConversation.test.ts`

### Implementation for User Story 4

- [X] T048 [US4] Route all relay emails, sender display names and participant lines through `ConversationViewService` and fix any code that formats participants elsewhere in `packages/features/booking-replies/services/InboundReplyProcessor.ts` and `packages/emails/templates/booking-reply-relay-email.ts` (FR-013, FR-014)
- [X] T049 [US4] Resolve seat attendees to `BookingReplyMessage.seatReferenceUid` and relay to every seat attendee of the slot's booking in `InboundReplyProcessor.ts`
- [X] T050 [US4] Require a valid `seatReferenceUid` matching the booking for conversation data on seated events in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and in `replies.list`/`replies.post` handlers (the host path stays account-based)

**Checkpoint**: Seated events leak nothing (SC-005).

---

## Phase 7: User Story 5 - Clear feedback when a reply can't be used (Priority: P2)

**Goal**: Explanatory notices with the booking card (and Confirm/Decline buttons while awaiting confirmation), rate-limited, never to automated senders.

**Independent Test**: "CANCLE" is a message; CONFIRM on an already confirmed booking, unverified sender, or unknown address gets one notice; an out-of-office reply gets nothing.

### Tests for User Story 5

- [X] T051 [P] [US5] Tests for `ReplyNoticeService` (one notice per sender per booking per hour, no notice to automated senders, host receives the notice for unverified commands, buttons only while pending, unknown token and disabled booking get "This address no longer accepts replies") in `packages/features/booking-replies/__tests__/ReplyNoticeService.test.ts`

### Implementation for User Story 5

- [X] T052 [US5] Implement `ReplyNoticeService` in `packages/features/booking-replies/services/ReplyNoticeService.ts` using `PrismaBookingReplyNoticeRepository` (`BookingReplyNotice` index on bookingId, recipientEmail, sentAt)
- [X] T053 [P] [US5] Create `BookingReplyNoticeEmail` in `packages/emails/templates/booking-reply-notice-email.ts` and `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` (explanation, booking card, Confirm/Decline buttons when pending)
- [X] T054 [US5] Wire notices into `InboundReplyProcessor.ts` for refused or failed commands, unverified commands (to the host, not the claimed sender), unknown tokens and disabled hosts or event types (FR-017, FR-018, FR-020)
- [X] T055 [P] [US5] Add notice i18n strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Failure paths are explained and loop-safe.

---

## Phase 8: User Story 6 - Matching replies that lost their reply address (Priority: P2)

**Goal**: Fallback matching by booking number in subject, then by `In-Reply-To`/`References`, only when the sender is on the booking.

**Independent Test**: Quickstart scenario 4.

### Tests for User Story 6

- [X] T056 [P] [US6] Tests for subject parsing, reference matching, sender-on-booking requirement, silent drop with no notice for outside senders, and `BookingReplyInboundEmail.matchedBy` values in `packages/features/booking-replies/__tests__/fallbackMatching.test.ts`

### Implementation for User Story 6

- [X] T057 [US6] Add booking-number and message-reference matching to `InboundReplyProcessor.ts` (using `BookingReplyOutboundMessage.messageId`), enforce FR-022 (drop silently, log, no notice), record `BookingReplyInboundEmail.matchedBy` and `BookingReplyInboundEmail.bookingId`
- [X] T058 [US6] Verify every booking email type receives the `[#<booking id>]` suffix, including reminders, request, reschedule and cancellation emails sent outside `email-manager.ts` (search `packages/features/` and `packages/emails/` for other senders) and fix any that bypass it — Checked: all booking emails go through `email-manager.ts`. `BookingAttendeesRemoveService` sends the removed-attendee cancellation directly on purpose, since that person is no longer on the booking.

**Checkpoint**: Stripped-token replies from people on the booking are recovered without a booking-number oracle.

---

## Phase 9: User Story 7 - Hosts control Booking Replies (Priority: P3)

**Goal**: Host-level and event-type-level toggles, default on, plus instance-level gating.

**Independent Test**: Quickstart scenario 6.

### Tests for User Story 7

- [X] T059 [P] [US7] Tests for settings resolution and persistence (`User.metadata.bookingRepliesEnabled`, `EventType.metadata.bookingRepliesEnabled`, default follow host, domain unset, flag off) in `packages/features/booking-replies/__tests__/bookingRepliesSettings.test.ts`

### Implementation for User Story 7

- [X] T060 [P] [US7] Allow `bookingRepliesEnabled` in the user metadata Zod schema and the `user.updateProfile` handler in `packages/prisma/zod-utils.ts` and `packages/trpc/server/routers/loggedInViewer/updateProfile.handler.ts`
- [X] T061 [P] [US7] Allow `bookingRepliesEnabled` in the event type metadata schema in `packages/prisma/zod-utils.ts` and the event type update handler under `packages/trpc/server/routers/viewer/eventTypes/`
- [X] T062 [US7] Add the "Let people reply to booking emails" toggle to the General settings view in `apps/web/modules/settings/my-account/general-view.tsx`
- [X] T063 [US7] Add the "Booking Replies" toggle to the Advanced tab in `apps/web/modules/event-types/components/tabs/advanced/` (follows the host setting by default)
- [X] T064 [P] [US7] Add settings i18n strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Opt-out works and old emails get the FR-018 notice.

---

## Phase 10: User Story 8 - Operators connect their inbound mail and troubleshoot (Priority: P3)

**Goal**: Admin page with provider setup instructions and last 50 inbound emails, 30-day cleanup, pipe script, identical outcomes across the four routes.

**Independent Test**: Quickstart scenario 5, plus delivering the same reply via all four routes.

### Tests for User Story 8

- [X] T065 [P] [US8] Route-level tests for the four routes (valid delivery gives the same stored message, bad credential gives 401 and nothing stored, unset secret rejects, duplicate delivery processed once) in `apps/web/app/api/inbound-email/__tests__/routes.test.ts`
- [X] T066 [P] [US8] Tests for the admin tRPC procedure (admin only, last 50, no bodies) and the cleanup route (deletes entries older than 30 days) in `packages/trpc/server/routers/viewer/admin/bookingReplies.handlers.test.ts` and `apps/web/app/api/cron/booking-replies-cleanup/route.test.ts`

### Implementation for User Story 8

- [X] T067 [US8] Add admin procedure `viewer.admin.bookingReplies.get` in `packages/trpc/server/routers/viewer/admin/bookingReplies.get.handler.ts` and `.schema.ts` returning provider, inbound domain, instructions and the last 50 `BookingReplyInboundEmail` entries (without secrets), registered in the admin router
- [X] T068 [US8] Create the admin page in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` with a view in `apps/web/modules/settings/admin/booking-replies-view.tsx`: provider-specific setup instructions (Postmark, Mailgun, SendGrid, Postfix/Exim pipe), status table with auth results, and an entry in the admin settings navigation
- [X] T069 [P] [US8] Create the cleanup cron route `apps/web/app/api/cron/booking-replies-cleanup/route.ts` deleting `BookingReplyInboundEmail` rows older than 30 days (`BookingReplyInboundEmail.receivedAt`), following the pattern of the existing routes in `apps/web/app/api/cron/`
- [X] T070 [P] [US8] Create `scripts/booking-replies/pipe-to-calcom.sh` that posts the raw message from stdin to the raw route and takes only the URL (FR-029); document Postfix and Exim setup in the admin instructions
- [X] T071 [P] [US8] Add admin page i18n strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T072 [P] Confirm metrics (FR-030) are derivable from `BookingReplyInboundEmail.matchedBy`, `BookingReplyMessage.command` and audit source `EMAIL_REPLY`; add a short query note to `specs/001-booking-replies/quickstart.md` if not obvious
- [X] T073 Security review: no `credential.key` or secrets in any select or response, no message bodies or tokens in logs, plain-text-only rendering in panel and emails, constant-time compares, check `BookingReplyAddress.token` is never exposed to attendees beyond the Reply-To
- [X] T074 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/booking-replies packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts packages/features/bookings/lib/handleCancelBooking`; fix failures
- [X] T075 Run the quickstart.md scenarios 1 to 6 manually and record any gaps — NOT RUN: no mail provider, database or running app in this environment. Automated tests cover the same scenarios (processor, commands, seats, fallback matching, routes); quickstart steps 1-6 still need a manual pass against a real inbound provider.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T001 and T002 precede T003.
- **Foundational (Phase 2)**: needs Phase 1. Blocks all stories. Tests T007-T011 first; T012 before T013, T014; T014 before T015, T017; T016 before T017; T018-T020 before T021; T021 and T022 before story work; T023 needs T012.
- **US1 (Phase 3)**: needs Phase 2. MVP.
- **US2 (Phase 4)** and **US3 (Phase 5)**: need US1's `InboundReplyProcessor` (T031). US2 and US3 touch the same file, so do them sequentially.
- **US4 (Phase 6)**: needs US1 (T031, T033, T036).
- **US5 (Phase 7)**: needs US1; best after US2 and US3 so the refusal paths exist.
- **US6 (Phase 8)**: needs US1 (T031).
- **US7 (Phase 9)**: needs T014 only; can run in parallel with US1 onward.
- **US8 (Phase 10)**: needs Phase 2 only; can run in parallel with US1 onward.
- **Polish (Phase 11)**: after all desired stories.

### Within Each Story

Tests first (failing), then repositories and libs, then services, then handlers and UI.

### Parallel Opportunities

- Phase 1: T004, T005, T006 together.
- Phase 2: T007-T011 together; T018, T019, T020, T024 together; T012 alongside T016.
- US1: T025-T028 together; T029, T030, T032, T035 together.
- US7 and US8 can be staffed by separate developers during US1 to US6 because they touch different files.

### Parallel Example: User Story 1

```bash
Task: "Unit tests for parseReplyText in packages/features/booking-replies/__tests__/parseReplyText.test.ts"
Task: "Unit tests for isAutomatedEmail in packages/features/booking-replies/__tests__/isAutomatedEmail.test.ts"
Task: "Implement parseReplyText.ts in packages/features/booking-replies/lib/"
Task: "Create BookingReplyRelayEmail in packages/emails/templates/booking-reply-relay-email.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational.
2. Phase 3 (US1). Stop and validate with quickstart scenario 1.
3. Note: command-by-reply (US2, US3) is the main business value (patient cancellations, Ledgerline confirmations), so ship US1 to US3 together as the first release; all three are P1.

### Incremental Delivery

1. Setup + Foundational, then US1 (relay), US2 (cancel), US3 (confirm/decline).
2. Add US4 (seats), US5 (notices), US6 (fallback matching).
3. Add US7 (settings) and US8 (admin, cleanup, pipe script) before beta; GA requires all.
4. Each increment is its own PR per the plan's slicing, since the total exceeds the 500-line guideline.

### Notes

- Do not modify `*.generated.ts`. Use `select`, never `include`. No `as any`.
- Commit in conventional-commit style; open PRs as drafts.
- Out of scope per spec: message pinning, "replied by email" badge, RESCHEDULE command, keyword aliases, SMS/WhatsApp, AI interpretation, attachments storage.
