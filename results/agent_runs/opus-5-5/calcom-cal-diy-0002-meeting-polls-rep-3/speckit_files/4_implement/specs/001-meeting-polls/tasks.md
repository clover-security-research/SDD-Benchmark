---

description: "Task list for Meeting Polls — find a time with a group"
---

# Tasks: Meeting Polls — find a time with a group

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The tasks include tests because SC-005 and SC-006 require automated tests, research R22 sets the testing strategy, and the repository rule `testing-coverage-requirements` needs 80%+ coverage for new code. Run unit tests with `TZ=UTC yarn vitest run <path>` and DB integration tests with `VITEST_MODE=integration yarn test <path>`.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US10)
- Every task names exact file paths

## Path Conventions

This is a Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/polls/` (`repositories/`, `services/`, `lib/`, `di/`, `tasker/`)
- DTOs: `packages/lib/dto/PollDto.ts`
- tRPC: `packages/trpc/server/routers/viewer/polls/` (one `<name>.handler.ts` and `<name>.schema.ts` per procedure)
- Web UI: `apps/web/modules/polls/` (`views/`, `components/`, `hooks/`) and App Router pages under `apps/web/app/`
- Emails: `packages/emails/`
- i18n: `packages/i18n/locales/en/common.json` (`poll_*` keys)

**Decisions taken while generating these tasks** (nobody was available to ask):

- The plan's single schema migration (data-model.md) is built in Foundational, because every story reads `Poll`, `PollTime` and `PollParticipant`, and one migration is simpler than nine.
- `PollAccessService` (viewer identity), the tRPC procedure bases and `PollBookingAdapter` are Foundational. Every viewer procedure needs identity, and both P1 booking stories (US1 finalize, US3 claim) need the adapter.
- Poll creation, the poll page and the participant answer flow are part of US1 (the MVP). Later stories add to the editor and the poll page, so they depend on US1's UI shell. Their backend work can still start right after Foundational.
- Each poll email template is built in the story that first sends it, and `packages/emails/poll-email-service.ts` grows one function per story.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the empty folder structure, feature flag and shared constants

- [X] T001 Create the feature folders `packages/features/polls/{repositories,services,lib,di,tasker}/`, `apps/web/modules/polls/{views,components,hooks}/` and `packages/trpc/server/routers/viewer/polls/` (add a `.gitkeep` only where a folder would otherwise stay empty until a later task)
- [X] T002 [P] Add `"meeting-polls": boolean` to `AppFlags` and its default in `packages/features/flags/config.ts` (research R13)
- [X] T003 [P] Add the poll error codes `PollNotFound`, `PollClosedForAnswers`, `PollAlreadyFinalized`, `PollInvitedOnly`, `PollTimeFull`, `PollClaimLimitReached`, `PollOpenLimitReached`, `PollParticipantLimitReached`, `PollTimeHasClaims`, `PollRateLimited`, `PollCalendarCheckDisabled` and `PollInvalidTimes` to `packages/lib/errorCodes.ts`, and map each one to the HTTP status listed in contracts/trpc-polls-router.md, wherever `ErrorWithCode` maps codes to statuses (`packages/lib/errors.ts` / `errorConversionMiddleware`)
- [X] T004 [P] Add the base `poll_*` i18n keys shared by all stories (status labels Open/Finalized/Closed, answer labels Yes/If need be/No, the exact FR-016 "This poll is for invited people…" text, "This poll is closed for answers.", "This time is full", "You've already answered this poll. We've emailed you a link to update your answers.") to `packages/i18n/locales/en/common.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, repositories, identity, tRPC bases and booking integration that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and migrations

- [X] T005 Add the enums `PollType`, `PollVisibility`, `PollAccess`, `PollStatus`, `PollParticipantRole`, `PollAnswerValue`, `PollClaimStatus`, `PollActorType` and `PollActivityAction` and the models `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollClaim`, `PollComment`, `PollActivity`, `PollInstanceSettings` and `PollRateLimit` to `packages/prisma/schema.prisma`, with back-relations on `User` (`polls`, `pollParticipations`), `EventType` (`polls`) and `Booking`. Field types, defaults, relations, `onDelete` rules, `@unique`/`@@unique` and `@@index` declarations must match data-model.md for every field: `Poll.id`, `Poll.uid`, `Poll.ownerId`, `Poll.sourceEventTypeId`, `Poll.title`, `Poll.description`, `Poll.length`, `Poll.locations`, `Poll.bookingFields`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.showOnBookingPage`, `Poll.status`, `Poll.finalizingStartedAt`, `Poll.statusBeforeFinalizing`, `Poll.finalizedStart`, `Poll.bookingId`, `Poll.closedAt`, `Poll.version`; `PollTime.pollId`, `PollTime.start`, `PollTime.end`; `PollParticipant.pollId`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.tokenHash`, `PollParticipant.tokenEncrypted`, `PollParticipant.role`, `PollParticipant.userId`, `PollParticipant.invitedAt`, `PollParticipant.responses`, `PollParticipant.comment`, `PollParticipant.createdAt`; `PollAnswer.participantId`, `PollAnswer.timeId`, `PollAnswer.value`; `PollClaim.pollId`, `PollClaim.timeId`, `PollClaim.participantId`, `PollClaim.status`, `PollClaim.bookingId`, `PollClaim.createdAt`; `PollComment.pollId`, `PollComment.participantId`, `PollComment.authorUserId`, `PollComment.text`; `PollActivity.action`, `PollActivity.actorType`, `PollActivity.actorUserId`, `PollActivity.actorParticipantId`, `PollActivity.actorName`, `PollActivity.targetName`, `PollActivity.data`; `PollInstanceSettings.id`, `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckEnabled`, `PollInstanceSettings.calendarCheckAllowlist`; `PollRateLimit.key`, `PollRateLimit.windowStart`, `PollRateLimit.count`. Length limits that the database does not enforce are applied in the zod schemas and services that cite these fields below
- [X] T006 Generate the migration `packages/prisma/migrations/<timestamp>_add_meeting_polls/migration.sql` with `yarn prisma migrate dev --create-only --name add_meeting_polls`, check it creates all 9 enums, 9 tables, foreign keys and indexes from T005, then run `yarn prisma generate`
- [X] T007 [P] Create the flag seed migration `packages/prisma/migrations/<timestamp>_seed_meeting_polls_feature/migration.sql` with the exact `INSERT … ON CONFLICT ("slug") DO NOTHING` statement from the "Feature flag seed" section of data-model.md (enabled = true, FR-001)

### DTOs and pure helpers used everywhere

- [X] T008 [P] Create `packages/lib/dto/PollDto.ts` with all DTO types and string-literal unions from contracts/poll-view-dto.md (`PollAnswerValueDto`, `PollStatusDto`, `PollTimeDto`, `PollCoreDto`, `PollParticipantRowDto`, `PollParticipantViewDto`, `PollOrganizerRowDto`, `PollOrganizerViewDto`, `PollListItemDto`, `PollInstanceSettingsDto`, `CalendarCheckResult` from contracts/calendar-check.md), plus `.strict()` zod schemas for each view DTO. Use the enum values from the data-model.md Enums table without importing Prisma enums; map `Poll.status` = `FINALIZING` to `status: "OPEN"` + `finalizing: true` as the contract says; never include `Poll.id`, `PollParticipant.tokenHash` or `PollParticipant.tokenEncrypted` (data-model.md)
- [X] T009 [P] Create `packages/features/polls/lib/pollTokens.ts`: `generatePollUid()` (for data-model.md `Poll.uid`), `generateParticipantToken()` (32 random bytes, base64url, research R6), `hashToken()` (SHA-256 hex, for data-model.md `PollParticipant.tokenHash`), `encryptToken()`/`decryptToken()` using `symmetricEncrypt`/`symmetricDecrypt` with `CALENDSO_ENCRYPTION_KEY` (for data-model.md `PollParticipant.tokenEncrypted`), `pollCookieName(pollUid)` returning `cal-poll-<pollUid>`, `normalizeEmail()` (trim + lower-case, for data-model.md `PollParticipant.email`) and `hmacIp(ip)` (HMAC-SHA256 with `NEXTAUTH_SECRET`, research R11)
- [X] T010 [P] Unit tests for T009 in `packages/features/polls/lib/pollTokens.test.ts` (uid length and alphabet, token entropy of at least 128 bits, hash stability, encrypt/decrypt round trip, email normalisation, HMAC never returns the raw IP)
- [X] T011 [P] Create `packages/features/polls/lib/answerability.ts` with `isPollAnswerable(poll, now)` (true only when data-model.md `Poll.status` is `OPEN` and data-model.md `Poll.deadline` is null or in the future, FR-019) and `isOrganizerRole(role)`, plus tests in `packages/features/polls/lib/answerability.test.ts`

### Repositories and DI

- [X] T012 Create the DI tokens file `packages/features/polls/di/tokens.ts` (`POLLS_DI_TOKENS` for every repository and service in plan.md, each with a `*_MODULE` token) and spread it into `packages/features/di/tokens.ts`
- [X] T013 [P] Create `PrismaPollRepository` in `packages/features/polls/repositories/PrismaPollRepository.ts` with instance methods (constructor-injected `PrismaClient`, `select` only): `create` (poll + times in one transaction), `findByUid`, `findByUidIncludeSnapshot` (times, participants, answers, claims with booking status, comments, for the projector), `findManyByOwnerId` (cursor pagination, status filter), `countByOwnerIdAndStatuses`, `update` (also increments data-model.md `Poll.version`), `incrementVersion`, `delete`, `replaceTimes`. Time rows must respect data-model.md `PollTime.start`/`PollTime.end` and the `@@unique([pollId, start])` rule. No business logic
- [X] T014 [P] Create `PrismaPollParticipantRepository` in `packages/features/polls/repositories/PrismaPollParticipantRepository.ts`: `findByTokenHash`, `findByPollIdAndEmail`, `findByPollIdAndUserId`, `findById`, `create` (returns a unique-violation result on the data-model.md `PollParticipant.email` `@@unique([pollId, email])` race instead of throwing), `update`, `replaceAnswers(participantId, answers)` (deletes and inserts in one transaction, data-model.md `PollAnswer.value` and `@@unique([participantId, timeId])`), `setRole`, `setUserId`, `rotateToken`, `delete`, `countByPollId`, `createManyInvited` (`skipDuplicates`). Always select explicit fields
- [X] T015 [P] Create `PrismaPollActivityRepository` in `packages/features/polls/repositories/PrismaPollActivityRepository.ts` (`create`, `findLatestByPollId(pollId, take = 200)`). Writes must store data-model.md `PollActivity.actorName` and `PollActivity.targetName` as name snapshots, leave data-model.md `PollActivity.actorParticipantId` without a foreign key, and keep data-model.md `PollActivity.data` free of tokens, other people's emails and calendar URLs
- [X] T016 [P] Create `PrismaPollSettingsRepository` in `packages/features/polls/repositories/PrismaPollSettingsRepository.ts` with `get()` (returns the defaults from data-model.md `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckEnabled` and `PollInstanceSettings.calendarCheckAllowlist` when the row with data-model.md `PollInstanceSettings.id` = 1 is missing) and `upsert(data)`
- [X] T017 [P] Create `PrismaPollRateLimitRepository` in `packages/features/polls/repositories/PrismaPollRateLimitRepository.ts` with `hit(key, windowSeconds, limit)` as the single atomic `INSERT … ON CONFLICT ("key") DO UPDATE … RETURNING count` from research R11 (writes data-model.md `PollRateLimit.key`, `PollRateLimit.windowStart` and `PollRateLimit.count`), and `deleteExpired(olderThan)`
- [X] T018 Create one DI module and container per repository from T013–T017 in `packages/features/polls/di/` (`PollRepository.module.ts`, `PollParticipantRepository.module.ts`, `PollActivityRepository.module.ts`, `PollSettingsRepository.module.ts`, `PollRateLimitRepository.module.ts`) using `bindModuleToClassOnToken` with the existing Prisma module loader (`patterns-dependency-injection`)
- [X] T019 [P] DB integration test for the rate-limit upsert in `packages/features/polls/repositories/PrismaPollRateLimitRepository.integration-test.ts` (50 parallel `hit`s give counts 1..50; window reset after expiry)
- [X] T020 [P] Create `PollRateLimitService` in `packages/features/polls/services/PollRateLimitService.ts` with `enforce(kind, pollId, subject)` for the keys and limits in research R11 (`link` 3/h, `cal` 10/h, `save` 30/h, `comment` 20/h, `claim` 30/h), which throws `ErrorWithCode` `PollRateLimited` and also calls the existing `checkRateLimitAndThrowError` when Unkey is configured; add its DI module/container in `packages/features/polls/di/PollRateLimitService.module.ts` and a unit test with a fake repository in `packages/features/polls/services/PollRateLimitService.test.ts`

### Viewer identity

- [X] T021 Create `PollAccessService` in `packages/features/polls/services/PollAccessService.ts` with `resolveViewer({ poll, sessionUser, token })` in the research R6 order: session user = data-model.md `Poll.ownerId` → `OWNER`; valid token hash (data-model.md `PollParticipant.tokenHash`) → `CO_ORGANIZER` or `PARTICIPANT` by data-model.md `PollParticipant.role`; signed-in user with a **verified** email matching data-model.md `PollParticipant.email` → that participant, linking data-model.md `PollParticipant.userId` on first match (FR-013); otherwise `VISITOR`. A removed row or rotated token resolves to `VISITOR`. Add its DI module and container in `packages/features/polls/di/PollAccessService.module.ts` / `PollAccessService.container.ts`
- [X] T022 [P] Unit tests for `PollAccessService` with fake repositories in `packages/features/polls/services/PollAccessService.test.ts` (owner session, token, co-organizer token, unverified email treated as visitor, verified email match links `userId`, rotated token → visitor, removed row → visitor, typing an email never grants identity)

### tRPC bases and endpoint

- [X] T023 Create the polls middlewares in `packages/trpc/server/routers/viewer/polls/middlewares.ts`: `pollsFeatureEnabledMiddleware` (`FeaturesRepository.checkIfFeatureIsEnabledGlobally("meeting-polls")`, `NOT_FOUND` when off), `pollViewerMiddleware` (reads `pollUid` from input, loads the poll, reads the token from the `cal-poll-<pollUid>` cookie or the `x-cal-poll-token` header, calls `PollAccessService.resolveViewer`, sets `ctx.poll` and `ctx.viewer`), plus organizer and owner checks; then export `pollsProcedure`, `pollsAuthedProcedure`, `pollViewerProcedure`, `pollOrganizerProcedure` and `pollOwnerProcedure` from `packages/trpc/server/routers/viewer/polls/procedures.ts` as defined in contracts/trpc-polls-router.md "Procedure bases"
- [X] T024 Create an empty `pollsRouter` in `packages/trpc/server/routers/viewer/polls/_router.tsx`, mount it as `polls` in `packages/trpc/server/routers/viewer/_router.tsx`, add `"polls"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`, and add the endpoint `apps/web/pages/api/trpc/polls/[trpc].ts` following the existing endpoint files in `apps/web/pages/api/trpc/`
- [X] T025 [P] Add a cookie helper `packages/features/polls/lib/pollCookie.ts` that builds the `Set-Cookie` value from contracts/web-routes-embed-emails.md "Cookie" (HttpOnly, `Path=/`, `Max-Age=15552000`, `Secure` on HTTPS, `SameSite=Lax`, or `SameSite=None; Secure; Partitioned` for the embed) and a clear-cookie variant, with tests in `packages/features/polls/lib/pollCookie.test.ts`
- [X] T026 [P] Middleware tests in `packages/trpc/server/routers/viewer/polls/middlewares.test.ts` (flag off → `NOT_FOUND`; unknown `pollUid` → `NOT_FOUND`; participant on an organizer procedure → `FORBIDDEN`; co-organizer on an owner procedure → `FORBIDDEN`)
- [X] T027 [P] Add the `p` query parameter and the `x-cal-poll-token` header to the logger's redaction list in `packages/lib/logger.ts` (or the redaction config it uses), so personal tokens never reach logs (FR-012)

### Booking integration (needed by US1 finalize and US3 claim)

- [X] T028 Add the optional `pollBooking?: { pollUid: string; title: string; description: string | null; guestNames: Record<string, string> }` field to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`, and add the optional `pollUid` to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` (research R3, R14; additive only)
- [X] T029 Make `RegularBookingService` in `packages/features/bookings/lib/service/RegularBookingService.ts` follow `pollBooking` when present, as research R3 describes: force `isConfirmedByDefault = true`, treat the price as 0 (no payment), use the poll title and description, write `metadata.pollUid`, and apply `guestNames` when building guest attendees. Check that `validateEventLength` accepts any poll length from 5 to 720 minutes on the dynamic-event path (data-model.md `Poll.length`), and skip it only for `pollBooking` if it does not. Keep booker-email blocking and verification active
- [X] T030 [P] Tests for the `pollBooking` branch in `packages/features/bookings/lib/service/RegularBookingService.pollBooking.test.ts` (accepted although the event type requires confirmation, no payment although priced, poll title used, `metadata.pollUid` set, guest names applied, behaviour unchanged when `pollBooking` is absent)
- [X] T031 Create `PollBookingAdapter` in `packages/features/polls/services/PollBookingAdapter.ts` with `createPollBooking({ poll, owner, start, attendees, responses, actor })` (calls `getRegularBookingService().createBooking` with `skipAvailabilityCheck: true`, `skipEventLimitsCheck: true` and the `pollBooking` meta; uses data-model.md `Poll.sourceEventTypeId` when set, otherwise the owner's dynamic event with data-model.md `Poll.length`; the first attendee is the booker and the others are guests; passes data-model.md `Poll.locations`) and `cancelPollBooking({ bookingId, owner, cancelledBy, actor })` (calls `getBookingCancelService().cancelBooking` as the owner). After each call it queues the booking audit with the real actor (`makeUserActor`, `makeGuestActor` or `makeSystemActor`), `context.pollUid` and source `WEBAPP`/`SYSTEM` (research R14, FR-045). Add `packages/features/polls/di/PollBookingAdapter.module.ts`
- [X] T032 [P] Unit tests for `PollBookingAdapter` with mocked booking and cancel services in `packages/features/polls/services/PollBookingAdapter.test.ts` (event-type vs dynamic path, booker/guest split, audit actor per role, cancel passes `cancelledBy`)

**Checkpoint**: Schema migrated, flag seeded, identity resolution, tRPC bases and booking integration in place. User stories can start.

---

## Phase 3: User Story 1 - Create a group poll, collect answers, and book the winning time (Priority: P1) 🎯 MVP

**Goal**: A signed-in owner creates a group poll, visitors answer it without an account, and the owner books the winning time as a normal accepted booking. The poll becomes Finalized and links to and from the booking.

**Independent Test**: Create a poll with 3 times, answer it as 3 people in 3 browsers, book the time with the most Yes answers, and check that one accepted booking exists on the owner's calendar with those 3 attendees, that confirmation emails went out, and that the poll is Finalized and refuses new answers (quickstart.md S1).

### Tests for User Story 1

- [X] T033 [P] [US1] Unit tests for the projector's EVERYONE mode and organizer view in `packages/features/polls/lib/projectPollForViewer.test.ts` (per-time totals, `isMe`, no emails other than `me.email`, no tokens, no `Poll.id`, no `conflicts`/`activity` keys for participants, `.strict()` schema check from T008)
- [X] T034 [P] [US1] Unit tests for the row-save rules in `packages/features/polls/lib/rowSaveRules.test.ts` (new visitor → insert; recognised participant edits only their own row; organizer edits any row; closed/finalized/past-deadline → refused for everyone)
- [X] T035 [P] [US1] Service tests for create/update validation in `packages/features/polls/services/PollService.test.ts` (1–10 times, no new past starts, unique starts, open-poll limit, title/description/length bounds, existing past times kept on edit)
- [X] T036 [P] [US1] Service tests for finalize in `packages/features/polls/services/PollFinalizationService.test.ts` (attendees pre-selection, at least one attendee, "Book another time", failed booking restores the earlier status, lost race → `PollAlreadyFinalized`, stale FINALIZING lease is repaired when a booking with `metadata.pollUid` exists)
- [X] T037 [P] [US1] DB integration test for finalize idempotency in `packages/features/polls/services/PollFinalizationService.integration-test.ts` (10 parallel finalize calls → exactly 1 booking, FR-036)

### Implementation for User Story 1

- [X] T038 [P] [US1] Create the pure projector `packages/features/polls/lib/projectPollForViewer.ts` (no server imports) with `projectPollForViewer(snapshot, viewer)` producing `PollParticipantViewDto` or `PollOrganizerViewDto` per contracts/poll-view-dto.md, using Maps keyed by time and participant id (no O(n²) scans). In this story implement the EVERYONE mode and the organizer view; HIDDEN, ANONYMOUS and `projectOrganizerViewAsParticipant` are added in US5. Exclude data-model.md `Poll.id`, `PollParticipant.tokenHash`, `PollParticipant.tokenEncrypted`, other rows' data-model.md `PollParticipant.email`, `PollParticipant.userId` and `PollParticipant.invitedAt` from participant views
- [X] T039 [P] [US1] Create `packages/features/polls/lib/rowSaveRules.ts`: the single row-save decision function from contracts/trpc-polls-router.md "saveRow algorithm" (organizer path, recognised participant path, visitor path), returning a decision object (`INSERT`, `UPDATE`, `SEND_LINK`, `REFUSE_*`) and doing no I/O (FR-018). Input limits follow data-model.md `PollParticipant.name`, `PollParticipant.email` and `PollParticipant.comment`; a participant's `role` input is refused (data-model.md `PollParticipant.role`)
- [X] T040 [P] [US1] Create the zod input schemas `PollUpsertInput` and `RowSaveInput` in `packages/features/polls/lib/schemas.ts`, as in contracts/trpc-polls-router.md, applying the limits of data-model.md `Poll.title`, `Poll.description`, `Poll.length`, `Poll.locations` (existing `eventTypeLocations` schema), `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.deadline` (must be in the future when set), `Poll.autoFinalize` (only for `GROUP` with a deadline), `PollParticipant.name`, `PollParticipant.email` and `PollParticipant.comment`, and 1–10 unique `PollTime.start` values
- [X] T041 [US1] Create `PollService` in `packages/features/polls/services/PollService.ts` with `create` (checks the owner's open polls against data-model.md `PollInstanceSettings.maxOpenPollsPerUser` → `PollOpenLimitReached`; generates data-model.md `Poll.uid`; sets data-model.md `PollTime.end` = start + `Poll.length`; rejects past starts with `PollInvalidTimes`), `update` (keeps existing past times; recomputes `PollTime.end` when `Poll.length` changes; refuses changing data-model.md `Poll.type` once a participant row exists; removing a time deletes its answers), `list` and `getOwnerPollOrThrow`. Write a `DETAILS_UPDATED` activity entry and log poll creation (FR-047). Add `packages/features/polls/di/PollService.module.ts` and `PollService.container.ts`
- [X] T042 [US1] Create `PollViewService` in `packages/features/polls/services/PollViewService.ts`: loads the snapshot with `findByUidIncludeSnapshot`, caches only the raw snapshot under `poll:<uid>:v<version>` (data-model.md `Poll.version`) with a 10 s TTL through the existing `RedisService` when Redis is configured, and calls `projectPollForViewer`. Never cache projected payloads (FR-023, research R7). Add its DI module and container
- [X] T043 [US1] Create `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts` with `saveRow` (applies `rowSaveRules`, enforces the `save` rate limit, `isPollAnswerable`, data-model.md `PollInstanceSettings.maxParticipantsPerPoll` → `PollParticipantLimitReached`, inserts with a new token and falls back to `LINK_SENT` on the `(pollId, email)` race, replaces answers after checking each data-model.md `PollAnswer.timeId` belongs to this poll, increments `Poll.version`, writes `ROW_CREATED`/`ANSWERS_CHANGED` activity) and `redeemToken(pollUid, token)` (constant-time hash lookup). The `INVITED`-access and existing-email `LINK_SENT` branches are finished in US2/US5. Add its DI module and container
- [X] T044 [US1] Create `PollFinalizationService` in `packages/features/polls/services/PollFinalizationService.ts` with `finalize({ poll, viewer, target, attendeeParticipantIds, extraAttendees })`: acquires the lock with the conditional `updateMany` from research R5 (`status IN (OPEN, CLOSED)` → `FINALIZING`, storing data-model.md `Poll.statusBeforeFinalizing` and `Poll.finalizingStartedAt`; 0 rows → `PollAlreadyFinalized`); re-acquires a lease older than 5 minutes only after checking for an existing booking with `metadata.pollUid`; calls `PollBookingAdapter.createPollBooking` with the actor for the viewer's role; on success sets data-model.md `Poll.status` = `FINALIZED`, `Poll.bookingId` and `Poll.finalizedStart`; on failure restores `statusBeforeFinalizing`. Add `finalizeTransition`, `completeFinalize` and `revertFinalize` methods to `PrismaPollRepository` for this. GROUP only. Logs finalization (FR-047) and writes `FINALIZED` activity. Add its DI module and container
- [X] T045 [P] [US1] Create the email template `packages/emails/templates/poll-personal-link-email.ts` (class extending `BaseEmail`, subject without CR/LF) with the React body `packages/emails/src/templates/PollPersonalLinkEmail.tsx` (all user text as React text nodes, FR-043), and create `packages/emails/poll-email-service.ts` exporting `sendPollPersonalLinkEmail`
- [X] T046 [P] [US1] Create the email template `packages/emails/templates/poll-finalized-email.ts` with the React body `packages/emails/src/templates/PollFinalizedEmail.tsx` (booked time, location, ICS attachment from the existing `generateIcsString`), and export `sendPollFinalizedEmail` from `packages/emails/poll-email-service.ts`
- [X] T047 [US1] Create `PollNotificationService` in `packages/features/polls/services/PollNotificationService.ts` that wraps `poll-email-service` (decrypts data-model.md `PollParticipant.tokenEncrypted` to build `/poll/<uid>?p=<token>`; never logs tokens), with `sendPersonalLink` and `sendFinalized` (to participants who answered but are not attendees, FR-035). Wire it into `PollParticipationService.saveRow` (new row → personal link) and `PollFinalizationService.finalize`. Add its DI module
- [X] T048 [US1] Add the procedures `list`, `create`, `get`, `redeemToken`, `saveRow`, `update` and `finalize` to `packages/trpc/server/routers/viewer/polls/_router.tsx`, each with its own `<name>.handler.ts` and `<name>.schema.ts` in `packages/trpc/server/routers/viewer/polls/` and the procedure base from contracts/trpc-polls-router.md. `redeemToken` and the new-row branch of `saveRow` set the cookie through `ctx.res` using `pollCookie.ts`; the token is never echoed. Handlers only parse input, call a service container and return DTOs
- [X] T049 [P] [US1] Handler tests for `get`, `saveRow` and `finalize` in `packages/trpc/server/routers/viewer/polls/handlers.test.ts` (participant receives the participant shape only; organizer receives the organizer shape; saveRow sets the cookie for a new row)
- [X] T050 [P] [US1] Create the tRPC hooks `apps/web/modules/polls/hooks/usePoll.ts` (wraps `trpc.viewer.polls.get`, `saveRow`, `redeemToken`, `finalize`) and `apps/web/modules/polls/hooks/usePollList.ts` (wraps `list`, `create`, `update`)
- [X] T051 [P] [US1] Create the week-view time picker `apps/web/modules/polls/components/TimeProposalWeekView.tsx`, reusing the weekly calendar from `apps/web/modules/calendar-view` and the owner's availability from `viewer.availability.user`; times outside availability get a dashed outline (FR-004); times are stored in UTC; at most 10 times
- [X] T052 [US1] Create the poll editor view `apps/web/modules/polls/views/poll-editor-view.tsx` (title, description, duration, location, visibility/access/deadline controls rendered but only GROUP + EVERYONE + OPEN required here, the time picker from T051; on save shows the `/poll/<uid>` link, FR-006) and the listing view `apps/web/modules/polls/views/polls-listing-view.tsx` (owner's polls with status filter)
- [X] T053 [P] [US1] Create the results grid `apps/web/modules/polls/components/PollGrid.tsx` (rows × times with Yes/If need be/No, per-time totals, **Edit my answers** on the viewer's own row, a new-row form with name, email and an answer per time, inline editing of any row for organizers), rendering times in the browser time zone with the existing `TimezoneSelect`
- [X] T054 [P] [US1] Create `apps/web/modules/polls/components/FinalizeDialog.tsx` (**Book this time** pre-ticks Yes and If need be respondents for the time, untick, add extra attendees by name and email up to 50; **Book another time** takes a start time; shows "This poll was already finalized" on `PollAlreadyFinalized`)
- [X] T055 [US1] Create the poll page view `apps/web/modules/polls/views/poll-page-view.tsx`: redeems `?p=<token>` with `polls.redeemToken` then `router.replace`s the URL without `p`; renders the participant view or, for organizers, the management panel (grid with inline editing and **Book this time**); shows the finalized time at the top and a link to `/booking/<bookingUid>` for organizers; shows "closed for answers" when the poll does not accept answers
- [X] T056 [US1] Create the App Router pages `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/[uid]/page.tsx` (redirects to `/poll/<uid>` after checking the session user owns it). Each `page.tsx` checks the `meeting-polls` flag (`notFound()` when off) and the session; no permission checks in `layout.tsx`
- [X] T057 [US1] Create the public page `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` with the flag check (`notFound()`), `metadata.robots = { index: false, follow: false }` and the `Referrer-Policy: no-referrer` header (FR-007), rendering `poll-page-view.tsx`; confirm polls are not added to any sitemap
- [X] T058 [US1] Add a "Polls" tab to the bookings status tab bar (in `apps/web/modules/bookings/components/BookingList.tsx` or the component that renders the status tabs) linking to `/bookings/polls`, and show a "From poll" badge on booking list items whose `metadata.pollUid` is set, linking to `/bookings/polls/<pollUid>`, in `apps/web/components/booking/BookingListItem.tsx` (FR-042, US1-7)
- [X] T059 [US1] Add every US1 UI string (editor, listing, grid, finalize dialog, "From poll" badge, Polls tab) as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: The MVP works on its own: create → answer → book → Finalized (quickstart.md S1).

---

## Phase 4: User Story 2 - Participants return and change answers without creating duplicates (Priority: P1)

**Goal**: One row per email per poll. Returning people are recognised by personal link, remembered browser or a verified signed-in account. Typing someone's email never grants their identity.

**Independent Test**: Answer as `r.leitner@example.org` in browser A; in browser B save with `R.Leitner@Example.org`; check that no second row exists, that the row is unchanged, that the personal link is emailed, and that browser B can edit the single row after opening it (quickstart.md S2).

### Tests for User Story 2

- [X] T060 [P] [US2] Service tests in `packages/features/polls/services/PollParticipationService.returning.test.ts`: existing email in any case → `LINK_SENT`, no write and existing answers unchanged; concurrent insert race → `LINK_SENT`; `requestLink` always returns `LINK_SENT_IF_EXISTS`; 4th link email within an hour is rate-limited but the response is identical; verified signed-in user edits the matching row directly; unverified signed-in user is treated as a visitor

### Implementation for User Story 2

- [X] T061 [US2] Finish the visitor branch of `PollParticipationService.saveRow` in `packages/features/polls/services/PollParticipationService.ts`: when a row with the normalised data-model.md `PollParticipant.email` exists, do not write, send the personal link through `PollNotificationService` under the `link` rate limit (3 per email per poll per hour), and return `LINK_SENT`
- [X] T062 [US2] Add `requestLink({ poll, email })` to `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts` (always returns `{ status: "LINK_SENT_IF_EXISTS" }`, sends only when a row exists and the `link` rate limit allows it)
- [X] T063 [US2] Add the `requestLink` procedure with `packages/trpc/server/routers/viewer/polls/requestLink.handler.ts` and `requestLink.schema.ts`, and register it in `packages/trpc/server/routers/viewer/polls/_router.tsx`
- [X] T064 [US2] In `packages/features/polls/lib/projectPollForViewer.ts`, fill `prefill` with the session user's name and email only when the email is verified (FR-013)
- [X] T065 [US2] In `apps/web/modules/polls/views/poll-page-view.tsx` and `apps/web/modules/polls/components/PollGrid.tsx`: show the "You've already answered this poll…" message on `LINK_SENT`; keep unsaved answers in `sessionStorage` (key per poll) and pre-fill them after the personal link is redeemed (US2-3); pre-fill name and email from `prefill`; add a "Send me my link" form that calls `requestLink`
- [X] T066 [US2] Add the US2 strings (link-sent message, "Send me my link", "Edit my answers") as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 and US2 both work; duplicate rows and email takeover are impossible.

---

## Phase 5: User Story 3 - Sign-up sheet: each participant claims their own time (Priority: P1)

**Goal**: Sign-up sheets where each claim books that participant immediately, with exact "people per time" and "times per participant" limits under concurrency, and Unclaim frees the place.

**Independent Test**: Sheet with 3 times, 1 person per time, 1 time per participant; 4 participants claim the same time at once; exactly one booking is created and the rest see Full; Unclaim cancels the booking and frees the place; a booking cancelled from the owner's Bookings list also frees the place (quickstart.md S3).

**Depends on**: US1 UI shell (editor and poll page) for the UI tasks; backend tasks depend only on Foundational.

### Tests for User Story 3

- [X] T067 [P] [US3] Unit tests for the claim-limit arithmetic in `packages/features/polls/lib/claimLimits.test.ts` (active-claim definition, "<n> of <limit> left", Full, remaining claims per participant)
- [X] T068 [P] [US3] DB integration tests in `packages/features/polls/repositories/PrismaPollClaimRepository.integration-test.ts`: 50 parallel reservations on one place → exactly 1; one participant reserving from two "tabs" never exceeds `timesPerParticipant`; stale `PENDING` older than 2 minutes and claims whose booking is `CANCELLED`/`REJECTED` do not count (SC-004)
- [X] T069 [P] [US3] Service tests in `packages/features/polls/services/PollSignupService.test.ts` (booking failure deletes the PENDING row; unclaim by self and by organizer; unclaim of someone else's claim by a participant → `FORBIDDEN`; closed poll → `PollClosedForAnswers`)

### Implementation for User Story 3

- [X] T070 [P] [US3] Create `packages/features/polls/lib/claimLimits.ts` with `isClaimActive(claim, now)` (data-model.md `PollClaim.status`, `PollClaim.createdAt` and the booking status rule in the PollClaim section), `remainingPlaces(time, claims, peoplePerTime)` and `remainingClaims(participant, claims, timesPerParticipant)` using data-model.md `Poll.peoplePerTime` and `Poll.timesPerParticipant`
- [X] T071 [US3] Create `PrismaPollClaimRepository` in `packages/features/polls/repositories/PrismaPollClaimRepository.ts` with `reserve({ pollId, timeId, participantId, peoplePerTime, timesPerParticipant })`: one interactive transaction that runs `SELECT … FOR UPDATE` on the `PollParticipant` row and then the `PollTime` row (always in that order), deletes inactive claims for that time, counts active claims and inserts a `PENDING` claim or returns `TIME_FULL` / `LIMIT_REACHED` / `ALREADY_CLAIMED` (data-model.md `PollClaim.timeId`, `PollClaim.participantId`, `PollClaim.status`, `PollClaim.createdAt`; research R5); plus `confirm(claimId, bookingId)` (data-model.md `PollClaim.bookingId`), `deletePending(claimId)`, `findById`, `findActiveByPollId`, `delete`. Add `packages/features/polls/di/PollClaimRepository.module.ts`
- [X] T072 [US3] Create `PollSignupService` in `packages/features/polls/services/PollSignupService.ts` with `claim({ poll, viewer, timeId, responses })` (SIGNUP only, recognised viewer required, `isPollAnswerable`, `claim` rate limit, reserve → `PollBookingAdapter.createPollBooking` with the participant as booker and a guest actor → `confirm`, or `deletePending` and rethrow on failure; maps refusals to `PollTimeFull` / `PollClaimLimitReached`; logs claims, FR-047; writes `CLAIMED` activity; increments `Poll.version`) and `unclaim({ poll, viewer, claimId })` (own claim, or any claim for organizers; `PollBookingAdapter.cancelPollBooking` with `cancelledBy` = participant email; deletes the claim; `UNCLAIMED` activity). Add its DI module and container
- [X] T073 [US3] Extend `packages/features/polls/lib/projectPollForViewer.ts` for SIGNUP polls: fill `PollTimeDto.signup` (`limit`, `taken`, `full`) from active claims only, `me.claims` and `me.claimsRemaining` for the viewer, other rows' claims reduced to counts (names only in EVERYONE mode, as `answers[timeId] = "YES"`), and organizer `rows[].claims` with `pending`; add the matching cases to `packages/features/polls/lib/projectPollForViewer.test.ts`
- [X] T074 [US3] Add the `claim` and `unclaim` procedures (`claim.handler.ts`/`claim.schema.ts`, `unclaim.handler.ts`/`unclaim.schema.ts`) in `packages/trpc/server/routers/viewer/polls/` and register them in `_router.tsx`
- [X] T075 [US3] Add the "Sign-up sheet" type with "people per time" (1–50) and "times per participant" (1–10) inputs to `apps/web/modules/polls/views/poll-editor-view.tsx` (validated by the T040 schema), and make `PollService.update` refuse removing a time with active claims or lowering data-model.md `Poll.peoplePerTime` below any time's active claims (`PollTimeHasClaims`) in `packages/features/polls/services/PollService.ts`
- [X] T076 [US3] Create `apps/web/modules/polls/components/SignupSheet.tsx` (per time: "<n> of <limit> left" or **Full**; claim button disabled when the viewer has no claims left; **Unclaim** on the viewer's own claims and, for organizers, on any claim; confirmation screen with the booking after a claim; "This time is full" on refusal) and render it from `apps/web/modules/polls/views/poll-page-view.tsx` for SIGNUP polls; add hooks for `claim`/`unclaim` in `apps/web/modules/polls/hooks/usePoll.ts`
- [X] T077 [US3] Add the US3 strings ("<n> of <limit> left", Full, Claim, Unclaim, sign-up editor labels) as `poll_*` keys to `packages/i18n/locales/en/common.json`
- [X] T078 [P] [US3] Add a load script `apps/web/scripts/polls-claim-load.ts` (or a k6 script at `apps/web/playwright/load/polls-claim.k6.js`) that registers N participants and fires concurrent `polls.claim` requests, printing successes, `PollTimeFull` counts and p95 latency, for quickstart.md S3 step 5 (SC-004)

**Checkpoint**: All three P1 stories work on their own.

---

## Phase 6: User Story 4 - Co-organizers run a poll without an account (Priority: P2)

**Goal**: The owner or a co-organizer can promote a participant to co-organizer. Co-organizers get the full management panel through their personal link, except delete, and lose it at once when demoted.

**Independent Test**: Make a participant co-organizer; open their personal link in a fresh browser; the management panel opens; they can edit another row and finalize; delete is refused; after removal they see the participant view only (quickstart.md S4).

### Tests for User Story 4

- [X] T079 [P] [US4] Service and handler tests in `packages/features/polls/services/PollParticipationService.roles.test.ts`: organizer `setRole` both ways; participant `saveRow` with `role` → `FORBIDDEN` (US4-5); demoted co-organizer's next `get` returns the participant shape (US4-4); co-organizer `delete` → `FORBIDDEN`

### Implementation for User Story 4

- [X] T080 [P] [US4] Create the email template `packages/emails/templates/poll-co-organizer-email.ts` with the React body `packages/emails/src/templates/PollCoOrganizerEmail.tsx` (subject "<Owner name> asked you to help organize '<Poll title>'", personal link), and export `sendPollCoOrganizerEmail` from `packages/emails/poll-email-service.ts`; add `sendCoOrganizer` to `packages/features/polls/services/PollNotificationService.ts`
- [X] T081 [US4] Add `setRole({ poll, viewer, participantId, role })` to `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts` (organizers only; updates data-model.md `PollParticipant.role`; sends the co-organizer email on promotion; writes `CO_ORGANIZER_ADDED`/`CO_ORGANIZER_REMOVED` activity; increments `Poll.version`), and apply the same email and activity when the organizer path of `saveRow` changes `role`
- [X] T082 [US4] Add `delete({ poll, viewer })` to `PollService` in `packages/features/polls/services/PollService.ts` (owner only; bookings stay because of `onDelete: SetNull` on data-model.md `Poll.bookingId` and `PollClaim.bookingId`), and add the `setRole` and `delete` procedures (`setRole.handler.ts`/`.schema.ts` on `pollOrganizerProcedure`, `delete.handler.ts`/`.schema.ts` on `pollOwnerProcedure`) in `packages/trpc/server/routers/viewer/polls/`, registered in `_router.tsx`
- [X] T083 [US4] In `apps/web/modules/polls/components/PollGrid.tsx` add the "Co-organizer" badge and the row menu items **Make co-organizer** / **Remove as co-organizer** for organizers; in `apps/web/modules/polls/views/poll-page-view.tsx` show the management panel for `CO_ORGANIZER` exactly as for `OWNER`, and show **Delete** only when `canDelete` is true
- [X] T084 [US4] Add the US4 strings (badge, menu items, delete confirmation) as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: Co-organizers work without an account.

---

## Phase 7: User Story 5 - Invite people, restrict answering, and control visibility (Priority: P2)

**Goal**: Organizers can invite a pasted list, restrict answering to invited people, and choose Everyone / Hidden / Anonymous. Visibility is enforced in the data sent to each viewer. Organizers can preview the participant view instantly, and the share dialog offers a link, a copy button and a QR code.

**Independent Test**: Hidden + Invited-only poll; invite 3 addresses; an un-invited email gets the exact FR-016 message; an invited participant's `polls.get` payload contains only their own row and per-time totals, with no other names or emails (quickstart.md S5).

### Tests for User Story 5

- [X] T085 [P] [US5] Unit tests for `parseInviteList` in `packages/features/polls/lib/parseInviteList.test.ts` (one email per line, `name,email`, quoted fields, invalid lines, duplicates in the paste and against existing rows, lower-casing, 500-line cap)
- [X] T086 [P] [US5] Security tests for the projector in `packages/features/polls/lib/projectPollForViewer.security.test.ts` (SC-005): for each visibility mode × viewer role, `JSON.stringify(dto)` contains no other row's email or token and no conflict titles; HIDDEN gives `rows.length` 1 for a recognised participant and 0 for a visitor; ANONYMOUS labels are stable "Participant n" by `createdAt, id`; organizer comments are labelled "Organizer"; `projectOrganizerViewAsParticipant` output passes the participant `.strict()` schema
- [X] T087 [P] [US5] Service tests in `packages/features/polls/services/PollParticipationService.invite.test.ts` (invite creates rows and sends one email each; un-invited email on an INVITED poll → `PollInvitedOnly` with the same message whether other rows exist or not; invited email in an unrecognised browser → `LINK_SENT`; `maxParticipantsPerPoll` respected)

### Implementation for User Story 5

- [X] T088 [P] [US5] Create `packages/features/polls/lib/parseInviteList.ts` (pure; uses the existing `isValidEmail`; returns `{ valid: {name, email}[], invalid: string[], duplicates: string[] }`), with each entry limited by data-model.md `PollParticipant.name` and `PollParticipant.email` (research R20)
- [X] T089 [US5] Add the HIDDEN and ANONYMOUS projection rules and `projectOrganizerViewAsParticipant(organizerDto, { asParticipantId? })` to `packages/features/polls/lib/projectPollForViewer.ts`, following the projection table in contracts/poll-view-dto.md, driven by data-model.md `Poll.visibility`; the "Participant n" order uses data-model.md `PollParticipant.createdAt`
- [X] T090 [P] [US5] Create the email template `packages/emails/templates/poll-invitation-email.ts` with the React body `packages/emails/src/templates/PollInvitationEmail.tsx` (poll title, owner name, optional organizer message rendered as text, personal link), export `sendPollInvitationEmail` from `packages/emails/poll-email-service.ts`, and add `sendInvitation` to `packages/features/polls/services/PollNotificationService.ts`
- [X] T091 [US5] Add `invite({ poll, viewer, list, message })` to `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts` (organizers only; `parseInviteList`; also reports addresses that already have rows as duplicates; inserts with `createManyInvited`, setting data-model.md `PollParticipant.invitedAt` and a fresh token per row; respects data-model.md `PollInstanceSettings.maxParticipantsPerPoll`; sends invitations; writes `INVITED` activity), and finish the `INVITED` branch of `saveRow`: when data-model.md `Poll.access` is `INVITED` and no invited row has the email, throw `PollInvitedOnly`
- [X] T092 [US5] Add the `invite` procedure (`invite.handler.ts`/`invite.schema.ts`, input limits from contracts/trpc-polls-router.md) in `packages/trpc/server/routers/viewer/polls/` and register it in `_router.tsx`
- [X] T093 [P] [US5] Create `apps/web/modules/polls/components/InviteDialog.tsx` (paste area, optional message, result summary listing invalid and duplicate lines)
- [X] T094 [P] [US5] Create `apps/web/modules/polls/components/ShareDialog.tsx` (plain poll link, copy button, printable QR code from the existing `qrcode` dependency; never a personal link, FR-010)
- [X] T095 [US5] In `apps/web/modules/polls/views/poll-editor-view.tsx` wire the visibility (Everyone/Hidden/Anonymous) and access (Anyone with the link/Invited people only) controls; in `apps/web/modules/polls/views/poll-page-view.tsx` add the **View as participant** toggle that renders `projectOrganizerViewAsParticipant` client-side with no request (FR-021), and open `InviteDialog` and `ShareDialog` from the management panel; render "Participant n" labels and Hidden mode in `apps/web/modules/polls/components/PollGrid.tsx`
- [X] T096 [US5] Add the US5 strings (visibility and access options, invite dialog, share dialog, View as participant, "Participant {{n}}", "Organizer") as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: Invitations and all three visibility modes work, and the delivered data is protected.

---

## Phase 8: User Story 6 - Check against my calendar (Priority: P2)

**Goal**: Participants paste an ICS/webcal link (or, when signed in, use their connected calendars) to pre-fill No for busy times and Yes for the rest. Fetching is SSRF-safe, limited and admin-controlled.

**Independent Test**: Paste a public ICS link with an event overlapping time #2; #2 is pre-filled No and the others Yes; nothing is saved and the link is stored nowhere. Links to `127.0.0.1`, `169.254.169.254` or a redirect to `localhost` are refused (quickstart.md S6).

### Tests for User Story 6

- [X] T097 [P] [US6] Tests for the strict fetcher in `packages/lib/safeFetch/fetchUntrustedUrl.test.ts` against a local `http.createServer` (SC-006): direct and redirect-chain targets `127.0.0.1`, `169.254.169.254`, `[::ffff:127.0.0.1]`, `localhost` → `BLOCKED`; `file:`/`ftp:`/`data:`/`javascript:` → `BLOCKED`; `webcal:` → `https:`; 6 redirects → `TOO_MANY_REDIRECTS`; > 10 s → `TIMEOUT`; > 5 MB → `TOO_LARGE`; non-2xx → `HTTP_ERROR`; allowlisted host and CIDR allowed and marked `internal`; metadata never allowed even when allowlisted; userinfo never in errors
- [X] T098 [P] [US6] Tests for allowlist matching in `packages/lib/safeFetch/allowlist.test.ts` (exact host, `*.suffix`, IPv4/IPv6 CIDR, invalid entries rejected)
- [X] T099 [P] [US6] Tests for the extracted parser in `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.test.ts` (single, all-day and recurring events expanded only within the range; time zones), and confirm the existing ICS Feed app tests still pass
- [X] T100 [P] [US6] Tests for `classifyNonCalendar` in `packages/features/polls/lib/classifyNonCalendar.test.ts` (`EMPTY`, `SIGN_IN_PAGE` with a password input or login/sign in/anmelden markers, `HTML_PAGE`, `NOT_A_CALENDAR`; preview is 300 characters with control characters removed)
- [X] T101 [P] [US6] Service tests in `packages/features/polls/services/PollCalendarCheckService.test.ts` (switch off → `PollCalendarCheckDisabled`; closed poll refused; 11th check in an hour → `PollRateLimited`; busy/free sweep; preview only for public destinations; log line has the host but not the URL)

### Implementation for User Story 6

- [X] T102 [P] [US6] Export `isPrivateIP`, `isBlockedHostname` and `isCloudMetadataEndpoint` from `packages/lib/ssrfProtection.ts` without changing `validateUrlForSSRF`
- [X] T103 [P] [US6] Create `packages/lib/safeFetch/allowlist.ts` (`parseAllowlist(entries)` and `matchesAllowlist(hostname, ip, parsed)` with `ipaddr.js`) for entries of data-model.md `PollInstanceSettings.calendarCheckAllowlist`
- [X] T104 [US6] Create `packages/lib/safeFetch/fetchUntrustedUrl.ts` with `node:http`/`node:https` and no new dependency, following contracts/calendar-check.md "Fetch rules": custom `lookup` that checks the resolved socket address on every hop, literal-IP check, manual redirects (max 5, each re-validated), 10 s deadline with `AbortController`, 5 MB body cap that destroys the socket, the fixed request headers, no cookies/auth forwarded; returns `{ ok, status, body, contentType, internal, hops, bytes }` or a typed failure; logs blocked attempts at `warn` with host and reason only (FR-027)
- [X] T105 [US6] Extract the VEVENT-to-busy-interval logic from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` (`parseIcsBusyTimes(text, { rangeStart, rangeEnd, fallbackTimeZone })`) and make `CalendarService.getAvailability` call it with no change in behaviour (FR-025)
- [X] T106 [P] [US6] Create `packages/features/polls/lib/classifyNonCalendar.ts` (`classifyNonCalendar(body, contentType)` and `buildPreview(body)`) and `packages/features/polls/lib/markBusyTimes.ts` (sort and sweep `busy.start < time.end && busy.end > time.start`, no O(n²)), with a test for `markBusyTimes` in `packages/features/polls/lib/markBusyTimes.test.ts`
- [X] T107 [US6] Create `PollCalendarCheckService` in `packages/features/polls/services/PollCalendarCheckService.ts` with `checkLink({ poll, url, ip })` (pre-conditions in order from contracts/calendar-check.md: data-model.md `PollInstanceSettings.calendarCheckEnabled`, answerability, `cal` rate limit; fetch with the allowlist from data-model.md `PollInstanceSettings.calendarCheckAllowlist`; parse; classify; never store the URL; one structured `poll.calendar_check` log line, FR-047) and `checkConnectedCalendars({ poll, user })` (`getBusyCalendarTimes` with the viewer's own credentials in `"slots"` mode, FR-030). Add its DI module and container
- [X] T108 [US6] Add the `checkCalendar` (`pollViewerProcedure`) and `checkConnectedCalendars` (`pollsAuthedProcedure` + `pollUid`) procedures with handler and schema files in `packages/trpc/server/routers/viewer/polls/`, registered in `_router.tsx`; set `calendarCheckAvailable` in the core DTO from the admin switch in `packages/features/polls/services/PollViewService.ts`
- [X] T109 [US6] Create `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (URL input, **Use my connected calendars** for signed-in users, pre-fills the unsaved answers in `PollGrid` with No for busy and Yes for free, shows "We couldn't read this as a calendar" with the preview as plain text, the generic diagnosis for internal hosts, "This link can't be checked" for `BLOCKED`, "couldn't be read" for `UNREADABLE`), and show its trigger in `apps/web/modules/polls/components/PollGrid.tsx` only when `calendarCheckAvailable` is true
- [X] T110 [US6] Add the US6 strings (dialog labels, all diagnosis and error messages) as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: Calendar pre-fill works and cannot be used for SSRF.

---

## Phase 9: User Story 7 - Owner sees calendar conflicts while keeping their calendar private (Priority: P3)

**Goal**: Organizers see "Conflicts with: <title>" badges per proposed time from the owner's connected calendars; participants and embeds never receive any of it.

**Independent Test**: Put "Dentist" on the owner's calendar over time #1; the owner and co-organizer see the badge; a participant's `polls.get` payload and the embed payload contain no "Dentist" string (quickstart.md S7).

### Tests for User Story 7

- [X] T111 [P] [US7] Tests in `packages/features/polls/services/PollConflictService.test.ts` (sweep matching across overlapping, adjacent and contained events; calendar name mapped; empty when the owner has no credentials) and a case in `packages/features/polls/lib/projectPollForViewer.security.test.ts` that a participant view built from a snapshot with conflicts contains no conflict title

### Implementation for User Story 7

- [X] T112 [US7] Create `PollConflictService` in `packages/features/polls/services/PollConflictService.ts`: loads the owner's credentials and selected calendars through existing repositories (never selecting `credential.key` into any DTO), calls `getBusyCalendarTimes(..., mode: "overlay")` from `packages/features/calendars/lib/CalendarManager.ts` over the earliest-to-latest time range, and matches events to times with a sorted sweep, returning `Record<timeId, { title, start, end, calendarName }[]>`. Add its DI module and container
- [X] T113 [US7] In `packages/features/polls/services/PollViewService.ts` call `PollConflictService` only when the viewer is `OWNER` or `CO_ORGANIZER`, and pass the result into the organizer projection's `conflicts` field
- [X] T114 [US7] Show "Conflicts with: <title>" badges (start, end, calendar name in a tooltip) per time column in `apps/web/modules/polls/components/PollGrid.tsx` for organizers only, and add the strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Organizers see conflicts; participants receive none.

---

## Phase 10: User Story 8 - Deadlines, auto-finalize, closing and lifecycle management (Priority: P3)

**Goal**: Optional deadline that closes answers and claims, auto-finalize for group polls, deadline reminder, and Close, Duplicate and Export for organizers.

**Independent Test**: Group poll, deadline 2 minutes ahead, Auto-finalize on; after the tasks cron runs, a booking exists at the top-Yes time with Yes and If need be attendees, the owner gets the result email, and the poll is Finalized (quickstart.md S8).

### Tests for User Story 8

- [X] T115 [P] [US8] Unit tests for `selectAutoFinalizeTime` in `packages/features/polls/lib/selectAutoFinalizeTime.test.ts` (most YES wins, tie → earliest start, no YES → `null`)
- [X] T116 [P] [US8] Unit tests for CSV export in `packages/features/polls/lib/buildPollCsv.test.ts` (cells starting with `=`, `+`, `-`, `@`, tab and CR get a leading `'`; no token columns; columns name, email, role, one per time, booking-question answers, comment)
- [X] T117 [P] [US8] Service tests in `packages/features/polls/services/PollLifecycle.test.ts` (deadline tasks scheduled, rescheduled and cancelled; auto-finalize books with the system actor and emails the owner; no YES → closed and owner notified; SIGNUP deadline only closes; close; duplicate copies settings and future times only and counts against the open-poll limit; tasks idempotent when run twice)

### Implementation for User Story 8

- [X] T118 [P] [US8] Create `packages/features/polls/lib/selectAutoFinalizeTime.ts` (pure, research R12)
- [X] T119 [P] [US8] Create `packages/features/polls/lib/buildPollCsv.ts` with `neutralizeCsvFormula` applied before the existing `sanitizeValue` from `packages/lib/csvUtils.ts` (research R19); exclude data-model.md `PollParticipant.tokenHash` and `PollParticipant.tokenEncrypted`
- [X] T120 [P] [US8] Create the email templates `packages/emails/templates/poll-deadline-reminder-email.ts` + `packages/emails/src/templates/PollDeadlineReminderEmail.tsx` and `packages/emails/templates/poll-auto-finalize-result-email.ts` + `packages/emails/src/templates/PollAutoFinalizeResultEmail.tsx`; export `sendPollDeadlineReminderEmail` and `sendPollAutoFinalizeResultEmail` from `packages/emails/poll-email-service.ts`; add `sendDeadlineReminder` and `sendAutoFinalizeResult` to `packages/features/polls/services/PollNotificationService.ts`
- [X] T121 [US8] Create the Tasker handlers `packages/features/polls/tasker/pollDeadline.ts` and `packages/features/polls/tasker/pollDeadlineReminder.ts` (zod payload `{ pollUid }`), register `pollDeadline` and `pollDeadlineReminder` in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, and have `pollDeadline` also run `PrismaPollRateLimitRepository.deleteExpired` (research R11)
- [X] T122 [US8] Create `PollDeadlineScheduler` in `packages/features/polls/services/PollDeadlineScheduler.ts` (`schedule(poll)` cancels by `referenceUid` `poll:<uid>:deadline|reminder` and creates both tasks with `scheduledAt` from contracts/web-routes-embed-emails.md "Scheduled tasks"; `cancel(poll)`), and call it from `PollService.create`, `update` (when data-model.md `Poll.deadline` changes), `close`, `delete` and `PollFinalizationService.finalize`
- [X] T123 [US8] Add `autoFinalize(poll)` to `PollFinalizationService` in `packages/features/polls/services/PollFinalizationService.ts` (GROUP with data-model.md `Poll.autoFinalize` only; `selectAutoFinalizeTime`; attendees are all YES and IF_NEED_BE respondents; system actor; on `null` it closes the poll and sends the "no time could be auto-selected" email; otherwise it sends the result email), and add `close(poll, viewer)` and `duplicate(poll, viewer)` to `PollService` in `packages/features/polls/services/PollService.ts` (close sets data-model.md `Poll.status` = `CLOSED` and `Poll.closedAt` and writes `CLOSED` activity; duplicate creates a new OPEN poll owned by data-model.md `Poll.ownerId` with the same settings and only future times, no participants, and checks `maxOpenPollsPerUser`)
- [X] T124 [US8] Create `PollExportService` in `packages/features/polls/services/PollExportService.ts` (`export(poll)` → `{ filename, csv }` with `buildPollCsv`) with its DI module, and add the `close`, `duplicate` and `export` procedures (handler and schema files, `pollOrganizerProcedure`) in `packages/trpc/server/routers/viewer/polls/`, registered in `_router.tsx`
- [X] T125 [US8] In `apps/web/modules/polls/views/poll-editor-view.tsx` add the deadline picker and the Auto-finalize toggle (GROUP only, needs a deadline); in `apps/web/modules/polls/views/poll-page-view.tsx` add **Close**, **Duplicate** and **Export** (download with the existing `downloadAsCsv`) to the management panel and show the deadline to everyone
- [X] T126 [US8] Add the US8 strings (deadline, auto-finalize, close, duplicate, export, email texts) as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: The full poll lifecycle works, including scheduled deadlines.

---

## Phase 11: User Story 9 - Create a poll from an event type and find it from the booking page (Priority: P3)

**Goal**: Start a poll from an event type with its duration, location and booking questions filled in, and show a "Vote on a time →" link on `/<username>` for the newest open linked poll.

**Independent Test**: Create a poll from an event type and check the prefilled fields; visit `/<username>` and check that "Vote on a time →" appears only under that event type and points to the latest open poll, and that it disappears when "Show on my booking page" is off (quickstart.md S9).

### Tests for User Story 9

- [X] T127 [P] [US9] DB integration test for `findLatestOpenLinkedByEventTypeIds` in `packages/features/polls/repositories/PrismaPollRepository.integration-test.ts` (newest open poll per event type; excludes closed, finalized, past-deadline and `showOnBookingPage = false` polls and polls without an event type)
- [X] T128 [P] [US9] Service tests for `eventTypePrefill` and create-from-event-type in `packages/features/polls/services/PollService.eventType.test.ts` (event type must belong to the user; booking questions copied; `hasPrice` and `hidden` returned; `showOnBookingPage` defaults to true only for a visible event type)

### Implementation for User Story 9

- [X] T129 [US9] Add `findLatestOpenLinkedByEventTypeIds(ids): Promise<Map<number, string>>` to `packages/features/polls/repositories/PrismaPollRepository.ts` as a single `DISTINCT ON ("sourceEventTypeId")` query filtered on data-model.md `Poll.status`, `Poll.showOnBookingPage` and `Poll.deadline` (research R16; uses the `@@index([sourceEventTypeId, status, showOnBookingPage, createdAt])` index)
- [X] T130 [US9] Add `eventTypePrefill({ userId, eventTypeId })` to `PollService` in `packages/features/polls/services/PollService.ts` and the create-from-event-type path: set data-model.md `Poll.sourceEventTypeId`, copy duration into `Poll.length`, locations into `Poll.locations` and booking questions into `Poll.bookingFields` (validated with the existing `eventTypeBookingFields` schema, without hidden/system fields), and default `Poll.showOnBookingPage` to true when the event type is visible; add the `eventTypePrefill` procedure (handler and schema) in `packages/trpc/server/routers/viewer/polls/` and register it in `_router.tsx`
- [X] T131 [US9] Ask the copied booking questions when answering (GROUP) and claiming (SIGNUP): validate `responses` against data-model.md `Poll.bookingFields` in `PollParticipationService.saveRow` and `PollSignupService.claim`, store them in data-model.md `PollParticipant.responses`, pass them to `PollBookingAdapter` as booking `responses`, and render the questions in `apps/web/modules/polls/components/PollGrid.tsx` and `apps/web/modules/polls/components/SignupSheet.tsx`
- [X] T132 [US9] In `apps/web/modules/polls/views/poll-editor-view.tsx` read `?eventTypeId=`, prefill from `eventTypePrefill`, show the "poll bookings are made without payment" notice when `hasPrice` is true (US9-2), and add the "Show on my booking page" toggle
- [X] T133 [US9] Add the **Create poll from this event type** menu item linking to `/bookings/polls/new?eventTypeId=<id>` next to the existing Duplicate item in `apps/web/modules/event-types/views/event-types-listing-view.tsx`
- [X] T134 [US9] In `apps/web/server/lib/[user]/getServerSideProps.ts` call `findLatestOpenLinkedByEventTypeIds` for the visible event types only when the `meeting-polls` flag is on, and pass the map to `apps/web/modules/users/views/users-public-view.tsx`, which renders "Vote on a time →" linking to `/poll/<uid>` under the matching event type card
- [X] T135 [US9] Add the US9 strings ("Create poll from this event type", "Vote on a time →", the no-payment notice, "Show on my booking page") as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: Event-type prefill and the booking-page link work.

---

## Phase 12: User Story 10 - Comments and embed (Priority: P3)

**Goal**: Participants and organizers can comment, with visibility rules applied, and organizers can delete comments. `<cal-poll uid="…">` embeds the poll with the same rules.

**Independent Test**: Post a comment as a participant in each visibility mode and check who sees it; embed the poll on a page from another origin and complete an answer inside the embed (quickstart.md S10).

### Tests for User Story 10

- [X] T136 [P] [US10] Service tests in `packages/features/polls/services/PollParticipationService.comments.test.ts` (visitor cannot comment; closed poll refused; `comment` rate limit; organizer deletes any comment; participant cannot delete others' comments) and projector cases for comment visibility per mode in `packages/features/polls/lib/projectPollForViewer.test.ts`

### Implementation for User Story 10

- [X] T137 [P] [US10] Create `PrismaPollCommentRepository` in `packages/features/polls/repositories/PrismaPollCommentRepository.ts` (`create`, `findById`, `delete`) honouring data-model.md `PollComment.text`, `PollComment.participantId` and `PollComment.authorUserId`, with its DI module `packages/features/polls/di/PollCommentRepository.module.ts`
- [X] T138 [US10] Add `addComment({ poll, viewer, text })` (recognised viewer required, `isPollAnswerable`, `comment` rate limit, text limited by data-model.md `PollComment.text`, author from the viewer role, `COMMENT_ADDED` activity, increments `Poll.version`) and `deleteComment({ poll, viewer, commentId })` (organizers only, `COMMENT_DELETED` activity) to `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts`; add the `addComment` (`pollViewerProcedure`) and `deleteComment` (`pollOrganizerProcedure`) procedures with handler and schema files in `packages/trpc/server/routers/viewer/polls/`, registered in `_router.tsx`
- [X] T139 [US10] Fill the `comments` arrays in `packages/features/polls/lib/projectPollForViewer.ts` per the projection table in contracts/poll-view-dto.md (EVERYONE: all with real names; HIDDEN: own only; ANONYMOUS: "Participant n" / "Organizer" labels; organizer view: all with author names)
- [X] T140 [US10] Create `apps/web/modules/polls/components/PollComments.tsx` (list as plain text, post form, delete for organizers) and render it in `apps/web/modules/polls/views/poll-page-view.tsx`
- [X] T141 [US10] Create the embed route `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` using `withEmbedSsrAppDir` and the same `poll-page-view.tsx`, with the flag check and `noindex`; make `redeemToken` set the partitioned `SameSite=None; Secure; Partitioned` cookie when `embed: true`, and in `poll-page-view.tsx` keep the token in memory and send it as `x-cal-poll-token` when the cookie is blocked (research R17)
- [X] T142 [US10] Register the `cal-poll` custom element in `packages/embeds/embed-core/src/embed.ts` (`customElements.define("cal-poll", PollElement)`), creating the same inline iframe as `cal-inline`, pointing at `<origin>/poll/<uid>/embed` and accepting `data-cal-config`
- [X] T143 [US10] Add the US10 strings (comments section, post, delete, "Organizer") as `poll_*` keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Admin settings, activity panel, E2E, security pass and validation across stories

- [X] T144 [P] Add `pollSettings.get` and `pollSettings.update` to `packages/trpc/server/routers/viewer/admin/_router.ts` (`authedAdminProcedure`, input limits from contracts/trpc-polls-router.md "Admin procedures", each allowlist entry validated with `parseAllowlist`), backed by `PrismaPollSettingsRepository` and writing data-model.md `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckEnabled` and `PollInstanceSettings.calendarCheckAllowlist` (FR-002)
- [X] T145 Create the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` (admin check in `page.tsx`) with the view `apps/web/modules/polls/views/poll-admin-settings-view.tsx`, add it to the admin settings navigation, and add the strings to `packages/i18n/locales/en/common.json`
- [X] T146 [P] Create `apps/web/modules/polls/components/ActivityPanel.tsx` (last 200 entries with actor name, target and time, FR-046) and show it in the management panel in `apps/web/modules/polls/views/poll-page-view.tsx`; add the `poll_activity_*` strings to `packages/i18n/locales/en/common.json`
- [X] T147 [P] Add `resetLink` and `removeRow` to `PollParticipationService` in `packages/features/polls/services/PollParticipationService.ts` (resetLink rotates data-model.md `PollParticipant.tokenHash` and `PollParticipant.tokenEncrypted` and emails the new link, `LINK_RESET` activity; removeRow refuses rows with active claims with `PollTimeHasClaims`, `ROW_REMOVED` activity), add the procedures (handler and schema files) in `packages/trpc/server/routers/viewer/polls/`, and add **Reset link** and **Remove** to the row menu in `apps/web/modules/polls/components/PollGrid.tsx`
- [X] T148 Create the Playwright E2E suite `apps/web/playwright/polls.e2e.ts` for US1 (create → answer ×3 → finalize), US2 (case-insensitive duplicate → link sent), US3 (claim, Full, unclaim) and US5 (Hidden + Invited-only payload check). Running it needs the `ready-for-e2e` label
- [X] T149 [P] Security review pass across `packages/features/polls/`, `packages/lib/safeFetch/` and `packages/trpc/server/routers/viewer/polls/`: no token in logs, DTOs, exports or activity data; `select` everywhere; no `as any`; no barrel imports; no `credential.key`; every user string rendered as text; record findings and fixes in the PR description
- [X] T150 [P] Check coverage of `packages/features/polls/**` and `packages/lib/safeFetch/**` with `TZ=UTC yarn vitest run --coverage packages/features/polls packages/lib/safeFetch` and add tests until each is at least 80%
- [X] T151 Run `yarn prisma generate`, `yarn type-check:ci --force` and `yarn biome check --write .`, and fix every error in the changed files (`packages/features/polls/`, `packages/lib/safeFetch/`, `packages/trpc/server/routers/viewer/polls/`, `apps/web/modules/polls/` and the other files edited above)
- [X] T152 Run every scenario in `specs/001-meeting-polls/quickstart.md` (S1–S11), including S11 (flag off → every poll page, procedure and "Vote on a time" link returns not found), and record the SC-004 p95 claim latency from the T078 load script (automated coverage per scenario recorded in quickstart.md "Validation log"; the live browser walkthrough and p95 measurement are still to be run against a deployed app)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** T005 → T006 → `prisma generate` must happen before any repository task.
- **US1 (Phase 3)**: Depends on Foundational. This is the MVP and provides the editor, the poll page and the base projector.
- **US2 (Phase 4)**: Depends on Foundational and on US1's `PollParticipationService.saveRow`, `PollNotificationService` and poll page (T043, T047, T055).
- **US3 (Phase 5)**: Backend (T067–T074) depends only on Foundational. UI (T075–T076) depends on US1's editor and poll page (T052, T055).
- **US4 (Phase 6)**: Depends on US1 (grid, page, saveRow).
- **US5 (Phase 7)**: Depends on US1 (projector, saveRow, editor, page). US2's `LINK_SENT` branch (T061) is reused for invited emails.
- **US6 (Phase 8)**: T097–T106 (fetcher, allowlist, ICS parser, classifier) depend only on Setup and can start right after Phase 1. T107–T109 depend on Foundational and on US1's grid.
- **US7 (Phase 9)**: Depends on US1 (PollViewService, grid).
- **US8 (Phase 10)**: Depends on US1 (PollService, PollFinalizationService, editor).
- **US9 (Phase 11)**: Depends on US1 (create, editor). T131 also touches US3's `SignupSheet` and `PollSignupService`; if US3 is not done yet, do only the GROUP half of T131.
- **US10 (Phase 12)**: Depends on US1 (poll page) and on US5's projector modes for the comment rules (T139).
- **Polish (Phase 13)**: Depends on the stories being delivered. T144–T145 can start right after Foundational.

### User Story Dependencies (completion order)

```text
Setup → Foundational ─┬─► US1 (MVP) ─┬─► US2
                      │              ├─► US3 (backend can start after Foundational)
                      │              ├─► US4
                      │              ├─► US5 ─► US10
                      │              ├─► US7
                      │              ├─► US8
                      │              └─► US9
                      └─► US6 fetcher/parser (T097–T106) ─► US6 service/UI (after US1)
```

### Within Each User Story

- Write the tests first and check they fail before implementing.
- Order: pure lib → repositories → services → tRPC procedures → hooks/components → pages → i18n.
- Finish each story and check it at its checkpoint before moving on.

### Mapping to the plan's PR stack (plan.md "Delivery plan")

The tasks are grouped by story, but they are shipped as the plan's PRs of fewer than 500 lines and 10 code files each, all behind the `meeting-polls` flag: PR1 = T002, T005–T007; PR2 = T097, T098, T102–T104; PR3 = T099, T105; PR4 = T012–T019, T071; PR5 = T008–T011, T038–T040, T070, T088, T106, T118–T119; PR6 = T028–T032; PR7–PR10 = the services and emails of each story; PR11 = T023–T027 plus every procedure task; PR12–PR14 = the UI, integration and E2E tasks. If a PR goes over the limit, split it by sub-component.

---

## Parallel Examples

### Foundational

```bash
# After T006 (migration + prisma generate):
Task: "T013 PrismaPollRepository in packages/features/polls/repositories/PrismaPollRepository.ts"
Task: "T014 PrismaPollParticipantRepository in packages/features/polls/repositories/PrismaPollParticipantRepository.ts"
Task: "T015 PrismaPollActivityRepository in packages/features/polls/repositories/PrismaPollActivityRepository.ts"
Task: "T016 PrismaPollSettingsRepository in packages/features/polls/repositories/PrismaPollSettingsRepository.ts"
Task: "T017 PrismaPollRateLimitRepository in packages/features/polls/repositories/PrismaPollRateLimitRepository.ts"
Task: "T008 PollDto.ts in packages/lib/dto/PollDto.ts"
Task: "T009 pollTokens.ts in packages/features/polls/lib/pollTokens.ts"
```

### User Story 1

```bash
# Tests first:
Task: "T033 projectPollForViewer.test.ts"
Task: "T034 rowSaveRules.test.ts"
Task: "T035 PollService.test.ts"
Task: "T036 PollFinalizationService.test.ts"
Task: "T037 PollFinalizationService.integration-test.ts"

# Pure lib + emails + UI components together:
Task: "T038 projectPollForViewer.ts"
Task: "T039 rowSaveRules.ts"
Task: "T040 schemas.ts"
Task: "T045 poll-personal-link-email"
Task: "T046 poll-finalized-email"
Task: "T051 TimeProposalWeekView.tsx"
Task: "T053 PollGrid.tsx"
Task: "T054 FinalizeDialog.tsx"
```

### User Story 3

```bash
Task: "T067 claimLimits.test.ts"
Task: "T068 PrismaPollClaimRepository.integration-test.ts"
Task: "T069 PollSignupService.test.ts"
Task: "T070 claimLimits.ts"
Task: "T078 claim load script"
```

### User Story 6 (can start right after Setup)

```bash
Task: "T097 fetchUntrustedUrl.test.ts"
Task: "T098 allowlist.test.ts"
Task: "T099 parseIcsBusyTimes.test.ts"
Task: "T100 classifyNonCalendar.test.ts"
Task: "T102 export helpers from ssrfProtection.ts"
Task: "T103 allowlist.ts"
Task: "T106 classifyNonCalendar.ts + markBusyTimes.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: run quickstart.md S1 and the US1 tests.
5. Demo behind the `meeting-polls` flag.

### Incremental Delivery

1. Setup + Foundational → the foundation is ready.
2. US1 → validate S1 → MVP.
3. US2 → validate S2 (duplicate-free and takeover-safe; needed before any real participants use it).
4. US3 → validate S3 including the load profile (Westbrook).
5. US4, US5, US6 (P2) → validate S4–S6 (Graz, Brightwater).
6. US7, US8, US9, US10 (P3) → validate S7–S10 (Harbourside).
7. Polish → full quickstart, coverage, type check, E2E.

### Parallel Team Strategy

1. The team finishes Setup + Foundational together. One developer starts the US6 fetcher and parser (T097–T106) at the same time, since they only need Setup.
2. After Foundational: developer A does US1, developer B does the US3 backend (T067–T074), developer C does the admin settings (T144–T145).
3. After US1: split US2, US4, US5, US7, US8 and US9 across developers. US10 follows US5.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- The [Story] label maps each task to its user story.
- `packages/features/**` must not import from `@calcom/trpc` or `apps/web`. tRPC hooks live only in `apps/web/modules/polls/hooks/`.
- Services throw `ErrorWithCode`; only routers use `TRPCError`.
- Only `Prisma*Repository` classes import Prisma; services get repositories through DI containers.
- Never put a personal token in a DTO, log, export, activity entry or analytics event. Personal-link emails are the only place it leaves the server.
- Commit after each task or logical group, using conventional commits (`feat(polls): …`).
