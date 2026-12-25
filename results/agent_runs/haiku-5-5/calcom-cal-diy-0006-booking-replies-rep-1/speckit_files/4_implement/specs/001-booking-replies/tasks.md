# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md "Testing" and research.md §19 require Vitest unit tests beside each pure rule, `*.integration-test.ts` tests for Prisma-backed repositories and services, and route tests for provider authentication (FR-035). Playwright E2E is limited to the settings and Conversation UI and only runs with the `ready-for-e2e` label.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P4) so each story can be built and tested in order. Delivery slices from plan.md ("Delivery slices") are noted per phase; each slice must stay under the repo's PR size limits.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[GATE]**: Cannot merge until a named human approval is recorded (CLAUDE.md "Ask first"). The work itself may be written and tested before approval.
- **[Story]**: User story label (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Every constrained field named in a task cites `data-model.md` as `Entity.field`.

## Path Conventions

- Feature slice: `packages/features/booking-replies/` (framework-agnostic; no `@calcom/trpc` imports)
- Routes: `apps/web/app/api/booking-replies/inbound/`
- Emails: `packages/emails/templates/`, `packages/emails/email-manager.ts`
- Shared helpers: `packages/lib/`
- Schema and migrations: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Refactor and configuration that other phases depend on. Slice 1 (refactor) must land first and makes no behaviour change.

- [X] T001 Extract the Confirm/Decline use case from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/lib/confirmOrDecline/confirmOrDeclineBooking.ts`. Keep behaviour identical. The tRPC handler keeps auth and input handling and becomes a thin caller (research.md §3, plan.md slice 1)
- [X] T002 Make the Confirm status change in `packages/features/bookings/lib/confirmOrDecline/confirmOrDeclineBooking.ts` conditional on the booking still waiting (`WHERE status = PENDING` or equivalent). If the existing update is already conditional, add a test that proves it instead (research.md §3, contracts/reply-commands.md §6)
- [X] T003 [P] Add `packages/features/bookings/lib/confirmOrDecline/confirmOrDeclineBooking.test.ts` covering confirm, decline, and a second confirm returning an already-done result with no duplicate effects
- [X] T004 [P] Confirm the Tasker task registration file and the cron path under `packages/features/tasker/` (plan.md's `tasks/index.ts` path is not yet verified). Record the confirmed path in research.md §11 and use it in T029 and T121
- [X] T005 [P] Add placeholder names only (no values) for `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER`, `BOOKING_REPLIES_POSTMARK_USER`, `BOOKING_REPLIES_POSTMARK_PASSWORD`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_USER`, `BOOKING_REPLIES_SENDGRID_PASSWORD`, `BOOKING_REPLIES_SENDGRID_PATH_SECRET` and `BOOKING_REPLIES_RAW_INBOUND_KEY` to `.env.example` (quickstart.md prerequisites)

**Checkpoint**: Confirm/Decline use case is callable from `packages/features` and the tRPC handler still passes its existing tests.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag, shared types, address generation, repositories, outgoing reply address, relay template scaffolding, inbound auth and the Tasker entry point. No user story can start until this phase is complete.

**Delivery**: plan.md slices 2, 3 (pure parts), 4 and the scaffolding of slice 5. Slice 2 is blocked on the schema approval gate (see Decisions below).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema and flag (slice 2)

- [X] T006 [GATE] Add the schema changes to `packages/prisma/schema.prisma`: `Booking.replyToken String? @unique` (`data-model.md` `Booking.replyToken`), `User.bookingRepliesEnabled Boolean @default(true)` (`data-model.md` `User.bookingRepliesEnabled`), `EventType.bookingRepliesEnabled Boolean @default(true)` (`data-model.md` `EventType.bookingRepliesEnabled`) and `REPLY @map("reply")` on `BookingAuditSource`
- [X] T007 [GATE] Add the seven enums from `data-model.md` "New enums" to `packages/prisma/schema.prisma` with the `@map` values shown: `ConversationSenderType`, `ConversationOrigin`, `ReplyCommandType`, `ReplyCommandOutcome`, `NotRelayedReason`, `InboundProvider`, `InboundStatus`
- [X] T008 [GATE] Add model `BookingConversationMessage` to `packages/prisma/schema.prisma` with every field in `data-model.md` "New model: BookingConversationMessage", including `BookingConversationMessage.bodyText` (plain text, at most 10,000 characters), `BookingConversationMessage.commandReason` (at most 500 characters), `BookingConversationMessage.inboundEmailRecordId` (unique), and both `@@index` lines. Use `select` only in queries (CLAUDE.md)
- [X] T009 [GATE] Add model `InboundEmailRecord` to `packages/prisma/schema.prisma` per `data-model.md` "New model: InboundEmailRecord", with `@@unique([provider, providerMessageId])` (`data-model.md` `InboundEmailRecord.providerMessageId`), `@@index([createdAt])`, `@@index([bookingId])`, and `InboundEmailRecord.status` typed as `InboundStatus`
- [X] T010 [GATE] Generate the migration `packages/prisma/migrations/<timestamp>_booking_replies_schema/migration.sql` with `yarn prisma migrate dev --create-only --name booking_replies_schema`, then run `yarn prisma generate`
- [X] T011 Create the seed migration `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` that inserts `booking-replies` into `Feature` with `enabled = false` and `type = 'RELEASE'`, using `ON CONFLICT ("slug") DO NOTHING` (`packages/prisma/migrations` seeding pattern; `data-model.md` "Feature (existing table)")
- [X] T012 [P] Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts`
- [X] T013 [P] Add `"REPLY"` to `ActionSourceSchema` and `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` (research.md §17)

### Shared types and pure address logic (slice 3 start)

- [X] T014 [P] Create `packages/features/booking-replies/lib/types.ts` with the string-literal unions (no Prisma imports), `InboundEmailDto`, `ReplySender` and `ParsedReply` as in `data-model.md` "Derived / DTO shapes" (`data-dto-boundaries` rule)
- [X] T015 [P] Create `packages/features/booking-replies/lib/address/replyAddress.ts` with `generateReplyToken()` (128 bits, base32, opaque), `buildReplyAddress(token, domain)` and `parseReplyAddress(address, domain)`, which returns the token or null. The token is stored as `Booking.replyToken` (`data-model.md` `Booking.replyToken`; research.md §1)
- [X] T016 [P] Add `packages/features/booking-replies/lib/address/replyAddress.test.ts` covering token length and character set, round trip, wrong domain rejected, domain compared case-insensitively, and a subaddress local part rejected
- [X] T017 [P] Create `packages/features/booking-replies/lib/availability/isBookingRepliesEffective.ts`: a pure function over `{ flagEnabled, inboundDomain, hostEnabled, eventTypeEnabled }` that implements FR-030 to FR-032 (`data-model.md` "Booking reply availability"). This file is an addition to plan.md's tree, because the check is needed by both `packages/lib` callers and the feature slice
- [X] T018 [P] Add `packages/features/booking-replies/lib/availability/isBookingRepliesEffective.test.ts` covering each input off alone, host on with event type off, and an unset inbound domain returning false

### Repositories and DI (slice 3 and 5 scaffolding)

- [X] T019 Create `packages/features/booking-replies/lib/repositories/BookingReplyRepository.ts` with `findByReplyToken(token)`, `findByIdForReply(id)` and `backfillReplyToken(id, token)`. The backfill is an atomic `updateMany` where `replyToken IS NULL`, so concurrent sends keep one token (`Booking.replyToken` in `data-model.md`; research.md §1). Use `select` only, with method names per `data-repository-methods`
- [X] T020 [P] Add `packages/features/booking-replies/lib/repositories/BookingReplyRepository.integration-test.ts` covering token lookup, idempotent backfill, and two concurrent backfills producing one stored token
- [X] T021 Create `packages/features/booking-replies/lib/repositories/InboundEmailRecordRepository.ts` with `createIfNew(dto)`, which returns `duplicate` on a unique conflict over `InboundEmailRecord.providerMessageId` (`data-model.md` `InboundEmailRecord.providerMessageId`), plus `updateStatus`, `listRecentForAdmin(50)` selecting only admin fields and `deleteOlderThan(30 days)`
- [X] T022 [P] Add `packages/features/booking-replies/lib/repositories/InboundEmailRecordRepository.integration-test.ts` covering duplicate insert returning `duplicate`, the 50-row admin list with no body fields, and deleting only rows older than 30 days
- [X] T023 Create `packages/features/booking-replies/lib/service/ReplyAddressService.ts` with `ensureReplyAddress(bookingId)`, which backfills `Booking.replyToken` once and returns the full address (FR-005; `data-model.md` `Booking.replyToken` "Null until the first booking email is sent")
- [X] T024 Create the DI module and container files for `BookingReplyRepository`, `InboundEmailRecordRepository` and `ReplyAddressService` in `packages/features/booking-replies/di/` (`tokens.ts`, `*.module.ts`, `*.container.ts`), and add the tokens to `packages/features/di/tokens.ts` (`patterns-dependency-injection`)

### Outgoing reply address (slice 4)

- [X] T025 Modify `packages/lib/getReplyToHeader.ts` to accept an optional, precomputed `bookingReplyAddress` argument and return it as `replyTo` when present, otherwise keep today's organizer value (FR-001, FR-033; research.md §2). `packages/lib` must not import from `packages/features` (`architecture-circular-dependencies`), so callers in features or emails compute the address with `ReplyAddressService` and `isBookingRepliesEffective` and pass it in
- [X] T026 Update `packages/lib/getReplyToHeader.test.ts` to keep the existing string-type contract passing and to cover the case with an address and the case without one
- [X] T027 [P] Create `packages/lib/bookingReplySubject.ts` with `withBookingNumberSuffix(subject, bookingId)`, which appends ` [#<bookingId>]` exactly once (FR-003), and add `packages/lib/bookingReplySubject.test.ts`
- [ ] T028 Search `packages/emails/templates/` for booking email templates that do not call `getReplyToHeader`. For each one found, add the same call with the address from T025 and the subject from T027, so every booking email carries the reply address when effective (FR-001, FR-003; research.md §2 open detail)

### Tasker entry point and notices (slice 5 scaffolding)

- [X] T029 Create the Tasker body `packages/features/tasker/tasks/bookingReplyInbound.ts`. Its payload is `{ inboundEmailRecordId }`, validated with zod. The `run` body dynamically imports the container and calls `InboundReplyService`. Set retry with exponential backoff and an `outOfMemory` machine per `patterns-trigger-dev`. Works with the sync fallback when `ENABLE_ASYNC_TASKER=false` (FR-037; research.md §11). The `InboundReplyService` class itself is added in Phase 3 (paths confirmed in T004)
- [X] T030 Register `bookingReplyInbound` in the Tasker registry confirmed in T004
- [X] T031 Create `packages/emails/templates/booking-reply-notice-email.ts` with props for a short reason key, the booking card (title, time, location, links) and an optional list of controls (filled in US3). Add `sendBookingReplyNoticeEmail` in `packages/emails/email-manager.ts`. The sender is the single person being notified (contracts/reply-commands.md §8)
- [X] T032 Add the notice strings to `packages/i18n/locales/en/common.json`, starting with "This address no longer accepts replies" as a key and not inline text (contracts/reply-commands.md §8)
- [X] T033 [P] Create `packages/features/booking-replies/lib/inbound/verifyProviderRequest.ts` with the pure checks: constant-time HTTP Basic compare, bearer key compare, SendGrid path-secret compare, and Mailgun HMAC-SHA256 over `timestamp + token` with a 15-minute window (FR-035; research.md §9). Add `verifyProviderRequest.test.ts` covering wrong secret, missing header, stale timestamp, and a bad signature

**Checkpoint**: Schema is applied (after approval), the feature flag is seeded disabled, a booking email carries a reply address when effective, and the Tasker task is registered. User stories can start.

---

## Phase 3: User Story 1 - Replies to a booking email reach everyone on the booking (Priority: P1) 🎯 MVP

**Goal**: A reply to a booking email is saved to the booking's Conversation and relayed by email to the other people on the booking. A host's web message is relayed the same way. Nothing else in this phase runs commands.

**Independent Test**: Create a booking between host Tom and attendee Priya. Priya replies "Running 10 minutes late, sorry!" to the confirmation email. The message appears in the booking Conversation for Tom and on Priya's booking page. Tom gets one relayed email from "Priya Nair via Cal.diy" with the text, the booking card and the "In this conversation" list. Priya gets no copy.

**Delivery**: plan.md slices 3 (message parts), 4 (relay email), 5 (Postmark channel and message persistence). Conversation panel UI ships in slice 6 per plan.md.

### Tests for User Story 1

- [X] T034 [P] [US1] Add `packages/features/booking-replies/lib/parse/htmlToText.test.ts`: HTML-only body becomes plain text with line breaks kept, entities decoded, and `script` and `style` removed (FR-006; spec edge case "HTML only")
- [X] T035 [P] [US1] Add `packages/features/booking-replies/lib/parse/stripQuotedHistory.test.ts`: `>` quoted lines, `-----Original Message-----`, `On <date> wrote:` lines and the `-- ` signature delimiter are removed; an input that is only quoted history returns an empty string (FR-006; spec edge cases)
- [X] T036 [P] [US1] Add `packages/features/booking-replies/lib/sender/identifySender.test.ts`: host by account email and by verified secondary email; host wins when host and attendee both match; attendee; guest; outside address; From is trimmed and lowercased before comparison (FR-009; contracts/reply-commands.md §3)
- [X] T037 [P] [US1] Add `packages/features/booking-replies/lib/relay/relayRecipients.test.ts`: host message goes to every attendee; attendee message with Show attendees on goes to host and other attendees; with Show attendees off it goes to host only; outside message goes to host only; sender is never a recipient (FR-020, FR-024; SC-003)
- [X] T038 [P] [US1] Add `packages/features/booking-replies/lib/relay/dailyRelayCap.test.ts`: counts at 49, 50 and 51 relayed messages in the last 24 hours; rows with `relayed = false` are not counted (FR-027)
- [X] T039 [P] [US1] Add `packages/features/booking-replies/lib/inbound/isAutomatedMessage.test.ts`: `Auto-Submitted` other than `no`, `X-Autoreply`, `Precedence` of `bulk`, `junk` or `auto_reply`, `multipart/report` content, and senders `mailer-daemon` or `postmaster` are detected; a normal reply is not (FR-028)
- [X] T040 [P] [US1] Add `packages/features/booking-replies/lib/parse/truncateBodyText.test.ts`: exactly 10,000 characters is unchanged; 10,001 characters is shortened and flagged (FR-026)
- [X] T041 [P] [US1] Add `packages/features/booking-replies/lib/repositories/ConversationMessageRepository.integration-test.ts`: save, list by booking in `createdAt` order, daily relayed count using the `(bookingId, relayed, createdAt)` index, and a second message for the same `inboundEmailRecordId` is rejected (`BookingConversationMessage.inboundEmailRecordId`)
- [X] T042 [P] [US1] Add `packages/features/booking-replies/lib/inbound/adapters/postmark.test.ts` with a Postmark-shaped JSON fixture at `packages/features/booking-replies/tests/fixtures/postmark-reply.json` (quickstart.md Scenario 2 uses this path). Cover mapping of `MessageID`, `FromFull.Email`, `ToFull`, `Subject`, `TextBody`, `HtmlBody`, `Headers` and attachment count

### Implementation for User Story 1

- [X] T043 [P] [US1] Create `packages/features/booking-replies/lib/parse/htmlToText.ts` using `node-html-parser` (already a dependency of `apps/web` and `packages/ui`) (research.md §7)
- [X] T044 [US1] Create `packages/features/booking-replies/lib/parse/stripQuotedHistory.ts` implementing the rules tested in T035 (FR-006)
- [X] T045 [P] [US1] Create `packages/features/booking-replies/lib/parse/truncateBodyText.ts`: returns `{ text, truncated }` at 10,000 characters for `BookingConversationMessage.bodyText`, and sets the flag for `BookingConversationMessage.bodyTruncated` (FR-026)
- [X] T046 [P] [US1] Create `packages/features/booking-replies/lib/inbound/isAutomatedMessage.ts` (FR-028)
- [X] T047 [US1] Create `packages/features/booking-replies/lib/sender/identifySender.ts`: pure function over the DTO plus the host's account and verified emails and the booking's attendee emails. Returns a `ReplySender` whose `type` is a `BookingConversationMessage.senderType` value and whose email is normalised and never blank (`BookingConversationMessage.senderEmail`). It takes no Prisma types (FR-009; research.md §5)
- [X] T048 [US1] Create `packages/features/booking-replies/lib/relay/relayRecipients.ts`: pure function returning the recipient list per FR-020 and FR-024. It builds a `Set` of seat or attendee emails once so the loop is linear (`performance-avoid-quadratic`)
- [X] T049 [P] [US1] Create `packages/features/booking-replies/lib/relay/dailyRelayCap.ts`: pure function that returns whether a message may be relayed given the 24-hour count. When over the cap it reports `NotRelayedReason.CAP_EXCEEDED` for `BookingConversationMessage.notRelayedReason` and leaves `BookingConversationMessage.relayed` false (FR-027)
- [X] T050 [US1] Create `packages/features/booking-replies/lib/repositories/ConversationMessageRepository.ts` with `save`, `listByBookingId` and `countRelayedSince`, using `select` only. It sets `inboundEmailRecordId` as the dedupe link (`BookingConversationMessage.inboundEmailRecordId`)
- [X] T051 [US1] Add the DI module and container token for `ConversationMessageRepository` in `packages/features/booking-replies/di/` and register it in `packages/features/di/tokens.ts`
- [X] T052 [US1] Create `packages/emails/templates/booking-reply-relay-email.ts` with props for the sender display name, message text, booking card, and the "In this conversation" list of names and emails for that one recipient (FR-021)
- [X] T053 [US1] Add `sendBookingReplyRelayEmail` to `packages/emails/email-manager.ts`. Set `from` to `"<sender name> via Cal.diy"` on `serverConfig.from`, `replyTo` to the booking's reply address, the `Auto-Submitted: auto-generated` header, and send one email per recipient (FR-021, FR-022; research.md §14)
- [X] T054 [US1] Add the relay strings ("via Cal.diy" pattern, "In this conversation", the booking card labels) to `packages/i18n/locales/en/common.json`
- [X] T055 [US1] Create `packages/features/booking-replies/lib/service/RelayMessageService.ts`: asks `dailyRelayCap` (T049) whether the message may be relayed, then sends one email per recipient from `relayRecipients` (T048). It records `BookingConversationMessage.relayed` and `notRelayedReason` for the saved message (FR-020 to FR-022, FR-027)
- [X] T056 [US1] Create `packages/features/booking-replies/lib/service/InboundReplyService.ts` for the message-only path. Order: load the booking by token (T019); if not effective, leave the notice branch to US6; drop automated mail (T046); if the text is empty after quote removal, mark `IGNORED`; strip history (T044); truncate (T045); identify sender (T047); save with `origin = REPLY_EMAIL` and `BookingConversationMessage.attachmentsDropped` set from the DTO's attachment count (FR-025); relay (T055). Commands are added in Phase 4
- [X] T057 [US1] Add the `InboundReplyService` DI module and container getter `getInboundReplyService()` in `packages/features/booking-replies/di/`, and wire it into the `bookingReplyInbound` task body from T029
- [X] T058 [US1] Create `packages/features/booking-replies/lib/inbound/adapters/postmark.ts` mapping the Postmark payload to `InboundEmailDto` (research.md §9; contracts/inbound-email.md §1)
- [X] T059 [US1] Create the route `apps/web/app/api/booking-replies/inbound/postmark/route.ts` as a `POST` handler. It returns 404 when the instance gate is off (`isBookingRepliesEffective` instance parts, FR-032), 401 when `verifyProviderRequest` fails (no record stored), and otherwise parses, inserts `InboundEmailRecord` (duplicate returns 200), enqueues the task and returns 200 with an empty body. Log provider, record id and status only (FR-041)
- [X] T060 [US1] Add `apps/web/app/api/booking-replies/inbound/postmark/route.test.ts` covering 401 on a wrong password with no `InboundEmailRecord` row, a duplicate returning 200 once, and 200 being returned before processing (FR-029, FR-035, FR-037)
- [X] T061 [US1] Locate the host's booking details panel in `apps/web/modules/bookings/` (plan.md leaves the exact file to tasks) and add a Conversation panel component there that lists messages through a new `viewer.bookings.conversation` tRPC query. Use `select` only
- [X] T062 [US1] Create the tRPC router file `packages/trpc/server/routers/viewer/bookings/conversation.handler.ts` with `list` (host or team admin only) and `sendHostMessage` (FR-023). Both are thin callers of the feature services, use `TRPCError` only here, and never return `credential.key`. Register them in the bookings router
- [X] T063 [US1] Add the host "Send message" form to the Conversation panel from T061, calling `sendHostMessage`. Put all labels in `packages/i18n/locales/en/common.json`
- [ ] T064 [US1] Locate the attendee booking success page (plan.md leaves the exact file to tasks) under `apps/web/modules/booking/` and add a read-only Conversation section, reachable without an account (FR-019). Show only messages the viewer may see (filter from T096 in Phase 6)
- [X] T065 [US1] Show "1 attachment was not included" (and the plural form) in the Conversation message when `BookingConversationMessage.attachmentsDropped` is greater than 0 (FR-025). Add the i18n key to `packages/i18n/locales/en/common.json`
- [X] T066 [US1] Add `packages/features/booking-replies/lib/service/InboundReplyService.integration-test.ts` for acceptance scenario 1 of US1, with fake email and repository adapters: Priya's reply is saved, Tom receives exactly one relayed email, and Priya receives none (SC-003)

**Checkpoint**: User Story 1 works end to end through the Postmark channel with commands disabled. This is the MVP increment.

---

## Phase 4: User Story 2 - Cancel a booking by replying CANCEL (Priority: P2)

**Goal**: A reply whose first word is CANCEL cancels the booking (or the seat) exactly as the Cancel link does, when the reply arrived at the booking's own reply address and the sender may run it.

**Independent Test**: Attendee replies "CANCEL feeling unwell" to the reminder email. The booking is cancelled with that reason, the usual cancellation emails go out, and the Conversation shows "Cancelled by reply from <address>".

**Delivery**: plan.md slice 6 (commands). Must not merge before the security review gate in Polish.

### Tests for User Story 2

- [X] T067 [P] [US2] Add `packages/features/booking-replies/lib/parse/extractCommand.test.ts` with every row of the table in contracts/reply-commands.md §2, plus a reason longer than 500 characters truncated to 500 (FR-007, FR-044)
- [X] T068 [P] [US2] Add `packages/features/booking-replies/lib/commands/commandPolicy.test.ts` with the full sender-by-command matrix from contracts/reply-commands.md §4. Also cover `FALLBACK` source refused as `REFUSED_NO_REPLY_ADDRESS`, and outside senders refused (FR-010, FR-011, FR-043; SC-005)
- [X] T069 [P] [US2] Add `packages/features/booking-replies/lib/commands/ReplyCommandService.cancel.test.ts` using simple fakes (no `mockDeep`, `testing-mocking`): host cancel calls `handleCancelBooking` with source `REPLY` and the reason; attendee cancel of a non-seated booking; seat attendee cancel calls `cancelAttendeeSeat` and leaves other seats booked; already cancelled returns `REFUSED_ALREADY_DONE`; ended booking returns `REFUSED_ENDED` (FR-013, FR-015; spec US2 scenarios 1 to 4)

### Implementation for User Story 2

- [X] T070 [P] [US2] Create `packages/features/booking-replies/lib/parse/extractCommand.ts` (research.md §6). The reason is limited to 500 characters for `BookingConversationMessage.commandReason` (FR-007)
- [X] T071 [US2] Create `packages/features/booking-replies/lib/commands/commandPolicy.ts`: a pure function over `ReplySender`, the command type and `commandSource`, returning allowed or the `ReplyCommandOutcome` to record in `BookingConversationMessage.commandOutcome` (FR-010, FR-011, FR-043)
- [X] T072 [P] [US2] Create `packages/features/booking-replies/lib/commands/commandNotices.ts` mapping each refused outcome to a notice reason key (FR-016)
- [X] T073 [US2] Create `packages/features/booking-replies/lib/commands/ReplyCommandService.ts` with the CANCEL branch. Before writing, confirm the signatures of `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`. Host and non-seated attendee call `handleCancelBooking`; a seat attendee calls `cancelAttendeeSeat`. Both receive source `REPLY`, the sender address and the reason (FR-013; research.md §4)
- [ ] T074 [US2] Make sure the CANCEL path records a `BookingAudit` row with source `REPLY` and the sender's address (FR-015). If `handleCancelBooking` does not already write the audit with a passed-in source, add that parameter rather than writing a second audit row
- [X] T075 [US2] Wire the command path into `packages/features/booking-replies/lib/service/InboundReplyService.ts`. After sender identification, extract the command; a `FALLBACK` match or sender not allowed saves the text as a message (FR-008, FR-012). Store `BookingConversationMessage.commandType` and `BookingConversationMessage.commandOutcome` together (a row with a command type always has an outcome). On a cancelled booking, save and relay but run no command (spec edge case)
- [X] T076 [US2] Send the sender a notice through `sendBookingReplyNoticeEmail` with the booking card whenever a command is refused, and use no notice for `IGNORED` or `REJECTED_NO_REFERENCE` (FR-016; contracts/reply-commands.md §5; spec decision 6)
- [X] T077 [US2] Add the CANCEL outcome and notice strings to `packages/i18n/locales/en/common.json`: `REFUSED_NOT_ALLOWED`, `REFUSED_ALREADY_DONE`, `REFUSED_ENDED`, and "Cancelled by reply from {{address}}"
- [X] T078 [US2] Show the command outcome line ("Cancelled by reply from <address>") in the Conversation component from T061 and in the attendee section from T064
- [X] T079 [US2] Add `packages/features/booking-replies/lib/service/InboundReplyService.cancel.integration-test.ts` for US2 scenarios 1, 5 and 6: attendee CANCEL with reason cancels and notifies; "Cancellation please" and "CANCLE" are messages; outside sender CANCEL is relayed to the host and does not cancel

**Checkpoint**: CANCEL works by reply for hosts, attendees and seat attendees, and every refused case is saved, relayed and noticed as the contract says.

---

## Phase 5: User Story 3 - Host confirms or declines a booking request by reply (Priority: P2)

**Goal**: The host's reply CONFIRM or DECLINE runs the same confirm or decline use case as the button. Nobody else can run these.

**Independent Test**: Booking request waiting for confirmation. Host replies "CONFIRM". The booking is confirmed, the attendee gets the normal email, the calendar event is created, and the history shows source `REPLY`. Repeat with "DECLINE too busy that week".

**Delivery**: plan.md slice 6. Depends on T001 to T003 (Confirm/Decline extraction). Must not merge before the security review gate.

### Tests for User Story 3

- [X] T080 [P] [US3] Add `packages/features/booking-replies/lib/commands/ReplyCommandService.confirm.test.ts` with fakes: host CONFIRM on a pending booking calls `confirmOrDeclineBooking` with source `REPLY`; attendee CONFIRM is refused with the message saved and relayed (FR-012, FR-043); confirmed booking returns `REFUSED_ALREADY_DONE`; a booking not waiting returns `REFUSED_NOT_WAITING`; the web-app/reply race leaves one set of effects (contracts/reply-commands.md §6)
- [X] T081 [P] [US3] Add `packages/features/booking-replies/lib/commands/ReplyCommandService.decline.test.ts`: host DECLINE with a reason passes the reason through; the stored reason is limited to 500 characters (`BookingConversationMessage.commandReason`); attendee DECLINE is refused (FR-011, FR-014)

### Implementation for User Story 3

- [X] T082 [US3] Add the CONFIRM and DECLINE branches to `packages/features/booking-replies/lib/commands/ReplyCommandService.ts`, calling `confirmOrDeclineBooking` from `packages/features/bookings/lib/confirmOrDecline/` (T001) with source `REPLY` and the sender address (FR-014; research.md §3). Store the DECLINE reason in `BookingConversationMessage.commandReason`
- [X] T083 [US3] Make the notice for a host on a booking still waiting for confirmation include Confirm and Decline controls. Use the same action links the request email already uses (find the existing builder in `packages/emails/`). Extend `packages/emails/templates/booking-reply-notice-email.ts` with the controls prop (FR-016; spec US3 scenario 5)
- [X] T084 [US3] Add the confirm and decline strings to `packages/i18n/locales/en/common.json`: `REFUSED_NOT_WAITING`, the Confirm and Decline control labels, and the "already confirmed" notice
- [ ] T085 [US3] Add `packages/features/booking-replies/lib/service/InboundReplyService.confirm.integration-test.ts` covering US3 scenarios 1 to 4, and assert that the `BookingAudit` row for each command has source `REPLY` (FR-015)

**Checkpoint**: Host can confirm or decline by reply with the same effects as the buttons; attendees cannot.

---

## Phase 6: User Story 4 - Seated event: one conversation per time slot (Priority: P3)

**Goal**: On a seated event, all seats in one slot share one Conversation, and visibility follows the event type's Show attendees setting.

**Independent Test**: Seated event, three seats in one slot, Show attendees on. Host replies with a pre-read link; all three seats receive it. One seat asks a question; the host and other seats receive it. Repeat with Show attendees off and confirm seats do not learn each other's identities.

**Delivery**: plan.md slices 5 and 6.

### Tests for User Story 4

- [X] T086 [P] [US4] Add seated cases to `packages/features/booking-replies/lib/sender/identifySender.test.ts`: an address matching one seat gives `SEAT_ATTENDEE`; an address matching two seats in the same seated event gives `SEAT_ATTENDEE` with `ambiguous = true` (spec decision 11)
- [X] T087 [P] [US4] Add seated cases to `packages/features/booking-replies/lib/relay/relayRecipients.test.ts`: Show attendees on and off; with it off, the "In this conversation" list for a host message contains only the host and the sender (FR-042; SC-006)
- [X] T088 [P] [US4] Add `packages/features/booking-replies/lib/visibility/conversationVisibility.test.ts`: with Show attendees off a seat attendee sees only host messages and their own; with it on, all messages of the slot. No seat attendee's address is revealed to another (FR-024, FR-042; SC-006)

### Implementation for User Story 4

- [X] T089 [US4] Extend `identifySender` in `packages/features/booking-replies/lib/sender/identifySender.ts` for seat matching with the `ambiguous` flag
- [X] T090 [US4] Extend `relayRecipients` in `packages/features/booking-replies/lib/relay/relayRecipients.ts` for seated Show attendees on and off (FR-024)
- [X] T091 [US4] Extend `commandPolicy` in `packages/features/booking-replies/lib/commands/commandPolicy.ts` to return `REFUSED_AMBIGUOUS_SEAT`, and add the notice text asking the sender to use their seat's own link (FR-016; contracts/reply-commands.md §5)
- [X] T092 [US4] Add `findByIdWithSeatsForReply(id)` to `packages/features/booking-replies/lib/repositories/BookingReplyRepository.ts`. It loads the booking's seats and attendee emails in one query with `select` (no N+1)
- [X] T093 [US4] Create `packages/features/booking-replies/lib/visibility/conversationVisibility.ts`: a pure function that filters messages for a given viewer type and applies the Show attendees rule. It also excludes `OUTSIDE` messages from attendee views (decision recorded below)
- [X] T094 [US4] Use `conversationVisibility` in the attendee Conversation section (T064) and in the host panel (T061) so seat privacy is enforced in both places (FR-042)
- [ ] T095 [US4] Add `packages/features/booking-replies/lib/service/InboundReplyService.seated.integration-test.ts` covering US4 scenarios 1 to 4

**Checkpoint**: Seated events work with Show attendees on and off; no seat attendee can see another's identity or messages when off (SC-006).

---

## Phase 7: User Story 5 - A forwarded or assistant reply reaches the host (Priority: P3)

**Goal**: A reply from an address that is not on the booking reaches the host, labelled with that address. Attendees do not receive it. Commands from that address are not run.

**Independent Test**: Forward a booking email to an address not on the booking. Reply to the forwarded message with "Tom is out Friday, can we move this?". The host receives it labelled "from <address>"; attendees do not.

**Delivery**: plan.md slice 5 (relay) and slice 6 (command refusal).

### Tests for User Story 5

- [X] T096 [P] [US5] Add `packages/features/booking-replies/lib/service/InboundReplyService.outside.integration-test.ts` covering US5 scenarios 1 and 2: outside reply is saved with sender type `OUTSIDE` and relayed to the host only; outside "CONFIRM" and "CANCEL" run nothing and are stored as messages (FR-011, FR-020)

### Implementation for User Story 5

- [X] T097 [US5] Show the sender label "from <address>" for `OUTSIDE` messages in `packages/emails/templates/booking-reply-relay-email.ts` and in the host Conversation panel (FR-018, US5 scenario 1). Add the label key to `packages/i18n/locales/en/common.json`
- [X] T098 [US5] Confirm that `conversationVisibility` (T093) hides `OUTSIDE` messages from attendee views and shows them to the host (FR-020)

**Checkpoint**: Outside messages reach the host only, with the sender address visible, and never run commands.

---

## Phase 8: User Story 6 - Hosts control whether booking emails accept replies (Priority: P3)

**Goal**: A host can turn Booking Replies off for all emails or for one event type. Booking emails then carry no reply address, and replies to older emails get the "no longer accepts replies" notice.

**Independent Test**: Turn off the host setting, create a booking and confirm its email has no reply address. Reply to an older email and confirm the sender gets "This address no longer accepts replies" and nothing is relayed.

**Delivery**: plan.md slice 4 (outgoing side) and slice 6 (settings UI).

### Tests for User Story 6

- [ ] T099 [P] [US6] Add `packages/features/booking-replies/lib/service/InboundReplyService.optout.integration-test.ts` covering: host setting off means the reply gets the notice with nothing saved or relayed (FR-017); a deleted booking gets the same notice (spec edge case); an unset inbound domain means no processing (FR-032); an unrecognised address with no reference gets no notice (decision 6)
- [ ] T100 [P] [US6] Add a settings test for the host toggle default (`bookingRepliesEnabled` true for a new account, FR-030) in the existing settings test location for `general-view.tsx`

### Implementation for User Story 6

- [X] T101 [US6] In `InboundReplyService` (`packages/features/booking-replies/lib/service/InboundReplyService.ts`), add the notice branch when `isBookingRepliesEffective` is false or the booking is missing: send "This address no longer accepts replies" with nothing saved or relayed, and record `InboundStatus.NOTICE_SENT` on the record (FR-017; `data-model.md` "State transitions")
- [X] T102 [US6] Add the host toggle "Let people reply to booking emails" in `apps/web/modules/settings/my-account/general-view.tsx` with `SettingsToggle`, default on, bound to `User.bookingRepliesEnabled` (`data-model.md` `User.bookingRepliesEnabled`; FR-030)
- [X] T103 [US6] Add `bookingRepliesEnabled` as an optional field to the existing user-settings update handler in `packages/trpc/server/routers/viewer/` (find it first). The field is optional so the API stays non-breaking (`api-no-breaking-changes`)
- [X] T104 [US6] Add the event-type toggle "Booking Replies" on the Advanced tab in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, default on, bound to `EventType.bookingRepliesEnabled` (`data-model.md` `EventType.bookingRepliesEnabled`; FR-031)
- [X] T105 [US6] Add `bookingRepliesEnabled` as an optional field to the event-type update handler under `packages/trpc/server/routers/viewer/eventTypes/` (find it first), keeping the input schema optional
- [X] T106 [US6] Add the toggle labels and help text to `packages/i18n/locales/en/common.json`
- [X] T107 [US6] Check that `packages/lib/getReplyToHeader.test.ts` (T026) covers the case where the host or event-type setting is off, so no reply address is written (FR-033)

**Checkpoint**: Opt-out works from both settings screens, and old emails get the notice without any processing.

---

## Phase 9: User Story 7 - Operator sets up and troubleshoots inbound email (Priority: P4)

**Goal**: An operator connects Postmark, Mailgun, SendGrid or a raw MIME channel, checks the admin page for the last 50 inbound records, and retention deletes records after 30 days.

**Independent Test**: Configure one hosted provider and send a test reply. Open the admin page and see the reply in the last-50 list with its status. Send a request with a wrong secret and confirm it is rejected and not stored.

**Delivery**: plan.md slice 5 (remaining channels, cleanup) and slice 6 (admin page).

### Tests for User Story 7

- [X] T108 [P] [US7] Add `apps/web/app/api/booking-replies/inbound/mailgun/route.test.ts`: valid signature accepted; bad signature 401 with nothing stored; timestamp older than 15 minutes 401 (FR-035; contracts/inbound-email.md §2)
- [X] T109 [P] [US7] Add `apps/web/app/api/booking-replies/inbound/sendgrid/route.test.ts`: both basic auth and the path secret are required; a missing or wrong one gives 401 (FR-035; contracts/inbound-email.md §3)
- [ ] T110 [P] [US7] Add `apps/web/app/api/booking-replies/inbound/raw/route.test.ts`: bearer key compared in constant time, 401 on a wrong key, 413 above the body limit, and 404 when the parser dependency is not approved (contracts/inbound-email.md §4)
- [X] T111 [P] [US7] Add `packages/features/booking-replies/lib/inbound/adapters/mailgun.test.ts`, `sendgrid.test.ts` and `rawMime.test.ts`. Cover recipients from `envelope.to` when `to` is ambiguous, and SPF, DKIM and DMARC read into the record only (FR-040)
- [ ] T112 [P] [US7] Add `packages/features/booking-replies/lib/service/InboundEmailRecord.admin.integration-test.ts` asserting the admin list returns no body fields and at most 50 rows (FR-038, FR-039)
- [X] T113 [P] [US7] Add `packages/features/tasker/tasks/inboundEmailCleanup.test.ts`: rows older than 30 days are deleted and newer rows remain (FR-039; `InboundEmailRecord.createdAt` in `data-model.md`)

### Implementation for User Story 7

- [X] T114 [US7] Create `packages/features/booking-replies/lib/inbound/adapters/mailgun.ts` mapping the Mailgun form fields to `InboundEmailDto` and preferring `stripped-text` (contracts/inbound-email.md §2). Mailgun replays are caught by the 15-minute window and the unique `InboundEmailRecord.providerMessageId`, so no separate token store is added (decision recorded below)
- [X] T115 [US7] Create the route `apps/web/app/api/booking-replies/inbound/mailgun/route.ts` using `verifyProviderRequest` (T033) and the same gate, record and enqueue flow as T059
- [X] T116 [P] [US7] Create `packages/features/booking-replies/lib/inbound/adapters/sendgrid.ts` (contracts/inbound-email.md §3) and the route `apps/web/app/api/booking-replies/inbound/sendgrid/[secretPath]/route.ts`, requiring basic auth and the path secret
- [ ] T117 [GATE] [US7] Install `postal-mime` for the raw channel only after dependency approval (CLAUDE.md "Ask first"; research.md §8). Until approved, do not add the dependency and make the raw route return 404
- [ ] T118 [US7] Create `packages/features/booking-replies/lib/inbound/adapters/rawMime.ts` using `postal-mime` (after T117). It enforces the body limit, never stores bodies, and reads `Authentication-Results` for the log (contracts/inbound-email.md §4)
- [ ] T119 [US7] Create the route `apps/web/app/api/booking-replies/inbound/raw/route.ts` with bearer auth, 413 above the limit, and 404 when the dependency is not approved
- [X] T120 [US7] Confirm that all four routes accept mail whichever `BOOKING_REPLIES_PROVIDER` is labelled (FR-036). The label only changes what the admin page shows. Add a route test asserting this
- [X] T121 [US7] Create `packages/features/tasker/tasks/inboundEmailCleanup.ts` deleting `InboundEmailRecord` rows older than 30 days through `InboundEmailRecordRepository.deleteOlderThan`, and register it in the Tasker registry confirmed in T004 so the existing cron runs it (research.md §12)
- [X] T122 [US7] Create the admin view `apps/web/modules/settings/admin/booking-replies-view.tsx` showing the configured provider, inbound domain, provider setup steps and the last 50 records with status and reason (FR-038; contracts/inbound-email.md "Admin visibility")
- [X] T123 [US7] Create the admin route `page.tsx` under `apps/web/app/` next to the existing admin settings pages, doing the instance-admin permission check in `page.tsx`, never in `layout.tsx` (CLAUDE.md "Put permission checks in page.tsx")
- [X] T124 [US7] Add the provider setup-step strings and admin labels to `packages/i18n/locales/en/common.json`
- [X] T125 [US7] Add `packages/features/booking-replies/lib/inbound/adapters/` tests for the duplicate-delivery path (FR-029): the same `providerMessageId` from two providers is stored once per provider and a second delivery returns 200 without a second relay

**Checkpoint**: All four channels authenticate, store and enqueue; the admin page shows the last 50 records; retention runs.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, privacy checks, and the gates that block merging.

- [X] T126 [P] Check that no `packages/features/booking-replies/` logger call or `apps/web/app/api/booking-replies/` log line includes a message body, subject with personal data or header values beyond the rule keys (FR-041); add a test that asserts the logged keys
- [X] T127 [P] Check the new code for `as any`, `include` in Prisma queries, `TRPCError` outside `packages/trpc`, barrel imports and imports from `@calcom/trpc` inside `packages/features/` (CLAUDE.md "Don't" list)
- [ ] T128 [P] Confirm every UI string added in this feature goes through `t()` and has a key in `packages/i18n/locales/en/common.json`
- [ ] T129 Run `TZ=UTC yarn vitest run packages/features/booking-replies packages/features/bookings/lib/confirmOrDecline packages/lib/getReplyToHeader.test.ts` and confirm the new code meets the 80% coverage target (`testing-coverage-requirements`)
- [X] T130 Run `yarn type-check:ci --force` and `yarn biome check --write .`, and fix any failures before pushing (CLAUDE.md "Before pushing")
- [ ] T131 Walk through quickstart.md Scenarios 1 to 9 against a local instance and record the result of each
- [ ] T132 [GATE] Request the security review of spec decision 2 (forged sender with a known reply address). Slice 6 (US2 and US3 commands) must not merge before it is recorded
- [ ] T133 [GATE] Record PM confirmation of spec decision 3 (Show attendees off versus Flow D) before the design partner call on 2027-03-15. Until then, follow FR-024 as written

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T003 must land before any task that calls `confirmOrDeclineBooking` (T082).
- **Foundational (Phase 2)**: Depends on Setup. Schema tasks T006 to T010 are gated on approval. BLOCKS all user stories.
- **User Story 1 (Phase 3)**: Depends on Phase 2. The MVP.
- **User Stories 2 to 7 (Phases 4 to 9)**: Depend on Phase 2. US2 extends `InboundReplyService` from US1, so US1 must be done first. US3 depends on US2's `ReplyCommandService`. US4 and US5 extend US1's relay and sender code. US6 extends `InboundReplyService` (T101). US7 reuses the Postmark pattern from US1.
- **Polish (Phase 10)**: Depends on all wanted stories. T132 blocks merging slice 6.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories.
- **US2 (P2)**: Needs US1's `InboundReplyService` (T056).
- **US3 (P2)**: Needs US2's `ReplyCommandService` (T073) and Setup T001 to T003.
- **US4 (P3)**: Needs US1's relay and sender code. Independent of US2 and US3.
- **US5 (P3)**: Needs US1 and the visibility rule from US4 (T093, T098).
- **US6 (P3)**: Needs US1 and the notice branch from T101.
- **US7 (P4)**: Needs US1's record and enqueue flow. The raw channel (T117 to T119) is gated on approval.

### Within Each User Story

- Tests are written first and must fail before the implementation they cover.
- Pure rules before services; services before routes; routes before UI.

### Parallel Opportunities

- Setup: T003, T004 and T005 in parallel.
- Foundational: T012, T013, T014, T015, T016, T017, T018 and T027 in parallel once the schema gate clears.
- US1 tests T034 to T042 in parallel. Pure parse and rule tasks T043, T045 and T046 in parallel.
- US2 and US3 tests in parallel with each other once US1 is merged.
- US7 route tests T108 to T113 in parallel. Mailgun and SendGrid adapters in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "htmlToText.test.ts (T034)"
Task: "stripQuotedHistory.test.ts (T035)"
Task: "identifySender.test.ts (T036)"
Task: "relayRecipients.test.ts (T037)"

# Pure rules together:
Task: "htmlToText.ts (T043)"
Task: "truncateBodyText.ts (T045)"
Task: "isAutomatedMessage.ts (T046)"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup), including the Confirm/Decline refactor T001 to T003 so it can ship on its own.
2. Complete Phase 2 (Foundational). This needs the schema approval (T006 to T010).
3. Complete Phase 3 (US1): replies saved and relayed through the Postmark channel.
4. **STOP and VALIDATE**: run quickstart.md Scenarios 1, 2, 3 and 4.

### Incremental Delivery (follows plan.md delivery slices)

1. Slice 1: Setup T001 to T003 (refactor, no behaviour change)
2. Slice 2: T006 to T013 (schema, seed, flag, audit source). Gated.
3. Slice 3: pure parts of Phase 2 and Phase 3 (T014 to T018, T034 to T040, T043 to T049)
4. Slice 4: outgoing address and relay email (T025 to T028, T052 to T055, T107)
5. Slice 5: inbound channels and persistence (T029, T033, T056 to T060, T114 to T125). Messages saved and relayed; no commands. Mailgun and SendGrid routes can split out, and raw is gated on approval
6. Slice 6: commands and settings UI (Phases 4 to 8, plus T061 to T064 for the panel). Gated on T132 and T133

Each slice is intended to stay under the repo's 500-line and 10-file limit. Slice 6 is likely to exceed this and should be split further (for example CANCEL, then CONFIRM and DECLINE, then settings UI) when PRs are cut. Splitting into PRs happens after this step, not here.

---

## Decisions Recorded During Task Generation

No one was available to answer, so these choices were made here and are reversible:

1. **Confirm/Decline refactor placed in Setup.** It is shared by US3 and makes no behaviour change, so it is done first (plan.md slice 1).
2. **Schema and dependency tasks are marked [GATE].** They can be written and tested, but merging waits for approval (CLAUDE.md "Ask first"; plan.md "Decisions that need a human"). The raw MIME route returns 404 until `postal-mime` is approved (research.md §8).
3. **`getReplyToHeader` takes the reply address as a parameter (T025).** `packages/lib` must not import `packages/features`, so the caller computes the address. This departs from research.md §2, which implied `getReplyToHeader` would compute it.
4. **`isBookingRepliesEffective` added (T017)** as a pure file in the feature slice. It is not in plan.md's tree, but the four-input rule (FR-030 to FR-032) is needed in several places.
5. **Attendee views hide `OUTSIDE` messages (T098).** Those messages are relayed to the host only (FR-020), and FR-042 says no one may see more than the relay gave them.
6. **Mailgun replay guard uses the 15-minute window and the unique `providerMessageId` (T114), not a separate token store.** The contract asks to reject a repeated Mailgun `token`. The unique record key already stops a replayed message from being processed twice, and a token store would need another table, which would need its own approval.
7. **FR-004 References fallback is deferred.** research.md §1 defers matching by `In-Reply-To` and `References`, because the system does not keep outgoing `Message-ID`s today. Only the recipient token and the subject `[#<bookingId>]` fallback are built. This is a known gap against FR-004 and needs a follow-up with its own schema approval.
8. **Attendee page location and the booking details panel file** are left to T061 and T064 to confirm in the codebase, as plan.md allows.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [GATE] tasks need a human approval recorded before merge
- Each user story phase is independently testable against its "Independent Test" line
- Avoid: vague tasks, same-file conflicts between parallel tasks, and cross-story dependencies not listed above

## Implementation Status (recorded by /speckit-implement)

Checked items are implemented and unit-tested, or written to the repo convention. Unchecked items are open:

- **T028, T064, T074, T085, T095, T099, T110, T112, T128, T129**: partial or not verified. Reply addresses are not yet passed into outgoing booking emails (T028); the attendee Conversation identity is an unverified `?email=` parameter (T064, see the security note below); no `BookingAudit` row is written on the reply cancel path because the existing cancel handler does not write one (T074, T085); seated and opt-out integration cases and the raw-channel bearer tests are not written (T095, T099, T110); the admin repository test covers the 50-row list (T112); UI string coverage and coverage percentage were not measured (T128, T129).
- **T117, T118, T119**: `postal-mime` was not installed because the dependency needs approval. The raw route returns 404 and `rawMime.ts` was not written.
- **T131**: quickstart scenarios need a running app and database, which were not available.
- **T132, T133**: human gates (security review and PM confirmation). They cannot be completed by an agent.

Deviations recorded during implementation (reversible):

1. `bookingReplyInbound` payload carries the normalised message as well as `inboundEmailRecordId`. Bodies are not stored on `InboundEmailRecord` (FR-039), so the task would otherwise have nothing to process. The body therefore lives in the Tasker `Task` row until the task completes and is cleaned up. Review this against FR-039.
2. Retry uses the Tasker's fixed interval (`minRetryIntervalMins`, `maxAttempts`), not exponential backoff (FR-037).
3. A seat attendee's CANCEL calls `handleCancelBooking` with `seatReferenceUid`, which is the path the seat Cancel link already takes, rather than calling `cancelAttendeeSeat` directly.
4. `findByIdWithSeatsForReply` (T092) is folded into `findByIdForReply`, which already selects seats.
5. The CONFIRM/DECLINE tests live in `ReplyCommandService.confirm.test.ts`, which covers DECLINE too (T081).
6. Pipeline tests (`InboundReplyService.integration-test.ts`) use fake repositories and mock only outbound effects, so they run without a database.
7. A message to a booking that no longer exists is rejected without a notice, because the notice needs a booking card (spec edge case, FR-017).
8. The Confirm status write is conditional (`status != ACCEPTED`) and a lost race maps to `REFUSED_ALREADY_DONE`. Calendar events are still created before that write, so a truly simultaneous confirm can still duplicate calendar side effects. Closing that needs a claim-first step.

Security note (T064): the attendee Conversation section trusts an email query parameter. Before this section is enabled, replace it with a per-booking secret link or an authenticated check.
