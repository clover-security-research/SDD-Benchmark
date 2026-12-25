---

description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R14), data-model.md, contracts/ (trpc-account-move.md, bundle-download-route.md, bundle-format.md), quickstart.md

**Tests**: Included. plan.md and quickstart.md list required automated tests, and repo rules require ≥80% coverage on new code. Tests are Vitest unit tests (`TZ=UTC yarn vitest run …`), written before the implementation they cover.

**Organization**: Grouped by user story. Phase order follows plan.md "Delivery slicing" (schema → fetcher/bundle I/O → export → import → re-run → sign-up → admin → Cal.com). Per CLAUDE.md, each slice should land as its own draft PR (<500 lines / <10 files); the "PR slice" notes mark the boundaries.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US6) from spec.md
- File paths are repo-root relative. `FEATURE` = `packages/features/account-move`.
- "data-model.md `Entity.field`" is a citation of the canonical field definition; do not restate or loosen it.

## Path Conventions

- Domain slice: `packages/features/account-move/{di,repositories,services,lib}` (framework-agnostic; no `@calcom/trpc` imports; Prisma only in repositories; services throw `ErrorWithCode`)
- tRPC: `packages/trpc/server/routers/viewer/accountMove/`, `packages/trpc/server/routers/viewer/admin/`
- Web: `apps/web/app/api/account-move/…`, `apps/web/modules/account-move/`, pages under `apps/web/app/(use-page-wrapper)/settings/…` (permission/flag checks in `page.tsx`, never `layout.tsx`)
- Translations: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure) — PR slice 1

**Purpose**: Dependency approval, schema, flag, config.

- [X] T001 Confirm the zip dependency decision (research R3): check whether `fflate` (or `yazl`/`yauzl`) is already in `yarn.lock`; if not, STOP and ask for approval per CLAUDE.md, then add it to `packages/features/package.json`
- [X] T002 Add `AccountExport`, `AccountImport`, `AccountMoveBlob` models and enums `AccountExportStatus`, `AccountImportWayIn`, `AccountImportSourceType`, `AccountImportStatus`, `AccountImportStep` to `packages/prisma/schema.prisma`, following data-model.md (`AccountExport.userId`, `AccountExport.status`, `AccountExport.tokenHash`, `AccountExport.encryptedLinkToken`, `AccountExport.expiresAt`, `AccountImport.wayIn`, `AccountImport.sourceType`, `AccountImport.status`, `AccountImport.report`, `AccountImport.lastCompletedStep`, `AccountImport.allowPrivilegedProfile`, `AccountImport.retainUntil`, `AccountMoveBlob.data`); no Cal.com key column (schema change — approval required per CLAUDE.md)
- [X] T003 Create migration `packages/prisma/migrations/<ts>_add_account_move/migration.sql` with the tables, indexes and the partial unique index on `AccountExport.userId` for `status IN (PENDING, READY)` (data-model.md `AccountExport.userId`); run `yarn prisma generate`
- [X] T004 [P] Create seed migration `packages/prisma/migrations/<ts>_seed_account_move_feature/migration.sql` inserting Feature `account-move` (`enabled=false`, type per data-model.md "Seed migration") following `agents/rules/data-prisma-feature-flags.md`
- [X] T005 [P] Add `"account-move"` to `AppFlags` in `packages/features/flags/config.ts`
- [X] T006 [P] Create `getAccountMoveConfig()` in `packages/features/account-move/lib/config.ts` reading `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200) and `ACCOUNT_MOVE_TRUSTED_SOURCES`; document both in `.env.example` and `environment.d.ts`

---

## Phase 2: Foundational (Blocking Prerequisites) — PR slices 2 and part of 3

**Purpose**: Shared building blocks used by every story. No user story work starts until complete.

**⚠️ CRITICAL**: Blocks all user stories.

### Tests (write first, must fail)

- [X] T007 [P] Unit tests for `OutboundFetcher` (private/internal blocked on cloud, allowed self-hosted, metadata always blocked, ≤5 redirects with per-hop re-validation, 60 s timeout, byte cap, failure result `{status, excerpt≤1KB}`) in `packages/features/account-move/services/OutboundFetcher.test.ts`
- [X] T008 [P] Unit tests for zip guards (absolute/`..`/backslash/symlink entries rejected, unknown names ignored, entry-count and decompressed-size caps, format version ≠ 1 rejected, subset accepted) in `packages/features/account-move/services/BundleReader.test.ts`
- [X] T009 [P] Unit test for profile field classification (every `Prisma.UserScalarFieldEnum` value is `exported`, `denied` or `import-blocked`; secrets never exported) in `packages/features/account-move/lib/profileFields.test.ts`

### Implementation

- [X] T010 [P] Create `OutboundFetcher` wrapping `validateUrlForSSRF` from `packages/lib/ssrfProtection.ts` (manual redirect loop, timeout, streaming byte cap, DNS pinning, plain-text excerpt with `destinationIsPublic` flag) in `packages/features/account-move/services/OutboundFetcher.ts` (FR-023–025, R4)
- [X] T011 [P] Create strict Zod schemas for `manifest`, `profile`, `schedules`, `event-types`, `apps`, `bookings`, `webhooks` bundle files (unknown keys dropped; import allow-lists) in `packages/features/account-move/lib/schemas/` per contracts/bundle-format.md
- [X] T012 [P] Create `ImportReport` Zod schema per data-model.md "ImportReport" (never holds credential data; `download.excerpt` ≤1 KB) in `packages/features/account-move/lib/schemas/importReport.ts`
- [X] T013 [P] Create `profileFields.ts` with the export deny-list over `Prisma.UserScalarFieldEnum` and the separate import allow-list (forbids `email`, `role`, `locked`, `emailVerified`, `password`, identity-provider, 2FA, `completedOnboarding` except sign-up/admin) in `packages/features/account-move/lib/profileFields.ts` (FR-004, FR-012, R5)
- [X] T014 Create `BundleWriter` and `BundleReader` (streaming zip, flat file-name allow-list, path/size/entry guards, manifest check) in `packages/features/account-move/services/BundleWriter.ts` and `BundleReader.ts` (depends on T001, T008, T011)
- [X] T015 [P] Create `BundleStorage` interface and DB-backed chunked implementation (≤4 MB `AccountMoveBlob.data` rows, streaming read/write, size cap, delete by owner) in `packages/features/account-move/services/BundleStorage.ts` and `repositories/AccountMoveBlobRepository.ts` (R2)
- [X] T016 [P] Create `AccountExportRepository` (find active by user, create, mark ready/failed/deleted, find by `tokenHash`) in `packages/features/account-move/repositories/AccountExportRepository.ts`; use `select`, no business logic
- [X] T017 [P] Create `AccountImportRepository` (create, update status/`lastCompletedStep`/`report`, list paginated, find by id, find expired by `retainUntil`) in `packages/features/account-move/repositories/AccountImportRepository.ts`
- [X] T018 Create DI tokens (`di/tokens.ts`, register in `packages/features/di/tokens.ts`), `*.module.ts` and `*.container.ts` for the repositories, storage, fetcher and later services under `packages/features/account-move/di/` (depends on T015–T017)
- [X] T019 [P] Create Tasker scaffolding modelled on `packages/features/calendars/lib/tasker/`: `types.ts`, `AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts`, `AccountMoveSyncTasker.ts`, `AccountMoveTaskService.ts`, `trigger/config.ts` (own queue `concurrencyLimit: 5`, `medium-1x`, OOM retry), `trigger/schema.ts` (payload never includes secrets or Cal.com keys) in `packages/features/account-move/lib/tasker/` (R1)
- [X] T020 [P] Create flag check helper `assertAccountMoveEnabled()` (used by tRPC middleware, route handlers and pages) in `packages/features/account-move/lib/assertAccountMoveEnabled.ts` using the `account-move` flag (FR-027)
- [X] T021 [P] Add base UI strings (feature name, errors shared by all stories) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Export and import into my account (Priority: P1) 🎯 MVP — PR slices 3, 4, 5

**Goal**: User exports their account, downloads/copies the link, imports a bundle into an existing account with preview, confirm and report; no side effects.

**Independent Test**: Export an account with event types, schedules, a connected calendar and bookings; import into a second account; all content present, attendee links open the same bookings, no emails/SMS/webhooks sent, existing email kept.

### Tests for User Story 1 (write first)

- [X] T022 [P] [US1] Unit tests for `AccountExportService` (single active export replaced, deleted export removes file + link, only own hosted bookings ≤24 months, no secrets in profile, empty-account valid bundle) in `packages/features/account-move/services/AccountExportService.test.ts`
- [X] T023 [P] [US1] Unit tests for bundle download route (valid token repeatable, wrong/missing/expired/deleted/not READY identical 404, flag off 404, timing-safe compare) in `apps/web/app/api/account-move/bundle/[token]/route.test.ts`
- [X] T024 [P] [US1] Unit tests for `ProfileStep` (allow-list only; email/role/locked/verification/password ignored; existing email kept) in `packages/features/account-move/services/steps/ProfileStep.test.ts`
- [X] T025 [P] [US1] Unit tests for `SchedulesStep` and `EventTypesStep` (slug match update-in-place, new slug create, `-2`/`-3` rename deterministic, source IDs remapped, nothing written outside target account) in `packages/features/account-move/services/steps/EventTypesStep.test.ts` and `SchedulesStep.test.ts`
- [X] T026 [P] [US1] Unit tests for `AppsStep` (re-encrypt with target key, unreadable → `appsToReconnect`, secrets absent from report/logs) in `packages/features/account-move/services/steps/AppsStep.test.ts`
- [X] T027 [P] [US1] Unit tests for `BookingsStep` (uid preserved, created owned by target, **no-side-effect guard**: module imports none of the email/SMS/webhook/calendar-event modules, existing references re-linked) in `packages/features/account-move/services/steps/BookingsStep.test.ts`
- [X] T028 [P] [US1] Unit tests for `ImagesStep` and `WebhooksStep` (image-only content, size bound, failure → warning and no old-instance URL kept; webhooks `active=false`, URL passes `validateUrlForSSRF`) in `packages/features/account-move/services/steps/ImagesStep.test.ts` and `WebhooksStep.test.ts`
- [X] T029 [P] [US1] Unit tests for `AccountImportService` preview/confirm/ordered execution/step reports and `pg_advisory_xact_lock` serialization in `packages/features/account-move/services/AccountImportService.test.ts`

### Implementation — Export

- [X] T030 [P] [US1] Create `AccountMoveProfileRepository`, `AccountMoveScheduleRepository`, `AccountMoveEventTypeRepository`, `AccountMoveCredentialRepository`, `AccountMoveBookingRepository` export read methods (explicit `select`, never return `credential.key` unencrypted, hosted bookings only) in `packages/features/account-move/repositories/`
- [X] T031 [US1] Implement `AccountExportService` (generate token 32 random bytes base64url; store `AccountExport.tokenHash` and `AccountExport.encryptedLinkToken`; set `AccountExport.expiresAt`; replace previous export; build bundle via `BundleWriter` with counts in manifest) in `packages/features/account-move/services/AccountExportService.ts` (FR-001–007; depends on T014–T018, T030)
- [X] T032 [US1] Add export task `account-move.export` in `packages/features/account-move/lib/tasker/trigger/export.ts` and wire `AccountMoveTasker` (depends on T019, T031)
- [X] T033 [P] [US1] Create "export ready" email template and sender reusing existing email infra in `packages/emails/` (FR-002)
- [X] T034 [US1] Implement public `GET` bundle route per contracts/bundle-download-route.md (lookup by hash, `timingSafeEqual`, streamed, `no-store`, per-IP rate limit, identical 404s) in `apps/web/app/api/account-move/bundle/[token]/route.ts`
- [X] T035 [US1] Create tRPC router `viewer/accountMove` with `export.create`, `export.get`, `export.delete` handlers and schemas, flag middleware, register in the viewer router, in `packages/trpc/server/routers/viewer/accountMove/` (contracts/trpc-account-move.md)

### Implementation — Import pipeline

- [X] T036 [P] [US1] Create writer repository methods with ownership-scoped upserts (`targetUserId` in every `where`; booking `uid` owned by another user reported as foreign) in `packages/features/account-move/repositories/` (FR-013/014, R7)
- [X] T037 [P] [US1] Implement `ProfileStep` in `packages/features/account-move/services/steps/ProfileStep.ts` (FR-012; uses T013 allow-list)
- [X] T038 [P] [US1] Implement `SchedulesStep` (schedules, availability, date overrides, travel schedules, out-of-office) in `packages/features/account-move/services/steps/SchedulesStep.ts`
- [X] T039 [P] [US1] Implement `EventTypesStep` (slug match, `-2` rename, idMap remap, optional translations) in `packages/features/account-move/services/steps/EventTypesStep.ts`
- [X] T040 [P] [US1] Implement `AppsStep` (decrypt with target key, re-encrypt via `symmetricEncrypt`/keyring, selected + destination calendars, "reconnect needed") in `packages/features/account-move/services/steps/AppsStep.ts` (FR-015, R6)
- [X] T041 [P] [US1] Implement `BookingsStep` using repositories only (no booking handlers) in `packages/features/account-move/services/steps/BookingsStep.ts` (FR-014, FR-017, R8)
- [X] T042 [P] [US1] Implement `ImagesStep` (download through `OutboundFetcher`, content-type + size validation, re-host via existing avatar/image storage, rewrite URLs) in `packages/features/account-move/services/steps/ImagesStep.ts` (FR-016)
- [X] T043 [P] [US1] Implement `WebhooksStep` (forced `active=false`) in `packages/features/account-move/services/steps/WebhooksStep.ts` (FR-018)
- [X] T044 [US1] Implement `AccountImportService` (load bundle, preview counts/conflicts/apps, confirm, run ordered steps PROFILE→…→WEBHOOKS, record per-step report and `AccountImport.lastCompletedStep`, advisory lock per target user, status transitions per data-model.md "State transitions", set `AccountImport.retainUntil`) in `packages/features/account-move/services/AccountImportService.ts` (depends on T036–T043)
- [X] T045 [US1] Add import task `account-move.import` in `packages/features/account-move/lib/tasker/trigger/import.ts` (payload: `importId` only) and wire the Tasker (depends on T044)
- [X] T046 [US1] Create multipart upload route (size cap via `Content-Length` + streaming counter, zip magic check, 413/400) in `apps/web/app/api/account-move/upload/route.ts`
- [X] T047 [US1] Add tRPC `import.preview` (upload and link sources; link failure carries `httpStatus` + permitted excerpt per FR-025), `import.confirm`, `import.get` (owner/admin only, excerpt stripped for non-admins when `destinationIsPublic=false`) in `packages/trpc/server/routers/viewer/accountMove/`

### Implementation — UI

- [X] T048 [P] [US1] Create hooks (`useAccountExport`, `useAccountImport`) in `apps/web/modules/account-move/hooks/`
- [X] T049 [US1] Create settings views: export card ("Download bundle", "Copy bundle link", delete), import source form (upload / paste link), preview (counts, conflicts, apps), report view in `apps/web/modules/account-move/views/`
- [X] T050 [US1] Create page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx` (flag + session check in the page) and add settings navigation entry
- [X] T051 [P] [US1] Add all US1 UI strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 fully functional; MVP can be validated with quickstart scenario 1.

---

## Phase 4: User Story 2 - Re-run an import safely (Priority: P1) — PR slice 5

**Goal**: Re-running is idempotent, resumes after the failed step, and retention is enforced.

**Independent Test**: Import the same bundle twice, and an older then a newer export; no duplicates; changed bookings updated; foreign `uid` skipped with warning; expired sources cannot be re-run.

### Tests for User Story 2 (write first)

- [X] T052 [P] [US2] Tests for idempotent re-import and resume-after-failed-step (counts "updated"/"skipped", older→newer export, foreign-`uid` skip + warning) in `packages/features/account-move/services/AccountImportService.rerun.test.ts`
- [X] T053 [P] [US2] Tests for cleanup (exports past `AccountExport.expiresAt`, sources past `AccountImport.retainUntil` removed; bundle route still 404s between runs) in `packages/features/account-move/services/AccountMoveCleanupService.test.ts`

### Implementation for User Story 2

- [X] T054 [US2] Add `rerun` to `AccountImportService` (`PARTIAL|FAILED` resume after `AccountImport.lastCompletedStep`; `COMPLETED` full idempotent pass; increment `rerunCount`; reject if source expired; concurrent run rejected) in `packages/features/account-move/services/AccountImportService.ts`
- [X] T055 [US2] Add tRPC `import.rerun` (owner via `startedByUserId` or admin) in `packages/trpc/server/routers/viewer/accountMove/`
- [X] T056 [P] [US2] Implement `AccountMoveCleanupService` and cron route `apps/web/app/api/cron/account-move-cleanup/route.ts` (`CRON_API_KEY` protected, existing cron convention; remove blobs with owners)
- [X] T057 [US2] Add "Re-run import" action to the report view in `apps/web/modules/account-move/views/` and strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 work independently (quickstart scenarios 2, 7).

---

## Phase 5: User Story 3 - Sign up by import (Priority: P2) — PR slice 6

**Goal**: Newcomer creates an account from a bundle and password; ordinary role; verification only when ownership is established.

**Independent Test**: On a fresh instance, sign up with a bundle (forged `emailVerified=true`, `role=ADMIN`); account is `USER`, confirmation email sent, data imported, user lands on Bookings.

### Tests for User Story 3 (write first)

- [X] T058 [P] [US3] Tests for `AccountProvisioner` (role forced USER, locked not applied, username fallback + flag, email exists → `EMAIL_EXISTS`, verified only when pull-link origin ∈ `ACCOUNT_MOVE_TRUSTED_SOURCES`, never from manifest/bundle flag or uploads) in `packages/features/account-move/services/AccountProvisioner.test.ts`
- [X] T059 [P] [US3] Tests for signup route (sign-up closed → 403, password rules, watchlist, rate limit, 201/409 shapes) in `apps/web/app/api/account-move/signup/route.test.ts`

### Implementation for User Story 3

- [X] T060 [US3] Implement `AccountProvisioner` (create user from allow-listed profile; set `AccountImport.allowPrivilegedProfile=false`; trusted-origin verification decision per R9) in `packages/features/account-move/services/AccountProvisioner.ts`
- [X] T061 [US3] Implement `POST /api/account-move/signup` reusing existing signup validations (`NEXT_PUBLIC_DISABLE_SIGNUP`, `disable-signup` flag, watchlist, password rules, rate limit), send normal confirmation email unless verified, start import with wayIn `SIGNUP` in `apps/web/app/api/account-move/signup/route.ts`
- [X] T062 [US3] Add "Moving from another Cal.diy or Cal.com? Bring your account." entry, bundle/link form and password step to the signup UI under `apps/web/modules/account-move/views/SignupByImportForm.tsx` and the existing signup page; hidden when sign-up closed or flag off; redirect to Bookings after completion
- [X] T063 [P] [US3] Add strings (including "username changed" and "email exists → sign in and use Import into my account") to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart scenario 3 passes.

---

## Phase 6: User Story 4 - Admin bulk import (Priority: P2) — PR slice 7

**Goal**: Admin creates one account per bundle preserving role and locked state, with "Set your password" emails.

**Independent Test**: As admin import three bundles (admin, locked, existing email); roles/locked preserved, existing skipped, emails sent; non-admin denied.

### Tests for User Story 4 (write first)

- [X] T064 [P] [US4] Tests for `admin.accountMove.preview` / `importAccounts` (admin only → `UNAUTHORIZED` otherwise; existing email → `skipped-email-exists` and batch continues; role/locked preserved; one failure doesn't stop batch; set-password email sent) in `packages/trpc/server/routers/viewer/admin/accountMove.handler.test.ts`

### Implementation for User Story 4

- [X] T065 [US4] Extend `AccountProvisioner` with admin mode (preserve role + locked, `AccountImport.allowPrivilegedProfile=true`, wayIn `ADMIN`, trigger `passwordResetRequest`) in `packages/features/account-move/services/AccountProvisioner.ts` (FR-020, R10)
- [X] T066 [US4] Add admin handlers `accountMove.preview` and `accountMove.importAccounts` with schemas under `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/`
- [X] T067 [US4] Create admin import view (multi-upload and multiple links, per-bundle preview, per-bundle result) in `apps/web/modules/account-move/views/AdminImportView.tsx`
- [X] T068 [US4] Create page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` (admin + flag check in page) and add the "Import accounts" entry under Admin → Users
- [X] T069 [P] [US4] Add strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart scenario 4 passes.

---

## Phase 7: User Story 5 - Import from Cal.com (Priority: P3) — PR slice 8

**Goal**: Convert Cal.com data to a bundle and run it through the shared flow; the API key is never stored.

**Independent Test**: With a test Cal.com account, profile/schedules/event types/bookings arrive, report lists apps to reconnect, key absent from DB, task payloads and logs.

### Tests for User Story 5 (write first)

- [X] T070 [P] [US5] Tests for `CalComConverter` (pagination caps, mapping to bundle schemas, no `apps.json`, key only in `Authorization` header, never logged) in `packages/features/account-move/services/CalComConverter.test.ts`
- [X] T071 [P] [US5] Test that no persisted column, task payload or report contains the API key; re-run requires key again in `packages/trpc/server/routers/viewer/accountMove/calcom.handler.test.ts`

### Implementation for User Story 5

- [X] T072 [US5] Implement `CalComConverter` (calls `/me`, `/schedules`, `/event-types`, `/bookings` through `OutboundFetcher`, default base `https://api.cal.com/v2`) in `packages/features/account-move/services/CalComConverter.ts` (FR-022, R11)
- [X] T073 [US5] Add tRPC `calcom.preview` (inline conversion, store converted bundle as source with `AccountImport.sourceType` `CALCOM_API`, store only `calcomBaseUrl`) and make `import.rerun` require `calcomApiKey` for Cal.com imports in `packages/trpc/server/routers/viewer/accountMove/`
- [X] T074 [US5] Add Cal.com tab (API key + optional URL) to the import UI and show "apps to reconnect" in the report in `apps/web/modules/account-move/views/`
- [X] T075 [P] [US5] Add strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart scenario 5 passes.

---

## Phase 8: User Story 6 - Instance admin oversight (Priority: P3) — PR slice 7

**Goal**: Admins list all imports and re-run any; users only their own; flag gates everything.

**Independent Test**: Admin lists and re-runs; user denied for others' imports; flag off hides entry points and actions.

### Tests for User Story 6 (write first)

- [X] T076 [P] [US6] Tests for `accountMove.list` / `accountMove.rerun` and permissions (non-admin denied, excerpt stripped for non-admin on private destinations, flag-off denial across all procedures) in `packages/trpc/server/routers/viewer/admin/accountMoveList.handler.test.ts`

### Implementation for User Story 6

- [X] T077 [US6] Add admin handlers `accountMove.list` (cursor pagination: way in, source, status, report summary) and `accountMove.rerun` in `packages/trpc/server/routers/viewer/admin/`
- [X] T078 [US6] Create admin list view with report and Re-run in `apps/web/modules/account-move/views/AdminAccountMovesView.tsx`
- [X] T079 [US6] Create page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` and add "Account moves" admin navigation entry
- [X] T080 [US6] Verify flag-off hides settings/admin/sign-up entry points and rejects all procedures and routes (middleware from T020/T035); fix any gap
- [X] T081 [P] [US6] Add strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart scenario 6 passes.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T082 [P] Add structured logging with step timings and usage metrics (exports created/downloaded, imports by way in, median import time, re-run share) via `logger.getSubLogger({prefix:["account-move"]})`, derived from `AccountImport`/`AccountExport` rows where no analytics exist (FR-029, R14), in `packages/features/account-move/`
- [X] T083 [P] Security review pass: grep logs/reports/tRPC outputs for credential data, confirm bundle IDs never used as DB IDs, confirm no `include`, no `as any`, no barrel imports in `packages/features/account-move/`
- [X] T084 [P] Re-export anything needed by `apps/api/v2` (none expected; confirm) and confirm no `@calcom/trpc` imports in `packages/features/account-move/`
- [ ] T085 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/account-move packages/trpc/server/routers/viewer/accountMove` and fix failures _(NOT RUN: no node_modules in this environment; must be run before merge)_
- [ ] T086 Walk through all quickstart.md manual scenarios (1–7) and record results in the PR description _(NOT RUN: no node_modules in this environment; must be run before merge)_
- [ ] T087 Check coverage ≥80% on new code per `agents/rules/testing-coverage-requirements.md`; add missing tests _(NOT RUN: no node_modules in this environment; must be run before merge)_

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories
- **US1 (P1)**: after Phase 2. MVP; contains the shared import pipeline all other stories reuse
- **US2 (P1)**: after US1 (extends `AccountImportService`)
- **US3, US4, US5**: after US1 (reuse the pipeline); independent of each other, but US3 and US4 both extend `AccountProvisioner.ts` (T060 before T065)
- **US6**: after US2 (uses re-run) and US4's admin router location
- **Polish**: after the desired stories

### Within Each Story

Tests first (must fail) → repositories → steps/services → tasker/routes/tRPC → UI → strings.

### Parallel Opportunities

- Setup: T004, T005, T006
- Foundational: T007–T009 together; T010–T013, T015–T017, T019–T021 are separate files
- US1: tests T022–T029 together; steps T037–T043 together; T048 and T051 alongside backend work
- After US1: US3, US4, US5 can proceed in parallel by different developers

### Parallel Example: User Story 1 import steps

```bash
Task: "Implement ProfileStep in packages/features/account-move/services/steps/ProfileStep.ts"
Task: "Implement SchedulesStep in packages/features/account-move/services/steps/SchedulesStep.ts"
Task: "Implement EventTypesStep in packages/features/account-move/services/steps/EventTypesStep.ts"
Task: "Implement AppsStep in packages/features/account-move/services/steps/AppsStep.ts"
Task: "Implement BookingsStep in packages/features/account-move/services/steps/BookingsStep.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 + 2)

1. Phase 1 and 2 (get approvals for schema and zip dependency first)
2. Phase 3 (US1): export → import pipeline → UI; validate with quickstart scenario 1
3. Phase 4 (US2): re-run and retention (P1, completes the trustworthy core)
4. STOP and validate; ship behind the `account-move` flag (off by default)

### Incremental Delivery

Add US3 → US4 → US6 → US5, each as its own draft PR after the previous one merges. Each adds a way in or oversight without changing earlier behaviour.

### Notes

- Never modify `*.generated.ts`; use `ErrorWithCode` outside tRPC; `select` over `include`; direct imports only
- Commit with conventional commits (`feat(account-move): …`); PRs in draft
- The bundle is untrusted input in every task: allow-lists, ownership-scoped writes, ID remapping
