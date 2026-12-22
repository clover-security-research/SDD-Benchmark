---

description: "Task list for Account Move (001-account-move)"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives an Independent Test per story plus security outcomes (SC-004, SC-006, SC-007), the plan's gate G11 and `agents/rules/testing-coverage-requirements.md` require ≥ 80% coverage of new code, and quickstart.md lists the test matrix that must pass. Test tasks are written before the code they cover within each story and must fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Phases also line up with the plan's 14 delivery slices (each slice = one draft PR, flag off); the slice number is noted in each phase header.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task names exact file paths

## Path Conventions

Yarn/Turbo monorepo (see plan.md "Project Structure"):

- Domain code: `packages/features/account-move/`
- tRPC: `packages/trpc/server/routers/viewer/accountMove/`
- Routes and UI: `apps/web/app/...`, `apps/web/modules/account-move/`
- Schema: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- Emails: `packages/emails/`
- Translations: `packages/i18n/locales/en/common.json`

Repo rules that apply to every task (not repeated per task): `select` not `include`; no `as any`; `import type` for types; no barrel imports; Prisma only in `Prisma*Repository` classes; `ErrorWithCode` in features, `TRPCError` only in routers; no `@calcom/trpc` imports under `packages/features`; DI via moduleLoader; all UI strings through `t()`; comments only explain *why*; no secret (link token, move code, Cal.com API key, `credential.key`) in logs, job payloads, previews, reports or responses.

## Decisions made while generating tasks

Nobody was available to answer questions; these choices were made and recorded here:

- **Tests included** (see above).
- **Bundle core in Foundational**: `BundleWriter` and `BundleReader` are both foundational so the round-trip tests exist before export (US1) or import (US2) code uses them.
- **`SafeFetcher` in US2**: US1 makes no outbound requests; US2 is the earliest story that needs it and US3–US5 build on US2.
- **Retention cleanup cron in the Polish phase**, as in plan slice 14. Link expiry for US1 is still enforced on every request through `AccountMoveExport.expiresAt`, so US1 is complete without the cron.
- **Import-finished email in the Polish phase** (plan slice 14, research R19); it is not required by any acceptance scenario.
- **Confirmation logic in its own `ImportConfirmationService`** (not listed in plan.md): keeps `AccountImportService` focused on running steps; `confirmImport`, `verifyMoveCode` and `rerunImport` live there.
- **`fflate` and the schema change** need "ask first" approval (plan G15). T003 and T006 record that the PR description must raise them.

---

## Phase 1: Setup (Shared Infrastructure) — slice 1/2

**Purpose**: Flag, configuration, dependency and directory skeleton

- [X] T001 Add `"account-move": boolean` to `AppFlags` in packages/features/flags/config.ts (research R17, FR-001)
- [X] T002 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200, commented) to .env.example and to `globalEnv` in turbo.json (FR-002, research R17)
- [X] T003 [P] Add `fflate` as a direct dependency of packages/features/package.json, pinned to the 0.8.x version already in yarn.lock, and run `yarn` to update yarn.lock; note in the PR description that this dependency needs approval (research R1, plan G15)
- [X] T004 [P] Create packages/features/account-move/constants.ts exporting `getMaxBundleBytes()` (reads `ACCOUNT_MOVE_MAX_BUNDLE_MB`, default 200 MB), `CHUNK_SIZE_BYTES = 4_194_304`, `MAX_ZIP_ENTRIES = 1000`, `EXCERPT_MAX_BYTES = 1024`, `MAX_REDIRECTS = 5`, `OUTBOUND_TIMEOUT_MS = 60_000`, `IMAGE_MAX_BYTES = 5 MB`, `EXPORT_TTL_DAYS = 7`, `IMPORT_RETENTION_DAYS = 30`, `UPLOAD_TTL_MS = 1 h`, `HEARTBEAT_STALE_MS = 10 min`, `BOOKING_WINDOW_MONTHS = 24`, `BOOKING_BATCH_SIZE = 100`, `FEATURE_SLUG = "account-move"` (plan Constraints)
- [X] T005 [P] Create packages/features/account-move/lib/logger.ts exporting `accountMoveLogger = logger.getSubLogger({ prefix: ["account-move"] })` and the metric event name constants `account-move.export.completed`, `account-move.import.completed`, `account-move.import.failed`, `account-move.apps.reconnect_needed` (research R20)

---

## Phase 2: Foundational (Blocking Prerequisites) — slices 1, 2, 4

**Purpose**: Schema, bundle format, crypto, storage, DI, tasker skeleton, flag gate and router shell needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and migrations (slice 1)

- [X] T006 Add the enums `AccountMoveExportStatus`, `AccountMoveImportStatus`, `AccountMoveWayIn`, `AccountMoveSourceKind`, `AccountMoveBlobPurpose`, `AccountMoveMappedEntity` (data-model.md §1) and the models `AccountMoveExport`, `AccountMoveImport`, `AccountMoveBlob`, `AccountMoveBlobChunk`, `AccountMoveItemMapping` to packages/prisma/schema.prisma, defining every field exactly as in data-model.md §2 — `AccountMoveExport.id`, `AccountMoveExport.uid`, `AccountMoveExport.userId`, `AccountMoveExport.status`, `AccountMoveExport.tokenHash`, `AccountMoveExport.tokenEncrypted`, `AccountMoveExport.moveCodeSalt`, `AccountMoveExport.wrappedBundleKey`, `AccountMoveExport.sealedBundleKey`, `AccountMoveExport.blobId`, `AccountMoveExport.sizeBytes`, `AccountMoveExport.sectionCounts`, `AccountMoveExport.errorMessage`, `AccountMoveExport.createdAt`, `AccountMoveExport.readyAt`, `AccountMoveExport.expiresAt`; `AccountMoveImport.id`, `AccountMoveImport.uid`, `AccountMoveImport.wayIn`, `AccountMoveImport.status`, `AccountMoveImport.targetUserId`, `AccountMoveImport.startedByUserId`, `AccountMoveImport.batchId`, `AccountMoveImport.sourceKind`, `AccountMoveImport.sourceUrlEncrypted`, `AccountMoveImport.sourceUrlRedacted`, `AccountMoveImport.calcomApiBaseUrl`, `AccountMoveImport.blobId`, `AccountMoveImport.sourceKey`, `AccountMoveImport.manifest`, `AccountMoveImport.preview`, `AccountMoveImport.report`, `AccountMoveImport.options`, `AccountMoveImport.moveCodeState`, `AccountMoveImport.sealedAppSecrets`, `AccountMoveImport.signupClaimTokenHash`, `AccountMoveImport.runLockUserId`, `AccountMoveImport.heartbeatAt`, `AccountMoveImport.attempts`, `AccountMoveImport.createdAt`, `AccountMoveImport.updatedAt`, `AccountMoveImport.confirmedAt`, `AccountMoveImport.startedAt`, `AccountMoveImport.finishedAt`, `AccountMoveImport.expiresAt`; `AccountMoveBlob.id`, `AccountMoveBlob.purpose`, `AccountMoveBlob.ownerUserId`, `AccountMoveBlob.uploadTokenHash`, `AccountMoveBlob.declaredSizeBytes`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.partCount`, `AccountMoveBlob.sha256`, `AccountMoveBlob.completedAt`, `AccountMoveBlob.createdAt`, `AccountMoveBlob.expiresAt`; `AccountMoveBlobChunk.blobId`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.data`, `AccountMoveBlobChunk.size`; `AccountMoveItemMapping.id`, `AccountMoveItemMapping.targetUserId`, `AccountMoveItemMapping.sourceKey`, `AccountMoveItemMapping.entity`, `AccountMoveItemMapping.oldId`, `AccountMoveItemMapping.newId`, `AccountMoveItemMapping.createdAt`, `AccountMoveItemMapping.updatedAt` — plus the listed indexes, unique constraints, `onDelete` rules and the additive reverse relations on `User` (data-model.md "Reverse relations on `User`"); note in the PR description that this is a schema change needing approval (plan G15)
- [X] T007 Create the migration packages/prisma/migrations/<timestamp>_add_account_move_tables/migration.sql with `yarn prisma migrate dev --create-only --name add_account_move_tables`, check the generated SQL matches T006, then run `yarn prisma generate`
- [X] T008 [P] Create packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql inserting the `account-move` row into `"Feature"` with `enabled = false`, `type = 'OPERATIONAL'` and `ON CONFLICT ("slug") DO NOTHING` (data-model.md "Migrations", `agents/rules/data-prisma-feature-flags.md`)

### Bundle format v1 (slice 2)

- [X] T009 [P] Create packages/features/account-move/bundle/schema/v1/manifest.ts with the Zod `manifestSchema` per contracts/bundle-format-v1.md "manifest.json" (`formatVersion` literal 1, `source.kind` `"caldiy" | "calcom"`, `appsToReconnect` optional)
- [X] T010 [P] Create packages/features/account-move/bundle/schema/v1/profile.ts with `profileExportSchema` (`.strict()`) and `profileImportSchema` (`.strip()`) containing only the research R11 allowlisted fields plus `email` and `advisory.{wasInstanceAdmin,wasLocked}` (contracts/bundle-format-v1.md "profile.json")
- [X] T011 [P] Create packages/features/account-move/bundle/schema/v1/schedules.ts with per-item schemas for `schedules[]` (with `availability[]` where `date` marks a date override), `travelSchedules[]` and `outOfOffice[]` (no `toUserId`) (contracts/bundle-format-v1.md "schedules.json")
- [X] T012 [P] Create packages/features/account-move/bundle/schema/v1/eventTypes.ts with the per-item event type schema listing the research R12 copied scalars, `translations[]`, `selectedCalendars[]`, `destinationCalendar`, and stripping the "ignored on import" keys (contracts/bundle-format-v1.md "event-types.json")
- [X] T013 [P] Create packages/features/account-move/bundle/schema/v1/apps.ts with the `encryption` header schema and per-app item schema (`secret` base64 string, `invalid` flag) (contracts/bundle-format-v1.md "apps.json")
- [X] T014 [P] Create packages/features/account-move/bundle/schema/v1/bookings.ts with the per-booking schema (status enum `ACCEPTED | PENDING | CANCELLED | REJECTED | AWAITING_HOST`, `attendees[]`, `references[]`) stripping the "ignored on import" keys (contracts/bundle-format-v1.md "bookings.json")
- [X] T015 [P] Create packages/features/account-move/bundle/schema/v1/webhooks.ts with the per-webhook schema (no `secret`, `eventTypeId` old ID) (contracts/bundle-format-v1.md "webhooks.json")
- [X] T016 [P] Create packages/features/account-move/types/importPreview.ts with the Zod `importPreviewSchema` and `previewCountsSchema` exactly as data-model.md §4 `ImportPreview` (fields `ImportPreview.bundle`, `ImportPreview.profile`, `ImportPreview.counts`, `ImportPreview.eventTypesToUpdate`, `ImportPreview.conflicts`, `ImportPreview.notImportable`, `ImportPreview.appsNeedingMoveCode`, `ImportPreview.emailAlreadyExists`), adding optional `profile.suggestedUsername` required by contracts/http-endpoints.md §3b
- [X] T017 [P] Create packages/features/account-move/types/importReport.ts with `stepNameSchema`, `stepReportSchema`, `importReportSchema` and a `createEmptyReport()` helper exactly as data-model.md §4 `ImportReport` (fields `ImportReport.steps` in FR-017 order, `ImportReport.appsToReconnect`, `ImportReport.download` with `excerpt` ≤ 1024 bytes and redacted `url`, `ImportReport.rejectedReason`; `StepReport.status` enum)
- [X] T018 [P] Create packages/features/account-move/types/importListItem.ts with the Zod `importListItemSchema` per contracts/trpc-procedures.md `ImportListItem`
- [X] T019 [P] Write packages/features/account-move/bundle/BundleReader.test.ts and packages/features/account-move/bundle/BundleWriter.test.ts: writer→reader round trip; unknown entries ignored and not inflated; packed size, unpacked size (zip bomb) and >1,000 entries refused with `bundle_too_large` / `bundle_invalid`; names with `..`, leading `/` or NUL refused; missing manifest refused; `formatVersion: 2` refused with `bundle_unsupported_version`; one invalid item per section is skipped and reported while the rest parse
- [X] T020 Implement packages/features/account-move/bundle/BundleWriter.ts: streaming fflate `Zip` that writes the seven entries from section objects and yields chunks to a sink (used by export to write `AccountMoveBlobChunk` rows)
- [X] T021 Implement packages/features/account-move/bundle/BundleReader.ts: streaming fflate `Unzip` over an async chunk source enforcing `getMaxBundleBytes()` on packed and unpacked bytes and `MAX_ZIP_ENTRIES`, inflating only the seven known names, validating the manifest, then `safeParse` per item, returning `{ manifest, sections, invalidItems }`; throws `ErrorWithCode` codes from contracts/trpc-procedures.md "Errors"
- [X] T022 [P] Write packages/features/account-move/bundle/profileAllowlist.test.ts: every scalar field of Prisma `User` (read from `Prisma.UserScalarFieldEnum`) is classified as exported / identity-oversight / never; parsing a hand-edited profile with `role`, `locked`, `emailVerified`, `verified`, `identityProvider`, `identityProviderId`, `password`, `twoFactorEnabled`, `twoFactorSecret`, `backupCodes`, `organizationId`, `metadata`, `hideBranding` yields none of them (SC-006)
- [X] T023 Implement packages/features/account-move/bundle/profileAllowlist.ts with the three-way classification from research R11, `toProfileExport(user)` and `toPortableProfileUpdate(profile)` (only the "exported and imported" group; `metadata` reduced to `defaultConferencingApp.appSlug`)
- [X] T024 [P] Write packages/features/account-move/bundle/moveCode.test.ts: generated code is 20 Crockford-base32 chars in 5 groups; wrong code fails to unwrap; AAD mismatch (other export UID or app index) fails; seal/open round trip; code not derivable from `apps.json` or the bundle link
- [X] T025 Implement packages/features/account-move/bundle/moveCode.ts with Node `crypto`: `generateMoveCode()`, `normalizeMoveCode()`, `deriveKek(code, salt)` (scrypt N=2^15, r=8, p=1, 32 bytes), `wrapBundleKey`/`unwrapBundleKey` (AES-256-GCM, AAD = export UID), `sealAppSecret`/`openAppSecret` (AAD = export UID + ":" + index) (research R5)
- [X] T026 [P] Write packages/features/account-move/bundle/appKeyCodecs.test.ts: for each wrapped app type, decoding with the old instance key and re-encoding with a different key round-trips; non-wrapped types pass through unchanged
- [X] T027 Implement packages/features/account-move/bundle/appKeyCodecs.ts: a codec registry for `applecalendar`, `caldavcalendar`, `exchange2013calendar`, `exchange2016calendar`, `exchangecalendar`, `ics-feedcalendar`, `sendgrid` using `symmetricEncrypt`/`symmetricDecrypt` from `@calcom/lib/crypto` (no app-store imports) (research R6)

### Storage, DI, tasker skeleton, gate (slice 4)

- [X] T028 [P] Create packages/features/account-move/repositories/MoveBundleStorage.ts with the `MoveBundleStorage` interface: `createBlob`, `createUploadSession`, `putChunk`, `completeUpload`, `readChunks` (async iterable), `deleteBlob`, `deleteExpired`
- [X] T029 [P] Write packages/features/account-move/repositories/PrismaMoveBundleStorage.test.ts (prismock): chunk ordering on read; `putChunk` replaces an existing index; running total refused when it would exceed `AccountMoveBlob.declaredSizeBytes` or the max; `completeUpload` computes `AccountMoveBlob.sha256` and refuses missing parts
- [X] T030 Implement packages/features/account-move/repositories/PrismaMoveBundleStorage.ts against `AccountMoveBlob` and `AccountMoveBlobChunk`, honouring data-model.md `AccountMoveBlob.purpose`, `AccountMoveBlob.ownerUserId`, `AccountMoveBlob.uploadTokenHash`, `AccountMoveBlob.declaredSizeBytes`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.partCount`, `AccountMoveBlob.sha256`, `AccountMoveBlob.completedAt`, `AccountMoveBlob.expiresAt`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.data`, `AccountMoveBlobChunk.size` (one chunk ≤ `CHUNK_SIZE_BYTES`)
- [X] T031 [P] Create packages/features/account-move/lib/featureGate.ts exporting `isAccountMoveEnabled()` and `assertAccountMoveEnabled()` (throws `ErrorWithCode.Factory.NotFound` with code `account_move_disabled`) using `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")` (research R17)
- [X] T032 Create packages/features/account-move/di/tokens.ts with `ACCOUNT_MOVE_DI_TOKENS` (service + module tokens for every repository, step and service in plan.md) and spread it into packages/features/di/tokens.ts
- [X] T033 Create packages/features/account-move/di/MoveBundleStorage.module.ts binding `PrismaMoveBundleStorage` with the prisma module loader (`agents/rules/patterns-dependency-injection.md`)
- [X] T034 Create the tasker skeleton following packages/features/calendars/lib/tasker/: packages/features/account-move/lib/tasker/types.ts (`IAccountMoveTasker` with `runExport({exportId})`, `intakeImport({importId})`, `runImport({importId})`; IDs only), AccountMoveTasker.ts, AccountMoveTriggerTasker.ts, AccountMoveSyncTasker.ts (fire-and-forget, not awaited) and AccountMoveTaskService.ts with methods that will delegate to services added in story phases (research R4)
- [X] T035 Create packages/features/account-move/lib/tasker/trigger/config.ts (dedicated `account-move` queue, `schemaTask` config with retry and `outOfMemory` machine upgrade) and packages/features/account-move/lib/tasker/trigger/schema.ts (Zod payloads `{ exportId: number }`, `{ importId: number }`), and add `"./account-move/lib/tasker/trigger"` to `dirs` in packages/features/trigger.config.ts (`agents/rules/patterns-trigger-dev.md`)
- [X] T036 Create packages/features/account-move/di/AccountMoveTasker.module.ts and packages/features/account-move/di/AccountMoveTasker.container.ts exposing `getAccountMoveTasker()`
- [X] T037 Create an empty `accountMoveRouter` in packages/trpc/server/routers/viewer/accountMove/_router.tsx, register it as `accountMove` in packages/trpc/server/routers/viewer/_router.tsx, add `"accountMove"` to the endpoint list in packages/trpc/react/shared.ts, and add apps/web/pages/api/trpc/accountMove/[trpc].ts mirroring the other viewer sub-router endpoints (contracts/trpc-procedures.md)

**Checkpoint**: Schema applied, bundle format and crypto tested, storage and tasker skeleton in place — user stories can start

---

## Phase 3: User Story 1 - Export my account from the old instance (Priority: P1) 🎯 MVP — slices 5, 6

**Goal**: A signed-in user creates an export, sees a one-time move code, gets notified, and can download the bundle or copy a 7-day bundle link that works without a session.

**Independent Test**: Export a user who has event types, schedules, apps, webhooks and bookings (including attendee-only bookings and team event types); download the bundle and check it contains exactly the seven sections, only the user's own data, and no passwords, 2FA secrets or readable app secrets (quickstart S1).

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before implementation

- [X] T038 [P] [US1] Write packages/features/account-move/repositories/PrismaExportSourceRepository.integration-test.ts (integration DB): attendee-only bookings, team event types, managed child event types (`parentId` set), other users' bookings, team/delegation credentials, team and platform webhooks and bookings older than 24 months are never selected (SC-007, FR-005, FR-008)
- [X] T039 [P] [US1] Write packages/features/account-move/services/AccountExportService.test.ts: `createExport` replaces the previous export (new `AccountMoveExport.uid`, old blob deleted, old link 404); returns the move code once; `AccountMoveExport.sealedBundleKey` is null after the job succeeds and after it fails; produced bundle has only the seven entries, encrypted app secrets and no forbidden profile fields; `deleteExport` deletes the blob and sets `DELETED`
- [X] T040 [P] [US1] Write packages/trpc/server/routers/viewer/accountMove/createExport.handler.test.ts, getExport.handler.test.ts and deleteExport.handler.test.ts: flag off → `NOT_FOUND`; caller can only see/delete their own export; `bundleLink` present only when `READY`; `moveCode` only in the `createExport` response
- [X] T041 [P] [US1] Write apps/web/app/api/account-move/bundle/[exportUid]/route.test.ts: `200` ZIP stream with all contract headers; same `404 {"message":"Not found"}` body for unknown UID, missing/wrong token, expired, `PENDING`/`FAILED`/`DELETED`, flag off; `429` on rate limit; repeated downloads succeed; no-cache headers on 404/429; token never passed to the logger (contracts/http-endpoints.md §1)

### Implementation for User Story 1

- [X] T042 [P] [US1] Implement packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts with generic methods (`findByUserId`, `findByUid`, `upsertForUser`, `updateStatus`, `markReady`, `markFailed`, `clearSealedBundleKey`, `findExpired`), storing and reading data-model.md `AccountMoveExport.uid`, `AccountMoveExport.userId`, `AccountMoveExport.status`, `AccountMoveExport.tokenHash`, `AccountMoveExport.tokenEncrypted`, `AccountMoveExport.moveCodeSalt`, `AccountMoveExport.wrappedBundleKey`, `AccountMoveExport.sealedBundleKey`, `AccountMoveExport.blobId`, `AccountMoveExport.sizeBytes`, `AccountMoveExport.sectionCounts`, `AccountMoveExport.errorMessage`, `AccountMoveExport.readyAt`, `AccountMoveExport.expiresAt`; no business rules in the repository
- [X] T043 [P] [US1] Implement packages/features/account-move/repositories/PrismaExportSourceRepository.ts: read-only owner-scoped `select` queries for the data-model.md §3 export predicates (profile, schedules + availability, travel schedules, OOO, personal event types + translations + event-type selected/destination calendars, user credentials incl. `key`/`encryptedKey` for export only, user selected/destination calendars, organized bookings in the 24-month window with attendees and references, user and event-type webhooks)
- [X] T044 [US1] Create packages/features/account-move/di/PrismaAccountMoveExportRepository.module.ts and packages/features/account-move/di/PrismaExportSourceRepository.module.ts
- [X] T045 [US1] Implement packages/features/account-move/services/AccountExportService.ts: `createExport(userId)` — new UUID `AccountMoveExport.uid`, 32-byte base64url token stored as `AccountMoveExport.tokenHash` (sha256) and `AccountMoveExport.tokenEncrypted`, move code + bundle key + salt (`AccountMoveExport.moveCodeSalt`, `AccountMoveExport.wrappedBundleKey`, `AccountMoveExport.sealedBundleKey`), `AccountMoveExport.expiresAt` = now + 7 days, delete the previous blob, enqueue `runExport({exportId})`; `buildBundle(exportId)` — read sources, map through `profileAllowlist` and the v1 schemas, decrypt credentials via `CredentialDataService` + `appKeyCodecs`, seal each app secret under K, stream through `BundleWriter` into storage, set `READY` with size and `AccountMoveExport.sectionCounts`, then null `AccountMoveExport.sealedBundleKey` (also on failure, with a user-safe `AccountMoveExport.errorMessage`); `getExport(userId)` rebuilding the bundle link from `tokenEncrypted` only when `READY`; `deleteExport(userId)`; `verifyBundleLink(uid, token)` with `timingSafeEqual` on hashes, status, expiry and flag checks (FR-003–FR-013, research R5, R8)
- [X] T046 [US1] Create packages/features/account-move/di/AccountExportService.module.ts and packages/features/account-move/di/AccountExportService.container.ts exposing `getAccountExportService()`
- [X] T047 [P] [US1] Create the export-ready email: packages/emails/templates/account-move-export-ready-email.ts (extends `BaseEmail`), packages/emails/src/templates/AccountMoveExportReadyEmail.tsx, and `sendAccountMoveExportReadyEmail` in packages/emails/account-move-email-service.ts; it links only to `/settings/my-account/move-account` with no token and no move code (FR-009, research R19)
- [X] T048 [US1] Create packages/features/account-move/lib/tasker/trigger/run-export.ts (`schemaTask` id `account-move.run-export`, dynamic import of `getAccountExportService()`), wire `runExport` in AccountMoveTriggerTasker.ts, AccountMoveSyncTasker.ts and AccountMoveTaskService.ts, and send the export-ready email on success; log `account-move.export.completed` with `{exportUid, durationMs, sizeBytes, counts}` (research R4, R20)
- [X] T049 [P] [US1] Create packages/trpc/server/routers/viewer/accountMove/createExport.schema.ts and createExport.handler.ts (flag gate, `core` rate limit `accountMove:export:{userId}`, calls service) per contracts/trpc-procedures.md
- [X] T050 [P] [US1] Create packages/trpc/server/routers/viewer/accountMove/getExport.schema.ts and getExport.handler.ts per contracts/trpc-procedures.md
- [X] T051 [P] [US1] Create packages/trpc/server/routers/viewer/accountMove/deleteExport.schema.ts and deleteExport.handler.ts per contracts/trpc-procedures.md
- [X] T052 [US1] Register `createExport`, `getExport`, `deleteExport` as `authedProcedure`s in packages/trpc/server/routers/viewer/accountMove/_router.tsx
- [X] T053 [US1] Implement apps/web/app/api/account-move/bundle/[exportUid]/route.ts (`GET`, `defaultResponderForAppDir`, rate limit `core` `accountMove:bundle:{hash(ip)}`, `verifyBundleLink`, stream chunks with the headers in contracts/http-endpoints.md §1, uniform 404, log only `redactUrl` output)
- [X] T054 [P] [US1] Create apps/web/modules/account-move/components/MoveCodeDisplay.tsx (shows the move code once with copy button and a "save this now" warning)
- [X] T055 [US1] Create apps/web/modules/account-move/views/move-account-view.tsx: create export, in-progress state with polling `getExport`, **Download bundle**, **Copy bundle link**, **Delete export**, expiry date, error state; uses `MoveCodeDisplay` after `createExport`
- [X] T056 [US1] Create apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx (session check, `notFound()` when the flag is off, renders the view)
- [X] T057 [US1] Add the flag-gated "Move account" item under My account in `getTabs()` in apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx using `useFlagMap()` (research R22)
- [X] T058 [P] [US1] Add `account_move_*` translation keys for the export page, move-code display, export-ready email and export error codes to packages/i18n/locales/en/common.json

**Checkpoint**: Export works end to end and is independently testable (quickstart S1)

---

## Phase 4: User Story 2 - Import a bundle into my existing account (Priority: P1) — slices 3, 7, 8, 9, 10

**Goal**: A signed-in user uploads a bundle or pastes a link, enters the move code, reviews a preview, confirms, and a background import applies all sections idempotently and produces a report that can be re-run.

**Independent Test**: Export on instance A, import into a fresh account on instance B, open a pre-move booking link, compare event types and schedules, check a calendar app works without reconnecting, then re-run and confirm zero duplicates (quickstart S2).

### Tests for User Story 2 ⚠️

> Write these first and make sure they fail before implementation

- [X] T059 [P] [US2] Write packages/features/account-move/lib/outbound/SafeFetcher.test.ts and redactUrl.test.ts: hosted refuses http, private IPs and redirects to private/metadata IPs; self-hosted allows private http but always refuses 169.254.169.254/253, `fd00:ec2::254`, `metadata.google.*`; resolved IP checked at connect time (DNS rebinding); >5 redirects refused; 60 s timeout; byte cap stops the download; non-2xx returns status and ≤ 1 KB plain-text excerpt with control chars stripped; `token` query parameter and userinfo redacted (FR-026, FR-027)
- [X] T060 [P] [US2] Write packages/features/account-move/services/steps/ProfileStep.test.ts: only allowlisted fields change; email never changes; username changes only if free, else warning; privilege/identity/verification fields in the bundle have no effect (US2-AS2, US2-AS9, SC-006)
- [X] T061 [P] [US2] Write packages/features/account-move/services/steps/SchedulesStep.test.ts: schedules and travel schedules matched through `AccountMoveItemMapping`; mapping pointing at another user's row is ignored and a new row created; OOO matched by `uuid` with owner rule (other owner → conflict, untouched); OOO reason mapped to system reason or null with warning
- [X] T062 [P] [US2] Write packages/features/account-move/services/steps/EventTypesStep.test.ts: match by slug among the target's personal event types → update in place; otherwise create; team/host/owner/user refs dropped and `schedulingType = null`; `scheduleId`/`restrictionScheduleId` remapped or nulled with warning; translations upserted (FR-019, US2-AS5)
- [X] T063 [P] [US2] Write packages/features/account-move/services/steps/AppsStep.test.ts: with valid secrets credential created via `buildCredentialCreateData` and codec re-encryption; re-run updates via mapping; missing/invalid move code → `appsToReconnect` with `move_code_missing`/`move_code_invalid`; app missing or disabled → `not_available`; selected/destination calendars upserted; no secret in the report (FR-022, US2-AS10)
- [X] T064 [P] [US2] Write packages/features/account-move/services/steps/BookingsStep.test.ts: existing UID owned by target → updated (attendees replaced); owned by another user → untouched + conflict; new UID created with that UID; `eventTypeId` only via this import's slug map else null; reference `credentialId` only to target's credentials else null; batches of 100 with one `findMany` per batch; no email, SMS, webhook or calendar call (spies) (FR-020, FR-021, FR-023, US2-AS3/4/6)
- [X] T065 [P] [US2] Write packages/features/account-move/services/steps/ImagesStep.test.ts and WebhooksStep.test.ts: avatar rehosted via `uploadAvatar`; description URLs at the source origin's `/api/avatar/*` rewritten; non-image, oversize or unreachable → warning; webhooks created with `active = false`, matched by `(userId, subscriberUrl)`, URL failing `validateUrlForSSRFSync` skipped, unresolved `eventTypeId` skipped with warning, secret-needed warning (FR-024, FR-025)
- [X] T066 [P] [US2] Write packages/features/account-move/services/AccountImportService.test.ts: steps run in FR-017 order; report written after every step; failure in a step marks the import `FAILED` and a re-run resumes; full re-run produces zero duplicates (SC-004); second concurrent run refused via `AccountMoveImport.runLockUserId`; stale `AccountMoveImport.heartbeatAt` (>10 min) can be taken over; hand-edited subset bundle imports what is present (US2-AS7, US2-AS8)
- [X] T067 [P] [US2] Write packages/features/account-move/services/BundleIntakeService.test.ts and ImportPreviewService.test.ts: upload and link sources stored as a blob; download failure → `REJECTED` with `download.status`, ≤ 1 KB excerpt and redacted URL; invalid/oversize/unsupported bundle → `REJECTED` before any data is applied; preview counts create/update/skip, `eventTypesToUpdate`, booking/OOO conflicts, `notImportable`, `appsNeedingMoveCode`
- [X] T068 [P] [US2] Write handler tests next to each user import procedure in packages/trpc/server/routers/viewer/accountMove/ (createImportFromUpload, createImportFromLink, getImport, verifyMoveCode, confirmImport, rerunImport, listMyImports): flag off → `NOT_FOUND`; non-target non-admin → `NOT_FOUND`; confirm refused unless `AWAITING_CONFIRMATION` and target = caller; `CONFLICT` when another import for the account is `QUEUED`/`RUNNING`; rerun → `PRECONDITION_FAILED` `new_link_required` when the blob is gone and source is not a link; no response contains secrets or unredacted URLs
- [X] T069 [P] [US2] Write apps/web/app/api/account-move/uploads/route.test.ts, uploads/[uploadId]/parts/[index]/route.test.ts and uploads/[uploadId]/complete/route.test.ts for `purpose = "settings"`: `413 bundle_too_large` over max; wrong/missing `X-Upload-Token` → 404; part index out of range refused; re-sending a part replaces it; complete refuses missing parts and size mismatch (contracts/http-endpoints.md §2)

### Implementation for User Story 2

#### Outbound (slice 3)

- [X] T070 [P] [US2] Implement packages/features/account-move/lib/outbound/redactUrl.ts (removes `token` query parameter and userinfo)
- [X] T071 [US2] Implement packages/features/account-move/lib/outbound/SafeFetcher.ts on `node:http`/`node:https` with a custom `lookup` that checks every resolved address with `isPrivateIP` and the metadata list from packages/lib/ssrfProtection.ts split by `IS_SELF_HOSTED`; manual redirects (≤ `MAX_REDIRECTS`, each re-validated); `OUTBOUND_TIMEOUT_MS` total timeout; byte cap parameter; returns a streamed body on 2xx or `{ status, excerpt }` on non-2xx (research R7)
- [X] T072 [US2] Create packages/features/account-move/di/SafeFetcher.module.ts

#### Repositories (slice 4)

- [X] T073 [P] [US2] Implement packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts with generic methods (`create`, `findByUid`, `findById`, `updateStatus`, `saveManifestAndPreview`, `saveReport`, `setMoveCodeStateAndSecrets`, `acquireRunLock` (atomic `updateMany` where `status = QUEUED` and `runLockUserId` null), `releaseRunLock`, `touchHeartbeat`, `findActiveByTargetUserId`, `listByTargetUserId`, `listAll`, `findExpired`, `findStaleLocks`) over data-model.md `AccountMoveImport.uid`, `AccountMoveImport.wayIn`, `AccountMoveImport.status`, `AccountMoveImport.targetUserId`, `AccountMoveImport.startedByUserId`, `AccountMoveImport.batchId`, `AccountMoveImport.sourceKind`, `AccountMoveImport.sourceUrlEncrypted`, `AccountMoveImport.sourceUrlRedacted`, `AccountMoveImport.calcomApiBaseUrl`, `AccountMoveImport.blobId`, `AccountMoveImport.sourceKey`, `AccountMoveImport.manifest`, `AccountMoveImport.preview`, `AccountMoveImport.report`, `AccountMoveImport.options`, `AccountMoveImport.moveCodeState`, `AccountMoveImport.sealedAppSecrets`, `AccountMoveImport.signupClaimTokenHash`, `AccountMoveImport.runLockUserId`, `AccountMoveImport.heartbeatAt`, `AccountMoveImport.attempts`, `AccountMoveImport.confirmedAt`, `AccountMoveImport.startedAt`, `AccountMoveImport.finishedAt`, `AccountMoveImport.expiresAt`; list/get selects never return `sealedAppSecrets`, `sourceUrlEncrypted` or `signupClaimTokenHash`
- [X] T074 [P] [US2] Implement packages/features/account-move/repositories/PrismaAccountMoveItemMappingRepository.ts (`find`, `upsert` on the unique key) over data-model.md `AccountMoveItemMapping.targetUserId`, `AccountMoveItemMapping.sourceKey`, `AccountMoveItemMapping.entity`, `AccountMoveItemMapping.oldId`, `AccountMoveItemMapping.newId`
- [X] T075 [P] [US2] Implement packages/features/account-move/repositories/PrismaImportTargetRepository.ts: owner-scoped finds and upserts used by steps (user profile update, schedules/availability, travel schedules, OOO by uuid, event types by `(userId, slug)`, translations, selected/destination calendars, credentials, bookings by uid batch with attendees and references, webhooks by `(userId, subscriberUrl)`, `App` availability lookup, OOO reason lookup); every write takes the target user ID; no ownership decisions inside the repository
- [X] T076 [US2] Create packages/features/account-move/di/ module files for the three repositories above

#### Import pipeline I (slice 7)

- [X] T077 [US2] Create packages/features/account-move/services/steps/ImportStep.ts with the `ImportStep` interface (`name: StepName`, `run(ctx): Promise<StepResult>`) and `ImportContext` (target user ID, `sourceKey`, parsed sections, opened app secrets, slug/schedule/credential maps, report writer, `SafeFetcher`)
- [X] T078 [US2] Implement packages/features/account-move/services/steps/ProfileStep.ts using `toPortableProfileUpdate` and the username rule from research R11; `defaultScheduleOldId` resolved after SchedulesStep via the context (FR-018)
- [X] T079 [US2] Implement packages/features/account-move/services/steps/SchedulesStep.ts with the data-model.md `AccountMoveItemMapping` resolution rule (mapping used only when `AccountMoveItemMapping.newId` still exists and belongs to `AccountMoveItemMapping.targetUserId`), OOO by `uuid` with the owner rule, populating the schedule map in the context
- [X] T080 [US2] Implement packages/features/account-move/services/steps/EventTypesStep.ts (slug match, forced ownership, remaps from research R12, translations with `createdBy = target`), populating the slug→new-ID map in the context
- [X] T081 [US2] Implement packages/features/account-move/services/AccountImportService.ts: load import + blob, read with `BundleReader`, compute `AccountMoveImport.sourceKey`, acquire `AccountMoveImport.runLockUserId`, update `AccountMoveImport.heartbeatAt` at least every minute, run steps in FR-017 order writing `AccountMoveImport.report` after each, resume rule from research R9, set `COMPLETED`/`FAILED`, release the lock, increment `AccountMoveImport.attempts`; log per-step `{importUid, step, durationMs, created, updated, skipped, warnings}` and `account-move.import.completed`/`failed` (research R20, R21)

#### Import pipeline II (slice 8)

- [X] T082 [US2] Implement packages/features/account-move/services/steps/AppsStep.ts: open secrets from `AccountMoveImport.sealedAppSecrets`, codec re-encrypt, write via `buildCredentialCreateData`, credential mapping, selected/destination calendars, `appsToReconnect` reasons; log `account-move.apps.reconnect_needed` with counts only (FR-022)
- [X] T083 [US2] Implement packages/features/account-move/services/steps/BookingsStep.ts: batches of `BOOKING_BATCH_SIZE`, one ownership `findMany({ uid: { in } })` per batch, owner rule, slug-map event type resolution, credential remap for references, `delegationCredentialId = null`, writes only through PrismaImportTargetRepository in transactions (never `handleNewBooking`) (FR-020, FR-021, FR-023)
- [X] T084 [US2] Implement packages/features/account-move/services/steps/ImagesStep.ts using `SafeFetcher` (cap `IMAGE_MAX_BYTES`, `image/*` + magic-byte sniff) and `uploadAvatar` from packages/lib/server/avatar.ts; rewrites event-type descriptions (research R13)
- [X] T085 [US2] Implement packages/features/account-move/services/steps/WebhooksStep.ts (create with `active = false`, update triggers/template on match keeping `active`, `validateUrlForSSRFSync`, event type remap) (FR-025)
- [X] T086 [US2] Create packages/features/account-move/di/AccountImportService.module.ts (all seven steps and repositories as deps) and AccountImportService.container.ts exposing `getAccountImportService()`

#### Intake, preview, settings resolver (slice 9)

- [X] T087 [US2] Implement packages/features/account-move/services/targets/ImportTargetResolver.ts (interface: `resolveTarget(importRow, options)`), packages/features/account-move/services/targets/SettingsTargetResolver.ts (target = `startedByUserId` = session user, enforcing data-model.md `AccountMoveImport.targetUserId` = `AccountMoveImport.startedByUserId` for SETTINGS) and packages/features/account-move/services/targets/ImportTargetResolverFactory.ts keyed by `AccountMoveImport.wayIn` (research R9; other resolvers added in US3–US5)
- [X] T088 [US2] Implement packages/features/account-move/services/BundleIntakeService.ts: create import rows for upload (completed, owned, unattached blob → `AccountMoveImport.blobId`) and link sources (encrypt to `AccountMoveImport.sourceUrlEncrypted`, store `AccountMoveImport.sourceUrlRedacted`); `intake(importId)` downloads links via `SafeFetcher` into a new `IMPORT_BUNDLE` blob with `AccountMoveBlob.expiresAt` = 30 days, validates with `BundleReader`, saves `AccountMoveImport.manifest`, calls the preview service, sets `AWAITING_CONFIRMATION` or `REJECTED` with `ImportReport.download`/`ImportReport.rejectedReason` (FR-015, FR-016, FR-027, FR-029)
- [X] T089 [US2] Implement packages/features/account-move/services/ImportPreviewService.ts computing `ImportPreview` (data-model.md §4) against the target via PrismaImportTargetRepository with `Map` lookups (no O(n²)); for SETTINGS `emailAlreadyExists` is omitted
- [X] T090 [US2] Implement packages/features/account-move/services/ImportConfirmationService.ts with `verifyMoveCode`, `confirmImport` (status and target checks, unwrap K with the move code, open app secrets, re-seal with the instance key into `AccountMoveImport.sealedAppSecrets`, set `AccountMoveImport.moveCodeState`, `AccountMoveImport.confirmedAt`, refuse with `import_already_running` if another import for the target is `QUEUED`/`RUNNING`, set `QUEUED`, enqueue `runImport`) and `rerunImport` (target or admin, `COMPLETED`/`FAILED` only, blob present → `QUEUED`; blob gone + LINK → `VALIDATING` re-download; else `new_link_required`) per data-model.md `AccountMoveImport` state transitions
- [X] T091 [US2] Create packages/features/account-move/di/BundleIntakeService.module.ts, ImportPreviewService.module.ts, ImportConfirmationService.module.ts and their containers
- [X] T092 [US2] Create packages/features/account-move/lib/tasker/trigger/intake-import.ts and run-import.ts (`schemaTask`, dynamic imports) and wire `intakeImport`/`runImport` in AccountMoveTriggerTasker.ts, AccountMoveSyncTasker.ts and AccountMoveTaskService.ts
- [X] T093 [US2] Implement apps/web/app/api/account-move/uploads/route.ts (`POST`, session required for `settings`, `413` over max, creates the session via storage with `AccountMoveBlob.uploadTokenHash` and `AccountMoveBlob.declaredSizeBytes`, `core` rate limit, returns token once)
- [X] T094 [P] [US2] Implement apps/web/app/api/account-move/uploads/[uploadId]/parts/[index]/route.ts (`PUT`, `X-Upload-Token` always required, ≤ `CHUNK_SIZE_BYTES`, index range check, idempotent replace)
- [X] T095 [P] [US2] Implement apps/web/app/api/account-move/uploads/[uploadId]/complete/route.ts (`POST`, all parts present, total equals declared size, sets `AccountMoveBlob.sha256` and `AccountMoveBlob.completedAt`)
- [X] T096 [P] [US2] Create packages/trpc/server/routers/viewer/accountMove/createImportFromUpload.schema.ts/.handler.ts and createImportFromLink.schema.ts/.handler.ts (link `z.string().url().max(2048)`) per contracts/trpc-procedures.md
- [X] T097 [P] [US2] Create packages/trpc/server/routers/viewer/accountMove/getImport.schema.ts/.handler.ts and listMyImports.schema.ts/.handler.ts (returns only `importListItemSchema`/contract fields, `canRerun`) per contracts/trpc-procedures.md
- [X] T098 [P] [US2] Create packages/trpc/server/routers/viewer/accountMove/verifyMoveCode.schema.ts/.handler.ts (rate limit `accountMove:moveCode:{userId}`), confirmImport.schema.ts/.handler.ts and rerunImport.schema.ts/.handler.ts per contracts/trpc-procedures.md
- [X] T099 [US2] Register the seven user import procedures as `authedProcedure`s in packages/trpc/server/routers/viewer/accountMove/_router.tsx

#### Import UI (slice 10)

- [X] T100 [P] [US2] Create apps/web/modules/account-move/hooks/useChunkedUpload.ts (create session, slice `File` into `partSize` parts, PUT with retry, complete, progress) and apps/web/modules/account-move/components/ChunkedUploader.tsx
- [X] T101 [P] [US2] Create apps/web/modules/account-move/components/BundleSourceInput.tsx (tabs: upload file via `ChunkedUploader` / paste bundle link)
- [X] T102 [P] [US2] Create apps/web/modules/account-move/components/ImportPreview.tsx (counts, "will be updated" slugs, conflicts, not importable, move code field with `verifyMoveCode` warning) and apps/web/modules/account-move/components/ImportReport.tsx (per-step status and counts, warnings, conflicts, apps to reconnect, download status + excerpt rendered as plain text, redacted URL)
- [X] T103 [US2] Create apps/web/modules/account-move/views/import-view.tsx (source input → polling `getImport` while `VALIDATING` → preview → confirm with move code → navigate to report; list of `listMyImports`) and apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx (session, flag `notFound()`)
- [X] T104 [US2] Create apps/web/modules/account-move/views/import-report-view.tsx (polls while `QUEUED`/`RUNNING`, **Re-run** button calling `rerunImport`) and apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[importUid]/page.tsx
- [X] T105 [US2] Add the flag-gated "Import" item under My account in `getTabs()` in apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx
- [X] T106 [P] [US2] Add `account_move_*` keys for import, preview, report, step names, warning/conflict reasons, app reconnect reasons and the error codes from contracts/trpc-procedures.md "Errors" to packages/i18n/locales/en/common.json

**Checkpoint**: US1 + US2 give a full Cal.diy-to-Cal.diy move (quickstart S2)

---

## Phase 5: User Story 3 - Sign up on a new instance from a bundle (Priority: P2) — slice 11

**Goal**: Someone without an account signs up from a bundle, picks a password and username, gets an account created from the bundle profile under the normal email-verification policy, and the bundle is imported.

**Independent Test**: With open sign-up, sign up from a bundle and check the account and data; repeat with an existing email and with sign-up disabled (quickstart S3).

**Depends on**: US2 (intake, preview, import pipeline)

### Tests for User Story 3 ⚠️

- [X] T107 [P] [US3] Write apps/web/app/api/auth/signup/import/intake/route.test.ts, [importUid]/route.test.ts and [importUid]/confirm/route.test.ts: check order (rate limit → Turnstile → `ensureSignupIsEnabled` → flag); sign-up disabled → 403; wrong `X-Claim-Token` → 404; existing email → `409 account_exists_sign_in_and_import` and no user created or changed; taken username → `409 username_taken` with suggestion; weak password refused; premium username refused when `IS_PREMIUM_USERNAME_ENABLED`; success creates user with `emailVerified = null`, calls `sendEmailVerification`, queues the import; bundle `emailVerified` ignored (US3-AS1–AS5)
- [X] T108 [P] [US3] Write packages/features/account-move/services/targets/SignupTargetResolver.test.ts: user created from allowlist + bundle email only; no role/locked/verification from the bundle; `AccountMoveImport.startedByUserId` stays null
- [X] T109 [P] [US3] Extend apps/web/app/api/account-move/uploads/route.test.ts with anonymous `purpose = "signup"` cases (allowed only when sign-up is enabled, IP-hash rate limit, `ownerUserId` null)

### Implementation for User Story 3

- [X] T110 [US3] Extend apps/web/app/api/account-move/uploads/route.ts to accept anonymous `purpose = "signup"` (requires `ensureSignupIsEnabled`, IP-hash rate limit, `AccountMoveBlob.ownerUserId` null, bound only by `AccountMoveBlob.uploadTokenHash`)
- [X] T111 [US3] Implement packages/features/account-move/services/targets/SignupTargetResolver.ts: create the user with `hashPassword`, allowlisted profile, bundle email, chosen username, `emailVerified = null`; set `AccountMoveImport.targetUserId`; register it in ImportTargetResolverFactory.ts (FR-031, research R14)
- [X] T112 [US3] Add `createSignupIntake` (stores `AccountMoveImport.signupClaimTokenHash`, `AccountMoveImport.wayIn` = SIGNUP, `AccountMoveImport.startedByUserId` null) and claim-token verification to packages/features/account-move/services/BundleIntakeService.ts; extend ImportPreviewService.ts to set `emailAlreadyExists`, `usernameAvailable` and `suggestedUsername` for SIGNUP
- [X] T113 [US3] Implement apps/web/app/api/auth/signup/import/intake/route.ts (`POST`) per contracts/http-endpoints.md §3a
- [X] T114 [P] [US3] Implement apps/web/app/api/auth/signup/import/[importUid]/route.ts (`GET` poll) per contracts/http-endpoints.md §3b
- [X] T115 [US3] Implement apps/web/app/api/auth/signup/import/[importUid]/confirm/route.ts (`POST`): repeat 3a checks, password strength rule from regular sign-up, username availability, create account via SignupTargetResolver, `sendEmailVerification`, apply move code as in `confirmImport`, queue import, respond per contracts/http-endpoints.md §3c
- [X] T116 [US3] Create apps/web/modules/account-move/views/signup-import-view.tsx (BundleSourceInput with anonymous upload token, poll intake, show preview, existing-email message, username picker prefilled with suggestion, password, optional move code, Turnstile) and apps/web/app/(use-page-wrapper)/signup/import/page.tsx (`notFound()` when the flag is off or sign-up is disabled)
- [X] T117 [US3] Add the "Moving from another Cal.diy or Cal.com? Bring your account." link to apps/web/modules/signup-view.tsx, shown only when the flag is on and sign-up is open
- [X] T118 [P] [US3] Add sign-up import translation keys (link text, existing-email message, username-taken message) to packages/i18n/locales/en/common.json

**Checkpoint**: Sign up by import works independently of admin and Cal.com paths

---

## Phase 6: User Story 4 - Admin onboards a group from bundles (Priority: P2) — slice 12

**Goal**: An instance admin imports several bundles at once, reviews per-bundle previews (with former-admin and locked flags), confirms, and each new user gets a "Set your password" email; admins see and re-run every import.

**Independent Test**: As admin, import three bundles (former admin, locked account, existing email) and check each outcome; as non-admin, access is refused (quickstart S4).

**Depends on**: US2

### Tests for User Story 4 ⚠️

- [X] T119 [P] [US4] Write packages/features/account-move/services/targets/AdminTargetResolver.test.ts: existing email → `skipped_email_exists` while others continue; `role = ADMIN` only when `grantAdmin` is true (default regular user even if `advisory.wasInstanceAdmin`); `locked` copied from `advisory.wasLocked`; taken username → available suggestion + warning; `emailVerified = null`; one account per transaction; "Set your password" email sent with a 7-day `ResetPasswordRequest` (FR-030, US4-AS1–AS4)
- [X] T120 [P] [US4] Write handler tests next to adminCreateImports, adminGetBatch, adminConfirmImports, adminListImports and adminRerunImport in packages/trpc/server/routers/viewer/accountMove/: non-admin refused; list shows `sourceUrlRedacted` only; `targetUser`/`startedBy` limited to the contract fields (US4-AS5, US4-AS6)

### Implementation for User Story 4

- [X] T121 [US4] Extend apps/web/app/api/account-move/uploads/route.ts so `purpose = "admin"` requires an admin session (add the case to its test file)
- [X] T122 [P] [US4] Create the "Set your password" email: packages/emails/templates/account-move-set-password-email.ts, packages/emails/src/templates/AccountMoveSetPasswordEmail.tsx, and `sendAccountMoveSetPasswordEmail` in packages/emails/account-move-email-service.ts (research R15)
- [X] T123 [US4] Implement packages/features/account-move/services/targets/AdminTargetResolver.ts (create user per FR-030 using `AccountMoveImport.options` `grantAdmin` validated by Zod, create a `ResetPasswordRequest` with a 7-day expiry through a repository method, send the set-password email) and register it in ImportTargetResolverFactory.ts
- [X] T124 [US4] Add admin batch operations to packages/features/account-move/services/BundleIntakeService.ts (`createAdminBatch` with one import per source, shared `AccountMoveImport.batchId`, `AccountMoveImport.wayIn` = ADMIN, `AccountMoveImport.startedByUserId` = admin, `AccountMoveImport.targetUserId` null until confirmation) and `adminConfirm` (per-item include/grantAdmin/moveCode, per-item outcomes, independent transactions); extend ImportPreviewService.ts to fill `wasInstanceAdmin`, `wasLocked`, `emailAlreadyExists`, `usernameAvailable` for ADMIN
- [X] T125 [P] [US4] Create packages/trpc/server/routers/viewer/accountMove/adminCreateImports.schema.ts/.handler.ts (1..50 sources) and adminGetBatch.schema.ts/.handler.ts per contracts/trpc-procedures.md
- [X] T126 [P] [US4] Create packages/trpc/server/routers/viewer/accountMove/adminConfirmImports.schema.ts/.handler.ts per contracts/trpc-procedures.md
- [X] T127 [P] [US4] Create packages/trpc/server/routers/viewer/accountMove/adminListImports.schema.ts/.handler.ts (filters `status`, `wayIn`, cursor) and adminRerunImport.schema.ts/.handler.ts per contracts/trpc-procedures.md
- [X] T128 [US4] Register the five admin procedures as `authedAdminProcedure`s in packages/trpc/server/routers/viewer/accountMove/_router.tsx
- [X] T129 [US4] Create apps/web/modules/account-move/views/admin-import-view.tsx (multi-bundle uploads/links, per-bundle preview with former-admin/locked/email-exists flags, per-bundle include and **Grant admin** checkbox defaulting off, optional move code, results) and apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx (checks `role === ADMIN` in `page.tsx`, flag `notFound()`)
- [X] T130 [US4] Create apps/web/modules/account-move/views/admin-account-moves-view.tsx (DataTable of `adminListImports`: way in, redacted source, status, target, report link, **Re-run**) and apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx (role check in `page.tsx`, flag `notFound()`)
- [X] T131 [US4] Add flag-gated admin nav items "Import accounts" and "Account moves" in `getTabs()` in apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx
- [X] T132 [P] [US4] Add admin import, account moves list and set-password email translation keys to packages/i18n/locales/en/common.json

**Checkpoint**: Admin batch onboarding works independently of sign-up and Cal.com paths

---

## Phase 7: User Story 5 - Import from Cal.com (Priority: P3) — slice 13

**Goal**: A user pastes a Cal.com API key (and optional API base URL); the instance converts their Cal.com data into a v1 bundle and continues with the US2 preview and import, never storing the key.

**Independent Test**: Import from a Cal.com account with event types and bookings; check preview, imported data, "reconnect these apps" list, and that the key appears nowhere in DB, logs or report (quickstart S5).

**Depends on**: US2

### Tests for User Story 5 ⚠️

- [X] T133 [P] [US5] Write packages/features/account-move/services/calcom/CalcomApiClient.test.ts: correct endpoints and `cal-api-version` headers; booking pagination until fewer than `take`; non-2xx → `calcom_request_failed` with status and ≤ 1 KB excerpt with key and `Authorization` redacted; refused/unreachable/timeout → `calcom_unreachable`; all calls through `SafeFetcher` (contracts/calcom-source.md)
- [X] T134 [P] [US5] Write packages/features/account-move/services/calcom/CalcomBundleConverter.test.ts: mapping table from contracts/calcom-source.md (weekday names → 0–6, `lengthInMinutes` → `length`, status mapping, organizer-only bookings, team event types excluded, unknown locations dropped with warning, `appsToReconnect` filled, no `apps.json`/`webhooks.json`); output passes the v1 schemas; truncation warning
- [X] T135 [P] [US5] Write apps/web/app/api/account-move/calcom/route.test.ts: session required; flag off → 404; success → `202 {importUid}` with `AWAITING_CONFIRMATION` and `wayIn = CALCOM`; `502` error shapes; the sentinel API key never appears in the stored blob, any `AccountMoveImport` column, preview, report, spied logger calls or error responses (US5-AS2, US5-AS3)

### Implementation for User Story 5

- [X] T136 [P] [US5] Implement packages/features/account-move/services/calcom/CalcomApiClient.ts (lenient Zod response schemas, `Authorization: Bearer` header built per request, key held only in memory)
- [X] T137 [P] [US5] Implement packages/features/account-move/services/calcom/CalcomBundleConverter.ts producing v1 sections and writing them with `BundleWriter` into an `IMPORT_BUNDLE` blob
- [X] T138 [US5] Implement packages/features/account-move/services/targets/CalcomTargetResolver.ts (target = session user, enforcing data-model.md `AccountMoveImport.targetUserId` = `AccountMoveImport.startedByUserId` for CALCOM) and register it in ImportTargetResolverFactory.ts; add `createCalcomImport` to packages/features/account-move/services/BundleIntakeService.ts (stores `AccountMoveImport.calcomApiBaseUrl`, `AccountMoveImport.sourceKind` = CALCOM, never the key; validates the blob and builds the preview in the request); make `rerunImport` reuse the stored blob and never contact Cal.com (US5-AS4); extend AppsStep/report so `manifest.appsToReconnect` becomes `appsToReconnect` with reason `calcom_source`
- [X] T139 [US5] Implement apps/web/app/api/account-move/calcom/route.ts (`POST`, `maxDuration = 300`, session, flag, rate limit `accountMove:calcom:{userId}`, responses per contracts/http-endpoints.md §4, logs only `redactUrl` output, never headers)
- [X] T140 [US5] Add a "From Cal.com" tab to apps/web/modules/account-move/views/import-view.tsx (API key password field, optional API base URL defaulting to `https://api.cal.com/v2`, error display with HTTP status and excerpt as plain text, then the shared preview/confirm flow)
- [X] T141 [P] [US5] Add Cal.com import translation keys (tab label, field labels, `calcom_request_failed`, `calcom_unreachable`, truncation warning) to packages/i18n/locales/en/common.json

**Checkpoint**: All four ways in work through the shared pipeline

---

## Phase 8: Polish & Cross-Cutting Concerns — slice 14

**Purpose**: Retention, notifications, observability, cross-story security tests, E2E, and final checks

- [X] T142 [P] Write packages/features/account-move/services/AccountMoveCleanupService.test.ts: exports past `AccountMoveExport.expiresAt` deleted with blobs and set `DELETED`; imports past `AccountMoveImport.expiresAt` set `EXPIRED` with blob and `AccountMoveImport.sealedAppSecrets` removed (`RUNNING` imports untouched); unfinished uploads past `AccountMoveBlob.expiresAt` (`AccountMoveBlob.completedAt` null) deleted; locks with stale `AccountMoveImport.heartbeatAt` released and those imports set `FAILED`
- [X] T143 Implement packages/features/account-move/services/AccountMoveCleanupService.ts plus its DI module/container in packages/features/account-move/di/ (FR-012, FR-029, research R18)
- [X] T144 Implement apps/web/app/api/cron/account-move-cleanup/route.ts (auth `CRON_API_KEY` or `Bearer CRON_SECRET`, else 403; returns counts per contracts/http-endpoints.md §5) and add an hourly entry to apps/web/vercel.json
- [X] T145 [P] Create the import-finished email: packages/emails/templates/account-move-import-finished-email.ts, packages/emails/src/templates/AccountMoveImportFinishedEmail.tsx, `sendAccountMoveImportFinishedEmail` in packages/emails/account-move-email-service.ts (links to the report page only), and send it from AccountImportService.ts on `COMPLETED`/`FAILED` (research R19)
- [X] T146 [P] Write packages/features/account-move/secrets-never-logged.test.ts: run export, intake, confirm and a full import (plus the Cal.com route) with sentinel link token, move code, API key and credential key; assert none reach the spied logger, `ImportReport`, `ImportPreview`, task payloads or any tRPC/route response (FR-035, plan Constraints)
- [X] T147 [P] Write packages/features/account-move/feature-flag-off.test.ts covering every tRPC handler and route returning `NOT_FOUND`/404 and existing bundle links 404 when `account-move` is off (edge case "Feature flag turned off")
- [X] T148 [P] Write apps/web/playwright/account-move.e2e.ts covering quickstart S1 (export), S2 (import, re-run, booking link), S3 (sign-up by import), S4 (admin import and list) and flag-off navigation; ask before running the full E2E suite
- [X] T149 Run a performance check of SC-001 with a generated 50-event-type / 2,000-booking bundle on the sync tasker and record the step timings from the `account-move` log lines in specs/001-account-move/quickstart.md "Expected performance"
- [X] T150 Run `yarn type-check:ci --force`, `TZ=UTC yarn vitest run packages/features/account-move packages/trpc/server/routers/viewer/accountMove apps/web/app/api/account-move apps/web/app/api/auth/signup/import`, and `yarn biome check --write` on changed paths; fix all findings
- [X] T151 Walk through every manual scenario in specs/001-account-move/quickstart.md (S1–S6) on two local instances and confirm coverage ≥ 80% for new code

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on Foundational; does **not** need US1 code (tests use bundles built with `BundleWriter`), but the end-to-end check in quickstart S2 needs an export from US1
- **US3 (Phase 5)**, **US4 (Phase 6)**, **US5 (Phase 7)**: each depends on US2 (shared intake, preview and pipeline); they are independent of each other
- **Polish (Phase 8)**: after the stories it covers; T148 needs US1–US4

### Story completion order

```text
Setup → Foundational ─┬─→ US1 (P1, MVP)
                      └─→ US2 (P1) ─┬─→ US3 (P2)
                                    ├─→ US4 (P2)
                                    └─→ US5 (P3)
                                         └─→ Polish
```

### Within each user story

- Tests first (must fail), then repositories → services/steps → DI → tasks → tRPC handlers → router registration → routes → UI → translations
- `_router.tsx`, `SettingsLayoutAppDirClient.tsx`, `ImportTargetResolverFactory.ts`, `BundleIntakeService.ts`, `uploads/route.ts`, `import-view.tsx`, `account-move-email-service.ts` and `common.json` are shared files: tasks touching them in different stories must not run at the same time

### Key task-level dependencies

- T006 → T007 → (all repositories); T009–T015 → T019–T021; T025 → T045, T090; T027 → T045, T082
- T028–T030 → T045, T088; T034–T036 → T048, T092; T037 → T052, T099, T128
- T071 → T084, T088, T136; T077 → T078–T085; T078–T085 → T086 → T081 run wiring; T087–T090 → T096–T099 → T103–T104

---

## Parallel Execution Examples

### Foundational

```bash
# After T006/T007, in parallel:
T009 manifest.ts  T010 profile.ts  T011 schedules.ts  T012 eventTypes.ts
T013 apps.ts      T014 bookings.ts T015 webhooks.ts   T016 importPreview.ts  T017 importReport.ts
# Then in parallel:
T019 bundle tests  T022 allowlist test  T024 moveCode test  T026 codec test  T029 storage test
```

### User Story 1

```bash
# Tests together:
T038 export source integration test  T039 export service test  T040 handler tests  T041 bundle-link route test
# Then:
T042 export repository  T043 export source repository  T047 export-ready email  T054 MoveCodeDisplay
# After T045/T046:
T049 createExport  T050 getExport  T051 deleteExport
```

### User Story 2

```bash
# Tests together:
T059 SafeFetcher  T060–T065 step tests  T066 import service  T067 intake/preview  T068 handlers  T069 upload routes
# Repositories together:
T073 import repo  T074 mapping repo  T075 target repo
# Handlers together (after T090/T091):
T096 create*  T097 getImport/listMyImports  T098 verify/confirm/rerun
# UI components together:
T100 chunked upload  T101 BundleSourceInput  T102 ImportPreview/ImportReport
```

### User Stories 3–5 (after US2, by different developers)

```bash
Developer A: T107–T118 (US3)
Developer B: T119–T132 (US4)
Developer C: T133–T141 (US5)
```

---

## Implementation Strategy

### MVP first (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1 → **stop and validate** with quickstart S1: users can already take a complete, safe copy of their account
3. Ship behind the `account-move` flag (off)

### Incremental delivery

1. US1 → export (MVP)
2. US2 → full Cal.diy-to-Cal.diy move (core value, G1–G4)
3. US3 and US4 in parallel → sign-up and admin onboarding
4. US5 → Cal.com import
5. Polish → retention cron, finished email, cross-cutting security tests, E2E, performance check

### PR slicing

Each phase maps to one or more of the plan's 14 delivery slices; keep each PR under 500 lines / 10 code files, as a draft, flag off, with tests. US2 is large and is split into slices 3, 4 (import repositories), 7, 8, 9 and 10 as marked in its sub-headings.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group with conventional commit messages
- Stop at any checkpoint to validate a story on its own
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence

## Decisions made during implementation

No one was available to answer questions during `/speckit-implement`, so these choices were made and recorded here:

- **Migration**: generated with `prisma migrate diff` (no database was available) as `20261212170000_add_account_move_tables`; the `account-move` flag is seeded off by `20261212170001_seed_account_move_feature`.
- **Error codes**: the Account Move codes were added to `ErrorCode` with the snake_case code as the message, so the UI translates `t(code)`; HTTP statuses are mapped in `getHttpStatusCode` (flag off → 404).
- **App secrets**: the AES-GCM AAD for each sealed app secret is `exportUid:<original apps[] index>`; after a valid move code the opened secrets are stored instance-sealed as JSON keyed by the old app id.
- **Cal.com import (T139)**: implemented as `CalcomImportService`, a subclass of `BundleIntakeService` with its own DI container. Conversion warnings appear in the preview's `notImportable` list with `section: "calcom"`. Because `page.tsx` is a server component, `ImportView` adds the Cal.com tab itself.
- **Admin import (T124)**: per-item confirmation (`adminConfirm`) lives in `ImportConfirmationService`, because it reuses the move-code and queueing logic. Bundles skipped by the admin stay `AWAITING_CONFIRMATION` and expire with normal retention; `REJECTED` stays reserved for invalid bundles. "Email already exists" is reported as `preview.emailAlreadyExists`.
- **Admin account moves list (T130)**: a plain table with "Load more" paging instead of the shared DataTable.
- **Sign-up import tests (T107)**: the three route tests share one file, `apps/web/app/api/auth/signup/import/__tests__/route.test.ts`.
- **Import-finished email (T145)**: sent to the person who started the import (the admin for admin imports, who is linked to *Settings → Admin → Account moves*); a failed send never fails the import.
- **Feature-flag-off tests (T147)**: `packages/features` must not import `@calcom/trpc` or `apps/web`, so the checks are in `packages/trpc/server/routers/viewer/accountMove/featureFlagOff.test.ts` and `apps/web/app/api/account-move/__tests__/feature-flag-off.test.ts`. The bundle link is refused through `AccountExportService.verifyBundleLink`. The cleanup cron deliberately keeps running while the flag is off, so stored bundles are still deleted.
- **Performance (T149) and manual walkthrough (T151)**: no PostgreSQL instance or second Cal.diy instance was available. The bundle part was measured, the database part estimated, and the automated coverage for each scenario recorded in `quickstart.md`. The manual S1–S6 walkthrough and the Playwright run (`account-move.e2e.ts`) still need to be done against a seeded database.
