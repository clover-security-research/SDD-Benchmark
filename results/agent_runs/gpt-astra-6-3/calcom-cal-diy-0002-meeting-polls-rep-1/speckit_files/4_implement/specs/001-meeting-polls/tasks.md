# Tasks: Meeting Polls

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contracts](contracts/polls.md) and [quickstart](quickstart.md).

## Format and paths

Paths start at the repository root. [P] marks independent work within a ready batch. New filenames are proposed. For unnamed model properties use camelCase identifiers below, including name for display name and digest for secret digest. Delivery and Metric represent the model's delivery and metrics row. Obtain the approvals in plan.md before implementation. Use strict TypeScript, direct imports, Prisma select, service policies, page-level checks and localized strings throughout.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Check static poll routes against usernames and booking statuses and document collision handling and reserved names in specs/001-meeting-polls/quickstart.md
- [X] T002 [P] Prepare disposable PostgreSQL, populated upgrade snapshot, mailbox, calendar and webhook fixtures in apps/web/playwright/fixtures/polls.ts per quickstart.md
- [X] T003 Verify existing workspace access to qrcode, ical.js and ipaddr.js against apps/web/package.json and packages/lib/package.json and record any required dependency approvals in specs/001-meeting-polls/quickstart.md

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T004 Model poll ownership, snapshots, indexes and lifecycle in packages/prisma/schema.prisma  per data-model.md Poll.id, Poll.uid, Poll.ownerId, Poll.sourceId, Poll.createdAt, Poll.updatedAt, Poll.revision, Poll.title, Poll.description, Poll.durationMinutes, Poll.location, Poll.conferencingSettings, Poll.questions, Poll.mode, Poll.visibility, Poll.access, Poll.published, Poll.deadline, Poll.autoBook, Poll.slotLimit, Poll.personLimit, Poll.state, Poll.finalizedAt, Poll.winningBookingId
- [X] T005 Add related times, membership and same-poll answer relations with model uniqueness and deletion rules in packages/prisma/schema.prisma  per data-model.md PollTime.id, PollTime.pollId, PollTime.start, PollTime.end per data-model.md PollParticipant.id, PollParticipant.pollId, PollParticipant.email, PollParticipant.name, PollParticipant.userId, PollParticipant.invitedAt, PollParticipant.respondedAt, PollParticipant.role, PollParticipant.comment, PollParticipant.questionResponses, PollParticipant.label, PollParticipant.accessVersion per data-model.md PollAnswer.pollId, PollAnswer.participantId, PollAnswer.timeId, PollAnswer.vote, PollAnswer.bookingId
- [X] T006 Add scoped proof, retry, activity and instance records in packages/prisma/schema.prisma  per data-model.md PollAccess.participantId, PollAccess.version, PollAccess.digest, PollAccess.purpose, PollAccess.expiry, PollAccess.consumedAt, PollAccess.pendingDraft, PollAccess.revision per data-model.md PollOperation.pollId, PollOperation.actorScope, PollOperation.requestId, PollOperation.inputDigest, PollOperation.resultReference, PollOperation.createdAt per data-model.md PollActivity.pollId, PollActivity.timestamp, PollActivity.actorName, PollActivity.subjectName, PollActivity.kind, PollActivity.timeId, PollActivity.bookingId per data-model.md PollSettings.openLimit, PollSettings.participantLimit, PollSettings.calendarEnabled, PollSettings.approvedSources
- [X] T007 Add immutable Booking poll UID, independent delivery and pseudonymous metric records in packages/prisma/schema.prisma  per data-model.md Delivery.transition, Delivery.effect, Delivery.recipient, Delivery.attempt, Delivery.lease, Delivery.status, Delivery.providerReference per data-model.md Metric.timestamp, Metric.kind, Metric.subjectId, Metric.host, Metric.status, Metric.elapsedMs, Metric.bytes
- [X] T008 Generate packages/prisma/migrations/20261224000000_meeting_polls/migration.sql with model checks, composite keys, cascades, singleton defaults and enabled meeting-polls Feature preserving overrides. Regenerate client and verify fresh and populated upgrades
- [X] T009 [P] Register meeting-polls in packages/features/flags/config.ts and scripts/seed.ts with matching install defaults and override preservation
- [X] T010 [P] Implement selected reads, owner and poll locks, database clock and transaction primitives in packages/features/polls/repository.ts
- [X] T011 [P] Define strict Zod inputs in packages/features/polls/schemas.ts for contracts/polls.md including opaque IDs, offset times, snapshot questions, revisions and retry keys. Reject guest privilege fields
- [X] T012 Implement feature, effective deadline, verified actor, current membership, role and owner guards plus grandfathered quota checks in packages/features/polls/policy.ts
- [X] T013 [P] Implement authenticated replay, input mismatch rejection, revision checks and atomic operation recording in packages/features/polls/operations.ts
- [X] T014 [P] Build viewer projections in packages/features/polls/projection.ts for Everyone, Hidden and stable Anonymous labels including comments, own private values, totals, manager details and allowed actions
- [X] T015 [P] Implement versioned personal proof issuance, digest verification, scoped 180-day Secure HttpOnly sessions, revocation, origin checks and mail/write throttling in packages/features/polls/access.ts
- [X] T016 Register public and authenticated polls subrouters in packages/trpc/server/routers/viewer/_router.tsx with context-derived actors, per-call guards, no shared caching, secret redaction and ErrorWithCode to TRPCError mapping per contract

## Phase 3: User Story 1 - Agree on a meeting and book it (P1) 🎯 MVP

**Goal** — Create, share, collect responses and finalize a group meeting.

**Independent test** — Use a paid approval event with questions and an outside time. Scan the QR, collect three vote types, adjust defaults and confirm twice. Verify one free accepted booking, ICS receipts and linked result.

- [X] T017 [P] [US1] Cover listMine/create, ownerWeek/conflicts, invitations, read/redeem/respond and prepare/finalize contracts including ordinary booking protections in packages/features/polls/group.test.ts
- [X] T018 [P] [US1] Race manual and deadline booking against stale votes and overlapping sweeps, inject rollback and ambiguous delivery failures in packages/features/polls/group.integration.test.ts
- [X] T019 [P] [US1] Implement owner list and serialized creation with contract defaults, owned individual event snapshots, distinct proposals, automation validation and creation metrics in packages/features/polls/create.ts
- [X] T020 [P] [US1] Implement owner-only week and fresh conflict details in packages/features/polls/availability.ts
- [X] T021 [P] [US1] Implement durable Tasker dispatch in packages/features/tasker/pollDelivery.ts with leases, per-booking ordering, status checks, provider reconciliation, alerts and deleted-poll suppression preserving booking work
- [X] T022 [US1] Implement normalized newline and quoted CSV admission under lock, quota checks, unanswered rows, sequential labels and invitation jobs preserving existing data in packages/features/polls/invite.ts
- [X] T023 [US1] Implement group response saves in packages/features/polls/respond.ts with verified association, proof-gated edits, invited checks, private question validation, comments, vote replacement, activity and new respondent link jobs
- [X] T024 [P] [US1] Render personal links, optional invitation message, owner reminders and failure notifications in packages/emails/polls.tsx
- [X] T025 [P] [US1] Extract transaction-aware accepted booking and attendee persistence in packages/features/bookings/lib/service/RegularBookingService.ts limiting availability, price and approval waivers to internal poll context
- [X] T026 [US1] Implement post-commit owner calendar, conferencing, owner web audit, existing creation webhook with pollId and combined result/ICS confirmations in packages/features/polls/bookingEffects.ts
- [X] T027 [US1] Implement prepare and exclusive finalize in packages/features/polls/group.ts with proposed defaults, empty alternative draft, nonempty edited selection, atomic winner, booking key, activity, metrics and effects. Preserve finality after cancellation
- [X] T028 [US1] Implement manual closure and deadline jobs in packages/features/polls/deadlines.ts with obsolete job checks, single reminder, close before group automation, Yes ranking and earliest ties including zero, closed recovery and owner alerts
- [X] T029 [US1] Wire authenticated minute POST sweep in apps/web/app/api/cron/polls/route.ts and document scheduler registration in specs/001-meeting-polls/quickstart.md
- [X] T030 [P] [US1] Expose listMine, create, ownerWeek and conflicts in packages/trpc/server/routers/loggedInViewer/polls.ts
- [X] T031 [P] [US1] Expose projected read, redeem, respond and manager invite, close, prepare and finalize in packages/trpc/server/routers/publicViewer/polls.ts with fresh authorization
- [X] T032 [US1] Build signed-in listing and editor entry in apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx and add Bookings navigation and event menu launch via apps/web/components/polls/Launch.tsx
- [X] T033 [US1] Build packages/features/polls/Editor.tsx with snapshot prefill, free warning, dashed selectable exceptions, mode, privacy, access, deadline and automation settings, plain URL, local printable QR and invitation form
- [X] T034 [US1] Build packages/features/polls/Grid.tsx with browser zone switching and repeated-hour offsets, participant rows, time columns, localized votes, identity, private questions, comments, visibility guidance, closed state and result above votes
- [X] T035 [US1] Build packages/features/polls/Panel.tsx with owner controls, live conflicts, closure, alternative start, attendee editing, confirmation and refreshed result. Link from apps/web/components/booking/BookingListItem.tsx
- [X] T036 [US1] Mount uncached noindex apps/web/app/(booking-page-wrapper)/polls/[uid]/page.tsx and apps/web/app/(booking-page-wrapper)/polls/[uid]/embed/page.tsx via WithEmbedSSR with shared viewer rendering, referrer suppression, secret stripping, identity cache clearing and mutation refetch

## Phase 4: User Story 2 - Return from another device (P1)

**Goal** — Recover edits without granting rights by address.

**Independent test** — Submit mixed-case invited email in a clean browser. Confirm once and verify one revised row. Check outsiders, revoked links and raw visibility in page and embed.

- [X] T037 [P] [US2] Test confirm, expiry, replay, concurrent invitation/save and stale drafts in packages/features/polls/recovery.integration.test.ts
- [X] T038 [P] [US2] Exercise verified accounts, cookie restrictions, removed members, wrong poll secrets and raw SSR/API privacy across roles and modes in apps/web/playwright/polls-recovery.e2e.ts
- [X] T039 [US2] Implement private pending drafts and single-use mailbox confirmation with expiry cleanup, revision and permission revalidation in packages/features/polls/recovery.ts per data-model.md PollAccess.pendingDraft, PollAccess.expiry and PollAccess.consumedAt
- [X] T040 [US2] Connect respond and confirm in packages/trpc/server/routers/publicViewer/polls.ts to protected draft replay and send confirmation mail via packages/emails/polls.tsx without disclosing stored rows
- [X] T041 [US2] Add remembered Edit my answers, pending and invitation guidance, first-party iframe continuation and totals refresh to packages/features/polls/Grid.tsx

## Phase 5: User Story 3 - Reserve a conference slot (P1)

**Goal** — Allocate appointments safely under contention.

**Independent test** — Race two families for one place and one family across times. Retry, unclaim twice after closure and check replacement safety on an open poll.

- [X] T042 [P] [US3] Test claim/unclaim contracts, simultaneous limits, stale retries, manager changes, ordinary cancellation, rollback and delivery failure against PostgreSQL in packages/features/polls/claims.integration.test.ts
- [X] T043 [P] [US3] Build 400-family 120-second contention driver including retries, failures and Full responses in apps/web/playwright/polls-load.ts
- [X] T044 [US3] Implement claim in packages/features/polls/claims.ts with proof and draft recovery, exclusive new admission or shared poll then participant and time locks, post-wait clock and counts, active replay and atomic booking, answer, operation, metrics and receipt jobs
- [X] T045 [US3] Integrate expected booking UID unclaim and ordinary cancellation in packages/features/bookings/lib/handleCancelBooking.ts with atomic place release, guest attribution, pollId cancellation history and webhook. Block independent active claim rescheduling in packages/features/bookings/lib/service/RegularBookingService.ts
- [X] T046 [US3] Expose claim, confirm dispatch and unclaim in packages/trpc/server/routers/publicViewer/polls.ts allowing closed cancellation and localized retry conflicts. Exclude sign-ups from automation and summaries in packages/features/polls/deadlines.ts
- [X] T047 [US3] Add sign-up limits and defaults in packages/features/polls/Editor.tsx and remaining, Full, personal capacity, receipt, unclaim and conflict refresh in packages/features/polls/Grid.tsx

## Phase 6: User Story 4 - Delegate coordination (P2)

**Goal** — Share management while preserving owner rights.

**Independent test** — Promote by mail, enter phone answers and book an alternative without owner calendar details. Demote and retry management and export in the same session.

- [X] T048 [P] [US4] Test all manager procedures, removal, booked-time safeguards, duplication resets, preview and formula escaping in packages/features/polls/management.test.ts
- [X] T049 [P] [US4] Implement ordered, quoted, formula-safe manager CSV in packages/features/polls/export.ts
- [X] T050 [US4] Implement locked update, confirmed voted-time removal, usage and mode safeguards, fresh original-owner duplication and owner-only deletion preserving bookings in packages/features/polls/manage.ts
- [X] T051 [US4] Implement manageRow, removeRow and setRole in packages/features/polls/participants.ts using shared vote and claim services, proof invalidation, dated activity and promotion mail with inviter, title and personal link
- [X] T052 [US4] Expose update, manageRow, removeRow, setRole, duplicate, delete, export, activity and participant preview in packages/trpc/server/routers/publicViewer/polls.ts with current manager checks and owner restrictions
- [X] T053 [US4] Extend packages/features/polls/Panel.tsx for delegated personal links, badge, full rows, phone edits and claims, role controls, structural edits, duplication, deletion, export, named timeline and instant preview. Hide owner conflicts from delegates

## Phase 7: User Story 5 - Compare calendars (P2)

**Goal** — Suggest editable votes without retaining feeds.

**Independent test** — Check Graz and public provider fixtures across DST, then try login HTML and slow feeds. Verify manual voting remains available and logs contain no links.

- [X] T054 [P] [US5] Test compare response allowlist, connected ownership, redirects, mapped addresses, size, timeout, recurrence and safe failures in packages/features/polls/compare.test.ts
- [X] T055 [P] [US5] Implement six provider policies and approved Graz exceptions in packages/lib/pollCalendarFetch.ts using ssrfProtection.ts, webcal normalization, authority and port checks, bounded redirects, all-address validation and TLS socket pinning per hop, 5 MB decoded cap and shared 10-second budget
- [X] T056 [P] [US5] Parse with ical.js in terminable packages/lib/pollCalendar.worker.ts bounded to proposal range, handling zones, all-day events, exceptions, cancelled and transparent events and half-open overlaps
- [X] T057 [US5] Implement flag-gated feed or own connected busy lookup in packages/features/polls/compare.ts enforcing total timeout including parsing, host-only telemetry, short-lived respondent correlation and contract-safe diagnostic filtering
- [X] T058 [US5] Expose busy-only compare in packages/trpc/server/routers/publicViewer/polls.ts excluding feed inputs from persistence, logging and traces. Add editable unsaved suggestions and escaped localized failure guidance to packages/features/polls/Grid.tsx

## Phase 8: User Story 6 - Publish and administer polls (P2)

**Goal** — Control discovery, quotas and rollout.

**Independent test** — Publish two linked polls, close newest and unpublish older. Exhaust quotas, toggle comparison and global access independently and verify existing bookings survive.

- [X] T059 [P] [US6] Test settings and publication contracts, fallback, expiry, concurrent quota admission, upgrade overrides and deletion cascades in packages/features/polls/admin.integration.test.ts
- [X] T060 [P] [US6] Implement instance-admin settings reads and writes in packages/trpc/server/routers/loggedInViewer/pollSettings.ts for limits, comparison and approved host/network pairs. Register in packages/trpc/server/routers/viewer/_router.tsx
- [X] T061 [P] [US6] Implement owner-only publish and newest eligible source lookup with stable tie-break, deadline, access and flag checks in packages/features/polls/publication.ts
- [X] T062 [US6] Expose publish in packages/trpc/server/routers/publicViewer/polls.ts and packages/features/polls/Panel.tsx and integrate Vote on a time into public source cards via apps/web/components/polls/SourceLink.tsx with cache invalidation on changes and expiry. Exclude directory and search listings
- [X] T063 [US6] Wire Features toggle and Admin navigation to guarded apps/web/app/(use-page-wrapper)/(main-nav)/settings/admin/polls/page.tsx with quota and source controls. Propagate switches to routes, embeds and jobs preserving ordinary booking lifecycle
- [X] T064 [US6] Implement UTC weekly report in packages/features/polls/report.ts using contracts/polls.md denominators, sampled duplicate inputs, event share, median finalization, distinct comparison use, peak claims and unavailable empty ratios. Verify known counts in packages/features/polls/report.test.ts

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T065 [P] Complete English keys and audit all poll surfaces, errors and mail against packages/i18n/locales/en/common.json including exact contract messages
- [X] T066 Run scoped Biome, UTC Vitest, PostgreSQL suites and yarn type-check:ci --force per specs/001-meeting-polls/quickstart.md and resolve regressions
- [X] T067 Run targeted desktop/mobile page and embed scenarios in apps/web/playwright/polls.e2e.ts covering all six quickstart flows and provider, mail, history and webhook reconciliation
- [X] T068 Record SC-001 through SC-006 results in specs/001-meeting-polls/quickstart.md including timed trials, beta duplicate sample, privacy matrix, load p95 and booking invariants. Verify disable and reconciliation rollback before release

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4. US5 branches from US1. US6 publication and settings can start after US1, with final integration after US3–US5. All six → Polish.

Complete each story's contract fixtures before service integration. Implement persistence before endpoints and endpoints before UI wiring. Run each independent test before advancing. Serialize changes to shared routers, Grid.tsx, Panel.tsx and translations. Keep recovery-dependent edits blocked until US2.

## Parallel examples by user story

| Story | Independent work once prerequisites pass |
| --- | --- |
| US1 | T017 group contracts alongside T018 transaction races |
| US2 | T037 database recovery alongside T038 browser privacy |
| US3 | T042 allocation races alongside T043 load driver |
| US4 | T048 manager contracts alongside T049 CSV encoding |
| US5 | T055 transport alongside T056 parser using the contract budget |
| US6 | T060 admin settings alongside T061 publication policy |

## Implementation Strategy

Deliver setup, foundation and US1 as the group-booking MVP. Validate the panel interview before adding recovery and sign-ups. Split each increment by layer into reviews below 500 changed code lines and 10 code files. Parallel teams can build calendar and administration services while the primary team completes claims and delegation. Merge shared surfaces in phase order.

Gate the April 5, 2027 beta on all six flows. Use quickstart.md acceptance evidence for the May 10 v6.6 decision. Disable through Features for rollback, retain additive data and reconcile committed delivery before replay.
