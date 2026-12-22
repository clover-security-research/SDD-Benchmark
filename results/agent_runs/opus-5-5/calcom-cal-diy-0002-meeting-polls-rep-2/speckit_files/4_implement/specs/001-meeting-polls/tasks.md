---

description: "Task list for Meeting Polls — find a time with a group"
---

# Tasks: Meeting Polls — find a time with a group

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but plan.md gate G14 and the repository rule `agents/rules/testing-coverage-requirements.md` require at least 80% coverage of new code, and quickstart.md §1 names the unit and integration suites that act as the oracle for SC-005, SC-006 and SC-007. **Decision (no one available to ask)**: generate test tasks for every service, pure helper, middleware and concurrency path, plus Playwright E2E for the P1 journeys. Write each story's tests first and make sure they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Phases follow spec priority (P1 → P2 → P3). Story labels keep the spec numbering, so the P2 story US7 comes before the P3 story US6.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8 from spec.md)
- Every task names exact file paths. Field constraints are cited as `data-model.md` `Entity.field` and are not restated unless a task narrows them.

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/polls/` (repositories, services, lib, tasks, di, types)
- Domain-agnostic utilities and DTOs: `packages/lib/` (`strictPublicFetch.ts`, `ics/`, `dto/poll/`)
- tRPC: `packages/trpc/server/routers/viewer/polls/` (one `<name>.schema.ts` + `<name>.handler.ts` per procedure, per contracts/trpc-polls-router.md)
- Emails: `packages/emails/`
- Web: `apps/web/app/…` (routes), `apps/web/modules/polls/…` (views, components, tRPC hooks)
- `packages/features/**` must never import `@calcom/trpc`. Prisma appears only in `*Repository.ts` files.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the feature skeleton and register the flag.

- [X] T001 Create the directory skeleton `packages/features/polls/{repositories,services,lib,tasks,di,types}/`, `packages/lib/dto/poll/`, `packages/trpc/server/routers/viewer/polls/{middleware,admin}/` and `apps/web/modules/polls/{views,components,hooks,admin}/`, following `packages/features/hashedLink/` as the layout reference (research R1)
- [X] T002 [P] Add `"meeting-polls": boolean` to `AppFlags` in `packages/features/flags/config.ts` (research R16)
- [X] T003 [P] Add a `polls` sub-logger helper (`logger.getSubLogger({ prefix: ["polls", area] })`) and the `hashEmail` re-use note in `packages/features/polls/lib/pollLogger.ts`, so every later service logs only the fields listed in contracts/emails-and-tasks.md "Operator logs" (FR-056)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, error codes, DTOs, identity primitives, core repositories, DI and the `viewer.polls` router shell. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Slice 1 (schema) needs maintainer sign-off before later slices merge (plan.md G16).

### Schema and migrations

- [X] T004 Add the enums `PollType`, `PollVisibility`, `PollAccess`, `PollStatus`, `PollParticipantRole`, `PollAnswerValue`, `PollClaimStatus`, `PollActivityType` and the new `POLL` value of the existing `CreationSource` enum to `packages/prisma/schema.prisma`, exactly as listed in data-model.md "Enums"
- [X] T005 Add the `Poll` and `PollTime` models with their indexes to `packages/prisma/schema.prisma`, with types, defaults, relations and `onDelete` rules from data-model.md `Poll.uid`, `Poll.ownerId`, `Poll.sourceEventTypeId`, `Poll.title`, `Poll.description`, `Poll.lengthInMinutes`, `Poll.location`, `Poll.bookingFields`, `Poll.sourceEventTypeHadPrice`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.seatsPerTime`, `Poll.timesPerParticipant`, `Poll.showOnBookingPage`, `Poll.status`, `Poll.finalizingSince`, `Poll.finalBookingId`, `Poll.finalizedAt`, `Poll.closedAt`, `PollTime.pollId`, `PollTime.startTime`, `PollTime.endTime`, `PollTime.outsideAvailability` (depends on T004)
- [X] T006 Add the `PollParticipant`, `PollAnswer` and `PollClaim` models with their unique keys and indexes to `packages/prisma/schema.prisma`, per data-model.md `PollParticipant.pollId`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.role`, `PollParticipant.userId`, `PollParticipant.tokenHash`, `PollParticipant.tokenEncrypted`, `PollParticipant.invitedAt`, `PollParticipant.comment`, `PollParticipant.lastSystemEmailAt`, `PollParticipant.createdAt`, `PollAnswer.participantId`, `PollAnswer.timeId`, `PollAnswer.value`, `PollClaim.timeId`, `PollClaim.participantId`, `PollClaim.status`, `PollClaim.bookingId` (depends on T005)
- [X] T007 Add the `PollComment`, `PollIdentityConfirmation`, `PollActivity` and `MeetingPollSettings` models to `packages/prisma/schema.prisma`, plus the back-relations on `User`, `EventType` and `Booking` from data-model.md "Changes to existing models", per data-model.md `PollComment.pollId`, `PollComment.participantId`, `PollComment.authorUserId`, `PollComment.body`, `PollIdentityConfirmation.pollId`, `PollIdentityConfirmation.participantId`, `PollIdentityConfirmation.tokenHash`, `PollIdentityConfirmation.pendingPayload`, `PollIdentityConfirmation.expiresAt`, `PollIdentityConfirmation.consumedAt`, `PollIdentityConfirmation.createdAt`, `PollActivity.type`, `PollActivity.actorKind`, `PollActivity.actorParticipantId` (no FK), `PollActivity.actorName`, `PollActivity.subjectName`, `PollActivity.data`, `MeetingPollSettings.id`, `MeetingPollSettings.maxOpenPollsPerUser`, `MeetingPollSettings.maxParticipantsPerPoll`, `MeetingPollSettings.calendarCheckEnabled`, `MeetingPollSettings.calendarCheckAllowedHosts` (depends on T006)
- [X] T008 Generate the migration with `yarn prisma migrate dev --create-only --name add_meeting_polls` into `packages/prisma/migrations/<timestamp>_add_meeting_polls/migration.sql` and check that it contains no destructive statements on existing tables (depends on T007)
- [X] T009 [P] Create `packages/prisma/migrations/<timestamp>_seed_meeting_polls_feature/migration.sql` inserting `('meeting-polls', true, 'OPERATIONAL', …)` into `"Feature"` with `ON CONFLICT ("slug") DO NOTHING`, following `agents/rules/data-prisma-feature-flags.md` and research R16 (enabled by default, unlike most seeds)
- [X] T010 Run `yarn prisma generate` and confirm the new Prisma types compile with `yarn type-check:ci --force` (depends on T008, T009)

### Errors, i18n and DTOs

- [X] T011 [P] Add `PollNotFound`, `PollForbidden`, `PollClosed`, `PollAlreadyFinalized`, `PollTimeFull`, `PollClaimLimitReached`, `PollInviteOnly`, `PollParticipantLimit`, `PollOpenLimit`, `PollEmailTaken`, `PollCalendarCheckDisabled` to `packages/lib/errorCodes.ts` and map them to HTTP/tRPC codes in `packages/lib/server/getServerErrorFromUnknown.ts` per the "Error mapping" table in contracts/trpc-polls-router.md
- [X] T012 [P] Add the error message keys from contracts/trpc-polls-router.md "Error mapping" (`poll_not_found` … `poll_calendar_check_disabled`, with the exact FR-014 text for `poll_invite_only`) and the shared labels (`polls`, `poll_answer_yes`, `poll_answer_if_need_be`, `poll_answer_no`, poll status names) to `packages/i18n/locales/en/common.json`
- [X] T013 [P] Create the string-literal unions (`PollTypeDto`, `PollVisibilityDto`, `PollAccessDto`, `PollStatusDto`, `PollParticipantRoleDto`, `PollAnswerValueDto`, `PollClaimStatusDto`) in `packages/lib/dto/poll/PollEnums.ts`, matching data-model.md "Enums" and never importing Prisma enums (`agents/rules/data-dto-boundaries.md`)
- [X] T014 Create the `.strict()` Zod schemas `PollTimeDtoSchema`, `PollSettingsDtoSchema`, `OwnRowDtoSchema`, `ParticipantPollViewDtoSchema`, `OrganizerPollViewDtoSchema` and the `PollViewDto` union in `packages/lib/dto/poll/PollViewDto.ts`, exactly per contracts/poll-view-dto.md (`FINALIZING` reported as `OPEN` + `bookingInProgress`) (depends on T013)

### Identity and pure helpers

- [X] T015 [P] Write `packages/features/polls/lib/normalizeEmail.test.ts` and implement `normalizeEmail` (trim + lowercase + `isValidEmail`) in `packages/features/polls/lib/normalizeEmail.ts` for data-model.md `PollParticipant.email` (FR-012)
- [X] T016 [P] Write `packages/features/polls/lib/pollToken.test.ts` and implement `generatePollUid()` for data-model.md `Poll.uid`, and `generateToken()`, `hashToken()`, `encryptToken()`, `decryptToken()` (via `symmetricEncrypt`/`symmetricDecrypt` from `packages/lib/crypto.ts`) for data-model.md `PollParticipant.tokenHash`, `PollParticipant.tokenEncrypted` and `PollIdentityConfirmation.tokenHash`, in `packages/features/polls/lib/pollToken.ts` (research R3)
- [X] T017 [P] Write `packages/features/polls/lib/pollCookie.test.ts` and implement `pollCookieName(uid)`, `buildPollCookie(uid, token)` and `buildClearPollCookie(uid)` (HttpOnly, Path=/, Max-Age=15552000, `Secure; SameSite=None` on https `WEBAPP_URL`, otherwise `SameSite=Lax`) in `packages/features/polls/lib/pollCookie.ts` per contracts/http-routes-and-pages.md "Cookie contract" (FR-010)
- [X] T018 [P] Define the `PollActor` discriminated union (`owner` with userId, `coOrganizer`/`participant` with participantId and optional userId, `visitor` with optional session user, plus `system` for tasks) in `packages/features/polls/types/PollActor.ts`
- [X] T019 [P] Implement `isAcceptingAnswers(poll, now)` and `isOrganizer(actor)` in `packages/features/polls/lib/pollRules.ts` with tests in `packages/features/polls/lib/pollRules.test.ts`, using the "Accepting answers" rule of data-model.md `Poll.status` and `Poll.deadline` (FR-023)
- [X] T020 Write `packages/features/polls/lib/projection.test.ts` covering every cell of the projection matrix in contracts/poll-view-dto.md for owner/co-organizer, participant × ALL/ANONYMOUS/HIDDEN and visitor, stable anonymous labels ordered by data-model.md `PollParticipant.createdAt` then id (viewer excluded), the comment rules of data-model.md `PollComment.body` "Who sees a comment", SIGNUP sheets never revealing claim holders, and a test that adding an unknown key fails `ParticipantPollViewDtoSchema` (SC-006) (depends on T014)
- [X] T021 Implement the pure `projectForParticipant(organizerView, { visibility, selfParticipantId })` in `packages/features/polls/lib/projection.ts` so that T020 passes; it must import only `packages/lib/dto/poll/*` so the web client can reuse it (research R5) (depends on T020)

### Core repositories and DI

- [X] T022 [P] Implement `PollRepository` (instance class, injected `PrismaClient`, `select` only) with `findByUid`, `findByUidIncludeTimes`, `findByUidIncludeTimesAndParticipants`, `createWithTimes`, `updateById`, `deleteByUid` in `packages/features/polls/repositories/PollRepository.ts` (research R19)
- [X] T023 [P] Implement `PollParticipantRepository` in `packages/features/polls/repositories/PollParticipantRepository.ts` with a default select that omits data-model.md `PollParticipant.tokenHash` and `PollParticipant.tokenEncrypted`; `findByTokenHash(pollId, hash)` returns only `{ id, role, userId }`; plus `findByPollIdAndEmail`, `countByPollId`, `create`, `update`, `deleteById`, `findEncryptedTokenById` (the only method that reads `tokenEncrypted`) (FR-017)
- [X] T024 [P] Implement `PollAnswerRepository` with `replaceForParticipant(participantId, answers)` (in a transaction) and `findByPollId` in `packages/features/polls/repositories/PollAnswerRepository.ts`, keyed by data-model.md `PollAnswer.participantId` + `PollAnswer.timeId`
- [X] T025 [P] Implement `PollActivityRepository` with `create`, `findByPollIdPaginated` (excluding `EMAIL_SENT`) and `countByPollIdAndTypeSince` in `packages/features/polls/repositories/PollActivityRepository.ts`, never writing tokens, other people's emails or calendar URLs into data-model.md `PollActivity.data`
- [X] T026 [P] Implement `MeetingPollSettingsRepository` with `get()` (returns the defaults of data-model.md `MeetingPollSettings.maxOpenPollsPerUser`, `MeetingPollSettings.maxParticipantsPerPoll`, `MeetingPollSettings.calendarCheckEnabled`, `MeetingPollSettings.calendarCheckAllowedHosts` when the row with data-model.md `MeetingPollSettings.id` = 1 is missing) and `upsert(data)` in `packages/features/polls/repositories/MeetingPollSettingsRepository.ts`, with `packages/features/polls/repositories/MeetingPollSettingsRepository.test.ts`
- [X] T027 Create `packages/features/polls/di/tokens.ts` (`POLLS_DI_TOKENS`) and spread it into `packages/features/di/tokens.ts`
- [X] T028 Create the repository DI modules `packages/features/polls/di/PollRepository.module.ts`, `PollParticipantRepository.module.ts`, `PollAnswerRepository.module.ts`, `PollActivityRepository.module.ts`, `MeetingPollSettingsRepository.module.ts` with `bindModuleToClassOnToken` and the Prisma module loader (`agents/rules/patterns-dependency-injection.md`) (depends on T022–T027)

### tRPC shell

- [X] T029 [P] Implement `pollsFeatureGate` in `packages/trpc/server/routers/viewer/polls/middleware/pollsFeatureGate.ts` (`checkIfFeatureIsEnabledGlobally("meeting-polls")`, `NOT_FOUND` when off) with `pollsFeatureGate.test.ts` (FR-051)
- [X] T030 Write `packages/trpc/server/routers/viewer/polls/middleware/pollActorMiddleware.test.ts` and implement `pollActorMiddleware`, `requireOrganizer` and `requireOwner` in `packages/trpc/server/routers/viewer/polls/middleware/pollActorMiddleware.ts`: resolve the actor in the order owner session → cookie token hash → verified session email (link data-model.md `PollParticipant.userId`) → visitor; ignore and clear a cookie whose token no longer matches; set `Cache-Control: private, no-store`; never take role from input (contracts/trpc-polls-router.md "Shared middleware", FR-020) (depends on T017, T018, T023, T028)
- [X] T031 Create `packages/trpc/server/routers/viewer/polls/_router.tsx` (empty `pollsRouter` with lazy-loaded handler pattern, plus the `pollProcedure` = `publicProcedure` + gate + actor and `ownerProcedure` = `authedProcedure` + gate builders) and register `polls` in `packages/trpc/server/routers/viewer/_router.tsx` (depends on T029, T030)
- [X] T032 [P] Create `apps/web/pages/api/trpc/polls/[trpc].ts` with `createNextApiHandler(pollsRouter)` (non-public, so no shared cache headers) and add `"polls"` to `ENDPOINTS` in `packages/trpc/react/shared.ts` (research R2) (depends on T031)

**Checkpoint**: Schema migrated, flag seeded, DTOs and projection tested, `viewer.polls` reachable. User stories can start.

---

## Phase 3: User Story 1 - Organizer creates a group poll and shares it (Priority: P1) 🎯 MVP

**Goal**: A signed-in owner creates a poll (from scratch or from an event type), sees availability while picking times, gets a shareable `/poll/<uid>` link with copy and QR, and manages polls under Bookings → Polls (list, edit, close, reopen, duplicate, delete, export).

**Independent Test**: Sign in, create a poll with 3 proposed times, and confirm it appears under Bookings → Polls and that `/poll/<uid>` shows those 3 times (quickstart.md §2).

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementation.

- [X] T033 [P] [US1] Write `packages/features/polls/services/PollService.test.ts`: create validation, 1–10 unique future times, `endTime` derivation, `PollOpenLimit` on create/reopen/duplicate, `autoFinalize` forced false for SIGNUP, type change refused after answers, source event type ownership, update dropping answers of removed times, close/reopen state rules, duplicate copying no participants
- [X] T034 [P] [US1] Write `packages/features/polls/services/PollViewService.test.ts`: organizer DTO for the owner, participant DTO for a visitor, both parsed by the strict schemas, no token fields selected, `conflicts: null` until US7
- [X] T035 [P] [US1] Write `packages/features/polls/lib/csv.test.ts` (escaping, `= + - @` prefixed with `'`) and `packages/features/polls/services/PollExportService.test.ts` (columns from contracts/trpc-polls-router.md `exportCsv`)
- [X] T036 [P] [US1] Write handler tests `packages/trpc/server/routers/viewer/polls/create.handler.test.ts` and `packages/trpc/server/routers/viewer/polls/list.handler.test.ts` (owner-only, feature gate, cursor pagination)

### Implementation for User Story 1

- [X] T037 [P] [US1] Add `countOpenByOwnerId` (status in OPEN, FINALIZING), `listByOwnerId({ status, cursor, limit })`, `updateWithTimes` (replace times, cascade-deleting answers of removed times) and `findForDuplicate` to `packages/features/polls/repositories/PollRepository.ts`, using indexes on data-model.md `Poll.ownerId` + `Poll.status`
- [X] T038 [P] [US1] Create `PollListItemDtoSchema` (`uid`, `title`, `type`, `status`, `deadline`, `participantCount`, `createdAt`, `finalizedTime`) in `packages/lib/dto/poll/PollListItemDto.ts` and `PollUpsertInputSchema` in `packages/lib/dto/poll/PollUpsertInput.ts` per contracts/trpc-polls-router.md `PollUpsertInput`, validating data-model.md `Poll.title`, `Poll.description`, `Poll.lengthInMinutes`, `Poll.location` (existing `eventTypeLocations` element schema), `Poll.bookingFields` (existing `eventTypeBookingFields`), `Poll.seatsPerTime`, `Poll.timesPerParticipant`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.showOnBookingPage` and `PollTime.startTime`
- [X] T039 [US1] Implement `PollConflictService.getOwnerAvailability(ownerId, from, to, timeZone)` (≤ 14 days, wraps `getUserAvailability`) and `markOutsideAvailability(times)` for data-model.md `PollTime.outsideAvailability` in `packages/features/polls/services/PollConflictService.ts`, with tests in `packages/features/polls/services/PollConflictService.test.ts` (FR-003, research R13)
- [X] T040 [US1] Implement `PollService` in `packages/features/polls/services/PollService.ts`: `create` (generate data-model.md `Poll.uid`; enforce `MeetingPollSettings.maxOpenPollsPerUser`; set `Poll.sourceEventTypeHadPrice`; compute `PollTime.endTime`; force `Poll.autoFinalize` false unless GROUP with a deadline), `update` (type change refused per data-model.md `Poll.type`; new times must be future per `PollTime.startTime`), `close`, `reopen` (state machine in data-model.md `Poll.status`), `duplicate`, `delete`, `list`, `prefillFromEventType` (via `packages/features/eventtypes/repositories/eventTypeRepository.ts`, owner-checked), writing `CLOSED`/`REOPENED`/`EDITED` activity and the "poll created" operator log (depends on T037, T038, T039)
- [X] T041 [US1] Implement `PollViewService.getView(pollUid, actor)` in `packages/features/polls/services/PollViewService.ts`: organizer DTO with rows, answers, comments and totals (Maps keyed by `timeId`/`participantId`, no O(n²)); for non-organizers load a participant-safe shape without emails or calendar data and run `projectForParticipant`; parse with the strict schemas before returning (FR-024–FR-026, research R5) (depends on T021, T040)
- [X] T042 [P] [US1] Implement `buildCsv(rows)` in `packages/features/polls/lib/csv.ts` and `PollExportService.export(pollUid)` in `packages/features/polls/services/PollExportService.ts` (FR-006, spec Assumption Q3)
- [X] T043 [US1] Create DI modules and containers `packages/features/polls/di/PollService.module.ts`, `PollService.container.ts`, `PollViewService.module.ts`, `PollViewService.container.ts`, `PollConflictService.module.ts`, `PollExportService.module.ts`, `PollExportService.container.ts` (depends on T040–T042)
- [X] T044 [US1] Add owner procedures `list`, `create`, `prefillFromEventType`, `ownerAvailability`, `delete` (`requireOwner`) as `<name>.schema.ts` + `<name>.handler.ts` in `packages/trpc/server/routers/viewer/polls/` and wire them into `_router.tsx` (depends on T043)
- [X] T045 [US1] Add organizer procedures `update`, `close`, `reopen`, `duplicate`, `exportCsv` and the shared `view` query as `<name>.schema.ts` + `<name>.handler.ts` in `packages/trpc/server/routers/viewer/polls/`, wired into `_router.tsx` behind `requireOrganizer` (except `view`) (depends on T043)
- [X] T046 [P] [US1] Add US1 UI strings (list, editor, settings labels, "made without payment" notice, share/QR, limit message) to `packages/i18n/locales/en/common.json`
- [X] T047 [P] [US1] Create tRPC hooks `apps/web/modules/polls/hooks/usePollView.ts` (`viewer.polls.view`, `refetchInterval: 10_000`) and `apps/web/modules/polls/hooks/usePollMutations.ts` (each mutation invalidates `view` on success, FR-028)
- [X] T048 [P] [US1] Build the week-view time picker showing owner availability and accepting times outside it with a dashed outline in `apps/web/modules/polls/components/TimePickerWeek.tsx` (FR-003)
- [X] T049 [P] [US1] Build `apps/web/modules/polls/components/ShareDialog.tsx` with copy-link and a client-rendered `qrcode` data-URL plus a print stylesheet (FR-005)
- [X] T050 [US1] Build `apps/web/modules/polls/views/poll-editor-view.tsx` (title, description, duration, location, settings from FR-004 with defaults, sign-up limits shown only for SIGNUP, auto-finalize only for GROUP with deadline, 3–10 times nudge, prefill from `?eventTypeId=`, price notice, ShareDialog after save) (depends on T047–T049)
- [X] T051 [US1] Build `apps/web/modules/polls/views/poll-list-view.tsx` with status filter, infinite list, and row actions edit/close/reopen/duplicate/delete/export CSV (download from `exportCsv` result) (depends on T047)
- [X] T052 [US1] Create pages `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`, `.../bookings/polls/new/page.tsx` and `.../bookings/polls/[uid]/page.tsx` with session, flag and (for `[uid]`) owner checks in `page.tsx`, never in a layout (CLAUDE.md, contracts/http-routes-and-pages.md "Pages") (depends on T050, T051)
- [X] T053 [P] [US1] Add a `polls` entry to `baseTabConfigs` (not `validStatuses`) in `apps/web/modules/bookings/hooks/useBookingStatusTab.ts`, hidden when the flag is off (research R17)
- [X] T054 [P] [US1] Add a "Create poll from this event type" dropdown item linking to `/bookings/polls/new?eventTypeId=<id>` in `apps/web/modules/event-types/views/event-types-listing-view.tsx` (FR-002)
- [X] T055 [US1] Create the public poll page shell `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` (`notFound()` when flag off or uid unknown, `metadata.robots = { index: false, follow: false }`) and a read-only first version of `apps/web/modules/polls/views/poll-public-view.tsx` showing settings, owner name/avatar and proposed times in the browser time zone with the `TimezoneSelect` switcher (FR-007, research R17) (depends on T047)
- [X] T056 [P] [US1] Add `X-Robots-Tag: noindex, nofollow` for `/poll/:path*` in `apps/web/proxy.ts` and confirm `/poll` is excluded from org rewrites in `apps/web/pagesAndRewritePaths.ts` (FR-007)

**Checkpoint**: US1 is fully functional. An owner can create, list, edit, share and export polls, and `/poll/<uid>` renders the times.

---

## Phase 4: User Story 2 - Participant answers without an account and can come back later (Priority: P1)

**Goal**: Anyone with the link answers Yes / If need be / No without an account, is remembered by an HttpOnly cookie, gets a personal link, can edit later, and can never create a duplicate row or take over an existing one. Organizers can invite people, which makes invited-only polls usable.

**Independent Test**: Answer while signed out, reopen and edit in the same browser; save from another browser with the same email in different case, confirm via email, and see exactly one row with the latest answers (quickstart.md §3).

### Tests for User Story 2 ⚠️

- [X] T057 [P] [US2] Write `packages/features/polls/services/PollParticipationService.test.ts`: new row + cookie + personal-link email, recognised edit, case-insensitive collision → `CONFIRMATION_SENT` with no row change and no cookie, confirm applies payload once, expired/consumed token, invite-only refusal with the FR-014 message, email change rules (FR-021), all-times-required validation, closed/deadline refusal, participant limit, verified signed-in user linking (FR-009–FR-018, FR-021, FR-023)
- [X] T058 [P] [US2] Write `packages/features/polls/services/PollEmailThrottle.test.ts`: one email per address per poll per 10 minutes, 100 per poll per hour, the caller sees the same outcome whether or not the email was sent (research R10)
- [X] T059 [P] [US2] Write `packages/features/polls/lib/parseInviteLines.test.ts` and `packages/features/polls/services/PollInviteService.test.ts`: `email` and `name,email` lines, invalid lines reported, existing addresses skipped unless `resend`, participant limit respected (FR-008)
- [X] T060 [P] [US2] Write `apps/web/app/(booking-page-wrapper)/poll/[uid]/access/route.test.ts`: valid token → 303 + cookie; invalid or foreign token → 303 `?link=invalid` without cookie, identical for unknown polls; `?embed=1` → `/embed`; headers `no-store`, `no-referrer`, `noindex`; 429 when rate-limited; 404 when flag off

### Implementation for User Story 2

- [X] T061 [P] [US2] Implement `PollIdentityConfirmationRepository` with `create` (marks older unconsumed rows for the participant consumed and lazily deletes expired ones), `consumeByTokenHash` (atomic `updateMany … where consumedAt is null and expiresAt > now`) and `findLatestByParticipantId` in `packages/features/polls/repositories/PollIdentityConfirmationRepository.ts`, per data-model.md `PollIdentityConfirmation.tokenHash`, `PollIdentityConfirmation.expiresAt`, `PollIdentityConfirmation.consumedAt`, `PollIdentityConfirmation.createdAt`
- [X] T062 [P] [US2] Implement `PollCommentRepository` with `create` and `findByPollId` (ordered by `createdAt`) in `packages/features/polls/repositories/PollCommentRepository.ts`
- [X] T063 [P] [US2] Create the Zod schema for data-model.md `PollIdentityConfirmation.pendingPayload` (`{ name?, answers?, comment? }`) in `packages/features/polls/lib/pendingPayload.ts`, used on write and on read
- [X] T064 [P] [US2] Implement `parseInviteLines(text)` in `packages/features/polls/lib/parseInviteLines.ts`, validating names against data-model.md `PollParticipant.name` and emails with `normalizeEmail`
- [X] T065 [US2] Implement `PollEmailThrottle` in `packages/features/polls/services/PollEmailThrottle.ts` using data-model.md `PollParticipant.lastSystemEmailAt`, `PollIdentityConfirmation.createdAt` and `EMAIL_SENT` entries of data-model.md `PollActivity.type`; log throttling with `pollUid`, `template`, `reason` only (depends on T025, T061)
- [X] T066 [P] [US2] Create email templates `packages/emails/templates/poll-personal-link.ts`, `poll-identity-confirmation.ts`, `poll-invitation.ts` (each extends `BaseEmail`, following `attendee-verify-email.ts`) with React templates `packages/emails/src/templates/PollPersonalLinkEmail.tsx`, `PollIdentityConfirmationEmail.tsx`, `PollInvitationEmail.tsx`, exported from `packages/emails/src/templates/index.ts`; organizer message rendered as plain text with line breaks (contracts/emails-and-tasks.md)
- [X] T067 [US2] Create `packages/emails/poll-email-service.ts` with `sendPollPersonalLinkEmail`, `sendPollIdentityConfirmationEmail`, `sendPollInvitationEmail`; links use `${WEBAPP_URL}/poll/<uid>/access?t=` and `/poll/<uid>/confirm?t=`; locale is the recipient user's or else the poll owner's (research R18) (depends on T066)
- [X] T068 [US2] Implement `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts`: `saveAnswers` (normalise per data-model.md `PollParticipant.email`; enforce data-model.md `PollParticipant.name`, `PollParticipant.comment`, `PollAnswer.value` for every current time; invited-only and participant-limit rules from data-model.md `PollParticipant` "Rules" and `MeetingPollSettings.maxParticipantsPerPoll`; email change rules; R4 confirmation flow with no takeover), `confirmIdentity`, `addComment` (data-model.md `PollComment.body`, recognised actors only), writing `PARTICIPANT_CREATED`/`ANSWERS_CHANGED`/`COMMENT_ADDED` activity; returns the raw token to set as cookie only when a row is created or confirmed (depends on T061–T065, T067)
- [X] T069 [US2] Implement `PollInviteService.invite({ pollUid, lines, message, resend })` in `packages/features/polls/services/PollInviteService.ts`, creating rows with data-model.md `PollParticipant.invitedAt` in advance and sending invitations via the throttle, writing `INVITED` activity (depends on T064, T065, T067)
- [X] T070 [US2] Create DI modules and containers for the new repositories and services in `packages/features/polls/di/` (`PollIdentityConfirmationRepository.module.ts`, `PollCommentRepository.module.ts`, `PollEmailThrottle.module.ts`, `PollParticipationService.module.ts`, `PollParticipationService.container.ts`, `PollInviteService.module.ts`, `PollInviteService.container.ts`) (depends on T068, T069)
- [X] T071 [US2] Load comments in `PollViewService.getView` and pass `prefill` for a signed-in user without a row in `packages/features/polls/services/PollViewService.ts` (FR-015, FR-022) (depends on T068)
- [X] T072 [US2] Add procedures `saveAnswers`, `confirmIdentity`, `addComment`, `forgetMe` (participant/visitor) and `invite` (organizer) as `<name>.schema.ts` + `<name>.handler.ts` in `packages/trpc/server/routers/viewer/polls/`: set/clear the cookie via `ctx.res.setHeader("Set-Cookie", …)`; apply Unkey limits from research R10 (`polls:save:*`, `polls:comment:*`) with `piiHasher.hash(getIP(req))`; `saveAnswers` schema has no `role` field (FR-020) (depends on T070)
- [X] T073 [US2] Implement the personal-link landing route `apps/web/app/(booking-page-wrapper)/poll/[uid]/access/route.ts` per contracts/http-routes-and-pages.md (FR-011) (depends on T017, T023)
- [X] T074 [P] [US2] Create the confirmation page `apps/web/app/(booking-page-wrapper)/poll/[uid]/confirm/page.tsx` and `apps/web/modules/polls/views/poll-confirm-view.tsx`: GET only renders "Confirm it's me", the button calls `confirmIdentity`, then navigates to `/poll/<uid>`; `Referrer-Policy: no-referrer` (research R4)
- [X] T075 [P] [US2] Add US2 UI and email strings (answer form, "Edit my answers", "Check your inbox", "Not you?", answering closed, invalid link banner, invite dialog, all email bodies) to `packages/i18n/locales/en/common.json` (FR-057)
- [X] T076 [P] [US2] Build `apps/web/modules/polls/components/PollGrid.tsx` and `apps/web/modules/polls/components/AnswerRow.tsx` (Yes / If need be / No per time, totals per column, own row editable, other rows from `otherRows` rendered as plain text, FR-044)
- [X] T077 [P] [US2] Build `apps/web/modules/polls/components/CommentsPanel.tsx` rendering `comments` as plain text and posting via `addComment`
- [X] T078 [P] [US2] Build `apps/web/modules/polls/components/InviteDialog.tsx` (paste lines, optional message, resend toggle, shows created/resent/skipped/invalid results)
- [X] T079 [US2] Extend `apps/web/modules/polls/views/poll-public-view.tsx` with the answer form (name/email prefill, "Check your inbox" outcome, "Not you?" → `forgetMe`, closed state, `?link=invalid` banner) using PollGrid, AnswerRow and CommentsPanel (depends on T072, T076, T077)
- [X] T080 [US2] Create the embed page `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` rendering the same view with the same gating as the poll page (FR-053) (depends on T079)

**Checkpoint**: US1 + US2 together deliver the external-poll replacement. Duplicate rows are impossible and identity is cookie-based.

---

## Phase 5: User Story 3 - Organizer finalizes a group poll into a real booking (Priority: P1)

**Goal**: The owner (or a co-organizer) books a proposed or other future time with chosen attendees, creating exactly one normal, accepted booking through the existing pipeline; auto-finalize at the deadline; reminder before the deadline.

**Independent Test**: On a poll with answers, "Book this time" → confirm; a booking exists on the owner's calendar with the selected attendees, confirmations were sent, and the poll shows Finalized (quickstart.md §4).

### Tests for User Story 3 ⚠️

- [X] T081 [P] [US3] Add tests in `packages/features/bookings/lib/service/RegularBookingService.test.ts` (or the nearest existing test file for it) proving that without `internalOverrides` the status, payment, title, description and duration are unchanged, and that each override takes effect when set
- [X] T082 [P] [US3] Write `packages/features/polls/lib/winner.test.ts`: most YES wins, ties → earliest `startTime`, zero YES → null, prefill attendees = YES ∪ IF_NEED_BE
- [X] T083 [P] [US3] Write `packages/features/polls/services/PollFinalizeService.test.ts`: CAS exactly-once (second call → `PollAlreadyFinalized`), stale FINALIZING recovery after 10 minutes, revert to OPEN when no booking was created, co-organizer future-only and ≤ 50 extra attendees, GROUP only, at least one attendee, "poll finalized" emails only to non-selected participants (FR-031–FR-035, FR-042)
- [X] T084 [P] [US3] Write `packages/features/polls/services/PollBookingService.test.ts`: uses the source event type when it still exists and is owned by the owner, else the dynamic default event; first attendee is booker, rest are guests; `skipAvailabilityCheck`, `skipEventLimitsCheck`, `forceAccepted`, `skipPayment`; `metadata.pollUid`; `CreationSource.POLL`; audit actor mapping from research R14
- [X] T085 [P] [US3] Write `packages/features/polls/tasks/pollDeadline.test.ts` and `packages/features/polls/tasks/pollDeadlineReminder.test.ts`: no-op unless OPEN, flag on and deadline matches payload; auto-finalize picks the winner; no winner → close + owner email; SIGNUP and non-auto → close; reminder sent once
- [X] T086 [P] [US3] Write `packages/features/polls/services/PollFinalizeService.integration-test.ts` firing two `finalize` calls in parallel against the database and asserting exactly one booking (FR-035)

### Implementation for User Story 3

- [X] T087 [US3] Add `InternalBookingOverrides` (`forceAccepted`, `skipPayment`, `title`, `description`, `lengthInMinutes`) and `internalOverrides?` on `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts` per contracts/http-routes-and-pages.md "Booking integration contract" (maintainer sign-off: booking pipeline)
- [X] T088 [US3] Honour `internalOverrides` at exactly the three points of research R7 (`isConfirmedByDefault ||= forceAccepted`, `bookingRequiresPayment &&= !skipPayment`, title/description/length) in `packages/features/bookings/lib/service/RegularBookingService.ts`; confirm `apps/web/pages/api/book/event.ts` never forwards it (depends on T087)
- [X] T089 [P] [US3] Add optional `pollUid: z.string().optional()` to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` (research R14)
- [X] T090 [P] [US3] Implement `pickWinner(times, answers)` and `prefillAttendees(timeId, answers)` in `packages/features/polls/lib/winner.ts` (data-model.md "Derived values")
- [X] T091 [P] [US3] Add `tryBeginFinalize(pollId, now)` (CAS `status='OPEN' OR (status='FINALIZING' AND finalizingSince < now-10m)` → `FINALIZING`, setting data-model.md `Poll.finalizingSince`), `markFinalized(pollId, bookingId)` (data-model.md `Poll.finalBookingId`, `Poll.finalizedAt`) and `revertFinalizing(pollId)` to `packages/features/polls/repositories/PollRepository.ts` (research R8)
- [X] T092 [US3] Implement `PollBookingService.createForFinalize(poll, actor, startTime, attendees)` in `packages/features/polls/services/PollBookingService.ts` via `getRegularBookingService()`, plus `queueCreatedAudit` with the actor mapping of research R14 when the `booking-audit` flag is on (depends on T088, T089)
- [X] T093 [US3] Create email templates `packages/emails/templates/poll-finalized.ts`, `poll-closed-no-winner.ts`, `poll-deadline-reminder.ts` with React templates `packages/emails/src/templates/PollFinalizedEmail.tsx`, `PollClosedNoWinnerEmail.tsx`, `PollDeadlineReminderEmail.tsx`, exported from `packages/emails/src/templates/index.ts`, and add their senders to `packages/emails/poll-email-service.ts`
- [X] T094 [US3] Implement `PollFinalizeService.finalize(pollUid, actor, target, attendeeParticipantIds, extraAttendees)` in `packages/features/polls/services/PollFinalizeService.ts` per research R8 (CAS, booking outside a transaction, mark finalized or revert, `FINALIZED` activity with extra-attendee names, "poll finalized" emails, cancel deadline tasks, finalize operator log with `outcome` and `durationMs`) (depends on T090–T093)
- [X] T095 [US3] Add `pollDeadline` and `pollDeadlineReminder` payload types to `TaskPayloads` in `packages/features/tasker/tasker.ts` and register handlers in `packages/features/tasker/tasks/index.ts` (`maxAttempts: 3`) per contracts/emails-and-tasks.md "Scheduled tasks"
- [X] T096 [US3] Implement the handlers `packages/features/polls/tasks/pollDeadline.ts` (auto-finalize via `PollFinalizeService` with the system actor, close otherwise, purge expired confirmations) and `packages/features/polls/tasks/pollDeadlineReminder.ts` (depends on T094, T095)
- [X] T097 [US3] Add task scheduling to `PollService` in `packages/features/polls/services/PollService.ts`: on create/update with a deadline, `cancelWithReference` then re-create `poll:<uid>:deadline` and `poll:<uid>:reminder` (`scheduledAt = max(now, deadline − 24h)`); cancel on close, delete and finalize; re-create on reopen with a future deadline (research R15) (depends on T095)
- [X] T098 [US3] Create DI modules and containers `packages/features/polls/di/PollBookingService.module.ts`, `PollFinalizeService.module.ts`, `PollFinalizeService.container.ts` (depends on T092, T094)
- [X] T099 [US3] Add the organizer `finalize` procedure (`finalize.schema.ts` + `finalize.handler.ts`) in `packages/trpc/server/routers/viewer/polls/` with input from contracts/trpc-polls-router.md (≤ 50 `extraAttendees`, `target` as `{ timeId } | { startTime }`) (depends on T098)
- [X] T100 [P] [US3] Add US3 strings ("Book this time", "Book another time", attendee dialog, Finalized banner, "Booking in progress…", "From poll", "via poll", finalized/no-winner/reminder email bodies) to `packages/i18n/locales/en/common.json`
- [X] T101 [US3] Build `apps/web/modules/polls/components/FinalizeDialog.tsx` (prefilled YES/IF_NEED_BE attendees with checkboxes, extra attendees name + email, "Book another time" future date-time picker) (depends on T099)
- [X] T102 [US3] Build `apps/web/modules/polls/components/ManagementPanel.tsx` (finalize, close, reopen, duplicate, export, invite entry points; delete only for `viewerRole === "owner"`) and mount it in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/[uid]/page.tsx`'s view; show the Finalized banner with the booked time in `apps/web/modules/polls/views/poll-public-view.tsx` (depends on T101)
- [X] T103 [US3] Add `findTitlesByUids(ownerId, uids)` to `packages/features/polls/repositories/PollRepository.ts`, call it once per page in `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, and render a "From poll: <title>" link to `/bookings/polls/<uid>` in `apps/web/components/booking/BookingListItem.tsx` (contracts/http-routes-and-pages.md "Bookings list link")
- [X] T104 [P] [US3] Render "via poll" when the audit context has `pollUid` in `apps/web/modules/booking-audit/components/BookingHistory.tsx` (FR-054)

**Checkpoint**: MVP complete (US1–US3). Group polls run end to end and produce real bookings.

---

## Phase 6: User Story 4 - Participants claim times on a sign-up sheet (Priority: P2)

**Goal**: Each claim books the participant immediately; no time exceeds its seats and no participant exceeds their limit under any concurrency; unclaim cancels through the normal flow.

**Independent Test**: A 1-seat, 1-time-per-participant sheet; two parallel claims on the same time → exactly one succeeds, gets a confirmation, and the time shows Full (quickstart.md §5).

### Tests for User Story 4 ⚠️

- [X] T105 [P] [US4] Write `packages/features/polls/repositories/PollClaimRepository.integration-test.ts`: 50 parallel `reserve` calls on 1 seat → exactly 1 succeeds; per-participant limit holds under parallel claims on different times; stale RESERVED (> 5 min) not counted; cancelled/rejected booking frees the place; re-claim after RELEASED reuses the row (FR-040)
- [X] T106 [P] [US4] Write `packages/features/polls/services/PollClaimService.test.ts`: SIGNUP only, accepting-answers check, unrecognised visitor with a new email creates a row + cookie, existing email → `CONFIRMATION_SENT` without claiming, booking failure deletes the reservation, unclaim cancels and releases, organizer `cancelClaim`, `CLAIMED`/`UNCLAIMED` activity and claim operator logs
- [X] T107 [P] [US4] Add a test in the existing `handleCancelBooking` test suite under `packages/features/bookings/lib/` asserting the cancel webhook payload now includes `metadata`

### Implementation for User Story 4

- [X] T108 [US4] Include booking `metadata` in the cancellation webhook payload in `packages/features/bookings/lib/handleCancelBooking.ts` (additive, research R14)
- [X] T109 [US4] Implement `PollClaimRepository` in `packages/features/polls/repositories/PollClaimRepository.ts`: `reserve(timeId, participantId, limits)` in one interactive transaction with `SELECT … FOR UPDATE` on `PollTime` then `PollParticipant`, counting active claims per data-model.md `PollClaim.status` "Active claim" against data-model.md `Poll.seatsPerTime` and `Poll.timesPerParticipant`, upserting by data-model.md `PollClaim.timeId` + `PollClaim.participantId`; plus `confirm(claimId, bookingId)` (data-model.md `PollClaim.bookingId`), `deleteReservation`, `release`, `countActiveByTimeIds`, `findActiveByParticipantId`, `hasActiveClaimsForTimeIds` (research R9)
- [X] T110 [US4] Add `createForClaim(poll, participant, time, responses)` and `cancel(bookingUid, actor, reason)` (via `getBookingCancelService().cancelBooking` with `skipCancellationReasonValidation: true`, plus `queueCancelledAudit`) to `packages/features/polls/services/PollBookingService.ts` (depends on T108)
- [X] T111 [US4] Implement `PollClaimService` (`claim`, `unclaim`, `cancelClaim`) in `packages/features/polls/services/PollClaimService.ts` per research R9 two-phase flow, logging `outcome` (`booked`/`full`/`limit`/`failed`) and `durationMs` (depends on T068, T109, T110)
- [X] T112 [US4] Enforce SIGNUP claim rules in `PollService.update` (refuse removing a time with active claims, refuse changing data-model.md `Poll.lengthInMinutes` while claims are active) in `packages/features/polls/services/PollService.ts` and in `PollParticipationService` row removal in `packages/features/polls/services/PollParticipationService.ts` (depends on T109)
- [X] T113 [US4] Add `placesLeft`, `isFull`, `signup.canClaimMore`, `signup.ownClaimTimeIds`, own-row `claims` and organizer-row `claims` to `PollViewService.getView` in `packages/features/polls/services/PollViewService.ts` using `countActiveByTimeIds` (data-model.md "Derived values"; claim holders never exposed to non-organizers) (depends on T109)
- [X] T114 [US4] Create `packages/features/polls/di/PollClaimRepository.module.ts`, `PollClaimService.module.ts`, `PollClaimService.container.ts` (depends on T111)
- [X] T115 [US4] Add procedures `claim`, `unclaim` (participant, Unkey `common` limit `polls:claim:<ipHash>`) and `cancelClaim` (organizer) as `<name>.schema.ts` + `<name>.handler.ts` in `packages/trpc/server/routers/viewer/polls/` (depends on T114)
- [X] T116 [P] [US4] Add US4 strings ("{{left}} of {{total}} left", "Full", claim/unclaim, "Sign-up place released" cancel reason, claim confirmation) to `packages/i18n/locales/en/common.json`
- [X] T117 [US4] Build `apps/web/modules/polls/components/SignupTimes.tsx` (places left, Full, disabled once at limit, claim with name/email/booking questions for visitors, unclaim, confirmation screen showing the booking) and render it for SIGNUP polls in `apps/web/modules/polls/views/poll-public-view.tsx`; show claims with "Cancel claim" in the organizer grid (depends on T115)

**Checkpoint**: Sign-up sheets work and are race-safe.

---

## Phase 7: User Story 5 - Owner brings in co-organizers (Priority: P2)

**Goal**: Owners and co-organizers promote or demote participants; co-organizers (often without an account) manage the poll from `/poll/<uid>` with everything except delete; organizers edit, add and remove rows; an activity log shows who did what.

**Independent Test**: Promote a participant; open their personal link signed out; the management panel opens, finalizing works, delete is absent and `polls.delete` returns FORBIDDEN (quickstart.md §6).

### Tests for User Story 5 ⚠️

- [X] T118 [P] [US5] Add tests to `packages/features/polls/services/PollParticipationService.test.ts` for `setRole` (organizers only, email on promotion, demotion revokes access on the next request), `upsertRow` (organizer edits any row, adds a phoned-in row, email uniqueness) and `removeRow` (SIGNUP refusal with active claims)
- [X] T119 [P] [US5] Write `packages/trpc/server/routers/viewer/polls/setRole.handler.test.ts` and `packages/trpc/server/routers/viewer/polls/delete.handler.test.ts`: participant → FORBIDDEN on `setRole`, co-organizer → FORBIDDEN on `delete`, `saveAnswers` with an extra `role` key rejected by schema (FR-020, SC-007)

### Implementation for User Story 5

- [X] T120 [P] [US5] Create `packages/emails/templates/poll-co-organizer-added.ts` and `packages/emails/src/templates/PollCoOrganizerAddedEmail.tsx` (exported from `packages/emails/src/templates/index.ts`) and add `sendPollCoOrganizerAddedEmail` to `packages/emails/poll-email-service.ts`
- [X] T121 [US5] Add `setRole` (data-model.md `PollParticipant.role`; `CO_ORGANIZER_ADDED`/`CO_ORGANIZER_REMOVED` activity with data-model.md `PollActivity.subjectName`), `upsertRow` and `removeRow` (`PARTICIPANT_REMOVED`) to `packages/features/polls/services/PollParticipationService.ts` (depends on T120)
- [X] T122 [P] [US5] Create `PollActivityEntryDtoSchema` (`id`, `type` without `EMAIL_SENT`, `actorKind`, `actorName`, `subjectName`, `data`, `createdAt`) in `packages/lib/dto/poll/PollActivityEntryDto.ts`
- [X] T123 [US5] Add organizer procedures `setRole`, `upsertRow`, `removeRow`, `activity` as `<name>.schema.ts` + `<name>.handler.ts` in `packages/trpc/server/routers/viewer/polls/` (depends on T121, T122)
- [X] T124 [P] [US5] Add US5 strings ("Make co-organizer", "Remove as co-organizer", "Co-organizer" badge, add/edit/remove row, activity entry labels, co-organizer email body) to `packages/i18n/locales/en/common.json`
- [X] T125 [P] [US5] Build `apps/web/modules/polls/components/ActivityLog.tsx` (paginated `activity` query)
- [X] T126 [US5] Add row actions (edit, remove, make/remove co-organizer, add row) and the Activity tab to `apps/web/modules/polls/components/ManagementPanel.tsx`, and render the ManagementPanel inside `apps/web/modules/polls/views/poll-public-view.tsx` whenever `viewerRole` is `owner` or `coOrganizer` (FR-030) (depends on T123, T125)

**Checkpoint**: Polls can be run end to end by a co-organizer without a Cal.diy account.

---

## Phase 8: User Story 7 - Visibility and privacy controls (Priority: P2)

**Goal**: Server-side visibility for every viewer, owner calendar conflicts for organizers only, instant "View as participant", and the opt-in "Vote on a time →" link on the public page.

**Independent Test**: In a Hidden poll, participant A's `polls.view` response contains nothing about B and no conflicts; the owner sees everything and the preview toggle switches with no network request (quickstart.md §9).

### Tests for User Story 7 ⚠️

- [X] T127 [P] [US7] Write `packages/trpc/server/routers/viewer/polls/view.handler.test.ts` asserting, for participant × ALL/ANONYMOUS/HIDDEN and visitor, that the serialised response contains no other email, no `conflicts`, no `outsideAvailability`, no activity and no token, and that organizers receive `conflicts` (SC-006)
- [X] T128 [P] [US7] Add `getConflicts` tests to `packages/features/polls/services/PollConflictService.test.ts`: overlap titles per time, poll-created bookings excluded, `null` when there are no calendars or the lookup fails, 60-second memoisation
- [X] T129 [P] [US7] Add tests for `findLatestOpenShownOnBookingPageByEventTypeIds` in `packages/features/polls/repositories/PollRepository.test.ts` (only OPEN, opted in, not HIDDEN, OPEN access, deadline null or future; most recent wins)

### Implementation for User Story 7

- [X] T130 [US7] Implement `PollConflictService.getConflicts(owner, times)` in `packages/features/polls/services/PollConflictService.ts` following `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts` (delegation credentials, `getBusyCalendarTimes(..., "overlay")` from `packages/features/calendars/lib/CalendarManager.ts`, owner's accepted bookings via the bookings repository excluding this poll's bookings), sorted intervals + binary search, in-process 60 s memo per poll (research R13)
- [X] T131 [US7] Call `getConflicts` only on the organizer branch of `PollViewService.getView` in `packages/features/polls/services/PollViewService.ts` and include data-model.md `PollTime.outsideAvailability` only in the organizer DTO (FR-025, FR-026) (depends on T130)
- [X] T132 [US7] Add `findLatestOpenShownOnBookingPageByEventTypeIds(ownerId, eventTypeIds)` to `packages/features/polls/repositories/PollRepository.ts`, honouring the effectiveness rule of data-model.md `Poll.showOnBookingPage` (FR-050)
- [X] T133 [US7] Load poll links in `apps/web/server/lib/[user]/getServerSideProps.ts` (flag-gated) and skip the single-event-type auto-redirect when that event type has a poll link (research R17) (depends on T132)
- [X] T134 [US7] Render the "Vote on a time →" link under the matching event type in `apps/web/modules/users/views/users-public-view.tsx` (depends on T133)
- [X] T135 [US7] Add the "View as participant" toggle to `apps/web/modules/polls/components/ManagementPanel.tsx`, applying `projectForParticipant` client-side to the organizer DTO with no refetch, and show "Conflicts with: …" / "Couldn't check your calendar" in `apps/web/modules/polls/components/PollGrid.tsx` (FR-027)
- [X] T136 [P] [US7] Add US7 strings ("View as participant", "Conflicts with: {{titles}}", "Couldn't check your calendar", "Participant {{n}}", "Organizer", "You", "Vote on a time →", "Show on my booking page" help text) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Privacy guarantees (G5–G7, SC-006) hold and are tested.

---

## Phase 9: User Story 6 - Participant pre-fills answers from their calendar (Priority: P3)

**Goal**: Paste a calendar link (or use connected calendars) to pre-fill Yes/No without saving, with a strict outbound fetcher that cannot reach private addresses unless allow-listed.

**Independent Test**: A public ICS link overlapping 1 of 3 times pre-fills that time No and the others Yes; nothing is saved; the URL is not stored or logged (quickstart.md §8).

### Tests for User Story 6 ⚠️

- [X] T137 [P] [US6] Write `packages/lib/strictPublicFetch.test.ts`: `webcal:` normalisation, scheme and userinfo rejection, every blocked range in contracts/http-routes-and-pages.md (including mapped IPv6 and `64:ff9b::/96`), metadata hostnames, redirect to private re-checked per hop, > 5 redirects, timeout, > 5 MB, allow-list exact match, no preview on `BLOCKED`, path/query never logged (SC-007)
- [X] T138 [P] [US6] Write `packages/lib/ics/parseIcsBusyTimes.test.ts`: recurrence, all-day, TZID, transparent and cancelled events excluded, non-ICS text rejected
- [X] T139 [P] [US6] Write `packages/features/polls/lib/overlap.test.ts` (`busy.start < time.end && busy.end > time.start`, boundaries, unsorted input)
- [X] T140 [P] [US6] Write `packages/features/polls/services/PollCalendarCheckService.test.ts`: disabled setting → `PollCalendarCheckDisabled`, `UNREADABLE` with ≤ 300-char preview, `BLOCKED` without preview, connected calendars require a session, nothing persisted, log fields limited to host/status/reason/bytes/latency

### Implementation for User Story 6

- [X] T141 [P] [US6] Implement `strictPublicFetch` in `packages/lib/strictPublicFetch.ts` with Node `http`/`https.request` and a custom DNS-pinning `lookup`, manual redirects and the limits/hygiene of contracts/http-routes-and-pages.md "Outbound fetch contract" (research R11); reuse `isPrivateIP` from `packages/lib/ssrfProtection.ts` only as a helper, without changing its behaviour
- [X] T142 [P] [US6] Extract `parseIcsBusyTimes(icsText, { from, to, fallbackTimeZone })` into `packages/lib/ics/parseIcsBusyTimes.ts` using `ical.js` (research R12)
- [X] T143 [US6] Refactor `getAvailability` in `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` to delegate to `parseIcsBusyTimes` without behaviour change, and run its existing tests (depends on T142)
- [X] T144 [P] [US6] Implement `answersFromBusy(times, busy)` (sort once + binary search) in `packages/features/polls/lib/overlap.ts`
- [X] T145 [US6] Implement `PollCalendarCheckService.check(pollUid, source, timeZone, session)` in `packages/features/polls/services/PollCalendarCheckService.ts`: read data-model.md `MeetingPollSettings.calendarCheckEnabled` and `MeetingPollSettings.calendarCheckAllowedHosts`, call `strictPublicFetch` or `getBusyCalendarTimes` for the user's own credentials, parse, map to YES/NO, limit to 4 concurrent fetches per process, and log only host/status/reason/bytes/latency (FR-045–FR-049, FR-056) (depends on T141, T142, T144)
- [X] T146 [US6] Create `packages/features/polls/di/PollCalendarCheckService.module.ts` and `PollCalendarCheckService.container.ts` (depends on T145)
- [X] T147 [US6] Add the `checkCalendar` procedure (`checkCalendar.schema.ts` with `url` ≤ 2048 chars + `checkCalendar.handler.ts`, Unkey limits `polls:calcheck:<ipHash>` and `polls:calcheck:<pollUid>`) in `packages/trpc/server/routers/viewer/polls/`, and set `calendarCheckAvailable` in `PollViewService` (`packages/features/polls/services/PollViewService.ts`) (depends on T146)
- [X] T148 [P] [US6] Add US6 strings ("Check against my calendar", "Use my connected calendars", "We couldn't read this as a calendar", "This address can't be used", supported-link help) to `packages/i18n/locales/en/common.json`
- [X] T149 [US6] Build `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (URL input, connected-calendars checkbox for signed-in users, plain-text preview, pre-fills the answer form without saving) and add its entry point to `apps/web/modules/polls/views/poll-public-view.tsx`, hidden when `calendarCheckAvailable` is false (depends on T147)

**Checkpoint**: Calendar pre-fill works and cannot be used for SSRF.

---

## Phase 10: User Story 8 - Instance admin controls the feature (Priority: P3)

**Goal**: Admins turn the feature on or off and set instance limits and the calendar-check allow-list.

**Independent Test**: Turn the flag off → poll pages 404 and `polls.*` returns NOT_FOUND; turn it on and lower the participant limit → new participants are refused (quickstart.md §10).

### Tests for User Story 8 ⚠️

- [X] T150 [P] [US8] Write `packages/trpc/server/routers/viewer/polls/admin/updateSettings.handler.test.ts`: admin only, bounds on data-model.md `MeetingPollSettings.maxOpenPollsPerUser` and `MeetingPollSettings.maxParticipantsPerPoll`, allow-list validation of data-model.md `MeetingPollSettings.calendarCheckAllowedHosts` (rejects schemes, ports, paths, wildcards; lowercases), defaults when no row exists

### Implementation for User Story 8

- [X] T151 [P] [US8] Create `MeetingPollSettingsDtoSchema` and `MeetingPollSettingsUpdateInputSchema` in `packages/lib/dto/poll/MeetingPollSettingsDto.ts`, validating data-model.md `MeetingPollSettings.maxOpenPollsPerUser`, `MeetingPollSettings.maxParticipantsPerPoll`, `MeetingPollSettings.calendarCheckEnabled`, `MeetingPollSettings.calendarCheckAllowedHosts`
- [X] T152 [US8] Add `admin.getSettings` and `admin.updateSettings` (`authedAdminProcedure`) in `packages/trpc/server/routers/viewer/polls/admin/getSettings.{schema,handler}.ts` and `packages/trpc/server/routers/viewer/polls/admin/updateSettings.{schema,handler}.ts`, wired into `packages/trpc/server/routers/viewer/polls/_router.tsx` (depends on T151)
- [X] T153 [P] [US8] Add US8 strings (admin page title, field labels and help, allow-list validation errors) to `packages/i18n/locales/en/common.json`
- [X] T154 [US8] Build `apps/web/modules/polls/admin/meeting-polls-settings-view.tsx` and the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/meeting-polls/page.tsx` (admin check in `page.tsx`), and add the sidebar entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T152)
- [X] T155 [US8] Verify flag-off behaviour across all entry points: `notFound()` in `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx`, `.../embed/page.tsx`, `.../confirm/page.tsx`, 404 in `.../access/route.ts`, hidden tab in `apps/web/modules/bookings/hooks/useBookingStatusTab.ts`, no public-page link in `apps/web/server/lib/[user]/getServerSideProps.ts`, and task handlers no-op in `packages/features/polls/tasks/pollDeadline.ts`; fix any entry point that is not gated (FR-051)

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: E2E, load, security and repository-wide checks.

- [X] T156 [P] Write Playwright E2E `apps/web/playwright/polls/create-and-share.e2e.ts` (US1), `apps/web/playwright/polls/answer-without-account.e2e.ts` (US2, including the email confirmation flow and the token removed from the address bar) and `apps/web/playwright/polls/finalize.e2e.ts` (US3)
- [X] T157 [P] Write the SC-005 load script `specs/001-meeting-polls/load/claims.k6.js` per quickstart.md §7 (400 participants, 40 times × 10 seats, burst of 100 in 5 s, owner without external calendar) with the SQL over-booking check in a comment block
- [X] T158 [P] Write `packages/features/polls/lib/noSecretsInLogs.test.ts` that drives each service with a spy logger and asserts no personal token, confirmation token, full calendar URL or participant email ever appears in log arguments (FR-045, FR-056)
- [X] T159 Run `TZ=UTC yarn vitest run packages/features/polls packages/lib/strictPublicFetch packages/lib/ics packages/trpc/server/routers/viewer/polls` with coverage and add tests until new code is ≥ 80% covered (plan.md G14)
- [X] T160 Run `yarn type-check:ci --force` and `yarn biome check --write .` across the repository and fix all findings in the files touched by this feature
- [X] T161 Audit `packages/features/polls/repositories/*.ts` for `include` usage and for any select of `tokenHash`/`tokenEncrypted` outside `findByTokenHash`/`findEncryptedTokenById`, and audit `packages/features/polls/**` for `@calcom/trpc` imports and `as any` (CLAUDE.md, plan.md G1–G4, G11)
- [ ] T162 Execute the manual validation in `specs/001-meeting-polls/quickstart.md` §2–§11 (including embed from another origin) and record results in the PR description of the final slice
- [X] T163 Add operator help text (auto-finalize and reminders need the tasker cron; what the calendar-check allow-list permits) to `apps/web/modules/polls/admin/meeting-polls-settings-view.tsx`, with the strings in `packages/i18n/locales/en/common.json`. The repository's `docs/` folder holds only the API reference, so there is no self-hosting page to update (plan.md Risks)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** T004→T005→T006→T007→T008 are sequential (same file); T010 needs T008 and T009.
- **User stories (Phase 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on the stories being shipped.

### User Story Dependencies

| Story | Priority | Depends on | Notes |
|---|---|---|---|
| US1 Create & share | P1 | Foundational | MVP base. Creates `PollService`, `PollViewService`, the public page shell. |
| US2 Answer without account | P1 | US1 (poll page, `PollViewService`) | Needs polls to exist. Independently testable once US1 is in. |
| US3 Finalize | P1 | US1; reads answers from US2 | Booking-pipeline edits (T087–T088) can start right after Foundational, in parallel with US1/US2. |
| US4 Sign-up sheets | P2 | US1, US2 (`PollParticipationService` for new rows); reuses `PollBookingService` from US3 | T108 (cancel metadata) and T109 (claim repository) can start right after Foundational. |
| US5 Co-organizers | P2 | US2 (identity), US3 (`ManagementPanel`) | |
| US7 Visibility & privacy | P2 | US1 (`PollViewService`); US3/US5 for the panel toggle | Projection itself is Foundational (T020–T021). Conflicts (T130) can start after US1. |
| US6 Calendar check | P3 | US2 (answer form) | `strictPublicFetch`, `parseIcsBusyTimes`, `overlap` (T137–T144) have no story dependency and can start right after Setup. |
| US8 Admin | P3 | Foundational (settings repository) | Limits are already enforced by US1/US2 services; this story adds the admin UI and API. |

### Within Each User Story

- Tests first, and they must fail before implementation.
- DTO schemas and repositories before services; services before DI modules; DI before tRPC handlers; handlers before UI.
- Shared files are edited by several stories (`PollService.ts`, `PollViewService.ts`, `PollParticipationService.ts`, `PollRepository.ts`, `ManagementPanel.tsx`, `poll-public-view.tsx`, `common.json`, `_router.tsx`). Tasks touching the same file are never marked [P] with each other.

### Mapping to plan.md delivery slices (PRs < 500 lines / < 10 code files)

| Slice | Tasks |
|---|---|
| 1 Schema, flag | T002, T004–T010 |
| 2 `strictPublicFetch` | T137, T141 |
| 3 `parseIcsBusyTimes` + ICS refactor | T138, T142, T143 |
| 4 Booking overrides, cancel metadata, audit `pollUid` | T081, T087–T089, T107, T108 |
| 5 Repositories + DI | T022–T028 |
| 6 Pure helpers + DTOs | T003, T011, T013–T021 |
| 7 `PollService`, `PollViewService`, `PollConflictService` | T033, T034, T037–T041, T043 |
| 8 Participation, throttle, invites, emails | T057–T071 |
| 9 Booking/finalize services, tasks, emails | T082–T086, T090–T098 |
| 10 Claims | T105, T106, T109–T114 |
| 11 Calendar check + export | T035, T042, T139, T140, T144–T146 |
| 12 tRPC router shell, owner + admin procedures | T029–T032, T036, T044, T150–T152 |
| 13 tRPC participant + organizer procedures | T045, T072, T099, T115, T119, T123, T147 |
| 14 Web: list, editor, share, event-type entry | T012, T046–T054 |
| 15 Web: poll page, embed, access, confirm | T055, T056, T060, T073–T080 |
| 16 Web: management panel | T100–T102, T118, T120–T122, T124–T127, T135 |
| 17 Web: sign-up UI, calendar dialog | T116, T117, T148, T149 |
| 18 Web: admin, public link, "From poll", "via poll", E2E | T103, T104, T128–T134, T136, T153–T163 |

### Parallel Opportunities

- Phase 1: T002 and T003.
- Phase 2: T009, T011–T013, T015–T019 and T022–T026 in parallel once T010 is done (T013/T014 and T020/T021 are ordered pairs); T029 alongside T030.
- Independent library work (US6 T137–T144, US3 T081/T087–T089, US4 T107–T109) can run in parallel with US1 after Foundational.
- Within each story, all tasks marked [P] (tests, DTOs, separate components, i18n) can run together.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "T033 Write PollService.test.ts in packages/features/polls/services/"
Task: "T034 Write PollViewService.test.ts in packages/features/polls/services/"
Task: "T035 Write csv.test.ts and PollExportService.test.ts"
Task: "T036 Write create/list handler tests in packages/trpc/server/routers/viewer/polls/"

# Independent building blocks, together:
Task: "T037 Add list/count/update methods to PollRepository.ts"
Task: "T038 Create PollListItemDto.ts and PollUpsertInput.ts in packages/lib/dto/poll/"
Task: "T042 Implement csv.ts and PollExportService.ts"

# UI pieces, together (after T047):
Task: "T048 TimePickerWeek.tsx"
Task: "T049 ShareDialog.tsx"
Task: "T053 Polls tab in useBookingStatusTab.ts"
Task: "T054 'Create poll from this event type' in event-types-listing-view.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T057 PollParticipationService.test.ts"
Task: "T058 PollEmailThrottle.test.ts"
Task: "T059 parseInviteLines.test.ts + PollInviteService.test.ts"
Task: "T060 access/route.test.ts"

Task: "T061 PollIdentityConfirmationRepository.ts"
Task: "T062 PollCommentRepository.ts"
Task: "T063 pendingPayload.ts"
Task: "T064 parseInviteLines.ts"
Task: "T066 poll-personal-link / poll-identity-confirmation / poll-invitation email templates"

Task: "T076 PollGrid.tsx + AnswerRow.tsx"
Task: "T077 CommentsPanel.tsx"
Task: "T078 InviteDialog.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T081 RegularBookingService override tests"
Task: "T082 winner.test.ts"
Task: "T083 PollFinalizeService.test.ts"
Task: "T084 PollBookingService.test.ts"
Task: "T085 pollDeadline / pollDeadlineReminder tests"
Task: "T086 PollFinalizeService.integration-test.ts"

Task: "T089 pollUid in BookingAuditContextSchema"
Task: "T090 winner.ts"
Task: "T091 CAS methods in PollRepository.ts"
```

## Parallel Example: User Story 6

```bash
Task: "T137 strictPublicFetch.test.ts"
Task: "T138 parseIcsBusyTimes.test.ts"
Task: "T139 overlap.test.ts"
Task: "T140 PollCalendarCheckService.test.ts"

Task: "T141 strictPublicFetch.ts"
Task: "T142 parseIcsBusyTimes.ts"
Task: "T144 overlap.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1–3, all P1)

1. Phase 1 Setup and Phase 2 Foundational (get maintainer sign-off on the schema slice).
2. Phase 3 (US1): **stop and validate** with quickstart.md §2.
3. Phase 4 (US2): validate with quickstart.md §3.
4. Phase 5 (US3): validate with quickstart.md §4, including the concurrency check. This is the MVP (plan.md: slices 1, 4–9, 12–16).

US1 alone is demoable (create and share), but the product value needs US1 + US2 + US3 together, so the beta MVP is all three P1 stories.

### Incremental Delivery

1. Foundation → US1 → US2 → US3 = MVP beta.
2. Add US4 (sign-up sheets, Westbrook) → validate quickstart.md §5 and the §7 load test.
3. Add US5 (co-organizers, Graz) → §6.
4. Add US7 (privacy, Brightwater) → §9. Projection security already holds from Foundational, so this adds conflicts, the preview toggle and the public link.
5. Add US6 (calendar check) → §8, then US8 (admin) → §10.
6. Each step ships behind the `meeting-polls` flag as the PR slices in the table above.

### Parallel Team Strategy

After Foundational:
- Developer A: US1 → US2 (poll page and identity).
- Developer B: booking pipeline (T087–T089, T108) → US3 → US4.
- Developer C: `strictPublicFetch` and ICS (T137–T144) → US6 services → US8.
- US5 and US7 follow once the management panel (T102) exists.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Decisions taken without anyone to ask: (1) tests are included because of the repository's 80% coverage rule; (2) phases follow spec priority, so US7 (P2) comes before US6 (P3); (3) inviting (FR-008) is in US2 because invited-only polls can't be tested without it; (4) CSV export and close/reopen/duplicate/delete are in US1 as owner management (FR-006); (5) organizer row editing (FR-019) and the activity log (FR-055) are in US5; (6) the visibility projection is Foundational because every story that renders a poll depends on it for SC-006.
- Commit after each task or logical group with conventional commits (`feat(polls): …`), and open each slice as a draft PR.
- Avoid: vague tasks, same-file conflicts between [P] tasks, and cross-story dependencies that break independence.
- Implementation decisions (speckit-implement, taken without anyone to ask):
  - `activity` returns `{ items, nextCursor }` instead of a bare array, so the Activity tab can paginate.
  - `PollBookingService.create` serves both finalize and sign-up claims (T087 "createForClaim" is the same entry point). Claim bookings are audited with a guest actor. Polls without a source event type book through the owner's dynamic event, so the owner needs a username (`poll_owner_username_required`).
  - Finalizing a CLOSED poll is refused (`poll_finalize_closed`; reopen first). Inviting is only allowed while the poll is OPEN. The owner can never be a participant row. Unclaiming is refused after the deadline like other answer changes.
  - Error messages are i18n keys (`poll_*`), translated by the client. tRPC v11 wraps errors thrown below a middleware, so poll procedures map `ErrorWithCode` through `mapPollServiceError`.
  - `PollService.update` keeps the stored location and booking questions when an edit omits them (`undefined`); `null` clears them. The organizer view only carries the public part of the location, and the editor only sends a location the organizer changed.
  - `parseIcsBusyTimes` has a `strict` mode for the poll calendar check (RFC 5545: transparent/cancelled events are free, recurrences expand from their own DTSTART). The ICS feed app keeps its historical behaviour (`strict: false`) so its refactor is behaviour-preserving.
  - `strictPublicFetch` maps disallowed ports and `BAD_URL` to `BLOCKED` in the calendar check ("This address can't be used"); `NETWORK` and `HTTP_ERROR` become `UNREADABLE`.
  - The `/poll/*` `X-Robots-Tag` and the confirm page's `Referrer-Policy` are set in `apps/web/next.config.ts` headers, because `proxy.ts`'s matcher list is pinned by its tests.
  - Booking-page poll links are served by a small `PollLinkService` so the public user page does not load the app-store graph pulled in by `PollService`.
  - The booking-audit viewer service now returns `pollUid` from the audit context so the history can show "via poll".
  - T156 E2E specs and T157 k6 script are written and type-checked but were not executed here (they need a running app with seeded data). T162 manual validation (quickstart §2–§11, including the cross-origin embed) needs a browser against a running instance and is left for the reviewer; the automated equivalents (unit, router, route-handler and DB integration tests) pass.
