---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md has a test plan per area and the repository requires 80%+ coverage for new code (`agents/rules/testing-coverage-requirements.md`). Each test task is listed next to the code it covers and belongs in the same PR. Test files sit beside their source file (`X.test.ts` next to `X.ts`), as elsewhere in this repository.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on unfinished tasks)
- **[Story]**: Which user story the task belongs to (US1 to US9)
- Every task names the files it touches

## Path Conventions

Yarn/Turbo monorepo; paths are relative to the repository root. Feature code lives in `packages/features/booking-replies/`. Entry points are in `apps/web` and `packages/trpc`, templates in `packages/emails`.

Short references used in tasks: **D1 to D20**, **F1 to F14**, **R1 to R8** are sections of [research.md](./research.md); **FR-…** are requirements in [spec.md](./spec.md); **PR 0 to PR 11** are the rows of "Delivery sequence" in [plan.md](./plan.md). Field references of the form `Entity.field` point to the definition of that field in [data-model.md](./data-model.md), which is the only place field constraints are stated.

## Decisions made while generating tasks

Nobody was available for questions. These choices were made here and should be checked in review.

| # | Decision | Reason |
|---|---|---|
| TD1 | Test tasks are generated although the spec does not request them. | plan.md "Test plan" and the repository's coverage rule. |
| TD2 | The two settings columns (the schema part of PR 1) are in Phase 2; the toggles and their plumbing stay in US8. | Every story needs the "does Booking Replies apply" test (D18), which reads both columns. Defaults are `true`, so stories work before the toggles exist. |
| TD3 | Phase 2 ships one inbound path (Postmark). The own-mail-server path, Mailgun, SendGrid and the hand-off script are in US9. | US9 states that one path is enough to deliver value. PR 5 of plan.md is thereby split: Postmark intake first, the own-server path as its second half. |
| TD4 | The command notice, the notice service and the 5-per-day limit are built in US2, before the commands that need them. The closed notice and the typo notice are in US6. | US2 and US3 acceptance scenarios need a notice when a command is not carried out; plan.md also orders notices (PR 8) before commands (PR 9). |
| TD5 | Until US5 is done, `computeRelayPlan` relays nothing to seat attendees: on a seated booking a seat attendee's or outside address's message goes to the host only, and a host message is saved and not relayed. The public query returns `[]` for seated bookings until US5. | US5 carries the largest privacy risk (spec). Failing closed keeps US1 and US4 shippable without the seated card and visibility work. |
| TD6 | Until US2 is done, a reply that starts with a keyword is saved and relayed as an ordinary message. | Keeps US1 independent; nothing is acted on. Operators should not enable the flag for real users before US2 and US3 are merged. |
| TD7 | PR 0 (`BookingAccessService` fix) is the first task of US4, not Phase 2. | Only the signed-in Conversation depends on it (R1). It has no dependency and can be started at any time. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration declarations, dependencies and the empty slice. Part of PR 2.

- [X] T001 [P] Declare the eight `BOOKING_REPLY_*` variables listed in contracts/configuration.md ("Environment variables") in `.env.example` (with a comment each), `turbo.json` (`globalEnv`) and `packages/types/environment.d.ts`
- [X] T002 [P] Add `html-to-text` and `postal-mime` (and `@types/html-to-text` if needed) to `packages/features/package.json` and update `yarn.lock`; name both as **Review** items (D6) in the PR description
- [X] T003 [P] Create `packages/features/booking-replies/lib/types.ts` with the shared types of the slice: `NormalizedInboundEmail` exactly as in contracts/inbound-http.md ("Common shape after normalisation"), `BookingReplyTarget` (`bookingUid`, `bookingId`), `RecognizedSender`, and string-literal unions mirroring the enums in data-model.md ("New enums"), without importing Prisma enums
- [X] T004 [P] Create `packages/features/booking-replies/di/tokens.ts` with `BOOKING_REPLIES_DI_TOKENS` (a token and module token per repository and service named in plan.md "Project Structure") and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, switches, booking context and one authenticated inbound path with queueing. PR 2, the schema part of PR 1, and the Postmark half of PR 5.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and switches

- [X] T005 Add `allowBookingReplies` to `User` and `bookingRepliesEnabled` to `EventType` in `packages/prisma/schema.prisma` as defined by data-model.md `User.allowBookingReplies` and data-model.md `EventType.bookingRepliesEnabled`, with migration `packages/prisma/migrations/<timestamp>_add_booking_reply_settings/migration.sql`; add `bookingRepliesEnabled` to `allManagedEventTypeProps` and `allManagedEventTypePropsForZod` in `packages/prisma/zod-utils.ts` and to `buildEventType` in `packages/lib/test/builder.ts` (**Review**, D18)
- [X] T006 Add the ten new enums, the `EMAIL_REPLY` value of `BookingAuditSource`, the five new models and the two `Booking` relations to `packages/prisma/schema.prisma`, with migration `packages/prisma/migrations/<timestamp>_add_booking_replies_tables/migration.sql`, then run `yarn prisma generate`. Types, nullability, defaults, uniqueness, indexes and cascade rules are those of data-model.md for each field: `BookingReplyAddress.id`, `BookingReplyAddress.bookingId`, `BookingReplyAddress.token`, `BookingReplyAddress.createdAt`; `BookingMessage.id`, `BookingMessage.bookingId`, `BookingMessage.source`, `BookingMessage.inboundEmailId`, `BookingMessage.kind`, `BookingMessage.senderRole`, `BookingMessage.senderEmail`, `BookingMessage.senderName`, `BookingMessage.senderUserId`, `BookingMessage.senderAttendeeId`, `BookingMessage.senderVerified`, `BookingMessage.text`, `BookingMessage.truncated`, `BookingMessage.attachmentsDropped`, `BookingMessage.command`, `BookingMessage.commandOutcome`, `BookingMessage.relayStatus`, `BookingMessage.createdAt`; `BookingMessageRecipient.id`, `BookingMessageRecipient.messageId`, `BookingMessageRecipient.role`, `BookingMessageRecipient.userId`, `BookingMessageRecipient.attendeeId`, `BookingMessageRecipient.email`, `BookingMessageRecipient.status`, `BookingMessageRecipient.sentAt`; `InboundEmail.id`, `InboundEmail.provider`, `InboundEmail.receivedAt`, `InboundEmail.dedupeKey`, `InboundEmail.fromAddress`, `InboundEmail.recipients`, `InboundEmail.subject`, `InboundEmail.authResults`, `InboundEmail.status`, `InboundEmail.statusReason`, `InboundEmail.matchedBy`, `InboundEmail.bookingId`, `InboundEmail.error`, `InboundEmail.attempts`, `InboundEmail.lockedAt`, `InboundEmail.commandStartedAt`, `InboundEmail.noticeSentAt`, `InboundEmail.noticeKind`, `InboundEmail.processedAt`; `InboundEmailPayload.inboundEmailId`, `InboundEmailPayload.data`, `InboundEmailPayload.createdAt`; relations `Booking.replyAddress` and `Booking.messages` (**Review**, D11)
- [X] T007 Seed the release switch: migration `packages/prisma/migrations/<timestamp>_seed_booking_replies_feature/migration.sql` inserting the `booking-replies` row described in data-model.md "Changed models" (`Feature` row) following `agents/rules/data-prisma-feature-flags.md`, and add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts`
- [X] T008 [P] Implement `packages/features/booking-replies/lib/config.ts`: read the `BOOKING_REPLY_*` variables once and expose reply domain, local part (default and character rule from contracts/configuration.md), provider name, and `isPathConfigured(provider)` applying the credential-length rule of data-model.md "Validation rules" (FR-036); never return or log a credential value from any helper used for display
- [X] T009 [P] Unit tests for config in `packages/features/booking-replies/lib/config.test.ts`: unset domain, default and invalid local part, short credential counts as not configured, each path independently

### Booking context

- [X] T010 Implement `packages/features/booking-replies/repositories/PrismaBookingReplyContextRepository.ts` with `findByToken`, `findById` and `findByUid`, each returning one DTO with the booking (id, uid, title, status, start and end time, `userId`, `userPrimaryEmail`, `responses`, `recurringEventId`), its owner (id, name, email, locale, verified secondary emails, `allowBookingReplies`), attendees (id, name, email, locale), seats (`referenceUid`, `attendeeId`) and event type (`bookingRepliesEnabled`, `seatsPerTimeSlot`, `seatsShowAttendees`, `hideOrganizerEmail`, `teamId`); `select` only, no business logic; add `packages/features/booking-replies/di/BookingReplyContextRepository.module.ts`
- [X] T011 [P] Implement `packages/features/booking-replies/lib/doesBookingRepliesApply.ts`, a pure function over config, flag state and the context DTO that applies the four conditions of D18 (a booking without an event type counts as on), with tests in `packages/features/booking-replies/lib/doesBookingRepliesApply.test.ts`

### Inbound intake (Postmark path)

- [X] T012 [P] Implement `packages/features/booking-replies/lib/inbound/verifyCredential.ts`: constant-time HTTP Basic password check and hex HMAC-SHA256 check with a timestamp window, using `crypto.timingSafeEqual` (D17); tests in `packages/features/booking-replies/lib/inbound/verifyCredential.test.ts` for correct, wrong, missing, different length and stale timestamp
- [X] T013 [P] Define the adapter interface in `packages/features/booking-replies/lib/inbound/InboundAdapter.ts` (`authenticate(request, rawBody)`, `normalize(rawBody, headers)`, `readsBodyBeforeAuth`) and the factory `packages/features/booking-replies/lib/inbound/getInboundAdapter.ts`, which returns `null` for an unknown provider
- [X] T014 Implement `packages/features/booking-replies/lib/inbound/PostmarkInboundAdapter.ts`: Basic check before the body is read, field mapping per contracts/inbound-http.md ("Request bodies"), `verifiedFromDomain` per the Postmark row of D8 (header present exactly once), lower-casing of addresses, attachment count only, and the cut of `text` and `html` set by data-model.md `InboundEmailPayload.data`; register it in `getInboundAdapter.ts`
- [X] T015 [P] Unit tests in `packages/features/booking-replies/lib/inbound/PostmarkInboundAdapter.test.ts`: credential cases, field mapping, duplicated or missing `X-Spam-Tests` → not verified, invalid JSON → error mapped to 400
- [X] T016 Implement `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts` with `createWithPayload` (one transaction; returns `null` on a `dedupeKey` conflict), `claim` (per data-model.md `InboundEmail.lockedAt` and `InboundEmail.status`), `findPayload`, `setFinalStatus` (deletes the payload in the same transaction, per data-model.md "`InboundEmailPayload`"), `scheduleRetry` (per data-model.md `InboundEmail.attempts`) and `setMatch`; writes obey data-model.md `InboundEmail.dedupeKey`, `InboundEmail.fromAddress`, `InboundEmail.recipients`, `InboundEmail.subject`, `InboundEmail.authResults`, `InboundEmail.error` and `InboundEmailPayload.inboundEmailId`; add `packages/features/booking-replies/di/InboundEmailRepository.module.ts`
- [X] T017 Implement `packages/features/booking-replies/services/InboundEmailIngestService.ts`: answer without storing when the domain is unset or the flag is off (FR-038), compute the dedupe key of D7 for data-model.md `InboundEmail.dedupeKey`, store log entry and payload, create the tasker task `processInboundEmail` with only `{ inboundEmailId }`; add `packages/features/booking-replies/di/InboundEmailIngestService.module.ts` and `packages/features/booking-replies/di/InboundEmailIngestService.container.ts`
- [X] T018 [P] Unit tests in `packages/features/booking-replies/services/InboundEmailIngestService.test.ts` with a fake repository and tasker: repeat delivery → one row and one task; feature off → nothing stored; task payload holds the id only (FR-032, FR-042)
- [X] T019 Add the `processInboundEmail` payload type to `packages/features/tasker/tasker.ts`, register a lazy handler in `packages/features/tasker/tasks/index.ts`, and create `packages/features/tasker/tasks/processInboundEmail.ts`, which validates the payload with Zod and calls `InboundEmailProcessorService.process` through its container
- [X] T020 Create the processor skeleton `packages/features/booking-replies/services/InboundEmailProcessorService.ts` with steps 1, 10 and 11 of plan.md "How a reply is processed" (claim, final status, retry after 1, 5 and 15 minutes then `FAILED`; never throw for a retryable failure), plus `packages/features/booking-replies/di/InboundEmailProcessorService.module.ts` and `packages/features/booking-replies/di/InboundEmailProcessorService.container.ts`; logs carry ids, provider, status and codes only (D20)
- [X] T021 Implement `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` following "Order of work in the request" and "Responses" in contracts/inbound-http.md: `POST` only, 404 for an unknown provider, 413 over 10 MB by `Content-Length` and while reading, one 401 body for every credential failure with nothing stored or logged with content
- [X] T022 [P] Route tests in `apps/web/app/api/booking-replies/inbound/[provider]/route.test.ts`: correct, wrong, missing and not-configured credential (401, no row), unknown provider, oversized body, duplicate delivery (200, one row), feature off (200, no row) (SC-008)

**Checkpoint**: An authenticated Postmark delivery is stored, queued, claimed and marked; nothing is user-visible yet.

---

## Phase 3: User Story 1 - A reply becomes a message that reaches the other side (Priority: P1) 🎯 MVP

**Goal**: Booking emails carry one reply address per booking and the booking number; an ordinary reply is saved as a message and relayed, one email per recipient, to the other people on the booking.

**Independent Test**: With the flag on and a reply domain set, send a booking email, post a reply from the attendee through the Postmark path, run tasks, and check the host receives the relay and the host's reply reaches the attendee (quickstart.md scenarios 1 to 3, 11).

### Outgoing: reply address on booking emails (PR 3)

- [X] T023 [P] [US1] Implement `packages/features/booking-replies/lib/replyAddress.ts`: token generation and format per data-model.md `BookingReplyAddress.token`, `buildReplyAddress`, and `parseReplyAddress` (case-insensitive, returns the token or "bare address" for the configured domain and local part only); tests in `packages/features/booking-replies/lib/replyAddress.test.ts`
- [X] T024 [P] [US1] Implement `packages/features/booking-replies/lib/messageId.ts`: `buildMessageId(bookingId)` in the format and with the signature of D5, and `verifyMessageId` (constant-time, returns the booking id or `null`); tests in `packages/features/booking-replies/lib/messageId.test.ts`
- [X] T025 [US1] Implement `packages/features/booking-replies/repositories/PrismaBookingReplyAddressRepository.ts` with `findByBookingId`, `findByToken` and `create` (a conflict on data-model.md `BookingReplyAddress.bookingId` re-reads the row; a conflict on data-model.md `BookingReplyAddress.token` retries with a new token), and `packages/features/booking-replies/di/BookingReplyAddressRepository.module.ts`
- [X] T026 [US1] Implement `packages/features/booking-replies/services/BookingReplyAddressService.ts` with `resolveForEmail(target)` returning `{ replyTo, subjectSuffix, messageId } | null`: return before any database call when no domain is set (SC-010), otherwise check D18 through `doesBookingRepliesApply` and get or create the address (FR-002); add `packages/features/booking-replies/di/BookingReplyAddressService.module.ts` and `packages/features/booking-replies/di/BookingReplyAddressService.container.ts`
- [X] T027 [P] [US1] Unit tests in `packages/features/booking-replies/services/BookingReplyAddressService.test.ts`: no domain → `null` and no repository call; flag, host or event type off → `null`; same address on repeat calls; concurrent create
- [X] T028 [US1] Add the `getBookingReplyTarget()` hook (default `null`) to `packages/emails/templates/_base-email.ts` and apply the result of `resolveForEmail` in `sendEmail()` before the `INTEGRATION_TEST_MODE` capture: Reply-To replaced, subject suffix not added twice, Message-ID set, From untouched (D1, D2, contracts/email.md section 1)
- [X] T029 [P] [US1] Override `getBookingReplyTarget()` in `packages/emails/templates/attendee-scheduled-email.ts`, `packages/emails/templates/organizer-scheduled-email.ts`, `packages/emails/templates/attendee-daily-video-download-recording-email.ts`, `packages/emails/templates/attendee-daily-video-download-transcript-email.ts`, `packages/emails/templates/organizer-daily-video-download-recording-email.ts` and `packages/emails/templates/organizer-daily-video-download-transcript-email.ts` to return the `calEvent`'s `uid` and `bookingId` (F1)
- [X] T030 [P] [US1] Unit tests in `packages/emails/templates/_base-email.test.ts`: Reply-To, subject suffix and Message-ID set when the feature applies; payload deep-equal to today's when there is no domain, the flag is off, the host setting is off or the event type setting is off; an email class without a target is unchanged

### Reading a reply (part of PR 4)

- [X] T031 [P] [US1] Implement `packages/features/booking-replies/lib/extractReplyText.ts` returning `{ text, truncated }`: HTML-only input converted with `html-to-text` (links as plain URLs), cut points of D6, and the length rule of data-model.md `BookingMessage.text` with data-model.md `BookingMessage.truncated`; table-driven tests in `packages/features/booking-replies/lib/extractReplyText.test.ts` for Gmail, Outlook, Apple Mail and plain `>` quoting, signature removal, empty result and the cut
- [X] T032 [P] [US1] Implement `packages/features/booking-replies/lib/detectAutomaticMail.ts` returning a reason code (`AUTO_REPLY`, `BOUNCE`, `LOOP`) or `null` for every condition of D16, with tests in `packages/features/booking-replies/lib/detectAutomaticMail.test.ts`, including our own `X-Cal-Booking-Reply` header
- [X] T033 [P] [US1] Implement `packages/features/booking-replies/lib/recognizeSender.ts` per D8 "Recognition": exactly one From address, host by owner email, `userPrimaryEmail` or verified secondary email, then attendee or guest, else outside; host wins; lookups through a map keyed by lower-cased email; tests in `packages/features/booking-replies/lib/recognizeSender.test.ts` for every case in plan.md "Test plan"

### Messages and relay (PR 7)

- [X] T034 [P] [US1] Implement `packages/features/booking-replies/lib/computeRelayPlan.ts`, a pure function returning the recipients of a message and, per recipient, the people they may be shown: the non-seated and outside-address rows of the table in D12, host address choice, sender never a recipient, de-duplication ignoring case, people no longer on the booking excluded; for a seated booking apply the fail-closed rule TD5 with a comment saying why. Recipient roles are limited as data-model.md `BookingMessageRecipient.role` defines
- [X] T035 [P] [US1] Unit tests in `packages/features/booking-replies/lib/computeRelayPlan.test.ts`: each non-seated and outside row of D12, host who is also an attendee, removed attendee, duplicate addresses, seated fail-closed rule
- [X] T036 [P] [US1] Implement `packages/features/booking-replies/lib/buildInConversationLine.ts` for the "Host", "Attendee, not seated" and "Host, message from an outside address" rows of the table in contracts/email.md section 2: names only, more than five shortened, hidden people only counted; tests in `packages/features/booking-replies/lib/buildInConversationLine.test.ts`
- [X] T037 [US1] Implement `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` with `createWithRecipients`, `findByInboundEmailId`, `findByBookingIdWithRecipients`, `markRecipientSent`, `markRecipientFailed`, `findPendingRecipients` and `reserveRelay(bookingId)` (transaction with `pg_advisory_xact_lock` on the booking id, counting as data-model.md "Derived values" defines "Relays today for a booking"; D15); writes obey data-model.md `BookingMessage.inboundEmailId`, `BookingMessage.senderEmail`, `BookingMessage.senderName`, `BookingMessage.senderUserId`, `BookingMessage.senderAttendeeId`, `BookingMessage.relayStatus`, `BookingMessageRecipient.messageId`, `BookingMessageRecipient.email`, `BookingMessageRecipient.userId`, `BookingMessageRecipient.attendeeId`, `BookingMessageRecipient.status` and `BookingMessageRecipient.sentAt`; add `packages/features/booking-replies/di/BookingMessageRepository.module.ts`
- [X] T038 [P] [US1] Create the React template `packages/emails/src/templates/BookingMessageRelayEmail.tsx` (body order of contracts/email.md section 2; message text as an escaped text node with preserved line breaks, no link detection) and export it from `packages/emails/src/templates/index.ts`
- [X] T039 [US1] Create `packages/emails/templates/booking-message-relay-email.ts` (class `BookingMessageRelayEmail`: From, single To, Reply-To, subject, Message-ID, extra headers and text alternative per contracts/email.md sections 2 and 6; display name through `sanitizeDisplayName` with CR and LF removed; no header built from inbound text) and add `sendBookingMessageRelayEmail` to `packages/emails/email-manager.ts`
- [X] T040 [P] [US1] Unit tests in `packages/emails/templates/booking-message-relay-email.test.ts`: header values never contain inbound text; CR/LF in a name on record cannot add a header; text is escaped in HTML; no Cc or Bcc (FR-011, FR-022)
- [X] T041 [P] [US1] Add the English strings for the relay email (via-sender name, attachments not included, message shortened, not on this booking, in-conversation lines) to `packages/i18n/locales/en/common.json`
- [X] T042 [US1] Implement `packages/features/booking-replies/services/BookingMessageRelayService.ts`: build the plan, write recipient rows, reserve within the 50-per-day limit or mark `LIMIT_REACHED` with `VISIBLE_ONLY` rows (FR-028), build each recipient's booking card with the same `CalendarEvent` shaping their own booking emails use (D12; manage links left out when cancelled or ended), send one email per recipient, record each result, and on retry send only unsent recipients (D7); add `packages/features/booking-replies/di/BookingMessageRelayService.module.ts`
- [X] T043 [P] [US1] Unit tests in `packages/features/booking-replies/services/BookingMessageRelayService.test.ts` with fake repositories and email sender: one email per recipient; the 51st message of 24 hours is saved and not relayed; a retry sends only unsent recipients; an outside sender reaches the host only
- [X] T044 [US1] Extend `packages/features/booking-replies/services/InboundEmailProcessorService.ts` with steps 2, 3 (reply address in any recipient field only, with the token order of D5), 4, 6 (no booking or Booking Replies off → `IGNORED` with reason `UNMATCHED` or `REPLIES_OFF`, no notice yet), 7 (empty → `IGNORED` with `EMPTY`; data-model.md `BookingMessage.attachmentsDropped`), the "anything else" branch of step 8 (per TD6, every non-empty reply is a `MESSAGE` with data-model.md `BookingMessage.source`, `BookingMessage.kind`, `BookingMessage.senderRole` and `BookingMessage.senderVerified`) and step 9; record data-model.md `InboundEmail.matchedBy`, `InboundEmail.bookingId`, `InboundEmail.statusReason` and `InboundEmail.processedAt`; one message per inbound email (FR-032)
- [X] T045 [P] [US1] Scenario tests in `packages/features/booking-replies/services/InboundEmailProcessorService.test.ts` for User Story 1 acceptance scenarios 3 to 6 and for the automatic-mail, unmatched, replies-off, empty-text, repeated-processing and retry-then-failed branches

**Checkpoint**: User Story 1 works end to end through the Postmark path. Stop and validate with quickstart.md scenarios 1 to 5, 11, 13 and 19.

---

## Phase 4: User Story 2 - Cancel by reply (Priority: P2)

**Goal**: A reply whose first word is CANCEL cancels the booking (or the sender's seat) with the sender's own permissions, only when the sender check passes; otherwise the real person gets a notice with their own Cancel link.

**Independent Test**: Reply "CANCEL <reason>" to an attendee email and an organizer email for two bookings and compare each end state with pressing Cancel in that email; repeat without a passing sender check and from an outside address (quickstart.md scenarios 6 and 7).

### Notices needed by commands (command part of PR 8)

- [X] T046 [P] [US2] Create `packages/emails/src/templates/BookingReplyCommandNoticeEmail.tsx` and `packages/emails/templates/booking-reply-command-notice-email.ts` (class `BookingReplyCommandNoticeEmail`) per contracts/email.md sections 3 and 6: body by recipient (host, attendee/guest/seat attendee, outside address), Confirm and Decline only for the host while the booking is `PENDING`, never for anyone else, no booking data for an outside address; export from `packages/emails/src/templates/index.ts` and add `sendBookingReplyCommandNoticeEmail` to `packages/emails/email-manager.ts`
- [X] T047 [P] [US2] Add one English sentence per cause code of the table in contracts/email.md section 3, and the outside-address subject, to `packages/i18n/locales/en/common.json`
- [X] T048 [US2] Add `reserveNotice(inboundEmailId, fromAddress, kind)` to `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts`: transaction with `pg_advisory_xact_lock` on a hash of the address, counting as data-model.md "Derived values" defines "Notices today for an address", then setting data-model.md `InboundEmail.noticeSentAt` and `InboundEmail.noticeKind` (D15, FR-031)
- [X] T049 [US2] Implement `packages/features/booking-replies/services/BookingReplyNoticeService.ts` with `sendCommandNotice`: rules of contracts/email.md section 5 (no notice for automatic mail, none when From is missing or has several addresses, limit, locale on record), recipient-specific card built as in T042; add `packages/features/booking-replies/di/BookingReplyNoticeService.module.ts`
- [X] T050 [P] [US2] Unit tests in `packages/features/booking-replies/services/BookingReplyNoticeService.test.ts` and `packages/emails/templates/booking-reply-command-notice-email.test.ts`: sixth notice in 24 hours dropped and recorded; none for automatic mail; host notice has Confirm/Decline only while pending; attendee and outside notices never do; the outside notice contains no booking data

### CANCEL (cancel part of PR 9)

- [X] T051 [P] [US2] Implement `packages/features/booking-replies/lib/parseReplyCommand.ts` returning `{ kind: "COMMAND", command, reason, firstLine } | { kind: "NEAR_MISS", keyword } | { kind: "MESSAGE" }` under the rules of D6 (first word of the first non-empty line, any case; Damerau-Levenshtein distance 1 for a near miss); values per data-model.md `BookingMessage.command`; tests in `packages/features/booking-replies/lib/parseReplyCommand.test.ts` for the three keywords, reason extraction, "Please cancel", every distance-1 typo and no other interpretation
- [X] T052 [P] [US2] Add `EMAIL_REPLY` to `ActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` and an optional `emailReplyFrom` to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` (D11)
- [X] T053 [US2] Implement `packages/features/booking-replies/services/BookingReplyCommandService.ts` with `cancel`: call `handleCancelBooking` with exactly the inputs of the table in D9 for host, attendee or guest, and seat attendee (never `userId` for a non-host, never `allRemainingBookings`, `cancelSubsequentBookings` or `skipCancellationReasonValidation`; two seats under one address fail), map handler errors to the values of data-model.md `BookingMessage.commandOutcome`, and queue the cancelled audit entry with source `EMAIL_REPLY` and `emailReplyFrom` (FR-018); add `packages/features/booking-replies/di/BookingReplyCommandService.module.ts`
- [X] T054 [P] [US2] Unit tests in `packages/features/booking-replies/services/BookingReplyCommandService.test.ts` with `handleCancelBooking` mocked: exact inputs per sender type; a seat attendee passes their own `seatReferenceUid`; each handler error maps to its outcome; the audit entry carries the sender's address
- [X] T055 [US2] Extend step 8 of `packages/features/booking-replies/services/InboundEmailProcessorService.ts` with the command branches for CANCEL: allowed and verified → set data-model.md `InboundEmail.commandStartedAt` before the call, run it, write a `COMMAND` entry (data-model.md `BookingMessage.kind`, `BookingMessage.command`, `BookingMessage.commandOutcome`, `BookingMessage.text`) with the `VISIBLE_ONLY` recipient rows described under data-model.md "`BookingMessageRecipient`", and send the command notice on a failed outcome; recognised but not verified → `COMMAND` entry `SENDER_NOT_VERIFIED`, notice to the address on record, no relay; outside address → `MESSAGE` relayed to the host plus a `NOT_ALLOWED` notice; a retry that finds `commandStartedAt` set reads the booking's status instead of running the command again (D7)
- [X] T056 [P] [US2] Add scenario tests to `packages/features/booking-replies/services/InboundEmailProcessorService.test.ts` for User Story 2 acceptance scenarios 1 to 6, "CANCEL" with no reason where a reason is required, CANCEL on an ended or already cancelled booking, and the command not running twice
- [X] T057 [P] [US2] Add the English strings for command outcomes shown in the Conversation (for example "Cancelled by reply from …") to `packages/i18n/locales/en/common.json`

**Checkpoint**: Cancel by reply works for host, attendee, guest and seat attendee, and fails safely for everyone else.

---

## Phase 5: User Story 3 - Confirm or decline a booking request by reply (Priority: P2)

**Goal**: The booking's owner, and nobody else, can confirm or decline a pending booking by reply with the same result as the email buttons.

**Independent Test**: Create a booking that requires confirmation; reply CONFIRM as the host with a passing sender check and check it is accepted; repeat from the attendee, from a third address and as the host without a passing check and verify it stays pending (quickstart.md scenarios 8 to 10).

- [X] T058 [P] [US3] Define `BookingRequestDecisionPort` (`decide({ bookingId, hostUserId, confirmed, reason })`) and its registry (`registerBookingRequestDecisionPort`, `getBookingRequestDecisionPort`) in `packages/features/booking-replies/lib/ports/BookingRequestDecisionPort.ts` (D10)
- [X] T059 [US3] Implement the port in `apps/web/lib/booking-replies/registerBookingRequestDecisionPort.ts` by calling `confirmHandler` exactly as `apps/web/app/api/link/route.ts` does (same context fields, `recurringEventId` from the booking, `emailsEnabled: true`), and import that file from `apps/web/app/api/tasks/cron/route.ts`
- [X] T060 [US3] Add `confirm` and `decline` to `packages/features/booking-replies/services/BookingReplyCommandService.ts`: before calling the port check that the sender is `booking.userId`, the sender check passed and the booking is `PENDING`; outcomes `ALREADY_CONFIRMED` and `NOT_AWAITING_CONFIRMATION` otherwise; fail closed with a retry when no port is registered; queue the accepted or rejected audit entry with source `EMAIL_REPLY` (D10, D11)
- [X] T061 [P] [US3] Add unit tests to `packages/features/booking-replies/services/BookingReplyCommandService.test.ts` with the port mocked: called only for `booking.userId`; never for a team member recorded as attendee; decline passes the reason; unregistered port → retryable failure; and a test for the registration in `apps/web/lib/booking-replies/registerBookingRequestDecisionPort.test.ts` that the handler receives the same arguments as from the link route
- [X] T062 [US3] Extend step 8 of `packages/features/booking-replies/services/InboundEmailProcessorService.ts` for CONFIRM and DECLINE: host and verified → run; host named but not verified → `SENDER_NOT_VERIFIED` entry and a notice to the host's address on record with Confirm and Decline, no relay; attendee, guest, seat attendee or outside address → `MESSAGE` relayed under the sender's rules plus a `NOT_ALLOWED` notice with no way to confirm or decline (FR-013, FR-016)
- [X] T063 [P] [US3] Add scenario tests to `packages/features/booking-replies/services/InboundEmailProcessorService.test.ts` for User Story 3 acceptance scenarios 1 to 5, including a reply whose From names the host with `verifiedFromDomain` false (SC-006)

**Checkpoint**: All three commands work; no path lets anyone but the owner decide a request.

---

## Phase 6: User Story 4 - The Conversation on the booking (Priority: P3)

**Goal**: The host sees every entry in the booking details sheet and can send from there; people on a non-seated booking see their thread on the booking page.

**Independent Test**: After an exchange by email, open the booking in the host's Bookings list and on the attendee's booking page and compare; send from the host's panel and check the relay (quickstart.md scenario 17).

### Prerequisite (PR 0)

- [X] T064 [P] [US4] Replace the always-true `PermissionCheckService` stub in `packages/features/bookings/services/BookingAccessService.ts` with a real team membership-role check (F6, D13, R1) and extend `packages/features/bookings/services/BookingAccessService.test.ts`: a signed-in user outside the team is refused for a team event type booking; owner, hosts and team OWNER/ADMIN still pass (**Review**; if declined, apply the fallback of R1 in T067)

### Implementation (PR 10)

- [X] T065 [P] [US4] Create `packages/lib/dto/BookingConversationDto.ts` with the Zod schemas and types of contracts/trpc.md "Shared DTOs" (`BookingMessageDto`, `BookingMessagePublicDto` and the three unions), string-literal unions only
- [X] T066 [US4] Implement `packages/features/booking-replies/services/BookingConversationService.ts` with `listForUser` (every entry, ordered as data-model.md "`BookingMessage`" defines, plus `repliesEnabled` and `canSend`), `listForBookingPage` (non-seated rule of the table in contracts/trpc.md; `[]` for a seated booking per TD5 and for an unknown uid; never an email address, an outside entry or a failed command) and `sendFromHost` (owner only; input rule "Host panel input" of data-model.md "Validation rules"; saves with data-model.md `BookingMessage.source` and `BookingMessage.senderVerified` as defined for `APP`, then relays through `BookingMessageRelayService`); errors as `ErrorWithCode`; add `packages/features/booking-replies/di/BookingConversationService.module.ts` and `packages/features/booking-replies/di/BookingConversationService.container.ts`
- [X] T067 [P] [US4] Create `packages/trpc/server/routers/viewer/bookings/getConversation.schema.ts` and `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts` per contracts/trpc.md (`BookingAccessService.doesUserIdHaveAccessToBooking`, otherwise `FORBIDDEN`)
- [X] T068 [P] [US4] Create `packages/trpc/server/routers/viewer/bookings/sendMessage.schema.ts` and `packages/trpc/server/routers/viewer/bookings/sendMessage.handler.ts` per contracts/trpc.md (owner only, `BAD_REQUEST` when Booking Replies does not apply, `core` rate limit)
- [X] T069 [P] [US4] Create `packages/trpc/server/routers/publicViewer/bookingConversation.schema.ts` and `packages/trpc/server/routers/publicViewer/bookingConversation.handler.ts` per contracts/trpc.md (`common` rate limit by hashed IP; the server decides who the viewer is)
- [X] T070 [US4] Register `getConversation` and `sendMessage` with lazy imports in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and `bookingConversation` in `packages/trpc/server/routers/publicViewer/_router.tsx`
- [X] T071 [P] [US4] Tests in `packages/features/booking-replies/services/BookingConversationService.test.ts`, `packages/trpc/server/routers/viewer/bookings/getConversation.handler.test.ts`, `packages/trpc/server/routers/viewer/bookings/sendMessage.handler.test.ts` and `packages/trpc/server/routers/publicViewer/bookingConversation.handler.test.ts`: forbidden without booking access; `sendMessage` forbidden for anyone but the owner; over-long text rejected; public output never holds an email address or an outside entry; seated booking → `[]`
- [X] T072 [P] [US4] Create `apps/web/modules/bookings/components/conversation/ConversationMessageList.tsx`: entries in order with sender name, role, time, shortened and attachment notes and command outcome lines; text as a React text node with `white-space: pre-wrap`, no `dangerouslySetInnerHTML`, Markdown or link detection (D19); all labels through `t()`
- [X] T073 [US4] Create `apps/web/modules/bookings/components/conversation/BookingConversationSection.tsx` (tRPC query, compose box only when `canSend`, mutation with list invalidation) and mount it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [X] T074 [US4] Create `apps/web/modules/bookings/components/conversation/BookingConversationPublic.tsx` (public query with `bookingUid` and the page's `seatReferenceUid`, no compose box, renders nothing when the list is empty) and mount it in `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [X] T075 [P] [US4] Add the Conversation panel strings (title, empty state, placeholder, send, role labels, shortened, attachments not included, not on this booking, limit reached) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Hosts read and write the Conversation in the app; non-seated participants read their thread on the booking page.

---

## Phase 7: User Story 5 - One thread for a workshop session (Priority: P3)

**Goal**: Seated events get one Conversation per slot, relayed and shown according to **Show attendees**, with no new visibility between seats.

**Independent Test**: On a seated event with three seats, send a host message and a seat attendee message with **Show attendees** on, then off, and compare recipients and the names each one sees (quickstart.md scenarios 15 and 16).

- [X] T076 [US5] Replace the fail-closed seated rule (TD5) in `packages/features/booking-replies/lib/computeRelayPlan.ts` with the three seated rows of the table in D12 and the per-recipient visible-people set for seats (with **Show attendees** off: host and the recipient only); only attendee rows that still have a seat are recipients
- [X] T077 [P] [US5] Add tests to `packages/features/booking-replies/lib/computeRelayPlan.test.ts` for each seated row of D12, a cancelled seat, and the rule that with **Show attendees** off no seat attendee appears in another seat attendee's plan
- [X] T078 [P] [US5] Add the two seat attendee rows of the table in contracts/email.md section 2 to `packages/features/booking-replies/lib/buildInConversationLine.ts`, with tests in `packages/features/booking-replies/lib/buildInConversationLine.test.ts`
- [X] T079 [US5] Shape the booking card per seat in `packages/features/booking-replies/services/BookingMessageRelayService.ts` and `packages/features/booking-replies/services/BookingReplyNoticeService.ts` as D12 states (`attendees = [recipient]` and `attendeeSeatId` when **Show attendees** is off; the recipient's own seat links), and hide the sender's name and address from recipients who may not see the sender
- [X] T080 [US5] Add the seated rows of the table in contracts/trpc.md ("`viewer.public.bookingConversation`") to `listForBookingPage` in `packages/features/booking-replies/services/BookingConversationService.ts`: a valid `seatReferenceUid` of this booking sees entries that seat's attendee sent or has a recipient row for; the signed-in host sees all non-outside entries; anyone else `[]`
- [X] T081 [P] [US5] Add tests to `packages/features/booking-replies/services/BookingMessageRelayService.test.ts` and `packages/features/booking-replies/services/BookingConversationService.test.ts` for User Story 5 acceptance scenarios 1 to 5: separate emails with a single To; with **Show attendees** off no other seat's name, address or message in any email or query result; no seat link and not the host → nothing (SC-007)

**Checkpoint**: Seated events relay and show messages with existing visibility preserved.

---

## Phase 8: User Story 6 - Replies that can't be used get a clear answer (Priority: P3)

**Goal**: Typos, dead addresses and replies to turned-off bookings each get one short notice, within the notice limit; automatic mail gets nothing.

**Independent Test**: Send each kind of unusable reply and check the single notice it produces; send an auto-reply and check nothing is saved, relayed or answered (quickstart.md scenarios 13 and 14).

- [X] T082 [P] [US6] Create `packages/emails/src/templates/BookingReplyClosedNoticeEmail.tsx` and `packages/emails/templates/booking-reply-closed-notice-email.ts` (class `BookingReplyClosedNoticeEmail`) per contracts/email.md sections 4 and 6; export from `packages/emails/src/templates/index.ts` and add `sendBookingReplyClosedNoticeEmail` to `packages/emails/email-manager.ts`
- [X] T083 [P] [US6] Add the closed-notice subject and body and the keyword-typo sentence to `packages/i18n/locales/en/common.json`
- [X] T084 [US6] Add `sendClosedNotice` and `sendTypoNotice` to `packages/features/booking-replies/services/BookingReplyNoticeService.ts`, under the same rules and limit as `sendCommandNotice`, with data-model.md `InboundEmail.noticeKind` set to the matching value
- [X] T085 [US6] Extend `packages/features/booking-replies/services/InboundEmailProcessorService.ts`: step 6 sends the closed notice (no booking details) before `IGNORED`; the near-miss branch of step 8 saves the text as a `MESSAGE`, relays it and sends the typo notice
- [X] T086 [P] [US6] Add tests to `packages/features/booking-replies/services/BookingReplyNoticeService.test.ts`, `packages/emails/templates/booking-reply-closed-notice-email.test.ts` and `packages/features/booking-replies/services/InboundEmailProcessorService.test.ts` for User Story 6 acceptance scenarios 1 to 6: typo kept and answered; each failed-command cause gets one notice with only the sender's own buttons; unknown token and replies-off get the closed notice with no booking data; automatic mail gets nothing; sixth notice dropped

**Checkpoint**: No unusable reply fails silently, and no notice can be multiplied.

---

## Phase 9: User Story 7 - Replies that lost their reply address still find the booking (Priority: P3)

**Goal**: A reply to the bare address is matched by booking number, then by the email it answers, only for a recognised and verified sender.

**Independent Test**: Post to the bare reply address with the booking number in the subject, once from the attendee with a passing sender check and once from a stranger, and compare (quickstart.md scenario 12).

- [X] T087 [P] [US7] Implement `packages/features/booking-replies/lib/findBookingReference.ts`, a pure function returning `{ matchedBy, token } | { matchedBy, bookingId } | { matchedBy: "NONE" }` in the order of D5: reply-address token, else subject ending in `[#<digits>]`, else a Message-ID in `In-Reply-To` then `References` accepted by `verifyMessageId`; tests in `packages/features/booking-replies/lib/findBookingReference.test.ts`, including a forged Message-ID and a booking number that is not at the end of the subject
- [X] T088 [US7] Use `findBookingReference` in step 3 of `packages/features/booking-replies/services/InboundEmailProcessorService.ts` and add step 5: a match by booking number or answered email is kept only when the sender is recognised as host, attendee, guest or seat attendee and the sender check passed; otherwise treat as no booking (closed notice, nothing saved); record the value of data-model.md `InboundEmail.matchedBy`
- [X] T089 [P] [US7] Add scenario tests to `packages/features/booking-replies/services/InboundEmailProcessorService.test.ts` for User Story 7 acceptance scenarios 1 to 3, and for a reply carrying both a token and a different booking number (the token wins)

**Checkpoint**: Replies without the "+…" part are recovered without opening bookings to strangers.

---

## Phase 10: User Story 8 - Hosts choose whether people can reply (Priority: P4)

**Goal**: A host-level and an event-type-level toggle, both on by default; either one off removes the reply address from that booking's emails.

**Independent Test**: Turn the host setting off, create a booking and check its emails carry no reply address or booking number; turn it on, turn one event type off, and check only that event type is affected (quickstart.md scenario 18).

- [X] T090 [P] [US8] Accept `allowBookingReplies?: boolean` in `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts`, persist it in `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts`, return it from `packages/trpc/server/routers/viewer/me/get.handler.ts`, and add it to the session user select in `packages/features/users/repositories/UserRepository.ts` (contracts/trpc.md "Changed procedures"; field per data-model.md `User.allowBookingReplies`)
- [X] T091 [P] [US8] Accept `bookingRepliesEnabled?: boolean` in `ZUpdateInputSchema` in `packages/trpc/server/routers/viewer/eventTypes/types.ts`, and add the field to `packages/features/eventtypes/lib/types.ts`, `packages/features/eventtypes/lib/defaultEvents.ts` and the selects that feed the edit form in `packages/features/eventtypes/repositories/eventTypeRepository.ts`, and to the form defaults in `packages/platform/atoms/event-types/hooks/useEventTypeForm.ts` (field per data-model.md `EventType.bookingRepliesEnabled`; API v1 and v2 unchanged)
- [X] T092 [P] [US8] Add the two setting labels and descriptions and the custom reply-to hint to `packages/i18n/locales/en/common.json`
- [X] T093 [US8] Add the **Let people reply to booking emails** toggle to `apps/web/modules/settings/my-account/general-view.tsx`
- [X] T094 [US8] Add the **Booking Replies** toggle to `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, following the managed-event-type locking of its neighbours and showing the hint that it takes the place of a custom reply-to address (D2)
- [X] T095 [P] [US8] Tests: extend `packages/features/booking-replies/services/BookingReplyAddressService.test.ts` and `packages/emails/templates/_base-email.test.ts` for User Story 8 acceptance scenarios 1 to 3 (defaults on; host off; one event type off), and add a case to `packages/features/booking-replies/services/InboundEmailProcessorService.test.ts` for scenario 4 (reply to an earlier email after the host turned replies off)

**Checkpoint**: Hosts control Booking Replies per account and per event type.

---

## Phase 11: User Story 9 - Operators connect their mail and can see what arrived (Priority: P4)

**Goal**: All four inbound paths, the hand-off for self-hosted mail servers, the admin page with the last 50 inbound emails, and 30-day retention.

**Independent Test**: Deliver a reply through each path with and without its credential, check the admin page, and run the clean-up (quickstart.md scenarios 4, 5 and 20, "Own mail server path", "Retention").

### Remaining inbound paths (second half of PR 5, PR 6)

- [X] T096 [P] [US9] Implement `packages/features/booking-replies/lib/inbound/parseAuthenticationResults.ts`: read only the topmost `Authentication-Results` header whose authserv-id equals `BOOKING_REPLY_SMTP_AUTHSERV_ID` and apply the own-mail-server row of D8 (exact domain equality, ignoring case); tests in `packages/features/booking-replies/lib/inbound/parseAuthenticationResults.test.ts` for each accepted result, a wrong authserv-id, a duplicated header, a missing header and an unset variable
- [X] T097 [P] [US9] Implement `packages/features/booking-replies/lib/inbound/SmtpInboundAdapter.ts`: HMAC check over `"<timestamp>.<raw body>"` within 5 minutes, raw message parsed with `postal-mime`, attachments counted and not stored, sender check through `parseAuthenticationResults`; register it in `packages/features/booking-replies/lib/inbound/getInboundAdapter.ts`; tests in `packages/features/booking-replies/lib/inbound/SmtpInboundAdapter.test.ts`
- [X] T098 [P] [US9] Implement `packages/features/booking-replies/lib/inbound/MailgunInboundAdapter.ts`: signature and 24-hour timestamp check, field mapping per contracts/inbound-http.md, Mailgun row of D8, parse failure mapped to 406; register it in `getInboundAdapter.ts`; tests in `packages/features/booking-replies/lib/inbound/MailgunInboundAdapter.test.ts`
- [X] T099 [P] [US9] Implement `packages/features/booking-replies/lib/inbound/SendgridInboundAdapter.ts`: Basic check before the body is read, multipart field mapping per contracts/inbound-http.md, SendGrid row of D8; register it in `getInboundAdapter.ts`; tests in `packages/features/booking-replies/lib/inbound/SendgridInboundAdapter.test.ts`
- [X] T100 [US9] Extend `apps/web/app/api/booking-replies/inbound/[provider]/route.test.ts` so each of the four paths is covered for: valid credential accepted; missing, wrong and not-configured credential refused with no row; two paths configured at once both accept (FR-037, SC-008)
- [X] T101 [P] [US9] Create `deploy/booking-replies/cal-reply-handoff.sh` (reads one message on standard input, signs it with `openssl`, posts it with `curl`, config file or `CAL_URL`/`CAL_SECRET`, refuses over 10 MB, exit 0 on 2xx and 75 otherwise) and `deploy/booking-replies/README.md` (Postfix and Exim pipe transport, routing of `<local>` and `<local>+*`, the `Authentication-Results` requirement and removal of such headers arriving from outside, the body-size limits of R5), as specified in contracts/inbound-http.md "Hand-off for a self-hosted mail server"

### Admin page and retention (PR 11)

- [X] T102 [US9] Add `findLatest(limit)`, `countsSince(date)` (by provider, status and match), `deleteOlderThan(date)` and `deletePayloadsOlderThan(date)` to `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts`, and `countCommandsCarriedOutSince(date)` and `countRelaysSentSince(date)` to `packages/features/booking-replies/repositories/PrismaBookingMessageRepository.ts` (FR-041, FR-043, D20)
- [X] T103 [US9] Implement `packages/features/booking-replies/services/BookingRepliesAdminService.ts` with `getOverview()` returning `BookingRepliesAdminOverviewDto` of contracts/trpc.md (define it with Zod in `packages/lib/dto/BookingRepliesAdminOverviewDto.ts`): no credential value, `credentialConfigured` as a boolean, reply-address tokens in recipients cut to four characters; and `cleanUp()` applying the retention rules of data-model.md "`InboundEmail`" and "`InboundEmailPayload`"; add `packages/features/booking-replies/di/BookingRepliesAdminService.module.ts` and `packages/features/booking-replies/di/BookingRepliesAdminService.container.ts`
- [X] T104 [P] [US9] Create `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts` and `packages/trpc/server/routers/viewer/admin/bookingReplies/overview.handler.ts` (`authedAdminProcedure`, no input) and mount the router in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T105 [P] [US9] Tests in `packages/features/booking-replies/services/BookingRepliesAdminService.test.ts` and `packages/trpc/server/routers/viewer/admin/bookingReplies/overview.handler.test.ts`: a non-admin is refused; the serialised output contains no configured secret; tokens are shortened; rows older than 30 days are deleted and messages are kept
- [X] T106 [US9] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` (checks the instance admin role itself and redirects others; D17, F12) and `apps/web/modules/settings/admin/booking-replies-view.tsx` showing everything listed in contracts/configuration.md "Admin page"
- [X] T107 [P] [US9] Add the Booking Replies entry under Admin in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [X] T108 [P] [US9] Add the admin page strings and the setup instructions for each of the four providers to `packages/i18n/locales/en/common.json`
- [X] T109 [US9] Create `apps/web/app/api/cron/booking-replies-cleanup/route.ts` (guarded like `calendar-subscriptions-cleanup`, calls `cleanUp()`, response per contracts/inbound-http.md "Clean-up endpoint"), schedule it daily in `apps/web/vercel.json`, and add `apps/web/app/api/cron/booking-replies-cleanup/route.test.ts` for the guard and the counts

**Checkpoint**: All four paths accept mail side by side; operators can see and troubleshoot inbound mail.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories.

- [X] T110 [P] Add one Playwright spec `apps/web/playwright/booking-conversation.e2e.ts`: the host sends from the panel; the message appears in the sheet and on the attendee's booking page (runs when the PR has the `ready-for-e2e` label)
- [X] T111 [P] Review every `logger` call and tasker payload under `packages/features/booking-replies/`, `packages/features/tasker/tasks/processInboundEmail.ts` and `apps/web/app/api/booking-replies/` and remove any message text, subject, address, reply address or credential (FR-042, D20)
- [X] T112 [P] Check every Prisma query under `packages/features/booking-replies/repositories/` uses `select`, that no file outside that directory in the slice imports Prisma, and that nothing under `packages/features/booking-replies/` imports `@calcom/trpc` or `apps/web`
- [X] T113 Run `yarn type-check:ci --force`, `yarn biome check --write .` and the `TZ=UTC yarn vitest run` commands listed in quickstart.md "Automated checks"; fix type errors first, then failing tests
- [ ] T114 Run quickstart.md scenarios 1 to 20, "Own mail server path" and "Retention" on a local instance and record the results in the PR description
- [ ] T115 Run the forged-header checks of quickstart.md on each hosted path through a real account; for any path that reports `verifiedFromDomain: true`, change its adapter under `packages/features/booking-replies/lib/inbound/` to report `false` always until fixed (D8, R3), and confirm the Mailgun header names listed under D8
- [ ] T116 [P] List the **Review** items (D6, D11, D13, D18) and the open points R1 to R7 of `specs/001-booking-replies/research.md` in the descriptions of the PRs that contain them, so a maintainer can confirm the "ask first" changes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story
- **US1 (Phase 3)**: Depends on Phase 2
- **US2 (Phase 4)**: Depends on US1 (message entries, relay service, processor)
- **US3 (Phase 5)**: Depends on US2 (command service, command notice, step 8 branches)
- **US4 (Phase 6)**: Depends on US1; T064 has no dependency at all
- **US5 (Phase 7)**: Depends on US1; T080 also needs US4; T079 touches the notice service from US2
- **US6 (Phase 8)**: Depends on US2 (notice service and `parseReplyCommand`)
- **US7 (Phase 9)**: Depends on US1; its refusal notice comes from US6 (without US6 the reply is ignored silently)
- **US8 (Phase 10)**: Depends on Phase 2 only; T095 needs US1 for the files it extends
- **US9 (Phase 11)**: Adapters, script and clean-up depend on Phase 2 only; the 30-day counts in T102 need the message repository from US1
- **Polish (Phase 12)**: After the stories being shipped

### Story completion order

```text
Phase 1 → Phase 2 ─┬─► US1 ─┬─► US2 ─┬─► US3
                   │        │        └─► US6 ─► (US7 notice)
                   │        ├─► US4 ─► US5
                   │        └─► US7
                   ├─► US8
                   └─► US9 (adapters, script, clean-up; counts after US1)
```

### Mapping to the PRs of plan.md

| PR | Tasks |
|---|---|
| 0 | T064 |
| 1 | T005 (schema part), T090 to T095 |
| 2 | T001 to T004, T006 to T011 |
| 3 | T023 to T030 |
| 4 | T031 to T033, T051, T096 |
| 5 | T012 to T022 (Postmark), T097, T101 (own mail server) |
| 6 | T098 to T100 |
| 7 | T034 to T045, T076 to T079, T081, T087 to T089 |
| 8 | T046 to T050, T082 to T086 |
| 9 | T052 to T063 |
| 10 | T065 to T075, T080 |
| 11 | T102 to T109 |

Where a PR's tasks span several stories, split it by story if it would pass 500 changed lines or 10 code files.

### Within Each User Story

- Pure functions and templates before the services that use them
- Repositories before services, services before processor steps, tRPC procedures and routes
- A test task marked [P] is written alongside the task it covers and merged with it
- Tasks that extend `InboundEmailProcessorService.ts` (T044, T055, T062, T085, T088) are done one after another

### Parallel Opportunities

- Phase 1: T001 to T004 together
- Phase 2: T008, T009, T011, T012, T013 together once T005 to T007 are in; T015, T018, T022 beside their implementation tasks
- US1: T023, T024, T031, T032, T033, T034, T036, T038, T041 are independent files
- After US1: US4, US7, US8 and US9 can proceed in parallel with US2 → US3
- US9: T096 to T099 and T101 are independent of each other

---

## Parallel Example: User Story 1

```bash
# Pure functions with their tests, all in different files:
Task: "Implement packages/features/booking-replies/lib/replyAddress.ts with tests"
Task: "Implement packages/features/booking-replies/lib/messageId.ts with tests"
Task: "Implement packages/features/booking-replies/lib/extractReplyText.ts with tests"
Task: "Implement packages/features/booking-replies/lib/detectAutomaticMail.ts with tests"
Task: "Implement packages/features/booking-replies/lib/recognizeSender.ts with tests"
Task: "Implement packages/features/booking-replies/lib/computeRelayPlan.ts"
Task: "Implement packages/features/booking-replies/lib/buildInConversationLine.ts with tests"

# Then, in parallel with the repositories:
Task: "Create packages/emails/src/templates/BookingMessageRelayEmail.tsx"
Task: "Add relay email strings to packages/i18n/locales/en/common.json"
```

## Parallel Example: User Story 9

```bash
Task: "Implement packages/features/booking-replies/lib/inbound/SmtpInboundAdapter.ts with tests"
Task: "Implement packages/features/booking-replies/lib/inbound/MailgunInboundAdapter.ts with tests"
Task: "Implement packages/features/booking-replies/lib/inbound/SendgridInboundAdapter.ts with tests"
Task: "Create deploy/booking-replies/cal-reply-handoff.sh and README.md"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (schema, switches, Postmark intake)
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart.md scenarios 1 to 5, 11, 13 and 19, with the `booking-replies` flag on for a test instance only
5. Keep the flag off for real users until US2 and US3 are merged (TD6): before then a reply that starts with CANCEL or CONFIRM is relayed as a message and nothing is acted on

### Incremental Delivery

1. Setup + Foundational → an authenticated inbound path that queues and logs
2. US1 → replies relayed (MVP)
3. US2 → cancel by reply, with notices for commands that fail
4. US3 → confirm and decline by reply; beta with design partners can start here
5. US4 → Conversation in the app and on the booking page
6. US5 → seated events
7. US6 and US7 → clear answers and recovery of replies without the reply address
8. US8 and US9 → host controls, remaining providers, admin page and retention; required before general availability

Each step leaves earlier stories working. Nothing is user-visible on an instance until the reply domain is set and the flag is on.

### Parallel Team Strategy

After Phase 2 and US1:

- Developer A: US2 → US3 → US6
- Developer B: US4 (starting with T064 at any time) → US5
- Developer C: US8, then US9, then US7

---

## Notes

- [P] tasks touch different files and do not wait on unfinished tasks
- Field constraints are stated only in data-model.md; tasks cite `Entity.field` and do not repeat them
- Schema changes, the two new dependencies and the `BookingAccessService` change are "ask first" items decided without a maintainer (T002, T005, T006, T064); they must be confirmed in PR review
- Commit after each task or logical group, using conventional commit titles (`feat(booking-replies): …`, `fix(bookings): …`), and open PRs as drafts
- Stop at any checkpoint to validate the story on its own
