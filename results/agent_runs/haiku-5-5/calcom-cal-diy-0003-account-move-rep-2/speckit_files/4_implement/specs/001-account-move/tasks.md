# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included where the spec or plan requires automated verification: FR-013, FR-015, FR-018, FR-020, FR-028, FR-029, FR-032 to FR-035, SC-003, SC-005, SC-006, SC-009, SC-010, and the Vitest/integration rules in plan.md. No separate TDD mandate beyond that.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3). Foundational work (Phase 2) blocks all stories.

**PR mapping**: plan.md "Delivery in PRs" splits the feature into eight draft PRs. Each phase names the PR(s) its tasks belong to. Phase 2 is grouped under subheadings by PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1 to US6, from spec.md. Setup, Foundational and Polish tasks have no story label.
- Every task names exact file paths. Field citations use `data-model.md` `Entity.field`.

## Path Conventions

Web application inside the monorepo, per plan.md "Source Code":
- Domain code: `packages/features/account-move/`
- Shared helpers and DTOs: `packages/lib/`
- Prisma: `packages/prisma/`
- tRPC routers: `packages/trpc/server/routers/viewer/accountMove/`
- Routes and UI: `apps/web/app/`, `apps/web/modules/account-move/`
- Emails and translations: `packages/emails/`, `packages/i18n/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Environment settings and a clean baseline before any change

- [X] T001 Record baseline results before changes: `yarn type-check:ci --force` and `TZ=UTC yarn test` on `main`, saved to `/tmp/account-move-baseline.log` (ci-type-check-first rule)
- [X] T002 [P] Document `ACCOUNT_MOVE_STORAGE_DIR` (no default, must be writable) and `ACCOUNT_MOVE_MAX_BYTES` (default `209715200`, i.e. 200 MB) in `.env.example` (research D14, D15; spec FR-015)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, bundle codec, token and crypto helpers, DTOs, storage and the outbound fetch policy. No user story can start until this phase is complete.

**Approval gate**: T003 and T004 change `packages/prisma/schema.prisma` and need approval (CLAUDE.md "Ask first"; plan.md open item 1). They are listed here so the work is ready. They are not applied until approval is given.

**PR 1 (schema, flag, DTOs, token helpers)**:

- [X] T003 Add enums `AccountExportStatus`, `AccountImportWay`, `AccountImportSourceKind`, `AccountImportStatus`, `AccountMoveEntityType` and models `AccountExport`, `AccountImport`, `AccountMoveIdMap` to `packages/prisma/schema.prisma` exactly as in `data-model.md` (fields `AccountExport.id/userId/status/tokenEncrypted/storagePath/sizeBytes/sha256/errorCode/createdAt/readyAt/expiresAt`, `AccountImport.id/targetUserId/startedByUserId/way/sourceKind/sourceLink/sourceInstance/sourceUserId/uploadStoragePath/status/report/expiresAt/createdAt/updatedAt`, `AccountMoveIdMap.id/sourceAccountKey/entityType/sourceId/targetId/targetUserId/createdAt`). **Needs approval before applying.**
- [X] T004 Generate `packages/prisma/migrations/<timestamp>_account_move/migration.sql` (`yarn prisma migrate dev --create-only --name account_move`) containing: the partial unique index `AccountExport(userId) WHERE status IN ('PENDING','READY')` (data-model.md: `AccountExport.status`, `AccountExport.userId`; research D5); the index on `AccountExport.expiresAt`; the `AccountImport(targetUserId, status)` index (data-model.md: `AccountImport.targetUserId`, `AccountImport.status`); the unique key `AccountMoveIdMap(sourceAccountKey, entityType, sourceId)` (data-model.md: `AccountMoveIdMap.sourceAccountKey`, `AccountMoveIdMap.entityType`, `AccountMoveIdMap.sourceId`); and an `INSERT ... ON CONFLICT ("slug") DO NOTHING` seeding `Feature` slug `account-move` with `enabled = false` (research D21, data-prisma-feature-flags rule). Depends on T003.
- [X] T005 Add `account-move` to `AppFlags` in `packages/features/flags/config.ts` so `FeatureId` accepts it (research D21; spec FR-050)
- [X] T006 [P] Create `packages/lib/dto/accountMove.ts` with Zod schemas and types `ExportDto`, `ImportDto`, `ImportPreviewDto`, `AccountMoveManifestDto`. The manifest schema uses `formatVersion: z.literal(1)`. Status fields are string-literal unions, not Prisma enums (data-dto-boundaries rule; contracts/trpc-account-move.md `ExportDto`; contracts/bundle-format.md manifest table)
- [X] T007 [P] Create `packages/lib/server/accountMove/token.ts`: generate a 32-byte random token encoded base64url (43 characters); encrypt and decrypt it with `symmetricEncrypt`/`symmetricDecrypt` from `packages/lib/crypto.ts` for storage in `AccountExport.tokenEncrypted` (data-model.md: `AccountExport.tokenEncrypted`); compare with `crypto.timingSafeEqual` (research D3; contracts/bundle-link.md)

**PR 2 (bundle codec)**:

- [X] T008 [P] Create `packages/features/account-move/bundle/CredentialCipher.ts`: HKDF-SHA256 with ikm = move code, salt = export ID, info `account-move/credentials/v1`, length 32; AES-256-GCM encrypt and decrypt with the payload shape `{alg, iv, tag, ciphertext}` from contracts/bundle-format.md (research D7; spec FR-020)
- [X] T009 [P] Create `packages/features/account-move/bundle/BundleWriter.ts`: write gzip (`node:zlib`) over NDJSON as a stream, manifest on line 1, then one record per line; return `sizeBytes` and `sha256` for `AccountExport.sizeBytes` and `AccountExport.sha256` (research D1; contracts/bundle-format.md)
- [X] T010 Create `packages/features/account-move/bundle/BundleReader.ts`: stream gunzip and readline; count bytes and abort past `ACCOUNT_MOVE_MAX_BYTES`; refuse any `formatVersion` other than 1 with a clear `ErrorWithCode` message; skip unknown `kind` values with a warning; treat a count mismatch as a warning (research D2, D15; spec FR-012, FR-013, FR-015). Depends on T006, T009.
- [X] T011 [P] Create `packages/features/account-move/bundle/BundleReader.test.ts` and a writer round-trip test in `packages/features/account-move/bundle/BundleWriter.test.ts`: round trip, size limit, unknown version refused, unknown kind skipped (spec FR-013, FR-015). Depends on T009, T010.

**PR 1 and PR 6 (storage and fetch policy, moved forward because US2 link preview needs them)**:

- [X] T012 [P] Create `packages/lib/server/accountMove/storage.ts`: write to a temp file and rename into `ACCOUNT_MOVE_STORAGE_DIR`; return a relative path for `AccountExport.storagePath` and `AccountImport.uploadStoragePath`; delete the file before the row is changed (research D14)
- [X] T013 [P] Create `packages/features/account-move/fetch/fetchExternalForAccountMove.ts`: call `validateUrlForSSRF` (`packages/lib/ssrfProtection.ts`) before the request and before every redirect hop; `AbortSignal.timeout(60000)`; manual redirect loop of at most 5 hops; cap the error body at its first 1 KB for the report (research D12; spec FR-044, FR-045, FR-046, FR-024). Decision recorded at generation: this helper is placed in Phase 2 instead of PR 6 because US2 link preview depends on it.
- [X] T014 Verify plan.md open item 4 in `packages/lib/ssrfProtection.ts`: on `IS_SELF_HOSTED`, `validateUrlCore` must skip the DNS private-IP check, so private-network and plain-HTTP pulls work on self-hosted (spec FR-044). Do not change shared webhook behaviour. If it does not skip, add an option the fetch helper passes in, and record the finding in research.md D12. Depends on T013.

**PR 1 (repositories, DI and report redaction)**:

- [X] T015 [P] Create `packages/features/account-move/repositories/AccountExportRepository.ts`, `AccountImportRepository.ts` and `AccountMoveIdMapRepository.ts` using explicit `select` only. `tokenEncrypted` and any credential field are selected only by the dedicated methods that need them, never returned in DTO-shaped results (CLAUDE.md; data-prefer-select; plan.md Constitution Check). Depends on T004.
- [X] T016 Create DI tokens in `packages/features/account-move/di/tokens.ts`, one `*.module.ts` per repository in `packages/features/account-move/di/`, and re-export the tokens from `packages/features/di/tokens.ts` (patterns-dependency-injection rule). Depends on T015.
- [X] T017 [P] Create `packages/features/account-move/import/report/ImportReport.ts` with the redaction filter used by report JSON and the logger boundary. It removes move codes, decrypted credential payloads and Cal.com keys (research D22; spec FR-020, SC-010)

**Checkpoint**: Foundation ready. T019 is the gate before any user story starts.

- [ ] T018 Run `yarn prisma generate` and `cd packages/trpc && yarn build` after the schema change (ci-git-workflow rule). Depends on T004 (after approval).
- [X] T019 Run `yarn type-check:ci --force` and confirm no new errors compared with `/tmp/account-move-baseline.log`. Depends on T005 to T018.

---

## Phase 3: User Story 1 - Export my account as a move bundle (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates an export, gets an email when it is ready, downloads the bundle, and opens a bundle link with no session.

**Independent Test**: Sign in as a user with event types, availability, a connected calendar and bookings. Create an export, wait for READY, download the bundle, open the link in a private window, and confirm the bundle holds only that user's data (spec US1 Independent Test).

**PR 3 (build and serve exports), with PR 7 export routers and page pulled in so US1 is usable end to end**

### Tests for User Story 1

- [ ] T020 [P] [US1] Unit test for the export lifecycle in `packages/features/account-move/export/AccountExportService.test.ts`: create replaces an active export and marks the old one `DELETED` (data-model.md: `AccountExport.status`; spec FR-007), delete removes the file before `DELETED` (spec FR-008)
- [ ] T021 [P] [US1] Integration test `packages/features/account-move/export/AccountExportBuilder.integration-test.ts`: the export holds only the exporter's rows; `password`, `twoFactorSecret` and backup-code keys are absent (spec SC-006, FR-002, FR-003)
- [ ] T022 [P] [US1] Route test `apps/web/app/api/account-move/bundle/[exportId]/route.test.ts`: wrong token, missing token, unknown ID, `PENDING`, `FAILED` and `DELETED` all return the same 404 body; an expired `READY` export returns 404 and removes its file (contracts/bundle-link.md; spec FR-009, US1 AC4, AC6)

### Implementation for User Story 1

- [X] T023 [US1] Create `packages/features/account-move/export/AccountExportBuilder.ts`: gather the user's profile (allowlisted fields, stored settings copied as is, FR-004), schedules, event types, apps, bookings within 24 months, and webhooks, all scoped by `userId` (spec FR-002, FR-004; data-model.md: `AccountExport.userId`)
- [X] T024 [US1] Create `packages/features/account-move/export/AccountExportService.ts`: `create` runs in a transaction that marks the user's `PENDING` or `READY` export `DELETED`, deletes its file, and inserts a new `PENDING` row with `expiresAt = createdAt + 7 days` (data-model.md: `AccountExport.expiresAt`, `AccountExport.status`; research D5); `get`; `delete` removes the file, then sets `DELETED` (research D5; spec FR-007, FR-008)
- [X] T025 [US1] Add `buildExport(exportId)` to `AccountExportService.ts`: stream the builder through `BundleWriter` into storage, then set `READY`, `readyAt`, `sizeBytes`, `sha256` and `storagePath` (data-model.md: `AccountExport.readyAt`, `AccountExport.storagePath`, `AccountExport.sizeBytes`, `AccountExport.sha256`); on failure set `FAILED` with a short `errorCode` only (data-model.md: `AccountExport.errorCode`; research D22). Depends on T009, T012, T023, T024.
- [X] T026 [US1] Create `packages/features/account-move/tasker/types.ts` (ITasker, payloads that carry IDs only, research D6), `AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts` and `AccountMoveSyncTasker.ts` for `accountMove.buildExport`. Selection follows `ENABLE_ASYNC_TASKER`. Depends on T025.
- [X] T027 [US1] Create `packages/features/account-move/tasker/trigger/config.ts`, `schema.ts` (Zod payload with `exportId` only) and `build-export.ts` (`schemaTask` with `machine`, `retry` including `outOfMemory`, and a queue), following `packages/features/calendars/lib/tasker/trigger/config.ts` (patterns-trigger-dev rule). Depends on T026.
- [X] T028 [US1] Create `packages/features/account-move/tasker/trigger/cleanup-expired.ts` and `apps/web/app/api/cron/account-move-cleanup/route.ts` for self-hosted without Trigger.dev. The cron route checks the same secret as the other cron routes. Expired exports are removed (data-model.md: `AccountExport.expiresAt`; spec FR-008; research D6). Depends on T025.
- [X] T029 [US1] Create `packages/emails/templates/accountMoveExportReadyEmail.ts` and send it from `buildExport` when the export becomes `READY` (spec FR-005). Depends on T025.
- [X] T030 [US1] Create the public bundle link route `apps/web/app/api/account-move/bundle/[exportId]/route.ts` with the headers in contracts/bundle-link.md (`Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`). Compare the token with the decrypted `tokenEncrypted` (data-model.md: `AccountExport.tokenEncrypted`). Return the same 404 when the flag is off (contracts/bundle-link.md; research D4, D21). Depends on T007, T015, T025.
- [X] T031 [US1] Create tRPC routers in `packages/trpc/server/routers/viewer/accountMove/`: `_router.ts`, `export.create.handler.ts`, `export.get.handler.ts`, `export.delete.handler.ts`. Handlers are thin and map `ErrorWithCode` through middleware. Each checks the flag and returns `NOT_FOUND` when it is off (contracts/trpc-account-move.md Export section). Mount the router in `packages/trpc/server/routers/viewer/_router.tsx`. Depends on T024, T025.
- [ ] T032 [US1] Create the export page `apps/web/app/(use-page-wrapper)/settings/my-account/account-move/page.tsx` (permission and flag checks in `page.tsx`, not `layout.tsx`) and `apps/web/modules/account-move/views/ExportView.tsx` with "Create export", "Download bundle", "Copy bundle link", and the move code shown next to the file (spec FR-005; research D7). Hooks go in `apps/web/modules/account-move/hooks/` and use tRPC only (architecture-features-modules rule). Depends on T031.
- [ ] T033 [US1] Add all US1 UI strings and the export-related error keys (`account_move_bundle_too_large` and similar, per contracts/trpc-account-move.md) to `packages/i18n/locales/en/common.json`. Depends on T032.

**Checkpoint**: User Story 1 works end to end: export, email, download, bundle link, and replacement and deletion rules.

---

## Phase 4: User Story 2 - Import my account into another instance (Priority: P1)

**Goal**: A signed-in user imports from an uploaded bundle or a pasted bundle link. They see a preview, confirm, get a report, and can re-run without duplicates.

**Independent Test**: On a fresh instance, import a bundle from an existing account. Compare event types, working hours, apps and bookings with the source. Run the import again and confirm nothing is duplicated (spec US2 Independent Test).

**PR 4 (import engine for profile, schedules and event types), PR 6 (apps, credentials, images), PR 7 (import pages and routers)**

### Tests for User Story 2

- [X] T034 [P] [US2] Unit test `packages/features/account-move/import/EventTypeSlugResolver.test.ts`: a matching slug from the same source account updates in place; any other clash becomes `-2`, then the next free number (spec FR-017; research D8)
- [ ] T035 [P] [US2] Integration test `packages/features/account-move/import/AccountImportService.integration-test.ts`: importing the same bundle twice creates zero duplicate event types (spec SC-003, FR-025); a second concurrent start is refused (spec FR-026; data-model.md: `AccountImport.status`)
- [ ] T036 [P] [US2] Unit test for the `SETTINGS` way in `packages/features/account-move/import/steps/profile.test.ts`: `email`, `isAdmin` and `locked` stay unchanged; other profile settings follow the bundle (spec FR-028, FR-029; data-model.md: `AccountImport.way`)

### Implementation for User Story 2

- [X] T037 [US2] Create `packages/features/account-move/import/AccountImportService.ts` with `preview` (dry run through the same code path as apply, research D17), `start`, `rerun` (reads the stored report and id map), and `list`. It records `way`, `sourceKind`, `sourceLink`, `sourceInstance`, `sourceUserId`, `status` and `report`, and sets `expiresAt` to 30 days for uploads and pasted links (data-model.md: `AccountImport.way`, `AccountImport.sourceKind`, `AccountImport.sourceLink`, `AccountImport.sourceInstance`, `AccountImport.sourceUserId`, `AccountImport.status`, `AccountImport.report`, `AccountImport.expiresAt`; spec FR-049). Depends on T010, T016.
- [X] T038 [US2] Add the import lock to `AccountImportRepository.ts`: a conditional `UPDATE` on `targetUserId` where no `RUNNING` row exists, run inside a transaction. Refused starts return the "import already in progress" message (data-model.md: `AccountImport.targetUserId`, `AccountImport.status`; research D16; spec FR-026). Depends on T015.
- [X] T039 [US2] Add the id-map methods to `AccountMoveIdMapRepository.ts`. Preload the map for the run and join with `Map` lookups, never nested scans (data-model.md: `AccountMoveIdMap.sourceAccountKey`, `AccountMoveIdMap.entityType`, `AccountMoveIdMap.sourceId`, `AccountMoveIdMap.targetId`, `AccountMoveIdMap.targetUserId`; plan.md performance goals). Depends on T015.
- [X] T040 [US2] Create `packages/features/account-move/import/steps/profile.ts`: copy the stored settings and the name, username, time zone, locale and booking-page fields. Omit `email` on `SETTINGS`. Apply `isAdmin` and `locked` only on `ADMIN` (spec FR-004, FR-028, FR-029, FR-033; data-model.md: `AccountImport.way`). Depends on T037.
- [X] T041 [US2] Create `packages/features/account-move/import/steps/schedules.ts`: availability rules, date overrides, travel schedules and out-of-office entries, mapped through the id map (spec FR-010; data-model.md: `AccountMoveIdMap.entityType` value `SCHEDULE`). Depends on T039.
- [X] T042 [US2] Create `packages/features/account-move/import/EventTypeSlugResolver.ts` with the `-2` rule and the source-account match (research D8; spec FR-017; data-model.md: `AccountMoveIdMap.sourceAccountKey`). Depends on T039.
- [X] T043 [US2] Create `packages/features/account-move/import/steps/eventTypes.ts`: create or update by id map, with locations, booking fields, limits, per-app settings, translations and host links. Event-type translations are included (spec Assumptions; data-model.md: `AccountMoveIdMap.entityType` value `EVENT_TYPE`). Depends on T042.
- [X] T044 [US2] Create `packages/features/account-move/import/steps/images.ts`: download profile, banner and event-type images through `fetchExternalForAccountMove`, store them as `Avatar` rows, and rewrite URLs to `/api/avatar/...`. A failed image is left empty with a report warning and does not fail the import (spec FR-021; research D13). Depends on T013.
- [X] T045 [US2] Create `packages/features/account-move/import/steps/apps.ts`: re-create `Credential`, `SelectedCalendar` and `DestinationCalendar` on the target. Decrypt credentials with `CredentialCipher` using the move code, then re-encrypt with the target's `CALENDSO_ENCRYPTION_KEY`. Without a move code, list the app as needing reconnect. Never return or log the key (spec FR-019, FR-020, US2 AC7; research D7; plan.md open item 2 for sign-off). Depends on T008, T013.
- [X] T046 [US2] Create `packages/features/account-move/import/WebhookWriter.ts` and `steps/webhooks.ts`: write webhook subscriptions with `active: false` in every way in. Run the URL through `validateUrlForSSRFSync` (spec FR-023; research D11). Depends on T039.
- [X] T047 [US2] Wire `ImportReport.ts` into the engine: each step records `{created, updated, skipped, warnings[]}`, and failed downloads record the HTTP status and first 1 KB of the body. The report is written through the redaction filter (data-model.md: `AccountImport.report`; spec FR-024, SC-008; research D17, D22). Depends on T017, T037.
- [ ] T048 [US2] Create `apps/web/app/api/account-move/upload/route.ts`: stream the upload, enforce the byte limit while streaming, refuse before any data is created, store the file through `storage.ts`, and return an `uploadId` (research D15; spec FR-015; contracts/trpc-account-move.md). Depends on T012.
- [X] T049 [US2] Create the import tRPC handlers in `packages/trpc/server/routers/viewer/accountMove/`: `import.previewFromLink.handler.ts`, `import.previewFromUpload.handler.ts`, `import.start.handler.ts`, `import.get.handler.ts`, `import.rerun.handler.ts`, `import.list.handler.ts`. `get` and `rerun` allow the owner or an instance admin (spec FR-027, FR-048; contracts/trpc-account-move.md Import section). Depends on T037, T038, T048.
- [ ] T050 [US2] Create the import page `apps/web/app/(use-page-wrapper)/settings/my-account/account-move/import/page.tsx` (permission and flag checks in `page.tsx`), `apps/web/modules/account-move/views/ImportView.tsx` (paste link and move code, or upload; preview; confirm) and `ImportReportView.tsx` (report with a "Re-run" action). Depends on T049.
- [X] T051 [US2] Extend `packages/features/account-move/export/AccountExportCleanupService.ts` to remove uploads and import sources past `expiresAt` (data-model.md: `AccountImport.expiresAt`, `AccountImport.uploadStoragePath`; spec FR-049). Depends on T028, T037.
- [ ] T052 [US2] Add US2 UI strings to `packages/i18n/locales/en/common.json`. Depends on T050.

**Checkpoint**: User Story 2 works: preview, confirm, report, idempotent re-run, and an upload without a move code.

---

## Phase 5: User Story 3 - Attendees' links keep working after a move (Priority: P1)

**Goal**: Reschedule, cancel and booking links sent before the move open the same booking on a same-domain target. Imported bookings produce no side effects.

**Independent Test**: Create a booking on a source instance, record its links, move the account to a target on the same domain, and open the recorded links on the target (spec US3 Independent Test).

**PR 5 (bookings and side-effect silence)**

### Tests for User Story 3

- [ ] T053 [P] [US3] Integration test `packages/features/account-move/import/BookingWriter.integration-test.ts` with spies on the booking-notification, reminder, SMS, webhook and calendar create-event dispatchers: zero calls for an import (spec SC-005, FR-022; research D10)
- [ ] T054 [P] [US3] Integration test for the uid ownership rule: no existing row creates with the bundle `uid`; a row owned by the target is updated; a row owned by another account is skipped and reported and not changed (spec FR-018; data-model.md: `Booking.uid`; research D9)
- [ ] T055 [P] [US3] Integration test: a booking whose event type is absent from the bundle and the account is imported with no event-type link and a warning (spec edge cases; research Assumptions)
- [ ] T056 [P] [US3] Integration test `packages/features/account-move/import/steps/bookings.integration-test.ts`: a booking's `uid` resolves to the same booking, status and times on the target (spec SC-002, US3 AC1); a stored calendar reference is linked, not duplicated (spec US3 AC3)

### Implementation for User Story 3

- [X] T057 [US3] Create `packages/features/account-move/import/BookingWriter.ts`: the uid ownership check, then a write through a dedicated repository method that never calls notification, reminder, SMS, webhook or calendar create-event dispatchers (research D9, D10; spec FR-018, FR-022). Depends on T015, T039.
- [X] T058 [US3] Create `packages/features/account-move/import/steps/bookings.ts`: write attendees, booking-field answers, seats and recurring links, and restore calendar links by writing `BookingReference` rows that point to existing external IDs (data-model.md: `AccountMoveIdMap.entityType` value `BOOKING`; research D10; spec FR-011). Depends on T057.
- [X] T059 [US3] Add the `bookings` step after `eventTypes` and `apps` in the engine order used by `AccountImportService.ts` (research D17). Depends on T047, T058.

**Checkpoint**: Links keep working on a same-domain target, and no side effects are produced.

---

## Phase 6: User Story 4 - Create an account by importing (Priority: P2)

**Goal**: A person with no account creates one from a bundle on the sign-up page. A link-sourced bundle activates immediately. An uploaded file requires email confirmation.

**Independent Test**: On a fresh instance, open sign-up, choose the bundle option, supply a bundle link, set a password, and confirm the account exists with the bundle data and no confirmation email (spec US4 Independent Test).

**PR 8 (sign-up by import)**

### Tests for User Story 4

- [ ] T060 [P] [US4] Test `apps/web/app/api/auth/signup/handlers/accountMoveSignupHandler.test.ts`: a link sets `emailVerified` and sends no email (SC-009, FR-032); an upload sends exactly one `sendEmailVerification` and leaves `emailVerified` unset (SC-009, FR-032); an existing email changes nothing and returns the sign-in prompt (FR-034); a taken username asks for another (FR-035); admin and locked status are not copied (FR-033)

### Implementation for User Story 4

- [ ] T061 [US4] Create `apps/web/app/api/auth/signup/handlers/accountMoveSignupHandler.ts`: check the email and username before insert, then create the user from the profile fields `name`, `email`, `username`, `timeZone`, `locale` and booking-page settings, with the password chosen by the person (spec FR-031, FR-034, FR-035; research D18; data-model.md: `AccountImport.way` value `SIGNUP`). Depends on T037, T040.
- [ ] T062 [US4] Set `emailVerified` for a link-sourced bundle and call the existing `sendEmailVerification` for an uploaded bundle, in `accountMoveSignupHandler.ts` (research D18; spec FR-032). Depends on T061.
- [ ] T063 [US4] Hook the `signup` route to the bundle branch (`bundle: {kind: "link"|"upload", ...}`) in the signup handler set under `apps/web/app/api/auth/signup/` (contracts/trpc-account-move.md Sign-up section). Depends on T061.
- [ ] T064 [US4] Create `apps/web/modules/account-move/components/SignupBundleOption.tsx` ("Moving from another Cal.diy or Cal.com? Bring your account.", with upload and link options) and add it below the form in `apps/web/modules/signup-view.tsx` (spec FR-030). Depends on T063.
- [ ] T065 [US4] After sign-up, run the rest of the import with way `SIGNUP` and redirect the person to the Bookings page (spec US4 AC4; data-model.md: `AccountImport.way`). Depends on T059, T063.
- [ ] T066 [US4] Add the sign-up strings and the `account_move_username_taken` and `account_move_email_exists_sign_in` keys to `packages/i18n/locales/en/common.json`. Depends on T064.

---

## Phase 7: User Story 5 - Onboard a group of people from bundles (Priority: P2)

**Goal**: An instance admin creates accounts for several bundles at once. Each keeps its admin and locked status, and each new user gets a password-setup email.

**Independent Test**: As an admin, upload three bundles, one admin and one locked. Confirm three accounts with matching profiles, status and data, and one password email each (spec US5 Independent Test).

**PR 8 (admin import)**

### Tests for User Story 5

- [ ] T067 [P] [US5] Integration test `packages/features/account-move/import/AdminImport.integration-test.ts`: three bundles produce three accounts; the admin and locked flags match the bundle; `sendPasswordResetEmail` is called once per new user (spec FR-037, FR-038, SC-007); a duplicate email or username is skipped and reported while the others still import (spec FR-039)

### Implementation for User Story 5

- [X] T068 [US5] Add the `ADMIN` way to `AccountImportService.ts`: create one account per bundle from its profile, applying `isAdmin` and `locked` from the bundle, and skip bundles whose email or username already exists (spec FR-037, FR-039; data-model.md: `AccountImport.way` value `ADMIN`, `AccountImport.targetUserId`). Depends on T037, T040.
- [X] T069 [US5] Send each new user a password-setup email through `sendPasswordResetEmail` from `packages/emails/auth-email-service.ts`, using the existing forgot-password template (spec FR-038; research D19). Depends on T068.
- [X] T070 [US5] Create admin tRPC handlers `packages/trpc/server/routers/viewer/accountMove/admin.importBundles.handler.ts`, `admin.listImports.handler.ts` and `admin.rerunImport.handler.ts`. Each is guarded by the instance-admin check, and `importBundles` is per-item (spec FR-036, FR-039, FR-047, FR-048; contracts/trpc-account-move.md Admin section). Depends on T068.
- [ ] T071 [US5] Create the admin import page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` (admin check in `page.tsx`) and `apps/web/modules/account-move/views/AdminImportsView.tsx` (list of imports with way, source, status and report, and a "Re-run" action) (spec FR-036, FR-047). Depends on T070.
- [ ] T072 [US5] Add admin strings to `packages/i18n/locales/en/common.json`. Depends on T071.

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A user enters a Cal.com API key. The instance reads the profile, schedules, event types and bookings, then runs the same preview and confirm steps. The key is never stored.

**Independent Test**: With a Cal.com test account, enter its key, run the import, and compare results. Confirm the key is not stored (spec US6 Independent Test).

**PR 8 (Cal.com import)**

- [ ] T073 [US6] Verify the Cal.com v2 endpoints and response shapes against a live test account, and record them in `research.md` D20 (plan.md open item 5; research D24). This needs a test account from the user. If none is available, record the endpoints as unverified and keep the adapter behind the flag.

### Tests for User Story 6

- [ ] T074 [P] [US6] Test `packages/features/account-move/calcom/CalcomBundleAdapter.test.ts`: an invalid or revoked key fails at once, with nothing created (spec US6 AC5, contracts/trpc-account-move.md error table); the key does not appear in the bundle, report, logs or responses (spec FR-041, SC-010)

### Implementation for User Story 6

- [X] T075 [US6] Create `packages/features/account-move/calcom/CalcomBundleAdapter.ts`: read profile, schedules, event types and bookings through `fetchExternalForAccountMove`. The key is request-scoped, cleared after use and never placed in a payload (research D20; spec FR-040, FR-041, FR-042). Depends on T013, T073.
- [X] T076 [US6] Create `packages/trpc/server/routers/viewer/accountMove/calcom.import.handler.ts`: run synchronously in the request, with `apiUrl` defaulting to the hosted Cal.com address (spec FR-040; research D20; contracts/trpc-account-move.md Cal.com section). Depends on T075.
- [ ] T077 [US6] Add the app-reconnect list to the Cal.com import report, since apps cannot be read through the Cal.com API (spec FR-043; data-model.md: `AccountImport.report`). Depends on T047, T075.
- [ ] T078 [US6] Add the "From Cal.com" option with a key field and an API address field defaulting to the hosted address to `apps/web/modules/account-move/views/ImportView.tsx`, and add strings to `packages/i18n/locales/en/common.json` (spec US6 AC1). Depends on T076.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories and the release steps

- [ ] T079 [P] Redaction test: captured logs and report JSON for an import contain no move code, no decrypted credential, and no Cal.com key (spec SC-010; research D22). Depends on T017, T047.
- [ ] T080 [P] Credential test: the preview, report and API responses never contain credential values (spec FR-020). Depends on T045, T049.
- [ ] T081 [P] Flag test: with `account-move` off, every route and procedure returns the same 404 or `NOT_FOUND` (spec FR-050; research D21; contracts/bundle-link.md).
- [X] T082 Run `yarn biome check --write .` and `yarn type-check:ci --force`, and fix all new errors. Confirm no `as any`, no barrel imports and no `credential.key` in any query (CLAUDE.md).
- [ ] T083 Run the automated checks in quickstart.md: `TZ=UTC yarn vitest run packages/features/account-move`, `TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove`.
- [ ] T084 Walk through quickstart.md scenarios 1 to 6 and the failure checks on two local instances with `ENABLE_ASYNC_TASKER=false` (quickstart.md; spec SC-001 to SC-010). Record results in the PR descriptions.
- [ ] T085 Confirm each PR stays under 500 changed lines and 10 code files, following the PR table in plan.md. Split further if a PR goes over (CLAUDE.md PR size rules).
- [ ] T086 Open each PR as a draft with a conventional-commit title, starting with PR 1. Include the approval items in the PR 1 and PR 3 descriptions: schema (T003), credential design (D7, T045) and local bundle storage (D14, T012).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. T003 and T004 need approval before they are applied.
- **User Stories (Phase 3 to 8)**: All depend on Foundational. Priority order is US1 → US2 → US3 (all P1), then US4 and US5 (P2), then US6 (P3). US3 depends on US2's engine (T059). US4 and US5 depend on the engine from US2. US6 depends on US2's preview and confirm steps.
- **Polish (Phase 9)**: Depends on the stories being built

### Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent of the other stories.
- **US2 (P1)**: Starts after Foundational. Needs the bundle reader from Phase 2. It does not need US1's UI, but a real bundle comes from US1's export.
- **US3 (P1)**: Needs the bookings step from US2's engine (T059).
- **US4 (P2)**: Needs the import engine (T037) and the profile step (T040).
- **US5 (P2)**: Needs the import engine (T037) and the profile step (T040).
- **US6 (P3)**: Needs the preview and confirm path from US2, and the Cal.com test account (T073).

### Within Each User Story

- Tests before implementation where they are listed
- Repositories and services before tRPC handlers
- Handlers before UI
- Strings last, in `common.json`

### Parallel Opportunities

- T002, T006, T007, T008, T009, T011 (after T009), T012, T013, T015, T017 can run in parallel within Phase 2 where their dependencies are met
- Within each story, the tests marked [P] can run in parallel
- Different stories can be worked on in parallel after Foundational, if the team has capacity

---

## Parallel Example: User Story 2

```bash
# Launch the US2 tests together:
Task: "EventTypeSlugResolver test in packages/features/account-move/import/EventTypeSlugResolver.test.ts"
Task: "AccountImportService integration test in packages/features/account-move/import/AccountImportService.integration-test.ts"
Task: "Profile SETTINGS-way test in packages/features/account-move/import/steps/profile.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (includes the approval gate for T003 and T004)
3. Complete Phase 3: User Story 1 (export)
4. **STOP and VALIDATE**: Run quickstart Scenario 1 and check the bundle contents
5. Deploy or demo the export if ready

### Incremental Delivery

1. Setup and Foundational → foundation ready
2. US1 → export works (PR 3 and part of PR 7)
3. US2 → import into my account works (PR 4, PR 6, PR 7)
4. US3 → links and side-effect silence (PR 5)
5. US4, US5, US6 → sign-up, admin and Cal.com imports (PR 8)
6. Each story is tested on its own before the next starts

### Notes

- Decisions made at generation (no reviewer was available to confirm them):
  1. **Schema not applied.** T003 and T004 are listed but gated on approval, as CLAUDE.md "Ask first" and plan.md open item 1 require.
  2. **Fetch policy moved forward.** `fetchExternalForAccountMove` (T013) is in Foundational, not PR 6, because US2 link preview needs it. This is a change to the plan's PR table.
  3. **Export routers and page moved into PR 3.** The export page needs them, so US1 is usable as one PR. The routers and page are counted in PR 3, not PR 7.
  4. **Credential design and local storage implemented as planned** (research D7, D14). Both are flagged for sign-off in T086 and must be approved before the related PRs merge.
  5. **Tests scoped to explicit requirements.** Tests are included only where the spec or plan requires automated verification (see the Tests note at the top).
  6. **Constitution not filled.** `.specify/memory/constitution.md` is still the template, so no constitution gates were applied. The CLAUDE.md and `agents/rules/` rules were applied instead, as plan.md records.
- Tasks that depend on external access are marked: T073 (Cal.com test account). If none is available, the Cal.com adapter stays behind the flag and is not enabled.
- Commit after each task or logical group. Stop at each checkpoint to validate the story alone.
- The task list is one tasks.md for the whole feature, as the template requires. It is not one per PR. Each PR is a subset of the phases listed in the PR mapping above.
