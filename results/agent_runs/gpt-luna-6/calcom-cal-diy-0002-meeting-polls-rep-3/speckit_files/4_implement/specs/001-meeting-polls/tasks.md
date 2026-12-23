---
description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/poll-web-contract.md`, `quickstart.md`

**Tests**: Include focused Vitest and Playwright tasks requested by the plan and quickstart. Add tests before the corresponding implementation tasks.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches a separate file and has no incomplete-task dependency.
- **[Story]**: User story label from `spec.md`.
- Every task names its target file or directory.

## Path Conventions

Use the repository paths in `plan.md`: feature domain and persistence in `packages/features/meeting-polls/`, tRPC adapters under `packages/trpc/server/routers/viewer/meetingPolls/`, and web routes/components under `apps/web/`.

---

## Phase 1: Setup

**Purpose**: Establish the vertical-slice entry points used by all stories.

- [X] T001 [P] Define shared meeting poll domain enums and input/output types in `packages/features/meeting-polls/types.ts`.
- [X] T002 [P] Create the dedicated viewer router shell in `packages/trpc/server/routers/viewer/meetingPolls/_router.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, shared access rules, settings, and booking integration required by the user stories.

- [X] T003 Add `MeetingPollsSettings`, `Poll`, and `PollTime` Prisma models and relations in `packages/prisma/schema.prisma`, following `data-model.md`: `MeetingPollsSettings.id`, `MeetingPollsSettings.maxOpenPollsPerUser`, `MeetingPollsSettings.maxParticipantsPerPoll`, `MeetingPollsSettings.calendarComparisonEnabled`, `MeetingPollsSettings.updatedBy`, `MeetingPollsSettings.updatedAt`; `Poll.id`, `Poll.uid`, `Poll.ownerId`, `Poll.sourceEventTypeId`, `Poll.type`, `Poll.status`, `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.bookingQuestions`, `Poll.organizerTimeZone`, `Poll.accessMode`, `Poll.visibility`, `Poll.deadlineAt`, `Poll.autoFinalize`, `Poll.finalizedAt`, `Poll.finalBookingId`, `Poll.finalizationKey`, `Poll.deadlineReminderSentAt`, `Poll.deletedAt`, `Poll.createdAt`, `Poll.updatedAt`; `PollTime.id`, `PollTime.pollId`, `PollTime.startsAt`, `PollTime.endsAt`, `PollTime.position`, `PollTime.capacity`, `PollTime.claimedCount`, `PollTime.createdAt`.
- [X] T004 Add `PollParticipant`, `PollAnswer`, `PollClaim`, and `PollActivity` models plus Booking provenance relations in `packages/prisma/schema.prisma`, following `data-model.md`: `PollParticipant.id`, `PollParticipant.pollId`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.normalizedEmail`, `PollParticipant.accessTokenHash`, `PollParticipant.role`, `PollParticipant.invitedAt`, `PollParticipant.firstRespondedAt`, `PollParticipant.lastReminderSentAt`, `PollParticipant.createdAt`, `PollParticipant.updatedAt`; `PollAnswer.id`, `PollAnswer.pollId`, `PollAnswer.pollTimeId`, `PollAnswer.participantId`, `PollAnswer.value`, `PollAnswer.updatedAt`; `PollClaim.id`, `PollClaim.pollId`, `PollClaim.pollTimeId`, `PollClaim.participantId`, `PollClaim.status`, `PollClaim.bookingId`, `PollClaim.idempotencyKey`, `PollClaim.createdAt`, `PollClaim.updatedAt`; `PollActivity.id`, `PollActivity.pollId`, `PollActivity.participantId`, `PollActivity.actorParticipantId`, `PollActivity.actorUserId`, `PollActivity.type`, `PollActivity.details`, `PollActivity.createdAt`; Booking provenance fields `Booking.pollId`, `Booking.pollTimeId`, `Booking.pollClaimId`, and `Booking.creationSource`.
- [X] T005 Create the additive poll migration and seed the enabled `meeting-polls` feature flag and default singleton settings in `packages/prisma/migrations/<timestamp>_meeting_polls/migration.sql`.
- [X] T006 Generate Prisma client artifacts using the repository workflow and add narrow poll persistence queries with explicit `select` shapes in `packages/features/meeting-polls/repositories/PollRepository.ts`.
- [X] T007 Implement shared poll access, normalized-email identity, personal-link token hashing/redemption, status checks, and feature-state checks in `packages/features/meeting-polls/services/PollAccessService.ts`.
- [X] T008 Add an adapter that submits poll booking intents through the existing booking lifecycle, with optional event type, poll provenance, no payment, and configurable availability checks in `packages/features/meeting-polls/services/PollBookingService.ts`.
- [X] T009 Register the `meetingPolls` router in the viewer router aggregation file `packages/trpc/server/routers/_app.ts`.

**Checkpoint**: Poll storage, shared authorization, feature gating, and the normal booking integration boundary are available to story work.

---

## Phase 3: User Story 1 - Propose and agree on a group meeting time (Priority: P1) 🎯 MVP

**Goal**: An owner creates a group poll, participants answer without accounts and can update their own response, and an organizer finalizes one selected time into a normal booking.

**Independent Test**: Create a group poll with three times, answer from multiple signed-out browser sessions, update one response using a case-varied email or personal link, finalize a proposed and a custom time, then confirm exactly one accepted booking and that the poll rejects further answers.

### Tests for User Story 1

- [X] T010 [P] [US1] Add service tests for 3–10 time validation, normalized-email upsert, answer replacement, and closed-poll rejection in `packages/features/meeting-polls/services/__tests__/GroupPollService.test.ts`.
- [X] T011 [P] [US1] Add booking-finalization tests for attendee selection, custom times, one-booking idempotency, and final poll status in `packages/features/meeting-polls/services/__tests__/GroupPollFinalizationService.test.ts`.
- [X] T012 [P] [US1] Add participant answer and finalization journey coverage in `apps/web/e2e/meeting-polls/group-poll.spec.ts`.

### Implementation for User Story 1

- [X] T013 [US1] Implement owner create, list, manage-view, update, duplicate, close, and owner-delete operations in `packages/features/meeting-polls/services/GroupPollService.ts`.
- [X] T014 [US1] Implement proposed-time validation, owner availability/conflict lookup, and viewer-local time presentation in `packages/features/meeting-polls/services/PollTimeService.ts`.
- [X] T015 [US1] Add owner poll procedure schemas and handlers for create/list/manage/update/duplicate/close/delete in `packages/trpc/server/routers/viewer/meetingPolls/owner.schema.ts` and `packages/trpc/server/routers/viewer/meetingPolls/owner.handler.ts`.
- [X] T016 [US1] Implement participant answer submission and own-row update, including normalized-email upsert and first-response personal-link creation, in `packages/features/meeting-polls/services/GroupPollResponseService.ts`.
- [X] T017 [US1] Add public-view, answer-submit, own-row-update, and personal-link redemption procedures in `packages/trpc/server/routers/viewer/meetingPolls/participant.schema.ts` and `packages/trpc/server/routers/viewer/meetingPolls/participant.handler.ts`.
- [X] T018 [US1] Build the owner create/manage screens, time picker with availability conflicts, share-link display, and attendee review/finalize flow in `apps/web/modules/meeting-polls/views/OwnerPollView.tsx`.
- [X] T019 [US1] Build the public group poll page and response form, including fragment-token redemption, secure cookie handling, fragment removal, and local-time/time-zone controls in `apps/web/app/(booking-page-wrapper)/polls/[uid]/page.tsx` and `apps/web/modules/meeting-polls/views/ParticipantPollView.tsx`.
- [X] T020 [US1] Implement group poll finalization with conditional state transition, stable idempotency key, reviewed attendee list, and proposed or custom time in `packages/features/meeting-polls/services/GroupPollFinalizationService.ts`.
- [X] T021 [US1] Add the group finalization procedure and return the resulting booking summary from `packages/trpc/server/routers/viewer/meetingPolls/finalize.schema.ts` and `packages/trpc/server/routers/viewer/meetingPolls/finalize.handler.ts`.
- [X] T022 [US1] Add personal-link and group-booking participant notification templates and orchestration in `packages/features/meeting-polls/emails/GroupPollEmails.ts` and `packages/emails/templates/meeting-polls/group-poll.tsx`.
- [X] T023 [US1] Expose poll-origin booking references in booking history and owner webhook serialization in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.ts`.

**Checkpoint**: Group polls can be created, answered, edited, and finalized into a single accepted booking with normal booking side effects.

---

## Phase 4: User Story 2 - Run a limited-capacity sign-up sheet (Priority: P1)

**Goal**: Organizers offer bookable times with per-time capacity and per-participant claim limits; participants claim and unclaim without overselling.

**Independent Test**: Create a sheet with capacity one and participant limit one, claim from separate sessions, confirm full/limit errors preserve existing claims, race two requests for the final place, and unclaim through normal cancellation to release that place.

### Tests for User Story 2

- [X] T024 [P] [US2] Add transaction/concurrency tests proving capacity, participant limits, retry idempotency, and reservation release in `packages/features/meeting-polls/services/__tests__/SignUpClaimService.test.ts`.
- [X] T025 [P] [US2] Add sign-up claim, full-time, participant-limit, and unclaim journey coverage in `apps/web/e2e/meeting-polls/sign-up-sheet.spec.ts`.

### Implementation for User Story 2

- [X] T026 [US2] Implement serialized capacity reservation, 1–50 capacity and 1–10 participant-limit validation, idempotent claim transitions, and booking-failure release in `packages/features/meeting-polls/services/SignUpClaimService.ts`.
- [X] T027 [US2] Add sign-up claim/cancel repository operations with conditional row locking or equivalent transaction serialization in `packages/features/meeting-polls/repositories/SignUpClaimRepository.ts`.
- [X] T028 [US2] Add claim-time and unclaim procedures that derive participant identity from the redeemed session and call the normal cancellation flow in `packages/trpc/server/routers/viewer/meetingPolls/claims.schema.ts` and `packages/trpc/server/routers/viewer/meetingPolls/claims.handler.ts`.
- [X] T029 [US2] Add sign-up configuration controls and public remaining-capacity, claim, and unclaim interactions in `apps/web/modules/meeting-polls/views/SignUpSheetView.tsx`.
- [X] T030 [US2] Add sign-up booking confirmation and cancellation receipt content through the existing booking notifications in `packages/features/meeting-polls/emails/SignUpPollEmails.ts`.

**Checkpoint**: Successful claims each create one normal booking, capacity never exceeds its configured limit, and completed cancellations free a place exactly once.

---

## Phase 5: User Story 3 - Invite helpers and control what participants can see (Priority: P2)

**Goal**: Owners invite participants, restrict access, appoint co-organizers, manage rows and comments, choose response visibility, and configure the feature as an administrator.

**Independent Test**: Create an invite-only Hidden poll; verify an invited participant can answer, an uninvited address receives generic guidance, a co-organizer can manage but not delete, participants see only their own answers and totals, and an owner can export CSV and update admin limits.

### Tests for User Story 3

- [X] T031 [P] [US3] Add authorization and visibility tests for invite-only access, token-scoped co-organizer rights, Hidden and Anonymous views, and owner-only deletion/export in `packages/features/meeting-polls/services/__tests__/PollAccessAndVisibilityService.test.ts`.
- [X] T032 [P] [US3] Add tests for row edits, comments, activity entries, and CSV escaping in `packages/features/meeting-polls/services/__tests__/PollManagementService.test.ts`.

### Implementation for User Story 3

- [X] T033 [US3] Implement normalized-email invitation upsert, invite-only enforcement, optional escaped message, and personal-link delivery in `packages/features/meeting-polls/services/PollInvitationService.ts`.
- [X] T034 [US3] Implement participant row edits, role assignment/removal, comments, owner/co-organizer permission checks, and append-only activity records in `packages/features/meeting-polls/services/PollManagementService.ts`.
- [X] T035 [US3] Apply Everyone, Hidden, and Anonymous visibility filtering in server DTO construction before poll rows leave `packages/features/meeting-polls/services/PollViewService.ts`.
- [X] T036 [US3] Add invitation, co-organizer, participant-row editing, comment, close, and delete procedures with service-derived identity in `packages/trpc/server/routers/viewer/meetingPolls/management.schema.ts` and `packages/trpc/server/routers/viewer/meetingPolls/management.handler.ts`.
- [X] T037 [US3] Add administrator-only read/update procedures for the feature flag, maximum open polls, maximum participants, and calendar comparison setting in `packages/trpc/server/routers/viewer/admin/meetingPolls/settings.schema.ts` and `packages/trpc/server/routers/viewer/admin/meetingPolls/settings.handler.ts`.
- [X] T038 [US3] Add the administrator settings screen and validation messages for poll limits and feature availability in `apps/web/modules/meeting-polls/views/AdminMeetingPollsSettings.tsx`.
- [X] T039 [US3] Add participant-facing visibility preview, activity timeline, and management controls for invites/co-organizers in `apps/web/modules/meeting-polls/views/PollManagementPanel.tsx`.
- [X] T040 [US3] Implement owner-only CSV export with safe formula escaping and response fields from the contract in `packages/features/meeting-polls/services/PollCsvExportService.ts` and `apps/web/app/(booking-page-wrapper)/polls/[uid]/export.csv/route.ts`.
- [X] T041 [US3] Add co-organizer appointment email and activity event recording in `packages/features/meeting-polls/emails/CoOrganizerEmail.ts` and `packages/emails/templates/meeting-polls/co-organizer.tsx`.

**Checkpoint**: Link-based roles and visibility are enforced by server responses and every management action is recorded without exposing invite lists or hidden answers.

---

## Phase 6: User Story 4 - Compare proposed times with a participant's calendar (Priority: P2)

**Goal**: Participants can optionally check an iCalendar subscription URL, review suggested busy/free answers, and save only their reviewed choices.

**Independent Test**: Compare against a calendar with known overlapping and free intervals; confirm suggestions are editable before submission, failures preserve answers and show at most 300 body characters, and URL/body data is not persisted or logged.

### Tests for User Story 4

- [X] T042 [P] [US4] Add calendar comparison tests for overlap mapping, malformed calendars, redirect and metadata blocking, byte/time limits, safe excerpts, and transient input handling in `packages/features/meeting-polls/calendar/__tests__/CalendarCompareService.test.ts`.
- [X] T043 [P] [US4] Add participant calendar-check and review-before-save coverage in `apps/web/e2e/meeting-polls/calendar-comparison.spec.ts`.

### Implementation for User Story 4

- [X] T044 [US4] Implement transient HTTP(S) calendar fetching with redirect/address validation, SSRF controls, response-size and timeout limits, and ical.js busy-interval parsing in `packages/features/meeting-polls/calendar/CalendarCompareService.ts`.
- [X] T045 [US4] Map busy/free intervals to No/Yes suggestions and return safe failure excerpts capped at 300 characters without persisting or logging URL/body data in `packages/features/meeting-polls/services/CalendarComparisonService.ts`.
- [X] T046 [US4] Add the feature-gated compare-calendar procedure using the public poll's proposed times in `packages/trpc/server/routers/viewer/meetingPolls/calendar.schema.ts` and `packages/trpc/server/routers/viewer/meetingPolls/calendar.handler.ts`.
- [X] T047 [US4] Add calendar URL input, suggested answers, editable review state, and explicit save action to `apps/web/modules/meeting-polls/views/CalendarComparePanel.tsx`.

**Checkpoint**: Calendar results remain suggestions until participant submission, and the subscription URL and response body remain transient.

---

## Phase 7: User Story 5 - Find, publish, and manage polls in familiar places (Priority: P3)

**Goal**: Polls are discoverable from event types and bookings, can be shared with a QR code, and work in the public embed with the same access and visibility rules.

**Independent Test**: Create a poll from an event type and verify copied details/questions and paid-event notice, open its QR/share and embed views, confirm the most recent open poll appears on the public event-type page, and navigate from a finalized booking to its poll.

### Tests for User Story 5

- [X] T048 [P] [US5] Add event-type prefill, paid-event notice, QR, embed visibility, and public event-type poll-link coverage in `apps/web/e2e/meeting-polls/discovery-and-embed.spec.ts`.

### Implementation for User Story 5

- [X] T049 [US5] Implement owned event-type snapshot creation for duration, location, booking questions, and no-payment notice for paid event types in `packages/features/meeting-polls/services/EventTypePollService.ts`.
- [X] T050 [US5] Add event-type poll creation selection and paid-event no-payment notice in `apps/web/modules/meeting-polls/views/CreatePollFromEventType.tsx`.
- [X] T051 [US5] Add a QR-code share value/view to owner share options in `apps/web/modules/meeting-polls/components/PollShareOptions.tsx`.
- [X] T052 [US5] Build the noindex public embed route using the same visibility-filtered DTO and access rules as the full poll page in `apps/web/app/(booking-page-wrapper)/polls/[uid]/embed/page.tsx`.
- [X] T053 [US5] Add the most-recent-open-poll link under its event type on the owner's public page in `apps/web/app/(booking-page-wrapper)/[user]/[type]/page.tsx`.
- [X] T054 [US5] Add navigation from a poll-origin booking to its retained poll in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`.

**Checkpoint**: Event-type entry points, QR sharing, embeds, public event-type links, and booking navigation reuse the same poll authorization model.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared interface coverage, scheduled processing, and end-to-end validation.

- [X] T055 Add English translations for all meeting poll owner, participant, error, admin, and email-facing UI strings in `packages/i18n/locales/en/common.json`.
- [X] T056 Implement Tasker processing for deadline closure, optional group auto-finalization with earliest-time tie-break, and one owner reminder 24 hours before deadline in `packages/features/tasker/tasks/meetingPolls/ProcessMeetingPollDeadlinesTask.ts` and register it in `packages/features/tasker/tasks/index.ts`.
- [X] T057 Add noindex/nofollow and restrictive referrer headers to public poll, embed, and personal-link routes in `apps/web/app/(booking-page-wrapper)/polls/[uid]/`.
- [X] T058 Validate the complete group poll, sign-up, access/privacy, calendar comparison, deadline, embed, and export journeys against `specs/001-meeting-polls/quickstart.md` in the focused meeting-polls Vitest and Playwright suites. Focused Vitest passed (44 tests); Playwright cases are added, but Chromium could not launch because this runner lacks `libnspr4.so`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Establishes the domain type and router entry points; T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on Setup. Schema/model work precedes the migration and repository implementation; shared access, settings, and booking services block story implementation.
- **User Stories (Phases 3–7)**: Begin after Phase 2. Stories 1, 2, and 3 can start in parallel; Story 2 uses the shared booking adapter, and Story 3 uses shared access/token services. Story 4 and Story 5 integrate with the public poll view established in Story 1.
- **Polish (Phase 8)**: Translation and Tasker work can proceed after the relevant UI and poll lifecycle services exist; full quickstart validation follows all desired stories.

### User Story Dependencies

- **User Story 1 (P1)**: Depends on Phase 2 only; it is the recommended MVP.
- **User Story 2 (P1)**: Depends on Phase 2 booking and persistence services; independent from US1's group-answer flow.
- **User Story 3 (P2)**: Depends on shared access/token foundations; independent of group finalization and sign-up claims.
- **User Story 4 (P2)**: Depends on poll times, public participant UI, and the US1 answer form; can be deferred without blocking core polls.
- **User Story 5 (P3)**: Depends on poll create/public views from US1; discovery and embed work can be delivered after the core poll journey.

### Parallel Opportunities

- T001 and T002 are independent setup files.
- After Phase 2, US1, US2, and US3 can be assigned to separate workstreams.
- Within US1, T010–T012 are separate test files; owner and participant interface files can proceed in parallel once their service contracts are agreed.
- Within US2, T024 and T025 are separate test files; claim repository work and UI work can proceed in parallel after the claim contract is set.
- Within US3, T031 and T032 are separate test files; admin settings and CSV export use separate files and can proceed in parallel with role/visibility UI after service contracts are set.
- Within US4, T042 and T043 are separate test files; calendar service and review UI are separate files after the compare procedure contract is set.
- Within US5, the embed route, QR sharing, and public event-type link touch separate files and can proceed in parallel after the shared poll DTO is ready.

### Parallel Example: User Story 1

```text
Task: T010 Group poll service tests in packages/features/meeting-polls/services/__tests__/GroupPollService.test.ts
Task: T011 Finalization tests in packages/features/meeting-polls/services/__tests__/GroupPollFinalizationService.test.ts
Task: T012 Group poll browser journey in apps/web/e2e/meeting-polls/group-poll.spec.ts
```

### Parallel Example: User Story 2

```text
Task: T024 Claim concurrency tests in packages/features/meeting-polls/services/__tests__/SignUpClaimService.test.ts
Task: T025 Sign-up browser journey in apps/web/e2e/meeting-polls/sign-up-sheet.spec.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including focused service and browser tests.
3. Validate the independent group poll journey: create, answer, edit, and finalize to one booking.
4. Deliver this as the initial usable increment; subsequent stories add sign-up sheets, management/privacy, calendar comparison, and discovery.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Deliver US1 as the group-poll MVP.
3. Deliver US2 as a separate sign-up increment.
4. Add US3 access management and visibility, then US4 calendar suggestions.
5. Add US5 discovery and embed integrations.
6. Finish deadline processing, translations, and full quickstart validation.

### Parallel Team Strategy

1. Complete the shared schema, access, settings, and booking foundation.
2. Assign US1, US2, and US3 to separate workstreams after their service contracts are stable.
3. Build US4 and US5 on the shared participant view and owner creation flows.
4. Integrate Tasker deadlines and run the complete quickstart after all stories are ready.

## Notes

- `[P]` is used only for tasks that can proceed in separate files without waiting on unfinished work.
- User story tasks carry `[US1]` through `[US5]`; setup, foundation, and polish tasks do not.
- Prisma field constraints are referenced to the canonical definitions in `data-model.md` in T003 and T004.
- Calendar URLs, personal-link secrets, and raw calendar bodies must not be persisted or logged.
- Booking creation and cancellation must go through the existing lifecycle services; do not write Booking rows directly.
