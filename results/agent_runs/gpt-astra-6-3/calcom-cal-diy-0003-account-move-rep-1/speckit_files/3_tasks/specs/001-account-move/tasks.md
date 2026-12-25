# Tasks: Account Move

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [persistence](data-model.md), [bundle](contracts/bundle.md), [web](contracts/web.md) and [validation guide](quickstart.md).

## Format: `[ID] [P?] [Story] Description`

Paths are repository-relative. [P] identifies work that can overlap within the indicated phase once its prerequisites are met. Run each story's contract checks against fixtures before integration. Use the focused suites specified by the plan.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Confirm implementation approvals for dependency, schema and cross-package work per AGENTS.md, then declare streaming fflate 0.8.2 in `packages/features/package.json` and update `yarn.lock`.
- [ ] T002 Configure two isolated databases, keyrings, private shared storage, controlled clock, authenticated cron and recording delivery sinks following `specs/001-account-move/quickstart.md`. Provide synthetic overlapping hosts in `packages/features/account-move/fixtures.ts`.

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T003 [P] Register account-move in `packages/features/flags/config.ts` for Admin Features and resolve global overrides via `packages/features/flags/features.repository.ts`. Default off for February beta and on with v6.5, preserving explicit false.
- [ ] T004 [P] Model export, batch and delivery in `packages/prisma/schema.prisma` per data-model.md MoveExport.ownerId, MoveExport.activeOwnerId, MoveExport.status, MoveExport.createdAt, MoveExport.expiresAt, MoveExport.tokenDigest, MoveExport.sealedLinkMaterial, MoveExport.blobKey, MoveExport.size, MoveExport.safeError, MoveBatch.adminId, MoveBatch.createdAt, MoveBatch.childImports, MoveDelivery.purpose, MoveDelivery.exportId, MoveDelivery.newAccountId, MoveDelivery.deliveryState and MoveDelivery.providerReceipt. Enforce purpose-specific uniqueness despite nullable keys.
- [ ] T005 Model intake in `packages/prisma/schema.prisma` per data-model.md MoveImport.batchId, MoveImport.batchRowNumber, MoveImport.path, MoveImport.starterId, MoveImport.signupSessionDigest, MoveImport.targetId, MoveImport.sourceKind, MoveImport.protectedBlob, MoveImport.sealedURL, MoveImport.transferMaterial, MoveImport.maskedLabel, MoveImport.sourceNamespace, MoveImport.snapshotDigest, MoveImport.reviewRevision, MoveImport.approvedDecisions, MoveImport.status, MoveImport.createdAt, MoveImport.purgeAt, MoveImport.leaseGeneration and MoveImport.leaseDeadline. Enforce batch row uniqueness.
- [ ] T006 Define progress and deduplication in `packages/prisma/schema.prisma` per data-model.md MoveAttempt.importId, MoveAttempt.sequence, MoveAttempt.mode, MoveAttempt.start, MoveAttempt.end, MoveAttempt.state, MoveAttempt.failureCode, MoveStep.attemptId, MoveStep.ordinal, MoveStep.status, MoveStep.counts, MoveStep.safeWarningCodes, MoveStep.timestamps, MoveStep.checkpoint, MoveMapping.targetId, MoveMapping.sourceNamespace, MoveMapping.entityKind, MoveMapping.sourceId, MoveMapping.localId and MoveMapping.resolvedSlug.
- [ ] T007 Generate and inspect `packages/prisma/migrations/20261224000000_account_move/migration.sql`, verify composite constraints, opaque IDs and UTC timestamps on a disposable database and run yarn prisma generate.
- [ ] T008 [P] Implement flag, principal, owner and admin guards, CSRF checks, intake throttling and sensitive logging exclusions in `packages/features/account-move/policy.ts`. Allow cleanup, deletion and confirmed work while disabled. Map safe ErrorWithCode failures to TRPCError only at router boundaries.
- [ ] T009 [P] Implement authenticated encrypted streaming storage, sealed secrets, atomic publication and orphan cleanup in `packages/features/account-move/storage.ts` for both web and workers.
- [ ] T010 [P] Define shared versioned Zod schemas for all seven documents, source IDs, offset timestamps, zones and sanitized nested fields per contracts/bundle.md in `packages/features/account-move/bundle.ts`.
- [ ] T011 Register ID-only dispatch in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`. Add bounded processing, periodic missed-job recovery and cleanup in `packages/features/tasker/tasks/accountMove.ts`.
- [ ] T012 Implement durable mail dispatch in `packages/features/account-move/delivery.ts` using intent IDs for provider deduplication and reconciliation before resending uncertain deliveries.

**Checkpoint** Verify migrations, worker access to private storage and explicit feature overrides before enabling any entry path.

## Phase 3: User Story 1 - Take my account with me (P1) 🎯 MVP

**Goal** Give owners a portable private export.

**Independent test** Close the tab after requesting one host's export. Inspect all sections and ready mail, download twice anonymously and verify revocation.

### Tests for User Story 1

- [ ] T013 [P] [US1] Cover contracts/bundle.md with two overlapping hosts, scoped answers, all statuses, cutoff boundaries, schema drift and secret exclusions in `packages/features/account-move/bundle.test.ts`.
- [ ] T014 [P] [US1] Cover contracts/web.md export operations, owner isolation, disabled mode, replacement during work, bad tokens, repeated downloads, expiry, deletion and single readiness delivery in `apps/web/playwright/account-move/export.spec.ts`.

### Implementation for User Story 1

- [ ] T015 [P] [US1] Read a consistent owner snapshot via explicit Prisma selects in `packages/features/account-move/exportSnapshot.ts`. Apply FR-004 including Booking.userId, 24 calendar months plus future bookings, linked answers, absolute images and portable profile allowlist. Leave source unchanged.
- [ ] T016 [P] [US1] Implement grant envelopes in `packages/features/account-move/transfer.ts` using only owned encryptedKey via keyring, fresh export key, per-record nonce and bound context per research.md. Flag legacy grants for reconnection and support optional signed email assertions in `packages/features/account-move/proof.ts`.
- [ ] T017 [US1] Implement atomic owner replacement, pending/ready/failed transitions, streaming ZIP with manifest counts and active unexpired publication with mail intent in `packages/features/account-move/exportService.ts`. Wire generation and seven-day revocation, secret removal and retried file cleanup into `packages/features/tasker/tasks/accountMove.ts`.
- [ ] T018 [US1] Register guarded create, status, delete and copy operations in `packages/trpc/server/routers/viewer/_router.tsx` with safe projections and owner recovery code access. Generate fragment-only bearer and transfer material.
- [ ] T019 [P] [US1] Stream owner or digest-authorized downloads in `apps/web/app/api/account-move/download/route.ts` with active and time checks and uniform denial. Strip fragments before token POST in `apps/web/app/account-move/download/page.tsx`, suppress caching, analytics and referrers.
- [ ] T020 [P] [US1] Add guarded polling, download, recovery code, copy warning and delete controls in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx`. Link from My account and localize UI, flag and ready email in `packages/i18n/locales/en/common.json`.

## Phase 4: User Story 2 - Resume scheduling and preserve attendee access (P1)

**Goal** Review and restore a file or link to the signed-in account without disrupting appointments.

**Independent test** Use prepared bundles, abandon preview, interrupt and resume, repeat by link and refresh a booking. Verify original links, local images, grants and silent delivery sinks.

### Tests for User Story 2

- [ ] T021 [P] [US2] Exercise contracts/bundle.md archive rejection matrix, subsets and unsafe relationships plus contracts/web.md chunked limits, redirects, trusted origins, timeouts and redaction without policy bypass in `packages/features/account-move/intake.test.ts`.
- [ ] T022 [P] [US2] Exercise confirmation drift, rollback, stale leases, competing retries, newer copies, foreign UIDs, protected fields, disabled subscriptions, purge and zero side effects in `packages/features/account-move/restore.integration-test.ts`.
- [ ] T023 [P] [US2] Cover contracts/web.md file/link review, abandonment, conflict choices, report, rerun and original same-domain booking, cancel and reschedule eligibility in `apps/web/playwright/account-move/restore.spec.ts`.

### Implementation for User Story 2

- [ ] T024 [P] [US2] Wrap `packages/lib/ssrfProtection.ts` in `packages/features/account-move/remote.ts` with per-hop address pinning, exact trusted private HTTP origin and range exceptions, metadata denial, keyed origin restrictions, five redirects, 60-second body deadline and 200 MB default response cap. Limit diagnostics to status and 1024 safe redacted bytes.
- [ ] T025 [P] [US2] Implement streamed ZIP validation in `packages/features/account-move/archive.ts` per contracts/bundle.md including CRC, path, duplicate key, compressed and expanded limits, IDs, counts and section errors. Permit empty subsets and skip orphan bindings with warnings.
- [ ] T026 [US2] Stage immutable encrypted snapshots via `apps/web/app/api/account-move/intake/route.ts` and `packages/features/account-move/intake.ts`. Parse fragments locally, POST bearer only to approved source, enforce configurable 200 MB actual file/pull limit and retain masked labels.
- [ ] T027 [US2] Build section diffs in `packages/features/account-move/review.ts` for creates, updates, skips, warnings, conflicts and renames. Resolve numbered usernames, mapped types then owned slug matches then distinct suffixes from -2. Preview missing-code grant skips. Bind principal, session target or reservation, digest and outcome to revision.
- [ ] T028 [US2] Implement locked confirmation, drift re-review, target serialization, fenced leases, bounded backoff and ordered atomic step commits in `packages/features/account-move/runner.ts`. Recheck facts and mapped ownership, commit counts and mappings together, record failures after rollback and preserve omissions.
- [ ] T029 [P] [US2] Implement versioned profile updates preserving identity, authentication, role and lock in `packages/features/account-move/profile.ts` and remap schedules, rules, overrides, travel, absences and defaults in `packages/features/account-move/schedules.ts`.
- [ ] T030 [P] [US2] Persist reviewed slug choices, translations and mapped schedule relations in `packages/features/account-move/eventTypes.ts`. Preserve distinct disabled subscriptions by mapping and revalidate on activation in `packages/features/account-move/webhooks.ts`.
- [ ] T031 [P] [US2] Require successful destination encryption in `packages/features/credentials/services/CredentialDataService.ts`. Validate envelopes, provider payloads and endpoints, map grants, calendar selections and event settings and warn on unavailable connections in `packages/features/account-move/apps.ts`.
- [ ] T032 [P] [US2] Directly upsert hosted bookings in `packages/features/account-move/bookings.ts`. Reject foreign UID collisions generically, replace owned child sets and times/status, remap chains, seats, recurrence and existing references, preserve management IDs and use null with warning for missing types. Bypass lifecycle dispatch and provider writes.
- [ ] T033 [P] [US2] Stage validated local Avatar copies for photos, banners and event images in `packages/features/account-move/images.ts`. Switch references atomically, retain local fallback or placeholder and sweep orphans.
- [ ] T034 [US2] Wire the seven steps in data-model.md order into `packages/features/account-move/runner.ts` and `packages/features/tasker/tasks/accountMove.ts`. Resume from checkpoints or repeat with stable target and maps. Recheck links, renew review from profile for changed content and purge inputs and secrets after 30 days including abandoned previews while retaining safe history.
- [ ] T035 [US2] Register preview, confirm, polling, starter reports and reruns in `packages/trpc/server/routers/viewer/_router.tsx`. Reauthorize each action and expose only masked sources, step counts, warnings, safe failures and fresh-input requests.
- [ ] T036 [US2] Link guarded My account Import in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` to reusable source, review and report controls in `packages/features/account-move/MoveImport.tsx`. Include optional recovery code, renewed review and resume/repeat actions. Localize in `packages/i18n/locales/en/common.json`.

## Phase 5: User Story 3 - Join a new instance (P2)

**Goal** Create one account through reviewed signup.

**Independent test** Try trusted, edited, unverified and existing emails plus closed signup. Check verification, ownership and Bookings landing.

### Tests for User Story 3

- [ ] T037 [P] [US3] Cover contracts/web.md signup session expiry, challenge replay, edited claims and confirmation races in `packages/features/account-move/signup.test.ts`.
- [ ] T038 [P] [US3] Cover both sources, password, registration gates, email behavior and report access in `apps/web/playwright/account-move/signup.spec.ts`.

### Implementation for User Story 3

- [ ] T039 [US3] Add signup profile transaction in `packages/features/account-move/signup.ts` and integrate with `packages/features/account-move/profile.ts`. Hash new password, reserve available username, redirect duplicate emails to sign-in/import, assign ordinary privileges and transfer target/report once. Require pinned issuer proof plus fresh session-bound presenter challenge or normal verification.
- [ ] T040 [US3] Register short-lived HttpOnly session procedures in `packages/trpc/server/routers/publicViewer/_router.tsx` and authorize `apps/web/app/api/account-move/intake/route.ts` with existing signup validation, rate limits, challenge and registration checks through confirmation without invite bypass.
- [ ] T041 [US3] Show Bring your account below open signup in `apps/web/modules/signup-view.tsx`, reuse preview, require password at confirmation and route successful authenticated movers to Bookings. Localize in `packages/i18n/locales/en/common.json`.

## Phase 6: User Story 4 - Onboard a practice (P2)

**Goal** Let instance admins approve and retry independent account moves.

**Independent test** Mix 31 valid rows with invalid and duplicate entries. Verify approved roles, locks, one setup mail each and isolated retry. Deny ordinary users.

### Tests for User Story 4

- [ ] T042 [P] [US4] Cover contracts/web.md batch authorization, duplicate races, delivery reconciliation and stable targets in `packages/features/account-move/batch.integration-test.ts`.
- [ ] T043 [P] [US4] Exercise mixed file/link rows, explicit approvals, locked password setup and admin-only history and retry in `apps/web/playwright/account-move/batch.spec.ts`.

### Implementation for User Story 4

- [ ] T044 [US4] Implement independent row staging, batch and database duplicate detection, explicit role/lock approval and bounded dispatch in `packages/features/account-move/batch.ts`. Integrate atomic new user, target and standard setup intent in `packages/features/account-move/profile.ts`. Preserve locks through reset and sign-in.
- [ ] T045 [US4] Guard batch intake in `apps/web/app/api/account-move/intake/route.ts` and register admin batch, all-import reports and individual reruns in `packages/trpc/server/routers/viewer/_router.tsx` with original path authority checks.
- [ ] T046 [US4] Add Import accounts to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/page.tsx` and guarded history to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` with row approvals, masked path/source, reports and Re-run. Localize in `packages/i18n/locales/en/common.json`.

## Phase 7: User Story 5 - Move from Cal.com (P2)

**Goal** Review four scheduling sections using a temporary key.

**Independent test** Exercise hosted and self-hosted sources, rejected then valid keys, reconnection guidance and fresh-key retry.

### Tests for User Story 5

- [ ] T047 [P] [US5] Cover contracts/web.md resource versions, pagination, cross-origin denial and key disposal on every exit in `packages/features/account-move/calcom.test.ts`.
- [ ] T048 [P] [US5] Verify rejected credentials leave no changes, four-section review and fresh-key rerun in `apps/web/playwright/account-move/calcom.spec.ts`.

### Implementation for User Story 5

- [ ] T049 [US5] Implement versioned paginated me, schedules, event types and hosted booking adapters in `packages/features/account-move/calcom.ts`. Use shared remote policy, normalize into encrypted staging and report known apps and unknown coverage.
- [ ] T050 [US5] Add authenticated in-request retrieval in `apps/web/app/api/account-move/calcom/route.ts`. Bind to signed-in target, discard key on all exits, suppress logs and require fresh key and review for retries.
- [ ] T051 [US5] Add From Cal.com with editable https://api.cal.com/v2 default, safe resubmission and mandatory reconnection guidance in `packages/features/account-move/MoveImport.tsx` and `packages/i18n/locales/en/common.json`.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T052 [P] Instrument export creation/download, confirmed imports by path, median duration, retry share and step timings in `packages/features/account-move/metrics.ts` and corresponding service calls. Join Cal.diy reconnections at 14 days and moved booking misses at 30 days via keyed UID fingerprints before lookup including absent rows. Emit aggregates only.
- [ ] T053 Audit planted secret markers across logs, reports and telemetry, flag shutdown, expiry and worker recovery with `packages/features/account-move/privacy.integration-test.ts` against all paths.
- [ ] T054 Run focused UTC Vitest, Biome on changed files, forced CI type check and focused Playwright commands from `specs/001-account-move/quickstart.md`. Verify offline images and read-only Google, Outlook, CalDAV, Zoom and Stripe probes.
- [ ] T055 Record hosted and self-hosted results for all four named trials in `specs/001-account-move/quickstart.md`. Compare timing, comprehension, reconnections, original links, isolation, side effects and batch counts against SC-001–006 in `specs/001-account-move/spec.md` before rollout.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → (US3 ∥ US4 ∥ US5) → Polish. US2 can use prepared fixtures once shared transfer support exists. US3–US5 each need US2 only. Serialize shared router, profile, intake, component and translation edits. Run each phase's independent test before declaring it complete.

## Parallel Examples

### Parallel Example: User Story 1

Run the bundle and export journey checks together, then develop snapshot and envelope support independently.

### Parallel Example: User Story 2

Split network and archive validation, then distribute step modules after the runner contract is ready.

### Parallel Example: User Story 3

Develop session proof checks alongside the signup journey.

### Parallel Example: User Story 4

Develop database delivery checks alongside the mixed batch journey.

### Parallel Example: User Story 5

Develop response fixture checks alongside the browser journey.

## Implementation Strategy

Deliver US1 as the export MVP behind the flag. Add US2 for the first end-to-end move, then integrate each P2 path separately. Keep reviews below 500 changed code lines and ten code files by splitting persistence, services and UI. Keep release defaults separate from operator overrides.

## Notes

Persistence citations use camelCase for descriptive fields in data-model.md. The child row number belongs to MoveImport under MoveBatch. Keep business logic in services and use direct type-safe imports. Never select credential.key or edit generated files.
