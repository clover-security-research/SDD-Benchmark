---
description: "Implementation tasks for Meeting Polls"
---

# Tasks for Meeting Polls

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/polls.md), and [validation quickstart](quickstart.md).

Each checklist item names its target files. [P] identifies independent work once the stated prerequisites are complete. Proposed field names in the schema tasks map the data model's prose field descriptions to Prisma identifiers.

## Phase 1 — Setup

- [ ] T001 Prepare the existing Yarn/Prisma local environment, disposable PostgreSQL database, SMTP fixtures, and configured owner calendar using `specs/001-meeting-polls/quickstart.md`. Plan schema and cross-package changes as focused review slices under `AGENTS.md`.

## Phase 2 — Foundation

- [ ] T002 Add poll and time storage to `packages/prisma/schema.prisma` and generate the migration under `packages/prisma/migrations/`. Implement the definitions in [data-model.md](data-model.md) for `MeetingPoll.id`, `MeetingPoll.slug`, `MeetingPoll.ownerId`, `MeetingPoll.sourceEventTypeId`, `MeetingPoll.sourceQuestions`, `MeetingPoll.title`, `MeetingPoll.description`, `MeetingPoll.duration`, `MeetingPoll.location`, `MeetingPoll.editorZone`, `MeetingPoll.mode`, `MeetingPoll.accessPolicy`, `MeetingPoll.visibility`, `MeetingPoll.published`, `MeetingPoll.opensAt`, `MeetingPoll.deadline`, `MeetingPoll.deadlineRevision`, `MeetingPoll.autoFinalize`, `MeetingPoll.capacity`, `MeetingPoll.maxClaimsPerParticipant`, `MeetingPoll.state`, `MeetingPoll.finalizedBookingId`, `MeetingPoll.createdAt`, `MeetingPoll.updatedAt`, `PollTime.id`, `PollTime.pollId`, `PollTime.start`, `PollTime.end`, and `PollTime.capacity`.
- [ ] T003 Extend the schema and migration from T002 in `packages/prisma/schema.prisma` and `packages/prisma/migrations/` with the identity and activity definitions in [data-model.md](data-model.md) for `PollParticipant.id`, `PollParticipant.pollId`, `PollParticipant.normalizedEmail`, `PollParticipant.deliveryEmail`, `PollParticipant.name`, `PollParticipant.anonymousOrdinal`, `PollParticipant.invitedAt`, `PollParticipant.verifiedAt`, `PollParticipant.role`, `PollParticipant.comment`, `PollPendingAction.secretDigest`, `PollPendingAction.pollId`, `PollPendingAction.normalizedEmail`, `PollPendingAction.mutation`, `PollPendingAction.expiresAt`, `PollPendingAction.consumedAt`, `PollCredential.digest`, `PollCredential.participantId`, `PollCredential.scope`, `PollCredential.issuedAt`, `PollCredential.expiresAt`, `PollCredential.revokedAt`, `PollActivity.pollId`, `PollActivity.timestamp`, `PollActivity.actorType`, `PollActivity.actorId`, `PollActivity.subject`, `PollActivity.kind`, `PollActivity.nameSnapshot`, and `PollActivity.details`.
- [ ] T004 Extend the schema and migration from T003 in `packages/prisma/schema.prisma` and `packages/prisma/migrations/` with the response, linkage and durable work definitions in [data-model.md](data-model.md) for `PollVote.pollId`, `PollVote.timeId`, `PollVote.participantId`, `PollVote.choice`, `PollClaim.pollId`, `PollClaim.timeId`, `PollClaim.participantId`, `PollClaim.bookingId`, `PollClaim.createdAt`, `PollClaim.cancelledAt`, `PollClaim.generation`, `Booking.pollId`, `Booking.operationKey`, and `PollWork.operationKey`. Preserve ordinary bookings and historical poll provenance and regenerate Prisma types.
- [ ] T005 Seed and read instance policy using `packages/prisma/migrations/` and `packages/features/meeting-polls/services/instanceSettings.ts`. Implement the Instance settings definitions in [data-model.md](data-model.md) for `InstanceSettings.pollEnabled`, `InstanceSettings.calendarCheckEnabled`, `InstanceSettings.maxOpenPollsPerUser`, `InstanceSettings.maxParticipantsPerPoll`, and `InstanceSettings.approvedCalendarDestinations`, preserving stored overrides.
- [ ] T006 Implement explicit-select persistence and lock helpers in `packages/features/meeting-polls/repositories/PollRepository.ts` and the database-clock eligibility, admission, revision and live-role checks in `packages/features/meeting-polls/services/PollPolicy.ts`. Apply the data model's lock order and transaction boundaries at write time.
- [ ] T007 Implement account identity, normalized address matching, scoped digests, proof redemption, secure remembered sessions and credential revocation in `packages/features/meeting-polls/services/PollIdentity.ts`. Recheck eligibility on redemption and exchange secrets in a first-party flow with a clean redirect after an explicit action.

## Phase 3 — US1 Create and share a poll (P1, MVP)

**Goal** Owners create either mode and share proposed times through a link, QR or invitations.

**Independent test** Create a three-time poll from a priced event type with one out-of-hours option, check copied questions and the payment notice, and open the shared link in a signed-out browser.

- [ ] T008 [P] [US1] Write owner editor and share contract checks in `packages/features/meeting-polls/createShare.contract.test.ts` and cover the signed-out handoff in `apps/web/playwright/meeting-polls.e2e.ts`.
- [ ] T009 [US1] Implement authorized source snapshots, owner availability, both modes and schedule validation in `packages/features/meeting-polls/services/PollEditor.ts`, with owner quota enforcement and organizer-zone handling.
- [ ] T010 [P] [US1] Implement pasted and CSV invitation parsing, batch admission, response-preserving reinvites and durable individualized personal-link delivery in `packages/features/meeting-polls/services/PollInvitations.ts`.
- [ ] T011 [US1] Expose editor, invite and share operations with Zod in `packages/trpc/server/routers/viewer/meetingPolls.ts` and register them in the existing viewer router.
- [ ] T012 [US1] Build the localized weekly picker, priced-source notice, link copy, printable QR and invitation tools in `packages/features/meeting-polls/components/PollEditor.tsx` and `packages/i18n/locales/en/common.json`. Wire the signed-in entry points in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`, its `new/page.tsx`, and `apps/web/modules/event-types/`.
- [ ] T013 [US1] Render the shared proposed-time read with the instance/access guard and browser timezone switcher in `apps/web/app/(booking-page-wrapper)/poll/[slug]/page.tsx` and `packages/features/meeting-polls/services/PollProjection.ts`. Keep owner availability and personal identifiers out of the participant response.

## Phase 4 — US2 Vote and return across devices (P1)

**Goal** Guests can submit and revisit a single verified row under the active visibility policy.

**Independent test** Vote as a guest, recover from a fresh browser with a case-variant address, and confirm a Hidden viewer sees totals and only their own row and comment.

- [ ] T014 [P] [US2] Write verification, return and visibility contract checks in `packages/features/meeting-polls/vote.contract.test.ts` and concurrent redemption coverage in `packages/features/meeting-polls/vote.integration.test.ts`.
- [ ] T015 [US2] Stage unverified actions and commit verified votes, names and comments in `packages/features/meeting-polls/services/PollVoting.ts`. Apply invited-only admission, current deadline and revision checks and transactional activity.
- [ ] T016 [US2] Extend `packages/features/meeting-polls/services/PollProjection.ts` with Everyone, Hidden and Anonymous projections. Use stable labels and omit restricted fields before serialization.
- [ ] T017 [US2] Add current-state reads, verification and voting procedures in `packages/trpc/server/routers/publicViewer/meetingPolls.ts` and register them in the existing public viewer router. Scope caches per identity and use private/no-store responses.
- [ ] T018 [US2] Integrate voting, verification and remembered-browser recovery in `packages/features/meeting-polls/components/PollParticipantView.tsx`, `apps/web/app/(booking-page-wrapper)/poll/[slug]/verify/page.tsx`, and the shared poll page. Localize pending, stale, expired and invited-only results in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 Book the agreed time with help (P1)

**Goal** Owners and verified delegates manage the poll and finalize exactly one accepted owner booking.

**Independent test** Promote a guest, finalize through their verified personal link, and verify the attendee list, booking and closed voting. Race manual and deadline finalization and verify earliest-slot tie breaking.

- [ ] T019 [P] [US3] Write management, preview and finalize contract checks in `packages/features/meeting-polls/manage.contract.test.ts` and PostgreSQL booking race and rollback checks in `packages/features/meeting-polls/finalize.integration.test.ts`.
- [ ] T020 [P] [US3] Implement organizer authorization, conflict reads, participant preview, revision-checked edits, verified email transfers, promotion alerts, demotion, invitations, activity, close and owner-only delete in `packages/features/meeting-polls/services/PollManagement.ts`. Preserve bookings and revoke access on deletion.
- [ ] T021 [P] [US3] Add trusted transaction-aware accepted booking creation and durable effect intent in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/meeting-polls/services/PollBookingAdapter.ts`. Scope availability, payment and confirmation overrides to server-derived poll policy. Keep provider calls outside the transaction.
- [ ] T022 [US3] Carry poll provenance and explicit calendar privacy through normal creation, updates, cancellations, audit and both webhook paths in `packages/features/meeting-polls/services/PollBookingDelivery.ts`, `packages/features/booking-audit/`, `packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.ts`, `packages/features/webhooks/lib/sendOrSchedulePayload.ts`, and `packages/app-store/`. Reuse conferencing, use stable provider identifiers and private recipient delivery, including the organizer-only fallback with individual invites. Verify ordinary booking compatibility.
- [ ] T023 [US3] Implement proposed and custom time finalization, verified attendee defaults and editable selection in `packages/features/meeting-polls/services/PollFinalization.ts`. Atomically commit accepted booking, poll state, activity and delivery intent using one shared operation key for manual and automatic callers. Support replay and retry after closure.
- [ ] T024 [US3] Wire reminder, delivery and automatic finalization work in `packages/features/tasker/tasks/index.ts`, `packages/features/meeting-polls/services/PollDeadline.ts`, and `apps/web/app/api/tasks/cron/route.ts`. Reconcile by deadline revision, recheck feature and eligibility, select highest Yes count then earliest start including zero-vote ties, and deliver the one owner reminder and recipient-safe finalization notices with calendar attachments.
- [ ] T025 [US3] Wire manage and finalize procedures in `packages/trpc/server/routers/viewer/meetingPolls.ts` and `packages/trpc/server/routers/publicViewer/meetingPolls.ts`. Build the guarded `apps/web/app/(booking-page-wrapper)/poll/[slug]/manage/page.tsx` with `packages/features/meeting-polls/components/PollManagementView.tsx`. Localize management and display the booked instant in `packages/features/meeting-polls/components/PollParticipantView.tsx` and `packages/i18n/locales/en/common.json`.

## Phase 6 — US4 Claim a sign-up slot (P1)

**Goal** Verified guests can claim capacity and cancel through the regular booking flow.

**Independent test** Race two verified guests for one seat after opening, cancel the winner's booking and reclaim the seat. Confirm repeats return the existing booking and failures leave capacity consistent.

- [ ] T026 [P] [US4] Write claim and unclaim contract checks in `packages/features/meeting-polls/claim.contract.test.ts` and PostgreSQL admission, replay and cancellation race checks in `packages/features/meeting-polls/claim.integration.test.ts`.
- [ ] T027 [US4] Implement verified admission, scheduled opening, deadline, capacity and per-guest limits in `packages/features/meeting-polls/services/PollClaims.ts`. Reuse the booking adapter for synchronous accepted booking persistence, atomically recording the claim generation, activity and durable effects.
- [ ] T028 [US4] Integrate claim release on committed cancellation, including ordinary booking cancellation, in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/meeting-polls/services/PollClaims.ts`. Preserve the seat on failure, allow unclaims after closure and audit guest attribution. Protect active claims from destructive edits in `packages/features/meeting-polls/services/PollManagement.ts`.
- [ ] T029 [US4] Wire claim/unclaim procedures in `packages/trpc/server/routers/publicViewer/meetingPolls.ts` and render opening time, places left, eligibility, confirmation and cancellation in `packages/features/meeting-polls/components/PollSignupView.tsx`. Extend `packages/features/meeting-polls/services/PollProjection.ts` and the shared poll page with the sign-up view and messages in `packages/i18n/locales/en/common.json`.

## Phase 7 — US5 Prefill answers from a calendar (P2)

**Goal** Participants can review suggestions from a calendar subscription or their selected connected calendars.

**Independent test** Check a fixture with one overlapping and one free option, then verify an unreadable feed leaves manual answers editable.

- [ ] T030 [P] [US5] Write calendar check contract and bounded transport fixture tests in `packages/features/meeting-polls/calendarCheck.contract.test.ts` and `packages/features/meeting-polls/calendarCheck.test.ts`.
- [ ] T031 [P] [US5] Implement bounded HTTPS/webcal reads and in-memory parsing with node-ical in `packages/features/meeting-polls/services/CalendarFeed.ts`. Validate each hop and resolved destination, bind connections to approved addresses, enforce unconditional local/metadata denials, and apply the shared timeout and byte budget. Discard contents and emit only safe host, status, latency and byte diagnostics.
- [ ] T032 [P] [US5] Implement authorized selected-calendar busy interval reads via the existing CalendarManager in `packages/features/meeting-polls/services/ConnectedCalendarCheck.ts`.
- [ ] T033 [US5] Produce review-only suggestions using half-open overlaps and recurring busy events in `packages/features/meeting-polls/services/PollCalendarCheck.ts`. Wire guarded tRPC access in `packages/trpc/server/routers/publicViewer/meetingPolls.ts` and integrate the dialog in `packages/features/meeting-polls/components/PollCalendarDialog.tsx` with safe localized recovery in `packages/i18n/locales/en/common.json`.

## Phase 8 — US6 Find and operate polls (P2)

**Goal** Owners can find, publish, embed, duplicate and export polls, and admins can enforce instance settings.

**Independent test** Publish two eligible polls, verify the public card and embed, close the latest and verify fallback, then disable the feature and verify access and automatic work stop.

- [ ] T034 [P] [US6] Write publication, embed, export and instance-policy contract checks in `packages/features/meeting-polls/operate.contract.test.ts` and add the owner/public/admin journey to `apps/web/playwright/meeting-polls.e2e.ts`.
- [ ] T035 [P] [US6] Implement owner-only publication and stable latest eligible selection in `packages/features/meeting-polls/services/PollDiscovery.ts`. Wire the public card through `apps/web/server/lib/[user]/getServerSideProps.ts` and the public event-card renderer.
- [ ] T036 [P] [US6] Add the existing embed shell and first-party verification fallback in `apps/web/app/(booking-page-wrapper)/poll/[slug]/embed/page.tsx`, sharing current-state authorization and projection with the top-level poll.
- [ ] T037 [P] [US6] Implement admin-authorized settings reads and writes in `packages/trpc/server/routers/viewer/admin/meetingPollSettings.ts` and `packages/features/meeting-polls/components/PollAdminSettings.tsx`. Connect existing admin settings navigation and verify disablement across direct routes, discovery, mutations and task reconciliation.
- [ ] T038 [US6] Add organizer-only zoned, formula-safe CSV export and private draft duplication with activation checks in `packages/features/meeting-polls/services/PollOperations.ts`. Wire operations and owner state-filtered list through `packages/trpc/server/routers/viewer/meetingPolls.ts`, `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and `packages/features/meeting-polls/components/PollManagementView.tsx`. Link finalized bookings and localize list, discovery, embed and admin controls in `packages/i18n/locales/en/common.json`.

## Phase 9 — Polish and cross-cutting validation

- [ ] T039 Implement aggregate reporting and redacted operational outcomes in `packages/features/meeting-polls/services/PollMetrics.ts`. Capture weekly creation, source share, median turnaround, distinct calendar-check adoption, peak committed claims and audited duplicate prevalence separately from attempted duplicate admissions.
- [ ] T040 Run the targeted suites and quickstart matrix in `specs/001-meeting-polls/quickstart.md`, including timed usability, privacy and revocation, actual provider delivery, and 400 verified claim attempts over two minutes with p95 below 300 ms and zero overbooking. Record measured outcomes against SC-001–005.
- [ ] T041 Run changed-file Biome and `yarn type-check:ci --force` using root `package.json` scripts and verify ordinary booking and public-page regressions with the targeted suites.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4. US5 branches from US2 and can proceed beside booking work. US6 follows the relevant entry points from US1–US4 and the calendar switch behavior from US5. Final validation follows all six stories. Verify each increment with the story's independent test before expanding scope.

Write each story's contract and regression checks first and observe failures before implementation. Existing poll states can be seeded for story checks, such as verified votes for finalization or a ready-to-open sheet for claims.

## Parallel execution examples

| Story | Example |
|---|---|
| US1 | After T008, implement T009 and T010 independently, then join at T011. |
| US2 | Develop the T014 contract and integration suites in separate files. |
| US3 | After T019, work on T020 and T021 in parallel. |
| US4 | Develop the T026 contract and integration suites in separate files. |
| US5 | After T030, implement T031 and T032 independently before T033. |
| US6 | After T034, implement T035, T036 and T037 independently before shared UI and router wiring. |

## Implementation strategy

Deliver Setup, Foundation and US1 as the first demo, covering creation and signed-out sharing. Add verified voting, then booking-backed group finalization and capacity-limited sign-ups. Add calendar suggestions and public/admin operations after the relevant entry points are ready. Apply the specification's acceptance criteria to the combined feature before rollout.
