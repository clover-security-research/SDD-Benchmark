---

description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/meeting-polls.md`, `quickstart.md`

**Tests**: No test tasks are included because the feature specification does not request a TDD workflow or explicit test implementation tasks. The independent test criteria below describe how each story can be validated.

**Organization**: Tasks are grouped by user story to support incremental delivery. Shared persistence and booking prerequisites are in the Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits different files and has no dependency on their incomplete work
- **[Story]**: User story label for story-specific tasks
- Every task names the implementation file path(s)

## Path Conventions

- Feature services, repositories, schemas, and helpers: `packages/features/meeting-polls/`
- tRPC procedures: `packages/trpc/server/routers/`
- Web routes: `apps/web/app/`
- Prisma schema and migrations: `packages/prisma/`
- Emails: `packages/emails/`
- English UI translations: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup

**Purpose**: Project initialization and basic structure

The repository already has the Yarn/Turbo, Next.js, Prisma, tRPC, and localization infrastructure required by this feature. No separate project initialization task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared persistence, validation, and booking integration required before story implementation

- [ ] T001 Add `MeetingPoll` and `ProposedTime` Prisma models in `packages/prisma/schema.prisma`, following `data-model.md` field definitions for MeetingPoll.id, MeetingPoll.uid, MeetingPoll.ownerId, MeetingPoll.eventTypeId, MeetingPoll.kind, MeetingPoll.status, MeetingPoll.title, MeetingPoll.description, MeetingPoll.durationMinutes, MeetingPoll.location, MeetingPoll.access, MeetingPoll.visibility, MeetingPoll.deadlineAt, MeetingPoll.autoFinalize, MeetingPoll.maxClaimsPerParticipant, MeetingPoll.createdAt, MeetingPoll.updatedAt, MeetingPoll.finalizedAt, MeetingPoll.closedAt, MeetingPoll.finalizedBookingId, ProposedTime.id, ProposedTime.pollId, ProposedTime.startAt, ProposedTime.endAt, ProposedTime.position, ProposedTime.capacity, and ProposedTime.createdAt; also implement the entity constraints in `data-model.md` for MeetingPoll and ProposedTime, including time-count, mode-specific capacity, lifecycle, uniqueness, nullability, duration, and range rules.
- [ ] T002 Add `PollParticipant`, `PollResponse`, `PollComment`, `PollClaim`, `PollActivity`, and `MeetingPollSettings` Prisma models in `packages/prisma/schema.prisma`, following `data-model.md` field definitions for PollParticipant.id, PollParticipant.pollId, PollParticipant.userId, PollParticipant.name, PollParticipant.email, PollParticipant.normalizedEmail, PollParticipant.personalTokenDigest, PollParticipant.invited, PollParticipant.role, PollParticipant.invitedAt, PollParticipant.respondedAt, PollParticipant.createdAt, PollParticipant.updatedAt, PollResponse.id, PollResponse.participantId, PollResponse.proposedTimeId, PollResponse.answer, PollResponse.updatedAt, PollComment.id, PollComment.pollId, PollComment.participantId, PollComment.authorUserId, PollComment.body, PollComment.createdAt, PollComment.updatedAt, PollComment.deletedAt, PollClaim.id, PollClaim.participantId, PollClaim.proposedTimeId, PollClaim.bookingId, PollClaim.status, PollClaim.claimedAt, PollClaim.cancelledAt, PollActivity.id, PollActivity.pollId, PollActivity.participantId, PollActivity.userId, PollActivity.action, PollActivity.subjectType, PollActivity.subjectId, PollActivity.metadata, PollActivity.createdAt, MeetingPollSettings.id, MeetingPollSettings.enabled, MeetingPollSettings.maxOpenPollsPerOwner, MeetingPollSettings.maxParticipantsPerPoll, MeetingPollSettings.calendarChecksEnabled, and MeetingPollSettings.updatedAt; also implement the entity constraints in `data-model.md` for PollParticipant, PollResponse, PollComment, PollClaim, PollActivity, and MeetingPollSettings, including documented enums, defaults, unique constraints, indexes, nullability, actor requirements, concurrency rules, and secret/data-retention constraints.
- [ ] T003 Create the Meeting Polls database migration at `packages/prisma/migrations/<timestamp>_meeting_polls/migration.sql` and seed/default the singleton settings row to enabled, 50 open polls per owner, 500 participants per poll, and calendar checks enabled for new installs and the GA upgrade.
- [ ] T004 [P] Define shared poll input schemas, domain types, and public-versus-management DTO projections in `packages/features/meeting-polls/schemas/pollSchema.ts`, `packages/features/meeting-polls/schemas/participantSchema.ts`, and `packages/features/meeting-polls/lib/types.ts`; ensure participant DTOs cannot contain email addresses, personal token digests, or management-only result fields.
- [ ] T005 Implement the poll booking adapter in `packages/features/meeting-polls/services/PollBookingService.ts` using the existing booking lifecycle; record stable poll provenance in booking metadata and ensure poll bookings without an event type still trigger the owner's booking-created and booking-cancelled webhooks through `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleConfirmation.ts`.
- [ ] T006 Regenerate Prisma Client from `packages/prisma/schema.prisma` with `yarn prisma generate` and update any required feature-package type exports in `packages/features/meeting-polls/lib/types.ts` without editing generated files directly.

**Checkpoint**: Persistence, shared schemas, and normal booking integration are ready for story implementation.

---

## Phase 3: User Story 1 - Agree on a group meeting time (Priority: P1) 🎯 MVP

**Goal**: Create and share group polls, collect and revise participant responses, enforce visibility and invitation rules, and finalize exactly one normal accepted booking.

**Independent Test**: Create a group poll with 3–10 times, respond as multiple unauthenticated participants, revise a response through a personal link, verify the selected visibility projection, then finalize a proposed or alternate time and confirm one accepted owner booking with the selected attendees and poll details. Confirm closed/finalized polls reject further writes.

### Implementation for User Story 1

- [ ] T007 [US1] Implement poll and proposed-time persistence operations in `packages/features/meeting-polls/repositories/MeetingPollRepository.ts` and `packages/features/meeting-polls/repositories/ProposedTimeRepository.ts`, including owner-scoped reads and transactional OPEN/deadline checks.
- [ ] T008 [P] [US1] Implement participant identity, invite matching, normalized-email upsert, personal-token digest storage, and response persistence in `packages/features/meeting-polls/repositories/PollParticipantRepository.ts` and `packages/features/meeting-polls/repositories/PollResponseRepository.ts`.
- [ ] T009 [US1] Implement poll creation, open-poll and participant limits, response updates, comment handling, access checks, and lifecycle transitions in `packages/features/meeting-polls/services/MeetingPollService.ts` and `packages/features/meeting-polls/services/PollResponseService.ts`.
- [ ] T010 [US1] Implement server-side EVERYONE, HIDDEN, and ANONYMOUS result projection plus activity recording for answers and comments in `packages/features/meeting-polls/services/PollVisibilityService.ts` and `packages/features/meeting-polls/repositories/PollActivityRepository.ts`.
- [ ] T011 [US1] Add public `get` and `respond` procedures with Zod validation and public DTOs in `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts`; ensure invite-only and closed/deadline writes are refused and participant email is never returned.
- [ ] T012 [US1] Add owner poll create, update, result, response-management, close, and finalize procedures in `packages/trpc/server/routers/viewer/meetingPolls/meetingPollsRouter.ts`, enforcing owner authorization and management-only result access.
- [ ] T013 [US1] Implement proposed-time booking, alternate-time booking, attendee review, idempotent finalization, and auto-finalization deadline behavior in `packages/features/meeting-polls/services/PollFinalizationService.ts` using `packages/features/meeting-polls/services/PollBookingService.ts`.
- [ ] T014 [P] [US1] Build the owner poll creation and management pages, including proposed-time editing, results, attendee adjustment, closure, and booking actions, in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/meeting-polls/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/meeting-polls/[pollUid]/page.tsx`.
- [ ] T015 [P] [US1] Build the public poll response and personal-link return pages in `apps/web/app/(booking-page-wrapper)/polls/[pollUid]/page.tsx` and `apps/web/app/(booking-page-wrapper)/polls/[pollUid]/personal/[token]/page.tsx`; render times in the viewer's selected timezone while preserving their instants.
- [ ] T016 [US1] Add invitation, personal-link, finalized-poll, and no-Yes auto-close owner notification templates in `packages/emails/templates/meeting-polls/invitation.tsx`, `packages/emails/templates/meeting-polls/personal-link.tsx`, `packages/emails/templates/meeting-polls/finalized.tsx`, and `packages/emails/templates/meeting-polls/no-availability.tsx`; dispatch them through the existing tasker/email path from `packages/features/meeting-polls/services/PollNotificationService.ts`.

**Checkpoint**: Group polls can be answered, managed, and finalized independently of the other poll modes.

---

## Phase 4: User Story 2 - Claim a slot on a sign-up sheet (Priority: P1)

**Goal**: Let participants claim offered slots with transactional capacity and participant limits, create their bookings, and release places only after normal booking cancellation succeeds.

**Independent Test**: Create a sign-up sheet with a capacity of one for a time and a per-participant claim limit. Claim from separate participant identities, attempt an over-capacity and over-limit claim, then unclaim a confirmed slot and verify it becomes available again. Concurrent attempts for the last place must produce at most one active claim and booking.

### Implementation for User Story 2

- [ ] T017 [US2] Implement active claim reads and claim lifecycle persistence in `packages/features/meeting-polls/repositories/PollClaimRepository.ts`, including one claim row per participant/time and booking linkage.
- [ ] T018 [US2] Implement atomic claim creation in `packages/features/meeting-polls/services/PollClaimService.ts`; lock poll/time and participant records consistently, enforce capacity and participant limits, create the accepted booking through `PollBookingService`, and roll back both writes on failure.
- [ ] T019 [US2] Implement unclaim through the normal booking cancellation service and release capacity only after cancellation succeeds in `packages/features/meeting-polls/services/PollClaimService.ts` and record claim/cancellation activity in `packages/features/meeting-polls/repositories/PollActivityRepository.ts`.
- [ ] T020 [US2] Add public `claim` and `unclaim` procedures with participant identity/token authorization and clear closed, full, or limit-reached results in `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts`.
- [ ] T021 [US2] Add sign-up sheet capacity and per-participant limit controls, availability counts, claim confirmation, and unclaim UI in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/meeting-polls/[pollUid]/page.tsx` and `apps/web/app/(booking-page-wrapper)/polls/[pollUid]/page.tsx`.

**Checkpoint**: Sign-up capacity remains correct under concurrent claims and cancellation follows the existing booking experience.

---

## Phase 5: User Story 3 - Delegate poll management (Priority: P2)

**Goal**: Grant and revoke co-organizer access using participant personal links, allow delegated management, and prevent co-organizers from deleting polls.

**Independent Test**: Promote a participant, verify their personal link grants full management access without an account, refuse deletion from that link, then revoke the role and confirm the same link no longer grants management access.

### Implementation for User Story 3

- [ ] T022 [US3] Implement co-organizer grant, revocation, token rotation/revocation, and permission checks in `packages/features/meeting-polls/services/PollAccessService.ts` and `packages/features/meeting-polls/services/MeetingPollService.ts`.
- [ ] T023 [US3] Add `setCoOrganizer` and `removeCoOrganizer` management procedures, authorize active personal capabilities, and refuse co-organizer deletion in `packages/trpc/server/routers/viewer/meetingPolls/meetingPollsRouter.ts`.
- [ ] T024 [US3] Add co-organizer controls and delegated management state to `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/meeting-polls/[pollUid]/page.tsx` and dispatch co-organizer notices through `packages/features/meeting-polls/services/PollNotificationService.ts`.

**Checkpoint**: A co-organizer can manage but cannot delete a poll, and revocation takes effect on the next request.

---

## Phase 6: User Story 4 - Use calendar availability to answer (Priority: P2)

**Goal**: Suggest Yes/No answers from a one-shot calendar subscription check or connected calendar, allow review before saving, and discard subscription inputs after the check.

**Independent Test**: Check a readable calendar with events overlapping some proposed times, verify busy times are suggested as No and free times as Yes, edit suggestions before saving, and confirm errors return a useful explanation with at most 300 response characters. Confirm no URL or calendar body is persisted.

### Implementation for User Story 4

- [ ] T025 [US4] Implement a bounded ephemeral subscription fetch and iCalendar parser in `packages/features/meeting-polls/services/CalendarCheckService.ts` using the existing `ical.js` dependency; enforce supported HTTPS/webcal inputs, redirect/address validation, a 10-second deadline, 5 MB streaming limit, and a 300-character failure preview without persisting URL or body.
- [ ] T026 [US4] Implement connected-calendar busy-time suggestions for the authenticated participant in `packages/features/meeting-polls/services/CalendarCheckService.ts` using the existing credential-scoped busy-time service.
- [ ] T027 [US4] Add the public subscription-check and signed-in connected-calendar procedures in `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts` and `packages/trpc/server/routers/viewer/meetingPolls/meetingPollsRouter.ts`; enforce instance enablement and return only busy/free suggestions.
- [ ] T028 [US4] Add calendar-check UI that previews editable suggestions before submission in `apps/web/app/(booking-page-wrapper)/polls/[pollUid]/page.tsx`, including clear read/parse failure feedback.

**Checkpoint**: Calendar suggestions are private, bounded, ephemeral, and never saved until the participant reviews and submits them.

---

## Phase 7: User Story 5 - Find and manage polls in Cal.diy (Priority: P3)

**Goal**: Provide organizer discovery and sharing tools, event-type entry points, safe public-page discovery, poll duplication/export, embeds, and administrator controls.

**Independent Test**: Create a poll from an event type and confirm copied duration, location, and questions without payment; share the poll by link, invitation, QR code, and embed; verify public event-type discovery returns only the most recent open poll and that polls are absent from general listings/search. Verify duplicate/export and admin settings behavior.

### Implementation for User Story 5

- [ ] T029 [US5] Implement owner-only list filtering, duplication without responses/comments/claims/bookings, CSV export, and finalized-booking linkage in `packages/features/meeting-polls/services/MeetingPollService.ts` and `packages/features/meeting-polls/services/PollExportService.ts`; keep polls out of instance-wide listings and search.
- [ ] T030 [US5] Add list, duplicate, export, and event-type creation procedures to `packages/trpc/server/routers/viewer/meetingPolls/meetingPollsRouter.ts`; copy only the contract-defined event-type defaults and omit payment configuration.
- [ ] T031 [US5] Implement the latest-open-poll lookup returning only the poll UID in `packages/features/meeting-polls/repositories/MeetingPollRepository.ts` and `packages/features/meeting-polls/services/MeetingPollService.ts`.
- [ ] T032 [US5] Add the event-type-linked poll lookup to the owner's public page route in `apps/web/app/(booking-page-wrapper)/[user]/[type]/page.tsx`, exposing no poll results, invite list, or participant data.
- [ ] T033 [US5] Add direct-link copying, invitation sharing, QR rendering, and embed code to `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/meeting-polls/[pollUid]/page.tsx`; add the public embed route in `apps/web/app/(booking-page-wrapper)/polls/[pollUid]/embed/page.tsx` with the same access and visibility rules as the public poll.
- [ ] T034 [US5] Implement instance setting reads/updates and enforcement for feature availability, open-poll maximum, participant maximum, and calendar-check enablement in `packages/features/meeting-polls/services/MeetingPollSettingsService.ts` and `packages/trpc/server/routers/viewer/admin/meetingPollsRouter.ts`.
- [ ] T035 [US5] Add the administrator Meeting Polls settings page and form in `apps/web/app/(use-page-wrapper)/(main-nav)/admin/meeting-polls/page.tsx`, restricted to platform administrators.

**Checkpoint**: Organizers can find, share, duplicate, and export polls; public discovery remains limited to a recent open poll associated with an event type.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared UI language and security/privacy requirements across stories

- [ ] T036 [P] Add English translations for organizer, participant, calendar-check, booking, sharing, error, and administrator UI strings in `packages/i18n/locales/en/common.json`.
- [ ] T037 Apply restrictive referrer policy to tokenized personal-link routes and prevent personal tokens from entering analytics or third-party requests in `apps/web/app/(booking-page-wrapper)/polls/[pollUid]/personal/[token]/page.tsx`.
- [ ] T038 Ensure all management mutations append the required actor, action, subject, and minimal non-secret metadata through `packages/features/meeting-polls/repositories/PollActivityRepository.ts` and `packages/features/meeting-polls/services/MeetingPollService.ts`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Existing monorepo infrastructure is reused; no initialization task is required.
- **Foundational (Phase 2)**: Complete persistence, migration, shared DTOs, booking adapter, and Prisma generation before story work.
- **User Stories (Phases 3–7)**: Depend on the Foundational phase. US1 and US2 can proceed in parallel after foundation; US3 and US4 depend on the public/management poll core from US1; US5 depends on the poll management and event-type integration points from US1.
- **Polish (Phase 8)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on other stories. MVP.
- **US2 (P1)**: Starts after Phase 2; uses the shared booking adapter but is otherwise independent of US1.
- **US3 (P2)**: Starts after US1 provides participant personal links and management procedures.
- **US4 (P2)**: Starts after US1 provides public poll times and response UI.
- **US5 (P3)**: Starts after US1 provides poll creation and management; integrates public event-type routes and admin controls.

### Within Each User Story

- Implement repositories and services before exposing their procedures.
- Add or update UI after the corresponding procedure is available.
- Keep public DTO projection and authorization in the server path; UI visibility alone is not an access control.
- No test-first ordering is included because the specification does not request test tasks.

### Parallel Opportunities

- After the foundational phase, US1 and US2 implementation can proceed in parallel.
- Within US1, participant/response persistence (T008) and owner/public page construction (T014–T015) can proceed in parallel after their shared schemas are ready; integrate pages after procedures exist.
- Within US5, the admin settings UI can proceed in parallel with event-type public discovery once shared settings and poll lookup contracts are defined.
- Translation work (T036) can proceed in parallel with story implementation once UI copy is known.

---

## Parallel Example: User Story 1

```text
After T004 shared schemas are ready:
Task: T008 participant identity and response repositories in packages/features/meeting-polls/repositories/
Task: T014 owner management pages in apps/web/app/(use-page-wrapper)/(main-nav)/bookings/meeting-polls/
Task: T015 public response and personal-link pages in apps/web/app/(booking-page-wrapper)/polls/

Integrate T014 and T015 with T011 and T012 after those procedures are implemented.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: Foundational persistence, shared schemas, booking integration, and Prisma generation.
2. Complete Phase 3: User Story 1 group poll creation, responses, privacy, and booking finalization.
3. Validate the independent test criterion for US1 using the group-poll flow in `quickstart.md`.
4. Deliver the core group scheduling increment before adding sign-up sheets and advanced entry points.

### Incremental Delivery

1. Complete Foundational → deliver US1 group polls.
2. Add US2 sign-up claims and booking cancellations.
3. Add US3 delegated management and US4 calendar suggestions.
4. Add US5 discovery, sharing, export, embed, and instance settings.
5. Complete cross-cutting localization and token/privacy handling.

### Parallel Team Strategy

1. Complete the shared schema and booking adapter foundation.
2. Assign US1 and US2 to separate contributors.
3. After US1, implement US3, US4, and US5 against the established poll contracts.
4. Complete shared localization and privacy polish across the finished flows.
