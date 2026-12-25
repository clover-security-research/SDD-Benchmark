# Tasks: Booking Replies

**Input**: Design documents from `specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md's Testing section and Constitution Check require unit, integration and route tests for new code (testing-coverage-requirements, 80%+). No TDD ordering is mandated, so tests sit beside the code they cover.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Citations**: A task that implements a constrained field cites it as `data-model.md: Entity.field`. Length limits and similar rules are enforced in application code, because Prisma `String` columns do not enforce them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1 to US6). Only used in user story phases.
- Every description names the exact file path.

## Path Conventions

- Domain slice: `packages/features/booking-replies/`
- Shared utilities and DTOs: `packages/lib/`
- Schema and migrations: `packages/prisma/`
- Email templates: `packages/emails/src/templates/`
- tRPC routers (thin, `TRPCError` only here): `packages/trpc/server/routers/viewer/bookings/`
- Routes and UI: `apps/web/app/` and `apps/web/modules/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration surface that every later phase reads. No new dependencies (research D-4).

- [ ] T001 Add empty `BOOKING_REPLIES_DOMAIN`, `BOOKING_REPLIES_PROVIDER`, `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_USERNAME`, `BOOKING_REPLIES_SENDGRID_PASSWORD` and `BOOKING_REPLIES_OWN_SERVER_SECRET` entries to `.env.example` (research D-1)
- [ ] T002 [P] Create `packages/lib/getBookingRepliesConfig.ts` that reads the `BOOKING_REPLIES_*` variables and returns `enabled: false` when `BOOKING_REPLIES_DOMAIN` is unset (FR-031). Secrets are read only by server-side verifiers, never returned in the config object used by UI. Add `packages/lib/getBookingRepliesConfig.test.ts`

**Checkpoint**: Config reader exists and the feature is off by default.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, reply-address primitives, DTOs, settings resolution, repositories, DI wiring and Tasker scaffolding. No user story can start before this phase completes.

**⚠️ CRITICAL**: The schema change needs reviewer sign-off before the migration PR is merged (plan.md Constitution Check, "Ask before schema changes").

- [ ] T003 Edit `packages/prisma/schema.prisma`: add enums `BookingReplySenderKind` (HOST, ATTENDEE, GUEST, SEAT_ATTENDEE, OUTSIDE), `BookingReplyCommand` (CANCEL, CONFIRM, DECLINE), `BookingReplyCommandResult` (APPLIED, REFUSED_NOT_PERMITTED, FAILED, NOT_APPLICABLE), `BookingReplyProvider` (POSTMARK, MAILGUN, SENDGRID, OWN_SERVER), `InboundEmailStatus` (QUEUED, PROCESSED, IGNORED, FAILED), `BookingReplyMatchMethod` (REPLY_TOKEN, BOOKING_NUMBER_IN_SUBJECT, THREAD_REFERENCE) (data-model.md: "Enums (new)"). Add models `BookingConversation`, `BookingConversationMessage` and `InboundEmailRecord` with every field, relation and index in data-model.md. Add `Booking.conversationId` (SetNull, indexed; data-model.md: `Booking.conversationId`), `EventType.allowBookingReplies Boolean?` (data-model.md: `EventType.allowBookingReplies`) and `User.allowBookingReplies Boolean @default(true)` (data-model.md: `User.allowBookingReplies`). Cite the constrained fields `BookingConversation.token`, `BookingConversationMessage.truncated`, `BookingConversationMessage.attachmentsDropped`, `InboundEmailRecord.providerMessageId` (unique) and `InboundEmailRecord.attempts` in the model comments only where the schema needs them
- [ ] T004 Create the single squashed migration under `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` with `yarn prisma migrate dev --create-only --name booking_replies` (the form used by agents/rules/data-prisma-feature-flags.md), then run `yarn prisma generate`. Check the SQL contains the unique index on `InboundEmailRecord.providerMessageId` and the `(conversationId, relayed, createdAt)` index on `BookingConversationMessage` (data-model.md: `InboundEmailRecord.providerMessageId`, `BookingConversationMessage.relayed`)
- [ ] T005 [P] Create `packages/features/booking-replies/lib/address/generateReplyToken.ts`: 20 characters from a lowercase alphanumeric alphabet without ambiguous characters, generated with `crypto.randomBytes` (research D-2; data-model.md: `BookingConversation.token`). Add `generateReplyToken.test.ts` covering length, alphabet and uniqueness over a large sample
- [ ] T006 [P] Create `packages/features/booking-replies/lib/address/buildReplyAddress.ts` (builds `reply+<token>@<domain>`) and `parseReplyAddress.ts` (extracts the token from an address on the reply domain, rejecting anything that does not match `^[a-z0-9]{20}$`; data-model.md: `BookingConversation.token`). Add tests for both files
- [ ] T007 [P] Create `packages/lib/dto/BookingConversationMessageDto.ts` and `packages/lib/dto/InboundEmailRecordDto.ts` with Zod schemas. The message DTO maps `BookingConversationMessage.senderKind`, `senderEmail`, `senderName`, `body`, `truncated`, `attachmentsDropped`, `command`, `commandResult`, `commandFailureReason`, `relayed`, `relayPausedByCap` and `createdAt`. The inbound DTO maps `InboundEmailRecord.provider`, `fromAddress`, `toAddresses`, `subject`, `status`, `ignoredReason`, `matchedBy`, `error` and `createdAt`. Neither DTO carries credentials or secrets. No Prisma types leak out (data-dto-boundaries)
- [ ] T008 Create `packages/features/booking-replies/services/BookingReplySettingsService.ts`: effective setting = `User.allowBookingReplies AND (EventType.allowBookingReplies ?? true)`, so a host "off" overrides an event type "on" (research D-14; data-model.md: `User.allowBookingReplies`, `EventType.allowBookingReplies`). Add `BookingReplySettingsService.test.ts` with all four host/event-type combinations
- [ ] T009 Create `packages/features/booking-replies/repositories/PrismaBookingConversationRepository.ts`: find by id, find by token, create, attach a booking to a conversation by setting `Booking.conversationId` (data-model.md: `Booking.conversationId`), and find bookings by event type and start time for a seated slot. Use `select` only, with no business logic
- [ ] T010 [P] Create `packages/features/booking-replies/repositories/PrismaBookingConversationMessageRepository.ts`: create a message, list the latest N messages of a conversation with `select`, and count messages with `relayed = true` for a conversation in the current UTC day (data-model.md: `BookingConversationMessage.relayed`, `BookingConversationMessage.conversationId`)
- [ ] T011 [P] Create `packages/features/booking-replies/repositories/PrismaInboundEmailRecordRepository.ts`: create a `QUEUED` record, find by `providerMessageId`, update `status`, `attempts` and `error` (data-model.md: `InboundEmailRecord.status`, `InboundEmailRecord.attempts`), list the last 50 by `createdAt`, and delete records older than 30 days (data-model.md: `InboundEmailRecord.createdAt`). A unique-constraint violation on `providerMessageId` is returned as a duplicate result, not thrown (data-model.md: `InboundEmailRecord.providerMessageId`)
- [ ] T012 [P] Create `packages/features/booking-replies/repositories/PrismaBookingReplyBookingRepository.ts`: select-only lookups for the reply path. Booking by id, by conversation id, by booking number, by attendee email, plus the host's account email and verified secondary emails
- [ ] T013 Create DI wiring under `packages/features/booking-replies/di/`: `tokens.ts`, one `*.module.ts` per repository and per service (`BookingReplySettingsService.module.ts`, etc.) using `bindModuleToClassOnToken`, and `BookingReplySettings.container.ts`. Import the new tokens into the central `packages/features/di/tokens.ts`. Use no manual `new` for services (patterns-dependency-injection)
- [ ] T014 Create the Tasker core under `packages/features/booking-replies/lib/tasker/`: `types.ts` (ITasker interface and payload type carrying only `inboundEmailRecordId`, never the body; FR-035), `BookingReplyTasker.ts`, `BookingReplyTriggerTasker.ts` and `BookingReplySyncTasker.ts`. The sync variant runs inline when `ENABLE_ASYNC_TASKER` is `"false"` (research D-5; data-model.md: `InboundEmailRecord.attempts`)
- [ ] T015 Create `packages/features/booking-replies/lib/tasker/trigger/config.ts` (queue, machine, and 3 attempts with increasing delay, following `packages/features/calendars/lib/tasker/trigger/config.ts`; FR-036; data-model.md: `InboundEmailRecord.attempts`), `trigger/schema.ts` (Zod payload with `inboundEmailRecordId`) and `trigger/process-inbound-reply.ts`, a `schemaTask` that loads its container with a dynamic import inside `run`

**Checkpoint**: Foundation ready. Schema is migrated and generated, reply-address primitives, settings resolution, repositories, DI and the Tasker exist. User stories can now start.

---

## Phase 3: User Story 1 - A reply to a booking email reaches everyone on the booking (Priority: P1) 🎯 MVP

**Goal**: Booking emails carry a per-booking reply address. An authenticated own-server reply is matched by token, saved as a message and relayed to the other participants. The Conversation panel shows it.

**Independent Test**: Book an event, reply to the confirmation email with a plain sentence via the own-server path. Verify that the host and every other participant receive a relay email, and the message shows in the host Bookings details and on the attendee booking page.

### Outbound reply address

- [ ] T016 [US1] Create `ensureConversationForBooking` in `packages/features/booking-replies/services/BookingConversationService.ts`: on a booking's first email, create a `BookingConversation` with a generated token and set `Booking.conversationId`. It is a no-op when a conversation already exists. It returns nothing when the feature is off (FR-031) or the effective setting is off (FR-030, via `BookingReplySettingsService`). Cite `BookingConversation.token`, `Booking.conversationId`. Add `BookingConversationService.test.ts`
- [ ] T017 [US1] Attach the reply address to booking emails. Find where `customReplyToEmail` is set on `CalendarEvent` for booking emails (`packages/features/`, `packages/emails/`) and set it to `buildReplyAddress(...)` when a conversation resolves. The sending path, SMTP and `From` stay unchanged (FR-001, FR-002, FR-038; research D-8). Record in the PR description that a host's custom reply-to is replaced by the booking reply address for these emails (research D-8). Add tests: feature on gives the address, feature off gives the unchanged header
- [ ] T018 [US1] Resolve the booking number shown in the Bookings list (research D-8 UNVERIFIED). Record the field in research.md D-8 and append ` [#<booking number>]` to booking email subjects (FR-003; contracts/outbound-email.md). Add a test that the suffix is present on all six booking email types
- [ ] T019 [US1] Persist the outbound `Message-ID` of each booking email (contracts/inbound-email.md, matching step 3; research D-8 UNVERIFIED). First check whether it is already stored. If it is not, add a storage place and record it in data-model.md and research.md before implementing. Blocks US4 thread-reference matching

### Inbound (own-server path first)

- [ ] T020 [US1] Create `packages/features/booking-replies/lib/inbound/NormalizedInboundEmail.ts`: type and Zod schema matching the own-server payload in contracts/inbound-email.md (`messageId`, `from.address` normalised to lowercase and trimmed, `to`, `subject`, `inReplyTo`, `references`, `text`, `html`, `attachmentCount`, `headers`, `auth`). Cite `InboundEmailRecord.fromAddress`, `InboundEmailRecord.toAddresses` and `InboundEmailRecord.subject` (truncate to 998 characters for storage). Add tests
- [ ] T021 [US1] Create `packages/features/booking-replies/lib/inbound/auth/verifyOwnServerSignature.ts`: HMAC-SHA256 of the raw body with `BOOKING_REPLIES_OWN_SERVER_SECRET`, compared in constant time, with a 15-minute timestamp window (research D-6). Add a timestamp-window helper that US5 Mailgun reuses. Add tests with a fixed clock
- [ ] T022 [P] [US1] Create `packages/features/booking-replies/lib/inbound/providers/ownServerNormalizer.ts`: maps the JSON payload to `NormalizedInboundEmail`, and returns an invalid-payload result for anything unparseable (contracts/inbound-email.md: 400 `invalid_payload`). Add tests
- [ ] T023 [US1] Create `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` (POST). It dispatches on the provider segment, verifies the path's authentication before any write, normalises, and calls `BookingReplyInboundService.accept`. Responses follow contracts/inbound-email.md: 401 `unauthorized`, 400 `invalid_payload`, 200 `accepted`, 200 `duplicate`, 500 `temporarily_unavailable`. Unknown providers return 404. Add `apps/web/app/api/booking-replies/inbound/[provider]/__tests__/route.test.ts` for the own-server path
- [ ] T024 [US1] Create `BookingReplyInboundService.accept` in `packages/features/booking-replies/services/BookingReplyInboundService.ts`: create an `InboundEmailRecord` with status `QUEUED` keyed by `providerMessageId`. A unique conflict returns duplicate and does not enqueue (FR-027). On success, enqueue through `BookingReplyTasker` and return before processing (FR-036). Store the provider's `auth` results in `InboundEmailRecord.authResults` for troubleshooting only, never to reject (FR-008). Cite `InboundEmailRecord.providerMessageId`, `InboundEmailRecord.status`, `InboundEmailRecord.authResults`. Add tests for the new and duplicate paths
- [ ] T025 [US1] Create the processing pipeline in `BookingReplyInboundService.process(inboundEmailRecordId)`, covering the token-match, ignore and notice paths. Steps: load the record. Match the token from `to` via `parseReplyAddress` and look up the `BookingConversation` (`matchedBy` = `REPLY_TOKEN`). An unknown token gives `IGNORED` with `ignoredReason` = `UNKNOWN_ADDRESS` and the `NO_LONGER_ACCEPTS_REPLIES` notice (FR-024). A booking whose effective setting is off gives `IGNORED` with `BOOKING_REPLIES_OFF` and the same notice. Errors store an error code only. Cite `InboundEmailRecord.status`, `InboundEmailRecord.ignoredReason`, `InboundEmailRecord.matchedBy`, `InboundEmailRecord.error`
- [ ] T026 [P] [US1] Create `packages/features/booking-replies/lib/inbound/isAutoGenerated.ts`: true for `Auto-Submitted` other than `no`, `Precedence: bulk|junk|list`, `X-Autoreply`, `X-Autorespond`, and mailer-daemon or postmaster senders. Matching mail gets `IGNORED` with `ignoredReason` = `AUTO_SUBMITTED` or `BOUNCE` (FR-025; research D-12; data-model.md: `InboundEmailRecord.ignoredReason`). Add tests
- [ ] T027 [P] [US1] Create `packages/features/booking-replies/lib/inbound/stripQuotedText.ts`: keeps only new text. Removes `>` quoted lines, "On … wrote:" blocks and `-- ` signatures. Converts HTML-only bodies to plain text. Empty result gives `IGNORED` with `NO_NEW_TEXT` (FR-005, FR-028). Add fixture tests for US1 scenarios 3 and 5 and for the quoted-command case
- [ ] T028 [P] [US1] Create `packages/features/booking-replies/lib/sender/resolveSender.ts`: resolves the sender from the normalised From address only, as HOST (account or verified secondary email via `VerifiedEmail`), ATTENDEE, GUEST or SEAT_ATTENDEE (`Attendee.email` on the booking), or OUTSIDE (FR-008). Cite `BookingConversationMessage.senderKind`, `BookingConversationMessage.senderEmail` (normalised, lowercase, trimmed). Add tests
- [ ] T029 [P] [US1] Create `packages/features/booking-replies/lib/relay/buildRelayRecipients.ts` for non-seated bookings: every participant on the booking page except the sender. An OUTSIDE sender goes to the host only (FR-013, FR-015; research D-10). Build a `Map` by email once per message to stay linear (performance-avoid-quadratic). Add a property test that each recipient's roster is a subset of what that recipient can already see (SC-005)
- [ ] T030 [P] [US1] Create `packages/features/booking-replies/lib/relay/dailyRelayCap.ts`: count `relayed = true` messages in the conversation for the current UTC day, using native `Date` (performance-dayjs-usage). Above 50, save with `relayed = false` and `relayPausedByCap = true` (FR-026; data-model.md: `BookingConversationMessage.relayed`, `BookingConversationMessage.relayPausedByCap`). Add boundary tests at 50 and 51 and at the UTC midnight boundary
- [ ] T031 [US1] Create `BookingConversationService.saveMessage` in `packages/features/booking-replies/services/BookingConversationService.ts`: truncate `body` to 10,000 characters and set `truncated` only when the original was longer (FR-019; data-model.md: `BookingConversationMessage.body`, `BookingConversationMessage.truncated`). Set `attachmentsDropped` from `attachmentCount` (FR-018; data-model.md: `BookingConversationMessage.attachmentsDropped`). Store `senderKind`, normalised `senderEmail`, `senderName`, and the links `inboundEmailId`, `bookingId` and `attendeeId` (data-model.md: `BookingConversationMessage.inboundEmailId`, `BookingConversationMessage.bookingId`, `BookingConversationMessage.attendeeId`, all SetNull), with `command` null for now. Add tests
- [ ] T032 [US1] Create `packages/emails/src/templates/BookingReplyRelayEmail.tsx` with the props from contracts/outbound-email.md: message text, truncation note, attachment note ("N attachment(s) were not included."), booking details (title, time, location, links), "In this conversation" roster line, outside-sender line ("Forwarded by an address that is not on this booking: …") and the paused-cap note. Typed props only, no Prisma types
- [ ] T033 [US1] Add the relay send step to `BookingConversationService` and send one email per recipient through the existing email path. `From` display name is `<sender name> via Cal.diy`, or `<sender address> via Cal.diy` when the name is unknown. `Reply-To` is the booking reply address. Subject is `Re: <booking title> [#<booking number>]`. Set `relayed = true` on success. When the cap is hit, send RELAY_PAUSED to the host (FR-013, FR-014, FR-026; contracts/outbound-email.md). Log ids, status and provider only, never the body (FR-035). Cite `BookingConversationMessage.relayed`
- [ ] T034 [P] [US1] Create `packages/emails/src/templates/BookingReplyNoticeEmail.tsx` supporting kinds `NO_LONGER_ACCEPTS_REPLIES` (exact text "This address no longer accepts replies."), `COMMAND_FAILED` (props for the booking card and host-only actions) and `RELAY_PAUSED` (contracts/outbound-email.md, notice emails section)
- [ ] T035 [US1] Wire the message path into `BookingReplyInboundService.process`: after the ignore checks, resolve the sender (T028), build recipients (T029), check the cap (T030), save (T031) and relay (T033). Set `InboundEmailRecord.status` = `PROCESSED`, with `bookingId`, `conversationId` and `matchedBy` set. Commands are added in Phase 4. Cite `InboundEmailRecord.status`
- [ ] T036 [US1] Add `apps/web/app/api/booking-replies/inbound/[provider]/__tests__/` integration coverage for quickstart Scenario A and B (own-server, valid signature, relay, duplicate gives no second relay). Create `packages/features/booking-replies/services/BookingReplyInboundService.integration-test.ts` for the Prisma path

### Conversation panel (read and host send)

- [ ] T037 [US1] Create the tRPC conversation router under `packages/trpc/server/routers/viewer/bookings/conversation/`. A read procedure returns the booking's messages as `BookingConversationMessageDto` for the host. Use `TRPCError` only here and never expose `credential.key`
- [ ] T038 [US1] Add a host send procedure to the same router. It calls `BookingConversationService.sendFromHost`, which saves a `HOST` message and relays it through the same recipient rules as FR-013 to FR-016 (FR-017). Cite `BookingConversationMessage.body`, `BookingConversationMessage.senderKind`
- [ ] T039 [US1] Add the Conversation panel to the host Bookings details in `apps/web/modules/bookings/...`: message list plus a host send box. Translated strings only, following the Bookings view conventions (reference-file-locations.md)
- [ ] T040 [US1] Add a read-only Conversation panel to the attendee booking page in `apps/web/modules/booking/...`. It shows only messages that the attendee may see (FR-012, FR-037), and needs no account

### Translations

- [ ] T041 [US1] Add English strings for the relay email, notices, panel labels and the host send box to `packages/i18n/locales/en/common.json`. Failure codes map to translation keys, not to literal text

**Checkpoint**: User Story 1 works end to end on the own-server path. An attendee reply is saved, relayed to the other participants, and shown in both panels.

---

## Phase 4: User Story 2 - Cancel, confirm or decline by replying (Priority: P1)

**Goal**: A reply whose first word is CANCEL, CONFIRM or DECLINE runs the same effect as the matching email button. Only the host can confirm or decline.

**Independent Test**: Create a booking that requires confirmation. Reply "CONFIRM" as the host and verify the booking is confirmed and the calendar event is created. Reply "CANCEL feeling unwell" as an attendee on a confirmed booking and verify the cancellation and its reason.

### Confirm and decline extraction (pure refactor, plan PR 2)

- [ ] T042 [US2] Add characterization tests for the confirm and decline effects in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (attendee confirmation email, calendar update, webhooks, payment) before moving any code (research D-9 risk)
- [ ] T043 [US2] Extract the effect logic into `packages/features/bookings/services/BookingConfirmationService.ts`, with the DI module `packages/features/bookings/di/BookingConfirmationService.module.ts`. The service enforces that only the host may confirm or decline a booking that requires confirmation, for any caller (FR-011). `confirm.handler.ts` becomes a thin caller. Existing tests must pass unchanged
- [ ] T044 [US2] Add `BookingConfirmationService.test.ts` covering host success, attendee refusal (FR-011) and not-awaiting-confirmation

### Command grammar and permissions

- [ ] T045 [P] [US2] Create `packages/features/booking-replies/lib/command/parseCommand.ts`: takes the first non-empty line of the new text, splits off the first whitespace-delimited word and compares it case-insensitively to CANCEL, CONFIRM and DECLINE. The reason is the trimmed rest of that line for CANCEL and DECLINE. Punctuation makes the word a message (contracts/command-grammar.md, decision D-9a). Empty text gives no command (D-9b). Cite `BookingConversationMessage.commandReason` (500 characters maximum). Add tests for every row of the grammar table
- [ ] T046 [P] [US2] Create `packages/features/booking-replies/lib/command/commandPermissions.ts`: the permission matrix from FR-009 (HOST may run all three; ATTENDEE, GUEST and SEAT_ATTENDEE may run CANCEL only; OUTSIDE may run nothing). A refused command is treated as a message (FR-010). Cite `BookingConversationMessage.command`, `BookingConversationMessage.senderKind`. Add a test for every cell of the matrix
- [ ] T047 [P] [US2] Create `packages/features/booking-replies/lib/command/commandFailureCodes.ts` with the stable codes `BOOKING_ALREADY_ENDED`, `NOT_AWAITING_CONFIRMATION`, `CANCELLATION_NOT_ALLOWED` and `BOOKING_NOT_FOUND`, and map each to a translation key. Cite `BookingConversationMessage.commandFailureReason`

### Command execution

- [ ] T048 [US2] Create `packages/features/booking-replies/services/BookingReplyCommandService.ts`. CANCEL calls `BookingCancelService` (DI token `BOOKING_CANCEL_SERVICE`) with the reason, `actionSource` "email reply" and the sender address as `cancelledBy` (FR-020, FR-022). CONFIRM and DECLINE call `BookingConfirmationService` (FR-021). A command does nothing if its message already has a `commandResult` (contracts/command-grammar.md, Idempotency). Failures map to `commandFailureReason` codes. Cite `BookingConversationMessage.commandResult`, `BookingConversationMessage.commandFailureReason`, `BookingConversationMessage.commandReason`. Add unit tests with mocked services
- [ ] T049 [US2] Verify that the booking history records source "email reply" and the sender address for CANCEL, CONFIRM and DECLINE (FR-022). Confirm this through the `actionSource` passed in T048. Add a test
- [ ] T050 [US2] Wire commands into `BookingReplyInboundService.process`. Parse the first line (T045). If the sender may run the command (T046), run it (T048) and save the message with `command` and `commandResult`. Otherwise save it as a plain message with `command` null (FR-010). Applied commands are saved to the Conversation but not relayed as message text, because the cancel or confirm emails already notify people (decision recorded in tasks.md Notes). Cite `BookingConversationMessage.command`, `BookingConversationMessage.commandResult`
- [ ] T051 [US2] Send the COMMAND_FAILED notice with the booking card from the original request. Include Confirm and Decline actions only when the sender is the host and the booking still awaits confirmation (FR-023). Attendees get no action buttons. Extend `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`
- [ ] T052 [US2] Add `packages/features/booking-replies/services/BookingReplyCommandService.integration-test.ts` covering SC-003 (host CONFIRM matches the button outcome), SC-004 (attendee CONFIRM and DECLINE have no effect), CANCEL with reason and `cancelledBy`, and CANCELLATION_NOT_ALLOWED
- [ ] T053 [US2] Add English strings for command failure text and the Confirm and Decline actions to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 2 works. Commands match the email buttons, and non-host confirm or decline attempts have no effect.

---

## Phase 5: User Story 3 - A seated event has one conversation per time slot (Priority: P2)

**Goal**: All seats in the same time slot share one Conversation. Visibility of other seats follows the event type's "Show attendees" setting.

**Independent Test**: Set up a seated event with several seat attendees in one slot. The host's reply reaches every seat. One attendee's reply reaches the host and the other attendees when Show attendees is on, and the host only when it is off.

- [ ] T054 [US3] Verify the seated booking structure in `packages/features/bookings/lib/handleSeats/` (one `Booking` per seat or per slot). Record the answer in research.md D-3 before changing the design
- [ ] T055 [US3] Attach later seats to the existing slot conversation. In `ensureConversationForBooking`, for a seated event, find the bookings with the same `eventTypeId` and `startTime` and reuse their `conversationId` (FR-016; data-model.md: `Booking.conversationId`). Add tests
- [ ] T056 [US3] Handle removal from a slot. When a booking or seat is deleted, set its `Booking.conversationId` to null. Delete the `BookingConversation` only when no booking refers to it, so its messages cascade (data-model.md lifecycle; research D-3). Cite `Booking.conversationId`, `BookingConversationMessage` cascade. Add tests for one seat removed (conversation kept) and last seat removed (conversation deleted)
- [ ] T057 [US3] Extend `buildRelayRecipients` for seated slots (research D-10). With Show attendees on, the recipients are all seats plus the host, minus the sender. With it off, a host message goes to every seat, and a seat attendee's message goes to the host only, with the roster showing only the host and the recipient (FR-015, FR-016). Extend the SC-005 property test to seated fixtures with the setting on and off
- [ ] T058 [US3] Pass a per-recipient roster line into the relay send step (T033) and the relay template (T032), so each recipient sees the "In this conversation" list their own visibility allows (contracts/outbound-email.md)
- [ ] T059 [US3] Route CANCEL from a seat attendee to the seat cancel path `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, not the whole slot. The host's CANCEL still cancels the whole slot (spec Assumptions "Cancelling a seat"; research D-9). Add tests
- [ ] T060 [US3] Add `BookingReplyInboundService.seated.integration-test.ts` covering the four US3 acceptance scenarios: 20 seats with Show attendees on, a seat question reaching the host and other seats, Show attendees off for a seat reply (host only), and Show attendees off for a host reply (every seat)

**Checkpoint**: User Story 3 works. A seated slot shares one thread, and the visibility rules hold.

---

## Phase 6: User Story 4 - Forwarded and third-party replies are heard (Priority: P2)

**Goal**: A reply from an address that is not on the booking is relayed to the host only and cannot run commands. A reply whose token was stripped is still matched by booking number or thread reference.

**Independent Test**: Forward a booking email to an outside address. That address replies "Tom is out Friday, can we move this?" The host receives it marked with that address, and no other participant receives anything.

- [ ] T061 [US4] Relay outside-sender messages to the host only, with the "Forwarded by an address that is not on this booking" line in the relay template (FR-013; contracts/outbound-email.md; US4 scenario 1). Outside senders cannot run commands, so `commandPermissions` returns not permitted and the reply is saved as a message (FR-009). Cite `BookingConversationMessage.senderKind`, `BookingConversationMessage.senderEmail`. Add tests
- [ ] T062 [US4] Create `packages/features/booking-replies/lib/inbound/matchBooking.ts` implementing the FR-004 order: the reply token first, then the `[#<number>]` booking number in the subject, then a thread reference through the outbound Message-ID stored in T019. When the token and the booking number disagree, the token wins and `mismatchNote` is recorded (data-model.md: `InboundEmailRecord.matchedBy`, `InboundEmailRecord.mismatchNote`). If nothing matches, the record is `IGNORED` with `UNKNOWN_ADDRESS`, and the sender gets no notice when no token was present (contracts/inbound-email.md). Add unit tests for each step and for the mismatch case
- [ ] T063 [US4] Add the booking-number and thread-reference queries to `PrismaBookingReplyBookingRepository` (select only), used by T062
- [ ] T064 [US4] Add `matchBooking.integration-test.ts` covering US4 scenarios 1 to 4: outside-address relay, outside CANCEL not executed, subject-number match with the token stripped, and thread-reference match

**Checkpoint**: User Story 4 works. Forwarded replies are heard, and outsiders cannot act on bookings.

---

## Phase 7: User Story 5 - Operators connect the mail setup they already use (Priority: P2)

**Goal**: All four inbound paths (Postmark, Mailgun, SendGrid, own server) authenticate their own requests and stay live. The admin page shows setup and the last 50 inbound emails.

**Independent Test**: Configure the reply domain and one provider. Send a reply and verify it appears in the admin inbound list as `processed`. Switch `BOOKING_REPLIES_PROVIDER` and verify replies via the previous provider are still processed.

### Remaining inbound paths

- [ ] T065 [P] [US5] Create `packages/features/booking-replies/lib/inbound/auth/verifyPostmarkBasicAuth.ts` and `lib/inbound/providers/postmarkNormalizer.ts`. Basic credentials are compared in constant time with `BOOKING_REPLIES_POSTMARK_SECRET`. Verify Postmark's current inbound field names and header names against its documentation before coding (research D-6 UNVERIFIED; do not implement from memory). Add tests
- [ ] T066 [P] [US5] Create `packages/features/booking-replies/lib/inbound/auth/verifyMailgunSignature.ts` and `lib/inbound/providers/mailgunNormalizer.ts`. The HMAC-SHA256 of `timestamp + token` uses `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, with the 15-minute window from T021. Verify Mailgun's current field names against its documentation first (research D-6 UNVERIFIED). Add tests
- [ ] T067 [P] [US5] Create `packages/features/booking-replies/lib/inbound/auth/verifySendgridBasicAuth.ts` and `lib/inbound/providers/sendgridNormalizer.ts` for the Inbound Parse multipart form. The basic-auth pair is compared in constant time with `BOOKING_REPLIES_SENDGRID_USERNAME` and `BOOKING_REPLIES_SENDGRID_PASSWORD`. Verify SendGrid's current fields against its documentation first (research D-6 UNVERIFIED). Add tests
- [ ] T068 [US5] Register the three adapters in the route dispatch in `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`. Each path rejects bad authentication with 401 before any write (FR-033; US5 scenario 4). Extend `__tests__/route.test.ts` with one authenticated and one unauthenticated case per path, and with the rule that a rejected request writes no `InboundEmailRecord`

### Admin page

- [ ] T069 [US5] Create `apps/web/app/settings/admin/booking-replies/page.tsx`. The permission check goes in `page.tsx`, never in `layout.tsx` (CLAUDE.md). Confirm the admin route location against existing admin routes first (research D-15 UNVERIFIED)
- [ ] T070 [US5] Create the admin view under `apps/web/modules/settings/admin/booking-replies/views/`. It shows the provider label, the reply domain, setup steps for the chosen provider and the feature-off state when the domain is unset (US5 scenario 1). It never shows secrets (FR-032)
- [ ] T071 [US5] Add a tRPC or server query for the last 50 inbound emails through `PrismaInboundEmailRecordRepository` (T011), returning `InboundEmailRecordDto` (data-model.md: `InboundEmailRecord.createdAt`, `InboundEmailRecord.status`, `InboundEmailRecord.provider`). Add tests
- [ ] T072 [US5] Add `BookingReplyInboundService.providerSwitch.integration-test.ts`: after `BOOKING_REPLIES_PROVIDER` changes, replies through every path are still accepted and processed (FR-033; US5 scenario 3)
- [ ] T073 [US5] Add English strings for the admin page and the setup steps of each provider to `packages/i18n/locales/en/common.json`. The setup steps must let an operator finish in under 30 minutes (SC-008)

**Checkpoint**: User Story 5 works. Any of the four paths can be used, and the admin page shows the state.

---

## Phase 8: User Story 6 - Hosts control whether booking emails accept replies (Priority: P3)

**Goal**: A host can turn replies off for all event types in general settings, or per event type. Booking emails then carry no reply address, and replies get the notice.

**Independent Test**: Turn replies off for one event type, book it, and verify its emails carry no reply address. Reply to an earlier email and verify the sender gets the notice and nothing is relayed.

- [ ] T074 [P] [US6] Add the general setting "Let people reply to booking emails" in `apps/web/modules/settings/my-account/...`, with a tRPC mutation that updates `User.allowBookingReplies` (default on; FR-029; data-model.md: `User.allowBookingReplies`)
- [ ] T075 [P] [US6] Add the per-event-type "Booking Replies" control in `apps/web/modules/event-types/components/tabs/advanced/...` as a three-state control: follow the host (null), on or off. Persist `EventType.allowBookingReplies` through the event type update handler using `select` (FR-030; data-model.md: `EventType.allowBookingReplies`)
- [ ] T076 [US6] Add `BookingReplyEffectiveSetting.integration-test.ts` checking that with the effective setting off, the booking email carries no reply address (US6 scenarios 1 and 2) and a reply gets the `NO_LONGER_ACCEPTS_REPLIES` notice with nothing saved or relayed (FR-024; US6 scenario 3)
- [ ] T077 [US6] Add English strings for both settings and their helper text to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 6 works. Hosts control reply acceptance at both levels.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Retention, edge cases that span stories, logging audit, and validation.

- [ ] T078 [P] Create `apps/web/app/api/cron/booking-replies-cleanup/route.ts` that deletes `InboundEmailRecord` rows older than 30 days (FR-034; data-model.md: `InboundEmailRecord.createdAt`). Copy the authentication pattern of the existing cron routes exactly (research D-16 UNVERIFIED)
- [ ] T079 [P] Add an integration test for booking deletion. The conversation and its messages are removed when the last booking is removed (spec edge case "Booking deleted"; data-model.md lifecycle)
- [ ] T080 [P] Add an integration test for a reply to a booking created before this feature. The booking receives a reply address on its next email, with no backfill (spec Assumptions)
- [ ] T081 Add an end-to-end test for duplicate delivery and auto-reply loops. Zero extra relays and zero repeated commands (SC-006; FR-025, FR-027)
- [ ] T082 Audit the feature for message bodies in logs (FR-035). Run `rg "logger" packages/features/booking-replies apps/web/app/api/booking-replies` and confirm only ids, status, provider and error codes are logged. Data-model.md: `InboundEmailRecord.error` holds codes only
- [ ] T083 Confirm the Trigger.dev deployment picks up the new tasks (research D-5 UNVERIFIED). Do not run `yarn deploy:trigger:staging` without explicit approval, because it publishes outside the repository
- [ ] T084 Validate quickstart.md Scenarios A to H against a local run. Scenario I runs only once Phase 5 is merged
- [ ] T085 Run `yarn type-check:ci --force` and fix every new error before pushing (CLAUDE.md)
- [ ] T086 Run `yarn biome check --write .` on changed files
- [ ] T087 Run `TZ=UTC yarn vitest run packages/features/booking-replies apps/web/app/api/booking-replies` and confirm 80%+ coverage for new code (testing-coverage-requirements)
- [ ] T088 Confirm every PR in the split is a draft, under 500 changed lines and under 10 code files (plan.md "PR split"; CLAUDE.md). Record the host custom reply-to behaviour change (research D-8) in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 8)**: Depend on Foundational
  - US1 (P1) is the MVP and has no story dependency
  - US2 (P1) depends on US1's inbound pipeline (T035) and the relay path (T033)
  - US3 (P2) depends on US1 and US2 (the seated relay builds on the core relay and command services)
  - US4 (P2) depends on US1 and on T019 (thread reference)
  - US5 (P2) depends on US1's own-server path (T021 to T024) for the shared route and window helper
  - US6 (P3) depends on T008 (settings resolution) and T016
- **Polish (Phase 9)**: Depends on the stories it covers

### User Story Dependencies

- **US1**: After Foundational. Independent of the other stories
- **US2**: After US1's inbound pipeline and relay
- **US3**: After US1 and US2
- **US4**: After US1 and T019
- **US5**: After US1 (route and window helper). Adapters are independent of each other
- **US6**: After Foundational settings (T008) and the booking-email path (T016, T017)

### Within Each User Story

- Tests written alongside each unit they cover
- Parsers and rules before the pipeline that calls them
- Services before routes and UI
- Translations after the strings they cover exist

### Parallel Opportunities

- Foundational: T005, T006, T007, T010, T011, T012 touch different files
- US1 parsers and rules: T026, T027, T028, T029, T030 are independent of each other
- US2 grammar and permissions: T045, T046, T047 are independent
- US5 adapters: T065, T066, T067 are independent
- US6 settings UI: T074 and T075 are independent
- Polish: T078, T079, T080 are independent

---

## Parallel Example: User Story 1

```bash
# Parsers and rules in parallel once the foundation is in place:
Task: "Create isAutoGenerated.ts with tests (T026)"
Task: "Create stripQuotedText.ts with fixture tests (T027)"
Task: "Create resolveSender.ts with tests (T028)"
Task: "Create buildRelayRecipients.ts with property test (T029)"
Task: "Create dailyRelayCap.ts with boundary tests (T030)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational). Schema sign-off comes first.
2. Complete Phase 3 (US1) on the own-server path.
3. Stop and validate with quickstart Scenario A and B.
4. Deploy or demo if ready.

### Incremental Delivery

1. Foundation, then US1 (MVP: replies relay)
2. US2 (commands), which needs the PR 2 refactor first
3. US3 (seated), US4 (forwarded) and US5 (other providers and admin)
4. US6 (settings) and Polish

### Mapping to plan.md PRs

- PR 1 (schema and address): T001 to T006, T003 and T004 (the schema and migration), T005 and T006 (address primitives)
- PR 2 (confirm extraction): T042 to T044
- PR 3 (attach reply address): T016 to T019
- PR 4 (inbound core relay): T020 to T041 (own-server path; US5 adds the rest)
- PR 5 (commands): T045 to T053
- PR 6 (panel and host send): T037 to T040 (kept in US1 because US1's independent test needs the panel)
- PR 7 (seated): T054 to T060
- PR 8 (settings and admin): T065 to T077
- PR 9 (retention and cleanup): T078

---

## Notes

- `[P]` marks different files with no dependency on an incomplete task
- `[Story]` maps each task to its user story for traceability
- Each user story phase is a checkpoint that can be validated alone
- Commit after each task or logical group, using conventional commits
- Provider header and field names (T065 to T067) must be checked against each provider's current documentation before coding

### Decisions made without clarification

These were made because nobody was available to answer. Each is recorded here so a reviewer can change it.

1. **Tests are included.** plan.md requires them (testing-coverage-requirements), though the spec does not mandate TDD.
2. **Applied commands are saved but not relayed as message text.** A CANCEL, CONFIRM or DECLINE is recorded in the Conversation. The cancel or confirm emails already notify people, so relaying the command text would duplicate them (T050).
3. **Phase grouping follows spec priorities, not plan PRs.** Phases follow spec.md P1 to P3. The PR mapping is listed above. The panel stays in US1 because US1's independent test needs it.
4. **Outbound Message-ID storage is open.** data-model.md has no field for it. T019 requires checking and recording the decision before US4 relies on it.
5. **Schema change and migration need sign-off.** T003 and T004 are flagged in Phase 2 as needing reviewer approval (plan.md "Ask before schema changes").
6. **Deploy is not run.** T083 checks the Trigger.dev deployment but does not run it, because it publishes outside the repository.

### Format validation

Every task above follows `- [ ] Txxx [P?] [Story?] Description with file path`. Setup, Foundational and Polish tasks have no story label. Every user story task has a story label.
