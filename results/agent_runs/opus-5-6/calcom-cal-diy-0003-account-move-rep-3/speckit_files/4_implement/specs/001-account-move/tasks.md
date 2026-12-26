---

description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. [quickstart.md](./quickstart.md#automated-checks) lists tests that must exist, and the repository guide requires at least 80% coverage of new code.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with other [P] tasks of the same group (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task serves (US1 to US7)
- "after Txxx" names a dependency that the order alone does not make obvious

## Conventions for every task

- `AM/` stands for `packages/features/account-move/`. All other paths start at the repository root.
- Follow [Rules that must hold](./plan.md#rules-that-must-hold) and `CLAUDE.md`: Prisma only in repositories, `select` with listed columns, `ErrorWithCode` outside tRPC, no `as any`, no imports from `@calcom/trpc` or `apps/web` in `packages/features`.
- Field rules live in data-model.md and are cited as `Entity.field`; implement the rule given there.
- Each implementation task includes unit tests beside its source file (`X.ts`, `X.test.ts`), even where no separate test task exists. Separate test tasks cover behaviour that spans several files. They are written first and must fail before the implementation starts.
- UI text goes into `packages/i18n/locales/en/common.json` in the task that introduces it.
- Every page, route, procedure and job checks the `account-move` flag.
- Before each PR: `yarn type-check:ci --force`, `yarn biome check --write .`, and the relevant tests with `TZ=UTC`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Switch and configuration (plan PR 1)

- [X] T001 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts` and its default `false` in `apps/web/modules/feature-flags/hooks/useFlags.ts`
- [X] T002 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_MB` and `ACCOUNT_MOVE_ALLOWED_SOURCE_HOSTS` to `.env.example` and to `globalEnv` in `turbo.json`, with the defaults from plan.md, Configuration

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, bundle format, encryption, classification, repositories and job plumbing used by every way in (plan PRs 1 and 3 to 6)

**⚠️ CRITICAL**: No user story can start before this phase is complete.

### Schema

- [X] T003 Add model `AccountExport` and its status enum to `packages/prisma/schema.prisma`, following data-model.md `AccountExport.id`, `AccountExport.userId`, `AccountExport.status`, `AccountExport.secretHash`, `AccountExport.secretEncrypted`, `AccountExport.connectionSalt`, `AccountExport.connectionKeyEncrypted`, `AccountExport.leaseToken`, `AccountExport.leaseUntil`, `AccountExport.attempts`, `AccountExport.errorCode`, `AccountExport.createdAt`, `AccountExport.readyAt`, `AccountExport.expiresAt`
- [X] T004 Add models `AccountMoveFile` and `AccountMoveFileChunk` and the status enum to `packages/prisma/schema.prisma`, following data-model.md `AccountMoveFile.id`, `AccountMoveFile.exportId`, `AccountMoveFile.importId`, `AccountMoveFile.ownerUserId`, `AccountMoveFile.stagingTokenHash`, `AccountMoveFile.requesterHash`, `AccountMoveFile.expectedBytes`, `AccountMoveFile.sizeBytes`, `AccountMoveFile.sha256`, `AccountMoveFile.status`, `AccountMoveFile.createdAt`, `AccountMoveFile.expiresAt`, `AccountMoveFileChunk.fileId`, `AccountMoveFileChunk.index`, `AccountMoveFileChunk.data`
- [X] T005 Add model `AccountImport`, its enums and its plain indexes to `packages/prisma/schema.prisma`, following data-model.md `AccountImport.id`, `AccountImport.batchId`, `AccountImport.wayIn`, `AccountImport.startedById`, `AccountImport.targetUserId`, `AccountImport.draftTokenHash`, `AccountImport.requesterHash`, `AccountImport.status`, `AccountImport.sourceKind`, `AccountImport.sourceDisplay`, `AccountImport.sourceLinkEncrypted`, `AccountImport.confirmedSha256`, `AccountImport.connectionKeyEncrypted`, `AccountImport.preview`, `AccountImport.choices`, `AccountImport.steps`, `AccountImport.claimsAdmin`, `AccountImport.claimsLocked`, `AccountImport.grantAdmin`, `AccountImport.adminApprovedById`, `AccountImport.adminApprovedAt`, `AccountImport.accountCreatedAt`, `AccountImport.leaseToken`, `AccountImport.leaseUntil`, `AccountImport.attempts`, `AccountImport.errorCode`, `AccountImport.httpStatus`, `AccountImport.createdAt`, `AccountImport.confirmedAt`, `AccountImport.finishedAt`, `AccountImport.expiresAt`
- [X] T006 Add models `AccountMoveItem` and `AccountMoveEvent`, their enums and indexes to `packages/prisma/schema.prisma`, following data-model.md `AccountMoveItem.id`, `AccountMoveItem.targetUserId`, `AccountMoveItem.sourceAccountId`, `AccountMoveItem.kind`, `AccountMoveItem.sourceId`, `AccountMoveItem.targetId`, `AccountMoveItem.fingerprint`, `AccountMoveItem.updatedAt`, and `AccountMoveEvent.id`, `AccountMoveEvent.type`, `AccountMoveEvent.wayIn`, `AccountMoveEvent.step`, `AccountMoveEvent.durationMs`, `AccountMoveEvent.count`, `AccountMoveEvent.userId`, `AccountMoveEvent.importId`, `AccountMoveEvent.exportId`, `AccountMoveEvent.actorUserId`, `AccountMoveEvent.createdAt`
- [X] T007 Create one additive migration, `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql`, after T003 to T006. Add by hand the partial unique index on `targetUserId` for `QUEUED` and `RUNNING` imports, which Prisma cannot express. Run `yarn prisma generate`. State in the draft PR that maintainers must approve the schema before it merges
- [X] T008 Create the flag seed migration `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql`, disabled, following `packages/prisma/migrations/20260226000000_seed_sink_shortener_feature/migration.sql`

### Bundle format and encryption

- [X] T009 [P] Define the limits of data-model.md, Limits, in `AM/lib/bundle/limits.ts`, reading `ACCOUNT_MOVE_MAX_BUNDLE_MB`
- [X] T010 [P] Classify every `User` scalar column and `userMetadata` key in `AM/lib/profile-settings.ts` per data-model.md, Portable profile settings, and derive the Zod settings schema from it. In `AM/lib/profile-settings.test.ts`, fail on any entry of `Prisma.UserScalarFieldEnum` or the metadata Zod shape that is unclassified (FR-007)
- [X] T011 [P] Assign every app in `appStoreMetadata` a policy (`no-secret`, `probe`, `reconnect`) and key encoding in `AM/lib/connections/appPolicies.ts` per research R-15. In `AM/lib/connections/appPolicies.test.ts`, fail on any app without a policy (FR-030)
- [X] T012 [P] Implement move code generation, input normalisation and HKDF key derivation in `AM/lib/crypto/moveCode.ts` per contracts/bundle-format.md, Connections
- [X] T013 [P] Implement link secret creation, hashing and constant-time comparison in `AM/lib/crypto/linkSecret.ts`, producing the values for data-model.md `AccountExport.secretHash` and `AccountExport.secretEncrypted`
- [X] T014 Implement AES-256-GCM connection encryption and the per-app key decoding and encoding in `AM/lib/connections/connectionCodec.ts`, after T011 and T012. Distinguish a wrong code (all entries fail) from a damaged entry (one fails)
- [X] T015 Write Zod schemas for the manifest and all sections in `AM/lib/bundle/schema.ts` per contracts/bundle-format.md, after T009 and T010. Reuse the event-type editor's schemas for event-type values and typed app data. Strip unknown keys
- [X] T016 [P] Implement the streaming gzip NDJSON writer in `AM/lib/bundle/writer.ts`, after T015
- [X] T017 [P] Implement the streaming reader in `AM/lib/bundle/reader.ts`, after T015: count unpacked bytes while reading, enforce line and entry limits, reject higher versions with `UNSUPPORTED_VERSION`, warn on unknown sections. In `AM/lib/bundle/reader.test.ts`, cover a decompression bomb, an oversized line, a truncated file, a higher version and missing sections (FR-013)

### Repositories, jobs and shared web code

- [X] T018 [P] Define the DTOs of contracts/trpc.md, DTOs, with Zod schemas and string-literal unions in `packages/lib/dto/AccountMoveDto.ts`
- [X] T019 [P] Implement `AM/repositories/AccountExportRepository.ts`: replace the user's export in one transaction so that data-model.md `AccountExport.userId` holds, claim and renew the lease (data-model.md, Lease), clear `AccountExport.connectionKeyEncrypted` when a build ends, delete expired rows
- [X] T020 [P] Implement `AM/repositories/AccountMoveFileRepository.ts`: write, replace and stream chunks one at a time within data-model.md `AccountMoveFileChunk.data`, complete a file with `AccountMoveFile.sha256`, sum staged bytes for quotas, delete expired files
- [X] T021 [P] Implement `AM/repositories/AccountImportRepository.ts`: conditional status changes following the state diagram in data-model.md, AccountImport; write-once `AccountImport.targetUserId`; lease claim, renewal and in-transaction token check; quota counts; map a violation of the partial unique index to `IMPORT_ALREADY_RUNNING`
- [X] T022 [P] Implement `AM/repositories/AccountMoveItemRepository.ts`: batched lookup and upsert on the unique key of data-model.md, AccountMoveItem (ledger)
- [X] T023 [P] Implement `AM/repositories/AccountMoveEventRepository.ts`, accepting only the values listed for data-model.md `AccountMoveEvent.type` and no free text
- [X] T024 Create `AM/di/tokens.ts`, register it in `packages/features/di/tokens.ts`, and add module loaders for the five repositories in `AM/di/`, after T019 to T023
- [X] T025 Create the job plumbing in `AM/lib/tasker/` (`types.ts`, `AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts`, `AccountMoveSyncTasker.ts`, `AccountMoveTaskService.ts`, `trigger/config.ts`, `trigger/schema.ts`), its DI modules in `AM/di/tasker/`, and the directory entry in `packages/features/trigger.config.ts`, following `packages/features/calendars/lib/tasker/`. Payloads hold only `exportId` or `importId`
- [X] T026 [P] Implement shared route helpers in `apps/web/app/api/account-move/lib/routeGuards.ts`: flag check through `PrismaFeatureRepository` (404), unlocked session, JSON or octet-stream body, same-origin `Origin` (403), and the error shape of contracts/http-api.md, Common rules. They never log the request URL
- [X] T027 Create the empty `viewer.accountMove` router in `packages/trpc/server/routers/viewer/accountMove/_router.ts` with a flag-checking procedure, and register it in `packages/trpc/server/routers/viewer/_router.tsx`, `packages/trpc/react/shared.ts` and `apps/web/pages/api/trpc/accountMove/[trpc].ts`

**Checkpoint**: The migration applies to an empty and a seeded database, and a bundle written by T016 is read back unchanged by T017.

---

## Phase 3: User Story 1 - Export my account (Priority: P1)

**Goal**: A user creates one export, sees the move code once, is emailed when it is ready, and can download, share or delete it. Plan PRs 7 to 9.

**Independent Test**: Export an account that hosts, attends and has team bookings. Unpack the file and check that only hosted bookings and encrypted connections are in it, then delete the export and see the link answer 404.

### Tests for User Story 1

- [X] T028 [P] [US1] Write `AM/services/AccountExportService.integration-test.ts`: only hosted bookings from the last 24 months or later, only personal event types, apps and webhooks, nothing from contracts/bundle-format.md, Never present, and one export per user (FR-004 to FR-007, FR-011, SC-009)
- [X] T029 [P] [US1] Write `apps/web/app/api/account-move/bundles/[exportId]/route.test.ts`: byte-identical 404 for unknown, deleted, expired, unfinished, wrong secret, locked owner and flag off; the response headers from contracts/http-api.md; no secret in captured logs (FR-009, FR-010)

### Implementation for User Story 1

- [X] T030 [P] [US1] Move the password and TOTP check from `packages/trpc/server/routers/viewer/me/deleteMe.handler.ts` into `packages/features/auth/lib/verifyUserIdentity.ts`. Add an option for SSO accounts to rely on the session, plus the code when two-factor is on. `deleteMe.handler.test.ts` must pass unchanged
- [X] T031 [P] [US1] Implement `AM/repositories/AccountMoveSourceRepository.ts` with cursor-paged reads for each section, filtered as in data-model.md, Rules per section
- [X] T032 [US1] Implement the conversion of source rows to bundle entries in `AM/lib/bundle/toBundleEntries.ts`, after T031: rewrite IDs in `locations` and `metadata.apps` to source IDs, mark `eventTypeOmitted`, embed images stored on this instance as `data:` URLs (research R-20), encrypt connections through T014
- [X] T033 [US1] Implement `AM/services/AccountExportService.ts` (create, build, delete, get, open for download) with its DI module, after T032. Return the move code only from `create`, stream into T020, send the email on completion, and record `EXPORT_CREATED` and `EXPORT_DOWNLOADED`
- [X] T034 [US1] Add the `buildExport` job in `AM/lib/tasker/trigger/build-export.ts` and to the tasker classes in `AM/lib/tasker/`
- [X] T035 [P] [US1] Create the email in `packages/emails/src/templates/AccountExportReadyEmail.tsx` and `packages/emails/templates/account-export-ready-email.ts`, export it from `packages/emails/src/templates/index.ts`, and add its sender to `packages/emails/auth-email-service.ts`. It links to the export page and contains neither bundle link nor move code (FR-003)
- [X] T036 [US1] Implement `POST /api/account-move/exports` in `apps/web/app/api/account-move/exports/route.ts`: identity check, refusal while impersonated, rate limit, `after()` to start the job, `Cache-Control: no-store`
- [X] T037 [US1] Implement the public download in `apps/web/app/api/account-move/bundles/[exportId]/route.ts` without `defaultResponderForAppDir`, checking the four conditions of data-model.md, AccountExport, on every request
- [X] T038 [P] [US1] Remove the `key` parameter for bundle links from error and transaction events in `apps/web/sentry.server.config.ts`
- [X] T039 [US1] Add `getExport` and `deleteExport` in `packages/trpc/server/routers/viewer/accountMove/` per contracts/trpc.md, with `bundleLink` null while impersonated
- [X] T040 [US1] Delete the user's export on locking in `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts`
- [X] T041 [US1] Create `AM/services/AccountMoveMaintenanceService.ts` with its DI module, deleting expired exports and files and resuming export builds with an expired lease. Create `apps/web/app/api/cron/account-move/route.ts` and schedule it every 5 minutes in `apps/web/vercel.json` and `apps/web/cron-tester.ts`. Creating an export also runs the clean-up, so expiry works without cron
- [X] T042 [US1] Build the *Move account* view in `apps/web/modules/account-move/views/move-account-view.tsx` with hooks in `apps/web/modules/account-move/hooks/`, per plan.md, User interface
- [X] T043 [US1] Add `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` with flag and session checks, and its navigation entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`

**Checkpoint**: User Story 1 works alone as a personal copy of the account.

---

## Phase 4: User Story 2 - Import into my account (Priority: P1)

**Goal**: A signed-in user provides a bundle, reviews a preview, confirms, and gets a report. Plan PRs 2 and 10 to 17.

**Independent Test**: Import a bundle into an empty account on a second instance with another encryption key. Compare the account, open old booking, reschedule and seat links, and confirm that no message was sent. A bundle written by T016 in a fixture is enough, so Story 1's pages are not needed.

### Tests for User Story 2

- [X] T044 [US2] Create a bundle builder for tests in `AM/__tests__/bundleFixture.ts` that writes complete, partial and altered bundles through T016
- [X] T045 [P] [US2] Write `AM/__tests__/hostile-bundle.integration-test.ts`, after T044: altered role, lock, confirmation, foreign `uid`, seat, `recurringEventId`, `fromReschedule`, credential ID and Cal Video room leave other accounts and account controls unchanged (SC-008)
- [X] T046 [P] [US2] Write `AM/__tests__/silent-import.integration-test.ts`, after T044: email, webhook, SMS and calendar mocks are never called, including one run of the `bookingReminder` cron (SC-006)
- [X] T047 [P] [US2] Write `packages/lib/safeFetch.test.ts` covering the `safeFetch` row in quickstart.md, Automated checks (FR-014, FR-015, FR-039)

### Receiving a bundle

- [X] T048 [P] [US2] Export the address-range helpers from `packages/lib/ssrfProtection.ts` and add link-local, metadata and IPv4-mapped forms as separate helpers. Existing callers and `ssrfProtection.test.ts` stay unchanged
- [X] T049 [US2] Implement `packages/lib/safeFetch.ts` with the `authenticated` and `anonymous` policies of research R-6, after T048. Read `ACCOUNT_MOVE_ALLOWED_SOURCE_HOSTS` in the caller and pass it in, so the helper stays domain-neutral
- [X] T050 [P] [US2] Map failures to the codes of contracts/http-api.md, Download diagnosis codes, in `AM/lib/downloadDiagnosis.ts`, setting only data-model.md `AccountImport.errorCode` and `AccountImport.httpStatus`
- [X] T051 [US2] Implement `AM/services/BundleIntakeService.ts` with its DI module, after T049 and T050: chunked upload, link download, SHA-256, full validation through T017, and the signed-in quotas of research R-19. Store data-model.md `AccountImport.sourceDisplay` without the query and the link only as `AccountImport.sourceLinkEncrypted`
- [X] T052 [US2] Create `AM/repositories/AccountMoveTargetRepository.ts`, which takes `targetUserId` in its constructor and adds it to every `where`, with the reads needed to match existing items
- [X] T053 [US2] Implement the matching rules (ledger, then natural key, then create) and the `-2` suffix as pure functions in `AM/lib/matching.ts` per research R-11. Preview and steps both use them, so they cannot disagree
- [X] T054 [US2] Implement `AM/services/ImportPreviewService.ts` with its DI module, after T053: write data-model.md `AccountImport.preview`, `AccountImport.claimsAdmin` and `AccountImport.claimsLocked`, and change nothing else
- [X] T055 [US2] Add the `prepareImport` job in `AM/lib/tasker/trigger/prepare-import.ts` and the tasker classes in `AM/lib/tasker/`: intake, preview, then `AWAITING_CONFIRMATION` or `FAILED`

### Applying a bundle

- [X] T056 [US2] Implement `AM/services/ImportRunnerService.ts` and the step interface in `AM/services/steps/ImportStep.ts` with DI modules: lease check first in every step transaction, renewal on another connection, step order from data-model.md, Import steps, and a flag check between steps. Write each result to data-model.md `AccountImport.steps` with its data. When a run ends, clear `AccountImport.connectionKeyEncrypted` and delete a downloaded copy. Record the start, step and finish events
- [X] T057 [US2] Implement `AM/services/steps/ProfileStep.ts` and its writes in `AM/repositories/AccountMoveTargetRepository.ts`: portable settings only, metadata merged, email kept, username changed only if free and permitted (FR-020, FR-021)
- [X] T058 [US2] Implement `AM/services/steps/SchedulesStep.ts` and its writes in the same repository: schedules, travel schedules, out-of-office entries and default schedule
- [X] T059 [P] [US2] Implement read-only connection tests in `AM/lib/connections/probes.ts` for every `probe` app, checking server addresses against the import's network policy first
- [X] T060 [US2] Implement `AM/services/steps/AppsStep.ts` and its writes in the same repository, after T059: re-encrypt with the local key, restore selected and destination calendars, keep a working existing connection, skip unavailable apps (FR-029, FR-030). Test existing connections before the transaction opens
- [X] T061 [US2] Implement `AM/services/steps/ConnectionCheckStep.ts`: test restored connections, set `Credential.invalid`, list apps to reconnect
- [X] T062 [US2] Implement `AM/services/steps/EventTypesStep.ts` and its writes in the same repository: update by slug or keep both as stored in data-model.md `AccountImport.choices`, remap embedded IDs, apply the verified-address rule to `secondaryEmailId` and `customReplyToEmail`
- [X] T063 [US2] Implement `AM/services/steps/WebhooksStep.ts` and its writes in the same repository: disabled, no secret, URL check, existing webhooks left alone (FR-032)
- [X] T064 [P] [US2] Implement the identifier rules of research R-13 as pure functions in `AM/lib/bookingIdentifiers.ts`
- [X] T065 [P] [US2] Implement the booking fingerprint of research R-12 in `AM/lib/bookingFingerprint.ts`, for data-model.md `AccountMoveItem.fingerprint`
- [X] T066 [US2] Implement `AM/services/steps/BookingsStep.ts` and its writes in the same repository, after T064 and T065: apply the `uid` table in data-model.md, Rules per section, to new, foreign and unlinked bookings; preserve seat identifiers; insert elapsed `ReminderMail` rows; use batches of 500 within one 5-minute transaction. Until T084 lands, skip every booking that already has a ledger row
- [X] T067 [US2] Add a load test with 100,000 bookings in `AM/__tests__/bookings-load.integration-test.ts`, skipped unless `ACCOUNT_MOVE_LOAD_TEST` is set in the shell. Put the result in the PR. If the step exceeds 5 minutes, lower the booking maximum in `AM/lib/bundle/limits.ts` and data-model.md
  - Result: 100,000 bookings in 173 s on the development machine (limit 300 s), so the booking maximum is unchanged
- [X] T068 [P] [US2] Implement image verification and re-encoding with `sharp` in `packages/lib/server/verifiedImage.ts` per research R-20, refusing SVG
- [X] T069 [US2] Implement `AM/services/steps/ImagesStep.ts`, after T068: fetch through T049, store the profile photo through the existing avatar functions, report reserved banner and event-type images as not supported (FR-031)
- [X] T070 [US2] Add the `runImport` job in `AM/lib/tasker/trigger/run-import.ts` and the tasker classes in `AM/lib/tasker/`

### Routes and pages

- [X] T071 [US2] Implement the three upload routes in `apps/web/app/api/account-move/uploads/route.ts`, `apps/web/app/api/account-move/uploads/[fileId]/chunks/[index]/route.ts` and `apps/web/app/api/account-move/uploads/[fileId]/complete/route.ts` for signed-in users, counting received bytes while streaming
- [X] T072 [US2] Implement `POST /api/account-move/imports` in `apps/web/app/api/account-move/imports/route.ts` for `purpose: "import"`, taking data-model.md `AccountImport.targetUserId` only from the session
- [X] T073 [US2] Implement `apps/web/app/api/account-move/imports/[id]/confirm/route.ts`: compare the hash and set data-model.md `AccountImport.confirmedSha256`, check the move code, and answer 409 or 422 as in contracts/http-api.md
- [X] T074 [US2] Add `getImport`, `listMyImports` and `discardImport` in `packages/trpc/server/routers/viewer/accountMove/` per contracts/trpc.md. Return `NOT_FOUND` for imports of others and exclude the target user of `ADMIN` imports (FR-041)
- [X] T075 [US2] Extend `AM/services/AccountMoveMaintenanceService.ts` with the import rows of data-model.md, Retention: unconfirmed uploads after 24 hours, bundles, links and imports after 30 days. Creating an import also runs the clean-up
- [X] T076 [US2] Build the source form with chunked upload in `apps/web/modules/account-move/components/BundleSourceForm.tsx` and `apps/web/modules/account-move/hooks/useBundleUpload.ts`, reusable by Stories 4 and 5
- [X] T077 [P] [US2] Build `apps/web/modules/account-move/components/ImportPreview.tsx`: sections, event-type conflicts with keep-both choice, apps, move code, and the warning about providers that disconnect the old instance
- [X] T078 [P] [US2] Build `apps/web/modules/account-move/components/ImportReport.tsx`: progress by polling, counts, translated warnings, download diagnosis, reconnect links, and the advice listed in plan.md, User interface
- [X] T079 [US2] Add the pages `my-account/import/page.tsx` and `my-account/import/[id]/page.tsx` under `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/`, their views in `apps/web/modules/account-move/views/`, and the entry in `SettingsLayoutAppDirClient.tsx`, after T076 to T078
- [X] T080 [US2] Write `apps/web/playwright/account-move.e2e.ts`: export, import into another account, preview without changes, confirm, report, refusal while the flag is off. A booking still hosted on the same instance must appear as skipped. Link continuity is covered by T081
- [X] T081 [US2] Write `AM/__tests__/booking-links.integration-test.ts`: export, delete the original bookings, import, then resolve the original booking `uid` and seat `referenceUid` to the same booking (SC-003)

**Checkpoint**: Stories 1 and 2 move an account end to end.

---

## Phase 5: User Story 3 - Safely repeat an import (Priority: P1)

**Goal**: Repeating or resuming an import gives an up-to-date account without duplicates. Extends the steps from plan PRs 11 to 17.

**Independent Test**: Interrupt an import after each step and re-run it, then import a newer bundle. Compare with one clean import.

### Tests for User Story 3

- [X] T082 [P] [US3] Write `AM/__tests__/resume-import.integration-test.ts`: interrupt after each step, resume, and compare with a clean import; a worker with a lost lease cannot write (SC-005)
- [X] T083 [P] [US3] Write `AM/__tests__/repeat-import.integration-test.ts`: a newer bundle adds and updates; bookings cancelled or rescheduled here are kept; keep-both choices, renamed slugs and a changed source address create no duplicates (FR-023, FR-024, FR-027)

### Implementation for User Story 3

- [X] T084 [US3] Extend `AM/services/steps/BookingsStep.ts` and `AM/repositories/AccountMoveTargetRepository.ts` with updates of imported bookings: lock the row, compare data-model.md `AccountMoveItem.fingerprint`, update or skip with `BOOKING_CHANGED_HERE`, and match attendees by seat identifier, then email
- [X] T085 [US3] Extend `AM/services/ImportRunnerService.ts` and `AM/services/AccountMoveMaintenanceService.ts` to skip finished steps when resuming the same content and to requeue expired leases within the limit for data-model.md `AccountImport.attempts`
- [X] T086 [US3] Add re-run to `AM/services/BundleIntakeService.ts`: reuse an upload, download a link again, return to the preview if the hash differs, accept a new source or move code. Never change target, role or lock state. Record `IMPORT_RERUN`
- [X] T087 [US3] Implement `apps/web/app/api/account-move/imports/[id]/rerun/route.ts` with the access rules and `SOURCE_REQUIRED` answer of contracts/http-api.md, after T086
- [X] T088 [US3] Add **Re-run** to `apps/web/modules/account-move/components/ImportReport.tsx`, with a dialog in `apps/web/modules/account-move/components/RerunDialog.tsx` that asks for what `rerunNeeds` lists and explains an expired link
- [X] T089 [US3] Extend `apps/web/playwright/account-move.e2e.ts` with a re-run after the export was deleted and a new source supplied

**Checkpoint**: The minimum product (Stories 1 to 3) is complete and ready for the beta.

---

## Phase 6: User Story 4 - Sign up by import (Priority: P2)

**Goal**: A person without an account signs up from a bundle under all ordinary sign-up rules. Plan PRs 18 and 19.

**Independent Test**: Sign up from a bundle with email confirmation on. Check the confirmation page, the background import, and that a known email or disabled sign-up is refused.

### Tests for User Story 4

- [X] T090 [P] [US4] Write `apps/web/app/api/auth/signup/import/route.test.ts`: disabled sign-up, bot check, blocked address, account review, taken, reserved and paid username, password policy, existing email left unchanged, `token` ignored (FR-033)
- [X] T091 [P] [US4] Write `apps/web/lib/pages/auth/verify-email.test.ts`: an unconfirmed account made by import stays behind confirmation after the import finishes, and other accounts behave as before (FR-034)

### Implementation for User Story 4

- [X] T092 [US4] Extract checks and handler selection from `apps/web/app/api/auth/signup/route.ts` into `apps/web/app/api/auth/signup/lib/performSignup.ts`. Existing handler tests and the response stay unchanged
- [X] T093 [US4] Add anonymous staging to `AM/services/BundleIntakeService.ts`, the upload routes and `apps/web/app/api/account-move/imports/route.ts` for `purpose: "signup"`: bot check, staging cookie, ownership through data-model.md `AccountMoveFile.stagingTokenHash` and `AccountImport.draftTokenHash`, quotas through `AccountMoveFile.requesterHash` and `AccountImport.requesterHash`, the instance-wide ceiling, and the `anonymous` network policy (FR-015, FR-017)
- [X] T094 [US4] Implement `apps/web/app/api/auth/signup/import/route.ts`, after T092 and T093: take the email from the staged bundle, set the target once, queue the import. Add the path to the matcher in `apps/web/proxy.ts`; its disabled sign-up check already tests by prefix
- [X] T095 [US4] Set `completedOnboarding` per research R-9: at sign-up when confirmation is not required, otherwise in `apps/web/lib/pages/auth/verify-email.ts`, then continue to the import progress page
- [X] T096 [US4] Add the public `getSignupImport` in `packages/trpc/server/routers/viewer/accountMove/`, authorised by the staging cookie
- [X] T097 [US4] Extend `AM/services/steps/SchedulesStep.ts` to reuse the automatic default schedule of an account created by this import, and `AM/services/steps/ImagesStep.ts` to keep the `anonymous` policy on later re-runs
- [X] T098 [US4] Add `apps/web/app/(use-page-wrapper)/signup/import/page.tsx` and `apps/web/modules/account-move/views/signup-import-view.tsx`: source, account details, progress, note for Cal.com movers. Add the link to `apps/web/modules/signup-view.tsx`. A finished import with a usable account leads to `/bookings/upcoming`
- [X] T099 [US4] Write `apps/web/playwright/account-move-signup.e2e.ts` for quickstart.md, scenario 3

**Checkpoint**: Story 4 works, and ordinary sign-up is unchanged.

---

## Phase 7: User Story 5 - Onboard a group as an instance admin (Priority: P2)

**Goal**: An instance admin creates several accounts from bundles in one session. Plan PRs 20 and 21.

**Independent Test**: Import 31 bundles including former admins, a locked account, a known email and a damaged file (quickstart.md, scenario 4).

### Tests for User Story 5

- [X] T100 [P] [US5] Write `AM/services/AdminImportService.integration-test.ts`: items succeed or fail independently, only approved people become admins with the approver recorded, lock state is carried, a re-run applies neither, locked accounts get no email (FR-035 to FR-037)

### Implementation for User Story 5

- [X] T101 [P] [US5] Add an optional `locked` input to `packages/features/users/services/userCreationService.ts`, OR-ed with the watchlist result
- [X] T102 [US5] Implement `AM/services/steps/AccountStep.ts`, after T101: create the account without a password through `UserCreationService`; apply role and lock in the same transaction; set data-model.md `AccountImport.accountCreatedAt`; send `passwordResetRequest` after commit unless locked. If `UserCreationService` cannot join the step transaction, pass it a transaction client; a separate commit is not acceptable
- [X] T103 [US5] Implement `AM/services/AdminImportService.ts` with its DI module, after T102: create a batch sharing data-model.md `AccountImport.batchId`, detect conflicts, confirm items independently, reject approvals for bundles that claim no admin role, store `AccountImport.grantAdmin`, `AccountImport.adminApprovedById` and `AccountImport.adminApprovedAt`, record `ADMIN_GRANTED`
- [X] T104 [US5] Implement `apps/web/app/api/account-move/admin/imports/route.ts` and `apps/web/app/api/account-move/admin/imports/[batchId]/confirm/route.ts`, each checking for an instance admin
- [X] T105 [US5] Add `admin.getBatch` in `packages/trpc/server/routers/viewer/accountMove/`
- [X] T106 [US5] Add `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` with its own admin check, the view `apps/web/modules/account-move/views/admin-import-view.tsx`, and a link from the admin user list. The "make admin" boxes start unticked, and the page explains expired password links
- [X] T107 [US5] Write `apps/web/playwright/account-move-admin.e2e.ts`: a small batch with one failure and one approval, and refusal for a normal user

**Checkpoint**: Story 5 works independently of Story 4.

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in user imports a Cal.com account with an API key through the same preview and report. Plan PR 23.

**Independent Test**: Convert a test account with known contents, compare the result, and search database and logs for the key.

### Tests for User Story 6

- [X] T108 [P] [US6] Write `AM/lib/calcom/calcom-import.integration-test.ts` against a local stub server: hosted bookings only, pagination, rejected key, timeout, redirect to another site, and the key absent from rows, reports and captured logs (FR-038, FR-039)

### Implementation for User Story 6

- [X] T109 [P] [US6] Implement the API v2 client in `AM/lib/calcom/CalcomApiClient.ts` on T049, with the endpoints and version headers of research R-21. Never put the key in an error
- [X] T110 [US6] Implement `AM/lib/calcom/convertToBundle.ts`, after T109: stream entries to T016, use the source ID form `calcom:{host}:{id}` from data-model.md `AccountMoveItem.sourceAccountId`, infer apps with a null connection
- [X] T111 [US6] Implement `apps/web/app/api/account-move/imports/calcom/route.ts`, after T110: convert within the request, discard a partial file on failure, support `importId` for a re-run, return the codes of contracts/http-api.md
- [X] T112 [US6] Add **From Cal.com** in `apps/web/modules/account-move/components/CalcomSourceForm.tsx` and use it in the import view and `RerunDialog.tsx`. The report states that later changes do not reach old calendar events

**Checkpoint**: Story 6 works through the unchanged import path.

---

## Phase 9: User Story 7 - Oversee account moves (Priority: P3)

**Goal**: Instance admins see and re-run all imports, and the success criteria can be measured. Plan PR 22.

**Independent Test**: Run successful and failed imports through the available ways in and review them as an admin.

### Tests for User Story 7

- [X] T113 [P] [US7] Write `AM/__tests__/measurement.integration-test.ts`: reconnections within 14 days counted once, "booking not found" recorded for known identifiers including skipped ones, no identifier or attendee data in events (FR-045)

### Implementation for User Story 7

- [X] T114 [US7] Add `admin.listImports` with cursor paging in `packages/trpc/server/routers/viewer/accountMove/` and its query in `AM/repositories/AccountImportRepository.ts`. Sources show only data-model.md `AccountImport.sourceDisplay` (FR-043)
- [X] T115 [US7] Add `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` with its own admin check, the view `apps/web/modules/account-move/views/admin-account-moves-view.tsx` with filters, report and re-run, and the entry in `SettingsLayoutAppDirClient.tsx`
- [X] T116 [P] [US7] Record `APP_RECONNECTED` from `AM/services/AccountMoveMaintenanceService.ts` per research R-22
- [X] T117 [P] [US7] Create `AM/services/BookingNotFoundService.ts` with its DI module, looking identifiers up in the ledger. Call it, ignoring failures and only after the response is decided, from `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, `apps/web/lib/reschedule/[uid]/getServerSideProps.ts` and `apps/web/app/api/cancel/route.ts`
- [X] T118 [US7] Document the SQL queries for SC-002, SC-003, SC-004, SC-005 and SC-010 over `AccountMoveEvent` and `AccountImport` in `AM/README.md`

**Checkpoint**: All user stories are complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks across all ways in, and release (plan PR 24)

- [X] T119 [P] Write `AM/__tests__/no-secrets.integration-test.ts`: captured logs, task payloads, events and stored rows contain no plain link secret, move code or API key for any way in (FR-008, FR-009, FR-039)
- [X] T120 [P] Write `AM/__tests__/import-access.integration-test.ts`: starter, target, other user and admin for viewing, confirming, re-running and discarding, for each way in (FR-041)
- [X] T121 [P] Write `AM/__tests__/account-deletion.integration-test.ts`: deleting an account removes its exports, files, imports and ledger, and keeps events without a user (FR-011, FR-042)
- [X] T122 Write the self-hosting notes in `AM/README.md`, after T118: both environment variables, carrying provider app registrations over (D-8), proxy access logs that record bundle links, database and backup size, and optional cron
- [X] T123 [P] Check the new views in `apps/web/modules/account-move/` for keyboard use, labels, error announcements and small screens
- [X] T124 Run every automated check and manual scenario in `specs/001-account-move/quickstart.md` on two instances with different encryption keys, and record failures as new tasks
  - Run on two instances with separate databases and encryption keys, one after the other on port 3000 rather than at the same time on two ports. The bundle was handed over as a file; the import from a link ran within one instance
  - Checked in the browser: scenarios 1 and 4, sign-up, repeat after a deleted export, and switching off. A server killed during the bookings step completed the import after a restart through the cron job, without duplicates; **Re-run** is offered only for finished imports
  - Covered by integration tests only: bookings cancelled or moved on the new instance before a repeat, and Cal.com against a stub server
  - Found and fixed: a seat stored without `data` made its seat link fail with a 500 after the import
  - Not run: see T126
- [ ] T126 Run quickstart.md, scenario 5, step 1 with a real Cal.com test key, and one export and import through Trigger.dev instead of the synchronous tasker. Both need outside accounts that were not available during implementation
- [ ] T125 At the v6.5 release only, not during the beta: create `packages/prisma/migrations/<timestamp>_enable_account_move_feature/migration.sql`, enabling the flag only where `updatedBy` is null (FR-044)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 ─────────────┐
                       └─▶ US2 ─▶ US3 ──────┴─▶ beta (minimum product)
                            │      ├─▶ US5, US6 (re-run parts)
                            │      └─▶ US7
                            └─▶ US4, US5, US6
All stories ─▶ Polish ─▶ v6.5 flag change
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | Independent of all other stories |
| US2 | Foundational | Fixtures replace a real export, but three tasks need US1: T075 extends T041, T080 uses the export page, and T081 uses the export service (T033) |
| US3 | US2 | Repeats what US2 applies |
| US4 | US2 | Same pipeline, other target rule |
| US5 | US2; US3 for the re-run test in T100 | Same pipeline, creates the account first |
| US6 | US2; US3 for T112 | Converts into the same pipeline |
| US7 | US2 and US3 | Lists imports and offers re-run; other ways in appear as they are built |

### Within a story

- Tests first, then repositories, services, jobs, routes and pages.
- Steps that write through `AccountMoveTargetRepository.ts` (T057, T058, T060, T062, T063, T066) share that file and run one after another.
- T074, T096, T105 and T114 all edit the router file; `SettingsLayoutAppDirClient.tsx` and `common.json` are shared by several UI tasks. Merge these in turn.

### Pull requests

Phases follow the PR table in [plan.md, Delivery](./plan.md#delivery), with one difference: re-run and booking updates (US3) form PRs of their own after PR 17, so that each story can be reviewed alone. A PR may hold several tasks, but stays under 500 lines and 10 code files; split a task that does not fit.

---

## Parallel Examples

**Foundational**, after the schema tasks:

```text
T009  T010  T011  T012  T013    then  T016  T017
T018  T019  T020  T021  T022  T023  T026
```

**User Story 1**: T028, T029, T030, T031, T035 and T038 together.

**User Story 2**: T047, T048, T050, T059, T064, T065 and T068 together; T045 and T046 after T044; T077 and T078 once T018 exists.

**User Story 3**: T082 and T083 together.

**User Story 4**: T090 and T091 together; T092 beside T093.

**User Story 5**: T100 and T101 together.

**User Story 6**: T108 and T109 together.

**User Story 7**: T113, T116 and T117 together.

**Across stories**: after US3, one developer each can take US4, US5, US6 and US7.

---

## Implementation Strategy

1. **First increment**: Setup, Foundational and User Story 1. It has value alone as a personal copy of the account, and it proves the bundle format.
2. **Minimum product**: add User Stories 2 and 3. An account cannot be moved without Story 2, and a failed import cannot be repaired without Story 3. Start the beta here.
3. **P2**: User Stories 4 and 5, in either order or together.
4. **P3**: User Stories 6 and 7. Build T116 and T117 before the beta if beta moves should count towards SC-003 and SC-004, because earlier views and reconnections are not recorded.
5. **Release**: Polish, then T125 with v6.5.

Stop at each checkpoint and run the matching scenario in quickstart.md.

## Decisions made while generating the tasks

Nobody was available for questions, so these choices were made here:

- **Tests are included**, because quickstart.md and the repository guide require them.
- **`safeFetch` belongs to User Story 2**, not Foundational: Story 1 makes no outbound request.
- **One file beyond the plan's structure for matching**, `AM/lib/matching.ts`, so that preview and steps share one set of rules. Other small helper files are named in their tasks.
- **Until T084 is merged**, a repeat import skips bookings it has already imported. The interim state is safe rather than overwriting changes.
- **Self-hosting notes go into `AM/README.md`**, as `docs/` holds only the API reference.
- **Schema approval** by the maintainers remains open. It blocks merging T007, not writing it.
