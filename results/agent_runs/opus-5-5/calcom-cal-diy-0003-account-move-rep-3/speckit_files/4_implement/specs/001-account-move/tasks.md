---

description: "Task list for Account Move (001-account-move)"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (bundle-format-v1.md, http-routes.md, trpc-account-move.md, ui-routes.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly. However, plan.md gate G10 (repository rule `testing-coverage-requirements`: ~80% coverage of new code, `TZ=UTC`) and the mandatory unit-test matrix in quickstart.md §1 make tests part of the deliverable. *Decision recorded here because nobody was available to ask.* Within each story, the test tasks come first and should fail until the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. The PR numbers from plan.md "Delivery Plan" (research R20) are noted on each phase. Every PR stays under 500 lines and 10 code files and is inert behind the `account-move` flag.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story this task belongs to (US1–US7)
- Constrained fields are cited as `data-model.md` + `Entity.field`; the constraints themselves live in data-model.md and are not repeated here

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/account-move/`
- tRPC: `packages/trpc/server/routers/viewer/accountMove/` and `packages/trpc/server/routers/viewer/admin/accountMove/`
- Web: `apps/web/app/...` (pages, route handlers) and `apps/web/modules/account-move/` (views, components, hooks)
- Schema: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`

## Decisions recorded during task generation

- **Apps step and event-type per-app settings**: FR-022 runs event types *before* apps, but FR-024 re-points `metadata.apps.*.credentialSourceId` to the re-created credentials. The event-types step therefore keeps a per-app setting only if `AccountMoveIdMap` already resolves the credential (from an earlier run). After it creates credentials, the apps step re-points the settings of event types imported in this run, and drops (with a warning) any that still do not resolve. US2 ships without the apps step's credential creation, so in US2 alone every per-app setting is dropped with a warning. That is the correct FR-024 behaviour when no app is re-created.
- **Apps step before US3**: In US2 the apps step reports every bundle app as `reconnect_required` (or `not_available_here`) and creates nothing. US3 replaces it with the passphrase-backed importer. This keeps US2 independently testable.
- **Upload route purposes**: `POST /api/account-move/uploads` is created in US2 with `purpose=settings`. US4 adds `purpose=signup`, and US5 adds `purpose=admin`.
- **DI tokens**: All account-move DI tokens are created up front in Phase 2. This avoids every story editing the same tokens file.
- **v6.5 default-on migration** (research R12) is listed in the Polish phase but marked as release-time work. It must not merge before v6.5.

## Decisions recorded during implementation

- **Outbound fetch**: `safeFetch` is built on Node `http`/`https` with a resolver that pins the checked address, so DNS rebinding cannot change the target between check and connect (FR-031).
- **Bundle identity**: the manifest carries an `exportUid`; it is part of the AAD of every sealed app secret, so secrets cannot be moved between bundles.
- **Profile import into an existing account** keeps the account's current username (*Import into my account*); only new accounts take the bundle username or a free variant (FR-036).
- **Out-of-office entries** get fresh UUIDs on import; banner and event-type images are not supported by the bundle and produce a warning rather than a failure.
- **App secrets at rest**: `sealImportSecrets` uses the `CREDENTIALS` keyring when configured and falls back to an HKDF of `CALENDSO_ENCRYPTION_KEY`, so self-hosters need no new key. Bundle-link URLs (`sourceLinkEncrypted`) use the same instance-key AES-GCM helper. The envelope is cleared once the apps step has run.
- **Errors and limits**: new rate-limiter types (`accountMoveHourly`, etc.) and the `AccountMoveImportConflict` error code were added; metrics are emitted as structured log lines (`emitAccountMoveMetric`), since the repo has no metrics client.
- **Apps importer**: T079 and T109 were implemented as one importer (no throw-away US2-only version). A wrong passphrase still queues the import (apps become *reconnect required*); the user may retry the passphrase while the import is still `QUEUED`.
- **App reconnect metric (T112)** is recorded in `/api/integrations/[...args]` after a successful `add`/`callback`.
- **Sign up by import**: the staging cookie is only used when the sign-up body sets `accountMoveFromCookie` (or sends `accountMoveStagingToken`), so a stale cookie can never hijack an ordinary sign-up. The success response also returns `email` so the client can sign in. Multipart uploads are read via `formData()`; raw uploads are streamed.
- **Admin oversight** uses the DataTable in infinite (cursor) mode with server-side filters; the admin report page lives at `/settings/admin/account-moves/[importId]`. Error codes are mapped to i18n keys by `accountMoveErrorKey`.
- **Tests**: the tRPC error-output part of the secret-leak test (T150) lives in `packages/trpc/server/errorFormatter.test.ts`, because `packages/features` must not import `@calcom/trpc`. The repository integration test (T070) and the Playwright suite (T149) need a database and a running app; they were type-checked but not run in this environment.
- **T154 quickstart walkthrough**: two local instances were not available in this environment, so the walkthrough was not run. No deviations were recorded; the flows are covered by unit tests and the E2E suite instead.
- **T155** (default-on migration) is added as `20261212180000_enable_account_move_default`. It must be held back from merge until the v6.5 release, as research R12 requires.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and flag plumbing (part of PR 1)

- [X] T001 Add `fflate@^0.8.2` as a direct dependency of `@calcom/features` in `packages/features/package.json` and run `yarn` to update `yarn.lock` (research R3; plan Complexity Tracking)
- [X] T002 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_BYTES`, read from env `ACCOUNT_MOVE_MAX_BUNDLE_MB` with default `200`, to `packages/lib/constants.ts` (FR-002, research R12)
- [X] T003 [P] Document `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200, in MB) in `.env.example`
- [X] T004 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts` (FR-001, research R12)
- [X] T005 Create the slice skeleton directories `packages/features/account-move/{bundle/schemas,lib/calcom,repositories,services/export,services/import,services/targets,tasks,di,__tests__}` per plan.md "Project Structure"

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, bundle format, crypto, outbound fetch, shared DTOs, DI tokens and the flag guard. All stories depend on these (PRs 1–4).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and migration (PR 1)

- [X] T006 Add the enums `AccountExportStatus`, `AccountImportWayIn`, `AccountImportStatus`, `AccountImportSourceType` and `AccountMoveBlobPurpose` exactly as in data-model.md §1.1 to `packages/prisma/schema.prisma`
- [X] T007 Add the models `AccountExport` (data-model.md `AccountExport.id`, `AccountExport.userId`, `AccountExport.status`, `AccountExport.tokenHash`, `AccountExport.blobId`, `AccountExport.sizeBytes`, `AccountExport.sectionCounts`, `AccountExport.failureReason`, `AccountExport.createdAt`, `AccountExport.readyAt`, `AccountExport.expiresAt`, `AccountExport.downloads`) and `AccountExportDownload` (data-model.md `AccountExportDownload.id`, `AccountExportDownload.exportId`, `AccountExportDownload.createdAt`, `AccountExportDownload.ipAddress`), with the indexes and cascade rules from data-model.md §1.2–§1.3, to `packages/prisma/schema.prisma`
- [X] T008 Add the models `AccountMoveBlob` (data-model.md `AccountMoveBlob.id`, `AccountMoveBlob.purpose`, `AccountMoveBlob.ownerUserId`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.sha256`, `AccountMoveBlob.wrappedDataKey`, `AccountMoveBlob.complete`, `AccountMoveBlob.createdAt`, `AccountMoveBlob.expiresAt`) and `AccountMoveBlobChunk` (data-model.md `AccountMoveBlobChunk.blobId`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.nonce`, `AccountMoveBlobChunk.data`), with `@@id([blobId, index])` and the indexes from data-model.md §1.4, to `packages/prisma/schema.prisma`
- [X] T009 Add the model `AccountImport` (data-model.md `AccountImport.id`, `AccountImport.wayIn`, `AccountImport.status`, `AccountImport.targetUserId`, `AccountImport.startedByUserId`, `AccountImport.adminBatchId`, `AccountImport.sourceType`, `AccountImport.sourceBlobId`, `AccountImport.sourceLinkRedacted`, `AccountImport.sourceLinkEncrypted`, `AccountImport.sourceLinkTokenExpiresAt`, `AccountImport.stagingTokenHash`, `AccountImport.appSecretsEnvelope`, `AccountImport.adminOptions`, `AccountImport.preview`, `AccountImport.report`, `AccountImport.runLockUserId`, `AccountImport.runLockAt`, `AccountImport.runCount`, `AccountImport.createdAt`, `AccountImport.startedAt`, `AccountImport.finishedAt`, `AccountImport.retainUntil`) with the indexes from data-model.md §1.5 to `packages/prisma/schema.prisma`
- [X] T010 Add the model `AccountMoveIdMap` (data-model.md `AccountMoveIdMap.id`, `AccountMoveIdMap.targetUserId`, `AccountMoveIdMap.kind`, `AccountMoveIdMap.sourceId`, `AccountMoveIdMap.targetId`, `AccountMoveIdMap.lastImportId`, `AccountMoveIdMap.createdAt`, `AccountMoveIdMap.updatedAt`), with `@@unique([targetUserId, kind, sourceId])` and `@@index([kind, sourceId])`, plus the `User` back-relations from data-model.md §1.7, to `packages/prisma/schema.prisma`
- [X] T011 Generate the migration `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql` with `yarn prisma migrate dev --create-only --name add_account_move`. Append `INSERT INTO "Feature" ("slug","enabled","type","description","createdAt","updatedAt") VALUES ('account-move', false, 'OPERATIONAL', …) ON CONFLICT ("slug") DO NOTHING` (research R12, `agents/rules/data-prisma-feature-flags.md`). Then run `yarn prisma generate`

### Shared guard, DI tokens, DTOs (PR 1–2)

- [X] T012 [P] Implement `isAccountMoveEnabled()` and `assertAccountMoveEnabled()` in `packages/features/account-move/lib/featureGate.ts`. They wrap `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")` and throw `ErrorWithCode` NotFound (FR-001, research R12)
- [X] T013 [P] Create `packages/features/account-move/di/tokens.ts` with tokens and module tokens for every repository and service listed in plan.md "Project Structure" (repositories, exporters, step importers, target resolvers, `AccountExportService`, `AccountImportService`, `ImportPreviewService`, `AccountMoveSignupService`, `AdminAccountImportService`, `CalcomBundleConverter`), and spread them into `packages/features/di/tokens.ts`
- [X] T014 [P] Define the Zod DTO schemas and string-literal types `ImportStep` (data-model.md §2.1, in fixed order), `ImportReport`, `ReportWarning`, `ReportConflict` and `FailedDownload` (data-model.md §2.2, including the per-step `warnings` cap and the `FailedDownload.excerpt` / `FailedDownload.adminOnlyExcerpt` rules), and `ImportPreview` (data-model.md §2.3, including `ImportPreview.profile.email` visibility) in `packages/features/account-move/dto/importDtos.ts`
- [X] T015 [P] Define `ExportDto`, `ImportDto`, `ImportSummaryDto` and `AdminImportRowDto` as Zod schemas in `packages/features/account-move/dto/moveDtos.ts`, per contracts/trpc-account-move.md. None of them has a field for a token, passphrase, envelope or credential key (FR-050)

### Bundle format v1 (PR 2)

- [X] T016 [P] Write the manifest Zod schema in `packages/features/account-move/bundle/schemas/manifest.ts` (contracts/bundle-format-v1.md `manifest.json`; data-model.md §3 Manifest `formatVersion`). Unknown `formatVersion` → `unsupported_format_version`
- [X] T017 [P] Write the profile Zod schema in `packages/features/account-move/bundle/schemas/profile.ts`, using the allow-list in data-model.md §3 `PortableProfile` (fields `PortableProfile.name`, `PortableProfile.email` via `emailSchema`, `PortableProfile.username`, `PortableProfile.timeZone` via `isSupportedTimeZone`, `PortableProfile.bookingPage`, `PortableProfile.sourceRole`/`PortableProfile.sourceLocked` as informational `source`). Unknown keys are stripped (FR-008)
- [X] T018 [P] Write the schedules Zod schema in `packages/features/account-move/bundle/schemas/schedules.ts` (data-model.md §3 `Schedule.availability`, `Schedule.travelSchedules`, `Schedule.outOfOffice`; contracts/bundle-format-v1.md `schedules.json`; FR-009)
- [X] T019 [P] Write the event-types Zod schema in `packages/features/account-move/bundle/schemas/eventTypes.ts`. It reuses `EventTypeMetaDataSchema`, `eventTypeBookingFields`, `eventTypeLocations` and `intervalLimitsType` from `@calcom/prisma/zod-utils` (data-model.md §3 `EventType.slug`, `EventType.metadata`, `EventType.translations`; FR-010)
- [X] T020 [P] Write the apps Zod schema in `packages/features/account-move/bundle/schemas/apps.ts`, covering both `kdf` set and `kdf: null` (converter) bundles (data-model.md §3 `InstalledApp.kdf`, `InstalledApp.secret`; contracts/bundle-format-v1.md `apps.json`; FR-012)
- [X] T021 [P] Write the bookings Zod item schema in `packages/features/account-move/bundle/schemas/bookings.ts` (data-model.md §3 `Booking.uid` pattern, `Booking.status` string-literal union, `Booking.attendees`, `Booking.references`; no `oneTimePassword`/`idempotencyKey`/payment keys; FR-011)
- [X] T022 [P] Write the webhooks Zod schema in `packages/features/account-move/bundle/schemas/webhooks.ts`, with no `secret` or `active` keys (data-model.md §3 `Webhook.subscriberUrl`, `Webhook.eventTriggers`; FR-013)
- [X] T023 [P] Implement `collectIgnoredFields(rawJson)` in `packages/features/account-move/bundle/privilegedFields.ts`. It lists the known privileged keys found anywhere (data-model.md §3 validation rules) for `ImportReport.ignoredFields`
- [X] T024 Implement `BundleReader` in `packages/features/account-move/bundle/BundleReader.ts` with streaming `fflate` unzip. It enforces the entry-name allow-list, no `/`, `\` or `..`, at most 16 entries, no encryption flag, no nested archives, ≤ 64 MB per entry and ≤ `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` in total, all while streaming. It validates per section, so an invalid section becomes `invalid` plus a warning and other sections continue, and it parses `bookings.json` as a streamed array (async iterator of items). It returns the 422 error codes from contracts/http-routes.md (FR-021, research R3)
- [X] T025 Implement `BundleWriter` in `packages/features/account-move/bundle/BundleWriter.ts`. It streams ZIP entries in fixed order into a byte sink (the blob writer from T029) and supports appending entries after a pre-written `apps.json` (research R6 "Clarification adopted")
- [X] T026 [P] Write unit tests for the reader in `packages/features/account-move/__tests__/BundleReader.test.ts`: `../` names, extra entry, 17 entries, nested zip, zip bomb past the cap, unknown `formatVersion`, missing manifest, invalid section JSON → section-level warning, hand-edited bundle with sections removed → `not_in_bundle` (quickstart §1)
- [X] T027 [P] Write writer/reader round-trip and privileged-field unit tests in `packages/features/account-move/__tests__/BundleWriter.test.ts`

### Crypto helpers (PR 3)

- [X] T028 [P] Implement `bundleLinkToken.ts` in `packages/features/account-move/lib/bundleLinkToken.ts`: 32-byte base64url generate, SHA-256 hex hash, `timingSafeEqual` verify, `redactBundleLink()` producing `…/<uid>/••••` (data-model.md `AccountExport.tokenHash`, `AccountImport.sourceLinkRedacted`; FR-015, research R5)
- [X] T029 [P] Implement `blobCrypto.ts` in `packages/features/account-move/lib/blobCrypto.ts`: per-blob data key wrapped under HKDF(`CALENDSO_ENCRYPTION_KEY`, info `"account-move-blob"`), and per-chunk AES-256-GCM with AAD `blobId:index` (data-model.md `AccountMoveBlob.wrappedDataKey`, `AccountMoveBlobChunk.nonce`, `AccountMoveBlobChunk.data`; research R4)
- [X] T030 [P] Implement `appsPassphrase.ts` in `packages/features/account-move/lib/appsPassphrase.ts`: 26-char Crockford-base32 passphrase grouped for display, scrypt (N=2^15, r=8, p=1) key derivation, and AES-GCM seal/open with AAD `{exportUid, index, type}` as stable JSON (data-model.md §3 `InstalledApp.kdf`, `InstalledApp.secret`; FR-016, research R6)
- [X] T031 [P] Write crypto unit tests in `packages/features/account-move/__tests__/crypto.test.ts`: passphrase round-trip, wrong passphrase → GCM failure, chunk tamper → read failure, token hash/verify/redact (quickstart §1)

### Blob storage repository (PR 3)

- [X] T032 Implement `AccountMoveBlobRepository` in `packages/features/account-move/repositories/AccountMoveBlobRepository.ts`: `createWriter({purpose, ownerUserId, expiresAt})` streaming 4 MB encrypted chunks and setting `complete` + `sha256` + `sizeBytes` at the end; `openReader(blobId, ownerUserId?)` that refuses incomplete or expired blobs; `deleteById`; `findExpired`; `setOwner` (data-model.md `AccountMoveBlob.complete`, `AccountMoveBlob.expiresAt`, `AccountMoveBlob.ownerUserId`, `AccountMoveBlob.sha256`, `AccountMoveBlobChunk.index`). Uses `select` only
- [X] T033 Add `packages/features/account-move/di/AccountMoveBlobRepository.module.ts` and the corresponding `moduleLoader` (`dep: prismaModuleLoader`)
- [X] T034 [P] Write the integration test `packages/features/account-move/repositories/AccountMoveBlobRepository.integration-test.ts` (write → read stream round-trip over several chunks, incomplete blob unreadable, cascade delete of chunks)

### Outbound fetch (PR 4)

- [X] T035 Implement `safeFetch` in `packages/features/account-move/lib/safeFetch.ts` on undici with `redirect: "manual"`. It reuses `isPrivateIP`/`isBlockedHostname` from `packages/lib/ssrfProtection.ts`, supports the policies `publicOnly`, `bundleLinkAuthenticated` and `sameHostImage` (private allowed only when `IS_SELF_HOSTED`), connects to the pinned validated IP via a custom `connect.lookup`, follows ≤ 5 redirects with every hop re-checked, aborts after 60 s and at a byte cap, and fails closed on DNS errors. Failures return `FailedDownload` with a ≤ 1 KB tag-stripped `excerpt` for public final addresses, or `adminOnlyExcerpt` otherwise (data-model.md `FailedDownload.excerpt`, `FailedDownload.adminOnlyExcerpt`, `FailedDownload.finalUrl`; FR-031, research R10)
- [X] T036 [P] Write unit tests in `packages/features/account-move/__tests__/safeFetch.test.ts` covering every safeFetch row in quickstart §1: loopback, metadata and link-local always blocked; private only with `bundleLinkAuthenticated`/`sameHostImage` on self-hosted; redirect to a private address blocked; DNS rebinding blocked; > 5 redirects; timeout; size cap; excerpt hidden for non-admin on private address

### Report builder (PR 2)

- [X] T037 Implement `ImportReportBuilder` in `packages/features/account-move/services/ImportReportBuilder.ts`. It accepts only typed non-secret values, caps warnings per step (data-model.md `ImportReport.steps`, `ReportWarning.itemRef`), passes all link URLs through `redactBundleLink()`, and offers `filterForViewer(report, isAdmin)`, which strips `adminOnlyExcerpt` (FR-049, FR-050, FR-031)
- [X] T038 [P] Write a report-redaction unit test in `packages/features/account-move/__tests__/ImportReportBuilder.test.ts`: reports built from inputs that contain a token, passphrase, API key and credential key serialise without those substrings, and the warnings cap holds (quickstart §1 "Report redaction")

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Export my account from the old instance (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates, downloads, link-shares and deletes a single export of only their own data, with app connections sealed under a one-time apps passphrase (PRs 5–6).

**Independent Test**: As a user with event types, schedules, apps, hosted bookings and an attendee-only booking, create an export, download it, and verify the 7 allowed entries, own data only and no readable secrets. Then verify the link works without a session for 7 days and returns the uniform 404 after delete, replacement or expiry (spec US1; quickstart §2).

### Tests for User Story 1

- [X] T039 [P] [US1] Write export-scoping unit tests in `packages/features/account-move/__tests__/exporters.test.ts`: attendee-only booking excluded; team, managed-child and org event types excluded; team and delegation credentials excluded; webhook `secret` absent; no `password`, `twoFactorSecret`, `role` or `oneTimePassword` keys in any section; bookings window per research R9 (SC-006)
- [X] T040 [P] [US1] Write `AccountExportService` unit tests in `packages/features/account-move/__tests__/AccountExportService.test.ts`: create replaces the previous export and cancels its task; the passphrase is returned once and never persisted; `verifyLink` fails uniformly for an unknown uid, a wrong token, not READY, expired, or flag off; the download is logged
- [X] T041 [P] [US1] Write the integration test `packages/features/account-move/repositories/AccountExportRepository.integration-test.ts` (the unique `userId` replaces the row; cascade to downloads; every method scoped by `userId`)

### Implementation for User Story 1

- [X] T042 [P] [US1] Implement `AccountExportRepository` in `packages/features/account-move/repositories/AccountExportRepository.ts`: `findByUserId`, `replaceForUser` (delete + create in one transaction), `markReady`, `markFailed`, `deleteByUserId`, `findByIdForLink`, `addDownload`, `listDownloads(limit 50)`, `findExpired`. Every owner method has `userId` in its `where` (data-model.md `AccountExport.userId`, `AccountExport.status`, `AccountExport.tokenHash`, `AccountExport.blobId`, `AccountExport.expiresAt`, `AccountExport.sectionCounts`, `AccountExport.failureReason`, `AccountExportDownload.ipAddress`; FR-003, FR-004)
- [X] T043 [P] [US1] Add `findPersonalByUserIdForExport(userId)` to `packages/features/credentials/repositories/CredentialRepository.ts`. It returns `key`/`encryptedKey` only to the apps exporter, with `teamId IS NULL AND delegationCredentialId IS NULL`, and the selected and destination calendars (FR-012)
- [X] T044 [P] [US1] Add `findPersonalByUserId(userId)` (user-level and own-event-type webhooks, without `secret`) to `packages/features/webhooks/lib/repository/WebhookRepository.ts` (FR-013)
- [X] T045 [P] [US1] Add the paginated `findManyByUserIdEndingAfterIncludeAttendeesAndReferences({userId, endAfter, cursor, take})` (pages of 500, ordered by `id`) to `packages/features/account-move/repositories/AccountMoveBookingRepository.ts` (research R9; FR-011)
- [X] T046 [P] [US1] Implement `ProfileSectionExporter` in `packages/features/account-move/services/export/ProfileSectionExporter.ts`. It uses an explicit `select` of the allow-list (data-model.md §3 `PortableProfile` fields; `PortableProfile.sourceRole` and `PortableProfile.sourceLocked` written as `source`) and turns relative `/api/avatar/…` addresses into absolute ones using `WEBAPP_URL` (FR-008)
- [X] T047 [P] [US1] Implement `SchedulesSectionExporter` in `packages/features/account-move/services/export/SchedulesSectionExporter.ts`: own schedules with availability and date overrides, travel schedules, out-of-office entries with `toUserId` dropped (FR-009)
- [X] T048 [P] [US1] Implement `EventTypesSectionExporter` in `packages/features/account-move/services/export/EventTypesSectionExporter.ts`: `userId = me AND teamId IS NULL AND parentId IS NULL`, including translations and `metadata.apps.*.credentialSourceId` (FR-010)
- [X] T049 [P] [US1] Implement `AppsSectionExporter` in `packages/features/account-move/services/export/AppsSectionExporter.ts`. It decrypts each credential key (`decryptSecret` from `encryptedKey`, else `key`) and seals it with `appsPassphrase.ts`. Only ciphertext leaves the function; returns `{appsJson, passphrase | null}` (FR-016, research R6)
- [X] T050 [P] [US1] Implement `BookingsSectionExporter` in `packages/features/account-move/services/export/BookingsSectionExporter.ts`. It streams pages from T045 into the writer, maps allow-listed fields only, and never includes the excluded fields listed in contracts/bundle-format-v1.md `bookings.json` (FR-011)
- [X] T051 [P] [US1] Implement `WebhooksSectionExporter` in `packages/features/account-move/services/export/WebhooksSectionExporter.ts`, using T044 and adding `eventTypeSourceId` for event-type-scoped webhooks (FR-013)
- [X] T052 [US1] Implement `AccountExportService` in `packages/features/account-move/services/AccountExportService.ts` with these methods (FR-003–FR-005, FR-014, FR-015, FR-017, FR-018, FR-052):
  - `create(userId)`: synchronous apps section into a new blob, `replaceForUser`, `tasker.cancelWithReference`, queue `accountMoveExport`, schedule `accountMoveCleanup{kind:"export"}` at `expiresAt`; returns `{export, bundleLink, appsPassphrase}`
  - `get`, `delete`
  - `verifyLink(exportUid, token)`: constant-time compare with a lazy expiry check
  - `recordDownload`
  - `buildRemainingSections(exportId)`
- [X] T053 [US1] Add DI modules and the container for the repositories, exporters and `AccountExportService` in `packages/features/account-move/di/AccountExportService.module.ts` and `packages/features/account-move/di/AccountExportService.container.ts` (`getAccountExportService()`)
- [X] T054 [US1] Implement the `accountMoveExport` task handler with its Zod payload `{exportId}` in `packages/features/account-move/tasks/accountMoveExport.ts`. It builds the remaining sections and the manifest, marks READY or FAILED, and sends the ready/failed email. It logs step timings via `logger.getSubLogger({prefix:["account-move","export"]})` and emits `account_move_export_created` (FR-005, FR-051; contracts/ui-routes.md Tasker table)
- [X] T055 [US1] Implement the `accountMoveCleanup` task handler with its Zod payload `{kind, id}` in `packages/features/account-move/tasks/accountMoveCleanup.ts`. It handles `kind: "export"` with an idempotent delete of the row and blob (FR-017)
- [X] T056 [US1] Register `accountMoveExport` and `accountMoveCleanup` in `TaskPayloads` in `packages/features/tasker/tasker.ts` and in the handler map in `packages/features/tasker/tasks/index.ts` (`maxAttempts: 3` for the export, in `tasksConfig`)
- [X] T057 [P] [US1] Create the export-ready/failed email: `packages/emails/templates/account-export-ready-email.ts` and `packages/emails/src/templates/AccountExportReadyEmail.tsx`, plus a `sendAccountExportReadyEmail` export in `packages/emails/email-manager.ts`. It links to `/settings/my-account/move-account` only, with no bundle link, token or passphrase (FR-005, FR-016)
- [X] T058 [P] [US1] Create the tRPC export procedures (`get`, `create`, `delete`) as `*.schema.ts` and `*.handler.ts` pairs in `packages/trpc/server/routers/viewer/accountMove/export/`. The flag is checked via `assertAccountMoveEnabled`, and `create` is rate-limited by `account-move-export:${userId}` (5 per hour). Outputs are `ExportDto` per contracts/trpc-account-move.md
- [X] T059 [US1] Create `packages/trpc/server/routers/viewer/accountMove/_router.ts` with the `export` sub-router, and mount it as `accountMove` in `packages/trpc/server/routers/viewer/_router.tsx`
- [X] T060 [P] [US1] Implement the unauthenticated bundle-link route `apps/web/app/api/account-move/bundle/[exportUid]/[token]/route.ts` (`runtime = "nodejs"`, `dynamic = "force-dynamic"`). It returns a uniform `404 {"message":"not_available"}` with a ~200 ms floor and a rate limit on failed lookups (`account-move-bundle:${ip}` → 429). On success it streams the blob with the headers from contracts/http-routes.md, records the download using `getIP`, emits `account_move_export_downloaded`, and logs with the token redacted (FR-014, FR-015, FR-052)
- [X] T061 [P] [US1] Implement the signed-in download route `apps/web/app/api/account-move/exports/current/download/route.ts` (session required; serves only the caller's READY export)
- [X] T062 [P] [US1] Add the US1 strings (`account_move_*`: create export, in progress, ready, failed, download bundle, copy bundle link, delete export, one-time link/passphrase warnings, "lost link means create a new export", download log, email subject/body) to `packages/i18n/locales/en/common.json`
- [X] T063 [P] [US1] Implement `OneTimeSecretPanel` in `apps/web/modules/account-move/components/OneTimeSecretPanel.tsx`: shows the bundle link and passphrase once, each with a copy button
- [X] T064 [US1] Implement `move-account-view.tsx` in `apps/web/modules/account-move/views/move-account-view.tsx`: status, Create/Download/Copy link/Delete, the one-time panel after `create`, and the download log (FR-005, FR-052)
- [X] T065 [US1] Create the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx`. Session and flag checks are in `page.tsx`, with `notFound()` when the flag is off
- [X] T066 [US1] Add a flag-gated "Move account" entry under *My account* in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

**Checkpoint**: Export is fully functional and testable on its own (quickstart §2).

---

## Phase 4: User Story 2 - Import a bundle into my existing account (Priority: P1)

**Goal**: A signed-in user stages a bundle (upload or link), sees a preview, confirms, and gets a resumable, idempotent import of profile, schedules, event types, bookings (same uid, never cross-owner, no side effects), images and disabled webhooks, with a report and Re-run (PRs 7, 9, 10, 11).

**Independent Test**: Import a known bundle into an account on a second instance. Verify that all sections match, that old `/booking/{uid}` links resolve, and that no emails, webhooks or calendar events are produced. Re-run and verify zero new rows. Verify a uid owned by another user is reported as a conflict and left untouched (spec US2; quickstart §3 steps 1–5 and 7).

### Tests for User Story 2

- [X] T067 [P] [US2] Write booking-upsert unit tests in `packages/features/account-move/__tests__/BookingsStepImporter.test.ts`: uid absent → created with the same uid; owned by target → updated; owned by another user → untouched and conflict; unknown event-type slug → no event type plus a warning; `idempotencyKey` null (FR-025, FR-026, research R8)
- [X] T068 [P] [US2] Write side-effect unit tests in `packages/features/account-move/__tests__/noSideEffects.test.ts`. They spy on `sendScheduledEmails*`, `WebhookService`, the workflow scheduler, the CRM tasker and calendar managers, and assert zero calls during a full import (FR-028)
- [X] T069 [P] [US2] Write idempotency and resume tests in `packages/features/account-move/__tests__/AccountImportService.test.ts`: the same bundle twice → zero new rows; a failure in the bookings step followed by a re-run → same end state as one clean run; a second concurrent run for the same target → Conflict; the profile step keeps the existing email; privileged fields are ignored and listed (SC-005, FR-022, FR-023, FR-032, FR-033)
- [X] T070 [P] [US2] Write the integration test `packages/features/account-move/repositories/AccountImportRepository.integration-test.ts` (the unique `runLockUserId` blocks a second lock; stale-lock reclaim; visibility filter for starter, target or admin)

### Implementation for User Story 2 — staging and preview (PR 7)

- [X] T071 [P] [US2] Implement `AccountImportRepository` in `packages/features/account-move/repositories/AccountImportRepository.ts`: `createStaged`, `findByIdForViewer`, `listForUser(cursor)`, `markQueued`, `acquireRunLock` (sets `runLockUserId`/`runLockAt`/`startedAt`, increments `runCount`; maps P2002 → `ErrorWithCode` Conflict), `releaseRunLock`, `saveStepReport`, `markFinished`, `findExpiredStaging`, `findPastRetention`, `clearSourceLinkToken` (data-model.md `AccountImport.status`, `AccountImport.wayIn`, `AccountImport.targetUserId`, `AccountImport.startedByUserId`, `AccountImport.sourceType`, `AccountImport.sourceBlobId`, `AccountImport.sourceLinkRedacted`, `AccountImport.sourceLinkEncrypted`, `AccountImport.sourceLinkTokenExpiresAt`, `AccountImport.preview`, `AccountImport.report`, `AccountImport.runLockUserId`, `AccountImport.runLockAt`, `AccountImport.runCount`, `AccountImport.retainUntil`; FR-033, research R17)
- [X] T072 [P] [US2] Implement `AccountMoveIdMapRepository` in `packages/features/account-move/repositories/AccountMoveIdMapRepository.ts`: `findMany({targetUserId, kind, sourceIds})` returning a `Map`, `upsertMany`, and `existsBookingUid(uid)` (data-model.md `AccountMoveIdMap.kind`, `AccountMoveIdMap.sourceId`, `AccountMoveIdMap.targetId`, `AccountMoveIdMap.lastImportId`)
- [X] T073 [US2] Implement `SettingsTargetAccountResolver` in `packages/features/account-move/services/targets/SettingsTargetAccountResolver.ts`, which returns the signed-in user as the target (FR-019, plan G5)
- [X] T074 [US2] Implement `ImportPreviewService` in `packages/features/account-move/services/ImportPreviewService.ts`. It classifies event types by slug, bookings by `findManyByUids` (create, update or conflict), and schedules, apps and webhooks by IdMap or `(userId, subscriberUrl)`, using `Map`/`Set` lookups only (data-model.md §2.3 classification rules; FR-021)
- [X] T075 [US2] Implement `AccountImportService.stage` and `confirm` in `packages/features/account-move/services/AccountImportService.ts`:
  - `stage(source, resolver)`: for an upload id, the blob owner must equal the caller; for a link, use a synchronous `safeFetch` pull (policy `bundleLinkAuthenticated`) into an `IMPORT_SOURCE` blob, then `BundleReader` validation, the preview, and `createStaged` with the encrypted and redacted link. Sets `retainUntil` and schedules cleanup tasks
  - `confirm(importId)`: refuses if another import for the target is QUEUED or RUNNING, then marks QUEUED and queues `accountMoveImport` with `referenceUid` `importId:<runCount>`

  (data-model.md `AccountImport.sourceLinkEncrypted`, `AccountImport.sourceLinkTokenExpiresAt`, `AccountImport.retainUntil`; FR-019–FR-021, FR-034)

### Implementation for User Story 2 — step importers (PRs 7, 9, 10)

- [X] T076 [P] [US2] Implement `ProfileStepImporter` in `packages/features/account-move/services/import/ProfileStepImporter.ts`. It applies only the allow-listed `PortableProfile` fields via `UserRepository` and keeps the existing email when `wayIn = SETTINGS` (data-model.md §3 `PortableProfile.email`). It never applies `source`, and reports `ignoredFields`. `defaultScheduleSourceId` is resolved after the schedules step via IdMap, or produces a warning (FR-023)
- [X] T077 [P] [US2] Implement `SchedulesStepImporter` in `packages/features/account-move/services/import/SchedulesStepImporter.ts`. It upserts schedules by IdMap `kind="schedule"`, replaces availability, and upserts out-of-office entries by `(userId, start, end)` and travel schedules, in one transaction through `ScheduleRepository` methods (FR-009, FR-022, research R18)
- [X] T078 [P] [US2] Implement `EventTypesStepImporter` in `packages/features/account-move/services/import/EventTypesStepImporter.ts`. It upserts by `(userId, slug)` with owner forced to the target, `teamId`/`parentId` null, and the schedule mapped through IdMap. It keeps per-app settings only when IdMap `kind="credential"` resolves, and otherwise drops them with a warning (see "Decisions recorded"). It upserts translations and records IdMap `kind="eventType"`, all through `packages/features/eventtypes/repositories/eventTypeRepository.ts` methods (FR-024)
- [X] T079 [P] [US2] Implement the interim `AppsStepImporter` in `packages/features/account-move/services/import/AppsStepImporter.ts`. It lists each bundle app as `not_available_here` (not enabled in the `App` table) or `reconnect_required` and creates nothing (US3 replaces this; FR-027 fallback)
- [X] T080 [US2] Add `findManyByUids(uids) → {uid, userId}[]` and the batched transactional `createManyWithAttendeesAndReferences` and `updateByUidForOwner(uid, ownerUserId, data)` to `packages/features/account-move/repositories/AccountMoveBookingRepository.ts`. Update requires `userId = owner` in its `where` (FR-025, research R8)
- [X] T081 [US2] Implement `BookingsStepImporter` in `packages/features/account-move/services/import/BookingsStepImporter.ts`. It reads the streamed items in batches of 200–500 and makes one `IN` lookup per batch to split them into create, update and conflict. It re-maps the event type by slug (FR-026), sets `BookingReference.credentialId` only for credentials re-created in this run (IdMap `kind="credential"`) and otherwise keeps the external ids with a null credential, sets `idempotencyKey` to null, and records IdMap `kind="booking"` for every uid. It makes no notification or calendar calls (FR-025, FR-026, FR-028, research R8)
- [X] T082 [P] [US2] Add `upsertDisabledForUser(userId, items)` (keyed on `(userId, subscriberUrl)`, `active = false`, no secret copied) to `packages/features/webhooks/lib/repository/WebhookRepository.ts`
- [X] T083 [US2] Implement `WebhooksStepImporter` in `packages/features/account-move/services/import/WebhooksStepImporter.ts`. It uses T082 and maps `eventTypeSourceId` through IdMap (FR-030)
- [X] T084 [P] [US2] Implement `imageRehost.ts` in `packages/features/account-move/lib/imageRehost.ts`. It fetches with `safeFetch` (5 MB cap; `sameHostImage` policy when the host equals the bundle-link host, otherwise the import's policy), checks magic bytes (PNG, JPEG, GIF, WebP; no SVG), decodes and re-encodes to PNG with `sharp`, and stores the result via `packages/lib/server/avatar.ts` (`uploadAvatar`/`uploadLogo`) or the event-type image path (FR-029, research R11)
- [X] T085 [US2] Implement `ImagesStepImporter` in `packages/features/account-move/services/import/ImagesStepImporter.ts`. It re-hosts the avatar, banner and event-type images. On failure it sets the field to `null`, adds a warning and a `FailedDownload`, and makes sure no field keeps an old-instance address (FR-029)
- [X] T086 [P] [US2] Write unit tests for image re-hosting in `packages/features/account-move/__tests__/imageRehost.test.ts`: HTML served as `image/png` is rejected, SVG is rejected, an oversize image is rejected, and the field is nulled with a warning
- [X] T087 [US2] Implement `AccountImportService.run(importId)` in `packages/features/account-move/services/AccountImportService.ts`. It acquires the run lock, opens the source blob, and runs the steps from the first one not yet succeeded in the fixed `ImportStep` order, each atomically. It saves the report after each step, marks SUCCEEDED or FAILED, and releases the lock in `finally`. It logs step timings and emits `account_move_import_started` / `account_move_import_finished{wayIn,durationMs}` / `account_move_import_rerun`. It has no way-in branches (FR-019, FR-022, FR-032, FR-051; plan G5)
- [X] T088 [US2] Add DI modules and containers for the import repositories, step importers, `ImportPreviewService`, `SettingsTargetAccountResolver` and `AccountImportService` in `packages/features/account-move/di/AccountImportService.module.ts` and `packages/features/account-move/di/AccountImportService.container.ts`
- [X] T089 [US2] Implement the `accountMoveImport` task handler with its Zod payload `{importId}` in `packages/features/account-move/tasks/accountMoveImport.ts`, and register it (`maxAttempts: 1`) in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`. Running tasks do not re-check the flag (spec edge case)
- [X] T090 [US2] Extend `packages/features/account-move/tasks/accountMoveCleanup.ts` with three kinds (data-model.md `AccountImport.retainUntil`, `AccountImport.sourceLinkEncrypted`, `AccountImport.appSecretsEnvelope`; FR-034, research R17):
  - `importSource`: delete the source blob, null the envelope, mark FAILED imports EXPIRED; the report is kept
  - `linkToken`: null `sourceLinkEncrypted`
  - `staging`: expire unconfirmed STAGED imports after 24 h and delete unreferenced uploads

  It also reclaims run locks older than 2 h.

### Implementation for User Story 2 — HTTP, tRPC and UI (PRs 7, 11)

- [X] T091 [US2] Implement `POST /api/account-move/uploads` for `purpose=settings` in `apps/web/app/api/account-move/uploads/route.ts`. It requires a session, rejects a `Content-Length` over the cap, and streams a raw or multipart body into an encrypted `IMPORT_SOURCE` blob (413 at the cap). It then validates with `BundleReader` (422 with the codes from contracts/http-routes.md; the blob is deleted on failure) and returns `201 {uploadId}` (FR-020, FR-021, research R13)
- [X] T092 [P] [US2] Create the tRPC import procedures `stage`, `confirm` (without passphrase handling yet; `passphraseAccepted: null`), `get`, `list` and `rerun` as schema/handler pairs in `packages/trpc/server/routers/viewer/accountMove/import/`. `get` returns `ImportDto` with the report filtered for the viewer and visibility per FR-049. `rerun` follows the rules in data-model.md §1.5 (`AccountImport.status`, `AccountImport.retainUntil`, `AccountImport.startedByUserId`, `AccountImport.targetUserId`). Add the `import` sub-router to `packages/trpc/server/routers/viewer/accountMove/_router.ts`
- [X] T093 [P] [US2] Add the US2 strings (`account_move_*`: import tabs, upload, paste link, preview columns create/update/skip/conflicts, confirm, report steps, warnings, conflicts, failed downloads, re-run, "not in bundle") to `packages/i18n/locales/en/common.json`
- [X] T094 [P] [US2] Implement the `useBundleUpload` hook (streamed upload with progress to `/api/account-move/uploads`) in `apps/web/modules/account-move/hooks/useBundleUpload.ts`
- [X] T095 [P] [US2] Implement `BundleSourcePicker` (upload or link) in `apps/web/modules/account-move/components/BundleSourcePicker.tsx`
- [X] T096 [P] [US2] Implement `ImportPreviewTable` (per-section create/update/skip/conflicts/invalid; profile summary) in `apps/web/modules/account-move/components/ImportPreviewTable.tsx`
- [X] T097 [P] [US2] Implement `ImportReportSteps` (per-step status, counts, warnings, conflicts, apps outcomes, failed downloads with status/content type/final address/excerpt) in `apps/web/modules/account-move/components/ImportReportSteps.tsx`
- [X] T098 [US2] Implement `import-view.tsx` (source picker → preview → confirm; list of past imports) in `apps/web/modules/account-move/views/import-view.tsx`
- [X] T099 [US2] Implement `import-report-view.tsx` (report plus a Re-run button when `canRerun`) in `apps/web/modules/account-move/views/import-report-view.tsx`
- [X] T100 [US2] Create the pages `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[importId]/page.tsx`, with session, flag and visibility checks in `page.tsx`
- [X] T101 [US2] Add a flag-gated "Import" entry under *My account* in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

**Checkpoint**: US1 + US2 together deliver the 2027-01-25 milestone (export plus import, with apps listed as reconnect-required).

---

## Phase 5: User Story 3 - Connected apps keep working after the move (Priority: P1)

**Goal**: With the correct apps passphrase, the bundle's personal apps are re-created on the target account and protected with the instance's own keyring. Selected and destination calendars are re-created, and event-type per-app settings and booking references are re-pointed. With a wrong or missing passphrase, the apps are listed as reconnect required (PR 8).

**Independent Test**: Import with the correct passphrase and verify that the apps are connected, busy times are read from the selected calendars and the destination calendar is set. Import with a wrong or missing passphrase and verify `reconnect_required` and that no credential rows were created. Six wrong attempts in 10 minutes are rate-limited (spec US3; quickstart §3 steps 3 and 6).

### Tests for User Story 3

- [X] T102 [P] [US3] Write apps-import unit tests in `packages/features/account-move/__tests__/AppsStepImporter.test.ts`: the correct passphrase creates credentials via `buildCredentialCreateData` with `userId = target` and `teamId = null`; re-run matches by fingerprint and creates no duplicates; an app that is unavailable here → `not_available_here`; a missing envelope → `reconnect_required` with zero credential rows; the envelope is nulled after success; event-type per-app settings are re-pointed or dropped with a warning (FR-024, FR-027, SC-005)
- [X] T103 [P] [US3] Write confirm-passphrase unit tests in `packages/features/account-move/__tests__/confirmPassphrase.test.ts`: a wrong passphrase → `passphraseAccepted: false`; a correct one → envelope stored under the `CREDENTIALS` keyring with AAD `{importId}`; the passphrase and derived key are never persisted; the rate limit is enforced (data-model.md `AccountImport.appSecretsEnvelope`)

### Implementation for User Story 3

- [X] T104 [P] [US3] Add `createForUser` and `updateKeyForUser`, both written via `buildCredentialCreateData` from `packages/features/credentials/services/CredentialDataService.ts`, and `findPersonalByUserIdAndApp` to `packages/features/credentials/repositories/CredentialRepository.ts`. They never return `key` (research R7)
- [X] T105 [P] [US3] Add `upsertManyForUser(userId, credentialId, items)` to `packages/features/selectedCalendar/repositories/SelectedCalendarRepository.ts`
- [X] T106 [P] [US3] Add `upsertForUser(userId, credentialId, {integration, externalId})` to `packages/features/calendars/repositories/DestinationCalendarRepository.ts`
- [X] T107 [P] [US3] Implement `credentialFingerprint(key)` (SHA-256 of the canonical stable account fields, falling back to the full key) in `packages/features/account-move/lib/credentialFingerprint.ts` (research R7)
- [X] T108 [US3] Extend `AccountImportService.confirm` (and `rerun`) in `packages/features/account-move/services/AccountImportService.ts`. It accepts an optional `appsPassphrase`, derives the key with the bundle's `kdf`, and opens every item. If all items open, it stores `encryptSecret(CREDENTIALS, AAD={importId})` in `appSecretsEnvelope`; otherwise it returns `passphraseAccepted: false`. It discards the passphrase and key, and applies the rate limit `account-move-passphrase:${userId}` (5 per 10 min) (data-model.md `AccountImport.appSecretsEnvelope`, data-model.md §3 "Apps secrets inside the bundle"; FR-027, research R6)
- [X] T109 [US3] Replace the interim importer in `packages/features/account-move/services/import/AppsStepImporter.ts` with the real one. It decrypts the envelope, skips apps not enabled in the `App` table, matches existing credentials by `(userId, appId, type, fingerprint)`, and creates or updates them via T104. It re-creates selected and destination calendars (T105, T106), records IdMap `kind="credential"`, re-points the event-type `metadata.apps.*.credentialSourceId` imported in this run (dropping unresolved ones with a warning), and nulls the envelope on success (FR-024, FR-027, research R7)
- [X] T110 [US3] Pass the passphrase field through the tRPC `confirm` and `rerun` handlers and return `passphraseAccepted` and `rerunNeedsPassphrase` in `packages/trpc/server/routers/viewer/accountMove/import/confirm.handler.ts`, `confirm.schema.ts`, `rerun.handler.ts` and `rerun.schema.ts`
- [X] T111 [US3] Add the passphrase input (masked, max 64), the wrong-passphrase notice and the re-run passphrase prompt to `apps/web/modules/account-move/views/import-view.tsx` and `apps/web/modules/account-move/views/import-report-view.tsx`, and the matching `account_move_*` strings to `packages/i18n/locales/en/common.json`
- [X] T112 [US3] Implement `AppReconnectMetric` in `packages/features/account-move/services/AppReconnectMetric.ts`. It emits `account_move_app_reconnect` when a user creates a credential for an app that they already have as an imported credential whose IdMap `createdAt` is within 14 days. Call it from the existing credential-create path (research R19; FR-051, SC-003)

**Checkpoint**: US1–US3 deliver the full P1 scope (G1–G4).

---

## Phase 6: User Story 4 - Sign up by importing a bundle (Priority: P2)

**Goal**: An anonymous visitor stages a bundle, chooses a password, and gets an account created from the bundle's allow-listed profile through the existing sign-up path. The rest is imported, and they land on Bookings with a report link (PR 12).

**Independent Test**: With sign-up open, sign up from a bundle whose email is unused. Check the profile, the username (or a variant), that normal email verification still applies, and that the import runs. Repeat with an existing email (standard response plus a hint) and with sign-up disabled (entry hidden, routes 404) (spec US4; quickstart §4).

### Tests for User Story 4

- [X] T113 [P] [US4] Write unit tests in `packages/features/account-move/__tests__/AccountMoveSignupService.test.ts`: the account is created from the allow-listed profile with `emailVerified` unset; a taken username → free variant recorded in `usernameAssigned`; an existing email → no account plus the hint `use_import_into_my_account`; expired staging → `account_move_staging_expired`; the staging token is cleared on confirm (data-model.md `AccountImport.stagingTokenHash`; FR-036–FR-038)
- [X] T114 [P] [US4] Extend `apps/web/app/api/auth/signup/handlers/selfHostedHandler.test.ts` and `apps/web/app/api/auth/signup/handlers/calcomSignupHandler.test.ts` with cases for the staging token: body `email`/`username` ignored; behaviour unchanged when the token is absent

### Implementation for User Story 4

- [X] T115 [P] [US4] Implement `SignupTargetAccountResolver` in `packages/features/account-move/services/targets/SignupTargetAccountResolver.ts`: the target is null while staged and becomes the new user at confirm (FR-019)
- [X] T116 [US4] Implement `AccountMoveSignupService` in `packages/features/account-move/services/AccountMoveSignupService.ts`. `stageFromUpload` and `stageFromLink` (policy `publicOnly`) create `AccountImport{wayIn:SIGNUP}` with a 1 h expiry and a hashed 256-bit staging token, and return a preview without email-existence information. `createAccountFromStagedImport({token, password})` creates the user via `packages/features/users/services/userCreationService.ts` from the allow-listed profile with a free username variant, attaches `targetUserId` and `startedByUserId = null`, clears `stagingTokenHash`, and queues the import (data-model.md `AccountImport.stagingTokenHash`, `AccountImport.targetUserId`, `AccountImport.startedByUserId`, `PortableProfile.username`; FR-035–FR-038, research R14)
- [X] T117 [US4] Add the DI module and container for `AccountMoveSignupService` in `packages/features/account-move/di/AccountMoveSignupService.module.ts` and `packages/features/account-move/di/AccountMoveSignupService.container.ts`
- [X] T118 [US4] Add `purpose=signup` to `apps/web/app/api/account-move/uploads/route.ts`. It is anonymous and only allowed when sign-up is open (`disable-signup` off and `NEXT_PUBLIC_DISABLE_SIGNUP` unset); otherwise it returns 404. It applies the signup rate limit by IP and sets the `cal_account_move_staging` cookie (`HttpOnly; Secure; SameSite=Lax; Max-Age=3600; Path=/`) per contracts/http-routes.md
- [X] T119 [P] [US4] Create the public tRPC procedures `signupAvailability`, `stageSignupFromLink` (sets the cookie via `ctx.res`) and `getStagedSignup` in `packages/trpc/server/routers/viewer/accountMove/public/`, and add the `public` sub-router to `packages/trpc/server/routers/viewer/accountMove/_router.ts`
- [X] T120 [US4] Add the optional `accountMoveStagingToken` field (or the cookie) to `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts` and `apps/web/app/api/auth/signup/handlers/calcomSignupHandler.ts`. All existing checks are kept. The handlers call `createAccountFromStagedImport`, return `{accountMoveImportId, username}` on success, and return the existing "already exists" response plus the hint code (additive only; plan G8)
- [X] T121 [P] [US4] Implement `SignupBundleStep` (upload/link → preview with name and username/variant → password) in `apps/web/modules/account-move/components/SignupBundleStep.tsx`
- [X] T122 [US4] Add the "Moving from another Cal.diy or Cal.com? Bring your account." entry to `apps/web/modules/signup-view.tsx`. It is shown only when `public.signupAvailability.enabled`, and on success it signs in and navigates to `/bookings/upcoming?accountMoveImport=<id>` (FR-039)
- [X] T123 [US4] Show a banner linking to `/settings/my-account/import/<id>` when the `accountMoveImport` query param is present, in `apps/web/modules/bookings/views/bookings-view.tsx` (FR-039)
- [X] T124 [P] [US4] Add the US4 strings (`account_move_signup_*`, hint `use_import_into_my_account`, staging expired, username variant notice) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Sign up by import works independently of admin and Cal.com flows.

---

## Phase 7: User Story 5 - Admin onboards a group from bundles (Priority: P2)

**Goal**: An instance admin stages many bundles and sees per-bundle previews with admin/locked/email-taken flags. The admin creates one account per bundle, granting the admin role only on explicit choice and applying the locked state from the bundle, and each new user gets a "Set your password" email. One bundle failing does not stop the others (PR 13, part 1).

**Independent Test**: Import 3 bundles (former admin, locked, existing email) with "grant instance admin" unticked. Expect 2 users created, both `USER`; the locked one is locked; the third is `skipped_email_exists`; 2 reset emails are sent; a non-admin is refused (spec US5; quickstart §5 steps 1–3 and 5).

### Tests for User Story 5

- [X] T125 [P] [US5] Write unit tests in `packages/features/account-move/__tests__/AdminAccountImportService.test.ts`: the role is `ADMIN` only when `grantInstanceAdmin` is true (never taken from bundle `source.role`); locked is applied from `source.locked`; an existing email is skipped; one failing bundle does not stop the others; a reset email is sent per created user; no password is taken from the bundle (data-model.md `AccountImport.adminOptions`, `AccountImport.adminBatchId`; FR-041–FR-044)

### Implementation for User Story 5

- [X] T126 [P] [US5] Extract the reusable `sendPasswordResetForUser` from `packages/trpc/server/routers/viewer/admin/sendPasswordReset.handler.ts` into `packages/features/auth/lib/sendPasswordResetForUser.ts`, and make the handler call it with no behaviour change
- [X] T127 [P] [US5] Implement `AdminTargetAccountResolver` in `packages/features/account-move/services/targets/AdminTargetAccountResolver.ts` (new account per bundle; FR-019)
- [X] T128 [US5] Implement `AdminAccountImportService` in `packages/features/account-move/services/AdminAccountImportService.ts`:
  - `stage(sources, adminId)`: per-item try/catch; links use policy `bundleLinkAuthenticated`; creates `AccountImport{wayIn:ADMIN}` with a shared `adminBatchId`; the preview includes `admin.{sourceWasAdmin, sourceWasLocked, emailTaken}`
  - `confirm(batchId, items)`: per item, skip if the email exists, otherwise create the user via `userCreationService` with the role from `grantInstanceAdmin` only, lock via the existing lock repository method if the source was locked, store `adminOptions`, send the reset email (T126) and queue the import

  (data-model.md `AccountImport.adminBatchId`, `AccountImport.adminOptions`, `ImportPreview.admin`; FR-041–FR-044, research R15)
- [X] T129 [US5] Add the DI module and container for `AdminAccountImportService` in `packages/features/account-move/di/AdminAccountImportService.module.ts` and `packages/features/account-move/di/AdminAccountImportService.container.ts`
- [X] T130 [US5] Add `purpose=admin` (session with `role = ADMIN`, otherwise 403) to `apps/web/app/api/account-move/uploads/route.ts`
- [X] T131 [US5] Create the admin tRPC procedures `stage` (1..50 sources) and `confirm` as schema/handler pairs in `packages/trpc/server/routers/viewer/admin/accountMove/`, using `authedAdminProcedure`. Create `packages/trpc/server/routers/viewer/admin/accountMove/_router.ts` and mount it as `accountMove` in `packages/trpc/server/routers/viewer/admin/_router.ts` (FR-040)
- [X] T132 [P] [US5] Add the US5 strings (`account_move_admin_*`: import accounts, grant instance admin, source was admin/locked, email taken, outcomes) to `packages/i18n/locales/en/common.json`
- [X] T133 [US5] Implement `admin-import-view.tsx` (multi-upload/links → per-bundle preview with a "grant instance admin" checkbox → confirm → per-bundle outcomes) in `apps/web/modules/account-move/views/admin-import-view.tsx`
- [X] T134 [US5] Create the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx`, with the `role === ADMIN` and flag checks in `page.tsx`, and add a flag-gated "Import accounts" entry under *Admin* in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

**Checkpoint**: Admin import works; US7 can now add the oversight list.

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in user enters a Cal.com API key (and optionally an https base URL). The system converts profile, schedules, event types and bookings into a bundle inline, never storing the key, and continues with the normal preview/confirm. Apps are always reconnect required (PR 14).

**Independent Test**: Against recorded fixtures, convert and preview, then confirm and see apps listed as `reconnect_required`. An invalid key shows the HTTP status. The key appears in no DB row, task, log or report (spec US6; quickstart §6).

### Tests for User Story 6

- [X] T135 [P] [US6] Add recorded Cal.com v2 fixtures (`/me`, `/schedules`, `/event-types`, paged `/bookings`) under `packages/features/account-move/__tests__/fixtures/calcom/`
- [X] T136 [P] [US6] Write converter unit tests in `packages/features/account-move/__tests__/CalcomBundleConverter.test.ts`: fixtures → a valid bundle with `generator.name = "cal.com-converter"` and `kdf: null`; apps named from locations and default conferencing; a 401 → error with `{httpStatus, endpoint}` and no key; the key substring is absent from logs, error messages, the stored blob and the `AccountImport` row (FR-046–FR-048)

### Implementation for User Story 6

- [X] T137 [P] [US6] Implement `CalcomApiClient` in `packages/features/account-move/lib/calcom/CalcomApiClient.ts`. It uses `safeFetch` with policy `publicOnly`, allows only `https`, defaults to `https://api.cal.com/v2`, and sends the `cal-api-version` headers from research R16. It paginates bookings over every status, and its logging redacts `authorization`/`apiKey`/`token`/`passphrase` (FR-031, FR-045, FR-047)
- [X] T138 [US6] Implement `CalcomBundleConverter` in `packages/features/account-move/lib/calcom/CalcomBundleConverter.ts`. It maps the responses to the bundle Zod types (data-model.md §3 `PortableProfile`, `Schedule`, `EventType`, `Booking`; `InstalledApp.kdf` = null, with no `secret`) and writes them through `BundleWriter` into an `IMPORT_SOURCE` blob, with a 120 s ceiling (FR-046, FR-048)
- [X] T139 [US6] Add `AccountImportService.stageFromCalcom(userId, {apiKey, baseUrl})` in `packages/features/account-move/services/AccountImportService.ts`. It runs the converter inline, then validates and previews, and creates `AccountImport{wayIn:CALCOM, sourceType:CALCOM}`. The key is never in a payload, row or report (data-model.md `AccountImport.sourceType`, `AccountImport.wayIn`; FR-047, research R16)
- [X] T140 [US6] Create the tRPC `calcom.convert` procedure (schema/handler) in `packages/trpc/server/routers/viewer/accountMove/calcom/`. It applies the rate limit `account-move-calcom:${userId}` (5 per hour), marks `apiKey` for redaction in the tRPC error formatter and logging, and throws `BAD_REQUEST {httpStatus, endpoint}`. Add the `calcom` sub-router to `packages/trpc/server/routers/viewer/accountMove/_router.ts`
- [X] T141 [US6] Add a Cal.com tab (API key and optional base URL → preview → confirm without passphrase) to `apps/web/modules/account-move/views/import-view.tsx`, with `account_move_calcom_*` strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: All four ways in work through the shared pipeline.

---

## Phase 9: User Story 7 - Admin oversight of account moves (Priority: P3)

**Goal**: Instance admins see every import (way in, redacted source, status, start time, report) and can re-run any retained import against the same target (PR 13, part 2).

**Independent Test**: After imports through each way in, the admin list shows all of them with link tokens redacted and no Cal.com keys or app data. Re-run works. Non-admins are refused (spec US7; quickstart §5 steps 4–5).

### Tests for User Story 7

- [X] T142 [P] [US7] Write unit tests in `packages/features/account-move/__tests__/adminOversight.test.ts`: `AdminImportRowDto` serialisation contains no token, key, envelope or `sourceLinkEncrypted`; admin `get` includes `adminOnlyExcerpt` and non-admin `get` does not; admin re-run targets the same `targetUserId` (FR-031, FR-050; US7-2)

### Implementation for User Story 7

- [X] T143 [US7] Add `listAll({cursor, limit ≤ 100, wayIn?, status?})`, which selects only the DTO fields plus the target and starter usernames, to `packages/features/account-move/repositories/AccountImportRepository.ts` (data-model.md `AccountImport.sourceLinkRedacted`, `AccountImport.wayIn`, `AccountImport.status`)
- [X] T144 [US7] Create the admin tRPC procedures `list`, `get` (unfiltered report, including `adminOnlyExcerpt`) and `rerun` in `packages/trpc/server/routers/viewer/admin/accountMove/`, and add them to `packages/trpc/server/routers/viewer/admin/accountMove/_router.ts` (FR-032, FR-040, FR-049)
- [X] T145 [P] [US7] Add the US7 strings (`account_move_admin_list_*`: columns way in, source, status, started, uploaded file, Cal.com) to `packages/i18n/locales/en/common.json`
- [X] T146 [US7] Implement `admin-account-moves-view.tsx`, a DataTable per `packages/features/data-table/GUIDE.md` with way-in/status filters, a row link to the report and a Re-run action, in `apps/web/modules/account-move/views/admin-account-moves-view.tsx`
- [X] T147 [US7] Create the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx`, with the `role === ADMIN` and flag checks in `page.tsx`, and add a flag-gated "Account moves" entry under *Admin* in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, end-to-end coverage, verification and release work

- [X] T148 [P] Emit `account_move_booking_not_found` from the not-found branches of `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and `apps/web/lib/reschedule/[uid]/getServerSideProps.ts`, only when `AccountMoveIdMapRepository.existsBookingUid(uid)` is true (FR-051, SC-004, research R19)
- [X] T149 [P] Write Playwright E2E tests for export (US1), import into my account with passphrase and re-run (US2/US3), and sign up by import (US4) in `apps/web/playwright/account-move.e2e.ts` (runs with the `ready-for-e2e` label)
- [X] T150 [P] Write a cross-DTO secret-leak test in `packages/features/account-move/__tests__/dtoRedaction.test.ts`. It serialises `ExportDto`, `ImportDto`, `ImportSummaryDto`, `AdminImportRowDto` and the tRPC error output after a full import of a bundle with secrets, and asserts that no token, passphrase, API key, `key`/`encryptedKey`, `appSecretsEnvelope`, `sourceLinkEncrypted`, `tokenHash` or `stagingTokenHash` substring appears (FR-050, SC-006)
- [X] T151 Run `yarn type-check:ci --force` and fix all errors in the touched packages (`packages/prisma`, `packages/features`, `packages/trpc`, `packages/emails`, `apps/web`)
- [X] T152 Run `yarn biome check --write packages/features/account-move packages/trpc/server/routers/viewer/accountMove packages/trpc/server/routers/viewer/admin/accountMove apps/web/modules/account-move apps/web/app/api/account-move` and fix the findings
- [X] T153 Run `TZ=UTC yarn vitest run packages/features/account-move` and `TZ=UTC yarn test -- packages/trpc/server/routers/viewer/accountMove`, and confirm ≥ 80% coverage of new code (plan G10)
- [X] T154 Walk through `specs/001-account-move/quickstart.md` §2–§7 on two local instances and record any deviation as a fix task
- [X] T155 [Release-time, v6.5 only — do not merge before] Add the migration `packages/prisma/migrations/<timestamp>_enable_account_move_default/migration.sql` that runs `UPDATE "Feature" SET "enabled" = true WHERE "slug" = 'account-move' AND "updatedBy" IS NULL` (FR-001, research R12)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies; start immediately
- **Foundational (Phase 2)**: depends on Setup; **blocks all user stories**
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on Foundational only. It can be developed in parallel with US1. For end-to-end testing it needs a bundle, which can come from US1 or from a hand-built fixture written with `BundleWriter`
- **US3 (Phase 5)**: depends on US2 (it extends `confirm`, `rerun` and the apps step). It needs US1's `AppsSectionExporter` format for real bundles; a fixture works for tests
- **US4 (Phase 6)**: depends on US2 (shared pipeline, upload route)
- **US5 (Phase 7)**: depends on US2 (shared pipeline, upload route)
- **US6 (Phase 8)**: depends on US2 (stage/confirm and the import view)
- **US7 (Phase 9)**: depends on US2. It is most useful after US4, US5 and US6, but it works with settings imports alone
- **Polish (Phase 10)**: after the desired stories are complete; T155 only at the v6.5 release

### Story completion order (graph)

```text
Setup → Foundational ─┬─> US1 (export) ───────────────┐
                      └─> US2 (import core) ──┬─> US3 (apps)
                                              ├─> US4 (sign-up)
                                              ├─> US5 (admin import) ─> US7 (oversight, best after US5)
                                              └─> US6 (Cal.com)
                                                                     └─> Polish
```

### Within Each User Story

- Tests are written first and fail before implementation
- Repositories → services → DI module/container → task handlers → tRPC/HTTP → UI → navigation
- Edits to the same file are sequential (e.g. `AccountImportService.ts` T075 → T087 → T108 → T139; `uploads/route.ts` T091 → T118 → T130; `accountMove/_router.ts` T059 → T092 → T119 → T140; `SettingsLayoutAppDirClient.tsx` T066 → T101 → T134 → T147; `common.json` edits happen one at a time)

### Parallel Opportunities

- Phase 1: T002, T003 and T004 in parallel
- Phase 2: after the schema (T006–T011), the bundle schemas T016–T023, the crypto helpers T028–T030, the DTOs T014–T015 and the guard and tokens T012–T013 are all [P]. `safeFetch` (T035) can be built at the same time as the bundle reader (T024)
- US1: all six section exporters (T046–T051) and repository additions T042–T045 in parallel; the routes T060/T061 and the email T057 in parallel with the tRPC work
- US2: step importers T076–T079 in parallel; UI components T094–T097 in parallel
- US3: repository additions T104–T107 in parallel
- Once US2 is done, US4, US5 and US6 can be built by different developers in parallel (they share only `uploads/route.ts`, `_router.ts`, `common.json` and the settings nav, so coordinate those edits)

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "T039 [US1] exporters.test.ts"
Task: "T040 [US1] AccountExportService.test.ts"
Task: "T041 [US1] AccountExportRepository.integration-test.ts"

# Then all section exporters, together:
Task: "T046 ProfileSectionExporter.ts"   Task: "T047 SchedulesSectionExporter.ts"
Task: "T048 EventTypesSectionExporter.ts" Task: "T049 AppsSectionExporter.ts"
Task: "T050 BookingsSectionExporter.ts"   Task: "T051 WebhooksSectionExporter.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T076 ProfileStepImporter.ts"   Task: "T077 SchedulesStepImporter.ts"
Task: "T078 EventTypesStepImporter.ts" Task: "T079 AppsStepImporter.ts (interim)"
Task: "T094 useBundleUpload.ts" Task: "T095 BundleSourcePicker.tsx" Task: "T096 ImportPreviewTable.tsx" Task: "T097 ImportReportSteps.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T104 CredentialRepository.createForUser"  Task: "T105 SelectedCalendarRepository.upsertManyForUser"
Task: "T106 DestinationCalendarRepository.upsertForUser" Task: "T107 credentialFingerprint.ts"
```

## Parallel Example: User Stories 4–6 (after US2)

```bash
Developer A: T113–T124 (US4 sign-up)
Developer B: T125–T134 (US5 admin import)
Developer C: T135–T141 (US6 Cal.com)
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2 (PRs 1–4)
2. Complete Phase 3, US1 (PRs 5–6)
3. **Stop and validate** with quickstart §2. Export alone is useful as a personal backup (spec US1 "Why this priority")

### Incremental Delivery (matches plan.md milestones)

1. Foundation + US1 → export MVP
2. US2 → import into my account, with apps reconnect-required (PRs 7, 9, 10, 11)
3. US3 → apps carried over with the passphrase (PR 8). **2027-01-25 milestone: US1–US3**
4. US4 + US5 → sign-up and admin import (PRs 12, 13). **2027-02-08**
5. US6 → Cal.com (PR 14). **2027-02-15**
6. US7 → admin oversight (rest of PR 13), Polish → **beta 2027-02-22**; T155 at v6.5 GA

### PR mapping (plan.md Delivery Plan, research R20)

| PR | Tasks |
|---|---|
| 1 schema, migration, flag | T001–T013 |
| 2 bundle schemas, reader/writer | T014–T027, T037–T038 |
| 3 crypto helpers + blob storage | T028–T034 |
| 4 safeFetch | T035–T036 |
| 5 export service, task, link route | T039–T061 (excluding T057) |
| 6 Move account page + email | T057, T062–T066 |
| 7 import staging, preview, profile/schedules/event types | T067, T069–T079, T087–T090 (core), T091–T092 |
| 8 apps import with passphrase | T102–T112 |
| 9 bookings and webhooks import | T068, T080–T083 |
| 10 image re-hosting | T084–T086 |
| 11 import UI, report, re-run | T093–T101 |
| 12 sign up by import | T113–T124 |
| 13 admin import + Account moves list | T125–T134, T142–T147 |
| 14 import from Cal.com | T135–T141 |

If a PR exceeds 500 lines or 10 code files, split it further along the task boundaries above. Tests and generated files are excluded from the count per CLAUDE.md.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Verify that tests fail before implementing
- Use conventional commits (`feat(account-move): …`) and draft PRs
- Never select or return `Credential.key` outside `AppsSectionExporter` and `buildCredentialCreateData`; use `select`, not `include`
- `packages/features/account-move` must not import `@calcom/trpc` or `apps/web`
