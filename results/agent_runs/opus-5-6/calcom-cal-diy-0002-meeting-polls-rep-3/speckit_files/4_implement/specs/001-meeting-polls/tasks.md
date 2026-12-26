---

description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The repository requires 80% coverage of new code, and the plan and SC-004 to SC-009 call for concurrency, permission, privacy and address-policy tests. Write each story's tests first and see them fail.

**Organization**: One phase per user story, in priority order. Stories build on some shared pieces; see [Dependencies](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with neighbouring [P] tasks: different files, and no dependency on an unfinished task in the same group
- **[Story]**: the user story served (US1–US10)
- Paths are relative to the repository root

## Conventions for every task

- "Router" means `packages/trpc/server/routers/viewer/polls/`. A procedure `x` has `x.schema.ts` and `x.handler.ts` there and is registered in `_router.ts`. Its input, access, output and errors are defined in [contracts/trpc-polls.md](./contracts/trpc-polls.md).
- Unit tests sit beside their source as `*.test.ts`; tests against Postgres are `*.integration-test.ts`.
- Every new service or repository gets a `.module.ts` in `packages/features/polls/di/` bound to its token, and a container if it is called from outside the feature.
- Every change to a poll writes its `PollActivity` entry in the same transaction.
- Lock order is always poll → participant → proposed time (research R3).
- Field rules are not repeated here. `data-model.md` is the source.

---

## Phase 1: Setup

**Purpose**: Know the starting state and register the feature

- [X] T001 Install dependencies, set up `.env` as in `specs/001-meeting-polls/quickstart.md`, and record the results of `yarn type-check:ci --force` and of the existing tests in `packages/features/bookings`, `packages/features/booking-audit` and `packages/app-store/ics-feedcalendar`, so later regressions are recognisable
- [X] T002 Check that the `PollActivity.type` values in `specs/001-meeting-polls/data-model.md` can measure SC-003, SC-004, SC-006 and SC-011 (FR-068). The PRD was not available during planning, so record the mapping and any gap in `specs/001-meeting-polls/research.md` before the schema is written
- [X] T003 [P] Add `"meeting-polls": boolean` to `AppFlags` in `packages/features/flags/config.ts` and fix any exhaustive uses the type check reports
- [X] T004 [P] Add `"polls"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, identity, permissions, privacy filter and the empty router

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and shared types

- [X] T005 Add the enums and the `Poll` and `PollOption` models with relations and indexes to `packages/prisma/schema.prisma`. Constraints per data-model.md for `Poll.id`, `Poll.uid`, `Poll.ownerId`, `Poll.eventTypeId`, `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.bookingFields`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.opensAt`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.seatsPerOption`, `Poll.claimsPerParticipant`, `Poll.showOnBookingPage`, `Poll.status`, `Poll.closedReason`, `Poll.bookingId`, `Poll.createdAt`, `Poll.updatedAt`, `Poll.finalizedAt`, `PollOption.id`, `PollOption.pollId`, `PollOption.startTime`, `PollOption.endTime`
- [X] T006 Add `PollParticipant`, `PollAnswer` and `PollClaim` to `packages/prisma/schema.prisma`. Constraints per data-model.md for `PollParticipant.id`, `PollParticipant.pollId`, `PollParticipant.email`, `PollParticipant.name`, `PollParticipant.role`, `PollParticipant.accessNonce`, `PollParticipant.userId`, `PollParticipant.emailVerifiedAt`, `PollParticipant.comment`, `PollParticipant.timeZone`, `PollParticipant.locale`, `PollParticipant.invitedAt`, `PollParticipant.inviteSentAt`, `PollParticipant.respondedAt`, `PollParticipant.inviteMessage`, `PollParticipant.createdAt`, `PollParticipant.updatedAt`, `PollAnswer.participantId`, `PollAnswer.optionId`, `PollAnswer.value`, `PollAnswer.updatedAt`, `PollClaim.id`, `PollClaim.optionId`, `PollClaim.participantId`, `PollClaim.bookingId`, `PollClaim.createdAt`, `PollClaim.releasedAt`
- [X] T007 Add `PollBrowserSession`, `PollVerification`, `PollActivity`, `PollInstanceSettings` and `PollRateLimit` to `packages/prisma/schema.prisma`. Constraints per data-model.md for `PollBrowserSession.id`, `PollBrowserSession.participantId`, `PollBrowserSession.tokenHash`, `PollBrowserSession.mailboxProven`, `PollBrowserSession.isEmbed`, `PollBrowserSession.createdAt`, `PollBrowserSession.expiresAt`, `PollVerification.id`, `PollVerification.pollId`, `PollVerification.email`, `PollVerification.codeHash`, `PollVerification.browserTokenHash`, `PollVerification.payload`, `PollVerification.attempts`, `PollVerification.expiresAt`, `PollVerification.consumedAt`, `PollActivity.id`, `PollActivity.pollId`, `PollActivity.type`, `PollActivity.actorType`, `PollActivity.actorParticipantId`, `PollActivity.subjectParticipantId`, `PollActivity.actorName`, `PollActivity.subjectName`, `PollActivity.metadata`, `PollActivity.createdAt`, `PollInstanceSettings.id`, `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckEnabled`, `PollInstanceSettings.approvedCalendarHosts`, `PollInstanceSettings.updatedById`, `PollInstanceSettings.updatedAt`, `PollRateLimit.key`, `PollRateLimit.windowStart`, `PollRateLimit.count`, `PollRateLimit.expiresAt`
- [X] T008 Generate `packages/prisma/migrations/<ts>_add_meeting_polls/migration.sql`, add by hand the partial unique index on active claims from data-model.md (PollClaim), and confirm that no existing table is altered. Run `yarn prisma generate` (depends on T005, T006, T007)
- [X] T009 Create `packages/prisma/migrations/<ts>_seed_meeting_polls_feature/migration.sql` inserting the `meeting-polls` feature row **disabled**, with `ON CONFLICT DO NOTHING` (depends on T008)
- [X] T010 [P] Create `packages/lib/dto/PollDto.ts` with Zod schemas and types for `PollView`, `MyRow`, `OtherRow`, `OrganizerData`, `SubmitResult` and `CalendarCheckResult` as in contracts/trpc-polls.md, using string unions rather than Prisma enums
- [X] T011 [P] Add the `poll_*` codes from contracts/trpc-polls.md to `packages/lib/errorCodes.ts` and their HTTP statuses to `packages/lib/server/getServerErrorFromUnknown.ts`; extend `packages/lib/server/getServerErrorFromUnknown.test.ts` to show that no poll code returns 500 and that an `ErrorWithCode` survives as the cause

### Repositories and core services

- [X] T012 Create `packages/features/polls/di/tokens.ts` with tokens for every service and repository named in plan.md, so later tasks need not edit it, and register it in `packages/features/di/tokens.ts` (depends on T008)
- [X] T013 [P] Create `packages/features/polls/repositories/PrismaPollRepository.ts`: poll and proposed-time reads and writes, `FOR UPDATE` / `FOR SHARE` locks, and open-poll count under `pg_advisory_xact_lock`. All repositories here use `select`, accept a transaction client, and filter child ids by `pollId` (FR-012)
- [X] T014 [P] Create `packages/features/polls/repositories/PrismaPollParticipantRepository.ts`: rows, answers and totals aggregated in SQL
- [X] T015 [P] Create `packages/features/polls/repositories/PrismaPollBrowserSessionRepository.ts`: create, find by hash, revoke one, all, or all unproven sessions of a row
- [X] T016 [P] Create `packages/features/polls/repositories/PrismaPollActivityRepository.ts`: insert and paged read. `PollActivity.metadata` must follow its data-model.md rule on forbidden content
- [X] T017 [P] Create `packages/features/polls/repositories/PrismaPollInstanceSettingsRepository.ts` and `packages/features/polls/services/PollSettingsService.ts` with reading only; a missing row gives the data-model.md defaults
- [X] T018 [P] Create `packages/features/polls/lib/pollSecrets.ts` with tests: poll uid, access nonce, personal-link key and check, code and HMAC, browser token and hash, and anonymous sort key. Use HKDF from `NEXTAUTH_SECRET` with separate labels and constant-time comparison (research R8, FR-025)
- [X] T019 Create `packages/features/polls/repositories/PrismaPollRateLimitRepository.ts` (atomic upsert) and `packages/features/polls/services/PollRateLimitService.ts` with the table in research R10. Keys are hashed. Add `PollRateLimitService.integration-test.ts` for concurrent increments, window change, and working without `UNKEY_ROOT_KEY` (FR-064)
- [X] T020 Create `packages/features/polls/services/PollAccessService.ts`: resolve owner, co-organizer, participant or visitor from the session and poll cookie on each request, with the rules on verified email, cookie precedence and `surface: "embed"` from research R8 and R9, and an `assertCan(action)` check (depends on T013, T014, T015, T018)
- [X] T021 Test every cell of the FR-010 table, unverified accounts, embeds, revoked and expired sessions, and a role change taking effect on the next call, in `packages/features/polls/services/PollAccessService.test.ts` (FR-009, FR-010, FR-014, FR-024)
- [X] T022 [P] Create `packages/features/polls/lib/projectPoll.ts`: a pure function from full poll and viewer to `PollView`, with no server imports (FR-029, FR-030, FR-034). An unknown visibility value is treated as Hidden
- [X] T023 Test every cell of the FR-029 table in `packages/features/polls/lib/projectPoll.test.ts`, checking the serialised output for other people's emails, ids, timestamps, roles, invited people without answers, private location details, and the absence of `organizer` (depends on T022)

### Router skeleton

- [X] T024 [P] Create `middlewares/pollFeatureMiddleware.ts` (uncached `PrismaFeatureRepository`; off gives `NOT_FOUND`) and `middlewares/pollOriginMiddleware.ts` (research R9) in `packages/trpc/server/routers/viewer/polls/`, with tests for a foreign, missing and matching `Origin` (FR-015, FR-062)
- [X] T025 Create `_router.ts` in `packages/trpc/server/routers/viewer/polls/`, register it as `polls` in `packages/trpc/server/routers/viewer/_router.tsx`, and add `apps/web/pages/api/trpc/polls/[trpc].ts` with `Cache-Control: private, no-store` (depends on T004, T024)
- [X] T026 Implement the `get` procedure in `packages/trpc/server/routers/viewer/polls/get.handler.ts` through a `PollViewService` in `packages/features/polls/services/PollViewService.ts`, which loads the poll, resolves the actor and applies `projectPoll`. The poll page will call the same service (FR-032; depends on T020, T022, T025)

**Checkpoint**: `polls.get` returns a filtered view of a poll inserted by hand, and 404 while the feature is off. User story work can begin.

---

## Phase 3: User Story 1 - Create a poll, collect answers without accounts (Priority: P1) 🎯 MVP

**Goal**: An owner creates and manages a poll; participants answer through a plain link.

**Independent Test**: Create a poll with five times, answer from two signed-out browsers, and check that the owner sees both rows and correct totals, and that each participant can edit only their own row.

### Tests for User Story 1

- [X] T027 [P] [US1] Test create, edit, close, reopen, duplicate and delete in `packages/features/polls/services/PollService.integration-test.ts`: limits on times, the open-poll limit under simultaneous requests, `CONFLICT` with affected times, the type lock, reduced privacy refused after a response, and a foreign event type refused
- [X] T028 [P] [US1] Test saving in `packages/features/polls/services/PollParticipantService.integration-test.ts`: new row, edit of own row, participant limit under simultaneous requests, simultaneous saves with one email, option ids of another poll, before opening, after deadline, closed, past times, and `role` or `email` in the input having no effect

### Implementation for User Story 1

- [X] T029 [P] [US1] Create shared input schemas in `packages/features/polls/lib/pollSchemas.ts` enforcing the data-model.md limits for `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.opensAt`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.seatsPerOption`, `Poll.claimsPerParticipant`, `Poll.showOnBookingPage`, `PollOption.startTime`, `PollParticipant.email`, `PollParticipant.name` and `PollParticipant.comment` (FR-003, FR-004, FR-028)
- [X] T030 [US1] Implement create, update, close, reopen, duplicate and delete in `packages/features/polls/services/PollService.ts` with the status and integrity rules in data-model.md. Duplicating copies only what FR-006 allows; the invite list is copied only on request (FR-001, FR-005; depends on T029)
- [X] T031 [US1] Add event type prefill in `packages/features/polls/services/PollEventTypeDefaultsService.ts`: details, booking questions, first usable location without attendee input, and `hasPrice` (FR-002, research R5)
- [X] T032 [US1] Add `packages/features/polls/services/PollEditorAvailabilityService.ts`: working hours and busy blocks for the owner, working hours only for co-organizers (research R11)
- [X] T033 [US1] Implement saving in `packages/features/polls/services/PollParticipantService.ts` for recognised people, verified account matches, and new addresses in open, fully visible polls. Refuse every other case without changing anything; US3 replaces that refusal with the code step (FR-018, FR-019, FR-026, FR-027; depends on T029)
- [X] T034 [US1] Create `packages/features/polls/services/PollVerificationService.ts` with browser sessions only: recognise the browser after saving, open a personal link, and sign out this browser (FR-020, FR-024)
- [X] T035 [P] [US1] Add the personal-link email: `packages/emails/src/templates/PollPersonalLinkEmail.tsx`, its export in `packages/emails/src/templates/index.ts`, `packages/emails/templates/poll-personal-link-email.ts`, and a new `packages/emails/poll-email-service.ts`. Test that user text is escaped (FR-058)
- [X] T036 [US1] Add procedures `create`, `update`, `close`, `reopen`, `duplicate`, `delete`, `list`, `getEventTypeDefaults` and `getEditorAvailability` to `packages/trpc/server/routers/viewer/polls/_router.ts` (depends on T030, T031, T032)
- [X] T037 [US1] Add procedures `saveAnswers`, `openPersonalLink` and `signOutBrowser` to `packages/trpc/server/routers/viewer/polls/_router.ts`, with rate limits, the cookies from contracts/pages-emails-tasks.md, and mail sent after the response (depends on T033, T034, T035, T036)
- [X] T038 [US1] Add the strings for this story to `packages/i18n/locales/en/common.json` with the prefix `poll_`
- [X] T039 [P] [US1] Create `apps/web/modules/polls/hooks/usePoll.ts` and `usePollMutations.ts`: `staleTime` 10 s and invalidation after every change (FR-032)
- [X] T040 [P] [US1] Create `apps/web/modules/polls/components/PollTimeZoneSelect.tsx` and `PollTime.tsx`: browser zone by default, always named, with a switcher (FR-008)
- [X] T041 [US1] Build the editor in `apps/web/modules/polls/views/poll-editor-view.tsx` and `apps/web/modules/polls/components/PollWeekPicker.tsx` on `apps/web/modules/calendars/weeklyview`: dashed outline and text label for times outside availability, a keyboard-usable way to add a time, settings, price notice, and confirmation before answers are lost (FR-003, FR-004)
- [X] T042 [P] [US1] Build `apps/web/modules/polls/components/PollAnswerGrid.tsx`, with cards on phones and labelled radio groups, and `PollResults.tsx`, which does not rely on colour alone (FR-069). Add component tests
- [X] T043 [US1] Build `apps/web/modules/polls/views/poll-view.tsx`: details, the states of `PollView.state`, name and email form, comment, "Edit my answers", "Not you?", and the organizer's rows and totals. Read `#k=`, clear it with `history.replaceState`, then post it (FR-025; depends on T039, T040, T042)
- [X] T044 [US1] Add `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx`: render through `PollViewService`, 404 for unknown polls or feature off, `noindex, nofollow`, no participant data in the title (FR-035; depends on T043)
- [X] T045 [US1] Add headers for `/poll/:uid` and its embed route in `apps/web/next.config.ts`, placed after the general `/:path*` rules, which would otherwise override `Referrer-Policy`. Extend `apps/web/test/lib/next-config.test.ts` and `apps/web/test/lib/pagesAndRewritePaths.test.ts`
- [X] T046 [US1] Add `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`, `new/page.tsx` beneath it, and `apps/web/modules/polls/views/polls-list-view.tsx` with close, reopen, duplicate and delete, warning about upcoming bookings (depends on T041)
- [X] T047 [US1] Add the "Polls" entry in `apps/web/modules/shell/navigation/Navigation.tsx`, and "Create poll from this event type" in both menus of `apps/web/modules/event-types/views/event-types-listing-view.tsx`, both only while the feature is on
- [X] T048 [US1] Cover the independent test and acceptance scenarios 1–7 in `apps/web/playwright/meeting-polls.e2e.ts`

**Checkpoint**: Polls collect answers end to end.

---

## Phase 4: User Story 2 - Book the winning time (Priority: P1)

**Goal**: An organizer turns a time into exactly one normal booking.

**Independent Test**: Finalize an answered poll and check the booking, calendar event, video link, emails and poll status.

### Tests for User Story 2

- [X] T049 [P] [US2] Test the trusted path in `packages/features/bookings/lib/handleNewBooking/test/trusted-booking.test.ts`: hooks commit or roll back with the insert, `onCommitted` runs at most once, a blocked booker calls no hooks, attendee names are kept, dropped attendees are reported, confirmation, payment and limits are skipped, and polls work with and without an event type and for owners who disallow dynamic booking
- [X] T050 [P] [US2] Test that every trusted field name sent in a public request body has no effect, in `packages/features/bookings/lib/handleNewBooking/test/trusted-booking-public-input.test.ts` (FR-048)
- [X] T051 [P] [US2] Test `packages/prisma/extensions/booking-idempotency-key.ts` in `packages/prisma/extensions/booking-idempotency-key.test.ts`: `poll:` keys are kept, any other supplied key is still replaced, and cancelling clears the key
- [X] T052 [P] [US2] Test finalizing in `packages/features/polls/services/PollFinalizeService.integration-test.ts`: simultaneous attempts give one booking, a failed booking leaves the poll open, foreign participant and option ids, participants refused, an unlisted time, a cancelled booking then reopen and finalize, and a source event type with confirmation, price or seats

### Implementation for User Story 2

- [X] T053 [US2] Keep supplied keys that start with `poll:` in `packages/prisma/extensions/booking-idempotency-key.ts`
- [X] T054 [US2] Add `TrustedBookingContext` from contracts/booking-integration.md to `packages/features/bookings/lib/dto/types.d.ts` (the plan calls this file `types.ts`)
- [X] T055 [US2] Call `beforePersist` and `afterPersist` inside the existing transaction of `saveBooking` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, and accept the supplied idempotency key (depends on T054)
- [X] T056 [US2] Let `packages/features/bookings/lib/handleNewBooking/loadUsers.ts` and `loadAndValidateUsers.ts` take the trusted event type's users, skipping the username lookup and dynamic-booking check (depends on T054)
- [X] T057 [US2] Add `createTrustedBooking` to `packages/features/bookings/lib/service/RegularBookingService.ts` with `trusted` as a separate handler argument: supplied event type, named attendees, `uidSeed`, skipped checks, `onCommitted`, and removal of external events if the booking was cancelled before the remaining work finished (research R1, R2, R4; depends on T055, T056)
- [X] T058 [US2] Run all existing tests in `packages/features/bookings` **without editing them** and compare with T001. Measure the time before the insert and record it in the pull request, since SC-005 depends on it
- [X] T059 [P] [US2] Create `packages/features/polls/lib/buildPollEventType.ts` with tests for each setting neutralised in research R1, the missing or deleted source, and no event type link for a seated source
- [X] T060 [P] [US2] Add optional `pollUid` to the version 1 fields in `packages/features/booking-audit/lib/actions/CreatedAuditActionService.ts` and `CancelledAuditActionService.ts`; extend their tests in `__tests__/` to show old records still parse
- [X] T061 [US2] Create `packages/features/polls/services/PollBookingAuditService.ts`: resolve the actor before the transaction, insert the created record inside it, and record cancellations afterwards (FR-065, research R12; depends on T060)
- [X] T062 [US2] Implement manual finalize in `packages/features/polls/services/PollFinalizeService.ts`: attendees with a mailbox-proven person first, owner left out unless alone, booking answers, `metadata.pollUid`, state change in `afterPersist`, `notAdded`, and a decoy booking treated as failure (FR-047, FR-049, FR-051; depends on T053, T057, T059, T061)
- [X] T063 [US2] Add the "Poll finalized" email with a calendar file holding title and time only: `packages/emails/src/templates/PollFinalizedEmail.tsx`, `packages/emails/templates/poll-finalized-email.ts`, `packages/emails/poll-email-service.ts`; send one message per person who answered (FR-058, FR-059)
- [X] T064 [US2] Add the `finalize` procedure to `packages/trpc/server/routers/viewer/polls/_router.ts`, and have `PollViewService` resolve `booked` through `fromReschedule` (depends on T062, T063)
- [X] T065 [US2] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T066 [US2] Build `apps/web/modules/polls/components/PollManagementPanel.tsx`, shown to organizers in `poll-view.tsx`, with edit, close, reopen, duplicate and "Book this time"
- [X] T067 [US2] Build `apps/web/modules/polls/components/FinalizePollDialog.tsx`: preselected attendees, adding people, another time, booking questions, the warning that attendees may see one another, dropped people, and the "already finalized" message (depends on T064, T066)
- [X] T068 [US2] Link poll bookings to their poll in `apps/web/components/booking/BookingListItem.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`, and hide reschedule for those without an event type in `apps/web/components/booking/actions/bookingActions.ts` with a test (FR-052, research P1)
- [X] T069 [US2] Test that `BOOKING_CREATED` carries `metadata.pollUid` and no personal link or participant id, in `packages/features/polls/services/pollWebhooks.test.ts` (FR-066)
- [X] T070 [US2] Add quickstart scenarios 2, 3 and 15 (finalize part) to `apps/web/playwright/meeting-polls.e2e.ts`

**Checkpoint**: A group poll replaces the external tool completely for one organizer.

---

## Phase 5: User Story 3 - Come back from another device without a duplicate (Priority: P1)

**Goal**: A second device joins the existing row, but only after the mailbox is proven.

**Independent Test**: Answer on a laptop, answer again on a phone with the same email in other letter case, enter the code, and find one row with the newer answers.

### Tests for User Story 3

- [X] T071 [P] [US3] Test codes in `packages/features/polls/services/PollVerificationService.integration-test.ts`: expiry, single use, five wrong attempts including simultaneous ones, wrong browser, wrong poll, resubmission, a row that became co-organizer or was removed meanwhile, a poll that closed meanwhile, and unproven sessions removed after proof (FR-021, FR-022)

### Implementation for User Story 3

- [X] T072 [US3] Create `packages/features/polls/repositories/PrismaPollVerificationRepository.ts`: atomic attempt count, single consumption and opportunistic clean-up, per data-model.md `PollVerification.attempts`, `PollVerification.consumedAt` and `PollVerification.expiresAt`
- [X] T073 [US3] Add pending submissions, code issue and code check to `packages/features/polls/services/PollVerificationService.ts`. `PollVerification.payload` is validated with Zod again before it is applied (depends on T072)
- [X] T074 [US3] Replace the US1 refusal in `packages/features/polls/services/PollParticipantService.ts` with `code_required`, and apply the stored answers under the poll lock after proof (depends on T073)
- [X] T075 [P] [US3] Add the one-time code email: `packages/emails/src/templates/PollVerificationCodeEmail.tsx`, `packages/emails/templates/poll-verification-code-email.ts`, `packages/emails/poll-email-service.ts`. It does not say whether a row exists
- [X] T076 [US3] Add `verifyCode` to `packages/trpc/server/routers/viewer/polls/_router.ts` with rate limits, and send codes after the response in `saveAnswers.handler.ts` (depends on T074, T075)
- [X] T077 [US3] Build `apps/web/modules/polls/components/PollCodeStep.tsx`: browser token kept in memory, resend, one-time-code autofill, announced errors, answers kept on failure. Use it in `poll-view.tsx` and add its strings to `packages/i18n/locales/en/common.json` (depends on T076)
- [X] T078 [US3] Add quickstart scenarios 4 and 5 to `apps/web/playwright/meeting-polls.e2e.ts`

**Checkpoint**: No duplicates, and knowing an address gives no access.

---

## Phase 6: User Story 4 - Keep participants and the owner's calendar private (Priority: P1)

**Goal**: Hidden and Anonymous polls reveal nothing they should not, and organizers can check this themselves.

**Independent Test**: As a participant in each mode, inspect the page and all data it receives.

### Tests for User Story 4

- [X] T079 [P] [US4] Test uniform responses in `packages/trpc/server/routers/viewer/polls/saveAnswers.handler.test.ts`: for Hidden and Anonymous polls, known, invited, uninvited, over-mail-limit and over-participant-limit addresses give the same body shape and write a verification record, and only eligible ones cause mail (FR-023)
- [X] T080 [P] [US4] Test conflicts in `packages/features/polls/services/PollConflictService.test.ts`: titles for the owner, booleans for co-organizers, refusal for everyone else (FR-031)

### Implementation for User Story 4

- [X] T081 [US4] Send every unrecognised submission in Hidden and Anonymous polls through the code step in `packages/features/polls/services/PollParticipantService.ts`, with one failure message in `verifyCode` (research R8)
- [X] T082 [US4] Create `packages/features/polls/services/PollConflictService.ts` using the existing `overlay` calendar mode, and add the `getConflicts` procedure to `packages/trpc/server/routers/viewer/polls/_router.ts`
- [X] T083 [US4] Shuffle Anonymous rows by the sort key from `pollSecrets.ts` in `packages/features/polls/services/PollViewService.ts`, and include the key in organizer data only
- [X] T084 [US4] Add the strings for this story to `packages/i18n/locales/en/common.json`, including "If this address can take part, we've sent it a code"
- [X] T085 [US4] Add "View as participant" in `apps/web/modules/polls/components/PollManagementPanel.tsx`, applying `projectPoll` in the browser without a request; test that it equals the server's result (FR-033)
- [X] T086 [US4] Show conflicts in the panel through `apps/web/modules/polls/components/PollConflicts.tsx`, never merged into the poll query's cache (depends on T082)
- [X] T087 [US4] Add quickstart scenarios 6, 7 (page) and 10 to `apps/web/playwright/meeting-polls.e2e.ts`: check page source and `polls.get` in each mode, and that another site cannot frame the page (SC-007)

**Checkpoint**: All P1 stories are complete.

---

## Phase 7: User Story 5 - Sign-up sheets that never overbook (Priority: P2)

**Goal**: Each claim is an immediate booking, and limits hold under load.

**Independent Test**: Send many simultaneous claims for one place; exactly one succeeds, with exactly one booking.

### Tests for User Story 5

- [X] T088 [P] [US5] Test claims in `packages/features/polls/services/PollClaimService.integration-test.ts`: 50 claims for 1 place, 3 bookings at one time, 5 simultaneous claims at a limit of 1, a repeated claim, a claim racing with close, with row removal and with lowered limits, a failed booking, a booking cancelled or moved elsewhere, and unclaiming someone else's claim
- [X] T089 [P] [US5] Test the trusted cancel in `packages/features/bookings/lib/handleCancelBooking/test/trusted-cancel.test.ts`: allowed despite `disableCancelling`, a required reason or changed seat settings, `metadata.pollUid` for poll bookings, and an unchanged payload otherwise

### Implementation for User Story 5

- [X] T090 [US5] Add `cancelTrustedBooking` to `packages/features/bookings/lib/handleCancelBooking.ts` and `metadata.pollUid` to the cancel webhook for poll bookings only (research R13, FR-066)
- [X] T091 [US5] Create `packages/features/polls/repositories/PrismaPollClaimRepository.ts` with the single definition of an active claim from data-model.md, used by every count, and marking of stale claims
- [X] T092 [US5] Implement claiming in `packages/features/polls/services/PollClaimService.ts`: unlocked pre-check, locks and re-checks in `beforePersist`, insert in `afterPersist`, answer on `onCommitted` and the rest under `waitUntil` (FR-054, FR-055, FR-056; depends on T091, T057)
- [X] T093 [US5] Implement unclaiming in `packages/features/polls/services/PollClaimService.ts`, own claim for participants and any for organizers, with the cancel history record (FR-057; depends on T090, T092)
- [X] T094 [US5] Support a pending claim with its question answers in `packages/features/polls/services/PollVerificationService.ts`, including people whose address needs verification before booking (research R1)
- [X] T095 [US5] Refuse to change or remove times with active claims, to change the duration, and to lower limits below current use in `packages/features/polls/services/PollService.ts`; extend its integration test
- [X] T096 [US5] Fill `places`, `claims` and `claimedOptionIds` in `packages/features/polls/services/PollViewService.ts` and `packages/features/polls/lib/projectPoll.ts`, extending the privacy tests to sheets
- [X] T097 [US5] Add `claim` and `unclaim` to `packages/trpc/server/routers/viewer/polls/_router.ts` with rate limits (depends on T093, T094)
- [X] T098 [US5] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T099 [US5] Build `apps/web/modules/polls/components/SignUpSheet.tsx` and `ClaimDialog.tsx`: free places, full times, limit reached, opening time, booking questions, confirmation screen, unclaim. Use them in `poll-view.tsx` and add the sheet settings to `poll-editor-view.tsx` (FR-051, FR-053; depends on T097, T096)
- [X] T100 [US5] Add quickstart scenarios 12, 14 and 15 (unclaim part) to `apps/web/playwright/meeting-polls.e2e.ts`
- [X] T101 [US5] Write `scripts/polls-load-check.ts` for the load check in quickstart.md, run it against a production build, and record the result. If 95% are not under 300 ms, profile the time before the insert first (SC-005)

**Checkpoint**: Sheets work and hold their limits.

---

## Phase 8: User Story 6 - Invite people and bring in co-organizers (Priority: P2)

**Goal**: Invitations with personal links, and co-organizers without accounts.

**Independent Test**: Invite three people, promote one, and run the poll to finalization from that person's emailed link while signed out.

### Tests for User Story 6

- [X] T102 [P] [US6] Test `packages/features/polls/lib/parseInviteList.ts` in `parseInviteList.test.ts`: plain addresses, name,email CSV with quotes, line numbers of invalid lines, repeats in other letter case, and very large input
- [X] T103 [P] [US6] Test roles and links in `packages/features/polls/services/PollParticipantRoles.integration-test.ts`: promotion, demotion, email change and reset end old links and sessions; the new link goes only to the current address; an email already in the poll is refused; row removal cancels upcoming claims; a duplicate made by a co-organizer has only that co-organizer (FR-006, FR-011, FR-013, FR-014)

### Implementation for User Story 6

- [X] T104 [P] [US6] Implement `packages/features/polls/lib/parseInviteList.ts`
- [X] T105 [P] [US6] Add the invitation and co-organizer emails: `packages/emails/src/templates/PollInvitationEmail.tsx`, `PollCoOrganizerEmail.tsx`, `packages/emails/templates/poll-invitation-email.ts`, `poll-co-organizer-email.ts`, and `packages/emails/poll-email-service.ts`
- [X] T106 [US6] Add inviting to `packages/features/polls/services/PollParticipantService.ts` under the participant limit, and the `pollInvitations` task in `packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasks/polls/sendPollInvitations.ts`. It marks each row so a retry resumes, and its payload holds the poll id only (FR-016; depends on T104, T105)
- [X] T107 [US6] Add role changes, row edits, removal and link reset to `packages/features/polls/services/PollParticipantService.ts`, rotating `PollParticipant.accessNonce` and clearing `PollParticipant.emailVerifiedAt` as data-model.md defines. Removal cancels claims through `PollClaimService` after confirmation (depends on T093)
- [X] T108 [US6] Extend duplicating in `packages/features/polls/services/PollService.ts` for co-organizers and for copying the invite list (FR-006)
- [X] T109 [P] [US6] Add a formula-safe export helper with tests to `packages/lib/csvUtils.ts` and a new `packages/lib/csvUtils.test.ts`, leaving `objectsToCsv` as it is (FR-007)
- [X] T110 [US6] Add `invite`, `setRole`, `editParticipant`, `removeParticipant`, `resetLink`, `getActivity` and `export` to `packages/trpc/server/routers/viewer/polls/_router.ts` (depends on T106, T107, T108)
- [X] T111 [US6] Add the strings for this story to `packages/i18n/locales/en/common.json`, with the exact refusal message from User Story 6
- [X] T112 [P] [US6] Build `apps/web/modules/polls/components/SharePollDialog.tsx`: plain link, printable QR code of that link using `qrcode`, and invitations with a report of invalid and repeated lines (FR-017)
- [X] T113 [P] [US6] Build `apps/web/modules/polls/components/PollParticipantsManager.tsx`: roles, edits, reset, removal with claim warning
- [X] T114 [P] [US6] Build `apps/web/modules/polls/components/PollActivityList.tsx` and `PollCsvExportButton.tsx` (FR-067)
- [X] T115 [US6] Add the three parts to `apps/web/modules/polls/components/PollManagementPanel.tsx`, hiding delete and conflict details from co-organizers (depends on T110, T112, T113, T114)
- [X] T116 [US6] Add the independent test and quickstart scenarios 8 and 9 to `apps/web/playwright/meeting-polls.e2e.ts`

**Checkpoint**: A poll can be run by someone without an account.

---

## Phase 9: User Story 7 - Check against my calendar (Priority: P2)

**Goal**: Answers pre-filled from a calendar link, without exposing the internal network.

**Independent Test**: Check a public calendar, an approved internal calendar, a login page and an unapproved internal address.

### Tests for User Story 7

- [X] T117 [P] [US7] Write characterisation tests for the current ICS Feed behaviour in `packages/app-store/ics-feedcalendar/lib/CalendarService.test.ts`: free events, repeats, all-day events, time zones, travel time. These must pass **before** any extraction (FR-045)
- [X] T118 [P] [US7] Test `packages/features/polls/calendar-check/addressPolicy.ts` in `addressPolicy.test.ts`: every range and metadata address in research R6, IPv4-mapped, NAT64, 6to4 and Teredo forms, approved host and port, and addresses refused even when approved (FR-039)
- [X] T119 [P] [US7] Test the fetcher against local servers in `packages/features/polls/calendar-check/CalendarLinkFetcher.test.ts`: no connection for refused literals, hostnames, redirects and changing resolution; a host with one refused address; 6 redirects; compressed, slow and endless bodies; no preview if any hop was internal (FR-040, FR-041, FR-042, FR-044)

### Implementation for User Story 7

- [X] T120 [US7] Extract `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` from `CalendarService.ts` with options that keep today's output, then add the poll options and work limits from research R7 with tests in `parseIcsBusyTimes.test.ts` (depends on T117)
- [X] T121 [US7] Implement `packages/features/polls/calendar-check/addressPolicy.ts` with `ipaddr.js`
- [X] T122 [US7] Implement `packages/features/polls/calendar-check/CalendarLinkFetcher.ts` with pinned lookup, connected-address check, manual redirects, one 10 s deadline, a 5 MB limit after decompression, and typed results. Do not change `packages/lib/ssrfProtection.ts` (depends on T121)
- [X] T123 [US7] Implement `packages/features/polls/calendar-check/CalendarCheckService.ts`: poll state, recognised participants for invited-only polls, the admin switch, at most 4 checks at once, busy option ids only, and logs limited to host, result, duration and size (FR-036, FR-037, FR-038, FR-043; depends on T122, T120)
- [X] T124 [US7] Add the caller's own connected calendars to `packages/features/polls/calendar-check/CalendarCheckService.ts`, taking the user from the session only (FR-046)
- [X] T125 [US7] Add `checkCalendarLink` and `checkConnectedCalendars` as mutations to `packages/trpc/server/routers/viewer/polls/_router.ts` with rate limits, and confirm that no error path or request log includes the link (depends on T123, T124)
- [X] T126 [US7] Build `apps/web/modules/polls/components/CalendarCheckDialog.tsx`: pre-fills without saving, shows the preview as a text node, and explains each result. Use it in `poll-view.tsx` and add its strings to `packages/i18n/locales/en/common.json` (depends on T125)
- [X] T127 [US7] Go through the calendar table in `specs/001-meeting-polls/quickstart.md`, try real links from the providers in SC-010 where available, search the server log for links, and record in the pull request which providers were not tried

**Checkpoint**: Calendar check works and stays inside its limits.

---

## Phase 10: User Story 8 - Automatic booking at the deadline (Priority: P3)

**Goal**: The most popular time is booked when the deadline passes.

**Independent Test**: Let deadlines pass on polls with a winner, a tie and no Yes answers.

### Tests for User Story 8

- [X] T128 [P] [US8] Test `packages/features/polls/lib/selectWinner.ts` in `selectWinner.test.ts`: winner, tie, If need be not breaking ties, past times, no Yes
- [X] T129 [P] [US8] Test the task in `packages/features/tasker/tasks/polls/pollDeadline.integration-test.ts`: run twice, run beside a manual finalize, moved deadline, closed poll, feature off, booking failure, infrastructure error retried

### Implementation for User Story 8

- [X] T130 [P] [US8] Implement `packages/features/polls/lib/selectWinner.ts`
- [X] T131 [P] [US8] Add the deadline reminder and auto-finalize failed emails: `packages/emails/src/templates/PollDeadlineReminderEmail.tsx`, `PollAutoFinalizeFailedEmail.tsx`, their pairs in `packages/emails/templates/`, and `packages/emails/poll-email-service.ts`
- [X] T132 [US8] Add automatic finalize to `packages/features/polls/services/PollFinalizeService.ts`: system actor, no booking questions, awaits all work, and on failure closes with `AUTO_FINALIZE_FAILED` as defined for `Poll.closedReason` in data-model.md (FR-050; depends on T130)
- [X] T133 [US8] Add `pollDeadline` and `pollDeadlineReminder` to `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, with handlers in `packages/features/tasker/tasks/polls/` (depends on T132, T131)
- [X] T134 [US8] Create and replace both tasks in the poll's transaction on create, update, close, reopen and duplicate in `packages/features/polls/services/PollService.ts`, deleting any earlier task with the same reference first (research R14; depends on T133)
- [X] T135 [US8] Add the auto-finalize setting to `apps/web/modules/polls/views/poll-editor-view.tsx`, the failure state to `PollManagementPanel.tsx`, and their strings to `packages/i18n/locales/en/common.json`
- [X] T136 [US8] Run quickstart scenario 16 through `/api/tasks/cron`

**Checkpoint**: Polls can finish by themselves.

---

## Phase 11: User Story 9 - Find polls from the booking page and in an embed (Priority: P3)

**Goal**: Opt-in link on the owner's page, and a safe embed.

**Independent Test**: Turn the setting on and off and view the public page signed out; answer a poll inside an embed.

### Implementation for User Story 9

- [X] T137 [P] [US9] Add `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` following `apps/web/app/(booking-page-wrapper)/[user]/embed/page.tsx`, passing `surface: "embed"` through `poll-view.tsx` and every call, with the partitioned embed cookie. Answering must still work where cookies are blocked (FR-060)
- [X] T138 [US9] Add a lookup of the newest open, opted-in, anyone-can-answer poll per event type to `packages/features/polls/repositories/PrismaPollRepository.ts`, in one query for all event types, and use it in `apps/web/server/lib/[user]/getServerSideProps.ts` only while the feature is on (FR-035, FR-061)
- [X] T139 [US9] Show "Vote on a time →" as a sibling of the event type link in `apps/web/modules/users/views/users-public-view.tsx`, and extend `users-public-view.test.tsx` (depends on T138)
- [X] T140 [US9] Add "Show on my booking page" with its explanatory label to `apps/web/modules/polls/views/poll-editor-view.tsx`, unavailable for invited-only polls and hidden event types; clear it when a poll becomes invited-only in `PollService.ts`; add strings to `packages/i18n/locales/en/common.json`
- [X] T141 [US9] Test the setting, the embed for an organizer and a participant, and quickstart scenario 7 (embed) in `apps/web/playwright/meeting-polls.e2e.ts`

**Checkpoint**: Polls can be found where the organizer wants them.

---

## Phase 12: User Story 10 - Administer the feature (Priority: P3)

**Goal**: Instance admins control limits, calendar checks and approved hosts.

**Independent Test**: Change each setting and check its effect signed in and signed out.

### Implementation for User Story 10

- [X] T142 [US10] Add updating to `packages/features/polls/services/PollSettingsService.ts` with tests, validating `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll` and `PollInstanceSettings.approvedCalendarHosts` per data-model.md and rejecting always-refused hosts through `addressPolicy.ts` (FR-063; depends on T121)
- [X] T143 [US10] Add `admin.getSettings` and `admin.updateSettings` with `authedAdminProcedure` to `packages/trpc/server/routers/viewer/polls/_router.ts`, testing that a non-admin is refused (depends on T142)
- [X] T144 [US10] Add `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx`, `apps/web/modules/polls/views/poll-admin-settings-view.tsx`, the menu entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, and strings in `packages/i18n/locales/en/common.json` (depends on T143)
- [X] T145 [US10] Test with the feature off that every procedure, page, embed, task handler and the booking page link are inactive and existing bookings remain, in `apps/web/playwright/meeting-polls.e2e.ts` and `packages/trpc/server/routers/viewer/polls/_router.test.ts` (FR-062, quickstart scenario 17)

**Checkpoint**: All stories are complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks across stories, then release

- [X] T146 [P] Loop over all procedures and actors in `packages/trpc/server/routers/viewer/polls/permissions.test.ts`, so a procedure added without an access rule fails the test (SC-008)
- [X] T147 [P] Add the structured logs listed in contracts/pages-emails-tasks.md where missing in `packages/features/polls/services/`, and test that no log line contains a link, code, personal link, comment or email address (FR-068)
- [ ] T148 [P] Check the pages in `apps/web/modules/polls/` with keyboard, a screen reader and a phone-sized viewport, and fix what is found (FR-069) — *Open: keyboard, phone size and the accessibility tree are checked and fixed; a pass with a real screen reader is still to be done by a person*
- [X] T149 [P] Check `polls.get` and the page with 100 times and 500 participants, and fix slow queries in `packages/features/polls/repositories/`
- [X] T150 [P] Document polls in `agents/knowledge-base.md`, and approved calendar hosts, the effect of rotating `NEXTAUTH_SECRET` and the need for the tasks cron in `README.md`
- [X] T151 Run every scenario in `specs/001-meeting-polls/quickstart.md`, including 1, 11, 13 and 18, and record the results
- [X] T152 Run `yarn type-check:ci --force`, `yarn biome check --write .` on changed files and `TZ=UTC yarn test` from the root `package.json`, comparing with T001
- [X] T153 After the checks above and stakeholder confirmation of D1–D9 (spec.md) and P1–P7 (research.md), create `packages/prisma/migrations/<ts>_enable_meeting_polls_feature/migration.sql`. Name the affected username `poll` in the release notes (FR-062)

---

## Dependencies & Execution Order

### Phases

Setup → Foundational → user stories → Polish. Within a story: tests, then repositories, services, procedures, interface, end-to-end tests.

### User stories

```text
Foundational ─► US1 ─┬─► US2 ─┬─► US5 ─► US6
                     │        └─► US8
                     ├─► US3 ─► US4
                     ├─► US7 ─► US10
                     └─► US9
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | – |
| US2 | US1 | Rows to choose attendees from. T053–T058 need only Setup and can start early |
| US3 | US1 | Extends saving and browser sessions |
| US4 | US3; the panel from US2 (T066) | Hidden and Anonymous polls always use the code step |
| US5 | US2, US3 | Trusted booking; code step for claims |
| US6 | US5 (T093) | Only for removing a row with claims; the rest needs US2 |
| US7 | US1 | T117–T122 need only Setup |
| US8 | US2 | Same finalize service |
| US9 | US1; US4 for private polls in embeds | – |
| US10 | T121, T123 | Validates approved hosts and controls the calendar check |

### Shared files

Tasks touching `_router.ts`, `common.json`, `schema.prisma`, `poll-email-service.ts`, `poll-view.tsx`, `PollManagementPanel.tsx` or `meeting-polls.e2e.ts` conflict with each other. Run them one after another, also across stories.

### Mapping to the pull requests in plan.md

The phases group work by story; the plan merges it in small steps. Both orders satisfy the dependencies. Split further where a pull request would pass 500 lines or 10 files.

| PR | Tasks |
|---|---|
| 1 | T001–T003, T005–T011 |
| 2 | T049–T051, T053–T058, T089, T090 |
| 3 | T012–T021 |
| 4 | T004, T022–T026 |
| 5 | T027, T029–T032, T036 |
| 6 | T028, T033–T035, T037, T071–T076, T079, T081 |
| 7–8 | T038–T048, T077, T078, T083 |
| 9–10 | T052, T059–T070, T080, T082, T084–T087 |
| 11–12 | T088, T091–T101 |
| 13–14 | T102–T116 |
| 15 | T117, T120 |
| 16–17 | T118, T119, T121–T127 |
| 18 | T128–T136 |
| 19–20 | T137–T141 |
| 21 | T142–T145 |
| 22 | T146–T153 |

---

## Parallel Examples

```text
Foundational, after T012:  T013, T014, T015, T016, T017, T018
US1:   tests T027, T028; interface T039, T040, T042
US2:   tests T049, T050, T051, T052; then T059, T060
US3:   T075 beside T072
US4:   tests T079, T080
US5:   tests T088, T089
US6:   T104, T105, T109; interface T112, T113, T114
US7:   tests T117, T118, T119; then T120 beside T121
US8:   tests T128, T129; then T130, T131
US9:   T137 beside T138
Across stories, once US1 is done: US2, US3 and US7, minding the shared files above
```

---

## Implementation Strategy

### MVP first

1. Phases 1 and 2, then User Story 1. **Stop and validate** with its independent test on an instance where the flag is switched on by hand.
2. This MVP is for internal use. Known addresses are refused until US3, and Hidden and Anonymous polls accept no new people until US4.

### Incremental delivery

1. **First real release**: US1–US4. All P1 stories together replace the external tool safely.
2. **Beta**: US5 and US6 for the sign-up sheet and co-organizer partners, then US7.
3. **Completion**: US8–US10, polish, then T153 switches the feature on by default.

The feature stays disabled until T153, so each step can be merged without being reachable.

---

## Notes

- Decisions taken while generating tasks, as nobody was available: tests are included; `projectPoll` with all visibility modes is foundational, so no intermediate state can leak data; the trusted cancel sits in US5, where it is first needed.
- Schema changes and changes across several packages are "ask first" items in `CLAUDE.md`. The plan asks for confirmation at the review of PR 1.
- T058 and T117 protect existing users. Do not edit existing tests to make them pass.
- Commit after each task or small group, using conventional commits.
