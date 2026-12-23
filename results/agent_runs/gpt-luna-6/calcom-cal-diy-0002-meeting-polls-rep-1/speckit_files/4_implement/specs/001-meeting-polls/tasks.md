---
description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: `plan.md`, `spec.md`; also `research.md`, `data-model.md`, `contracts/app-contract.md`, and `quickstart.md`

**Tests**: Focused Vitest, PostgreSQL integration, and Playwright work is included because the specification and quickstart explicitly require these validation scenarios.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently after the shared persistence and access foundation is ready.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature module locations and shared UI translation entry point in the existing Cal.diy monorepo.

- [X] T001 Create the Meeting Polls feature module structure under `packages/features/meeting-polls/` with `services/`, `repositories/`, `calendar/`, and `lib/` directories.
- [X] T002 Add the Meeting Polls translation namespace and initial shared labels in `packages/i18n/locales/en/common.json`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement shared persistence, access, and router foundations required by all six stories.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [X] T003 Define the poll Prisma models, enums, relations, indexes, and defaults in `packages/prisma/schema.prisma` and add migration `packages/prisma/migrations/20261221120000_meeting_polls/migration.sql`; use `data-model.md` as canonical for `Poll.slug`, `Poll.durationMinutes`, `Poll.type`, `Poll.accessMode`, `Poll.visibility`, `Poll.status`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.resultingBookingId`, `PollTime.position`, `PollTime.startAt`, `PollTime.endAt`, `PollTime.capacity`, `PollTime.activeClaimCount`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.normalizedEmail`, `PollParticipant.role`, `PollParticipant.personalTokenHash`, `PollParticipant.activeClaimCount`, `PollInvitation.normalizedEmail`, `PollInvitation.status`, `PollAnswer.value`, `PollClaim.bookingId`, `PollClaim.idempotencyKey`, `PollClaim.status`, `PollComment.body`, `PollComment.createdByType`, `PollActivity.actorType`, `PollActivity.action`, `PollActivity.metadata`, `MeetingPollSettings.enabled`, `MeetingPollSettings.maxOpenPollsPerOwner`, `MeetingPollSettings.maxParticipantsPerPoll`, `MeetingPollSettings.calendarChecksEnabled`, and `MeetingPollSettings.authorizedCalendarNetworks`.
- [X] T004 Generate and wire the Prisma client for Meeting Polls models using `packages/prisma/schema.prisma` and the workspace Prisma generation configuration.
- [X] T005 Implement common email normalization, opaque personal-token hashing/verification, and participant identity utilities in `packages/features/meeting-polls/lib/participantIdentity.ts`, citing `data-model.md` for `PollParticipant.normalizedEmail` and `PollParticipant.personalTokenHash`.
- [X] T006 Implement shared poll access, deadline, ownership, and co-organizer authorization checks in `packages/features/meeting-polls/services/PollAccessService.ts`, using current roles and lifecycle state from `data-model.md` fields `Poll.status`, `Poll.deadline`, `PollParticipant.role`, and `PollParticipant.removedAt`.
- [X] T007 Implement select-only repository foundations for poll, participant, invitation, time, and activity reads in `packages/features/meeting-polls/repositories/MeetingPollRepository.ts`.
- [X] T008 Add shared Zod input schemas and domain types for poll identifiers, time proposals, access, visibility, and participant operations in `packages/features/meeting-polls/lib/schemas.ts`.
- [X] T009 Create the authenticated organizer router and handler registration in `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` and `packages/trpc/server/routers/viewer/meetingPolls/index.ts`.
- [X] T010 Create the public token-scoped participant router in `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` and mount it in `packages/trpc/server/routers/publicViewer/_router.tsx` under `viewer.public`.

**Checkpoint**: Prisma persistence, shared identity/access rules, and internal router mounts are ready for story work.

---

## Phase 3: User Story 1 - Find a time together (Priority: P1) 🎯 MVP

**Goal**: Owners create and share group polls; unauthenticated participants submit and revise answers; organizers finalize one normal booking.

**Independent Test**: Create a group poll with 3–10 times, submit responses from unauthenticated participants, update one participant using their personal link from another browser, then finalize. Confirm one row per normalized email, correct visibility-filtered responses, exactly one standard booking with selected attendees, and rejection of later answers.

### Tests for User Story 1

- [X] T011 [P] [US1] Add Vitest coverage for group poll creation constraints, normalized-email upsert, invited-only eligibility, answer updates, comments, and deadline rejection in `packages/features/meeting-polls/services/__tests__/GroupPollService.test.ts`.
- [X] T012 [P] [US1] Add Playwright coverage for owner creation and unauthenticated participant response/revision/finalization in `apps/web/playwright/meeting-polls.e2e.ts`.

### Implementation for User Story 1

- [X] T013 [US1] Implement group poll creation, open-link/unlisted slug generation, draft editing, and proposed-time validation in `packages/features/meeting-polls/services/GroupPollService.ts`.
- [X] T014 [US1] Implement participant response creation/update, invited-only checks, answer upserts, and response comments in `packages/features/meeting-polls/services/GroupResponseService.ts`; use `data-model.md` canonical rules for `PollParticipant.normalizedEmail`, `PollAnswer.value`, and `PollComment.body`.
- [X] T015 [US1] Implement activity writes for participant creation, answer changes, comments, and organizer corrections in `packages/features/meeting-polls/services/PollActivityService.ts` using `data-model.md` fields `PollActivity.actorType`, `PollActivity.action`, and `PollActivity.metadata`.
- [X] T016 [US1] Implement organizer invitation delivery and personal-link issuance in `packages/features/meeting-polls/services/PollInvitationService.ts` and add the invitation email template in `packages/emails/src/templates/meeting-poll-invitation.tsx`.
- [X] T017 [US1] Add Zod-validated create, invite, finalize, and participant response handlers in `packages/trpc/server/routers/viewer/meetingPolls/create.handler.ts`, `invite.handler.ts`, `finalize.handler.ts`, and `packages/trpc/server/routers/publicViewer/meetingPolls/upsertResponse.handler.ts`.
- [X] T018 [US1] Implement participant poll projections, remembered-browser/personal-link return flow, answer grid, comments, and participant time-zone display/switching in `apps/web/app/(booking-page-wrapper)/meeting-poll/[slug]/page.tsx` and `apps/web/app/(booking-page-wrapper)/meeting-poll/[slug]/ParticipantPoll.tsx`.
- [X] T019 [US1] Implement owner poll creation, proposed-time selection with availability guidance, invitation controls, response management, and manual time/attendee finalization UI in `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/[pollId]/page.tsx`.
- [X] T020 [US1] Create group-poll bookings through `RegularBookingService.createBooking`, persist the unique poll-to-booking association, close the poll idempotently, and add booking history identification in `packages/features/meeting-polls/services/GroupPollFinalizationService.ts`.
- [X] T021 [US1] Implement deadline processing, auto-finalization by greatest Yes count and earliest-time tie-break, no-Yes close-and-notify behavior, and owner lifecycle email templates in `packages/features/meeting-polls/services/PollDeadlineService.ts` and `packages/emails/src/templates/meeting-poll-finalized.tsx`.

**Checkpoint**: Group polls work from creation through participant responses to one finalized booking.

---

## Phase 4: User Story 2 - Claim a slot on a sign-up sheet (Priority: P1)

**Goal**: Participants reserve available sheet times within both slot capacity and per-person limits; each confirmed claim creates one normal booking.

**Independent Test**: Create a sheet with known capacity and participant limits, claim slots from multiple clients including simultaneous attempts for the final place, retry an idempotency key, simulate booking failure, and cancel a claim. Confirm limits never overrun, confirmed claims each have one booking, and closed/deadline sheets do not accept replacement claims.

### Tests for User Story 2

- [X] T022 [P] [US2] Add PostgreSQL integration coverage for concurrent capacity/participant-limit reservations, idempotent retries, booking failure recovery, cancellation, and deadline closure in `packages/features/meeting-polls/services/__tests__/SignUpClaimService.integration.test.ts`.
- [X] T023 [P] [US2] Add Playwright coverage for sign-up slot availability, claim confirmation, participant limits, and unclaim flow in `apps/web/playwright/meeting-polls-sign-up.e2e.ts`.

### Implementation for User Story 2

- [X] T024 [US2] Implement sign-up sheet creation and claim validation in `packages/features/meeting-polls/services/SignUpSheetService.ts`, citing `data-model.md` for `PollTime.capacity` and `PollParticipant.activeClaimCount` constraints.
- [X] T025 [US2] Implement atomic capacity and participant counter reservation, claim idempotency/state handling, and reservation release on failure in `packages/features/meeting-polls/services/SignUpClaimService.ts`; use canonical constraints for `PollTime.activeClaimCount`, `PollClaim.idempotencyKey`, and `PollClaim.status` from `data-model.md`.
- [X] T026 [US2] Create confirmed claim bookings through `RegularBookingService.createBooking` and cancel through the standard booking cancellation service in `packages/features/meeting-polls/services/SignUpBookingService.ts`.
- [X] T027 [US2] Add participant claim, cancel, and booking-confirmation handlers in `packages/trpc/server/routers/publicViewer/meetingPolls/claim.handler.ts` and `cancelClaim.handler.ts`.
- [X] T028 [US2] Implement sign-up slot availability, per-person remaining claim count, booking receipt, and cancellation controls in `apps/web/app/(booking-page-wrapper)/meeting-poll/[slug]/SignUpPoll.tsx`.
- [X] T029 [US2] Implement deadline closure for sign-up sheets without automatic booking in `packages/features/meeting-polls/services/SignUpDeadlineService.ts`.
- [X] T030 [US2] Measure end-to-end claim confirmation under the SC-006 400-arrival/two-minute profile and record whether at least 95% meet the 300 ms target in `specs/001-meeting-polls/quickstart.md`.

**Checkpoint**: Capacity-safe, retry-safe claims create and cancel standard bookings independently of group poll behavior.

---

## Phase 5: User Story 3 - Check availability against a calendar (Priority: P2)

**Goal**: Participants can review calendar-derived answer suggestions from a subscription or connected calendar without retaining a supplied URL.

**Independent Test**: Check a controlled calendar fixture with busy and free proposed times; verify suggestions are editable before saving. Exercise malformed content, redirects, DNS failures, timeout, size limits, allowed self-hosted destinations, and confirm URL/body are not persisted or logged and previews stay within 300 characters.

### Tests for User Story 3

- [X] T031 [P] [US3] Add calendar service tests for overlap mapping, URL policy, redirect/DNS restrictions, timeout/size limits, sanitized preview length, and non-retention in `packages/features/meeting-polls/calendar/__tests__/PollCalendarCheckService.test.ts`.
- [X] T032 [P] [US3] Add Playwright coverage for editable calendar-prefilled answers and clear calendar failure feedback in `apps/web/playwright/meeting-polls-calendar.e2e.ts`.

### Implementation for User Story 3

- [X] T033 [US3] Implement ephemeral calendar URL fetching, administrator-authorized destination checks, redirect revalidation, response limits, timeout, parsing, and overlap-derived suggestions in `packages/features/meeting-polls/calendar/PollCalendarCheckService.ts`.
- [X] T034 [US3] Integrate `ical.js` parsing and connected-calendar adapters without storing/logging subscription URLs or raw calendar bodies in `packages/features/meeting-polls/calendar/PollCalendarProvider.ts`.
- [X] T035 [US3] Add the participant calendar-check handler with structured safe failures in `packages/trpc/server/routers/publicViewer/meetingPolls/checkCalendar.handler.ts`.
- [X] T036 [US3] Add participant calendar URL and connected-calendar review controls with editable suggestions in `apps/web/app/(booking-page-wrapper)/meeting-poll/[slug]/CalendarPrefill.tsx`.
- [X] T037 [US3] Add organizer current-conflict guidance for proposed times without exposing calendar event details to participants in `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/[pollId]/CalendarConflicts.tsx`.

**Checkpoint**: Calendar suggestions are reviewable and policy-guarded, and private calendar inputs remain request-scoped.

---

## Phase 6: User Story 4 - Help manage a poll (Priority: P2)

**Goal**: Owners grant or revoke co-organizer access; helpers manage poll details and participants but cannot delete the poll.

**Independent Test**: Promote a participant, use their personal link to edit another row and finalize, verify deletion is unavailable, then revoke their role and verify management authorization stops on the next request.

### Tests for User Story 4

- [X] T038 [P] [US4] Add service/router tests for co-organizer grant, notification, management permissions, forbidden deletion, and immediate revocation in `packages/features/meeting-polls/services/__tests__/PollCoOrganizerService.test.ts`.
- [X] T039 [P] [US4] Add Playwright coverage for co-organizer management and revoked-link behavior in `apps/web/playwright/meeting-polls-co-organizer.e2e.ts`.

### Implementation for User Story 4

- [X] T040 [US4] Implement co-organizer role grant/revoke, personal management-link access, activity tracking, and authorization enforcement in `packages/features/meeting-polls/services/PollCoOrganizerService.ts`.
- [X] T041 [US4] Add co-organizer promotion and revocation email template and sender using existing email conventions in `packages/emails/src/templates/meeting-poll-co-organizer.tsx` and `packages/emails/templates/meeting-poll-co-organizer.ts`.
- [X] T042 [US4] Add owner/co-organizer procedures for participant correction/removal and role changes in `packages/trpc/server/routers/viewer/meetingPolls/updateParticipant.handler.ts` and `setCoOrganizer.handler.ts`.
- [X] T043 [US4] Add co-organizer controls and restricted delete affordance to the poll management page in `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/[pollId]/CoOrganizerControls.tsx`.

**Checkpoint**: Co-organizers can manage authorized poll work, and revocation and owner-only deletion are enforced server-side.

---

## Phase 7: User Story 5 - Control what participants can see (Priority: P2)

**Goal**: Poll owners select Everyone, Hidden, or Anonymous participant visibility and preview the participant experience without leaking email addresses.

**Independent Test**: For each mode, view the poll as multiple participants and as an organizer previewing each mode. Verify row/name behavior, stable anonymous labels, correct totals, and absence of other participants’ email addresses in every participant-facing response.

### Tests for User Story 5

- [X] T044 [P] [US5] Add serializer tests for Everyone, Hidden, Anonymous, stable labels, totals, and email omission in `packages/features/meeting-polls/services/__tests__/PollVisibilityService.test.ts`.
- [X] T045 [P] [US5] Add Playwright coverage for participant modes and organizer preview switching without poll-state loss in `apps/web/playwright/meeting-polls-visibility.e2e.ts`.

### Implementation for User Story 5

- [X] T046 [US5] Implement server-side participant projections and stable per-poll anonymous labels in `packages/features/meeting-polls/services/PollVisibilityService.ts`, citing `data-model.md` for `Poll.visibility` and `PollParticipant.email` privacy constraints.
- [X] T047 [US5] Route all public poll reads through the visibility-filtered projection and omit other participant emails in `packages/trpc/server/routers/publicViewer/meetingPolls/getPoll.handler.ts`.
- [X] T048 [US5] Add owner visibility selection and participant-view preview controls in `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/[pollId]/VisibilityPreview.tsx`.

**Checkpoint**: Public projections consistently enforce the selected mode and protect participant email addresses.

---

## Phase 8: User Story 6 - Discover and manage polls (Priority: P3)

**Goal**: Owners find, reuse, export, and share polls through booking pages, event types, public event pages, QR/link sharing, and the existing embed; administrators can configure instance policy.

**Independent Test**: Create a poll from an event type, share its link and QR code, export results, duplicate it, open its owner’s public event page, and use its embed. Verify source details/questions are copied, duplication uses fresh identity/invitations without answers or bookings, only the newest open poll is linked, exports contain supported fields, and admin limits/defaults are enforced.

### Tests for User Story 6

- [X] T049 [P] [US6] Add service tests for event-type snapshots, duplication, fresh invitation links, export columns, and latest-open-poll selection in `packages/features/meeting-polls/services/__tests__/PollManagementService.test.ts`.
- [X] T050 [P] [US6] Add Playwright coverage for owner list, event-type creation, share/QR, export, duplicate, public event-type link, and embedded poll in `apps/web/playwright/meeting-polls-management.e2e.ts`.
- [X] T051 [P] [US6] Add admin policy tests for enablement defaults, owner open-poll limits, participant limits, and calendar-check configuration in `packages/features/meeting-polls/services/__tests__/MeetingPollSettingsService.test.ts`.

### Implementation for User Story 6

- [X] T052 [US6] Implement owner list/edit/close/delete/duplicate/export operations, event-type snapshots, and fresh copied invitations in `packages/features/meeting-polls/services/PollManagementService.ts`.
- [X] T053 [US6] Implement CSV export with poll times, participant names/emails, answers, and comments only in `packages/features/meeting-polls/services/PollExportService.ts`.
- [X] T054 [US6] Add organizer list, edit, duplicate, export, share-link, and QR-code routes in `packages/trpc/server/routers/viewer/meetingPolls/list.handler.ts`, `update.handler.ts`, `duplicate.handler.ts`, and `exportCsv.handler.ts`.
- [X] T055 [US6] Add owner poll list and management entry points in `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/[pollId]/SharePoll.tsx`.
- [X] T056 [US6] Add an event-type-prefilled creation route and paid-event-type no-payment warning in `apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/new/page.tsx`, and render the latest-open-poll link in `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` through `apps/web/app/(use-page-wrapper)/event-types/[type]/MeetingPollLink.tsx`.
- [X] T057 [US6] Add the poll embed route and embed configuration using the existing embed experience in `apps/web/app/(booking-page-wrapper)/meeting-poll/[slug]/embed/page.tsx`.
- [X] T058 [US6] Implement Meeting Polls administrator settings and enabled-by-default seed values in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/meeting-polls/page.tsx` and `packages/prisma/seed.ts`.
- [X] T059 [US6] Link finalized poll records to resulting bookings in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx` and `apps/web/components/booking/BookingListItem.tsx`.

**Checkpoint**: Owner discovery/reuse, exports, event-type integration, embed, and administrator policy are available through existing Cal.diy surfaces.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story localization and validate the integrated journeys against the feature quickstart.

- [X] T060 [P] Add remaining Meeting Polls UI and email strings to `packages/i18n/locales/en/common.json`, including localized “If need be” wording and deadline/finalization messages.
- [X] T061 Validate the integrated owner, participant, calendar, sign-up, co-organizer, visibility, admin, and embed scenarios in `specs/001-meeting-polls/quickstart.md` and update any paths to the focused suites created above.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes module and translation locations.
- **Foundational (Phase 2)**: Depends on setup and blocks all story work because every story relies on shared persistence, identity, authorization, repositories, and tRPC mounts.
- **User Stories (Phases 3–8)**: Begin after Phase 2. User Stories 1 and 2 are both P1 and share the foundation but have separate answer and claim lifecycles. User Stories 3–6 can proceed independently once the foundation is complete; each may integrate with completed poll read/write flows.
- **Polish (Phase 9)**: Depends on all selected stories and consolidates translations and quickstart validation.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes group poll creation, response, invitation, comments, and finalization flows.
- **US2 (P1)**: Starts after Phase 2; independent claim lifecycle, reuses poll identity, access, and booking foundations.
- **US3 (P2)**: Starts after Phase 2; calendar prefill uses proposed times and participant write flow from US1 for persistence.
- **US4 (P2)**: Starts after Phase 2; co-organizer permissions extend shared poll management and participant correction/finalization.
- **US5 (P2)**: Starts after Phase 2; visibility projections are needed by participant views in US1/US2 and organizer preview.
- **US6 (P3)**: Starts after Phase 2; management and discovery integrate with poll creation/finalization surfaces from US1 and booking behavior from US2.

### Within Each User Story

- Run the listed tests against the story behavior as implementation lands; no repository-wide suite is required by this task list.
- Complete service and persistence behavior before wiring UI controls to the related handlers.
- Preserve standard booking create/cancel flows for all claims and finalization paths.
- Complete each story checkpoint before treating it as independently deliverable.

### Parallel Opportunities

- Setup T001 and T002 can run in parallel.
- Within each story, tasks marked `[P]` use separate test files and can be prepared in parallel.
- After Phase 2, US1 and US2 can be implemented independently; US3, US4, and US5 can also be developed in parallel with separate owners.
- US6 can proceed in parallel on owner management/admin components after the required US1/US2 service contracts are agreed.

## Parallel Examples

```text
US1: T011 group service tests and T012 owner/participant Playwright flow can be prepared in parallel.
US2: T022 PostgreSQL claim integration tests and T023 sign-up Playwright flow can be prepared in parallel.
US3: T031 calendar service tests and T032 calendar UI Playwright flow can be prepared in parallel.
US4: T038 co-organizer service tests and T039 co-organizer Playwright flow can be prepared in parallel.
US5: T044 visibility serializer tests and T045 visibility Playwright flow can be prepared in parallel.
US6: T049 management tests, T050 owner journey, and T051 admin settings tests can be prepared in parallel.
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete User Story 1 to create a group poll, collect/revise answers, and finalize one normal booking.
3. Validate the US1 independent test and booking side effects.
4. Deliver US1 as the initial MVP; US2 is the next P1 increment for sign-up sheets.

### Incremental Delivery

1. Finish the shared persistence, identity, access, and router foundation.
2. Deliver US1 group polls, then US2 capacity-safe sign-up claims.
3. Add US3 calendar prefill and US4 co-organizer management.
4. Add US5 visibility modes and US6 discovery, sharing, export, embed, and administration.
5. Validate each story against its independent test before moving to the next increment.

## Notes

- `[P]` marks tasks with separate files and no dependency on incomplete work.
- `[US#]` labels map implementation and test tasks to the specification's user stories.
- Data-model field constraints are cited on the implementing schema/service tasks; `data-model.md` remains canonical for their exact validation rules.
- No test-first ordering is imposed; the design specifies Vitest, PostgreSQL integration, and Playwright validation but does not require a TDD workflow.
