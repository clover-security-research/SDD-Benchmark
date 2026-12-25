---

description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec's success criteria SC-005 to SC-008 are defined as test results, and the plan and repository rules require 80% coverage of new code. Within a phase, write the test tasks first and see them fail.

**Organization**: Tasks are grouped by user story. Stories 1 to 4 are all P1 and build one complete move; stories 5 to 8 add to it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks of its group (different files), once any tasks named in "depends on" are done
- **[Story]**: The user story the task belongs to
- F, R and FR numbers refer to findings and decisions in research.md and requirements in spec.md
- "Per `data-model.md`" means the field rules there are binding and are not repeated here

## Path Conventions

- `AM/` = `packages/features/account-move/`
- `TRPC/` = `packages/trpc/server/routers/viewer/accountMove/`
- `WEB/` = `apps/web/modules/account-move/`
- `SETTINGS/` = `apps/web/app/(use-page-wrapper)/settings/`
- Unit tests are `*.test.ts` beside the source; database tests are `*.integration-test.ts`

## Rules for every task

- Prisma only in repositories, with `select`. Services are wired through `moduleLoader` in `AM/di/`; a task that adds a service or repository also adds its module, token and container getter.
- Nothing in `packages/features` imports from `@calcom/trpc` or `apps/web`; nothing in `packages/app-store` imports from `@calcom/features`.
- `ErrorWithCode` outside tRPC. No secret, token, URL or bundle text in logs, errors or job payloads.
- UI and email text goes to `packages/i18n/locales/en/common.json`. Several tasks append to that file, so merge those edits one at a time.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration, switch and slice skeleton

- [ ] T001 Add `yazl` and `yauzl` (and their `@types` packages) to `packages/features/package.json` and update `yarn.lock`; mention the new dependencies for review in the PR (R3)
- [ ] T002 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200) and `ACCOUNT_MOVE_SIGNUP_ALLOWED_HOSTS` (default empty) to `.env.example` and to `globalEnv` in `turbo.json`
- [ ] T003 [P] Add the `account-move` flag to `packages/features/flags/config.ts` and to `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts`, and seed it as disabled in a new migration `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql` (FR-062)
- [ ] T004 [P] Create `AM/di/tokens.ts` and register it in `packages/features/di/tokens.ts`
- [ ] T005 [P] Create `AM/lib/bundle/limits.ts` with every limit in contracts/bundle-format.md, reading `ACCOUNT_MOVE_MAX_BUNDLE_MB` and rejecting invalid values

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hardening of existing code, tables, file storage, secrets, background jobs, bundle format

**⚠️ CRITICAL**: The two hardening fixes must be merged before any import can write bookings

### Hardening of existing code

- [ ] T006 [P] Limit series cancellation in `packages/features/bookings/lib/handleCancelBooking.ts` to bookings with the same `eventTypeId` as the cancelled one, in both the `updateMany` and the query that follows it, not by owner (F6, R7). Add a case to `packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts` where another event type shares the `recurringEventId`
- [ ] T007 [P] Accept only type `daily_video` in `packages/features/get-cal-video-reference.ts`, and check that its callers `apps/web/lib/video/[uid]/getServerSideProps.ts` and `apps/web/app/api/video/guest-session/route.ts` handle a missing reference; extend `packages/features/get-cal-video-reference.test.ts` (F8, R8)

### Schema

- [ ] T008 Add the export and file models to `packages/prisma/schema.prisma`, per `data-model.md`: `AccountExport.id`, `AccountExport.userId`, `AccountExport.status`, `AccountExport.tokenHash`, `AccountExport.sealedToken`, `AccountExport.sealedBundleKey`, `AccountExport.salt`, `AccountExport.summary`, `AccountExport.createdAt`, `AccountExport.readyAt`, `AccountExport.expiresAt`; `AccountExport.leaseToken`, `AccountExport.leaseExpiresAt`, `AccountExport.attempts`; `File.id`, `File.exportId`, `File.importId`, `File.sizeBytes`, `File.sha256`, `File.completedAt`, `File.deleteAfter`; `Chunk.(fileId, index)`, `Chunk.data`. "File" and "Chunk" are the models `AccountMoveFile` and `AccountMoveFileChunk`
- [ ] T009 Add `AccountImport` to `packages/prisma/schema.prisma`, per `data-model.md`: `AccountImport.id`, `AccountImport.wayIn`, `AccountImport.status`, `AccountImport.targetUserId`, `AccountImport.startedByUserId`, `AccountImport.batchId`, `AccountImport.claimHash`, `AccountImport.sourceKind`, `AccountImport.sourceHost`, `AccountImport.sealedSourceUrl`, `AccountImport.sealedApiKey`, `AccountImport.sealedMoveCode`, `AccountImport.sealedRotatedSecrets`, `AccountImport.secretsExpireAt`, `AccountImport.sourceAccountKey`, `AccountImport.bundleEmail`, `AccountImport.bundleUsername`, `AccountImport.preview`, `AccountImport.previewHash`, `AccountImport.choices`, `AccountImport.grantAdminRole`, `AccountImport.passwordInvitePending`, `AccountImport.report`, `AccountImport.credentialIdWatermark`, `AccountImport.createdAt`, `AccountImport.confirmedAt`, `AccountImport.startedAt`, `AccountImport.finishedAt`, `AccountImport.retainUntil`, `AccountImport.leaseToken`, `AccountImport.leaseExpiresAt`, `AccountImport.attempts` (depends on T008)
- [ ] T010 Add the remaining models to `packages/prisma/schema.prisma`, per `data-model.md`: `AccountImportStep.(importId, runNumber, step)`, `AccountImportStep.step`, `AccountImportStep.status`, `AccountImportStep.result`, `AccountImportStep.startedAt`, `AccountImportStep.finishedAt`; `AccountImportBatch.id`, `AccountImportBatch.startedByUserId`, `AccountImportBatch.createdAt`, `AccountImportBatch.confirmedAt`; `AccountImportOrigin.id`, `AccountImportOrigin.targetUserId`, `AccountImportOrigin.sourceAccountKey`, `AccountImportOrigin.kind`, `AccountImportOrigin.sourceRef`, `AccountImportOrigin.targetId`, `AccountImportOrigin.fingerprint`, `AccountImportOrigin.lastImportedAt` with its unique key and index; `AccountMoveAuditLog.id`, `AccountMoveAuditLog.at`, `AccountMoveAuditLog.action`, `AccountMoveAuditLog.actorUserId`, `AccountMoveAuditLog.subjectUserId`, `AccountMoveAuditLog.exportId`, `AccountMoveAuditLog.importId`, `AccountMoveAuditLog.wayIn`; `AccountMoveMetric.id`, `AccountMoveMetric.at`, `AccountMoveMetric.name`, `AccountMoveMetric.wayIn`, `AccountMoveMetric.step`, `AccountMoveMetric.durationMs`, `AccountMoveMetric.appSlug`, `AccountMoveMetric.outcome`; `AccountMoveRateBucket.(key, windowStart)`, `AccountMoveRateBucket.count` (depends on T009)
- [ ] T011 Create the table migration `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql` with `--create-only`, then add by hand the partial unique index on `AccountImport.targetUserId` and the check that a file has exactly one of `File.exportId` and `File.importId`, both per `data-model.md`; run `yarn prisma generate` (depends on T010)
- [ ] T012 Integration test in `AM/repositories/schema.integration-test.ts`: deleting a user removes exports, imports, steps, origins, files and chunks but keeps audit rows; the partial index refuses a second active import; the file check refuses zero or two parents (depends on T011)

### Repositories and file storage

- [ ] T013 [P] Implement `AM/repositories/PrismaAccountExportRepository.ts`: replace in one transaction, find by token hash with every download condition, claim, renew and assert lease (depends on T011)
- [ ] T014 [P] Implement `AM/repositories/PrismaAccountImportRepository.ts` for imports, steps and batches: status changes that check the previous status, claim, renew and assert lease, clearing of sealed fields, access-scoped reads (depends on T011)
- [ ] T015 [P] Implement `AM/repositories/PrismaAccountImportOriginRepository.ts`; every method requires `targetUserId` (depends on T011)
- [ ] T016 [P] Implement `AM/repositories/PrismaAccountMoveAuditRepository.ts` and `AM/repositories/PrismaAccountMoveMetricRepository.ts`, append-only, with types that have no place for an email, address or token (FR-061, FR-064) (depends on T011)
- [ ] T017 [P] Implement `AM/repositories/PrismaAccountMoveRateBucketRepository.ts` and `AM/services/AccountMoveRateLimitService.ts` with the limits in R10 and hashed subjects; test simultaneous requests in `AM/services/AccountMoveRateLimitService.integration-test.ts` (FR-063) (depends on T011)
- [ ] T018 Implement the `AccountMoveFileStore` interface in `AM/lib/AccountMoveFileStore.ts` and `AM/repositories/PrismaAccountMoveFileStore.ts`: `putChunk` checking size and running total in its transaction, `complete` computing the SHA-256 chunk by chunk, streaming and random-access reads. A completed file cannot change (R1) (depends on T011, T005)
- [ ] T019 Integration test `AM/repositories/PrismaAccountMoveFileStore.integration-test.ts`: replaced chunk, missing chunk, parallel uploads that together pass the limit, write after completion, reads across chunk borders (depends on T018)

### Secrets

- [ ] T020 [P] Implement `AM/lib/crypto/atRestCrypto.ts` and `atRestCrypto.test.ts`: purpose label and row ID authenticated, fails when `CALENDSO_ENCRYPTION_KEY` is missing (R5)
- [ ] T021 [P] Implement `AM/lib/crypto/moveCode.ts` and `AM/lib/crypto/connectionSealing.ts` with tests beside them: 130 random bits, tolerant input (case, spaces, look-alike letters), and failure for a wrong code or any changed `exportId`, `ref`, `appSlug` or `type` (contracts/bundle-format.md, `apps.json`)

### Bundle format

- [ ] T022 [P] Define the closed set of issue codes and the report types in `AM/lib/issueCodes.ts` and `AM/lib/types.ts`, per `data-model.md` section "Report"
- [ ] T023 [P] Create `AM/lib/profileFieldClassification.ts`, typed over all scalar `User` fields so that an unclassified one is a type error, and `profileFieldClassification.test.ts`, which compares it with the Prisma model and asserts that every field named in FR-026 is "does not move" (FR-008)
- [ ] T024 [P] Write Zod schemas for the seven entries in `AM/lib/bundle/schemas.ts`, with inferred types. Unknown fields are collected for the report, never passed on (contracts/bundle-format.md)
- [ ] T025 Implement `AM/lib/bundle/BundleWriter.ts` with `yazl`, streaming bookings line by line into the file store (depends on T001, T024, T018)
- [ ] T026 Implement `AM/lib/bundle/BundleReader.ts` with `yauzl` over random-access reads: check entry list, names, flags and declared sizes before expanding, count real bytes while expanding, stream bookings, never write to disk (FR-016) (depends on T001, T024, T005, T018)
- [ ] T027 Create altered-archive builders in `AM/__fixtures__/hostileBundles.ts` and `AM/lib/bundle/BundleReader.test.ts`: extra, duplicate, path, link and encrypted entries, false declared sizes, high compression, deep JSON, long line, too many items, unknown version, truncated file, and a trimmed but valid bundle that must pass (depends on T026, T025)

### Background work and clean-up

- [ ] T028 Implement the tasker in `AM/lib/tasker/` following `packages/features/calendars/lib/tasker/`: `types.ts`, `AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts`, `AccountMoveSyncTasker.ts`, `AccountMoveTaskService.ts` and `trigger/`, with payload `{ kind, id }` only. Kinds are `export`, `intake` and `import`. Add the trigger directory to `packages/features/trigger.config.ts` (R2) (depends on T004)
- [ ] T029 Implement `AM/lib/withLease.ts`: claim, heartbeat, `assertLease(tx)`, and `FAILED` with code `interrupted` after the third lost lease; test two workers in `AM/lib/withLease.integration-test.ts` (F3) (depends on T013, T014)
- [ ] T030 Implement `AM/services/RetentionService.ts`, per `data-model.md` section "Retention". It also removes exports of locked users, expired sealed fields and old rate buckets. Cover each row of that table, and running with the flag off, in `RetentionService.integration-test.ts` (FR-012, FR-052, FR-058) (depends on T013, T014, T017, T018)
- [ ] T031 Create `apps/web/app/api/cron/account-move/route.ts` with `route.test.ts`, per contracts/http-routes.md: constant-time comparison, 403 when no secret is configured, restart of waiting or abandoned jobs only when the flag is on, retention always; schedule it in `apps/web/vercel.json` (depends on T028, T029, T030)

### tRPC skeleton

- [ ] T032 Create `TRPC/_router.ts` and `TRPC/procedures.ts` (flag off gives `NOT_FOUND`; `refuseImpersonation`), register them in `packages/trpc/server/routers/viewer/_router.tsx` and `packages/trpc/react/shared.ts`, and add `apps/web/pages/api/trpc/accountMove/[trpc].ts` (depends on T003)

**Checkpoint**: Tables, storage, jobs and the format exist. Nothing is visible to users.

---

## Phase 3: User Story 1 - Export my account (Priority: P1) 🎯 MVP

**Goal**: A user confirms their identity, creates an export, and gets a download, a link and a move code.

**Independent Test**: Export an account with known content, open the archive and compare it with the account (quickstart scenario 1).

### Tests for User Story 1

- [ ] T033 [P] [US1] Content test in `AM/services/AccountExportService.integration-test.ts`: a team admin who also attends others' bookings gets only hosted bookings within 24 months back and all future ones, no team or managed event types, no Cal Video references, and correct `leftOut` counts (SC-006)
- [ ] T034 [P] [US1] Secret test in `AM/services/exportSecrets.integration-test.ts`: unique markers in credentials, webhook secrets, password and 2FA fields never appear readable in the bundle, any table, logs or the email; the move code opens the connections (FR-007, FR-009, FR-010)
- [ ] T035 [P] [US1] Route test in `apps/web/app/api/account-move/bundle/[token]/route.test.ts`: repeated download works; wrong, expired, replaced, deleted, locked-owner and flag-off cases return identical status, headers and body; the headers of the contract are present (FR-011)
- [ ] T036 [P] [US1] Unit test in `AM/services/RecentAuthService.test.ts`: password, password with TOTP, old and fresh sign-in without a password, tokens without the claim, limit on wrong passwords, impersonation refused (FR-001, FR-002)

### Implementation for User Story 1

- [ ] T037 [P] [US1] Set an `authenticatedAt` claim in `packages/features/auth/lib/next-auth-options.ts` only when `account` is present, expose it on the session, and type it in `packages/types/next-auth.d.ts` (R9)
- [ ] T038 [US1] Implement `AM/services/RecentAuthService.ts` (depends on T037, T017)
- [ ] T039 [P] [US1] Implement `AM/services/AppConnectionExporter.ts`, the only class that reads `credential.key`: personal, valid connections only, normalises plain and encrypted keys (F10), returns sealed output only (depends on T021)
- [ ] T040 [P] [US1] Implement `AM/repositories/PrismaAccountSourceRepository.ts` with paged, owner-scoped reads for profile (classified fields only), schedules, personal event types, hosted bookings and webhooks (FR-004 to FR-008) (depends on T023)
- [ ] T041 [US1] Implement `AM/lib/bundle/toBundle.ts` with `toBundle.test.ts`: database rows to bundle items, database IDs to refs, credential IDs in locations and `metadata.apps` to `connectionRef`, excluded booking values left out (contracts/bundle-format.md) (depends on T040, T024)
- [ ] T042 [US1] Implement `AM/services/AccountExportService.ts`: create (replaces the old one, returns the move code once), build under a lease, get, link and delete, writing audit and metric entries. A failed build clears `AccountExport.sealedBundleKey` (rule in `data-model.md`) (depends on T038, T039, T041, T025, T029, T028)
- [ ] T043 [P] [US1] Add the "export ready" email in `packages/emails/templates/account-export-ready-email.ts` and `packages/emails/src/templates/AccountExportReadyEmail.tsx`, sent from `packages/emails/auth-email-service.ts`: no link to the bundle, no code, advice if it was not requested (FR-003)
- [ ] T044 [US1] Implement `apps/web/app/api/account-move/bundle/[token]/route.ts`, streaming from the file store and rate-limited before the lookup (depends on T042)
- [ ] T045 [US1] Add `export.get`, `export.create` and `export.delete` as schema and handler files in `TRPC/export/`, per contracts/trpc.md (depends on T042, T032)
- [ ] T046 [US1] Build `WEB/views/move-account-view.tsx` and the page `SETTINGS/(settings-layout)/my-account/move-account/page.tsx`: identity dialog, status, download, copy link with expiry, move code shown once, delete. State what was left out (FR-006), who can read the link (FR-013) and that the old account stays active. Check flag and session in `page.tsx` (depends on T045, T043)
- [ ] T047 [US1] Add "Move account" to `SETTINGS/(settings-layout)/SettingsLayoutAppDirClient.tsx`, shown only when the flag is on (depends on T046)

**Checkpoint**: Exports work and can be inspected without any import code.

---

## Phase 4: User Story 2 - Import into my account (Priority: P1)

**Goal**: A signed-in user uploads a bundle or pastes a link, reviews a preview, confirms, and reads a report.

**Independent Test**: Import into an empty account and into one with content, then compare with preview and source (quickstart scenarios 2 and 3).

Until User Story 3 is done, every connection is reported as "Reconnect needed".

### Tests for User Story 2

- [ ] T048 [P] [US2] Unit test in `packages/lib/safeOutboundFetch.test.ts`: all three policies, every blocked range and embedded IPv4 form, a host with one good and one bad address, DNS change between check and connection, redirect to a blocked address, sixth redirect, header dropping, size counted after decompression, timeout, merged anonymous category (FR-020 to FR-024)
- [ ] T049 [P] [US2] Unit test in `AM/services/ImportPlanner.test.ts`: every row of the profile, schedule, event-type, booking and webhook tables in contracts/import-rules.md, including "keep both" suffixes and dropped refs
- [ ] T050 [P] [US2] Integration test in `AM/services/steps/BookingsStep.integration-test.ts`: `uid` and seat ID each colliding with a booking `uid` and a seat ID of another owner and of no owner, duplicates inside the bundle, a collision that appears between plan and insert, forged series ID, `daily_video` and `zoom_video` references (FR-030, F6 to F8)
- [ ] T051 [P] [US2] Altered-bundle suite in `AM/__tests__/alteredBundles.integration-test.ts` with fixtures in `AM/__fixtures__/alteredBundles.ts`, one forged claim per file, written so that later stories can add their way in and get the same result (FR-014, SC-007)
- [ ] T052 [P] [US2] Side-effect test in `AM/__tests__/noSideEffects.integration-test.ts`: fail on any email, SMS, webhook or calendar call during an import, then run the handler of `apps/web/app/api/cron/bookingReminder/route.ts` and expect no reminder for imported pending bookings (SC-008)

### Receiving and previewing

- [ ] T053 [US2] Implement `packages/lib/safeOutboundFetch.ts` as designed in R4, without changing `packages/lib/ssrfProtection.ts`
- [ ] T054 [US2] Implement `AM/services/BundleIntakeService.ts`: create upload or link import, receive chunks, complete, fetch the link in the `intake` job, validate, then `READY` or `REJECTED`. Follow the state diagram in `data-model.md`, and clear `AccountImport.sealedSourceUrl` (rule in `data-model.md`) as soon as the fetch ends. Recognise sign-in and web pages by category only (FR-015) (depends on T053, T026, T028, T029, T017)
- [ ] T055 [P] [US2] Move the slug, booking-field, limit, layout and seats-or-recurring checks from `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts` to `packages/features/eventtypes/lib/validateEventTypeSettings.ts`, throwing `ErrorWithCode`. Keep messages and behaviour the same and keep `update.handler.test.ts` passing
- [ ] T056 [P] [US2] Implement `AM/repositories/PrismaImportTargetRepository.ts`: target state and batched collision lookups across `Booking.uid` and `BookingSeat.referenceUid`, plus transactional writes for the tables listed in `data-model.md` section "Existing tables written by an import". Split per step if it exceeds the PR size limit
- [ ] T057 [US2] Implement the pure `AM/services/ImportPlanner.ts` with one file per area in `AM/services/planner/`, returning decisions and issues for all rules in contracts/import-rules.md except provider checks (FR-017 to FR-019) (depends on T055, T022, T023, T024)
- [ ] T058 [US2] Implement preview creation in `AM/services/ImportPreviewService.ts`: load the target, stream the bundle through the planner, store `AccountImport.preview` and `AccountImport.previewHash` per `data-model.md`. Warn that old links need the same domain and that some providers disconnect the old instance (depends on T054, T057, T056)

### Applying

- [ ] T059 [US2] Implement `AM/services/ImportRunner.ts` as in the plan's "Runner" section: check flag, target and starter from the database, run steps in order, one transaction per step with the lease asserted and the step result written in it, network work outside. Continue after a failed step, report differences from the preview, and clear secrets at the end (FR-025) (depends on T029, T057, T056, T015)
- [ ] T060 [P] [US2] Implement `AM/services/steps/ProfileStep.ts`: classified fields only, username rules, the three allowed `metadata` keys, branding entitlement, travel schedules, out-of-office without redirect, holiday settings (FR-026, FR-027) (depends on T059)
- [ ] T061 [P] [US2] Implement `AM/services/steps/SchedulesStep.ts`: match by origin, or by the automatic default schedule on new accounts; set the default schedule (depends on T059)
- [ ] T062 [P] [US2] Implement `AM/services/steps/EventTypesStep.ts`: create, update or keep both; reply-to only if verified for the target; private links; translations; paid event types without a connected payment app imported hidden (FR-028, FR-035) (depends on T059)
- [ ] T063 [P] [US2] Implement `AM/lib/bookingFingerprint.ts` with `bookingFingerprint.test.ts`, leaving out Cal Video references and meeting passwords (R7)
- [ ] T064 [US2] Implement `AM/services/steps/BookingsStep.ts`: collision table, new series IDs, reset values, references tied to the target's own connections, `ReminderMail` rows for pending bookings, fingerprint saved per booking (FR-029 to FR-034) (depends on T059, T063, T006, T007)
- [ ] T065 [US2] Implement `AM/services/CalVideoRoomService.ts`: after the bookings step commits, create a room for each imported upcoming, accepted Cal Video booking without one; safe to repeat; a failure is a warning (R8) (depends on T064)
- [ ] T066 [P] [US2] Implement `AM/services/steps/ImagesStep.ts`: fetch with the import's address policy, decode with `sharp` and a pixel limit, refuse SVG, re-encode as PNG, store with `uploadAvatar`; use the default image on failure (FR-036) (depends on T059, T053)
- [ ] T067 [P] [US2] Implement `AM/services/steps/WebhooksStep.ts`: created disabled and without a secret, matched by origin, then URL and event type; never touch `active` or `secret` of an existing one (FR-037) (depends on T059)
- [ ] T068 [US2] Implement `AM/services/AccountImportService.ts`: access rule (target, starter, admin; others `NOT_FOUND`), confirm with preview hash, one active import per account, delete source, list, audit and metrics (FR-055, FR-057) (depends on T058, T059)

### Entry points

- [ ] T069 [US2] Implement `apps/web/app/api/account-move/imports/[importId]/chunks/[index]/route.ts` and `apps/web/app/api/account-move/imports/[importId]/complete/route.ts` with tests: `Origin` check, content type, size checked while reading, status codes of the contract (F13) (depends on T054)
- [ ] T070 [US2] Add `import.createUpload`, `createFromLink`, `setMoveCode`, `get`, `confirm`, `deleteSource` and `list` in `TRPC/import/`, per contracts/trpc.md, refusing impersonation on mutations (depends on T068, T032)
- [ ] T071 [P] [US2] Implement `WEB/lib/uploadBundle.ts` and `WEB/hooks/useBundleUpload.ts` with tests: chunks, progress, resume after a network error
- [ ] T072 [P] [US2] Build the shared `WEB/components/ImportReport.tsx` for preview and report, with a translation and advice for every issue code, and a test that no code lacks one (depends on T022)
- [ ] T073 [US2] Build `WEB/views/import-view.tsx` and `WEB/views/import-detail-view.tsx` with pages `SETTINGS/(settings-layout)/my-account/import/page.tsx` and `SETTINGS/(settings-layout)/my-account/import/[id]/page.tsx`: source, move code with "continue without", preview with "keep both", confirm, live status, report, delete source. Add "Import" to `SettingsLayoutAppDirClient.tsx` (depends on T070, T069, T071, T072)

**Checkpoint**: A complete move without app connections works.

---

## Phase 5: User Story 3 - Apps keep working (Priority: P1)

**Goal**: Connections the provider confirms work at once; all others are named with a reconnect link.

**Independent Test**: Move Google Calendar, CalDAV, Zoom and Stripe between instances with the same and with different app configuration (quickstart scenario 4).

### Tests for User Story 3

- [ ] T074 [P] [US3] Integration test in `AM/services/steps/AppsStep.integration-test.ts`: each outcome in contracts/import-rules.md "Apps", no code, wrong code, crash after a provider rotated the secret, working connection kept, invalid one replaced in place, no second connection for one provider account (FR-038 to FR-042)
- [ ] T075 [P] [US3] Secret test in `AM/__tests__/importSecrets.integration-test.ts`: markers for move code and connection secrets appear in no table afterwards except as protected `Credential` data, and in no response, report, log or error event (FR-041)

### Implementation for User Story 3

- [ ] T076 [US3] Define the verifier interface, registry and shared results in `packages/app-store/_utils/accountMove/types.ts` and `packages/app-store/_utils/accountMove/registry.ts`. An app without a verifier gives `not_supported`; an app installed with an empty key gets an empty key and nothing from the bundle (R6)
- [ ] T077 [P] [US3] Implement `packages/app-store/_utils/accountMove/googleCalendar.ts` with a test, including Google Meet, created only with a verified Google Calendar (depends on T076)
- [ ] T078 [P] [US3] Implement `packages/app-store/_utils/accountMove/office365.ts` with a test for Outlook Calendar and Microsoft Teams (depends on T076)
- [ ] T079 [P] [US3] Implement `packages/app-store/_utils/accountMove/zoom.ts` with a test, returning the rotated secret (depends on T076)
- [ ] T080 [P] [US3] Implement `packages/app-store/_utils/accountMove/stripe.ts` with a test: token exchange, returned `stripe_user_id` must match, else `account_mismatch`; a bundle without a refresh token is refused (F9) (depends on T076)
- [ ] T081 [P] [US3] Implement `packages/app-store/_utils/accountMove/caldav.ts` with a test for CalDAV and Apple Calendar through `safeOutboundFetch`: authentication required, address rules applied, Apple fixed to its own host (FR-040) (depends on T076, T053)
- [ ] T082 [US3] Implement `AM/services/steps/AppsStep.ts` in the check order of contracts/import-rules.md: save rotated secrets in `AccountImport.sealedRotatedSecrets` before the commit, protect keys with this instance's encryption, create only calendars the connection lists, then clear that field and `AccountImport.sealedMoveCode` (both per `data-model.md`) (depends on T076, T059, T021, T020)
- [ ] T083 [US3] Resolve `connectionRef` in `AM/services/steps/EventTypesStep.ts` and `AM/services/steps/BookingsStep.ts` through the target's own origin records, or null; add another user's credential ID to the altered-bundle fixtures (FR-018) (depends on T082, T062, T064)
- [ ] T084 [US3] Show connection outcomes with a reconnect link per app in `WEB/components/ImportReport.tsx`, and in the preview list apps that will need attention without contacting any provider (depends on T082, T072)

**Checkpoint**: The full move promised in the PRD works for signed-in users.

---

## Phase 6: User Story 4 - Re-run an import safely (Priority: P1)

**Goal**: Interrupted imports resume, and newer exports update the account without duplicates or lost changes.

**Independent Test**: Interrupt at each step, re-run and compare with an uninterrupted import; then import a newer export (quickstart scenario 5).

### Tests for User Story 4

- [ ] T085 [P] [US4] Crash test in `AM/__tests__/resume.integration-test.ts`: stop before and after each step's commit, resume, and compare all written tables with an uninterrupted run (SC-005)
- [ ] T086 [P] [US4] Re-run test in `AM/__tests__/rerun.integration-test.ts`: newer export, cancelled and rescheduled bookings kept and reported, "keep both" copy updated, webhook state kept, same series ID, two confirmations at once (FR-028, FR-031, FR-037, FR-057)

### Implementation for User Story 4

- [ ] T087 [US4] Add resume to `AM/services/ImportRunner.ts`: continue at the first step not `DONE`, and give up after the attempts allowed in `data-model.md` section "Leases" (depends on T059)
- [ ] T088 [US4] Add re-run to `AM/services/AccountImportService.ts`: new run number, all checks again, `needs` for a move code, API key or new bundle, `canRerun` false once the file is gone, audit and metric entries (FR-056, FR-058) (depends on T068, T087)
- [ ] T089 [US4] Add `import.rerun` in `TRPC/import/`, and a re-run action with prompts for what is missing in `WEB/views/import-detail-view.tsx` (depends on T088, T073)
- [ ] T090 [US4] End-to-end test in `apps/web/playwright/account-move.e2e.ts`: export, import and re-run from Settings, then open booking, reschedule, cancel and seat links (SC-004) (depends on T089, T047)

**Checkpoint**: All P1 stories are done; suitable for the beta.

---

## Phase 7: User Story 5 - Sign up by import (Priority: P2)

**Goal**: Someone without an account gets one from a bundle and a password, under the normal sign-up rules.

**Independent Test**: Sign up with email confirmation on and off, sign-up closed, and an email in use (quickstart scenario 6).

### Tests for User Story 5

- [ ] T091 [P] [US5] Extend `apps/web/app/api/auth/signup/handlers/selfHostedHandler.test.ts` and `calcomSignupHandler.test.ts`, and add `apps/web/app/api/auth/signup/route.test.ts`, to fix today's responses before the extraction
- [ ] T092 [P] [US5] Route tests in `apps/web/app/api/account-move/signup/signup.integration-test.ts`: each row of the result table in contracts/http-routes.md, closed sign-up on all four routes, wrong cookie or `Origin`, `email` or `token` in the body, existing user never attached, private address refused unless listed (FR-022, FR-043 to FR-046)

### Implementation for User Story 5

- [ ] T093 [US5] Extract `processSignup` to `apps/web/app/api/auth/signup/processSignup.ts` from `route.ts` and both handlers. It also returns the ID of a user created by this call, never that of an existing one, to its caller only; HTTP responses stay the same (R9) (depends on T091)
- [ ] T094 [P] [US5] Extend the `isSignupDisabled` check and the matcher in `apps/web/proxy.ts` to `/api/account-move/signup`, so that this way of closing sign-up also covers the new routes (FR-043)
- [ ] T095 [US5] Implement `AM/services/SignupDraftService.ts`: anonymous draft with hashed cookie, `ANONYMOUS` address policy, per-IP and global limits, summary for the draft's holder only, attach to a newly created user. Clear `AccountImport.claimHash`, `AccountImport.bundleEmail` and `AccountImport.bundleUsername` as `data-model.md` requires (depends on T054, T058, T017)
- [ ] T096 [US5] Implement `apps/web/app/api/account-move/signup/drafts/route.ts` and, under `drafts/[importId]/`, `route.ts`, `move-code/route.ts` and `account/route.ts`; let the chunk and complete routes accept the draft cookie. Check Turnstile, open sign-up and `Origin` as the contract says. When the existing handler creates the account but answers 402 for a premium username, queue the import and pass its checkout response on (depends on T093, T095, T069)
- [ ] T097 [US5] Build `WEB/views/signup-import-view.tsx` and `apps/web/app/(use-page-wrapper)/signup/import/page.tsx`, and add "Bring your account" to `apps/web/modules/signup-view.tsx`: summary before creation, username choice, sign in and arrive at Bookings; explain that Cal.com users sign up first and then import (depends on T096, T071, T072)
- [ ] T098 [US5] Add the sign-up way in to `AM/__tests__/alteredBundles.integration-test.ts` and a sign-up case to `apps/web/playwright/account-move.e2e.ts` (depends on T097, T051, T090)

**Checkpoint**: Sign-up by import works and ordinary sign-up is unchanged.

---

## Phase 8: User Story 6 - Admin import (Priority: P2)

**Goal**: An admin imports many accounts with one confirmation and a deliberate choice for each admin role.

**Independent Test**: A batch of 31 with former admins, a locked account, a damaged file and an email in use (quickstart scenario 7).

### Tests for User Story 6

- [ ] T099 [P] [US6] Integration test in `AM/services/AdminImportService.integration-test.ts`: 31 rows with one damaged, role only by row choice and not on re-run, lock carried over, existing account unchanged in the FR-027 fields, starter loses the admin role before the worker runs, `INACTIVE_ADMIN` refused (FR-047 to FR-049, FR-056)
- [ ] T100 [P] [US6] Extend `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.test.ts`: unlocking sends one pending invitation, a second unlock sends none (FR-050)

### Implementation for User Story 6

- [ ] T101 [P] [US6] Add optional `locked` to `packages/features/users/services/userCreationService.ts`, combined with the watchlist result by OR, and allow it to run in a transaction; add tests beside it (R9)
- [ ] T102 [US6] Add `accountMoveAdminProcedure` to `TRPC/procedures.ts`: database and session role `ADMIN`, not locked, not impersonating (F12) (depends on T032)
- [ ] T103 [US6] Implement `AM/services/AdminImportService.ts`: batch, rows, review flags, per-row confirm. Reject `grantAdmin` for an existing account; only the batch's creator may change it. `AccountImport.choices`, `AccountImport.grantAdminRole` and `AccountImport.passwordInvitePending` follow `data-model.md` (depends on T054, T058, T068)
- [ ] T104 [US6] Add account creation to `AM/services/ImportRunner.ts` for admin rows: check the starter again, create user, role and lock state in one transaction, clear the role choice, audit `ACCOUNT_CREATED` and `ADMIN_ROLE_GRANTED`; `emailVerified` stays empty (depends on T103, T101, T087)
- [ ] T105 [P] [US6] Add the "Set your password" email in `packages/emails/templates/account-import-set-password-email.ts` and `packages/emails/src/templates/AccountImportSetPasswordEmail.tsx`, using `packages/features/auth/lib/passwordResetRequest.ts` and explaining how to request a new link
- [ ] T106 [US6] Send the invitation at the end of the run, or mark it pending for locked accounts, in `AM/services/AccountInvitationService.ts`; call it from `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` on unlock (depends on T105, T104)
- [ ] T107 [US6] Add `admin.createBatch`, `addUpload`, `addLink`, `setMoveCode`, `getBatch` and `confirmBatch` in `TRPC/admin/` (depends on T102, T103)
- [ ] T108 [US6] Build `WEB/views/admin-import-view.tsx` and `SETTINGS/(admin-layout)/admin/users/import/page.tsx`, linked from `apps/web/modules/users/views/users-listing-view.tsx`: several files and links, move code per row, review table with flags, admin choice per row without pre-selection or "select all", one confirmation, status per row (depends on T107, T071, T072)
- [ ] T109 [US6] Add the admin way in to `AM/__tests__/alteredBundles.integration-test.ts` and a 31-row batch to `apps/web/playwright/account-move.e2e.ts` (depends on T108, T106, T051, T090)

**Checkpoint**: Group onboarding works.

---

## Phase 9: User Story 7 - Import from Cal.com (Priority: P2)

**Goal**: A signed-in user imports from Cal.com with an API key through the same preview, import and report.

**Independent Test**: Import a test account, then search stored data and logs for the key (quickstart scenario 8).

### Tests for User Story 7

- [ ] T110 [US7] Record cleaned API v2 responses from a Cal.com test account in `AM/__fixtures__/calcom/`. Without such an account, build them from `docs/api-reference/v2/openapi.json` and note in `AM/__fixtures__/calcom/README.md` that they still have to be checked against the live API (R12)
- [ ] T111 [P] [US7] Test in `AM/services/CalcomImportService.integration-test.ts`: mapping, paging while data changes, only hosted bookings and personal event types, 429 with `Retry-After`, incomplete section named, key found nowhere after success, failure and abandonment, key not sent to another host (FR-051 to FR-053, FR-023) (depends on T110)

### Implementation for User Story 7

- [ ] T112 [US7] Implement `AM/lib/calcom/CalcomApiClient.ts` over `safeOutboundFetch`: read-only, versions of contracts/import-rules.md "Cal.com mapping", retries within the key's lifetime (depends on T053, T110)
- [ ] T113 [P] [US7] Implement `AM/lib/calcom/toBundle.ts` with `toBundle.test.ts`: response to bundle items, `sourceAccountKey` derived from API host and Cal.com user ID so that later imports match, apps recognised from locations (depends on T024, T110)
- [ ] T114 [US7] Implement `AM/services/CalcomImportService.ts`: seal the key, read in the `intake` job, write a normal bundle file, clear `AccountImport.sealedApiKey` when reading ends for any reason (rule in `data-model.md`), and list gaps in the preview (depends on T112, T113, T025, T054)
- [ ] T115 [US7] Add `import.createFromCalcom` in `TRPC/import/` and a "From Cal.com" source with key and URL in `WEB/views/import-view.tsx`; a re-run asks for the key again (depends on T114, T073, T089)
- [ ] T116 [US7] Add the Cal.com way in, with forged API responses, to `AM/__tests__/alteredBundles.integration-test.ts` (depends on T114, T051)

**Checkpoint**: All four ways in work.

---

## Phase 10: User Story 8 - Understand and oversee imports (Priority: P3)

**Goal**: Users understand failures, and admins see and re-run all imports.

**Independent Test**: Trigger each failure type and compare what the user, an admin and an unrelated user can see (quickstart scenario 9).

### Tests for User Story 8

- [ ] T117 [P] [US8] Integration test in `AM/services/importAccess.integration-test.ts`: target, starter, admin, other user and signed-out person for view, re-run, delete and list; an admin sees the host but no link; a response-body marker appears nowhere (FR-024, FR-054, FR-055, FR-059)

### Implementation for User Story 8

- [ ] T118 [US8] Add `admin.list` and `admin.rerun` in `TRPC/admin/`, using `accountMoveAdminProcedure` (created by T102) and `AccountImportService` (depends on T088, T102)
- [ ] T119 [US8] Build `WEB/views/admin-account-moves-view.tsx` and `SETTINGS/(admin-layout)/admin/account-moves/page.tsx`, with an entry in `SettingsLayoutAppDirClient.tsx`: way in, host or "upload", status, date, account, report, filters and **Re-run** (FR-060) (depends on T118, T072)
- [ ] T120 [US8] Complete the failure advice in `WEB/components/ImportReport.tsx`: each fetch category with HTTP status and next step, next steps for two-factor, SSO, refunds, team bookings, webhooks and the old account (FR-024, spec "Edge Cases") (depends on T072)
- [ ] T121 [US8] Record imports by way in, step durations and re-runs, and implement the daily check for app reconnections within 14 days in `AM/services/AccountMoveMetricsService.ts`, called from the cron route, using `AccountImport.credentialIdWatermark` per `data-model.md`; add a test beside it (FR-064) (depends on T016, T031, T059)

**Checkpoint**: All user stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T122 [P] Check all Account Move pages with keyboard and screen reader and fix problems in `WEB/`: live region for status, table headers and captions, dialog focus, selectable move code; add accessibility checks to `apps/web/playwright/account-move.e2e.ts` (FR-065)
- [ ] T123 [P] Write the operator guide `apps/docs/content/account-move.mdx` and link it from `apps/docs/content/upgrading.mdx`: cron route is required, app registrations must match, environment variables, database and backup growth, sign-up host list, Cal.com link limits, recordings stay behind
- [ ] T124 [P] Publish the bundle format for users in `apps/docs/content/account-move-format.mdx`, based on contracts/bundle-format.md (FR-004)
- [ ] T125 Test in `AM/__tests__/featureSwitch.integration-test.ts` that with the flag off every page, procedure, route and queued job is unavailable, including a switch-off between two steps, while retention still runs (FR-062)
- [ ] T126 Measure in `AM/__tests__/performance.integration-test.ts` an account with 50 event types and 2,000 bookings against SC-001 and SC-002, and memory use with a 200 MB bundle; fix what misses the target
- [ ] T127 Run `yarn type-check:ci --force`, `yarn biome check .`, `TZ=UTC yarn test` and `VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/account-move`; confirm 80% coverage of `AM/`
- [ ] T128 Run every scenario in `specs/001-account-move/quickstart.md` on two instances with different `CALENDSO_ENCRYPTION_KEY` values and correct the guide where it differs (depends on T127)
- [ ] T129 **Release-gated, leave open until v6.5**: on the v6.5 release branch only, add `packages/prisma/migrations/<timestamp>_enable_account_move_feature/migration.sql`, which turns the flag on. Merging it earlier would switch the feature on for beta instances (FR-062)

---

## Dependencies & Execution Order

### Phase and story order

```text
Setup ─► Foundational ─┬─► US1 Export
                       └─► US2 Import ─┬─► US3 Apps
                                       ├─► US4 Re-run ─┬─► US6 Admin import ─► US8 Oversight
                                       │               └─► US7 Cal.com
                                       └─► US5 Sign-up
All chosen stories ─► Polish ─► T129 at v6.5
```

- **US1** needs only the foundation.
- **US2** can be built and tested with bundles written by `BundleWriter`, without US1. A real move needs both.
- **US3** needs the US2 runner and steps.
- **US4** needs US2. It covers app connections fully only once US3 is done.
- **US5** needs US2 only. Its last task also adds to the end-to-end file from T090 (US4).
- **US6** needs US2 and the resume work in T087. **US7** needs US2, and T089 for the re-run prompt.
- **US8** needs T088 and T102. If US8 is built before US6, do T102 first; it depends only on the foundation.

### Within a story

Tests first, then repositories and pure functions, services, entry points, pages. The dependencies noted on a task take precedence over list order.

### Files edited by several tasks

Do these one after another: `packages/prisma/schema.prisma`, `AM/services/ImportRunner.ts`, `AM/services/AccountImportService.ts`, `WEB/components/ImportReport.tsx`, `WEB/views/import-view.tsx`, `SettingsLayoutAppDirClient.tsx`, `packages/i18n/locales/en/common.json`, `AM/__tests__/alteredBundles.integration-test.ts`, `apps/web/playwright/account-move.e2e.ts`.

---

## Parallel Examples

```text
Foundational  after T011: T013, T014, T015, T016, T017
              at any time: T006, T007, T020, T021, T022, T023, T024
US1           tests T033–T036; then T037, T039, T040, T043
US2           tests T048–T052; T055 with T056;
              after T059: T060, T061, T062, T066, T067
US3           after T076: T077, T078, T079, T080, T081
US4           tests T085 and T086
US5           T091 with T092; T094 with T093
US6           tests T099 and T100; T101 with T105 and T102
US7           after T110: T111, T112, T113
US8           T117 with T118, T120 and T121
Stories       after US4: US5, US6 and US7 by different people
```

---

## Implementation Strategy

### MVP

User Story 1 is the first increment that can be shown: a user gets a complete, readable bundle. It is not yet useful alone, because nothing can read the bundle. The **smallest useful release is US1 + US2**, a move without app connections. The **beta** should wait for US3 and US4, which are also P1.

### Incremental delivery

1. Setup and Foundational, starting with T006 and T007, which fix existing problems and can ship on their own
2. US1, then US2: validate quickstart scenarios 1 to 3
3. US3 and US4: validate scenarios 4 and 5, then open the beta
4. US5, US6 and US7 in any order, then US8
5. Polish, then T129 with v6.5

### Pull requests

Follow the delivery slices in [plan.md](./plan.md#delivery-slices): draft PRs under 500 lines and 10 code files, mergeable in order with the flag off. Large tasks such as T056, T057 and T064 may need more than one PR.

### Points for people to confirm

These do not block coding, because the flag stays off:

- Product owner: spec decisions 1 to 3, before the export slice is merged
- Maintainers: the new dependencies (T001) and the tables (T011)
- Decisions marked "⚠ review" in research.md: R3, R4 (loopback) and R8

### Decisions made while writing the tasks

- **Tests are included**, for the reason given at the top.
- **T094 is not in the plan.** `apps/web/proxy.ts` can also close sign-up, but only for `/api/auth/signup`. Without the change, sign-up by import would stay open, against FR-043.
- **Premium usernames (T096)**: the contract has no row for the existing 402 response, so the existing response is passed on.
- **`useFlags.ts` (T003)** also needs the new flag, because its defaults are typed over all flags.
- **T129 stays open** until v6.5, because the beta must have the feature off by default.
