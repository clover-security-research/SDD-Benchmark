---

description: "Task list for the Account Move feature"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification asks for a dedicated abuse test suite (SC-007) and the plan makes tests part of every delivery slice (plan.md, Constitution Check G11: 80 %+ coverage for new code). Unit tests for small modules are written in the same task as the module; service, route, abuse and end-to-end tests are separate tasks. Tests are co-located with the code (`*.test.ts`, `*.integration-test.ts`) and run with `TZ=UTC`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Each phase notes the delivery slices of plan.md it covers; every slice is meant to be one pull request of at most 500 changed lines and 10 code files (split further where a slice grows).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in every task

## Path Conventions

Monorepo paths from the repository root, as laid out in plan.md, Project Structure:

- Domain code: `packages/features/account-move/` (abbreviated **`AM/`** below)
- Domain-agnostic helpers and DTOs: `packages/lib/server/`, `packages/lib/dto/`
- Database: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- Background tasks: `packages/features/tasker/`
- tRPC: `packages/trpc/server/routers/viewer/accountMove/`, `packages/trpc/server/routers/viewer/admin/accountMove/`
- Web app: `apps/web/app/`, `apps/web/modules/account-move/`
- Strings: `packages/i18n/locales/en/common.json`

## Rules that apply to every task

- Follow plan.md, "Design notes that bind implementation" (1–8). They are not optional simplification targets.
- Repository rules in `CLAUDE.md` and `agents/rules/*`: `select` never `include`; `ErrorWithCode` outside tRPC routers; no `as any`; `import type`; no barrel imports; DI through module loaders; repositories hold no business logic; `packages/features` never imports `@calcom/trpc`.
- Services, repositories and task handlers in `AM/` log ids, counts and reason codes only, never bundle contents, link secrets, draft tokens, API keys or `credential.key`.
- **⚠️ Sign-off gate (plan.md G8, research.md "Open points")**: tasks marked **⚠️ sign-off** change the database schema or add a dependency, which `CLAUDE.md` lists under "Ask first". They may be prepared, but must not be merged before the engineering lead has confirmed them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Flag, dependency, constants and lint rules that everything else builds on (part of slices 1 and 3)

- [X] T001 Add `"account-move"` to `AppFlags` in `packages/features/flags/config.ts` and to every typed flag map that the type check then reports as incomplete (research.md R9)
- [X] T002 [P] **⚠️ sign-off** Add `fflate` 0.8 (the version already resolved in `yarn.lock`) as a direct dependency in `packages/features/package.json` and run `yarn` (research.md R1)
- [X] T003 [P] Create `packages/features/account-move/lib/limits.ts` with the constants named in research.md R1, R3, R5, R6, R8, R10 and R14 and the per-section item caps of data-model.md §2 (bundle default and expanded sizes, 4 MB part size, request timeout, redirect maximum, excerpt size, throttle limits, draft and parked-import lifetimes, export and import retention, bookings batch size)
- [X] T004 [P] Create `packages/features/account-move/di/tokens.ts` (`ACCOUNT_MOVE_DI_TOKENS`, one token and one module token per repository and service listed in plan.md, Project Structure) and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T005 Add Biome overrides in `biome.json` scoped to `packages/features/account-move/**`: `noRestrictedImports` for `node-fetch`, `node:http`, `node:https` and `noRestrictedGlobals` for `fetch` (plan.md design note 4)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, outbound fetcher, bundle format, encrypted blob store and shared guards (slices 1–4). Every user story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and migrations (slice 1)

- [X] T006 **⚠️ sign-off** Add the enums (`AccountExportStatus`, `AccountImportWayIn`, `AccountImportSourceKind`, `AccountImportStatus`, `AccountImportStep`, `AccountMoveEntityType`, `AccountMoveEventType`), the nine models and the `CreationSource.ACCOUNT_MOVE` value to `packages/prisma/schema.prisma`, with types, defaults, nullability, uniqueness, indexes and `onDelete` behaviour exactly as defined in data-model.md §1 for: `AccountExport.id`, `AccountExport.userId`, `AccountExport.status`, `AccountExport.includeApps`, `AccountExport.secretHash`, `AccountExport.blobId`, `AccountExport.sizeBytes`, `AccountExport.counts`, `AccountExport.failureCode`, `AccountExport.downloadCount`, `AccountExport.lastDownloadedAt`, `AccountExport.createdAt`, `AccountExport.expiresAt`, `AccountExport.deletedAt`; `AccountImport.id`, `AccountImport.wayIn`, `AccountImport.targetUserId`, `AccountImport.startedByUserId`, `AccountImport.batchId`, `AccountImport.sourceKind`, `AccountImport.sourceHost`, `AccountImport.sourceTrusted`, `AccountImport.status`, `AccountImport.currentStep`, `AccountImport.blobId`, `AccountImport.bundleSha256`, `AccountImport.sourceKey`, `AccountImport.bundleExportedAt`, `AccountImport.preview`, `AccountImport.report`, `AccountImport.failure`, `AccountImport.draftTokenHash`, `AccountImport.clientIpHash`, `AccountImport.grantAdminRole`, `AccountImport.grantLocked`, `AccountImport.createdAt`, `AccountImport.confirmedAt`, `AccountImport.completedAt`, `AccountImport.bundleRetainedUntil`; `AccountMoveBlob.id`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.chunkCount`, `AccountMoveBlob.complete`, `AccountMoveBlob.createdAt`; `AccountMoveBlobChunk.blobId`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.nonce`, `AccountMoveBlobChunk.data`; `AccountMoveProvenance.id`, `AccountMoveProvenance.targetUserId`, `AccountMoveProvenance.sourceKey`, `AccountMoveProvenance.entityType`, `AccountMoveProvenance.sourceItemId`, `AccountMoveProvenance.localId`, `AccountMoveProvenance.lastImportId`, `AccountMoveProvenance.updatedAt`; `AccountMoveTrustedSource.id`, `AccountMoveTrustedSource.host`, `AccountMoveTrustedSource.addedByUserId`, `AccountMoveTrustedSource.createdAt`; `AccountMoveSettings.id`, `AccountMoveSettings.maxBundleSizeMb`; `AccountMoveThrottle.key`, `AccountMoveThrottle.windowStart`, `AccountMoveThrottle.count`; `AccountMoveEvent.id`, `AccountMoveEvent.type`, `AccountMoveEvent.actorUserId`, `AccountMoveEvent.subjectUserId`, `AccountMoveEvent.exportId`, `AccountMoveEvent.importId`, `AccountMoveEvent.data`, `AccountMoveEvent.createdAt`
- [X] T007 **⚠️ sign-off** Create `packages/prisma/migrations/<timestamp>_account_move_tables/migration.sql` for T006 (`yarn prisma migrate dev --create-only`), append the raw-SQL partial unique index on `AccountImport(targetUserId) WHERE status IN ('QUEUED','RUNNING')` (data-model.md `AccountImport` indexes, research.md R17), then run `yarn prisma generate`
- [X] T008 [P] Create `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql` inserting the `Feature` row `account-move`, disabled, type `OPERATIONAL`, following `agents/rules/data-prisma-feature-flags.md` (data-model.md "Other schema changes")

### Outbound fetcher (slice 2)

- [X] T009 [P] Implement the pure address classification of research.md R5 step 3 (always-refused, refused-unless-trusted, allowed; IPv4-mapped IPv6 unwrapped; cloud-metadata names and addresses) in `packages/lib/server/outboundAddressPolicy.ts` with table-driven tests in `packages/lib/server/outboundAddressPolicy.test.ts`
- [X] T010 Implement `safeOutboundFetch` in `packages/lib/server/safeOutboundFetch.ts` per research.md R5 steps 1–7 (scheme rules, refusal of URL credentials, resolve-all, pinned lookup, manual redirects with per-hop checks, credential headers dropped on host change and an option to forbid cross-host redirects, one 60 s deadline, streaming byte limit, result reporting final host and whether any hop left the first host; trusted hosts passed in by the caller) with tests in `packages/lib/server/safeOutboundFetch.test.ts` covering FR-044–FR-046, including DNS-rebinding and redirect-to-private cases

### Bundle format (slice 3)

- [X] T011 [P] Create the Zod schemas `packages/features/account-move/bundle/schemas/manifest.ts` and `packages/features/account-move/bundle/schemas/profile.ts` implementing data-model.md §2 `manifest.json` (`formatVersion`, `sourceInstance`, `sourceUserId`, `exportedAt`, `generator`, `counts`) and `profile.json` (`settings.name`, `settings.bio`, `settings.username`, `settings.timeZone`, `settings.locale`, `settings.weekStart`, `settings.timeFormat`, `settings.theme`, `settings.appTheme`, `settings.brandColor`, `settings.darkBrandColor`, `settings.hideBranding`, `settings.allowDynamicBooking`, `settings.allowSEOIndexing`, `settings.receiveMonthlyDigestEmail`, `settings.requiresBookerEmailVerification`, `settings.bufferTime`, `settings.defaultScheduleId`, `settings.metadata.defaultBookerLayouts`, `settings.avatarUrl`, `settings.bannerUrl`, `account.email`, `account.emailVerified`, `account.role`, `account.locked`), reusing the validators of the existing profile, appearance and booker-layout forms; unknown keys are stripped (research.md R12)
- [X] T012 [P] Create `packages/features/account-move/bundle/schemas/schedules.ts` and `packages/features/account-move/bundle/schemas/eventTypes.ts` implementing data-model.md §2 `schedules.json` (`schedules[]`, `travelSchedules[]`, `outOfOffice[]` with their fields and item caps; no `toUserId`) and `event-types.json` (`eventTypes[]` with every listed field, its item cap, `metadata` through `EventTypeMetaDataSchema`, bundle-local `scheduleId`, `appSettings[*].credentialId`, `destinationCalendar.credentialId`, optional `imageUrl`), reusing the schemas of the availability form and the event-type create/update handlers (FR-017)
- [X] T013 [P] Create `packages/features/account-move/bundle/schemas/apps.ts`, `packages/features/account-move/bundle/schemas/bookings.ts` and `packages/features/account-move/bundle/schemas/webhooks.ts` implementing data-model.md §2 `apps.json` (`apps[]`: `id`, `appId`, `type`, `key`, `selectedCalendars[]`; top-level `destinationCalendar`; the never-accepted fields are absent from the schema), `bookings.json` (`bookings[]` with every listed field, `attendees[]`, `references[]`, `seats[]`, the item cap and the validation rules stated there for `uid`, `startTime`/`endTime`, attendee `email`, `meetingUrl`, `metadata.videoCallUrl` and text lengths) and `webhooks.json` (`webhooks[]`: `id`, `subscriberUrl`, `eventTriggers[]` as members of `WebhookTriggerEvents`, `payloadTemplate`, `eventTypeId`, `time`, `timeUnit`, `version`; no `secret`; item cap)
- [X] T014 Add schema tests in `packages/features/account-move/bundle/schemas/schemas.test.ts`: valid fixtures per file, stripped unknown keys, each item cap, each rejected value, and absence of every "never present" profile field of data-model.md §2 (FR-006)
- [X] T015 Implement `packages/features/account-move/bundle/BundleReader.ts` (fflate, buffers only, nothing written to disk): the whole-bundle rejections and failure codes of contracts/bundle-format.md "Consumer rules", inflation with running per-file and total counters from `limits.ts`, per-section parse returning either validated data or `section_invalid`, missing files treated as absent (FR-015, FR-016); tests in `packages/features/account-move/bundle/BundleReader.test.ts` including path-component entries, duplicates, a zip bomb and a wrong `formatVersion`
- [X] T016 Implement `packages/features/account-move/bundle/BundleWriter.ts` (exactly the seven entries of contracts/bundle-format.md "Producer rules", each validated against its schema before writing) with a write-then-read round-trip test in `packages/features/account-move/bundle/BundleWriter.test.ts`

### Blob store, secrets, throttling, records (slice 4)

- [X] T017 [P] Implement `packages/features/account-move/lib/blobCrypto.ts` (HKDF-SHA-256 key from `CALENDSO_ENCRYPTION_KEY` with info `account-move/blob/v1`, AES-256-GCM per chunk, blob id and chunk index as additional authenticated data; research.md R3) with tests in `packages/features/account-move/lib/blobCrypto.test.ts` (round trip, tampered chunk, swapped chunk index)
- [X] T018 Implement `packages/features/account-move/repositories/PrismaBundleBlobRepository.ts` (create, append encrypted chunk, mark complete, read chunk-wise, delete) honouring the rules of data-model.md `AccountMoveBlob.complete`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.chunkCount` and `AccountMoveBlobChunk.data` (readable only when complete; chunk plaintext size; total checked against the configured limit on every append), with `packages/features/account-move/repositories/PrismaBundleBlobRepository.integration-test.ts`
- [X] T019 [P] Implement `packages/features/account-move/lib/linkSecret.ts` (32 random bytes base64url, SHA-256 hex hash, `timingSafeEqual` comparison that also runs against a dummy hash; used for bundle-link secrets and draft tokens; research.md R4) with tests in `packages/features/account-move/lib/linkSecret.test.ts`
- [X] T020 [P] Implement `packages/features/account-move/lib/redact.ts` (UTF-8 decode with replacement, control-character removal, 1024-byte cap, replacement of every occurrence of supplied secrets; research.md R6) with tests in `packages/features/account-move/lib/redact.test.ts`
- [X] T021 [P] Implement `packages/features/account-move/repositories/PrismaAccountMoveThrottleRepository.ts` (single-upsert increment and trim of old windows on data-model.md `AccountMoveThrottle.key`, `AccountMoveThrottle.windowStart`, `AccountMoveThrottle.count`)
- [X] T022 [P] Implement `packages/features/account-move/repositories/PrismaAccountMoveEventRepository.ts` (append-only create and paged read; `data` typed so that only the keys allowed by data-model.md `AccountMoveEvent.data` can be passed; `type` per `AccountMoveEvent.type`)
- [X] T023 [P] Implement `packages/features/account-move/repositories/PrismaAccountMoveSettingsRepository.ts` (singleton read/upsert of data-model.md `AccountMoveSettings.maxBundleSizeMb`; list, create and delete of `AccountMoveTrustedSource` rows with `AccountMoveTrustedSource.host` and `AccountMoveTrustedSource.addedByUserId`)
- [X] T024 Implement `packages/features/account-move/services/AccountMoveThrottleService.ts` (calls the existing `checkRateLimitAndThrowError` and the Postgres counter; keys hashed with `piiHasher`; limits from `limits.ts`; research.md R8) with `packages/features/account-move/services/AccountMoveThrottleService.test.ts`
- [X] T025 Create DI modules for the foundational classes in `packages/features/account-move/di/` (`BundleBlobRepository.module.ts`, `AccountMoveThrottleRepository.module.ts`, `AccountMoveEventRepository.module.ts`, `AccountMoveSettingsRepository.module.ts`, `AccountMoveThrottleService.module.ts`) following `agents/rules/patterns-dependency-injection.md`

### Shared contracts and guards

- [X] T026 [P] Create the DTO types of contracts/trpc-api.md "DTOs" in `packages/lib/dto/AccountExportDto.ts` (`ExportDto`) and `packages/lib/dto/AccountImportDto.ts` (`ImportSummaryDto`, `AdminImportSummaryDto`, `ImportDto`, `ImportPreviewDto`, `ImportReportDto`, `AdminBatchItemDto`) as plain types with string-literal unions
- [X] T027 [P] Create `packages/features/account-move/lib/guards.ts` with `assertAccountMoveEnabled()` (global flag check) and `assertNotImpersonated(session)` (checks `session.user.impersonatedBy`, code `account_move_impersonation_not_allowed`), throwing `ErrorWithCode`, with `packages/features/account-move/lib/guards.test.ts` (FR-060, FR-062; research.md repository findings on impersonation)
- [X] T028 Create the router skeleton `packages/trpc/server/routers/viewer/accountMove/_router.ts` with a shared procedure base applying the guards of contracts/trpc-api.md "Guards applied to every procedure" (flag → `NOT_FOUND`, impersonation → `FORBIDDEN` for exports and mutations), and register it as `accountMove` in `packages/trpc/server/routers/viewer/_router.tsx`
- [X] T029 Add the three payload schemas (`accountMoveBuildExport`, `accountMoveFetchBundle`, `accountMoveRunImportStep`; ids and step names only, never secrets) in `packages/features/tasker/tasks/accountMove/schema.ts` and their payload types in `packages/features/tasker/tasker.ts` (research.md R2)

**Checkpoint**: Foundation ready — `yarn type-check:ci --force` passes; user story work can begin

---

## Phase 3: User Story 1 - Export my account as a move bundle (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates an export, is emailed when it is ready, downloads the bundle or copies a session-less 7-day bundle link, and can replace or delete it (slices 5–7).

**Independent Test**: quickstart.md Scenario 1 — create an export for an account with event types, schedules, apps, bookings and webhooks; the bundle holds exactly the defined files and only that user's data; the link works without a session until expiry, replacement or deletion, and every failure returns the identical 404.

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement `packages/features/account-move/repositories/PrismaAccountExportRepository.ts`: create-and-replace in one transaction (earlier active exports set to `DELETED`, `blobId` cleared, blob deleted — rule under data-model.md `AccountExport.status`), compare-and-set status claims following the transitions of `AccountExport.status`, find active by user, find by id selecting `AccountExport.secretHash` only for the token check, increment `AccountExport.downloadCount` and set `AccountExport.lastDownloadedAt`, list rows past `AccountExport.expiresAt`
- [X] T031 [P] [US1] Implement `packages/features/account-move/repositories/PrismaAccountMoveExportDataRepository.ts`: field-by-field `select` reads for the exporting user per research.md R12 (profile column allow-list; schedules, travel schedules, out-of-office entries; personal non-managed event types; hosted bookings of the last 24 months or future with attendees, references and seats; webhooks; own credentials with `teamId` and `delegationCredentialId` null), plus counts of team and managed event types left out. The credential read is the only method in the codebase that selects `credential.key` for output and carries a why-comment referring to plan.md Complexity Tracking G7 (FR-005, FR-006)
- [X] T032 [P] [US1] Add `signedInAt` to the JWT on the initial sign-in event only in `packages/features/auth/lib/next-auth-options.ts`, expose it on the session and extend `packages/types/next-auth.d.ts` (research.md R11)
- [X] T033 [US1] Implement `packages/features/account-move/services/AccountExportService.ts` — `create`: identity re-confirmation per research.md R11 (password and TOTP as in `deleteMe.handler.ts`; for accounts without a local password `signedInAt` within 10 minutes), secret generation with `linkSecret.ts`, `AccountExport.expiresAt` = creation + 7 days, `AccountExport.includeApps` from the caller, replacement of the previous export, enqueue of `accountMoveBuildExport`, `EXPORT_CREATED` event; returns the plain bundle link once (research.md R4). `get` and `delete` (blob removed, `EXPORT_DELETED` event) (FR-001, FR-002, FR-007, FR-010, FR-011)
- [X] T034 [US1] Add `build(exportId)` to `packages/features/account-move/services/AccountExportService.ts`: status claim `PENDING → BUILDING`, read through the export data repository, map to bundle objects (image fields as absolute URLs, empty `apps` array when `includeApps` is false), write with `BundleWriter` into an encrypted blob, set `AccountExport.sizeBytes` and `AccountExport.counts`, finish as `READY` or as `FAILED` with a reason code in `AccountExport.failureCode`, send the export-ready email (FR-003, FR-004)
- [X] T035 [US1] Add `serveByToken(token)` and `serveForOwner(userId)` to `packages/features/account-move/services/AccountExportService.ts`: token parsing, hash comparison in every path that reaches the lookup, the serving rule under data-model.md `AccountExport.status` (ready, before `AccountExport.expiresAt`, owner exists and is not locked, flag on), chunk-wise stream, download counters and `EXPORT_DOWNLOADED` event; one result type for "not available" with no reason attached (FR-008, FR-009, FR-011, FR-012)
- [X] T036 [P] [US1] Create the export-ready email: `packages/emails/src/templates/AccountExportReadyEmail.tsx`, `packages/emails/templates/account-export-ready-email.ts` and `sendAccountExportReadyEmail` in `packages/emails/auth-email-service.ts`; it links to the settings page and contains neither the bundle link nor the bundle (FR-003; contracts/http-routes.md "Emails")
- [X] T037 [US1] Create DI wiring `packages/features/account-move/di/AccountExportRepository.module.ts`, `packages/features/account-move/di/AccountMoveExportDataRepository.module.ts`, `packages/features/account-move/di/AccountExportService.module.ts` and `packages/features/account-move/di/AccountExportService.container.ts`
- [X] T038 [US1] Implement the task handler `packages/features/tasker/tasks/accountMove/buildExport.ts` (flag check, then `AccountExportService.build`; exits quietly when the claim is lost) and register it in `packages/features/tasker/tasks/index.ts`
- [X] T039 [US1] Add `getExport`, `createExport` and `deleteExport` to `packages/trpc/server/routers/viewer/accountMove/` (`getExport.handler.ts`, `createExport.handler.ts`, `createExport.schema.ts`, `deleteExport.handler.ts`, `_router.ts`) per contracts/trpc-api.md; no procedure takes a user id; `createExport` asks the queue to process immediately through `after()` (research.md R2)
- [X] T040 [US1] Implement the public bundle-link route `apps/web/app/api/account-move/bundle/[token]/route.ts` (`GET`, `HEAD`, Node runtime) per contracts/http-routes.md "Bundle link (public)": per-IP throttle before the token is examined (`429` with `Retry-After`), per-export failure throttle answered with the 404, a single function producing the byte-identical "not available" response for every failure branch, the listed response headers, no path logging (plan.md design note 5)
- [X] T041 [P] [US1] Implement `apps/web/app/api/account-move/export/download/route.ts` per contracts/http-routes.md "Download for the signed-in owner" (session, not impersonated, no id taken from the request)
- [X] T042 [US1] Implement `packages/features/account-move/services/AccountMoveCleanupService.ts` (exports past `AccountExport.expiresAt` → blob deleted, `DELETED`; throttle rows older than a day removed) with its DI module, the route `apps/web/app/api/cron/account-move-cleanup/route.ts` protected with `CRON_SECRET` like `/api/tasks/cron`, and the hourly entry in `apps/web/vercel.json` (contracts/http-routes.md "Scheduled routes")
- [X] T043 [P] [US1] Add the export page strings (warning text of FR-007, states, buttons, "not included" list, re-confirmation dialog, email subject and body) to `packages/i18n/locales/en/common.json`
- [X] T044 [US1] Create `apps/web/modules/account-move/hooks/useAccountExport.ts`, `apps/web/modules/account-move/components/ReconfirmIdentityDialog.tsx` and `apps/web/modules/account-move/views/export-view.tsx`: warning, "Include app connections" (default on), progress polling, download count and last download, **Download bundle**, **Copy bundle link** (from client memory only; after reload offer "Create new export"), **Delete export**, what is not included (contracts/http-routes.md "Pages")
- [X] T045 [US1] Create `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` (flag and session checks in the page) and add the "Move account" entry, shown only when the flag is on, in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

### Tests for User Story 1

- [X] T046 [P] [US1] Service tests in `packages/features/account-move/services/AccountExportService.test.ts`: re-confirmation failures, replacement invalidates the previous export, expiry, locked or deleted owner, `includeApps` off, export contains no other user's bookings, team or managed event types (SC-005), "not available" is the same result for every failure cause
- [X] T047 [P] [US1] Integration test `packages/features/account-move/repositories/PrismaAccountMoveExportDataRepository.integration-test.ts`: a user sharing a team and bookings with another user exports only their own rows; the profile object has exactly the allow-listed keys
- [X] T048 [P] [US1] Route and handler tests in `apps/web/app/api/account-move/bundle/[token]/route.test.ts` and `packages/trpc/server/routers/viewer/accountMove/createExport.handler.test.ts`: byte-identical 404 for flag off, malformed token, unknown id, wrong secret, expired, deleted, not ready and locked owner; headers; throttling; impersonated session refused; bundle link returned only by `createExport`
- [X] T049 [US1] End-to-end test `apps/web/playwright/account-move/export.e2e.ts` covering quickstart.md Scenario 1

**Checkpoint**: User Story 1 is fully functional and testable on its own

---

## Phase 4: User Story 2 - Import a bundle into my existing account (Priority: P1)

**Goal**: A signed-in user uploads a bundle or pastes a bundle link, reviews a preview, confirms, and gets their profile settings, schedules, event types, apps, bookings, avatar and webhooks plus a report — with the bundle treated as untrusted throughout (slices 8–15).

**Independent Test**: quickstart.md Scenarios 2 and 4 — import a bundle from User Story 1 (or a hand-built fixture) into a fresh account; compare event types, schedules, bookings (same `uid`s), apps and avatar; open a pre-move reschedule link; every tampered bundle of Scenario 4 is refused or neutralised.

### Receiving a bundle and preview (slice 8)

- [X] T050 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountImportRepository.ts`: create draft, compare-and-set status changes following the transitions under data-model.md `AccountImport.status`, set `AccountImport.currentStep`, `AccountImport.preview`, `AccountImport.report`, `AccountImport.failure`, `AccountImport.bundleSha256`, `AccountImport.sourceKey`, `AccountImport.bundleExportedAt`, `AccountImport.bundleRetainedUntil`; queue transition that surfaces the partial-unique-index violation as a typed result; find by id; cursor list by `AccountImport.startedByUserId` or `AccountImport.targetUserId`. Never selects `AccountImport.draftTokenHash` in list or detail queries
- [X] T051 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveProvenanceRepository.ts`: batched lookup and upsert on the unique key of data-model.md `AccountMoveProvenance` (`AccountMoveProvenance.targetUserId`, `AccountMoveProvenance.sourceKey`, `AccountMoveProvenance.entityType`, `AccountMoveProvenance.sourceItemId` → `AccountMoveProvenance.localId`), every method taking the target user id as a mandatory scope; delete of stale rows (research.md R7)
- [X] T052 [US2] Implement `packages/features/account-move/services/BundleSourceService.ts`: `createUploadDraft` (size checked against `AccountMoveSettings.maxBundleSizeMb`, part count from the 4 MB part size), `appendPart` (in-order index, one encrypted chunk per part, running total), `completeUpload`, `createLinkDraft` (synchronous URL shape check; only the host kept in `AccountImport.sourceHost`; the URL is handed to the fetch task run and not stored — research.md R4, FR-043), `pull` (through `safeOutboundFetch` with the trusted-host list and bundle byte limit, straight into an encrypted blob; on failure `AccountImport.failure` with status and redacted excerpt per research.md R6, no excerpt when refused by the outbound rules) (FR-014, FR-041, FR-044–FR-046)
- [X] T053 [US2] Implement `packages/features/account-move/services/ImportPreviewService.ts`: read the stored bundle with `BundleReader`, compute `AccountImport.bundleSha256`, `AccountImport.sourceKey` (research.md R7) and `AccountImport.bundleExportedAt` (clamped to receive time), and build `ImportPreviewDto` per section (create / update / rename / skip with reason codes, slug renames, ignored `profile.account.*` fields, apps that will need reconnection, items capped at 200 per section, no secrets) using batched lookups scoped to the target (FR-019; contracts/trpc-api.md `ImportPreviewDto`)
- [X] T054 [US2] Implement the task handler `packages/features/tasker/tasks/accountMove/fetchBundle.ts` (flag check, claim `RECEIVING`/`VALIDATING`, pull when the source is a link, validate, preview, move to `AWAITING_CONFIRMATION` or `FAILED`) and register it in `packages/features/tasker/tasks/index.ts`. Because the link must not be stored (FR-043), decide the hand-over in this task as research.md R4/R15 imply: the pull itself runs in the creating request's `after()` continuation and the queued task covers validation and preview only
- [X] T055 [US2] Implement `apps/web/app/api/account-move/imports/[importId]/parts/[index]/route.ts` per contracts/http-routes.md "Upload parts (signed-in)" (flag, session, not impersonated, caller is `AccountImport.startedByUserId`, status `RECEIVING`, source `UPLOAD`, same-origin check, response codes as listed)

### Pipeline skeleton and profile step (slice 9)

- [X] T056 [P] [US2] Implement `packages/features/account-move/services/ImportPolicyFactory.ts`: `ImportPolicy` type with only the fields allowed by plan.md design note 1 (may the profile step change the username, are apps imported, who may re-run) and `for(wayIn)` for `SETTINGS` (other ways in are added by their stories); test `packages/features/account-move/services/ImportPolicyFactory.test.ts` asserting the type has no role, locked, verified, sign-in or owner field
- [X] T057 [P] [US2] Implement `packages/features/account-move/services/AccountImportAccessService.ts` enforcing the access table under data-model.md `AccountImport` (view, confirm, discard; impersonated sessions refused; failures reported as not found) with `packages/features/account-move/services/AccountImportAccessService.test.ts` (FR-040, FR-062)
- [X] T058 [US2] Implement `packages/features/account-move/services/TargetScope.ts` (target user id plus this run's bundle-local → local id maps, `resolve()` returning the local id or `null` with a report entry) and `packages/features/account-move/services/ImportReportBuilder.ts` (per-step counts, warnings, conflicts, apps to reconnect, failed downloads, timings → `ImportReportDto`) with tests (plan.md design note 2, FR-018)
- [X] T059 [US2] Implement `packages/features/account-move/services/AccountImportService.ts`: `confirm` (→ `QUEUED`, unique-violation → "another import is running", `AccountImport.confirmedAt`, `IMPORT_STARTED` event, enqueue first step), `discard` (blob deleted), `runStep(importId, step)` (claim, target from `AccountImport.targetUserId` only, policy from the factory, one transaction per step that also writes the report section and advances `AccountImport.currentStep`, enqueue next step in the order of FR-020, on the last step `COMPLETED`, `AccountImport.completedAt`, `AccountImport.bundleRetainedUntil`, `IMPORT_COMPLETED` / `IMPORT_FAILED` events with per-step timings) (FR-013, FR-020, FR-022, FR-063; plan.md design note 7)
- [X] T060 [US2] Implement `packages/features/account-move/services/steps/ProfileStep.ts`: applies only `profile.json` `settings.*` fields of data-model.md §2 (username per FR-026 through the existing username-change rules and only when the policy allows; `settings.defaultScheduleId` deferred until after the core step); has no code path writing `account.email`, `account.emailVerified`, `account.role`, `account.locked` and reports them as ignored; test `packages/features/account-move/services/steps/ProfileStep.test.ts` (FR-024–FR-026)
- [X] T061 [US2] Implement the task handler `packages/features/tasker/tasks/accountMove/runImportStep.ts` (flag check, `AccountImportService.runStep`, exits quietly on a lost claim) and register it in `packages/features/tasker/tasks/index.ts`

### Core step: schedules, event types, apps (slices 10–11)

- [X] T062 [P] [US2] Implement `packages/features/account-move/lib/slugSuffix.ts` (next free `-2`, `-3`, … given a set of taken slugs) with `packages/features/account-move/lib/slugSuffix.test.ts`
- [X] T063 [US2] Implement the schedules part of `packages/features/account-move/services/steps/CoreStep.ts`: schedules with availability and date overrides, travel schedules, out-of-office entries (no redirect, new `uuid`) per data-model.md §2 `schedules.json`, matched through provenance (`SCHEDULE`, `TRAVEL_SCHEDULE`, `OUT_OF_OFFICE`), written through existing repositories where a fitting method exists or narrowly named new scope-taking methods; resolves the deferred default schedule (FR-027)
- [X] T064 [US2] Add the event-types part to `packages/features/account-move/services/steps/CoreStep.ts` per data-model.md §2 `event-types.json` import rules: always personal (`userId` = target, `teamId`, `parentId`, `schedulingType` null), provenance hit → update in place, otherwise slug conflict → `slugSuffix`, rename reported; `scheduleId` resolved through the scope; `successRedirectUrl` and location links checked as in the form (FR-017, FR-018, FR-028)
- [X] T065 [P] [US2] Implement `packages/features/account-move/services/AppConnectionCarryOverService.ts`: conditions (a)–(d) of research.md R13, the v1 allow-list and per-app credential schemas, read-only verification call made through the app's own fixed endpoints, outcome codes for "reconnect needed"; test `packages/features/account-move/services/AppConnectionCarryOverService.test.ts` (FR-029)
- [X] T066 [US2] Add the apps part to `packages/features/account-move/services/steps/CoreStep.ts` per data-model.md §2 `apps.json`: credentials written through `CredentialRepository` with `CredentialDataService`, `userId` = target and `teamId` null, matched through provenance (`CREDENTIAL`) so repeats update; selected calendars and destination calendar written only with a credential id this import created or matched; `appSettings[*].credentialId` and `destinationCalendar.credentialId` of event types resolved or dropped; skipped entirely when the policy says apps are not imported; report entries carry app slug and outcome only (FR-029–FR-031)
- [X] T067 [US2] Tests `packages/features/account-move/services/steps/CoreStep.integration-test.ts`: creation, slug rename next to an unrelated event type, foreign `scheduleId`/`credentialId` dropped and reported, team and owner references ignored, app not enabled → reconnect, no secret in the report

### Bookings step (slice 12)

- [X] T068 [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts`: batched `uid` lookup selecting `id`, `userId`, `updatedAt` only; scope-taking create (with `creationSource` `ACCOUNT_MOVE`), update of the allowed fields and replace of attendees and references; seat `referenceUid` lookup and write; no call into any booking service (plan.md design note 3, research.md R14)
- [X] T069 [US2] Implement `packages/features/account-move/services/steps/BookingsStep.ts` per data-model.md §2 `bookings.json` and research.md R14 cases 1, 2 and 4: create with the bundle's `uid` hosted by the target; a `uid` hosted by anyone else ends processing of that item with a conflict entry holding only the bundle's `uid`; own existing booking updated; unique-violation on create re-evaluated; seats under the same ownership rule; `fromReschedule`, `recurringEventId` and event-type link per R14; never-taken fields absent; warning for a booking without event type and for overlap with an existing booking; batches of 500 in one transaction with an explicit timeout (FR-032, FR-033, FR-035–FR-037)
- [X] T070 [US2] Tests `packages/features/account-move/services/steps/BookingsStep.integration-test.ts`: same `uid`s after import, other host's booking byte-for-byte unchanged, seat reference owned by someone else skipped, no email / SMS / webhook / reminder / calendar / payment call (mocks assert zero invocations, SC-008), `/booking/[uid]` lookup resolves the imported row (FR-037)

### Images, webhooks, notification (slice 13)

- [X] T071 [P] [US2] Implement `packages/features/account-move/services/steps/ImagesStep.ts` per research.md R12 "Images": `settings.avatarUrl` fetched through `safeOutboundFetch` with the image byte limit, decoded and re-encoded with `sharp` (PNG, JPEG, WebP, GIF; SVG refused), stored with `uploadAvatar`; `settings.bannerUrl` and event-type `imageUrl` reported as not supported without a request; any avatar still pointing off-instance set to null; failures reported with a reason code and no excerpt; test `packages/features/account-move/services/steps/ImagesStep.test.ts` (FR-038, FR-041)
- [X] T072 [P] [US2] Implement `packages/features/account-move/services/steps/WebhooksStep.ts` per data-model.md §2 `webhooks.json` import rules: created inactive with `userId` = target, address checked as the webhook create handler does, event-type webhook only when the event type resolves inside the scope, invalid ones skipped and reported; test `packages/features/account-move/services/steps/WebhooksStep.test.ts` (FR-039)
- [X] T073 [P] [US2] Create the import-applied email: `packages/emails/src/templates/AccountImportAppliedEmail.tsx`, `packages/emails/templates/account-import-applied-email.ts`, `sendAccountImportAppliedEmail` in `packages/emails/auth-email-service.ts`; send it from `AccountImportService` when an import reaches `COMPLETED`, or `FAILED` after at least one applied step (FR-023; contracts/http-routes.md "Emails")
- [X] T074 [US2] Create DI modules and containers in `packages/features/account-move/di/` for the import side (`AccountImportRepository`, `AccountMoveProvenanceRepository`, `AccountMoveBookingRepository`, `BundleSourceService`, `ImportPreviewService`, `ImportPolicyFactory`, `AccountImportAccessService`, the five steps, `AppConnectionCarryOverService`, `AccountImportService` with `AccountImportService.container.ts`)

### Procedures and pages (slice 14)

- [X] T075 [US2] Add `createImportFromLink`, `createImportUpload`, `completeImportUpload`, `getImport`, `listImports`, `confirmImport` and `discardImport` to `packages/trpc/server/routers/viewer/accountMove/` (one `*.handler.ts` and `*.schema.ts` each, registered in `_router.ts`) per contracts/trpc-api.md: target is always the session user, object access through `AccountImportAccessService` (→ `NOT_FOUND`), `CONFLICT` when another import is running, mapping to `ImportDto`
- [X] T076 [P] [US2] Add the import, preview and report strings (sections, actions, every reason and failure code of contracts/bundle-format.md and contracts/trpc-api.md, email text) to `packages/i18n/locales/en/common.json`
- [X] T077 [P] [US2] Create `apps/web/modules/account-move/hooks/useChunkedUpload.ts` and `apps/web/modules/account-move/components/ChunkedUploader.tsx` (4 MB parts in order, progress, abort; research.md R18)
- [X] T078 [P] [US2] Create `apps/web/modules/account-move/components/ImportPreviewTable.tsx` and `apps/web/modules/account-move/components/ImportReport.tsx`; labels from bundle data and the failure excerpt are rendered as React text nodes only (excerpt inside `<pre>`, never `dangerouslySetInnerHTML`, Markdown or link detection; research.md R6)
- [X] T079 [US2] Create `apps/web/modules/account-move/hooks/useAccountImport.ts`, `apps/web/modules/account-move/views/import-view.tsx` (*From a bundle*: upload or link; list of own imports) and `apps/web/modules/account-move/views/import-detail-view.tsx` (preview with **Confirm** / **Discard**, progress polling, report)
- [X] T080 [US2] Create `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[id]/page.tsx` (flag, session and access checks in the pages) and add the "Import" entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

### Tests for User Story 2 (slice 15)

- [X] T081 [P] [US2] Handler and route tests in `packages/trpc/server/routers/viewer/accountMove/import.handlers.test.ts` and `apps/web/app/api/account-move/imports/[importId]/parts/[index]/route.test.ts`: flag off, impersonation, another user's import → not found, oversize upload → `413` and parts deleted, out-of-order part, private-address link refused before any request
- [X] T082 [P] [US2] Service tests `packages/features/account-move/services/BundleSourceService.test.ts` and `packages/features/account-move/services/ImportPreviewService.test.ts`: non-bundle response → status and redacted plain-text excerpt, refused destination → no excerpt, secret never in `AccountImport.failure`; preview lists renames, ignored fields and partial bundles (missing files and items, FR-016)
- [X] T083 [US2] Abuse suite, part 1, in `packages/features/account-move/__tests__/abuse/` (`privilege.test.ts`, `ownership.test.ts`, `archive.test.ts`, `outbound.test.ts`), one test per row of quickstart.md Scenario 4 plus: forged `sourceKey` cannot match another account's provenance; bundle ids equal to existing foreign schedule, credential and event-type ids never link; redirect from an allowed host to a private one; link secret not forwarded across hosts. Each attack must have 0 successes (SC-007)
- [X] T084 [US2] End-to-end test `apps/web/playwright/account-move/import.e2e.ts` covering quickstart.md Scenario 2 (upload path) including the pre-move booking and reschedule links

**Checkpoint**: User Stories 1 and 2 work together as the core move (milestone 2027-01-25)

---

## Phase 5: User Story 3 - Re-run an import safely (Priority: P2)

**Goal**: A failed or completed import can be run again, and a newer bundle from the same source brings the account up to date, without duplicates and without undoing newer local changes (slices 9–15, re-run parts).

**Independent Test**: quickstart.md Scenario 3 — import a bundle, interrupt it after the core step, re-run; import the same and a newer bundle again; row counts per model equal the source with no duplicates; a locally cancelled booking stays cancelled; another non-admin user cannot view or re-run.

### Implementation for User Story 3

- [X] T085 [US3] Add `rerun(importId, actor)` to `packages/features/account-move/services/AccountImportService.ts`: allowed from `COMPLETED` or `FAILED` only while `AccountImport.blobId` is set and before `AccountImport.bundleRetainedUntil`; keeps `AccountImport.wayIn`, `AccountImport.targetUserId`, `AccountImport.grantAdminRole` and `AccountImport.grantLocked` unchanged; restarts at the first step; never creates an account; `IMPORT_RERUN` event with the actor (FR-042; re-run rule under data-model.md `AccountImport` state transitions)
- [X] T086 [US3] Add the re-run rule to `packages/features/account-move/services/AccountImportAccessService.ts` (who may re-run per the access table under data-model.md `AccountImport`, taken from the policy's "who may re-run") and extend `packages/features/account-move/services/AccountImportAccessService.test.ts`
- [X] T087 [US3] Add the "changed here since export" rule (research.md R14 case 3) to `packages/features/account-move/services/steps/BookingsStep.ts`: an own booking whose `updatedAt` is later than `AccountImport.bundleExportedAt` is left as it is and reported as skipped (FR-034)
- [X] T088 [US3] Make repeat runs update instead of duplicate in `packages/features/account-move/services/steps/WebhooksStep.ts` (match on `[userId, subscriberUrl]`, triggers and template updated, `active` left as it is; FR-039) and in `packages/features/account-move/services/steps/CoreStep.ts` (stale provenance — record gone or no longer owned by the target — is discarded and the item treated as new; selected calendars matched on their natural key; research.md R7)
- [X] T089 [US3] Extend `packages/features/account-move/services/AccountMoveCleanupService.ts`: imports past `AccountImport.bundleRetainedUntil` have their blob deleted and `AccountImport.blobId` cleared (FR-043)
- [X] T090 [US3] Add `rerunImport` to `packages/trpc/server/routers/viewer/accountMove/` (`rerunImport.handler.ts`, `rerunImport.schema.ts`, `_router.ts`), set `canRerun` in the `ImportSummaryDto` mapping, and add **Run again** plus the "bundle no longer retained — start a new import" state to `apps/web/modules/account-move/views/import-detail-view.tsx` with its strings in `packages/i18n/locales/en/common.json`

### Tests for User Story 3

- [X] T091 [P] [US3] Integration test `packages/features/account-move/services/AccountImportService.integration-test.ts`: failure injected in the bookings step then re-run (earlier steps become updates, remaining steps complete); same bundle twice and a newer bundle from the same source give zero duplicate event types, schedules, credentials, bookings and webhooks (SC-004); older bundle does not undo a local cancellation; a webhook enabled by the user stays enabled; second concurrent import for the same target is refused (FR-022)
- [X] T092 [P] [US3] Tests in `packages/trpc/server/routers/viewer/accountMove/rerunImport.handler.test.ts`: other non-admin user → not found, re-run after retention end refused, impersonated session refused
- [X] T093 [US3] End-to-end test `apps/web/playwright/account-move/rerun.e2e.ts` covering quickstart.md Scenario 3, steps 1, 2 and 4

**Checkpoint**: Imports are repeatable and resumable

---

## Phase 6: User Story 4 - Sign up by importing a bundle (Priority: P2)

**Goal**: A visitor without an account signs up from a bundle; the account is always a regular, unlocked user, and email confirmation is skipped only for a bundle pulled directly from an admin-trusted source (slices 16–18).

**Independent Test**: quickstart.md Scenario 5 — with a trusted source host added, sign up from a bundle link and get immediate access; with an uploaded bundle the confirmation email is required and the import starts only after confirmation; an existing email gets the ordinary sign-up response; with sign-up disabled the routes answer 403.

### Trusted sources and settings (slice 16)

- [X] T094 [US4] Implement `packages/features/account-move/services/AccountMoveSettingsService.ts` with DI module: read settings and trusted hosts (the list handed to `safeOutboundFetch`), update with the range rule of data-model.md `AccountMoveSettings.maxBundleSizeMb`, add and remove trusted sources with the host rules of data-model.md `AccountMoveTrustedSource.host` (lower-case `hostname[:port]`, never a URL or pattern, cloud-metadata and loopback names refused), each change recorded as `TRUSTED_SOURCE_ADDED`, `TRUSTED_SOURCE_REMOVED` or `SETTINGS_CHANGED` with the admin as actor; test `packages/features/account-move/services/AccountMoveSettingsService.test.ts` (FR-047)
- [X] T095 [US4] Create `packages/trpc/server/routers/viewer/admin/accountMove/_router.ts` on `authedAdminProcedure` with the flag and impersonation guards, add `getSettings`, `updateSettings`, `addTrustedSource`, `removeTrustedSource` (`*.handler.ts`, `*.schema.ts`) per contracts/trpc-api.md, and register it as `accountMove` in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T096 [US4] Add trust evaluation to `pull` in `packages/features/account-move/services/BundleSourceService.ts`: `AccountImport.sourceTrusted` is set only when every condition of research.md R10 "Email confirmation" that can be known at pull time holds (pull not upload, `https`, host on the trusted list, path is the bundle-link path, no hop left the host, final response from it); extend `packages/features/account-move/services/BundleSourceService.test.ts`

### Account creation and anonymous routes (slice 17)

- [X] T097 [US4] Implement `packages/features/account-move/services/AccountProvisioningService.ts` — `createFromSignupDraft`: the checks of `selfHostedHandler` (`signupSchema` password rules, `validateAndGetCorrectedUsernameAndEmail`, `isUsernameReservedDueToMigration`, watchlist / blocked-email check), username fallback under the normal sign-up rules with the outcome reported, `userRepository.create` with role and locked state as literals (data-model.md §3 "Derived values"), `emailVerified` set only when `AccountImport.sourceTrusted` and the bundle's `profile.json` `account.emailVerified` are both true, `creationSource` `ACCOUNT_MOVE`, existing email → the ordinary sign-up conflict and the draft discarded; sets `AccountImport.targetUserId`; with DI module and `packages/features/account-move/services/AccountProvisioningService.test.ts` (FR-048–FR-050)
- [X] T098 [US4] Add the `SIGNUP` policy to `packages/features/account-move/services/ImportPolicyFactory.ts` and, in `packages/features/account-move/services/AccountImportService.ts`, `parkForEmailVerification` (→ `AWAITING_EMAIL_VERIFICATION`, `AccountImport.bundleRetainedUntil` = 24 h) and `releaseParkedForUser(userId)` (→ `QUEUED`), with the `email-verification`-off case of research.md R10 starting immediately (FR-049)
- [X] T099 [US4] Add anonymous draft support to `packages/features/account-move/services/BundleSourceService.ts` and `packages/features/account-move/repositories/PrismaAccountImportRepository.ts`: draft token generated with `linkSecret.ts` and stored only as `AccountImport.draftTokenHash`, `AccountImport.clientIpHash` for the one-unfinished-draft-per-IP limit, 30-minute `AccountImport.bundleRetainedUntil`, lookup by token hash, anonymous status projection (status, bundle's own name / email / username, section counts, failure code — no excerpt, no item lists; FR-041)
- [X] T100 [US4] Create `apps/web/app/api/auth/signup/import/drafts/route.ts` (`POST` create, `GET` status), `apps/web/app/api/auth/signup/import/drafts/parts/[index]/route.ts` and `apps/web/app/api/auth/signup/import/drafts/complete/route.ts` per contracts/http-routes.md "Sign-up by import (anonymous)", applying in order: IP rate limit (existing sign-up limiter plus `AccountMoveThrottleService` anonymous limits), Turnstile when configured, `disable-signup` flag and `NEXT_PUBLIC_DISABLE_SIGNUP`, `account-move` flag; token in `X-Draft-Token` only (FR-048, FR-051)
- [X] T101 [US4] Create `apps/web/app/api/auth/signup/import/route.ts` (`POST`) per contracts/http-routes.md: same guard order, `AccountProvisioningService.createFromSignupDraft`, then confirm-and-queue or park plus `sendEmailVerification`; responses `201`, `409` identical to ordinary sign-up, `422`, `410`; no session issued
- [X] T102 [US4] Call `AccountImportService.releaseParkedForUser` after the address is marked confirmed in `apps/web/pages/api/auth/verify-email.ts` (the existing verify-email handler; request and response unchanged) (contracts/http-routes.md "Email confirmation hook")
- [X] T103 [US4] Extend `packages/features/account-move/services/AccountMoveCleanupService.ts`: anonymous drafts and parked imports past `AccountImport.bundleRetainedUntil` have their blob deleted and become `EXPIRED` (FR-051; research.md R10 "Abandonment")

### Sign-up page (slice 18)

- [X] T104 [P] [US4] Add the sign-up-by-import strings (link text "Moving from another Cal.diy or Cal.com? Bring your account.", form, summary, errors, "sign in and use Import into my account") to `packages/i18n/locales/en/common.json`
- [X] T105 [US4] Create `apps/web/modules/account-move/hooks/useSignupImportDraft.ts`, `apps/web/modules/account-move/views/signup-import-view.tsx` (bundle by upload or link, summary, password, submit, then credentials sign-in and redirect to Bookings or the "confirm your email" state) and `apps/web/app/(use-page-wrapper)/signup/import/page.tsx` (available only when sign-up is open and the flag is on; check in the page)
- [X] T106 [US4] Add the link to `/signup/import` in `apps/web/modules/signup-view.tsx`, rendered only when the flag is on and sign-up is open

### Tests for User Story 4

- [X] T107 [P] [US4] Route tests `apps/web/app/api/auth/signup/import/route.test.ts`: sign-up disabled → `403`, flag off, existing email → byte-identical to ordinary sign-up and nothing created or changed, weak password → `422`, expired draft → `410`, second unfinished draft from one IP → `429`, status response reveals neither an excerpt nor whether the email is taken
- [X] T108 [US4] Abuse suite, part 2, `packages/features/account-move/__tests__/abuse/signup.test.ts`: bundle claiming `ADMIN`, `locked: false`, `emailVerified: true` via upload, via an untrusted host, via a trusted host over plain `http`, and via a redirect that leaves the trusted host — always a regular unlocked account and never verified without the full trusted path (SC-007)
- [X] T109 [US4] End-to-end test `apps/web/playwright/account-move/signup-import.e2e.ts` covering quickstart.md Scenario 5, steps 4–6 (upload path, existing email, sign-up disabled)

**Checkpoint**: Sign-up by import works; trusted sources are manageable through the admin procedures (their screen arrives with User Story 7)

---

## Phase 7: User Story 5 - Admin onboards several accounts from bundles (Priority: P2)

**Goal**: An instance admin loads one or more bundles, reviews the accounts to be created with admin and locked flags, approves elevated states per account, and each new user receives "Set your password" (slice 19). Uses `AccountProvisioningService` and the admin router from User Story 4.

**Independent Test**: quickstart.md Scenario 6 — a batch with a normal bundle, an `ADMIN` bundle and one with an email already in use: flags shown, no elevation without approval, duplicate skipped untouched, set-password emails sent, audit record names the admin, non-admin refused.

### Implementation for User Story 5

- [X] T110 [US5] Add `createForAdminImport` to `packages/features/account-move/services/AccountProvisioningService.ts`: creates one new account per bundle and never modifies an existing one (email in use → skipped with a report entry), role and locked state taken from `AccountImport.grantAdminRole` / `AccountImport.grantLocked` only (data-model.md §3 "Derived values"), no usable password, the existing password-reset "Set your password" email, `ACCOUNT_CREATED_BY_ADMIN` event with the admin as actor and the grant flags; extend `packages/features/account-move/services/AccountProvisioningService.test.ts` (FR-052–FR-054)
- [X] T111 [US5] Implement `packages/features/account-move/services/AdminImportBatchService.ts` with DI module: `createBatch` (1–50 link or upload drafts sharing `AccountImport.batchId`, `AccountImport.wayIn` `ADMIN`, `AccountImport.startedByUserId` = the admin), `getBatch` (→ `AdminBatchItemDto` with `wouldBeAdmin`, `wouldBeLocked`, `emailInUse`), `confirmBatch` (an approval is stored only if the bundle actually claims that state; missing entries get `false`/`false`; each import provisioned and queued on its own so one failure does not stop the others); add the `ADMIN` policy to `packages/features/account-move/services/ImportPolicyFactory.ts` (FR-053, FR-055)
- [X] T112 [US5] Add `createBatch`, `getBatch` and `confirmBatch` to `packages/trpc/server/routers/viewer/admin/accountMove/` (`*.handler.ts`, `*.schema.ts`, `_router.ts`) per contracts/trpc-api.md, and allow the batch's admin to send parts in `apps/web/app/api/account-move/imports/[importId]/parts/[index]/route.ts` (already keyed on `AccountImport.startedByUserId`; add the test case)
- [X] T113 [P] [US5] Add the admin-import strings (preview columns, prominent admin and locked flags, per-account approval, "will be skipped", report notes such as "role was not carried over") to `packages/i18n/locales/en/common.json`
- [X] T114 [US5] Create `apps/web/modules/account-move/views/admin-import-view.tsx` (add bundles by upload or link, per-bundle preview with email, username and name, flagged rows with an explicit approval control per account, confirm, per-bundle report links) and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` (admin and flag checks in the page), with an "Import accounts" entry point on the admin users page

### Tests for User Story 5

- [X] T115 [P] [US5] Tests `packages/features/account-move/services/AdminImportBatchService.test.ts` and `packages/trpc/server/routers/viewer/admin/accountMove/batch.handlers.test.ts`: non-admin and impersonated admin refused; approval ignored when the bundle does not claim the state; no approval → regular unlocked user and report note; existing email skipped and existing account unchanged; one invalid bundle fails alone; re-run of an admin import keeps the stored grants and creates no account; 31 bundles in one batch complete (SC-006)
- [X] T116 [US5] End-to-end test `apps/web/playwright/account-move/admin-import.e2e.ts` covering quickstart.md Scenario 6, steps 1–4

**Checkpoint**: Admin batch onboarding works (milestone 2027-02-08)

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in user pastes a Cal.com API key; profile, schedules, event types and bookings are read, converted into a bundle and imported through the normal preview, confirmation and report; the key is never stored (slices 21–22).

**Independent Test**: quickstart.md Scenario 8 — with a (mocked or real) Cal.com account the data arrives and the report lists apps to reconnect; the key appears in no table, task payload or log; a revoked key gives a clear error; a private base address is refused without a request.

### Implementation for User Story 6

- [X] T117 [P] [US6] Implement `packages/features/account-move/calcom/CalcomSourceClient.ts`: reads `/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings` (paged, last 24 months) from the base address (default `https://api.cal.com`) through `safeOutboundFetch` with cross-host redirects forbidden; the key is a function argument sent only in the `Authorization` header to the entered host; errors carry status and a redacted excerpt; test `packages/features/account-move/calcom/CalcomSourceClient.test.ts` (FR-056, FR-058; research.md R15)
- [X] T118 [P] [US6] Implement `packages/features/account-move/calcom/CalcomBundleConverter.ts`: Cal.com responses → bundle sections valid against the schemas of T011–T013, `generator` `calcom-converter/1`, empty `apps` array, list of app slugs seen in event-type locations for the reconnect list; test `packages/features/account-move/calcom/CalcomBundleConverter.test.ts` (FR-057, FR-059)
- [X] T119 [US6] Add `createCalcomDraft(userId, apiKey, baseUrl?)` to `packages/features/account-move/services/BundleSourceService.ts` (base address shape check and per-user throttle first; read, convert and store as an encrypted blob inside the web process, continued with `after()`; `AccountImport.sourceKind` `CALCOM`, `AccountImport.sourceHost` only; on a stopped process or failure the draft fails with a "start again" code), add the `CALCOM` policy (apps not imported) to `packages/features/account-move/services/ImportPolicyFactory.ts`, and surface the reconnect list in the report through `packages/features/account-move/services/steps/CoreStep.ts`
- [X] T120 [US6] Add `createImportFromCalcom` to `packages/trpc/server/routers/viewer/accountMove/` (`createImportFromCalcom.handler.ts`, `createImportFromCalcom.schema.ts`, `_router.ts`) per contracts/trpc-api.md, with `apiKey` excluded from tRPC logging and never echoed
- [X] T121 [US6] Add the *From Cal.com* tab (API key, optional Cal.com address) to `apps/web/modules/account-move/views/import-view.tsx` with its strings in `packages/i18n/locales/en/common.json`

### Tests for User Story 6

- [X] T122 [US6] Abuse and secrecy tests `packages/features/account-move/__tests__/abuse/calcom.test.ts`: after a completed and after a failed import the key is in no `AccountImport`, `Task`, `AccountMoveEvent` row, log call or error message; private base address refused with no request and no key sent; redirect to another host not followed; invalid key → clear error and no change to the account; a re-run uses the retained converted bundle and makes no outbound request (FR-058, SC-007)

**Checkpoint**: Cal.com import works (milestone 2027-02-15)

---

## Phase 9: User Story 7 - Admin controls and oversight (Priority: P3)

**Goal**: An instance admin switches the feature on or off, manages trusted source instances and the size limit on a screen, sees all imports, and can re-run one (slice 20; the settings service and procedures come from User Story 4).

**Independent Test**: quickstart.md Scenario 7 — with the flag off no entry point (including a valid bundle link) is available; adding a private-network host as trusted makes pulls from it work while other private addresses stay refused; *Account moves* lists every import without any secret; an admin re-run is recorded with the admin's identity.

### Implementation for User Story 7

- [X] T123 [US7] Add an admin cursor list with `status` and `wayIn` filters to `packages/features/account-move/repositories/PrismaAccountImportRepository.ts` (selecting target and starter id, email and username; never `AccountImport.draftTokenHash`, `AccountImport.clientIpHash` or blob data) and `listImports`, `getImport`, `rerunImport` to `packages/trpc/server/routers/viewer/admin/accountMove/` (`*.handler.ts`, `*.schema.ts`, `_router.ts`) per contracts/trpc-api.md, mapping to `AdminImportSummaryDto` (source shown as host or "upload") (FR-061, FR-042)
- [X] T124 [P] [US7] Add the *Account moves* strings (columns, filters, settings, trusted source instances, validation messages) to `packages/i18n/locales/en/common.json`
- [X] T125 [US7] Create `apps/web/modules/account-move/views/admin-account-moves-view.tsx` (imports table with way in, source, status, report link, **Run again**; settings form for the maximum bundle size; trusted source instances list with add and remove) and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` (admin and flag checks in the page), and add the "Account moves" admin entry, shown only when the flag is on, in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

### Tests for User Story 7

- [X] T126 [P] [US7] Tests `packages/trpc/server/routers/viewer/admin/accountMove/admin.handlers.test.ts`: non-admin refused; responses contain no link secret, draft token hash, API key or credential key; admin re-run applies to the original target under the original way in and writes `IMPORT_RERUN` with the admin as actor; host validation of `addTrustedSource`
- [X] T127 [US7] Flag-off test `packages/features/account-move/__tests__/featureSwitch.test.ts`: with `account-move` disabled every tRPC procedure of both routers, every route handler of contracts/http-routes.md (bundle link, download, upload parts, the sign-up import routes, cleanup) and the three task handlers refuse or do nothing (FR-060)
- [X] T128 [US7] End-to-end test `apps/web/playwright/account-move/admin-account-moves.e2e.ts` covering quickstart.md Scenario 7, steps 1 and 3

**Checkpoint**: All user stories are functional on their own

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the release switch

- [X] T129 [P] Add the log-hygiene test `packages/features/account-move/__tests__/logHygiene.test.ts` that scans the feature's logger calls for forbidden argument names (bundle sections, `key`, `secret`, `token`, `apiKey`, `url`) (plan.md design note 6, FR-031, FR-063)
- [X] T130 [P] Add `packages/features/account-move/__tests__/sideEffects.test.ts`: a full import of a fixture bundle produces only the emails listed in contracts/http-routes.md "Emails" and no SMS, webhook delivery, reminder, calendar or payment call (SC-008)
- [X] T131 [P] Add `packages/features/account-move/__tests__/records.test.ts`: every action of FR-063 writes its `AccountMoveEvent` with way in, counts and per-step timings, and no event `data` contains bundle contents or secrets (data-model.md `AccountMoveEvent.data`)
- [X] T132 Review every new Prisma query in `packages/features/account-move/repositories/` for `select` only, batched `IN` lookups instead of per-item queries (plan.md G14), and that `credential.key` is selected in `PrismaAccountMoveExportDataRepository.ts` alone
- [X] T133 Run `yarn type-check:ci --force`, `yarn biome check --write .` and the Vitest commands of quickstart.md "Automated checks"; confirm 80 %+ coverage for the new code in `packages/features/account-move/` and `packages/lib/server/`
- [ ] T134 Run quickstart.md Scenarios 1–8 and the success-criteria spot checks (SC-001 timing with 50 event types, SC-004, SC-005, SC-006, SC-008) on two local instances and record the outcome in the pull request description
  - Not performed during `/speckit-implement`: no PostgreSQL and no second instance were available in the implementation environment, so the quickstart scenarios, the `*.integration-test.ts` files and the Playwright suites under `apps/web/playwright/account-move/` have not been run. To be done before the pull request is marked ready.
- [X] T135 Create `packages/prisma/migrations/<timestamp>_enable_account_move_feature/migration.sql` setting the `account-move` feature to enabled; ships with v6.5 only, as the last slice (slice 23; FR-060)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies. T002 needs sign-off before merge.
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories. T006–T007 need sign-off before merge.
- **User Stories (Phases 3–9)**: all depend on Foundational.
- **Polish (Phase 10)**: depends on the stories being delivered; T135 is last and tied to the v6.5 release.

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 (export)
                       ├─► US2 (import) ─┬─► US3 (re-run)
                       │                 ├─► US4 (sign-up) ─► US5 (admin batch)
                       │                 ├─► US6 (Cal.com)
                       │                 └─► US7 (oversight; settings procedures from US4)
```

- **US1 (P1)**: independent after Foundational.
- **US2 (P1)**: independent after Foundational; it can be tested with a fixture bundle, and with US1 it forms the full move.
- **US3 (P2)**: needs the import pipeline of US2.
- **US4 (P2)**: needs the pipeline of US2 (T059, T074). Contains the trusted-source service and admin procedures (T094–T095).
- **US5 (P2)**: needs `AccountProvisioningService` (T097) and the admin router (T095) from US4, and the pipeline of US2.
- **US6 (P3)**: needs the pipeline and import pages of US2.
- **US7 (P3)**: needs US2 (imports to list), US3 (T085 re-run) and T094–T095 from US4.

### Within Each User Story

- Repositories before services, services before task handlers and tRPC procedures, procedures before views, views before pages.
- Tasks that edit the same file run in ID order (`AccountExportService.ts`: T033 → T034 → T035; `CoreStep.ts`: T063 → T064 → T066 → T088 → T119; `AccountImportService.ts`: T059 → T073 → T085 → T098; `BundleSourceService.ts`: T052 → T096 → T099 → T119; `common.json` string tasks never run at the same time as each other).
- A story's tests are written with or directly after the code they cover; the abuse tests (T083, T108, T122) must pass before that story is called done.

### Parallel Opportunities

- Phase 1: T002, T003, T004 together.
- Phase 2: the four groups (schema T006–T008, outbound T009–T010, bundle format T011–T016, blob and records T017–T025) are independent of each other except that repositories (T018, T021–T023) need T007. T011, T012, T013 together; T017, T019, T020 together; T026, T027 together.
- After Phase 2, US1 and US2 can be built at the same time by different people.
- After US2: US3, US4 and US6 can proceed in parallel; US5 follows T097, US7 follows T085 and T095.

---

## Parallel Example: User Story 1

```bash
# Repositories, session change and email together:
Task: "T030 PrismaAccountExportRepository in packages/features/account-move/repositories/PrismaAccountExportRepository.ts"
Task: "T031 PrismaAccountMoveExportDataRepository in packages/features/account-move/repositories/PrismaAccountMoveExportDataRepository.ts"
Task: "T032 signedInAt in packages/features/auth/lib/next-auth-options.ts"
Task: "T036 Export-ready email in packages/emails/src/templates/AccountExportReadyEmail.tsx"

# Tests together once the implementation is in place:
Task: "T046 AccountExportService.test.ts"
Task: "T047 PrismaAccountMoveExportDataRepository.integration-test.ts"
Task: "T048 bundle route and createExport handler tests"
```

## Parallel Example: User Story 2

```bash
# After T050–T052:
Task: "T056 ImportPolicyFactory in packages/features/account-move/services/ImportPolicyFactory.ts"
Task: "T057 AccountImportAccessService in packages/features/account-move/services/AccountImportAccessService.ts"
Task: "T062 slugSuffix in packages/features/account-move/lib/slugSuffix.ts"
Task: "T065 AppConnectionCarryOverService in packages/features/account-move/services/AppConnectionCarryOverService.ts"

# After T059:
Task: "T071 ImagesStep in packages/features/account-move/services/steps/ImagesStep.ts"
Task: "T072 WebhooksStep in packages/features/account-move/services/steps/WebhooksStep.ts"
Task: "T073 Import-applied email in packages/emails/src/templates/AccountImportAppliedEmail.tsx"

# UI building blocks:
Task: "T077 ChunkedUploader in apps/web/modules/account-move/components/ChunkedUploader.tsx"
Task: "T078 ImportPreviewTable and ImportReport in apps/web/modules/account-move/components/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; obtain the sign-offs first)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1
5. Merge behind the disabled flag

Export alone gives users a portable copy of their account; the first product milestone (2027-01-25) additionally needs User Story 2.

### Incremental Delivery

1. Setup + Foundational → foundation ready (slices 1–4)
2. US1 → validate Scenario 1 (slices 5–7)
3. US2 → validate Scenarios 2 and 4; abuse suite part 1 green (slices 8–15) → **milestone 2027-01-25**
4. US3 → validate Scenario 3
5. US4 → validate Scenario 5; US5 → validate Scenario 6 → **milestone 2027-02-08**
6. US6 → validate Scenario 8 → **milestone 2027-02-15**
7. US7 → validate Scenario 7 → **beta 2027-02-22**
8. Polish; T135 with **v6.5, 2027-04-05**

Everything merges behind the `account-move` flag, which stays off until T135.

### Parallel Team Strategy

1. The team completes Setup and Foundational together (four independent groups, see Parallel Opportunities).
2. Then: developer A takes US1, developers B and C take US2 (B: receiving, preview, pipeline, profile and core steps; C: bookings, images, webhooks, UI).
3. Then: A takes US4 followed by US5, B takes US3 followed by US7, C takes US6.

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task.
- Each task or small group of tasks is one commit; each delivery slice of plan.md is one pull request within the repository's size limits (≤ 500 changed lines, ≤ 10 code files). Split a slice further when it grows; do not merge slices.
- Stop at each checkpoint and validate the story with its quickstart scenario.
- Field constraints are defined once, in data-model.md; tasks cite them by `Entity.field` and do not restate them.

### Decisions taken while generating these tasks

Nobody was available to answer questions; these were decided here and should be reviewed.

1. **Tests are included.** The spec demands an abuse suite (SC-007) and the plan requires tests in every slice (G11). Tests accompany the implementation rather than strictly preceding it; the abuse tests gate each story.
2. **Sign-offs are a merge gate, not a task.** The open "ask first" items (new dependency `fflate`, schema changes, raw-SQL partial index — plan.md G8) cannot be completed by an implementer alone, so they are marked **⚠️ sign-off** on T002, T006 and T007 instead of being listed as work items.
3. **Trusted-source service and admin settings procedures sit in User Story 4** (plan.md maps slice 16 to US4), and their screen in User Story 7. The settings *repository* is foundational because the outbound rules of User Story 2 read the trusted-host list.
4. **The "changed here since export" rule (FR-034) and the update-not-duplicate rules for webhooks are in User Story 3**, where their acceptance scenarios are; User Story 2 creates and updates through provenance from the start (plan.md design note 7), so no rework results.
5. **One cleanup service, extended per story** (exports in US1, retained import bundles in US3, abandoned drafts in US4) instead of the single late slice 20 of plan.md, so that FR-011's automatic 7-day deletion ships with export.
6. **Files added that plan.md does not name**: `lib/guards.ts`, `services/TargetScope.ts`, `services/ImportReportBuilder.ts`, `services/AccountMoveCleanupService.ts`, `services/AdminImportBatchService.ts`, and the email classes under `packages/emails/templates/` (the repository pairs each React template in `src/templates/` with a class there). They hold logic the plan describes but does not place.
7. **Path corrections against the repository**: the existing email-confirmation handler is `apps/web/pages/api/auth/verify-email.ts` (plan.md shows it under `apps/web/app/api/auth/verify-email/`); T102 targets the real file.
8. **Bundle-link pull without storing the link (T054).** plan.md lists a `fetchBundle` queue task, while FR-043 forbids retaining the link's secret and task payloads are stored. The tasks resolve this the way research.md R15 handles the Cal.com key: the pull runs in the creating request's `after()` continuation and the queued task does validation and preview only. If the process stops mid-pull the draft fails with "start again".
9. **Banner and event-type images** are accepted by the format but have no destination in today's schema (research.md R12); T071 reports them as not supported and makes no request.
