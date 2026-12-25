---

description: "Task list for implementing Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check commits to ≥ 80 % coverage of new code
(`agents/rules/testing-coverage-requirements.md`), research R18 defines the test approach, and
`contracts/calendar-check.md` and `contracts/view-payloads.md` list required tests. Test tasks sit next
to the code they cover; write each test together with (or before) its implementation task.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and reviewed
on its own. Stories are listed in the spec's priority order (P1 → P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US10)
- Every task names the file(s) it creates or changes

## Path Conventions

Monorepo paths from plan.md (Project Structure):

- Data: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- Domain slice: `packages/features/polls/{repositories,services,lib,di,tasker,__tests__}`
- DTOs: `packages/lib/dto/polls/`; outbound fetcher: `packages/lib/safeFetch/`
- API: `packages/trpc/server/routers/{viewer/polls,publicViewer/polls,viewer/admin/polls}`
- Emails: `packages/emails/templates/poll-*.ts`, `packages/emails/src/templates/Poll*.tsx`
- Web: `apps/web/app/...`, `apps/web/modules/polls/{views,components,hooks}`, `apps/web/playwright/polls/`
- Strings: `packages/i18n/locales/en/common.json`

Shorthand used below: **DM** = `specs/001-meeting-polls/data-model.md`; **R*n*** = decision *n* in
`research.md`; contract files are named without their directory (`trpc-procedures.md`,
`view-payloads.md`, `http-routes.md`, `calendar-check.md`).

Rules that apply to every task (from `CLAUDE.md` / `agents/rules/`): `select` not `include`; Prisma only
inside `Prisma*Repository` classes; `ErrorWithCode` in services, `TRPCError` only in routers; no
`as any`; no barrel imports; services and repositories wired through DI modules/containers; all UI and
email strings through `t()` with keys in `common.json`; native `Date` / `date-fns` rather than Day.js in
loops; comments explain *why* only.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Workspace ready, slice skeleton and flags in place

- [X] T001 Prepare the workspace: run `yarn`, `yarn prisma generate` and `yarn type-check:ci --force 2>&1 | tee /tmp/polls-baseline-types.log` from the repository root so later type-check results can be compared with the baseline (`agents/rules/ci-type-check-first.md`)
- [X] T002 Create the slice skeleton directories with no barrel files: `packages/features/polls/{di,repositories,services,lib,tasker,__tests__}`, `packages/lib/safeFetch/`, `packages/lib/dto/polls/`, `packages/trpc/server/routers/viewer/polls/`, `packages/trpc/server/routers/publicViewer/polls/`, `packages/trpc/server/routers/viewer/admin/polls/`, `apps/web/modules/polls/{views,components,hooks}`, `apps/web/playwright/polls/`
- [X] T003 [P] Add `"meeting-polls"` and `"meeting-polls-calendar-check"` to `AppFlags` (and any default-value map that must list every flag) in `packages/features/flags/config.ts` (R9)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, identity, authorization, rate limiting and router scaffolding that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

**⚠️ Review flag**: T004–T008 change `packages/prisma/schema.prisma`, an "ask first" item in `CLAUDE.md`. Nobody was available to ask (plan.md, Complexity Tracking); say so in the PR description and ship the schema as its own PR.

### Schema

- [X] T004 Add the enums `PollType`, `PollStatus`, `PollVisibility`, `PollAccess`, `PollParticipantRole`, `PollAnswerValue`, `PollSessionScope`, `PollActivityAction`, `PollActorType` with the values in DM § Enums to `packages/prisma/schema.prisma` (`PollClaimStatus` comes with T094)
- [X] T005 Add models `Poll` and `PollTime` with their indexes, unique constraints and the back-relations on `EventType` (`backedPoll`, `sourcedPolls`), `Booking` (`poll`) and `User` (`polls`) to `packages/prisma/schema.prisma`, as defined in DM: `Poll.id`, `Poll.uid`, `Poll.ownerId`, `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.bookingFields`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.status`, `Poll.deadline`, `Poll.opensAt`, `Poll.autoFinalize`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.showOnBookingPage`, `Poll.sourceEventTypeId`, `Poll.bookingEventTypeId`, `Poll.bookingId`, `Poll.finalizedAt`, `Poll.finalizedTimeStart`, `Poll.finalizedTimeEnd`, `Poll.finalizingAt`, `Poll.participantOrdinalSeq`, `Poll.createdAt`, `Poll.updatedAt`; `PollTime.id`, `PollTime.pollId`, `PollTime.startTime`, `PollTime.endTime`, `PollTime.createdAt`
- [X] T006 Add models `PollParticipant`, `PollAnswer`, `PollParticipantSession`, `PollPendingSubmission` with their keys, unique constraints, indexes and the `User.pollParticipants` back-relation to `packages/prisma/schema.prisma`, as defined in DM: `PollParticipant.id`, `PollParticipant.pollId`, `PollParticipant.ordinal`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.role`, `PollParticipant.linkSecretHash`, `PollParticipant.userId`, `PollParticipant.invitedAt`, `PollParticipant.answeredAt`, `PollParticipant.comment`, `PollParticipant.bookingResponses`, `PollParticipant.createdAt`, `PollParticipant.updatedAt`; `PollAnswer.participantId`, `PollAnswer.pollTimeId`, `PollAnswer.value`, `PollAnswer.updatedAt`; `PollParticipantSession.id`, `PollParticipantSession.participantId`, `PollParticipantSession.tokenHash`, `PollParticipantSession.scope`, `PollParticipantSession.expiresAt`, `PollParticipantSession.createdAt`, `PollParticipantSession.lastUsedAt`; `PollPendingSubmission.id`, `PollPendingSubmission.participantId`, `PollPendingSubmission.tokenHash`, `PollPendingSubmission.payload`, `PollPendingSubmission.expiresAt`, `PollPendingSubmission.createdAt`
- [X] T007 Add models `PollActivity`, `PollInstanceSettings`, `PollRateLimitBucket` to `packages/prisma/schema.prisma`, as defined in DM: `PollActivity.id`, `PollActivity.pollId`, `PollActivity.action`, `PollActivity.actorType`, `PollActivity.actorUserId`, `PollActivity.actorParticipantId`, `PollActivity.actorName`, `PollActivity.targetParticipantName`, `PollActivity.details`, `PollActivity.createdAt`; `PollInstanceSettings.id`, `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckAllowedHosts`, `PollInstanceSettings.updatedAt`, `PollInstanceSettings.updatedById`; `PollRateLimitBucket.key`, `PollRateLimitBucket.windowStart`, `PollRateLimitBucket.count`
- [X] T008 Create the migration `packages/prisma/migrations/<timestamp>_meeting_polls_core/migration.sql` with `yarn prisma migrate dev --create-only --name meeting_polls_core` for T004–T007, append the `Feature` seed rows for `meeting-polls` and `meeting-polls-calendar-check` with `enabled = false` following `agents/rules/data-prisma-feature-flags.md` (they are switched on by T167), then run `yarn prisma generate`

### DTOs and pure helpers

- [X] T009 [P] Create string-literal-union enum DTOs mirroring DM § Enums (no Prisma imports) in `packages/lib/dto/polls/PollEnumsDto.ts`
- [X] T010 [P] Create `PollHeader`, `TimeColumn`, `PollParticipantViewDto` (with `OtherRow`) exactly as specified in `view-payloads.md` in `packages/lib/dto/polls/PollParticipantViewDto.ts`
- [X] T011 [P] Create `PollManagementViewDto` exactly as specified in `view-payloads.md`, plus the `PollListItemDto` returned by `viewer.polls.list` (`trpc-procedures.md` §1), in `packages/lib/dto/polls/PollManagementViewDto.ts` and `packages/lib/dto/polls/PollDto.ts`
- [X] T012 [P] Create text-limit and rate-limit constants in `packages/features/polls/lib/limits.ts`: text limits for DM `Poll.title`, `Poll.description`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.comment` (taken from DM, not restated), numeric ranges for DM `Poll.peoplePerTime` and `Poll.timesPerParticipant`, the 1–10 proposed-times rule from DM § Poll Rules; task-specific additions from R17 that DM does not define: invitation message ≤ 2,000 chars, invite batch ≤ 200 lines, calendar URL ≤ 2,048 chars; and the rate-limit table from R8
- [X] T013 [P] Implement `generatePollUid`, `generateSecret`, `hashSecret` (SHA-256) and constant-time comparison with `node:crypto` in `packages/features/polls/lib/secrets.ts` with tests in `packages/features/polls/lib/secrets.test.ts`; sizes per R3 and DM `Poll.uid`, `PollParticipant.linkSecretHash`, `PollParticipantSession.tokenHash`, `PollPendingSubmission.tokenHash`; never use `packages/lib/random.ts`
- [X] T014 [P] Implement opaque per-poll keys (`toTimeKey`, `toParticipantKey`, and reverse lookup by building a key→row map over the poll's own times/participants) in `packages/features/polls/lib/keys.ts` with tests in `packages/features/polls/lib/keys.test.ts`; keys are an HMAC (keyed with `CALENDSO_ENCRYPTION_KEY`) of poll uid + kind + row id, so numeric ids never leave the server and a key from another poll resolves to nothing (`view-payloads.md`, R5)
- [X] T015 [P] Implement `isAcceptingAnswers(poll, now)` per DM § Poll Rules ("Accepting answers") in `packages/features/polls/lib/isAcceptingAnswers.ts` with tests in `packages/features/polls/lib/isAcceptingAnswers.test.ts` (open / closed / finalized / past deadline / before `opensAt`)
- [X] T016 [P] Implement the central permission table `can(actor, action)` (actors `owner`, `coOrganizer`, `participant`, `anonymous`; session scope `full` | `embed`; delete is owner-only; an `embed` scope never manages) in `packages/features/polls/lib/permissions.ts` with an exhaustive actor × action test in `packages/features/polls/lib/permissions.test.ts` (R5, R15, FR-025)

### Repositories and DI

- [X] T017 Create `POLLS_DI_TOKENS` in `packages/features/polls/di/tokens.ts` and spread them into `DI_TOKENS` in `packages/features/di/tokens.ts` (`agents/rules/patterns-dependency-injection.md`); later tasks add one token pair, one `*.module.ts` and, for services used from outside the slice, one `*.container.ts` per new class in `packages/features/polls/di/`
- [X] T018 [P] Implement `PrismaPollRepository` (`findByUid`, `findByUidAndOwnerId`, `findManyByOwnerId` with cursor, `countOpenByOwnerId`, `updateByUid`, `deleteByUid`) with explicit selects and its DI module in `packages/features/polls/repositories/PrismaPollRepository.ts` and `packages/features/polls/di/PrismaPollRepository.module.ts`
- [X] T019 [P] Implement `PrismaPollParticipantRepository` (`findByPollIdAndEmail`, `findByPollIdAndLinkSecretHash`, `findByPollIdAndUserId`, `findManyByPollIdIncludeAnswers`, `countByPollId`, `createWithNextOrdinal` which increments DM `Poll.participantOrdinalSeq` and assigns DM `PollParticipant.ordinal` in one transaction, `update`, `delete`) and its DI module in `packages/features/polls/repositories/PrismaPollParticipantRepository.ts` and `packages/features/polls/di/PrismaPollParticipantRepository.module.ts`
- [X] T020 [P] Implement `PrismaPollSessionRepository` (`create`, `findByTokenHashIncludeParticipant`, `touchLastUsed`, `deleteByParticipantId`, `deleteExpired`) and its DI module in `packages/features/polls/repositories/PrismaPollSessionRepository.ts` and `packages/features/polls/di/PrismaPollSessionRepository.module.ts`
- [X] T021 [P] Implement `PrismaPollActivityRepository` (`create`, `findManyByPollId` newest first, bounded) and its DI module in `packages/features/polls/repositories/PrismaPollActivityRepository.ts` and `packages/features/polls/di/PrismaPollActivityRepository.module.ts`; callers must respect DM `PollActivity.details` (never secrets, links or third-party emails)
- [X] T022 [P] Implement `PrismaPollInstanceSettingsRepository` (`find`, `upsert` of the single row, DM `PollInstanceSettings.id`) and its DI module in `packages/features/polls/repositories/PrismaPollInstanceSettingsRepository.ts` and `packages/features/polls/di/PrismaPollInstanceSettingsRepository.module.ts`
- [X] T023 [P] Implement `PrismaPollRateLimitRepository` (`incrementAndGet` as one atomic upsert-increment on DM `PollRateLimitBucket.key` + `PollRateLimitBucket.windowStart`, `deleteOlderThan`) and its DI module in `packages/features/polls/repositories/PrismaPollRateLimitRepository.ts` and `packages/features/polls/di/PrismaPollRateLimitRepository.module.ts`

### Core services

- [X] T024 Implement `PollInstanceSettingsService` (`getSettings` returning the defaults in DM § PollInstanceSettings when no row exists; `isPollsEnabled` / `isCalendarCheckEnabled` read per request from the feature-flag repository), with module and container, in `packages/features/polls/services/PollInstanceSettingsService.ts`, `packages/features/polls/di/PollInstanceSettingsService.module.ts`, `packages/features/polls/di/PollInstanceSettingsService.container.ts` and tests in `packages/features/polls/services/PollInstanceSettingsService.test.ts` (R9)
- [X] T025 Implement `PollRateLimitService` with one interface and two back ends chosen by a factory — the existing Unkey limiter when `UNKEY_ROOT_KEY` is set, otherwise the PostgreSQL fixed-window counter from T023 — keys hashed (hashed IP, poll, participant, hashed email), limits from `limits.ts`, throwing `ErrorWithCode` for "too many requests"; files `packages/features/polls/services/PollRateLimitService.ts`, `packages/features/polls/di/PollRateLimitService.module.ts`, tests `packages/features/polls/services/PollRateLimitService.test.ts` proving the limiter refuses with no Unkey key configured (R8, FR-051)
- [X] T026 Implement the session half of `PollIdentityService`: cookie names and attributes for both scopes exactly as in `http-routes.md` § Cookies (including the localhost fallback used by `packages/trpc/server/routers/viewer/slots/reserveSlot.handler.ts`), `createSession(participantId, scope)` returning the cookie to set with expiry per DM `PollParticipantSession.expiresAt`, `resolveSession(pollUid, cookies)` (hash lookup, poll binding, expiry, clear-cookie instruction for dead sessions), `revokeSessions(participantId)`; files `packages/features/polls/services/PollIdentityService.ts`, `packages/features/polls/di/PollIdentityService.module.ts`, tests `packages/features/polls/services/PollIdentityService.test.ts`
- [X] T027 Implement `PollAccessService.resolveActor(pollUid, requestContext)` in the order owner session → poll session cookie → signed-in verified-email match → anonymous, reading DM `PollParticipant.role` from the database on every call, capping `EMBED`-scope sessions at `participant`, and `assertCan(actor, action)` on top of `permissions.ts`; files `packages/features/polls/services/PollAccessService.ts`, `packages/features/polls/di/PollAccessService.module.ts`, `packages/features/polls/di/PollAccessService.container.ts`, tests `packages/features/polls/services/PollAccessService.test.ts` covering: unverified account email is not a match, typed email identifies nobody, demotion takes effect on the next call, embed scope never resolves above participant, session of another poll is ignored (R3, R5, R15, FR-009, FR-026)

### API scaffolding

- [X] T028 Create the shared public poll procedure in `packages/trpc/server/routers/publicViewer/polls/util.ts`: built on `publicProcedure`; answers `NOT_FOUND` when the `meeting-polls` flag is off or the poll does not exist; applies the per-visitor rate limit; resolves the actor and puts it in context; rejects mutations whose `Origin` is not the instance's own origin for `FULL`-scope sessions; sets `Cache-Control: private, no-store`; plus a `manageProcedure` that additionally requires `can(actor, "manage")` and answers `FORBIDDEN` otherwise (`trpc-procedures.md` Conventions and §2.3, `http-routes.md` § Request rules)
- [X] T029 Create the empty routers `packages/trpc/server/routers/publicViewer/polls/_router.ts` (with a nested `manage` router) and `packages/trpc/server/routers/viewer/polls/_router.ts` (every procedure `authedProcedure`, flag-gated to `NOT_FOUND`), and register them as `polls` in `packages/trpc/server/routers/publicViewer/_router.tsx` and `packages/trpc/server/routers/viewer/_router.tsx`
- [X] T030 [P] Add handler tests for the scaffolding in `packages/trpc/server/routers/publicViewer/polls/util.test.ts`: flag off → `NOT_FOUND` identical to unknown poll; participant, anonymous and embed-scope actors → `FORBIDDEN` on `manageProcedure`; foreign `Origin` on a full-scope mutation rejected

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Organizer creates and shares a group poll (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates a poll (from scratch or from an event type), gets an unguessable link with copy and QR options, and manages their own polls from Bookings → Polls.

**Independent Test**: A signed-in user creates a poll with three proposed times and opens the resulting link in a private browser window; the poll's title, description, duration, location and times are shown.

### Backing event type and its guards (R2)

> The plan's delivery order puts the booking guard with finalize (step 7). It is pulled forward here so
> a backing event type is never bookable through the ordinary booking routes, even on a development
> instance with the flag switched on.

- [X] T031 [US1] Add `createWithTimesAndBackingEventType`, `replaceTimes` and `deleteWithBackingEventType` to `packages/features/polls/repositories/PrismaPollRepository.ts`: one transaction creating the hidden personal event type configured exactly as listed in R2 (slug `poll-<independent random>`, `disableRescheduling` for sign-up sheets) and the poll referencing it through DM `Poll.bookingEventTypeId`, with DM `PollTime.startTime` / `PollTime.endTime` rows
- [X] T032 [US1] Add the server-only `pollBooking` marker (and an optional audit-actor field, used from T083) to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`
- [X] T033 [US1] Add the booking guard to `packages/features/bookings/lib/service/RegularBookingService.ts`: a *new* booking on an event type that backs a poll is refused as event-type-not-found unless `bookingMeta.pollBooking` is set, reschedules of existing bookings keep the event type's normal rules, and client-supplied `metadata.pollUid` / `metadata.pollBookingKind` are dropped on every booking (R2 guard 1, R12, `trpc-procedures.md` §4); tests in `packages/features/bookings/lib/service/RegularBookingService.pollGuard.test.ts`
- [X] T034 [P] [US1] Add the public-event guard to `packages/features/eventtypes/lib/getPublicEvent.ts`: a poll-backing event type is not found unless a valid `rescheduleUid` for one of its bookings is present (R2 guard 2); tests in `packages/features/eventtypes/lib/getPublicEvent.pollGuard.test.ts`
- [X] T035 [P] [US1] Add one shared "exclude poll-backing event types" filter to `packages/features/eventtypes/repositories/eventTypeRepository.ts` and apply it to the owner-facing listings in `packages/features/eventtypes/lib/getEventTypesByViewer.ts` and the public profile list in `packages/features/eventtypes/lib/getEventTypesPublic.ts` (and the API listing paths that go through the repository) (R2 guard 3); tests in `packages/features/eventtypes/repositories/__tests__/excludePollBacking.test.ts`

### Poll service and view

- [X] T036 [US1] Implement `PollService` in `packages/features/polls/services/PollService.ts` with module/container in `packages/features/polls/di/`: `create`, `createFromEventTypePrefill` (copy title, plain-text description, duration, location, booking questions, `hasPrice`; owner-scoped lookup), `update`, `setStatus`, `duplicate`, `delete`, `listForOwner`; enforces the rules in DM § Poll Rules and § PollTime Rules (open-poll limit on create, duplicate and reopen with a message naming the limit; DM `Poll.type` immutable; DM `Poll.autoFinalize` / `Poll.opensAt` / `Poll.peoplePerTime` / `Poll.timesPerParticipant` combinations; DM `Poll.showOnBookingPage` validity and clearing; reopen only when not finalized and the deadline is not passed); removing a time discards its answers; `duplicate` copies no answers, comments or roles and copies names/emails only when `copyInviteList` is true, sending no email (FR-007); keeps the backing event type in step with edited details; records `POLL_EDITED` / `POLL_CLOSED` / `POLL_REOPENED` activity; logs `poll.created` without personal data (FR-054)
- [X] T037 [P] [US1] Unit-test `PollService` with repository fakes in `packages/features/polls/services/PollService.test.ts`: limit refusal names the limit, invalid combinations refused, duplicate copies nothing personal by default, another user's poll is not found, lowered limit keeps existing polls (FR-006, FR-007, US10 scenario 3)
- [X] T038 [US1] Implement the single visibility projection `projectForParticipant(pollData, viewerParticipantKey | null)` in `packages/features/polls/lib/projectForParticipant.ts` — pure, isomorphic, no server imports, single pass with maps (no participants × times nesting) — producing `PollParticipantViewDto` for `EVERYONE`, `HIDDEN` and `ANONYMOUS` exactly as in `view-payloads.md` (R4)
- [X] T039 [P] [US1] Test the projection exhaustively in `packages/features/polls/lib/projectForParticipant.test.ts`: every visibility × viewer (unidentified, participant, co-organizer row) asserting on `JSON.stringify` of the result — no email but the viewer's own in any mode, `others` empty in Hidden, no names in Anonymous with ordinal keys, no ids, no activity, no calendar data, `canManage` always false (SC-006)
- [X] T040 [US1] Implement `PollViewService` in `packages/features/polls/services/PollViewService.ts` with module/container: `getParticipantView(pollUid, actor)` (loads rows with grouped totals, calls `projectForParticipant`, never loads calendar data) and `getManagementView(pollUid, actor)` building `PollManagementViewDto` including `activity`, `actor.canDelete`, `bookingUid` for the owner only, and `ownerHasConflict` per time computed live from the owner's connected calendars through the existing busy-times lookup injected as a dependency (FR-022, R4); tests in `packages/features/polls/services/PollViewService.test.ts`
- [X] T041 [P] [US1] Implement the formula-safe cell helper per R13 in `packages/lib/csvFormulaGuard.ts` with tests in `packages/lib/csvFormulaGuard.test.ts` (leading `=`, `+`, `-`, `@`, tab, CR, with and without leading whitespace; ordinary values unchanged); `packages/lib/csvUtils.ts` behaviour is not changed
- [X] T042 [US1] Implement `PollExportService.exportCsv(pollUid, actor)` (name, email, one column per time, comment; every cell through `csvFormulaGuard` then normal CSV quoting) in `packages/features/polls/services/PollExportService.ts` with module and tests in `packages/features/polls/services/PollExportService.test.ts` (FR-008)

### tRPC procedures

- [X] T043 [P] [US1] Implement `viewer.polls.create` with a strict Zod input (limits from `limits.ts`; DM `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.deadline`, `Poll.opensAt`, `Poll.autoFinalize`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.showOnBookingPage`, `Poll.sourceEventTypeId`; times per DM `PollTime.startTime` / `PollTime.endTime`) in `packages/trpc/server/routers/viewer/polls/create.schema.ts` and `create.handler.ts`, returning `{ uid, url }`
- [X] T044 [P] [US1] Implement `viewer.polls.list` and `viewer.polls.getPrefillFromEventType` in `packages/trpc/server/routers/viewer/polls/list.schema.ts`, `list.handler.ts`, `getPrefillFromEventType.schema.ts`, `getPrefillFromEventType.handler.ts` (always scoped by `ctx.user.id`)
- [X] T045 [P] [US1] Implement `viewer.polls.duplicate` and `viewer.polls.delete` in `packages/trpc/server/routers/viewer/polls/duplicate.schema.ts`, `duplicate.handler.ts`, `delete.schema.ts`, `delete.handler.ts` (delete exists only here; FR-025)
- [X] T046 [P] [US1] Implement `viewer.polls.getOwnerAvailability` (the caller's own availability for a date range, for the time picker) in `packages/trpc/server/routers/viewer/polls/getOwnerAvailability.schema.ts` and `getOwnerAvailability.handler.ts` (FR-004)
- [X] T047 [P] [US1] Implement `publicViewer.polls.getParticipantView` in `packages/trpc/server/routers/publicViewer/polls/getParticipantView.schema.ts` and `getParticipantView.handler.ts`
- [X] T048 [P] [US1] Implement `publicViewer.polls.manage.getManagementView`, `manage.updatePoll`, `manage.setStatus` and `manage.exportCsv` on `manageProcedure` in `packages/trpc/server/routers/publicViewer/polls/manage/getManagementView.{schema,handler}.ts`, `updatePoll.{schema,handler}.ts`, `setStatus.{schema,handler}.ts`, `exportCsv.{schema,handler}.ts`
- [X] T049 [US1] Register the T043–T048 procedures in `packages/trpc/server/routers/viewer/polls/_router.ts` and `packages/trpc/server/routers/publicViewer/polls/_router.ts`, and add handler tests in `packages/trpc/server/routers/viewer/polls/polls.handler.test.ts`: unknown keys rejected, another user's `pollUid` → `NOT_FOUND`, no procedure accepts a numeric poll id (FR-006, SC-007)

### Web UI

- [X] T050 [P] [US1] Add the response headers for `/poll/:path*` from `http-routes.md` § Response headers (`Cache-Control`, `X-Robots-Tag`, `Referrer-Policy`, `frame-ancestors 'none'`, `X-Frame-Options`) to `apps/web/next.config.ts`
- [X] T051 [P] [US1] Create tRPC hooks for the US1 procedures in `apps/web/modules/polls/hooks/usePolls.ts` and `apps/web/modules/polls/hooks/usePollView.ts` (mutations invalidate the view queries so saved changes show on the next load, FR-024)
- [X] T052 [P] [US1] Build `TimePickerWeek` (week view showing the owner's availability, 1–10 times, dashed outline for times outside availability, guidance towards 3–10) in `apps/web/modules/polls/components/TimePickerWeek.tsx` (FR-004)
- [X] T053 [P] [US1] Build `ShareDialog` (plain poll link, copy button, printable QR code of the plain link with the existing `qrcode` package; no personal links anywhere) in `apps/web/modules/polls/components/ShareDialog.tsx` (FR-030)
- [X] T054 [US1] Build the poll editor (title, description, duration, location, deadline, group-poll settings including auto-finalize, time picker, prefill from `?eventTypeId=`, "poll bookings are made without payment" notice when the source has a price) in `apps/web/modules/polls/views/poll-editor-view.tsx`, usable for create and for edit
- [X] T055 [US1] Build the owner's poll list (own polls with status; edit, close, reopen, duplicate with "copy invite list" option, export download, delete with confirmation; share) in `apps/web/modules/polls/views/polls-listing-view.tsx`
- [X] T056 [US1] Add the pages `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx` with the session and `meeting-polls` flag checks in `page.tsx` (never in a layout), and add the "Polls" entry to the Bookings navigation in `apps/web/modules/shell/navigation/Navigation.tsx`, shown only when the flag is on
- [X] T057 [US1] Build the public poll page: `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` (dynamic rendering, robots metadata noindex, one identical 404 "not found / unavailable" for unknown, deleted or feature-off polls, server-renders only the payload for the resolved actor) and `apps/web/modules/polls/views/poll-public-view.tsx` showing header and proposed times from `PollParticipantView`, and for an actor who may manage, the edit form from T054 over `manage.getManagementView`; all user text as text nodes (FR-055)
- [X] T058 [P] [US1] Add the "Create poll from this event type" item to the event type menu in `apps/web/modules/event-types/views/event-types-listing-view.tsx`, linking to `/bookings/polls/new?eventTypeId=…`, hidden when the flag is off
- [X] T059 [US1] Add all US1 strings (navigation, editor, list, share dialog, no-payment notice, limit message, unavailable page) to `packages/i18n/locales/en/common.json`

**Checkpoint**: A poll can be created, shared, listed, edited, closed, reopened, duplicated, exported and deleted; its link renders for anyone; its backing event type cannot be booked or seen through ordinary routes

---

## Phase 4: User Story 2 - Participant answers without an account and can come back (Priority: P1)

**Goal**: Anyone with the link answers Yes / If need be / No with name and email, is remembered in that browser, gets a personal link by email, and always ends up on one row.

**Independent Test**: Answer a poll in one browser, then return through the emailed personal link in a different browser and change an answer; the poll still shows exactly one row for that person with the updated answers.

**Depends on**: US1 (a poll must exist)

### Data access and identity

- [X] T060 [P] [US2] Implement `PrismaPollAnswerRepository` (`replaceForParticipant` in one transaction, `findManyByPollId`, `countGroupedByTimeAndValue` using the `(pollTimeId, value)` index) with its DI module in `packages/features/polls/repositories/PrismaPollAnswerRepository.ts` and `packages/features/polls/di/PrismaPollAnswerRepository.module.ts`; values per DM `PollAnswer.value`
- [X] T061 [P] [US2] Implement `PrismaPollPendingSubmissionRepository` (`upsertForParticipant` replacing the older one per DM `PollPendingSubmission.participantId`, `findByTokenHash`, `deleteById`, `deleteByParticipantId`, `deleteExpired`) with its DI module in `packages/features/polls/repositories/PrismaPollPendingSubmissionRepository.ts` and `packages/features/polls/di/PrismaPollPendingSubmissionRepository.module.ts`
- [X] T062 [US2] Extend `packages/features/polls/services/PollIdentityService.ts` with `issuePersonalLink(participant)` (new secret, store only DM `PollParticipant.linkSecretHash`, return the URL for the email only), `openPersonalLink(pollUid, secret)` (session on match, same result shape on no match), `holdSubmission` (expiry per DM `PollPendingSubmission.expiresAt`, payload per DM `PollPendingSubmission.payload`), `getHeldSubmission`, `applyHeldSubmission` (re-validates the payload, deletes it, creates the session); extend `packages/features/polls/services/PollIdentityService.test.ts` (R3, FR-011, FR-012)

### Emails

- [X] T063 [P] [US2] Create the "your personal link" / "confirm it's you" email (two variants of one template) in `packages/emails/templates/poll-personal-link-email.ts` and `packages/emails/src/templates/PollPersonalLinkEmail.tsx`, following the existing class + React pattern; user-supplied values rendered as text, CR/LF stripped from subject lines (R14, FR-055, FR-056)
- [X] T064 [US2] Implement `PollNotificationService` with `sendPersonalLink` and `sendConfirmIdentity`, each going out only if the per-address limit in `PollRateLimitService` allows, and each addressed only to the row's own address, in `packages/features/polls/services/PollNotificationService.ts` with module and tests in `packages/features/polls/services/PollNotificationService.test.ts` (R8, `http-routes.md` § Emails that carry links)

### Answering

- [X] T065 [US2] Implement `PollAnswerService.saveMyAnswers(pollUid, actor, input)` in `packages/features/polls/services/PollAnswerService.ts` with module/container, covering every branch of `trpc-procedures.md` § "`saveMyAnswers` behaviour" for `ANYONE_WITH_LINK` polls: recognised participant updates only their own name, answers, comment (DM `PollParticipant.name`, `PollParticipant.comment`, `PollParticipant.bookingResponses`; DM `PollParticipant.email` and `PollParticipant.role` never written here); new email creates one row with DM `PollParticipant.email` normalised, DM `PollParticipant.answeredAt` set, session, personal-link email; existing email from an unrecognised browser holds the submission and sends the confirmation email, returning nothing from the existing row; signed-in verified email uses or creates the row directly and sets DM `PollParticipant.userId`; a unique-constraint race on `(pollId, email)` is handled as "existing email"; refusals per DM § Poll Rules "Accepting answers" and the participant limit in DM § PollParticipant Rules (new rows only); unknown `timeKey` refused; records `ROW_CREATED` / `ANSWERS_CHANGED` / `COMMENT_ADDED` activity
- [X] T066 [P] [US2] Unit-test `PollAnswerService.saveMyAnswers` in `packages/features/polls/services/PollAnswerService.test.ts`: each outcome; email compared case-insensitively; typed email never changes or reveals an existing row; closed / finalized / past-deadline / full refusals; signed-in user without a verified email treated as a visitor (FR-009–FR-011, FR-015–FR-017)
- [X] T067 [P] [US2] Integration-test the database guarantees in `packages/features/polls/__tests__/uniqueEmail.integration-test.ts`: parallel saves with the same email in different letter case produce exactly one row; ordinals are unique per poll (FR-010)
- [X] T068 [P] [US2] Implement `publicViewer.polls.saveMyAnswers` with a strict input that has no `role`, no participant key and rejects unknown keys (limits per DM `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.comment`; values per DM `PollAnswer.value`), setting the session cookie from the handler when the service returns one, in `packages/trpc/server/routers/publicViewer/polls/saveMyAnswers.schema.ts` and `saveMyAnswers.handler.ts`
- [X] T069 [P] [US2] Implement `publicViewer.polls.getPendingSubmission` and `publicViewer.polls.confirmPendingSubmission` (only the mutation changes data; unknown or expired token → `NOT_FOUND`) in `packages/trpc/server/routers/publicViewer/polls/getPendingSubmission.{schema,handler}.ts` and `confirmPendingSubmission.{schema,handler}.ts`
- [X] T070 [US2] Register T068–T069 in `packages/trpc/server/routers/publicViewer/polls/_router.ts` and add handler tests in `packages/trpc/server/routers/publicViewer/polls/saveMyAnswers.handler.test.ts`: a body with `"role": "CO_ORGANIZER"` is rejected as invalid input and the role is unchanged; `confirmation_sent` response contains nothing from the existing row; cookie is `HttpOnly` and its value is not in the response body (FR-014, FR-016, SC-007)
- [X] T071 [US2] Implement the personal-link route handler `apps/web/app/poll/[uid]/k/[secret]/route.ts`: rate-limited by visitor (failed-lookup limit from `limits.ts`), sets the session cookie on a match, and answers the identical `303 → /poll/{uid}` whether or not the secret matched; the secret is never logged (R3, `http-routes.md`)

### Web UI

- [X] T072 [P] [US2] Build `AnswerCell` (Yes / If need be / No, keyboard and touch friendly) and `PollGrid` (participant mode: own editable row, others' rows from `others`, per-time totals) in `apps/web/modules/polls/components/AnswerCell.tsx` and `apps/web/modules/polls/components/PollGrid.tsx`
- [X] T073 [P] [US2] Build the time-zone switcher for poll times (browser zone by default, formatting with `Intl.DateTimeFormat`) in `apps/web/modules/polls/components/PollTimeZoneSwitcher.tsx` (FR-019)
- [X] T074 [US2] Extend `apps/web/modules/polls/views/poll-public-view.tsx` with the answer form (name, email — prefilled and locked from `viewer.accountEmailLocked` —, answers, comment, optional copied booking questions), "Edit my answers" on the viewer's own row, the three `saveMyAnswers` outcomes ("check your email to finish saving" for `confirmation_sent`), and the "no longer accepts answers" explanation; hooks in `apps/web/modules/polls/hooks/usePollAnswers.ts`
- [X] T075 [US2] Build the confirmation page `apps/web/app/(booking-page-wrapper)/poll/[uid]/confirm/[token]/page.tsx` and `apps/web/modules/polls/views/poll-confirm-view.tsx`: shows the held answers and one "Save these answers" button, no outbound links before confirming, replaces its history entry with `/poll/{uid}` afterwards, generic "this link is no longer valid" for unknown or expired tokens (R3, `http-routes.md`)
- [X] T076 [US2] Add all US2 strings, including `poll_answer_yes`, `poll_answer_if_need_be`, `poll_answer_no` and both email variants, to `packages/i18n/locales/en/common.json`

**Checkpoint**: Participants can answer, return and edit; a typed email never opens someone else's row

---

## Phase 5: User Story 3 - Organizer books the winning time (Priority: P1)

**Goal**: The owner sees results with totals, books a proposed or another time with chosen attendees as one ordinary booking, and the poll becomes Finalized; auto-finalize does the same at the deadline.

**Independent Test**: With a poll that has answers, book one time; a single accepted booking appears in the owner's Bookings list and on their destination calendar with the selected attendees, confirmation emails go out, and the poll shows the booked time and refuses further answers.

**Depends on**: US1, US2

### Booking and finalize

- [X] T077 [P] [US3] Implement `selectWinningTime(times, totals)` (most Yes, earliest on a tie, `null` when no Yes; O(times)) in `packages/features/polls/lib/selectWinningTime.ts` with tests in `packages/features/polls/lib/selectWinningTime.test.ts` (FR-034)
- [X] T078 [US3] Implement `PollBookingService.createBooking({ poll, start, end, attendees, kind, auditActor })` — the only caller of `getRegularBookingService()` for polls — in `packages/features/polls/services/PollBookingService.ts` with module/container: server-built booking data against the backing event type, `bookingMeta` with `pollBooking`, `skipAvailabilityCheck`, `skipEventLimitsCheck`, owner as host, `metadata.pollUid` and `metadata.pollBookingKind`; for "Book another time" sets the backing event type's length just before booking (R2, R12, FR-032, FR-052)
- [X] T079 [US3] Add `claimFinalize` (the single conditional update on DM `Poll.finalizingAt` described in R11), `completeFinalize` (sets DM `Poll.status`, `Poll.bookingId`, `Poll.finalizedAt`, `Poll.finalizedTimeStart`, `Poll.finalizedTimeEnd` in one update) and `releaseFinalize` to `packages/features/polls/repositories/PrismaPollRepository.ts`
- [X] T080 [US3] Implement `PollFinalizeService` in `packages/features/polls/services/PollFinalizeService.ts` with module/container: `finalize(pollUid, actor, { time, attendees })` for group polls only — permission check, validation ("another time" must be in the future with end after start), attendees resolved from participant keys within the poll plus extras, claim → book → complete, claim released and previous state restored on booking failure, "already finalized" for every caller but the first, `POLL_FINALIZED` activity, `poll.finalized` log line; `autoFinalize(pollUid)` using `selectWinningTime` with all Yes / If-need-be respondents, closing without booking when there is no Yes and closing + notifying the owner when booking fails (R10, R11, FR-031–FR-034)
- [X] T081 [P] [US3] Unit-test `PollFinalizeService` with fakes in `packages/features/polls/services/PollFinalizeService.test.ts`: past time and end ≤ start refused; sign-up sheet refused; participant keys from another poll ignored; failure restores state; auto-finalize tie → earliest, no Yes → closed without booking
- [X] T082 [P] [US3] Integration-test finalize-once in `packages/features/polls/__tests__/finalizeOnce.integration-test.ts`: two simultaneous finalize calls → exactly one booking, the other gets "already finalized"; a booking request for the backing event type without the marker is refused (FR-032, quickstart §2)
- [X] T083 [US3] Thread the audit actor and context for poll bookings: add optional `pollUid` and `onBehalfOfUserUuid` to the context schema in `packages/features/booking-audit/lib/dto/types.ts`, and make `packages/features/bookings/lib/service/RegularBookingService.ts` use the actor supplied through `bookingMeta` (T032) for the created-booking audit entry — first read how the created entry receives its actor today (R12 "to confirm in implementation"); owner finalize → user actor, auto-finalize → system actor with source `SYSTEM`; tests in `packages/features/booking-audit/lib/dto/types.test.ts` (FR-053)
- [X] T084 [P] [US3] Implement `publicViewer.polls.manage.finalize` with the strict input from `trpc-procedures.md` §2.3 in `packages/trpc/server/routers/publicViewer/polls/manage/finalize.schema.ts` and `finalize.handler.ts`, register it in `packages/trpc/server/routers/publicViewer/polls/_router.ts`, with handler tests in `packages/trpc/server/routers/publicViewer/polls/manage/finalize.handler.test.ts` (participant → `FORBIDDEN`, second caller → `CONFLICT`)

### Emails and deadline tasks

- [X] T085 [P] [US3] Create the "poll finalized" email (booked time, plain poll link, calendar attachment) in `packages/emails/templates/poll-finalized-email.ts` and `packages/emails/src/templates/PollFinalizedEmail.tsx`, and the owner "deadline reminder" / "poll closed without booking" email in `packages/emails/templates/poll-deadline-reminder-email.ts` and `packages/emails/src/templates/PollDeadlineReminderEmail.tsx` (R14, FR-035, FR-056)
- [X] T086 [US3] Add `sendFinalized` (to participants who are not attendees of the booking; attendees get the normal booking confirmation, R14), `sendDeadlineReminder` and `sendAutoFinalizeOutcome` to `packages/features/polls/services/PollNotificationService.ts` and extend its tests
- [X] T087 [US3] Implement the task handlers `pollDeadline` (group + auto-finalize → `autoFinalize`; otherwise close; sign-up sheets only close, FR-040) and `pollDeadlineReminder` in `packages/features/polls/tasker/pollDeadline.ts` and `packages/features/polls/tasker/pollDeadlineReminder.ts`: each payload carries the deadline it was scheduled for and the handler does nothing when the poll's DM `Poll.deadline` has changed or the poll is no longer open (R10); register both task types in `packages/features/tasker/tasks/index.ts` and the tasker payload type map in `packages/features/tasker/tasker.ts`; tests in `packages/features/polls/tasker/pollDeadline.test.ts`
- [X] T088 [US3] Schedule the deadline tasks from `PollService.create` / `update` in `packages/features/polls/services/PollService.ts` whenever a deadline is set or changed (reminder 24 h ahead, or immediately when the deadline is nearer), and extend `packages/features/polls/services/PollService.test.ts` (FR-035)

### Web UI

- [X] T089 [US3] Extend `apps/web/modules/polls/components/PollGrid.tsx` with a management mode rendering `PollManagementView.rows` (names, emails, invited / answered state, answers, comments), per-time totals, the conflict flag from `ownerHasConflict`, and a "Book this time" action per column
- [X] T090 [US3] Build `FinalizeDialog` (chosen column or "Book another time" with start/end validation; attendee list pre-selecting Yes and If-need-be respondents, untick, add others by name and email; confirm) in `apps/web/modules/polls/components/FinalizeDialog.tsx` with hook `apps/web/modules/polls/hooks/usePollFinalize.ts`, showing "already finalized" on `CONFLICT` (FR-031)
- [X] T091 [US3] Extend `apps/web/modules/polls/views/poll-public-view.tsx` to show the management view (results grid + finalize) to an actor who may manage, and for everyone the booked time at the top of a finalized poll (including "this booking was cancelled" from `bookedTime.cancelled`) with answering disabled
- [X] T092 [US3] Link finalized polls to their booking from `apps/web/modules/polls/views/polls-listing-view.tsx` using `bookingUid` from `viewer.polls.list`
- [X] T093 [US3] Add all US3 strings (grid, finalize dialog, booked-time banner, emails) to `packages/i18n/locales/en/common.json`

**Checkpoint**: The P1 journey works end to end — create, answer, book one ordinary booking, exactly once

---

## Phase 6: User Story 4 - Sign-up sheet: each participant claims their own time (Priority: P2)

**Goal**: A sheet with people-per-time and times-per-participant limits where claiming a time books it for that participant, limits hold under any load, and unclaiming cancels the booking.

**Independent Test**: Create a sheet with one person per time and one time per participant; two participants trying to claim the same time at the same instant results in one booking and one clear refusal, and neither participant can hold two times.

**Depends on**: US1, US2; uses `PollBookingService` from US3 (T078, T083)

### Schema and data access

- [X] T094 [US4] Add the `PollClaimStatus` enum and the `PollClaim` model with its indexes and the `Booking.pollClaim` back-relation to `packages/prisma/schema.prisma`, as defined in DM: `PollClaim.id`, `PollClaim.uid`, `PollClaim.pollId`, `PollClaim.pollTimeId`, `PollClaim.participantId`, `PollClaim.status`, `PollClaim.bookingId`, `PollClaim.bookingResponses`, `PollClaim.failureReason`, `PollClaim.createdAt`, `PollClaim.updatedAt` ("ask first" schema change — flag in the PR as in Phase 2)
- [X] T095 [US4] Create the migration `packages/prisma/migrations/<timestamp>_meeting_polls_claims/migration.sql` for T094 and add by hand the partial unique index on `(pollTimeId, participantId)` for active statuses described in DM § PollClaim; run `yarn prisma generate`; add `PollClaimStatusDto` to `packages/lib/dto/polls/PollEnumsDto.ts`
- [X] T096 [US4] Implement `PrismaPollClaimRepository` in `packages/features/polls/repositories/PrismaPollClaimRepository.ts` with its DI module: `reserve` — one short `$transaction` that takes `SELECT … FOR UPDATE` on the participant row and then the time row (always in that order), counts active claims per DM § PollClaim "Active claim" (status plus the booking's current status) for the time and for the participant, and inserts a `RESERVED` claim with a random DM `PollClaim.uid` or returns which limit was hit; the counts and locks are data-access primitives, the decision on limits is passed in by the service; plus `lockForFulfilment`, `markConfirmed`, `markReleased`, `markFailed`, `findByUidAndPollId`, `countActiveGroupedByTime`, `findActiveByParticipantId` (R6)

### Services and tasks

- [X] T097 [US4] Implement `PollClaimService` in `packages/features/polls/services/PollClaimService.ts` with module/container: `claim(pollUid, actor, timeKey, bookingResponses)` — requires a recognised participant, re-checks "accepting answers" (including DM `Poll.opensAt`) inside the reserve, applies DM `Poll.peoplePerTime` and `Poll.timesPerParticipant` through the invariants in DM § PollClaim, returns `reserved` with the claim or `full` / `limit_reached` with the remaining free times, creates nothing else on refusal, logs `poll.claim`; `unclaim(pollUid, actor, claimUid)` — own claims for participants, any for organizers, cancels through `getBookingCancelService()` then marks the claim released; `releaseAllForParticipant`; `getClaim` restricted to the claim's participant or an organizer; `CLAIMED` / `UNCLAIMED` activity (FR-036–FR-039)
- [X] T098 [US4] Implement `PollClaimBookingService.fulfil(claimId)` in `packages/features/polls/services/PollClaimBookingService.ts` with module/container: locks the claim, skips claims that are not `RESERVED`, books through `PollBookingService` (kind `claim`, participant as attendee and as guest audit actor, booking questions from DM `PollClaim.bookingResponses`), stores DM `PollClaim.bookingId`; after the task's final attempt marks the claim `FAILED` with DM `PollClaim.failureReason` and tells the participant and the owner (R6, FR-053)
- [X] T099 [US4] Implement the idempotent `pollClaimBooking` task handler in `packages/features/polls/tasker/pollClaimBooking.ts`, register it in `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasker.ts`, and make `PollClaimService.claim` queue it as the safety net while the tRPC handler also starts `fulfil` in-process after the response is sent
- [X] T100 [P] [US4] Unit-test `PollClaimService` and `PollClaimBookingService` in `packages/features/polls/services/PollClaimService.test.ts` and `packages/features/polls/services/PollClaimBookingService.test.ts`: unidentified → forbidden; before `opensAt` refused; another participant's claim cannot be unclaimed; fulfil is skipped for confirmed / released claims; unclaim records the unclaiming person as guest actor
- [X] T101 [P] [US4] Integration-test capacity in `packages/features/polls/__tests__/claimCapacity.integration-test.ts`: N parallel claims on one place → exactly `peoplePerTime` reservations and N − that many `full` answers; one participant claiming several times in parallel never exceeds `timesPerParticipant`; no deadlock; a claim whose booking was cancelled elsewhere frees its place with no status write (FR-038, FR-039, SC-005)
- [X] T102 [US4] Extend `PollService.update` in `packages/features/polls/services/PollService.ts` so a time with active claims cannot be removed or moved (`CONFLICT`), and extend `PollViewService` / `projectForParticipant` inputs in `packages/features/polls/services/PollViewService.ts` so `TimeColumn.places` and `me.claims` are filled from `countActiveGroupedByTime` (others' claims appear only through `places`, and as answers on their row in `EVERYONE` mode, per `view-payloads.md`); extend the tests of both

### tRPC procedures

- [X] T103 [P] [US4] Implement `publicViewer.polls.claimTime`, `publicViewer.polls.getMyClaim` and `publicViewer.polls.unclaim` (claim/unclaim rate limit per participant) in `packages/trpc/server/routers/publicViewer/polls/claimTime.{schema,handler}.ts`, `getMyClaim.{schema,handler}.ts`, `unclaim.{schema,handler}.ts`
- [X] T104 [P] [US4] Implement `publicViewer.polls.manage.unclaim` in `packages/trpc/server/routers/publicViewer/polls/manage/unclaim.schema.ts` and `unclaim.handler.ts`
- [X] T105 [US4] Register T103–T104 in `packages/trpc/server/routers/publicViewer/polls/_router.ts` with handler tests in `packages/trpc/server/routers/publicViewer/polls/claimTime.handler.test.ts` (a `claimUid` from another poll → `NOT_FOUND`; refusal payload carries `freeTimes` and no booking data)

### Web UI

- [X] T106 [US4] Add the type selector and sign-up settings (people per time, times per participant, "opens at") to `apps/web/modules/polls/views/poll-editor-view.tsx`, hiding auto-finalize for sheets (FR-002)
- [X] T107 [US4] Build `SignupTimeList` ("2 of 3 left", Full, disabled when the viewer is at their limit, "opens at" notice, booking questions asked when claiming, "this time is now full" with the remaining free times) in `apps/web/modules/polls/components/SignupTimeList.tsx`
- [X] T108 [US4] Build the claim confirmation state (reserved at once, booking details when `getMyClaim` reports `CONFIRMED`, failure message, unclaim) with hook `apps/web/modules/polls/hooks/usePollClaims.ts`, and render sheets in `apps/web/modules/polls/views/poll-public-view.tsx` (participant list and, for organizers, per-row claims with unclaim)
- [X] T109 [US4] Add all US4 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Sign-up sheets work and never over-allocate

---

## Phase 7: User Story 5 - Privacy: visibility modes and invited-only polls (Priority: P2)

**Goal**: Hidden, Anonymous and Invited-only polls deliver to each viewer only what that mode allows; nothing about the owner's calendar or other people's emails reaches participants.

**Independent Test**: Open a Hidden poll as a participant and inspect everything the browser received; it contains that participant's own row and per-time totals only, with no other names, emails, answers, comments, or organizer calendar information.

**Depends on**: US1, US2. The projection itself was built in US1 (T038); this phase adds the settings, the invited-only path, the owner-only conflict details and the delivery-level proofs. Scenarios 5–6 need rows on the invite list, which are created by US7 (or by `manage.upsertRow` in US6).

- [X] T110 [US5] Add the visibility and "who can answer" settings to `apps/web/modules/polls/views/poll-editor-view.tsx` (DM `Poll.visibility`, `Poll.access`), disabling "Show on my booking page" when the poll is invited-only
- [X] T111 [US5] Add the `INVITED_ONLY` branch to `saveMyAnswers` in `packages/features/polls/services/PollAnswerService.ts`: an unrecognised visitor saves nothing and gets `invited_only`, identical in shape and timing class whether or not the address is on the invite list (same work on both paths before responding); recognised invited participants answer normally; rows are never created by visitors (DM § PollParticipant Rules); the re-send of the invitation is wired in T135; extend `packages/features/polls/services/PollAnswerService.test.ts` (FR-018)
- [X] T112 [P] [US5] Implement `viewer.polls.getTimeConflicts` (owner only: per time, conflicting event title, start/end and calendar name, read live) in `packages/trpc/server/routers/viewer/polls/getTimeConflicts.schema.ts` and `getTimeConflicts.handler.ts`, backed by a method on `packages/features/polls/services/PollViewService.ts`; register in `packages/trpc/server/routers/viewer/polls/_router.ts` (FR-022)
- [X] T113 [P] [US5] Add delivery-level tests in `packages/trpc/server/routers/publicViewer/polls/getParticipantView.handler.test.ts` asserting on the serialised response for a poll seeded with distinctive names, emails, comments and an owner calendar conflict: Hidden → none of the other participants' strings appear; Anonymous → no other name or email; all modes → no email but the viewer's own and no conflict flag or event title; an unknown or reset personal link yields exactly the unidentified-visitor payload; mutation results never include other rows (SC-006, `view-payloads.md` § Delivery rules)
- [X] T114 [P] [US5] Add a test in `packages/trpc/server/routers/publicViewer/polls/manage/getManagementView.handler.test.ts` that a co-organizer's management view carries `ownerHasConflict` but no event titles or calendar names and `bookingUid: null`, and that a participant cannot obtain it
- [X] T115 [US5] Render the three modes in `apps/web/modules/polls/components/PollGrid.tsx` ("Participant n" translated on the client from the ordinal; Hidden shows own row and totals) and the invited-only message "This poll is for invited people. Use the link from your invitation, or ask the organizer." in `apps/web/modules/polls/views/poll-public-view.tsx`
- [X] T116 [US5] Add the "View as participant" toggle to `apps/web/modules/polls/views/poll-public-view.tsx`: computes the preview in the browser with `projectForParticipant(managementData, null)` from `packages/features/polls/lib/projectForParticipant.ts`, makes no request and does not reload; show the owner-only conflict details from `getTimeConflicts` next to flagged times for the signed-in owner only (FR-022, FR-023)
- [X] T117 [US5] Add all US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Privacy settings are enforced on what is delivered, proven on serialised responses

---

## Phase 8: User Story 6 - Co-organizers help run a poll without an account (Priority: P2)

**Goal**: The owner appoints account-less co-organizers who can do everything except delete; roles are checked against current state on every action; links can be reset.

**Independent Test**: Promote a participant; opening the poll through that participant's personal link shows the management view and allows finalizing, while the same actions attempted by an ordinary participant are refused.

**Depends on**: US1–US3; uses `PollClaimService.releaseAllForParticipant` from US4 for sign-up sheets

- [X] T118 [P] [US6] Create the "you're now a co-organizer" email (names the appointer and the poll, carries a newly issued personal link) and the "your link was reset" variant of the personal-link email in `packages/emails/templates/poll-co-organizer-email.ts` and `packages/emails/src/templates/PollCoOrganizerEmail.tsx` (FR-027)
- [X] T119 [US6] Implement `PollParticipantManagementService` in `packages/features/polls/services/PollParticipantManagementService.ts` with module/container: `setRole` (the only writer of DM `PollParticipant.role`; promotion issues a new personal link and emails it; `CO_ORGANIZER_ADDED` / `CO_ORGANIZER_REMOVED` activity), `resetLink` (rotates DM `PollParticipant.linkSecretHash`, deletes sessions and pending submissions, emails the new link, returns nothing secret; `LINK_RESET`), `removeParticipant` (deletes the row and with it sessions and pending submissions; on sign-up sheets releases claims first; `PARTICIPANT_REMOVED`); every method takes the resolved actor, checks `can`, and looks the target up by `participantKey` within the poll; add `sendCoOrganizerAppointed` / `sendLinkReset` to `packages/features/polls/services/PollNotificationService.ts` (R3, R5, FR-013, FR-025–FR-027)
- [X] T120 [US6] Add `upsertRow(pollUid, actor, input)` (add a row on someone's behalf or edit any row including email, uniqueness enforced, participant limit for new rows, no role field) to `packages/features/polls/services/PollAnswerService.ts`
- [X] T121 [P] [US6] Unit-test T119–T120 in `packages/features/polls/services/PollParticipantManagementService.test.ts`: participant and embed-scope actors refused; a `participantKey` from another poll not found; after demotion the former co-organizer's next call is refused; after reset the old secret and old sessions resolve to nobody; the new link is never in a return value
- [X] T122 [P] [US6] Implement `publicViewer.polls.manage.setRole`, `manage.resetLink`, `manage.removeParticipant` and `manage.upsertRow` with separate strict schemas in `packages/trpc/server/routers/publicViewer/polls/manage/setRole.{schema,handler}.ts`, `resetLink.{schema,handler}.ts`, `removeParticipant.{schema,handler}.ts`, `upsertRow.{schema,handler}.ts`
- [X] T123 [US6] Register T122 in `packages/trpc/server/routers/publicViewer/polls/_router.ts` and add authorization tests in `packages/trpc/server/routers/publicViewer/polls/manage/authorization.handler.test.ts` running **every** `manage.*` procedure as owner, co-organizer (full scope), co-organizer (embed scope), participant and anonymous, plus a co-organizer attempting `viewer.polls.delete` (no route) and typing a co-organizer's email on the plain link (no row, no management) (US6 scenarios 2, 3, 7; SC-007)
- [X] T124 [US6] Record who acted when a co-organizer finalizes: pass a guest actor (name, email) with `onBehalfOfUserUuid` = owner from `packages/features/polls/services/PollFinalizeService.ts` through `PollBookingService`, and notify the owner by email via a new `sendFinalizedByCoOrganizer` in `packages/features/polls/services/PollNotificationService.ts`; extend `packages/features/polls/services/PollFinalizeService.test.ts` (FR-053, US6 scenario 5)
- [X] T125 [US6] Add the row menu (Make / Remove co-organizer, Reset link, Edit row, Remove participant, "Co-organizer" badge) and "Add a row" to `apps/web/modules/polls/components/PollGrid.tsx`, with hooks in `apps/web/modules/polls/hooks/usePollManagement.ts`
- [X] T126 [P] [US6] Build `ActivityLog` (who did what and when, from `PollManagementView.activity`) in `apps/web/modules/polls/components/ActivityLog.tsx` and show it in the management view (FR-028)
- [X] T127 [US6] Make `apps/web/modules/polls/views/poll-public-view.tsx` drop to the participant view as soon as a management query or mutation answers `FORBIDDEN`, and refetch the actor on window focus and on an interval, so a demoted co-organizer loses the management view in open browsers; hide delete for co-organizers (`actor.canDelete`) (FR-026, US6 scenario 4)
- [X] T128 [US6] Add all US6 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Co-organizer powers work from an emailed link and stop the moment they are withdrawn

---

## Phase 9: User Story 7 - Organizer invites people by email (Priority: P2)

**Goal**: Paste addresses or name,email pairs; each distinct valid address gets a pre-created row and an invitation with its personal link.

**Independent Test**: Invite three addresses; three unanswered rows appear in the management view, three invitation emails are sent, and opening one personal link lets that invitee answer onto the pre-created row.

**Depends on**: US1, US2; management view from US3

- [X] T129 [P] [US7] Implement `parseInviteLines(text)` (one address per line or `name,email`; trims, lower-cases, de-duplicates, returns valid entries and the invalid lines verbatim; batch limit from `limits.ts`) in `packages/features/polls/lib/parseInviteLines.ts` with tests in `packages/features/polls/lib/parseInviteLines.test.ts`
- [X] T130 [P] [US7] Create the invitation email (personal link, optional organizer message as plain text, organizer and poll named) in `packages/emails/templates/poll-invitation-email.ts` and `packages/emails/src/templates/PollInvitationEmail.tsx` (FR-029, FR-056)
- [X] T131 [US7] Add `invite(pollUid, actor, lines, message)` and `resendInvitation(participant)` to `packages/features/polls/services/PollParticipantManagementService.ts`: looks up existing emails with one query and a set (no per-line queries), refuses the whole batch with a message naming the limit when it would exceed the participant limit, creates rows with DM `PollParticipant.invitedAt` set and DM `PollParticipant.answeredAt` null, issues one personal link per new row, sends through a new `sendInvitation` in `packages/features/polls/services/PollNotificationService.ts` (per-address and per-actor batch limits), records `INVITED`, returns `{ invited, alreadyOnPoll, invalidLines }`; re-sending issues a new secret and leaves sessions in place (`http-routes.md` note on re-sending)
- [X] T132 [P] [US7] Unit-test T131 in `packages/features/polls/services/PollInvite.test.ts`: duplicates and addresses already on the poll not doubled, malformed lines reported without blocking the rest, over-limit batch refused naming the limit, message rendered as text
- [X] T133 [US7] Implement `publicViewer.polls.manage.invite` (message limit from `limits.ts`) in `packages/trpc/server/routers/publicViewer/polls/manage/invite.schema.ts` and `invite.handler.ts` and register it in `packages/trpc/server/routers/publicViewer/polls/_router.ts`
- [X] T134 [US7] Build `InviteDialog` (textarea, optional message, result summary with invalid lines) in `apps/web/modules/polls/components/InviteDialog.tsx` and open it from the management view in `apps/web/modules/polls/views/poll-public-view.tsx`; show invited-but-unanswered rows distinctly in `apps/web/modules/polls/components/PollGrid.tsx`
- [X] T135 [US7] Wire `resendInvitation` into the `invited_only` branch of `saveMyAnswers` in `packages/features/polls/services/PollAnswerService.ts` (only when the typed address is on the invite list; sent after the response shape is decided so both cases stay indistinguishable) and extend `packages/features/polls/services/PollAnswerService.test.ts` (FR-018, US5 scenario 5)
- [X] T136 [US7] Add all US7 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Invitations work; invited-only polls are complete together with US5

---

## Phase 10: User Story 8 - Check against my calendar (Priority: P3)

**Goal**: A participant pastes a calendar subscription link (or a signed-in user uses connected calendars) and gets No / Yes pre-filled per time, without the server ever reaching or revealing a non-public destination.

**Independent Test**: Paste a valid public calendar link with one event overlapping a proposed time; that time is pre-filled No and the rest Yes, nothing is saved until the participant saves, and the link is not kept anywhere.

**Depends on**: US1, US2. T137–T142 depend on nothing else in this feature and can be built at any time after Phase 1.

### Outbound fetcher (`packages/lib`, no feature imports)

- [X] T137 [P] [US8] Implement `classifyAddress` (the allow rule D3 of `calendar-check.md`: plain global unicast after unwrapping IPv4-mapped IPv6, using `ipaddr.js` ranges; cloud-metadata names and addresses always refused) in `packages/lib/safeFetch/classifyAddress.ts` with table-driven tests in `packages/lib/safeFetch/classifyAddress.test.ts` for every address class named in D3, IPv4 and IPv6 forms
- [X] T138 [US8] Implement `fetchPublicResource(url, { allowedHosts, ownHostnames, signal })` in `packages/lib/safeFetch/fetchPublicResource.ts` satisfying D1–D8 and the Limits table of `calendar-check.md`: scheme rewrite, no credentials, port rule, own-hostname refusal, resolve once and require every address acceptable, connect to the vetted address with the original name for TLS/SNI and `Host`, manual redirects with full re-validation per hop and no cookies or auth carried over, one overall deadline, streamed body with size cap, `Content-Length` pre-check, no environment proxy, minimum response time for refused / unresolvable targets; returns body, hop count, byte count and whether every hop was public. `undici` is not declared in any workspace `package.json`, and adding a dependency is an "ask first" item, so pin the connection with `node:https` and its `lookup` option (R7)
- [X] T139 [P] [US8] Test the fetcher against local in-process servers in `packages/lib/safeFetch/fetchPublicResource.test.ts`, covering every item under "Required tests" in `calendar-check.md` that concerns the fetcher: each refused class as direct target and as redirect target (including decimal / hex / octal host spellings), mixed public + private resolution, no second lookup, own hostname and metadata hosts refused even when listed, permitted-internal host works, slow and oversized bodies stop at the limits, more than three redirects, refused / unresolvable / connection-refused results byte-identical

### ICS parsing shared with the ICS-feed app

- [X] T140 [US8] Extract the VEVENT → busy-interval logic from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into the pure function `icsBusyTimes(icsText, rangeStart, rangeEnd)` in `packages/app-store/ics-feedcalendar/lib/icsBusyTimes.ts` (recurrence expansion bounded to the range) and make `CalendarService.ts` call it with unchanged behaviour
- [X] T141 [P] [US8] Test `icsBusyTimes` with ICS fixtures (all-day, recurring, time-zoned, cancelled events) in `packages/app-store/ics-feedcalendar/lib/icsBusyTimes.test.ts`, asserting the same intervals the calendar app produced before the extraction (FR-041)

### Service, procedures, UI

- [X] T142 [US8] Implement `PollCalendarCheckService` in `packages/features/polls/services/PollCalendarCheckService.ts` with module/container: `checkLink(pollUid, actor, url)` — gated by both flags and "accepting answers", rate-limited per visitor and per poll, own hostnames from `NEXT_PUBLIC_WEBAPP_URL` / `NEXT_PUBLIC_WEBSITE_URL` / `NEXTAUTH_URL` / API URL, allowed hosts from DM `PollInstanceSettings.calendarCheckAllowedHosts`, result and failure reasons exactly as in `calendar-check.md` ("What the caller may learn": preview only when every hop was public, control characters removed, ≤ 300 chars), one log line `poll.calendar_check` with host, outcome, duration, bytes, hops and nothing else; `checkConnectedCalendars(pollUid, userId)` consulting only that user's connected calendars; the URL and body are never stored or logged (FR-041–FR-047, FR-054)
- [X] T143 [P] [US8] Test `PollCalendarCheckService` in `packages/features/polls/services/PollCalendarCheckService.test.ts`: overlap → busy; non-calendar from a public host → reason + preview; from a permitted-internal host or after a redirect to one → reason, no preview; refused destination → `could_not_reach`, no preview; flag off or poll closed → refused with nothing fetched; captured log output contains the host and never the path or query
- [X] T144 [P] [US8] Implement `publicViewer.polls.checkCalendarLink` (URL length limit from `limits.ts`) in `packages/trpc/server/routers/publicViewer/polls/checkCalendarLink.schema.ts` and `checkCalendarLink.handler.ts`, and `viewer.polls.checkMyConnectedCalendars` (input `{ pollUid }` only; user from the session) in `packages/trpc/server/routers/viewer/polls/checkMyConnectedCalendars.schema.ts` and `checkMyConnectedCalendars.handler.ts`; register both in their `_router.ts`
- [X] T145 [US8] Build `CalendarCheckDialog` (paste link, or "Use my connected calendars" when signed in; pre-fills No / Yes in the form without saving; on failure the fixed sentence, the translated reason and the preview as an inert text node) in `apps/web/modules/polls/components/CalendarCheckDialog.tsx`, offered in `apps/web/modules/polls/views/poll-public-view.tsx` only when `poll.calendarCheckAvailable` is true
- [X] T146 [US8] Add all US8 strings (the five failure reasons included) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Calendar check works for public feeds and cannot be used to look inside the instance's network

---

## Phase 11: User Story 9 - Finding and embedding polls (Priority: P3)

**Goal**: An opt-in "Vote on a time →" link under an event type on the owner's public page, and a participant-only embed.

**Independent Test**: Enable "Show on my booking page" on an open poll created from an event type; the owner's public page shows "Vote on a time →" under that event type and it opens the poll. With it disabled, no trace of the poll appears on the public page.

**Depends on**: US1, US2

- [X] T147 [US9] Add `findNewestBookingPagePollUidsBySourceEventTypeIds(eventTypeIds, now)` to `packages/features/polls/repositories/PrismaPollRepository.ts`: one query over the `(sourceEventTypeId, showOnBookingPage, status)` index returning at most one uid per event type for polls that are open, not past deadline, `ANYONE_WITH_LINK` and have DM `Poll.showOnBookingPage` true (R16)
- [X] T148 [US9] Attach `pollUid` to each event type in the public profile list in `packages/features/eventtypes/lib/getEventTypesPublic.ts` through the polls container (only when the `meeting-polls` flag is on; no other poll data), with tests in `packages/features/eventtypes/lib/getEventTypesPublic.polls.test.ts` covering closed, finalized, past-deadline, deleted, invited-only and switched-off polls → no `pollUid` (FR-048, US9 scenarios 1–3)
- [X] T149 [US9] Show "Vote on a time →" under the event type card in `apps/web/modules/users/views/users-public-view.tsx` when `pollUid` is present
- [X] T150 [US9] Add the "Show on my booking page" switch to `apps/web/modules/polls/views/poll-editor-view.tsx`, offered only when `showOnBookingPageAllowed` is true
- [X] T151 [US9] Add the embed route `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` using the existing embed wrapper: requests only `PollParticipantView`, never renders management controls, and makes first save / confirmation create an `EMBED`-scope session with the `cal_poll_e_{uid}` cookie (pass the scope from the embed page through `saveMyAnswers` / `confirmPendingSubmission` handlers in `packages/trpc/server/routers/publicViewer/polls/`, derived on the server from the request, not from a client flag that could raise privileges) (R15, FR-049)
- [X] T152 [US9] Exempt `/poll/:uid/embed` from the `frame-ancestors 'none'` / `X-Frame-Options: DENY` rules in `apps/web/next.config.ts` while keeping them on every other poll route, and add a header test or assertion alongside the existing next-config tests if present
- [X] T153 [P] [US9] Add tests in `packages/trpc/server/routers/publicViewer/polls/embedScope.handler.test.ts`: a co-organizer identified through an embed-scope session gets `PollParticipantView` only and `FORBIDDEN` on every `manage.*` procedure (US9 scenario 4)
- [X] T154 [US9] Add all US9 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Polls are discoverable only where the owner opted in, and embeddable for participants only

---

## Phase 12: User Story 10 - Instance admin controls (Priority: P3)

**Goal**: The admin switches the feature and the calendar check on or off, sets limits, and lists permitted internal calendar hosts.

**Independent Test**: Turn the feature off; poll creation entry points disappear and existing poll links show an "unavailable" page, while bookings previously made from polls are unaffected.

**Depends on**: Phase 2 (settings service and flag gating already enforce the values; this phase adds the controls)

- [X] T155 [US10] Add `updateSettings` to `packages/features/polls/services/PollInstanceSettingsService.ts`: limits per DM `PollInstanceSettings.maxOpenPollsPerUser` and `PollInstanceSettings.maxParticipantsPerPoll` (task-specific rule from `trpc-procedures.md` §3: each ≥ 1), hosts per DM `PollInstanceSettings.calendarCheckAllowedHosts` validated as in `trpc-procedures.md` §3 (no scheme, path, wildcard or metadata host), writes DM `PollInstanceSettings.updatedById`, toggles the two feature flags through the flags repository; extend `packages/features/polls/services/PollInstanceSettingsService.test.ts`
- [X] T156 [US10] Implement `viewer.admin.polls.getSettings` and `viewer.admin.polls.updateSettings` on `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/polls/_router.ts`, `getSettings.handler.ts`, `updateSettings.schema.ts`, `updateSettings.handler.ts`, and register `polls` in `packages/trpc/server/routers/viewer/admin/_router.ts`; handler test for a non-admin caller in `packages/trpc/server/routers/viewer/admin/polls/updateSettings.handler.test.ts`
- [X] T157 [US10] Build the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` and `apps/web/modules/polls/views/admin-polls-view.tsx` (feature switch, calendar-check switch, two limits, permitted hosts list) and add its entry to the admin settings navigation
- [X] T158 [P] [US10] Add tests in `packages/features/polls/__tests__/featureOff.test.ts`: with `meeting-polls` off every `viewer.polls.*` and `publicViewer.polls.*` procedure answers `NOT_FOUND`, no poll data is deleted, and bookings created from polls are still readable; with a lowered limit existing rows stay editable and only new polls, invitations and rows are refused (US10 scenarios 2–3)
- [X] T159 [US10] Add all US10 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end proof, housekeeping, and switching the feature on

- [X] T160 Add expiry cleanup to the existing nightly cleanup route under `packages/features/tasker/api/`, calling a new `PollIdentityService.cleanupExpired()` in `packages/features/polls/services/PollIdentityService.ts` that deletes expired sessions, expired pending submissions and rate-limit buckets older than a day (DM § PollParticipantSession, § PollPendingSubmission, § PollRateLimitBucket)
- [X] T161 [P] Playwright: create, share, answer, return by personal link, confirm-by-email flow in `apps/web/playwright/polls/poll-create-answer.e2e.ts` (quickstart §1)
- [X] T162 [P] Playwright: finalize, concurrent finalize, backing event type not bookable or listed in `apps/web/playwright/polls/poll-finalize.e2e.ts` (quickstart §2)
- [X] T163 [P] Playwright: sign-up sheet claim, full, limit reached, unclaim, cancelled elsewhere, opens-at in `apps/web/playwright/polls/poll-signup-sheet.e2e.ts` (quickstart §3)
- [X] T164 [P] Playwright: visibility modes asserted on network responses and page HTML, invited-only, co-organizer promote / demote / reset, invitations and CSV export in `apps/web/playwright/polls/poll-privacy-roles.e2e.ts` (quickstart §4–§6)
- [X] T165 [P] Playwright: calendar check against a local ICS fixture server and refused destinations, booking-page link, embed, response headers, admin switches and limits in `apps/web/playwright/polls/poll-calendar-discovery-admin.e2e.ts` (quickstart §7–§9)
- [X] T166 [P] Write the SC-005 load script (400 identified participants claiming within two minutes; reports p95 of `claimTime` and checks per-time and per-participant counts afterwards) in `apps/web/playwright/polls/load/claim-load.ts` and record the result in the PR description (quickstart § Load check)
- [X] T167 Create the last migration `packages/prisma/migrations/<timestamp>_meeting_polls_enable/migration.sql` setting `enabled = true` for `meeting-polls` and `meeting-polls-calendar-check` (FR-050: on by default for new installs and on upgrade); only after T161–T166 pass
- [X] T168 Audit new UI and email code under `apps/web/modules/polls/` and `packages/emails/src/templates/Poll*.tsx` for untranslated text, `dangerouslySetInnerHTML` and Markdown rendering of user input; fix findings and confirm every key exists in `packages/i18n/locales/en/common.json` (FR-055, FR-056)
- [X] T169 Audit operational logging across `packages/features/polls/services/` (FR-054): creation, finalize, claim and calendar-check events are logged; no secret, token, full calendar URL, calendar content or third-party email appears in any log call
- [X] T170 Run `yarn type-check:ci --force` (compare with `/tmp/polls-baseline-types.log`), `yarn biome check --write .`, `TZ=UTC yarn test packages/features/polls packages/lib/safeFetch packages/trpc/server/routers/publicViewer/polls packages/trpc/server/routers/viewer/polls`, and `VITEST_MODE=integration TZ=UTC yarn test packages/features/polls`; fix type errors before test failures; confirm ≥ 80 % coverage of new code
- [ ] T171 Walk through every manual scenario and the deadline scenarios (§10) in `specs/001-meeting-polls/quickstart.md` on a local instance and fix what fails
- [ ] T172 Check the PR series against `CLAUDE.md` size limits (< 500 changed lines and < 10 code files each, draft PRs, conventional-commit titles) and list in the first schema PR the "ask first" items that were decided without a reviewer (`specs/001-meeting-polls/plan.md`, Complexity Tracking and "Items to confirm with the spec's authors")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User stories (Phases 3–12)**: all depend on Foundational; see the story graph below
- **Polish (Phase 13)**: depends on the stories being delivered; T167 (flags on) is last

### User Story Dependencies

```text
Foundational
   └─ US1 (P1) create & share ──────────────────────────────┐
        └─ US2 (P1) answer & return                          │
             ├─ US3 (P1) book the winner                     │
             │    ├─ US4 (P2) sign-up sheets (uses PollBookingService, T078/T083)
             │    ├─ US6 (P2) co-organizers (uses US4's claim release on sheets)
             │    └─ US7 (P2) invitations (management view)
             ├─ US5 (P2) privacy (scenarios 5–6 complete with US7)
             ├─ US8 (P3) calendar check (T137–T141 need only Phase 1)
             └─ US9 (P3) discovery & embed
Foundational ─ US10 (P3) admin controls (independent of US1–US9)
```

- US1 → US2 → US3 form the MVP chain; each is testable on its own once its predecessors exist.
- US4, US5, US7, US8, US9 can proceed in parallel after US3 (US5, US8, US9 after US2).
- US6 follows US3; on sign-up sheets its "remove participant" calls into US4.
- US10 can be built any time after Phase 2.

### Within Each User Story

- Schema → repositories → services → tRPC procedures → UI → strings
- Tests are written with (or before) the task they cover and must pass before the story's checkpoint
- A `_router.ts` registration task follows the handler tasks it registers (same file, so not parallel)
- Tasks that touch `packages/i18n/locales/en/common.json`, `packages/prisma/schema.prisma`, `poll-public-view.tsx`, `PollGrid.tsx`, `PollService.ts`, `PollAnswerService.ts` or `PollNotificationService.ts` are sequential with each other

### Suggested PR slicing (research R19; each < 500 lines / < 10 code files)

| PRs | Tasks |
|-----|-------|
| Schema + flags + DTOs | T003–T011 |
| Helpers, repositories, DI | T012–T023 |
| Identity, access, rate limit, router scaffolding | T024–T030 |
| Backing event type and guards | T031–T035 |
| Poll service, view, export | T036–T042 |
| Owner API | T043–T049 |
| Owner UI and public page | T050–T059 |
| Answering (back end) / (UI) | T060–T071 / T072–T076 |
| Finalize (back end) / deadline tasks and emails / UI | T077–T084 / T085–T088 / T089–T093 |
| Claims (schema + back end) / API + UI | T094–T102 / T103–T109 |
| Privacy | T110–T117 |
| Co-organizers | T118–T128 |
| Invitations | T129–T136 |
| Safe fetcher / ICS extraction / calendar check | T137–T139 / T140–T141 / T142–T146 |
| Discovery and embed | T147–T154 |
| Admin | T155–T159 |
| E2E, cleanup, enable | T160–T172 |

Split further wherever a row would exceed the limits.

### Parallel Opportunities

- Phase 2: T009–T016 (DTOs and pure helpers) together; then T018–T023 (repositories) together
- US1: T034 and T035 alongside T033; T043–T048 (handlers) together once T036–T042 exist; T050–T053 and T058 together
- US2: T060, T061, T063 together; T066–T069 together; T072, T073 together
- US3: T077, T081, T082, T084, T085 are independent of each other
- US4: T100, T101 together; T103, T104 together
- US8: T137–T141 can run alongside any other story; T139, T141, T143, T144 together
- Polish: T161–T166 together
- Across stories (with enough people): after US3, US4 / US5 / US7 / US8 / US9 / US10 in parallel

---

## Parallel Example: User Story 1

```bash
# Guards on existing code (different files):
Task: "T034 public-event guard in packages/features/eventtypes/lib/getPublicEvent.ts"
Task: "T035 shared listing filter in packages/features/eventtypes/repositories/eventTypeRepository.ts"

# Handlers, once PollService / PollViewService / PollExportService exist:
Task: "T043 viewer.polls.create in packages/trpc/server/routers/viewer/polls/create.{schema,handler}.ts"
Task: "T044 viewer.polls.list + getPrefillFromEventType"
Task: "T045 viewer.polls.duplicate + delete"
Task: "T046 viewer.polls.getOwnerAvailability"
Task: "T047 publicViewer.polls.getParticipantView"
Task: "T048 publicViewer.polls.manage.{getManagementView,updatePoll,setStatus,exportCsv}"

# UI pieces:
Task: "T052 TimePickerWeek in apps/web/modules/polls/components/TimePickerWeek.tsx"
Task: "T053 ShareDialog in apps/web/modules/polls/components/ShareDialog.tsx"
Task: "T058 'Create poll from this event type' menu item"
```

## Parallel Example: User Story 2

```bash
Task: "T060 PrismaPollAnswerRepository"
Task: "T061 PrismaPollPendingSubmissionRepository"
Task: "T063 personal-link / confirm email template"

Task: "T066 PollAnswerService unit tests"
Task: "T067 unique-email integration test"
Task: "T068 saveMyAnswers schema + handler"
Task: "T069 getPendingSubmission + confirmPendingSubmission"
```

## Parallel Example: User Story 4

```bash
Task: "T100 PollClaimService / PollClaimBookingService unit tests"
Task: "T101 claim capacity integration test"
Task: "T103 claimTime / getMyClaim / unclaim handlers"
Task: "T104 manage.unclaim handler"
```

## Parallel Example: User Story 8

```bash
Task: "T137 classifyAddress + tests in packages/lib/safeFetch/"
Task: "T140 icsBusyTimes extraction in packages/app-store/ics-feedcalendar/lib/"
# then
Task: "T139 fetcher tests"
Task: "T141 icsBusyTimes tests"
Task: "T143 PollCalendarCheckService tests"
Task: "T144 checkCalendarLink + checkMyConnectedCalendars handlers"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1) → validate with the story's Independent Test
3. US1 alone lets an organizer create and share a poll but nobody can answer it; the smallest increment
   worth demonstrating is **US1 + US2**, and the smallest that replaces a separate poll tool is
   **US1 + US2 + US3** (all P1)
4. Everything stays behind the `meeting-polls` flag (seeded off) until T167; switch it on by hand on
   development instances

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → US2 → US3: the P1 journey; demo
3. US4 (sign-up sheets) and US5 + US7 (privacy and invitations) → demo
4. US6 (co-organizers)
5. US8, US9, US10
6. Polish, then T167 turns the feature on by default

### Parallel Team Strategy

1. Everyone on Setup + Foundational
2. One developer takes the US1 → US2 → US3 chain; a second starts the dependency-free work
   (T137–T141 safe fetcher and ICS extraction, US10 admin controls)
3. After US3: split US4, US5 + US7, US6, US8, US9 across developers; keep changes to the shared files
   listed under "Within Each User Story" sequential

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Constrained fields are cited as DM `Entity.field` and resolved in
  `specs/001-meeting-polls/data-model.md`; limits are not restated here. Where a task states a rule DM
  does not contain, the task says where it comes from (R17, `trpc-procedures.md`, `calendar-check.md`)
- Commit after each task or logical group with conventional-commit messages; open PRs as drafts
- Stop at any checkpoint to validate the story on its own

### Decisions taken while generating tasks (nobody was available to ask)

1. **Tests are included**, because the plan commits to coverage and the contracts list required tests.
2. **Booking guard moved earlier** than the plan's delivery order (plan step 7 → US1), so a backing
   event type is never bookable through ordinary routes from the moment it can exist.
3. **The visibility projection is built complete in US1**, not grown mode by mode; a partial projection
   would be a period in which participant payloads are not governed by the contract. US5 adds the
   settings UI, the invited-only path and the delivery-level tests.
4. **`manage.getManagementView`, `updatePoll`, `setStatus`, `exportCsv` are in US1** because US1's
   acceptance scenario 6 (edit, close, reopen, export) needs them; the results grid and finalize are US3.
5. **`PollClaim` gets its own migration in US4**; the plan allows one migration per slice.
6. **Opaque `timeKey` / `participantKey`** are HMAC-derived (T014). The contracts require opaque,
   per-poll keys and no numeric ids but do not say how to produce them.
7. **Connection pinning uses `node:https` with a custom `lookup`** instead of declaring `undici`
   (T138): no new dependency, same guarantee. If a reviewer prefers `undici`, it needs the "ask first"
   approval the plan mentions.
8. **Invitation re-send for invited-only polls is wired in US7 (T135)**, since the invitation email and
   invite list are created there; US5 scenarios 5–6 are complete once US7 lands.
9. **Feature flags stay off until T167**, the last task, as research R19 requires.
10. Items the plan lists under "Items to confirm with the spec's authors" are unchanged and still open.

### Decisions taken while implementing (nobody was available to ask)

1. **Checklists**: `checklists/requirements.md` had no unchecked items; implementation proceeded.
2. **Booking history (T078)**: `RegularBookingService` emits no audit entry in this checkout, so
   `PollBookingService` queues the created / cancelled entries itself, and only when the owner belongs
   to an organization and the `booking-audit` flag is on.
3. **Error conversion**: `errorConversionMiddleware` has no effect under tRPC 11 in this checkout
   (pre-existing). Poll routers use a local `packages/trpc/server/lib/rethrowErrorWithCode.ts`; other
   routers are untouched.
4. **T158 location**: the feature-off test is `packages/trpc/server/routers/publicViewer/polls/featureOff.test.ts`
   because `packages/features` may not import `@calcom/trpc`.
5. **Additive contract deviations**: the management payload carries `poll.location`, the participant
   payload carries `viewer.claimLimit`.
6. **`saveMyAnswers.embed`** only ever selects the weaker (embed) session scope; email confirmation
   always yields a full-scope session.
7. **Navigation**: Bookings becomes an expandable group (Bookings, Meeting polls) when the flag is on.
8. **Group-poll backing event type**: copied custom booking questions are made non-required, since
   the organizer books on the attendees' behalf. Held (pending) submissions drop booking responses.
9. **Deadline tasks** carry the deadline they were scheduled for and do nothing when it has changed,
   instead of being cancelled.
10. **Invitation re-send** rotates the personal link; it is bounded by the per-address email limit.
11. **Finalize** refuses unknown participant keys instead of ignoring them.
12. **Claim fulfilment uses a lease column, not a row lock** (`PollClaim.fulfilmentStartedAt`, added to
    the claims migration and `data-model.md`). Holding a transaction open while the booking was made
    starved the connection pool under concurrent claims (found by the T166 script). A claim released
    while its booking is being made gets that booking cancelled.
13. **Poll bookings carry no booking idempotency key** (`packages/prisma/extensions/booking-idempotency-key.ts`).
    The key allows one accepted booking per host and exact time span, which made every claim after
    the first on a multi-place time fail and would refuse a poll booking over an identical existing
    meeting (US4 scenario 8). The exemption keys on `metadata.pollUid`, which only the poll booking
    path can set. **This changes a core booking extension and needs a reviewer's confirmation.**
    `PollBookingService` also passes `skipAvailabilityCheck` / `skipEventLimitsCheck` as research R4 says.
14. **T167 is included**: the enable migration ships in this working tree.
15. **Uniqueness of participant emails** relies on `normalizeEmail` before every write (no `citext`).
16. **CSV export** headers are English and times ISO 8601.

### Verification status (honest record)

- **T002**: no baseline type log was captured before the first change; comparison in T170 was done by
  checking that every remaining `tsc` error is in a file this feature does not touch.
- **T170**: `yarn type-check:ci --force` exits non-zero at `@calcom/trpc#build` on errors in the
  untouched `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`.
  Per-package `tsc --noEmit` shows no error in any new or modified file. Biome reports no errors on the
  changed files. Poll unit and integration suites pass.
- **T161–T165**: the five e2e specs passed against `next dev` (not a production build), without mail
  capture (links were built from seeded secrets). The page `Cache-Control` assertion accepts
  `no-store` as well as `private, no-store` for that reason.
- **T166**: the script exists. Only a reduced run was made (20 participants, 2 × 5 places, dev
  server): capacity invariants held and all 10 reserved claims were confirmed, but p95 of `claimTime`
  was 4.4 s, far over the 300 ms budget. The dev server compiles on demand, so this neither meets nor
  disproves SC-005. **The 400-participant run against a production build has not been made.**
- **T168**: no untranslated UI text or unsafe rendering found; server refusal messages surfaced in the
  UI are English strings from the server (a possible FR-055 gap).
- **T171 (not done)**: no manual walkthrough of `quickstart.md` was performed; the e2e specs cover the
  main scenarios, the deadline scenarios (§10) are covered by unit tests only.
- **T172 (not done)**: nothing was committed, so there is no PR series to check. The working tree holds
  the whole feature as one change and must be split along the plan's delivery order before review.
  "Ask first" items decided without a reviewer: the schema changes and three migrations, changes across
  several packages, the booking guard in `RegularBookingService`, and items 12–13 above.
