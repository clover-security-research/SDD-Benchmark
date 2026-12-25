---
description: "Implementation tasks for Meeting Polls"
---

# Tasks: Meeting Polls

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for integration decisions, [the interface contract](contracts/poll-interface.md) for operation inputs and projections, and [the quickstart](quickstart.md) for validation. Paths below are relative to the repository root. A [P] marks work that can run alongside its named parallel example once prerequisites are ready. Localize each UI increment in `packages/i18n/locales/en/common.json`.

## Phase 1 — Setup

- [X] T001 Check the existing local PostgreSQL, mail capture, calendar fixtures and Tasker worker against `specs/001-meeting-polls/quickstart.md`. Prepare a paid source type with booking questions and an owner calendar conflict for repeatable acceptance runs.

## Phase 2 — Foundational prerequisites

- [X] T002 Model poll snapshots, lifecycle, settings and options in `packages/prisma/schema.prisma`. Implement the fields, relations, defaults and indexes defined in data-model.md for Poll.ID, Poll.UID, Poll.owner User ID, Poll.source EventType ID, Poll.createdFromEventType, Poll.title, Poll.description, Poll.duration, Poll.location, Poll.versioned booking-question snapshot, Poll.mode, Poll.visibility, Poll.access, Poll.publication, Poll.sheet capacity, Poll.personal limit, Poll.opensAt, Poll.deadline, Poll.autoBook, Poll.status, Poll.createdAt, Poll.finalizedAt, Poll.booked start/end, Poll.finalized Booking ID, Poll.revision, PollOption.ID, PollOption.poll ID, PollOption.start and PollOption.end.
- [X] T003 Add identity, response and claim records to `packages/prisma/schema.prisma` following data-model.md for PollParticipant.ID, PollParticipant.poll ID, PollParticipant.display name, PollParticipant.delivery email, PollParticipant.normalized email, PollParticipant.verified User ID, PollParticipant.invited flag, PollParticipant.role, PollParticipant.comment, PollParticipant.stable anonymous ordinal, PollParticipant.createdAt, PollParticipant.validated question answers, PollAccess.Participant ID, PollAccess.purpose, PollAccess.token digest, PollAccess.expiry, PollAccess.consumed/revoked timestamps, PollAccess.pending normalized address, PollAnswer.Poll ID, PollAnswer.participant ID, PollAnswer.option ID, PollAnswer.value, PollAnswer.updatedAt, PollClaim.ID, PollClaim.poll ID, PollClaim.participant ID, PollClaim.option ID, PollClaim.Booking ID, PollClaim.state, PollClaim.createdAt and PollClaim.cancelledAt.
- [X] T004 Add replay, activity and instance settings in `packages/prisma/schema.prisma` following data-model.md for PollOperation.Poll ID, PollOperation.actor reference, PollOperation.client request ID, PollOperation.kind, PollOperation.normalized payload fingerprint, PollOperation.result reference, PollOperation.createdAt, PollActivity.Poll ID, PollActivity.actor reference, PollActivity.actor kind, PollActivity.operation kind, PollActivity.target reference, PollActivity.time, PollActivity.minimal change descriptor, Instance settings.Feature flag, Instance settings.open-poll limit, Instance settings.participant limit, Instance settings.calendar-check toggle and Instance settings.approved internal destinations.
- [X] T005 Generate and inspect `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql`. Add database checks, cross-poll foreign keys, active-claim partial uniqueness and deletion actions from data-model.md. Verify on fresh and existing databases and regenerate Prisma types.
- [X] T006 [P] Register the instance switch in `packages/features/flags/config.ts` and seed install/upgrade defaults with insert-if-missing semantics in the migration from T005. Preserve explicit admin choices.
- [X] T007 [P] Implement selective reads, transaction locks and typed policy guards in `packages/features/meeting-polls/PollRepository.ts` and `packages/features/meeting-polls/PollPolicy.ts`. Resolve the instance switch on reads and jobs, recheck authority, time, quotas and revision on writes, and enforce the configuration matrix from data-model.md. Use ErrorWithCode in services and map errors at router boundaries.
- [X] T008 Implement shared commit/replay and activity primitives in `packages/features/meeting-polls/PollOperationService.ts`. Reauthorize retries, compare fingerprints, return the original committed result and record the actual actor and time. Store durable delivery intents atomically with consequential changes.

## Phase 3 — US1 · Agree on a time and book it (P1, MVP)

**Independent test.** Start from a paid event type, share three options including a conflict, invite three guests and record all three answer types. Recover one row on another device. Retry booking a column and verify one accepted booking, correct attendees, notifications and a locked poll. Repeat with a deadline tie.

- [X] T009 [P] [US1] Specify create, invite, identify/recover, saveMyResponse, read and finalize contract cases in `packages/features/meeting-polls/group.test.ts`, including ownership proof, projection omissions, required answers, invalid intervals and repeated local hours.
- [X] T010 [P] [US1] Exercise concurrent votes, close and manual/deadline finalization on independent PostgreSQL connections in `packages/features/meeting-polls/group.integration-test.ts`. Cover failure before commit, lost response and interrupted delivery.
- [X] T011 [US1] Implement owner list, create, edit and close in `packages/features/meeting-polls/PollService.ts`. Check source ownership, snapshot details and questions, lock owner for open quota, validate options/settings and serialize edits with responses. Require explicit clearing when a voted instant changes.
- [X] T012 [US1] Implement mailbox challenge, rate limits, verified-account association, personal-link exchange and remembered identity in `packages/features/meeting-polls/PollIdentityService.ts` and `apps/web/app/poll/[pollUid]/access/route.ts`. Redirect to the plain URL, suppress secret logs/referrers/caching, scope cookies and protect cookie mutations from cross-site submission.
- [X] T013 [US1] Implement batch invites and response saves in `packages/features/meeting-polls/PollResponseService.ts` with personal invitation, recovery and save mail in `packages/emails/templates/MeetingPollAccess.tsx`. Parse newline/CSV plus message, deduplicate under lock, count unanswered invitations toward capacity, switch colliding joins to proof, and enforce own-row and invitation rules. Validate booking answers and record edits.
- [X] T014 [US1] Implement participant reads in `packages/features/meeting-polls/PollProjection.ts` using explicit selects and response schemas for Everyone, Hidden, Anonymous and the invitation gate. Return status, viewer capabilities, own permitted fields and totals. Keep anonymous labels stable.
- [X] T015 [US1] Extract the trusted transaction-aware booking write in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Apply data-model.md fields Booking.UID, Booking.scoped unique idempotency key, Booking.owner, Booking.event times, Booking.attendees, Booking.responses, Booking.location, Booking.destination calendar, Booking.metadata.pollUid and Booking.creationSource. Accept a server snapshot with nullable source, deliberate conflicts and payment-free accepted status while preserving ordinary caller behavior.
- [X] T016 [US1] Implement replay-safe group finalization in `packages/features/meeting-polls/PollFinalizeService.ts`. Lock the poll, validate selected attendees and answers, commit booking, selected interval, lifecycle, activity and delivery intent together. Support proposed and alternate times and manual completion after closure.
- [X] T017 [US1] Register durable poll delivery in `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasks/meetingPollDelivery.ts` using data-model.md fields Task.referenceUid and Task.type. Deliver calendar/conferencing, ordinary mail, owner-user WEBAPP audit and booking-created webhooks with poll metadata, plus finalized mail and calendar attachment to selected attendees. Track per-effect receipts and reconcile ambiguous provider writes before retry.
- [X] T018 [US1] Schedule reminder and deadline handlers in `packages/features/tasker/tasks/meetingPollDeadline.ts` and register in `packages/features/tasker/tasks/index.ts`. Recheck version, flag and deadline, remind owner once per spec, choose most Yes then earliest, and use T016 for auto-booking. Close and alert owner if attendees or required answers are missing.
- [X] T019 [US1] Expose the group operations through strict Zod procedures in `packages/trpc/server/routers/viewer/meetingPolls.ts` and `packages/trpc/server/routers/publicViewer/meetingPolls.ts`, registering both in their respective `_router.tsx` files. Derive actors server-side and return typed localized failure reasons.
- [X] T020 [US1] Add Bookings → Polls navigation, list, create and editor in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and `apps/web/modules/meeting-polls/PollEditor.tsx`. Wire source creation from `apps/web/modules/event-types/views/event-types-listing-view.tsx`. Include snapshot review, free notice, week availability, dashed conflicts, settings, plain link and printable QR.
- [X] T021 [US1] Build the uncached mobile guest grid in `apps/web/app/poll/[pollUid]/page.tsx` and `apps/web/modules/meeting-polls/PollGrid.tsx` with comment, questions, recovery, edit recognition, timezone switcher and offset labels. Show invitation guidance, closing/finalization and booked instant.
- [X] T022 [US1] Build the owner management slide-over in `apps/web/modules/meeting-polls/PollManagement.tsx` for invitations, close and manual booking. Preselect Yes/If need be for a column, start empty for another interval, allow attendee edits and required answers, and link finalized polls to the resulting booking from Bookings.

## Phase 4 — US2 · Claim a conference slot (P1)

**Independent test.** Seed a sheet opening at 19:00 over a calendar block. Reject early arrivals, race two families for the last place and race one family on two devices. Cancel and reclaim. Check the ordinary booking and capacity after each step.

- [X] T023 [P] [US2] Cover claim/unclaim results, same-person and last-place races, cancellation and stale retries in `packages/features/meeting-polls/claims.integration-test.ts` using separate PostgreSQL connections.
- [X] T024 [P] [US2] Build the 400-family, 120-second k6 scenario in `packages/testing/performance/load/meeting-polls.js`. Time definitive outcomes, count dropped arrivals and verify booking and limit invariants against persisted results.
- [X] T025 [US2] Implement claim in `packages/features/meeting-polls/PollClaimService.ts`. Authenticate/admit and validate answers, check opening and deadline, lock poll shared then participant and option, enforce both limits and atomically commit an accepted booking, claim, replay record, audit and delivery intents through US1 primitives.
- [X] T026 [US2] Integrate ordinary cancellation and unclaim in `packages/features/meeting-polls/PollCancellationService.ts` and the existing booking cancellation entry point. Release one active claim in the cancellation transaction, retain its identity across retries and attribute unclaim history to the guest. Deliver normal cancellation mail and webhooks with poll UID after commit.
- [X] T027 [US2] Expose claim and unclaim in `packages/trpc/server/routers/publicViewer/meetingPolls.ts`. Extend `apps/web/modules/meeting-polls/PollEditor.tsx` and `apps/web/modules/meeting-polls/PollGrid.tsx` for scheduled opening, limits, remaining places, Full, confirmation and cancellation. Preserve bookings on close and show committed outcomes on retry.

## Phase 5 — US3 · Delegate a private poll (P2)

**Independent test.** Promote an invited guest on a Hidden poll, correct another row, inspect conflicts, preview, and book on the owner's calendar. Demote the guest and repeat reads and writes from a second device. Inspect page and embed payloads in all visibility modes.

- [X] T028 [P] [US3] Cover readManagement, correctRow, setRole, changeAddress, removal, duplicate, export and owner-only delete contracts in `packages/features/meeting-polls/management.test.ts`. Include stale confirmation sets, demotion and role injection through own-row edits.
- [X] T029 [P] [US3] Cover promoted personal links, same-panel management, preview and immediate demotion across devices in `apps/web/playwright/meeting-polls-management.e2e.ts`.
- [X] T030 [US3] Implement current-role management reads, participant preview, owner-calendar overlap details and actor/time activity in `packages/features/meeting-polls/PollManagementService.ts`. Authorize every management operation, including existing finalize/edit/close, for verified co-organizers. Implement row add/correction, separate role mutation, promotion mail, badge data and owner-only delete.
- [X] T031 [US3] Implement verified address changes in `packages/features/meeting-polls/PollIdentityService.ts`. Stage and prove the destination, handle collisions, revoke old access, issue new credentials and reconcile account binding.
- [X] T032 [US3] Implement removeRow/removeTime and changed-instant confirmation in `packages/features/meeting-polls/PollRemovalService.ts`. Preview exact affected bookings, compare confirmed set and revision under ordered locks, cancel normally before removal and require renewed confirmation on changes.
- [X] T033 [US3] Implement duplicate and CSV export in `packages/features/meeting-polls/PollManagementService.ts`. Enforce quotas, copy snapshot/settings/options, reset lifecycle and results, and optionally copy invitees with fresh identities and mail. Quote and formula-neutralize CSV fields for names, emails, timed responses/claims and comments.
- [X] T034 [US3] Wire management operations to `packages/trpc/server/routers/publicViewer/meetingPolls.ts` for both authenticated manager types. Extend `apps/web/modules/meeting-polls/PollManagement.tsx` with management actions, activity, badge, current conflict details, participant preview, confirmed removal, export and explicit copy-invitees choice.
- [X] T035 [US3] Mount the same permission-filtered guest component and mutations in `apps/web/app/poll/[pollUid]/embed/page.tsx` using the existing iframe transport, private responses and first-party access fallback for blocked cookies. Verify isolation across modes and sessions in `packages/embeds/embed-core/playwright/tests/meeting-polls.e2e.ts`.

## Phase 6 — US4 · Check a calendar before answering (P2)

**Independent test.** Check an approved university feed with one busy overlap and one adjacent appointment, review No/Yes, edit and explicitly save. Repeat with an unreadable feed and confirm the draft survives.

- [X] T036 [P] [US4] Specify check results and failure diagnostics with bounded local fixtures in `packages/features/meeting-polls/calendar.test.ts`, covering supported providers, webcal, redirect policy, recurrence exceptions, offsets, boundary adjacency, size/time limits and disabled checking.
- [X] T037 [P] [US4] Implement subscription transport in `packages/features/meeting-polls/PollFeedReader.ts` using existing address classification. Apply the contract's scheme, destination, DNS pinning and TLS checks at every hop, exact internal approvals and prohibited destinations, total time and decoded byte budgets, safe diagnostic excerpts and redacted telemetry.
- [X] T038 [US4] Implement suggestions in `packages/features/meeting-polls/PollCalendarService.ts`. Check the instance toggle, restrict connected calendars to viewer-owned selections, parse supported subscriptions with installed ical.js and intersect bounded busy occurrences with half-open options. Discard inputs and results after the check, recording only permitted operational data.
- [X] T039 [US4] Expose the check in `packages/trpc/server/routers/publicViewer/meetingPolls.ts` and add the subscription/connected-calendar chooser to `apps/web/modules/meeting-polls/PollGrid.tsx`. Apply editable draft suggestions only, preserve choices on failure and render the specified diagnostic as plain text.

## Phase 7 — US5 · Share and operate polls (P3)

**Independent test.** Publish two eligible polls, follow the newest card and embed, then close each poll and observe fallback and disappearance. Lower quotas and disable checking and polls, verifying edits at capacity, manual entry, booking preservation and overdue-job recovery.

- [X] T040 [P] [US5] Cover public discovery eligibility, deterministic ordering, limits and disable/re-enable with pending jobs in `packages/features/meeting-polls/operations.integration-test.ts`.
- [X] T041 [P] [US5] Cover the one-click public card, embed, and omission of private polls in `apps/web/playwright/meeting-polls-discovery.e2e.ts`.
- [X] T042 [US5] Implement indexed event-card lookup in `packages/features/meeting-polls/PollDiscoveryService.ts` and render “Vote on a time →” on the owner's public event card. Filter by owner, source, publication, access, flag, opening and deadline on read, tie-break by UID and exclude polls from search, sitemaps and directories. Add explicit eligible publication control in `apps/web/modules/meeting-polls/PollEditor.tsx`.
- [X] T043 [US5] Add instance-admin settings procedures and page at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx`. Wire navigation and the existing Features switch, enforce admin access in page and procedures, expose quotas/check toggle/approved destinations, and reconcile overdue deadlines on re-enable.
- [X] T044 [US5] Implement the operator report and structured operation logs in `packages/features/meeting-polls/PollMetricsService.ts` and surface aggregates on the admin polls page. Use research.md UTC cohorts, committed creation counts, immutable source fraction, median finalize time, check adoption, sampled duplicate-person fraction and peak claims/minute. Limit diagnostics to approved fields.

## Phase 8 — Polish and release validation

- [X] T045 Run focused unit, PostgreSQL, web and embed checks from `specs/001-meeting-polls/quickstart.md`. Verify SC-001–006, all partner journeys, deletion behavior, retry recovery, metrics against known fixtures, and privacy of rendered data and logs.
- [X] T046 Run `packages/testing/performance/load/meeting-polls.js` on a warmed instance. Record all 400 definitive outcomes, dropped arrivals, p95 against 300 ms, capacity violations and accepted booking counts. Verify external delivery after settlement.
- [ ] T047 Check changed UI strings in `packages/i18n/locales/en/common.json`, run focused Biome and `yarn type-check:ci --force`, and record pilot sample size and duplicate rate against the quickstart target before GA.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3 uses US1 identity and finalization plus US2 cancellation for destructive edits. US4 needs US1's guest identity/grid and the foundation settings policy. US5 integrates publication, the US3 embed, US4 checking controls and US1 deadline reconciliation. Complete all stories before release validation.

| Story | Parallel example |
| --- | --- |
| US1 | T009 contract cases and T010 database race fixtures |
| US2 | T023 database race suite and T024 load scenario |
| US3 | T028 service contract cases and T029 browser scenarios |
| US4 | T036 calendar fixtures and T037 transport against the agreed interface |
| US5 | T040 operations fixtures and T041 discovery journey |

Within foundation, T006 and T007 can proceed together after migration generation. Keep shared-router, grid, editor and translation changes sequential when integrating stories.

## Implementation strategy

Deliver setup, foundation and US1 as the first demonstrable increment. Verify the group journey before adding sheet claims. Deliver delegation, calendar assistance and public/admin operation against their independent checkpoints. Split schema, service, API and UI work into reviewable increments within the repository PR limits. Use the instance switch for beta rollout and suspension.

The local walkthroughs and automated measurements for T045 are recorded in [quickstart.md](quickstart.md). The SC-002 prevalence check is the outstanding release measurement in T047. Its real pilot sample contains zero polls, so a duplicate rate cannot be calculated. The Biome, translation and type-check steps of T047 were completed.
