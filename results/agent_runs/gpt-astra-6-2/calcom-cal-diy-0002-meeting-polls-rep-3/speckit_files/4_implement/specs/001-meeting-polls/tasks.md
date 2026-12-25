---
description: "Implementation tasks for Meeting Polls"
---

# Tasks: Meeting Polls

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [web contracts](contracts/web.md) and [quickstart](quickstart.md).

Paths are repository-relative. IDs specify execution order within each phase. Tasks marked [P] can run together within the groups listed below. For each UI task, add its English strings to `packages/i18n/locales/en/common.json` when integrating the slice. Write the indicated acceptance checks first and confirm they detect the missing behavior.

## Phase 1: Setup

Reuse installed dependencies. Before application edits, follow the schema and cross-package review requirements in the plan.

- [X] T001 Prepare reusable PostgreSQL, clock, mailbox, calendar, webhook and failure-injection fixtures in `packages/features/meeting-polls/testing/fixtures.ts` for the scenarios in `specs/001-meeting-polls/quickstart.md`.

## Phase 2: Foundation

Complete shared persistence, transaction and policy boundaries before integrating story endpoints.

- [X] T002 Define poll, option and voter records, relations and defaults in `packages/prisma/schema.prisma` per [data-model.md](data-model.md) (`Poll.Internal ID`, `Poll.public UID`, `Poll.owner FK`, `Poll.source event type FK`, `Poll.creation/update times`, `Poll.revision`, `Poll.title`, `Poll.description`, `Poll.duration`, `Poll.location/conferencing configuration`, `Poll.booking-field snapshot`, `Poll.source-priced notice`, `Poll.mode`, `Poll.visibility`, `Poll.access`, `Poll.card publication`, `Poll.status`, `Poll.opening`, `Poll.deadline`, `Poll.auto-finalize`, `Poll.capacity`, `Poll.participant claim limit`, `Poll.final booking FK`, `Poll.selected interval`, `Poll.finalization time`). per [data-model.md](data-model.md) (`Proposed time.ID`, `Proposed time.poll FK`, `Proposed time.start`, `Proposed time.end`). per [data-model.md](data-model.md) (`Participant.ID`, `Participant.poll FK`, `Participant.display name`, `Participant.email`, `Participant.comparison key`, `Participant.account FK`, `Participant.invitation state`, `Participant.role`, `Participant.comment`, `Participant.ordinal`, `Participant.timestamps`). per [data-model.md](data-model.md) (`Answer.participant/time key`, `Answer.YES/MAYBE/NO`, `Answer.update time`, `Answer.question responses`).
- [X] T003 Model scoped credentials, policy, invitations and append-only attribution in `packages/prisma/schema.prisma` per [data-model.md](data-model.md) (`Participant credential.Poll`, `Participant credential.participant FKs`, `Participant credential.purpose`, `Participant credential.token digest`, `Participant credential.issued/expiry/revocation times`, `Participant credential.redemption time`). per [data-model.md](data-model.md) (`Instance policy.Singleton`, `Instance policy.open-poll and participant caps`, `Instance policy.calendar-check boolean`, `Instance policy.internal calendar origins/address policy`, `Instance policy.Global Feature row`). per [data-model.md](data-model.md) (`Invitation draft.Poll`, `Invitation draft.name`, `Invitation draft.email`, `Invitation draft.normalized key`). per [data-model.md](data-model.md) (`Poll activity.Poll`, `Poll activity.time`, `Poll activity.actor kind`, `Poll activity.actor user/participant reference`, `Poll activity.historical display attribution`, `Poll activity.action`, `Poll activity.subject`, `Poll activity.revision`).
- [X] T004 Model claim history, booking linkage and durable receipts in `packages/prisma/schema.prisma` per [data-model.md](data-model.md) (`Claim.Poll`, `Claim.proposed time`, `Claim.participant`, `Claim.generation`, `Claim.booking FK`, `Claim.lifecycle`, `Claim.timestamps`). per [data-model.md](data-model.md) (`Booking operation and delivery.Poll UID`, `Booking operation and delivery.command ID`, `Booking operation and delivery.actor scope`, `Booking operation and delivery.request fingerprint`, `Booking operation and delivery.kind`, `Booking operation and delivery.result booking UID`, `Booking operation and delivery.outcome`, `Booking operation and delivery.timestamps`, `Booking operation and delivery.metadata`, `Booking operation and delivery.operation reference`, `Booking operation and delivery.operation`, `Booking operation and delivery.destination identity`, `Booking operation and delivery.state`, `Booking operation and delivery.delivery key`, `Booking operation and delivery.retry scheduling`, `Booking operation and delivery.provider reference`).
- [X] T005 Apply an additive migration in `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql` with the model’s checks, composite foreign keys, partial uniqueness, indexes and deletion behavior. Seed the default-on flag on install and upgrade while preserving admin overrides. Generate Prisma client and verify migration against fresh and existing data.
- [X] T006 [P] Implement select-only persistence and transaction helpers in `packages/features/meeting-polls/repositories/PollRepository.ts` and `packages/features/meeting-polls/services/PollAdmission.ts`. Use canonical lock order, database wall time, live feature/role checks, bounded retries, revisions and atomic owner/participant quota admission including invites. Allow existing-row updates above lowered caps.
- [X] T007 [P] Register the switch in `packages/features/flags/config.ts` and expose the admin policy editor at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` with navigation from admin settings. Guard page and mutations in `packages/trpc/server/routers/meeting-polls/admin.ts`, including calendar checks and explicitly approved internal origins.
- [X] T008 Wire the web router via `packages/trpc/server/routers/_app.ts` and `packages/trpc/server/routers/meeting-polls/router.ts` with Zod input, poll-scoped child lookup, live capabilities, origin-protected mutations, stable domain-error mapping and private no-store responses. Apply the instance policy to each page, procedure, navigation entry and worker as introduced.

## Phase 3: US1 — Agree on a time and book it (P1, MVP)

**Goal** — Share proposals, recover votes and book once. **Independent test** — Start from a priced event type, share three times, collect two answer sets, recover one by mailbox on another device and finalize. Inspect attendees, booking and invitations.

- [X] T009 [P] [US1] Cover creation, read/save/recovery, owner listing, close and finalize contracts plus deadline races, source deletion, lost receipts and ordinary booking regressions in `packages/features/meeting-polls/group.integration-test.ts`.
- [X] T010 [P] [US1] Cover the timed editor, QR, verified cross-device edit and finalization journey in `apps/web/playwright/meeting-polls-group.e2e.ts`.
- [X] T011 [US1] Implement create/list/edit/close in `packages/features/meeting-polls/services/PollService.ts` and expose owner and management procedures in `packages/trpc/server/routers/meeting-polls/group.ts`. Snapshot owned individual event details/questions, enforce defaults, quotas, nonempty offers, valid intervals, revisions and lifecycle. Keep snapshots bookable after source deletion.
- [X] T012 [US1] Implement identify/recover/redeem in `packages/features/meeting-polls/services/ParticipantIdentity.ts` and `packages/trpc/server/routers/meeting-polls/identity.ts`. Use verified account email, scoped personal links, expiring rate-limited mailbox challenges, pending-save revalidation and secure 180-day cookies. Clean token URLs, suppress referrers/logging, and verify new email before rebinding.
- [X] T013 [US1] Implement save/read in `packages/features/meeting-polls/services/VoteService.ts`, `packages/features/meeting-polls/services/PollProjection.ts` and `packages/trpc/server/routers/meeting-polls/voting.ts`. Admit first votes, reuse verified rows, allocate stable ordinals, store validated answers/comments/question responses and activity, send personal link once and enforce invitation/deadline rules. Project only viewer-authorized fields for every mode.
- [X] T014 [US1] Add owner list and editor at `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx` and `apps/web/modules/meeting-polls/PollEditor.tsx`. Wire Bookings and event-type menu entry points, source inheritance, free notice, week availability, dashed exceptions, settings, share link and printable QR.
- [X] T015 [US1] Build responsive voting at `apps/web/app/poll/[pollUid]/page.tsx` and `apps/web/modules/meeting-polls/PollGrid.tsx` with owner avatar/name, browser zone and switcher, localized answers, comments, questions, recovery, edit-my-answers, closed/finalized states and identity-aware cache invalidation.
- [X] T016 [US1] Factor the trusted snapshot-based persistence and post-commit seams in `packages/features/bookings/lib/service/RegularBookingService.ts` and scope `packages/prisma/extensions/booking-idempotency-key.ts` to persisted poll operations. Preserve ordinary bookings and use server-authorized owner, interval, free/accepted policy, questions, destination and conferencing.
- [X] T017 [US1] Implement replay-safe finalization in `packages/features/meeting-polls/services/FinalizePoll.ts` and expose polls.finalize in `packages/trpc/server/routers/meeting-polls/group.ts`. Atomically commit accepted booking, edited attendees, poll state, actor activity, command fingerprint and dispatch records. Replays return the committed result and mismatched payloads conflict.
- [X] T018 [US1] Connect post-commit delivery through `packages/features/meeting-polls/services/PollDelivery.ts` and `packages/features/tasker/tasker.ts` to calendar, conference, confirmation and finalized-time ICS delivery. Use stable provider keys, reconcile ambiguous results, preserve pending delivery after deletion/disable, and propagate owner actor, web origin and metadata.pollUid through booking history and created webhooks.
- [X] T019 [US1] Add deadline/reminder scheduling and reconciliation in `packages/features/meeting-polls/services/PollDeadline.ts` using Tasker revision checks and durable receipts. Reschedule on edits, suspend on disable, recheck overdue work on re-enable, notify owner per spec and close sheets. Route group auto-finalization through the shared transaction using saved responses, most Yes then earliest start, including zero votes. Respect manual close and allow manual booking after expiry.
- [X] T020 [US1] Implement manager choice/confirmation in `apps/web/modules/meeting-polls/FinalizePoll.tsx`. Preselect Yes/If need be, start alternates empty, collect missing required responses, allow attendee edits and link finalized time to booking from `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`.

## Phase 4: US2 — Claim a conference appointment (P1)

**Goal** — Reserve and release an individual booking on a capacity-limited sheet. **Independent test** — Race two verified families at opening for one blocked-time place, retry the winner, release and reclaim. Check one active booking, correct receipts and Full for the losing request.

- [X] T021 [P] [US2] Exercise claim/unclaim contracts on separate PostgreSQL connections in `packages/features/meeting-polls/sheet.integration-test.ts`, including per-person races, opening/deadline, replay after release, ordinary cancellation, both failure rollbacks and removal retries.
- [X] T022 [P] [US2] Build the 400-family/120-second claim exercise in `packages/features/meeting-polls/testing/meeting-polls-load.ts` with opening bursts and retries. Measure confirmed/refused latency, peak committed claims/minute and both occupancy maxima.
- [X] T023 [US2] Implement transactional claim in `packages/features/meeting-polls/services/ClaimService.ts` and `packages/trpc/server/routers/meeting-polls/sheet.ts` using preverified identity, both admission limits, generation-specific operation keys, individual accepted booking, owner audit and dispatch. Return confirmed booking or typed refusal with fresh capacity.
- [X] T024 [US2] Integrate release in `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/features/meeting-polls/services/ClaimService.ts` and `packages/trpc/server/routers/meeting-polls/sheet.ts`. Commit normal cancellation and release together, retain claims on failure, allow post-close unclaim, record participant guest actor and cancellation webhook metadata.pollUid. Resume slot/row removal only after all affected bookings cancel.
- [X] T025 [US2] Add sheet configuration and claim controls to `apps/web/modules/meeting-polls/PollEditor.tsx` and `apps/web/modules/meeting-polls/PollGrid.tsx`. Validate opening/deadline, sheet ranges and edits against live bookings, show opening instant, limits, remaining places/Full, verification, booking receipt and release.

## Phase 5: US3 — Delegate an interview poll privately (P2)

**Goal** — Manage invite-only polls from a personal link and enforce visibility on each request. **Independent test** — Invite two candidates and a secretary, promote then demote on another device. Inspect participant payloads, manager overlaps and activity. Use the same projection fixtures for the embed when US5 lands.

- [X] T026 [P] [US3] Cover invitation, role, management, export, duplicate and delete contracts, raw payload privacy, cache separation and immediate demotion across devices in `packages/features/meeting-polls/privacy.integration-test.ts`.
- [X] T027 [P] [US3] Cover the unaided secretary and candidate journeys, manager preview and outside-invite refusal in `apps/web/playwright/meeting-polls-delegation.e2e.ts`.
- [X] T028 [US3] Implement invite/editRow/removeRow/setRole in `packages/features/meeting-polls/services/ParticipantManagement.ts` and `packages/trpc/server/routers/meeting-polls/management.ts`. Parse CSV/newline contacts and message, deduplicate against existing rows, dispatch personal invitations, support phoned-in votes, append attributed activity, cancel claims before removal and notify promoted delegates with manager name and poll. Authorize each operation against live role.
- [X] T029 [US3] Implement manage, export, duplicate and owner-confirmed delete in `packages/features/meeting-polls/services/PollManagement.ts` and `packages/trpc/server/routers/meeting-polls/management.ts`. Select manager-only overlap and activity data, escape CSV/formulas, duplicate settings/times with optional contact drafts, require new schedule confirmation, and preserve bookings on owner deletion.
- [X] T030 [US3] Build `apps/web/modules/meeting-polls/ManagerPanel.tsx` into `apps/web/app/poll/[pollUid]/page.tsx` for accountless delegates and owners. Include invite, row corrections, role badges, activity, private overlap details, immediate participant preview, finalize/close, CSV, duplicate and owner deletion. Reuse server projections for Everyone, Hidden and Anonymous and purge stale manager data on role transitions.

## Phase 6: US4 — Compare proposed times with my calendar (P2)

**Goal** — Privately suggest editable votes. **Independent test** — Compare a feed with one overlap, edit a suggestion, inspect votes before and after save, then try a login page and vote manually.

- [X] T031 [P] [US4] Cover six providers, webcal, approved redirects/internal hosts, blocked destinations, shared time/size limits and redacted login-page diagnostics using controlled fixtures in `packages/features/meeting-polls/calendar.test.ts`.
- [X] T032 [P] [US4] Cover polls.checkCalendar response privacy, connected-calendar ownership, feature policy and suggestions changing votes only on save in `packages/features/meeting-polls/calendar.integration-test.ts`.
- [X] T033 [US4] Implement one-shot subscription reading in `packages/features/meeting-polls/services/CalendarFeed.ts` per contracts/web.md: secure webcal, per-hop origin/DNS/peer checks, approved internal origins, address pinning with TLS validation, bounded redirects and shared 10-second/5-MB decoded stream and parse budget. Suppress URL/content logging and storage.
- [X] T034 [US4] Implement `packages/features/meeting-polls/services/CalendarSuggestions.ts` and `packages/trpc/server/routers/meeting-polls/calendar.ts` using installed ical.js and owner-scoped connected busy times. Bound recurrence to proposals, handle exceptions, zones, all-day, cancelled/transparent entries and half-open overlaps. Return only suggestions or eligible redacted diagnostic text under the contract limits.
- [X] T035 [US4] Integrate `apps/web/modules/meeting-polls/CalendarCheck.tsx` into `apps/web/modules/meeting-polls/PollGrid.tsx` with requester-only suggestions, explicit save, inert diagnostic text, retry and uninterrupted manual voting.

## Phase 7: US5 — Find a shared club poll (P3)

**Goal** — Discover an explicitly published poll and vote through the existing embed. **Independent test** — Publish two eligible polls, close each newest in turn and observe fallback then disappearance. Compare votes, deadlines and privacy in standalone and embedded sessions.

- [X] T036 [P] [US5] Cover card eligibility, stable tie break, fallback, expiry and feature suspension in `packages/features/meeting-polls/discovery.integration-test.ts`.
- [X] T037 [P] [US5] Cover embed read/write parity, raw privacy payloads, role changes, blocked iframe storage and identity exchange in `apps/web/playwright/meeting-polls-embed.e2e.ts`.
- [X] T038 [US5] Wire explicit publication in `apps/web/modules/meeting-polls/PollEditor.tsx` and the public event-type card via `packages/features/meeting-polls/services/PollDiscovery.ts` and `apps/web/modules/meeting-polls/PollCardLink.tsx`. Query live eligible source polls ordered by creation then UID, hide when none qualify, and show the specified translated call to action.
- [X] T039 [US5] Connect poll calLinks in `packages/embeds/embed-core/src/embed.ts` to `apps/web/app/poll/[pollUid]/embed/page.tsx`. Reuse standalone projection, controls, auth and lifecycle. Implement top-level verification and a scoped short-lived return exchange for the originating iframe when storage is blocked.

## Phase 8: Polish and cross-cutting concerns

Validate the combined release against SC-001–006.

- [X] T040 Instrument create/finalize/claim/calendar outcomes in `packages/features/meeting-polls/services/PollMetrics.ts` and their service entry points. Record low-cardinality outcomes and elapsed time, restrict calendar diagnostics to permitted fields and reconcile ephemeral pre-save calendar checks to participating rows.
- [X] T041 Implement the weekly creation, source share, median finalization interval, calendar-check share and peak claims/minute report in `packages/features/meeting-polls/reporting/weekly.ts`. Include the sampled organizer-confirmed duplicate-poll rate including different-address duplicates and verify against known fixture counts.
- [X] T042 Run the focused unit, database, browser, Biome and type checks and the timed load fixture per `specs/001-meeting-polls/quickstart.md`. Record actual sample size, p95 versus 300 ms, occupancy, receipt counts, privacy results and install/upgrade/suspension behavior. Track partner walkthrough timing and duplicate sampling separately when beta evidence is available.

## Dependencies and execution order

Setup → Foundation → US1. US2 reuses US1 identity, booking and delivery. US3 builds on US1 management and integrates US2 cancellation for claim-bearing rows. US4 builds on the US1 grid and save contract. US5 reuses US1 voting and integrates the US2–US4 surfaces for embed parity. Polish follows integration. Seed poll, voter and booking fixtures directly for independent story checks.

## Parallel execution examples

After setup, T006 and T007 can proceed together once the migration is ready. At the start of each story, the following pairs have separate files and fixtures supplied by T001.

| Story | Parallel tasks |
|---|---|
| US1 | T009 and T010 |
| US2 | T021 and T022 |
| US3 | T026 and T027 |
| US4 | T031 and T032 |
| US5 | T036 and T037 |

## Implementation strategy

Deliver Setup, Foundation and US1 as the group-poll MVP. Validate a complete create-to-calendar booking before adding sheet capacity. Deliver US2 next for the second P1 journey, then delegation, calendar comparison and discovery. Split implementation into dependent draft PRs by schema, services, procedures and UI within the repository size limits. Run the independent check at each checkpoint and the combined quickstart before release.
