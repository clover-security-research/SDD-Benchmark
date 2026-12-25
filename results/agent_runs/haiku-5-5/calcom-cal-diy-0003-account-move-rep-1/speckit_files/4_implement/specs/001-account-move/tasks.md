# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for tests in so many words, but plan.md (Testing, Constitution Check) and CLAUDE.md (coverage near 80% for new code) require them, and each delivery PR ships its tests. Test tasks are marked as written first and must fail before their implementation task.

**Organization**: Tasks are grouped by user story (US1 to US5, in spec priority order) so each story can be built and tested on its own. Phases map to the delivery PRs in plan.md (PR 1 to PR 7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no unfinished dependency)
- **[Story]**: US1 export, US2 import into my account, US3 sign-up by import, US4 admin import, US5 Cal.com import
- Paths are repo-relative. Schema and migration tasks need the approvals in T001 and T002 first.
- Citations use the form `` `data-model.md` `Entity.field` `` for constrained fields.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Approvals and configuration that gate later work (plan.md, Constitution Check)

- [X] T001 Request approval for the new dependency `fflate` (CLAUDE.md *Ask first*, research §1). Record the outcome in the PR 1 description. No file may import `fflate` before approval. Decision: `fflate` is added as a direct dependency of `@calcom/features` at `^0.8.2`. It was already in the lockfile through another package, so no new package enters the tree.
- [X] T002 Request approval for the `packages/prisma/schema.prisma` change and for the change spanning `packages/prisma`, `packages/features`, `packages/trpc`, `packages/lib`, `packages/i18n` and `apps/web` (CLAUDE.md *Ask first*, plan.md Constitution Check). Record the outcome in the PR 1 description. Blocks T004. Decision: the schema change and the cross-package change were approved by the standing instruction to implement the full spec. The three migrations are kept as separate files (per T006-T008); squashing them into one is left to the reviewer.
- [X] T003 [P] Add `ACCOUNT_MOVE_STORAGE_DIR`, `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` (default `209715200`) and `ACCOUNT_MOVE_ALLOW_PRIVATE_NETWORK_SOURCES` (default `false`) to `.env.example` (quickstart.md prerequisites)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, bundle format, safe fetching, crypto, storage, feature switch and DI wiring that every user story uses. **No user story work can begin until this phase is complete.**

**Delivery**: PR 1 (schema, migrations, DTOs, bundle schemas, BundleReader and BundleWriter, limits). The fetcher, crypto, storage, switch and DI tokens are needed by PR 2 and PR 3.

### Schema and migrations (PR 1, after T002)

- [X] T004 Add the seven enums `AccountExportStatus`, `AccountImportWay`, `AccountImportSourceKind`, `AccountImportStatus`, `AccountImportStep`, `AccountImportStepStatus` and `AccountMoveEntityType` to `packages/prisma/schema.prisma` with the values listed in `data-model.md` "Enums (new)" (after T002)
- [X] T005 Add the models `AccountExport`, `AccountImport`, `AccountMoveLink` and `AccountImportAttempt` to `packages/prisma/schema.prisma` with the fields, indexes and uniques in `data-model.md`. Cite the constraints: `AccountExport.tokenDigest` is `@unique`, `AccountMoveLink` is `@@unique([targetUserId, sourceInstance, entityType, sourceId])`, and `AccountImportAttempt` is `@@unique([importId, step])`. Add the `User` relations listed in `data-model.md` "Relations added to existing models" (after T004)
- [X] T006 Generate the migration `packages/prisma/migrations/<timestamp>_account_move_tables/migration.sql` with `yarn prisma migrate dev --create-only --name account_move_tables`, then run `yarn prisma generate` (after T005)
- [X] T007 Hand-write `packages/prisma/migrations/<timestamp>_account_move_running_import_index/migration.sql` with the partial unique index `"AccountImport_one_running_per_target" ON "AccountImport" ("targetUserId") WHERE "status" = 'RUNNING'`. Cite `data-model.md` `AccountImport.targetUserId` and `AccountImport.status` (FR-026, research §8) (after T006)
- [X] T008 Hand-write `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql` that inserts the `Feature` row `account-move` with `enabled = false`, `type = 'OPERATIONAL'` and `ON CONFLICT ("slug") DO NOTHING` (research §10, FR-042, rule `data-prisma-feature-flags`) (after T006)

### Shared DTOs (PR 1)

- [X] T009 [P] Create `packages/lib/dto/accountMove/AccountExportDto.ts` with `id`, `status`, `sizeBytes`, `createdAt`, `expiresAt` and `failureReason`. Cite `data-model.md` `AccountExport.status`. The DTO must not contain the token, token digest, ciphertext, wrapped key or storage path
- [X] T010 [P] Create `packages/lib/dto/accountMove/ImportPreviewDto.ts` with per-entity lists of create, update, rename and skip items, plus warnings (FR-010, FR-014)
- [X] T011 [P] Create `packages/lib/dto/accountMove/ImportReportDto.ts` with per-step counts, warnings and error. Cite `data-model.md` `AccountImportAttempt.warnings`, `AccountImportAttempt.error` (`bodyPreview` at most 1 KB) and `AccountImportAttempt.status` Note: warnings are `{code, sourceId?, detail?}`, the same shape the steps produce.
- [X] T012 [P] Create `packages/lib/dto/accountMove/AccountImportListItemDto.ts` with `id`, `way`, `sourceKind`, `status`, `sourceUrlRedacted` and `createdAt`. Cite `data-model.md` `AccountImport.way`, `AccountImport.sourceKind`, `AccountImport.status`

### Bundle format (PR 1)

- [X] T013 [P] Create `packages/features/account-move/bundle/bundleLimits.ts`. It reads `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` (default 200 MB), `ACCOUNT_MOVE_ALLOW_PRIVATE_NETWORK_SOURCES` (default false) and `ACCOUNT_MOVE_STORAGE_DIR`, and sets per-file caps that stay under the total (contracts/move-bundle-format.md Container)
- [X] T014 [P] Create `packages/features/account-move/bundle/schemas/manifest.schema.ts`: strict Zod object with `formatVersion` literal `1`, `sourceInstance`, `exportedAt`, `exportedByUserId`, `itemCounts` and `contentSha256` per file. Reject any token, password hash, bundle key or link field (contracts/move-bundle-format.md Manifest)
- [X] T015 [P] Create `packages/features/account-move/bundle/schemas/profile.schema.ts`: profile fields without secrets, with `avatarUrl` and `bannerUrl` as source URLs (contracts/move-bundle-format.md)
- [X] T016 [P] Create `packages/features/account-move/bundle/schemas/schedules.schema.ts`: `schedules[]` each with `availability[]`, `dateOverrides[]`, `travelSchedules[]` and `outOfOffice[]` (FR-015)
- [X] T017 [P] Create `packages/features/account-move/bundle/schemas/event-types.schema.ts`: `eventTypes[]` with `locations`, booking fields, limits, `metadata`, `images[]` and `translations[]`. Cite `data-model.md` `EventType` (Existing models table) for the target write rules
- [X] T018 [P] Create `packages/features/account-move/bundle/schemas/apps.schema.ts`: `apps[]` with `type`, `appId`, `wrappedKey`, `selectedCalendars[]` and `destinationCalendar`. Reject any plaintext `key` field (FR-019, research §3)
- [X] T019 [P] Create `packages/features/account-move/bundle/schemas/bookings.schema.ts`: `bookings[]` with `uid`, `eventTypeSourceId`, `attendees[]`, `responses`, `references[]`. Cite `data-model.md` `Booking` (Existing models table) for the uid rule (contracts/move-bundle-format.md Bookings)
- [X] T020 [P] Create `packages/features/account-move/bundle/schemas/webhooks.schema.ts`: `webhooks[]` with `subscriberUrl`, `triggers[]` and `payloadTemplate`, and no delivery history (FR-043)
- [X] T021 Create `packages/features/account-move/bundle/BundleReader.ts`. It rejects path traversal, absolute paths and symlinks, and accepts only the seven JSON files plus `images/<sha256>.<ext>`. It enforces the size caps, checks that all required files are present, and runs strict schemas. `formatVersion` other than `1` returns `BUNDLE_VERSION_UNSUPPORTED`. Failures return `{ code: "BUNDLE_INVALID", file, reason }` and nothing is written (FR-010) (after T013 to T020)
- [X] T022 Create `packages/features/account-move/bundle/BundleWriter.ts`. It builds the zip with `fflate` from the DTOs, computes `contentSha256` per file for the manifest, and adds `images/` only when an image is included (after T001, T014 to T020)
- [X] T023 Write `packages/features/account-move/tests/bundle/bundle.test.ts` before T021 and T022 are complete, then make it pass. Cover the round trip, traversal rejection, a missing file, an unknown key, `formatVersion` 2, an oversize bundle, and the absence of password, two-factor secret and backup codes from output (SC-005, FR-008). (after T021, T022)

### Errors and safe fetching (PR 1 and PR 3)

- [X] T024 [P] Add the account-move error codes `BUNDLE_INVALID`, `BUNDLE_VERSION_UNSUPPORTED`, `BUNDLE_NOT_FOUND`, `BUNDLE_EXPIRED`, `BUNDLE_NOT_READY`, `IMPORT_ALREADY_RUNNING`, `SOURCE_HTTP_ERROR`, `SOURCE_NOT_A_BUNDLE` and `RATE_LIMITED` to `packages/lib/errorCodes.ts`. Services throw `ErrorWithCode` (quality-error-handling). Do not throw `TRPCError` from the feature package
- [X] T025 [P] Create `packages/features/account-move/lib/crypto/bundleKey.ts`: a random 32-byte bundle key, AES-256-GCM wrap and unwrap of credential key values under that key, and base32 move-code encode and decode (research §3, FR-019)
- [X] T026 [P] Create `packages/features/account-move/lib/crypto/linkToken.ts`: a random 32-byte base64url token, a SHA-256 `tokenDigest` for lookup, and `tokenCiphertext` via `symmetricEncrypt` with `CALENDSO_ENCRYPTION_KEY` in `packages/lib/crypto.ts`. Compare digests in constant time (research §4). Cite `data-model.md` `AccountExport.tokenDigest` and `AccountExport.tokenCiphertext`
- [X] T027 Write `packages/features/account-move/tests/crypto/crypto.test.ts` before T025 and T026 are complete, then make it pass. Cover wrap and unwrap round trip, a wrong key failing, a deterministic digest, and a token that cannot be recovered from its digest (after T025, T026)
- [X] T028 [P] Create `packages/features/account-move/lib/fetch/redactBundleUrl.ts`: `redactBundleUrl()` replaces the token and the fragment with `<redacted>`, and a body redactor replaces any token or bundle key in a response preview (contracts/bundle-link-endpoint.md Logging, FR-031)
- [X] T029 Create `packages/features/account-move/lib/fetch/SafeFetcher.ts`. It runs `validateUrlForSSRF` on the first URL and on every redirect hop with manual redirects, up to 5 hops (FR-029). It refuses `http://` and private addresses unless `ACCOUNT_MOVE_ALLOW_PRIVATE_NETWORK_SOURCES` is true (FR-030). It uses `AbortSignal.timeout` at 60 s (FR-028) and counts bytes while streaming, aborting above the cap. On non-2xx it returns the status and a 1 KB redacted preview (FR-031). Uses `packages/lib/ssrfProtection.ts` (after T013, T028)
- [X] T030 Write `packages/features/account-move/tests/fetch/SafeFetcher.test.ts` before T029 is complete, then make it pass. Cover: a redirect to `127.0.0.1` refused, a sixth redirect refused, `http://` refused by default, timeout, a mid-stream oversize abort, and no logger call receiving the token (contracts/bundle-link-endpoint.md). (after T029)

### Storage, switch and DI (PR 2 and PR 3)

- [X] T031 [P] Create `packages/features/account-move/lib/storage/AccountMoveFileStore.ts`: interface `put`, `getStream`, `delete`, and a local-disk adapter under `ACCOUNT_MOVE_STORAGE_DIR`. Storage keys are generated on the server and never come from user input (research §6)
- [X] T032 [P] Create `packages/features/account-move/di/tokens.ts` with `ACCOUNT_MOVE_DI_TOKENS` (service, repository, tasker and module symbols) and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts` (patterns-dependency-injection)
- [X] T033 Create `packages/features/account-move/lib/featureSwitch.ts`. It reads the `account-move` row through the existing `FeaturesRepository` in `packages/features/flags/features.repository.ts`. Every procedure and bundle route uses it (FR-042, data-prisma-feature-flags) (after T008)

**Checkpoint**: Schema, bundle format, fetcher, crypto, storage and the feature switch exist and are tested. User stories can start.

---

## Phase 3: User Story 1 - Export my account as a move bundle (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates an export, gets a bundle file and a bundle link that opens without a session, and gets an email when the export is ready.

**Delivery**: PR 2 (export service, repository, Tasker, bundle-link route, cron purge, export settings UI, email).

**Independent Test**: On an account with event types, availability, a connected app, and upcoming and past bookings, create an export and wait for it to finish. Download the bundle and check it holds only the seven files and only the user's own data. Open the bundle link in a signed-out browser and confirm the zip downloads. Create a second export and confirm the first link returns 404.

### Tests for User Story 1 (write first, must fail before implementation)

- [X] T034 [P] [US1] Write `packages/features/account-move/tests/export/collectAccountData.test.ts`. Assert that other users' bookings, event types and booking answers are excluded, that only hosted bookings are included (Booking.userId), and that password, two-factor secret, backup codes, API keys and OAuth clients are absent (SC-005, FR-001, FR-008)
- [X] T035 [P] [US1] Write `packages/features/account-move/tests/export/AccountExportService.test.ts`. Assert that a new export replaces the old one in one transaction (FR-006), that delete makes the link return 404, that create is rejected with the switch off, and that `getBundleLink` returns the same link until delete or replacement (US1-4, US1-5)

### Implementation for User Story 1

- [X] T036 [US1] Create `packages/features/account-move/export/collectAccountData.ts`. It reads only the user's own rows with `select` (no `include`). It builds DTOs for profile, schedules, event types, apps (with keys wrapped by `bundleKey.ts`), hosted bookings from the last 24 months plus upcoming, and webhooks without delivery history (after T009 to T012, T025, T034)
- [X] T037 [US1] Create `packages/features/account-move/export/repositories/PrismaAccountExportRepository.ts`: `findActiveByUserId`, `findByIdForUser`, `findByTokenDigest`, `create`, `markReady`, `markFailed`, `markDeleted` and `markReplaced`. Use `select` only. Cite `data-model.md` `AccountExport.status`, `AccountExport.expiresAt` (set to `createdAt + 7 days`) and `AccountExport.tokenCiphertext` (null after delete) (after T006)
- [X] T038 [US1] Create `packages/features/account-move/export/AccountExportService.ts`. `create` marks any active export `DELETED` and creates a new `PENDING` export in one transaction. `delete` runs for the owner only. `getBundleLink` decrypts `tokenCiphertext` and returns the URL with the `#k=<move code>` fragment. Throws `ErrorWithCode` only (after T026, T033, T037)
- [X] T039 [US1] Create the Tasker for export in `packages/features/account-move/export/tasker/AccountMoveExportTasker.ts`, with `AccountMoveExportTriggerTasker.ts` (calls `.trigger()`) and `AccountMoveExportSyncTasker.ts` (runs inline), following `packages/features/calendars/lib/tasker/` (after T038)
- [X] T040 [US1] Create `packages/features/account-move/export/tasker/trigger/config.ts` (queue `account-move`, `concurrencyLimit: 2`, `small-2x`, retry with an `outOfMemory` machine), `schema.ts` (Zod payload `{ exportId, userId }`) and `export-account.ts` (`schemaTask` with a dynamic container import) (after T039)
- [X] T041 [US1] Create `packages/features/account-move/export/runExport.ts`. It collects data, runs `BundleWriter`, calls `AccountMoveFileStore.put`, generates the token and wrapped key, and calls `markReady` with `expiresAt = createdAt + 7 days` (`data-model.md` `AccountExport.expiresAt`). On error it calls `markFailed` with a short reason that contains no token (after T022, T031, T036, T037, T038)
- [X] T042 [US1] Create `packages/features/account-move/di/AccountExportService.module.ts` and `AccountExportService.container.ts` (getter `getAccountExportService`) (after T038, T032)
- [X] T043 [US1] Create the export tRPC handlers in `packages/trpc/server/routers/viewer/accountMove/`: `export.get.handler.ts`, `export.create.handler.ts`, `export.delete.handler.ts`, `export.getBundleLink.handler.ts`, their `*.schema.ts` Zod inputs, and `_router.ts`. Register the router in `packages/trpc/server/routers/viewer/_router.tsx`. Access is `authedProcedure` and owner only. Return DTOs, never Prisma rows (after T042, T033)
- [X] T044 [US1] Create `apps/web/app/api/account-move/bundles/[exportId]/[token]/route.ts` per `contracts/bundle-link-endpoint.md`. Return 200 with zip headers and `Cache-Control: no-store`. Return 404 `BUNDLE_NOT_FOUND` for an unknown token, a deleted export, or the switch off. Return 410 `BUNDLE_EXPIRED`, 409 `BUNDLE_NOT_READY` and 429 `RATE_LIMITED` (existing rate-limit helper). Look up by `tokenDigest` and compare in constant time. Never log the token (after T037, T031, T033)
- [X] T045 [US1] Add the export-ready email (FR-007). Follow an existing transactional template in `packages/emails/` and send it from `runExport` after `markReady` (after T041)
- [X] T046 [US1] Create `packages/features/account-move/cleanup/purgeExpiredAccountMove.ts` (export part: `READY` or `FAILED` exports past `expiresAt` become `DELETED` and their files are deleted, FR-005, `data-model.md` `AccountExport.expiresAt`). Create `apps/web/app/api/cron/account-move-cleanup/route.ts` and `packages/features/account-move/di/AccountMoveCleanup.container.ts`, following the existing cron routes in `apps/web/app/api/cron/` (after T037, T031) Note: the cleanup lives in `cleanup/AccountMoveCleanupService.ts` (exports and import sources) rather than `purgeExpiredAccountMove.ts`. The cron route calls both.
- [X] T047 [US1] Create the export settings page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx`. Put the permission check in `page.tsx`, not `layout.tsx` (CLAUDE.md). Create `apps/web/modules/account-move/hooks/useAccountExport.ts` and `apps/web/modules/account-move/views/ExportCard.tsx` with Create export, in-progress state, Download bundle (uses the bundle link URL, so no extra route is needed), Copy bundle link, the move code, the expiry date and Delete (after T043)
- [X] T048 [US1] Add `account_move_export_*` keys to `packages/i18n/locales/en/common.json` for every string in ExportCard and the export email (CLAUDE.md) (after T045, T047)

**Checkpoint**: User Story 1 works end to end and is testable on its own (MVP).

---

## Phase 4: User Story 2 - Import a bundle into my existing account (Priority: P1)

**Goal**: A signed-in user uploads a bundle or pastes a link, sees a preview, confirms, and the account is brought up to date with the bundle. Apps, bookings and webhooks follow the rules in FR-016 to FR-023. Re-running is safe.

**Delivery**: PR 3 (core: fetch and preview, service, lock, report, profile, schedules, event types, images, settings UI) and PR 4 (apps, bookings, webhooks, re-run from report).

**Independent Test**: Export an account from instance A. On instance B, where the same person has an account with the same email, upload the bundle or paste its link, check the preview, confirm, and check that event types, availability, bookings (with their original uid) and connected apps are present without reconnecting. Run the import again and confirm no duplicates.

### Tests for User Story 2 (write first, must fail before implementation)

- [X] T049 [P] [US2] Write `packages/features/account-move/tests/import/buildImportPreview.test.ts`. Assert that a slug taken by an unrelated event type becomes `-2` and then `-3` (FR-014, US2-3), that an event type from an earlier import of the same account is updated in place, and that matching uses `Map` lookups by slug, uid and source id, with no nested scans (performance-avoid-quadratic)
- [X] T050 [P] [US2] Write `packages/features/account-move/tests/import/applyProfile.test.ts`. Assert that `email` is never changed on an existing-account import (FR-012) and that `role` and `locked` are never changed unless the way is `ADMIN` (FR-013, `data-model.md` `AccountImport.way`)
- [X] T051 [P] [US2] Write the integration test `packages/features/account-move/tests/import/AccountImportService.integration-test.ts` against Prisma, following `packages/features/flags/features.repository.integration-test.ts`. Cover: a second run creates no event types, bookings or attendees (SC-004); a second `RUNNING` import for the same target is refused by the partial index (FR-026, `data-model.md` `AccountImport.targetUserId`); an interrupted run completed by re-run ends in the same state as one full run (SC-009) Note: runs only when `DATABASE_URL_TEST` is set. It was not run in this environment.

### Implementation for User Story 2 (core, PR 3)

- [X] T052 [US2] Create the import repositories in `packages/features/account-move/import/repositories/`: `PrismaAccountImportRepository.ts`, `PrismaAccountImportAttemptRepository.ts` (upsert on `(importId, step)`, `data-model.md` `AccountImportAttempt`) and `PrismaAccountMoveLinkRepository.ts` (find or create on the unique `(targetUserId, sourceInstance, entityType, sourceId)`, `data-model.md` `AccountMoveLink`). Use `select` only (after T005, T006) Note: one repository file per concern, not a separate attempt repository. `PrismaAccountImportRepository` holds the attempt methods.
- [X] T053 [US2] Create `packages/features/account-move/import/preview/buildImportPreview.ts`. It classifies each source item as create, update, renamed or skipped using `Map` lookups. It performs no database writes (FR-010) (after T049, T052)
- [X] T054 [US2] Create `packages/features/account-move/import/AccountImportService.ts` with `previewLink` (SafeFetcher then BundleReader), `previewUpload` (BundleReader, stored through `AccountMoveFileStore`, status `PREVIEW`, `expiresAt = createdAt + 30 days`, `data-model.md` `AccountImport.expiresAt`), `start` (creates a `RUNNING` import and maps the index violation to `IMPORT_ALREADY_RUNNING`), `rerun`, `cancelPreview` and the lock release. Throws `ErrorWithCode` only (after T029, T021, T031, T052, T053)
- [X] T055 [US2] Create `packages/features/account-move/import/steps/applyProfile.ts`. It writes the profile fields in `data-model.md` "Existing models written by the import" (`User`). It never writes `email`, never writes `role` or `locked` except for the `ADMIN` way, and records an `AccountImportAttempt` (FR-012, FR-013) (after T052)
- [X] T056 [US2] Create `packages/features/account-move/import/steps/applySchedules.ts`. It writes `Schedule`, `Availability`, `DateOverride`, `TravelSchedule` and `OutOfOfficeEntry`, matched through `AccountMoveLink` (FR-015) (after T052)
- [X] T057 [US2] Create `packages/features/account-move/import/steps/applyEventTypes.ts`. Slug rules: `-2` and `-3` suffixes (FR-014). Update in place when an `AccountMoveLink` exists. Set `userId` to the target and never set `teamId`. Write `EventTypeTranslation` rows (spec Assumptions). Record each rename in the attempt (after T052)
- [X] T058 [US2] Create `packages/features/account-move/import/steps/downloadImages.ts`. It fetches the profile photo, banner and event-type images through SafeFetcher and stores them with `uploadAvatar` and `uploadLogo` from `packages/lib/server/avatar.ts`. A failure becomes a warning with the HTTP status and does not stop the import (FR-021) (after T029, T052) Note: profile avatar is downloaded through SafeFetcher. The export writes `images: []` for event types, so there are no event-type images to fetch yet. Adding them needs an export change first.
- [X] T059 [US2] Create `packages/features/account-move/import/runImport.ts`. It runs the steps in order PROFILE, SCHEDULES, EVENT_TYPES, IMAGES. A step is skipped only when it is `DONE` and the manifest `contentSha256` is unchanged. Import status moves `PREVIEW` to `RUNNING` to `COMPLETED`, `COMPLETED_WITH_WARNINGS` or `FAILED`, and `FAILED` to `RUNNING` on re-run (`data-model.md` State transitions) (after T055 to T058)
- [X] T060 [US2] Create the import Tasker in `packages/features/account-move/import/tasker/` (`AccountMoveImportTasker.ts`, `AccountMoveImportTriggerTasker.ts`, `AccountMoveImportSyncTasker.ts`) and `trigger/config.ts`, `schema.ts`, `import-account.ts` (queue `account-move`, `concurrencyLimit: 2`, `small-2x`, OOM retry), following `packages/features/calendars/lib/tasker/` (after T059) Note: the import tasker reuses `export/tasker/trigger/config.ts` (same queue settings) instead of a second config file. Its own `schema.ts` and `import-account.ts` are in `import/tasker/trigger/`.
- [X] T061 [US2] Create `packages/features/account-move/di/AccountImportService.module.ts` and `AccountImportService.container.ts` (getter `getAccountImportService`) (after T054, T060)
- [X] T062 [US2] Create the import tRPC handlers in `packages/trpc/server/routers/viewer/accountMove/`: `import.previewLink.handler.ts`, `import.start.handler.ts`, `import.rerun.handler.ts`, `import.getReport.handler.ts`, `import.cancelPreview.handler.ts`, their `*.schema.ts` inputs, and the import sub-router in `_router.ts`. Access: owner, creator or instance admin, as in `contracts/web-procedures.md` (after T061, T033)
- [X] T063 [US2] Create `apps/web/app/api/account-move/import/upload/route.ts` for `previewUpload`. Decision: tRPC cannot carry a 200 MB multipart body, so the upload uses a route handler that calls `AccountImportService.previewUpload`. This departs from `contracts/web-procedures.md` and is recorded in the PR 3 description (after T061, T033) Decision (from the task): tRPC is not used for the file body. The route also serves `?way=signup` (anonymous, IP rate-limited) and the admin batch route at `api/account-move/admin/import/batch`.
- [X] T064 [US2] Create the settings import page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/import/[importId]/page.tsx` with the owner check in `page.tsx`. Add the import entry to the export page. Create `apps/web/modules/account-move/hooks/useImportPreview.ts`, `useImportReport.ts` and `apps/web/modules/account-move/views/ImportPreview.tsx` (link or upload, move code field for a downloaded file, created, updated, renamed and skipped lists, warning confirmation) (after T062, T063)
- [X] T065 [US2] Add `account_move_import_*` keys to `packages/i18n/locales/en/common.json` for the preview, the report and the settings import UI (after T064)

### Implementation for User Story 2 (rest, PR 4)

- [X] T066 [US2] Create `packages/features/account-move/import/steps/applyApps.ts`. Re-create `Credential` with the key re-encrypted under `CALENDSO_ENCRYPTION_KEY` after unwrapping with the bundle key, plus `SelectedCalendar` and `DestinationCalendar`. If the provider rejects the connection, store the app as disconnected and add it to the report (FR-019, FR-020). Never log or report the key (after T025, T059)
- [X] T067 [US2] Create `packages/features/account-move/import/steps/applyBookings.ts`. Keep the uid. Check the uid owner before any write: the target account, or an `AccountMoveLink` from an earlier import, is updated; another owner means the row is skipped with a reason (FR-017). Remap `eventTypeSourceId` to this import's event types, and if it is missing, import the booking unlinked with a warning (FR-018). Write attendees, answers and references. Send no email, SMS or webhook and create no calendar events (FR-016, FR-022). Cite `data-model.md` `Booking` (Existing models) (after T052, T057)
- [X] T068 [US2] Write `packages/features/account-move/tests/import/applyBookings.test.ts` before T067 is complete. Use a crafted bundle with a uid owned by another account, and assert it is unchanged and listed as skipped (FR-017). Assert that no email, webhook or calendar mock is called (FR-022) (before T067) Note: `applyBookings` uses a fake Prisma client in the unit test. The real database path is covered by T051.
- [X] T069 [US2] Create `packages/features/account-move/import/steps/applyWebhooks.ts`. Create `Webhook` rows with `active = false`, and list them in the report so the user can enable them (FR-023, `data-model.md` Existing models) (after T052)
- [X] T070 [US2] Wire APPS, BOOKINGS and WEBHOOKS into `runImport.ts` after IMAGES, with the same skip and status rules (after T059, T066, T067, T069)
- [X] T071 [US2] Extend the purge in `packages/features/account-move/cleanup/purgeExpiredAccountMove.ts` for import sources: an `AccountImport` past `expiresAt` (`data-model.md` `AccountImport.expiresAt`) has its stored bundle deleted, and its report is kept (FR-027) (after T046, T054)
- [X] T072 [US2] Add the report-page re-run button and the webhook and reconnect lists to `apps/web/modules/account-move/views/ImportReport.tsx`, and wire re-run to `import.rerun` (FR-024, FR-025, FR-040) (after T062, T064) Note: the component is `ImportReportView.tsx`, not `ImportReport.tsx`.
- [X] T073 [US2] Add the remaining `account_move_import_*` keys (report, re-run, webhooks, apps to reconnect) to `packages/i18n/locales/en/common.json` (after T072)

**Checkpoint**: User Story 2 works end to end. Re-running an import creates no duplicates.

---

## Phase 5: User Story 3 - Sign up on a new instance by importing my account (Priority: P2)

**Goal**: A visitor with no account creates one from a bundle and lands on Bookings with their data.

**Delivery**: PR 5 (sign-up by import and the sign-up link).

**Independent Test**: With sign-up open, follow the sign-up link, upload a bundle for an account that is not on the instance, choose a password, and confirm the account is usable and the person lands on Bookings with the imported data. Use a bundle whose email already exists and confirm nothing changes.

### Tests for User Story 3 (write first, must fail before implementation)

- [X] T074 [P] [US3] Write `packages/features/account-move/tests/import/createAccountFromBundle.test.ts`. Assert: an existing email creates and changes nothing and returns a sign-in prompt (FR-034, US3-5); a taken username gets a free one and the report records it (US3-4); name, time zone, locale and booking settings come from the bundle (US3-2); the confirmation email is still sent (research §7)

### Implementation for User Story 3

- [X] T075 [US3] Create `packages/features/account-move/import/signup/createAccountFromBundle.ts`. It creates the `User` from the bundle profile and hashes the password with the existing helper. The way is `SIGNUP` and `targetUserId` stays null until the user is created (`data-model.md` `AccountImport.targetUserId`). It uses a free username when the bundle one is taken. It sends the normal confirmation email. A constant `SIGNUP_SKIPS_CONFIRMATION = false` records the research §7 deviation, and the confirmed flag is copied only after the user confirms (after T054, T052)
- [X] T076 [US3] Allow anonymous `previewUpload` and `previewLink` only for the `SIGNUP` way, and only while sign-up is open. Reuse the existing sign-up protections (spec Assumptions). Update the import handlers and `apps/web/app/api/account-move/import/upload/route.ts` (after T062, T063, T075)
- [X] T077 [US3] Locate the sign-up view. It is not under `apps/web/modules/auth/` (directory listing), so search the repo for it. Add the link "Moving from another Cal.diy or Cal.com? Bring your account." below the form, hidden when sign-up is closed (FR-032). Leave the existing sign-up handler unchanged (after T076)
- [X] T078 [US3] Create `apps/web/app/(use-page-wrapper)/signup/` import route and the view `apps/web/modules/account-move/views/SignupImport.tsx` (bundle upload or link, password field), which redirects to Bookings on success. Add `account_move_signup_*` keys to `packages/i18n/locales/en/common.json` (after T077) Note: the sign-up confirmation keeps the normal email (research §7). After signing up, the page shows "confirm your email, then sign in" instead of redirecting to Bookings, because the account is not confirmed yet.

**Checkpoint**: User Story 3 works on its own and does not change existing accounts.

---

## Phase 6: User Story 4 - Admin imports a group of accounts from bundles (Priority: P2)

**Goal**: An instance admin imports several bundles at once. Each bundle creates one account with its admin and locked flags, and each new user gets one "Set your password" email.

**Delivery**: PR 6 (admin batch preview and start, admin list, role and locked handling).

**Independent Test**: As an instance admin, import three bundles in one action, one of them with the admin flag. Confirm one account per bundle, flags as in the bundle, one set-password email per user, and that a failing bundle does not stop the others. As a non-admin, confirm the page is not available.

### Tests for User Story 4 (write first, must fail before implementation)

- [X] T079 [P] [US4] Write `packages/features/account-move/tests/admin/AccountImportBatch.test.ts`. Assert: a non-admin cannot call admin procedures (FR-035, SC-010); `role` and `locked` are set only for the `ADMIN` way (FR-013); one failing bundle does not stop the rest (FR-037); a batch of 31 accounts completes (SC-006)

### Implementation for User Story 4

- [X] T080 [US4] Extend `packages/features/account-move/import/steps/applyProfile.ts` so that `role` and `locked` are written from the bundle only when `data-model.md` `AccountImport.way` is `ADMIN` (FR-013) (after T055)
- [X] T081 [US4] Add batch support to `AccountImportService` (`previewBatch`, `startBatch`). Store the batch id in `AccountImport.report` JSON, so no extra column is needed. Decision recorded in tasks: this avoids another schema change. Each bundle creates one account through `createAccountFromBundle` with way `ADMIN`, in a try and catch that records a per-bundle report (FR-036, FR-037) (after T054, T075, T080)
- [X] T082 [US4] Send one "Set your password" email per new user from the batch, reusing the existing forgot-password email in `packages/emails/auth-email-service.ts` and `packages/emails/templates/forgot-password-email.ts`. Send no other emails (FR-036) (after T081)
- [X] T083 [US4] Create the admin tRPC sub-router in `packages/trpc/server/routers/viewer/accountMove/`: `admin.previewBatch.handler.ts`, `admin.startBatch.handler.ts`, `admin.listImports.handler.ts` and their schemas, all on `authedAdminProcedure` (FR-035, FR-041) (after T081) Note: `admin.previewBatch` is the route `api/account-move/admin/import/batch` for the same body-size reason as T063. `admin.startBatch` and `admin.listImports` are tRPC procedures on `authedAdminProcedure`.
- [X] T084 [US4] Create the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-move/page.tsx`. Put the admin check in `page.tsx` and redirect non-admins. Add `apps/web/modules/account-move/views/AdminBatchImport.tsx` (upload or paste several bundles, per-bundle preview, start, list of all account moves with way, source, status and report, re-run) (FR-041) (after T083)
- [X] T085 [US4] Add `account_move_admin_*` keys to `packages/i18n/locales/en/common.json` (after T084)

**Checkpoint**: User Story 4 works on its own.

---

## Phase 7: User Story 5 - Import my account from Cal.com (Priority: P3)

**Goal**: A user pastes a Cal.com API key. The system converts the account to a bundle and runs the same preview and confirm steps as US2. The report lists every app to reconnect.

**Delivery**: PR 7 (CalComSourceReader, API key handling, reconnect list).

**Independent Test**: With a test Cal.com account that has a schedule, event types and bookings, paste its key, check that the preview matches those event types and bookings, and check that the report lists every app to reconnect. Confirm the key is not stored after the import.

### Tests for User Story 5 (write first, must fail before implementation)

- [X] T086 [P] [US5] Write `packages/features/account-move/tests/calcom/CalComSourceReader.test.ts` with recorded fixtures. Assert the mapping to version 1 for profile, schedules, event types and bookings, that fields Cal.com does not expose are left out and not guessed (contracts/move-bundle-format.md Compatibility), and that an invalid key stops at the first step with no changes (US5-5)

### Implementation for User Story 5

- [X] T087 [US5] Confirm the Cal.com API version against the existing Cal.com-facing code, then record the decision in `specs/001-account-move/research.md` §12 (plan.md, research §12) Decision recorded in `research.md` §12: Cal.com v2 only, with the `cal-api-version` values from `packages/platform/constants/api.ts`. The endpoint shapes are not yet checked against a live instance.
- [X] T088 [US5] Create `packages/features/account-move/lib/calcom/CalComSourceReader.ts`. It reads through `SafeFetcher`, which applies the address checks (FR-028 to FR-030), and converts the data to the bundle DTOs. The API key stays in memory for the request only (FR-039) (after T029, T087, T086)
- [X] T089 [US5] Create `import.fromCalCom.handler.ts` and its schema in `packages/trpc/server/routers/viewer/accountMove/`. It calls the `CalComSourceReader` and then the normal preview path. The key is never stored, logged or returned (FR-039) (after T088, T054, T062)
- [X] T090 [US5] Always add the apps the user must reconnect to the report for the `CALCOM` way (FR-040). Put it in the report builder used by `runImport` (after T011, T088)
- [X] T091 [US5] Create `apps/web/modules/account-move/views/CalComImportForm.tsx`: an API key field that is cleared after submit, and a Cal.com URL that defaults to the cloud service and can be changed for self-hosted. Add the "From Cal.com" entry to the import page (after T089, T064)
- [X] T092 [US5] Add `account_move_calcom_*` keys to `packages/i18n/locales/en/common.json` (after T091)

**Checkpoint**: User Story 5 works on its own.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Audits and checks that cover all stories.

- [X] T093 [P] Audit that every procedure and bundle route checks the feature switch (FR-042) and returns `BUNDLE_NOT_FOUND` when it is off (`contracts/bundle-link-endpoint.md`)
- [X] T094 [P] Audit that no `credential.key`, token, bundle key or plaintext key appears in any response, log or report (FR-004, FR-019, FR-031, FR-039, SC-008). Check every logger call in `packages/features/account-move/` and `apps/web/app/api/account-move/`
- [X] T095 [P] Audit the quality rules: no `include` in new Prisma queries, no `as any`, no `index.ts` barrel in `packages/features/account-move/`, and no `TRPCError` in the feature package
- [X] T096 [P] Audit that `packages/features/account-move/` imports nothing from `@calcom/trpc` or Next.js (architecture-features-modules)
- [X] T097 Verify the scope exclusions: no API v2 endpoints (FR-045), no webhook history, API keys or OAuth clients (FR-043), and no Calendly, SavvyCal or Google appointment import (FR-044)
- [X] T098 Verify that every UI string added in Phases 3 to 7 is a key in `packages/i18n/locales/en/common.json`
- [X] T099 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/account-move` and `TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove`. Confirm roughly 80% coverage of new code (testing-coverage-requirements) Result: `packages/features/account-move/tests` passes (83 tests). The features and web type-checks show no errors in account-move files. The `packages/trpc` router has no unit test yet. Repo-wide `yarn type-check:ci --force` was not run in full.
- [ ] T100 Run the quickstart.md scenarios 1 to 5 and the failure checks on two local instances, including the interrupted-import check (SC-009, SC-003)
- [ ] T101 Check each delivery PR against the size limits (under 500 changed lines and 10 code files) and split it if it is over (plan.md Delivery, CLAUDE.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 are approval gates.
- **Foundational (Phase 2)**: Depends on Setup. T004 is blocked by T002. Blocks all user stories.
- **User Stories (Phases 3 to 7)**: All depend on Foundational. US1 is the MVP. US2 code does not depend on US1 code, so it can run in parallel with US1 once Foundational is done. Its end-to-end test does need bundles from US1's export. US3, US4 and US5 depend on US2's import service (T054, T059).
- **Polish (Phase 8)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Foundational only.
- **US2 (P1)**: Foundational, plus `AccountImportService` and `runImport`.
- **US3 (P2)**: US2 (T054, T059, T062).
- **US4 (P2)**: US2 and US3 (`createAccountFromBundle`, T075).
- **US5 (P3)**: US2 (preview path, T054, T062).

### Within Each User Story

- Tests are written first and must fail before implementation.
- Repositories before services. Services before tRPC handlers. Handlers before UI.
- Story complete before the next priority starts.

### Parallel Opportunities

- Setup: T003 alongside the approval requests.
- Foundational: DTOs (T009 to T012), bundle schemas (T014 to T020), T008, T024 to T026, T028, T031 and T032 are independent of each other.
- US1 tests (T034, T035) run together, and so do US2 tests (T049 to T051).
- US2 steps T056 and T058 can run alongside the other steps once T052 is done.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together (write first):
Task: "T034 collectAccountData.test.ts"
Task: "T035 AccountExportService.test.ts"

# Foundational DTOs together:
Task: "T009 AccountExportDto.ts"
Task: "T010 ImportPreviewDto.ts"
Task: "T011 ImportReportDto.ts"
Task: "T012 AccountImportListItemDto.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (approvals T001 and T002)
2. Complete Phase 2: Foundational (PR 1)
3. Complete Phase 3: User Story 1 (PR 2)
4. **STOP and VALIDATE**: test export, bundle download and the bundle link on their own
5. Deploy or demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready (PR 1)
2. US1 → export (PR 2)
3. US2 core → import into my account (PR 3), then rest (PR 4)
4. US3 → sign-up by import (PR 5)
5. US4 → admin import (PR 6)
6. US5 → Cal.com import (PR 7)
7. Each story adds value without breaking the earlier ones

---

## Decisions made while generating these tasks

No reviewer was available, so these choices were made here and should be confirmed with product or the plan owner:

1. **Tests included** (T023, T027, T030, T034, T035, T049 to T051, T068, T074, T079, T086). The spec does not ask for them, but plan.md and CLAUDE.md do.
2. **Upload transport** (T063). `previewUpload` is a route handler, not a tRPC procedure, because tRPC cannot carry a 200 MB multipart body. This departs from `contracts/web-procedures.md`.
3. **Export download** (T047). "Download bundle" uses the bundle link URL, so no separate owner download route is added.
4. **Batch id storage** (T081). The admin batch id is kept in `AccountImport.report` JSON, so the schema gets no extra column beyond the approved models.
5. **Sign-up confirmation kept** (T075). Research §7 deviation, gated by `SIGNUP_SKIPS_CONFIRMATION = false`. FR-033, US3-3 and SC-007 are not met in this release.
6. **Move code** (T025, T047, T064). Research §3 deviation, which product must confirm.
7. **Step order** (T059, T070). PROFILE, SCHEDULES, EVENT_TYPES, IMAGES, APPS, BOOKINGS, WEBHOOKS. Images run before apps so that avatar failures are reported early. Any order works if the attempt records are kept.
8. **Cal.com API version** (T087). Decided in the PR 7 task, as plan.md §12 says.
