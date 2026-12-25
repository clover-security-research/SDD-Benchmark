# Tasks: Account Move

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [bundle](contracts/bundle.md), [web](contracts/web.md) and [validation guide](quickstart.md).

**Format** Sequential IDs indicate suggested order. [P] identifies independent work in the indicated wave. Story labels match the specification. Paths start at repository root. Model citations retain descriptive field labels where the model gives no identifier.

## Phase 1: Setup

- [X] T001 Record implementation approvals for cross-package work, Prisma changes and proposed yauzl/yazl dependencies in specs/001-account-move/plan.md before those edits. Split reviews by layer under 500 changed lines and 10 code files each.
- [X] T002 [P] Add approved streaming ZIP libraries and required typings to packages/features/package.json and regenerate yarn.lock with Yarn 4.12 on Node 22.
- [X] T003 [P] Document private shared storage, local keyrings, transfer key versions, issuer trust, private origins, resource limits and worker settings with non-secret placeholders in .env.example and validate in packages/features/account-move/config.ts.

## Phase 2: Foundational prerequisites

- [X] T004 Define relations, enums, indexes and uniqueness in packages/prisma/schema.prisma per data-model.md — MoveExport.ownerId, MoveExport.createdAt, MoveExport.expiresAt, MoveExport.state, MoveExport.byteSize, MoveExport.private object ID, MoveExport.token digest, MoveExport.encrypted token, MoveExport.activeOwnerId, MoveOutbox.operation key, MoveOutbox.kind, MoveOutbox.record ID, MoveOutbox.delivery state, MoveOutbox.timestamps.
- [X] T005 Add review and ownership records to packages/prisma/schema.prisma per data-model.md — MoveImport.route, MoveImport.batchId, MoveImport.starterId, MoveImport.anonymous session digest, MoveImport.targetId, MoveImport.source identity, MoveImport.masked label, MoveImport.createdAt, MoveImport.state, MoveImport.current revision, MoveImport.retention deadline, MoveImport.parent retry reference, MoveRevision.importId, MoveRevision.revision, MoveRevision.encrypted object and URL handles, MoveRevision.normalized digest, MoveRevision.policy version, MoveRevision.actual counts, MoveRevision.conflict fingerprint, MoveRevision.reviewed choices, MoveRevision.approval time.
- [X] T006 Add checkpoint and reconciliation keys in packages/prisma/schema.prisma per data-model.md — MoveAttempt.importId, MoveAttempt.attempt number, MoveAttempt.revision, MoveAttempt.actor, MoveAttempt.lease, MoveAttempt.fencing generation, MoveAttempt.timestamps, MoveStage.importId, MoveStage.attempt number, MoveStage.revision, MoveStage.actor, MoveStage.lease, MoveStage.fencing generation, MoveStage.timestamps, MoveStage.stage name, MoveStage.status, MoveStage.counts, MoveStage.safe warnings, MoveStage.recovery code, MoveMapping.targetId, MoveMapping.source origin, MoveMapping.source user ID, MoveMapping.entity kind, MoveMapping.source ID, MoveMapping.destination ID, MoveMapping.assigned name, MoveMapping.last applied digest, MoveMapping.source snapshot time. Generate packages/prisma/migrations/20261224000000_account_move/migration.sql and regenerate Prisma client.
- [X] T007 [P] Register Account Move in packages/features/flags/config.ts and expose it at Admin → Features. Implement release defaults and explicit override precedence in packages/features/account-move/policy.ts per FR-001, blocking starts, confirmations and retries while allowing committed work, reports, deletion and expiry.
- [X] T008 [P] Implement random private handles, authenticated streaming encryption, atomic publication and retryable orphan cleanup in packages/features/account-move/storage.ts.
- [X] T009 [P] Define shared Zod schemas for every v1 entry and nested portable field in packages/features/account-move/bundle.ts per contracts/bundle.md. Classify every User field by read/write policy in packages/features/account-move/profileFields.ts.
- [X] T010 [P] Implement shared session, CSRF, rate, no-store, safe error and log redaction controls per contracts/web.md in packages/features/account-move/webPolicy.ts including proxy query suppression configuration in specs/001-account-move/quickstart.md.
- [X] T011 Implement select-only persistence in packages/features/account-move/repository.ts and transactional job/mail intents with stable delivery keys and uncertain-send reconciliation in packages/features/account-move/outbox.ts. Register bounded ID-only dispatch and periodic recovery in packages/features/tasker/tasks/index.ts and packages/features/tasker/api/cron.ts.

**Checkpoint** Deploy on disposable PostgreSQL and verify override precedence, private worker handoff and idempotent dispatch before story work.

## Phase 3: User Story 1 — Take a personal export (P1) 🎯 MVP

**Goal and independent test** Export one of two team-visible hosts, leave settings and return via mail. Inspect seven owner-only entries, download twice anonymously and verify replacement, deletion and expiry independently.

### Tests

- [X] T012 [P] [US1] Cover v1 structure, exhaustive User classification, mixed ownership, answers, recurrence, all statuses and inclusive cutoff boundaries in packages/features/account-move/export.test.ts.
- [X] T013 [P] [US1] Cover owner-only management, ready mail, stale workers, repeat bearer access, uniform denial and eventual purge in apps/web/playwright/account-move-export.e2e.ts.

### Implementation

- [X] T014 [P] [US1] Page a consistent owner-filtered snapshot in packages/features/account-move/snapshot.ts per contracts/bundle.md and data-model.md Booking.userId. Include translated personal events, absolute images and hosted bookings from the inclusive 24 UTC month cutoff through all future dates. Strip foreign details and excluded secrets.
- [X] T015 [P] [US1] Sign identity assertions separately from editable lists and wrap compatible personal encryptedKey values using CREDENTIALS and the versioned transfer envelope from research.md in packages/features/account-move/transfer.ts. Emit reconnect reasons for unavailable connections.
- [X] T016 [US1] Serialize creation, revoke previous slots immediately, generate protected random tokens and queue builds and cleanup in packages/features/account-move/exportService.ts. Handle deletion and scheduled expiry per data-model.md MoveExport.activeOwnerId and MoveExport.expiresAt.
- [X] T017 [US1] Stream validated ZIP entries and counts to storage in packages/features/account-move/exportWorker.ts. Register in packages/features/tasker/tasks/index.ts, conditionally publish size or failure, discard stale output and enqueue one settings-only ready email.
- [X] T018 [P] [US1] Mount viewer.accountMove owner create/current/delete/copy operations in packages/trpc/server/routers/viewer/accountMove.ts and packages/trpc/server/routers/viewer/_router.ts using session identity only.
- [X] T019 [P] [US1] Stream attachment after fresh digest, readiness, slot and expiry checks in apps/web/app/api/account-move/download/route.ts per contracts/web.md including no-referrer and uniform 404.
- [X] T020 [US1] Link My account to apps/web/app/(use-page-wrapper)/settings/my-account/move-account/page.tsx with polling, lifecycle details, create/replace/delete, download and copy warnings covering sensitive records and app access. Localize UI and mail in packages/i18n/locales/en/common.json.

## Phase 4: User Story 2 — Move into an existing account and resume safely (P1)

**Goal and independent test** Preview a prepared file, cancel, confirm by link, interrupt after schedules and replay identical and newer snapshots. Verify identity, mapped appointments, local assets and live integrations after cutover with no duplicate writes or outbound booking effects.

### Tests

- [X] T021 [P] [US2] Exercise edited subsets, actual counts, malformed ZIP cases and both byte limits per contracts/bundle.md in packages/features/account-move/archive.test.ts.
- [ ] T022 [P] [US2] Exercise contracts/web.md status codes, flag and actor checks, stale review, redirect policy with bypass off, safe diagnostics and retention clock in packages/features/account-move/preview.test.ts.
- [ ] T023 [P] [US2] Inject stage failures, competing leases, UID and name races, replay, omissions and older snapshots against PostgreSQL in packages/features/account-move/apply.integration.test.ts. Assert rollback, stable IDs and zero mail, SMS, webhook or calendar creates.
- [ ] T024 [P] [US2] Automate quickstart.md trials 3–5 in apps/web/playwright/account-move-import.e2e.ts with controlled providers, source shutdown and all attendee link types.

### Implementation

- [X] T025 [P] [US2] Stream uploads and downloaded archives through bounded staging in packages/features/account-move/archive.ts enforcing every entry, CRC, expansion, schema and count rule in contracts/bundle.md.
- [X] T026 [P] [US2] Extend packages/lib/ssrfProtection.ts for pinned connections and implement shared per-hop origin, private HTTP exception, redirect, pagination, timeout, byte and key protections in packages/features/account-move/download.ts. Return only status and safely classified redacted prefix per contracts/web.md.
- [X] T027 [P] [US2] Build shared preview/apply reconciliation in packages/features/account-move/reconcile.ts per data-model.md MoveMapping.destination ID, MoveMapping.assigned name and MoveMapping.source snapshot time. Check ownership, prefer saved maps then owned personal slug, allocate first free suffix from -2 and reject stale overwrites.
- [X] T028 [US2] Persist immutable normalized reviews, encrypted inputs and per-section actual totals, creates, updates, skips, conflicts and renames in packages/features/account-move/preview.ts. Bind settings to viewer, purge cancellation and lock/recheck digest, policy, actor, choices and conflicts before queuing once or returning revised review.
- [ ] T029 [US2] Register packages/features/account-move/importWorker.ts in packages/features/tasker/tasks/index.ts. Serialize by target with expiring fenced leases. Run T030–T036 in order, recheck conflicts under lock, pause on drift, commit each stage with mappings, counts and checkpoint, record failures separately after rollback.
- [X] T030 [P] [US2] Apply portable settings and reviewed username in packages/features/account-move/stages/profile.ts preserving existing email, verification, sign-in, access and locks. Use local image placeholders.
- [X] T031 [P] [US2] Map owned schedules, availability, overrides, default, travel and absences with local reasons in packages/features/account-move/stages/schedules.ts.
- [X] T032 [P] [US2] Upsert personal events in place with mapped schedules, translations, questions, locations and limits in packages/features/account-move/stages/events.ts. Defer app fields and warn on unresolved links.
- [ ] T033 [P] [US2] Validate provider identity, grants and envelope bindings, require destination keyring encryption, map selections and destinations and resolve deferred metadata atomically in packages/features/account-move/stages/apps.ts. Warn and offer reconnect on incompatibility.
- [X] T034 [P] [US2] Directly reconcile data-model.md Booking.uid and Booking.userId in packages/features/account-move/stages/bookings.ts. Skip foreign/unowned matches privately, replace owned times, status, attendees, answers, mapped references and event together, detach missing events with warning, preserve series, iCal and link IDs, omissions and external events. Bypass booking workflows.
- [X] T035 [P] [US2] Fetch photos, banners and event images before transactions, decode and re-encode via packages/lib/server/imageUtils.ts, publish local pointers atomically and sweep orphans in packages/features/account-move/stages/images.ts. Warn with retryable placeholders on failure.
- [X] T036 [P] [US2] Map subscriptions by source identity and event in packages/features/account-move/stages/subscriptions.ts per data-model.md Webhook.active. Preserve unrelated same-address subscriptions on replay.
- [ ] T037 [US2] Implement starter/admin authorization, masked reports, attempt history and target-bound retry in packages/features/account-move/reports.ts. Resume incomplete or selected warned work, re-review replacements and recompute dependents. Schedule purge in packages/features/tasker/api/cron.ts per data-model.md MoveImport.retention deadline including failures and transient late replacements.
- [X] T038 [US2] Wire streamed preview and explicit confirmation in apps/web/app/api/account-move/preview/route.ts and apps/web/app/api/account-move/confirm/route.ts. Mount viewer.accountMove polling, cancel, report, paginated list and retry in packages/trpc/server/routers/viewer/accountMove.ts per contracts/web.md.
- [X] T039 [US2] Link My account to apps/web/app/(use-page-wrapper)/settings/my-account/import/page.tsx and implement shared file/link, review, cancel, progress, history, stage counts, warnings and replacement actions in apps/web/modules/account-move/Review.tsx. Localize in packages/i18n/locales/en/common.json.

## Phase 5: User Story 3 — Join by moving (P2)

**Goal and independent test** Use trusted and edited evidence, an existing email and closed registration. Verify session ownership, password, verification fallback and Bookings destination.

- [X] T040 [P] [US3] Cover contracts/web.md signup gates, proof replay, session mismatch and email races in packages/features/account-move/signup.test.ts.
- [ ] T041 [P] [US3] Automate file/link signup, verification fallback, registered-address guidance and report ownership in apps/web/playwright/account-move-signup.e2e.ts.
- [X] T042 [US3] Implement expiring HttpOnly binding, both registration switches, signup rate/password policy and hashing in packages/features/account-move/signup.ts. Verify trusted issuer assertion plus matching verified identity session per research.md, otherwise require normal email verification.
- [X] T043 [US3] Wire signup checks into apps/web/app/api/account-move/preview/route.ts and apps/web/app/api/account-move/confirm/route.ts. Atomically create a normal user, preserve source lock, bind unused email, checkpoint and transfer report ownership in packages/features/account-move/stages/profile.ts. Stop on collision and reuse bound target on retry.
- [X] T044 [US3] Offer file/link below open signup in apps/web/modules/signup-view.tsx. Integrate shared review, sign-in guidance, authorized session establishment, onboarding completion and post-processing Bookings redirect in apps/web/modules/account-move/Signup.tsx with packages/i18n/locales/en/common.json.

## Phase 6: User Story 4 — Onboard a practice (P2)

**Goal and independent test** Submit 31 mixed-access accounts plus an invalid entry. Retry and set passwords. Verify independent success, unchanged locks, single invitations and denial to ordinary users.

- [X] T045 [P] [US4] Cover contracts/web.md batch ownership, revoked admin privileges, duplicate emails and mail redelivery in packages/features/account-move/batch.integration.test.ts.
- [ ] T046 [P] [US4] Automate quickstart.md trial 6 batch and global report checks in apps/web/playwright/account-move-admin.e2e.ts.
- [X] T047 [US4] Issue server batch IDs and isolate each file/link preview, explicit role and lock approval, confirmation and outcome in packages/features/account-move/batch.ts. Wire both apps/web/app/api/account-move/preview/route.ts and apps/web/app/api/account-move/confirm/route.ts with instance-admin checks.
- [X] T048 [US4] Recheck admin authority at privileged writes in packages/features/account-move/stages/profile.ts. Atomically bind only new unique accounts with reviewed access, checkpoint and one setup outbox intent. Reuse packages/trpc/server/routers/viewer/admin/sendPasswordReset.handler.ts mail pattern in packages/features/account-move/invitation.ts and preserve locks through password setup.
- [X] T049 [P] [US4] Add admin-guarded multi-entry review and independent progress under Users in apps/web/app/(use-page-wrapper)/settings/admin/users/import/page.tsx and link from apps/web/app/(use-page-wrapper)/settings/admin/users/page.tsx.
- [X] T050 [P] [US4] Add admin-only paginated global reports and original-target retries in apps/web/app/(use-page-wrapper)/settings/admin/account-moves/page.tsx with route, masked source, target and status. Register Admin navigation and localize both screens in packages/i18n/locales/en/common.json.

## Phase 7: User Story 5 — Bring a Cal.com account (P2)

**Goal and independent test** Compare paginated hosted and custom fixtures with preview and report. Reject invalid keys without writes or key retention and verify fresh-key recovery.

- [X] T051 [P] [US5] Cover pinned endpoint versions, status groups, details, duplicates, team visibility and reconnect classification in packages/features/account-move/calcom.test.ts using research.md fixtures.
- [ ] T052 [P] [US5] Exercise contracts/web.md default/custom origins, redirect refusal, key disposal, retry and common review in apps/web/playwright/account-move-calcom.e2e.ts.
- [X] T053 [US5] Collect /me, schedules, event types and bookings with research.md versions via shared transport in packages/features/account-move/calcom.ts. Page, deduplicate, resolve details, filter owner and normalize available fields to v1 with mandatory identified versus unknown reconnect guidance.
- [X] T054 [US5] Bind collection to viewer in apps/web/app/api/account-move/preview/route.ts with request-memory-only key. Use shared validation and confirmation, persist safe warnings and require fresh key for recollection in packages/features/account-move/reports.ts.
- [X] T055 [US5] Add From Cal.com with https://api.cal.com/v2 default, custom base, disposable key input and reconnect/retry guidance in apps/web/modules/account-move/Review.tsx and packages/i18n/locales/en/common.json.

## Phase 8: Polish & cross-cutting concerns

- [X] T056 Instrument export creation/download, route totals, stage timings, median duration, retry share and separate native versus upstream 14-day reconnect cohorts in packages/features/account-move/metrics.ts and wire export/import workers, download and connection completion. Track 30-day transferred booking misses at apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx without sensitive payloads or raw identifiers.
- [ ] T057 Verify source shutdown, historical links and new Google, Outlook, CalDAV, Zoom and Stripe sandbox bookings per specs/001-account-move/quickstart.md. Audit reports, proxy logs and telemetry for leaks and benchmark bounded workers at configured limits.
- [X] T058 Run focused UTC Vitest, approved focused Playwright journeys, Biome on changed files and yarn type-check:ci --force per specs/001-account-move/quickstart.md. Record outcomes and outstanding beta measurements against SC-001–007 including five-person comprehension and day 14/30 observations.
- [X] T059 Verify beta default off on 2027-02-22 and ship the unset default on with v6.5 on 2027-04-05 in packages/features/flags/config.ts. Confirm seeded defaults and explicit overrides remain distinguishable across upgrade.

## Dependencies & execution order

Setup → foundation → {US1, US2} → {US3, US4, US5} → polish. Only US2 blocks the P2 stories. US2 uses prepared archives and the research envelope contract independently of US1. Integrate the two P1 stories before end-to-end cutover trials.

Run T001 before T002/T003, then T004–T006 in order, T007–T010 together and T011 last. Within each story establish failing acceptance coverage first. Serialize shared router, profile, translation and Tasker edits across branches. Stage modules can be authored independently against T029, but must execute in numerical order.

## Parallel examples by story

| Story | Independent work |
|---|---|
| US1 | T014 snapshot alongside T015 envelope, then T018 and T019 after T017 |
| US2 | T025 archive, T026 transport and T027 reconciliation together, then T030–T036 after T029 |
| US3 | T040 service cases alongside T041 browser journey |
| US4 | T045 persistence alongside T046 browser journey, then T049 and T050 after T048 |
| US5 | T051 response fixtures alongside T052 browser journey |

## Implementation strategy

Deliver US1 as the export MVP after the foundation checkpoint. Validate revocation before enabling downloads. Add US2 for the first complete native move and verify replay before extending account creation. Deliver each P2 route separately against the shared review and worker interfaces. Run the corresponding independent trial at every increment and collect release metrics as each cohort matures.
