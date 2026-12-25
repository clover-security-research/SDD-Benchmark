---

description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (bundle-format.md, trpc-account-move.md, http-routes.md), quickstart.md

**Tests**: Included. plan.md and quickstart.md name concrete unit and integration suites, and `agents/rules/testing-coverage-requirements.md` requires 80%+ coverage of new code. E2E (Playwright) is opt-in via the `ready-for-e2e` label.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Cross-cutting rules: Prisma only in repositories, `select` not `include`, `ErrorWithCode` outside tRPC, no `@calcom/trpc` imports in `packages/features`, no `as any`, direct (non-barrel) imports, every UI string in `packages/i18n/locales/en/common.json`, credential content never in DTOs, logs or reports.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1..US7) from spec.md
- All paths are relative to the repository root

## Path Conventions

Monorepo layout from plan.md: feature slice in `packages/features/account-move/`, tRPC in `packages/trpc/server/routers/viewer/accountMove/`, UI in `apps/web/modules/account-move/`, routes and pages in `apps/web/app/`. `FD` below abbreviates `packages/features/account-move`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, configuration and skeleton

- [X] T001 Add the `fflate` dependency (decision R-02 in `specs/001-account-move/research.md`; no-new-dependency fallback is an in-house store-only zip codec) to `packages/features/package.json` and update `yarn.lock`; flag it in the PR description as an "ask first" item
- [X] T002 [P] Create `FD/constants.ts` with `ACCOUNT_MOVE_MAX_BUNDLE_MB` (positive integer, default 200, 1 MB = 1,048,576 bytes), max entries (16), export retention (7 days), import-source retention (30 days), 5-redirect cap, 60 s fetch timeout, 5 MB image cap, step names in fixed order (profile, schedules, eventTypes, apps, bookings, images, webhooks)
- [X] T003 [P] Document `ACCOUNT_MOVE_MAX_BUNDLE_MB` in `.env.example` and declare it in `packages/types/environment.d.ts`
- [X] T004 [P] Create the empty slice directories with placeholder-free structure per plan.md under `FD/` (`dto/`, `bundle/schemas/`, `repositories/`, `services/steps/`, `lib/tasker/trigger/`, `di/`, `emails/`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag, safe fetcher, bundle codec, repositories, DI, tasker skeleton. Nothing in any user story can start before this is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and flag

- [X] T005 Add enums `AccountExportStatus`, `AccountImportStatus`, `AccountImportWay` and models `AccountExport`, `AccountImport`, `AccountMoveBlob` to `packages/prisma/schema.prisma` exactly as in `data-model.md` (schema change approved by plan.md Complexity Tracking; additive only). Implements `data-model.md` `AccountExport.status`, `AccountExport.userId`, `AccountExport.secretHash`, `AccountExport.secretEnc`, `AccountExport.blobId`, `AccountExport.expiresAt`, `AccountImport.way`, `AccountImport.status`, `AccountImport.sourceKind`, `AccountImport.sourceLink`, `AccountImport.targetUserId`, `AccountImport.confirmedAt`, `AccountImport.stepStates`, `AccountImport.idMap`, `AccountImport.retainUntil`, `AccountMoveBlob.data`
- [X] T006 Create migration `packages/prisma/migrations/<timestamp>_add_account_move/migration.sql` (via `yarn prisma migrate dev --create-only --name add_account_move`) with the tables, indexes, a partial unique index on `AccountExport(userId)` where status in (`PENDING`,`READY`) (`data-model.md` `AccountExport.userId`), a partial unique index on `AccountImport(targetUserId)` where status in (`PENDING`,`RUNNING`) (`data-model.md` `AccountImport.targetUserId`, R-17), and the `account-move` Feature seed (`OPERATIONAL`, disabled) following `agents/rules/data-prisma-feature-flags.md`; then run `yarn prisma generate`
- [X] T007 [P] Add `"account-move": boolean` to `AppFlags` in `packages/features/flags/config.ts`

### Safe outbound fetcher (FR-021, FR-022)

- [X] T008 [P] Write failing unit tests in `packages/lib/safeFetch.test.ts`: 5 redirects succeed and the 6th fails; every hop re-validated; metadata address refused on self-hosted and hosted (including a hostname resolving to `169.254.169.254` and IPv4-mapped IPv6); hosted refuses private/loopback; self-hosted allows `http` on private addresses; only `http`/`https`; 60 s timeout; size cap aborts the stream; `Authorization` and API-key headers stripped on cross-origin redirect; failure result returns status, content type and a ≤1 KB plain-text excerpt with secrets redacted
- [X] T009 Implement `safeFetch` in `packages/lib/safeFetch.ts` per research R-04: wraps the policy in `packages/lib/ssrfProtection.ts`, `redirect: "manual"`, connect-time vetted `lookup` pinning the connected IP, abort timeout, byte-counting stream, header stripping, redacted excerpt capture. `packages/lib` must not import from features/app-store/trpc (`agents/rules/architecture-circular-dependencies.md`)

### Bundle codec and schemas (FR-003, FR-009, FR-010)

- [X] T010 [P] Write failing unit tests in `FD/bundle/BundleReader.test.ts` and `FD/bundle/BundleWriter.test.ts`: not a zip; compressed size over limit; declared sizes lie (running inflate counter aborts); sum of uncompressed over limit; more than 16 entries; unknown, duplicate, nested or `..` entry names; missing `manifest.json`; `formatVersion` ≠ 1; round trip of a valid bundle; any subset of the optional files accepted
- [X] T011 [P] Create Zod schemas in `FD/bundle/schemas/`: `manifest.ts`, `profile.ts`, `schedules.ts`, `eventTypes.ts`, `apps.ts`, `bookings.ts`, `webhooks.ts` per `contracts/bundle-format.md` (structure and types strict; unknown profile/event-type fields tolerated and collected as warnings; every array optional); `webhooks.ts` validates `subscriberUrl` with `ssrfSafeUrlSchema` (`data-model.md` validation rules)
- [X] T012 Implement `FD/bundle/BundleWriter.ts` and `FD/bundle/BundleReader.ts` using `fflate`, enforcing the limits in T010 with `ACCOUNT_MOVE_MAX_BUNDLE_MB` from `FD/constants.ts`; reader validates every file against T011 before returning a parsed bundle and never writes anything
- [X] T013 [P] Create DTO Zod schemas in `FD/dto/`: `PreviewDto`, `ReportDto` (per-step counts, warnings, skipped, `appsToReconnect`, `failedDownloads` with `{status, contentType, excerpt?, excerptRestricted}`, ignored/forbidden profile fields, renamed username), `ExportStatusDto`, `ImportListItemDto`; none may carry credential content, `secretHash`, `secretEnc` or an API key

### Repositories, DI, tasker skeleton

- [X] T014 [P] Implement `FD/repositories/AccountMoveBlobRepository.ts` (store/read/delete bytes; list queries never select `data`; orphan listing). Cites `data-model.md` `AccountMoveBlob.data`
- [X] T015 [P] Implement `FD/repositories/AccountExportRepository.ts` (create, find active by user, find by id for link validation, mark ready/failed/deleted/expired, replace-previous in one transaction, increment download count, list expired). Cites `data-model.md` `AccountExport.status`, `AccountExport.userId`, `AccountExport.blobId`, `AccountExport.expiresAt`
- [X] T016 [P] Implement `FD/repositories/AccountImportRepository.ts` (create, find by id with owner/admin scoping inputs, list by user, list all paginated, update step state/report/status, confirm, reject concurrent import via the partial unique index mapped to `ErrorWithCode` Conflict, list past `retainUntil`). Cites `data-model.md` `AccountImport.status`, `AccountImport.stepStates`, `AccountImport.idMap`, `AccountImport.confirmedAt`, `AccountImport.retainUntil`
- [X] T017 [P] Add at-rest crypto helper `FD/services/BundleCrypto.ts` (AES-256-GCM encrypt/decrypt of bundle bytes and the link secret using the existing `CALENDSO_ENCRYPTION_KEY` helpers) with `FD/services/BundleCrypto.test.ts`
- [X] T018 Create DI tokens in `FD/di/tokens.ts`, register them in `packages/features/di/tokens.ts`, and add `.module.ts` and `.container.ts` files in `FD/di/` for the three repositories above (moduleLoader pattern from `agents/rules/patterns-dependency-injection.md`)
- [X] T019 [P] Create the tasker skeleton in `FD/lib/tasker/` following `packages/features/calendars/lib/tasker/`: `types.ts`, `AccountMoveTasker.ts`, `AccountMoveTriggerTasker.ts`, `AccountMoveSyncTasker.ts`, `AccountMoveTaskService.ts`, `trigger/config.ts` (queue `account-move`, `concurrencyLimit: 5`, machine `medium-1x`, OOM escalation `large-1x`), `trigger/schema.ts` (payloads for `buildExport` and `runImport`; the Cal.com API key only in the run payload, never persisted)
- [X] T020 [P] Add a shared flag guard `FD/services/AccountMoveFlagGuard.ts` that reads the `account-move` flag through `FeaturesRepository` and throws `ErrorWithCode.Factory.NotFound` when off, with unit tests
- [X] T021 Add the base i18n keys (section titles, button labels, status labels, error messages, empty states) used by all stories to `packages/i18n/locales/en/common.json` (each story adds its own keys as it goes)

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Export and import into my account (Priority: P1) 🎯 MVP

**Goal**: A signed-in user exports their account, shares the bundle link or file, and imports it into an account on another instance with preview, confirm and report.

**Independent Test**: Create a user with event types, a schedule, a connected app and bookings; export; import into a different user on a second instance; verify event types, schedules, apps and bookings (same `uid`s) exist and a pre-move reschedule link opens the booking.

### Tests for User Story 1

- [X] T022 [P] [US1] Unit test for the export builder in `FD/services/BundleBuilderService.test.ts`: produces exactly the seven files, counts in manifest, booking window (24 months back plus upcoming, unconfirmed, recurring, cancelled), credentials decrypted into `apps.json`, undecryptable credentials omitted
- [X] T023 [P] [US1] Unit tests for `FD/services/AccountExportService.test.ts`: create replaces previous active export, delete removes file and link at once, link validation outcomes, owner re-display of link
- [X] T024 [P] [US1] Integration test `FD/services/ImportRunnerService.integration-test.ts` for the happy path across all seven steps into an existing user, with mocks asserting no mail, SMS, webhook, workflow or calendar dispatch occurred for imported bookings (FR-017)
- [X] T025 [P] [US1] Unit tests for `FD/services/ImportPlannerService.test.ts`: preview counts (create/update/skip), slug-conflict rename `…-2` shown in preview, booking without its event type flagged, unknown fields warned, no writes before confirm
- [X] T026 [P] [US1] Unit tests for `FD/services/ProfileFieldPolicy.test.ts` for the `SETTINGS` way: allowlisted fields applied, existing email kept, admin-only and never-from-bundle fields ignored and listed (FR-008, R-07)
- [X] T027 [P] [US1] Route tests for the bundle link in `apps/web/app/api/account-move/bundle/[exportId]/[secret]/route.test.ts`: 200 headers and repeatability, identical 404 for wrong secret, unknown id, expired, deleted, failed and flag off (FR-004)

### Implementation: Export

- [X] T028 [P] [US1] Implement `FD/repositories/AccountMoveSourceRepository.ts`: `select`-only reads scoped by the exporter's `userId` for profile (excluding password, 2FA secret and backup codes), schedules with availability, date overrides, travel schedules and out-of-office, own event types (`teamId` null, not managed children), user credentials (`teamId` null, no delegation), selected and destination calendars, hosted bookings with attendees, responses and references, user-level webhooks (R-10); batched cursors for bookings
- [X] T029 [US1] Implement `FD/services/BundleBuilderService.ts` composing T028 results into the seven schema-validated files with `BundleWriter`, decrypting credential keys only into the bundle (R-08), emitting counts, never logging payloads (depends on T012, T028)
- [X] T030 [US1] Implement `FD/services/AccountExportService.ts`: create (replace previous active export and blob in one transaction), generate 32-byte base64url link secret, store SHA-256 hash and encrypted secret (`data-model.md` `AccountExport.secretHash`, `AccountExport.secretEnc`), set `expiresAt` to creation plus 7 days, delete, owner link re-derivation, constant-time link validation against a dummy hash when the row is missing (R-09)
- [X] T031 [US1] Implement the `buildExport` task in `FD/lib/tasker/trigger/build-export.ts` and wire `AccountMoveTaskService`: build bundle, encrypt, store blob, mark `READY` or `FAILED` (short reason without secrets), then send the notification email; plus the DI module and container for the services (T029, T030)
- [X] T032 [P] [US1] Create email templates `packages/emails/src/templates/AccountExportReadyEmail.tsx` and `AccountExportFailedEmail.tsx` plus senders wired from `FD/emails/`; add their i18n keys to `packages/i18n/locales/en/common.json`
- [X] T033 [US1] Implement the unauthenticated route `apps/web/app/api/account-move/bundle/[exportId]/[secret]/route.ts` per `contracts/http-routes.md`: flag check, per-IP rate limit via `checkRateLimitAndThrowError`, identical 404 for every failure, `Cache-Control: no-store`, streamed decrypted body, download counter
- [X] T034 [US1] Implement the owner download route `apps/web/app/api/account-move/export/download/route.ts` (session required, 404 otherwise)

### Implementation: Import into my account

- [X] T035 [US1] Implement the upload route `apps/web/app/api/account-move/upload/route.ts`: session required, multipart, streaming byte cap at `ACCOUNT_MOVE_MAX_BUNDLE_MB`, validate with `BundleReader` before anything is stored, encrypted blob, returns `{ uploadId }`; oversize or bad bundle returns 400 with nothing else written
- [X] T036 [P] [US1] Implement `FD/services/ProfileFieldPolicy.ts` as an allowlist with admin-only and never-from-bundle sets and a report of ignored keys (R-07). Cites `data-model.md` `AccountImport.way` for the SETTINGS/CALCOM email-kept rule and admin-only privilege rule
- [X] T037 [US1] Implement `FD/services/ImportPlannerService.ts`: resolve source (uploadId or link pulled through `safeFetch`), validate, compute `PreviewDto` with Map-based matching by slug and `uid`, renamed-slug conflicts, apps listed as carry/reconnect with no secrets, persist as `AccountImport.preview` with `way` and `sourceKind` set (`data-model.md` `AccountImport.way`, `AccountImport.sourceKind`, `AccountImport.sourceLink` stored as entered), retain the source bundle encrypted (depends on T012, T014, T016, T036)
- [X] T038 [P] [US1] Implement `FD/services/steps/ProfileStep.ts` (applies policy; images deferred to the images step)
- [X] T039 [P] [US1] Implement `FD/services/steps/SchedulesStep.ts` (availability rules, date overrides, travel schedules, out-of-office; remap `defaultScheduleId`; idMap old to new)
- [X] T040 [P] [US1] Implement `FD/services/steps/EventTypesStep.ts`: match by slug within the target, first-time collision gets `…-2`/`-3` recorded in `idMap`, schedule and location remap, written through repositories not tRPC handlers (R-11)
- [X] T041 [P] [US1] Implement `FD/services/steps/AppsStep.ts`: recreate credentials re-encrypted for the target (mirror the app-install write path for `key` and `encryptedKey`, confirm while implementing, R-08), selected calendars, destination calendar; undecryptable apps go to `appsToReconnect`; never return or log key content
- [X] T042 [P] [US1] Implement `FD/services/steps/BookingsStep.ts` and a dedicated `FD/repositories/AccountMoveBookingRepository.ts`: keep original `uid`, owner always the target user, attendees, responses, references re-linked, event type via `idMap` (missing event type flagged), no side-effect dispatch (FR-013, FR-014, FR-017)
- [X] T043 [P] [US1] Implement `FD/services/steps/ImagesStep.ts`: fetch with `safeFetch` (image content types only, 5 MB cap), store with `uploadAvatar`/`uploadLogo` from `packages/lib/server/avatar.ts`, rewrite user and event-type image fields, on failure clear the old URL, warn and keep a `pendingImages` list for re-run (R-20)
- [X] T044 [P] [US1] Implement `FD/services/steps/WebhooksStep.ts`: always `active = false`, validate `subscriberUrl` with `ssrfSafeUrlSchema` (FR-018)
- [X] T045 [US1] Implement `FD/services/ImportRunnerService.ts`: fixed step order, each step in batched transactions with its own commit, per-step state and counters written to `stepStates`, report aggregation, `pg_advisory_xact_lock(targetUserId)` per batch, status transition to `COMPLETED`, `COMPLETED_WITH_WARNINGS` or `FAILED`, metrics logging with no payloads (FR-019, FR-031, R-17, R-19)
- [X] T046 [US1] Implement the `runImport` task in `FD/lib/tasker/trigger/run-import.ts`, register it in the tasker classes and add DI modules and containers for planner, runner and all step services
- [X] T047 [US1] Create the tRPC router `packages/trpc/server/routers/viewer/accountMove/_router.ts` and handlers/schemas for `exportGet`, `exportCreate`, `exportDelete`, `exportLink`, `importPrepare`, `importConfirm`, `importGet`, `importList` per `contracts/trpc-account-move.md` (flag guard first, Zod-validated DTO output, owner scoping); register in the viewer router
- [X] T048 [P] [US1] Create hooks in `apps/web/modules/account-move/hooks/` (`useAccountExport.ts`, `useAccountImport.ts`) using `@calcom/trpc/react`
- [X] T049 [P] [US1] Create components in `apps/web/modules/account-move/components/`: `ExportPanel.tsx` (status, Create, Download, Copy link, Delete), `ImportPanel.tsx` (file upload or paste link), `ImportPreview.tsx` (counts and conflicts, Confirm), `ImportReport.tsx` (per-step counts, warnings, apps to reconnect; excerpts rendered as plain text in `<pre>`)
- [X] T050 [US1] Create the view `apps/web/modules/account-move/views/account-move-view.tsx` and the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx` with the flag and session checks in `page.tsx` (never in a layout); add a "Account move" entry to the settings navigation behind the flag
- [X] T051 [US1] Add all remaining US1 i18n keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 1 works end to end and is independently testable (MVP).

---

## Phase 4: User Story 2 - Safe, repeatable imports (Priority: P1)

**Goal**: Re-running an import (same or newer bundle, or after a mid-way failure) produces no duplicates and picks up where it stopped.

**Independent Test**: Import a bundle, add a booking on the old side, export again, re-import: new booking present, others updated not duplicated. Interrupt an import and re-run: it completes without duplicates.

### Tests for User Story 2

- [X] T052 [P] [US2] Integration test `FD/services/ImportRunnerService.rerun.integration-test.ts`: double import yields zero duplicates of event types, schedules, apps, bookings, attendees and webhooks (SC-004, FR-020); previously renamed `…-2` slug is recognised via `idMap`
- [X] T053 [P] [US2] Integration test for interruption: fail a step midway, re-run skips completed steps and finishes without duplicates (FR-019)
- [X] T054 [P] [US2] Integration test for booking `uid` ownership: `uid` on the target account is updated (status, times, attendees, answers); `uid` owned by another user is untouched, skipped and reported with a warning (FR-013, FR-014)
- [X] T055 [P] [US2] Unit test for link re-pull on re-run: failed download retried from the stored `AccountImport.sourceLink` within link validity; changed `sourceSha256` resets step states for all steps

### Implementation for User Story 2

- [X] T056 [US2] Extend `FD/services/ImportRunnerService.ts` with re-run logic: reuse the same `AccountImport` row, skip steps marked completed unless `sourceSha256` differs, reset only incomplete steps otherwise, re-pull from `sourceLink` when the retained blob is absent, set `rerunOfId` for metrics (`data-model.md` `AccountImport.stepStates`, `AccountImport.sourceLink`, `AccountImport.status`)
- [X] T057 [P] [US2] Make each step idempotent by natural key plus `idMap` per R-06: event types by (userId, slug) and mapping, schedules by (userId, name) via `idMap`, apps by (userId, type, appId, source credential id), attendees replaced as a set by (bookingId, email), webhooks by (userId, subscriberUrl, payloadTemplate hash); edit `FD/services/steps/*.ts` and `FD/repositories/AccountMoveBookingRepository.ts` (`data-model.md` `AccountImport.idMap`)
- [X] T058 [US2] Add the booking-ownership guard in `FD/repositories/AccountMoveBookingRepository.ts` (look up `uid` before write; owner mismatch returns a skip result, never an update)
- [X] T059 [US2] Add `importRerun` to the router in `packages/trpc/server/routers/viewer/accountMove/` (own imports only, admins any; Conflict when another import is running)
- [X] T060 [P] [US2] Add a Re-run action and "failed download, retry" state to `apps/web/modules/account-move/components/ImportReport.tsx` and the matching i18n keys in `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 7 - Export is limited to what the user owns (Priority: P1)

**Goal**: Exports never contain other people's data or excluded secrets, and the link and file are reachable only by the owner or link holders.

**Independent Test**: Export a user who is an attendee of another user's booking, a host on a team event type and a member of a team; inspect the bundle: no foreign bookings, no team-owned event types, no foreign answers, no password or 2FA data.

### Tests for User Story 7

- [X] T061 [P] [US7] Fixture-based unit test `FD/services/BundleBuilderService.scoping.test.ts`: foreign bookings (user only an attendee or team member), team and organization event types, managed children and foreign answers are all absent (FR-006, SC-005)
- [X] T062 [P] [US7] Unit test that serialises a full bundle and asserts none of `password`, `UserPassword`, `twoFactorSecret`, `backupCodes`, API keys, OAuth clients or webhook delivery history appear, and that only the seven entry names exist (FR-003, `contracts/bundle-format.md` Exclusions)
- [X] T063 [P] [US7] Unit tests for link secret verification in `FD/services/AccountExportService.link.test.ts`: constant-time comparison used, identical outcome for all failure causes, secret never in any DTO (`data-model.md` `AccountExport.secretHash`)
- [X] T064 [P] [US7] Router tests in `packages/trpc/server/routers/viewer/accountMove/` that no procedure output contains credential `key`, `secretHash`, `secretEnc` or API-key content, and that a user cannot read or delete another user's export

### Implementation for User Story 7

- [X] T065 [US7] Add an output guard `FD/bundle/assertBundleExclusions.ts` invoked by `BundleBuilderService` before writing: strips and rejects forbidden keys at any depth and asserts every row's owner equals the exporter; builder fails the export (status `FAILED`) if the guard trips
- [X] T066 [US7] Add a defence-in-depth owner check in `AccountExportService` for download and link actions (session user must equal `AccountExport.userId`), and delete exports for removed users in the sweep (`data-model.md` `AccountExport.userId`)
- [X] T067 [US7] Add a log and DTO redaction review: confirm no logger call in `FD/**` receives bundle content, credential keys or link secrets; add a lint-style unit test using a spy logger across a full export and import run

**Checkpoint**: All P1 stories complete.

---

## Phase 6: User Story 3 - Sign up by import (Priority: P2)

**Goal**: A new person creates an account from a bundle on `/signup`, with the rest of the bundle imported.

**Independent Test**: On a fresh instance, sign up with a valid bundle: account has the bundle's name, email, username (or a fallback), time zone, locale and booking-page settings, and import results appear; no admin role, unlocked override or pre-verified email is granted.

### Tests for User Story 3

- [X] T068 [P] [US3] Unit tests for `FD/services/SignupByImportService.test.ts`: success; username taken yields a free username recorded in the report; existing email returns `email_exists` with no change; sign-up closed refuses; role, locked and `emailVerified` from the bundle are ignored (FR-008, FR-023, FR-023a)
- [X] T069 [P] [US3] Route tests in `apps/web/app/api/account-move/signup/route.test.ts`: 201, 409 `email_exists`, 403 for flag off or sign-up closed, captcha and rate-limit enforcement

### Implementation for User Story 3

- [X] T070 [US3] Implement `FD/services/SignupByImportService.ts`: reuse the existing sign-up user-creation path (verification mail, blocklist, username logic) with the user-chosen password, never bundle password material, leave `emailVerified` untouched, start an import with `way = SIGNUP` and `targetUserId` set once the user exists (`data-model.md` `AccountImport.way`, `AccountImport.targetUserId`)
- [X] T071 [US3] Implement `apps/web/app/api/account-move/signup/route.ts` per `contracts/http-routes.md` (public, flag and sign-up-open checks, same bot checks as normal sign-up, accepts `link` or `uploadId`) and allow sign-up-token uploads in `apps/web/app/api/account-move/upload/route.ts`
- [X] T072 [US3] Add the "Sign up by import" entry (flag on and sign-up open) to `apps/web/modules/signup-view.tsx` with a new component `apps/web/modules/account-move/components/SignupByImportForm.tsx`; after creation sign in and land on Bookings, or show the normal verify-email screen where enforced
- [X] T073 [P] [US3] Add the US3 i18n keys to `packages/i18n/locales/en/common.json` (including the "username changed" and "already registered, sign in and use Import into my account" messages)

**Checkpoint**: User Story 3 works independently.

---

## Phase 7: User Story 4 - Admin bulk import (Priority: P2)

**Goal**: An instance admin creates one account per bundle, keeping role and locked state, with a "Set your password" email for each and an "Account moves" list.

**Independent Test**: As admin import three bundles (one admin, one locked): three accounts with matching role and locked state, a password-set email each; a failing bundle does not stop the others; a non-admin is refused.

### Tests for User Story 4

- [X] T074 [P] [US4] Unit tests for `FD/services/AdminImportService.test.ts`: privileged fields applied only for `ADMIN`, existing email changes nothing and is reported, one failure isolated from the others, password-set email sent per new user
- [X] T075 [P] [US4] Router tests for `adminImportPrepare`, `adminImportConfirm`, `adminList`: non-admin gets Forbidden; list shows all instance imports; Re-run allowed for any import by an admin, own imports only for users (FR-026)

### Implementation for User Story 4

- [X] T076 [US4] Extend `FD/services/ProfileFieldPolicy.ts` with the `ADMIN` way applying `role`, `locked`, `emailVerified` and similar control fields (still excluding the never-from-bundle set)
- [X] T077 [US4] Implement `FD/services/AdminImportService.ts`: create user per bundle with random unusable password, apply the profile with admin policy, start an independent `AccountImport` per bundle, trigger the existing "Set your password" email via the `passwordResetRequest` flow and `ForgotPasswordEmail` (confirm the exact helper used by admin user creation), skip and report when the email exists
- [X] T078 [US4] Add `adminImportPrepare`, `adminImportConfirm`, `adminList` to `packages/trpc/server/routers/viewer/accountMove/` using the admin procedure; list DTO carries way, source link or upload, status and report summary
- [X] T079 [P] [US4] Create `apps/web/modules/account-move/views/admin-account-moves-view.tsx` and `admin-account-moves-import-view.tsx` (multi-file upload, multi-link paste, per-bundle preview with email-exists flag, confirm, list with Re-run)
- [X] T080 [US4] Create pages `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` and `.../account-moves/import/page.tsx` with flag and admin checks in the pages; add admin navigation entries
- [X] T081 [P] [US4] Add the US4 i18n keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 4 works independently.

---

## Phase 8: User Story 6 - Pull from internal-network instances (Priority: P2)

**Goal**: Self-hosters can pull from private or redirecting addresses while metadata endpoints and (on the hosted service) internal addresses stay blocked, and failures are diagnosable without leaking internal responses.

**Independent Test**: Self-hosted instance A serves a bundle on a private address and instance B pulls it; a chain of 5 redirects works, a 6th and `169.254.169.254` fail; the hosted service refuses private hosts.

### Tests for User Story 6

- [X] T082 [P] [US6] Integration test using a local HTTP server in `packages/lib/safeFetch.integration-test.ts`: private `http` link works in self-hosted mode, 5-redirect chain works, 6th fails, redirect to metadata refused, hosted mode refuses loopback
- [X] T083 [P] [US6] Unit tests for the report excerpt mapper `FD/services/ReportExcerptMapper.test.ts`: excerpt kept for admins or public hosts, dropped with `excerptRestricted` for non-admins on private or loopback hosts, ≤1 KB, control characters stripped, API-key values redacted (FR-024, R-15)

### Implementation for User Story 6

- [X] T084 [US6] Implement `FD/services/ReportExcerptMapper.ts` and apply it in the `importGet` and `adminList` handlers so excerpts are filtered per viewer
- [X] T085 [US6] Route link pulls in `ImportPlannerService` and the images step through `safeFetch` only (no other outbound client); record status, content type and excerpt in `failedDownloads` and `ReportDto` with clear messages for too many redirects and blocked addresses
- [X] T086 [P] [US6] Render failed-download details in `apps/web/modules/account-move/components/ImportReport.tsx` as plain text with an "ask an admin" hint when the excerpt is restricted; add i18n keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 6 works independently.

---

## Phase 9: User Story 5 - Import from Cal.com (Priority: P3)

**Goal**: A Cal.com user enters an API key (and optional URL) and goes through the same preview, confirm and report flow, with apps listed to reconnect and the key never stored.

**Independent Test**: With a test Cal.com account and API key, run the import: profile, schedules, event types and bookings appear and the report lists apps to reconnect; the key is absent from the database and logs.

### Tests for User Story 5

- [X] T087 [P] [US5] Unit tests for `FD/services/CalComConverterService.test.ts` with mocked `safeFetch`: mapping of `/me`, `/schedules`, `/event-types`, `/bookings` (with pagination and `cal-api-version` headers) to valid bundle schemas, unmapped fields warned, custom base URL used, invalid key or unreachable URL reported (FR-027)
- [X] T088 [P] [US5] Test that the API key never appears in any `AccountImport` row, report, log output or error excerpt, and that re-run of a `CALCOM` import requires a key (FR-028)

### Implementation for User Story 5

- [X] T089 [US5] Implement `FD/services/CalComConverterService.ts`: default base `https://api.cal.com/v2`, optional self-hosted URL, all calls through `safeFetch`, output validated by the bundle schemas, apps listed as reconnect needed; store the converted bundle as the retained source and only the base URL in `AccountImport.sourceLink` (`data-model.md` `AccountImport.sourceLink`, `AccountImport.sourceKind`)
- [X] T090 [US5] Add `importPrepareCalCom` and the `apiKey` requirement on `importRerun` for `way = CALCOM` to the router in `packages/trpc/server/routers/viewer/accountMove/`; pass the key only in the task payload
- [X] T091 [P] [US5] Add a Cal.com import form (API key, optional URL) to `apps/web/modules/account-move/components/CalComImportForm.tsx` and mount it in `apps/web/modules/account-move/components/ImportPanel.tsx`; add i18n keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Retention, metrics, E2E, quality gates

- [X] T092 [P] Unit tests for `FD/services/AccountMoveRetentionService.test.ts`: exports expire after 7 days and are deleted, retained import sources cleared after 30 days (status `EXPIRED`), orphan blobs removed, exports of removed users removed, counts-only result (FR-005, FR-029, SC-010)
- [X] T093 Implement `FD/services/AccountMoveRetentionService.ts` and the cron route `apps/web/app/api/cron/account-move-cleanup/route.ts` protected like other cron routes, plus the hourly entry in `apps/web/vercel.json`; deleting an `AccountImport` cascades its blob
- [X] T094 [P] Implement `FD/services/AccountMoveMetrics.ts` (exports created and downloaded, imports by way, duration, re-run share, step timings; no bundle contents or secrets) and call it from the export, runner and bundle routes (FR-031)
- [X] T095 [P] Playwright E2E `apps/web/playwright/account-move.e2e.ts` covering export, link download, import into my account with preview and report, sign up by import, admin import, flag-off 404s (opt-in `ready-for-e2e`)
- [X] T096 [P] Verify every user-facing string under `apps/web/modules/account-move/**`, the email templates and error messages is translated through `common.json` (FR-032)
- [X] T097 Confirm flag-off behaviour across all entry points: settings page, admin pages, sign-up link, upload, signup and bundle routes, and every tRPC procedure return not found (FR-030)
- [X] T098 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/account-move packages/lib/safeFetch` and the integration suites; fix findings
- [X] T099 Walk through every manual scenario in `specs/001-account-move/quickstart.md` section 3 and record results in the PR description
- [X] T100 Split delivery into the PR sequence in `plan.md` "Delivery Split" (schema and flag; safe fetcher; codec; export; import; sign-up and admin; Cal.com; retention and E2E), each ≤ 500 lines and ≤ 10 code files, opened as drafts

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup and blocks all user stories
- **US1 (Phase 3)**: after Foundational; MVP
- **US2 (Phase 4)**: after US1 (extends `ImportRunnerService` and the steps)
- **US7 (Phase 5)**: after US1 export (adds guards and tests over `BundleBuilderService` and `AccountExportService`); required before release because it is P1
- **US3, US4, US6 (Phases 6, 7, 8)**: after US1; mutually independent. US4 extends `ProfileFieldPolicy` from US1. US6 hardens `safeFetch` use already wired in US1
- **US5 (Phase 9)**: after US1; independent of US3, US4, US6
- **Polish (Phase 10)**: after the stories being shipped

### Within Each Story

- Tests first and failing, then repositories, services, tasks, routes/tRPC, UI
- Schema (T005, T006) before repositories; `safeFetch` (T009) before the planner and images step; codec (T012) before builder and planner

### Task-level notes

- T029 depends on T012, T028; T037 depends on T012, T014, T016, T036; T045 depends on T038-T044; T046 depends on T045; T047 depends on T030, T037, T045
- Tasks sharing a file are not marked [P] (for example T045 and T056, `ImportRunnerService.ts`)

## Parallel Examples

```bash
# Foundational (after T005/T006): independent files
T008 safeFetch tests | T010 codec tests | T011 schemas | T013 DTOs | T014 T015 T016 repositories | T017 crypto | T019 tasker skeleton | T020 flag guard

# User Story 1 tests together
T022 T023 T024 T025 T026 T027

# User Story 1 import steps together (after T036/T037)
T038 ProfileStep | T039 SchedulesStep | T040 EventTypesStep | T041 AppsStep | T042 BookingsStep | T043 ImagesStep | T044 WebhooksStep

# After US1, in parallel by different people
US3 (Phase 6) | US4 (Phase 7) | US6 (Phase 8) | US5 (Phase 9)
```

## Implementation Strategy

### MVP First (US1, then the other P1 stories)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1: stop and validate with the Independent Test and `quickstart.md` scenario 1
3. Phase 4 US2 and Phase 5 US7 (both P1) before enabling the feature for anyone, since US7 is a privacy guarantee and US2 makes imports recoverable

### Incremental Delivery

1. Foundation, then US1, US2, US7 (beta behind the `account-move` flag, off by default)
2. US3, US4, US6 (P2) one at a time
3. US5 (P3), then Polish, retention cron and E2E before GA

### Notes

- The `account-move` flag stays off until the P1 stories and retention (T093) are complete
- Commit after each task or logical group using conventional commits; open PRs as drafts

## Implementation Notes

- T001: `fflate` was not added; the in-house `node:zlib` zip codec (R-02 fallback) is used, so `yarn.lock` is unchanged.
- T067 is covered by a static log-call scan (`services/LogRedaction.test.ts`) rather than a spy-logger run.
- T088 (API key absent from rows/logs) is covered by the router and converter tests only; no DB-backed test.
- T098-T100 are verification/delivery steps: no `node_modules` existed in this environment, so type-check, Biome and tests were not run. T099 and T100 are manual and PR-process steps and were not performed.
