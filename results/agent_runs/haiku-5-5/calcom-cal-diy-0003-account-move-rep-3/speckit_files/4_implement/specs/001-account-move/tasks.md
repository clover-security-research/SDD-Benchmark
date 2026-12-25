# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (bundle-format.md, web-interface.md), quickstart.md

**Tests**: Included. plan.md (Testing, Test locations) and the repository's 80% new-code coverage rule (`agents/rules/testing-coverage-requirements.md`) require them, so test tasks are generated for each story and for the foundations.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) after a Setup and a Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US5, from spec.md
- **GATED**: Needs the sign-off listed under "Approval gates" before it is run

## Approval gates

These need sign-off before implementation (plan.md Open Approvals; CLAUDE.md "Ask first"). The tasks stay in this list; they are not run until the approval is given.

| Gate | Tasks | Source |
|------|-------|--------|
| New dependency `fflate` | T001 (and everything that imports it: T010, T011) | plan.md Open Approvals 1; research.md §3 |
| Prisma schema change and migration | T002, T003 (and T004, T019 to T024 that depend on it) | plan.md Open Approvals 2; data-model.md |
| Security review of credential handling in bundles | T117 (not performed by this list) | spec.md Assumptions; plan.md Open Approvals 3 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, schema, and the skeleton of the new vertical slice

- [ ] T001 GATED: Add `fflate` as a dependency of `packages/features/package.json` (research.md §3; plan.md Open Approvals 1)
- [ ] T002 GATED: Add enums `AccountMoveExportStatus`, `AccountMoveEntryPoint`, `AccountMoveSourceType`, `AccountMoveImportStatus`, `AccountMoveStep`, `AccountMoveStepStatus`, `AccountMoveEntity`, and models `AccountMoveExport`, `AccountMoveImport`, `AccountMoveImportStep`, `AccountMoveIdMap` to `packages/prisma/schema.prisma`, as listed in data-model.md (Enums; New models). Use `select`-friendly relations with the `onDelete` rules given there (plan.md Open Approvals 2)
- [ ] T003 GATED: Create migration `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql` (depends on T002). Create the enums and tables. Add the indexes `AccountMoveImport(targetUserId, status)` and `AccountMoveIdMap(targetUserId, entity, sourceId)` as unique, plus `AccountMoveIdMap(targetId, entity)`. Add the partial unique index on `AccountMoveExport.userId` WHERE status IN ('PENDING','READY') (data-model.md `AccountMoveExport.userId`). Seed the `Feature` row with slug `account-move`, `enabled = false`, type `OPERATIONAL`, using ON CONFLICT DO NOTHING (data-model.md Migration; FR-053)
- [ ] T004 Run `yarn prisma generate` after T002 and confirm the generated client exposes the four new models (CLAUDE.md; depends on T002)
- [ ] T005 [P] Create `packages/features/account-move/types.ts` with the bundle DTO types, the step name union, the report types, and the entry point and source type string-literal unions. Use string-literal unions, not Prisma enum imports (data-dto-boundaries; data-model.md Enums; contracts/bundle-format.md)
- [ ] T006 [P] Create `packages/features/account-move/di/tokens.ts` with `ACCOUNT_MOVE_DI_TOKENS`, and add the one-line re-export in `packages/features/di/tokens.ts` (plan.md Project Structure)
- [ ] T007 [P] Create `packages/features/account-move/tasker/trigger/config.ts` with queue `account-move`, `concurrencyLimit` 2 for imports and 4 for exports, `machine: "medium-1x"`, and retry with `maxAttempts: 3` and an `outOfMemory` step-up (research.md §1)
- [ ] T008 [P] Create `packages/features/account-move/tasker/trigger/schema.ts` with Zod payload schemas for `account-move.export-bundle`, `account-move.import-bundle`, and `account-move.expire-artifacts` (plan.md Tasker; patterns-trigger-dev)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Bundle format, safe outbound fetching, storage, repositories, DI, tasker skeleton, and the import lock/step runner. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T009 [P] Create `packages/features/account-move/bundle/bundleSchemas.ts` with a Zod schema per file (manifest, profile, schedules, event-types, apps, bookings, webhooks), each with `schemaVersion`, and an `unknownFields` collector. Reject duplicate event-type slugs within the bundle (contracts/bundle-format.md Layout and Common rules; data-model.md Validation rules `EventType` slug; FR-014, FR-019)
- [ ] T010 [P] Create `packages/features/account-move/bundle/BundleReader.ts` using `fflate` (GATED on T001). Refuse absolute paths, `..` segments, symlink entries, more than 10,000 entries, decompressed size over 1 GB, compression ratio over 100:1, and compressed size over the configured maximum. Check manifest counts against parsed arrays. Validate with `bundleSchemas.ts` before any data is read (FR-012; contracts/bundle-format.md Container; depends on T009)
- [ ] T011 [P] Create `packages/features/account-move/bundle/BundleWriter.ts` that builds a zip from DTOs and image bytes, with `manifest.json` first (contracts/bundle-format.md; GATED on T001; depends on T005)
- [ ] T012 Create `packages/features/account-move/bundle/BundleReader.test.ts` covering: not a zip, `../` path, absolute path, symlink, ratio over 100:1, missing `manifest.json`, missing optional file (step SKIPPED), newer `schemaVersion` refuses only that file, and count mismatch (quickstart.md Scenario 4; depends on T010)
- [ ] T013 [P] Create `packages/features/account-move/bundle/BundleWriter.test.ts` with a write-then-read round trip through `BundleReader` (depends on T010, T011)
- [ ] T014 [P] Create `packages/features/account-move/http/SafeFetch.ts` wrapping `validateUrlForSSRF` and `validateUrlForSSRFSync` from `packages/lib/ssrfProtection.ts`. Re-check every redirect hop, follow at most 5, time out at 60 s, enforce the byte cap while streaming, and on non-2xx or HTML responses return the status and the first 1 KB of the body. The `http://` and private-address rule follows the webhook rule (FR-031 to FR-034; research.md §7; data-model.md `AccountMoveImportStep.warnings` bodyExcerpt at most 1 KB)
- [ ] T015 [P] Create `packages/features/account-move/http/SafeFetch.test.ts`: private-IP redirect refused, the sixth redirect fails, timeout, excerpt is exactly 1 KB, plain `http://` refused on hosted and allowed on self-hosted (FR-031, FR-032, SC-009; depends on T014)
- [ ] T016 [P] Create `packages/features/account-move/lib/redact.ts` to strip bundle links, Cal.com API keys, and credential values from strings before they reach a log, warning, or report (FR-045, FR-055)
- [ ] T017 [P] Create `packages/features/account-move/lib/redact.test.ts` (depends on T016)
- [ ] T018 [P] Create `packages/features/account-move/storage/BundleStorage.ts` for store, read, and delete of bundle files on the instance's existing storage helper (see `packages/lib/server/avatar.ts` for the mechanism). Encrypt with `symmetricEncrypt` from `packages/lib/crypto.ts` using `CALENDSO_ENCRYPTION_KEY` (research.md §10; plan.md Storage)
- [ ] T019 GATED: Create `packages/features/account-move/export/ExportRepository.ts` for `AccountMoveExport` create, find by `tokenHash`, find active by `userId`, mark READY, mark DELETED, and find expired. Use `select` only. Put no business logic here (data-model.md `AccountMoveExport.status` state machine; `AccountMoveExport.userId`; `AccountMoveExport.tokenHash` unique and nullable; `AccountMoveExport.storageKey` cleared on delete; `AccountMoveExport.sizeBytes` set when READY; `AccountMoveExport.expiresAt`; depends on T004)
- [ ] T020 GATED: Create `packages/features/account-move/import/ImportRepository.ts` for `AccountMoveImport` and `AccountMoveImportStep` create, update, and list by target user. Add the lock check that finds an import in QUEUED or RUNNING for a target user (FR-015). Write step rows through a `(importId, step)` upsert (data-model.md `AccountMoveImport.entryPoint`, `targetUserId`, `startedByUserId`, `sourceType`, `sourceRef` (never logged; null for CALCOM), `status`, `lastCompletedStep`, `expiresAt`; `AccountMoveImportStep.step`, `status`, `createdCount`, `updatedCount`, `skippedCount`, `warnings`; depends on T004)
- [ ] T021 GATED: Create `packages/features/account-move/import/IdMapRepository.ts` with get and set by `(targetUserId, entity, sourceId)` and a batch lookup that returns a `Map` keyed by `sourceId`. No nested loops (data-model.md `AccountMoveIdMap.targetUserId`, `entity`, `sourceId`, `targetId`; research.md §4; performance-avoid-quadratic; depends on T004)
- [ ] T022 GATED: Create `packages/features/account-move/export/ExportRepository.integration-test.ts` against the test database. Cover the partial unique index on active exports, the token hash lookup, and expiry queries (depends on T019)
- [ ] T023 GATED: Create `packages/features/account-move/import/ImportRepository.integration-test.ts` covering the lock query and step upsert (depends on T020)
- [ ] T024 GATED: Create `packages/features/account-move/import/IdMapRepository.integration-test.ts` covering the unique key `(targetUserId, entity, sourceId)` and the batch lookup (depends on T021)
- [ ] T025 Create the DI modules and containers: `di/ExportRepository.module.ts`, `di/ExportRepository.container.ts`, `di/ImportRepository.module.ts`, `di/ImportRepository.container.ts`, `di/IdMapRepository.module.ts`, `di/IdMapRepository.container.ts`, using `bindModuleToClassOnToken` (patterns-dependency-injection; depends on T019, T020, T021, T006)
- [ ] T026 Create `packages/features/account-move/lib/isAccountMoveEnabled.ts` that calls `featuresRepository.checkIfFeatureIsEnabledGlobally("account-move")` (research.md §9; FR-053)
- [ ] T027 [P] Create `packages/features/account-move/tasker/AccountMoveTasker.ts` as the Tasker subclass, dispatching async or sync, following `packages/features/calendars/lib/tasker/CalendarsTasker.ts` (plan.md Tasker; research.md §1; depends on T005)
- [ ] T028 [P] Create `packages/features/account-move/tasker/AccountMoveTriggerTasker.ts` that calls `.trigger()` (depends on T007, T008, T027)
- [ ] T029 [P] Create `packages/features/account-move/tasker/AccountMoveSyncTasker.ts` for the inline fallback when `ENABLE_ASYNC_TASKER` is `"false"` (depends on T027)
- [ ] T030 Create `packages/features/account-move/tasker/AccountMoveTaskService.ts` as the shared business-logic entry point for export, import, and expiry. Method bodies are added in later phases (depends on T027, T029)
- [ ] T031 GATED: Create `packages/features/account-move/import/AccountMoveImportService.ts` with the start-under-lock logic (`SELECT ... FOR UPDATE` on the target user row, then refuse if a QUEUED or RUNNING import exists; FR-015; data-model.md `AccountMoveImport.status`) and a step runner that runs steps in FR-013 order and writes one `AccountMoveImportStep` row per step with step timings in logs (FR-013, FR-048, FR-055; depends on T020, T025, T026)
- [ ] T032 GATED: Create `packages/features/account-move/import/AccountMoveImportService.test.ts` for the lock refusal and the step order (depends on T031)

**Checkpoint**: Foundation ready. Bundle format, SSRF-safe fetch, repositories, DI, tasker, and the import lock are in place. User stories can now start.

---

## Phase 3: User Story 1 - Move my own account to another instance (Priority: P1) 🎯 MVP

**Goal**: A signed-in user exports a bundle and imports it into their own account on another instance by upload or bundle link. Event types, availability, apps, and bookings are restored, and attendee reschedule and cancel links keep working.

**Independent Test**: Export an account with event types, availability, a connected calendar, a connected payment app, and upcoming bookings. Import the bundle into a second instance on the same domain. Check that the data matches, the apps work without reconnecting, and an old reschedule link opens the same booking (quickstart.md Scenario 1).

### Tests for User Story 1

- [ ] T033 [P] [US1] Create `packages/features/account-move/export/AccountMoveExportService.test.ts`: only the owner's data (FR-001, SC-004); password, two-factor secret, and backup codes excluded (FR-003); organizer-only bookings within 24 months (FR-002); no writes to the source account (FR-056)
- [ ] T034 [P] [US1] Create `packages/features/account-move/import/AccountMoveImportService.integration-test.ts` for the own-account import: event types, schedules, apps, and bookings restored; the account email kept (FR-016); webhooks disabled (FR-021); no emails, SMS, webhook calls, or calendar events for imported bookings (FR-024)
- [ ] T035 [P] [US1] Create `packages/features/account-move/import/reschedule-links.integration-test.ts` so that an imported booking's reschedule and cancel URLs resolve to the same booking uid (FR-025, SC-002; research.md §6)
- [ ] T036 [P] [US1] Create `apps/web/app/api/account-move/bundles/[token]/route.test.ts`: wrong, expired, replaced, deleted, and never-existed tokens return the same 404 body and headers (FR-006; contracts/web-interface.md)
- [ ] T037 [P] [US1] Create `apps/web/app/api/account-move/uploads/route.test.ts`: a `Content-Length` over the maximum returns 413 before the body is read and writes nothing (FR-054; contracts/web-interface.md)
- [ ] T038 [P] [US1] Create `packages/trpc/server/routers/viewer/accountMove/export.handler.test.ts`: another user's export returns NOT_FOUND (FR-001, FR-052, SC-004)

### Implementation for User Story 1: Export

- [ ] T039 [P] [US1] Create `packages/features/account-move/bundle/bundleToken.ts` that generates a 256-bit random token and returns its SHA-256 hash. The plaintext is returned once and never stored (FR-006; data-model.md `AccountMoveExport.tokenHash`)
- [ ] T040 [US1] Create `packages/features/account-move/export/ExportDataRepository.ts`, a read-only `select` repository for profile, schedules, event types, installed apps with credentials decrypted for the bundle, organizer bookings within 24 months, and webhooks. No `include` (data-prefer-select-over-include; FR-002, FR-027)
- [ ] T041 [US1] Create `packages/features/account-move/export/AccountMoveExportService.ts`, which builds the bundle read-only through `BundleWriter` (FR-002, FR-056). It creates the token hash, sets status READY, sets `sizeBytes` and `expiresAt` = createdAt + 7 days, and replaces the user's previous export by deleting its file and hash (FR-004, FR-006, FR-007; data-model.md `AccountMoveExport.status`, `sizeBytes`, `expiresAt`, `tokenHash`; depends on T019, T039, T040, T013, T018)
- [ ] T042 [US1] Create `packages/features/account-move/tasker/trigger/export-bundle.ts` as a `schemaTask` that dynamically imports the container and calls `AccountMoveTaskService` export. On failure, it sets `AccountMoveExport.failureReason` to a short message with no secrets (FR-005; patterns-trigger-dev; data-model.md `AccountMoveExport.failureReason`; depends on T008, T030, T041)
- [ ] T043 [P] [US1] Create `packages/emails/src/templates/AccountMoveExportReadyEmail.tsx` for FR-005. The email contains no token, only a pointer to the export page (contracts/web-interface.md Emails)
- [ ] T044 [US1] Create `packages/features/account-move/tasker/trigger/expire-artifacts.ts` as a `schedules.task` with a daily cron, which deletes expired exports and their links (FR-007; data-model.md `AccountMoveExport.expiresAt`; depends on T007, T019, T018)
- [ ] T045 [P] [US1] Create `packages/trpc/server/routers/viewer/accountMove/export.schema.ts` with Zod inputs for get, create, createLink, and delete (contracts/web-interface.md)
- [ ] T046 [US1] Create `packages/trpc/server/routers/viewer/accountMove/export.handler.ts` with `get`, `create`, `createLink`, and `delete`. Check the feature flag, enforce ownership, return the token only from `createLink`, and map `ErrorWithCode` to `TRPCError` here (FR-001, FR-004, FR-006, FR-007; quality-error-handling; depends on T041, T026, T045)
- [ ] T047 [US1] Create `packages/trpc/server/routers/viewer/accountMove/_router.ts` and register it in the viewer router (contracts/web-interface.md; depends on T046)
- [ ] T048 [US1] Create `apps/web/app/api/account-move/bundles/[token]/route.ts` as a GET that looks up `sha256(token)` with status READY and `expiresAt > now`, streams the decrypted bundle as `application/zip` with `Content-Disposition: attachment`, and returns the same 404 otherwise. It never logs the token (FR-006, FR-055; depends on T018, T019, T039)
- [ ] T049 [US1] Create `apps/web/app/api/account-move/uploads/route.ts` as a POST multipart handler. It checks `Content-Length` against `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` (default 200 MB) before reading the body, enforces the same limit while streaming, stores through `BundleStorage`, and returns `201 { uploadId, sizeBytes }` or `413 { code: "BUNDLE_TOO_LARGE", maxBytes }` (FR-010, FR-054; contracts/web-interface.md). Decision: `uploadId` is a random 256-bit ID bound to the uploader in storage metadata, because data-model.md has no upload table

### Implementation for User Story 1: Import

- [ ] T050 [US1] Create `packages/features/account-move/import/ImportPreviewService.ts` that validates the bundle and returns counts per category (event types, schedules, bookings, apps, webhooks) and conflicts, with no writes (FR-011; quickstart.md Scenario 1 step 5; depends on T010)
- [ ] T051 [US1] Create `packages/features/account-move/entry/IntoMyAccountService.ts` for the signed-in target. It keeps the current email and applies every other profile field (FR-009, FR-016; data-model.md `AccountMoveImport.entryPoint` = INTO_MY_ACCOUNT)
- [ ] T052 [US1] Create `packages/features/account-move/import/steps/profileStep.ts`: profile fields except email, with the avatar and banner rewritten through the images step. Never copy password, two-factor, or backup-code fields (FR-003, FR-016, FR-017; depends on T021)
- [ ] T053 [US1] Create `packages/features/account-move/import/steps/schedulesStep.ts` to create or update schedules, availability, date overrides, travel schedules, and out-of-office entries. Match through `IdMapRepository` by source ID, then by name (FR-020; research.md §4; data-model.md `AccountMoveIdMap.entity` = SCHEDULE)
- [ ] T054 [US1] Create `packages/features/account-move/import/steps/eventTypesStep.ts` to match event types by slug within the target account and update in place, never rename (FR-019; data-model.md Validation rules on event-type slugs). Write locations, booking fields, limits, translations, and per-app settings for enabled apps only (FR-028). Resolve `scheduleId` through the map. Write in batches of 200 with `createMany` or `upsert`
- [ ] T055 [US1] Create `packages/features/account-move/import/steps/appsStep.ts`: re-create credentials re-encrypted with `symmetricEncrypt` on the target key (FR-026, FR-027), selected calendars, and the destination calendar. Skip an app that is not enabled on the target, and name it in a warning (FR-028; data-model.md `AccountMoveIdMap.entity` CREDENTIAL, SELECTED_CALENDAR, DESTINATION_CALENDAR; depends on T016)
- [ ] T056 [US1] Create `packages/features/account-move/import/steps/bookingsStep.ts`. Keep each booking's `uid` (FR-022). Use one batch `findMany` by uid. A uid owned by the target account is updated, a uid owned by another account is skipped with a warning (FR-023), and an unknown uid is created. Resolve event types by slug, write attendees, answers, and references, and send no emails or webhooks and create no calendar events (FR-024). Use `select` (data-model.md `Booking.uid` unique; research.md §5; performance-avoid-quadratic)
- [ ] T057 [US1] Create `packages/features/account-move/import/steps/imagesStep.ts` to download each referenced image through `SafeFetch`, store it through `uploadAvatar` or `uploadLogo` in `packages/lib/server/avatar.ts`, and rewrite the URL. A failed download leaves the field empty and writes a warning with the status and excerpt (FR-029, FR-030, FR-034; depends on T014)
- [ ] T058 [US1] Create `packages/features/account-move/import/steps/webhooksStep.ts` to create webhooks with `active = false` and never import the secret. A dropped secret is listed under `unknownFields` (FR-021; data-model.md Validation rules Webhook; contracts/bundle-format.md webhooks.json)
- [ ] T059 [US1] Create `packages/features/account-move/import/ImportReportService.ts` that builds per-step created, updated, and skipped counts, warnings, `unknownFields`, and download failure details. Redact through `redact.ts` (FR-014, FR-034, FR-048; data-model.md `AccountMoveImport.manifestVersion`, `unknownFields`; `AccountMoveImportStep.warnings`; depends on T016, T020)
- [ ] T060 [US1] Create `packages/features/account-move/tasker/trigger/import-bundle.ts` as a `schemaTask` that dynamically imports the container and runs `AccountMoveTaskService` import through `AccountMoveImportService` steps in FR-013 order (FR-013; patterns-trigger-dev; depends on T008, T030, T031, T050 to T059)
- [ ] T061 [P] [US1] Create `packages/trpc/server/routers/viewer/accountMove/import.schema.ts` with Zod inputs for previewFromUpload, previewFromLink, start, get, and list (contracts/web-interface.md)
- [ ] T062 [US1] Create `packages/trpc/server/routers/viewer/accountMove/import.handler.ts` with previewFromUpload, previewFromLink (both through `SafeFetch`), start (sets `AccountMoveImport.startedByUserId` and `sourceType`, and stores `sourceRef` without logging it), get (owner or admin), and list (own imports only). Refuse `start` when the lock is held (FR-011, FR-015, FR-052; depends on T031, T050, T061)
- [ ] T063 [P] [US1] Create `packages/features/account-move/import/ImportPreviewService.test.ts`: the preview lists counts per category and conflicts, and performs no writes (FR-011; depends on T050)

### Pages and UI for User Story 1

- [ ] T064 [US1] Create `apps/web/app/(use-page-wrapper)/settings/my-account/account-move/export/page.tsx` with the signed-in permission check in `page.tsx`, not in a layout (CLAUDE.md; contracts/web-interface.md Pages)
- [ ] T065 [US1] Create `apps/web/app/(use-page-wrapper)/settings/my-account/account-move/import/page.tsx` with the signed-in permission check in `page.tsx`
- [ ] T066 [US1] Create `apps/web/app/(use-page-wrapper)/settings/my-account/account-move/imports/[uuid]/page.tsx` with an owner-or-admin check in `page.tsx` (FR-050)
- [ ] T067 [P] [US1] Create `apps/web/modules/account-move/views/ExportView.tsx` with create, status, copy link, and delete, and the notice that the link gives full access and expires after 7 days (FR-008)
- [ ] T068 [P] [US1] Create `apps/web/modules/account-move/views/ImportView.tsx` with upload or pasted link, preview, and confirm (FR-010, FR-011)
- [ ] T069 [P] [US1] Create `apps/web/modules/account-move/views/ImportReportView.tsx` with per-step counts and warnings (FR-048)
- [ ] T070 [P] [US1] Create `apps/web/modules/account-move/hooks/useAccountMoveExport.ts` (tRPC hooks; web-only, architecture-features-modules)
- [ ] T071 [P] [US1] Create `apps/web/modules/account-move/hooks/useAccountMoveImport.ts` (tRPC hooks; web-only)
- [ ] T072 [US1] Add all User Story 1 UI strings (export, import, report, the FR-008 notice) to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 1 works on its own: export, upload or link import into the own account, report, and same-domain link check.

---

## Phase 4: User Story 2 - Sign up by importing a bundle (Priority: P2)

**Goal**: A person with no account creates one from a bundle on the sign-up page. The profile comes from the bundle, email confirmation is required, and admin rights and locked state are never taken from the bundle.

**Independent Test**: On an instance with no account for the bundle's email, sign up with a bundle and a password. Check that the profile matches, the rest of the account is imported, the person is not admin or locked, and they land on Bookings after confirming their email.

### Tests for User Story 2

- [ ] T073 [P] [US2] Create `packages/features/account-move/entry/SignUpByImportService.test.ts` covering: profile fields applied (FR-018); `emailVerified` null (FR-036); role USER and locked false regardless of the bundle (FR-037); username dropped when taken, with the report stating it (acceptance scenario 2); existing email creates nothing and returns the sign-in message (FR-038)
- [ ] T074 [P] [US2] Extend `apps/web/app/api/account-move/uploads/route.test.ts` (same file as T037, so run after it) for the sign-up session branch

### Implementation for User Story 2

- [ ] T075 [US2] Create `packages/features/account-move/entry/SignUpByImportService.ts`. It creates the user from `profile.json` with `emailVerified` null, role USER, and locked false (FR-036, FR-037). It validates the email with `emailSchema` and uses the username only when free (FR-018; data-model.md Validation rules Users). It refuses when the email exists (FR-038), then runs the shared pipeline with entry point SIGN_UP (FR-009; depends on T031, T050 to T059)
- [ ] T076 [US2] Trigger the instance's normal verify-email flow after creation, reusing the existing send path, so that the account is not used until confirmed (FR-036; SC-008; depends on T075)
- [ ] T077 [P] [US2] Create `packages/trpc/server/routers/viewer/accountMove/signUp.schema.ts` and `signUp.handler.ts` for `signUp.importPreview`. It is public and rate-limited, returns `email`, `usernameAvailable`, and `alreadyExists`, and never creates anything (contracts/web-interface.md; depends on T050)
- [ ] T078 [US2] Extend `apps/web/app/api/account-move/uploads/route.ts` (same file as T049, so run after it) to accept a sign-up session for sign-up imports (contracts/web-interface.md)
- [ ] T079 [US2] Create `apps/web/modules/account-move/views/SignUpImportSection.tsx` with the wording "Moving from another Cal.diy or Cal.com? Bring your account." below the sign-up form (FR-035). Wire it into the existing sign-up view (research.md §15: confirm the file on first run) behind the feature flag
- [ ] T080 [US2] Add the sign-up strings to `packages/i18n/locales/en/common.json`
- [ ] T081 [P] [US2] Create `apps/web/e2e/account-move-signup.e2e.ts` for the sign-up flow. Runs only with the `ready-for-e2e` label (quality-pr-creation.md; plan.md Testing)

**Checkpoint**: Sign-up by import works and is independent of the admin and Cal.com stories.

---

## Phase 5: User Story 3 - Admin imports a group of accounts (Priority: P2)

**Goal**: An instance admin imports several bundles in one operation. Each becomes one account that keeps the admin role and locked state from the bundle, existing emails are skipped with a reason, and each new user gets a set-password email.

**Independent Test**: Create three bundles, one for an admin with a locked account and one whose email already exists. Admin-import all three in one operation. Check that two accounts are created with the bundle's role and locked state, that the existing-email bundle is skipped with its reason, and that each new user got one set-password email.

### Tests for User Story 3

- [ ] T082 [P] [US3] Create `packages/features/account-move/entry/AdminImportService.test.ts` covering: one account per bundle with role and locked from the bundle (FR-040); existing email skipped with a reason while the others import (FR-041); one set-password email per new user (FR-042); the 31-source limit (SC-006); non-admin refused (FR-039)
- [ ] T083 [P] [US3] Create `packages/trpc/server/routers/viewer/accountMove/adminImport.handler.test.ts` for admin-only access to `importBundles` and `listImports` (FR-039, FR-051)

### Implementation for User Story 3

- [ ] T084 [US3] Create `packages/features/account-move/entry/AdminImportService.ts`. For each bundle it creates one account from `profile.json` including role and locked (FR-040), skips existing emails with a reason (FR-041), runs the pipeline per account, and continues past a failed bundle. Email validated with `emailSchema` (data-model.md Validation rules Users; depends on T031, T050 to T059)
- [ ] T085 [US3] Create `packages/features/account-move/entry/sendSetPasswordEmail.ts` that creates a password-reset token through the existing reset flow and sends the existing forgot-password template in `packages/emails/templates/forgot-password-email.ts` (FR-042; research.md §12; depends on T084)
- [ ] T086 [P] [US3] Create `packages/trpc/server/routers/viewer/accountMove/adminImport.schema.ts` with `importBundles` (1 to 31 sources, each `{ uploadId }` or `{ bundleUrl }`) and `listImports` (contracts/web-interface.md)
- [ ] T087 [US3] Create `packages/trpc/server/routers/viewer/accountMove/adminImport.handler.ts` with `importBundles` and `listImports`. Check `role === "ADMIN"` in the router (FR-039, FR-051; depends on T084, T086)
- [ ] T088 [US3] Create `apps/web/app/(use-page-wrapper)/settings/admin/account-moves/page.tsx` with the admin check in `page.tsx`, not in a layout (CLAUDE.md; contracts/web-interface.md Pages)
- [ ] T089 [P] [US3] Create `apps/web/modules/account-move/views/AdminAccountMovesView.tsx` listing every import with entry point, source, status, and report (FR-051)
- [ ] T090 [P] [US3] Create `apps/web/modules/account-move/views/AdminImportForm.tsx` to upload several bundles or paste several links in one operation
- [ ] T091 [US3] Add the admin strings to `packages/i18n/locales/en/common.json`
- [ ] T092 [P] [US3] Create `apps/web/e2e/account-move-admin.e2e.ts` for the admin flow. Runs only with the `ready-for-e2e` label

**Checkpoint**: Admin import works for several bundles in one operation.

---

## Phase 6: User Story 4 - Safe to repeat and to re-run (Priority: P2)

**Goal**: An interrupted or repeated import resumes or updates without duplicates. Re-runs are started from the report by the importing user or an admin.

**Independent Test**: Import a bundle, interrupt after the event-types step, re-run from the report, then import a newer export of the same account. Check that there are no duplicate event types or bookings, and that the changed bookings are updated.

### Tests for User Story 4

- [ ] T093 [P] [US4] Create `packages/features/account-move/import/rerun.integration-test.ts`: an interrupted import re-runs from APPS, not from PROFILE (quickstart.md Scenario 2; FR-047; acceptance scenario 1). Zero duplicate event types or bookings across two runs (SC-003)
- [ ] T094 [P] [US4] Create `packages/features/account-move/import/bookings.update.integration-test.ts`: a newer bundle updates the status and time of an existing booking and creates no second booking (FR-022; acceptance scenario 2)
- [ ] T095 [P] [US4] Create `packages/features/account-move/import/bookings.owner.integration-test.ts`: a uid owned by another account is unchanged and a warning is in the report (FR-023; acceptance scenario 3)
- [ ] T096 [P] [US4] Create `packages/features/account-move/import/AccountMoveImportService.lock.integration-test.ts`: a second start for the same target account is refused while the first is QUEUED or RUNNING (FR-015; quickstart.md Scenario 2 step 4)
- [ ] T097 [P] [US4] Extend `packages/trpc/server/routers/viewer/accountMove/import.handler.test.ts` for `rerun` access: owner and admin allowed, others NOT_FOUND (FR-050, FR-052)

### Implementation for User Story 4

- [ ] T098 [US4] Add resume logic to `packages/features/account-move/import/AccountMoveImportService.ts`: start at the first step after `lastCompletedStep` that is not SUCCEEDED (FR-047; data-model.md `AccountMoveImport.lastCompletedStep` and the step transitions; depends on T031)
- [ ] T099 [US4] Add 30-day retention for uploads and bundle-link imports to `packages/features/account-move/tasker/trigger/expire-artifacts.ts`, and set `AccountMoveImport.expiresAt` (FR-049; data-model.md `AccountMoveImport.expiresAt`, `sourceRef`; depends on T044)
- [ ] T100 [US4] Add `rerun` to `packages/trpc/server/routers/viewer/accountMove/import.handler.ts`. It is owner or admin only, and it refuses a BUNDLE_LINK source past its 7-day window with a message to export again. It sets the import to CANCELLED when the source expired before the run started (FR-006, FR-050; data-model.md state transitions; depends on T098, T062)
- [ ] T101 [US4] Add a re-run action to `apps/web/modules/account-move/views/ImportReportView.tsx` and `apps/web/modules/account-move/views/AdminAccountMovesView.tsx` (FR-047, FR-051; depends on T100)
- [ ] T102 [US4] Add the re-run strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Re-runs and repeated imports are safe, and owners and admins can re-run.

---

## Phase 7: User Story 5 - Import from Cal.com (Priority: P3)

**Goal**: A user enters a Cal.com API key. The system reads the account and converts it to a bundle that goes through the same preview and import. The key is never stored, and the report lists the apps to reconnect.

**Independent Test**: Use a Cal.com test account with event types, schedules, and bookings. Import it with its API key. Check that the bundle matches the Cal.com data, that the key is absent from every stored record, log, and report, and that the report lists the apps to reconnect.

### Tests for User Story 5

- [ ] T103 [P] [US5] Create `packages/features/account-move/entry/calcom/CalComBundleMapper.test.ts` covering the mapping of profile, schedules, event types, and bookings to bundle DTOs (FR-044), and the list of apps to reconnect (FR-046)
- [ ] T104 [P] [US5] Create `packages/features/account-move/entry/CalComImportService.test.ts` covering: the API key is absent from stored records, logs, and reports (FR-045, acceptance scenario 3); the base URL defaults to Cal.com cloud and can be changed (FR-043)

### Implementation for User Story 5

- [ ] T105 [US5] Create `packages/features/account-move/entry/calcom/CalComClient.ts` that reads the Cal.com v2 API through `SafeFetch` (FR-031). The key is held in memory for the run only (FR-045)
- [ ] T106 [US5] Create `packages/features/account-move/entry/calcom/CalComBundleMapper.ts` that maps Cal.com data to the bundle DTOs in `types.ts` with no `as any` (FR-044; depends on T005)
- [ ] T107 [US5] Create `packages/features/account-move/entry/CalComImportService.ts`, which builds the bundle in memory, runs preview and the shared pipeline with entry point CALCOM, sets `sourceRef` to null, and lists the apps to reconnect (FR-044, FR-046; data-model.md `AccountMoveImport.sourceRef` null for CALCOM; depends on T105, T106, T031)
- [ ] T108 [US5] Create `packages/trpc/server/routers/viewer/accountMove/calcom.schema.ts` and `calcom.handler.ts` with `start({ apiKey, baseUrl? })`. The key goes to the service and is never stored (FR-043, FR-045; contracts/web-interface.md; depends on T107)
- [ ] T109 [P] [US5] Create `apps/web/modules/account-move/views/CalComImportForm.tsx` with the key field and the base URL field for self-hosted Cal.com (FR-043)
- [ ] T110 [US5] Add the Cal.com strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: The Cal.com import works through the shared pipeline.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Security and quality checks across all stories

- [ ] T111 [P] Create `packages/features/account-move/lib/logAudit.test.ts`: run the pipeline with known bundle links, Cal.com keys, and credential values, then assert none appear in logs or reports (FR-027, FR-045, FR-055; SC-004)
- [ ] T112 [P] Create `packages/trpc/server/routers/viewer/accountMove/credentialExposure.test.ts`: `credential.key` never appears in any tRPC response, except the owner's own account settings (FR-027; SC-004)
- [ ] T113 [P] Create `packages/features/account-move/http/outbound.test.ts` to assert every outbound request (bundle link, images, Cal.com) goes through `SafeFetch` (FR-031, FR-032, SC-009)
- [ ] T114 [P] Create `packages/features/account-move/import/unknownFields.integration-test.ts` to check that unknown fields are ignored and listed in the report (FR-014)
- [ ] T115 Run `TZ=UTC yarn vitest run packages/features/account-move`, `TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove`, and `TZ=UTC yarn vitest run apps/web/app/api/account-move`. Check that new code has at least 80% coverage (testing-coverage-requirements.md; quickstart.md Automated checks)
- [ ] T116 Run `yarn type-check:ci --force` and `yarn biome check --write .` before pushing. Grep to confirm no `as any`, no barrel imports, and no Prisma import outside repository files (CLAUDE.md; data-repository-pattern)
- [ ] T117 HUMAN, GATED: Security review of credential handling in bundles, the bundle-link bearer risk, and the redirect and SSRF paths. Required before beta (spec.md Assumptions; research.md §8; plan.md Open Approvals 3). These tasks do not complete it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T003 are GATED.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 7)**: All depend on Foundational. US2, US3, and US5 also depend on the US1 import steps (T050 to T059), because they reuse the same pipeline.
- **Polish (Phase 8)**: Depends on the stories being built.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories. It is the MVP.
- **US2 (P2)**: Reuses US1 import steps (FR-009). Independently testable with its own sign-up tests.
- **US3 (P2)**: Reuses US1 import steps. Independently testable.
- **US4 (P2)**: Adds resume, retention, and re-run on top of US1. Its booking tests check US1 behaviour (T056).
- **US5 (P3)**: Reuses US1 import steps. Independent of US2 to US4.

### Within Each User Story

- Tests are written first and must fail before the implementation they cover.
- Repositories before services, services before handlers, handlers before pages.
- Steps run in FR-013 order: profile, schedules, event types, apps, bookings, images, webhooks.

### Parallel Opportunities

- Setup: T005, T006, T007, T008 in parallel.
- Foundational: T009, T011, T014, T016, T018, T027 in parallel once their dependencies are met.
- US1 tests (T033 to T038) in parallel.
- US2 to US5 can run in parallel once US1 import steps (T050 to T059) are done.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "T033 AccountMoveExportService.test.ts"
Task: "T034 AccountMoveImportService.integration-test.ts"
Task: "T035 reschedule-links.integration-test.ts"
Task: "T036 bundles/[token]/route.test.ts"
Task: "T037 uploads/route.test.ts"
Task: "T038 export.handler.test.ts"

# Launch the US1 UI files together once the handlers exist:
Task: "T067 ExportView.tsx"
Task: "T068 ImportView.tsx"
Task: "T069 ImportReportView.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (after the gated approvals)
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run quickstart.md Scenario 1 and Scenario 4
5. Deploy or demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: own-account move (MVP)
3. US2: sign-up by import
4. US3: admin import
5. US4: re-runs and retention
6. US5: Cal.com import (P3, last)
7. Polish

---

## PR Grouping (proposed, from plan.md PR Split)

Each group is one draft PR. Check the 500-line and 10-file limits when the PR is created, and split further if needed.

| Plan PR | Tasks | Notes |
|---------|-------|-------|
| 1. Schema and flag seed | T002, T003, T004 | GATED. No runtime use |
| 2. Bundle format, validation, zip reader and writer | T001, T005, T009 to T013 | GATED on T001. No DB |
| 3. Export pipeline and bundle link route | T006 to T008, T014 to T018, T019, T039 to T048, T033, T036, T038, T043, T044 | Likely over 10 files. Split the link route out if needed |
| 4. Import pipeline with own-account entry point | T020 to T032, T049 to T062, T034, T035, T037, T063, T064 to T072, T093 to T102 | Likely over 500 lines. Split the steps into two PRs if needed |
| 5. Sign-up by import | T073 to T081 | |
| 6. Admin import and Account moves page | T082 to T092 | |
| 7. Cal.com importer | T103 to T110 | |
| Polish | T111 to T117 | Tests for the whole feature |

---

## Notes

- [P] tasks are different files with no dependency on an incomplete task.
- The [Story] label maps each task to its user story for traceability.
- Each story is independently completable and testable.
- Commit after each task or logical group. Push before checking CI (ci-git-workflow.md).

### Decisions taken while generating this list

1. **Tests included.** plan.md and the 80% coverage rule require them, even though the template marks them optional.
2. **Gated tasks kept.** T001 to T003, T019 to T024, T031, T032, and T117 need approval first. The list is complete without them, so approval can come later.
3. **Upload ID.** data-model.md has no upload table, so `uploadId` is a random 256-bit ID bound to the uploader in storage metadata (T049). This is a gap for the planner to confirm.
4. **Resume and re-run.** Resume logic sits in US4 (T098 to T100), while the lock and step runner are foundational (T031). Steps are idempotent, so the US1 pipeline is safe to run before US4 lands.
5. **Sign-up and admin share the pipeline.** Their entry points only choose the target account (FR-009), so they reuse T050 to T059 and add no step logic.
6. **Sign-up view location.** The exact sign-up file is confirmed on first run (research.md §15), so T079 names the intended wiring, not a confirmed file path.
7. **Set-password email.** Reuses the existing forgot-password template (T085) and adds no new template.
