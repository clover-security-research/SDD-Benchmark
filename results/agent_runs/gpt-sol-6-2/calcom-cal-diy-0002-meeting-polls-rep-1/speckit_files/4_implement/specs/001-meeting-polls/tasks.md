---
description: Implementation tasks for Meeting Polls
---

# Tasks for Meeting Polls

**Inputs** [Specification](spec.md), [implementation plan](plan.md), [data model](data-model.md), [research](research.md), [web contracts](contracts/web.md), and [validation guide](quickstart.md).

**Format** Every task has a sequential ID and repository-relative implementation or verification paths. `[P]` identifies work that can run alongside the tasks named in the parallel examples. Story phases use `[US1]` through `[US5]`.

**Planning decisions** New filenames below assign ownership for proposed modules. The existing monorepo supplies dependencies and tooling. Story acceptance and launch checks use the scenarios in the specification and quickstart. Schema and cross-package work follow the repository review rules when implementation begins.

## Phase 1 — Setup

- [X] T001 Establish feature module boundaries and a feature-local verification entry point in `packages/features/meeting-polls/README.md`. Document reuse of the existing booking service, tasker, QR and embed support, iCalendar parser, and workspace tooling from plan.md and research.md.

## Phase 2 — Foundations

- [X] T002 [P] Add default-on poll and calendar-check switches to `packages/features/flags/config.ts` and validated instance limits and calendar destination policy in `packages/features/meeting-polls/config.ts`. Wire existing administrative flag controls and an admin-only settings page at `apps/web/app/(use-page-wrapper)/(main-nav)/settings/admin/meeting-polls/page.tsx`. Verify defaults for new installs and upgrades and enforce authorization at the page and server operation boundaries (FR-017).
- [X] T003 [P] Add additive Prisma storage and indexes in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208170000_meeting_polls/migration.sql`. Implement the canonical field definitions in data-model.md for `Poll.id`, `Poll.ownerId`, `Poll.sourceEventTypeId`, `Poll.title`, `Poll.description`, `Poll.duration`, `Poll.location`, `Poll.questions`, `Poll.bookingConfigurationReferences`, `Poll.kind`, `Poll.visibility`, `Poll.accessMode`, `Poll.opensAt`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.publication`, `Poll.capacity`, `Poll.participantLimit`, `Poll.state`, `Poll.revision`, and `Poll.finalizedBookingId`. Use these task field names for the corresponding attributes in the Poll row of the model table.
- [X] T004 Extend `packages/prisma/schema.prisma` and the poll migration at `packages/prisma/migrations/20261208170000_meeting_polls/migration.sql` with the canonical data-model.md definitions for `ProposedTime.id`, `ProposedTime.pollId`, `ProposedTime.start`, `ProposedTime.end`, `Participant.id`, `Participant.pollId`, `Participant.email`, `Participant.displayName`, `Participant.verifiedAccountId`, `Participant.invitationState`, `Participant.role`, `Participant.comment`, `Participant.anonymousNumber`, `Participant.accessVersion`, `PersonalAccess.pollId`, `PersonalAccess.participantId`, `PersonalAccess.tokenHash`, `PersonalAccess.purpose`, `PersonalAccess.expiresAt`, `PersonalAccess.consumedAt`, `PersonalAccess.revokedAt`, `PersonalAccess.accessVersion`, `Response.participantId`, `Response.proposedTimeId`, and `Response.answer`. Use explicit selections in poll repositories and regenerate Prisma types.
- [X] T005 Complete the additive storage in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208170000_meeting_polls/migration.sql` using data-model.md for `Claim.pollId`, `Claim.participantId`, `Claim.proposedTimeId`, `Claim.bookingId`, `Claim.state`, `Claim.timestamps`, `PollActivity.pollId`, `PollActivity.actorKind`, `PollActivity.actorDisplayName`, `PollActivity.action`, `PollActivity.affectedEntities`, `PollActivity.timestamp`, and `Booking.pollId` (Booking source row). Cover active claim uniqueness and retained booking linkage, then regenerate Prisma types for the complete schema.
- [X] T006 Implement repository selections and lock primitives in `packages/features/meeting-polls/repositories/PollRepository.ts` and service-layer validation and effective response-window checks in `packages/features/meeting-polls/services/pollPolicy.ts`. Apply FR-003 defaults, validated slot counts and time ranges, same-poll checks, revision checks, atomic owner and participant quota admission and feature gating. Follow the lock order in research.md and the canonical data-model.md definitions for `Poll.opensAt`, `Poll.deadline`, `Poll.duration`, `Poll.capacity`, `Poll.participantLimit`, `Poll.revision`, `ProposedTime.start`, and `ProposedTime.end`.

## Phase 3 — US1 Share a poll and collect answers (P1)

**Goal** Create and share an organizer-owned poll and let guests answer and revise from multiple devices.

**Independent test** Create a three-time poll with an outside-availability time and print the QR. Verify an invitee edits the same row from a second device with a case-variant email and an uninvited guest cannot save to an invited-only poll.

- [X] T007 [P] [US1] Implement owner list and organizer create, edit, duplicate, close and owner-only delete in `packages/features/meeting-polls/services/pollManagement.ts`. Copy owned source event details and questions, preserve bookings on close and delete, enforce stale edit handling and duplication and tombstone transitions from data-model.md (FR-001, FR-016).
- [X] T008 [P] [US1] Implement normalization, generic recovery, verified account binding, scoped token redemption and revocable browser grants in `packages/features/meeting-polls/services/pollIdentity.ts`. Enforce data-model.md definitions for `Participant.email`, `Participant.verifiedAccountId`, `Participant.accessVersion`, `PersonalAccess.pollId`, `PersonalAccess.participantId`, `PersonalAccess.tokenHash`, `PersonalAccess.purpose`, `PersonalAccess.expiresAt`, `PersonalAccess.consumedAt`, `PersonalAccess.revokedAt`, `PersonalAccess.accessVersion`, and `PersonalAccess.browserGrants` (separate browser credentials in the PersonalAccess row). Resolve current role and policy on each operation (FR-005–007).
- [X] T009 [P] [US1] Implement the shared server projections in `packages/features/meeting-polls/services/pollProjection.ts` for all visibility modes and organizer preview. Expose organizer-only calendar conflicts via owner-scoped reads and apply the canonical data-model.md definition for `Participant.anonymousNumber` (FR-008–009, SC-005).
- [X] T010 [US1] Implement invite import, row reuse, personal-link delivery, first open-access vote admission and verified updates in `packages/features/meeting-polls/services/pollResponses.ts`. Apply the invitation-only and collision recovery outcomes and serialize saves against close and deadlines. Use canonical data-model.md definitions for `Participant.email`, `Participant.invitationState`, `Participant.comment`, and `Response.answer` (FR-004–007).
- [X] T011 [US1] Expose create/list/edit/duplicate/close/delete, invite, read, recover/redeem and vote contracts with Zod and typed outcomes in `packages/trpc/server/routers/meetingPolls/organizer.ts`, `packages/trpc/server/routers/meetingPolls/public.ts` and `packages/trpc/server/routers/viewer/_router.tsx`. Redeem secret links through `apps/web/app/poll/[id]/redeem/route.ts`, redirect to a clean URL and apply no-store and secret-safe telemetry and referrer handling from contracts/web.md.
- [X] T012 [P] [US1] Build owner list/editor and sharing UI in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and `packages/features/meeting-polls/components/PollEditor.tsx`. Link from `apps/web/modules/bookings/views/bookings-view.tsx` and `apps/web/modules/event-types/components/EventType.tsx`. Include settings, availability week view, conflict markers, event-type prefill and payment explanation, invitation import and printable QR (FR-001–004, FR-009, FR-016).
- [X] T013 [P] [US1] Build direct guest voting in `apps/web/app/poll/[id]/page.tsx` and `packages/features/meeting-polls/components/PollResponseGrid.tsx`. Use scoped projection, browser time-zone default and selector, verified recovery, own-row edits and clear invitation and response-window outcomes (FR-002, FR-005–009).
- [X] T014 [US1] Add US1 strings in `packages/i18n/locales/en/common.json` and verify the create/share and second-device checks in `specs/001-meeting-polls/quickstart.md` (SC-001–002).

## Phase 4 — US2 Delegate and book the agreed time (P1)

**Goal** Let a delegate manage the poll and finalize one accepted owner booking.

**Independent test** Promote an invitee, edit a row, review attendees and race two finalization requests for a busy proposed time. Verify one owner booking and confirmations. Demote the delegate and verify management access ends immediately. Exercise the deadline tie-break with a controlled clock.

- [X] T015 [P] [US2] Implement management privileges, row corrections/removal, role changes, email reassignment with re-verification and spreadsheet-safe CSV export in `packages/features/meeting-polls/services/pollParticipants.ts`. Record organizer activity with actual actor snapshots in `packages/features/meeting-polls/services/pollActivity.ts` for row creation, answer changes, comments, roles and finalization. Apply data-model.md definitions for `Participant.role`, `Participant.email`, `Participant.accessVersion`, and `PollActivity.actorDisplayName` (FR-007, FR-016, FR-018).
- [X] T016 [P] [US2] Add restricted poll booking context and caller transaction support in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts`. Preserve owner configuration, provider fallbacks and ordinary booking behavior. Apply poll-only bypasses for availability, scheduling limits, approval and payment. Persist idempotency and durable delivery intent with the accepted booking, reuse delivery with deduplication after commit, and include poll context and actor in booking history and webhooks. Apply data-model.md `Booking.pollId` and the Deadline and delivery work row's booking/action key and identifier payload (FR-010, FR-018).
- [X] T017 [US2] Implement attendee preview and idempotent confirm for proposed and custom times in `packages/features/meeting-polls/services/finalizePoll.ts`. Validate current organizer and reviewed revision under the exclusive poll lock and commit the accepted booking and result atomically using data-model.md `Poll.finalizedBookingId` and `Poll.state`. Link the owner booking and queue applicable participant notices with calendar attachments (FR-010–011).
- [X] T018 [US2] Implement deadline reminder and close or auto-finalize jobs in `packages/features/tasker/tasks/meetingPollDeadline.ts` and `packages/features/tasker/tasks/index.ts`, using `apps/web/app/api/tasks/cron/route.ts` and scheduling from `packages/features/meeting-polls/services/pollManagement.ts`. Apply the data-model.md Deadline and delivery work row's poll/deadline revision/action key and identifier payload. Recheck settings and feature switch under the mutation lock, handle stale revisions and retryable failures, implement reminder timing and deterministic ranking from spec.md and research.md, and notify owners on empty closure. Sheets close without a booking (FR-011, FR-017).
- [X] T019 [US2] Extend organizer contracts in `packages/trpc/server/routers/meetingPolls/organizer.ts` for manage/export/activity and booking preview/confirm. Add `packages/features/meeting-polls/components/PollManagementPanel.tsx`, mount it for owners and delegated guests in `apps/web/app/poll/[id]/page.tsx` and the organizer editor, and show finalized time and owner booking linkage in `apps/web/modules/bookings/views/bookings-view.tsx`. Add strings to `packages/i18n/locales/en/common.json` (FR-007, FR-010–011, FR-016, FR-018).
- [X] T020 [US2] Verify delegation, failure rollback, concurrent retry, downstream delivery, history and deadline outcomes from `specs/001-meeting-polls/quickstart.md` (SC-003).

## Phase 5 — US3 Claim and release a sign-up slot (P1)

**Goal** Reserve capacity with an immediate accepted booking and release it through normal cancellation.

**Independent test** Open a scheduled sheet over a busy owner slot, race two verified guests for the final place, replay the winner's claim and cancel after closure. Verify capacity, limits and regular confirmation and cancellation.

- [X] T021 [P] [US3] Add sheet capacity and participant limits to `packages/features/meeting-polls/components/PollEditor.tsx` and sheet counts, eligibility and verified viewer claim state to `packages/features/meeting-polls/services/pollProjection.ts`. Preserve privacy and apply the data-model.md definitions for `Poll.capacity` and `Poll.participantLimit` (FR-003, FR-012).
- [X] T022 [P] [US3] Implement verified claims, existing active result lookup and new generation idempotency in `packages/features/meeting-polls/services/claimSlot.ts`. Recheck window and both caps after the shared poll, exclusive participant and exclusive slot locks, and commit accepted booking, claim and delivery intent together. Apply data-model.md definitions for `Claim.participantId`, `Claim.proposedTimeId`, `Claim.bookingId` and `Claim.state` (FR-012, FR-018).
- [X] T023 [P] [US3] Integrate claim release at the ordinary cancellation commit boundary in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/meeting-polls/services/releaseClaim.ts`. Reuse cancellation policy, lock order and durable delivery, preserve capacity on failure, and emit guest actor history and poll-scoped cancellation webhooks. Apply data-model.md `Claim.state` and `Booking.pollId` (FR-012, FR-018).
- [X] T024 [US3] Enforce active occupancy constraints on slot edits, limit decreases and participant removal in `packages/features/meeting-polls/services/pollManagement.ts` and `packages/features/meeting-polls/services/pollParticipants.ts` (data-model.md state transitions).
- [X] T025 [US3] Wire typed claim/unclaim outcomes in `packages/trpc/server/routers/meetingPolls/public.ts`, add claim and unclaim controls in `packages/features/meeting-polls/components/PollResponseGrid.tsx`, and localize states in `packages/i18n/locales/en/common.json` (FR-012).
- [X] T026 [US3] Verify window boundaries, simultaneous last-place and per-person races, retries, injected booking/cancel failures and ordinary cancellation against PostgreSQL using `specs/001-meeting-polls/quickstart.md` (SC-004).

## Phase 6 — US4 Control participant visibility and discovery (P2)

**Goal** Apply organizer-selected privacy in direct, preview and embedded views and surface the latest eligible published poll on its source event card.

**Independent test** Inspect Hidden payloads as owner, participant and embedded visitor, then close the latest eligible publication and verify the next eligible poll appears on the source card.

- [X] T027 [P] [US4] Add publication eligibility and ranking in `packages/features/meeting-polls/services/pollDiscovery.ts`. Resolve eligibility in `apps/web/server/lib/[user]/getServerSideProps.ts` and display the sibling vote CTA in `apps/web/modules/users/views/users-public-view.tsx`, including the single-event redirect case. Apply data-model.md `Poll.publication` and `Poll.sourceEventTypeId` and keep general search unlisted (FR-015).
- [X] T028 [P] [US4] Add `apps/web/app/poll/[id]/embed/page.tsx` using WithEmbedSSR and the same server projection, time-zone controls and permissions as direct access. Implement partitioned browser proof and top-level proof fallback in `packages/features/meeting-polls/services/embedSession.ts` (FR-008–009, FR-015).
- [X] T029 [US4] Wire publication settings and organizer preview in `packages/features/meeting-polls/components/PollEditor.tsx` and `packages/trpc/server/routers/meetingPolls/organizer.ts`. Add localized labels to `packages/i18n/locales/en/common.json` and verify visibility changes, demotion, fallback publication, source deletion and all privacy payloads with `specs/001-meeting-polls/quickstart.md` (SC-005).

## Phase 7 — US5 Prefill answers from a calendar (P2)

**Goal** Suggest editable answers from a supported subscription feed or the participant's connected calendars.

**Independent test** Check a known busy interval with an approved feed, edit the suggestions, then try an invalid or disallowed feed and verify manual voting remains available.

- [X] T030 [P] [US5] Implement transient subscription lookup in `packages/features/meeting-polls/services/readCalendarFeed.ts`. Follow research.md destination policy and connection validation on every redirect, including policy-approved internal services and webcal normalization. Enforce the shared 10-second fetch-and-parse deadline and 5 MB decoded limit. Provide safe diagnostics and emit only the allowed outcome fields (FR-013–014, FR-019).
- [X] T031 [P] [US5] Implement participant-scoped connected calendar checks and editable Yes/No suggestion calculation in `packages/features/meeting-polls/services/calendarSuggestions.ts`. Reuse the parsing approach in `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` and reads in `packages/features/busyTimes/services/getBusyTimes.ts`. Cover recurrence, exceptions, time zones, transparency and half-open overlap within the proposed time range (FR-013–014).
- [X] T032 [US5] Add the independently gated calendar check contract in `packages/trpc/server/routers/meetingPolls/public.ts` and controls in `packages/features/meeting-polls/components/PollResponseGrid.tsx`. Localize diagnostics and subscription guidance in `packages/i18n/locales/en/common.json`, preserve existing answers on failure and persist only on explicit vote submission. Verify public and approved internal feeds, redirects, bounds, connected calendars and switch behavior using `specs/001-meeting-polls/quickstart.md`.

## Phase 8 — Polish and cross-cutting verification

- [X] T033 Wire aggregate reporting and structured outcomes in `packages/features/meeting-polls/services/pollMetrics.ts` and `packages/features/meeting-polls/services/pollManagement.ts`, `packages/features/meeting-polls/services/finalizePoll.ts`, `packages/features/meeting-polls/services/pollResponses.ts`, `packages/features/meeting-polls/services/claimSlot.ts` and `packages/features/meeting-polls/services/readCalendarFeed.ts`. Track all FR-019 measures and separately measure beta duplicate-poll prevalence for SC-002. Keep log fields limited to approved operational data.
- [ ] T034 Validate the end-to-end release scenarios in `specs/001-meeting-polls/quickstart.md`, including the usability and duplicate targets, 400 claims over two minutes at p95 under 300 ms with zero integrity violations, instance-wide disablement, quotas, lifecycle and audit. Run relevant feature checks, Biome on changed code and `yarn type-check:ci --force`. Record beta and v6.6 GA readiness against the dates in plan.md.

## Dependencies and execution order

Setup T001 → foundation T002–T006 → US1 → US2 → US3 → US4 → US5 → release verification. US2 requires US1's identity and poll management. US3 requires US1's identity and US2's booking persistence and delivery. US4 needs US1's projection and US2's live delegate access for privacy acceptance. US5 needs US1's vote grid and identity. Integrate in phase order where stories touch the same router, components or translations. Cross-cutting verification follows all five stories.

## Parallel examples

- Foundation can run T002 alongside T003–T005. T004 and T005 edit the same persistence files and run in order. T006 consumes the completed foundation.
- US1 can start T007, T008 and T009 together. Complete T010 and T011 before running T012 and T013 together, then localize and validate.
- US2 can start T015 and T016 together. Finalization uses T016, and deadline jobs use the finalization service. Integrate both through T019.
- US3 can start T021, T022 and T023 together after US2. T024 and T025 follow the core work.
- US4 can run T027 and T028 together after US3. T029 integrates controls and verifies the combined surfaces.
- US5 can run T030 and T031 together using their agreed transient adapter interface. T032 composes lookup and suggestion calculation.

## Implementation strategy

Deliver US1 first as the create/share/vote MVP, including recoverable guest identity and server-side visibility. Add delegate booking and deadline automation, then add sheet claims and cancellation. Follow with discovery and embeds, then calendar prefill and release validation. Keep review units small and dependency-ordered, with separate persistence, domain and web changes per the repository guide.


## Implementation decisions

- The admin settings page lives under the existing admin settings route group. The standalone feature settings use environment configuration and the existing instance feature flag controls.
- Personal email links carry their secret in a URL fragment and use a same-origin POST to redeem it. Browser grants are stored as HttpOnly cookies. Embeds can redeem a pasted link into a partitioned cookie or open the poll directly.
- Calendar and webhook delivery runs through durable booking tasks. The PostgreSQL and browser checks use disposable databases and provider doubles.
- Calendar verification uses controlled feed fixtures, a participant-scoped busy-time double, and the independent calendar switch in PostgreSQL. The browser check covers preserving an answer after a rejected feed. T034 still needs the representative studies, beta reporting data, deployed-endpoint load validation, and connected provider acceptance described in the quickstart.
