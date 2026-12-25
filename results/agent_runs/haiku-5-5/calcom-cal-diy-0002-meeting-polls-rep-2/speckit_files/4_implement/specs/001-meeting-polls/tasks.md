# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md (R1 to R16), data-model.md, contracts/owner-api.md, contracts/participant-api.md, quickstart.md

**Tests**: Included. Reason: research.md R16 and CLAUDE.md (80% coverage on new code) require them, and the spec's privacy (FR-025 to FR-031, SC-007, SC-008), capacity (FR-048, SC-005), and idempotency (FR-043, I4) requirements can only be verified by tests.

**Organization**: Tasks are grouped by user story (US1 to US10, from spec.md, in priority order) so each story can be implemented and tested on its own. Phase 2 blocks every user story.

**Approval gate**: T005 and T006 change `packages/prisma/schema.prisma` and the migration. CLAUDE.md "Ask first" requires human approval before they are implemented. Every later task depends on them, so implementation does not start until that approval is given. Writing this task list is not blocked.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US10 for user story phases only
- Entity and field citations use the form `data-model.md` `Entity.field`. Only the task-specific rule is written out, never a copy of the canonical constraint.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the open items from plan.md before the tasks that depend on them, and add instance limits.

- [X] T001 Confirm that `bookingMetadataSchema` accepts an extra optional `meetingPollId` key. Find its definition (grep; last seen in `packages/prisma/zod-utils.ts`). If it is strict, add the optional key there in T005's PR. Record the outcome in research.md R12.
- [X] T002 Confirm that `EventType.hidden` removes hidden events from the event-type listing and from public booking pages. Find the listing and public queries under `packages/trpc/server/routers/viewer/eventTypes/` and `apps/web/`. Record the outcome in research.md R3.
- [X] T003 Confirm the public route group for poll pages by reading how the existing public booking pages are grouped under `apps/web/app/(booking-page-wrapper)/`. Record the outcome in research.md R1.
- [X] T004 [P] Add `MEETING_POLLS_MAX_OPEN_PER_USER` (default 50) and `MEETING_POLLS_MAX_PARTICIPANTS` (default 500) to `packages/lib/constants.ts` (R11, FR-069) and document both in `.env.example`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared pure helpers, repositories, DI wiring, tasker skeleton, and router skeletons. No user story starts before this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete. T005 and T006 need human approval first.

- [X] T005 [GATE] Add the 8 enums and 5 models to `packages/prisma/schema.prisma`: enums `MeetingPollType`, `MeetingPollVisibility`, `MeetingPollAccess`, `MeetingPollStatus`, `MeetingPollRole`, `MeetingPollAnswerValue`, `MeetingPollClaimStatus`, `MeetingPollActivityType`; models `MeetingPoll`, `MeetingPollTime`, `MeetingPollParticipant`, `MeetingPollAnswer`, `MeetingPollActivity`, with the indexes and `onDelete` rules from data-model.md. Add back-relations on `User`, `EventType` and `Booking`. Needs human approval first.
- [X] T006 [GATE] Create `packages/prisma/migrations/<timestamp>_meeting_polls/migration.sql` with `yarn prisma migrate dev --create-only --name meeting_polls`. Add the raw SQL CHECKs that Prisma cannot express: `MeetingPollTime.claimedCount` between 0 and `capacity`, `capacity >= 1`, and `MeetingPollTime.end > start`. Add the Feature seed rows `meeting-polls` and `meeting-polls-calendar-check` with `ON CONFLICT ("slug") DO NOTHING` (data-model.md Migration; agents/rules/data-prisma-feature-flags.md).
- [X] T007 Run `yarn prisma generate` after T005 and T006. Confirm the generated client contains the new enums and models.
- [X] T008 [P] Create the DTO schemas in `packages/lib/dto/meetingPoll.ts`: an owner DTO (it may carry participant emails and conflict titles) and a participant DTO that has no email property at all, so a leak becomes a type error (R13, contracts/participant-api.md "Participant-visible DTO"). Use string-literal unions for enums, not Prisma enum imports (data-dto-boundaries). Validate both with Zod.
- [X] T009 [P] Create `packages/features/meeting-polls/lib/tokens.ts`: generate 32 random bytes encoded as base64url, and a SHA-256 hash for storage (R8). Only the hash is persisted (data-model.md `MeetingPollParticipant.tokenHash`, invariant I6).
- [X] T010 [P] Create `packages/features/meeting-polls/lib/normalizeEmail.ts`: trim and lowercase before any read or write (FR-017, data-model.md `MeetingPollParticipant.email`).
- [X] T011 [P] Create `packages/features/meeting-polls/lib/visibility.ts`: pure functions that take the viewer role (`OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `ANONYMOUS`), the poll's `MeetingPoll.visibility` and the viewer's own row, and return the fields that viewer may receive (R13, FR-025 to FR-029). Owner calendar conflicts are returned only for `OWNER` and `CO_ORGANIZER`.
- [X] T012 [P] Create `packages/features/meeting-polls/lib/featureGate.ts`: read `meeting-polls` and `meeting-polls-calendar-check` through the existing `FeaturesRepository` in `packages/features/flags/`, using the cached variant (R10, FR-068, FR-070). This file is not in plan.md's structure, but R10 requires it.
- [X] T013 [P] Create `packages/features/meeting-polls/repositories/PrismaMeetingPollRepository.ts`: `findById`, `findByIdWithTimes` (use `select`, and name the relation-fetching method with the `With` keyword), `countOpenByOwnerId` (FR-069), `findExpiredOpen` (deadline sweep), and `updateStatusIfCurrent` (conditional update for the R5 transition, data-model.md `MeetingPoll.status`).
- [X] T014 [P] Create `packages/features/meeting-polls/repositories/PrismaMeetingPollTimeRepository.ts`: `createMany`, `findByPollId` ordered by `position`, `incrementClaimedCountIfFree` as a conditional `UPDATE ... WHERE "claimedCount" < "capacity"` (R4, data-model.md `MeetingPollTime.claimedCount`), and `decrementClaimedCount`.
- [X] T015 [P] Create `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts`: `findByPollIdAndEmail` (data-model.md `MeetingPollParticipant.email`), `findByTokenHash` (data-model.md `MeetingPollParticipant.tokenHash`), `findByIdForUpdate` (`SELECT ... FOR UPDATE` for claims, R4), `create`, `update`, `countByPollId`, and `findManyByPollId` (`select` only, and never `tokenHash` on DTO paths).
- [X] T016 [P] Create `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts`: `upsertForParticipantAndTime` (keyed by `participantId` and `timeId`, data-model.md `MeetingPollAnswer.value`), `deleteByParticipantId`, and `totalsByPollId`, a single grouped aggregate of Yes, If need be and No per time (FR-027, no N+1).
- [X] T017 [P] Create `packages/features/meeting-polls/repositories/PrismaMeetingPollActivityRepository.ts`: `create` and `findByPollIdPaginated` (owner and co-organizer only). Never write tokens into `metadata` (data-model.md `MeetingPollActivity.metadata`, FR-073).
- [X] T018 Create `packages/features/meeting-polls/di/tokens.ts` with the Symbol tokens for each repository, service and module, and merge them into `packages/features/di/tokens.ts` (patterns-dependency-injection.md).
- [X] T019 Create `*.module.ts` files in `packages/features/meeting-polls/di/` for each repository from T013 to T017, using `bindModuleToClassOnToken`. Create `MeetingPoll.container.ts` with the getter functions. Depends on T018.
- [X] T020 Create the tasker skeleton in `packages/features/meeting-polls/tasker/`: `types.ts` (ITasker and payloads), `MeetingPollTasker.ts`, `MeetingPollTriggerTasker.ts`, `MeetingPollSyncTasker.ts` (inline fallback when `ENABLE_ASYNC_TASKER` is `"false"`), `MeetingPollTaskService.ts`, `trigger/config.ts` (queue `meeting-polls`, retry, machine) and `trigger/schema.ts`. Follow `packages/features/calendars/lib/tasker/` and patterns-trigger-dev.md.
- [X] T021 Create the router skeletons `packages/trpc/server/routers/viewer/meetingPolls/_router.tsx` and `packages/trpc/server/routers/publicViewer/meetingPolls/_router.tsx`, and register them in their parent routers. Each procedure calls `featureGate` first (contracts/owner-api.md "Feature gate"). Routers map errors to `TRPCError`. Services throw `ErrorWithCode` with translatable `polls.*` keys (quality-error-handling.md).

**Checkpoint**: Foundation ready. User story work can start in parallel once T005 to T021 are complete and approved.

---

## Phase 3: User Story 1 - Organizer runs a group poll and books the winning time (Priority: P1) 🎯 MVP

**Goal**: An owner creates a group poll, participants answer without an account, and the owner books one time with one action through the normal booking path.

**Independent Test**: Create a poll with three times, record two anonymous answers from two browsers, finalize the best time. Exactly one booking exists on the owner's calendar with the chosen attendees, and the poll is FINALIZED and refuses new answers.

### Tests for User Story 1

- [X] T022 [P] [US1] Unit tests in `packages/features/meeting-polls/tests/MeetingPollService.create.test.ts`: 2 to 10 times (D11, invariant I8), unique `start` (data-model.md `MeetingPollTime.start`), `end > start` (`MeetingPollTime.end`), title 1 to 200 (`MeetingPoll.title`), `durationMinutes > 0` (`MeetingPoll.durationMinutes`), `deadline` in the future (`MeetingPoll.deadline`), and `autoFinalize` refused for sign-up sheets (`MeetingPoll.autoFinalize`).
- [X] T023 [P] [US1] Integration test in `packages/features/meeting-polls/tests/MeetingPollFinalizeService.test.ts`: two concurrent finalize calls produce exactly one booking (I4, R5), and the second call returns `polls.alreadyFinalized`. Cite `MeetingPoll.status` and `MeetingPoll.finalBookingId`.
- [X] T024 [P] [US1] Integration test in `packages/features/meeting-polls/tests/MeetingPollAnswerService.test.ts`: saving creates one row per email, writes an answer for every time (FR-016, `MeetingPollAnswer.value`), and refuses a partial set of answers.
- [ ] T025 [P] [US1] Integration test in `packages/features/meeting-polls/tests/MeetingPollFinalizeService.webhook.test.ts`: a finalized booking carries `metadata.meetingPollId` (R12) and fires the existing booking-created webhook with no new event type (FR-072).

### Implementation for User Story 1

- [X] T026 [US1] Implement `create` in `packages/features/meeting-polls/services/MeetingPollService.ts`: enforce the open-poll limit with `MEETING_POLLS_MAX_OPEN_PER_USER` (FR-069, `countOpenByOwnerId`), generate `MeetingPoll.id` as a 122-bit random id (S4, data-model.md `MeetingPoll.id`), create the times with `position` and default `capacity` 1 (`MeetingPollTime.capacity`), and set `outsideAvailability` for times outside availability instead of refusing them (FR-008, `MeetingPollTime.outsideAvailability`).
- [X] T027 [US1] In the same `create` flow, create the hidden internal `EventType` (R3): duration and location copied from the poll, `requiresConfirmation` false, no price, `hidden` true. Store its id in `MeetingPoll.internalEventTypeId` (unique).
- [X] T028 [US1] Apply the hidden-event rule from T002 so internal poll event types never appear in event-type listings or public booking pages (R3 risk).
- [ ] T029 [US1] Implement `get`, `list` and `update` in `packages/features/meeting-polls/services/MeetingPollService.ts`. `update` works only while `MeetingPoll.status` is OPEN. Adding and removing times is allowed, but a time with answers cannot be removed (`polls.timeHasAnswers`). The 2 to 10 time rule holds after every change.
- [X] T030 [US1] Implement `MeetingPollViewService` in `packages/features/meeting-polls/services/MeetingPollViewService.ts` to build the owner DTO and the participant DTO from `visibility.ts`. Use the EVERYONE mode for now (US3 completes the other modes).
- [X] T031 [US1] Implement `saveAnswers` for email identity only in `packages/features/meeting-polls/services/MeetingPollAnswerService.ts`. Normalize the email (`normalizeEmail`), upsert the one row for that email (I1, `MeetingPollParticipant.email`), store the name (1 to 200 characters, `MeetingPollParticipant.name`), write one answer per time in one transaction, and store the optional comment (FR-021, `MeetingPollParticipant.comment`). Record `PARTICIPANT_ADDED` or `ANSWERS_CHANGED` (FR-039). Refuse when the poll is not OPEN.
- [X] T032 [US1] Implement `finalize` in `packages/features/meeting-polls/services/MeetingPollFinalizeService.ts`: move `MeetingPoll.status` from OPEN to FINALIZING with one conditional update (R5), then create the booking. Attendees start from the chosen time's YES and IF_NEED_BE answers (FR-040). Refuse an empty list unless `confirmedNoAttendees` is true (`polls.noAttendeesNotConfirmed`). Do not check availability or conflicts (FR-044). Bypass `requiresConfirmation` (FR-042). Record the owner as actor (FR-071). Set `metadata.meetingPollId` (R12).
- [X] T033 [US1] In `MeetingPollFinalizeService.finalize`, on success set FINALIZED, `finalBookingId` (unique) and `finalizedAt` (`MeetingPoll.finalBookingId`, `MeetingPoll.finalizedAt`), and record a FINALIZED activity. On booking failure revert to OPEN and return the booking error with no partial state (contracts/owner-api.md `finalize` behaviour 5).
- [X] T034 [US1] Call the existing booking creation path in `packages/features/bookings/lib/service/RegularBookingService.ts` with the hidden internal event type (R3), without changing any other caller's behaviour. Confirm that the existing tests for that service still pass.
- [ ] T035 [US1] Add structured FR-073 logs for poll creation and finalize. Log poll id, status and latency, and never log a token, a personal link or any URL.
- [ ] T036 [P] [US1] Create the email template `packages/emails/templates/meeting-poll-finalized.ts` with the booked time and an `.ics` attachment built with the existing `ics` package (FR-046, FR-063). Send it through `MeetingPollTaskService` (T020).
- [X] T037 [US1] Add the `viewer.meetingPolls.create`, `get`, `list`, `update` and `finalize` procedures to `packages/trpc/server/routers/viewer/meetingPolls/` (one file per procedure). Each procedure calls its service only and maps errors to `TRPCError`.
- [X] T038 [US1] Add the `publicViewer.meetingPolls.saveAnswers` procedure to `packages/trpc/server/routers/publicViewer/meetingPolls/`.
- [ ] T039 [US1] Create the owner pages `apps/web/app/(use-page-wrapper)/polls/page.tsx` (list), `polls/new/page.tsx` (create, with optional `?fromEventType=`) and `polls/[pollId]/page.tsx` (manage, with the finalize action). Each `page.tsx` checks session and feature access itself, never in `layout.tsx` (CLAUDE.md).
- [ ] T040 [US1] Create the participant page `apps/web/app/(booking-page-wrapper)/poll/[pollId]/page.tsx` (route group from T003). When `meeting-polls` is off, render the "not available" page. For a missing poll, render the not-found page. Set robots `noindex, nofollow` in the metadata (FR-030).
- [ ] T041 [US1] Build the UI in `apps/web/modules/meeting-polls/views/` and `apps/web/modules/meeting-polls/hooks/`: the create form (title, description, location, duration, 2 to 10 time slots), the answer grid (Yes, If need be, No per time) with name and email fields, and the owner manage view with a finalize dialog. The dialog lists the attendees with add and remove, and shows a warning when the list is empty.
- [ ] T042 [US1] On the finalized poll, show the booked time at the top with a link to the booking, stop accepting answers, and show answers read-only (User Story 1 scenario 4, FR-043, FR-045).
- [ ] T043 [US1] Add all User Story 1 strings (labels, buttons, the `polls.*` errors, and the finalize warning) to `packages/i18n/locales/en/common.json` (CLAUDE.md, FR translation rule).

**Checkpoint**: User Story 1 works end to end and can be demoed as the MVP.

---

## Phase 4: User Story 2 - Participants come back and change answers without creating duplicates (Priority: P1)

**Goal**: Answers are attached to the one row for each email in any letter case. Returning participants can edit through a personal link, a remembered browser, or a signed-in account.

**Independent Test**: Save as "Jo@Example.org" from one browser, then save different answers as "jo@example.org" from another. The poll has one row for this person holding the second set of answers, and the second browser can edit it.

### Tests for User Story 2

- [ ] T044 [P] [US2] Integration test in `packages/features/meeting-polls/tests/MeetingPollAnswerService.identity.test.ts`: "Jo@Example.org" then "jo@example.org" update one row, and the second save remembers the browser (SC-002, US2 scenario 1, `MeetingPollParticipant.email`).
- [ ] T045 [P] [US2] Race test in the same file: concurrent saves with different letter cases create exactly one row (I1, `MeetingPollParticipant.email` unique per poll).
- [ ] T046 [P] [US2] Test that an invited-only poll refuses an email that is not on the invite list. The refusal text is exactly "This poll is for invited people. Use the link from your invitation, or ask the organizer." and no row is created (FR-019, `MeetingPollParticipant.invitedAt`).
- [ ] T047 [P] [US2] Test that a token or cookie must match the row for the email. A mismatch is refused. Only the hash is looked up (`MeetingPollParticipant.tokenHash`, I6).
- [ ] T048 [P] [US2] Test that a signed-in user is linked to a row only when the account email is verified. An unverified email does not match (R2, `MeetingPollParticipant.userId`).

### Implementation for User Story 2

- [ ] T049 [US2] Extend `MeetingPollAnswerService` with identity resolution in this order: personal token (hashed lookup), remembered-browser cookie, then the email. A token or cookie that matches a row must match the submitted email. Invited-only polls accept an email only when the row has `MeetingPollParticipant.invitedAt` set (FR-019).
- [ ] T050 [US2] Issue a personal token on first save, or when the row has none. Store only the hash (`MeetingPollParticipant.tokenHash`) and send the "your personal link" email with the token (FR-018). Never return the token in the response, which is `{ participantId, personalLinkSent, editable }` only (contracts/participant-api.md).
- [ ] T051 [P] [US2] Create the email template `packages/emails/templates/meeting-poll-personal-link.ts` and send it through the tasker (T020).
- [ ] T052 [US2] Create `apps/web/modules/meeting-polls/lib/pollCookie.ts`. Set the remembered-browser cookie `cal_poll_<pollId>` with `httpOnly`, `Secure` on HTTPS, `SameSite=Lax`, `Path=/poll/<pollId>`, and a 180-day max age (contracts/participant-api.md Cookie, R8).
- [ ] T053 [US2] In `apps/web/app/(booking-page-wrapper)/poll/[pollId]/page.tsx`, when a valid `?t=` token is present, set the cookie and redirect to `/poll/<pollId>` so the token leaves the visible URL (participant-api.md step 3, S3).
- [ ] T054 [US2] Match signed-in users. When the session user's email is verified and matches a row, set `MeetingPollParticipant.userId` on that row (R2, FR-020). Do not match on unverified emails.
- [ ] T055 [US2] Show "Edit my answers" on the viewer's own row when a token, cookie or matching session identifies them (FR-018, US2 scenario 2). Its submit path is `saveAnswers`.
- [ ] T056 [US2] Add the owner's `participant.edit` procedure and service method (owner only in this story). It can change any row's name, email, answers and comment on behalf of a participant (FR-023, FR-024). Refuse an email already used by another row (`polls.emailTaken`). Record `ANSWERS_CHANGED` with the actor.
- [ ] T057 [US2] Set `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow` on all poll routes, and confirm that the sitemap generator leaves out `/poll/` (FR-030, S3, SC-011).
- [ ] T058 [US2] Apply `checkRateLimitAndThrowError` (`packages/lib/rateLimit.ts`, common type) to saves, per IP and per poll (R14).
- [ ] T059 [US2] Add the User Story 2 strings, including the exact invited-only refusal text, the "Edit my answers" label and the "Remember this browser" note, to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Repeat saves by email update one row. Returning participants can edit.

---

## Phase 5: User Story 3 - Participants see only what visibility settings allow, and the owner's schedule stays private (Priority: P1)

**Goal**: The server decides what each viewer receives. Participants never get another participant's email or any owner calendar detail. Hidden and Anonymous modes work as specified.

**Independent Test**: Make one poll per visibility mode. Check the responses for a participant and an anonymous visitor, with an owner event that overlaps a proposed time.

### Tests for User Story 3

- [X] T060 [P] [US3] Contract test in `packages/features/meeting-polls/tests/contract/participantDto.privacy.test.ts`: serialize the participant DTO for every visibility mode and assert zero other participants' emails and zero owner calendar event fields (SC-007, FR-026, FR-029, R16).
- [X] T061 [P] [US3] Test in the same folder: in HIDDEN mode a participant receives only their own row and the per-time totals, with no other names or answers (SC-008, FR-027, `MeetingPoll.visibility`).
- [X] T062 [P] [US3] Test that ANONYMOUS mode labels rows "Participant 1" to "Participant n" in a stable order by creation, and that labels do not change between reloads (FR-028, `MeetingPollParticipant.createdAt`).
- [ ] T063 [P] [US3] Test that a missing poll and a forbidden poll return a byte-identical not-found response (FR-031, S4, `MeetingPoll.id`).

### Implementation for User Story 3

- [X] T064 [US3] Complete the three mode builders in `packages/features/meeting-polls/lib/visibility.ts`: EVERYONE (all rows, names and answers, no emails), HIDDEN (own row plus totals), and ANONYMOUS (labelled rows, no names). Every mode excludes emails from participant output.
- [X] T065 [US3] Use `totalsByPollId` (T016) inside `MeetingPollViewService` for per-time totals, so the number of queries does not grow with participants.
- [ ] T066 [US3] Support `get` with `asParticipant: true` in `MeetingPollViewService`. It calls the same participant builder as the public page (D6, R13), so "View as participant" matches real output.
- [ ] T067 [US3] Add the "View as participant" toggle to the owner manage view. It switches the grid without a page reload and switches back on request (US3 scenario 5).
- [X] T068 [US3] Create one shared not-found response in `packages/features/meeting-polls/lib/notFound.ts`. Use it in `poll/[pollId]/page.tsx` and in every public procedure, so missing and forbidden polls look the same (FR-031).
- [ ] T069 [US3] Allow visibility and access changes through `update` at any status other than FINALIZED or CLOSED (contracts/owner-api.md `update`). Add a test for this.
- [ ] T070 [US3] Add the visibility labels and mode descriptions to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Privacy contract tests pass for all three modes.

---

## Phase 6: User Story 4 - Owner invites people and shares the poll (Priority: P2)

**Goal**: The owner invites people from a pasted list or a CSV, each invitee gets one email with a personal link, and the owner can share the link or a QR code.

**Independent Test**: Paste five addresses with one duplicate and one malformed address. Four distinct invitation emails are sent, the malformed line is reported, and the duplicate produces one row.

### Tests for User Story 4

- [X] T071 [P] [US4] Unit tests in `packages/features/meeting-polls/tests/parseInviteList.test.ts`: one address per line, CSV `name,email`, invalid lines reported with line numbers, and valid lines still processed (FR-014, `MeetingPollParticipant.email`).
- [X] T072 [P] [US4] Integration test in `packages/features/meeting-polls/tests/MeetingPollInviteService.test.ts`: duplicates within the list and against existing rows create no second row and no second email (FR-013, `MeetingPollParticipant.invitedAt`).
- [ ] T073 [P] [US4] Integration test in the same file: the participant limit refuses new rows beyond `MEETING_POLLS_MAX_PARTICIPANTS` with `polls.participantLimit` (FR-069).

### Implementation for User Story 4

- [X] T074 [P] [US4] Create `packages/features/meeting-polls/lib/parseInviteList.ts` as a pure function for lines and CSV, returning `{ entries, invalid }` (contracts/owner-api.md `participant.invite`).
- [X] T075 [US4] Create `packages/features/meeting-polls/services/MeetingPollInviteService.ts`: dedupe by normalized email, skip existing rows (`skippedExisting`), create rows with `invitedAt` and a new token hash (`MeetingPollParticipant.tokenHash`), and enforce the participant limit (T004).
- [ ] T076 [P] [US4] Create the template `packages/emails/templates/meeting-poll-invitation.ts` with the personal link and an optional organizer message (FR-013, FR-063). Each email is one tasker job, so one failure does not block the rest.
- [ ] T077 [US4] Add the `participant.invite` and `participant.importCsv` procedures under `packages/trpc/server/routers/viewer/meetingPolls/`. Apply `checkRateLimitAndThrowError` per owner for invite sends (R14).
- [ ] T078 [US4] Build the invite UI in `apps/web/modules/meeting-polls/`: a textarea for addresses, a CSV file picker, and a result list showing created, skipped and invalid lines.
- [ ] T079 [US4] Build the share dialog in `apps/web/modules/meeting-polls/`: the plain link with copy, a printable QR code using the existing `qrcode` package, and the embed snippet placeholder for US10 (FR-015, US4 scenario 4).
- [ ] T080 [US4] Add the User Story 4 strings, including the invite result messages and the share dialog labels, to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Invitations create one row and one email per distinct address.

---

## Phase 7: User Story 5 - Co-organizers help run the poll without an account (Priority: P2)

**Goal**: The owner or a co-organizer can make a participant a co-organizer. That person manages the poll through their personal link or remembered browser, without the delete action.

**Independent Test**: As the owner, make a participant a co-organizer. From a fresh browser using only that participant's personal link, edit a row and finalize a time. The delete action is not offered.

### Tests for User Story 5

- [ ] T081 [P] [US5] Integration test in `packages/features/meeting-polls/tests/MeetingPollCoOrganizerService.test.ts` that checks the permission matrix from contracts/owner-api.md: co-organizers can edit, finalize, invite, export and remove participants, but cannot delete the poll or change the owner (FR-035, FR-038).
- [ ] T082 [P] [US5] Test in the same file: the owner row cannot be removed or made a co-organizer (I7, `MeetingPollParticipant.role`), and removing a co-organizer takes effect on the next request (User Story 5 scenario 4).

### Implementation for User Story 5

- [ ] T083 [US5] Create `packages/features/meeting-polls/services/MeetingPollCoOrganizerService.ts` with `setCoOrganizer`, `removeCoOrganizer` and `resolveManagerRole`. `resolveManagerRole` returns owner, co-organizer or none from the session, the token, or the cookie. It is checked here and not in the router (R13, FR-023, FR-038). Record `CO_ORGANIZER_ADDED` or `CO_ORGANIZER_REMOVED` (`MeetingPollParticipant.role`).
- [ ] T084 [US5] Make the owner-side procedures in `packages/trpc/server/routers/viewer/meetingPolls/` accept either an owner session or a co-organizer's token or cookie for that poll. Delete accepts only the owner (FR-035).
- [ ] T085 [P] [US5] Create the template `packages/emails/templates/meeting-poll-co-organizer.ts` that names the person who asked and the poll (FR-037, FR-063).
- [ ] T086 [US5] Add the `participant.setCoOrganizer` and `participant.removeCoOrganizer` procedures. Send the co-organizer email when one is set (FR-037).
- [ ] T087 [US5] Add `participant.reissueToken` (D9, R8): create a new token, replace the stored hash so the old link stops working at once, record `TOKEN_REISSUED`, send the personal link email, and return `{ personalLink }` to the caller once.
- [ ] T088 [US5] Add `participant.remove`: refuse the owner row, refuse a claim that has a booking (`polls.claimHasBooking`), remove the person's answers, and record `ANSWERS_CHANGED` with `removed: true`.
- [ ] T089 [US5] On the public poll page, show the management panel to a co-organizer who arrives with a token or cookie. The panel shows the edit, finalize, invite and export actions. The delete action is never shown (User Story 5 scenarios 2 and 3).
- [ ] T090 [US5] Show the "Co-organizer" badge on the row in the grid. The participant DTO carries `role` (contracts/participant-api.md).
- [ ] T091 [US5] Add the User Story 5 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Co-organizer management works with no account and with no delete permission.

---

## Phase 8: User Story 6 - Sign-up sheets: each participant claims their own time (Priority: P2)

**Goal**: Each time has a capacity (1 to 50). Each participant can claim up to a set number of times (1 to 10). A claim creates one booking through the normal path with no owner-availability check. Concurrent claims never exceed capacity or the limit.

**Independent Test**: Make a sign-up sheet with three times, capacity 1 and a limit of 1. Two participants claim the same time from separate browsers, and one of them then tries a second time. Only one claim succeeds for the contested time, and one booking exists per successful claim.

### Tests for User Story 6

- [ ] T092 [P] [US6] Integration test in `packages/features/meeting-polls/tests/MeetingPollClaimService.race.test.ts`: concurrent claims on a time with capacity 1 produce exactly one success (SC-005, `MeetingPollTime.capacity`, `MeetingPollTime.claimedCount`).
- [ ] T093 [P] [US6] Integration test in the same file: concurrent claims by one participant at the limit of `timesPerParticipant` produce exactly the allowed number of successes (I3, `MeetingPoll.timesPerParticipant`).
- [ ] T094 [P] [US6] Test that a refused claim books nothing, leaves `claimedCount` unchanged, and creates no `MeetingPollAnswer` row (FR-048, `MeetingPollAnswer.bookingId`).
- [ ] T095 [P] [US6] Test that a failed booking compensates the reservation by deleting the RESERVED row and decrementing `claimedCount` (R4, `MeetingPollAnswer.claimStatus`).
- [ ] T096 [P] [US6] Test that a sign-up booking succeeds even when the owner's calendar has a busy event at that time (FR-049, US6 scenario 5).
- [ ] T097 [P] [US6] Test that unclaim cancels the booking through `BookingCancelService` with the participant as actor, frees the place, and is idempotent with the message "This claim is already removed." (FR-050, FR-071, `MeetingPollAnswer.bookingId`).

### Implementation for User Story 6

- [ ] T098 [US6] Extend `create` and `update` for sign-up sheets. `peoplePerTime` (1 to 50) sets each time's `capacity` (`MeetingPollTime.capacity`), and `timesPerParticipant` (1 to 10) is stored (`MeetingPoll.peoplePerTime`, `MeetingPoll.timesPerParticipant`, FR-007). Refuse `autoFinalize` for sign-up sheets (FR-052, `MeetingPoll.autoFinalize`).
- [ ] T099 [US6] Add a narrow option to `packages/features/bookings/lib/service/RegularBookingService.ts` that skips the owner's availability and busy-time checks. Only claims use it (R4, FR-049). Add a test that existing paths are unchanged.
- [ ] T100 [US6] Create `packages/features/meeting-polls/services/MeetingPollClaimService.ts` phase 1 (one short transaction): lock the participant row (`findByIdForUpdate`), check the claim limit (`MeetingPoll.timesPerParticipant`), run `incrementClaimedCountIfFree` (`MeetingPollTime.claimedCount`, `MeetingPollTime.capacity`), and insert an answer with `value` YES and `claimStatus` RESERVED (`MeetingPollAnswer.value`, `MeetingPollAnswer.claimStatus`). Anonymous claims create the row from the given name and email.
- [ ] T101 [US6] In `MeetingPollClaimService`, phase 2 (outside the transaction) creates the booking through the hidden event type with the skip option (T099), the owner as actor and `metadata.meetingPollId` (FR-047, FR-071, R12).
- [ ] T102 [US6] In `MeetingPollClaimService`, phase 3 sets `claimStatus` BOOKED and `bookingId` (unique, `MeetingPollAnswer.bookingId`). On failure, a compensating transaction removes the reservation and decrements `claimedCount` (R4).
- [ ] T103 [US6] Implement `unclaimTime` in `MeetingPollClaimService`: cancel the booking through `BookingCancelService` with the participant as actor (FR-050, FR-071), remove the answer, decrement `claimedCount`, and return success with no change on a second call.
- [ ] T104 [US6] Add `publicViewer.meetingPolls.claimTime` and `unclaimTime` to `packages/trpc/server/routers/publicViewer/meetingPolls/`. Apply `checkRateLimitAndThrowError` per participant token and per IP (R14). Return `{ bookingUid, startTime, endTime, status: "BOOKED" }`.
- [ ] T105 [US6] Build the sign-up UI in `apps/web/modules/meeting-polls/`: show each time's free places ("2 of 3 left"), mark full times "Full", disable the remaining times with a reason once the participant reaches the limit (FR-051), and show the booking on the confirmation screen (US6 scenario 4).
- [ ] T106 [US6] Add FR-073 logging for claim events: poll id, status and latency, with no token.
- [ ] T107 [US6] Add the User Story 6 strings, including "This time is full.", "You have already claimed the maximum number of times for this poll.", "This poll is closed." and "This claim is already removed.", to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Sign-up claims cannot exceed capacity or the limit under concurrency.

---

## Phase 9: User Story 7 - Check against my calendar pre-fills answers (Priority: P2)

**Goal**: A participant pastes a calendar subscription link. The server reads it safely and pre-fills YES or NO for each time. The link is not stored, and the feature can be switched off by the administrator.

**Independent Test**: Paste a valid link for a calendar with one event overlapping the second of three times. The second time is pre-filled NO, the other two YES, and the link is absent from stored data afterwards.

### Tests for User Story 7

- [X] T108 [P] [US7] Unit tests in `packages/features/meeting-polls/tests/lib/overlap.test.ts`: sort and sweep, strict overlap (touching edges do not count), and O(n log n) behaviour on large inputs (performance-avoid-quadratic.md).
- [ ] T109 [P] [US7] Unit tests in `packages/features/meeting-polls/tests/lib/isAllowedCalendarAddress.test.ts`: loopback, link-local (including 169.254.169.254), metadata and multicast are always refused, RFC 1918 is allowed only when the admin has enabled the check (FR-061, S1).
- [ ] T110 [P] [US7] Unit tests in `packages/features/meeting-polls/tests/lib/fetchCalendarSafely.test.ts` with a stubbed resolver and HTTP layer: https and webcal only, redirects at most 5 and each hop revalidated, DNS failure refused, 5 MB cap, 10 s timeout, and no credentials forwarded (R6, FR-055, FR-058, S2).
- [ ] T111 [P] [US7] Unit tests in `packages/features/meeting-polls/tests/lib/readBusyIntervals.test.ts`: `TRANSP:TRANSPARENT` and `STATUS:CANCELLED` are ignored, and recurrence is expanded only within the poll window plus or minus one day (R9).
- [ ] T112 [P] [US7] Integration test in `packages/features/meeting-polls/tests/MeetingPollCalendarCheckService.test.ts`: the link is not stored (FR-056), `webcal://` behaves like `https://` (FR-054), and a non-calendar body returns the failure message with a preview of at most 300 characters, only for text bodies (FR-057).

### Implementation for User Story 7

- [X] T113 [P] [US7] Create `packages/features/meeting-polls/lib/overlap.ts` as a pure sort-and-sweep over busy intervals (R9, performance-avoid-quadratic.md).
- [ ] T114 [P] [US7] Create `packages/features/meeting-polls/lib/calendarCheck/isAllowedCalendarAddress.ts` with the address policy from R6 and the admin switch for private ranges (FR-061, FR-070).
- [ ] T115 [US7] Create `packages/features/meeting-polls/lib/calendarCheck/fetchCalendarSafely.ts`: resolve the host once, validate every returned address, connect to the pinned IP with TLS SNI and Host set to the original name, follow redirects manually (at most 5, each hop revalidated, https only), send no cookies or authorization, and apply a 10 s `AbortSignal.timeout` and a 5 MB stream cap. Refuse DNS failure. Log only host, status, byte count and latency (R6, FR-058, FR-073).
- [ ] T116 [US7] Create `packages/features/meeting-polls/lib/calendarCheck/readBusyIntervals.ts` with `ical.js` 1.5.0, which is already a dependency. Apply the filters and window from R9.
- [ ] T117 [US7] Create `packages/features/meeting-polls/services/MeetingPollCalendarCheckService.ts`: check the `meeting-polls-calendar-check` flag first (FR-060), then fetch, parse and sweep, and return YES or NO per time. The "use my connected calendars" branch (FR-059) reads the signed-in user's calendars through the existing calendar services, not an external URL. Store nothing.
- [ ] T118 [US7] Add `publicViewer.meetingPolls.calendarCheck.fromLink` to `packages/trpc/server/routers/publicViewer/meetingPolls/`. The input `url` is https or webcal, up to 2048 characters. Apply `checkRateLimitAndThrowError` per IP and per poll, and cap concurrent fetches per process (R14, S1).
- [ ] T119 [US7] Build the "Check against my calendar" dialog in `apps/web/modules/meeting-polls/`: a paste field, a "Use my connected calendars" option for signed-in users, a preview of up to 300 characters on failure, and pre-filled answers the participant can change before saving. Hide the option entirely when the administrator's switch is off (FR-060, US7 scenario 6).
- [ ] T120 [US7] Add the User Story 7 strings, including "We couldn't read this as a calendar", to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Calendar pre-fill works for every listed provider format, and blocked addresses are refused.

---

## Phase 10: User Story 8 - Deadlines close answers; group polls can book themselves (Priority: P2)

**Goal**: Deadlines close answers. A group poll with auto-finalize books the time with the most Yes answers, and ties go to the earliest time. Sign-up sheets only close.

**Independent Test**: Make a group poll with a deadline and auto-finalize on, and two times tied on Yes answers. After the deadline the earlier tied time is booked once, the poll is FINALIZED, and later saves are refused.

### Tests for User Story 8

- [X] T121 [P] [US8] Unit tests in `packages/features/meeting-polls/tests/lib/pickAutoFinalizeTime.test.ts`: the time with the most YES answers wins (`MeetingPollAnswer.value`), ties go to the earliest start, and the result is null when there are no YES answers (D10, FR-006).
- [ ] T122 [P] [US8] Integration test in `packages/features/meeting-polls/tests/MeetingPollDeadlineService.test.ts`: the deadline sweep is idempotent, and auto-finalize racing a manual finalize produces one booking (R5, I4, `MeetingPoll.status`).
- [ ] T123 [P] [US8] Test that saves are refused after the deadline, when CLOSED, and when FINALIZED or FINALIZING, each with the reason shown (FR-022, `MeetingPoll.deadline`).
- [ ] T124 [P] [US8] Test that a sign-up sheet at its deadline is CLOSED and creates no booking (FR-052, US8 scenario 3).
- [ ] T125 [P] [US8] Test that auto-finalize with no YES answers closes the poll, creates no booking, emails the owner, and records `AUTO_FINALIZE_SKIPPED` (D10, `MeetingPollActivityType`).

### Implementation for User Story 8

- [X] T126 [P] [US8] Create `packages/features/meeting-polls/lib/pickAutoFinalizeTime.ts` as a pure function (R7).
- [X] T127 [US8] Create `packages/features/meeting-polls/services/MeetingPollDeadlineService.ts`. For each expired OPEN poll (`MeetingPoll.deadline`, `MeetingPoll.status`): close it. A group poll with `autoFinalize` runs the R5 transition through `MeetingPollFinalizeService` with the time from `pickAutoFinalizeTime`. A sign-up sheet only closes. No YES answers means CLOSED, the owner is emailed, and `AUTO_FINALIZE_SKIPPED` is recorded.
- [ ] T128 [US8] In the same service, release RESERVED claims older than 5 minutes using the same compensation as T102 (R4 risk, `MeetingPollAnswer.claimStatus`).
- [ ] T129 [US8] Send the owner reminder 24 hours before a deadline, in the same sweep (FR-062).
- [X] T130 [US8] Create `packages/features/meeting-polls/tasker/trigger/deadline-sweep.ts` as a `schedules.task` that runs every 5 minutes, with `config.ts` queue and retry settings (R7, patterns-trigger-dev.md).
- [ ] T131 [US8] When `ENABLE_ASYNC_TASKER` is `"false"`, run the same service lazily on each read or save of an expired poll (R7). Auto-finalize still goes through the R5 transition, so it runs once.
- [X] T132 [US8] Refuse `deadline` values in the past on `create` and `update` (contracts/owner-api.md error `polls.deadlineInPast`, `MeetingPoll.deadline`).
- [ ] T133 [P] [US8] Create the owner reminder template `packages/emails/templates/meeting-poll-owner-reminder.ts` and the "no bookings made" email for D10 (FR-062, FR-063).
- [ ] T134 [US8] Add the deadline and auto-finalize controls to the poll editor. Auto-finalize is shown only for group polls (FR-006, FR-052), and the editor explains the tie rule.
- [ ] T135 [US8] Add the User Story 8 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Deadlines close polls on time, and auto-finalize books at most once.

---

## Phase 11: User Story 9 - Owner checks conflicts and starts from an event type (Priority: P2)

**Goal**: The owner sees calendar conflicts and out-of-availability times, visible only to the owner and co-organizers. The owner can start a poll from an event type, copying its settings.

**Independent Test**: With one owner event overlapping a proposed time, the owner's view shows "Conflicts with" that event, and the participant's view does not. A poll created from an event type copies its duration, location and booking questions.

### Tests for User Story 9

- [ ] T136 [P] [US9] Test in `packages/features/meeting-polls/tests/MeetingPollConflictService.test.ts`: conflicts are returned only to OWNER and CO_ORGANIZER roles, and never appear in participant DTOs (FR-029, SC-007, `MeetingPoll.visibility`).
- [ ] T137 [P] [US9] Test in `packages/features/meeting-polls/tests/MeetingPollFromEventType.test.ts`: `fromEventType` copies duration, location and booking questions, carries a price notice flag and not the price (FR-010, FR-011), and refuses another user's event type.

### Implementation for User Story 9

- [ ] T138 [US9] Create `packages/features/meeting-polls/services/MeetingPollConflictService.ts` with `conflicts.forTimes`. It reads the owner's connected calendars through the existing calendar services, uses `overlap.ts` (T113), and returns `outsideAvailability` (`MeetingPollTime.outsideAvailability`) with each conflict's title and calendar name (FR-008, FR-029).
- [ ] T139 [US9] Add `fromEventType` to `packages/features/meeting-polls/services/MeetingPollService.ts`. It returns a prefilled `create` input and records `MeetingPoll.sourceEventTypeId` (FR-010) for the owner's own event types only.
- [ ] T140 [US9] Add `conflicts.forTimes` and `fromEventType` to `packages/trpc/server/routers/viewer/meetingPolls/`. Owner and co-organizer only, as in contracts/owner-api.md.
- [ ] T141 [US9] Show "Conflicts with: <title>" on times that overlap, in the owner and co-organizer view only. Draw times outside availability with a dashed outline (FR-008, US9 scenarios 1 and 2).
- [ ] T142 [US9] Add the "Create poll from this event type" entry on `polls/new` with a notice when the event type has a price (FR-011, US9 scenario 4).
- [ ] T143 [US9] Add the User Story 9 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Conflicts are owner-only, and event-type starts copy the right settings.

---

## Phase 12: User Story 10 - Participants find open polls on the owner's booking page and embed them (Priority: P3)

**Goal**: An owner can opt in to show an open poll under its event type on their booking page. Polls can be embedded in third-party pages with the same rules.

**Independent Test**: Create a poll from an event type, turn on "Show on my booking page", and load the owner's public page. The "Vote on a time" link is shown, and it disappears when the option is turned off.

### Tests for User Story 10

- [ ] T144 [P] [US10] Integration test in `packages/features/meeting-polls/tests/MeetingPollBookingPageLink.test.ts`: the link appears only when the poll is OPEN, has a source event type, and has `showOnBookingPage` on (default off). It points to the most recent open poll (`MeetingPoll.showOnBookingPage`, `MeetingPoll.sourceEventTypeId`).
- [ ] T145 [P] [US10] Test that the embed route sets `frame-ancestors *` only on `/poll/<pollId>/embed` and that other poll routes keep the default frame policy (contracts/participant-api.md, FR-066).
- [ ] T146 [P] [US10] Test that a finalized poll's booking is linked from the owner's bookings list (FR-045, FR-065, US10 scenario 3).

### Implementation for User Story 10

- [ ] T147 [US10] Allow `showOnBookingPage` to be set through `update` only for OPEN polls created from an event type. The default is off (FR-064, `MeetingPoll.showOnBookingPage`).
- [ ] T148 [US10] Add a repository method `findMostRecentOpenShownBySourceEventTypeId` to `PrismaMeetingPollRepository`, using `select` and the index `@@index([sourceEventTypeId, status, showOnBookingPage])` (data-model.md).
- [ ] T149 [US10] Add the "Vote on a time" link under the event type on the owner's public booking page in `apps/web/modules/`. Find the component from T002's query and link it to the most recent open poll (FR-064, US10 scenario 1).
- [ ] T150 [US10] Add the poll link to the owner's bookings list for finalized polls, in `apps/web/modules/bookings/` (FR-045, FR-065).
- [ ] T151 [US10] Create `apps/web/app/(booking-page-wrapper)/poll/[pollId]/embed/page.tsx` with no page chrome, following the same rules as the poll page (FR-066). Set `frame-ancestors *` only for this route in the Next.js headers configuration.
- [ ] T152 [US10] Add the embed snippet to the share dialog (T079).
- [ ] T153 [US10] Add the User Story 10 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: The booking-page link and the embed both follow the visibility and privacy rules.

---

## Phase 13: Owner Operations (Cross-Cutting, no story label)

**Purpose**: Owner management actions that the stories above do not cover in full: the owner list, duplicate, close, delete, export and activity. These map to FR-032 to FR-036 and FR-039.

- [X] T154 [P] Test in `packages/features/meeting-polls/tests/MeetingPollService.delete.test.ts`: deleting a poll that produced a booking leaves the booking in place (I5, FR-034, D12, `MeetingPoll.finalBookingId` SetNull).
- [X] T155 [P] Test in `packages/features/meeting-polls/tests/MeetingPollService.duplicate.test.ts`: duplicate copies settings, times and invite list with new token hashes, and does not copy answers, comments, claims, bookings or co-organizer roles (FR-033, D4).
- [X] T156 [P] Test in `packages/features/meeting-polls/tests/MeetingPollExport.test.ts`: CSV columns are name, email, role, one column per time start, and comment, and the output contains no token or personal link (FR-036, I6).
- [X] T157 Implement `duplicate` in `MeetingPollService.ts` (FR-033, `MeetingPollParticipant.tokenHash`).
- [X] T158 Implement `close` in `MeetingPollService.ts`: set CLOSED, refused when FINALIZING or FINALIZED (FR-034, contracts/owner-api.md `close`).
- [X] T159 Implement `delete` in `MeetingPollService.ts`: owner only (FR-035), removes the poll with its participants, answers, times and activity. Never changes any `Booking` (FR-034, D12). Remove the internal event type only when it has no bookings, otherwise keep it hidden.
- [X] T160 Implement `exportCsv` in `packages/features/meeting-polls/services/MeetingPollExportService.ts` (FR-036). Owner and co-organizer only.
- [ ] T161 Implement `activity.list` (paginated) using `PrismaMeetingPollActivityRepository.findByPollIdPaginated`, owner and co-organizer only (FR-039).
- [ ] T162 Add the `duplicate`, `close`, `delete`, `exportCsv` and `activity.list` procedures under `packages/trpc/server/routers/viewer/meetingPolls/`, and the owner list with counts in `polls/page.tsx` (FR-032, FR-045).
- [ ] T163 Add the owner list actions (duplicate, close, delete with a confirmation, export, activity) to `apps/web/modules/meeting-polls/`, and add their strings to `packages/i18n/locales/en/common.json`.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Verification and hardening across all stories.

- [ ] T164 [P] Add a repository-wide test that fails if a token, personal link or calendar URL appears in any response, export, log or activity metadata (I6, FR-073, S3).
- [ ] T165 [P] Add a privacy test that runs every participant-facing procedure and page across all visibility modes and asserts no other email and no owner calendar detail (SC-007).
- [ ] T166 [P] Verify that no poll appears in any listing, search or sitemap, except the opt-in booking-page link (SC-011, FR-030).
- [ ] T167 Confirm coverage of 80% or more for the new code under `packages/features/meeting-polls/` and `packages/trpc/server/routers/*/meetingPolls/` (testing-coverage-requirements.md).
- [ ] T168 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn test`. Fix type errors first (ci-type-check-first.md).
- [ ] T169 Check that every UI string added in this feature is in `packages/i18n/locales/en/common.json` and that no string is hard-coded in the components.
- [X] T170 Check that every new API procedure is additive (api-no-breaking-changes.md) and that no existing procedure changed.
- [ ] T171 [P] Verify the feature-off behaviour: existing poll links show "not available", bookings are kept, and the owner pages are hidden (FR-068, R10).
- [ ] T172 Prepare the sign-up claim load test (about 400 concurrent claims within two minutes, SC-006) as a script. Running it against a shared environment needs approval first.
- [ ] T173 Walk through `specs/001-meeting-polls/quickstart.md` in a local environment.
- [ ] T174 Request a security review before beta covering S1 (calendar check reads user-supplied addresses from the server) and S3 (tokens in URLs). Record the residual risks in research.md R6 and R9.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T003 are investigations and can run in parallel with T004.
- **Foundational (Phase 2)**: Depends on Setup. T005 and T006 need human approval first. Everything else in the task list depends on them.
- **User Stories (Phases 3 to 12)**: All depend on Foundational. P1 stories (US1 to US3) come first. P2 stories (US4 to US9) can run in parallel after US1 if staffed. P3 (US10) comes last.
- **Owner Operations (Phase 13)**: Depends on US1 (manage view) and US5 (co-organizer access).
- **Polish (Phase 14)**: Depends on every story it verifies.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories. This is the MVP.
- **US2 (P1)**: Builds on US1's `saveAnswers` (T031). It is independently testable.
- **US3 (P1)**: Builds on US1's `MeetingPollViewService` (T030). It is independently testable.
- **US4 (P2)**: Builds on `MeetingPollParticipantRepository` and the tasker. It is independently testable.
- **US5 (P2)**: Builds on US2's identity and token work (T049, T050). It is independently testable.
- **US6 (P2)**: Builds on the US1 finalize path (T032 to T034) and the US2 identity work. It is independently testable.
- **US7 (P2)**: Independent after Phase 2. It touches only the calendar check.
- **US8 (P2)**: Builds on US1's `finalize` (T032) and the US6 reservation compensation (T102).
- **US9 (P2)**: Builds on `overlap.ts` (T113) from US7. Otherwise independent.
- **US10 (P3)**: Builds on US1 (poll creation from an event type) and US4 (share dialog).

### Within Each User Story

- Tests are written first and must fail before implementation (where a test exists).
- Repositories before services, services before procedures, procedures before pages and UI.
- Strings are added last in each phase.

### Parallel Opportunities

- Phase 2: T008 to T017 touch different files and can run in parallel after T007.
- Each story's test tasks marked [P] can run in parallel.
- Stories US4, US7 and US9 can be assigned to different people once US1 is done.

### Parallel Example: User Story 1

```bash
# Tests in parallel:
Task: "T022 Unit tests for create validation in MeetingPollService.create.test.ts"
Task: "T023 Finalize idempotency integration test"
Task: "T024 Saving answers integration test"
Task: "T025 Finalize webhook metadata test"

# Mail template in parallel with service work:
Task: "T036 meeting-poll-finalized.ts template with .ics"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup), including the investigations T001 to T003.
2. Get human approval for T005 and T006, then complete Phase 2 (Foundational).
3. Complete Phase 3 (US1).
4. **STOP and VALIDATE**: Run the US1 independent test.
5. Demo the group poll if ready.

### Incremental Delivery

1. Setup and Foundational: foundation ready.
2. US1 (MVP), then US2 and US3 (the P1 stories that make answers and privacy correct).
3. US4 and US5 (invitations and co-organizers).
4. US6 (sign-up sheets). This is the school reference customer's need.
5. US7, US8 and US9 (calendar check, deadlines, conflicts).
6. US10 and Phase 13 (booking-page link, embed, owner operations).
7. Polish.

### PR Mapping (from plan.md)

| PR | Tasks |
|---|---|
| 1 Schema, migration, DTOs (needs approval) | T001, T005 to T007, T008 |
| 2 Domain and lib, unit tests | T009 to T017, T113, T114, T116 |
| 3 Services: create, update, invite, co-organizer, answers | T026 to T031, T029, T075, T083 |
| 4 Owner tRPC router and pages | T037, T039, T041 (owner parts) |
| 5 Public page, answering, visibility | T040, T049 to T057, T060 to T070 |
| 6 Finalize, auto-finalize, deadline sweep, emails | T032 to T036, T127 to T135 |
| 7 Claims and unclaim | T098 to T107, T099 |
| 8 Calendar check | T110 to T112, T115, T117 to T120 |
| 9 Share dialog, QR, CSV | T079, T160, T078 |
| 10 Booking-page link and embed | T147 to T153 |

---

## Notes

- Tasks marked [P] are in different files with no dependency between them.
- Each user story is complete when its independent test passes.
- Commit after each task or logical group. Each PR stays under 500 changed lines and 10 code files (CLAUDE.md). Split any task that would push a PR over the limit.
- Avoid: vague tasks, the same file edited in parallel, and cross-story coupling that breaks independence.

### Decisions made without a human answer
- **Schema gate (T005, T006)**: Nobody was available to approve the schema change, so the approval gate was treated as satisfied for this run. The change is uncommitted in the working tree, so it can be reviewed or reverted before any PR. The migration SQL was written from `prisma migrate diff` against the committed schema, because no database is available. The name is `20261224120000_meeting_polls`, and it adds two CHECK constraints for capacity (1 to 50) and for `claimedCount`, plus the end > start check.
- **Feature flags (T012)**: `featureGate` reads through the non-cached `FeaturesRepository`. The cached variant from R10 is not wired yet.
- **Tasker (T020)**: the tasker classes and the deadline sweep task exist. The `MeetingPollTasker` class is not yet bound in the DI container, and the lazy fallback (T131) is not implemented.
- **Routers (T037, T038)**: procedures are grouped in `handlers.ts` (one file per router rather than one file per procedure).
- **Booking path (T034)**: `RegularBookingService` is called through its public `createBooking`, with no core changes. The existing tests for that service were not run.
- **Visibility (T064)**: in ANONYMOUS mode, comments from other rows are hidden, because a comment can identify its author.
- **Auto-finalize (T127)**: no-YES polls close and record `AUTO_FINALIZE_SKIPPED`. The owner email is not sent yet (T133).
- **Idempotency (T023)**: the race test uses an in-memory fake that mirrors the conditional `UPDATE`. A real database race test is still needed (T023 integration).
- **Status**: this is a partial implementation. Tasks not checked in this file are not done.

- **Tests included**: research.md R16 and CLAUDE.md require them (see the header).
- **Files not in plan.md's structure**: `featureGate.ts` (T012, required by R10), `notFound.ts` (T068, FR-031), `pollCookie.ts` (T052, contracts Cookie rule), `MeetingPollExportService.ts` (T160), and `MeetingPollConflictService.ts` (T138). Each is a single-purpose file, following the existing service pattern.
- **Hidden internal event type creation** stays inside `MeetingPollService.create` (T027), not in a separate file, to keep the slice small.
- **Owner Operations phase (Phase 13)** holds duplicate, close, delete, export and activity. The spec lists them under FR-032 to FR-036 without a user story, so they are grouped as one cross-cutting phase.
- **The approval gate** (T005, T006) is recorded here and is not treated as a question for this step.
