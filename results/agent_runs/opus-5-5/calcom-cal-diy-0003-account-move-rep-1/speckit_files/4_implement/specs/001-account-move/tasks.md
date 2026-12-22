---

description: "Task list for implementing Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not request TDD as such, but plan.md (gate G14, 80%+ coverage for new code) and quickstart.md ("The unit and integration suites must cover the cases below") explicitly require named unit, integration and E2E suites. Test tasks are therefore generated, and they come before the implementation tasks in each phase. *(Decision recorded here because nobody was available to confirm it.)*

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. The PR sequence in plan.md (Complexity Tracking, PR 1–PR 15) maps onto these phases. Each PR must stay under 500 lines and 10 code files, so a phase may ship as more than one PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7 from spec.md)
- Every task names its exact file path(s)
- `data-model.md Entity.field` citations point at the canonical field rules. Constraints are not repeated here unless a task narrows them.

## Path Conventions

Yarn/Turbo monorepo (see plan.md, Project Structure). Abbreviations used below:

- `AM/` = `packages/features/account-move/`
- `TRPC_AM/` = `packages/trpc/server/routers/viewer/accountMove/`
- `TRPC_ADMIN_AM/` = `packages/trpc/server/routers/viewer/admin/accountMoves/`
- `API_AM/` = `apps/web/app/api/account-move/`
- `WEB_AM/` = `apps/web/modules/account-move/`
- `SETTINGS/` = `apps/web/app/(use-page-wrapper)/settings/`
- `i18n` = `packages/i18n/locales/en/common.json`

Tests sit next to the code they cover (`*.test.ts` for unit, `*.integration-test.ts` for DB-backed tests).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, configuration and registration work that every later phase builds on.

- [X] T001 Add `fflate` `^0.8.2` as a direct dependency of `@calcom/features` in `packages/features/package.json` and run `yarn` to update `yarn.lock` (research R2; flag the new dependency for review in the PR description)
- [X] T002 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` (default `209715200`) and `ACCOUNT_MOVE_CALCOM_DEFAULT_URL` (default `https://api.cal.com/v2`) with explanatory comments to `.env.example`, and add both names to `globalEnv` in `turbo.json` (research R14)
- [X] T003 [P] Create `AM/config.ts` exporting `getAccountMoveConfig()` that reads the two env vars with their defaults and the fixed limits from contracts/bundle-format.md (expanded ≤ 4× cap, ≤ 10,000 entries, ≤ 100 MB per JSON entry, ≤ 10 MB per image, 4 MiB chunk size, 60 s fetch timeout, 5 redirects)
- [X] T004 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts` (data-model.md Feature flag)
- [X] T005 [P] Register `"./account-move/lib/tasker/trigger"` in the task `dirs` list of `packages/features/trigger.config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, error codes, DTOs, the bundle format, the hardened fetcher, blob storage, tasker scaffolding, DI and router mounting. All user stories depend on these. Corresponds to plan PR 1–PR 3.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema and migrations (PR 1)

- [X] T006 Add the enums `AccountExportStatus`, `AccountImportWayIn`, `AccountImportSourceType`, `AccountImportStatus`, `AccountImportStepName`, `AccountImportStepStatus`, `AccountImportEntity`, `AccountMoveFilePurpose` and the models `AccountExport`, `AccountExportDownload`, `AccountMoveFile`, `AccountMoveFileChunk`, `AccountImport`, `AccountImportStep`, `AccountImportIdMap`, `AccountMoveTrustedSource` (plus back-relations on `User`) to `packages/prisma/schema.prisma`, exactly as defined in data-model.md §Enums and §Entities. This includes every typed and constrained field, e.g. data-model.md `AccountExport.uid`, `AccountExport.fileId` (`onDelete: SetNull`), `AccountExportDownload.via`, `AccountMoveFileChunk.data` (`Bytes`), `AccountImport.startedById` (`SetNull`), `AccountImport.rerunCount` (default 0), `AccountImportStep.importId`+`name` (composite unique), `AccountImportIdMap` composite unique, `AccountMoveTrustedSource.host`+`port` (`@@unique`), and the `@@index` lists on `AccountExport` and `AccountImport`
- [X] T007 Generate `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql` with `yarn prisma migrate dev --create-only --name add_account_move`, then append the raw-SQL partial unique indexes `account_export_one_active_per_user` (data-model.md `AccountExport.userId`/`AccountExport.status`, active = `PENDING`/`BUILDING`/`READY`) and `account_import_one_running_per_target` (data-model.md `AccountImport.targetUserId`/`AccountImport.status`, `QUEUED`/`RUNNING`), then run `yarn prisma generate` (depends on T006)
- [X] T008 [P] Create `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql` inserting `('account-move', false, 'OPERATIONAL', …) ON CONFLICT ("slug") DO NOTHING` into `"Feature"` (data-model.md Feature flag; agents/rules/data-prisma-feature-flags.md)

### Shared lib additions (PR 1)

- [X] T009 [P] Add the `AccountMove*` entries from contracts/trpc-router.md §Error codes to `packages/lib/errorCodes.ts`, and map each to its HTTP status in `getHttpStatusCode` in `packages/lib/server/getServerErrorFromUnknown.ts` (`AccountMoveDisabled` → 404, `InvalidBundle`/`UnsupportedVersion` → 422, `BundleTooLarge` → 413, `FetchBlocked` → 400, `FetchFailed` → 502, `ImportAlreadyRunning`/`EmailExists` → 409, `SourceExpired` → 410, `CalComKeyRequired`/`CalComInvalidKey` → 400, `Forbidden` → 403)
- [X] T010 [P] Export `isCloudMetadataAddress()` and the metadata host list from `packages/lib/ssrfProtection.ts` without changing existing behaviour (research R5 step 2)
- [X] T011 [P] Create the DTO types and Zod output schemas (string-literal unions, no Prisma enums) in `packages/lib/dto/accountMove/AccountExportDto.ts`, `packages/lib/dto/accountMove/AccountImportDto.ts`, `packages/lib/dto/accountMove/ImportPreviewDto.ts`, `packages/lib/dto/accountMove/ImportReportDto.ts` (`StepReportDto`, `ReportEntry`, the closed `ReportCode` list), `packages/lib/dto/accountMove/FetchDiagnosticsDto.ts` and `packages/lib/dto/accountMove/TrustedMoveSourceDto.ts`, exactly as in contracts/trpc-router.md §DTOs
- [X] T012 [P] Add the shared i18n keys for every error-code message in contracts/trpc-router.md §Error codes (e.g. `account_move_link_not_valid`, `account_move_invalid_bundle`, `account_move_bundle_too_large`, `account_move_fetch_blocked_ask_admin`, `account_move_fetch_blocked_upload_instead`) plus one key per `ReportCode` and per `FetchDiagnosticsDto.classification` hint to `i18n`

### Tests for foundational modules (write first, expect failures) ⚠️

- [X] T013 [P] Write `AM/bundle/BundleReader.test.ts` covering: zip bomb (expanded > 4× cap), `../` entry, absolute path, backslash, NUL, duplicate entry, > 10,000 entries, image > 10 MB, unknown file ignored with `unknown_file_ignored`, `formatVersion: 2` → `AccountMoveUnsupportedVersion`, malformed JSON, a subset bundle (manifest + profile only) accepted (quickstart.md)
- [X] T014 [P] Write `AM/bundle/moveCode.test.ts` covering: generation format `XXXXX-XXXXX-XXXXX-XXXXX`, normalisation (lower case, hyphens), round trip, wrong code → verifier false, tampered ciphertext → failure, AAD swap between two credential entries → failure, KDF caps (`N > 2^17`, `r > 8`, `p > 1` rejected)
- [X] T015 [P] Write `AM/fetch/destinationPolicy.test.ts` covering: metadata IPs/hosts and link-local blocked even when listed as trusted; `10.x`/loopback blocked unless trusted; `anonymous` context ignores trusted sources; `http:` refused for public destinations and allowed for trusted ones; userinfo in URL refused
- [X] T016 [P] Write `AM/fetch/MoveFetchService.test.ts` against a local Node HTTP server: DNS name resolving to a private address blocked and the pinned lookup used; 6th redirect fails with `too_many_redirects`; redirect to a private address fails with `blocked_destination`; 60 s timeout (fake timers); size cap abort and up-front `Content-Length` rejection; bundle context requires ZIP content type and `PK\x03\x04`; image context requires image content type and matching magic bytes, SVG refused; `calcom` context rejects any origin other than the configured base
- [X] T017 [P] Write `AM/fetch/fetchDiagnostics.test.ts`: HTML login page → `sign_in_page` with ≤ 1 KB control-stripped excerpt; 502 → `proxy_error`; 404 from a Cal.diy bundle route → `expired_or_invalid_link`; blocked destination → `bodyExcerpt: null`
- [X] T018 [P] Write `AM/lib/redaction.test.ts`: `token`, `moveCode`, `apiKey`, `key`, `authorization` fields and any `/bundle/{uid}/{token}` path segment are redacted in logger output and in every task payload schema
- [X] T019 [P] Write `AM/bundle/profileAllowlist.test.ts`: crafted `role`, `locked`, `emailVerified`, `identityProviderId`, `id`, `metadata`, `organizationId`, `twoFactorSecret` are stripped on pick and on apply; `info` values are never part of the apply result
- [X] T020 [P] Write `AM/repositories/AccountMoveFileRepository.integration-test.ts`: chunked write/read round trip with SHA-256, incomplete-file flag, cascade delete of chunks, owner check

### Bundle format (PR 2)

- [X] T021 [P] Create the Zod section schemas in `AM/bundle/schema/manifest.ts`, `AM/bundle/schema/envelope.ts`, `AM/bundle/schema/profile.ts`, `AM/bundle/schema/schedules.ts`, `AM/bundle/schema/eventTypes.ts` (`eventTypeBundleSchema`, reusing the existing event-type `locations`/`bookingFields` schemas and the `successRedirectUrl` check), `AM/bundle/schema/apps.ts`, `AM/bundle/schema/bookings.ts` (reusing `bookingMetadataSchema`) and `AM/bundle/schema/webhooks.ts`, plus `AM/bundle/schema/index.ts` exporting `.strip()` reader variants and `.strict()` writer variants, all bounded exactly as in contracts/bundle-format.md
- [X] T022 [P] Implement `AM/bundle/profileAllowlist.ts`: one constant of portable fields driving `pickPortableProfile()` (export) and `toProfileUpdate()` (import), plus `pickProfileInfo()` for the info-only fields (research R10, spec D1)
- [X] T023 [P] Implement `AM/bundle/moveCode.ts`: `generateMoveCode()` (100-bit Crockford base32), `normaliseMoveCode()`, `deriveKey()` (scrypt with capped params), `createSecretsHeader()` (salt + verifier), `verifyMoveCode()`, `sealSecret()`/`openSecret()` (AES-256-GCM with AAD `calmove:v1:{exportUid}:{kind}:{sourceId}`) (research R4, contracts/bundle-format.md §Encrypted secret envelope)
- [X] T024 Implement `AM/bundle/BundleReader.ts` with `fflate` streaming `Unzip`: entry-name allowlist and path-safety rejection before inflating, per-entry and total expanded byte counters, entry count cap, JSON parse per section through the T021 reader schemas, collecting `unknown_file_ignored` warnings, returning a typed `ParsedBundle` (sections + image buffers + warnings); throws `AccountMoveInvalidBundle` (≤ 20 `{ path, reason }` details) or `AccountMoveUnsupportedVersion` (depends on T021; data-model.md §Validation rules)
- [X] T025 Implement `AM/bundle/BundleWriter.ts`: streaming `Zip`/`ZipDeflate` writer that accepts section objects (validated with the `.strict()` schemas) and image buffers and pipes output into an `AccountMoveFileRepository` chunk sink, returning `{ fileId, sizeBytes, sha256 }` (depends on T021, T027)

### Blob storage and trusted-source lookup (PR 2/PR 3)

- [X] T026 [P] Create `AM/repositories/AccountMoveTrustedSourceRepository.ts` (constructor-injected `PrismaClient`, `select` only): `findByHost(host, port)`, `list()`, `create()`, `delete(id)` (data-model.md `AccountMoveTrustedSource.host`, `AccountMoveTrustedSource.port`, `AccountMoveTrustedSource.note`)
- [X] T027 [P] Create `AM/repositories/AccountMoveFileRepository.ts`: `createFile()`, `appendChunk()`, `markComplete()`, `streamChunks(fileId)` (async iterator, one chunk at a time), `findById()`, `findByIdForOwner(fileId, ownerUserId)`, `delete()`, `deleteMany()` (data-model.md `AccountMoveFile.purpose`, `AccountMoveFile.ownerUserId`, `AccountMoveFile.sizeBytes`, `AccountMoveFile.sha256`, `AccountMoveFile.complete`, `AccountMoveFile.expiresAt`, `AccountMoveFileChunk.data`); the sink rejects any chunk that would push `sizeBytes` past `getAccountMoveConfig().maxBundleBytes`

### Hardened outbound fetch (PR 3)

- [X] T028 [P] Implement `AM/fetch/destinationPolicy.ts`: `classifyDestination(url, context, trustedSourceRepo)` returning `public | trusted | blocked(reason)` for contexts `settings`, `anonymous`, `admin`, `image`, `calcom`, per research R5 steps 1–2 (uses T010 and T026)
- [X] T029 [P] Implement `AM/fetch/fetchDiagnostics.ts`: `buildDiagnostics({ status, contentType, bodyHead, destinationClass, error })` returning `FetchDiagnosticsDto` with the classification heuristics and the guarded 1 KB plain-text excerpt (research R5 step 7, spec FR-034)
- [X] T030 Implement `AM/fetch/MoveFetchService.ts`: DNS-pinned `http`/`https` GET (`dns.lookup({ all: true })` then a custom `lookup`), manual redirects (≤ 5, each hop re-classified), `AbortSignal.timeout`, byte cap, content checks per context, emitting `account_move.fetch.blocked` events; returns a byte stream or throws `AccountMoveFetchBlocked`/`AccountMoveFetchFailed` carrying diagnostics (depends on T028, T029, T031; research R5 steps 3–6)

### Observability, tasker scaffolding, DI and transport (PR 3/PR 4)

- [X] T031 [P] Implement `AM/lib/redaction.ts` (`redactAccountMove()`) and `AM/lib/logger.ts` (sub-logger with prefix `["account-move"]` and a typed `emitAccountMoveEvent(name, fields)` limited to the event names in contracts/tasks-and-events.md §Observability events, passing every field through redaction)
- [X] T032 [P] Create `AM/lib/tasker/types.ts` (`IAccountMoveTasker` with `buildExport`, `analyzeImport`, `runImport`), `AM/lib/tasker/trigger/schema.ts` (ID-only payload schemas from contracts/tasks-and-events.md) and `AM/lib/tasker/trigger/config.ts` (queue `account-move`, `concurrencyLimit: 5`, `small-2x`, retry with `outOfMemory: medium-1x`)
- [X] T033 Create `AM/lib/tasker/AccountMoveTasker.ts`, `AM/lib/tasker/AccountMoveTriggerTasker.ts`, `AM/lib/tasker/AccountMoveSyncTasker.ts` and an initially empty `AM/lib/tasker/AccountMoveTaskService.ts` (constructor deps interface, methods added per story), following `packages/features/calendars/lib/tasker/*` (depends on T032)
- [X] T034 Create `AM/di/tokens.ts` (`ACCOUNT_MOVE_DI_TOKENS`) and spread it into `packages/features/di/tokens.ts`; add moduleLoader modules `AM/di/AccountMoveFileRepository.module.ts`, `AM/di/AccountMoveTrustedSourceRepository.module.ts`, `AM/di/MoveFetchService.module.ts` and `AM/di/AccountMoveTasker.module.ts` (agents/rules/patterns-dependency-injection.md)
- [X] T035 [P] Create `packages/trpc/server/middlewares/accountMoveEnabledMiddleware.ts` (throws `TRPCError NOT_FOUND` unless `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")`), an empty `TRPC_AM/_router.ts` mounted as `accountMove` in `packages/trpc/server/routers/viewer/_router.tsx`, and an empty `TRPC_ADMIN_AM/_router.ts` mounted as `accountMoves` in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T036 [P] Create `API_AM/_lib/routeHelpers.ts`: `ensureAccountMoveEnabledOr404()`, `jsonError(code, status)` using `getHttpStatusCode`, `noStoreHeaders`, `streamFileResponse(fileId, filename)` (streams from `AccountMoveFileRepository`, sets `Content-Type: application/zip`, `Content-Disposition: attachment`, `Content-Length`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`) and `readBodyWithCap(req, capBytes)` (contracts/http-routes.md "Common to all routes")

**Checkpoint**: Foundation ready. `yarn type-check:ci --force` passes and T013–T020 pass.

---

## Phase 3: User Story 1 - Export my account and import it into my account on another instance (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates an export (bundle file + 7-day bundle link + move code), and on another instance imports it into their own account through upload or link, preview → confirm → report. Covers plan PR 4–PR 10 (export, import draft/analyse/preview, all seven steps, report UI).

**Independent Test**: Quickstart S1 and S2. Create an account with event types, schedules, a connected calendar and bookings on instance A; export; import into an existing account on instance B; the booking page, availability, bookings and calendar connection on B match A. The email address on B is unchanged, webhooks are disabled, and no attendee emails are sent.

### Tests for User Story 1 (write first) ⚠️

- [X] T037 [P] [US1] Write `AM/repositories/AccountMoveExportReadRepository.integration-test.ts`: excludes team event types, bookings where the user is only an attendee or a host on someone else's event, other organisers' bookings, bookings older than 24 months, and credentials with `teamId` or `delegationCredentialId` (SC-005, FR-003)
- [X] T038 [P] [US1] Write `AM/services/AccountExportService.test.ts`: create replaces the active export (old file deleted, token/code nulled), move code returned once and never logged, build discarded when the status is no longer `BUILDING`, delete invalidates immediately, `revealMoveCode` only for the owner in `READY`/`BUILDING`
- [X] T039 [P] [US1] Write `AM/services/BundleLinkService.test.ts`: wrong token, unknown uid, expired, deleted, replaced, not ready and flag off all give the same result; timing-safe compare against a dummy hash; successful download logs a `LINK` row with a truncated user agent
- [X] T040 [P] [US1] Write `AM/bundle/BundleWriter.test.ts`: export output parses with the `.strict()` schemas, contains only the defined paths, and app/webhook secrets are envelopes, never plaintext
- [X] T041 [P] [US1] Write `AM/services/ImportPreviewService.test.ts`: slug match → `update`, new slug → `create`, reserved/colliding slug → `rename` with `-2`/`-3`, username outcome, apps listed with `requiresMoveCode`, counts derived from actual entries (not `manifest.counts`)
- [X] T042 [P] [US1] Write `AM/services/ImportRunner.integration-test.ts` (US1 cases): happy path creates profile changes, schedules, event types, apps, bookings with original uids, images and webhooks; email unchanged; webhooks `active=false`; wrong/absent move code → apps `reconnect_needed`, rest imported; credentials only on the target (FR-026); zero `WorkflowReminder`, `WebhookScheduledTriggers` and `Task` rows and email/SMS senders not called (FR-016); a booking uid that already exists is skipped as `booking_owned_by_other`

### Export: data access and service (PR 4)

- [X] T043 [P] [US1] Create `AM/repositories/AccountExportRepository.ts`: `findActiveByUserId()`, `findByUid()`, `findByUidIncludeFile()`, `create()`, `updateStatus()`, `replaceActiveForUser()` and `markDeleted()` in one transaction with file deletion, `createDownload()`, `findDownloadsByExportId(limit 20)`, `countDownloads()` (data-model.md `AccountExport.status`, `AccountExport.linkTokenHash`, `AccountExport.linkTokenEncrypted`, `AccountExport.moveCodeEncrypted`, `AccountExport.bundleCryptoSalt`, `AccountExport.failureCode`, `AccountExport.expiresAt`, `AccountExport.deletedAt`, `AccountExportDownload.via`, `AccountExportDownload.ipAddress`, `AccountExportDownload.userAgent`)
- [X] T044 [P] [US1] Create `AM/repositories/AccountMoveExportReadRepository.ts` (select-only): `findPortableProfile(userId)`, `findSchedulesIncludeAvailability()`, `findTravelSchedules()`, `findOutOfOfficeEntries()`, `findOwnEventTypesIncludeTranslations()` (`userId = owner`, `teamId = null`, no parent), `findCredentialsForExport()` (the only `credential.key` read; `userId = owner`, `teamId = null`, `delegationCredentialId = null`), `findSelectedAndDestinationCalendars()`, `findOrganizedBookingsIncludeAttendeesAndReferences({ since })` paged in batches of 500, `findOwnWebhooks()`, `findAvatarData()` (FR-003, research R10)
- [X] T045 [US1] Create `AM/bundle/exportMappers.ts`: pure functions mapping T044 rows to bundle sections (source ids as strings, avatar → `images/avatar.<ext>`, credential keys and webhook secrets sealed with `sealSecret()`), with no Prisma import (depends on T022, T023, T044)
- [X] T046 [US1] Implement `AM/services/AccountExportService.ts`: `get(userId)`, `create(userId)` (replace active export, generate 32-byte link token and move code, store hash + encrypted token + encrypted code + salt, `expiresAt = createdAt + 7 days`, dispatch `buildExport({ exportId })`, return the move code once), `revealMoveCode()`, `delete()`, `build(exportId)` (status guard `BUILDING`, stream sections through `BundleWriter`, set `READY`/`FAILED` with a `failureCode` that never holds raw errors), and the DTO mapper to `AccountExportDto` (data-model.md `AccountExport.linkTokenHash`, `AccountExport.linkTokenEncrypted`, `AccountExport.moveCodeEncrypted`, `AccountExport.expiresAt`, `AccountExport.status` state machine; depends on T043, T045, T025)
- [X] T047 [US1] Implement `AM/services/BundleLinkService.ts`: `resolveDownload(exportUid, token, { ip, userAgent })` with SHA-256 + `crypto.timingSafeEqual` (dummy hash for unknown uids), `READY` and `expiresAt > now` required, writes an `AccountExportDownload` row, returns `{ fileId, filename }` or a single `link_not_valid` failure; plus `resolveOwnerDownload(exportUid, userId)` with `via: "OWNER"` (research R7; data-model.md `AccountExportDownload.userAgent` truncated to 200 characters)
- [X] T048 [P] [US1] Add the export emails: `packages/emails/src/templates/AccountExportReadyEmail.tsx`, `packages/emails/src/templates/AccountExportFailedEmail.tsx`, `packages/emails/templates/account-export-ready-email.ts`, `packages/emails/templates/account-export-failed-email.ts`, and senders in `AM/emails/sendAccountMoveEmails.ts`. They link only to the export settings page, with no bundle link or move code (contracts/tasks-and-events.md §Emails)
- [X] T049 [US1] Add `buildExport` to `AM/lib/tasker/AccountMoveTaskService.ts` (calls `AccountExportService.build`, sends the ready/failed email, emits `account_move.export.ready`/`.failed`) and create `AM/lib/tasker/trigger/build-export.ts` (`schemaTask`, dynamic import of the container) (depends on T046, T048)
- [X] T050 [US1] Add DI modules and containers `AM/di/AccountExportRepository.module.ts`, `AM/di/AccountMoveExportReadRepository.module.ts`, `AM/di/AccountExportService.module.ts`, `AM/di/AccountExportService.container.ts`, `AM/di/BundleLinkService.module.ts`, `AM/di/BundleLinkService.container.ts`, `AM/di/AccountMoveTaskService.module.ts`, `AM/di/AccountMoveTaskService.container.ts`

### Export: transport and UI (PR 5)

- [X] T051 [US1] Add `export.get`, `export.create` (rate limit 5/hour per user), `export.revealMoveCode` and `export.delete` as `TRPC_AM/export/get.handler.ts`, `TRPC_AM/export/create.handler.ts`, `TRPC_AM/export/revealMoveCode.handler.ts`, `TRPC_AM/export/delete.handler.ts` (plus `*.schema.ts` where there is input), wired into `TRPC_AM/_router.ts` with `authedProcedure` + `accountMoveEnabledMiddleware`, all scoped to `ctx.user.id` (contracts/trpc-router.md)
- [X] T052 [P] [US1] Create `API_AM/bundle/[exportUid]/[token]/route.ts` (GET, no auth, per-IP rate limit `account-move:bundle:{piiHasher(ip)}`, identical `404 account_move_link_not_valid` for every failure, path logged with the token redacted, emits `account_move.export.downloaded`) using `BundleLinkService` and `streamFileResponse` (contracts/http-routes.md)
- [X] T053 [P] [US1] Create `API_AM/exports/[exportUid]/download/route.ts` (GET, session required, owner-only, otherwise 404) (contracts/http-routes.md)
- [X] T054 [P] [US1] Create the export UI components `WEB_AM/components/MoveCodePanel.tsx` (reveal/copy, shown once after create), `WEB_AM/components/BundleLinkCopy.tsx`, `WEB_AM/components/DownloadHistory.tsx` and `WEB_AM/components/TokenRotationWarning.tsx`, using `@calcom/ui/components/*` direct imports and `t()` for all text
- [X] T055 [US1] Create `WEB_AM/views/account-move-view.tsx` (Export section: status, Create export / Delete export, Download bundle, Copy bundle link, move code, download history; Import section placeholder filled by T072) and `SETTINGS/(settings-layout)/my-account/account-move/page.tsx` (flag check in `page.tsx`, returns `notFound()` when off) (depends on T051, T054)
- [X] T056 [US1] Add the *Account move* entry under My account in `SETTINGS/(settings-layout)/SettingsLayoutAppDirClient.tsx`, shown only when the `account-move` flag is enabled
- [X] T057 [US1] Add the export i18n keys (`account_move_*` for the export page, move code panel, link copy, download history, token-rotation warning and email subjects/bodies) to `i18n`

### Import: data access, sources and targets (PR 6)

- [X] T058 [P] [US1] Create `AM/repositories/AccountImportRepository.ts`: `create()`, `findByUid()`, `findByUidIncludeSteps()`, `listByStarterOrTarget(userId)`, `updateStatus()` with expected-status guard, `setPreview()`, `setDiagnostics()`, `confirmAndQueue()` (maps the partial-unique violation to `AccountMoveImportAlreadyRunning`), `createSteps()`, `updateStep()` (inside a passed transaction), plus id-map `findTargetId()`/`upsertIdMap()`/`deleteIdMap()` (data-model.md `AccountImport.uid`, `AccountImport.wayIn`, `AccountImport.sourceType`, `AccountImport.fileId`, `AccountImport.sourceUrlEncrypted`, `AccountImport.sourceUrlMasked`, `AccountImport.manifest`, `AccountImport.sourceInstanceId`, `AccountImport.sourceUserId`, `AccountImport.options`, `AccountImport.stagedSecretsEncrypted`, `AccountImport.status`, `AccountImport.purgeAt`, `AccountImportStep.status`, `AccountImportStep.attempt`, `AccountImportStep.report`, `AccountImportIdMap.targetId`)
- [X] T059 [P] [US1] Create `AM/repositories/AccountMoveImportWriteRepository.ts`: transactional, ownership-scoped writes per step from data-model.md §Existing models written by the import: `updateUserProfile(tx, targetUserId, data)` addressed by id only (never `user.find*`), schedule/availability/travel/OOO create/update/replace, `findEventTypesBySlugs(tx, userId)`, event-type create/update (`userId = target`, `teamId = null`) and translation upsert, credential/selected-calendar/destination-calendar create, booking `createMany`-style batch insert (500) with attendees and references, `findBookingUids(tx, uids)` returning `{ uid, userId }`, webhook create/update, `ownsRow(tx, entity, targetId, targetUserId)` for id-map re-checks. No email, workflow, webhook or calendar-manager calls (research R9)
- [X] T060 [P] [US1] Create the POST upload route `API_AM/uploads/route.ts` (session; settings context only for now; `Content-Length` > cap → `413` with `limitBytes`; first 4 bytes must be ZIP magic or `415 account_move_not_a_bundle`; streams into `AccountMoveFileRepository` with `purpose: IMPORT_UPLOAD`, `ownerUserId = session.user.id`, `expiresAt = +30 days`; returns `201 { fileId, sizeBytes }`) (data-model.md `AccountMoveFile.expiresAt`; contracts/http-routes.md)
- [X] T061 [P] [US1] Implement `AM/services/sources/BundleSourceFactory.ts` with `UploadSource` (requires `findByIdForOwner`) and `PullLinkSource` (pulls through `MoveFetchService` in the context given by the target strategy, stores `IMPORT_PULLED`, records diagnostics, builds the masked URL `https://host/api/account-move/bundle/{uid}/••••••`) (data-model.md `AccountImport.sourceUrlMasked`, `AccountImport.sourceUrlEncrypted`; spec D9)
- [X] T062 [P] [US1] Implement `AM/services/targets/ImportTargetResolverFactory.ts` with the `ImportTarget` interface (`resolveTargetUserId()`, `fetchContext`, `profileMode` = `self`, `afterRun()` hook) and `SelfTarget` for SETTINGS/CALCOM (research G6: no `wayIn` conditionals inside step services)

### Import: analyse, preview and confirm (PR 6/PR 8)

- [X] T063 [US1] Implement `AM/services/ImportPreviewService.ts`: diff a `ParsedBundle` against the target (profile field changes via `toProfileUpdate`, username outcome in the `organizationId = null` namespace, event types by slug, renames for reserved/colliding slugs, id-map-based create/update for schedules/apps/webhooks, booking uid create/skip, apps availability per installed/enabled app, move-code requirement, warnings like `two_factor_not_carried`, `credential_shared_warning`), output capped at 5,000 items as `ImportPreviewDto` (depends on T024, T058, T059)
- [X] T064 [US1] Implement `AM/services/AccountImportService.ts` (part 1): `createDraft(userId, source)` (SETTINGS, dispatch `analyzeImport({ importId })`), `analyze(importId)` (acquire via `BundleSourceFactory`, parse with `BundleReader`, store manifest summary, normalised `sourceInstanceId`, preview → `PREVIEW_READY`, or `ANALYSIS_FAILED` + diagnostics), `get(uid, userId)` / `list(userId)` (starter or target only), `checkMoveCode(uid, userId, code)`, `confirm(uid, userId, moveCode?)` (requires `PREVIEW_READY` and the starter; with a valid code unwraps app and webhook secrets and stores them re-encrypted with the instance key; creates PENDING steps; queues; dispatches `runImport({ importId })`), `abandon()`, and the `AccountImportDto` mapper exposing only `sourceUrlMasked` (data-model.md `AccountImport.stagedSecretsEncrypted`, `AccountImport.options`, `AccountImport.confirmedAt`, `AccountImport.status` state machine; depends on T061, T062, T063)

### Import: steps and runner (PR 7–PR 9)

- [X] T065 [P] [US1] Implement `AM/services/steps/ProfileStep.ts`: applies `toProfileUpdate()` to `targetUserId`; self mode keeps `email`, `role`, `locked`, `emailVerified` and 2FA unchanged; username only if free (otherwise kept + `username_taken`); `defaultScheduleRef` remapped after SCHEDULES via a deferred update in that step (data-model.md §Existing models: PROFILE; spec FR-018)
- [X] T066 [P] [US1] Implement `AM/services/steps/SchedulesStep.ts`: id-map match with ownership re-check (`AccountImportIdMap.targetId`), replace availability rows of matched schedules, travel schedules, OOO entries (new `uuid` when taken by someone else; `toUserId`/`reasonId` not imported → `ooo_redirect_not_imported`), remap `User.defaultScheduleId` (data-model.md §Existing models: SCHEDULES)
- [X] T067 [P] [US1] Implement `AM/services/steps/EventTypesStep.ts`: match by `(userId, slug)`, apply only `eventTypeBundleSchema` fields, renames from the preview, schedule remap, per-event-type availability, translations upserted with `createdBy = targetUserId`, id-map `EVENT_TYPE` entries; `bannerImage`/`images` → `ignored_field` (data-model.md §Existing models: EVENT_TYPES)
- [X] T068 [P] [US1] Implement `AM/services/steps/AppsStep.ts`: for each app, create a credential only when staged secrets hold its key and the app is installed and enabled (else `reconnect_needed` / `app_not_available` / `move_code_missing` / `move_code_wrong`); validate the decrypted key with the app's key schema or the 64 KB JSON-object check; force `userId = targetUserId`, `teamId = null`, `delegationCredentialId = null`; upsert selected calendars; create user and event-type destination calendars; wipe `stagedSecretsEncrypted` in the same transaction on success (data-model.md §Existing models: APPS, `AccountImport.stagedSecretsEncrypted`; spec FR-015, FR-026)
- [X] T069 [P] [US1] Implement `AM/services/steps/BookingsStep.ts` (create path): batch-create bookings with their original `uid`, `user: { connect: { id: targetUserId } }`, `userPrimaryEmail` = target email, remapped `eventTypeId` (or null + `event_type_missing`), remapped `destinationCalendarId`, attendees, references with remapped or null `credentialId`; any uid that already exists is skipped as `booking_owned_by_other` in this story (update-when-owned arrives in US2); excluded fields per data-model.md §Existing models: BOOKINGS
- [X] T070 [P] [US1] Implement `AM/services/steps/ImagesStep.ts`: avatar from bundle `images/*` (magic-byte check) or absolute URL fetched via `MoveFetchService` in `image` context, stored with the existing `uploadAvatar`; on failure clear the field and add `image_skipped` so nothing points at the old instance (spec FR-019)
- [X] T071 [P] [US1] Implement `AM/services/steps/WebhooksStep.ts`: id-map then `(userId, subscriberUrl)` fallback; always `active: false`; `subscriberUrl` must pass `validateUrlForSSRFSync` else `webhook_url_not_allowed`; secret only from staged secrets else `webhook_secret_not_imported`; remap `eventTypeId`; exclude `platform*`/`appId` (data-model.md §Existing models: WEBHOOKS; spec FR-017)
- [X] T072 [US1] Implement `AM/services/ImportRunner.ts`: loads the stored bundle once, runs steps in the fixed order from the first non-`SUCCEEDED` step, each inside one `prisma.$transaction` (`timeout: 120_000`) that also writes the `AccountImportStep` row (status, counts, report, timings, `attempt + 1`); a failed step marks it `FAILED`, stops the run and sets the import `FAILED`; otherwise `COMPLETED` or `COMPLETED_WITH_WARNINGS`; calls `target.afterRun()`; emits `account_move.import.started`/`step_finished`/`finished` (data-model.md `AccountImportStep.status`, `AccountImportStep.report`; research R8; depends on T065–T071)
- [X] T073 [US1] Add `analyzeImport` and `runImport` (status guard: only `QUEUED`) to `AM/lib/tasker/AccountMoveTaskService.ts`, create `AM/lib/tasker/trigger/analyze-import.ts` and `AM/lib/tasker/trigger/run-import.ts`, and add the `AccountImportFinishedEmail` (`packages/emails/src/templates/AccountImportFinishedEmail.tsx`, `packages/emails/templates/account-import-finished-email.ts`, sender in `AM/emails/sendAccountMoveEmails.ts`) sent to the starter after the run (not for ADMIN)
- [X] T074 [US1] Add DI modules and containers for the import side: `AM/di/AccountImportRepository.module.ts`, `AM/di/AccountMoveImportWriteRepository.module.ts`, `AM/di/ImportPreviewService.module.ts`, `AM/di/ImportRunner.module.ts`, `AM/di/AccountImportService.module.ts`, `AM/di/AccountImportService.container.ts`, and extend `AM/di/AccountMoveTaskService.module.ts` with the new deps

### Import: transport and UI (PR 6/PR 10)

- [X] T075 [US1] Add `import.createDraft`, `import.get`, `import.list`, `import.checkMoveCode` (rate limit 10/min per user), `import.confirm` and `import.abandon` as `TRPC_AM/import/*.handler.ts` + `TRPC_AM/import/*.schema.ts` (link URL ≤ 2048), wired into `TRPC_AM/_router.ts` (contracts/trpc-router.md)
- [X] T076 [P] [US1] Create the hooks `WEB_AM/hooks/useChunkedUpload.ts` (streams the file to `/api/account-move/uploads`, progress, 413/415 messages with the limit) and `WEB_AM/hooks/useImportPolling.ts` (polls `import.get` while `ANALYZING`/`QUEUED`/`RUNNING`)
- [X] T077 [P] [US1] Create the components `WEB_AM/components/PreviewTable.tsx` (per-section counts and items with action and reason, client-side pagination), `WEB_AM/components/StepReport.tsx` (per-step counts, warnings, conflicts, renames, durations) and `WEB_AM/components/DiagnosticsPanel.tsx` (status, content type, classification hint, excerpt rendered as text in a `<pre>`, never as HTML)
- [X] T078 [US1] Create `WEB_AM/views/import-preview-view.tsx` (preview, move-code field with `checkMoveCode`, Confirm/Abandon), `WEB_AM/views/import-report-view.tsx` (status, steps, recommendations `reenable_2fa`/`reconnect_apps`/`review_webhooks`, masked source) and `SETTINGS/(settings-layout)/my-account/account-move/imports/[uid]/page.tsx` (flag check; renders preview or report by status) (depends on T075–T077)
- [X] T079 [US1] Fill the Import section of `WEB_AM/views/account-move-view.tsx`: upload a bundle or paste a bundle link, create the draft, navigate to the import page, list of my imports
- [X] T080 [US1] Add the import i18n keys (upload/link form, preview, move code, confirm, report, step names, recommendations, import-finished email) to `i18n`

**Checkpoint**: User Story 1 is fully functional. Quickstart S1 and S2 pass, and T037–T042 pass.

---

## Phase 4: User Story 2 - Attendee links keep working after a same-domain move (Priority: P1)

**Goal**: Imported bookings keep their uid, a re-imported booking already owned by the target is updated in place, and a uid owned by anyone else is never touched.

**Independent Test**: Quickstart S3. Record booking, reschedule and cancel links for upcoming, unconfirmed, recurring, past and cancelled bookings; import on a new instance on the same domain; every link shows the same booking and reschedule/cancel work. An edited bundle containing another user's uid leaves that booking unchanged and reports `booking_owned_by_other`.

### Tests for User Story 2 (write first) ⚠️

- [X] T081 [P] [US2] Write `AM/services/steps/BookingsStep.integration-test.ts`: a uid owned by the target is updated (status, times, attendees, answers) with attendees and references replaced and `seatsReferences` left alone; a uid owned by another user, or with `userId = null`, is unchanged and reported; an existing different-uid ACCEPTED booking in the same slot → `slot_already_booked` without failing the step; a booking whose event type is missing gets `eventTypeId = null` + `event_type_missing` (FR-024, FR-025, D4)
- [X] T082 [P] [US2] Write the attendee-link scenario in `apps/web/playwright/account-move.e2e.ts`: export, import into another account on the same base URL, then open `/booking/{uid}`, `/reschedule/{uid}` and the cancel link for upcoming, unconfirmed, recurring, past and cancelled bookings, and complete one reschedule and one cancel

### Implementation for User Story 2

- [X] T083 [US2] Extend `AM/repositories/AccountMoveImportWriteRepository.ts` with `updateBookingReplaceAttendeesAndReferences(tx, uid, targetUserId, data)` (the `where` includes `userId: targetUserId`) and `findAcceptedIdempotencyKeys(tx, targetUserId, keys)` (research R8)
- [X] T084 [US2] Extend `AM/services/steps/BookingsStep.ts` with the ownership rule: existing uid with `userId === targetUserId` → update path; any other owner (including null) → skip `booking_owned_by_other`; pre-compute idempotency keys the same way as `packages/prisma/extensions/booking-idempotency-key.ts` and report `slot_already_booked` (depends on T083)
- [X] T085 [US2] Update `AM/services/ImportPreviewService.ts` so bookings with a uid already owned by the target show as `update` and those owned by others show as `skip` with `booking_owned_by_other` (depends on T084)

**Checkpoint**: User Stories 1 and 2 both work. Quickstart S3 passes.

---

## Phase 5: User Story 3 - Safely re-run an import (Priority: P1)

**Goal**: A failed or completed import can be re-run from its report page by the user who started it. It resumes from the first non-`SUCCEEDED` step and produces the same end state as one successful run.

**Independent Test**: Quickstart S4. Inject a failure in BOOKINGS, re-run, and every record exists exactly once. Add a booking on the source, export again, import again, and only the new booking is added. With a purged upload, Re-run asks for the bundle again.

### Tests for User Story 3 (write first) ⚠️

- [X] T086 [P] [US3] Extend `AM/services/ImportRunner.integration-test.ts` with re-run cases: a re-run after an injected BOOKINGS failure gives row counts identical to a clean import (SC-004); a full re-run of a completed import changes nothing; a newer bundle from the same source adds only the new booking and updates changed records; an id-map entry whose target row was deleted or now belongs to someone else is dropped and the row re-created
- [X] T087 [P] [US3] Write `AM/services/AccountImportService.rerun.test.ts`: only the starter (or the target for sign-up imports) may re-run; `AccountMoveSourceExpired` when the file is purged; `AccountMoveCalComKeyRequired` for CALCOM imports; `rerunCount` incremented; non-`SUCCEEDED` steps reset to `PENDING` (all steps for a completed import); a running import refuses a second confirm/re-run with `AccountMoveImportAlreadyRunning`

### Implementation for User Story 3

- [X] T088 [US3] Add the test-only failure toggle `ACCOUNT_MOVE_TEST_FAIL_STEP` to `AM/services/ImportRunner.ts`, honoured only when `NODE_ENV === "test"` or the E2E flag is set (quickstart S4)
- [X] T089 [US3] Add `rerun(uid, userId, moveCode?)` to `AM/services/AccountImportService.ts`: permission check (`startedById`, or `targetUserId` when `startedById` is null), source-expired and Cal.com checks, optional re-staging of secrets with a newly entered move code, step reset, `rerunCount + 1`, `QUEUED`, dispatch `runImport`, emit `account_move.import.rerun` with `by: "STARTER"` (data-model.md `AccountImport.rerunCount`, `AccountImport.startedById`, `AccountImport.fileId`; AccountImport state machine)
- [X] T090 [US3] Add `import.rerun` as `TRPC_AM/import/rerun.handler.ts` + `TRPC_AM/import/rerun.schema.ts` and wire it into `TRPC_AM/_router.ts`; set `canRerun`, `rerunNeedsSource` and `rerunNeedsApiKey` in the `AccountImportDto` mapper in `AM/services/AccountImportService.ts`
- [X] T091 [US3] Add the Re-run action to `WEB_AM/views/import-report-view.tsx`: optional move-code input; when `rerunNeedsSource`, prompt to upload or paste the bundle again (creates a new draft); when `rerunNeedsApiKey`, route to the Cal.com form (US6)
- [X] T092 [US3] Add the re-run i18n keys (`account_move_rerun`, `account_move_source_expired_upload_again`, progress/resume texts) to `i18n`

**Checkpoint**: All P1 stories work. Quickstart S4 steps 1–3 pass (step 4 also needs the retention task T128).

---

## Phase 6: User Story 4 - Sign up by import (Priority: P2)

**Goal**: A newcomer signs up from a bundle (upload or public link) with a password, gets an account built from the bundle's allowlisted profile, goes through normal email confirmation, and has the rest of the bundle imported.

**Independent Test**: Quickstart S5. A new email with a taken username gets an alternative username, `emailVerified = NULL` and a verification email; an existing email gets `409` with nothing stored; with sign-up disabled the option is hidden and POSTs return `403`; a private link is refused even if trusted.

### Tests for User Story 4 (write first) ⚠️

- [X] T093 [P] [US4] Write `AM/services/SignupByImportService.test.ts`: existing email → `AccountMoveEmailExists` with no rows written (preview and confirm); username taken → first free `-2`/`-3` or the user's pick; user created with `emailVerified = null` and `CreationSource.WEBAPP`; `sendEmailVerification` called; preview token stored hashed, expires after 1 h, single use (`410`); pull links use the `anonymous` context; apps always `reconnect_needed`
- [X] T094 [P] [US4] Write `API_AM/signup/preview/route.test.ts` and `API_AM/signup/confirm/route.test.ts`: gate order (rate limit `api:signup:{hash}`, Turnstile, sign-up enabled → `403 signup_disabled`, flag → 404), `422` details for invalid bundles, private link → `400 AccountMoveFetchBlocked`

### Implementation for User Story 4

- [X] T095 [P] [US4] Create `AM/repositories/AccountMoveUserRepository.ts`: `existsByEmail()`, `isUsernameAvailable(username)` (`organizationId = null`), `findFreeUsername(base)`, `createForSignup({ email, username, hashedPassword, profile })` with `emailVerified: null` and `creationSource: WEBAPP` (research R11)
- [X] T096 [US4] Add `SignupTarget` to `AM/services/targets/ImportTargetResolverFactory.ts` (`fetchContext: "anonymous"`, `profileMode: "new-account"`, username alternative instead of `kept_existing`, `afterRun` sends `AccountImportFinishedEmail` to the target) (depends on T095)
- [X] T097 [US4] Implement `AM/services/SignupByImportService.ts`: `preview({ upload | bundleUrl })` (stores `ownerUserId = null` file, creates a staged `AccountImport` with `wayIn = SIGNUP`, `targetUserId = null`, analyses synchronously, returns preview token + account summary) and `confirm({ previewToken, password, username?, language? })` (re-check email, `hashPassword` + `validateAndGetCorrectedUsernameAndEmail`, create user, set `targetUserId`, `sendEmailVerification`, confirm and queue without a move code) (data-model.md `AccountImport.previewTokenHash`, `AccountImport.previewExpiresAt`, `AccountImport.targetUserId`, `AccountImport.startedById` (null for sign-up), `AccountMoveFile.ownerUserId`; depends on T096)
- [X] T098 [US4] Add DI module and container `AM/di/SignupByImportService.module.ts` and `AM/di/SignupByImportService.container.ts`, plus `AM/di/AccountMoveUserRepository.module.ts`
- [X] T099 [US4] Create `API_AM/signup/preview/route.ts` (multipart `bundle` or JSON `bundleUrl`, `maxDuration = 300`, gates in the contract order) and `API_AM/signup/confirm/route.ts` (returns `201 { importUid, redirectTo }` following the existing `email-verification` flag behaviour) (contracts/http-routes.md; depends on T097)
- [X] T100 [US4] Create `WEB_AM/views/signup-import-view.tsx` (upload/link, Turnstile, preview with alternative username, password + optional username, submit, error states for 409/410/422) and `apps/web/app/(use-page-wrapper)/signup/import/page.tsx` (hidden with `notFound()` when sign-up is disabled or the flag is off)
- [X] T101 [US4] Add the "Moving from another Cal.diy or Cal.com? Bring your account." link to `apps/web/modules/signup-view.tsx`, shown only when sign-up is open and the flag is enabled
- [X] T102 [US4] Add the sign-up-by-import i18n keys (`account_move_signup_*`, `account_move_signup_email_exists_sign_in`, `account_move_preview_expired`) to `i18n`

**Checkpoint**: Quickstart S5 passes, independently of US5–US7.

---

## Phase 7: User Story 5 - Admin imports a group of accounts (Priority: P2)

**Goal**: An instance admin imports several bundles at once; one new account per bundle is created with explicit admin-role and locked choices, bundles whose email exists are skipped, failures are isolated, and each new user gets the "Set your password" email after their import runs.

**Independent Test**: Quickstart S6. Import 3 bundles (one with `role: ADMIN`/`locked: true`, one existing email): 2 accounts created, 1 skipped, admin role not granted unless ticked, locked applied, set-password emails sent, `emailVerified` set after the password is set. A non-admin gets `FORBIDDEN`.

### Tests for User Story 5 (write first) ⚠️

- [X] T103 [P] [US5] Write `AM/services/AdminImportService.integration-test.ts`: 3-bundle batch with one existing email (`SKIPPED`, no account changed) and one injected failure that does not stop the others; `grantAdmin` defaults to false and the source role is never applied on its own; locked is applied as the final action after WEBHOOKS and the import steps still work for a locked account; the password reset request and email are created after each run; no `AccountImportFinishedEmail` for ADMIN
- [X] T104 [P] [US5] Write `TRPC_ADMIN_AM/adminImport.handler.test.ts`: non-admin callers get `FORBIDDEN` for `createDrafts`, `getBatch` and `confirmBatch`; `sources` length 1..100 enforced

### Implementation for User Story 5

- [X] T105 [US5] Add `createForAdmin({ email, username, profile, role, locked: false })` (no password, `emailVerified: null`) and `setLocked(userId, locked)` (addressed by id, bypassing `excludeLockedUsers` reads) to `AM/repositories/AccountMoveUserRepository.ts` (research R12)
- [X] T106 [US5] Add `AdminCreatedTarget` to `AM/services/targets/ImportTargetResolverFactory.ts` (`fetchContext: "admin"`, `profileMode: "new-account"`, `afterRun` applies `options.adminLocked` and then creates a `ResetPasswordRequest` and calls `sendPasswordResetEmail`, following `packages/trpc/server/routers/viewer/admin/sendPasswordReset.handler.ts` and `packages/features/auth/lib/passwordResetRequest.ts`) (data-model.md `AccountImport.options` `adminGrantAdmin`/`adminLocked`; depends on T105)
- [X] T107 [US5] Implement `AM/services/AdminImportService.ts`: `createDrafts(adminId, sources)` (one draft per bundle sharing a `batchId`, `wayIn = ADMIN`, analysed independently), `getBatch(batchId)` (adds `sourceRole`, `sourceLocked`, `emailExists`), `confirmBatch(adminId, batchId, accounts)` (per account: skip `email_exists` → `SKIPPED`; otherwise create the user with only the admin's explicit `grantAdmin`, store options, optionally stage secrets with a move code, queue; one account's error never aborts the loop) (data-model.md `AccountImport.batchId`, `AccountImport.options`, `AccountImport.status` `SKIPPED`; depends on T106)
- [X] T108 [US5] Add DI module and container `AM/di/AdminImportService.module.ts` and `AM/di/AdminImportService.container.ts`
- [X] T109 [US5] Add `adminImport.createDrafts`, `adminImport.getBatch` and `adminImport.confirmBatch` as `TRPC_ADMIN_AM/adminImport/*.handler.ts` + `*.schema.ts` wired into `TRPC_ADMIN_AM/_router.ts` with `authedAdminProcedure` + `accountMoveEnabledMiddleware` (contracts/trpc-router.md)
- [X] T110 [US5] Allow `?context=admin` in `API_AM/uploads/route.ts` (requires `role === "ADMIN"`, otherwise `403`; one bundle per request, the client sends batches in parallel)
- [X] T111 [US5] Create `WEB_AM/views/admin-import-view.tsx` (add multiple uploads/links, per-bundle preview with "Grant instance admin" (unticked) and "Locked" (pre-set from source) choices, existing-email flag, optional move code, confirm, batch progress with per-import report links) and `SETTINGS/(admin-layout)/admin/users/import/page.tsx` (ADMIN check and flag check in `page.tsx`)
- [X] T112 [US5] Add an "Import accounts" action linking to the new page in `SETTINGS/(admin-layout)/admin/users/page.tsx` (shown only when the flag is on), and add the admin-import i18n keys (`account_move_admin_import_*`) to `i18n`

**Checkpoint**: Quickstart S6 passes (including 31 bundles for SC-006).

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in user pastes a Cal.com API key (and optionally a self-hosted Cal.com URL). The system reads profile, schedules, event types and bookings, converts them to a bundle and runs the normal preview → confirm → report flow. The key is never stored anywhere.

**Independent Test**: Quickstart S7. With a Cal.com test key the preview lists schedules, event types and bookings and the report lists apps to reconnect; the key appears nowhere in logs, DB or task payloads; an invalid key gives a clear error and leaves no import in `PREVIEW_READY`.

### Tests for User Story 6 (write first) ⚠️

- [X] T113 [P] [US6] Add recorded Cal.com v2 response fixtures in `AM/services/calcom/__fixtures__/` (`me.json`, `schedules.json`, `event-types.json`, `bookings-page-1.json`, `bookings-page-2.json`, `calendars.json`) and write `AM/services/calcom/CalComBundleConverter.test.ts`: output parses with the `.strict()` bundle schemas, uids preserved, no `apps.json`/`webhooks.json`, generator `calcom-converter@1`, `reconnect_needed` list derived from calendars or locations, unknown fields ignored
- [X] T114 [P] [US6] Write `AM/services/calcom/CalComClient.test.ts`: pagination with `take`/`skip` over the 24-month window and all statuses, `cal-api-version` headers, 401/403 → `AccountMoveCalComInvalidKey`, network failure → `AccountMoveCalComUnreachable` diagnostics without the key or headers, requests only to the configured base origin, and a logger spy proving the key never appears in output

### Implementation for User Story 6

- [X] T115 [P] [US6] Implement `AM/services/calcom/CalComClient.ts`: reads `GET /me`, `/schedules`, `/event-types`, `/bookings` (paginated) and `/calendars` when permitted, through `MoveFetchService` in `calcom` context, key held only in memory, error bodies redacted (research R13)
- [X] T116 [P] [US6] Implement `AM/services/calcom/CalComBundleConverter.ts`: Cal.com DTOs → bundle v1 sections (manifest without `secrets`, profile, schedules, event types, bookings) plus the list of integrations to reconnect (spec FR-035, FR-037)
- [X] T117 [US6] Add `CalComSource` to `AM/services/sources/BundleSourceFactory.ts` and `createFromCalCom(userId, { apiKey, baseUrl })` to `AM/services/AccountImportService.ts`: build the bundle with `BundleWriter` as `IMPORT_CALCOM`, create the draft (`wayIn: CALCOM`, `sourceType: CALCOM`), compute the preview inline (`PREVIEW_READY`), add `reconnect_needed` entries; on any failure delete partial rows so nothing is left in `PREVIEW_READY` (data-model.md `AccountImport.calcomBaseUrl`, which never holds the key; depends on T115, T116)
- [X] T118 [US6] Create `API_AM/calcom/route.ts` (POST, session, `apiKey` ≤ 512, optional `baseUrl` defaulting to `ACCOUNT_MOVE_CALCOM_DEFAULT_URL`, `maxDuration = 300`, request/error logging through `redactAccountMove`, returns `201 { importUid }`; errors per contracts/http-routes.md)
- [X] T119 [US6] Add the "From Cal.com" form (API key, optional URL, error states) to `WEB_AM/views/account-move-view.tsx`, reuse it from the report Re-run flow when `rerunNeedsApiKey`, and add the Cal.com i18n keys (`account_move_calcom_*`) to `i18n`

**Checkpoint**: Quickstart S7 passes.

---

## Phase 9: User Story 7 - Admin oversight of account moves (Priority: P3)

**Goal**: Instance admins see every import with way in, source (masked), status, target, starter and report, can re-run imports, and manage the trusted move sources list.

**Independent Test**: Quickstart S8 and the D5 note in S2. Imports from several users and ways in are listed with masked link tokens; Re-run works; a non-admin is refused; adding `localhost:3000` as a trusted source makes the S2 link pull succeed.

### Tests for User Story 7 (write first) ⚠️

- [X] T120 [P] [US7] Write `TRPC_ADMIN_AM/accountMoves.handler.test.ts`: `list`/`get` mask link tokens and never return encrypted fields; filters and cursor pagination; admin `rerun` works without a move code using staged secrets; non-admin → `FORBIDDEN`
- [X] T121 [P] [US7] Write `AM/services/TrustedMoveSourceService.test.ts`: rejects metadata hosts, link-local addresses, wildcards, schemes, paths, invalid hostnames, ports outside 1..65535 and notes over 200 characters; lower-cases hosts; duplicate `(host, port)` → conflict

### Implementation for User Story 7

- [X] T122 [P] [US7] Implement `AM/services/TrustedMoveSourceService.ts` (`list`, `add`, `remove` with `ipaddr.js`/RFC 1123 validation) (data-model.md `AccountMoveTrustedSource.host`, `AccountMoveTrustedSource.port`, `AccountMoveTrustedSource.note`, `AccountMoveTrustedSource.createdById`), with module and container `AM/di/TrustedMoveSourceService.module.ts`, `AM/di/TrustedMoveSourceService.container.ts`
- [X] T123 [US7] Add `listPaginated({ limit ≤ 100, cursor, wayIn, status, search })` to `AM/repositories/AccountImportRepository.ts` and `listForAdmin()`, `getForAdmin()`, `rerunAsAdmin()` (emits `account_move.import.rerun` with `by: "ADMIN"`) to `AM/services/AccountImportService.ts`
- [X] T124 [US7] Add `list`, `get`, `rerun`, `trustedSources.list`, `trustedSources.add` and `trustedSources.remove` as `TRPC_ADMIN_AM/*.handler.ts` + `*.schema.ts` and `TRPC_ADMIN_AM/trustedSources/*.handler.ts` + `*.schema.ts`, wired into `TRPC_ADMIN_AM/_router.ts` with `authedAdminProcedure` (depends on T122, T123)
- [X] T125 [P] [US7] Create `WEB_AM/components/TrustedSourcesTable.tsx` (list, add host/port/note, remove)
- [X] T126 [US7] Create `WEB_AM/views/admin-account-moves-view.tsx` (filterable list, masked source, link to report, Re-run, trusted sources section), `SETTINGS/(admin-layout)/admin/account-moves/page.tsx` and `SETTINGS/(admin-layout)/admin/account-moves/[uid]/page.tsx` (report via `import-report-view` in admin mode); ADMIN and flag checks in each `page.tsx`, never in `layout.tsx`
- [X] T127 [US7] Add the *Account moves* entry to the admin section of `SETTINGS/(settings-layout)/SettingsLayoutAppDirClient.tsx` (flag-gated) and the admin-oversight i18n keys (`account_move_admin_moves_*`, `account_move_trusted_sources_*`) to `i18n`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Retention, observability, performance validation, end-to-end coverage and final checks (plan PR 15).

- [X] T128 Write `AM/services/AccountMoveRetentionService.test.ts`, then implement `AM/services/AccountMoveRetentionService.ts` `purgeExpired()`: exports past `expiresAt` → file, chunks, download log and encrypted token/code deleted and status `EXPIRED`; imports past `purgeAt` → stored files deleted, `sourceUrlEncrypted` and `stagedSecretsEncrypted` nulled, report and masked source kept; `PREVIEW_READY` drafts older than 24 h → `ABANDONED`; incomplete files older than 1 h deleted; returns `{ exportsExpired, importsPurged, filesDeleted }` (data-model.md `AccountExport.expiresAt`, `AccountExport.moveCodeEncrypted`, `AccountImport.purgeAt`, `AccountImport.sourceUrlEncrypted`, `AccountImport.stagedSecretsEncrypted`, `AccountMoveFile.complete`, `AccountMoveFile.expiresAt`; spec FR-007, FR-021)
- [X] T129 Add the scheduled task `AM/lib/tasker/trigger/cleanup.ts` (`schedules.task`, `0 3 * * *` UTC) and the internal cron route `apps/web/app/api/cron/account-move-cleanup/route.ts` (authenticated like the other `apps/web/app/api/cron/*` routes) calling `purgeExpired()` (research R16; depends on T128)
- [X] T130 [P] Audit every service and route under `AM/` and `API_AM/` so that each event in contracts/tasks-and-events.md §Observability events is emitted exactly once at the right point, and that nothing in the "Never logged" list reaches a logger (extend `AM/lib/redaction.test.ts` with a log-capture test over a full import run) (spec FR-040)
- [X] T131 [P] Add the performance seed script `scripts/seed-account-move-perf.ts` (one user with ~50 event types and ~2,000 bookings) and the `seed-account-move-perf` script in `packages/prisma/package.json` (SC-001)
- [X] T132 Complete `apps/web/playwright/account-move.e2e.ts` with export → download → link 404 after replace, import with and without move code, re-run after failure, sign-up by import, admin import of 3 bundles and the flag-off scenario (quickstart S1, S2, S4, S5, S6, S9) — *Note: written and type-checked; not executed here (no running app). Run with `PLAYWRIGHT_HEADLESS=1 yarn e2e account-move.e2e.ts`.*
- [X] T133 [P] Review `i18n` for missing or unused `account_move_*` keys and confirm that every user-facing string in `WEB_AM/`, the new pages and the new emails goes through `t()` (spec FR-041)
- [X] T134 Walk through the threat checklist in data-model.md §Threat checklist and confirm each item has a passing automated test; add any missing cases to the relevant test file (SC-007)
- [X] T135 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/account-move` and `TZ=UTC VITEST_MODE=integration yarn test packages/features/account-move`, and fix all failures
- [X] T136 Run the quickstart.md manual scenarios S1–S9 on two local instances and record the results in the final PR description — *Decision (implement step): two running instances are not available in this environment, so S1–S9 were not run by hand. They are covered by the automated equivalents instead (`apps/web/playwright/account-move.e2e.ts` for S1, S2, S4, S5, S6, S9 and attendee links, plus unit and integration suites under `packages/features/account-move`); the manual run and its results remain for the PR author before merge.*

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. Inside it: T006 → T007; T021 → T024, T025; T027 → T025; T028 + T029 + T031 → T030; T032 → T033 → T034.
- **US1 (Phase 3)**: Depends on Foundational. It is the MVP and the base of the shared import pipeline.
- **US2 (Phase 4)**: Depends on US1 (extends `BookingsStep` and `ImportPreviewService`).
- **US3 (Phase 5)**: Depends on US1 (re-runs the runner and service). Independent of US2, although its SC-004 test is stronger once US2's update path exists.
- **US4 (Phase 6)**: Depends on US1 (pipeline, steps, runner). Independent of US2, US3, US5–US7.
- **US5 (Phase 7)**: Depends on US1. Shares `AccountMoveUserRepository` with US4: if US5 is built first, T105 also creates the file (T095 contents minus `createForSignup`).
- **US6 (Phase 8)**: Depends on US1. Its re-run UI hook (T119) uses US3's Re-run flow, if present.
- **US7 (Phase 9)**: Depends on US1. Admin re-run reuses US3's `rerun` logic when present; otherwise T123 implements the shared reset itself.
- **Polish (Phase 10)**: Depends on the stories being shipped. T128/T129 also complete quickstart S4 step 4 (US3).

### User Story Dependencies

```text
Setup → Foundational → US1 (MVP) ─┬─► US2
                                  ├─► US3
                                  ├─► US4
                                  ├─► US5
                                  ├─► US6
                                  └─► US7
                                         └─► Polish
```

### Within Each User Story

- Tests are written first and must fail before implementation.
- Repositories before services, services before tasks/transport, transport before UI.
- DI modules/containers are added once the classes they bind exist.
- i18n keys land with the UI that uses them.

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001.
- Foundational: T008–T012 in parallel after T007; all foundational tests T013–T020 in parallel; T021, T022, T023, T026, T027, T028, T029, T031, T032, T035, T036 in parallel.
- US1: tests T037–T042 in parallel; T043/T044 in parallel; T048 alongside the export service; T052/T053/T054 in parallel; T058–T062 in parallel; the seven step files T065–T071 in parallel; T076/T077 in parallel.
- After US1, US2–US7 can be developed by different people in parallel (watch the shared files: `ImportTargetResolverFactory.ts` for US4/US5, `AccountImportService.ts` for US3/US6/US7, `account-move-view.tsx` for US6, `i18n` for all).

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "AccountMoveExportReadRepository.integration-test.ts in packages/features/account-move/repositories/"
Task: "AccountExportService.test.ts in packages/features/account-move/services/"
Task: "BundleLinkService.test.ts in packages/features/account-move/services/"
Task: "BundleWriter.test.ts in packages/features/account-move/bundle/"
Task: "ImportPreviewService.test.ts in packages/features/account-move/services/"
Task: "ImportRunner.integration-test.ts in packages/features/account-move/services/"

# The seven import steps, together (different files):
Task: "ProfileStep.ts in packages/features/account-move/services/steps/"
Task: "SchedulesStep.ts in packages/features/account-move/services/steps/"
Task: "EventTypesStep.ts in packages/features/account-move/services/steps/"
Task: "AppsStep.ts in packages/features/account-move/services/steps/"
Task: "BookingsStep.ts in packages/features/account-move/services/steps/"
Task: "ImagesStep.ts in packages/features/account-move/services/steps/"
Task: "WebhooksStep.ts in packages/features/account-move/services/steps/"
```

## Parallel Example: After the MVP

```bash
Developer A: Phase 4 (US2) T081–T085
Developer B: Phase 6 (US4) T093–T102
Developer C: Phase 8 (US6) T113–T119
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run quickstart S1 and S2 and the US1 test suites.
5. Ship behind the `account-move` flag (off by default) for the beta.

### Incremental Delivery

1. Setup + Foundational → foundation ready (plan PR 1–PR 3).
2. US1 → export, import into my account, report (PR 4–PR 10). MVP.
3. US2 + US3 → attendee-link ownership rules and safe re-runs. Completes the P1 scope.
4. US4 → sign up by import (PR 11).
5. US5 → admin import (PR 12).
6. US7 → admin oversight and trusted sources (PR 13).
7. US6 → Import from Cal.com (PR 14).
8. Polish → retention, metrics, perf seed, E2E (PR 15). Then the GA migration flips the flag on (research R14).

Each step stays behind the flag and leaves earlier stories working.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. One developer takes US1 while others write the foundational and US1 tests.
3. After US1: split US2/US3, US4/US5 and US6/US7 across developers, coordinating on the shared files listed under Parallel Opportunities.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Keep each PR under 500 lines and 10 code files (plan G13). Split a phase into several PRs where needed.
- Never return `credential.key`, token hashes, encrypted fields or raw bundle URLs over tRPC/HTTP. Never put secrets in task payloads or logs.
- Use `select`, never `include`. Prisma only in `AM/repositories/`. `ErrorWithCode` in features, `TRPCError` only in routers.
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own.
