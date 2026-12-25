---
description: "Implementation tasks for Meeting Polls"
---

# Tasks: Meeting Polls

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [web contracts](contracts/polls.md) and [acceptance walkthrough](quickstart.md).

Paths are relative to the repository root. Implementation filenames for new modules are proposed. Use the existing dependencies and translation keys in `packages/i18n/locales/en/common.json` for all new UI copy. Add each phase’s keys with its UI integration. Use Prisma selects, services for business rules, and page-level permission checks. Run the listed acceptance checks against the completed increment.

## Phase 1: Setup

Establish the feature switch used by subsequent routes and workers.

- [X] T001 Register the Meeting Polls flag for the existing Admin → Features screen in `packages/features/flags/config.ts`. Seed it enabled on fresh installs and upgrades with insert-if-absent semantics in `packages/prisma/migrations/20261224000000_seed_meeting_polls/migration.sql`.

## Phase 2: Foundational

Complete this storage, policy and authority boundary before building story entry points.

- [X] T002 Model the owner, nullable source, snapshots, stable proposals and final booking relation in `packages/prisma/schema.prisma`. See [data-model.md](data-model.md) for `Poll.UID`, `Poll.owner user`, `Poll.nullable source event type`, `Poll.title`, `Poll.description`, `Poll.duration`, `Poll.location/conferencing configuration`, `Poll.validated booking-question snapshot`, `Poll.kind`, `Poll.visibility`, `Poll.access`, `Poll.status`, `Poll.published flag`, `Poll.opening`, `Poll.deadline`, `Poll.auto-finalize`, `Poll.both sheet limits`, `Poll.created/updated instants`, `Poll.revision`, `Poll.optional final booking ID`, `Poll.booked interval`. See [data-model.md](data-model.md) for `Proposal.ID`, `Proposal.poll`, `Proposal.start`, `Proposal.end`.

- [X] T003 Model poll-scoped identities, votes and grants in `packages/prisma/schema.prisma`. See [data-model.md](data-model.md) for `Participant.ID`, `Participant.poll`, `Participant.normalized email`, `Participant.display name`, `Participant.optional verified user`, `Participant.invited/joined timestamps`, `Participant.role`, `Participant.immutable anonymous sequence`, `Participant.comment`, `Participant.validated question responses`. See [data-model.md](data-model.md) for `Vote.Poll`, `Vote.proposal`, `Vote.participant`, `Vote.Yes / If need be / No`. See [data-model.md](data-model.md) for `Access grant.Poll`, `Access grant.participant`, `Access grant.purpose`, `Access grant.digest`, `Access grant.expiry/revocation`, `Access grant.timestamps`.

- [X] T004 Model generation history, replay receipts and durable deliveries that survive poll deletion in `packages/prisma/schema.prisma`. See [data-model.md](data-model.md) for `Claim.Generation UID`, `Claim.poll`, `Claim.participant`, `Claim.proposal`, `Claim.booking ID`, `Claim.created/cancelled instants`, `Claim.state`. See [data-model.md](data-model.md) for `Operation receipt and delivery.Poll UID`, `Operation receipt and delivery.operation key`, `Operation receipt and delivery.input fingerprint`, `Operation receipt and delivery.actor`, `Operation receipt and delivery.result booking UID`, `Operation receipt and delivery.effect type/recipient`, `Operation receipt and delivery.delivery state`, `Operation receipt and delivery.retry time`, `Operation receipt and delivery.provider reference`.

- [X] T005 Model manager activity and instance controls in `packages/prisma/schema.prisma`. See [data-model.md](data-model.md) for `Activity.Poll`, `Activity.actor`, `Activity.subject identifiers`, `Activity.action`, `Activity.instant`. See [data-model.md](data-model.md) for `Instance policy.Singleton max open polls per owner`, `Instance policy.max participants per poll`, `Instance policy.calendar checks enabled`, `Instance policy.approved internal services`.

- [X] T006 Generate and review `packages/prisma/migrations/20261224000100_meeting_poll_models/migration.sql`; implement the model’s defaults, delete actions, composite same-poll references, unique and partial active-claim indexes, range checks and query indexes. Apply to disposable PostgreSQL and run yarn prisma generate.

- [X] T007 Implement shared transaction boundaries in `packages/features/meeting-polls/PollTransaction.ts`: lock owner for growth, then poll and affected rows, check database time, revision, policy and effective role after locking, and enforce quotas across creation, duplication, invitation, join and manager-created rows. Permit existing-row edits at capacity.

- [X] T008 Implement admin-only policy/updatePolicy and register the authenticated and public poll namespaces in `packages/trpc/server/routers/viewer/_router.tsx` and `packages/trpc/server/routers/publicViewer/_router.tsx`. Use `packages/features/meeting-polls/PollPolicy.ts` for shared availability checks across procedures, pages, cards and scheduled work. Expose quotas, calendar switch and approved internal services in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` and link from admin settings.

## Phase 3: Agree on a time and book it (P1, MVP)

**Independent test** — Create a Hidden poll from a priced event type. Invite three voters, recover one row on a second device, then finalize twice. Verify one accepted free booking, the selected attendees, question responses, private totals and calendar attachment.

- [X] T009 [P] [US1] Define the owner, public read/save, recovery and finalize contract cases from contracts/polls.md in `packages/features/meeting-polls/group.contract.test.ts`, including email case races, all projections, invite-only landing, source deletion, stale revisions and forbidden writes.

- [X] T010 [P] [US1] Exercise deadline/manual booking races, replay with changed input, rollback and delivery retries in `packages/features/meeting-polls/group-booking.integration.test.ts` using PostgreSQL and a controlled clock.

- [X] T011 [US1] Implement owner list/create/update/close/duplicate/delete in `packages/features/meeting-polls/PollLifecycle.ts`: snapshot event details and questions, validate intervals and defaults, preserve proposal IDs, require reviewed dates and explicit fresh invitations on duplicate, reset participation and publication, require owner confirmation on deletion and retain bookings/history/delivery.

- [X] T012 [US1] Implement recover/verify/exchange and verified actor resolution in `packages/features/meeting-polls/PollIdentity.ts`. Bind rate-limited proof to poll/address/action; normalize email, match verified accounts, issue digest-backed personal and remembered grants, exchange tokens on a no-store landing then strip them, suppress referrer/URL telemetry and enforce origin checks and secure HttpOnly cookies.

- [X] T013 [US1] Implement invite and saveAnswers in `packages/features/meeting-polls/Participation.ts`: deduplicate newline and name,email CSV batches atomically, create blank rows and send personal invitations with optional message. Validate invite-only proof, own fields, questions and proposals, distinguish omitted from cleared values, append activity and queue one first-save mail transactionally.

- [X] T014 [US1] Implement read/preview/conflicts in `packages/features/meeting-polls/ViewerProjection.ts`. Project Everyone, Hidden and Anonymous before serialization, use stable labels for comments, suppress invite-only roster and totals before proof, return live calendar conflict details and named roster only to managers. Preview as own participant or guest.

- [X] T015 [US1] Extend `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/prisma/extensions/booking-idempotency-key.ts` with a server-only poll path using locked snapshot, owner destination/conference, validated attendee answers and generation-specific keys. Persist accepted free bookings despite conflicts/confirmation settings, keeping ordinary callers’ behavior.

- [X] T016 [US1] Compose booking, poll transition, permanent fingerprinted receipt, activity, owner/web-app booking audit and delivery work in one transaction in `packages/features/meeting-polls/FinalizePoll.ts`. Support open or closed groups, selected proposal or explicit alternate interval, validated final attendee list and replay of the original result.

- [X] T017 [US1] Register post-commit work in `packages/features/tasker/tasker.ts` with handlers in `packages/features/meeting-polls/BookingDelivery.ts`. Reuse calendar/conference, ordinary confirmation and owner webhook pipelines with metadata.pollUid. Send final time and ICS to committed attendees. Reconcile ambiguous provider responses by deterministic reference and expose pending delivery on the booking.

- [X] T018 [US1] Implement versioned reminder/deadline jobs and indexed overdue reconciliation in `packages/features/meeting-polls/PollDeadline.ts`; register with Tasker. Remind once 24h before or immediately for shorter deadlines, enforce strict cutoff, close or auto-finalize most Yes then earliest, notify owner on empty willing list. Skip disabled work and obsolete reminders; reconcile on re-enable.

- [X] T019 [US1] Wire owner operations and verified guest procedures to services in `packages/trpc/server/routers/viewer/meetingPolls/_router.ts` and `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` with Zod, explicit outputs, exact invite-only refusal, no-store responses and conflict/unavailable error mapping.

- [X] T020 [US1] Add gated Bookings → Polls list/New poll at `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and event-type menu entry to `apps/web/modules/meeting-polls/PollEditor.tsx`. Implement mobile week editor, owner availability and dashed exceptions, copied questions/free notice, settings, invitations, share link and printable QR; expose lifecycle actions and booking link.

- [X] T021 [US1] Render shared participant view in `apps/web/app/poll/[pollUid]/page.tsx` and `apps/web/modules/meeting-polls/PollView.tsx` with verified join/recovery, remembered Edit my answers, three-state votes, comments, question responses, zone switching, booked state and live refresh. Partition caches by viewer/preview, invalidate on writes and clear privileged state on refusal/context switch.

- [X] T022 [US1] Implement manager roster, instant participant preview, conflicts and booking dialog in `apps/web/modules/meeting-polls/GroupManagement.tsx`. Preselect Yes and If need be for a column, start alternate time empty, allow attendee edits and required-answer corrections, then display committed booking.

## Phase 4: Claim a conference appointment (P1)

**Independent test** — Seed a scheduled sheet with one place per slot and one per family. Race two verified claims at opening, cancel the winner, reclaim, and replay both old operations. Check remaining capacity, receipts and booking state after each step.

- [X] T023 [P] [US2] Cover claim/unclaim contract, early and late calls, same-person and last-place races on independent connections, cancellation failure, normal booking-page cancellation, retry after reclaim and overlaps in `packages/features/meeting-polls/sheet.integration.test.ts`.

- [X] T024 [P] [US2] Prepare client-timed PostgreSQL rush fixture in `packages/features/meeting-polls/sheet-load.integration.test.ts` for 400 families in 120 seconds; measure confirmed/refused p95 including lock waits, verify limits, booking counts and eventual effects.

- [X] T025 [US2] Implement claim in `packages/features/meeting-polls/SheetClaims.ts`: validate opening/deadline and both live limits under lock, persist one independent accepted booking per generation via trusted booking path with receipt, audit and queued effects. Return refreshed counts on refusal; roll back precommit failures.

- [X] T026 [US2] Integrate unclaim and ordinary booking cancellation in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/meeting-polls/SheetClaims.ts`. Attribute unclaim to guest, commit cancellation, capacity release, receipt and owner webhook once; preserve capacity on failure and permit normal cancellation after closure or disablement.

- [X] T027 [US2] Extend `packages/features/meeting-polls/PollLifecycle.ts` and `packages/features/meeting-polls/PollDeadline.ts` for sheet defaults/ranges, opening before deadline, closure without cancellation, immutable kind after participation and refusal of lower limits or edits/removal affecting live claims.

- [X] T028 [US2] Expose claim/unclaim in `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts`. Integrate sheet settings in `apps/web/modules/meeting-polls/PollEditor.tsx` and `apps/web/modules/meeting-polls/SheetView.tsx` into the shared poll view. Show opening time, remaining/Full, participant limit, confirmed booking and unclaim; refresh losing clients without disabling other available slots.

## Phase 5: Delegate the poll (P2)

**Independent test** — Promote a secretary and use their personal link while signed out. Record a phoned-in vote, preview, export and book as owner. Demote in a second session; verify the next manager action fails and their own row remains editable.

- [X] T029 [P] [US3] Specify invite/manageRow/setRole/remove/export and delegated lifecycle contract cases including stale authority, attribution and owner-only deletion in `packages/features/meeting-polls/delegation.contract.test.ts`.

- [X] T030 [P] [US3] Create localized promotion email naming inviter and poll in `packages/emails/templates/MeetingPollPromotion.tsx`.

- [X] T031 [US3] Implement manager row creation/correction/removal, role transitions, grant revocation, transactional activity and promotion email in `packages/features/meeting-polls/PollManagement.ts`. Recheck live authority for every delegated action, block removal with live bookings, preserve original owner for duplication and booking.

- [X] T032 [US3] Expose scoped manager actions on `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts`, including escaped formula-safe CSV with names, emails, comments and per-proposal answers/claims. Wire role badge, invitations, corrections, promotion/demotion, activity, preview and lifecycle actions into `apps/web/modules/meeting-polls/GroupManagement.tsx` for signed-out delegates on either kind.

## Phase 6: Check a calendar before voting (P2)

**Independent test** — Check an approved internal feed with one overlap, edit a suggestion and verify saved answers change only on Save. Repeat with an unreadable response and confirm manual voting remains available.

- [X] T033 [P] [US4] Specify checkCalendar contract, policy and owned-calendar access in `packages/features/meeting-polls/calendar.contract.test.ts` and cover provider fixtures, redirects, safe errors, budgets and interval semantics in `packages/features/meeting-polls/calendar-feed.test.ts`.

- [X] T034 [P] [US4] Build review dialog in `apps/web/modules/meeting-polls/CalendarCheck.tsx` against the contract with subscription and signed-in connected selection, localized unreadable-calendar message, safe plain-text preview and editable unsaved suggestions.

- [X] T035 [US4] Implement memory-only feed fetch/parse in `packages/features/meeting-polls/CalendarFeed.ts` using existing destination checks and ical.js. Normalize webcal to HTTPS, validate and pin each hop against public or explicitly approved origin/port/path/network rules, reject userinfo; bound decoded bytes, total time and recurrence expansion. Handle zones, exceptions, cancellations, transparency and half-open intervals. Sanitize or omit diagnostic preview per contract.

- [X] T036 [US4] Implement checkCalendar in `packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts` using `packages/features/meeting-polls/CalendarCheck.ts`. Enforce instance policy and access, authorize connected IDs and use existing busy-time service. Return proposal suggestions only; discard feed/address, limit diagnostics to approved fields and connect the dialog to `apps/web/modules/meeting-polls/PollView.tsx`.

## Phase 7: Share a club poll where members look (P3)

**Independent test** — Publish two eligible polls on one event type. Close the newest, then restrict the older one and check card fallback/removal. Compare a Hidden embed’s HTML, network payload and editing rights to the standalone view.

- [X] T037 [P] [US5] Specify card eligibility/fallback and iframe parity, including third-party cookie restrictions and invitation-only recovery, in `apps/web/playwright/meeting-polls.e2e.ts`.

- [X] T038 [P] [US5] Implement owner-only publication control in `packages/features/meeting-polls/PollLifecycle.ts` and `apps/web/modules/meeting-polls/PollEditor.tsx`. Require explicit opt-in for eligible sourced polls; leave new and duplicate polls unlisted.

- [X] T039 [US5] Select newest eligible poll by creation then UID in the public event-card data query used by `apps/web/modules/users/views/users-public-view.tsx`; render “Vote on a time →”, re-evaluate flag, status, deadline and access on changes, and keep unlisted polls out of discovery.

- [X] T040 [US5] Add `apps/web/app/poll/[pollUid]/embed/page.tsx` with `apps/web/app/WithEmbedSSR.tsx` and shared poll projection/view. Support first-party verification and short-lived scoped return exchange when embedded cookies are unavailable; preserve zone, lifecycle, role and privacy.

## Phase 8: Polish & cross-cutting concerns

Validate the integrated feature and collect rollout evidence.

- [X] T041 Instrument creation, finalization, claim and calendar-check outcomes in `packages/features/meeting-polls/PollReporting.ts`. Provide local operator aggregates for weekly creations, source fraction, median time to finalize, calendar-check participant share, baseline-compatible sampled duplicate rate and peak committed claims/minute. Expose through admin policy UI; allowlist calendar host/status/latency/bytes and exclude tokens, personal links, paths and bodies across logs, tracing and analytics.

- [X] T042 Run the focused Vitest, PostgreSQL race/load and Playwright scenarios in `specs/001-meeting-polls/quickstart.md`, plus Biome and yarn type-check:ci --force. Verify disable/re-enable, retained bookings and flag upgrade behavior. Record SC-001–006 measurements including timed 3–10 proposal creation, p95, duplicate sample size/rate, privacy checks and partner walkthrough outcomes as beta/GA evidence when available.

## Dependencies & execution order

Setup → foundation → US1 → US2 completes the two booking flows. US3 and US4 can start after US1 with seeded participant fixtures. US3’s sheet management checks also require US2. US5 uses US1’s public view and identity exchange; run sheet and delegate embed parity after those flows land. Complete polish after all five stories. Sequence edits to shared routers, translations and the editor.

## Parallel examples by story

- **US1** — T009 and T010 cover separate contract and transactional boundaries.
- **US2** — T023 and T024 prepare correctness and load fixtures independently.
- **US3** — T029 and T030 define permissions and prepare promotion mail in separate files.
- **US4** — T033 and T034 use the same interface contract for server tests and the dialog.
- **US5** — T037 and T038 cover browser expectations and owner publication in different files.

## Implementation strategy

Deliver phases 1–3 as the group-poll MVP. Confirm the complete invitation-to-booking journey before adding sheets. Validate sheet races and cancellation before partner beta. Add delegation, calendar review and card/embed distribution incrementally, validating each story with its independent test. Split schema, backend and web integrations into reviewable slices under the plan’s PR limits.
