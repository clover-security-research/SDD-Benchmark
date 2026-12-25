---

description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec measures success with altered bundles (SC-006), the plan has a test strategy, and the repository requires 80% coverage of new code.

**Organization**: Tasks are grouped by user story, so that each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files, no dependency on an unfinished task)
- **[Story]**: The user story in spec.md that the task belongs to
- `R…` refers to research.md. `P/S/A/E/B/W` plus a number refers to contracts/import-rules.md. `T1`–`T7` with "plan" refer to plan.md
- `data-model.md` `Entity.field` points to the only definition of that field's constraints. Read it there before implementing

## Rules for every task

- Prisma only in repositories, always `select`. `ErrorWithCode` outside tRPC. No `as any`, no barrel imports. Classes are bound with `moduleLoader`.
- `packages/features` never imports from `@calcom/trpc` or `apps/web`.
- Unit tests are `*.test.ts`. Tests that need a database are `*.integration-test.ts` and run with `VITEST_MODE=integration`.
- Never log, or put in an error, a bundle, link, token, API key, app connection or remote response body.
- Add UI strings to `packages/i18n/locales/en/common.json` in the same task as the UI that uses them.
- Before each PR: `yarn type-check:ci --force`, `yarn biome check --write .`, and the tests of the changed folders.

## Decisions made while writing the tasks

Nobody was available to answer questions. These add to or correct the plan, and reviewers should confirm them.

| # | Decision | Why |
|---|---|---|
| K1 | Work is started with `waitUntil()` from `@vercel/functions`, not with Next.js `after()` (changes R4) | Exports and imports are mostly started from tRPC, which this repository serves from `apps/web/pages/api/trpc`. `after()` works only in the App Router. `waitUntil()` is already used in `next-auth-options.ts`, and outside Vercel the promise simply keeps running. The cron route still picks up work that was cut off |
| K2 | Trusted source instances are built in Story 4, not with admin import (plan PR 11) | Story 4, scenario 3 cannot be tested without them. Story 5 then reuses them |
| K3 | `uploadAvatar` gets an optional transaction client | It writes with the global client today, so a rolled-back profile step would leave the new picture behind (FR-042) |
| K4 | A re-run of a `FAILED` import copies the step rows that succeeded into the new `runNumber` | Step rows are unique per run, so the new report would otherwise lack the steps that are not repeated |
| K5 | A sign-up import whose account is placed under review ends as `FAILED` with code `ACCOUNT_UNDER_REVIEW` | R13 says that it does not start and can be run after release. This uses the existing states and the normal re-run |
| K6 | With sign-up disabled, the import routes answer `403`, also in `proxy.ts` | The contract requires 403, but the existing check in `proxy.ts` answers 503. The answer for `/api/auth/signup` itself stays as it is |
| K7 | Changes that `CLAUDE.md` lists under "Ask first" are built in draft PRs that ask for approval at the top of the description | The approval has to come from reviewers before merging: T005–T008 (schema), T002 (dependency), T055 and T097 (several packages) |
| K8 | The reader takes the entry list from the end of the ZIP file and unpacks exactly the stated ranges, instead of using the streaming `Unzip` of `fflate` (changes R3) | `Unzip` finds the end of an entry without a stated size, as our own writer produces them, by searching the compressed bytes for a signature. In a 200 MB bundle a false match is likely enough to break real moves. Sizes in headers are still not trusted: output is counted. Uploaded parts are therefore 4 MiB each, except the last |
| K9 | At most 200,000 bookings per bundle | Their identifiers are kept in memory while checking, and the unpacked size alone would allow millions |
| K10 | Date overrides with equal start and end are kept | They are how a day without availability is stored |
| K11 | Bundles are stored in rows of 256 KB instead of 4 MB; the browser still uploads parts of 4 MB | Prisma keeps the arguments of its last 100 statements in memory, which held about 500 MB with 4 MB rows |
| K12 | Event-level and selected calendars are matched by their natural key and get no origin row. A booking's destination calendar is linked only if the account already has it. `BOOKING_CALENDAR_NOT_LINKED` is reported only for upcoming bookings | Past bookings need no calendar, and one note per old booking would hide the important ones |
| K13 | An unchanged app key is not written again in a re-run | The app may have rotated its token since the first import; the old one would break it |
| K14 | Apps without a key reuse an existing installation. A missing connection is linked to the target's only connection of that app only if an origin row exists. Stripe also needs a platform key that can read the account | Avoids double installations and links to a stranger's connection |
| K15 | `EVENT_TYPE_SLUG_CONFLICT` and `APP_SHARED_BY_TWO_INSTANCES` are removed | No code path produces them |
| K16 | The route of T108 was built together with T060 | Both need the same upload code |
| K17 | Sign-up: starting again in the same browser replaces the pending import; there is an own limit of 10 per 10 minutes besides the shared one; an imported account counts as onboarded; a failed captcha answers 401 `CAPTCHA_FAILED`; the 201 of confirm also returns `email` and `accountUnderReview` | The page needs these answers, and the imported profile makes onboarding pointless |
| K18 | Admin import creates accounts one after another in the request. The password email is claimed through `passwordEmailSentAt` and retried by cron for 24 hours. If the admin types no username, a free one is chosen | At most one email per account; the admin can send another from the users list |
| K19 | Admins see no Connect button in other people's reports | Only the owner can connect their apps |
| K20 | Cal.com: bookings that cannot be converted are left out and reported as `COUNTS_DIFFER`; hidden standard questions are added as hidden; 5xx is retried twice; a wait of more than 10 minutes ends as `TIMED_OUT`; an unexpected shape ends as `INVALID_CONTENT` with path and field | One odd booking must not stop the import, and the person needs to know what to report |
| K21 | A Cal.com read that stopped is noticed by cron and by the page after 60 seconds without a lease | The page would otherwise wait for the next cron run |
| K22 | The reconnect check compares connections and counts one `app_reconnected` event per app. Replacing a token in place is not noticed | Connections have no creation date |
| K23 | Holiday settings are left out and reported as `HOLIDAYS_NOT_AVAILABLE` where the instance cannot use them | Without a holiday source the imported account could not be booked |
| K24 | The error log of `getAllCalendars` in the Google Calendar app no longer contains the request | It contained the access token whenever checking an imported connection failed |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, configuration and feature flag

- [X] T001 Run `yarn` and `yarn prisma generate` in the repository root, then record the result of `yarn type-check:ci --force` on the unchanged branch as the baseline for later comparisons (no changes to `package.json` in this task)
- [X] T002 Add `fflate` `^0.8.2` to `dependencies` in `packages/features/package.json` and update `yarn.lock` (R3, approval per K7)
- [X] T003 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200) with a short explanation to `.env.example` and to the environment list in `turbo.json`
- [X] T004 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts` and its initial value `false` in `apps/web/modules/feature-flags/hooks/useFlags.ts` (R19)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, encrypted storage, bundle format, field classification and leases, shared by export and import

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database

- [X] T005 Add the export and storage models and their enums to `packages/prisma/schema.prisma`, following the definitions, indexes and cascades in `data-model.md`: `AccountExport.id`, `AccountExport.userId`, `AccountExport.status`, `AccountExport.tokenHash`, `AccountExport.tokenEncrypted`, `AccountExport.byteSize`, `AccountExport.downloadCount`, `AccountExport.lastDownloadedAt`, `AccountExport.failureCode`, `AccountExport.leaseToken`, `AccountExport.leaseExpiresAt`, `AccountExport.attempts`, `AccountExport.createdAt`, `AccountExport.expiresAt`; `AccountMoveBlob.id`, `AccountMoveBlob.exportId`, `AccountMoveBlob.importId`, `AccountMoveBlob.byteSize`, `AccountMoveBlob.chunkCount`, `AccountMoveBlob.sha256`, `AccountMoveBlob.createdAt`; `AccountMoveBlobChunk.blobId`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.nonce`, `AccountMoveBlobChunk.tag`, `AccountMoveBlobChunk.data`
- [X] T006 Add the import models and their enums to `packages/prisma/schema.prisma`, following `data-model.md`: `AccountImport.id`, `AccountImport.wayIn`, `AccountImport.status`, `AccountImport.targetUserId`, `AccountImport.startedById`, `AccountImport.batchId`, `AccountImport.claimHash`, `AccountImport.visitorIpHash`, `AccountImport.sourceType`, `AccountImport.sourceOrigin`, `AccountImport.linkEncrypted`, `AccountImport.emailConfirmedBySource`, `AccountImport.bundleSha256`, `AccountImport.sourceKey`, `AccountImport.bundleExportedAt`, `AccountImport.subjectName`, `AccountImport.subjectEmail`, `AccountImport.preview`, `AccountImport.previewDigest`, `AccountImport.decisions`, `AccountImport.roleApprovedById`, `AccountImport.roleApprovedAt`, `AccountImport.accountCreatedAt`, `AccountImport.passwordEmailSentAt`, `AccountImport.runNumber`, `AccountImport.failureCode`, `AccountImport.failureHttpStatus`, `AccountImport.leaseToken`, `AccountImport.leaseExpiresAt`, `AccountImport.attempts`, `AccountImport.reconnectsCheckedAt`, `AccountImport.createdAt`, `AccountImport.confirmedAt`, `AccountImport.startedAt`, `AccountImport.finishedAt`, `AccountImport.retainUntil`; `AccountImportStep.importId`, `AccountImportStep.runNumber`, `AccountImportStep.key`, `AccountImportStep.status`, `AccountImportStep.created`, `AccountImportStep.updated`, `AccountImportStep.skipped`, `AccountImportStep.items`, `AccountImportStep.startedAt`, `AccountImportStep.finishedAt`
- [X] T007 Add the remaining models and enums to `packages/prisma/schema.prisma`, following `data-model.md`: `AccountMoveOrigin.id`, `AccountMoveOrigin.userId`, `AccountMoveOrigin.sourceKey`, `AccountMoveOrigin.kind`, `AccountMoveOrigin.sourceItemId`, `AccountMoveOrigin.localId`, `AccountMoveOrigin.fingerprint`, `AccountMoveOrigin.updatedAt`; `AccountMoveTrustedSource.id`, `AccountMoveTrustedSource.origin`, `AccountMoveTrustedSource.createdById`, `AccountMoveTrustedSource.createdAt`; `AccountMoveMetric.id`, `AccountMoveMetric.event`, `AccountMoveMetric.wayIn`, `AccountMoveMetric.label`, `AccountMoveMetric.value`, `AccountMoveMetric.createdAt`. Note the raw SQL index of T008 with a `@@partial_index` comment like the existing ones
- [X] T008 Create the migration `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql` with `yarn prisma migrate dev --create-only`. Add by hand the partial unique index for `data-model.md` `AccountImport.targetUserId` and the check constraint that exactly one of `data-model.md` `AccountMoveBlob.exportId` and `AccountMoveBlob.importId` is set. Apply it and run `yarn prisma generate`
- [X] T009 Create `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql`, which inserts the flag `account-move` as `false` with `ON CONFLICT DO NOTHING` (pattern in `agents/rules/data-prisma-feature-flags.md`)

### Shared building blocks

- [X] T010 Create `packages/features/account-move/di/tokens.ts` and add the tokens to `packages/features/di/tokens.ts`. Later tasks that add a class also add its token here, a `*.module.ts` in `packages/features/account-move/di/`, and a `*.container.ts` if it is used from outside the feature
- [X] T011 [P] Create `packages/lib/dto/AccountMoveDto.ts` with Zod schemas and types for export status, import status, preview, report, admin list and trusted source, as in contracts/trpc-api.md. Use string unions, not Prisma enums. Report items are `{ code, params }`
- [X] T012 [P] Create `packages/features/account-move/lib/codes.ts` with the fixed failure codes of R12, the codes in contracts/http-api.md and contracts/trpc-api.md, `ACCOUNT_UNDER_REVIEW` (K5) and the warning codes that the rules in contracts/import-rules.md need, and `packages/features/account-move/lib/errors.ts` with an error that carries only a code and an HTTP status
- [X] T013 [P] Create `packages/features/account-move/lib/assertAccountMoveEnabled.ts`, which refuses when the flag is off or `CALENDSO_ENCRYPTION_KEY` is missing, with tests in `packages/features/account-move/lib/assertAccountMoveEnabled.test.ts` (R2, R19)
- [X] T014 [P] Create `packages/features/account-move/lib/moveCrypto.ts`: AES-256-GCM per chunk with an HKDF-SHA256 key, separate `info` labels for blobs and link secrets, and `blobId | index` as authenticated data (R2). Test wrong key, changed data, and swapped or missing chunks in `packages/features/account-move/lib/moveCrypto.test.ts`
- [X] T015 Create `packages/features/account-move/repositories/AccountMoveBlobRepository.ts` to create a blob, put, replace and read single chunks, complete, delete, and sum the stored size of unconfirmed sign-up imports. Follow `data-model.md` `AccountMoveBlobChunk.data` for the chunk size and `AccountMoveBlob.sha256` for completeness (depends on T008, T010)
- [X] T016 Create `packages/features/account-move/services/BlobStorageService.ts` with a streaming writer that counts and hashes while writing, and a streaming reader that decrypts chunk by chunk and verifies count and SHA-256. Neither holds a whole bundle in memory. Integration test in `packages/features/account-move/services/BlobStorageService.integration-test.ts` (depends on T014, T015)
- [X] T017 Create `packages/features/account-move/repositories/LeaseRepository.ts` with claim, extend, release and check-in-transaction for exports and imports, as in the section "Leases" of `data-model.md` (`AccountExport.leaseToken`, `AccountExport.leaseExpiresAt`, `AccountExport.attempts`, `AccountImport.leaseToken`, `AccountImport.leaseExpiresAt`, `AccountImport.attempts`). Test in `packages/features/account-move/repositories/LeaseRepository.integration-test.ts` that two runners cannot both claim a row and that a lost lease rolls the transaction back (depends on T008, T010)
- [X] T018 [P] Create `packages/features/account-move/lib/runInBackground.ts` around `waitUntil()` (K1). It catches and logs failures by code only, and has a test in `packages/features/account-move/lib/runInBackground.test.ts`

### Bundle format

- [X] T019 [P] Create `packages/features/account-move/bundle/classification/user.ts`, typed as `Record<keyof Prisma.UserSelect, "movable" | "claim" | "never">`, with key-by-key classes for `User.metadata` (R8). Follow FR-005, FR-006, FR-021 and `data-model.md` "Use of existing tables"
- [X] T020 [P] Create `packages/features/account-move/bundle/classification/eventType.ts` for `EventType`, `EventTypeCustomInput`, `EventTypeTranslation`, `CalVideoSettings`, `HashedLink` and the keys of `EventType.metadata`, following contracts/bundle-format.md "event-types.json"
- [X] T021 [P] Create `packages/features/account-move/bundle/classification/other.ts` for `Schedule`, `Availability`, `TravelSchedule`, `OutOfOfficeEntry`, `UserHolidaySettings`, `Credential`, `SelectedCalendar`, `DestinationCalendar`, `Booking`, `Attendee`, `BookingSeat`, `BookingReference` and `Webhook`
- [X] T022 Create `packages/features/account-move/bundle/classification/buildSelect.ts`, which builds Prisma selects from the tables, and `packages/features/account-move/bundle/classification/classification.test.ts`, which checks that password, two-factor, backup code, identity, billing, `oneTimePassword` and `idempotencyKey` fields are `never` and that no select contains a `never` field (depends on T019, T020, T021)
- [X] T023 [P] Create the Zod schemas `packages/features/account-move/bundle/schemas/manifest.ts`, `packages/features/account-move/bundle/schemas/profile.ts` and `packages/features/account-move/bundle/schemas/schedules.ts` as in contracts/bundle-format.md, with `timeZoneSchema` from `packages/lib/dayjs/timeZone.schema.ts`. Unknown fields are dropped and no value appears in error messages. Tests in `packages/features/account-move/bundle/schemas/accountSchemas.test.ts`
- [X] T024 [P] Create the Zod schemas `packages/features/account-move/bundle/schemas/eventTypes.ts`, `packages/features/account-move/bundle/schemas/apps.ts`, `packages/features/account-move/bundle/schemas/bookings.ts` and `packages/features/account-move/bundle/schemas/webhooks.ts` as in contracts/bundle-format.md, reusing the schemas in `packages/prisma/zod-utils.ts` for JSON columns. Tests in `packages/features/account-move/bundle/schemas/contentSchemas.test.ts`
- [X] T025 Create `packages/features/account-move/bundle/BundleWriter.ts`, which streams the seven entries into a blob writer with bookings line by line, with tests in `packages/features/account-move/bundle/BundleWriter.test.ts` (depends on T002, T023, T024)
- [X] T026 Create `packages/features/account-move/bundle/BundleReader.ts`, which reads a stored bundle as a stream, compares entry names with the fixed list and enforces every limit in contracts/bundle-format.md while reading. Test in `packages/features/account-move/bundle/BundleReader.test.ts`: a small ZIP that expands beyond the limit, an eighth entry, a duplicate entry, `../x`, `__MACOSX`, an encrypted archive, false sizes in headers, an overlong booking line, a cut-off file, and missing optional documents (depends on T002, T023, T024)

**Checkpoint**: Bundles can be written, stored encrypted, read back and validated. The type check fails when a `User` field has no class

---

## Phase 3: User Story 1 - Export my account (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates one export of their own account, is emailed when it is ready, and can download it or share its link for 7 days

**Independent Test**: quickstart.md scenario 1. Export an account with every kind of content, open the bundle and compare it with the account

### Tests for User Story 1

> Write these first and make sure that they fail

- [X] T027 [P] [US1] Integration test in `packages/features/account-move/services/AccountExportService.integration-test.ts` with a full account. Assert that hosted bookings are included and attended ones and those past 24 months are not, that team-owned items and organisation connections are missing, and that a marker value placed in every secret field is not in the bundle (FR-004–FR-009, SC-007)
- [X] T028 [P] [US1] Integration test in `packages/features/account-move/services/AccountExportLifecycle.integration-test.ts` for replacement, deletion, exact expiry at 7 days with late clean-up, three failed attempts, resuming after a lost lease, deletion of the user, and refusal while impersonating (FR-001–FR-003, FR-010, FR-045)
- [X] T029 [P] [US1] Contract test in `apps/web/app/api/account-move/bundles/[token]/route.test.ts`: identical body and headers for unknown, expired, deleted, not ready and flag off, the headers of R6, `HEAD` not counted, and 429 before the lookup

### Implementation for User Story 1

**Reading the account**

- [X] T030 [P] [US1] Create the registry `packages/app-store/_utils/credentialPortability.ts` with one class per app as in R10, functions to decrypt and encrypt `encrypted-key` and `encrypted-field` keys, and the hash of the public `client_id`. `packages/app-store/_utils/credentialPortability.test.ts` fails if an app in `appStoreMetadata` has no class
- [X] T031 [P] [US1] Create `packages/features/account-move/repositories/ProfileExportRepository.ts` for profile, secondary emails, schedules, date overrides, travel schedules, out-of-office entries and holidays, using the selects of T022
- [X] T032 [P] [US1] Create `packages/features/account-move/repositories/EventTypeExportRepository.ts` for personal event types with their relations, and for personal webhooks (FR-008)
- [X] T033 [P] [US1] Create `packages/features/account-move/repositories/BookingExportRepository.ts`, which reads hosted bookings in pages by cursor within the window of FR-007
- [X] T034 [P] [US1] Create `packages/features/account-move/repositories/CredentialExportRepository.ts`, the only code that reads `Credential.key` for this feature, together with selected and destination calendars. It leaves out team, delegated and `not-movable` connections
- [X] T035 [US1] Create `packages/features/account-move/services/BundleBuilder.ts`, which turns these records into the seven documents: ids become `ref`s, `sourceKey` as in R11, `hadRedirect` and `hadSecret` instead of the values, connections decrypted (depends on T030, T031, T032, T033, T034, T025)

**Service and background work**

- [X] T036 [US1] Create `packages/features/account-move/repositories/AccountExportRepository.ts`. Replacing an export deletes the old row in the same transaction. The token lookup checks expiry in the query. Follow `data-model.md` `AccountExport.userId`, `AccountExport.tokenHash`, `AccountExport.expiresAt`, `AccountExport.downloadCount` and `AccountExport.lastDownloadedAt`
- [X] T037 [P] [US1] Add the emails "export ready" and "export failed" in `packages/emails/templates/account-export-email.ts` and `packages/emails/src/templates/AccountExportEmail.tsx`, export them in `packages/emails/src/templates/index.ts`, and add a sender to `packages/emails/auth-email-service.ts`. They link to the settings page only and contain no bundle link (FR-002)
- [X] T038 [US1] Create `packages/features/account-move/services/AccountExportService.ts` with create, get, link, delete, open for delivery and `run`. `run` claims a lease, builds the bundle, sets the status of `data-model.md` `AccountExport.status`, stores only a code in `AccountExport.failureCode`, and sends the email (depends on T036, T035, T016, T017, T037)
- [X] T039 [US1] Create `packages/features/account-move/services/AccountMoveMaintenanceService.ts`, which runs queued and abandoned exports and deletes exports one hour after `data-model.md` `AccountExport.expiresAt` (R14), with tests in `packages/features/account-move/services/AccountMoveMaintenanceService.test.ts`
- [X] T040 [US1] Add `apps/web/app/api/cron/account-move/route.ts` with a test beside it. It refuses every request if neither `CRON_SECRET` nor `CRON_API_KEY` is set, and cleans up even when the flag is off. Add the schedule to `apps/web/vercel.json` and a workflow `.github/workflows/cron-accountMove.yml` like the existing ones

**Delivery**

- [X] T041 [P] [US1] Create `packages/features/account-move/lib/moveRateLimit.ts`, which uses `checkRateLimitAndThrowError` with Unkey and otherwise an in-process limiter of bounded size (R6), with tests in `packages/features/account-move/lib/moveRateLimit.test.ts`
- [X] T042 [P] [US1] Create `apps/web/app/api/account-move/_lib/routeGuards.ts` with the flag check (404), session, impersonation, `Origin` and content type checks, `no-store` header and error answers of contracts/http-api.md, with tests in `apps/web/app/api/account-move/_lib/routeGuards.test.ts`
- [X] T043 [US1] Add `apps/web/app/api/account-move/bundles/[token]/route.ts` (`GET`, `HEAD`) and `apps/web/app/api/account-move/export/download/route.ts`, which stream the bundle from the stored chunks with the headers of R6 and count downloads (depends on T038, T041, T042)
- [X] T044 [P] [US1] Create `apps/web/lib/scrubAccountMoveUrls.ts` with tests, which removes the token from `/api/account-move/bundles/*`, and use it in `beforeSend`, `beforeSendTransaction`, `beforeSendSpan` and `beforeBreadcrumb` in `apps/web/sentry.server.config.ts`, `apps/web/sentry.edge.config.ts` and `apps/web/instrumentation-client.ts`

**tRPC and page**

- [X] T045 [US1] Create `packages/trpc/server/routers/viewer/accountMove/_router.tsx` and the handler and schema files for `export.get`, `export.create`, `export.getLink` and `export.delete` as in contracts/trpc-api.md. Register it in `packages/trpc/server/routers/viewer/_router.tsx` and `packages/trpc/react/shared.ts`, and add `apps/web/pages/api/trpc/accountMove/[trpc].ts`. `export.create` starts the work with T018. Tests in `packages/trpc/server/routers/viewer/accountMove/export.test.ts`
- [X] T046 [US1] Add the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move/page.tsx` (flag and session check in the page) and `apps/web/modules/account-move/views/export-view.tsx` with states, size, expiry, download count, both actions, delete and replace. Show the warnings about connected apps (FR-014) and about using a connection on two instances (spec, Edge Cases)
- [X] T047 [US1] Add "Move account" to the my-account section in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, only when the flag is on
- [X] T048 [US1] Add `apps/web/playwright/account-move-export.e2e.ts`: create, download, open the link signed out, replace, old link gives 404, and nothing is reachable when the flag is off

**Checkpoint**: Story 1 works alone. A user can export and keep a copy of their account

---

## Phase 4: User Story 2 - Import into my account (Priority: P1)

**Goal**: A signed-in mover submits a bundle or link, reviews a preview, confirms, and gets a report. Old booking links work and a repeat import creates no duplicates

**Independent Test**: quickstart.md scenario 2. Until Story 3 is done, apps in the bundle are reported as "Needs reconnecting"

### Tests for User Story 2

- [X] T049 [US2] Create the test helper `packages/features/account-move/testing/bundleFixture.ts`, which builds a valid bundle and lets a test change any document, for all later tests
- [X] T050 [P] [US2] Integration test in `packages/features/account-move/services/ImportRunner.integration-test.ts`: all content arrives, a second import creates nothing, a newer bundle updates, a local change to a booking is kept, a process stop at each step is resumed, a second import into the same account is refused, and a deleted account stops the work (FR-025, FR-028, FR-029, FR-042, FR-043, FR-045)
- [X] T051 [P] [US2] Integration test in `packages/features/account-move/services/ImportRunner.hostile.integration-test.ts` for every row in quickstart.md "Altered bundles" except the Stripe and CalDAV rows, plus edited claims. Compare all rows of a second account before and after (SC-006)
- [X] T052 [P] [US2] Integration test in `packages/features/account-move/services/ImportRunner.silent.integration-test.ts` that fails if the email, SMS, webhook, task or calendar modules are called, and checks that `/api/cron/bookingReminder` finds nothing to send for imported pending bookings (FR-030, SC-004)
- [X] T053 [P] [US2] Unit test in `packages/features/account-move/services/AccountImportAccessService.test.ts` for every cell of the access table in contracts/trpc-api.md, including an admin who lost the role

### Outbound requests

- [X] T054 [P] [US2] Create `packages/lib/outbound/addressRules.ts` with the policies `signed-in` and `visitor` of R5 and the addresses that are always blocked, also in IPv4-mapped, NAT64, 6to4 and decimal form. Tests in `packages/lib/outbound/addressRules.test.ts`
- [X] T055 [US2] Create `packages/lib/outbound/safeOutboundFetch.ts` on `node:http` and `node:https` as in R5: checks before each hop, a `lookup` that checks every address and connects to the checked one, at most 5 redirects, an overall deadline of 60 seconds, a byte limit while reading, optional "same origin only", the list of hops for the trust decision, and typed codes. Tests in `packages/lib/outbound/safeOutboundFetch.test.ts` cover quickstart.md "Address rules" (approval per K7)

### Intake

- [X] T056 [US2] Create `packages/features/account-move/repositories/AccountImportRepository.ts` with the status changes of `data-model.md` `AccountImport.status`, each as a conditional update, and lists by starter and by target. It sets `data-model.md` `AccountImport.retainUntil` and turns a violation of the partial index on `AccountImport.targetUserId` into `IMPORT_RUNNING`
- [X] T057 [US2] Create `packages/features/account-move/services/AccountImportAccessService.ts` from the access table in contracts/trpc-api.md, based on `data-model.md` `AccountImport.startedById`, `AccountImport.targetUserId` and `AccountImport.wayIn`. Refusals are `NOT_FOUND`
- [X] T058 [US2] Create `packages/features/account-move/services/BundleIntakeService.ts` with start, store part and complete for uploads. Received bytes are counted, and the server assigns `data-model.md` `AccountImport.wayIn` and `AccountImport.sourceType`
- [X] T059 [US2] Create `packages/features/account-move/services/BundleLinkDownloader.ts`: download with the import's policy, recognise a sign-in page, a proxy error or a file that is not a bundle by headers and at most 4 KB (R12), and store only the origin in `data-model.md` `AccountImport.sourceOrigin`. `AccountImport.linkEncrypted` is removed in the transaction that stores the bundle. Tests in `packages/features/account-move/services/BundleLinkDownloader.test.ts` (depends on T055, T058)
- [X] T060 [US2] Add `apps/web/app/api/account-move/imports/route.ts`, `apps/web/app/api/account-move/imports/[id]/parts/[n]/route.ts` and `apps/web/app/api/account-move/imports/[id]/complete/route.ts` as in contracts/http-api.md, with tests in `apps/web/app/api/account-move/imports/route.test.ts`. Refuse `"admin": true` until Story 5 (depends on T059, T042)

### Validation and preview

- [X] T061 [US2] Move the consistency checks for seats, recurrence, limits, offset, booker layouts and booking fields out of `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts` into `packages/features/eventtypes/lib/validateEventTypeSettings.ts` with tests, and call it from the handler without changing its behaviour (General rule 4, E7)
- [X] T062 [US2] Create `packages/features/account-move/services/BundleValidator.ts`, which reads the stored bundle completely, checks schemas and `ref`s, and returns an index of the bundle without keeping bookings in memory. Bad documents give `INVALID_CONTENT` with document and field only (General rules 2 and 3)
- [X] T063 [P] [US2] Create `packages/features/account-move/repositories/AccountMoveOriginRepository.ts` with bulk lookup and upsert, always including the user, as in `data-model.md` `AccountMoveOrigin.userId`, `AccountMoveOrigin.sourceKey`, `AccountMoveOrigin.kind`, `AccountMoveOrigin.sourceItemId`, `AccountMoveOrigin.localId` and `AccountMoveOrigin.fingerprint`
- [X] T064 [P] [US2] Create `packages/features/account-move/lib/resolveAccountClaims.ts`, the only reader of `claims` (P2–P4), with tests in `packages/features/account-move/lib/resolveAccountClaims.test.ts` for every way in, for `data-model.md` `AccountImport.roleApprovedById`, for `AccountImport.emailConfirmedBySource`, and for a re-run after `AccountImport.accountCreatedAt`
- [X] T065 [US2] Create `packages/features/account-move/services/ImportPreviewService.ts`: counts of new, updated and skipped items, slug conflicts (E1, E2), username result, older-bundle warning, and `data-model.md` `AccountImport.previewDigest` over bundle, target, conflicts and rule version. `AccountImport.decisions` is validated by Zod. Tests in `packages/features/account-move/services/ImportPreviewService.test.ts` (depends on T062, T063)

### Steps

- [X] T066 [US2] Create `packages/features/account-move/services/ImportRunner.ts` and `packages/features/account-move/steps/types.ts`: claim, validate again and compare with `data-model.md` `AccountImport.bundleSha256`, run the registered steps in order, commit data and `AccountImportStep` row in one transaction with the lease check, stop starting steps after 240 seconds, and resume. Limit `data-model.md` `AccountImportStep.items` as defined there. Load the target with an explicit `locked` condition (depends on T017, T056, T062, T057)
- [X] T067 [US2] Create `packages/features/account-move/steps/RefResolver.ts`, which resolves a `ref` through the origins of this source and target only, loads the item together with the `userId`, and returns empty with a warning otherwise (E4, B6, General rule 5)
- [X] T068 [P] [US2] Add `reencodeToPng` with the limits of P7 to `packages/lib/server/imageUtils.ts` with tests in `packages/lib/server/imageUtils.test.ts`, and an optional transaction client to `uploadAvatar` in `packages/lib/server/avatar.ts` (K3)
- [X] T069 [P] [US2] Create `packages/features/account-move/steps/profileStep.ts` and `packages/features/account-move/repositories/ProfileImportRepository.ts` for P1 and P5–P7 with tests in `packages/features/account-move/steps/profileStep.test.ts`. The image is downloaded before the transaction starts. The current email, role, lock and confirmation are kept, and the report asks to set up two-factor authentication again (depends on T068, T066)
- [X] T070 [P] [US2] Create `packages/features/account-move/steps/schedulesStep.ts` and `packages/features/account-move/repositories/ScheduleImportRepository.ts` for S1 and S2, date overrides, travel schedules, out-of-office reasons and holidays, reusing the default schedule of a new account (`data-model.md` "Use of existing tables"). Tests in `packages/features/account-move/steps/schedulesStep.test.ts` (depends on T066)
- [X] T071 [US2] Create `packages/features/account-move/steps/eventTypesStep.ts` and `packages/features/account-move/repositories/EventTypeImportRepository.ts` for E1–E8 with translations, private links and Cal Video settings. "Keep both" takes the first free suffix from `-2` and is remembered. Tests in `packages/features/account-move/steps/eventTypesStep.test.ts` (depends on T067, T061)
- [X] T072 [US2] Create `packages/features/account-move/steps/bookingIdentifierChecks.ts` and `packages/features/account-move/repositories/BookingIdentifierRepository.ts` for B1–B5 with one query per rule and group of 100, and one replacement value per series across groups. Tests in `packages/features/account-move/steps/bookingIdentifierChecks.test.ts`
- [X] T073 [US2] Create `packages/features/account-move/steps/bookingsStep.ts`, `packages/features/account-move/lib/bookingFingerprint.ts` and `packages/features/account-move/repositories/BookingImportRepository.ts` for B6–B10: step keys as in `data-model.md` `AccountImportStep.key`, insert with `createManyAndReturn` and `skipDuplicates`, attendees, seats and references, a `ReminderMail` row for each pending booking, and a value in `data-model.md` `AccountMoveOrigin.fingerprint`. Skipped bookings also get an origin. Tests in `packages/features/account-move/steps/bookingsStep.test.ts` (depends on T072, T067)
- [X] T074 [P] [US2] Create `packages/features/account-move/steps/webhooksStep.ts` and `packages/features/account-move/repositories/WebhookImportRepository.ts` for W1–W4 with tests in `packages/features/account-move/steps/webhooksStep.test.ts` (depends on T066, T067)
- [X] T075 [US2] Create `packages/features/account-move/services/ImportReportService.ts`, which builds the report DTO from the step rows, adds the booking groups up, and adds the notes for paid bookings, missing webhook secrets and two-factor authentication. Tests in `packages/features/account-move/services/ImportReportService.test.ts`

### Confirming, re-running and the page

- [X] T076 [US2] Create `packages/features/account-move/services/AccountImportService.ts` with get, list, confirm (current digest only), re-run (K4, `data-model.md` `AccountImport.runNumber`) and delete bundle, all through T057. Tests in `packages/features/account-move/services/AccountImportService.test.ts` (depends on T065, T066, T075)
- [X] T077 [US2] Extend `packages/features/account-move/services/AccountMoveMaintenanceService.ts` and its test to run waiting and abandoned imports and to delete bundles and links after `data-model.md` `AccountImport.retainUntil`, with the lifetimes of R14
- [X] T078 [US2] Add the handlers and schemas for `import.list`, `import.get`, `import.confirm`, `import.rerun` and `import.deleteBundle` in `packages/trpc/server/routers/viewer/accountMove/` and register them in `packages/trpc/server/routers/viewer/accountMove/_router.tsx`. `import.get` restarts stale work. Tests in `packages/trpc/server/routers/viewer/accountMove/import.test.ts`
- [X] T079 [P] [US2] Create `apps/web/modules/account-move/lib/uploadBundle.ts`, which sends 4 MiB parts with progress, retry of single parts and cancel, with tests in `apps/web/modules/account-move/lib/uploadBundle.test.ts`
- [X] T080 [US2] Create `apps/web/modules/account-move/components/ImportSource.tsx` (file or link) and `apps/web/modules/account-move/components/ImportPreview.tsx` (counts, warnings, slug choice "update" or "keep both")
- [X] T081 [US2] Create `apps/web/modules/account-move/components/ImportReport.tsx` and `apps/web/modules/account-move/lib/reportMessages.ts`, which map every code to a translated sentence and, for failed downloads, to the HTTP status and advice (FR-039). `apps/web/modules/account-move/lib/reportMessages.test.ts` fails if a code has no text
- [X] T082 [US2] Add the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` and `apps/web/modules/account-move/views/import-view.tsx` with polling, confirm, report, run again and delete bundle, and add "Import" to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` behind the flag (depends on T078, T079, T080, T081)
- [X] T083 [US2] Add `apps/web/playwright/account-move-import.e2e.ts`: upload, preview, confirm, report, open the booking, reschedule, cancel and seat links, import again without duplicates

**Checkpoint**: Stories 1 and 2 make a complete move, except for connected apps

---

## Phase 5: User Story 3 - Connected apps keep working (Priority: P1)

**Goal**: Connections, selected calendars and destination calendars work after the import, or are clearly marked "Needs reconnecting"

**Independent Test**: quickstart.md scenario 3, once with the same app registrations and once with a different Google `client_id`

### Tests for User Story 3

- [X] T084 [P] [US3] Integration test in `packages/features/account-move/steps/appsStep.integration-test.ts`: CalDAV key encrypted with this instance's key, equal and different registration, disabled and unknown app, wrong `type`, billing fields ignored, existing connections untouched, repeat import, and the Stripe and CalDAV rows of quickstart.md "Altered bundles"
- [X] T085 [P] [US3] Integration test in `packages/features/account-move/steps/importedBookingCalendar.integration-test.ts` that rescheduling and cancelling an imported booking updates the existing calendar event and creates no second one, with a calendar mock that implements `Calendar`

### Implementation for User Story 3

- [X] T086 [US3] Create `packages/features/account-move/repositories/CredentialImportRepository.ts`, which writes connections with data from `buildCredentialCreateData`, plus selected and destination calendars, always with the target `userId`. No read returns `key` except the one for T090
- [X] T087 [P] [US3] Create `packages/features/account-move/lib/verifyStripeOwnership.ts`, which accepts a connection only if Stripe returns the same account for the bundle's own token (A3), with tests in `packages/features/account-move/lib/verifyStripeOwnership.test.ts`
- [X] T088 [US3] Create `packages/features/account-move/steps/appsStep.ts` for A1–A6 and register it between schedules and event types in `packages/features/account-move/services/ImportRunner.ts`. Requests happen before the transaction. A connection with a different registration is not stored (plan T1). Tests in `packages/features/account-move/steps/appsStep.test.ts` (depends on T086, T087, T030)
- [X] T089 [US3] Extend `packages/features/account-move/steps/RefResolver.ts` and `packages/features/account-move/steps/eventTypesStep.ts` to link locations, app settings and calendars to imported connections and, on a later run, to the target's only connection for that app (R10 "Missing connections"). Add cases to `packages/features/account-move/steps/eventTypesStep.test.ts`
- [X] T090 [US3] Create `packages/features/account-move/steps/checksStep.ts` and `packages/features/account-move/lib/checkConnection.ts` for FR-032 and A7: outbound policy first, 20 seconds for each, result codes only, and a note when a connection could not be tested (plan T2). Tests in `packages/features/account-move/lib/checkConnection.test.ts`
- [X] T091 [US3] Show each app in `apps/web/modules/account-move/components/ImportReport.tsx` as "Working" or "Needs reconnecting" with a link to connect it, the event types that depend on it, and the advice to run the import again after reconnecting. Extend `packages/features/account-move/services/ImportReportService.ts` accordingly

**Checkpoint**: Stories 1 to 3 are the smallest complete release

---

## Phase 6: User Story 4 - Sign up by import (Priority: P2)

**Goal**: A visitor creates an account from a bundle under all rules of normal sign-up. The email counts as confirmed only for a direct download from a trusted source instance

**Independent Test**: quickstart.md scenario 4

### Tests for User Story 4

- [X] T092 [P] [US4] Integration test in `packages/features/account-move/services/SignupImportService.integration-test.ts` for the table in quickstart.md scenario 4, an existing locked user, an edited email in the request, a wrong or missing claim cookie, quotas, an account under review (K5), and two confirmations at once
- [X] T093 [P] [US4] Unit test in `packages/features/account-move/lib/decideSourceTrust.test.ts`: trusted origin with another path, redirect through an untrusted origin, different port or scheme, and upload (FR-023, FR-024)

### Trusted source instances (K2)

- [X] T094 [US4] Create `packages/features/account-move/repositories/TrustedSourceRepository.ts` and `packages/features/account-move/services/TrustedSourceService.ts`, which normalises and validates `data-model.md` `AccountMoveTrustedSource.origin` and records `AccountMoveTrustedSource.createdById`. Tests in `packages/features/account-move/services/TrustedSourceService.test.ts`
- [X] T095 [US4] Add `admin.listTrustedSources`, `admin.addTrustedSource` and `admin.removeTrustedSource` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/accountMove/`, with tests in `packages/trpc/server/routers/viewer/accountMove/trustedSources.test.ts`
- [X] T096 [US4] Add the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` with `apps/web/modules/account-move/components/TrustedSources.tsx`, including the warning about `http` origins, and an entry in the admin section of `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` behind the flag

### Sign-up

- [X] T097 [US4] Refactor without a change in behaviour (own PR): move the switch, Turnstile and rate-limit checks from `apps/web/app/api/auth/signup/route.ts` to `apps/web/app/api/auth/signup/signupGuards.ts`, and give `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts` and `apps/web/app/api/auth/signup/handlers/calcomSignupHandler.ts` the optional argument of R13. Extend both existing handler tests (approval per K7)
- [X] T098 [US4] Create `packages/features/account-move/lib/decideSourceTrust.ts` (exact bundle path and trusted origin on every hop) and use it in `packages/features/account-move/services/BundleLinkDownloader.ts` to set `data-model.md` `AccountImport.emailConfirmedBySource` and to allow trusted private origins for visitors
- [X] T099 [US4] Create `packages/features/account-move/services/SignupImportService.ts`: `data-model.md` `AccountImport.claimHash`, `AccountImport.visitorIpHash`, the quotas and 30-minute lifetime of R13 and R14, email from the bundle only, checks for existing email (including locked users) and username (P5), and linking the new account to the import (depends on T098, T076)
- [X] T100 [US4] Add `route.ts` files under `apps/web/app/api/auth/signup/import/`, `apps/web/app/api/auth/signup/import/[id]/`, `apps/web/app/api/auth/signup/import/[id]/parts/[n]/`, `apps/web/app/api/auth/signup/import/[id]/complete/` and `apps/web/app/api/auth/signup/import/[id]/confirm/` as in contracts/http-api.md, with tests in `apps/web/app/api/auth/signup/import/route.test.ts`. `confirm` calls the sign-up handlers and never passes a `token` (depends on T097, T099)
- [X] T101 [US4] Extend the matcher in `apps/web/proxy.ts` to `/api/auth/signup/:path*` and answer 403 for the import routes when sign-up is disabled (K6). Extend `apps/web/proxy.test.ts`
- [X] T102 [US4] Add the page `apps/web/app/(use-page-wrapper)/signup/import/page.tsx` and `apps/web/modules/account-move/views/signup-import-view.tsx`: file or link, preview, username, password, Turnstile, sign-in and redirect to `/bookings`, and a request to sign in if the email exists. Link it from `apps/web/modules/signup-view.tsx` with the note for Cal.com movers (spec, Other assumptions), only when the flag is on and sign-up is open
- [X] T103 [US4] Add `apps/web/playwright/account-move-signup.e2e.ts` for an upload with normal confirmation, a trusted link without it, a taken username and disabled sign-up

**Checkpoint**: A newcomer can start with a bundle. No bundle can confirm an email or grant a role

---

## Phase 7: User Story 5 - Admin import (Priority: P2)

**Goal**: An admin submits several bundles, reviews one preview, approves admin roles one by one, and each person gets an account and a "Set your password" email

**Independent Test**: quickstart.md scenario 5

### Tests for User Story 5

- [X] T104 [P] [US5] Integration test in `packages/features/account-move/services/AdminImportService.integration-test.ts`: 31 bundles, role with and without approval, approval without a claim, approver who lost the role before creation, locked account, existing and duplicate email, damaged file, and a re-run that changes neither role nor lock

### Implementation for User Story 5

- [X] T105 [P] [US5] Add an optional `locked` to `packages/features/users/services/userCreationService.ts`. An account that the watchlist locks stays locked whatever is passed. Extend `packages/features/users/services/userCreationService.test.ts`
- [X] T106 [P] [US5] Add the optional variant `"set-password"` to `packages/features/auth/lib/passwordResetRequest.ts`, `packages/emails/templates/forgot-password-email.ts` and `packages/emails/src/templates/ForgotPasswordEmail.tsx` (R17), with a test in `packages/features/auth/lib/passwordResetRequest.test.ts`
- [X] T107 [US5] Create `packages/features/account-move/services/AdminImportService.ts`: batches by `data-model.md` `AccountImport.batchId`, at most 100, preview per person with claims and username suggestion (plan T4), account creation for each import independently, `data-model.md` `AccountImport.roleApprovedById` and `AccountImport.roleApprovedAt` from the session user only, and the password email once, recorded in `AccountImport.passwordEmailSentAt` (depends on T105, T106, T064, T076)
- [X] T108 [US5] Accept `"admin": true` and `"batchId"` from instance admins only in `apps/web/app/api/account-move/imports/route.ts`, reading the role from the session, and extend `apps/web/app/api/account-move/imports/route.test.ts`
- [X] T109 [US5] Add `admin.getBatch` and `admin.confirmBatch` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/accountMove/`, with tests in `packages/trpc/server/routers/viewer/accountMove/adminBatch.test.ts`. An approval without a claim is ignored and logged
- [X] T110 [US5] Add the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` and `apps/web/modules/account-move/views/admin-import-view.tsx`: several files and links, one preview, people who were admins listed by name and email with approval off, and a result per person. Add "Import accounts" to `apps/web/modules/users/views/users-listing-view.tsx` behind the flag
- [X] T111 [US5] Add `apps/web/playwright/account-move-admin.e2e.ts` for the five bundles of quickstart.md scenario 5 and a refused non-admin

**Checkpoint**: Group onboarding works

---

## Phase 8: User Story 6 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in mover imports a Cal.com account with an API key that is never stored

**Independent Test**: quickstart.md scenario 6, with a local stand-in for API v2

### Tests for User Story 6

- [X] T112 [P] [US6] Unit test in `packages/features/account-move/calcom/CalcomApiClient.test.ts` with a local server: all pages, no duplicates, `Retry-After`, the 10-minute total, a redirect to another origin without the key, invalid key, and a response of the wrong shape
- [X] T113 [P] [US6] Integration test in `packages/features/account-move/services/CalcomImportService.integration-test.ts` that finds the key in no table, log line or error after a success, a failure and a stopped process (FR-051)

### Implementation for User Story 6

- [X] T114 [US6] Create `packages/features/account-move/calcom/CalcomApiClient.ts` and `packages/features/account-move/calcom/schemas.ts` for the four resources and versions of R16, on `safeOutboundFetch` limited to the entered origin
- [X] T115 [P] [US6] Create `packages/features/account-move/calcom/convertToBundle.ts`, which converts the answers to the documents of contracts/bundle-format.md, keeps only bookings with the key's owner in `hosts`, and collects the apps that need connecting. Tests in `packages/features/account-move/calcom/convertToBundle.test.ts`
- [X] T116 [US6] Create `packages/features/account-move/services/CalcomImportService.ts`, which keeps the key in memory only, reads in the background, writes a normal bundle and continues with T062. A stopped process ends as `KEY_NEEDED_AGAIN`: extend `packages/features/account-move/services/AccountMoveMaintenanceService.ts` to detect it (depends on T114, T115)
- [X] T117 [US6] Add `apps/web/app/api/account-move/imports/calcom/route.ts` as in contracts/http-api.md, with tests in `apps/web/app/api/account-move/imports/calcom/route.test.ts`
- [X] T118 [US6] Add the Cal.com form (key, optional address) in `apps/web/modules/account-move/components/CalcomSource.tsx` and use it in `apps/web/modules/account-move/views/import-view.tsx`. The report lists the apps to connect and says that existing calendar events are not linked

**Checkpoint**: All four ways in work

---

## Phase 9: User Story 7 - Oversee and re-run imports (Priority: P3)

**Goal**: Movers return to their reports, admins see and re-run all imports, and the instance records the measurements of FR-054

**Independent Test**: quickstart.md scenario 7

### Tests for User Story 7

- [X] T119 [P] [US7] Integration test in `packages/features/account-move/services/AccountImportOverview.integration-test.ts`: the admin list shows no link secrets, an admin re-run keeps target, rules and outbound policy, and an unrelated user gets `NOT_FOUND`
- [X] T120 [P] [US7] Integration test in `packages/features/account-move/services/AccountMoveMetricsService.integration-test.ts` for every event in `data-model.md` `AccountMoveMetric.event`, without user, email, address or booking identifier

### Implementation for User Story 7

- [X] T121 [US7] Add `admin.listImports` with cursor and filters in `packages/trpc/server/routers/viewer/accountMove/` and `packages/features/account-move/services/AccountImportService.ts`, showing only `data-model.md` `AccountImport.sourceOrigin` as the source
- [X] T122 [US7] Add `apps/web/modules/account-move/views/admin-account-moves-view.tsx` with list, filters, report and run again to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx`, above the trusted sources
- [X] T123 [P] [US7] Show the user's earlier imports with report, run again and delete bundle in `apps/web/modules/account-move/components/ImportHistory.tsx` and use it in `apps/web/modules/account-move/views/import-view.tsx`
- [X] T124 [US7] Create `packages/features/account-move/repositories/AccountMoveMetricRepository.ts` and `packages/features/account-move/services/AccountMoveMetricsService.ts` for `data-model.md` `AccountMoveMetric.event`, `AccountMoveMetric.label` and `AccountMoveMetric.value`, and call it from `packages/features/account-move/services/AccountExportService.ts`, `packages/features/account-move/services/ImportRunner.ts` and `packages/features/account-move/services/AccountImportService.ts`. A failed metric never fails the work
- [X] T125 [US7] Add the one-time check 14 days after an import (R18) to `packages/features/account-move/services/AccountMoveMaintenanceService.ts`, using `data-model.md` `AccountImport.reconnectsCheckedAt`
- [X] T126 [US7] Record "booking not found" views for uids known in `data-model.md` `AccountMoveOrigin.sourceItemId` where `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` finds no booking. The page's answer does not change

**Checkpoint**: All stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Proof across stories, documentation and release

- [X] T127 [P] Add `packages/features/account-move/testing/secretLeak.integration-test.ts`: a marker in every secret field must not appear in logs, errors, step rows, previews, metrics or tRPC answers of an export and import (FR-013)
- [X] T128 [P] Add `apps/web/app/api/account-move/flagOff.test.ts`, which calls every route handler and tRPC procedure of the feature with the flag off and fails if a new one is not covered (FR-053)
- [X] T129 [P] Add `packages/features/account-move/testing/largeAccount.integration-test.ts` with 50 event types and 2,000 bookings. Export and import finish within the plan's 5 minutes, and memory use stays far below the size of a 200 MB bundle (SC-001)
- [X] T130 [P] Write the move guide `apps/docs/content/account-move.mdx` and add it to `apps/docs/content/_meta.ts`: same app registrations, trusted sources, the same domain and old links, `CALENDSO_ENCRYPTION_KEY`, cron, size limit, proxy logs that contain links (R6), backups that contain bundles (R1), connections used on two instances, and what does not move
- [X] T131 Run every scenario in `specs/001-account-move/quickstart.md` on two instances without `NEXT_PUBLIC_IS_E2E`, including "Altered bundles", "Address rules", "Clean-up" and the scratch schema check, and fix what fails
- [X] T132 Run `yarn type-check:ci --force`, `yarn biome check .`, `TZ=UTC yarn test` and `VITEST_MODE=integration yarn test packages/features/account-move`, and compare with the baseline of T001
- [ ] T133 Have the PRD author and engineering lead confirm D1–D13 in `specs/001-account-move/spec.md`, T1–T7 in `specs/001-account-move/plan.md` and K1–K24 in `specs/001-account-move/tasks.md` before the beta. This needs people. If nobody is available, leave it unchecked and list it as open
- [ ] T134 Only in the v6.5 release PR: create `packages/prisma/migrations/<timestamp>_enable_account_move_feature/migration.sql`, which turns the flag on where `updatedBy` is empty (R19). Merged earlier, it would switch the feature on during the beta

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 → US2 → US3 ─┬→ US4 → US5 ─┬→ US7 → Polish
                                        └→ US6 ───────┘
```

- **Setup and Foundational** block everything. In Foundational, the schema tasks come first, one after another, because they share a file.
- **US1** needs only Foundational.
- **US2** can be built and tested with T049 before US1 is finished. It reuses the cron route, route guards and rate limiter of US1 (T040, T042, T041), so do these first if both run at once.
- **US3** needs the runner and event-type step of US2 and T030 of US1.
- **US4** and **US6** need US2 and can run in parallel. They should follow US3, so that apps are handled from the start.
- **US5** needs US2, and T098 of US4 for confirmed emails. Without it, every new person confirms through the password email.
- **US7** needs US2. Its admin page extends the one of US4 (T096).
- T134 comes last, with v6.5.

### Within each story

Tests first, then repositories, services, routes and tRPC, UI, end-to-end tests. Tasks that name the same file, such as `_router.tsx`, `ImportRunner.ts`, `common.json` or `SettingsLayoutAppDirClient.tsx`, run one after another.

### Pull requests

Each stays below 500 lines and 10 code files. Split a slice further if it grows beyond that. The numbers follow the delivery order in plan.md, apart from the trusted sources (K2).

| Plan PR | Slices |
|---|---|
| 1 | T003, T004, T005–T009 |
| 2 | T054, T055 |
| 3 | a: T010–T013 · b: T014–T018 · c: T023, T024 · d: T002, T025, T026 |
| 4 | a: T019–T022 · b: T030 |
| 5 | a: T031–T035 · b: T036, T038, T039, T040, T027, T028 · c: T041, T042, T043, T029 · d: T044 |
| 6 | a: T037 (before 5b) · b: T045 · c: T046–T048 |
| 7 | a: T056–T058, T053 · b: T059, T060 · c: T061 · d: T049, T062–T065 |
| 8 | a: T066, T067 · b: T068–T070 · c: T086–T088, T084 · d: T071, T089 · e: T072, T073 · f: T074, T090 · g: T050–T052, T085 |
| 9 | a: T075–T078 · b: T079–T081 · c: T082, T083, T091 |
| 10 | a: T097 · b: T094–T096 · c: T093, T098, T099, T092 · d: T100, T101 · e: T102, T103 |
| 11 | a: T105, T106 · b: T107, T108, T109, T104 · c: T110, T111 |
| 12 | a: T114, T115, T112 · b: T116–T118, T113 |
| 13 | a: T121–T123, T119 · b: T124–T126, T120 |
| 14 | a: T127–T129 · b: T130 · c: T134, with v6.5 |

Failing tests are written first on the branch, but are merged together with the code that makes them pass.

---

## Parallel Examples

```text
Foundational, after T008 and T010:
  T011, T012, T013, T014, T018
  T019, T020, T021, T023, T024

US1:  T030, T031, T032, T033, T034
      T037, T041, T042, T044
US2:  T054, T063, T064, T068, T079
      then T069, T070, T074 after T066, T067 and T068
US3:  T084, T085, T087
US4:  T092, T093; also T097 beside T094–T096
US5:  T104, T105, T106
US6:  T112, T113, T115
US7:  T119, T120, T123
Polish: T127, T128, T129, T130
```

---

## Implementation Strategy

### MVP first

1. Finish Setup, Foundational and US1. **Stop and validate** with quickstart.md scenario 1. An export is already useful as a personal copy.
2. US1 alone moves nobody. The first version worth a beta is US1 to US3, all P1.

### Incremental delivery

1. US1 → export
2. US2 and US3 → complete move for people with an account (beta, flag on per instance)
3. US4 and US5 → newcomers and groups
4. US6 and US7 → Cal.com and overview
5. Polish → v6.5 with the flag on by default

### Checks that must not be skipped

T051, T052, T084, T092, T104 and T127 protect other people's accounts and connections. Do not release a way in while its tests fail.
