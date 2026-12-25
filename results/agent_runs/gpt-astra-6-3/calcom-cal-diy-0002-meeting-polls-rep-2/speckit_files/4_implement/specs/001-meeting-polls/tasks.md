---
description: "Meeting Polls implementation tasks"
---

# Tasks: Meeting Polls

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/polls.md) and [validation guide](quickstart.md).

Paths start at the repository root. [P] marks work that can run alongside the indicated peers once prerequisites pass. Use the contract for procedure inputs, errors and projection rules. Add each screen's translations to `packages/i18n/locales/en/common.json` during integration. Keep entry points isolated from public traffic until the release checks pass.

## Phase 1: Setup

Prepare the isolated environment and shared transport types.

- [X] T001 Prepare isolated PostgreSQL, mail, provider, webhook and cron fixtures following `specs/001-meeting-polls/quickstart.md` and `.env.example`. Keep secrets local.
- [X] T002 Define strict Zod UID, UTC instant, revision, viewer and safe error types in `packages/features/polls/contracts.ts` using `specs/001-meeting-polls/contracts/polls.md`.

## Phase 2: Foundational prerequisites

Complete before any story. Each model citation applies to every listed field. For prose fields, Poll.questions denotes versioned question snapshots, PollActivity.actorType and PollActivity.actorId represent actor type/id, affectedParticipant and changedFields follow the activity row, and Delivery.operation, Delivery.pollRevision and Delivery.recipient represent the operation or poll revision and recipient reference.

- [X] T003 Model Poll with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `Poll.uid`, `Poll.ownerId`, `Poll.sourceId`, `Poll.createdFromEvent`, `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.questions`, `Poll.pricedSource`, `Poll.mode`, `Poll.visibility`, `Poll.access`, `Poll.deadline`, `Poll.autoBook`, `Poll.publishedAt`, `Poll.capacity`, `Poll.personalLimit`, `Poll.state`, `Poll.revision`, `Poll.createdAt`, `Poll.updatedAt`, `Poll.closedAt`, `Poll.finalizedAt`, `Poll.groupBookingId`.
- [X] T004 Model PollTime with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `PollTime.pollId`, `PollTime.uid`, `PollTime.start`, `PollTime.end`.
- [X] T005 Model Participant with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `Participant.pollId`, `Participant.uid`, `Participant.email`, `Participant.normalizedEmail`, `Participant.name`, `Participant.userId`, `Participant.invitedAt`, `Participant.respondedAt`, `Participant.role`, `Participant.comment`, `Participant.privateResponses`, `Participant.ordinal`, `Participant.authVersion`.
- [X] T006 Model PollAccess with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `PollAccess.participantId`, `PollAccess.pollId`, `PollAccess.kind`, `PollAccess.digest`, `PollAccess.version`, `PollAccess.expiresAt`, `PollAccess.consumedAt`, `PollAccess.revokedAt`.
- [X] T007 Model Vote with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `Vote.pollId`, `Vote.participantId`, `Vote.timeId`, `Vote.choice`.
- [X] T008 Model Claim with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `Claim.pollId`, `Claim.participantId`, `Claim.timeId`, `Claim.generation`, `Claim.state`, `Claim.bookingId`.
- [X] T009 Model PollOperation with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `PollOperation.pollId`, `PollOperation.key`, `PollOperation.kind`, `PollOperation.requestDigest`, `PollOperation.target`, `PollOperation.snapshot`, `PollOperation.status`, `PollOperation.leaseUntil`, `PollOperation.bookingUid`, `PollOperation.providerRef`, `PollOperation.safeFailure`.
- [X] T010 Model PollActivity with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `PollActivity.pollId`, `PollActivity.at`, `PollActivity.actorType`, `PollActivity.actorId`, `PollActivity.affectedParticipant`, `PollActivity.action`, `PollActivity.changedFields`.
- [X] T011 Model Delivery with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `Delivery.operation`, `Delivery.pollRevision`, `Delivery.recipient`, `Delivery.kind`, `Delivery.dueAt`, `Delivery.status`, `Delivery.attempts`.
- [X] T012 Model PollSettings with its relations, constraints and access paths in `packages/prisma/schema.prisma` per `data-model.md` `PollSettings.singleton`, `PollSettings.maxOpen`, `PollSettings.maxParticipants`, `PollSettings.comparisonEnabled`.
- [X] T013 Add independent origin and protected answer storage to `packages/prisma/schema.prisma` per `data-model.md` `Booking.pollUid`. Persist sanitized outcome and organizer review samples independently of poll deletion.
- [X] T014 Generate and review `packages/prisma/migrations/20261224000100_meeting_polls/migration.sql` including composite references, partial uniqueness, checks, source deletion and cascades. Deploy locally and regenerate Prisma types.
- [X] T015 [P] Register default-on meeting-polls in `packages/features/flags/config.ts` and initialize fresh and upgraded instances in `packages/prisma/migrations/20261224000200_poll_defaults/migration.sql` preserving explicit disables.
- [X] T016 [P] Build selective reads, SQL totals, database clock and owner-before-poll locking in `packages/features/polls/PollRepository.ts`.
- [X] T017 [P] Implement redacted outcome writes, pseudonymous keys and anonymous comparison correlation in `packages/features/polls/metrics.ts`. Exclude bodies and secrets from tracing.
- [X] T018 Implement instance and comparison gates, current primary-store authority, revision checks, effective closure, quota checks and transactional activity in `packages/features/polls/Policy.ts`. Protect existing edits at lowered limits.
- [X] T019 Build allowlisted viewer projections for all modes, restricted prompt, results, own answers and viewer-local keys in `packages/features/polls/project.ts`. Separate manager data.
- [X] T020 Mount gated poll subrouters in `packages/trpc/server/routers/publicViewer/_router.tsx` and `packages/trpc/server/routers/loggedInViewer/_router.tsx`. Apply same-origin mutation checks, public and mail throttles, strict inputs and ErrorWithCode to TRPCError mapping.
- [X] T021 Implement transactional delivery enqueue and deduplicated retry dispatch in `packages/features/polls/DeliveryService.ts` and `packages/features/tasker/tasks/meetingPolls.ts`. Register the handler and recheck eligibility before sending.

## Phase 3: User Story 1 - Propose and share times (Priority: P1) 🎯 MVP

**Goal** Create and distribute an unlisted poll.

**Independent test** Save three choices including a busy time from a priced event. Scan the printed QR in a fresh browser and compare the embed.

### Tests

- [X] T022 [P] [US1] Cover list/create, publish and view permissions and defaults in `packages/features/polls/us1.contract.test.ts`.
- [X] T023 [P] [US1] Exercise duplicate intervals, source deletion, ownership and newest eligible publication fallback in `packages/features/polls/us1.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T024 [US1] Validate source control, snapshot details and questions, enforce model defaults, time rules and locked owner admission, record creation and support list/create in `packages/features/polls/CreationService.ts`.
- [X] T025 [US1] Expose owner list/create/publish in `packages/trpc/server/routers/loggedInViewer/polls.ts` and view plus visible-source discovery ordered by publication then UID in `packages/trpc/server/routers/publicViewer/polls.ts`.
- [X] T026 [US1] Wire Bookings navigation and gated owner list/editor in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and controlled event launch in `apps/web/modules/event-types/components/EventType.tsx`.
- [X] T027 [US1] Build the week picker, dashed private conflicts, copied fields, free warning, mode and sharing settings in `packages/features/polls/Editor.tsx`. Offer canonical link, printable qrcode and embed markup in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/Share.tsx`.
- [X] T028 [US1] Render owner, meeting, deadline, totals and zoned columns with offsets in `packages/features/polls/PollView.tsx`. Mount in `apps/web/app/poll/[pollUid]/page.tsx` and `apps/web/app/poll/[pollUid]/embed/page.tsx` with page gates, no indexing, referrers or shared caching.
- [X] T029 [US1] Integrate `packages/features/polls/PublishedPollLink.tsx` under public event cards with explicit owner publication, eligibility refresh and omission from directories and search.

## Phase 4: User Story 2 - Answer and return privately (Priority: P1)

**Goal** Collect private responses and restore the same row.

**Independent test** Invite two Hidden guests. Recover on a second device with case-varied email and inspect both page and embed payloads.

### Tests

- [X] T030 [P] [US2] Cover invite, recover, redeem, respond, restricted errors and all visibility DTOs in `packages/features/polls/us2.contract.test.ts`.
- [X] T031 [P] [US2] Exercise concurrent case variants, proof replay, invitation limits, stale deadlines and account binding in `packages/features/polls/us2.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T032 [US2] Implement digest-only proofs, atomic redemption, scoped Secure HttpOnly sessions, verified accounts and generic recovery in `packages/features/polls/IdentityService.ts`.
- [X] T033 [US2] Parse quoted CSV and newline invitations, deduplicate before quota checks, preserve reinvited rows and enqueue individual messages in `packages/features/polls/InvitationService.ts`.
- [X] T034 [US2] Generate fragment links at dispatch for invitations, recovery and first saves in `packages/emails/meetingPoll.ts` using the delivery worker.
- [X] T035 [US2] Implement locked respond with immutable identity, stable ordinals, required questions, nullable choices, comments, history and first-save session in `packages/features/polls/ResponseService.ts`.
- [X] T036 [US2] Expose invite/recover/redeem/respond in `packages/trpc/server/routers/publicViewer/polls.ts` with mailbox-only recovery for existing guest addresses and exact restricted guidance.
- [X] T037 [US2] Strip fragments before analytics, redeem via explicit POST and support top-level cookie fallback in `packages/features/polls/Access.tsx`. Add owner invitations, editable grid, own-row return and recovery to `packages/features/polls/PollView.tsx`.
- [X] T038 [US2] Clear stale views before fetching on local mutations, revision or role changes, focus and history restore in `packages/features/polls/usePollView.ts` with periodic checks.

## Phase 5: User Story 3 - Book the agreed meeting (Priority: P1)

**Goal** Confirm one owner-hosted group meeting.

**Independent test** Finalize a populated group and inspect Bookings, invitations and attachment. Race a tied deadline against manual confirmation and verify one result.

### Tests

- [X] T039 [P] [US3] Cover close, finalize, attendee defaults, pending status and replay conflicts in `packages/features/polls/us3.contract.test.ts`.
- [X] T040 [P] [US3] Exercise deadline ties, zero Yes, reminder deduplication, ambiguous provider outcomes and manual retry in `packages/features/polls/us3.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T041 [US3] Implement authorized digest-based replay, leases, reservation commits, external calls outside locks, reconciliation by booking key/provider reference and compensation in `packages/features/polls/OperationService.ts`. Freeze unsettled edits.
- [X] T042 [US3] Add a trusted snapshot adapter in `packages/features/bookings/lib/service/RegularBookingService.ts` resolving owner destination and conferencing through EventManager. Force accepted free scheduling over conflicts, preserve private answers and leave normal scheduling unchanged.
- [X] T043 [US3] Wire owner web attribution in `packages/features/booking-audit/pollOrigin.ts`, subscribed creation and cancellation payloads in `packages/features/webhooks/pollOrigin.ts` and standard confirmations with attachments via `packages/features/polls/DeliveryService.ts`. Exclude private data.
- [X] T044 [US3] Implement proposal/custom attendee selection, additions, exclusions, deduplication and locked manual or automatic finalization in `packages/features/polls/GroupService.ts`. Commit result, activity, metrics and delivery together. Restore effective state on definite failure.
- [X] T045 [US3] Implement authenticated indexed scans in `apps/web/app/api/cron/meeting-polls/route.ts` and register scheduling. Recheck gates, revisions and time, remind once, close due polls, snapshot Yes winner with earliest tie break, leave zero Yes for review and reconcile expired leases without new bookings.
- [X] T046 [US3] Expose close, finalize and authorized status polling in `packages/trpc/server/routers/publicViewer/polls.ts`. Add owner controls, failure retry and accepted result replacing voting in `packages/features/polls/PollView.tsx`, linking from `apps/web/components/booking/BookingListItem.tsx`.

## Phase 6: User Story 4 - Reserve a conference slot (Priority: P1)

**Goal** Reserve separate appointments within both limits.

**Independent test** Race two guests for the last place, then cancel and reclaim. Check exactly one booking per win and restored allowances.

### Tests

- [X] T047 [P] [US4] Cover claim/unclaim, manager authority, foreign references and Full responses in `packages/features/polls/us4.contract.test.ts`.
- [X] T048 [P] [US4] Exercise last-place and personal races, blocked availability, cancellation failures and reclaim generations in `packages/features/polls/us4.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T049 [US4] Implement locked pair and allowance reservations, verified or new participant admission, required answers, booking operations, metrics and remaining counts in `packages/features/polls/ClaimService.ts`. Handle manager actions and definite failures.
- [X] T050 [US4] Integrate normal unclaim and independent cancellation in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/polls/ClaimService.ts`. Keep holds until success, allow release after closure, attribute guest cancellation and log acting manager separately.
- [X] T051 [US4] Expose claim/unclaim in `packages/trpc/server/routers/publicViewer/polls.ts`. Enforce occupied edit guards in `packages/features/polls/Policy.ts` and close sheets without summaries or auto-booking in `apps/web/app/api/cron/meeting-polls/route.ts`.
- [X] T052 [US4] Add sheet limits in `packages/features/polls/Editor.tsx` and live remaining/total, Full, personal disabling, pending, receipt and release controls in `packages/features/polls/PollView.tsx`.

## Phase 7: User Story 5 - Delegate management (Priority: P2)

**Goal** Delegate the shared management panel.

**Independent test** Promote a guest, enter a phone vote, preview and export. Demote across two tabs and verify immediate denial with own edits retained.

### Tests

- [X] T053 [P] [US5] Cover manage, preview, update, editRow, removeRow, delegate, duplicate, export and owner-only delete in `packages/features/polls/us5.contract.test.ts`.
- [X] T054 [P] [US5] Exercise address revocation, occupied edits, demotion, duplicate resets and surviving bookings in `packages/features/polls/us5.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T055 [US5] Implement manager reads with live conflict title, interval and calendar, activity, failures and separate persona projection in `packages/features/polls/ManagementService.ts`.
- [X] T056 [US5] Implement revision-locked detail/time changes, mode freeze, row entry, corrections, collision-safe address reset, removal, delegation and transactional history in `packages/features/polls/ManagementService.ts`. Reuse claim guards and enqueue promotion mail with delegator, title and personal link.
- [X] T057 [US5] Add safe per-interval CSV, original-owner review drafts with model resets and past-time checks, and owner deletion preserving booking delivery in `packages/features/polls/ManagementService.ts`.
- [X] T058 [US5] Mount management commands in `packages/trpc/server/routers/publicViewer/polls.ts` with fresh authority per call. Integrate `packages/features/polls/ManagerPanel.tsx` into `packages/features/polls/PollView.tsx` with all manager actions, instant preview, helper badges and owner-only controls.

## Phase 8: User Story 6 - Compare a calendar (Priority: P2)

**Goal** Suggest editable calendar answers once.

**Independent test** Compare two proposals with one busy interval, override before saving and verify unreadable feeds preserve answers.

### Tests

- [X] T059 [P] [US6] Cover compare eligibility, both switches, safe errors and suggestion-only responses in `packages/features/polls/us6.contract.test.ts`.
- [X] T060 [P] [US6] Exercise six provider fixtures from quickstart, recurrence, adjacency, redirect policies, timeout, size and log redaction in `packages/features/polls/us6.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T061 [US6] Implement bounded HTTPS/webcal transport in `packages/lib/pollCalendar.ts` using `packages/lib/ssrfProtection.ts`. Pin validated addresses per hop with TLS hostname checks, exact operator exceptions, no credentials or cookies and contract redirect, time and cumulative byte budgets.
- [X] T062 [US6] Parse transient feeds with bounded ical.js expansion in `packages/lib/pollCalendar.ts`. Ignore cancelled and transparent events. Combine with own BusyTimesService alternative and strict overlap checks in `packages/features/polls/ComparisonService.ts`.
- [X] T063 [US6] Expose POST compare in `packages/trpc/server/routers/publicViewer/polls.ts` with sanitized host, status/category, timing and byte metrics. Link anonymous usage on save in `packages/features/polls/ResponseService.ts`.
- [X] T064 [US6] Integrate gated suggestions into `packages/features/polls/PollView.tsx` with explicit save, editable choices, safe failure guidance and no persistent subscription data.

## Phase 9: User Story 7 - Control the rollout (Priority: P2)

**Goal** Control access and measure rollout.

**Independent test** Set both limits to one, disable comparison and verify manual edits in embeds. Toggle polls and check overdue work and seeded weekly totals.

### Tests

- [X] T065 [P] [US7] Cover admin-only settings, updateSettings and report in `packages/features/polls/us7.contract.test.ts`.
- [X] T066 [P] [US7] Exercise fresh and upgrade defaults, explicit disable, lowered limits, preserved bookings and single overdue closure in `packages/features/polls/us7.integration-test.ts` against PostgreSQL.

### Implementation

- [X] T067 [US7] Implement settings writes and UTC weekly aggregates in `packages/features/polls/AdminService.ts` following plan.md Weekly measurement. Include sample sizes, missing denominators, reviewed duplicates separate from collisions and peak successful claims per minute.
- [X] T068 [US7] Expose settings/updateSettings/report through admin-only `packages/trpc/server/routers/loggedInViewer/polls.ts`. Add organizer duplicate sampling input in `packages/features/polls/ManagerPanel.tsx` with authorized recording via `packages/trpc/server/routers/publicViewer/polls.ts`.
- [X] T069 [US7] Wire Admin Features toggle and gated Admin Polls navigation, limits, comparison switch and report in `apps/web/app/(use-page-wrapper)/settings/admin/polls/page.tsx`. Keep admin recovery available while disabled.

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T070 [P] Automate quickstart browser journeys in `apps/web/playwright/meeting-polls.e2e.ts` including phone, repeated DST hour, restored pages, revoked helpers and zero unauthorized HTML/network data across modes, results and embeds.
- [X] T071 [P] Build and run `packages/features/polls/meeting-polls-load.integration-test.ts` with 400 families over 120 seconds and synchronized contention. Include pending waits and realistic provider timing, require p95 below 300 ms, no excess or duplicates and exact recovery.
- [X] T072 Run focused Vitest and Playwright, Biome and forced CI type checks from `specs/001-meeting-polls/quickstart.md`. Verify translations in `packages/i18n/locales/en/common.json` and rehearse disable, drain and re-enable.
- [X] T073 Record SC-001–006 evidence in `specs/001-meeting-polls/quickstart.md` including timed beta sharing, unaided cross-device edits, duplicate sampling, provider failures and booking reconciliation. Flag unmet targets before rollout.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → US5. US6 branches from US2. US7 integrates US4 and US6 after US5 supplies the review panel. All stories → Polish.

US3 establishes the operation and booking boundary reused by sheets. US5 extends both booking modes. Use seeded fixtures for independent story checks. Write the paired tests first, confirm expected failures, then implement in listed order and rerun before advancing. Serialize shared router, translation and view edits.

## Parallel Examples

- US1 — T022 and T023 can run together against isolated fixtures.
- US2 — T030 and T031 can run together against isolated fixtures.
- US3 — T039 and T040 can run together against isolated fixtures.
- US4 — T047 and T048 can run together against isolated fixtures.
- US5 — T053 and T054 can run together against isolated fixtures.
- US6 — T059 and T060 can run together against isolated fixtures.
- US7 — T065 and T066 can run together against isolated fixtures.

## Implementation Strategy

Demo US1 as the creation and sharing MVP in isolation. Add private voting, group booking and sheets for the complete P1 flow. Develop comparison alongside booking work, then integrate delegation and administration. Split reviews by layer below 500 changed lines and 10 code files. Follow repository approval boundaries for schema, multi-package work and full suites. Release only after database races and privacy checks pass.
