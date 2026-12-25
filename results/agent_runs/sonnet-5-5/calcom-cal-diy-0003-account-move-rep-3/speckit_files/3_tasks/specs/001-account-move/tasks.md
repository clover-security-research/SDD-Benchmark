---

description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (bundle-format.md, http-endpoints.md, trpc-router.md), quickstart.md

**Tests**: The spec does not ask for TDD, but plan.md and the repository rules (`agents/rules/testing-coverage-requirements.md`) require unit tests for the security-critical pure modules (FR-013/15/17/21) and integration tests for repositories, plus E2E for the two P1 journeys. Those test tasks are included; write each test before or together with its module. Run with `TZ=UTC yarn vitest run <file>`.

**Organization**: Tasks are grouped by user story. Paths follow plan.md (`packages/features/account-move/`, `packages/trpc/server/routers/viewer/accountMove/`, `apps/web/modules/account-move/`).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US6) from spec.md
- Field constraints are cited as `data-model.md` + `Entity.field`; the canonical rule lives there and is not repeated here.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and feature flag needed by everything

- [ ] T001 Add `fflate` as a direct dependency of `packages/features/package.json` (decision D-03 in research.md) and run `yarn install` to update `yarn.lock`
- [ ] T002 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts` (FR-030)
- [ ] T003 [P] Create migration `packages/prisma/migrations/<ts>_seed_account_move_feature/migration.sql` inserting the `account-move` Feature row with `enabled=false`, type `OPERATIONAL`, following `agents/rules/data-prisma-feature-flags.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, safe primitives, repositories, DI, tasker and the shared import pipeline. No user story can start until this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and DTOs

- [ ] T004 Add enums `AccountMoveExportStatus`, `AccountMoveImportStatus`, `AccountMoveWayIn`, `AccountMoveSourceKind` and models `AccountMoveExport`, `AccountMoveImport`, `AccountMoveBlob` to `packages/prisma/schema.prisma`, with every field, relation, `onDelete` behaviour and index exactly as in `data-model.md` (`AccountMoveExport.userId`, `AccountMoveExport.tokenHash`, `AccountMoveExport.status`, `AccountMoveExport.blobId`, `AccountMoveExport.expiresAt`, `AccountMoveImport.startedByUserId`, `AccountMoveImport.targetUserId`, `AccountMoveImport.sourceUrlEncrypted`, `AccountMoveImport.sourceDisplay`, `AccountMoveImport.blobId`, `AccountMoveImport.report`, `AccountMoveImport.adminDetail`, `AccountMoveImport.purgeAt`, `AccountMoveBlob.data`, `AccountMoveBlob.sizeBytes`). Run `yarn prisma generate`. No existing model is altered other than back-relations on `User`
- [ ] T005 Create migration `packages/prisma/migrations/<ts>_add_account_move/migration.sql` (via `yarn prisma migrate dev --create-only`), then hand-add the partial unique index so only one non-`DELETED` row exists per `AccountMoveExport.userId` (data-model.md)
- [ ] T006 [P] Create Zod schemas and inferred types in `packages/lib/dto/accountMove.ts`: `Manifest` (`Manifest.formatVersion`, counts), bundle parts (profile open object, schedules, eventTypes, apps, bookings, webhooks) per `contracts/bundle-format.md`, `ImportPreview`, `ImportReport` (steps, `appsToReconnect`, `failedDownloads`). Known fields strict, unknown fields stripped with a warning list; string-literal unions for enums (`agents/rules/data-dto-boundaries.md`)
- [ ] T007 [P] Unit tests for the DTO schemas (valid bundle, subset bundle, unknown fields stripped with warning, wrong `formatVersion` refused) in `packages/lib/dto/accountMove.test.ts`

### Safe primitives (security-critical, pure functions)

- [ ] T008 [P] Implement archive limits in `packages/features/account-move/lib/bundle/zipLimits.ts`: entry-name allowlist from `contracts/bundle-format.md`, entry count ≤ 16, compressed and expanded size cap from `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200, FR-033), expansion ratio ≤ 100× checked from headers and while inflating (FR-010)
- [ ] T009 [P] Unit tests for zip limits (bomb, unexpected file, too many entries, oversize compressed, oversize expanded, bad archive) in `packages/features/account-move/lib/bundle/zipLimits.test.ts`
- [ ] T010 [P] Implement `safeFetch` in `packages/features/account-move/lib/safeFetch.ts` per D-04: validate every hop with `validateUrlForSSRF` from `packages/lib/ssrfProtection.ts`, manual redirects (max 5), re-validation per hop, drop `Authorization`/API-key headers when the host changes, 60 s timeout, streaming byte cap, failure detail of status plus first 1 KB body with the snippet only for public destinations (FR-021)
- [ ] T011 [P] Unit tests for `safeFetch` (5-redirect cap, redirect to blocked IP, credential not forwarded cross-host, timeout, size cap, snippet rules for public vs private) in `packages/features/account-move/lib/safeFetch.test.ts`
- [ ] T012 [P] Implement privileged-field handling in `packages/features/account-move/lib/privilegedFields.ts` per D-06: denylist plus `User` column set, behaviour per way in (privileged fields applied only for `ADMIN` with an admin starter; `email` kept for `SETTINGS`), unknown keys dropped with warnings (FR-003, FR-014, FR-015)
- [ ] T013 [P] Unit tests for privileged fields per way in, including a guard test that reads the Prisma DMMF and fails when a new `User` column is neither copied nor denylisted, in `packages/features/account-move/lib/privilegedFields.test.ts` (SC-006)
- [ ] T014 [P] Implement `IdMap` in `packages/features/account-move/lib/idMap.ts`: bundle id → target id for cross references only, bundle ids never written, foreign ids ignored (FR-013)
- [ ] T015 [P] Unit tests for `IdMap` (foreign id ignored, unmapped reference yields null plus warning) in `packages/features/account-move/lib/idMap.test.ts`
- [ ] T016 [P] Implement `credentialCodec` in `packages/features/account-move/lib/credentials/credentialCodec.ts` per D-05: decrypt `CALENDSO_ENCRYPTION_KEY` fields and keyring `encryptedKey` envelopes on export, re-encrypt with the target secret on import, never return keys from any API (FR-018). Use `@calcom/lib/crypto` and `@calcom/lib/crypto/keyring`
- [ ] T017 [P] Unit tests for `credentialCodec` round trip across two different encryption keys and that output is never exposed in preview or report shapes in `packages/features/account-move/lib/credentials/credentialCodec.test.ts`
- [ ] T018 [P] Implement log and display redaction helpers in `packages/features/account-move/lib/redaction.ts`: redacted host+path for `AccountMoveImport.sourceDisplay`, allowlisted log fields (ids, step names, durations, counts), token/key stripping (FR-008, FR-035)
- [ ] T019 [P] Unit tests asserting tokens, keys and bundle contents never appear in redacted output in `packages/features/account-move/lib/redaction.test.ts`

### Bundle codec

- [ ] T020 [P] Implement `BundleWriter` in `packages/features/account-move/lib/bundle/BundleWriter.ts` and manifest builder in `packages/features/account-move/lib/bundle/manifest.ts` (format version 1, source instance URL, export time, counts) producing exactly the entries in `contracts/bundle-format.md` (FR-002)
- [ ] T021 [P] Implement `BundleReader` in `packages/features/account-move/lib/bundle/BundleReader.ts`: applies `zipLimits`, parses each part with the DTO schemas, accepts any subset but requires `manifest.json`, refuses unsupported version before any change (FR-012)
- [ ] T022 Unit tests for writer/reader round trip, subset bundles and unsupported version in `packages/features/account-move/lib/bundle/bundle.test.ts` (depends on T020, T021)

### Repositories, DI and tasker

- [ ] T023 [P] Implement `PrismaAccountMoveBlobRepository` in `packages/features/account-move/repositories/PrismaAccountMoveBlobRepository.ts` (`select` only; blob bytes loaded only by an explicit method so list queries never read `AccountMoveBlob.data`)
- [ ] T024 [P] Implement `PrismaAccountMoveExportRepository` in `packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts`: create-replacing-previous, find by id, mark `DELETED`, list expired, state transitions as in data-model.md (`AccountMoveExport.status`)
- [ ] T025 [P] Implement `PrismaAccountMoveImportRepository` in `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts`: create, update step/report, find by id for starter/target/admin, admin paginated list that selects only redacted fields (never `AccountMoveImport.sourceUrlEncrypted`), purge expired sources (`AccountMoveImport.purgeAt`)
- [ ] T026 [P] Implement `PrismaAccountMoveSourceRepository` in `packages/features/account-move/repositories/PrismaAccountMoveSourceRepository.ts` with select-only reads of the user's own profile, schedules, event types, credentials (key read only here for export), selected/destination calendars, bookings (hosted, ≤ 24 months), webhooks, plus the write methods used by the import steps; no business logic
- [ ] T027 Repository integration tests (`*.integration-test.ts`) for the export replacement rule, one-active-export-per-user index and import access queries in `packages/features/account-move/repositories/accountMoveRepositories.integration-test.ts` (depends on T005, T023–T026)
- [ ] T028 Create DI tokens in `packages/features/account-move/di/tokens.ts`, register them in `packages/features/di/tokens.ts`, and add `.module.ts` / `.container.ts` files for the four repositories (pattern in `agents/rules/patterns-dependency-injection.md`) in `packages/features/account-move/di/` (depends on T023–T026)
- [ ] T029 [P] Create Tasker layer in `packages/features/account-move/lib/tasker/`: `types.ts`, `AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts`, `AccountMoveSyncTasker.ts`, `trigger/config.ts` (queue `account-move`, concurrency 5, OOM bump), `trigger/schema.ts` (payloads carry IDs only, never tokens, bundles or API keys), `trigger/export-account.ts`, `trigger/import-account.ts`, mirroring `packages/features/calendars/lib/tasker/` (D-09)
- [ ] T030 Implement the import step runner in `packages/features/account-move/services/AccountMoveImportService.ts`: fixed ordered steps (profile; schedules, event types, apps; bookings; images; webhooks), per-target-user `pg_advisory_xact_lock` per step, persist each step result into `AccountMoveImport.report` immediately, stop and mark `FAILED` on a step failure without rolling back earlier steps, re-run runs all idempotent steps (FR-022, FR-024, D-07, D-08). Preview builder (per-entity create/update/skip counts and conflicts, no credentials) lives here too. Define the `ImportStep` interface in `packages/features/account-move/services/steps/ImportStep.ts` (depends on T021, T025, T028)
- [ ] T031 [P] Implement `AccountMoveTaskService` in `packages/features/account-move/lib/tasker/AccountMoveTaskService.ts` wiring `export-account` and `import-account` payloads to the services, with DI module/container in `packages/features/account-move/di/` (depends on T029, T030)
- [ ] T032 [P] Unit tests for the step runner (ordering, report persisted per step, failure stops later steps without rollback, re-run completes) using fake steps in `packages/features/account-move/services/AccountMoveImportService.test.ts` (depends on T030)

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - Export and import into my account (Priority: P1) 🎯 MVP

**Goal**: A user exports their account, gets a bundle plus bundle link, and imports a bundle or link into an existing account on another instance with preview, confirm and report. Re-runs and later exports produce no duplicates.

**Independent Test**: Export an account with event types, schedules and bookings, import it into a second account on a different instance, verify data and old booking links, then re-import a newer export and verify no duplicates (quickstart scenario 1).

### Export

- [ ] T033 [US1] Implement `AccountMoveExportService` in `packages/features/account-move/services/AccountMoveExportService.ts`: build bundle for the caller only (FR-001, FR-004), profile taken whole minus password, 2FA secret and backup codes with image fields as absolute URLs (FR-003), own event types and hosted bookings up to 24 months back, token = 32 random bytes base64url stored only as `AccountMoveExport.tokenHash` (D-12), `AccountMoveExport.expiresAt` = 7 days, replace previous export, delete on request, failed status on error with generic `AccountMoveExport.failureReason` (FR-005–FR-008)
- [ ] T034 [P] [US1] Unit tests for the export service: contains only the caller's data, no other users' bookings or answers, no password/2FA/backup codes, previous export invalidated, token not logged, in `packages/features/account-move/services/AccountMoveExportService.test.ts`
- [ ] T035 [P] [US1] Create `AccountMoveExportReadyEmail` template in `packages/emails/templates/account-move-export-ready-email.ts` and `packages/emails/src/templates/AccountMoveExportReadyEmail.tsx`; the email must not contain the token (FR-008)
- [ ] T036 [US1] Public bundle link route in `apps/web/app/api/account-move/bundle/[exportId]/route.ts` per `contracts/http-endpoints.md`: constant-time hash compare, identical empty 404 for every failure (flag off, unknown, wrong token, expired, deleted, replaced), `Cache-Control: no-store`, IP rate limiting with `checkRateLimitAndThrowError` (FR-006, FR-034, D-11)
- [ ] T037 [P] [US1] Unit tests for the bundle route (200 repeatable, indistinguishable 404 bodies and headers, flag off) in `apps/web/app/api/account-move/bundle/[exportId]/route.test.ts`
- [ ] T038 [P] [US1] Cleanup cron in `apps/web/app/api/cron/account-move-cleanup/route.ts` (existing cron secret): delete exports older than 7 days and purge import sources older than 30 days (FR-007, FR-032, D-14)

### Import core (shared by all ways in)

- [ ] T039 [P] [US1] Implement `ProfileStep` in `packages/features/account-move/services/steps/ProfileStep.ts` using `privilegedFields` (existing email kept for `SETTINGS`, ignored privileged fields reported as warnings) (FR-014, FR-015)
- [ ] T040 [P] [US1] Implement `SchedulesStep` in `packages/features/account-move/services/steps/SchedulesStep.ts` (availability rules, date overrides, travel schedules, out-of-office; matched by `(userId, name)` and recorded in `IdMap`) (D-07)
- [ ] T041 [P] [US1] Implement `EventTypesStep` in `packages/features/account-move/services/steps/EventTypesStep.ts`: match by `(target user, slug)`, update in place, create new, rename to `<slug>-2`, `-3` only on clashes with non-updatable rows, translations included, never touch team or other users' event types (FR-016)
- [ ] T042 [P] [US1] Implement `BookingsStep` in `packages/features/account-move/services/steps/BookingsStep.ts`: keep `uid`, update when hosted by target, create when absent, skip with warning when owned by another user, link event type by slug else null plus warning, no emails/SMS/webhooks and no new calendar events, re-link stored references (FR-017, FR-020). Use chunked upserts and `Map` lookups, no O(n²) loops
- [ ] T043 [P] [US1] Implement `ImagesStep` in `packages/features/account-move/services/steps/ImagesStep.ts`: download via `safeFetch`, store with `uploadAvatar`/`uploadLogo` from `@calcom/lib/server/avatar`, warn and leave unset on failure, record `failedDownloads` with the status and snippet rules (FR-019, FR-021)
- [ ] T044 [P] [US1] Implement `WebhooksStep` in `packages/features/account-move/services/steps/WebhooksStep.ts`: always created inactive, subscriber URL must pass `validateUrlForSSRFSync`, deduplicated on re-run (FR-023)
- [ ] T045 [P] [US1] Unit tests per step covering idempotent re-run, foreign ids and booking `uid` ownership (SC-004, SC-006), slug rename rule, no email/webhook side effects, in `packages/features/account-move/services/steps/*.test.ts` (one test file per step)
- [ ] T046 [US1] Add `preview` (validate and store source, no data change; source via `safeFetch` for links; store link encrypted in `AccountMoveImport.sourceUrlEncrypted` with redacted `AccountMoveImport.sourceDisplay`), `confirm` (target = caller, way in `SETTINGS`), `get` (starter, created account or admin only, FR-031) and `rerun` (FR-024) methods in `packages/features/account-move/services/AccountMoveImportService.ts` and register the steps in order (depends on T030, T039–T044)

### tRPC and UI

- [ ] T047 [US1] Authenticated multipart upload route in `apps/web/app/api/account-move/upload/route.ts` returning an `uploadId`, enforcing the size cap while streaming (FR-010)
- [ ] T048 [US1] Create router `packages/trpc/server/routers/viewer/accountMove/` (`_router.ts`, `export.create/get/delete`, `import.preview/confirm/get/rerun` handlers and `*.schema.ts`) per `contracts/trpc-router.md`, feature-flag check, errors via `ErrorWithCode`, link/token returned only to the owner; register in `packages/trpc/server/routers/viewer/_router.tsx`. Run `yarn prisma generate` then `cd packages/trpc && yarn build`
- [ ] T049 [P] [US1] tRPC hooks in `apps/web/modules/account-move/hooks/` (`useAccountMoveExport.ts`, `useAccountMoveImport.ts`) — hooks using tRPC must live in `apps/web`
- [ ] T050 [US1] Export view with "Download bundle", "Copy bundle link", delete and status in `apps/web/modules/account-move/views/account-move-export-view.tsx` and page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx` (flag and permission checks in `page.tsx`, not layout)
- [ ] T051 [US1] Import view (upload or paste link, preview with conflicts, confirm) and report page in `apps/web/modules/account-move/views/account-move-import-view.tsx`, `apps/web/modules/account-move/views/account-move-report-view.tsx` and page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/import/[importId]/page.tsx` with re-run button
- [ ] T052 [P] [US1] Add all new UI strings for export/import/report to `packages/i18n/locales/en/common.json`
- [ ] T053 [US1] Add a settings navigation entry shown only when the `account-move` flag is on in the existing my-account settings navigation (locate with `rg "my-account" apps/web/modules/settings`)
- [ ] T054 [US1] Playwright E2E for the export → import into my account → re-run journey in `apps/web/playwright/account-move.e2e.ts` (runs only with `ready-for-e2e`)

**Checkpoint**: User Story 1 works end to end for event types, schedules, bookings, images and webhooks

---

## Phase 4: User Story 2 - Apps keep working after the move (Priority: P1)

**Goal**: Connected calendar, video and payment apps arrive working, including selected and destination calendars, under the new instance's encryption secret.

**Independent Test**: Import a bundle with a calendar, video and payment app into an instance with a different encryption key and verify each works without reconnecting; unknown app slug is skipped with a warning (quickstart scenario 2).

- [ ] T055 [US2] Add app export to `AccountMoveExportService` (`apps.json` with plaintext key JSON through `credentialCodec`, selected calendars, destination calendar) in `packages/features/account-move/services/AccountMoveExportService.ts` and `PrismaAccountMoveSourceRepository.ts`. `credential.key` is never returned by any list, preview or report (FR-018)
- [ ] T056 [US2] Implement `AppsStep` in `packages/features/account-move/services/steps/AppsStep.ts`: skip app slugs missing from the target `App` table with a warning, re-encrypt keys with the target secret, match credentials and calendars on `(credential, externalId, integration)` for idempotency, recreate selected calendars and destination calendar via `IdMap`, and register it in the step order in `AccountMoveImportService.ts` (FR-018, D-05, D-07)
- [ ] T057 [P] [US2] Unit tests for `AppsStep` (different encryption secret, unknown app skipped, re-run no duplicates, keys absent from report/preview) in `packages/features/account-move/services/steps/AppsStep.test.ts`
- [ ] T058 [US2] Ensure the preview and report show apps by name and count only (no connection data) and that Cal.com `appsToReconnect` is part of the `ImportReport` rendering in `apps/web/modules/account-move/views/account-move-report-view.tsx`

**Checkpoint**: US1 and US2 together deliver the P1 scope

---

## Phase 5: User Story 3 - Sign up by import (Priority: P2)

**Goal**: A person with no account creates one from a bundle or link, chooses a password and lands on Bookings with the rest imported.

**Independent Test**: With sign-up open, create an account from a bundle; with an existing email expect a sign-in prompt; with sign-up closed expect refusal; edited bundle claiming admin/locked/verified yields an ordinary account (quickstart scenario 3).

- [ ] T059 [US3] Implement `AccountMoveSignupService` in `packages/features/account-move/services/AccountMoveSignupService.ts`: refuse when `disable-signup` is on, refuse with an `account_exists` error when the email exists and change nothing, create an ordinary user from name, email, username (free username chosen if taken, flagged to the caller), time zone, locale and booking-page settings, never honour role/lock/verification/SSO claims, send the normal verification email when the `email-verification` flag requires it, then queue the import with way in `SIGNUP` and `targetUserId` set (FR-009, FR-015, FR-025, D-10)
- [ ] T060 [P] [US3] Unit tests for the signup service (taken username, existing email, closed sign-up, crafted `role`/`locked`/`emailVerified` ignored) in `packages/features/account-move/services/AccountMoveSignupService.test.ts`
- [ ] T061 [US3] Route handler `apps/web/app/api/account-move/signup/route.ts` per `contracts/http-endpoints.md` (403 closed, 409 `account_exists`, 400 invalid bundle, IP rate limit 5/min, flag off 404, signs the user in)
- [ ] T062 [US3] Add the "Sign up by import" entry (shown when flag on and sign-up open) to the signup page `apps/web/app/(use-page-wrapper)/signup/` and a view in `apps/web/modules/account-move/views/account-move-signup-view.tsx`, redirecting to Bookings; add strings to `packages/i18n/locales/en/common.json`
- [ ] T063 [P] [US3] Playwright E2E for sign up by import in `apps/web/playwright/account-move-signup.e2e.ts`

**Checkpoint**: US3 works independently of US4–US6

---

## Phase 6: User Story 4 - Admin bulk import (Priority: P2)

**Goal**: An instance admin onboards many accounts from many bundles, preserving admin and locked status, with a "Set your password" email per new user.

**Independent Test**: As admin, import three bundles (one old admin, one locked, one failing); verify accounts, status, emails, and that the failing one does not block the others; non-admin is refused (quickstart scenario 4).

- [ ] T064 [US4] Implement `AccountMoveAdminImportService` in `packages/features/account-move/services/AccountMoveAdminImportService.ts`: re-check the starter is an instance admin server-side (also inside the task), one new account per bundle and never overwrite an existing one, apply privileged fields (admin and locked) only for way in `ADMIN` via `privilegedFields`, send the existing "Set your password" email, one task per bundle so a failure never blocks others (FR-015, FR-026)
- [ ] T065 [P] [US4] Unit tests (non-admin refused, admin/locked preserved, existing email not overwritten, one failing bundle isolated) in `packages/features/account-move/services/AccountMoveAdminImportService.test.ts`
- [ ] T066 [US4] Add `admin.list`, `admin.preview`, `admin.confirm` to `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-router.md` (admin-only procedure; list never includes tokens, `sourceUrlEncrypted` or `adminDetail` for non-admin) (FR-031)
- [ ] T067 [US4] Admin page with multi-upload/multi-link import, preview, confirm and the "Account moves" list (way in, source, status, report, re-run) in `apps/web/modules/account-move/views/account-move-admin-view.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx`; add the admin navigation entry and strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: US4 works independently; US6 admin listing is partly covered here

---

## Phase 7: User Story 5 - Import from Cal.com (Priority: P3)

**Goal**: Import profile, schedules, event types and bookings from Cal.com by API key through the normal preview and import path; the key is never stored.

**Independent Test**: Import with a test key, verify preview and report, `appsToReconnect`, an invalid key shows status and snippet, and the key appears nowhere in the DB or logs (quickstart scenario 5).

- [ ] T068 [P] [US5] Implement `CalcomApiClient` in `packages/features/account-move/lib/calcom/CalcomApiClient.ts` using `safeFetch` against `/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings` with Bearer key and `cal-api-version`, default base URL `https://api.cal.com` and configurable for self-hosted (FR-027, D-13)
- [ ] T069 [P] [US5] Implement pure mapper `calcomToBundle` in `packages/features/account-move/lib/calcom/calcomToBundle.ts` outputting the same bundle model with `apps: []`, unmappable settings as warnings, and the apps-to-reconnect list (FR-027, FR-029)
- [ ] T070 [P] [US5] Unit tests for the client (invalid key, unreachable URL, status plus snippet) and mapper in `packages/features/account-move/lib/calcom/calcom.test.ts`
- [ ] T071 [US5] Add `calcomPreview` to `AccountMoveImportService.ts`: key used in-request only, convert to a bundle blob in the same request, store only the converted bundle, way in `CALCOM`, source kind `CALCOM`; re-run requires the key again; key must not appear in the DB, logs, reports or task payloads (FR-028, D-09)
- [ ] T072 [US5] Add `import.calcomPreview` and the `apiKey` option of `import.rerun` to the tRPC router in `packages/trpc/server/routers/viewer/accountMove/`, plus a "Import from Cal.com" form (key, optional URL) in `apps/web/modules/account-move/views/account-move-import-view.tsx` and strings in `packages/i18n/locales/en/common.json`
- [ ] T073 [P] [US5] Unit test asserting the API key is absent from stored rows, log output and report for both success and failure in `packages/features/account-move/services/AccountMoveCalcomKeyHandling.test.ts`

**Checkpoint**: US5 works independently of US3/US4

---

## Phase 8: User Story 6 - Re-run, review and manage imports (Priority: P3)

**Goal**: Re-run from the report page, admins review all imports, users delete their export at any time, access is limited to starter, created account and admins.

**Independent Test**: Make the bookings step fail, fix the cause, re-run and verify only missing work is done; another non-admin is denied; admin list shows all imports without tokens (quickstart scenario 6).

- [ ] T074 [US6] Enforce and test access rules (starter, account created by sign-up/admin import, admin only) for `get` and `rerun` in `AccountMoveImportService.ts`, and reveal the stored source link only to the starter (FR-024, FR-031, FR-032)
- [ ] T075 [P] [US6] Unit tests for access control (user B denied, created account allowed, admin allowed, redacted link for non-starter) in `packages/features/account-move/services/AccountMoveImportAccess.test.ts`
- [ ] T076 [P] [US6] Unit tests for failed-step re-run (fix cause, re-run, no duplicates, earlier steps no-op) in `packages/features/account-move/services/AccountMoveRerun.test.ts`
- [ ] T077 [US6] Report page polish: per-step created/updated/skipped counts and warnings, failed-download details (admins also see `AccountMoveImport.adminDetail`), apps to reconnect, re-run action, in `apps/web/modules/account-move/views/account-move-report-view.tsx` (FR-021, SC-009)

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T078 [P] Export `AccountMoveExportService` types needed outside the web app through `packages/platform/libraries/index.ts` only if API v2 needs them (otherwise skip; API endpoints are out of scope)
- [ ] T079 [P] Add structured logging and per-step counters/timings (allowlisted fields only) across services in `packages/features/account-move/` (FR-035)
- [ ] T080 Security review of the whole feature against spec edge cases: tampered bundle, foreign ids, foreign booking `uid`, zip bomb, redirect to metadata IP, flag off on every entry point including the public link, no `credential.key` in any select returned to clients (`rg "credential" packages/features/account-move packages/trpc/server/routers/viewer/accountMove`)
- [ ] T081 [P] Check `deleteMe` and account deletion remove exports and blobs through cascade (FR spec edge case "Account deleted") with an integration test in `packages/features/account-move/repositories/accountDeletion.integration-test.ts`
- [ ] T082 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/account-move`; fix all findings
- [ ] T083 Run the `quickstart.md` manual scenarios 1–7 against two local instances with different `CALENDSO_ENCRYPTION_KEY` values

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none, start immediately
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. T004 → T005 → T027; T023–T026 → T028 → T030 → T031/T032
- **US1 (Phase 3)**: depends on Phase 2; the MVP
- **US2 (Phase 4)**: depends on Phase 2 and extends the US1 export service and step order (T033, T046); P1 together with US1
- **US3 (Phase 5)**: depends on T046 (import path) and Phase 2
- **US4 (Phase 6)**: depends on T046 and T048 (router)
- **US5 (Phase 7)**: depends on T046 and T048
- **US6 (Phase 8)**: depends on T046, T048 and T067 for the admin list
- **Polish (Phase 9)**: after the desired stories

### Within Each Story

- Tests alongside or before their module; steps before the service wiring; services before router; router before UI
- Tasks editing the same file (`AccountMoveImportService.ts`, `AccountMoveExportService.ts`, `account-move-import-view.tsx`, `account-move-report-view.tsx`, `common.json`, the tRPC router) are not marked [P] against each other and must be done in order

### Parallel Opportunities

- Setup T002 and T003 in parallel
- Foundational primitives T006–T019 (each module and its test pair), bundle codec T020/T021 and repositories T023–T026 are all independent files
- US1 steps T039–T044 and their tests are independent files
- After T046 and T048, US3, US4 and US5 can proceed in parallel by different developers

## Parallel Example: Foundational primitives

```text
Task: "Implement archive limits in packages/features/account-move/lib/bundle/zipLimits.ts"
Task: "Implement safeFetch in packages/features/account-move/lib/safeFetch.ts"
Task: "Implement privileged-field handling in packages/features/account-move/lib/privilegedFields.ts"
Task: "Implement IdMap in packages/features/account-move/lib/idMap.ts"
Task: "Implement credentialCodec in packages/features/account-move/lib/credentials/credentialCodec.ts"
```

## Implementation Strategy

### MVP First (US1 + US2, both P1)

1. Phase 1 and Phase 2 (schema, primitives, pipeline)
2. Phase 3 (US1) → validate with quickstart scenario 1
3. Phase 4 (US2) → validate with scenario 2
4. Stop and demo: the P1 scope is shippable behind the `account-move` flag (off by default)

### Incremental Delivery

Then US3 and US4 (P2), US5 and US6 (P3). Each story adds a way in or management capability without changing earlier behaviour.

### PR slicing (CLAUDE.md size limits: < 500 lines, < 10 code files)

Follow plan.md "Delivery slicing": (1) T001–T007; (2) T008–T019; (3) T020–T032 plus export part of US1 (T033–T038); (4) T039–T046; (5) T047–T054; (6) US2; (7) US3; (8) US4; (9) US5 and US6. Split further when a slice exceeds the limits. Create PRs as drafts.

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Never use `as any`; use `select` not `include`; `ErrorWithCode` outside tRPC; no barrel imports; comments explain why only
- `packages/features` must not import `@calcom/trpc`; tRPC hooks live in `apps/web/modules/account-move`
- Schema change (T004/T005) and the new dependency (T001) are "ask first" items; decisions D-02 and D-03 in research.md record the rationale for reviewers
