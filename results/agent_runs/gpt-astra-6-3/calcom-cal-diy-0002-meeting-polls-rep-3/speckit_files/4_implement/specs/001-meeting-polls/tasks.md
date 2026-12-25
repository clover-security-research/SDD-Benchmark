# Tasks: Meeting Polls

**Input** [Specification](spec.md), [plan](plan.md), [model](data-model.md), [research](research.md), [contract](contracts/polls.md) and [validation](quickstart.md).

## Format: `[ID] [P?] [Story] Description`

Paths start at the repository root. Run adjacent [P] tasks together after preceding dependencies. Each story ends with its independent acceptance check. Use the specification’s measurable trials as release gates.

## Path Conventions

Keep decisions in services, selected reads in repositories and ErrorWithCode translation in thin tRPC procedures. Localize each increment in `packages/i18n/locales/en/common.json` before its checkpoint.


## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Verify Node 22 and immutable Yarn install against quickstart.md and prepare isolated PostgreSQL, mail, provider and webhook fixtures using the configuration keys in `.env.example`.
- [X] T002 Define strict service context, actor, clock, transaction and safe result types matching contracts/polls.md in `packages/features/polls/types.ts`.

## Phase 2: Foundational (Blocking Prerequisites)

Complete the migration, access controls and transactional booking boundary before enabling either mode. Field names for prose-only model entries below denote their corresponding descriptions.

- [X] T003 Map relations, defaults and indexes per data-model.md for Poll.id, Poll.uid, Poll.ownerId, Poll.sourceId, Poll.createdFromEvent, Poll.createdAt, Poll.updatedAt, Poll.revision, Poll.title, Poll.description, Poll.durationMinutes, Poll.location, Poll.conference, Poll.questions, Poll.mode, Poll.visibility, Poll.access, Poll.published, Poll.autoBook, Poll.opensAt, Poll.deadline, Poll.capacity, Poll.participantLimit, Poll.status, Poll.winningBookingId, Poll.winningStart, Poll.winningEnd, Poll.finalizedAt, Poll.nextLabel, Proposal.id, Proposal.pollId, Proposal.start, Proposal.end in `packages/prisma/schema.prisma`.
- [X] T004 Map roster and proof lifecycle per data-model.md for Participant.id, Participant.pollId, Participant.normalizedEmail, Participant.name, Participant.userId, Participant.invitedAt, Participant.role, Participant.label, Participant.comment, Participant.answers, Participant.respondedAt, PollProof.id, PollProof.participantId, PollProof.digest, PollProof.purpose, PollProof.expiresAt, PollProof.revokedAt in `packages/prisma/schema.prisma`.
- [X] T005 Model scoped responses and booking links per data-model.md for Answer.pollId, Answer.participantId, Answer.proposalId, Answer.choice, Claim.id, Claim.pollId, Claim.participantId, Claim.proposalId, Claim.bookingId, Claim.createdAt, Claim.cancelledAt, Booking.metadata.pollUid, Booking.metadata.claimId in `packages/prisma/schema.prisma`.
- [X] T006 Model audit and configuration per data-model.md for PollActivity.pollId, PollActivity.at, PollActivity.actorType, PollActivity.actorId, PollActivity.displayName, PollActivity.subjectId, PollActivity.kind, PollActivity.changedColumnIds, PollSettings.id, PollSettings.openLimit, PollSettings.participantLimit, PollSettings.calendarChecks, PollSettings.approvedHosts, PollSettings.approvedAddresses, Feature.slug, Feature.enabled in `packages/prisma/schema.prisma`.
- [X] T007 Model durable retries per data-model.md for Operation.pollId, Operation.actorKey, Operation.requestId, Operation.fingerprint, Operation.resultReferences, Operation.state, Delivery.effectKey, Delivery.references, Delivery.dueAt, Delivery.leaseUntil, Delivery.attempts, Delivery.state, Delivery.receipt in `packages/prisma/schema.prisma`.
- [X] T008 Generate additive SQL with composite references, checks, partial indexes, history detachment, cascades and non-overwriting settings/flag seeds for fresh and upgraded databases, then deploy locally and regenerate Prisma from the migration in `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql`.
- [X] T009 [P] Register meeting-polls for Admin → Features and expose its global default in `packages/features/flags/config.ts`.
- [X] T010 [P] Implement scoped selects, batched roster, SQL totals, active counts, owner then poll locks and post-lock database wall time in `packages/features/polls/PollRepository.ts`.
- [X] T011 [P] Extract caller-transaction persistence preserving ordinary booking behavior and public inputs in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`.
- [X] T012 Enforce live global switch and settings, verified account or scoped proof, current role, revision, quotas, opening and cutoff under lock, including existing edits at quota and finalized immutability in `packages/features/polls/Policy.ts`.
- [X] T013 [P] Authorize before replay, reject fingerprint mismatch and commit result references, sanitized activity and deduplicated jobs with mutations in `packages/features/polls/Operations.ts`.
- [X] T014 [P] Implement strict Zod and output allowlists, origin checks, mail/calendar throttles, private cache and trace controls, request IDs, manager revisions and localized contract errors in `packages/trpc/server/routers/viewer/polls/middleware.ts`.
- [X] T015 [P] Reconcile ordinary cancellation under consistent lock order, releasing only the matched generation on success even outside polling or while disabled in `packages/features/bookings/lib/handleCancelBooking.ts`.
- [X] T016 Build server-authorized free accepted owner bookings from snapshots including detached sources, attendee answers and destination, bypassing blocks and approval internally with data-model.md Booking.idempotencyKey in `packages/features/polls/BookingService.ts`.
- [X] T017 Extract reusable post-commit conferencing and calendar provisioning before notifications, retaining ordinary flow in `packages/features/bookings/lib/service/RegularBookingService.ts`.
- [X] T018 Lease due jobs in batches, reconcile uncertain receipts before backoff retries, deduplicate per booking/event/channel/recipient, alert on exhaustion and preserve committed booking work across deletion or disablement in `packages/features/polls/Delivery.ts`.
- [X] T019 Attribute accepted bookings to owner/web and unclaims to guest with persistent poll origin in `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`.
- [X] T020 Propagate pollUid from booking metadata through created and cancelled webhooks including cancellation mapping in `packages/features/bookings/lib/handleCancelBooking.ts` and extend payload construction in `packages/features/bookings/lib/getWebhookPayloadForBooking.ts`.
- [X] T021 Mount viewer.polls from `packages/trpc/server/routers/viewer/polls/_router.ts` with gated public, authenticated and admin boundaries in `packages/trpc/server/routers/viewer/_router.tsx`.

## Phase 3: User Story 1 - Agree on a group meeting (P1) 🎯 MVP

**Goal** Share proposals, collect verified revisions and book once. **Independent test** Share three times from a paid event including a blocked slot, collect three votes, revise across browsers with changed email case and inspect one accepted invitation with Yes/Maybe attendees. Repeat with tied automatic votes.

- [X] T022 [P] [US1] Implement owner list, personal event snapshot and creation under owner quota with model defaults, editable questions, interval uniqueness, IANA gap/fold validation and automation eligibility in `packages/features/polls/Authoring.ts`.
- [X] T023 [P] [US1] Normalize addresses, associate verified accounts, issue and rotate hashed proofs, redeem into secure scoped cookies or ephemeral embed sessions and recover uniformly in `packages/features/polls/Identity.ts`.
- [X] T024 [P] [US1] Build uncached Everyone, Hidden and Anonymous guest projections with separate own data, effective state and stable labels, excluding all private fields per contract in `packages/features/polls/Projection.ts`.
- [X] T025 [P] [US1] Render localized invite, recovery, first-save, reminder, fallback and result messages with dispatch-time personal links and selected-attendee ICS in `packages/emails/templates/PollMail.tsx`.
- [X] T026 [US1] Parse multiline/CSV invites with invalid line reports and optional message, enforce distinct bulk caps, merge unanswered rows and validate own edits, invitation, private answers and first-save mail atomically in `packages/features/polls/Responses.ts`.
- [X] T027 [US1] Review proposal or alternative attendees with editable defaults, validate every selected answer and atomically commit one winner, booking, activity and delivery jobs with manual retry on failure in `packages/features/polls/Finalize.ts`.
- [X] T028 [US1] Schedule revision-keyed reminders, manual close and catch-up cutoff decisions per model, including deterministic ranking, zero Yes or missing answers alerts and manual fallback in `packages/features/polls/Deadlines.ts`.
- [X] T029 [US1] Wire authenticated minute sweep for reminders, deadlines and deliveries, gating poll work separately from committed effects in `apps/web/app/api/cron/meeting-polls/route.ts`.
- [X] T030 [US1] Expose list, create, fromEvent, view, redeem, recover, invite, respond, close and finalize per contract with conflict refresh results in `packages/trpc/server/routers/viewer/polls/_router.ts`.
- [X] T031 [US1] Add authenticated Bookings → Polls navigation, owner list and linked booking results plus personal event launch from `apps/web/modules/event-types/components/EventTypeDescription.tsx` into the editor in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`.
- [X] T032 [P] [US1] Build weekly availability picker with dashed selectable conflicts, zone-preserving times, guided proposal counts, editable snapshots, free warning, group rules, sharing, printable qrcode and invitation feedback in `apps/web/modules/polls/Editor.tsx`.
- [X] T033 [P] [US1] Build mobile sticky roster, zone switcher, visibility and invitation disclosures, choices, comments, questions, immediate fragment stripping and POST exchange, recovery, recognized editing and exact invited-only error in `apps/web/modules/polls/Matrix.tsx`.
- [X] T034 [P] [US1] Add owner close, Book this time and Book another time review, attendee edits, failure retry, finalized time and Bookings link in `apps/web/modules/polls/Decision.tsx`.
- [X] T035 [US1] Compose gated uncached noindex/no-referrer public page with owner controls, refresh conflicts and show effective closure without waiting for cron in `apps/web/app/(booking-page-wrapper)/poll/[pollUid]/page.tsx`.
- [X] T036 [US1] Add group editor, email, decision, error and response translations including If need be in `packages/i18n/locales/en/common.json`.

## Phase 4: User Story 2 - Reserve a place (P1)

**Goal** Confirm appointments immediately. **Independent test** Race two families for one blocked place and one family for two slots. Verify limits, one receipt per success, opening and cutoff, failed cancellation retaining capacity and successful unclaim enabling reclaim.

- [X] T037 [P] [US2] Validate sheet schedule and limits against commitments, protect occupied rows and times and prohibit group decisions or automatic booking in `packages/features/polls/SheetRules.ts`.
- [X] T038 [P] [US2] Render remaining places, Full, limit-disabled actions, own confirmed bookings, cancellation and retry states using contract result types in `apps/web/modules/polls/Sheet.tsx`.
- [X] T039 [US2] Recheck identity, invitations, questions, timing and both counts under lock without unrelated revision conflicts, atomically book fresh claims and route exact unclaims through ordinary cancellation with authorized replay in `packages/features/polls/Claims.ts`.
- [X] T040 [US2] Expose claim and unclaim with scoped summaries and refusal reasons, extend create/view and `packages/features/polls/Deadlines.ts` for close-only sheets in `packages/trpc/server/routers/viewer/polls/_router.ts`.
- [X] T041 [US2] Add sheet mode, opening and limits, integrate Sheet in `apps/web/modules/polls/Matrix.tsx` and localize in `packages/i18n/locales/en/common.json` alongside editor controls in `apps/web/modules/polls/Editor.tsx`.

## Phase 5: User Story 3 - Delegate privately (P2)

**Goal** Manage securely without accounts. **Independent test** Promote a secretary on a Hidden poll with two guests, correct, preview, export and finalize, deny deletion and reject stale requests after demotion. Inspect guest HTML, network and embed messages across all visibility modes.

- [X] T042 [P] [US3] Implement live helper authorization across existing actions, guarded updates, phone entries without session inheritance, corrections, removal with revocation, role changes, promotion mail and named activity in `packages/features/polls/Management.ts`.
- [X] T043 [P] [US3] Generate manager-only CSV per contract with quoting and formula neutralization for votes and claims in `packages/features/polls/Export.ts`.
- [X] T044 [P] [US3] Load current owner event names, intervals and calendar names separately for authorized managers in `packages/features/polls/Conflicts.ts`.
- [X] T045 [US3] Duplicate for review under original owner quota with contract resets and implement owner-only deletion preserving bookings in `packages/features/polls/Lifecycle.ts`.
- [X] T046 [US3] Bind manage, update, duplicate, correct, remove, setRole, export and delete, authorize fresh guest preview and manager sync retry in `packages/trpc/server/routers/viewer/polls/_router.ts`.
- [X] T047 [P] [US3] Integrate badges, roster controls, poll edits, activity, conflicts, export, lifecycle actions, sync retry and instant preview on the shared page, clearing privileged state on identity or role changes in `apps/web/modules/polls/Management.tsx`.
- [X] T048 [P] [US3] Reuse guest projection and matrix via WithEmbedSSR with isolated proof fallback, no secret messaging and identical privacy headers in `apps/web/app/(booking-page-wrapper)/poll/[pollUid]/embed/page.tsx`.
- [X] T049 [US3] Localize management, promotion and embed states in `packages/i18n/locales/en/common.json`.

## Phase 6: User Story 4 - Check availability (P2)

**Goal** Suggest editable group votes privately. **Independent test** Compare two slots with only the first busy using an approved internal feed. Expect No then Yes without saving. Check a login page preserves the draft and suppresses preview.

- [X] T050 [P] [US4] Implement webcal normalization, per-hop HTTPS and pinned DNS/TLS checks using ssrfProtection.ts, exact approved host/range exceptions, absolute denials, three redirects, shared ten-second deadline and 5 MB streamed/decoded caps with no persistence or URL logging in `packages/lib/pollCalendarFetch.ts`.
- [X] T051 [P] [US4] Bound ical.js expansion to proposals in a terminable worker handling zones, all-day recurrence, exceptions, transparent/cancelled events and strict overlap in `packages/lib/pollCalendarWorker.ts`.
- [X] T052 [US4] Enforce live group/check access, share fetch deadline with parsing, support own connected getBusyCalendarTimes and return only suggestions or sanitized inert safe previews per contract in `packages/features/polls/Compare.ts`.
- [X] T053 [US4] Bind rate-limited compare with sensitive tracing disabled and ephemeral inputs in `packages/trpc/server/routers/viewer/polls/_router.ts`.
- [X] T054 [US4] Add all six provider instructions, own-calendar selection, editable draft-only suggestions and exact localized failure in `packages/i18n/locales/en/common.json`, mounting the control in `apps/web/modules/polls/Matrix.tsx` via the component in `apps/web/modules/polls/Compare.tsx`.

## Phase 7: User Story 5 - Publish and administer polls (P3)

**Goal** Control discovery and instance usage. **Independent test** Publish two source polls, close the newer and verify fallback. Disable globally and verify direct access and automation stop while ordinary bookings remain manageable.

- [X] T055 [P] [US5] Select newest eligible explicitly published source poll by createdAt then id with effective time and global checks, excluding directory and sitemap exposure in `packages/features/polls/Discovery.ts`.
- [X] T056 [P] [US5] Validate admin singleton updates including internal host/address pairs, keeping Graz unconfigured pending approval in `packages/features/polls/Settings.ts`.
- [X] T057 [P] [US5] Instrument creation, finalization, claims and comparison per FR-19 with sanitized host/status/bytes/latency, poll-scoped draft correlation and distinct prevented collisions versus consented duplicate samples in `packages/features/polls/Metrics.ts`.
- [X] T058 [US5] Aggregate weekly UTC creation counts, event share, median finalization delay, respondent check fraction, duplicate incidence and peak minute claims per plan in `packages/features/polls/Report.ts`.
- [X] T059 [US5] Bind admin-only settings, updateSettings and report and enforce publication eligibility on manager changes in `packages/trpc/server/routers/viewer/polls/_router.ts`.
- [X] T060 [P] [US5] Render localized Vote on a time → on source cards and refresh at mutations and time boundaries, adding opt-in in `apps/web/modules/polls/Editor.tsx` and consuming discovery results in `apps/web/modules/users/views/users-public-view.tsx`.
- [X] T061 [P] [US5] Add Admin → Polls navigation and page-level admin gate with live limits, calendar controls, approval rules and aggregate report in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx`.
- [X] T062 [US5] Localize publication, settings and metrics labels and errors in `packages/i18n/locales/en/common.json`.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T063 [P] Verify SC-02/04/05 with Vitest and real PostgreSQL races, rollback, replay, deadline, privacy, quota and lifecycle cases from quickstart.md scenarios 1–6 in `packages/features/polls/acceptance.test.ts`.
- [X] T064 [P] Exercise quickstart.md journeys 1–6 across browsers including embed isolation, delivery counts, safe calendar failures and disabled routes in `apps/web/playwright/meeting-polls.e2e.ts`.
- [X] T065 [P] Measure SC-03 per quickstart.md scenario 7 including refusals, errors, synchronized contention, p95 and booking reconciliation in `apps/web/playwright/meeting-polls-load.ts`.
- [X] T066 Run focused checks, Biome and forced CI type check, record outcomes against SC-01–06 including seeded report comparison, timed cohorts and duplicate sampling, and document minute scheduling, disablement and overdue recovery for beta and v6.6 in `specs/001-meeting-polls/quickstart.md`.

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 ─┐
                       └→ US4 ───────┴→ US5 → Polish
```

US3 covers both votes and claims. US4 needs only group drafts and shared settings. US5 integrates all four stories for reporting. Serialize edits to the viewer router, matrix and translation catalog when branches overlap. Within each phase follow ID order except for independent batches below.

## Parallel examples by user story

| Story | Start together | Join before |
|---|---|---|
| US1 | T022–T025 authoring, identity, projection and mail | T026 responses |
| US2 | T037 rules and T038 sheet UI | T039–T041 reservation integration |
| US3 | T042–T044 management, export and conflicts | T045–T046 lifecycle and router |
| US4 | T050 transport and T051 parser | T052 comparison |
| US5 | T055–T057 discovery, settings and instrumentation | T058–T059 report and router |

## Implementation Strategy

Deliver T001–T036 as the group MVP. Run quickstart.md scenarios 1–2 before adding reservations. Follow each subsequent increment with its independent check and rerun prior journeys. Split schema, services and views into reviewable changes. Keep incomplete surfaces gated. Run T063–T065 on separate fixtures and complete T066 before rollout.
