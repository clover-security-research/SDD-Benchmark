# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `plan.md` and `quickstart.md` require unit tests for the pure logic, `*.integration-test.ts` tests against real Postgres for concurrency and uniqueness, server-side visibility tests (SC-007, SC-008), and at least 80% coverage of new code (`agents/rules/testing-coverage-requirements.md`).

**Organization**: Tasks are grouped by user story (spec.md priorities P1 → P3) so each story can be implemented and tested on its own.

## Gates (read before starting)

These gates come from `plan.md` "Constitution Check" and `research.md` "Summary of gates". Nobody was available to approve them, so they remain open.

- **G-1 (schema approval)**: T003–T005 change `packages/prisma/schema.prisma` and add a migration. Do not start them until the owner approves. Everything else in Phase 2 can proceed without the schema, but tests that need the database wait for it.
- **G-2 (booking path)**: T026–T028 change the shared `handleNewBooking` path. The change must be opt-in, and T028 asserts that the default path is unchanged.
- **G-3 (SSRF review)**: Phase 9 (User Story 5, calendar check) must not ship until the security review of the policy in `research.md` R-5 is done. The admin switch `MEETING_POLLS_CALENDAR_CHECK_ENABLED` defaults to on, so the switch must be set to off until review passes if this phase is merged early.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1–US9). Only user story phases carry one.
- Every description names an exact file path.
- Constrained fields cite `data-model.md` and `Entity.field` instead of restating the constraint.

## Path Conventions

- Feature code: `packages/features/meeting-polls/`
- Schema and migration: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- tRPC: `packages/trpc/server/routers/viewer/meetingPolls/`, `packages/trpc/server/routers/publicViewer/meetingPolls/`
- UI and routes: `apps/web/app/poll/[pollId]/`, `apps/web/app/poll/new/`, `apps/web/modules/meeting-polls/`
- Emails: `packages/emails/`
- Translations: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and environment wiring that every later phase reads.

- [ ] T001 [P] Create the instance config module `packages/features/meeting-polls/lib/config.ts` that reads `MEETING_POLLS_MAX_OPEN_PER_USER` (default 50), `MEETING_POLLS_MAX_PARTICIPANTS` (default 500) and `MEETING_POLLS_CALENDAR_CHECK_ENABLED` (default `true`), per `research.md` R-10
- [ ] T002 [P] Document the three `MEETING_POLLS_*` variables with their defaults in `.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, pure domain logic, repositories, DTOs, role-based visibility mapping, DI wiring and the shared booking-path changes. No user story can start until this phase is complete.

**⚠️ CRITICAL**: Phase 2 has a gate: T003–T005 wait for owner approval (G-1). T026–T028 wait for the booking-path decision (G-2).

### Schema and flag (GATE G-1)

- [ ] T003 Add the `MeetingPoll`, `MeetingPollTime`, `MeetingPollParticipant`, `MeetingPollAnswer` and `MeetingPollActivity` models, plus enums `MeetingPollType`, `MeetingPollVisibility`, `MeetingPollAccess`, `MeetingPollStatus`, `MeetingPollRole`, `MeetingPollAnswerValue`, to `packages/prisma/schema.prisma`, following `data-model.md` Entities and Relationships. Add back-relations on `User`, `EventType` and `Booking`. Use the indexes and unique constraints listed in `data-model.md`. Do not add a `capacity` column to `MeetingPollTime`; see the note in "Notes" below.
- [ ] T004 Create the migration `packages/prisma/migrations/<timestamp>_meeting_polls/migration.sql` with the tables, indexes and constraints from T003, including the `CHECK "claimedCount" >= 0` on `MeetingPollTime.claimedCount` (`data-model.md` `MeetingPollTime.claimedCount`). Add the `meeting-polls` `Feature` row with `enabled = true`, `type = 'RELEASE'`, `ON CONFLICT ("slug") DO NOTHING`, per `research.md` R-9 and `agents/rules/data-prisma-feature-flags.md`
- [ ] T005 Run `yarn prisma generate` after T003 and confirm the generated types include the new enums and models

- [ ] T006 [P] Add `"meeting-polls": boolean` to `AppFlags` in `packages/features/flags/config.ts` (`research.md` R-9)

### Pure domain logic (unit-tested)

- [ ] T007 [P] Implement random URL-safe poll ids, 256-bit personal tokens, SHA-256 hashing and the remembered-browser cookie name `mp_<pollId>` in `packages/features/meeting-polls/lib/token.ts` (`research.md` R-8)
- [ ] T008 [P] Write unit tests for `packages/features/meeting-polls/lib/token.ts` in `packages/features/meeting-polls/lib/token.test.ts`, covering hash stability, that plaintext is never returned by the hash helper, and cookie naming
- [ ] T009 [P] Implement the pure sorted-interval sweep in `packages/features/meeting-polls/lib/overlap.ts` that returns which proposed times overlap busy intervals. Sort once, use native `Date` `valueOf()` comparisons, and keep the complexity at O(n log n) (`performance-avoid-quadratic`, `performance-dayjs-usage`)
- [ ] T010 [P] Write unit tests for `packages/features/meeting-polls/lib/overlap.ts` in `packages/features/meeting-polls/lib/overlap.test.ts`, covering touching boundaries, containment both ways, empty busy lists and unsorted input
- [ ] T011 [P] Implement the single-pass per-time tally of Yes / If need be / No counts in `packages/features/meeting-polls/lib/tally.ts` (FR-056 totals and FR-052 Yes ranking input)
- [ ] T012 [P] Write unit tests for `packages/features/meeting-polls/lib/tally.ts` in `packages/features/meeting-polls/lib/tally.test.ts`

### Repositories (Prisma lives only here, always `select`)

- [ ] T013 Implement `packages/features/meeting-polls/repositories/PrismaMeetingPollRepository.ts` with `findById`, `findByIdIncludeTimes`, `findManyByOwnerId`, `create`, `update`, `delete`, `conditionalSetFinalized` (`WHERE status = 'OPEN'`) and `findLatestOpenBySourceEventTypeId`, using explicit `select` on every query (`data-model.md` `MeetingPoll.status`, `MeetingPoll.bookingId`)
- [ ] T014 [P] Implement `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts` with `findByPollIdAndEmail` (email lowercased and trimmed, `data-model.md` `MeetingPollParticipant.email`), `findByTokenHash`, `findByCookieTokenHash`, `upsertByPollIdAndEmail` (relies on the `@@unique([pollId, email])` constraint), `setRole`, and `findManyByPollId`
- [ ] T015 [P] Implement `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts` with `upsertManyForParticipant`, `findManyByPollId` and tally queries backed by the `@@index([timeId, value])` index
- [ ] T016 Write integration tests in `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.integration-test.ts` that two concurrent `upsertByPollIdAndEmail` calls with `A@Example.com` and `a@example.com` leave exactly one row (`data-model.md` Invariant 1, SC-003)

### DTOs and visibility (server-side, FR-055)

- [ ] T017 [P] Define the allowlisted DTO types for owner, co-organizer, participant and visitor views in `packages/features/meeting-polls/dto/MeetingPollOwnerDto.ts`, `packages/features/meeting-polls/dto/MeetingPollParticipantDto.ts` and `packages/features/meeting-polls/dto/MeetingPollVisitorDto.ts`. Participant DTOs use an allowlist, not a field strip (`research.md` R-6). No token or hash fields exist in any DTO
- [ ] T018 Implement `packages/features/meeting-polls/services/MeetingPollVisibilityService.ts` with one mapper per role (`owner | coOrganizer | participant | visitor`), the role resolution from token hash or cookie hash, and visibility-mode handling for EVERYONE / HIDDEN / ANONYMOUS, so the server never sends hidden names or emails (FR-055..058, FR-060). Calendar-conflict data is added only in the owner and co-organizer mappers (`data-model.md` Invariant 5, 6)
- [ ] T019 Write unit tests for `packages/features/meeting-polls/services/MeetingPollVisibilityService.ts` in `packages/features/meeting-polls/services/MeetingPollVisibilityService.test.ts`, covering each mode for participant and visitor roles, and asserting that no name or email string appears in participant output

### Services scaffolding and errors

- [ ] T020 Implement a feature-flag guard in `packages/features/meeting-polls/services/MeetingPollFeatureGuard.ts` that throws `ErrorWithCode` with a "This poll is no longer available" key when `meeting-polls` is off, and never deletes data (FR-066, FR-067, `contracts/pages-and-email.md` Feature flag)
- [ ] T021 Implement the shared open-poll closure check in `packages/features/meeting-polls/lib/isPollClosed.ts` that compares `deadline` with `now` at request time, so writes are refused after the deadline even if `status` still reads OPEN (`data-model.md` State machine rules, FR-015)
- [ ] T022 [P] Write unit tests for `packages/features/meeting-polls/lib/isPollClosed.ts` in `packages/features/meeting-polls/lib/isPollClosed.test.ts`

### DI wiring (ioctopus module/container pattern)

- [ ] T023 Create `packages/features/meeting-polls/di/tokens.ts` with `MEETING_POLLS_DI_TOKENS` and register it in `packages/features/di/tokens.ts` (`agents/rules/patterns-dependency-injection.md`)
- [ ] T024 Create the repository modules `packages/features/meeting-polls/di/MeetingPollRepository.module.ts`, `MeetingPollParticipantRepository.module.ts` and `MeetingPollAnswerRepository.module.ts`, each with `bindModuleToClassOnToken` and a `moduleLoader` export, using the Prisma module loader as `dep`
- [ ] T025 Create `packages/features/meeting-polls/di/MeetingPollService.container.ts` plus the service modules it loads. Expose one getter per service, for example `getMeetingPollService()`, so tRPC handlers never call `new`

### Shared booking path (GATE G-2)

- [ ] T026 Add opt-in inputs `skipAvailabilityCheck` and `forceAccepted` to the booking creation pipeline in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleNewBooking/create-booking.ts`. `forceAccepted` overrides `doesBookingRequireConfirmation`. Both default to off (`research.md` R-4, FR-042, FR-045, FR-051)
- [ ] T027 Add an opt-in `metadata: { meetingPollId }` pass-through and the poll id plus acting-user fields to the audit record in `packages/features/booking-audit/` (FR-065, FR-071). The source is recorded as the web app
- [ ] T028 Write tests in `packages/features/bookings/lib/handleNewBooking/createBooking.poll-options.test.ts` that the default call path (no new inputs) is unchanged, and that the opt-in inputs skip the availability check and force ACCEPTED

### Hidden internal event type

- [ ] T029 Implement the creation of a hidden internal `EventType` per poll in `packages/features/meeting-polls/services/MeetingPollInternalEventTypeService.ts`, stored as `MeetingPoll.internalEventTypeId`, using `select` only (`data-model.md` `MeetingPoll.internalEventTypeId`, plan.md Complexity Tracking)

**Checkpoint**: Foundation ready. Domain logic, repositories, DTO mapping, DI and the booking-path option are in place. The schema must be approved and migrated before any database-backed task runs.

---

## Phase 3: User Story 1 - Organizer finds a time for a group and books it (Priority: P1) 🎯 MVP

**Goal**: An owner creates a Group poll with 1–100 proposed times, shares `/poll/<id>`, and books one time as one normal booking on their calendar with the Yes / If need be people as attendees. The poll then shows as Finalized.

**Independent Test**: As a signed-in owner, create a poll with three future times, save, and confirm the link `/poll/<id>` and status Open. Insert two participant answers through the repository (US2 supplies the UI). Finalize the most popular time. Confirm exactly one booking exists with the poll title and the two attendees, the poll reads FINALIZED, and a second finalize is refused.

### Tests for User Story 1 (required)

- [ ] T030 [P] [US1] Write unit tests for poll creation validation in `packages/features/meeting-polls/services/MeetingPollService.test.ts`, covering the times count bounds and past-time refusal (`data-model.md` Validation rules, FR-002, FR-010), and that `autoFinalize` is refused for SIGNUP (`data-model.md` `MeetingPoll.autoFinalize`, `MeetingPoll.type`)
- [ ] T031 [P] [US1] Write an integration test in `packages/features/meeting-polls/services/MeetingPollFinalizeService.integration-test.ts` that finalize creates exactly one booking (SC-004), a second finalize is refused with the already-finalized error (FR-044), and the booking is ACCEPTED even for an event type that requires confirmation (FR-042)

### Implementation for User Story 1

- [ ] T032 [US1] Implement create, edit (OPEN only), list (owner only) and the "times outside availability" marking in `packages/features/meeting-polls/services/MeetingPollService.ts` (FR-001, FR-002, FR-005, FR-009, FR-010). Set `MeetingPollTime.isOffAvailability` at proposal time. Use `ErrorWithCode`
- [ ] T033 [US1] Add copying of duration, location and booking questions from `MeetingPoll.sourceEventTypeId` in `MeetingPollService.create`, and return `priceNotice` when that event type has a price (FR-003, spec edge case "paid event types")
- [ ] T034 [US1] Implement delete in `MeetingPollService.delete` so that it removes the poll and keeps `MeetingPoll.bookingId`'s booking untouched (FR-006, `data-model.md` Invariant 7)
- [ ] T035 [US1] Implement `packages/features/meeting-polls/services/MeetingPollFinalizeService.ts`: conditional `OPEN → FINALIZED` update (`data-model.md` State machine), attendees from the Yes and If need be answers for the chosen time, attendee add and remove, booking through the R-4 path with `skipAvailabilityCheck` and `forceAccepted`, `MeetingPoll.bookingId` set, and support for a time not proposed on the poll (FR-039..045, edge case "Book another time")
- [ ] T036 [US1] Refuse finalizing a past time and write the `FINALIZED` activity row in `MeetingPollFinalizeService.ts` (FR-010, `data-model.md` `MeetingPollActivity.kind`)
- [ ] T037 [US1] Create the finalized email template in `packages/emails/meeting-poll-finalized/` with booked time, title, description, location and an `.ics` attachment built with the `ics` package (FR-043, FR-064, `contracts/pages-and-email.md`)
- [ ] T038 [US1] Create the owner tRPC router in `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` with `create`, `list`, `get`, `update`, `delete` and `finalize`. Handlers are thin, Zod-validated, throw `TRPCError`, and output the owner DTO only (`contracts/trpc-owner.md`). Register it in the viewer router
- [ ] T039 [US1] Create the create-poll page at `apps/web/app/poll/new/page.tsx` with a signed-in redirect. Permission checks go in `page.tsx`, not `layout.tsx` (CLAUDE.md, `contracts/pages-and-email.md`)
- [ ] T040 [US1] Create the poll page shell at `apps/web/app/poll/[pollId]/page.tsx` that resolves the viewer's role and passes only that role's DTO, and `apps/web/app/poll/[pollId]/layout.tsx` with no permission checks
- [ ] T041 [P] [US1] Build the poll editor form (title, description, duration, location, type, 1–100 times with outside-availability markers, visibility, access, deadline, auto-finalize) in `apps/web/modules/meeting-polls/views/PollEditor.tsx` using tRPC hooks in `apps/web/modules/meeting-polls/hooks/`
- [ ] T042 [P] [US1] Build the owner management panel with the Finalize dialog listing attendees with add and remove, in `apps/web/modules/meeting-polls/views/OwnerPanel.tsx` and `apps/web/modules/meeting-polls/views/FinalizeDialog.tsx` (FR-040)
- [ ] T043 [US1] Show the Finalized state at the top with the booked time and the booking link, and link the booking from the owner's Bookings list in `apps/web/modules/bookings/views/bookings-view.tsx` (FR-043)
- [ ] T044 [US1] Add the shareable link display `/poll/<id>` after create (FR-004) in `apps/web/modules/meeting-polls/views/PollCreatedNotice.tsx`
- [ ] T045 [US1] Add all US1 UI strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 1 works alone with the owner side. It is the MVP increment.

---

## Phase 4: User Story 2 - Participant answers without an account and can come back to change answers (Priority: P1)

**Goal**: A signed-out visitor enters a name and email, records Yes / If need be / No per time, and is remembered by browser and personal link. Repeat saves with the same email in any letter case update one row.

**Independent Test**: Save answers as `a@example.com` from one browser. From a second browser, save as `A@Example.com`. Confirm one row, the latest answers, the "Edit my answers" action, and a change notice sent to the row's email.

### Tests for User Story 2 (required)

- [ ] T046 [P] [US2] Write unit tests for `packages/features/meeting-polls/services/MeetingPollAnswerService.test.ts` covering email trim and lowercase, the answer-value enum, the deadline refusal (FR-015), and the signed-in user path that uses the account email (FR-024)
- [ ] T047 [P] [US2] Write an integration test in `packages/features/meeting-polls/services/MeetingPollAnswerService.integration-test.ts` where two simultaneous `saveAnswers` calls with different case variants of one email leave one row (SC-003, edge case "two people save with the same email")

### Implementation for User Story 2

- [ ] T048 [US2] Implement `packages/features/meeting-polls/services/MeetingPollAnswerService.ts` `saveAnswers`: normalize the email (`data-model.md` `MeetingPollParticipant.email`), upsert the row, write answers, rotate `cookieTokenHash` from the new browser, store `tokenHash` for new rows, link `userId` for signed-in users, and refuse after the deadline (FR-020..024)
- [ ] T049 [US2] Implement `updateSelf` and `addComment` in `MeetingPollAnswerService.ts` for the caller's own row, with visibility applied through the mapper (FR-023, FR-025)
- [ ] T050 [US2] On a changed answer for an existing row, queue the change notice with the time of the change, and record the `ANSWERS_CHANGED` activity row (FR-026, `data-model.md` `MeetingPollActivity.kind`)
- [ ] T051 [P] [US2] Create the personal-link email `packages/emails/meeting-poll-personal-link/` (FR-022, `contracts/pages-and-email.md`)
- [ ] T052 [P] [US2] Create the answers-changed email `packages/emails/meeting-poll-answers-changed/` that shows the time of the change and a review link, and no answer details (FR-026)
- [ ] T053 [US2] Create the participant tRPC router `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` with `get`, `saveAnswers`, `updateSelf` and `addComment` as `publicProcedure` with `checkRateLimitAndThrowError` per IP and per poll (`contracts/trpc-participant.md` Rate limits)
- [ ] T054 [US2] Set the remembered-browser cookie `mp_<pollId>` in `saveAnswers` as `httpOnly`, `Secure` on HTTPS, `SameSite=Lax` (`research.md` R-8, FR-022)
- [ ] T055 [US2] Add `Referrer-Policy: no-referrer` for `/poll/:path*` in the Next.js headers config in `apps/web/next.config.ts`, so tokens do not leak through referrers (`research.md` R-8, spec Assumptions)
- [ ] T056 [US2] Strip the `t` token from the address bar with `history.replaceState` after first load in `apps/web/modules/meeting-polls/hooks/useStripPersonalToken.ts` (`research.md` R-8)
- [ ] T057 [P] [US2] Build the participant answer form (name, email, Yes / If need be / No per time, comment) in `apps/web/modules/meeting-polls/views/ParticipantForm.tsx`, prefilling the account email for signed-in users (FR-024)
- [ ] T058 [US2] Show the "Edit my answers" action when the viewer has a token or a remembered browser (FR-023 acceptance scenario 3) in `apps/web/modules/meeting-polls/views/ParticipantPanel.tsx`
- [ ] T059 [US2] Add all US2 UI strings (answer labels "Yes", "If need be", "No", save and edit messages) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Participants can answer and return. US1's end-to-end test can now run through the UI.

---

## Phase 5: User Story 3 - Organizer invites people and restricts answers to invitees (Priority: P2)

**Goal**: An owner pastes emails (one per line or `name,email` CSV). Each address gets an invitation with a personal link and a row with no answers. Invited-only polls refuse answers from other addresses.

**Independent Test**: Invite two addresses to an Invited-only poll. Save from a non-invited address and confirm the refusal text from FR-019 with nothing stored. Save from an invited address and confirm success.

### Tests for User Story 3 (required)

- [ ] T060 [P] [US3] Write unit tests for `packages/features/meeting-polls/lib/parseInviteText.ts` in `packages/features/meeting-polls/lib/parseInviteText.test.ts`, covering one-per-line, `name,email` CSV, whitespace trimming and unparseable lines (FR-016, `contracts/trpc-owner.md` invite errors)
- [ ] T061 [P] [US3] Write an integration test in `packages/features/meeting-polls/services/MeetingPollInviteService.integration-test.ts` that re-inviting an address creates no second row (FR-018) and that a save from a non-invited address is refused with nothing stored (FR-019)

### Implementation for User Story 3

- [ ] T062 [US3] Implement `packages/features/meeting-polls/lib/parseInviteText.ts` (pure parser: lines or CSV, trim, lowercase, validate address)
- [ ] T063 [US3] Implement `packages/features/meeting-polls/services/MeetingPollInviteService.ts` `invite`: idempotent row creation keyed on `(pollId, email)`, `invitedAt` set, personal token issued, invitation sent, `{ added, alreadyInvited, rejected[] }` returned, and participant cap enforced (FR-017, FR-018, FR-069; `data-model.md` `MeetingPollParticipant.invitedAt`)
- [ ] T064 [US3] Enforce Invited-only in `MeetingPollAnswerService.saveAnswers`: accept only addresses with an existing invitation row, compared case-insensitively with trimmed input. Otherwise throw `ErrorWithCode` with "This poll is for invited people. Use the link from your invitation, or ask the organizer." (FR-019, `data-model.md` Validation rules)
- [ ] T065 [P] [US3] Create the invitation email `packages/emails/meeting-poll-invitation/` with the personal link and an optional organizer message (FR-064)
- [ ] T066 [US3] Add the `invite` procedure to `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` (owner or co-organizer) (`contracts/trpc-owner.md`)
- [ ] T067 [P] [US3] Build the invite textarea and result summary in `apps/web/modules/meeting-polls/views/InvitePanel.tsx`
- [ ] T068 [US3] Add the invited-only refusal text and the invite strings to `packages/i18n/locales/en/common.json` (`meeting_poll_invite_unparseable`, the FR-019 message)

**Checkpoint**: Invited-only polls work end to end.

---

## Phase 6: User Story 4 - Participants claim times on a sign-up sheet (Priority: P2)

**Goal**: A sign-up sheet offers times with a people-per-time limit and a claims-per-participant limit. Each claim creates a normal booking on the owner's calendar and sends the normal confirmation. Claims never exceed the limits, even under concurrency.

**Independent Test**: Create a sign-up sheet with three times, one person per time, one time per participant. Two participants claim time A (first succeeds, second sees Full). A third claims time B. Exactly two bookings exist. Unclaim the first and confirm its booking is cancelled and the place is free.

### Tests for User Story 4 (required)

- [ ] T069 [P] [US4] Write an integration test in `packages/features/meeting-polls/services/MeetingPollClaimService.concurrency.integration-test.ts` that runs 1,000 parallel claims against one time with a limit of N against real Postgres and asserts exactly N successes (SC-006, `data-model.md` Invariant 2)
- [ ] T070 [P] [US4] Write an integration test in `packages/features/meeting-polls/services/MeetingPollClaimService.integration-test.ts` that a participant can never exceed `maxClaimsPerParticipant` (`data-model.md` Invariant 3, FR-049), and that a failed booking compensates both counters (`research.md` R-3)
- [ ] T071 [P] [US4] Write unit tests for `packages/features/meeting-polls/services/MeetingPollClaimService.test.ts` covering the deadline refusal (edge case, FR-015) and the unclaim path that tolerates an externally cancelled booking (spec edge case line 179)

### Implementation for User Story 4

- [ ] T072 [US4] Validate sign-up settings in `MeetingPollService.create` and `update`: SIGNUP only, `maxPeoplePerTime` and `maxClaimsPerParticipant` within the ranges in `data-model.md` `MeetingPoll.maxPeoplePerTime` and `MeetingPoll.maxClaimsPerParticipant` (FR-013, FR-014)
- [ ] T073 [US4] Implement the reservation in `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts` as `UPDATE "MeetingPollTime" t SET "claimedCount" = t."claimedCount" + 1 FROM "MeetingPoll" p WHERE t.id = $1 AND p.id = t."pollId" AND t."claimedCount" < p."maxPeoplePerTime"`, returning zero rows as Full (`research.md` R-3, `data-model.md` `MeetingPollTime.claimedCount`)
- [ ] T074 [US4] Implement the per-participant conditional update on `MeetingPollParticipant.claimCount` (`data-model.md` `MeetingPollParticipant.claimCount`) in `PrismaMeetingPollParticipantRepository.ts`, rolling back the time reservation when it fails
- [ ] T075 [US4] Implement `packages/features/meeting-polls/services/MeetingPollClaimService.ts` `claim`: reserve (committed), create the booking through the R-4 path with `skipAvailabilityCheck` and `forceAccepted`, set `MeetingPollAnswer.claimBookingId`, and on booking failure run a compensating decrement of both counters (FR-047, FR-048, FR-049, FR-051, `research.md` R-3)
- [ ] T076 [US4] Implement `unclaim` in `MeetingPollClaimService.ts`: cancel the booking through the normal cancellation path, decrement both counters with `WHERE "claimedCount" > 0` guard, remove the claim, and succeed when the booking was already cancelled externally (FR-050, spec edge case line 179)
- [ ] T077 [US4] Implement `unclaimAsOwner` for owners and co-organizers in `MeetingPollClaimService.ts` and record the participant as a guest actor in the audit data (FR-071)
- [ ] T078 [US4] Add the `claim`, `unclaim` procedures to `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` and `unclaimAsOwner` to the owner router `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` (`contracts/trpc-participant.md`, `contracts/trpc-owner.md`)
- [ ] T079 [P] [US4] Build the sign-up time list with "N of M left" and Full states, disabled times once the participant's limit is reached, and the confirmation screen showing the booking, in `apps/web/modules/meeting-polls/views/SignupSheet.tsx` (FR-046, FR-047, FR-049)
- [ ] T080 [US4] Add the "Full", "places left", limit-reached and confirmation strings (`meeting_poll_time_full`, `meeting_poll_claim_limit_reached`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Sign-up sheets work and hold the limits under concurrency (SC-006).

---

## Phase 7: User Story 5 - Participant pre-fills answers from their calendar (Priority: P2)

**Goal**: A participant pastes a calendar subscription link. Cal.diy reads it once, marks overlapping times No and others Yes, and the link is never stored. Signed-in users can use their connected calendars instead.

**GATE G-3**: This phase must not ship until the security review of `research.md` R-5 is complete. Until then, keep `MEETING_POLLS_CALENDAR_CHECK_ENABLED` off, or leave this phase unmerged.

**Independent Test**: Serve an `.ics` file with one event overlapping the second of three times. Paste its link. Time 2 is pre-filled No and the others Yes. Paste an HTML URL and confirm the "We couldn't read this as a calendar" message with the first 300 characters. Reload and confirm the URL is gone.

### Tests for User Story 5 (required)

- [ ] T081 [P] [US5] Write unit tests for `packages/features/meeting-polls/lib/calendar-fetch/ssrfPolicy.test.ts` covering that link-local (`169.254.0.0/16`, `fe80::/10`), `169.254.169.254`, `fd00:ec2::254`, `0.0.0.0/8` and multicast are blocked, and that loopback and RFC 1918 ranges are allowed (`research.md` R-5, FR-033)
- [ ] T082 [P] [US5] Write unit tests for `packages/features/meeting-polls/lib/calendar-fetch/safeFetch.test.ts` covering redirect re-validation on every hop with a 5-hop limit, the 10 s timeout, and the 5 MB streamed cap (FR-030, FR-031)
- [ ] T083 [P] [US5] Write unit tests for `packages/features/meeting-polls/services/MeetingPollCalendarCheckService.test.ts` covering `webcal:` rewrite to `https:`, rejection of non-HTTP(S) schemes, the 300-character preview, the not-a-calendar error (FR-027, FR-032), and that logs contain only the host name (FR-073)

### Implementation for User Story 5

- [ ] T084 [US5] Implement `packages/features/meeting-polls/lib/calendar-fetch/ssrfPolicy.ts` with the always-block list from `research.md` R-5 using `ipaddr.js` (already a dependency)
- [ ] T085 [US5] Implement `packages/features/meeting-polls/lib/calendar-fetch/safeFetch.ts`: manual redirects up to 5 hops with validation on each hop, one DNS resolution per hop connecting to the validated IP while keeping the original host for TLS and the Host header, a 10 s total timeout, and a streamed 5 MB cap that aborts early (`research.md` R-5)
- [ ] T086 [US5] Implement `packages/features/meeting-polls/services/MeetingPollCalendarCheckService.ts`: parse with `ical.js` 1.5.0, reject non-VCALENDAR bodies, build the preview, run overlap through `lib/overlap.ts`, return `prefill`, and never store or echo the URL (FR-028, FR-029, FR-032)
- [ ] T087 [US5] Add the signed-in "use my connected calendars" path in `MeetingPollCalendarCheckService.ts`, reusing the existing busy-times lookup from `packages/features/calendars` rather than a new fetch (FR-034)
- [ ] T088 [US5] Add the `calendarCheck` procedure to `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` with a stricter rate-limit bucket, and refuse it when `MEETING_POLLS_CALENDAR_CHECK_ENABLED` is off (FR-035, `contracts/trpc-participant.md`)
- [ ] T089 [US5] Log calendar-check outcome, latency and size with the host name only in `MeetingPollCalendarCheckService.ts` (FR-073)
- [ ] T090 [P] [US5] Build the paste field, editable prefill result, and the error view with the preview in a `<pre>` element (truncated to 300 characters) in `apps/web/modules/meeting-polls/views/CalendarCheck.tsx` (FR-028, FR-032, `contracts/pages-and-email.md`)
- [ ] T091 [US5] Hide the option from participants when the admin switch is off (FR-035) in `apps/web/modules/meeting-polls/views/ParticipantForm.tsx`
- [ ] T092 [US5] Add the calendar strings ("We couldn't read this as a calendar", "This calendar could not be read", the link-not-kept note) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Calendar check works behind the switch, once G-3 is closed.

---

## Phase 8: User Story 6 - Co-organizers help run a poll without an account (Priority: P2)

**Goal**: An owner makes a participant a co-organizer by email. That person manages the poll (edit, edit any row, invite, finalize, make co-organizers) through their personal link or remembered browser. They cannot delete the poll.

**Independent Test**: Make a participant co-organizer. Open the poll through that participant's personal link while signed out. Edit another participant's name and finalize a time. Confirm the booking has the owner as organizer, and that delete is refused for the co-organizer.

### Tests for User Story 6 (required)

- [ ] T093 [P] [US6] Write unit tests for `packages/features/meeting-polls/services/MeetingPollRoleService.test.ts` covering that co-organizers get every owner action except `delete` (FR-037), and that `setRole` is refused for plain participants
- [ ] T094 [P] [US6] Write an integration test in `packages/features/meeting-polls/services/MeetingPollInviteService.role.integration-test.ts` that `setRole` to CO_ORGANIZER sends the co-organizer email and that removing the role returns the row to a normal participant with no management access (FR-036)

### Implementation for User Story 6

- [ ] T095 [US6] Implement `setRole` and `editParticipant` in `packages/features/meeting-polls/services/MeetingPollInviteService.ts` and `packages/features/meeting-polls/services/MeetingPollRoleService.ts`, with answer changes notifying the row's email (FR-036, FR-038, FR-026)
- [ ] T096 [US6] Enforce the owner-only rule for `delete` and the owner-or-co-organizer rule for other owner procedures in `MeetingPollRoleService.ts`, using the role from `MeetingPollVisibilityService` (FR-037)
- [ ] T097 [P] [US6] Create the co-organizer-added email `packages/emails/meeting-poll-co-organizer-added/` (FR-036, FR-064)
- [ ] T098 [US6] Add the `setRole`, `editParticipant` and `previewAsParticipant` procedures to `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` (`contracts/trpc-owner.md`)
- [ ] T099 [P] [US6] Add "Make co-organizer", the "Co-organizer" badge, and "Remove as co-organizer" controls, and show the full management panel to co-organizers, in `apps/web/modules/meeting-polls/views/RowActions.tsx` and `apps/web/modules/meeting-polls/views/OwnerPanel.tsx`
- [ ] T100 [US6] Add the co-organizer strings and the "not available to co-organizers" delete messages to `packages/i18n/locales/en/common.json`

**Checkpoint**: Co-organizers can run a poll without an account.

---

## Phase 9: User Story 7 - Organizer controls what participants can see (Priority: P3)

**Goal**: Visibility modes EVERYONE / HIDDEN / ANONYMOUS are enforced on the server. The owner can preview the poll as a participant without a reload.

**Independent Test**: Create a HIDDEN poll with three participants. As a participant, confirm only that row and the per-time totals appear, and that no other name or email appears anywhere in the response. Repeat for ANONYMOUS and confirm "Participant 1…3".

### Tests for User Story 7 (required)

- [ ] T101 [P] [US7] Write server-side tests in `packages/features/meeting-polls/services/MeetingPollVisibility.integration-test.ts` that for HIDDEN and ANONYMOUS polls, no participant-facing response contains another participant's name or email (SC-007, `data-model.md` Invariant 5)
- [ ] T102 [P] [US7] Write tests in `packages/features/meeting-polls/services/MeetingPollVisibility.conflicts.integration-test.ts` that no participant-facing response contains owner-calendar conflict data, across all participant procedures (SC-008, `data-model.md` Invariant 6)

### Implementation for User Story 7

- [ ] T103 [US7] Add the Anonymous numbering ("Participant 1…n") ordered by row creation in `MeetingPollVisibilityService.ts` (FR-057)
- [ ] T104 [US7] Apply the visibility mode to comments in `MeetingPollVisibilityService.ts` and in `addComment` (FR-025)
- [ ] T105 [US7] Implement the `previewAsParticipant` query in `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` returning the visitor DTO (FR-059, `contracts/trpc-owner.md`)
- [ ] T106 [P] [US7] Add the "View as participant" toggle that switches the view without a reload in `apps/web/modules/meeting-polls/views/OwnerPanel.tsx` (FR-059)
- [ ] T107 [P] [US7] Add the visibility selector (Everyone sees everything / Hidden / Anonymous) to the poll editor in `apps/web/modules/meeting-polls/views/PollEditor.tsx` (FR-011)
- [ ] T108 [US7] Add visibility strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Visibility holds at the server level, and the owner can check it.

---

## Phase 10: User Story 8 - Poll closes at a deadline and can book automatically (Priority: P3)

**Goal**: An optional deadline closes answers. A group poll with auto-finalize books the most-Yes time at the deadline, earliest on ties, and books nothing when nobody said Yes. The job runs in the Tasker layout.

**Independent Test**: Set a deadline five minutes ahead with auto-finalize on. Poll A has two Yes on one time and one on another, so the two-Yes time is booked. Poll B ties, so the earlier time is booked. Poll C has zero Yes, so nothing is booked, the poll is CLOSED, and the owner gets a deadline reminder.

### Tests for User Story 8 (required)

- [ ] T109 [P] [US8] Write unit tests for `packages/features/meeting-polls/services/MeetingPollAutoFinalizeService.test.ts` covering the most-Yes choice, the earliest-tie rule (FR-052), zero Yes closing without booking (FR-053), and that sign-up sheets are never selected (FR-054)
- [ ] T110 [P] [US8] Write an integration test in `packages/features/meeting-polls/services/MeetingPollAutoFinalizeService.integration-test.ts` that running the job twice books only once, via the `autoFinalizedAt` conditional update (`research.md` R-7)

### Implementation for User Story 8

- [ ] T111 [US8] Implement `packages/features/meeting-polls/services/MeetingPollAutoFinalizeService.ts`: select OPEN GROUP polls with `autoFinalize`, a passed `deadline` and no `autoFinalizedAt` (`data-model.md` `MeetingPoll.autoFinalizedAt`), set `autoFinalizedAt` conditionally first, pick the time with the most Yes using `lib/tally.ts`, and hand off to `MeetingPollFinalizeService` (FR-052)
- [ ] T112 [US8] In `MeetingPollAutoFinalizeService.ts`, when no time has a Yes answer, set `status` to CLOSED and send the deadline reminder without booking (FR-053)
- [ ] T113 [P] [US8] Create the deadline reminder email `packages/emails/meeting-poll-deadline-reminder/`, sent only in the zero-Yes case (FR-053, FR-064)
- [ ] T114 [US8] Create the Tasker layout in `packages/features/meeting-polls/lib/tasker/`: `types.ts`, `MeetingPollTasker.ts`, `MeetingPollTriggerTasker.ts`, `MeetingPollSyncTasker.ts`, following `agents/rules/patterns-trigger-dev.md` and `packages/features/calendars/lib/tasker/` as the reference
- [ ] T115 [US8] Create `packages/features/meeting-polls/lib/tasker/trigger/config.ts` with queue `meeting-polls`, `concurrencyLimit: 5`, `machine: "small-1x"`, and a retry config with `outOfMemory` (`research.md` R-7)
- [ ] T116 [US8] Create `packages/features/meeting-polls/lib/tasker/trigger/schema.ts` and the `schedules.task` in `packages/features/meeting-polls/lib/tasker/trigger/auto-finalize.ts` running every 5 minutes, using a dynamic import of the DI container inside `run` (`agents/rules/patterns-trigger-dev.md`)
- [ ] T117 [US8] Fall back to `MeetingPollSyncTasker` when `ENABLE_ASYNC_TASKER` is `"false"` (`research.md` R-7)
- [ ] T118 [US8] Enforce the deadline at request time in `saveAnswers`, `updateSelf`, `addComment`, `claim` and `unclaim` by calling `isPollClosed` (`data-model.md` State machine rules, FR-015)
- [ ] T119 [P] [US8] Add the deadline picker and auto-finalize toggle (hidden for SIGNUP) to `apps/web/modules/meeting-polls/views/PollEditor.tsx` (FR-013, FR-015)
- [ ] T120 [US8] Add the deadline and auto-finalize strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Deadlines close answers, and auto-finalize books correctly.

---

## Phase 11: User Story 9 - Polls are discoverable from the owner's booking page and embeds (Priority: P3)

**Goal**: An event type with an open poll shows "Vote on a time →" on the owner's public page. Polls can be embedded through the existing embed mechanism with the same permissions as the full page.

**Independent Test**: Create a poll from an event type and leave it open. The owner's public page shows the link under that event type, pointing to the newest open poll. Close the poll and the link disappears.

### Tests for User Story 9 (required)

- [ ] T121 [P] [US9] Write an integration test in `packages/features/meeting-polls/repositories/PrismaMeetingPollRepository.integration-test.ts` that `findLatestOpenBySourceEventTypeId` returns the newest OPEN poll and nothing once closed (FR-062)
- [ ] T122 [P] [US9] Write a test in `apps/web/modules/meeting-polls/views/EmbedMode.test.tsx` that embed mode hides the owner panel for non-owners (FR-063)

### Implementation for User Story 9

- [ ] T123 [US9] Add `findLatestOpenBySourceEventTypeId` to `packages/features/meeting-polls/services/MeetingPollService.ts` as a read for the public page, without Prisma in the view (`contracts/pages-and-email.md` Public booking page link)
- [ ] T124 [US9] Render the "Vote on a time →" link under the event type on the owner's public page in `apps/web/modules/users/` (locate the event-type list view under that folder and link to `/poll/<id>`) (FR-062)
- [ ] T125 [US9] Hide the link when the feature flag is off or no open poll exists by making the link component in `apps/web/modules/users/` (same file as T124) return nothing in that case (FR-062, FR-066)
- [ ] T126 [US9] Make the poll page available as an embed through `packages/embeds`, with embed mode hiding the owner panel for non-owners (FR-063, `contracts/pages-and-email.md` Embed)
- [ ] T127 [US9] Add the link and embed strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Discoverability and embed work.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Behavior that spans stories: limits, feature-off, duplicate, export, activity log, logging, analytics, and final checks.

- [ ] T128 [P] Enforce the instance limits in `MeetingPollService.create` and `MeetingPollInviteService.invite`, refusing with a clear message (FR-068, FR-069, `contracts/trpc-owner.md` limit errors)
- [ ] T129 [P] Apply the feature-off guard (T020) to every owner and participant procedure and to the `/poll/*` pages, showing "This poll is no longer available" and deleting nothing (FR-066, FR-067)
- [ ] T130 Implement `duplicate` in `MeetingPollService.ts` that copies settings, times and the invite list only, never answers, comments, claims, bookings or non-invite rows, and starts Open (FR-007, `data-model.md` Validation rules)
- [ ] T131 Implement `exportCsv` in `MeetingPollService.ts` with one column per time and one row per participant (FR-008)
- [ ] T132 Write the activity log writes for `ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED` and `FINALIZED` in `packages/features/meeting-polls/repositories/PrismaMeetingPollActivityRepository.ts`, and show the log to owners and co-organizers only (FR-072)
- [ ] T133 Add a structured-log helper in `packages/features/meeting-polls/lib/logger.ts` and call it from create, finalize, claim and calendar-check services, recording outcome, latency and size, with the host name only for calendar checks (FR-073)
- [ ] T134 Record the four analytics measures (polls created per week, share created from an event type, median creation-to-finalize time, calendar-check use share, duplicate-participant rate, peak claims per minute) with the existing analytics mechanism (FR-074). Locate the mechanism under `packages/features/` before adding events
- [ ] T135 Add a test that deleting a poll with a finalized booking keeps the booking (FR-006, `data-model.md` Invariant 7) in `packages/features/meeting-polls/services/MeetingPollService.integration-test.ts`
- [ ] T136 Add a test that duplicate never copies answers, claims, bookings or comments (FR-007, `data-model.md` Invariant 8) in `packages/features/meeting-polls/services/MeetingPollService.integration-test.ts`
- [ ] T137 Verify across the tRPC routers and services that no Prisma call sits outside repositories, that every Prisma query uses `select`, that `credential.key` is never returned, and that no `as any` was added (`CLAUDE.md` Don't list)
- [ ] T138 Verify that no participant-facing DTO or log contains a personal token, token hash, cookie hash or full calendar URL (FR-029, FR-073, `research.md` R-8)
- [ ] T139 Confirm every new UI string has a key in `packages/i18n/locales/en/common.json` (CLAUDE.md "Do")
- [ ] T140 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/meeting-polls`, then confirm at least 80% line coverage of new code (`testing-coverage-requirements.md`)
- [ ] T141 Run the eight scenarios in `specs/001-meeting-polls/quickstart.md` by hand. Scenario 6 runs only after G-3 is closed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. T003–T005 wait for G-1. T026–T028 wait for G-2. BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Phase 2. Within the P1 → P3 priority order, each story can be worked on in parallel once Phase 2 is done
- **Final Phase**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. Its test uses answers that US2 creates, but a repository seed can stand in, so US1 stays independently testable
- **US2 (P1)**: Starts after Phase 2. Independent of US1
- **US3 (P2)**: Starts after Phase 2. Reuses `MeetingPollAnswerService` from US2 (T064 modifies it), so run it after US2 lands
- **US4 (P2)**: Starts after Phase 2. Uses the R-4 booking path (G-2) and the finalize booking helper from US1 for shared booking code
- **US5 (P2)**: Starts after Phase 2. Gated by G-3. Ships last
- **US6 (P2)**: Starts after US2 and US3. Relies on the role model and personal links
- **US7 (P3)**: Starts after US2. Its visibility mapper is built in Phase 2 (T018), so this phase adds the modes, toggle and tests
- **US8 (P3)**: Starts after US1 (uses `MeetingPollFinalizeService`) and US2 (answers)
- **US9 (P3)**: Starts after US1 (needs an open poll to link to)

### Within Each User Story

- Tests are written first and must fail before implementation
- Pure logic and repositories before services
- Services before routers, routers before UI
- Strings land in `common.json` in the same phase as their UI

### Parallel Opportunities

- Phase 1: T001 and T002
- Phase 2: T006–T012 (pure logic), T014 and T015 (repositories, after T013), T017 (DTO types), T022
- User stories can run in parallel by different developers once Phase 2 is complete, respecting the dependencies above
- Within a story, tasks marked [P] touch different files

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit tests for poll creation validation in packages/features/meeting-polls/services/MeetingPollService.test.ts"
Task: "Integration test for finalize in packages/features/meeting-polls/services/MeetingPollFinalizeService.integration-test.ts"

# UI together, after the router exists:
Task: "Poll editor in apps/web/modules/meeting-polls/views/PollEditor.tsx"
Task: "Owner panel and Finalize dialog in apps/web/modules/meeting-polls/views/OwnerPanel.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (requires G-1 approval for schema and G-2 for the booking path)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Deploy or demo if ready

### Incremental Delivery

Follow the PR sequence in `plan.md` "Suggested PR sequence". Each PR must stay under 500 lines and 10 code files (CLAUDE.md). Suggested mapping:

1. Schema and flag: T003–T006 (G-1)
2. Domain core: T007–T022, T023–T025
3. Owner CRUD: T032–T034, T038–T045, T130–T131
4. Participant answers: T046–T059, T017–T019
5. Invitations and co-organizers: T060–T068, T093–T100
6. Group finalize: T026–T028, T035–T037, T031
7. Sign-up sheets: T069–T080
8. Auto-finalize: T109–T120
9. Calendar check: T081–T092 (G-3, last)
10. Embed, public link, analytics, feature-off: T121–T141 and T126

---

## Notes

- **Decision: capacity source.** `research.md` R-3 describes a per-time `capacity` column. `data-model.md` is canonical and has no such column, so the per-time limit comes from `MeetingPoll.maxPeoplePerTime` through a join (T073). This avoids a second copy of the limit that could drift.
- **Decision: tests included.** The template makes tests optional, but `plan.md`, `quickstart.md` and the repo's coverage rule require them, so test tasks are included in every story.
- **Decision: visibility mapper in Phase 2.** The mapper (T018) is foundational because the participant DTO is used by US2 before US7. US7 adds the modes, toggle and tests.
- **Decision: duplicate and export in Polish.** FR-007 and FR-008 belong to no user story, so they sit in the Final Phase.
- **Decision: activity log in Polish.** FR-072 spans several stories, so one task covers all six activity kinds.
- Open gates G-1, G-2 and G-3 are not resolved by this task list. Implementation must not start on the schema until the owner approves it.
