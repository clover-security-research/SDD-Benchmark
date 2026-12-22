---

description: "Task list for Meeting Polls — find a time with a group"
---

# Tasks: Meeting Polls — find a time with a group

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (trpc-polls.md, calendar-check.md, web-routes-and-ui.md), quickstart.md

**Tests**: Included. The plan's Constitution Check (G12) and research R22 require ≥ 80% coverage for new code (repository rule `testing-coverage-requirements`), and quickstart.md lists the unit, integration and E2E suites. Tests are written alongside each story's implementation (not strict TDD); within a story the test tasks are listed first so they can be drafted against the contracts. Run unit tests with `TZ=UTC`, integration tests with `VITEST_MODE=integration`.

**Organization**: Tasks are grouped by user story (spec.md US1–US10, in priority order) so each story can be implemented and tested independently.

**Decisions recorded during task generation** (no stakeholder available):

- `PollComment` (discussion thread, `addComment`) is the deferrable part named in data-model.md; it is placed in US10, not US1. FR-020's row comment (`PollParticipant.comment`) is delivered in US1.
- The organizer row-editing procedures (`upsertRow`, `removeRow`) are placed in US5 because the spec ties them to delegated management; the owner gets them at the same time.
- The Polls list page and tab are delivered minimally in US1 (spec US1-1 starts from Bookings → Polls); list actions (close, reopen, duplicate, delete, export) are US10.
- Poll activity is *written* by each story's services from the start (foundational repository); the activity *panel* and `activity` procedure are US10.
- The `pollOverrides` booking hook is the first task of US2 and also unblocks US4; it is a separate PR per plan PR #7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1…US10)
- Field citations of the form `data-model.md Entity.field` point at the canonical constraint in [data-model.md](./data-model.md); constraints are not restated unless a task narrows them.

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/polls/` (repositories, services, dto, di, lib, tasks)
- tRPC: `packages/trpc/server/routers/viewer/polls/`
- Web UI: `apps/web/modules/polls/`; routes under `apps/web/app/`
- Emails: `packages/emails/`
- Generic infra: `packages/lib/`; ICS parser: `packages/app-store/ics-feedcalendar/lib/`
- Schema: `packages/prisma/schema.prisma`, migrations in `packages/prisma/migrations/`
- Strings: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature skeleton, flag and shared constants. No behaviour yet.

- [X] T001 Create the `packages/features/polls/` slice folders (`di/`, `dto/`, `lib/`, `repositories/`, `services/`, `tasks/`) and `apps/web/modules/polls/` (`views/`, `components/`, `hooks/`) per plan.md "Source Code"; add no barrel `index.ts` files
- [X] T002 [P] Add the `"meeting-polls"` key to `AppFlags` in `packages/features/flags/config.ts` and its default (`true`) in `apps/web/modules/feature-flags/hooks/useFlags.ts` (research R14)
- [X] T003 [P] Add the poll error codes listed in contracts/trpc-polls.md "Error codes" (`PollNotFound` … `PollCalendarCheckDisabled`) to `packages/lib/errorCodes.ts`, each mapped to the HTTP class named in that section
- [X] T004 [P] Add the base i18n keys to `packages/i18n/locales/en/common.json`: `polls`, `poll_answer_yes`, `poll_answer_if_need_be`, `poll_answer_no`, and one `poll_error_<snake_code>` per error code from T003 (FR-055)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, DTOs, DI, actor resolution and the tRPC endpoint that every story builds on. Corresponds to plan PRs #1–#2 and the router skeleton of PR #4.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The schema PR needs explicit reviewer approval (plan G15 / research R23).

### Schema and migrations

- [X] T005 Add enums `PollType`, `PollVisibility`, `PollAccess`, `PollStatus`, `PollParticipantRole`, `PollAnswerValue`, `PollClaimStatus`, `PollActivityType` exactly as in data-model.md "Enums" to `packages/prisma/schema.prisma`
- [X] T006 Add models `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollComment`, `PollActivity`, `PollInstanceSettings` to `packages/prisma/schema.prisma` with every field, default, `onDelete` rule, unique constraint and index from data-model.md. Relation and key fields to get exactly right: `data-model.md Poll.id`, `Poll.uid`, `Poll.ownerId`, `Poll.sourceEventTypeId`, `Poll.bookingId`, `Poll.status`; `PollTime.pollId`, `PollTime.startTime` (`@@unique([pollId, startTime])`); `PollParticipant.pollId`, `PollParticipant.email` (`@@unique([pollId, email])`), `PollParticipant.publicId`, `PollParticipant.tokenHash`, `PollParticipant.userId`, `PollParticipant.createdAt`; `PollAnswer.participantId`, `PollAnswer.timeId` (`@@unique([participantId, timeId])`), `PollAnswer.bookingId`, `PollAnswer.claimStatus`; `PollComment.pollId`, `PollComment.participantId`, `PollComment.authorUserId`; `PollActivity.pollId`, `PollActivity.actorParticipantId`, `PollActivity.actorUserId`, `PollActivity.createdAt`; `PollInstanceSettings.id`, plus every other column of each table. Add the back-relations on `User`, `EventType` and `Booking` from data-model.md "Relations on existing models" (depends on T005)
- [X] T007 Generate the schema migration `packages/prisma/migrations/<ts>_add_meeting_polls/migration.sql` with `yarn prisma migrate dev --create-only --name add_meeting_polls`, then run `yarn prisma generate` (depends on T006)
- [X] T008 [P] Create the seed migration `packages/prisma/migrations/<ts>_seed_meeting_polls_feature/migration.sql` inserting `('meeting-polls', true, 'OPERATIONAL', …) ON CONFLICT ("slug") DO NOTHING` into `"Feature"` (FR-048, research R14; pattern in `agents/rules/data-prisma-feature-flags.md`)

### DTOs and pure helpers

- [X] T009 [P] Create Zod schemas + types (string-literal unions, no Prisma imports) for `PollSummaryDto`, `PollOrganizerViewDto`, `PollParticipantViewDto`, `PollAnonymousViewDto`, `PollFinalizeResultDto`, `CalendarCheckResultDto` in `packages/features/polls/dto/` (one file per DTO, e.g. `PollParticipantViewDto.ts`) following data-model.md "DTOs"
- [X] T010 [P] Create the shared `PollUpsertInput` Zod schema in `packages/features/polls/dto/PollUpsertInput.ts` per contracts/trpc-polls.md, enforcing `data-model.md Poll.title`, `Poll.description`, `Poll.lengthInMinutes`, `Poll.locations` (reuse `eventTypeLocations`), `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.deadline`, `Poll.autoFinalize` (refinement: GROUP and deadline set), `Poll.showOnBookingPage`, and 1–30 unique start times per `data-model.md PollTime.startTime`; this schema is reused by the editor form
- [X] T011 [P] Implement `normalizeEmail()` (trim + lower-case + `isValidEmail`) in `packages/features/polls/lib/normalizeEmail.ts` per `data-model.md PollParticipant.email`, with unit tests in `packages/features/polls/lib/normalizeEmail.test.ts`
- [X] T012 [P] Implement token helpers in `packages/features/polls/lib/tokens.ts`: `generatePollUid()` per `data-model.md Poll.uid`, `generatePublicId()` per `data-model.md PollParticipant.publicId`, `generatePersonalToken()` / `hashToken()` / `encryptToken()` / `decryptToken()` per `data-model.md PollParticipant.tokenHash` and `PollParticipant.tokenEncrypted` (research R8), with unit tests in `packages/features/polls/lib/tokens.test.ts`
- [X] T013 [P] Implement `assertPollAcceptsWrites(poll, now)` and `isOrganizerEditable(poll)` in `packages/features/polls/lib/pollState.ts` per data-model.md "State machine — Poll.status" (`data-model.md Poll.status`, `Poll.deadline`; FINALIZING refuses writes), throwing `ErrorWithCode(PollClosedForAnswers)`, with unit tests in `packages/features/polls/lib/pollState.test.ts`

### Repositories (Prisma only here, `select` only, instance methods)

- [X] T014 [P] Implement `PrismaPollRepository` in `packages/features/polls/repositories/PrismaPollRepository.ts`: `create` (poll + times), `findByUid`, `findByUidIncludeTimes`, `findByUidIncludeTimesAndParticipants` (single aggregate query for views), `findManyByOwnerId` (cursor), `countByOwnerIdAndStatus`, `update`, `replaceTimes`, `updateStatusIfCurrent` (conditional `updateMany`, returns count), `delete`; never selects token columns in view queries
- [X] T015 [P] Implement `PrismaPollParticipantRepository` in `packages/features/polls/repositories/PrismaPollParticipantRepository.ts`: `findByTokenHash`, `findByPollIdAndEmail`, `findByPublicId`, `findByPollIdAndUserEmail`, `create`, `update`, `delete`, `countByPollId`, `setPendingAnswers`, `clearPendingAnswers`, `updateLastLinkEmailAtIfOlderThan` (conditional update, `data-model.md PollParticipant.lastLinkEmailAt`); map unique-violation on `(pollId, email)` to a typed result rather than throwing Prisma errors
- [X] T016 [P] Implement `PrismaPollAnswerRepository` in `packages/features/polls/repositories/PrismaPollAnswerRepository.ts`: `replaceForParticipant` (transactional upsert/delete of answers), `findYesOrIfNeedBeByTimeId`, `countYesByPollId`; claim-specific locking methods are added in US4
- [X] T017 [P] Implement `PrismaPollActivityRepository` in `packages/features/polls/repositories/PrismaPollActivityRepository.ts`: `create` (per `data-model.md PollActivity.type`, `PollActivity.actorName`, `PollActivity.data` — no emails/tokens in `data`), `findManyByPollId` (cursor)
- [X] T018 [P] Implement `PrismaPollInstanceSettingsRepository` in `packages/features/polls/repositories/PrismaPollInstanceSettingsRepository.ts`: `get()` returning the defaults in data-model.md "PollInstanceSettings" when the row is missing (`data-model.md PollInstanceSettings.maxOpenPollsPerUser`, `.maxParticipantsPerPoll`, `.calendarCheckEnabled`, `.calendarCheckAllowedHosts`), and `upsert()`
- [X] T019 Write repository integration tests in `packages/features/polls/repositories/PrismaPollRepository.integration-test.ts` and `PrismaPollParticipantRepository.integration-test.ts` covering `updateStatusIfCurrent`, the `(pollId, email)` unique mapping and settings defaults (depends on T014–T018)

### DI wiring

- [X] T020 Create `packages/features/polls/di/tokens.ts` (`POLLS_DI_TOKENS` for each repository and service in plan.md) and spread it into `packages/features/di/tokens.ts`
- [X] T021 Create one `*.module.ts` per repository in `packages/features/polls/di/` (`PollRepository.module.ts`, `PollParticipantRepository.module.ts`, `PollAnswerRepository.module.ts`, `PollActivityRepository.module.ts`, `PollInstanceSettingsRepository.module.ts`) using `bindModuleToClassOnToken` with the prisma module loader (depends on T014–T018, T020)

### Identity, notifications skeleton and tRPC endpoint

- [X] T022 Implement the core of `PollIdentityService` in `packages/features/polls/services/PollIdentityService.ts`: `resolveActor({ pollUid, token, cookieToken, sessionUser })` returning `{ kind: "OWNER" | "CO_ORGANIZER" | "PARTICIPANT" | "ANONYMOUS", participantId?, userId? }` with the resolution order of contracts/trpc-polls.md "Procedure kinds"; role always read from DB (`data-model.md PollParticipant.role`, FR-031); the signed-in verified-email path is added in US3. Add `PollIdentityService.module.ts` + `PollIdentityService.container.ts` in `packages/features/polls/di/`
- [X] T023 [P] Implement `PollNotificationService` skeleton in `packages/features/polls/services/PollNotificationService.ts` with an injected email sender and a `canSendLinkEmail(participant, email)` guard combining `checkRateLimitAndThrowError` identifiers from research R13 (hashed with `PiiHasher`) and the 10-minute `data-model.md PollParticipant.lastLinkEmailAt` DB guard (FR-049); add `packages/emails/poll-email-service.ts` (pattern of `workflow-email-service.ts`) with no templates yet
- [X] T024 Create the polls router skeleton in `packages/trpc/server/routers/viewer/polls/procedures.ts`: `pollFeatureGuard` (flag off → `NOT_FOUND`, via `checkIfFeatureIsEnabledGlobally`), `ownerProcedure`, `pollProcedure` (reads cookie `cal_poll_<uid>` and resolves actor via T022), `requireOrganizer`, `adminProcedure`, plus a `setPollCookie`/`clearPollCookie` helper implementing contracts/web-routes-and-ui.md "Cookie contract", and `Cache-Control: private, no-store` on every response (FR-028)
- [X] T025 Create `packages/trpc/server/routers/viewer/polls/_router.tsx` (empty procedure map, lazily imported handlers), register it as `polls` in `packages/trpc/server/routers/viewer/_router.tsx`, add `"polls"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`, and add the non-cached handler `apps/web/pages/api/trpc/polls/[trpc].ts` (pattern of `apps/web/pages/api/trpc/ooo/[trpc].ts`) (depends on T024)
- [X] T026 [P] Unit-test actor resolution and the feature guard in `packages/features/polls/services/PollIdentityService.test.ts` and `packages/trpc/server/routers/viewer/polls/procedures.test.ts` (removed row → ANONYMOUS; co-organizer role read per request)

**Checkpoint**: Schema migrated, flag seeded, repositories and DI ready, `/api/trpc/polls` responds `NOT_FOUND` when the flag is off.

---

## Phase 3: User Story 1 - Create a group poll and collect answers (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates a group poll (from scratch or from an event type), shares `/poll/<uid>`, account-less visitors answer Yes / If need be / No, and the owner sees a grid with per-time totals.

**Independent Test**: quickstart.md S1 — create a poll with three times, answer as two people in private windows, owner grid shows both rows and correct Yes / If need be totals.

### Tests for User Story 1

- [X] T027 [P] [US1] Unit-test the "Everyone sees everything" projection and single-pass totals in `packages/features/polls/lib/pollView.test.ts` (no other participant emails, no tokens, no internal ids)
- [X] T028 [P] [US1] Unit-test `PollService.create` validation (times count/uniqueness, open-poll limit, event-type ownership, price notice flag) in `packages/features/polls/services/PollService.test.ts`
- [X] T029 [P] [US1] Integration-test create → saveAnswers (new row, cookie token, update own row, participant limit) in `packages/features/polls/services/PollAnswerService.integration-test.ts`

### Implementation for User Story 1

- [X] T030 [US1] Implement `PollService.create` and `PollService.prefillFromEventType` in `packages/features/polls/services/PollService.ts`: validate times (FR-003, `data-model.md PollTime.startTime`; compute `PollTime.endTime` from `Poll.lengthInMinutes`), enforce `data-model.md PollInstanceSettings.maxOpenPollsPerUser` (`PollOpenLimitReached` naming the limit), verify ownership of `data-model.md Poll.sourceEventTypeId` via `EventTypeRepository` (`PollEventTypeNotOwned`, FR-002), copy `data-model.md Poll.bookingFields` and set `data-model.md Poll.sourceEventTypeHadPrice` (FR-004); returns `{ uid, url }` with `url = ${WEBAPP_URL}/poll/<uid>` (FR-005). Add `PollService.module.ts` + `PollService.container.ts` in `packages/features/polls/di/`
- [X] T031 [US1] Implement `PollService.getEditorAvailability({ dateFrom, dateTo, timeZone })` in `packages/features/polls/services/PollService.ts` using `getUserAvailabilityService()` (range ≤ 14 days) for the week view (FR-003)
- [X] T032 [US1] Implement `buildPollViewForViewer(aggregate, viewer)` in `packages/features/polls/lib/pollView.ts` (isomorphic, no Prisma) producing `PollOrganizerViewDto` for OWNER and `PollParticipantViewDto` / `PollAnonymousViewDto` for others under visibility `ALL` (`data-model.md Poll.visibility`), with per-time `totals` computed in one pass using a Map keyed by timeId (plan G10); export `projectForParticipant()` for the client preview used in US6. Validate output with the T009 schemas
- [X] T033 [US1] Implement `PollViewService.get({ pollUid, actor })` in `packages/features/polls/services/PollViewService.ts` (loads aggregate via `findByUidIncludeTimesAndParticipants`, calls `buildPollViewForViewer`, `PollNotFound` on unknown uid); add `PollViewService.module.ts` + `.container.ts`
- [X] T034 [US1] Implement `PollAnswerService.saveAnswers` for the identified-row and new-email paths in `packages/features/polls/services/PollAnswerService.ts`: `assertPollAcceptsWrites` (FR-021); validate `data-model.md PollParticipant.name`, `PollParticipant.comment`, `PollAnswer.value`; identified → update own name/answers/comment (email change only if unused → `PollEmailTaken`, FR-018; `role` is never an input); unidentified + new email → enforce `data-model.md PollInstanceSettings.maxParticipantsPerPoll` (`PollParticipantLimitReached`), create row with token (T012) and return the plaintext token to the router only for the cookie, write `PARTICIPANT_CREATED`/`ANSWERS_CHANGED` activity; the existing-email path (FR-015) is added in US3. Add `PollAnswerService.module.ts` + `.container.ts`
- [X] T035 [P] [US1] Add `PollPersonalLinkEmail` (`packages/emails/templates/poll-personal-link-email.ts` BaseEmail subclass + `packages/emails/src/templates/PollPersonalLinkEmail.tsx`, exported from `packages/emails/src/templates/index.ts`) and `sendPollPersonalLinkEmail` in `packages/emails/poll-email-service.ts`; link is `/poll/<uid>?p=<token>` decrypted from `data-model.md PollParticipant.tokenEncrypted`
- [X] T036 [US1] Add `PollNotificationService.sendPersonalLink(participant)` in `packages/features/polls/services/PollNotificationService.ts` behind the T023 guard and call it from the new-row path of T034 (FR-014)
- [X] T037 [P] [US1] Add owner procedures `create`, `prefillFromEventType`, `editorAvailability` and `list` (owned polls, `PollSummaryDto`, cursor; FR-001, US10-1 minimal) as `<name>.handler.ts` + `<name>.schema.ts` in `packages/trpc/server/routers/viewer/polls/` and register them in `_router.tsx`
- [X] T038 [US1] Add poll procedures `get`, `identify` (validates token, sets HttpOnly cookie, `{ identified }`), `forget` and `saveAnswers` (sets cookie on row creation; returns `{ outcome }`) as handler/schema pairs in `packages/trpc/server/routers/viewer/polls/` and register them (FR-011, FR-013, FR-014)
- [X] T039 [P] [US1] Create tRPC hooks `usePoll`, `useSaveAnswers`, `useIdentify`, `useCreatePoll`, `usePollsList` in `apps/web/modules/polls/hooks/` (tRPC hooks stay in apps/web per `architecture-features-modules`)
- [X] T040 [US1] Build `apps/web/modules/polls/views/poll-editor-view.tsx`: react-hook-form with the T010 schema, title/description/duration/location/type/visibility/access/deadline fields, week view via `apps/web/modules/calendars/weeklyview/components/Calendar.tsx` fed by `editorAvailability`, dashed outline for times outside availability (FR-003), past-time warning, paid-event notice when `hasPrice` (FR-004), event-type prefill from `?eventTypeId`; on save show the link with a copy button (FR-005)
- [X] T041 [P] [US1] Build `apps/web/modules/polls/components/PollGrid.tsx` rendering any view DTO: rows × times with answer cells, per-time Yes / If need be totals, own row editable with Yes / If need be / No toggles, names and comments as plain text (FR-020), times in browser time zone with a switcher
- [X] T042 [US1] Build `apps/web/modules/polls/views/poll-public-view.tsx`: name/email form for new visitors, "Edit my answers" for identified participants, `?p=<token>` handling (call `identify` then `router.replace("/poll/<uid>")`), in-memory token fallback when the cookie is not set (research R8), closed / finalizing banners (depends on T041)
- [X] T043 [P] [US1] Build `apps/web/modules/polls/views/polls-list-view.tsx` (title, type, status, participant count, deadline, "New poll") and add the "Polls" tab in `apps/web/modules/bookings/hooks/useBookingStatusTab.ts`
- [X] T044 [US1] Add routes `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`, `…/bookings/polls/new/page.tsx` and `…/bookings/polls/[uid]/page.tsx` (session check and owner check in `page.tsx`, flag off → `notFound()`) per contracts/web-routes-and-ui.md "Routes"
- [X] T045 [US1] Add the public route `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` with `dynamic = "force-dynamic"`, `robots: { index: false, follow: false }` (FR-027), unknown uid or flag off → `notFound()`; renders participant view, or the management panel when the server-resolved actor is OWNER/CO_ORGANIZER
- [X] T046 [P] [US1] Add "Create poll from this event type" (`t("create_poll_from_event_type")` → `/bookings/polls/new?eventTypeId=<id>`, flag on and owned only) to `apps/web/modules/event-types/views/event-types-listing-view.tsx` and `apps/web/modules/event-types/components/EventTypeLayout.tsx` (FR-002)
- [X] T047 [US1] Add all US1 UI and email strings (editor, grid, public page, list, personal-link email, paid notice) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 works end to end (quickstart S1). This is the minimum demonstrable slice.

---

## Phase 4: User Story 2 - Finalize a group poll into a real booking (Priority: P1)

**Goal**: Owner (and later co-organizers) books the winning or another time as exactly one accepted booking with normal side effects; the poll becomes Finalized and links to the booking.

**Independent Test**: quickstart.md S4 — "Book this time", confirm, one ACCEPTED booking with selected attendees and confirmation emails; poll shows Finalized and refuses saves; concurrent confirm yields one booking.

### Tests for User Story 2

- [X] T048 [P] [US2] Unit-test both branches of the `pollOverrides` hook (absent → unchanged behaviour; present → accepted, no payment, no seats, overridden title/length/location) in `packages/features/bookings/lib/service/RegularBookingService.pollOverrides.test.ts`
- [X] T049 [P] [US2] Integration-test finalize-once under two concurrent requests, rollback to OPEN on booking failure, the dynamic-default-event path (owner without event types, Cal Video), and an in-person location in `packages/features/polls/services/PollFinalizeService.integration-test.ts`

### Implementation for User Story 2

- [X] T050 [US2] Add optional `pollOverrides` (shape in research R3) to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`
- [X] T051 [US2] Apply `pollOverrides` in `packages/features/bookings/lib/service/RegularBookingService.ts` to the loaded event type before any confirmation/payment/seat decision: force `requiresConfirmation = false`, `requiresConfirmationForFreeEmail = false`, strip payment app data, disable seats, override title/description/length/locations/bookingFields; no-op when absent (depends on T050; separate PR per plan #7)
- [X] T052 [US2] Implement `PollBookingService.createForPoll({ poll, startTime, attendees, actor })` in `packages/features/polls/services/PollBookingService.ts`: call `getRegularBookingService().createBooking` with `skipAvailabilityCheck`, `skipEventLimitsCheck`, `pollOverrides` and `metadata.pollUid`; `eventTypeId = data-model.md Poll.sourceEventTypeId` or the single-user dynamic default event when null (research R3); first attendee in `responses`, others as `guests`, then set guest names via a `PrismaPollBookingRepository.updateAttendeeNames` method in `packages/features/polls/repositories/PrismaPollBookingRepository.ts` (research R4); record audit with the real actor via `getBookingAuditProducerService().queueCreatedAudit` (FR-053, research R17). Add DI module + container
- [X] T053 [US2] Implement `PollFinalizeService` in `packages/features/polls/services/PollFinalizeService.ts`: `finalizeCandidates(timeId)` (YES ∪ IF_NEED_BE, FR-032); `finalize({ time: {timeId} | {startTime}, attendees })` with the CAS transition `OPEN → FINALIZING → FINALIZED` / revert to `OPEN` from research R6 (`data-model.md Poll.status`, `Poll.finalizingAt`, `Poll.bookingId`, `Poll.finalizedAt`), loser → `PollAlreadyFinalized`, GROUP only (`data-model.md Poll.type`), 1–100 attendees; write `FINALIZED` activity; `repairStaleFinalizing(poll)` per research R6 step 4 (also called lazily from `PollViewService.get`). Add DI module + container
- [X] T054 [P] [US2] Add `PollFinalizedEmail` (BaseEmail subclass in `packages/emails/templates/poll-finalized-email.ts` + `packages/emails/src/templates/PollFinalizedEmail.tsx`, ICS via `generateIcsString`, time in recipient TZ else owner's) and `sendPollFinalizedEmails` in `packages/emails/poll-email-service.ts`; call it from `PollNotificationService.sendFinalized` after a successful finalize (FR-034)
- [X] T055 [US2] Add organizer procedures `finalize` and `finalizeCandidates` (behind `requireOrganizer`) as handler/schema pairs in `packages/trpc/server/routers/viewer/polls/` and register them
- [X] T056 [US2] Hook the stale-`FINALIZING` sweep into `apps/web/app/api/tasks/cleanup/route.ts` via a `PollFinalizeService.repairAllStale()` call (research R15)
- [X] T057 [US2] Build `apps/web/modules/polls/components/FinalizeDialog.tsx` ("Book this time" with pre-selected candidates, "Book another time" with a free date-time input, untick people, add extra name+email attendees, "already finalized" error) and wire it into the grid's column actions in `PollGrid.tsx`
- [X] T058 [US2] Show the finalized banner (booked time on top, "View booking" → `/booking/<bookingUid>`) in `apps/web/modules/polls/views/poll-public-view.tsx` and disable all answer inputs when Finalized (FR-034, FR-041)
- [X] T059 [P] [US2] Add the "From poll" badge linking to `/bookings/polls/<pollUid>` when `metadata.pollUid` is set, owner list only, in `BookingItemBadges` in `apps/web/components/booking/BookingListItem.tsx` (FR-041, research R18)
- [X] T060 [US2] Add US2 strings (finalize dialog, banners, "From poll", finalized email) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 deliver the full group-poll loop.

---

## Phase 5: User Story 3 - Come back and change answers without creating a duplicate (Priority: P1)

**Goal**: A returning person with an existing email never creates a second row and can only reach their row by proving the address (personal link) or a verified signed-in account.

**Independent Test**: quickstart.md S2 — save in a new browser with the same email in different case; still one row, unchanged; "We've emailed you a link…"; opening the link offers the pending answers and strips `?p=`; cookie is HttpOnly.

### Tests for User Story 3

- [X] T061 [P] [US3] Integration-test the FR-015 flow in `packages/features/polls/services/PollIdentityService.integration-test.ts`: case/space-different email → no new row, row unchanged, `LINK_SENT`, pending stored; identify via token → `pendingAnswers` returned; rate-limited resend still returns `LINK_SENT` without sending; concurrent creates with the same email resolve to one row; verified signed-in user recognised, unverified not

### Implementation for User Story 3

- [X] T062 [US3] Extend `PollAnswerService.saveAnswers` in `packages/features/polls/services/PollAnswerService.ts` with the existing-email path (FR-015, research R9): no write to the row, store `data-model.md PollParticipant.pendingAnswers` with `PollParticipant.pendingExpiresAt` (task narrows: overwrite any older pending set), send the personal link through `PollNotificationService` (guarded), return `{ outcome: "LINK_SENT" }` identically whether or not the email was sent; treat a unique-violation race on insert the same way
- [X] T063 [US3] Extend `PollIdentityService.resolveActor` in `packages/features/polls/services/PollIdentityService.ts` to recognise signed-in users whose `emailVerified` account email matches a row and link `data-model.md PollParticipant.userId` (FR-016); return `pendingAnswers` (if unexpired) in the viewer's `me` block of `PollParticipantViewDto`
- [X] T064 [US3] Add `dismissPending` procedure (handler/schema) in `packages/trpc/server/routers/viewer/polls/` and clear pending on successful save in `PollAnswerService`
- [X] T065 [US3] Handle `LINK_SENT` in `apps/web/modules/polls/views/poll-public-view.tsx` (show "You've already answered this poll. We've emailed you a link to edit your answers.") and add the "Save these answers?" pending banner with Save / Dismiss, plus a "Not you?" action calling `forget`
- [X] T066 [US3] Add US3 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P1 stories complete — the MVP (plan PRs #1–#8).

---

## Phase 6: User Story 4 - Sign-up sheet: claim your own time (Priority: P2)

**Goal**: Participants claim times on a sign-up sheet; each claim is its own booking; capacity and per-participant limits hold under concurrency; unclaim cancels through the normal path.

**Independent Test**: quickstart.md S5 — 1 person per time; many concurrent claims on one time → exactly one booking, others see Full; unclaim frees the place and sends cancellation emails.

**Depends on**: T050–T052 (booking hook and `PollBookingService`) from US2.

### Tests for User Story 4

- [X] T067 [P] [US4] Integration-test the 400-participant claim race (50 concurrent on one time), per-participant limit, started-time refusal, booking-failure cleanup, and p95 latency with stubbed providers in `packages/features/polls/services/PollClaimService.integration-test.ts` (SC-005)
- [X] T068 [P] [US4] Unit-test sign-up totals (`claimed`, `capacity`, Full, cancelled bookings not counted) in `packages/features/polls/lib/pollView.test.ts`

### Implementation for User Story 4

- [X] T069 [US4] Add locking methods to `packages/features/polls/repositories/PrismaPollAnswerRepository.ts`: `reserveClaimInTransaction` that runs `SELECT … FOR UPDATE` on `PollTime` then `PollParticipant` (fixed order), counts active claims per time and per participant, and inserts a `PENDING` claim (`data-model.md PollAnswer.claimStatus`, `PollAnswer.claimedAt`, `PollAnswer.value` stored as `YES`); `confirmClaim(bookingId)` (`data-model.md PollAnswer.bookingId`); `deleteClaim`; `findStalePendingClaims`. Repository returns counts; the limit decision is made by the service
- [X] T070 [US4] Implement `PollClaimService` in `packages/features/polls/services/PollClaimService.ts`: `claim` (SIGNUP only per `data-model.md Poll.type`; `assertPollAcceptsWrites`; refuse started times → `PollTimeStarted`; enforce `data-model.md Poll.peoplePerTime` → `PollTimeFull` with refreshed totals and `Poll.timesPerParticipant` → `PollClaimLimitReached` inside the reservation; then book via `PollBookingService` for that participant; confirm or delete), `unclaim` (cancel via `getBookingCancelService().cancelBooking`, already-cancelled → success; research R5; audit `queueCancelledAudit`), `releaseCancelledClaims`, `repairStalePending`; write `CLAIMED` / `UNCLAIMED` activity. Add DI module + container
- [X] T071 [US4] Extend `buildPollViewForViewer` in `packages/features/polls/lib/pollView.ts` with SIGNUP totals (`claimed`, `capacity`) counting only claims whose booking is not CANCELLED/REJECTED and with the viewer's own claims and booking in `me`; call `repairStalePending` lazily from `PollViewService.get`
- [X] T072 [US4] Add `claim` / `unclaim` procedures (handler/schema; `participantPublicId` only accepted for organizers acting on behalf) in `packages/trpc/server/routers/viewer/polls/` and register them; extend the cleanup sweep in `apps/web/app/api/tasks/cleanup/route.ts` with `PollClaimService.repairStalePending`
- [X] T073 [US4] Add sign-up-sheet fields (people per time, times per participant, shown only for SIGNUP) to `apps/web/modules/polls/views/poll-editor-view.tsx`
- [X] T074 [US4] Build `apps/web/modules/polls/components/SignupSheet.tsx` ("N of M left", Full, disabled when at limit, Claim / Unclaim, "This time just filled up" with refreshed counts, confirmation screen showing the booking) and render it from `poll-public-view.tsx` for SIGNUP polls
- [X] T075 [US4] Add US4 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Sign-up sheets work without overbooking.

---

## Phase 7: User Story 5 - Co-organizers run a poll without an account (Priority: P2)

**Goal**: The owner promotes a participant to co-organizer, who gets the management panel (except delete and owner calendar titles) through their personal link; organizers can edit, add and remove any row.

**Independent Test**: quickstart.md S6 — make Ben co-organizer; in his browser the panel opens, finalize works, delete is absent and refused; Ana cannot self-promote; removal takes effect on next request.

### Tests for User Story 5

- [X] T076 [P] [US5] Unit-test the authorization matrix from contracts/trpc-polls.md (co-organizer allowed for every organizer action except `delete`; participants refused `setRole`, `upsertRow`, `removeRow`, role changes via crafted input) in `packages/features/polls/services/PollOrganizerService.test.ts`

### Implementation for User Story 5

- [X] T077 [US5] Implement `PollOrganizerService` in `packages/features/polls/services/PollOrganizerService.ts`: `setRole` (`data-model.md PollParticipant.role`; organizers only; `CO_ORGANIZER_ADDED` / `CO_ORGANIZER_REMOVED` activity; email on promotion), `upsertRow` (add phoned-in row or edit any row's name/email/answers/comment; allowed when CLOSED, not FINALIZED per `isOrganizerEditable`; email uniqueness → `PollEmailTaken`; participant limit), `removeRow` (SIGNUP confirmed claims are unclaimed first via `PollClaimService` when present; `PARTICIPANT_REMOVED` activity). Add DI module + container
- [X] T078 [P] [US5] Add `PollCoOrganizerEmail` (`packages/emails/templates/poll-co-organizer-email.ts` + `packages/emails/src/templates/PollCoOrganizerEmail.tsx`, "{{name}} asked you to help organize '{{title}}'", personal link) and `sendPollCoOrganizerEmail` in `packages/emails/poll-email-service.ts` (FR-029)
- [X] T079 [US5] Add organizer procedures `setRole`, `upsertRow`, `removeRow` (behind `requireOrganizer`) in `packages/trpc/server/routers/viewer/polls/` and register them; ensure `delete` (US10) is owner-only at the service level
- [X] T080 [US5] Build the management panel shell `apps/web/modules/polls/components/ManagementPanel.tsx` (shown when the DTO's viewer role is OWNER or CO_ORGANIZER) with row actions "Make co-organizer" / "Remove as co-organizer", edit row, add row, remove row, and the "Co-organizer" badge in `PollGrid.tsx`; hide Delete for co-organizers
- [X] T081 [US5] Add US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Delegated management works.

---

## Phase 8: User Story 6 - Visibility and access settings (Priority: P2)

**Goal**: Hidden, Anonymous and Everyone-sees-everything are enforced on the server; invited-only access is enforced; the owner sees calendar conflicts, co-organizers see only a marker, participants see nothing; "View as participant" switches without a reload.

**Independent Test**: quickstart.md S3 — inspect the `polls.get` payload as a participant on Hidden / Anonymous / All polls; no other names or emails where forbidden; no conflict data; owner preview toggles without a request.

### Tests for User Story 6

- [X] T082 [P] [US6] Snapshot/unit-test all viewer projections in `packages/features/polls/lib/pollView.test.ts`: HIDDEN (own row + totals only), ANONYMOUS ("Participant n" ordered by `createdAt`, no names/emails), ALL (no other emails), comments visibility per data-model.md "PollComment", no conflict fields for PARTICIPANT/ANONYMOUS, `hasConflict` only for CO_ORGANIZER (SC-006)
- [X] T083 [P] [US6] Unit-test the conflict sort-and-sweep in `packages/features/polls/lib/overlap.test.ts`

### Implementation for User Story 6

- [X] T084 [US6] Extend `buildPollViewForViewer` / `projectForParticipant` in `packages/features/polls/lib/pollView.ts` with HIDDEN and ANONYMOUS projections per `data-model.md Poll.visibility` and data-model.md "DTOs" (`others` omitted / labelled), ensuring the Zod output schemas strip anything else (FR-022, FR-023)
- [X] T085 [P] [US6] Implement `findOverlaps(times, busy)` (half-open intervals, sort once and sweep, O((n+m) log(n+m))) in `packages/features/polls/lib/overlap.ts`
- [X] T086 [US6] Implement `PollConflictService.getConflicts(poll, ownerId)` in `packages/features/polls/services/PollConflictService.ts` using the busy-times service (`packages/features/di/containers/BusyTimes.ts`) over the poll's time range and `findOverlaps`; called from `PollViewService.get` for OWNER (titled `{ timeId, title, start, end, calendarName }`) and CO_ORGANIZER (`hasConflict` only), never for other actors (FR-024, FR-025, research R11). Add DI module + container
- [X] T087 [US6] Enforce invited-only access in `PollAnswerService.saveAnswers` (`data-model.md Poll.access` = INVITED → only emails with an existing row, i.e. `data-model.md PollParticipant.invitedAt` set or organizer-added; otherwise `PollInviteOnly`) without revealing whether the email exists beyond the spec message (FR-017, research R9)
- [X] T088 [US6] Add the "View as participant" toggle to `apps/web/modules/polls/components/ManagementPanel.tsx` that re-renders `PollGrid` through `projectForParticipant()` client-side with no refetch (FR-026), and "Conflicts with: <title>" badges (owner) / conflict marker (co-organizer) in `PollGrid.tsx`
- [X] T089 [US6] Add visibility and access selectors with explanations to `apps/web/modules/polls/views/poll-editor-view.tsx` and the invited-only refusal message to `poll-public-view.tsx`; add US6 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Privacy guarantees (G5/G7, SC-006) hold.

---

## Phase 9: User Story 7 - Invite people by email (Priority: P2)

**Goal**: Organizers paste addresses or `name,email` lines to create rows and send invitations with personal links; duplicates and invalid lines are reported; share dialog with link and QR code.

**Independent Test**: quickstart.md S7 — five lines incl. one duplicate and one invalid → four rows, four distinct invitation links, invalid/duplicate reported; QR renders, downloads, prints.

### Tests for User Story 7

- [X] T090 [P] [US7] Unit-test `parseInviteLines` (plain emails, `name,email`, CSV quoting, invalid lines, in-batch duplicates via Set) in `packages/features/polls/lib/parseInviteLines.test.ts`
- [X] T091 [P] [US7] Integration-test `PollInviteService.invite` (existing rows not duplicated, participant limit, resend keeps the same token) in `packages/features/polls/services/PollInviteService.integration-test.ts`

### Implementation for User Story 7

- [X] T092 [P] [US7] Implement `parseInviteLines(text)` (≤ 500 lines, returns `{ valid: {name?, email}[], invalid: {line, reason}[] }`, emails via `normalizeEmail`, O(n) dedupe) in `packages/features/polls/lib/parseInviteLines.ts`
- [X] T093 [US7] Implement `PollInviteService` in `packages/features/polls/services/PollInviteService.ts`: `invite({ lines, message })` creating rows with `data-model.md PollParticipant.invitedAt` and a token, reporting `existing` and `invalid` (FR-008, FR-009), enforcing the participant limit, writing `INVITED` activity and sending invitations; `resendInvite(publicId)` re-sending the same link decrypted from `data-model.md PollParticipant.tokenEncrypted`. Add DI module + container
- [X] T094 [P] [US7] Add `PollInvitationEmail` (`packages/emails/templates/poll-invitation-email.ts` + `packages/emails/src/templates/PollInvitationEmail.tsx`; title, owner name, optional message as plain text ≤ 1000 chars, personal link) and `sendPollInvitationEmail` in `packages/emails/poll-email-service.ts`
- [X] T095 [US7] Add organizer procedures `invite` and `resendInvite` in `packages/trpc/server/routers/viewer/polls/` and register them
- [X] T096 [P] [US7] Build `apps/web/modules/polls/components/InviteDialog.tsx` (textarea, optional message, result list of created / existing with "Resend" / invalid lines)
- [X] T097 [P] [US7] Build `apps/web/modules/polls/components/ShareDialog.tsx` (plain link + copy, QR via `qrcode` data URL, download PNG, print stylesheet) (FR-010); open it after create in the editor and from the management panel
- [X] T098 [US7] Add US7 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Invitations and invited-only polls are fully usable.

---

## Phase 10: User Story 8 - Check against my calendar (Priority: P3)

**Goal**: Participants paste a public calendar link (or use connected calendars when signed in) to pre-fill answers, through an SSRF-safe fetcher with an admin allowlist; nothing is saved or logged in full.

**Independent Test**: quickstart.md S8 — overlapping event pre-fills No; `webcal://` works; HTML page → "couldn't read" + 300-char text preview; loopback/metadata/private/redirect-to-private → generic unreachable; allowlisted internal host works; admin switch off hides it.

### Tests for User Story 8

- [X] T099 [P] [US8] Unit-test `fetchPublicUrl` with mocked DNS and a local server in `packages/lib/safeFetch/fetchPublicUrl.test.ts`: every row of contracts/calendar-check.md "Destination policy" (IP literals, `localhost`, credentials in URL, mixed public/private resolution, redirect to private, > 5 redirects, metadata IPs blocked even when allowlisted, allowlist exact match), 10 s timeout and 5 MB cap (SC-007)
- [X] T100 [P] [US8] Unit-test `normalizeCalendarUrl` in `packages/lib/webcal.test.ts`
- [X] T101 [P] [US8] Fixture-test `parseIcsBusyTimes` (Google, iCloud, Outlook, Nextcloud, Fastmail, Proton, recurring, all-day, floating time, non-ICS body) in `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.test.ts`, run through both the ICS Feed `CalendarService` and the polls caller
- [X] T102 [P] [US8] Unit-test `PollCalendarCheckService` result mapping and logging (no URL path/query in logs) in `packages/features/polls/services/PollCalendarCheckService.test.ts`

### Implementation for User Story 8

- [X] T103 [P] [US8] Implement `normalizeCalendarUrl(input)` in `packages/lib/webcal.ts` per contracts/calendar-check.md
- [X] T104 [P] [US8] Implement `fetchPublicUrl(url, opts)` in `packages/lib/safeFetch/fetchPublicUrl.ts` with `node:http(s)` and a custom pinned `lookup`, manual redirect re-validation, whole-chain timeout and streamed size cap, reusing `isPrivateIP` from `packages/lib/ssrfProtection.ts` plus the explicit metadata list, strict regardless of `IS_SELF_HOSTED` (research R12, contracts/calendar-check.md)
- [X] T105 [US8] Extract `parseIcsBusyTimes(ics, range, fallbackTimeZone)` from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` and make `CalendarService.ts` use it and accept `webcal://` via `normalizeCalendarUrl` (FR-042 "both ways"; separate refactor PR per plan #11)
- [X] T106 [US8] Implement `PollCalendarCheckService` in `packages/features/polls/services/PollCalendarCheckService.ts`: refuse when `data-model.md PollInstanceSettings.calendarCheckEnabled` is false (`PollCalendarCheckDisabled` → NOT_FOUND); `assertPollAcceptsWrites`; rate-limit per hashed IP and per poll (research R13); fetch with `allowedInternalHosts = data-model.md PollInstanceSettings.calendarCheckAllowedHosts`; map results to `CalendarCheckResultDto` per contracts/calendar-check.md "Response handling" (preview = first 300 chars with control characters stripped); prefill via `findOverlaps`; log only the allowed fields (FR-043); `checkConnectedCalendars(userId)` via the busy-times service (FR-046). Add DI module + container
- [X] T107 [US8] Add `calendarCheck` and `connectedCalendarCheck` procedures in `packages/trpc/server/routers/viewer/polls/`, register them, and redact `calendarUrl` from tRPC error logging for this procedure
- [X] T108 [US8] Build `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (URL input, "Use my connected calendars" checkbox for signed-in users, prefill into the unsaved answer row, "couldn't read" with preview rendered as a React text node only, generic unreachable message) and show the entry point in `poll-public-view.tsx` only when enabled
- [X] T109 [US8] Add US8 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Calendar check is safe and works with public feeds and allowlisted hosts.

---

## Phase 11: User Story 9 - Booking page link, deadlines and auto-finalize (Priority: P3)

**Goal**: Opt-in "Vote on a time →" link on the owner's public page; deadlines close answers; auto-finalize books the most-Yes time; owner reminder 24 h before the deadline.

**Independent Test**: quickstart.md S9 — link appears only with "Show on my booking page" on; deadline with auto-finalize books the most-Yes time (tie → earliest); no Yes → closed + owner email.

**Depends on**: `PollFinalizeService` (US2) for auto-finalize.

### Tests for User Story 9

- [X] T110 [P] [US9] Unit-test `pickAutoFinalizeTime` (most YES, tie → earliest start, no YES → null) in `packages/features/polls/lib/pickAutoFinalizeTime.test.ts`
- [X] T111 [P] [US9] Integration-test the `pollDeadline` handler (idempotent when the deadline changed, GROUP+autoFinalize books with YES ∪ IF_NEED_BE attendees, no YES → CLOSED + email, SIGNUP → CLOSED with claims kept) in `packages/features/polls/tasks/pollDeadline.integration-test.ts`

### Implementation for User Story 9

- [X] T112 [P] [US9] Implement `pickAutoFinalizeTime(times, answers)` in `packages/features/polls/lib/pickAutoFinalizeTime.ts`
- [X] T113 [US9] Implement task handlers `packages/features/polls/tasks/pollDeadline.ts` and `packages/features/polls/tasks/pollDeadlineReminder.ts` per contracts/web-routes-and-ui.md "Background tasks" (system actor for auto-finalize, `AUTO_FINALIZE_FAILED` / `CLOSED` activity), and register both task types in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`
- [X] T114 [US9] Add `PollNotificationService.scheduleDeadlineTasks(poll)` in `packages/features/polls/services/PollNotificationService.ts` (create with `referenceUid = poll.uid`; on deadline change `cancelWithReference` then recreate; skip the reminder when < 24 h ahead per spec Assumptions) and call it from `PollService.create` (and `update` in US10)
- [X] T115 [P] [US9] Add `PollDeadlineReminderEmail` and `PollAutoFinalizeFailedEmail` (`packages/emails/templates/poll-deadline-reminder-email.ts`, `poll-auto-finalize-failed-email.ts` + React templates in `packages/emails/src/templates/`) and their senders in `packages/emails/poll-email-service.ts` (FR-050)
- [X] T116 [US9] Add `findLatestListedOpenByEventTypeIds(ownerId, eventTypeIds)` (single `DISTINCT ON ("sourceEventTypeId")` query; `data-model.md Poll.showOnBookingPage` true, `Poll.status` OPEN, `Poll.deadline` null or future) to `packages/features/polls/repositories/PrismaPollRepository.ts` (research R19)
- [X] T117 [US9] Load `pollLinks: Record<eventTypeId, pollUid>` in `apps/web/server/lib/[user]/getServerSideProps.ts` when the flag is on, and render `<a href="/poll/<uid>">{t("vote_on_a_time")} →</a>` as a sibling below the event-type card in `apps/web/modules/users/views/users-public-view.tsx` (FR-040)
- [X] T118 [US9] Add deadline, auto-finalize (GROUP only) and "Show on my booking page" (only with a source event type) controls to `apps/web/modules/polls/views/poll-editor-view.tsx`, and the "closed for answers" banner after the deadline in `poll-public-view.tsx`
- [X] T119 [US9] Add US9 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Discovery and deadline automation work.

---

## Phase 12: User Story 10 - Manage, duplicate, export and embed polls (Priority: P3)

**Goal**: Full management from Bookings → Polls: edit times/settings, close, reopen, duplicate, delete, CSV export, activity panel, discussion comments, embed, and the admin settings page.

**Independent Test**: quickstart.md S10 — duplicate (with/without invite list), export CSV (formula injection sanitised), delete a finalized poll (booking kept), remove a time (answers removed; sign-up with claims refused), embed renders with the same rules.

### Tests for User Story 10

- [X] T120 [P] [US10] Unit-test CSV building and formula-injection sanitising in `packages/features/polls/lib/csv.test.ts`
- [X] T121 [P] [US10] Integration-test `update` (time removal cascades answers; SIGNUP time with claims → `PollTimeHasClaims`; duration change recomputes `endTime`), `close`/`reopen` (FINALIZED cannot reopen; open-poll limit), `duplicate` (by owner and by co-organizer per contracts/trpc-polls.md) and `delete` (bookings untouched) in `packages/features/polls/services/PollService.integration-test.ts`

### Implementation for User Story 10

- [X] T122 [US10] Implement `PollService.update` in `packages/features/polls/services/PollService.ts`: OPEN only; `data-model.md Poll.type` immutable after the first participant answers; time changes via `replaceTimes` with `PollTimeHasClaims` refusal; recompute `data-model.md PollTime.endTime` when `Poll.lengthInMinutes` changes; reschedule deadline tasks (T114)
- [X] T123 [US10] Implement `PollService.close`, `reopen` (CLOSED only, open-poll limit), `duplicate` (new OPEN poll owned by the original owner; optional invite-list copy as rows with `data-model.md PollParticipant.invitedAt` null and no emails; co-organizer caller added as co-organizer of the copy) and `delete` (owner only) in `packages/features/polls/services/PollService.ts`, writing `CLOSED` / `REOPENED` activity
- [X] T124 [P] [US10] Implement `buildPollCsv(view, t)` in `packages/features/polls/lib/csv.ts` (columns: name, email, role, one localized column per time, comment; prefix `'` for cells starting with `= + - @`) and `PollOrganizerService.exportCsv` + `listActivity` in `packages/features/polls/services/PollOrganizerService.ts`
- [X] T125 [US10] Add a `PrismaPollCommentRepository` in `packages/features/polls/repositories/PrismaPollCommentRepository.ts` and `PollAnswerService.addComment` (identified participants or organizers, open polls only; `data-model.md PollComment.body`, `PollComment.authorName`, `PollComment.participantId`; `COMMENT_ADDED` activity) with DI module; include comments in the view projection per data-model.md "PollComment" visibility (deferrable per data-model.md note)
- [X] T126 [US10] Add procedures `update`, `close`, `reopen`, `duplicate`, `exportCsv`, `activity`, `addComment` (pollProcedure / requireOrganizer) and owner-only `delete` in `packages/trpc/server/routers/viewer/polls/` and register them
- [X] T127 [US10] Add admin procedures `admin.getSettings` / `admin.updateSettings` (input bounds and hostname validation per contracts/trpc-polls.md "Admin"; `data-model.md PollInstanceSettings.calendarCheckAllowedHosts`) in `packages/trpc/server/routers/viewer/polls/` and the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` (admin role check in `page.tsx`) with a form view `apps/web/modules/polls/views/poll-admin-settings-view.tsx` (FR-047)
- [X] T128 [US10] Add the actions menu (edit, close, reopen, duplicate with "copy invite list" option, export CSV via `downloadAsCsv` from `packages/lib/csvUtils.ts`, delete with confirm, owner only) to `apps/web/modules/polls/views/polls-list-view.tsx` and the management panel; enable editing an existing poll in `poll-editor-view.tsx`
- [X] T129 [P] [US10] Build `apps/web/modules/polls/components/ActivityPanel.tsx` (FR-054) and a comments section in `poll-public-view.tsx`
- [X] T130 [US10] Add the embed route `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` with `withEmbedSsrAppDir`, same view and noindex metadata (FR-052, research R21)
- [X] T131 [US10] Add US10 and admin strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end verification, privacy/security review and quality gates across stories.

- [X] T132 [P] Write Playwright E2E `apps/web/playwright/polls.e2e.ts` covering quickstart S1 (create/answer), S2 (duplicate email), S3 (Hidden payload), S4 (finalize) and S11 (flag off → 404) (ask before running the full E2E suite)
- [X] T133 [P] Audit every repository in `packages/features/polls/repositories/` for `select`-only queries and that `tokenHash`/`tokenEncrypted` are never selected for view queries; audit `packages/features/polls/**` for `@calcom/trpc` imports and Prisma imports outside repositories (plan G2, G3, G6)
- [X] T134 [P] Privacy review of every `polls.*` response for PARTICIPANT and ANONYMOUS actors against SC-006, and of logs for the calendar check against FR-043; record findings in the PR description
- [X] T135 Verify the flag-off path for `/poll/<uid>`, `/poll/<uid>/embed`, `/bookings/polls`, `/settings/admin/polls` and all `polls.*` procedures (FR-048)
- [X] T136 Check coverage ≥ 80% for `packages/features/polls` with `TZ=UTC yarn vitest run --coverage packages/features/polls` and add missing unit tests in the corresponding `*.test.ts` files
- [X] T137 Run `yarn type-check:ci --force` and `yarn biome check --write .`; fix all new errors
- [X] T138 Run the quickstart.md manual scenarios S1–S11 and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all user stories. T005 → T006 → T007; repositories (T014–T018) need T007; DI (T020–T021) needs repositories; T024 → T025.
- **User stories (Phases 3–12)**: all depend on Foundational. Recommended order is priority order (US1 → US2 → US3 → US4 … US10).
- **Polish (Phase 13)**: after the desired stories are complete.

### User Story Dependencies

- **US1 (P1)**: Foundational only. Provides the editor, public page, grid and `PollService` used by later UI stories.
- **US2 (P1)**: Foundational + US1 UI (grid, public page) for its dialog; its backend (T050–T056) is independent of US1 services beyond `PollViewService`.
- **US3 (P1)**: US1 (`saveAnswers`, `PollIdentityService`, public page).
- **US4 (P2)**: US1 + T050–T052 from US2 (booking hook and `PollBookingService`).
- **US5 (P2)**: US1. Integrates with US4 for `removeRow` on sign-up sheets when US4 is present.
- **US6 (P2)**: US1. US5's management panel hosts the "View as participant" toggle; if US5 is not yet done, T088 creates the panel shell.
- **US7 (P2)**: US1. Invited-only enforcement (US6 T087) is independent but tested together in quickstart S7.
- **US8 (P3)**: US1 (public page). The `packages/lib` and app-store tasks (T103–T105) have no poll dependency and can start right after Setup.
- **US9 (P3)**: US2 (`PollFinalizeService`) for auto-finalize.
- **US10 (P3)**: US1; `duplicate` by co-organizer needs US5; `removeRow`/time removal checks need US4 when present.

```text
Setup → Foundational ─┬─ US1 ─┬─ US2 ─┬─ US9
                      │       │       └─ US4 (needs T050–T052)
                      │       ├─ US3
                      │       ├─ US5 ─── US10
                      │       ├─ US6
                      │       ├─ US7
                      │       └─ US8 (lib parts can start after Setup)
                      └──────────────────────────── Polish
```

### Within Each User Story

- Tests drafted first against the contracts, then lib helpers → repositories → services → tRPC procedures → UI → strings.
- Services before procedures; procedures before UI hooks/views.
- Commit after each task or logical group; ship per plan.md "Delivery sequence" (each PR < 500 lines / < 10 code files, draft, conventional title).

### Parallel Opportunities

- Setup: T002, T003, T004 together.
- Foundational: T008–T013 together after T007; T014–T018 together; T023 and T026 alongside DI work.
- US2 backend hook (T048, T050, T051) can be done in parallel with US1 by another developer (plan PR #7 has no dependencies).
- US8 lib/app-store work (T099–T101, T103–T105) can run any time after Setup.
- Email templates within a story ([P] tasks in `packages/emails/`) run in parallel with the service tasks of that story.
- After US1, US3/US5/US6/US7 can proceed in parallel by different developers; they touch shared files (`PollGrid.tsx`, `poll-public-view.tsx`, `common.json`, `_router.tsx`), so merge those edits sequentially.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit-test ALL projection and totals in packages/features/polls/lib/pollView.test.ts"
Task: "Unit-test PollService.create validation in packages/features/polls/services/PollService.test.ts"
Task: "Integration-test create → saveAnswers in packages/features/polls/services/PollAnswerService.integration-test.ts"

# Independent files together once services exist:
Task: "PollPersonalLinkEmail in packages/emails/templates/ + packages/emails/src/templates/"
Task: "Owner procedures create/prefillFromEventType/editorAvailability/list in packages/trpc/server/routers/viewer/polls/"
Task: "tRPC hooks in apps/web/modules/polls/hooks/"
Task: "PollGrid component in apps/web/modules/polls/components/PollGrid.tsx"
Task: "Polls list view + tab in apps/web/modules/polls/views/polls-list-view.tsx"
Task: "Create poll from event type entry points in event-types listing and layout"
```

## Parallel Example: User Story 8

```bash
Task: "normalizeCalendarUrl in packages/lib/webcal.ts (+ test)"
Task: "fetchPublicUrl in packages/lib/safeFetch/fetchPublicUrl.ts (+ test)"
Task: "parseIcsBusyTimes fixture tests in packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.test.ts"
```

---

## Implementation Strategy

### MVP First (P1 stories)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1) → **STOP and VALIDATE** with quickstart S1. This is the smallest demonstrable slice.
3. Complete Phase 4 (US2) and Phase 5 (US3) → validate quickstart S2 and S4. This matches the plan's MVP (PRs #1–#8, all P1 stories); everything stays behind `meeting-polls`.

### Incremental Delivery

1. Setup + Foundational → schema, flag, repositories (plan PRs #1–#2).
2. US1 → create and answer (PRs #3–#6).
3. US2 + US3 → finalize and no-duplicates (PRs #7–#8) → MVP for beta partners.
4. US4 (Westbrook), US5 + US7 (Graz), US6 (Brightwater) → P2 beta use cases (PRs #9–#10).
5. US8, US9 (Harbourside), US10 → GA scope (PRs #11–#14).
6. Polish → E2E, privacy review, coverage, quickstart run.

### Parallel Team Strategy

1. Team completes Setup + Foundational together.
2. Then: Developer A on US1 → US3; Developer B on the booking hook (T048–T051) → US2 backend → US4; Developer C on US8's `packages/lib` and app-store parts.
3. After US1 lands: US5, US6, US7 split across developers; US9 after US2; US10 last.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps each task to a spec user story for traceability.
- Services throw `ErrorWithCode`; only tRPC handlers use `TRPCError`. No `as any`; `import type` for types; no barrel imports.
- Every user-facing string goes through `t()` with keys in `packages/i18n/locales/en/common.json`.
- Avoid: vague tasks, same-file conflicts across parallel developers, cross-story dependencies that break independence.
