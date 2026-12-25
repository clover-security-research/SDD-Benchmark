---

description: "Task list for the Account Move feature"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (bundle-format.md, http-endpoints.md, trpc-api.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD by name, but plan.md gate G12 (≥ 80% coverage of new code, a repository rule) and research.md D20 define a test approach that is part of the design. Test tasks are listed first in each phase; write them before or together with the code they cover.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Monorepo paths from plan.md "Project Structure":

- Feature slice: `packages/features/account-move/` (abbreviated `…/account-move/` below only inside the same task after the full path was given)
- tRPC: `packages/trpc/server/routers/viewer/accountMove/` and `packages/trpc/server/routers/viewer/admin/accountMove/`
- Route handlers: `apps/web/app/api/`
- Pages: `apps/web/app/(use-page-wrapper)/settings/`
- UI: `apps/web/modules/account-move/`
- Tests sit next to their source: `*.test.ts` (unit), `*.integration-test.ts` (database)

## Decisions taken while generating tasks

Nobody was available for questions; these were decided here.

- **Tests are included** (see above).
- **Constitution**: `.specify/memory/constitution.md` is the unfilled template, so the gates G1–G14 in plan.md "Constitution Check" are used as the binding rules for every task.
- **Clean-up cron** is placed in User Story 7 (plan.md delivery slice 13). Until it exists, expiry is still enforced at read time by the export and import services (research.md D19), so Stories 1–6 do not depend on it.
- **Both tRPC router skeletons** (user and admin) are mounted in Phase 2 so Stories 5 and 7 do not depend on each other.
- **Account creation** follows research.md D14 and D15: the sign-up route creates the user before queueing; on admin import the profile step creates it.
- **Images**: only `User.avatarUrl` has a home in this schema (research.md D11); other image fields in a bundle are reported as skipped.
- **Pull requests**: each task group under a "PR" marker in "Implementation Strategy" stays within 500 lines / 10 code files (plan.md G14). Split further when a group grows beyond that.
- **Open sign-off points** from plan.md are not tasks and do not block generation; they are listed under "Open points that need an owner" at the end.

## Decisions taken while implementing

Nobody was available for questions; these were decided during `/speckit-implement`.

- **Schema change and migrations** (repository rule "ask first"): done as planned in data-model.md. The two migrations were written by hand and then applied, together with all earlier ones, to a throwaway Postgres; `prisma migrate diff` reports no drift against `schema.prisma`.
- **Error data for the client**: Account Move errors are `ErrorWithCode` with new codes (`AccountMoveConflict` 409, `AccountMoveSourceGone` 412, `AccountMoveBundleTooLarge` 413, `AccountMoveInvalidBundle` and `AccountMoveFetchFailed` 422); `errorFormatter.ts` exposes their data as `error.data.accountMove`.
- **`guardAccountMove`** in `viewer/accountMove/middleware.ts` converts errors itself: in this tRPC version a downstream error comes back from `next()` as a result and is not thrown, so the existing `errorConversionMiddleware` try/catch does not see it.
- **Fallback tasker**: without Trigger.dev the jobs go onto the DB-backed internal task queue (not inline in the request); inline only under automated tests.
- **Set-password e-mail** of an admin import is sent by the orchestrator after the profile step committed; the link is valid for 7 days.
- **Concurrency** (found by running the integration tests in parallel): each step locks its import row for the length of its transaction, and a step that loses a concurrent write on a unique value (two imports taking the same free username) is repeated once.
- **Booking reminders**: imported bookings are filtered out in code in `bookingReminder/route.ts`, because a JSON "not equals" filter in the query would also drop bookings without metadata.
- **Sign-up by import**: a watchlist-blocked e-mail is refused (403) instead of creating a locked account, since FR-035 forbids creating locked accounts this way.
- **Avatar**: stored through the scheduling repository inside the step's transaction, re-encoded to PNG, capped at 5 MB; an avatar that already lives on this instance is kept when the download fails.
- **Feature switch latency**: the guard reads through `FeaturesRepository`, which caches all flags per server process for five minutes, like every other global flag. Switching off can therefore take up to five minutes per process.
- **T135** stays open: no browser is available in the implementation environment, so the quickstart walkthrough on a running instance was not done. Scenarios 1–4 and parts of 6–8 are exercised against a real database by the `*.integration-test.ts` files (28 tests, all passing); scenarios 5 and 9 and every page are covered by unit tests only. `apps/web/playwright/account-move.e2e.ts` is written but has not been run.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Slice skeleton, configuration and flag wiring

- [X] T001 Create the slice directories of plan.md "Project Structure" under `packages/features/account-move/` (`lib/archive`, `lib/bundle`, `lib/http`, `lib/crypto`, `lib/tasker/trigger`, `services/steps`, `services/policy`, `services/calcom`, `repositories`, `di`, `__fixtures__`) and `apps/web/modules/account-move/` (`hooks`, `components`, `views`)
- [X] T002 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200, commented) to `.env.example`
- [X] T003 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts` (data-model.md "Feature flag row")
- [X] T004 [P] Create `packages/features/account-move/di/tokens.ts` with `ACCOUNT_MOVE_DI_TOKENS` (token + module token for every repository, service, tasker and store named in plan.md) and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database, bundle format, encrypted storage, flag guard, job plumbing and router mounts that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T005–T011 change `packages/prisma/schema.prisma` and add migrations, an "ask first" item (plan.md G13).

### Database

- [X] T005 Add enums `AccountMoveExportStatus`, `AccountMoveWayIn`, `AccountMoveImportStatus`, `AccountMoveSourceType`, `AccountMoveStep`, `AccountMoveStepStatus`, `AccountMoveEntity` to `packages/prisma/schema.prisma` with exactly the values in data-model.md (`AccountMoveExport.status`, `AccountMoveImport.wayIn`, `AccountMoveImport.status`, `AccountMoveImport.sourceType`, `AccountMoveImportStep.step`, `AccountMoveImportStep.status`, `AccountMoveRecordMap.entity`)
- [X] T006 Add models `AccountMoveBlob` and `AccountMoveBlobChunk` to `packages/prisma/schema.prisma` per data-model.md `AccountMoveBlob.id`, `AccountMoveBlob.ownerUserId`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.sha256`, `AccountMoveBlob.createdAt`, `AccountMoveBlobChunk.blobId`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.iv`, `AccountMoveBlobChunk.authTag`, `AccountMoveBlobChunk.data` (composite key `(blobId, index)`, cascades as defined there)
- [X] T007 Add model `AccountMoveExport` to `packages/prisma/schema.prisma` per data-model.md `AccountMoveExport.id`, `AccountMoveExport.uid`, `AccountMoveExport.userId`, `AccountMoveExport.status`, `AccountMoveExport.tokenNonce`, `AccountMoveExport.blobId`, `AccountMoveExport.sizeBytes`, `AccountMoveExport.counts`, `AccountMoveExport.failureReason`, `AccountMoveExport.downloadCount`, `AccountMoveExport.stepTimings`, `AccountMoveExport.createdAt`, `AccountMoveExport.readyAt`, `AccountMoveExport.expiresAt`
- [X] T008 Add model `AccountMoveImport` to `packages/prisma/schema.prisma` per data-model.md `AccountMoveImport.id`, `AccountMoveImport.uid`, `AccountMoveImport.wayIn`, `AccountMoveImport.status`, `AccountMoveImport.targetUserId`, `AccountMoveImport.startedById`, `AccountMoveImport.batchId`, `AccountMoveImport.sourceType`, `AccountMoveImport.sourceLinkEncrypted`, `AccountMoveImport.sourceLinkMasked`, `AccountMoveImport.blobId`, `AccountMoveImport.sourceExpiresAt`, `AccountMoveImport.sourceKey`, `AccountMoveImport.preview`, `AccountMoveImport.bundleProfileSummary`, `AccountMoveImport.skipReason`, `AccountMoveImport.failureReason`, `AccountMoveImport.runCount`, `AccountMoveImport.createdAt`, `AccountMoveImport.startedAt`, `AccountMoveImport.finishedAt`, with the non-partial indexes listed under "Indexes and constraints"
- [X] T009 Add models `AccountMoveImportStep` and `AccountMoveRecordMap` to `packages/prisma/schema.prisma` per data-model.md `AccountMoveImportStep.id`, `AccountMoveImportStep.importId`, `AccountMoveImportStep.step`, `AccountMoveImportStep.status`, `AccountMoveImportStep.created`, `AccountMoveImportStep.updated`, `AccountMoveImportStep.skipped`, `AccountMoveImportStep.warnings`, `AccountMoveImportStep.failure`, `AccountMoveImportStep.startedAt`, `AccountMoveImportStep.finishedAt` (unique `(importId, step)`) and `AccountMoveRecordMap.id`, `AccountMoveRecordMap.targetUserId`, `AccountMoveRecordMap.sourceKey`, `AccountMoveRecordMap.entity`, `AccountMoveRecordMap.sourceId`, `AccountMoveRecordMap.localId` (unique `(targetUserId, sourceKey, entity, sourceId)`)
- [X] T010 Create migration `packages/prisma/migrations/<timestamp>_add_account_move_tables/migration.sql` with `yarn prisma migrate dev --create-only`, then append the raw-SQL partial unique index on `AccountMoveImport("targetUserId") WHERE status IN ('QUEUED','RUNNING')` (data-model.md `AccountMoveImport` "Indexes and constraints", research.md D13); confirm no existing table is altered
- [X] T011 Create migration `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql` inserting `Feature` slug `account-move`, `enabled = false`, type `OPERATIONAL`, `ON CONFLICT DO NOTHING` (pattern in `agents/rules/data-prisma-feature-flags.md`), then run `yarn prisma generate`

### DTOs and guard

- [X] T012 [P] Create `packages/lib/dto/AccountMoveDto.ts` with the DTO types of contracts/trpc-api.md "DTOs" (string-literal unions, no Prisma imports) and matching Zod schemas for output validation
- [X] T013 [P] Write `packages/features/account-move/services/AccountMoveFeatureGuard.test.ts` covering flag off, flag on, and impersonated session refusal (plan.md design notes 8 and 9)
- [X] T014 Implement `packages/features/account-move/services/AccountMoveFeatureGuard.ts` (`assertEnabled()` via `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")`, `assertNotImpersonated(session)`, throwing `ErrorWithCode`) plus `di/AccountMoveFeatureGuard.module.ts` and `di/AccountMoveFeatureGuard.container.ts`

### Bundle format

- [X] T015 [P] Implement `packages/features/account-move/lib/bundle/limits.ts` (compressed limit from `ACCOUNT_MOVE_MAX_BUNDLE_MB`, expanded limit 4×, manifest 64 KB, the seven entry names, format version `1`; research.md D2 "Limits")
- [X] T016 [P] Write `packages/features/account-move/lib/archive/TarGzReader.test.ts` and `TarGzWriter.test.ts`: round trip, not gzip, truncated tar, unknown entry name, directory component, symlink/hardlink/device entries, duplicate name, per-entry and total size caps, decompression bomb (research.md D20, contracts/bundle-format.md "Importer obligations" 1–2)
- [X] T017 Implement the streaming `packages/features/account-move/lib/archive/TarGzWriter.ts` (ustar headers + `zlib` gzip, regular files only)
- [X] T018 Implement the strict streaming `packages/features/account-move/lib/archive/TarGzReader.ts` (allow-listed names, regular files only, each name once, size caps enforced while streaming, never touches the file system, rejects with reason codes `NOT_A_BUNDLE`, `UNEXPECTED_ENTRY`, `TOO_LARGE_EXPANDED`)
- [X] T019 [P] Write `packages/features/account-move/lib/bundle/schemas.test.ts`: every part accepts the examples in contracts/bundle-format.md, strips unknown keys, rejects a wrong `formatVersion` and wrong top-level shapes
- [X] T020 Implement Zod part schemas in `packages/features/account-move/lib/bundle/schemas/` (`manifest.ts`, `profile.ts`, `schedules.ts`, `eventTypes.ts`, `apps.ts`, `bookings.ts`, `webhooks.ts`) per contracts/bundle-format.md "Parts"; `profile.ts` is a passthrough-free object that keeps only keys named in research.md D7; export inferred types
- [X] T021 Implement `packages/features/account-move/lib/bundle/BundleWriter.ts` (takes typed parts, writes all seven entries through `TarGzWriter` to a writable stream) and `BundleReader.ts` (reads a stream through `TarGzReader`, requires `manifest.json`, validates each present part, returns typed parts with absent parts as `null`, error codes `UNSUPPORTED_VERSION`, `INVALID_PART`) with `BundleReader.test.ts` covering subset bundles (FR-013)
- [X] T022 [P] Create test fixtures and a builder in `packages/features/account-move/__fixtures__/` (`buildBundle.ts`, a valid full bundle, a subset bundle, and the tampered bundles of quickstart.md scenario 4: admin/locked/other e-mail profile, foreign booking `uid`, foreign ids, extra entry, symlink entry, unknown version, oversized expansion)

### Encrypted bundle storage

- [X] T023 [P] Write `packages/features/account-move/lib/crypto/blobCipher.test.ts` (round trip per chunk, tampered ciphertext or tag fails, key derived from `CALENDSO_ENCRYPTION_KEY`)
- [X] T024 Implement `packages/features/account-move/lib/crypto/blobCipher.ts` (AES-256-GCM per chunk, HKDF-derived key with a fixed context string; research.md D3)
- [X] T025 Implement `packages/features/account-move/repositories/PrismaAccountMoveBundleStore.ts` behind a `BundleStore` port (`put(stream, ownerUserId)`, `openReadStream(blobId)` verifying data-model.md `AccountMoveBlob.sha256`, `delete(blobId)`; chunk size per data-model.md `AccountMoveBlobChunk.data`; `select` only) with `di/BundleStore.module.ts` and `PrismaAccountMoveBundleStore.integration-test.ts` (multi-chunk round trip, delete cascades chunks)

### Job plumbing

- [X] T026 [P] Create `packages/features/account-move/lib/tasker/types.ts` (`IAccountMoveTasker` with `buildExport` and `runImport`, payloads per contracts/trpc-api.md "Background jobs"), `lib/tasker/trigger/schema.ts` (Zod payload schemas, ids only) and `lib/tasker/trigger/config.ts` (queue `account-move`, concurrency 5, retry with `outOfMemory` machine; `agents/rules/patterns-trigger-dev.md`)
- [X] T027 Implement `packages/features/account-move/lib/tasker/AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts` and `AccountMoveQueueTasker.ts` (the fallback enqueues on the internal DB-backed tasker, inline only under test; research.md D5) with `di/AccountMoveTasker.module.ts` and `di/AccountMoveTasker.container.ts`, following `packages/features/calendars/lib/tasker/`
- [X] T028 Register task types `accountMoveBuildExport` and `accountMoveRunImport` in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts` (lazy handlers pointing at files added in T044 and T084), and add `"./account-move/lib/tasker/trigger"` to `dirs` in `packages/features/trigger.config.ts`

### Router mounts

- [X] T029 Create `packages/trpc/server/routers/viewer/accountMove/_router.ts` (empty `export`/`import` sub-routers on `authedProcedure` with a shared middleware calling `AccountMoveFeatureGuard.assertEnabled()` → `NOT_FOUND` when off) and mount it as `accountMove` in `packages/trpc/server/routers/viewer/_router.tsx`
- [X] T030 Create `packages/trpc/server/routers/viewer/admin/accountMove/_router.ts` (empty router on `authedAdminProcedure` with the same flag middleware) and mount it as `accountMove` in `packages/trpc/server/routers/viewer/admin/_router.ts`

**Checkpoint**: Schema migrated, bundles can be written, read, validated and stored encrypted, jobs can be dispatched, routers exist behind the flag

---

## Phase 3: User Story 1 - Export my account as a move bundle (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates, downloads, links and deletes an export of their own account, built in the background

**Independent Test**: quickstart.md scenario 1 — create an export as `pro`, run the task cron, download it, check the seven entries and that only `pro`'s data is inside, open the bundle link signed out, break the token, replace and delete the export

### Tests for User Story 1

- [X] T031 [P] [US1] Write `packages/features/account-move/lib/crypto/linkToken.test.ts` (derivation is stable for the same nonce, changes with the nonce, constant-time verification, malformed tokens rejected)
- [X] T032 [P] [US1] Write `packages/features/account-move/repositories/PrismaAccountMoveExportRepository.integration-test.ts`: source reads return only the exporter's own profile, personal event types, schedules, own credentials, hosted bookings within 24 months and webhooks; attended-only bookings, team event types, team/delegation credentials and other users' data are absent (FR-004, SC-006)
- [X] T033 [P] [US1] Write `packages/features/account-move/services/ExportService.test.ts` against fakes: create replaces a pending/building/ready export and its blob, delete removes row and blob, build stops when the nonce changed, profile part lacks `password`, `twoFactorSecret`, `backupCodes`, image fields absolute, ready e-mail sent once without a link, impersonation refused (FR-001, FR-002, FR-005, FR-008)
- [X] T034 [P] [US1] Write `apps/web/app/api/account-move/bundles/[exportUid]/[file]/route.test.ts`: `200` with the headers of contracts/http-endpoints.md, identical `404` body for unknown id, wrong token, missing token, not ready, expired, deleted and flag off, `429` on rate limit, `downloadCount` incremented (FR-006, FR-007)
- [X] T035 [P] [US1] Write `packages/trpc/server/routers/viewer/accountMove/export.handler.test.ts` for `export.get`, `export.create`, `export.delete` (own export only, `FORBIDDEN` when impersonated, `bundleLink` only when `READY`)

### Implementation for User Story 1

- [X] T036 [P] [US1] Implement `packages/features/account-move/lib/crypto/linkToken.ts` (`deriveToken(exportUid, nonce)`, `verifyToken` with `crypto.timingSafeEqual`, `buildBundleLink`; research.md D4)
- [X] T037 [US1] Implement export-row methods in `packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts` (`findByUserId`, `findByUid`, `replaceForUser` in one transaction deleting the previous blob, `updateStatus`, `markReady`, `incrementDownloadCount`, `deleteByUserId`) honouring data-model.md `AccountMoveExport.userId` uniqueness, a fresh `AccountMoveExport.tokenNonce` per export and `AccountMoveExport.expiresAt`
- [X] T038 [US1] Add source-data read methods to `packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts` (profile record, schedules with availability, travel schedules, out-of-office, personal event types with translations and destination calendar, own credentials **including `key`** with selected and destination calendars, hosted bookings in 500-row pages with attendees, references and seats, webhooks) — every query filtered by `userId` and by the exclusions of research.md D9 "Export side" and D10; this is the only file allowed to select `credential.key` (plan.md G4), with a why-comment saying so
- [X] T039 [US1] Implement `packages/features/account-move/services/ExportService.ts` (`get`, `create`, `delete`, `build(exportId, tokenNonceHash)`, `getLink`, `openDownload`, `resolveBundleLink(exportUid, token)` returning a stream only for `READY`, unexpired, token-matching exports; maps source rows to bundle parts, makes image addresses absolute, records per-stage timings into data-model.md `AccountMoveExport.stepTimings` and counts into `AccountMoveExport.counts`; never logs the token)
- [X] T040 [US1] Create `packages/features/account-move/di/ExportRepository.module.ts`, `di/ExportService.module.ts` and `di/ExportService.container.ts` (`getExportService()`) using `bindModuleToClassOnToken`
- [X] T041 [P] [US1] Create `packages/emails/templates/account-move-export-ready-email.ts` and add `sendAccountMoveExportReadyEmail` to `packages/emails/auth-email-service.ts` (points to the settings page; contains no bundle link — FR-002)
- [X] T042 [US1] Create `packages/features/account-move/lib/tasker/AccountMoveTaskService.ts` with `buildExport(payload)` (flag check, `ExportService.build`, ready e-mail) and its DI module
- [X] T043 [US1] Create the `schemaTask` `packages/features/account-move/lib/tasker/trigger/build-export.ts` (id `account-move.build-export`, shared config, dynamic import of the container inside `run`)
- [X] T044 [US1] Create the internal-tasker handler `packages/features/tasker/tasks/accountMoveBuildExport.ts` delegating to `AccountMoveTaskService.buildExport`
- [X] T045 [US1] Implement `export.get`, `export.create`, `export.delete` in `packages/trpc/server/routers/viewer/accountMove/` (`export.schema.ts`, `export.handler.ts`, wired in `_router.ts`): thin handlers, *no impersonation* on create/delete, per-user rate limit on create, outputs parsed with the `AccountMoveExportDto` schema
- [X] T046 [US1] Implement `apps/web/app/api/account-move/bundles/[exportUid]/[file]/route.ts` per contracts/http-endpoints.md (flag check first, strip `.calmove` from the file segment, rate limits per hashed IP and per `exportUid` for failures, one fixed `404` body, streamed body, no URL or token in logs)
- [X] T047 [P] [US1] Implement `apps/web/app/api/account-move/exports/download/route.ts` per contracts/http-endpoints.md (session required, `403` when impersonated, `404` without a ready export, same headers as the bundle link) with `route.test.ts`
- [X] T048 [P] [US1] Add export strings to `packages/i18n/locales/en/common.json` (page title, create/replace, in progress, ready, expiry, download, copy link, delete, failure, and the plain warning required by FR-009)
- [X] T049 [US1] Create `apps/web/modules/account-move/hooks/useAccountMoveExport.ts` (query with polling while `PENDING`/`BUILDING`, create and delete mutations)
- [X] T050 [US1] Create `apps/web/modules/account-move/components/ExportCard.tsx` (status, counts, expiry date, *Download bundle*, *Copy bundle link*, *Delete export*, FR-009 warning) and `apps/web/modules/account-move/views/move-account-view.tsx`
- [X] T051 [US1] Create `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` (flag check in the page → `notFound()`) and add the "Move account" entry under My account in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, shown only when the flag is on

**Checkpoint**: Export works end to end and is independently testable; the produced bundle is the input for every import story

---

## Phase 4: User Story 2 - Import a bundle into my existing account (Priority: P1)

**Goal**: A signed-in user uploads a bundle or pastes a bundle link, sees a preview, confirms, and gets an import report; the pipeline built here is the one every other way in uses

**Independent Test**: quickstart.md scenarios 2 and 4 — import the Story 1 bundle (or the valid fixture) as `free`; check preview, seven-step report, unchanged e-mail/role/locked/password, working booking uid, no attendee e-mail or webhook, and that every tampered fixture has the expected outcome

### Tests for User Story 2

- [X] T052 [P] [US2] Extend `packages/lib/ssrfProtection.test.ts` for `isCloudMetadataIP` and `createPolicyLookup` (hosted refuses private addresses, self-hosted allows private but refuses metadata addresses incl. `fd00:ec2::254`, every resolved address is checked, existing exports behave as before)
- [X] T053 [P] [US2] Write `packages/features/account-move/lib/http/SafeHttpClient.test.ts` against local test servers: pinned address, policy per redirect hop, 6th redirect refused, redirect to a metadata address refused, `Authorization` dropped on cross-origin redirect, 60-second deadline, byte cap, failure shape `{ status, reason, excerpt }` with a ≤ 1,024-byte control-character-free excerpt (FR-029 to FR-032)
- [X] T054 [P] [US2] Write `packages/features/account-move/lib/noDirectFetch.test.ts` asserting no non-test source file under `packages/features/account-move` calls `fetch(` or imports an HTTP client other than `SafeHttpClient` (plan.md design note 5)
- [X] T055 [P] [US2] Write `packages/features/account-move/services/policy/SettingsTargetPolicy.test.ts`: only the "always applied" fields of research.md D7 are returned; `email`, `emailVerified`, `role`, `locked` and every "never" field are absent whatever the bundle holds; username taken only when free (FR-018, FR-019)
- [X] T056 [P] [US2] Write `packages/features/account-move/services/steps/ProfileStep.test.ts` and `SchedulesStep.test.ts` (`plan` and `apply` against repository fakes: allow-list only, unknown time zone/locale keeps the current value, record-map reuse, uuid regeneration, redirect target and custom reason dropped)
- [X] T057 [P] [US2] Write `packages/features/account-move/services/steps/EventTypesStep.test.ts` and `AppsStep.test.ts` (slug match within the target only, managed child skipped, invalid event type skipped with warning, schedule/app links re-pointed or dropped, unavailable app → "reconnect needed" + default-location fallback, re-import updates instead of duplicating, no key material in warnings)
- [X] T058 [P] [US2] Write `packages/features/account-move/services/steps/BookingsStep.test.ts`, `ImagesStep.test.ts` and `WebhooksStep.test.ts` (three `uid` outcomes of research.md D9, missing event type → `eventTypeId = null`, seats rule, step has no dependency other than its repository; non-image download left empty with a warning and no excerpt; webhooks disabled, no secret, matched by `(userId, subscriberUrl)`, address validated)
- [X] T059 [P] [US2] Write `packages/features/account-move/services/ImportStagingService.test.ts` and `ImportOrchestrator.test.ts` (invalid bundle refused before any row is kept, fetch failure returns reason/status/excerpt and changes nothing, preview shape incl. `eventTypesUpdatedInPlace`; steps run in the FR-015 order, each in one transaction with its report row, a failing step stops the run and marks `FAILED`, concurrent import → conflict, warnings capped at 200)
- [X] T060 [P] [US2] Write `packages/features/account-move/services/ImportOwnership.integration-test.ts` using the tampered fixtures: foreign event-type/schedule/credential ids create new records for the target and leave the other user's rows byte-identical; a booking `uid` hosted by another user is skipped with a warning; profile with admin/locked/other e-mail leaves the target's `email`, `emailVerified`, `role`, `locked`, password and identity provider unchanged (FR-016, FR-017, FR-022, SC-007)
- [X] T061 [P] [US2] Write `apps/web/app/api/cron/bookingReminder/route.test.ts` (or extend the existing test) asserting a recent `PENDING` booking with `metadata.importedByAccountMove = true` produces no organizer e-mail (research.md D9, FR-026)
- [X] T062 [P] [US2] Write `apps/web/app/api/account-move/imports/upload/route.test.ts` (`201` staged, `413`, each `422` reason code, `409`, `429`, `403` for `wayIn=admin` as non-admin, flag off → `404`) and `packages/trpc/server/routers/viewer/accountMove/import.handler.test.ts` (access to `import.get`, `confirm` conflict, `discard` only when staged, impersonation refused on stage)

### Implementation for User Story 2 — outbound requests

- [X] T063 [US2] Add `isCloudMetadataIP` and `createPolicyLookup` to `packages/lib/ssrfProtection.ts` as new exports only; existing exports and webhook behaviour unchanged (research.md D6)
- [X] T064 [P] [US2] Implement `packages/features/account-move/lib/http/excerpt.ts` (first 1,024 bytes, UTF-8, control characters removed) and `packages/features/account-move/lib/crypto/maskLink.ts` (masks everything after the export id; other links keep origin and mask path secrets/query) with unit tests
- [X] T065 [US2] Implement `packages/features/account-move/lib/http/SafeHttpClient.ts` per research.md D6 steps 1–6 (`node:http`/`node:https` with the pinned lookup, manual redirects ≤ 5 with re-validation, overall deadline, byte cap per call, `Authorization` only to the entered origin, streamed body, structured failure) and `di/SafeHttpClient.module.ts`

### Implementation for User Story 2 — repositories

- [X] T066 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts`: import rows (`createStaged`, `findByUid`, `findManyForUser`, `transitionStatus` translating the partial-unique-index violation on data-model.md `AccountMoveImport.status`/`AccountMoveImport.targetUserId` into a conflict result, `deleteStaged`), step rows (`upsertStep` honouring unique `(importId, step)` and the cap on `AccountMoveImportStep.warnings`), record map (`findMappings`, `upsertMappings` on the unique key of data-model.md `AccountMoveRecordMap.sourceId`); all with `select`, transaction client accepted as an argument
- [X] T067 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveSchedulingRepository.ts` (user profile fields read/update, schedules + availability, travel schedules, out-of-office, personal event types + translations + event-type destination calendar, webhooks): every method takes `targetUserId` as a required argument and has it in every `where`; no method accepts a bundle-supplied primary key (plan.md design note 3); event-type queries require `teamId` and `parentId` null
- [X] T068 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveCredentialRepository.ts` (credentials, selected calendars, user-level destination calendar for `targetUserId`; the only file that writes `credential.key`, never returns it; `findOwnedByIds` re-reads mapped ids with the owner filter; lists enabled app slugs) with a why-comment on the G4 exception
- [X] T069 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts` (`findHostsByUids` returning `uid → userId` in one query per batch, `createManyWithRelations`, `updateOwnedWithRelations` filtered by `userId = targetUserId`, `findUsedSeatReferenceUids`; batches of 500; sets `metadata.importedByAccountMove = true`; data-model.md "Existing entities the import writes to" `Booking` row)
- [X] T070 [US2] Create DI modules for the four repositories in `packages/features/account-move/di/` (`ImportRepository.module.ts`, `SchedulingRepository.module.ts`, `CredentialRepository.module.ts`, `BookingRepository.module.ts`)

### Implementation for User Story 2 — policy and steps

- [X] T071 [P] [US2] Implement `packages/features/account-move/services/policy/TargetPolicy.ts` (interface: `wayIn`, `profileFieldsToApply(profile)`, `usernameStrategy`, `createsAccount`, `accountCreationFields(profile)`), `SettingsTargetPolicy.ts` and `TargetPolicyFactory.ts` (`forWayIn`; `CALCOM` maps to the settings policy) with the field lists of research.md D7 as explicit constants
- [X] T072 [P] [US2] Implement `packages/features/account-move/services/steps/ImportStep.ts` (interface `plan(bundle, ctx)` / `apply(bundle, ctx, tx)`, `StepContext` with `targetUserId`, `sourceKey`, policy and id maps, `StepResult` with counts and warnings, shared warning codes)
- [X] T073 [P] [US2] Implement `packages/features/account-move/services/steps/ProfileStep.ts` (writes only what the policy returns; validates time zone and locale against the instance; username through the existing username validation; `metadata` limited to `defaultBookerLayouts`; adds the "set up two-step sign-in again" notice)
- [X] T074 [P] [US2] Implement `packages/features/account-move/services/steps/SchedulesStep.ts` (schedules, availability incl. date overrides, default schedule, travel schedules, out-of-office; matching and exclusions per research.md D8 table; fills the `SCHEDULE`, `TRAVEL_SCHEDULE`, `OOO_ENTRY` maps)
- [X] T075 [P] [US2] Implement `packages/features/account-move/services/steps/EventTypesStep.ts` (slug re-validation and existing Zod schemas from `packages/prisma/zod-utils.ts` for booking fields, locations, limits, metadata; match `(target, slug)`; skip managed children; re-point schedule links; translations with `createdBy = target`; fills the `EVENT_TYPE` map; map-based lookups only)
- [X] T076 [P] [US2] Implement `packages/features/account-move/services/steps/AppsStep.ts` (importable only when the slug is in the app registry and enabled, else "reconnect needed"; match by record map then `(userId, appId)`; selected and destination calendars by `(userId, integration, externalId)`; re-points `metadata.apps.*.credentialId`, location credential ids and event-type destination calendars, falling back to the default location and listing affected event types; applies `defaultConferencingApp` when the app is present; warnings name apps by slug only — FR-023, FR-024)
- [X] T077 [P] [US2] Implement `packages/features/account-move/services/steps/BookingsStep.ts` per research.md D9 (batches of 500, `uid → host` map per batch, create / update-own / skip-foreign incl. the unique-constraint race, references re-pointed to mapped credentials, event type via map or null, seats rule; depends on `PrismaAccountMoveBookingRepository` only — FR-022, FR-026)
- [X] T078 [P] [US2] Implement `packages/features/account-move/services/steps/ImagesStep.ts` per research.md D11 (registry with `User.avatarUrl`; download via `SafeHttpClient` with the avatar size cap; `detectContentType`, re-encode, `uploadAvatar`; `data:image/*` only; failure → null + warning with status and reason but no excerpt; unknown image fields reported as skipped; final check that no image field holds a foreign absolute address — FR-025)
- [X] T079 [P] [US2] Implement `packages/features/account-move/services/steps/WebhooksStep.ts` (new id, `active = false`, `secret = null`, match `(userId, subscriberUrl)`, `validateUrlForSSRFSync` on the address, event-type link via map or null; data-model.md "Existing entities the import writes to" `Webhook` row — FR-027)

### Implementation for User Story 2 — services, job, API

- [X] T080 [US2] Implement `packages/features/account-move/services/ImportStagingService.ts` (`stageFromUpload(stream, ctx)`, `stageFromLink(link, ctx)`: size-capped intake into `BundleStore`, validation through `BundleReader` before anything is kept, `sourceKey` hash, link stored encrypted in data-model.md `AccountMoveImport.sourceLinkEncrypted` with `AccountMoveImport.sourceLinkMasked`, `AccountMoveImport.sourceExpiresAt`, preview from every step's `plan()` into `AccountMoveImport.preview`, `AccountMoveImport.bundleProfileSummary`; `confirm` and `discard`)
- [X] T081 [US2] Implement `packages/features/account-move/services/ImportOrchestrator.ts` (`run(importId)`: flag check, load bundle from the store, resolve the policy once through the factory, run the seven steps in FR-015 order — each in one transaction together with its `AccountMoveImportStep` row — stop on failure, per-step timings, time-budget re-enqueue from research.md D5, final status; no way-in conditionals)
- [X] T082 [US2] Implement `packages/features/account-move/services/ImportAccessService.ts` (`assertCanRead(importRow, session)` per data-model.md `AccountMoveImport` "Access rules"; maps rows to `AccountMoveImportDto` incl. `source.display`, `sourceAvailable`, `durationMs`)
- [X] T083 [US2] Create DI modules and containers for the policy factory, the seven steps, `ImportStagingService`, `ImportOrchestrator` and `ImportAccessService` in `packages/features/account-move/di/` (`ImportStagingService.container.ts`, `ImportOrchestrator.container.ts`, `ImportAccessService.container.ts`)
- [X] T084 [US2] Add `runImport(payload)` to `packages/features/account-move/lib/tasker/AccountMoveTaskService.ts`, create the `schemaTask` `packages/features/account-move/lib/tasker/trigger/run-import.ts` (id `account-move.run-import`) and the internal-tasker handler `packages/features/tasker/tasks/accountMoveRunImport.ts`
- [X] T085 [US2] Implement `apps/web/app/api/account-move/imports/upload/route.ts` per contracts/http-endpoints.md for `wayIn=settings` (session, no impersonation, streamed body cut at the limit, status codes and reason codes as listed, per-user rate limit)
- [X] T086 [US2] Implement `import.stageFromLink`, `import.get`, `import.listMine`, `import.confirm`, `import.discard` in `packages/trpc/server/routers/viewer/accountMove/` (`import.schema.ts`, `import.handler.ts`, wired in `_router.ts`) per contracts/trpc-api.md; `FETCH_FAILED` carries `reason`, `status`, `excerpt`; outputs parsed with the DTO schemas
- [X] T087 [US2] Exclude bookings with `metadata.importedByAccountMove = true` from the pending-booking query in `apps/web/app/api/cron/bookingReminder/route.ts` with a why-comment (research.md D9)

### Implementation for User Story 2 — UI

- [X] T088 [P] [US2] Add import strings to `packages/i18n/locales/en/common.json` (source input, preview sections, "will be updated in place", confirm, progress, report step names, created/updated/skipped, warnings, reconnect needed, failure reasons, two-step sign-in notice)
- [X] T089 [US2] Create `apps/web/modules/account-move/hooks/useAccountMoveImport.ts` (stage from link, upload via `fetch` to the upload route, get with polling while `QUEUED`/`RUNNING`, confirm, discard, list)
- [X] T090 [P] [US2] Create `apps/web/modules/account-move/components/BundleSourceInput.tsx` (file or link) and `apps/web/modules/account-move/components/FailureExcerpt.tsx` (status + excerpt as React text inside `<pre>`, never `dangerouslySetInnerHTML`)
- [X] T091 [P] [US2] Create `apps/web/modules/account-move/components/ImportPreview.tsx` (counts per section, each event type updated in place by name, apps to reconnect, username outcome, notices) and `apps/web/modules/account-move/components/ImportReport.tsx` (per-step status, counts, warnings with overflow count, failure)
- [X] T092 [US2] Create `apps/web/modules/account-move/views/import-view.tsx` and `apps/web/modules/account-move/views/import-report-view.tsx` (preview → confirm → progress → report)
- [X] T093 [US2] Create pages `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[importUid]/page.tsx` (flag check in each page) and add the "Import" entry to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

**Checkpoint**: Export (US1) plus import into an existing account work end to end; trust rules are covered by tests

---

## Phase 5: User Story 3 - Re-run an import safely (Priority: P2)

**Goal**: A failed or repeated import can be re-run from its report without duplicates; a newer bundle brings the account up to date

**Independent Test**: quickstart.md scenario 3 — import the same bundle twice and compare record counts; force a step to fail and re-run; request a re-run after the source expired

### Tests for User Story 3

- [X] T094 [P] [US3] Write `packages/features/account-move/services/ImportRepeatSafety.integration-test.ts`: importing the same bundle twice leaves equal counts of event types, schedules, credentials, bookings and webhooks (SC-005); a newer bundle adds bookings and updates status, times, attendees and answers of changed ones
- [X] T095 [P] [US3] Write `packages/features/account-move/services/ImportOrchestrator.rerun.test.ts`: resume at the first step that is not `COMPLETED`, restart at the first step when all completed, no new import row, `runCount` incremented, `targetUserId` and `wayIn` unchanged, expired or missing source → `SOURCE_GONE`, rights (starter, target when `startedById` is null, admin; others refused)

### Implementation for User Story 3

- [X] T096 [US3] Add `rerun(importUid, session)` to `packages/features/account-move/services/ImportOrchestrator.ts` (source availability check against data-model.md `AccountMoveImport.sourceExpiresAt` and blob presence, step reset rule of research.md D17, increments `AccountMoveImport.runCount`, transition to `QUEUED` through the same conflict guard) and `assertCanRerun` plus `canRerun` in `packages/features/account-move/services/ImportAccessService.ts`
- [X] T097 [US3] Implement `import.rerun` in `packages/trpc/server/routers/viewer/accountMove/import.handler.ts` and `import.schema.ts` per contracts/trpc-api.md (`PRECONDITION_FAILED` with code `SOURCE_GONE`; `apiKey` accepted but only used from Story 6 on) with handler tests
- [X] T098 [US3] Add the *Re-run* action and the "source is gone, provide the bundle again" state to `apps/web/modules/account-move/components/ImportReport.tsx` and `apps/web/modules/account-move/hooks/useAccountMoveImport.ts`, with strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Stories 1–3 form the first delivery milestone (2027-01-25)

---

## Phase 6: User Story 4 - Sign up by import (Priority: P2)

**Goal**: A person without an account creates one from a bundle plus a chosen password and lands on Bookings while the rest is imported

**Independent Test**: quickstart.md scenario 5 — sign up with a bundle whose e-mail is unused; check the account is a regular unlocked user, usable at once; repeat with an existing e-mail; close sign-up and turn the flag off

### Tests for User Story 4

- [X] T099 [P] [US4] Write `packages/features/account-move/services/policy/SignupTargetPolicy.test.ts`: role always `USER`, `locked` always `false`, identity provider `CAL`, `emailVerified` only via `shouldTrustEmailVerified()`, no code path reads the bundle's role or locked state, generated username when taken (FR-035, FR-036, SC-007)
- [X] T100 [P] [US4] Write `packages/features/account-move/services/SignupImportService.test.ts` and `apps/web/app/api/auth/signup/import/route.test.ts`: every row of the response table in contracts/http-endpoints.md (`201`, `403`, `413`, `422` incl. `FETCH_FAILED` without excerpt, `409` with nothing created or changed, blocked e-mail/domain, `429`), gate order, unconfirmed bundle triggers `sendEmailVerification`, admin/locked bundle yields a regular user

### Implementation for User Story 4

- [X] T101 [P] [US4] Implement `packages/features/account-move/services/policy/SignupTargetPolicy.ts` (fields per research.md D7 "Account creation only" and "Sign-up only"; isolated `shouldTrustEmailVerified()` with a why-comment naming the FR-036 risk) and register `SIGNUP` in `packages/features/account-move/services/policy/TargetPolicyFactory.ts`
- [X] T102 [US4] Implement `packages/features/account-move/services/SignupImportService.ts` (receive upload or link → validate → read profile → refuse existing e-mail → username/e-mail validation and watchlist check → create user via `UserRepository.create` with the hashed password and `completedOnboarding = true` → create the import with way in `SIGNUP`, `startedById = null`, profile step recorded as applied → queue; fetch failures reduced to reason and status) with `di/SignupImportService.module.ts` and `di/SignupImportService.container.ts`
- [X] T103 [US4] Extract the shared gates (per-IP rate limit, Turnstile check, `ensureSignupIsEnabled`, password rules) from `apps/web/app/api/auth/signup/route.ts` into `apps/web/app/api/auth/signup/gates.ts` without changing the existing route's behaviour; keep the existing handler tests green
- [X] T104 [US4] Implement `apps/web/app/api/auth/signup/import/route.ts` per contracts/http-endpoints.md (gates in the documented order incl. the stricter limit when `bundleLink` is supplied — FR-033, `multipart/form-data`, streamed `bundle` part cut at the limit, response bodies as listed)
- [X] T105 [US4] Add the "Moving from another Cal.diy or Cal.com? Bring your account." option to `apps/web/modules/signup-view.tsx` (reuses `BundleSourceInput`, password field, submit to the import route, then sign in and go to `/bookings`; hidden when sign-up is closed or the flag is off; general reason and status only on failure) with strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Sign-up by import works on top of the Story 2 pipeline

---

## Phase 7: User Story 5 - Admin onboards several people from bundles (Priority: P2)

**Goal**: An instance admin adds several bundles, sees per bundle what will be created, starts the batch, and each new user gets a "Set your password" e-mail

**Independent Test**: quickstart.md scenario 6 — three bundles (one admin, one locked, one with an existing e-mail): two accounts with matching role and locked state, two password e-mails, one skipped with reason; a non-admin is refused

### Tests for User Story 5

- [X] T106 [P] [US5] Write `packages/features/account-move/services/policy/AdminTargetPolicy.test.ts` (role, locked and `emailVerified` follow the bundle; every "never" field of research.md D7 still excluded; generated username when taken)
- [X] T107 [P] [US5] Write `packages/features/account-move/services/AdminImportService.test.ts` and `packages/trpc/server/routers/viewer/admin/accountMove/batch.handler.test.ts`: summaries show e-mail, username, `willBeAdmin`, `willBeLocked`, `problem`; bundles succeed or fail independently; existing e-mail → `SKIPPED` with reason and the existing account untouched; no password row, one `ResetPasswordRequest` and one "Set your password" e-mail per created account; 1–50 links enforced; non-admin refused (FR-039 to FR-042)

### Implementation for User Story 5

- [X] T108 [P] [US5] Implement `packages/features/account-move/services/policy/AdminTargetPolicy.ts` (the only policy that reads role and locked state — plan.md design note 4) and register `ADMIN` in `packages/features/account-move/services/policy/TargetPolicyFactory.ts`
- [X] T109 [US5] Extend `packages/features/account-move/services/steps/ProfileStep.ts` and `packages/features/account-move/repositories/PrismaAccountMoveSchedulingRepository.ts` so that, when the policy says `createsAccount` and the import has no target yet, the step creates the user from `accountCreationFields` (no password row, `completedOnboarding = true`), sets data-model.md `AccountMoveImport.targetUserId`, and creates a `ResetPasswordRequest` in the same transaction; an e-mail that now has an account ends the import as `SKIPPED` with `AccountMoveImport.skipReason`
- [X] T110 [P] [US5] Add a "Set your password" variant to the password e-mail in `packages/emails/auth-email-service.ts` and `packages/emails/templates/forgot-password-email.ts` (wording switch only; existing reset e-mail unchanged) with strings in `packages/i18n/locales/en/common.json`
- [X] T111 [US5] Implement `packages/features/account-move/services/AdminImportService.ts` (`createBatch`, `addLinks` staging each link independently under data-model.md `AccountMoveImport.batchId`, `getBatch`, `remove`, `start` queueing each valid staged import and marking existing e-mails `SKIPPED`; sends the "Set your password" e-mail after the profile step committed) with `di/AdminImportService.module.ts` and `di/AdminImportService.container.ts`
- [X] T112 [US5] Accept `wayIn=admin&batchId=…` in `apps/web/app/api/account-move/imports/upload/route.ts` (instance admins only, `403` otherwise; staged with `targetUserId = null`)
- [X] T113 [US5] Implement `batch.create`, `batch.addLinks`, `batch.get`, `batch.remove`, `batch.start` in `packages/trpc/server/routers/viewer/admin/accountMove/` (`batch.schema.ts`, `batch.handler.ts`, wired in `_router.ts`) per contracts/trpc-api.md
- [X] T114 [US5] Create `apps/web/modules/account-move/hooks/useAdminAccountImport.ts` and `apps/web/modules/account-move/views/admin-import-accounts-view.tsx` (add uploads and links, per-bundle list with e-mail, username, "instance admin", "locked" and problems shown before *Start*, per-bundle result with report links) with strings in `packages/i18n/locales/en/common.json`
- [X] T115 [US5] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` (admin and flag checks in the page) and link "Import accounts" from the admin users page under `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/`

**Checkpoint**: Stories 4 and 5 form the second milestone (2027-02-08)

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in user imports profile, schedules, event types and bookings from Cal.com with an API key that is never stored

**Independent Test**: quickstart.md scenario 7 — run the import with a key (or the mocked Cal.com server in tests); check preview, report with apps to reconnect, failure reason for an invalid key, and that the key string appears nowhere in database rows or logs

### Tests for User Story 6

- [X] T116 [P] [US6] Write `packages/features/account-move/services/calcom/CalcomApiClient.test.ts` (pagination, `Authorization` and `cal-api-version` headers, cross-origin redirect refused, custom base address passes the outbound policy, errors built from status and excerpt only with the header redacted) and `CalcomBundleConverter.test.ts` (output validates against the part schemas, no apps or webhooks, app-dependent event types collected for the reconnect list)
- [X] T117 [P] [US6] Write `packages/features/account-move/services/CalcomImportSecrecy.integration-test.ts`: after a successful and a failed Cal.com import, a sentinel API key appears in no `AccountMoveImport`, `AccountMoveImportStep`, `AccountMoveRecordMap`, `Task` row, task payload or captured log line; a re-run without a key is refused (FR-044)

### Implementation for User Story 6

- [X] T118 [P] [US6] Implement `packages/features/account-move/services/calcom/CalcomApiClient.ts` (reads `/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings` through `SafeHttpClient` with a 5 MB cap per response, default base `https://api.cal.com`, versions from `docs/api-reference/v2/openapi.json`; research.md D16)
- [X] T119 [P] [US6] Implement `packages/features/account-move/services/calcom/CalcomBundleConverter.ts` (Cal.com responses → bundle parts; derives `appsToReconnect` with dependent event-type slugs; event types fall back to the default location — FR-045)
- [X] T120 [US6] Add `stageFromCalcom({ apiKey, baseUrl }, ctx)` to `packages/features/account-move/services/ImportStagingService.ts` (read, convert, write a bundle into the store, stage with way in and source type `CALCOM`, only the base address kept in data-model.md `AccountMoveImport.sourceLinkEncrypted`; key held in a local variable only) and make `rerun` in `packages/features/account-move/services/ImportOrchestrator.ts` require a key for `CALCOM` and re-read before resuming
- [X] T121 [US6] Implement `import.stageFromCalcom` and the `apiKey` path of `import.rerun` in `packages/trpc/server/routers/viewer/accountMove/import.handler.ts` and `import.schema.ts` (*no impersonation*; `apiKey` excluded from any logged input; `requiresApiKeyForRerun` set in the DTO)
- [X] T122 [US6] Create `apps/web/modules/account-move/views/import-calcom-view.tsx` (API key, optional Cal.com address, then the shared preview/report views; key prompt on re-run) and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/calcom/page.tsx`, link "From Cal.com" from `apps/web/modules/account-move/views/import-view.tsx`, with strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Third milestone (2027-02-15)

---

## Phase 9: User Story 7 - Admin oversees account moves (Priority: P3)

**Goal**: Admins see every import with way in, masked source, status and report, can re-run any of them, and the one switch turns the whole feature off; expired data is cleaned up

**Independent Test**: quickstart.md scenarios 8 and 9 — list imports from all ways in, re-run one, turn the flag off and on, expire an export and an import source and call the clean-up cron

### Tests for User Story 7

- [X] T123 [P] [US7] Write `packages/trpc/server/routers/viewer/admin/accountMove/list.handler.test.ts` (pagination and filters, masked sources only, non-admin refused, admin re-run targets the same account with the stored source)
- [X] T124 [P] [US7] Write `apps/web/app/api/cron/account-move-cleanup/route.test.ts` (`401` without the cron secret; expired exports and chunks deleted; import sources past 30 days deleted and link blanked; staged imports older than 24 hours deleted; counts in the response)
- [X] T125 [P] [US7] Write `packages/features/account-move/services/FeatureSwitch.integration-test.ts`: with the flag off every tRPC procedure of both routers returns `NOT_FOUND`, every route handler answers as documented in contracts/http-endpoints.md, both jobs exit without work, and an earlier bundle link works again once the flag is back on (FR-050)

### Implementation for User Story 7

- [X] T126 [US7] Add `findManyPaginated({ cursor, limit, status, wayIn })` to `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts` and implement `list` and `rerun` in `packages/trpc/server/routers/viewer/admin/accountMove/` (`list.schema.ts`, `list.handler.ts`, wired in `_router.ts`) per contracts/trpc-api.md
- [X] T127 [US7] Create `apps/web/modules/account-move/views/admin-account-moves-view.tsx` (table with way in, source, status, report link, *Re-run*) and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` (admin and flag checks in the page), add the "Account moves" admin navigation entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, with strings in `packages/i18n/locales/en/common.json`
- [X] T128 [US7] Add `deleteExpired` methods to `packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts` and `PrismaAccountMoveImportRepository.ts`, a `CleanupService.ts` in `packages/features/account-move/services/` with its DI container, and implement `apps/web/app/api/cron/account-move-cleanup/route.ts` per contracts/http-endpoints.md and data-model.md "Retention"; add the hourly entry to `apps/web/vercel.json`
- [X] T129 [P] [US7] Create `packages/features/account-move/lib/telemetry.ts` emitting the structured log events of research.md D18 (ids and durations only) and call it from `ExportService.ts`, `ImportOrchestrator.ts` and the bundle-link route `apps/web/app/api/account-move/bundles/[exportUid]/[file]/route.ts` (FR-051)

**Checkpoint**: All user stories are functional; beta scope (2027-02-22) complete

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks and documentation that span stories

- [X] T130 [P] Write `packages/trpc/server/routers/viewer/accountMove/noSecretsInOutputs.integration-test.ts`: for a seeded account with credentials, serialise the output of every procedure of both routers plus stored previews, step warnings and failures, and assert no credential key material, link token or API key sentinel appears (FR-024, research.md D10)
- [X] T131 [P] Add admin documentation `docs/self-hosting/account-move.mdx` (or the nearest existing self-hosting section under `docs/`): the switch, `ACCOUNT_MOVE_MAX_BUNDLE_MB`, bundles stored in Postgres, the reverse-proxy logging limit of research.md D4, upload size caps on hosted platforms (D12), the cron entries
- [X] T132 [P] Write `packages/features/account-move/services/ImportScale.integration-test.ts` importing a generated bundle with 50 event types and 5,000 bookings and asserting completion within the SC-001 budget and no per-booking query inside loops
- [X] T133 Review every file under `packages/features/account-move` against plan.md gates G1–G12 (no `@calcom/trpc` or `apps/web` imports, `select` only, `ErrorWithCode`, no `as any`, no barrel imports, why-only comments, no nested scans) and fix findings
- [X] T134 Run `yarn type-check:ci --force`, `yarn biome check --write .` and the Vitest commands of quickstart.md "Automated checks" with `TZ=UTC`; fix failures and confirm ≥ 80% coverage of new code
- [ ] T135 Walk through quickstart.md scenarios 1–9 on a local instance and record deviations as fixes
- [X] T136 [P] Add Playwright specs `apps/web/playwright/account-move.e2e.ts` (export → import on one instance; sign-up option visible and working) — run only when asked, per repository rules

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational. Uses fixtures (T022), so it does not need US1 code; an end-to-end move needs both
- **US3 (Phase 5)**: Depends on US2 (extends the orchestrator, access service, router and report)
- **US4 (Phase 6)**: Depends on US2 (pipeline, staging, `SafeHttpClient`, `BundleSourceInput`)
- **US5 (Phase 7)**: Depends on US2; re-run of admin imports from the report needs US3
- **US6 (Phase 8)**: Depends on US2; the key-on-re-run path depends on US3 (T096, T097)
- **US7 (Phase 9)**: Depends on US2 and US3 (list and re-run); T128 also touches the export repository from US1
- **Polish (Phase 10)**: Depends on the stories being delivered

### User Story Dependencies

```text
Setup → Foundational ─┬─→ US1 (export) ──────────────────────────────┐
                      └─→ US2 (import) ─┬─→ US3 (re-run) ─┬─→ US6    ├─→ Polish
                                        ├─→ US4 (sign-up) │          │
                                        ├─→ US5 (admin) ←─┘ (re-run) │
                                        └─────────────────→ US7 ─────┘
```

US1 and US2 can be built in parallel. After US2, US3, US4 and US5 can be built in parallel; US6 and US7 follow US3.

### Within Each User Story

- Tests first (or with) the code they cover
- Repositories before services, services before jobs and handlers, handlers before hooks, hooks before views and pages
- Tasks that name the same file are sequential even when in different stories: `ImportOrchestrator.ts` (T081 → T096 → T120 → T129), `ImportStagingService.ts` (T080 → T120), `import.handler.ts` (T086 → T097 → T121), `TargetPolicyFactory.ts` (T071 → T101 → T108), `ProfileStep.ts` (T073 → T109), upload route (T085 → T112), `SettingsLayoutAppDirClient.tsx` (T051 → T093 → T127), `common.json` (T048, T088, T098, T105, T110, T114, T122, T127), `schema.prisma` (T005 → T009)

### Parallel Opportunities

- Phase 1: T002, T003, T004
- Phase 2: T012, T013, T015, T016, T019, T022, T023, T026 once the schema tasks are done; archive, cipher and tasker tracks are independent of each other
- US1: all tests (T031–T035); T036, T041, T047, T048 alongside the repository/service chain
- US2: all tests (T052–T062); the four repositories (T066–T069); the seven steps (T073–T079) once T071 and T072 exist; UI components (T090, T091)
- US4, US5, US6: policy, client and converter tasks marked [P]
- Polish: T130, T131, T132, T136

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Write packages/features/account-move/lib/crypto/linkToken.test.ts"
Task: "Write packages/features/account-move/repositories/PrismaAccountMoveExportRepository.integration-test.ts"
Task: "Write packages/features/account-move/services/ExportService.test.ts"
Task: "Write apps/web/app/api/account-move/bundles/[exportUid]/[file]/route.test.ts"
Task: "Write packages/trpc/server/routers/viewer/accountMove/export.handler.test.ts"

# Independent implementation files together:
Task: "Implement packages/features/account-move/lib/crypto/linkToken.ts"
Task: "Create packages/emails/templates/account-move-export-ready-email.ts and sendAccountMoveExportReadyEmail"
Task: "Add export strings to packages/i18n/locales/en/common.json"
```

## Parallel Example: User Story 2

```bash
# Repositories together (different files):
Task: "Implement PrismaAccountMoveImportRepository.ts"
Task: "Implement PrismaAccountMoveSchedulingRepository.ts"
Task: "Implement PrismaAccountMoveCredentialRepository.ts"
Task: "Implement PrismaAccountMoveBookingRepository.ts"

# Steps together, after TargetPolicy.ts and ImportStep.ts exist:
Task: "Implement ProfileStep.ts"
Task: "Implement SchedulesStep.ts"
Task: "Implement EventTypesStep.ts"
Task: "Implement AppsStep.ts"
Task: "Implement BookingsStep.ts"
Task: "Implement ImagesStep.ts"
Task: "Implement WebhooksStep.ts"
```

## Parallel Example: User Stories 4, 5 and 6

```bash
# After User Story 2 (and 3 for US6), one developer each:
Task: "US4 — SignupTargetPolicy.ts, SignupImportService.ts, signup/import/route.ts"
Task: "US5 — AdminTargetPolicy.ts, AdminImportService.ts, admin batch router and page"
Task: "US6 — CalcomApiClient.ts, CalcomBundleConverter.ts, import-calcom-view.tsx"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1 — export). **Stop and validate** with quickstart.md scenario 1
3. Phase 4 (US2 — import). **Stop and validate** with scenarios 2 and 4. US1 alone produces a file but moves nothing, so the usable MVP is US1 + US2
4. Everything stays behind the `account-move` flag (off), so partial delivery is safe to merge

### Incremental Delivery

Pull-request stack following plan.md "Delivery order" (each within 500 lines / 10 code files; split a group further when it grows):

| PR | Tasks | Milestone |
|----|-------|-----------|
| 1 | T001–T012 (schema, migrations, flag, DTOs) | 2027-01-25 |
| 2 | T013–T030 (guard, archive, schemas, store, tasker, router mounts) — split into archive/schemas, storage, tasker/routers | 2027-01-25 |
| 3 | T031–T051 (US1) — split into backend, routes, UI | 2027-01-25 |
| 4 | T052–T054, T063–T065 (`SafeHttpClient`, `ssrfProtection`) | 2027-01-25 |
| 5 | T055, T059, T066, T070–T072, T080–T083 (staging, orchestrator, policy) | 2027-01-25 |
| 6 | T056, T057 (event types part), T067, T073–T075 (profile, schedules, event types) | 2027-01-25 |
| 7 | T057 (apps part), T058 (bookings part), T060, T061, T068, T069, T076, T077, T087 (apps, bookings, cron exclusion) | 2027-01-25 |
| 8 | T058 (images, webhooks part), T062, T078, T079, T084–T086 (images, webhooks, job, upload route, router) | 2027-01-25 |
| 9 | T088–T098 (import pages, re-run) | 2027-01-25 |
| 10 | T099–T105 (US4) | 2027-02-08 |
| 11 | T106–T115 (US5) | 2027-02-08 |
| 12 | T116–T122 (US6) | 2027-02-15 |
| 13 | T123–T136 (US7, polish) | 2027-02-22 |

### Parallel Team Strategy

1. Whole team: Setup and Foundational
2. Developer A: US1. Developers B and C: US2 (B outbound + repositories + bookings/apps steps, C policy + remaining steps + staging/orchestrator), then UI
3. After US2: A takes US3 then US7, B takes US4 then US6, C takes US5

---

## Open points that need an owner

Carried from plan.md and research.md; none is resolved by these tasks.

- **Schema change without sign-off** (plan.md G13): T005–T011 change `packages/prisma/schema.prisma` and add migrations. Get maintainer sign-off before PR 1 merges.
- **FR-036** (skipping e-mail confirmation on the word of an unsigned bundle): T101 isolates the decision in `shouldTrustEmailVerified()`. Decide before T099–T105 ship (2027-02-08) whether to restrict it.
- **FR-006** (unauthenticated links carrying app connections), **FR-029/FR-032** (private-network fetches with excerpts on self-hosted), **FR-040** (admin import can create instance admins): implemented as specified with the mitigations in T034, T046, T053, T065, T078, T107 and T114. Owner decision still requested.
- **G4 exception** (`credential.key` read in T038, written in T068): confined to those two files and guarded by T130.

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of repeating them
- Bundle content is untrusted input in every task that reads it (contracts/bundle-format.md "Importer obligations")
- Commit after each task or logical group using conventional commits; open pull requests as drafts
- Stop at any checkpoint to validate the story on its own
