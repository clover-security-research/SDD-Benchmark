---

description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (all present), quickstart.md

**Tests**: Included. The plan (Technical Context → Testing) and the repository rule `agents/rules/testing-coverage-requirements.md` (80%+ on new code) require unit, integration, security and load tests, and a small E2E for the two P1 journeys.

**Organization**: Tasks are grouped by user story. Foundational work blocks all stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US9 from spec.md
- Field constraints are defined once in [data-model.md](./data-model.md). Tasks cite them as `data-model.md Entity.field` instead of repeating them.

## Path Conventions

Monorepo (see plan.md "Source Code"): `packages/prisma/`, `packages/lib/`, `packages/features/polls/`, `packages/emails/`, `packages/trpc/server/routers/viewer/polls/`, `apps/web/`. Repository rules: Prisma only in `Prisma*Repository` classes with `select` (never `include`), `ErrorWithCode` outside tRPC, no barrel imports, DI via moduleLoader, all UI text in `packages/i18n/locales/en/common.json`, no `as any`.

## Decisions and approvals recorded (nobody was available to ask)

- **Schema change** (needs maintainer approval per CLAUDE.md): required by the feature, isolated in T004–T007 so it can ship as the first PR (research D1).
- **New dependency**: only a QR renderer, and only if none exists (T091 checks first, research D12).
- Delivery follows the PR slices in plan.md. Each phase below is sized to fit one or two slices.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Constants, flag and config that every later task reads

- [X] T001 Create `packages/lib/polls/constants.ts` with limits (3–10 times, 5000/1000/200/100 text limits, 180-day cookie, `poll_<uid>` cookie name helper), env-backed `getPollSettings()` (`POLLS_MAX_OPEN_PER_USER`=50, `POLLS_MAX_PARTICIPANTS`=500, `POLLS_CALENDAR_CHECK_ENABLED`=true, `POLLS_CALENDAR_CHECK_ALLOWED_HOSTS`), per research D11. Numeric limits must match `data-model.md` `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `PollParticipant.name`, `PollParticipant.comment`, `PollComment.body`.
- [X] T002 [P] Document the four `POLLS_*` variables in `.env.example`
- [X] T003 [P] Add `"meeting-polls"` to the flag list in `packages/features/flags/config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, repositories, DI, access resolution, base view and route helpers

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add enums `PollType`, `PollVisibility`, `PollAccess`, `PollStatus`, `PollParticipantRole`, `PollAnswerValue`, `PollClaimStatus`, `PollActivityType` and models `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollComment`, `PollActivity` (with indexes, uniques, cascade/SetNull relations, `User.polls` and `EventType.polls` back-relations) to `packages/prisma/schema.prisma`, exactly as in data-model.md (`Poll.uid`, `Poll.status`, `Poll.autoFinalize`, `Poll.showOnBookingPage`, `PollTime.startTime`, `PollTime.endTime`, `PollParticipant.emailNormalized`, `PollParticipant.tokenHash`, `PollParticipant.sessionTokenHash`, `PollParticipant.role`, `PollParticipant.invitedAt`, `PollAnswer.value`, `PollAnswer.claimStatus`, `PollActivity.type`, `PollActivity.data`)
- [X] T005 Create migration `packages/prisma/migrations/<ts>_add_meeting_polls/migration.sql` (via `yarn prisma migrate dev --create-only --name add_meeting_polls`), then hand-add the partial unique index on `PollAnswer(pollTimeId, participantId) WHERE claimStatus IN ('RESERVED','CONFIRMED')` and a `PollTime` check `endTime > startTime` per data-model.md `PollAnswer` and `PollTime.endTime`
- [X] T006 [P] Create migration `packages/prisma/migrations/<ts>_seed_meeting_polls_feature/migration.sql` inserting `meeting-polls` into `Feature` with `enabled = true`, type `OPERATIONAL`, `ON CONFLICT DO NOTHING` (pattern in `agents/rules/data-prisma-feature-flags.md`)
- [ ] T007 Run `yarn prisma generate` and confirm Prisma types compile (depends on T004)
- [X] T008 [P] Add poll error codes (`POLL_NOT_FOUND`, `POLL_CLOSED`, `POLL_FORBIDDEN`, `POLL_INVITE_ONLY`, `POLL_TIME_FULL`, `POLL_CLAIM_LIMIT`, `POLL_ALREADY_FINALIZED`, `POLL_EMAIL_TAKEN`, `POLL_PARTICIPANT_LIMIT`, `POLL_RATE_LIMITED`, plus the calendar-check codes from contracts/poll-http-api.md) to `packages/lib/errorCodes.ts` and map them to HTTP statuses where the existing mapping lives
- [X] T009 [P] Create `packages/lib/dto/PollDto.ts`: Zod schemas and types for Poll, PollTime, list item, create/update inputs, using string-literal unions instead of Prisma enums. Validation ranges follow `data-model.md` `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.autoFinalize` (rejected for sheets)
- [X] T010 [P] Create `packages/lib/dto/PollViewDto.ts`: `OrganizerPollViewDto` (includes `conflicts`) and `ParticipantPollViewDto` (no `conflicts`, no emails) with `capabilities`, per contracts/poll-view-dtos.md
- [X] T011 [P] Create `packages/features/polls/lib/participantToken.ts` (32-byte base64url generate, SHA-256 hash, constant-time compare helper) per research D2, and `packages/features/polls/lib/participantToken.test.ts`
- [X] T012 [P] Create `packages/features/polls/di/tokens.ts` (service/repository/module tokens) and register them in `packages/features/di/tokens.ts`
- [X] T013 [P] Create `packages/features/polls/repositories/PrismaPollRepository.ts` (`findByUid`, `create`, `update`, `countOpenByOwnerId`, `findManyByOwnerId` cursor list, `delete`, guarded status transition used by finalize/close; all `select`). Fields per `data-model.md` `Poll.*`
- [X] T014 [P] Create `packages/features/polls/repositories/PrismaPollTimeRepository.ts` (`findByPollId`, `createMany`, `replaceForPoll`, `countAnswersAndClaimsByTimeIds`); uniqueness per `data-model.md` `PollTime.startTime`
- [X] T015 [P] Create `packages/features/polls/repositories/PrismaPollParticipantRepository.ts` (`findByTokenHash`, `findBySessionTokenHash`, `findByEmailNormalized`, `create`, `update`, `delete`, `countByPollId`, list for organizers); maps unique violations on `PollParticipant.emailNormalized` to `ErrorWithCode`
- [X] T016 [P] Create `packages/features/polls/repositories/PrismaPollAnswerRepository.ts` (answer upsert for group polls, totals via `groupBy`, answers for given participant ids); locked claim methods are added in US3. Constraints per `data-model.md` `PollAnswer.value`
- [X] T017 [P] Create `packages/features/polls/repositories/PrismaPollActivityRepository.ts` (activity create/list, comment create/list). Constraints per `data-model.md` `PollComment.body` and `PollActivity.data` (never other people's emails)
- [X] T018 Create DI modules and containers in `packages/features/polls/di/` for the five repositories (`PollRepository.module.ts`, `PollTimeRepository.module.ts`, `PollParticipantRepository.module.ts`, `PollAnswerRepository.module.ts`, `PollActivityRepository.module.ts`), following `agents/rules/patterns-dependency-injection.md` (depends on T012–T017)
- [X] T019 Create `packages/features/polls/services/PollAccessService.ts`: `resolveActor({ pollUid, session, cookies, queryToken })` (order in contracts/poll-http-api.md), `assertCan(actor, action)` permission table, personal-link hash grants organizer powers while email-matched `sessionTokenHash` is participant-only (research D2/D3, `data-model.md` `PollParticipant.tokenHash`, `PollParticipant.sessionTokenHash`, `PollParticipant.role`); plus `assertPollsEnabled` that throws not-found when the flag is off, and its DI module/container (depends on T018)
- [X] T020 [P] Create `packages/features/polls/services/PollAccessService.test.ts`: permission matrix for owner / co-organizer / participant / visitor, email-matched cookie never yields organizer power, removed row revokes access, flag-off returns not-found (depends on T019)
- [X] T021 Create `packages/features/polls/services/PollViewService.ts` producing `OrganizerPollViewDto` and the EVERYONE variant of `ParticipantPollViewDto` (times, totals, rows, `capabilities`, `isMe`, sheet remaining places), selecting only needed fields; DI module/container. HIDDEN/ANONYMOUS narrowing is added in US6 (depends on T018, T010)
- [X] T022 [P] Create route-handler helper `apps/web/app/api/polls/_lib/pollRoute.ts`: resolve actor, set/clear `poll_<uid>` cookie (`httpOnly; Secure; SameSite=Lax`, 180 days), `Cache-Control: private, no-store`, Zod parsing, `ErrorWithCode` → `{ error: { code, message } }` JSON (research D13; depends on T019)
- [X] T023 [P] Add the base poll strings (page titles, status labels, error messages including the exact invited-only message from FR-008) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - Organizer polls a group and books the winning time (Priority: P1) 🎯 MVP

**Goal**: Owner creates a group poll, shares the link, finalizes one time into exactly one accepted booking. Deadlines close answers and optionally auto-finalize.

**Independent Test**: Create a poll, finalize a time, verify one accepted booking with the right attendees and a Finalized poll. (Answering as two participants comes from US2, so US1 and US2 are shipped together as the MVP. For US1 alone, seed participant rows directly.)

### Tests for User Story 1

- [X] T024 [P] [US1] Create `packages/features/polls/services/PollService.test.ts`: create/update validation (3–10 times, ranges), open-poll limit, duplicate times refused, FR-039 warning on editing times that have answers
- [X] T025 [P] [US1] Create `packages/features/polls/services/PollFinalizeService.test.ts`: attendee defaults (Yes + If need be), arbitrary "Book another time", finalize-twice refusal, booking failure reverts to OPEN, auto-finalize winner/tie-earliest/no-Yes-closes-and-notifies
- [X] T026 [P] [US1] Create `packages/features/polls/services/PollBookingService.test.ts`: payload built from poll (title, description, location, duration, attendees), owner as host, `metadata.pollId`, no payment
- [X] T027 [P] [US1] Create `packages/features/polls/services/PollFinalizeService.integration-test.ts`: parallel finalize calls produce exactly one booking (SC-003, research D9)

### Implementation for User Story 1

- [X] T028 [US1] Create `packages/features/polls/services/PollService.ts`: `create` (generates `Poll.uid`, enforces `POLLS_MAX_OPEN_PER_USER`, 3–10 times, type/visibility/access/deadline/autoFinalize rules per `data-model.md` `Poll.uid`, `Poll.autoFinalize`, `Poll.status`, `PollTime.startTime`), `update`, `list`, `get`, `close`; writes `PollActivity` (`CLOSED`, `TIMES_CHANGED`); DI module/container (depends on T013, T014, T017)
- [X] T029 [US1] Add optional `skipConfirmationRequirement` to booking meta in `packages/features/bookings/lib/dto/types.d.ts` and honour it in the regular booking creation path so the booking is `ACCEPTED` even when the event type requires confirmation (additive, research D5)
- [X] T030 [US1] Create `packages/features/polls/services/PollBookingService.ts`: adapter over `RegularBookingService.createBooking` from the DI container with `skipAvailabilityCheck`, `skipConfirmationRequirement`, `creationSource = WEBAPP`, `metadata.pollId`, no price; lazily creates the hidden per-owner `Poll bookings` helper event type (`metadata.pollsHelper`) when the poll has no source event type (research D6); audit actor = owner, source WEBAPP (FR-035); DI module/container (depends on T029)
- [X] T031 [US1] Create `packages/features/polls/services/PollFinalizeService.ts`: guarded `OPEN → FINALIZING` transition, create booking via `PollBookingService`, set `FINALIZED`, `Poll.bookingId`, `Poll.finalizedTimeId`, revert to OPEN on failure, activity `FINALIZED`, finalized email dispatch; supports `timeId` or arbitrary `startTime` (not stored as `PollTime`); `autoFinalize()` method with most-Yes/earliest-tie/no-Yes→close rules (depends on T028, T030, T036)
- [X] T032 [US1] Create `packages/features/polls/services/PollDeadlineService.ts`: (a) close open polls past `Poll.deadline`, (b) auto-finalize group polls via `PollFinalizeService`, (c) once-only 24 h reminder tracked by `Poll.reminderSentAt` (research D14); DI module/container (depends on T031, T037)
- [X] T033 [US1] Create cron route `apps/web/app/api/cron/polls-deadline/route.ts` protected like the existing cron routes (`CRON_API_KEY`/`CRON_SECRET`) and add a 5-minute entry to `apps/web/vercel.json`
- [X] T034 [P] [US1] Create tRPC handlers and Zod schemas under `packages/trpc/server/routers/viewer/polls/` for `create`, `update`, `list`, `get`, `close`, `getCapabilities` (`create/handler.ts`, `create/schema.ts`, etc.), thin, using DI-resolved services and returning 404 when the flag is off (contracts/poll-trpc-router.md)
- [X] T035 [US1] Create `packages/trpc/server/routers/viewer/polls/_router.ts` and register it as `viewer.polls` in the viewer router (depends on T034). Run `yarn prisma generate` then `cd packages/trpc && yarn build` per `agents/rules/ci-git-workflow.md`
- [X] T036 [P] [US1] Create poll-finalized email: `packages/emails/templates/poll-finalized-email.ts` and `packages/emails/src/templates/PollFinalizedEmail.tsx` (booked time, `.ics` attachment via existing ICS helper), plus send function in `packages/emails/email-manager.ts` with `withReporting`
- [X] T037 [P] [US1] Create deadline-reminder and "closed, nothing booked" emails: `packages/emails/templates/poll-deadline-reminder-email.ts`, `packages/emails/src/templates/PollDeadlineReminderEmail.tsx`, send function in `packages/emails/email-manager.ts` (depends on T036 for the shared file edit)
- [X] T038 [US1] Create HTTP routes `apps/web/app/api/polls/[uid]/route.ts` (GET view DTO for actor), `apps/web/app/api/polls/[uid]/finalize/route.ts`, `apps/web/app/api/polls/[uid]/close/route.ts` using the helper from T022 (409 `POLL_ALREADY_FINALIZED` on repeat) (depends on T021, T031)
- [X] T039 [P] [US1] Create hooks `apps/web/modules/polls/hooks/usePolls.ts` (tRPC list/get/create/update/close) and `apps/web/modules/polls/hooks/usePollView.ts` (fetch `/api/polls/[uid]`)
- [X] T040 [P] [US1] Create owner list view `apps/web/modules/polls/views/polls-listing-view.tsx` and page `apps/web/app/(use-page-wrapper)/polls/page.tsx`
- [X] T041 [US1] Create editor components `apps/web/modules/polls/components/PollEditor.tsx` and `WeekTimePicker.tsx` (week view with the owner's availability, out-of-availability times dashed, 3–10 times, deadline, type/visibility/access settings, sheet limits), pages `apps/web/app/(use-page-wrapper)/polls/new/page.tsx` and `polls/[uid]/edit/page.tsx` with permission checks in `page.tsx` only (depends on T035, T039)
- [X] T042 [US1] Create public poll page `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` and `apps/web/modules/polls/views/poll-view.tsx` showing details, a read-only time grid with totals, the Finalized banner at top and "answers closed" states (depends on T038, T039)
- [X] T043 [US1] Create organizer management panel `apps/web/modules/polls/components/OrganizerPanel.tsx` with `FinalizeDialog.tsx` ("Book this time" per column, default attendees Yes + If need be, add extra people, "Book another time" with any date/time), and a conflict-badge slot for later (depends on T042)
- [X] T044 [US1] Add US1 strings (editor labels, finalize dialog, notices) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Owner can create, finalize and close polls and the deadline cron works.

---

## Phase 4: User Story 2 - Participants answer once, from any device, without duplicates (Priority: P1)

**Goal**: Visitors answer with name and email, are remembered, and re-answering with the same email (any case) updates one row.

**Independent Test**: Answer in browser A, then again in browser B with the email in a different case. Exactly one row with the latest answers.

### Tests for User Story 2

- [X] T045 [P] [US2] Create `packages/features/polls/services/PollAnswerService.test.ts`: case-insensitive upsert gives one row (SC-002), invited-only refusal with the exact message, pre-created invited row reused, own-row-only edits, role/email changes refused, email collision refused, closed/deadline refusal, signed-in account email used, participant cap (`POLLS_MAX_PARTICIPANTS`)
- [X] T046 [P] [US2] Create `packages/features/polls/services/PollAnswerService.integration-test.ts`: parallel saves for the same email yield one row (last write wins)

### Implementation for User Story 2

- [X] T047 [US2] Create `packages/features/polls/services/PollAnswerService.ts`: `saveAnswers` (upsert by `data-model.md` `PollParticipant.emailNormalized`, email validity per the data-model.md validation rules, `PollParticipant.name` and `PollParticipant.comment` limits, invited-only check on `PollParticipant.invitedAt`, answers only while `Poll.status` is OPEN and deadline not passed), `updateOwnRow`, `addComment` (rendered escaped), issues personal-link token and email-matched session token (grant levels per research D2), activity `PARTICIPANT_CREATED`/`ANSWERS_CHANGED`/`COMMENT_ADDED`; DI module/container (depends on T015, T016, T017, T019)
- [X] T048 [P] [US2] Create "your personal link" email: `packages/emails/templates/poll-participant-link-email.ts`, `packages/emails/src/templates/PollParticipantLinkEmail.tsx`, send function in `packages/emails/email-manager.ts`
- [X] T049 [US2] Create `apps/web/app/api/polls/[uid]/answers/route.ts` (POST, sets cookie, sends link email on first creation, per-IP and per-poll rate limit via `checkRateLimitAndThrowError`), `apps/web/app/api/polls/[uid]/comments/route.ts` and `apps/web/app/api/polls/[uid]/participants/[id]/route.ts` (PATCH own row: name, comment, answers; other fields return `403 POLL_FORBIDDEN`) (depends on T047, T048)
- [X] T050 [US2] Handle `?p=<token>` personal links in `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx`: set cookie and redirect to the clean URL (research D2) (depends on T022)
- [X] T051 [US2] Create participant answering UI: `apps/web/modules/polls/components/AnswerGrid.tsx` (Yes / If need be / No per time, name/email form, signed-in prefill, "Edit my answers" on own row, time zone switcher), `CommentBox.tsx`, and wire into `poll-view.tsx` (depends on T049)
- [X] T052 [US2] Add US2 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 together deliver the MVP. Both P1 group-poll journeys work end to end.

---

## Phase 5: User Story 3 - Sign-up sheet with limited places (Priority: P1)

**Goal**: Participants claim times on a sheet. Each claim books immediately, with capacity and per-person limits never exceeded under concurrency, and claims under 300 ms p95.

**Independent Test**: Capacity 1, 50 parallel claims, exactly one succeeds.

### Tests for User Story 3

- [X] T053 [P] [US3] Create `packages/features/polls/services/PollSheetService.test.ts`: remaining places, full time refused, per-person limit refused, claim ignores owner conflicts, claim after deadline/closed refused, unclaim rules (A9), booking failure releases the claim, lowering `peoplePerTime` below current claims refused
- [X] T054 [P] [US3] Create `packages/features/polls/services/PollSheetService.integration-test.ts` (real Postgres): 50 parallel claims on a capacity-1 time → exactly 1 success; parallel claims across different times never exceed `timesPerParticipant` (SC-004)
- [X] T055 [P] [US3] Create k6 load script `packages/features/polls/load/claims.k6.js` for 400 claimants over 120 s with a bursty start, p95 < 300 ms threshold, and a teardown SQL check for over-capacity (quickstart §4)

### Implementation for User Story 3

- [X] T056 [US3] Extend `packages/features/polls/repositories/PrismaPollAnswerRepository.ts` with `reserveClaim` in one `ReadCommitted` interactive transaction: `SELECT … FOR UPDATE` on `PollTime` then `PollParticipant` (fixed order), re-check status/deadline, count active claims, insert `RESERVED` (`data-model.md` `PollAnswer.claimStatus`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`), plus `confirmClaim`, `releaseClaim`, remaining-places counts (research D7; no business rules in the repository beyond receiving limits as arguments)
- [X] T057 [US3] Create `packages/features/polls/services/PollSheetService.ts`: `claim` (find-or-create participant by email like US2, call `reserveClaim`, then book via `PollBookingService` outside the lock, set `CONFIRMED` or `RELEASED`, return `CONFIRMING` fallback shape per research D8), `unclaim` (cancel via `handleCancelBooking`, guest actor for audit, A9 rules), `removeClaim` for organizers; activity `CLAIMED`/`UNCLAIMED`; DI module/container (depends on T030, T056)
- [X] T058 [US3] Mark booking metadata `pollClaim: true` in `PollBookingService` claim path in `packages/features/polls/services/PollBookingService.ts` and make sure calendar/email/webhook work is deferred through the existing async tasker mechanisms so the response stays under budget (research D8) (depends on T057)
- [X] T059 [US3] Create `apps/web/app/api/polls/[uid]/claims/route.ts` (POST, 201 `{ claimId, status, bookingUid? }`, rate-limited) and `apps/web/app/api/polls/[uid]/claims/[claimId]/route.ts` (DELETE) (depends on T057, T022)
- [X] T060 [US3] Enforce in `packages/features/polls/services/PollService.ts` update: lowering `peoplePerTime` below current claims and removing a claimed time are refused until claims are cancelled (FR-039, `data-model.md` `Poll.peoplePerTime`) (depends on T057)
- [X] T061 [US3] Create sheet UI `apps/web/modules/polls/components/SheetGrid.tsx` ("2 of 3 left", "Full", disabled when the per-person limit is reached, claim and unclaim buttons, confirmation screen with the booking) and wire into `poll-view.tsx` (depends on T059)
- [X] T062 [US3] Add US3 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All three P1 stories work. Run the load script and the integration tests before moving on.

---

## Phase 6: User Story 4 - Co-organizers help run a poll without an account (Priority: P2)

**Goal**: Owner or co-organizer promotes a row. The co-organizer manages via the personal link, with every owner power except delete.

**Independent Test**: Promote a row, open its personal link in a clean browser, finalize, and confirm no delete option.

### Tests for User Story 4

- [X] T063 [P] [US4] Create `packages/features/polls/services/PollParticipantService.test.ts`: promote/demote, co-organizer allowed to finalize/close/invite but not delete, plain participant refused on role/email/other-row, email-matched session of a co-organizer row has participant-level power only (FR-007)

### Implementation for User Story 4

- [X] T064 [US4] Create `packages/features/polls/services/PollParticipantService.ts`: `setRole` (`data-model.md` `PollParticipant.role`), organizer edit of name/email (collision refused, `PollParticipant.emailNormalized`), `remove` (revokes tokens, releases claims via `PollSheetService`), activity `COORGANIZER_ADDED`/`COORGANIZER_REMOVED`; DI module/container (depends on T019, T057)
- [X] T065 [P] [US4] Create "you're now a co-organizer" email naming who asked: `packages/emails/templates/poll-coorganizer-email.ts`, `packages/emails/src/templates/PollCoOrganizerEmail.tsx`, send function in `packages/emails/email-manager.ts`
- [X] T066 [US4] Extend `apps/web/app/api/polls/[uid]/participants/[id]/route.ts` PATCH so owner/co-organizer can change `role` and `email`, and add DELETE for owner/co-organizer (depends on T064, T065, T049)
- [X] T067 [US4] Add "Make co-organizer"/"Remove as co-organizer"/remove-participant actions and the "Co-organizer" badge to `apps/web/modules/polls/components/OrganizerPanel.tsx`; hide delete for co-organizers using `capabilities.canDelete` (depends on T066, T043)
- [X] T068 [US4] Add US4 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Co-organizer flow works with no account.

---

## Phase 7: User Story 5 - Check against my calendar (Priority: P2)

**Goal**: A pasted subscription link (or connected calendars) pre-fills No for overlaps and Yes otherwise, safely and without storing the link.

**Independent Test**: A calendar with one overlapping event sets that time to No and others to Yes. Metadata and private addresses are blocked. The URL is never stored or logged.

### Tests for User Story 5

- [X] T069 [P] [US5] Create `packages/lib/ssrfProtection.test.ts` additions (or a new `ssrfProtectionAllowList.test.ts` beside it): loopback, private, CGNAT, metadata, link-local always blocked, `file://` refused, allow-list host/IP/CIDR passes, redirect-to-private refused
- [X] T070 [P] [US5] Create `packages/features/polls/lib/safeCalendarFetch.test.ts`: `webcal://` rewrite, redirect limit 5 with per-hop re-validation, DNS-rebinding stub (pinned IP), 5 MB streaming cap, 10 s timeout, login-page body, preview only for public/allow-listed destinations
- [X] T071 [P] [US5] Create `packages/features/polls/services/PollCalendarCheckService.test.ts`: busy/free mapping with sorted intervals and early exit, recurring events, error-code mapping, URL never present in log calls

### Implementation for User Story 5

- [X] T072 [US5] Extend `packages/lib/ssrfProtection.ts` additively with `validateUrlForSSRFWithAllowList` (existing exports unchanged), reusing `isPrivateIP` and `isBlockedHostname`; metadata and link-local never allow-listable (research D10)
- [X] T073 [P] [US5] Extract the ICS parsing and recurrence expansion from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into an exported helper in the same package (e.g. `packages/app-store/ics-feedcalendar/lib/parseIcsEvents.ts`), behaviour-preserving, and keep the existing tests green (FR-030 "identically")
- [X] T074 [US5] Create `packages/features/polls/lib/safeCalendarFetch.ts`: validate every resolved address, pin the validated IP via an `undici` dispatcher, manual redirects (max 5) with re-validation, 10 s `AbortController`, 5 MB streaming cap, returns `{ body, destinationClass }` (depends on T072)
- [X] T075 [US5] Create `packages/features/polls/services/PollCalendarCheckService.ts`: honours `POLLS_CALENDAR_CHECK_ENABLED`, fetch + parse via T073/T074, per-time busy/free map, 300-character preview only for public or allow-listed destinations, "Use my connected calendars" via the existing busy-times path for signed-in users, `polls` sub-logger fields `host`, `status`, `latencyMs`, `bytes` only (FR-037); DI module/container (depends on T073, T074)
- [X] T076 [US5] Create `apps/web/app/api/polls/[uid]/calendar-check/route.ts` with the error payloads from contracts/poll-http-api.md and rate limits `polls-cal-check:poll:<id>` and `polls-cal-check:ip:<ip>` (depends on T075, T022)
- [X] T077 [US5] Add `capabilities.calendarCheck` to the view DTO output in `packages/features/polls/services/PollViewService.ts` from the admin setting (depends on T075)
- [X] T078 [US5] Create `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (URL field, connected-calendars checkbox, error messages including "We couldn't read this as a calendar", pre-fills the grid without saving) and hide the entry when the capability is off (depends on T076, T051)
- [X] T079 [US5] Add US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Calendar check is safe and works; SC-007 verifiable.

---

## Phase 8: User Story 6 - Visibility and privacy control (Priority: P2)

**Goal**: Hidden and Anonymous polls never deliver other people's data. "View as participant" is instant.

**Independent Test**: Load a Hidden poll as a participant and verify no other participant's name, email, answers or comments are in the payload.

### Tests for User Story 6

- [X] T080 [P] [US6] Create `packages/features/polls/services/PollViewService.test.ts`: snapshot of `ParticipantPollViewDto` for HIDDEN and ANONYMOUS asserts `JSON.stringify` contains no other names, emails, comment text or owner calendar titles (SC-005, contracts/poll-view-dtos.md oracle); visibility matrix per audience; emails and `conflicts` never in participant DTOs
- [X] T081 [P] [US6] Create `packages/lib/polls/toParticipantShape.test.ts`: shared snapshot asserting the pure client function and the server output agree for every visibility mode

### Implementation for User Story 6

- [X] T082 [US6] Create `packages/lib/polls/toParticipantShape.ts` (pure `toParticipantShape(visibility)` used by server and client, stable `Participant n` numbering by participant id)
- [X] T083 [US6] Extend `PollViewService` and `PrismaPollParticipantRepository`/`PrismaPollAnswerRepository` so HIDDEN loads only own row plus `groupBy` totals, and ANONYMOUS loads unlabelled rows without name/email/comment authors; add organizer-only `conflicts` per time computed per request from the owner's busy times (never cached, `Cache-Control: private, no-store`) in `packages/features/polls/services/PollViewService.ts` (depends on T082)
- [X] T084 [US6] Add the "View as participant" toggle to `apps/web/modules/polls/components/OrganizerPanel.tsx` using `toParticipantShape` client-side with no reload, and render conflict badges (depends on T082, T043)
- [X] T085 [US6] Add US6 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Privacy guarantees are test-locked.

---

## Phase 9: User Story 7 - Invite people and share (Priority: P2)

**Goal**: Paste emails, send invitations with personal links and pre-created rows. Share dialog offers the plain link and a printable QR.

**Independent Test**: Invite three addresses and verify three rows, three emails, working personal links.

### Tests for User Story 7

- [X] T086 [P] [US7] Create `packages/features/polls/lib/parseInviteList.test.ts` and `packages/features/polls/services/PollInviteService.test.ts`: one-per-line and `name,email` CSV, dedupe, invalid reporting, existing row not duplicated, participant cap

### Implementation for User Story 7

- [X] T087 [P] [US7] Create `packages/features/polls/lib/parseInviteList.ts` (parse, trim, lowercase for matching, dedupe, collect `invalid` and `duplicates`; email rules per data-model.md validation rules)
- [X] T088 [US7] Create `packages/features/polls/services/PollInviteService.ts`: create invited rows (`data-model.md` `PollParticipant.invitedAt`, `PollParticipant.tokenHash`), enforce `POLLS_MAX_PARTICIPANTS`, send invitations with optional organizer message, return `{ invited, duplicates, invalid }`; DI module/container (depends on T087, T015)
- [X] T089 [P] [US7] Create invitation email: `packages/emails/templates/poll-invitation-email.ts`, `packages/emails/src/templates/PollInvitationEmail.tsx`, send function in `packages/emails/email-manager.ts`
- [X] T090 [US7] Create `apps/web/app/api/polls/[uid]/invites/route.ts` (POST, owner/co-organizer, rate-limited) (depends on T088, T089, T022)
- [X] T091 [US7] Check the monorepo for an existing QR dependency (`rg "qrcode" --glob package.json`). Reuse it if present. Otherwise STOP and record the new-dependency approval request in the PR description, then add the smallest client-side QR library (research D12)
- [X] T092 [US7] Create `apps/web/modules/polls/components/ShareDialog.tsx` (copy plain link, invite textarea with message, result summary of invited/duplicates/invalid, printable client-side QR) and open it after save and from the management panel (depends on T090, T091)
- [X] T093 [US7] Add US7 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Invitations and sharing work end to end.

---

## Phase 10: User Story 8 - Create from an event type, find via booking page (Priority: P3)

**Goal**: Prefill a poll from an event type, show "Vote on a time →" on the public page, link bookings back to the poll.

**Independent Test**: Create an open poll from an event type, see the link on the public page, and see it disappear after finalize/close.

### Implementation for User Story 8

- [X] T094 [P] [US8] Add `getEventTypePrefill` (duration, location, booking fields, `hasPrice`) handler and schema under `packages/trpc/server/routers/viewer/polls/getEventTypePrefill/` and register it in `_router.ts`
- [X] T095 [US8] Extend `PollService.create` in `packages/features/polls/services/PollService.ts` to copy event-type details, record `sourceEventTypeId`, return `notices: ["PRICE_IGNORED"]` for priced types, and apply `showOnBookingPage` rules (`data-model.md` `Poll.showOnBookingPage`) (depends on T094)
- [X] T096 [US8] Add "Create poll from this event type" to the event-type actions menu in `apps/web/modules/event-types/views/event-types-listing-view.tsx` pointing to `/polls/new?eventTypeId=`, and prefill plus price notice in `PollEditor.tsx` (depends on T095, T041)
- [X] T097 [US8] Add one grouped, indexed query to `PrismaPollRepository` for open, open-access, `showOnBookingPage` polls (newest per event type) and surface it on the owner's public page loader (`packages/features/eventtypes` / user page loader) as "Vote on a time →" (no N+1, research D18)
- [X] T098 [US8] Link bookings to polls from `apps/web/modules/bookings/views/bookings-view.tsx` using `metadata.pollId` (FR-028)
- [X] T099 [US8] Add US8 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Event-type integration works.

---

## Phase 11: User Story 9 - Manage polls and instance (Priority: P3)

**Goal**: Duplicate, delete, export CSV, activity log, embed, and admin switch-off and limits.

**Independent Test**: Duplicate and export a poll. Switch the flag off and confirm poll pages and creation return 404.

### Tests for User Story 9

- [X] T100 [P] [US9] Create `packages/features/polls/lib/csv.test.ts`: every field quoted and cells starting with `=`, `+`, `-`, `@`, tab or CR prefixed with `'` (FR-042)
- [X] T101 [P] [US9] Create `packages/features/polls/services/PollExportService.test.ts` and duplicate/delete cases in `PollService.test.ts`: copy excludes answers, invite list only with `copyInviteList`, delete is owner-only and bookings survive

### Implementation for User Story 9

- [X] T102 [P] [US9] Create `packages/features/polls/lib/csv.ts` per research D17
- [X] T103 [US9] Create `packages/features/polls/services/PollExportService.ts` (name, email, answers per time, comment, role; uses `csv.ts`); DI module/container (depends on T102)
- [X] T104 [US9] Add `duplicate` and `delete` to `packages/features/polls/services/PollService.ts` (owner only, `Poll.ownerId` cascade semantics from data-model.md) and tRPC handlers `duplicate`, `delete` under `packages/trpc/server/routers/viewer/polls/` registered in `_router.ts`
- [X] T105 [US9] Create `apps/web/app/api/polls/[uid]/export/route.ts` (GET `text/csv`) and `apps/web/app/api/polls/[uid]/activity/route.ts` (GET) for owner/co-organizer (depends on T103)
- [X] T106 [US9] Add duplicate, delete, export and an activity-log panel to `apps/web/modules/polls/views/polls-listing-view.tsx` and `OrganizerPanel.tsx`
- [X] T107 [US9] Add a poll embed element to `packages/embeds/embed-core` taking the poll uid, rendering the poll page through `WithEmbedSSR`, and confirm the same server-side visibility applies (FR-041, research D16)
- [X] T108 [US9] Verify flag-off behaviour: every `/api/polls/**` route, tRPC procedure, poll page and the cron route return 404 or no-op when `meeting-polls` is disabled and existing bookings are unaffected (adjust `assertPollsEnabled` call sites in the routes from T038, T049, T059, T076, T090, T105)
- [X] T109 [US9] Add US9 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T110 [P] Create Playwright E2E `apps/web/playwright/polls.e2e.ts` covering the US1 and US3 happy paths (run with label `ready-for-e2e`)
- [X] T111 [P] Create `packages/features/polls/services/PollLogging.test.ts` (or add to existing service tests) asserting `polls` sub-logger events for create, finalize, claim and calendar-check carry no URL, path or query (FR-037)
- [X] T112 Audit all new Prisma queries for `select` only, no `credential.key`, no Prisma imports outside repositories, no `@calcom/trpc` import in `packages/features/polls`, no barrel imports, no `as any`, no `dangerouslySetInnerHTML` in poll views or emails
- [X] T113 Check every user-facing string in poll UI and emails goes through `t()` with keys in `packages/i18n/locales/en/common.json` (FR-043)
- [ ] T114 Run `yarn type-check:ci --force` and fix errors, then `yarn biome check --write .`
- [ ] T115 Run `TZ=UTC yarn vitest run packages/features/polls packages/lib/ssrfProtection.test.ts packages/lib/dto packages/lib/polls` and the integration config from quickstart §2. Confirm 80%+ coverage on new code
- [ ] T116 Run the quickstart.md manual scenarios 1–12 and the k6 load check; record results in the PR description
- [ ] T117 Split the work into the PR series in plan.md "Delivery slices", each as a draft PR with a conventional-commit title and under 500 lines or 10 code files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Polish (12)**
- Within Foundational: T004 → T005 → T007; T018 needs T012–T017; T019 needs T018; T021 needs T018 and T010; T022 needs T019.

### User Story Dependencies

- **US1 (P1)**: after Foundational. Needs T036/T037 (emails) before T031/T032.
- **US2 (P1)**: after Foundational. Delivered with US1 as the MVP, since US1's end-to-end test needs participants.
- **US3 (P1)**: after Foundational, and uses `PollBookingService` (T030) from US1.
- **US4 (P2)**: needs US2 (participant route, T049) and US3 (`PollSheetService` for claim release, T057).
- **US5 (P2)**: needs US2 UI (T051) for the dialog. The backend (T069–T077) is independent.
- **US6 (P2)**: needs US1 view/panel (T021, T043).
- **US7 (P2)**: independent of US4–US6 on the backend. The dialog (T092) needs the US1 management panel.
- **US8 (P3)**: needs US1 (`PollService`, editor).
- **US9 (P3)**: needs US1, US2 and US3 services.

### Within Each User Story

Tests first (fail), then repositories → services → routes/tRPC → UI → i18n.

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T006, T008–T012, T013–T017 and T022/T023 once their dependencies are done.
- US1: T024–T027 together; T034, T036, T037 (note T037 edits the same file as T036 after it), T039, T040.
- US5 backend and US7 backend can run in parallel with US4 by different developers.
- Test tasks within a story are all [P].

## Parallel Example: User Story 3

```bash
Task: "T053 PollSheetService unit tests in packages/features/polls/services/PollSheetService.test.ts"
Task: "T054 Concurrent claim integration test in packages/features/polls/services/PollSheetService.integration-test.ts"
Task: "T055 k6 load script in packages/features/polls/load/claims.k6.js"
```

## Implementation Strategy

### MVP First (US1 + US2, then US3)

1. Phase 1 and Phase 2 (schema PR first, needs approval).
2. Phase 3 (US1) and Phase 4 (US2). **Stop and validate**: create, answer with two browsers, finalize one booking.
3. Phase 5 (US3). Validate concurrency and load before release, because it is the highest-risk requirement.

### Incremental Delivery

Add US4 → US5 → US6 → US7 (P2), then US8 → US9 (P3). Each phase is independently demoable and maps to the PR slices in plan.md (1 schema, 2 core, 3 invites/emails, 4 booking, 5 calendar check, 6 transports, 7–8 UI, 9 integrations).

## Notes

- [P] tasks touch different files. Edits to the same file (`email-manager.ts`, `common.json`, `OrganizerPanel.tsx`, `PollService.ts`, `poll-view.tsx`) are sequenced by dependency, so do not run them concurrently.
- Commit after each task or logical group, with conventional commits and the repository's attribution lines.
- Never edit `*.generated.ts` files.
