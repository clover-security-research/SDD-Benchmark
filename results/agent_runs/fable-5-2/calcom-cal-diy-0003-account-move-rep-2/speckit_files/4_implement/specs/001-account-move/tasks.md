---

description: "Task list for the Account Move feature"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md (Constitution Check, "80 %+ coverage for new code", "tests are in the same PR as the code they cover") and the contracts ("Required tests") make tests part of the deliverable. Unit tests are colocated and written in the same task as the file they cover (`Foo.ts` → `Foo.test.ts`). Cross-cutting integration and security tests are separate tasks.

**Organization**: Tasks are grouped by user story. Each task also names the delivery slice (S1–S18) from plan.md → "Delivery slices" so that every PR stays under 500 lines and 10 code files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US6)
- **(Sn)**: Delivery slice / PR from plan.md
- Field rules are cited as `data-model.md` → `Entity.field`; the cited document is the source of the constraint, the task does not repeat it

## Path Conventions

Monorepo, as in plan.md → "Project Structure":

- Feature logic and data access: `packages/features/account-move/`
- Transport: `packages/trpc/server/routers/viewer/accountMove/`, `apps/web/app/api/account-move/`
- UI: `apps/web/modules/account-move/`, pages under `apps/web/app/(use-page-wrapper)/`
- Schema: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`

## Decisions taken while generating tasks

Nobody was available to answer questions. These decisions were taken on that basis:

- **Tests are included** (see above), not written test-first.
- **Open sign-offs are not blockers for writing code, but they are blockers for merging it.** research.md → "Open sign-offs" lists D1–D11 and three smaller items that need confirmation from the PRD owner and the eng lead. Tasks that implement one of them are marked **[SIGN-OFF Dn]**. Implement them as designed; do not merge the PR that contains them until the sign-off is recorded. T001 collects the sign-offs.
- **"Ask first" items** (new dependency `fflate`, nine new tables, changes across packages) were decided in plan.md → "Complexity Tracking". T001 covers getting them confirmed.
- **Shared pieces go to the earliest phase that needs them**: the tRPC procedure bases and route guards are Foundational (every story uses them); the outbound gate is in User Story 2 (User Story 1 makes no outbound request).
- **The cleanup task** (plan slice S11) is in User Story 2. User Story 1 is correct without it because `AccountMoveExport.expiresAt` is checked on every request; cleanup only removes the stored bytes.
- **`importList` and the admin procedures** are in User Story 6, re-run (`importRerun`) is in User Story 2 because US2 acceptance scenarios 9–11 need it.
- **One file not named in plan.md is added**: `apps/web/app/api/account-move/_lib/routeGuards.ts`, so the six route handlers share one flag / session / impersonation check instead of copying it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Sign-offs, feature folder, dependency, configuration, flag registration

- [X] T001 Record the outcome of every item in `specs/001-account-move/research.md` → "Open sign-offs" (D1–D11, invite tokens, `fflate`, new tables, `hideBranding`) and of the three "ask first" items in `specs/001-account-move/plan.md` → "Complexity Tracking" by adding a "Decision / decided by / date" column to that table in `specs/001-account-move/research.md`; where nobody has answered, write "pending — default applied"
- [X] T002 Create the feature folder `packages/features/account-move/` with sub-folders `bundle/schema/`, `lib/outbound/`, `repositories/`, `services/sources/`, `services/steps/`, `di/`; add `packages/features/account-move/di/tokens.ts` exporting `ACCOUNT_MOVE_DI_TOKENS` and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts` (S1)
- [X] T003 [P] Add `fflate` as a direct dependency in `packages/features/package.json` and update `yarn.lock` (research R3) (S2)
- [X] T004 [P] Add `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default `200`) to `.env.example` and to the env list in `turbo.json` (research R14) (S1)
- [X] T005 [P] Add `"account-move"` to `AppFlags` in `packages/features/flags/config.ts` and its default (`false`) to the initial data in `apps/web/modules/feature-flags/hooks/useFlags.ts` (S1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, bundle codec, crypto, blob storage, audit trail and the shared access guards that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and migrations (S1)

- [X] T006 Add enums `AccountMoveExportStatus`, `AccountMoveBlobPurpose` and models `AccountMoveExport`, `AccountMoveBlob`, `AccountMoveBlobChunk` to `packages/prisma/schema.prisma` per `data-model.md` → `AccountMoveExport.id`, `AccountMoveExport.userId`, `AccountMoveExport.status`, `AccountMoveExport.linkTokenHash`, `AccountMoveExport.linkTokenEncrypted`, `AccountMoveExport.moveKeyEncrypted`, `AccountMoveExport.blobId`, `AccountMoveExport.sizeBytes`, `AccountMoveExport.counts`, `AccountMoveExport.error`, `AccountMoveExport.downloadCount`, `AccountMoveExport.lastDownloadedAt`, `AccountMoveExport.leaseUntil`, `AccountMoveExport.createdAt`, `AccountMoveExport.readyAt`, `AccountMoveExport.expiresAt`, `AccountMoveBlob.id`, `AccountMoveBlob.purpose`, `AccountMoveBlob.sizeBytes`, `AccountMoveBlob.sealed`, `AccountMoveBlob.createdAt`, `AccountMoveBlob.expiresAt`, `AccountMoveBlobChunk.blobId`, `AccountMoveBlobChunk.index`, `AccountMoveBlobChunk.data`
- [X] T007 Add enums `AccountMoveWayIn`, `AccountMoveImportStatus`, `AccountMoveSourceKind`, `AccountMoveOutboundPolicy`, `AccountMoveStep`, `AccountMoveTransientSecretKind` and models `AccountMoveImport`, `AccountMoveImportBatch`, `AccountMoveTransientSecret` (with the indexes listed for `AccountMoveImport`) to `packages/prisma/schema.prisma` per `data-model.md` → `AccountMoveImport.id`, `AccountMoveImport.wayIn`, `AccountMoveImport.status`, `AccountMoveImport.initiatedByUserId`, `AccountMoveImport.targetUserId`, `AccountMoveImport.activeTargetUserId`, `AccountMoveImport.batchId`, `AccountMoveImport.sourceKind`, `AccountMoveImport.sourceDisplay`, `AccountMoveImport.sourceLinkEncrypted`, `AccountMoveImport.sourceBlobId`, `AccountMoveImport.sourceExpiresAt`, `AccountMoveImport.unlockedAppsEncrypted`, `AccountMoveImport.outboundPolicy`, `AccountMoveImport.sourceAccountRef`, `AccountMoveImport.bundleSummary`, `AccountMoveImport.preview`, `AccountMoveImport.confirmedAt`, `AccountMoveImport.confirmedOverwriteSlugs`, `AccountMoveImport.adminApprovedRole`, `AccountMoveImport.adminApprovedLocked`, `AccountMoveImport.adminApprovedByUserId`, `AccountMoveImport.assignedUsername`, `AccountMoveImport.report`, `AccountMoveImport.downloadFailureExcerpt`, `AccountMoveImport.lastCompletedStep`, `AccountMoveImport.runCount`, `AccountMoveImport.lastRunByUserId`, `AccountMoveImport.claimTokenHash`, `AccountMoveImport.requesterIpHash`, `AccountMoveImport.credentialIdWatermark`, `AccountMoveImport.reconnectedWithin14Days`, `AccountMoveImport.leaseUntil`, `AccountMoveImport.startedAt`, `AccountMoveImport.finishedAt`, `AccountMoveImport.createdAt`, `AccountMoveImport.updatedAt`, `AccountMoveImportBatch.id`, `AccountMoveImportBatch.createdByUserId`, `AccountMoveImportBatch.createdAt`, `AccountMoveImportBatch.confirmedAt`, `AccountMoveTransientSecret.importId`, `AccountMoveTransientSecret.kind`, `AccountMoveTransientSecret.ciphertext`, `AccountMoveTransientSecret.expiresAt`
- [X] T008 Add enums `AccountMoveEntityKind`, `AccountMoveAuditAction` and models `AccountMoveEntityMap`, `AccountMoveAuditLog`, `AccountMoveTrustedHost` to `packages/prisma/schema.prisma` per `data-model.md` → `AccountMoveEntityMap.targetUserId`, `AccountMoveEntityMap.sourceAccountRef`, `AccountMoveEntityMap.kind`, `AccountMoveEntityMap.sourceRef`, `AccountMoveEntityMap.localId`, `AccountMoveEntityMap.fingerprint`, `AccountMoveEntityMap.lastImportId`, `AccountMoveEntityMap.lastImportedAt`, `AccountMoveAuditLog.id`, `AccountMoveAuditLog.createdAt`, `AccountMoveAuditLog.action`, `AccountMoveAuditLog.actorUserId`, `AccountMoveAuditLog.subjectUserId`, `AccountMoveAuditLog.exportId`, `AccountMoveAuditLog.importId`, `AccountMoveAuditLog.ipHash`, `AccountMoveAuditLog.detail`, `AccountMoveTrustedHost.host`, `AccountMoveTrustedHost.createdByUserId`, `AccountMoveTrustedHost.createdAt`
- [X] T009 Create the migration `packages/prisma/migrations/<timestamp>_add_account_move_tables/migration.sql` with `yarn prisma migrate dev --create-only --name add_account_move_tables`, check that it touches no existing table, then run `yarn prisma generate` (depends on T006–T008)
- [X] T010 Create the flag-seed migration `packages/prisma/migrations/<timestamp>_seed_account_move_feature/migration.sql` per `data-model.md` → "Feature flag" (`Feature.slug`, `Feature.enabled`, `Feature.type`) following `agents/rules/data-prisma-feature-flags.md`

### Bundle codec (S2)

- [X] T011 [P] Implement `packages/features/account-move/lib/limits.ts` (bundle size limit from `ACCOUNT_MOVE_MAX_BUNDLE_MB`, entry cap, item caps from research R3) with `limits.test.ts`
- [X] T012 [P] Implement the Zod section schemas (`strip`, never `passthrough`) in `packages/features/account-move/bundle/schema/manifest.ts`, `profile.ts`, `schedules.ts`, `eventTypes.ts`, `apps.ts`, `bookings.ts`, `webhooks.ts` per `contracts/bundle-format.md`, reusing the existing Zod schemas named in `data-model.md` → "EventType, EventTypeTranslation" (import rules) and the profile validation in `data-model.md` → `User.name`, `User.bio`, `User.timeZone`, `User.locale`, `User.weekStart`, `User.timeFormat`, `User.brandColor`, `User.darkBrandColor`, `User.metadata.defaultConferencingApp`; one colocated test file per schema covering unknown-key stripping and the `ref` pattern
- [X] T013 [P] Implement `packages/features/account-move/bundle/fieldSets.ts` with the export allowlist, import allowlist and "never" list for every table in `data-model.md` → section 2 (User, Schedule, Availability, TravelSchedule, OutOfOfficeEntry, EventType, EventTypeTranslation, Credential, SelectedCalendar, DestinationCalendar, Booking, Attendee, BookingSeat, BookingReference, Webhook), and `fieldSets.test.ts` that fails when a Prisma model gains a field that is in neither list (FR-007); `hideBranding` stays in the "never" list **[SIGN-OFF hideBranding]**
- [X] T014 Implement `packages/features/account-move/bundle/BundleReader.ts` (streaming `fflate` unzip, actual inflated-byte counting, "reject the whole bundle" and "ignore and report" rules from `contracts/bundle-format.md`) with `BundleReader.test.ts` covering: not a ZIP, missing manifest, `formatVersion` ≠ 1, compressed and inflated size over the limit, 33 entries, `../x.json`, duplicate and encrypted entries, item over cap, unknown entry ignored, single invalid item skipped (depends on T003, T011, T012)
- [X] T015 Implement `packages/features/account-move/bundle/BundleWriter.ts` (streaming ZIP of the seven entries, manifest counts) with `BundleWriter.test.ts` asserting a writer → reader round trip (depends on T012)

### Crypto, sealing and blob store (S3)

- [X] T016 [P] Implement `packages/features/account-move/lib/accountMoveCrypto.ts` (AES-256-GCM, HKDF-SHA256 sub-keys from `CALENDSO_ENCRYPTION_KEY`, one `info` label per purpose, AAD binding; research R6) with `accountMoveCrypto.test.ts` (tamper, wrong AAD, wrong purpose)
- [X] T017 [P] Implement `packages/features/account-move/bundle/appSeal.ts` (move-key generation, HKDF key, AAD `1|<exportId>|<ref>|<type>`, seal / unseal per `contracts/bundle-format.md` → `apps.json`) with `appSeal.test.ts` (wrong key, edited envelope, swapped `ref` all fail authentication)
- [X] T018 [P] Implement `packages/features/account-move/lib/credentialKeyCodec.ts` (registry of connection types whose `Credential.key` is wrapped with the instance key; unwrap on export, re-wrap on import; research R5) with `credentialKeyCodec.test.ts`
- [X] T019 Implement `packages/features/account-move/repositories/PrismaAccountMoveBlobRepository.ts` (create, append chunk, seal, read chunks in order, delete, find expired / unsealed) per `data-model.md` → `AccountMoveBlob.sealed`, `AccountMoveBlob.expiresAt`, `AccountMoveBlobChunk.data`, with `PrismaAccountMoveBlobRepository.test.ts` (depends on T009)
- [X] T020 Implement `packages/features/account-move/services/BundleStore.ts` (write stream → 1 MiB encrypted chunks, read stream, refuses unsealed blobs, enforces the size limit while writing) with `BundleStore.test.ts` (depends on T016, T019)
- [X] T021 [P] Implement `packages/features/account-move/repositories/PrismaAccountMoveAuditRepository.ts` (append, count recent by actor + action) per `data-model.md` → `AccountMoveAuditLog.action`, `AccountMoveAuditLog.detail`, with `PrismaAccountMoveAuditRepository.test.ts` (depends on T009)
- [X] T022 Add DI modules and tokens for the blob repository, `BundleStore` and the audit repository in `packages/features/account-move/di/BundleStore.module.ts`, `packages/features/account-move/di/AuditRepository.module.ts` and `packages/features/account-move/di/tokens.ts` following `agents/rules/patterns-dependency-injection.md` (depends on T020, T021)

### Shared access guards (S6)

- [X] T023 Create `packages/trpc/server/routers/viewer/accountMove/procedures.ts` with `accountMovePublicProcedure`, `accountMoveProcedure`, `accountMoveAdminProcedure` per `contracts/trpc-api.md` → "Procedure bases" and the error mapping table, with `procedures.test.ts` (flag off → `NOT_FOUND`, impersonated → `FORBIDDEN`, non-admin on admin base refused)
- [X] T024 Create the empty router `packages/trpc/server/routers/viewer/accountMove/_router.tsx`, register it in `packages/trpc/server/routers/viewer/_router.tsx`, add `"accountMove"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`, and add `apps/web/pages/api/trpc/accountMove/[trpc].ts` (depends on T023)
- [X] T025 [P] Create `apps/web/app/api/account-move/_lib/routeGuards.ts` (flag off → standard 404 before any other processing; session required; impersonated session → 403; per `contracts/http-routes.md` → "Rules common to all routes") with `routeGuards.test.ts`

**Checkpoint**: Foundation ready — tables exist, a bundle can be written, read and stored, and every entry point has a flag / impersonation guard to build on

---

## Phase 3: User Story 1 - Export my account as a move bundle (Priority: P1) 🎯 MVP

**Goal**: A signed-in user re-authenticates, gets a bundle built in the background, and receives a bundle link and a move key; the link works without sign-in for 7 days.

**Independent Test**: quickstart.md → Scenario 1. Create an export for an account with event types, schedules, apps and bookings; download it; check that the contents match the account, contain nothing belonging to anyone else, and that app secrets are unreadable without the move key.

### Export service and task (S5)

- [X] T026 [P] [US1] Implement `packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts` (replace-in-one-transaction, find by owner, find by token hash, claim with lease, mark ready / failed, record download, delete, find expired) per `data-model.md` → `AccountMoveExport.userId`, `AccountMoveExport.linkTokenHash`, `AccountMoveExport.blobId`, `AccountMoveExport.downloadCount`, `AccountMoveExport.lastDownloadedAt`, `AccountMoveExport.leaseUntil`, `AccountMoveExport.expiresAt`, with `PrismaAccountMoveExportRepository.test.ts`
- [X] T027 [P] [US1] Implement the profile, schedules and event-types reads in `packages/features/account-move/repositories/PrismaAccountExportReadRepository.ts` (`select` only from `fieldSets.ts`, every query filtered by the exporter's id) per `data-model.md` → "User → profile.json", "Schedule, Availability, TravelSchedule, OutOfOfficeEntry" and "EventType, EventTypeTranslation" (Exported), including the event-type ownership filter stated there
- [X] T028 [US1] Add the apps, bookings (keyset pages of 500) and webhooks reads to `packages/features/account-move/repositories/PrismaAccountExportReadRepository.ts` per `data-model.md` → "Credential, SelectedCalendar, DestinationCalendar", "Booking, Attendee, BookingSeat, BookingReference" and "Webhook" (Exported), citing `Credential.key` as the only place the key is read and `Webhook.secret` as never selected; write `PrismaAccountExportReadRepository.test.ts` asserting each query's `where` and `select` **[SIGN-OFF D7]** (depends on T027)
- [X] T029 [P] [US1] Implement `packages/features/account-move/services/ReauthenticationService.ts` (password + TOTP when enabled; emailed one-time code for accounts without a password; 5 failures per 15 minutes counted in the audit log; research R7) with `ReauthenticationService.test.ts`
- [X] T030 [P] [US1] Add the "export ready" email: `packages/emails/src/templates/AccountMoveExportReadyEmail.tsx`, `packages/emails/templates/account-move-export-ready-email.ts`, and `sendAccountMoveExportReadyEmail` in `packages/emails/account-move-email-service.ts`; the email contains neither the bundle link nor the move key (FR-004); add its strings to `packages/i18n/locales/en/common.json`
- [X] T031 [US1] Implement `packages/features/account-move/services/ExportService.ts` (create: re-auth, replace previous export, generate 32-byte link token and move key, store hash + encrypted copies, audit `EXPORT_CREATED`, enqueue `accountMoveExport` with the export id only; reveal; delete; lookup by token with uniform not-found; owner lookup) with `ExportService.test.ts` (depends on T026, T029)
- [X] T032 [US1] Implement `packages/features/account-move/services/ExportBuilderService.ts` (claim the row, read through the read repository, unwrap wrapped connections with `credentialKeyCodec`, seal each connection with `appSeal`, stream through `BundleWriter` into `BundleStore`, mark `READY`, send the email, log per-step timings under `[account-move]`) with `ExportBuilderService.test.ts` asserting the move key and link never appear in the bundle, task payload or logs **[SIGN-OFF D2, D5]** (depends on T028, T030, T031)
- [X] T033 [US1] Add the `accountMoveExport` payload type (export id only) to `packages/features/tasker/tasker.ts`, the lazy handler to `packages/features/tasker/tasks/index.ts`, and `packages/features/tasker/tasks/accountMove/export.ts` (parse id → `ExportBuilderService` from the DI container; `maxAttempts` passed at create time, research R1) (depends on T032)
- [X] T034 [US1] Add DI modules and containers for the export repositories and services in `packages/features/account-move/di/ExportService.module.ts`, `ExportBuilderService.module.ts`, `ReauthenticationService.module.ts` and `packages/features/account-move/di/ExportService.container.ts` (depends on T031, T032)

### Export API and bundle link (S6)

- [X] T035 [P] [US1] Add `exportGet`, `exportRequestEmailCode` and `exportDelete` (`*.handler.ts` + `*.schema.ts`) under `packages/trpc/server/routers/viewer/accountMove/` and register them in `_router.tsx`, per `contracts/trpc-api.md` → "Export"; handler tests assert that `exportGet` returns no link and no key
- [X] T036 [US1] Add `exportCreate` and `exportReveal` (mutations, no-store, output never logged) under `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-api.md` → "Export", with handler tests for failed re-authentication (`UNAUTHORIZED`, then `TOO_MANY_REQUESTS`) (depends on T035)
- [X] T037 [P] [US1] Implement the public bundle-link route `apps/web/app/api/account-move/bundle/[token]/route.ts` per `contracts/http-routes.md` → "GET /api/account-move/bundle/[token]" (hash lookup, streamed body, headers, rate limit, counters, audit `BUNDLE_LINK_DOWNLOADED`), with `route.test.ts` asserting byte-identical 404 responses for wrong, malformed, expired, deleted, not-ready and flag-off cases and that the token is never logged
- [X] T038 [P] [US1] Implement the owner download route `apps/web/app/api/account-move/export/download/route.ts` per `contracts/http-routes.md` → "GET /api/account-move/export/download" (no id parameter, audit `EXPORT_DOWNLOADED_BY_OWNER`, link counters untouched), with `route.test.ts`

### Move account page (S7)

- [X] T039 [P] [US1] Add the tRPC hooks `apps/web/modules/account-move/hooks/useAccountMoveExport.ts` (get with polling while `PENDING`, create, reveal, delete, request email code)
- [X] T040 [P] [US1] Add `apps/web/modules/account-move/components/ReauthDialog.tsx` (password, TOTP, or emailed code) with `ReauthDialog.test.tsx`
- [X] T041 [US1] Add the view `apps/web/modules/account-move/views/move-account-view.tsx` (status, size, expiry, download count and last use, *Create export*, *Download bundle*, *Copy bundle link*, move key, *Delete export*; FR-012) with `move-account-view.test.tsx` (depends on T039, T040)
- [X] T042 [US1] Add the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` (session, flag → `notFound()`, impersonation refusal checked in the page, not the layout) and the *Move account* nav item, hidden when the flag is off, in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T041)
- [X] T043 [US1] Add every *Move account* string (labels, statuses, errors) to `packages/i18n/locales/en/common.json` and use `t()` for all of them in the files from T040–T042

### Tests for User Story 1

- [X] T044 [US1] Add `packages/features/account-move/services/ExportBuilderService.integration-test.ts`: export an account that also co-hosts a team event and attends another user's booking; assert the bundle holds only the exporter's own profile, personally owned event types, availability, apps, webhooks and hosted bookings (US1 AS5, SC-006), that `profile.json` has none of the "never" fields, and that `apps.json` secrets are unreadable without the move key (US1 AS7)
- [X] T045 [US1] Add `packages/features/account-move/services/ExportService.integration-test.ts`: a second export invalidates the first link and key at once; delete and expiry give the uniform not-found result; impersonated session is refused (US1 AS3, AS4, AS6)

**Checkpoint**: User Story 1 is functional on its own — a person can take a portable copy of their account (slices S1–S7)

---

## Phase 4: User Story 2 - Import a bundle into my account (Priority: P1)

**Goal**: A signed-in user uploads a bundle or pastes its link, optionally gives the move key, reviews a preview, confirms, and gets a report; the import is repeatable and never touches another account.

**Independent Test**: quickstart.md → Scenario 2. Export from instance A, import into an existing account on instance B, compare the accounts, open an attendee link issued by A against B, re-run and check for no duplicates.

### Outbound gate (S4)

- [X] T046 [P] [US2] Implement `packages/features/account-move/lib/outbound/addressPolicy.ts` (classify addresses with `ipaddr.js` after unwrapping IPv4-mapped IPv6; always-refused list; `AUTHENTICATED` / `ANONYMOUS` × self-hosted / hosted matrix; exact `host[:port]` trusted-host match) per `contracts/outbound-gate.md` → Guarantees 2–4, with `addressPolicy.test.ts`
- [X] T047 [P] [US2] Implement `packages/features/account-move/lib/outbound/classifyBody.ts` per `contracts/outbound-gate.md` → "Body classification", with `classifyBody.test.ts`
- [X] T048 [US2] Implement `packages/features/account-move/lib/outbound/OutboundGate.ts` on `node:http` / `node:https` (single resolve + pinned `lookup`, manual redirects with per-hop checks, secret-header scoping, one 60-second deadline, byte cap, `Accept-Encoding: identity`, no proxy env, typed `OutboundResult`) per `contracts/outbound-gate.md` → Interface and Guarantees 1–9, with `OutboundGate.test.ts` covering every item under "Required tests" **[SIGN-OFF D6]** (depends on T046, T047)
- [X] T049 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveTrustedHostRepository.ts` (list, exists, add, remove) per `data-model.md` → `AccountMoveTrustedHost.host`, with its test, and a DI module `packages/features/account-move/di/OutboundGate.module.ts` binding the gate to it
- [X] T050 [US2] Add `packages/features/account-move/lib/outbound/onlyNetworkClient.test.ts` asserting that no file under `packages/features/account-move` or `apps/web/app/api/account-move` other than `OutboundGate.ts` imports `node:http`, `node:https`, `node:net` or calls `fetch` (`contracts/outbound-gate.md`, first paragraph)

### Import core (S8)

- [X] T051 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts` (create, get, state transitions from the state machine in `data-model.md` → "AccountMoveImport", claim with lease, activate / release the per-account lock, store preview / report / summary, transient-secret put / take / delete) per `data-model.md` → `AccountMoveImport.status`, `AccountMoveImport.activeTargetUserId`, `AccountMoveImport.sourceDisplay`, `AccountMoveImport.sourceLinkEncrypted`, `AccountMoveImport.sourceBlobId`, `AccountMoveImport.sourceExpiresAt`, `AccountMoveImport.unlockedAppsEncrypted`, `AccountMoveImport.outboundPolicy`, `AccountMoveImport.confirmedOverwriteSlugs`, `AccountMoveImport.lastCompletedStep`, `AccountMoveImport.leaseUntil`, `AccountMoveTransientSecret.ciphertext`, `AccountMoveTransientSecret.expiresAt`, with `PrismaAccountMoveImportRepository.test.ts`
- [X] T052 [P] [US2] Implement `packages/features/account-move/repositories/PrismaAccountMoveEntityMapRepository.ts` (load map for target + source account + kind, upsert entries inside a transaction) per `data-model.md` → `AccountMoveEntityMap.targetUserId`, `AccountMoveEntityMap.sourceAccountRef`, `AccountMoveEntityMap.kind`, `AccountMoveEntityMap.sourceRef`, `AccountMoveEntityMap.localId`, `AccountMoveEntityMap.fingerprint`, with its test
- [X] T053 [P] [US2] Implement `packages/features/account-move/lib/fingerprint.ts` (canonical SHA-256 of imported fields and the "apply / keep local" decision from research R11) with `fingerprint.test.ts` (unchanged local → apply; changed local + older or missing bundle timestamp → keep; changed local + newer bundle timestamp → apply) **[SIGN-OFF D9]**
- [X] T054 [P] [US2] Implement `packages/features/account-move/services/ImportAccessService.ts` (`getForViewer`: initiator, target or instance admin; otherwise the same answer as a missing id; `canRerun`, `rerunNeedsSource`) with `ImportAccessService.test.ts`
- [X] T055 [P] [US2] Implement `packages/features/account-move/services/ImportTargetResolver.ts` (way in → target account, FR-013; `SETTINGS` and `CALCOM` resolve to the initiator) with its test
- [X] T056 [P] [US2] Implement `packages/features/account-move/services/sources/UploadSource.ts`, `LinkSource.ts` (fetch through the gate with the import's stored policy into the blob store; redact the link for `AccountMoveImport.sourceDisplay`; record failure outcome, classification and the 1 KiB excerpt in `AccountMoveImport.downloadFailureExcerpt`) and `BundleSourceFactory.ts`, with tests (link secret never logged; redaction)
- [X] T057 [US2] Implement `packages/features/account-move/services/ImportService.ts` (create from upload or link with policy fixed at creation, set move key as transient secret, confirm with stale-preview rejection and `confirmedOverwriteSlugs` taken from the stored preview, queue with the per-account lock → conflict, re-run, cancel, audit entries) with `ImportService.test.ts` (depends on T051, T054, T055, T056)
- [X] T058 [P] [US2] Define the step contract in `packages/features/account-move/services/steps/ImportStep.ts` (`plan(bundle, ctx)` read-only → preview part; `apply(tx, bundle, ctx)` → report part; `ctx` carries the target user id from the import row and the ref maps — no other account identifier) and create `packages/features/account-move/repositories/PrismaAccountImportWriteRepository.ts` with its constructor and the rule that every method takes `targetUserId` and includes it in every `where`
- [X] T059 [US2] Implement `packages/features/account-move/services/steps/ProfileStep.ts` and its write-repository methods: applies only the "Exported and applied by the PROFILE step" fields of `data-model.md` → "User → profile.json", with `User.email` never changed and `User.username` following FR-022 through a free-and-allowed check, and never reads `adminImportHints`; `ProfileStep.test.ts` covers quickstart security scenario S1 (depends on T058)
- [X] T060 [US2] Implement `packages/features/account-move/services/steps/SchedulesStep.ts` and its write-repository methods per `data-model.md` → "Schedule, Availability, TravelSchedule, OutOfOfficeEntry" (Import): `Availability.userId` and `Availability.eventTypeId` unset, `OutOfOfficeEntry.toUserId`, `OutOfOfficeEntry.uuid`, `User.defaultScheduleId` as stated there; matching per research R11; `SchedulesStep.test.ts` covers re-run without duplicates (depends on T052, T053, T058)
- [X] T061 [US2] Implement `packages/features/account-move/services/ImportPrepareService.ts` (claim, fetch or open the source, `BundleReader`, store `AccountMoveImport.bundleSummary` and `AccountMoveImport.sourceAccountRef`, unlock apps with the move key and re-seal into `AccountMoveImport.unlockedAppsEncrypted`, delete the transient secret in `finally`, call each registered step's `plan()`, store the Preview shape from `contracts/trpc-api.md` → "Preview", move to `AWAITING_CONFIRMATION` or `REJECTED`) with `ImportPrepareService.test.ts` (depends on T057, T058)

### Event types, apps and webhooks steps (S9)

- [X] T062 [P] [US2] Implement `packages/features/account-move/services/steps/EventTypesStep.ts` and its write-repository methods per `data-model.md` → "EventType, EventTypeTranslation" (Import): `EventType.userId`, `EventType.users`, `EventType.slug` as match key, `EventType.locations` and `EventType.metadata` credential references re-pointed or removed, `EventTypeTranslation.createdBy`, overwrites limited to `AccountMoveImport.confirmedOverwriteSlugs`; `plan()` lists every existing event type that will be overwritten; `EventTypesStep.test.ts` covers security scenario S4 and a slug that became a conflict after the preview **[SIGN-OFF D8]**
- [X] T063 [P] [US2] Implement `packages/features/account-move/services/steps/AppsStep.ts` and its write-repository methods per `data-model.md` → "Credential, SelectedCalendar, DestinationCalendar" (Import) and research R5: only `Credential.type`, `Credential.appId`, `Credential.key` taken; app exists, is enabled and type matches metadata; URL-bearing connection types checked; payment / paid apps and global apps listed as "reconnect"; created with `buildCredentialCreateData`; `SelectedCalendar` upsert with the null-`eventTypeId` check in code; `DestinationCalendar.userId` upsert; no calendar API call; `AppsStep.test.ts` covers no key, wrong key, unavailable app, re-run updates instead of duplicating, and security scenario S15 **[SIGN-OFF D10]**
- [X] T064 [P] [US2] Implement `packages/features/account-move/services/steps/WebhooksStep.ts` and its write-repository methods per `data-model.md` → "Webhook" (Import): `Webhook.id`, `Webhook.active`, `Webhook.secret`, `Webhook.platform`, `Webhook.appId`, `Webhook.subscriberUrl`, `Webhook.eventTriggers` as stated there, plus the gate's always-refused list; `updateTriggerForExistingBookings` is not called; `WebhooksStep.test.ts` covers security scenario S11 and re-run matching

### Bookings and images steps, runner (S10)

- [X] T065 [US2] Implement `packages/features/account-move/services/steps/BookingsStep.ts` and its write-repository methods per `data-model.md` → "Booking, Attendee, BookingSeat, BookingReference" (Import) and research R10: `Booking.uid`, `BookingSeat.referenceUid`, `Booking.recurringEventId`, `Booking.fromReschedule` ownership rules; `Booking.userId`, `Booking.userPrimaryEmail`, `Booking.eventTypeId`, `Booking.status`, `Booking.metadata.videoCallUrl` as stated there; `Booking.idempotencyKey` computed locally with a pre-insert collision check; references re-linked to imported connections, global-app references dropped with a warning; pages of 500 with `Map`s keyed by uid; skipped bookings reported as `not_importable` with a count only; `BookingsStep.test.ts` covers security scenarios S2, S3, S14 and the unique-constraint race **[SIGN-OFF D4, D11]** (depends on T062, T063)
- [X] T066 [P] [US2] Implement `packages/features/account-move/services/steps/ImagesStep.ts` per research R12 and `data-model.md` → "Avatar" (fetch through the gate with the import's stored policy and a 5 MB cap before opening the transaction, PNG / JPEG by magic bytes only, `resizeBase64Image`, `uploadAvatar`, source URL never written to the user row) with `ImagesStep.test.ts` covering security scenario S10
- [X] T067 [P] [US2] Implement `packages/features/account-move/services/ConfirmationGateService.ts` (does the target satisfy the instance's email-confirmation rule; `releaseImportsAwaitingConfirmation(userId)`; research R8) with its test
- [X] T068 [US2] Implement `packages/features/account-move/services/ImportRunnerService.ts` (claim with lease, re-check the confirmation gate, run exactly one step in order `PROFILE → SCHEDULES → EVENT_TYPES → APPS → BOOKINGS → IMAGES → WEBHOOKS` in one transaction with its entity-map writes and `AccountMoveImport.lastCompletedStep`, update the Report shape from `contracts/trpc-api.md` → "Report" with `durationMs`, enqueue the next task, release the lock and write `AccountMoveImport.credentialIdWatermark` on completion, resume after `lastCompletedStep` for failed imports) with `ImportRunnerService.test.ts` (step failure leaves the step unapplied; resume; double claim) (depends on T059–T067)
- [X] T069 [US2] Add the `accountMoveImport` payload type (import id only) to `packages/features/tasker/tasker.ts`, the lazy handler to `packages/features/tasker/tasks/index.ts`, and `packages/features/tasker/tasks/accountMove/import.ts` dispatching to `ImportPrepareService` or `ImportRunnerService` by status (depends on T061, T068)
- [X] T070 [US2] Add DI modules and the container for the import repositories, sources, steps and services in `packages/features/account-move/di/ImportService.module.ts`, `ImportPrepareService.module.ts`, `ImportRunnerService.module.ts`, `ImportSteps.module.ts` and `packages/features/account-move/di/ImportService.container.ts` (depends on T068)

### Import API, upload route and cleanup (S11)

- [X] T071 [P] [US2] Add `importFromLink`, `importSetMoveKey`, `importGet` and `importCancel` (`*.handler.ts` + `*.schema.ts`) under `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-api.md` → "Import — signed-in user", every `importId` loaded through `ImportAccessService.getForViewer`; handler tests cover another user's import id → `NOT_FOUND` and outstanding email confirmation → `FORBIDDEN`
- [X] T072 [US2] Add `importConfirm` and `importRerun` under `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-api.md` (stale `previewComputedAt` rejected, `CONFLICT` when another import is active, `PRECONDITION_FAILED` when the source is gone, admin re-run of someone else's import audited with the admin's id) with handler tests (depends on T071)
- [X] T073 [P] [US2] Implement the upload route `apps/web/app/api/account-move/import/upload/route.ts` per `contracts/http-routes.md` → "POST /api/account-move/import/upload" for the signed-in `SETTINGS` case (exact content type, `Content-Length`, `X-Account-Move`, `Origin`, streamed byte counting, abort and delete at the limit, 201 / 400 / 409 / 413 / 415 / 429), with `route.test.ts`
- [X] T074 [P] [US2] Implement `packages/features/account-move/services/AccountMoveCleanupService.ts` per `contracts/http-routes.md` → "account-move-cleanup" → Behaviour (expired exports and blobs, import sources past `AccountMoveImport.sourceExpiresAt` → `EXPIRED`, expired transient secrets, orphaned or unsealed blobs older than 1 hour, expired leases) with `AccountMoveCleanupService.test.ts`
- [X] T075 [US2] Add the `accountMoveCleanup` task (`packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/index.ts`, `packages/features/tasker/tasks/accountMove/cleanup.ts`), the route `apps/web/app/api/cron/account-move-cleanup/route.ts` (refuses when the configured secret is empty) with `route.test.ts`, and the hourly entry in `apps/web/vercel.json` (depends on T074)

### Import and report pages (S12)

- [X] T076 [P] [US2] Add the tRPC hooks `apps/web/modules/account-move/hooks/useAccountMoveImport.ts` (from link, upload via the route with the required headers, set move key, get with polling, confirm, re-run, cancel)
- [X] T077 [P] [US2] Add `apps/web/modules/account-move/components/BundleSourceInput.tsx` (upload or paste link) and `MoveKeyField.tsx` with component tests
- [X] T078 [P] [US2] Add `apps/web/modules/account-move/components/ImportPreview.tsx` (created / updated / skipped per section, every event type that will be overwritten, username and email differences, apps to reconnect; FR-017) with `ImportPreview.test.tsx`
- [X] T079 [P] [US2] Add `apps/web/modules/account-move/components/ImportReport.tsx` (per-step counts and translated warning codes, download failure status and classification message, apps to reconnect, *Re-run*; never renders a response body) with `ImportReport.test.tsx`
- [X] T080 [US2] Add the views `apps/web/modules/account-move/views/import-view.tsx` and `import-report-view.tsx` (depends on T076–T079)
- [X] T081 [US2] Add the pages `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` and `import/[importId]/page.tsx` (session, flag, impersonation checked in `page.tsx`) and the *Import* nav item, hidden when the flag is off, in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T080)
- [X] T082 [US2] Add every import, preview, report and warning-code string to `packages/i18n/locales/en/common.json` and use `t()` for all of them in the files from T077–T081

### Tests for User Story 2

- [X] T083 [US2] Add `packages/features/account-move/services/ImportRunnerService.integration-test.ts`: export → import round trip into an existing account matches the source; booking uids are preserved (US2 AS3); second run and a newer bundle create no duplicates (AS9, AS10, SC-005); a booking cancelled locally stays cancelled on re-run (AS11); a bundle with removed items or files deletes nothing (AS12)
- [X] T084 [US2] Add `packages/features/account-move/services/ImportSideEffects.integration-test.ts` asserting that a full import makes no email, SMS, webhook, tasker (other than its own next step), calendar, meeting or payment call (US2 AS4, FR-032, SC-008)
- [X] T085 [US2] Add `packages/features/account-move/services/ImportConcurrency.integration-test.ts`: two imports for the same account — the second is refused until the first finishes (security scenario S12, FR-019); another user's booking uid in the bundle is untouched and nothing about it is disclosed (US2 AS8)

**Checkpoint**: User Stories 1 and 2 together are the minimum useful product (slices S1–S12, due 2027-01-25)

---

## Phase 5: User Story 3 - Sign up by import (Priority: P2)

**Goal**: A person without an account signs up from a bundle; every normal sign-up safeguard still applies, and the rest of the bundle is imported once the account satisfies the instance's confirmation rule.

**Independent Test**: quickstart.md → Scenario 3, with the `email-verification` flag on and off, plus an existing email and closed sign-up.

### Sign-up guard extraction (S13)

- [X] T086 [US3] Extract the route-level guards of `apps/web/app/api/auth/signup/route.ts` into `apps/web/app/api/auth/signup/runSignupGuards.ts` and make `route.ts` call it, with no behaviour change; add `runSignupGuards.test.ts` as the parity test alongside the existing route tests (research R8)

### Sign up by import (S14)

- [X] T087 [P] [US3] Add the anonymous abuse caps to `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts` and `packages/features/account-move/services/ImportService.ts` (count pending anonymous bundles per `AccountMoveImport.requesterIpHash` per hour, total pending anonymous bytes, create with `wayIn: SIGNUP`, `outboundPolicy: ANONYMOUS`, 24-hour `AccountMoveImport.sourceExpiresAt`, store `AccountMoveImport.claimTokenHash`, constant-time claim check), with tests
- [X] T088 [P] [US3] Extend `packages/features/account-move/services/ImportTargetResolver.ts` with the sign-up binding (bind `AccountMoveImport.targetUserId` only to a user created in this request, clear the claim token hash, extend the source expiry to 30 days, store `AccountMoveImport.assignedUsername`) with tests
- [X] T089 [US3] Implement `apps/web/app/api/account-move/signup/upload/route.ts` per `contracts/http-routes.md` → "POST /api/account-move/signup/upload" (`runSignupGuards` first, extra caps, 201 with `importId` and one-time `claimToken`) with `route.test.ts` (depends on T086, T087)
- [X] T090 [US3] Add the public procedures `signupAvailable`, `signupFromLink` and `signupGet` under `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-api.md` → "Sign-up by import — public" (same guards and caps as the upload route; `signupGet` returns only schema-validated profile fields and never an excerpt), with handler tests (depends on T087)
- [X] T091 [US3] Implement `apps/web/app/api/account-move/signup/route.ts` per `contracts/http-routes.md` → "POST /api/account-move/signup" (guards again; existing-email pre-check answering exactly as normal sign-up; same sign-up handler with the bundle's email; no invite token; bind; `AWAITING_EMAIL_CONFIRMATION` or `QUEUED`; never sets `emailVerified`, `role` or `locked` from the bundle) with `route.test.ts` covering US3 AS4–AS6 and the "user row not created in this request → fail closed" case **[SIGN-OFF D1, invite tokens]** (depends on T086, T088)
- [X] T092 [P] [US3] Call `releaseImportsAwaitingConfirmation(user.id)` after `emailVerified` is set on the primary-email branch of `apps/web/lib/pages/auth/verify-email.ts` and redirect to `/bookings` when an import was released; extend its tests
- [X] T093 [P] [US3] Call `releaseImportsAwaitingConfirmation(user.id)` after the password is set in `apps/web/app/api/auth/reset-password/route.ts`; extend its tests
- [X] T094 [US3] Make the runner set `completedOnboarding` only when a `SIGNUP` import starts, in `packages/features/account-move/services/ImportRunnerService.ts` (research R8), and add the 24-hour unclaimed sign-up cleanup to `packages/features/account-move/services/AccountMoveCleanupService.ts` (FR-042); extend both test files
- [X] T095 [P] [US3] Add the view `apps/web/modules/account-move/views/signup-import-view.tsx` and hooks `apps/web/modules/account-move/hooks/useAccountMoveSignup.ts` (upload or link, status polling with the claim token, pre-filled profile, username choice when the bundle's is taken, password) with `signup-import-view.test.tsx`
- [X] T096 [US3] Add the page `apps/web/app/(use-page-wrapper)/signup/import/page.tsx` (`notFound()` unless the flag is on and sign-up is open) and the *"Moving from another Cal.diy or Cal.com? Bring your account."* link in `apps/web/modules/signup-view.tsx`, shown only when `signupAvailable` is true; add the strings to `packages/i18n/locales/en/common.json` (depends on T090, T095)

### Tests for User Story 3

- [X] T097 [US3] Add `packages/features/account-move/services/SignupImport.integration-test.ts`: with confirmation required the import waits and starts only after confirmation, and a missed release hook cannot start it early (US3 AS2); without it the import starts at once (AS3); an anonymous link to a private address is refused unless the exact host is trusted (AS7, security scenario S7)

**Checkpoint**: A new person can join the instance directly from a bundle

---

## Phase 6: User Story 4 - Admin onboards several accounts from bundles (Priority: P2)

**Goal**: An instance admin submits up to 50 bundles, reviews a preview that highlights admin-role and locked requests, confirms, and each person gets a "Set your password" email.

**Independent Test**: quickstart.md → Scenario 4 (three bundles: one asking for admin role, one locked, one with an existing email).

### Admin import (S15)

- [X] T098 [P] [US4] Implement `packages/features/account-move/services/UsernamePolicyService.ts` (slugify → reserved → premium → user lookup; suggested free variant; research R9) with `UsernamePolicyService.test.ts`
- [X] T099 [P] [US4] Add the "Set your password" email: `packages/emails/src/templates/AccountMoveSetPasswordEmail.tsx`, `packages/emails/templates/account-move-set-password-email.ts`, and `sendAccountMoveSetPasswordEmail` in `packages/emails/account-move-email-service.ts`, linking to the existing `/auth/forgot-password/[id]` page; add its strings to `packages/i18n/locales/en/common.json`
- [X] T100 [P] [US4] Add batch methods to `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts` (create batch, count imports in batch, list batch imports, record approvals) per `data-model.md` → `AccountMoveImportBatch.createdByUserId`, `AccountMoveImportBatch.confirmedAt`, `AccountMoveImport.batchId`, `AccountMoveImport.adminApprovedRole`, `AccountMoveImport.adminApprovedLocked`, `AccountMoveImport.adminApprovedByUserId`, with tests
- [X] T101 [US4] Implement `packages/features/account-move/services/AdminBatchService.ts` (create batch, add link with the 50-bundle cap, batch preview reading `adminImportHints` from `AccountMoveImport.bundleSummary`, confirm: skip existing emails, create the account per research R9, apply role / lock only when approved **and** asked for, audit `ADMIN_APPROVED_ROLE` / `ADMIN_APPROVED_LOCKED` / `ACCOUNT_CREATED_BY_IMPORT`, create the reset request with the 7-day expiry from `data-model.md` → "ResetPasswordRequest", send the email, queue the import; one bundle's failure does not stop the others) with `AdminBatchService.test.ts` covering US4 AS2, AS4, AS6 **[SIGN-OFF D3]** (depends on T098–T100)
- [X] T102 [US4] Extend `packages/features/account-move/services/ImportTargetResolver.ts` for `ADMIN` (target = the account created for that bundle) and add `packages/features/account-move/di/AdminBatchService.module.ts` and `AdminBatchService.container.ts` (depends on T101)
- [X] T103 [US4] Add `adminBatchCreate`, `adminBatchAddLink`, `adminBatchGet` and `adminBatchConfirm` on `accountMoveAdminProcedure` under `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-api.md` → "Admin", with handler tests (non-admin refused, US4 AS5) (depends on T101)
- [X] T104 [US4] Add `batchId` support to `apps/web/app/api/account-move/import/upload/route.ts` (admin only, batch must belong to the caller, `wayIn: ADMIN`) and extend `route.test.ts` (depends on T100)
- [X] T105 [P] [US4] Add the view `apps/web/modules/account-move/views/admin-import-view.tsx` and hooks `apps/web/modules/account-move/hooks/useAccountMoveAdminBatch.ts` (add several uploads or links with optional move keys; per bundle: email, username or assigned variant, "email already exists", highlighted and unchecked approval boxes for admin role and locked; confirm) with `admin-import-view.test.tsx`
- [X] T106 [US4] Add the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` (admin role checked in `page.tsx`, flag → `notFound()`) and its strings in `packages/i18n/locales/en/common.json` (depends on T103, T105)

### Tests for User Story 4

- [X] T107 [US4] Add `packages/features/account-move/services/AdminBatchService.integration-test.ts`: accounts created without approvals are regular and unlocked whatever the bundle says; a created account cannot sign in before setting a password (US4 AS3); a batch of 31 bundles completes (SC-007)

**Checkpoint**: Group moves work; slices S13–S15 are due 2027-02-08

---

## Phase 7: User Story 5 - Import from Cal.com (Priority: P3)

**Goal**: A signed-in user pastes a Cal.com API key (and optionally an address); their Cal.com account is converted into a bundle that follows the same preview, confirm and report steps.

**Independent Test**: quickstart.md → Scenario 5, using instance A's own API v2 as the source; search the database and logs for the key afterwards.

### Cal.com source (S16)

- [X] T108 [US5] Implement `packages/features/account-move/services/sources/CalcomSource.ts` (reads `/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings` paginated through the gate with `purpose: "calcom"`, `secretHeaders` and `redirects: "same-origin-only"`; `cal-api-version` values and field mappings taken from `docs/api-reference/v2/openapi.json`; converts to the section schemas with `generator: "cal.com-converter"` and an empty `apps` array; host-only bookings; collects app names for "reconnect") with `CalcomSource.test.ts` (invalid key, unreachable address, cross-origin redirect drops nothing because it is refused) (research R13)
- [X] T109 [US5] Register the Cal.com source in `packages/features/account-move/services/sources/BundleSourceFactory.ts`, add create-from-Cal.com (API key → `CALCOM_API_KEY` transient secret, `sourceDisplay` = host) and the "re-run needs the key again" rule to `packages/features/account-move/services/ImportService.ts`, and make `packages/features/account-move/services/ImportPrepareService.ts` read the key, delete it in `finally`, and delete the converted bundle when the import finishes; extend the three test files, asserting the key is in no task payload, import row, report or log line (FR-048) (depends on T108)
- [X] T110 [US5] Add `importFromCalcom` (input excluded from logging) under `packages/trpc/server/routers/viewer/accountMove/` and the required `apiKey` on `importRerun` for Cal.com imports, per `contracts/trpc-api.md`, with handler tests (depends on T109)
- [X] T111 [US5] Add the *From Cal.com* tab (API key, optional address) to `apps/web/modules/account-move/views/import-view.tsx`, the key prompt on re-run to `apps/web/modules/account-move/views/import-report-view.tsx`, the hook in `apps/web/modules/account-move/hooks/useAccountMoveImport.ts`, and the strings in `packages/i18n/locales/en/common.json` (depends on T110)

### Tests for User Story 5

- [X] T112 [US5] Add `packages/features/account-move/services/sources/CalcomSource.integration-test.ts`: a Cal.com import produces the same preview and report shapes as a bundle import, connects no app and lists the apps to reconnect (US5 AS1, AS2); after a finished and a failed import no row contains the key (AS3)

**Checkpoint**: Cal.com is an additional source for the same pipeline (slice S16, due 2027-02-15)

---

## Phase 8: User Story 6 - Review and re-run imports (Priority: P3)

**Goal**: A user can return to the imports they started; an instance admin has a list of every import with redacted sources, the failure excerpt, re-run, trusted hosts and the product measures.

**Independent Test**: quickstart.md → Scenario 6. Run an import that fails on a download, read the report as the user and as an admin, and try to open it as a different user.

### Admin account moves (S17)

- [X] T113 [P] [US6] Add list queries to `packages/features/account-move/repositories/PrismaAccountMoveImportRepository.ts` (cursor-paginated: imports started by or targeting a user; all imports filtered by status and way in, selecting `AccountMoveImport.sourceDisplay` and never `AccountMoveImport.sourceLinkEncrypted`) with tests
- [X] T114 [P] [US6] Implement `packages/features/account-move/services/AccountMoveMetricsService.ts` (exports created and downloaded, imports by way in, median import time, share re-run, share reconnecting within 14 days; research R15) with `AccountMoveMetricsService.test.ts`, and add the `AccountMoveImport.reconnectedWithin14Days` computation from `AccountMoveImport.credentialIdWatermark` to `packages/features/account-move/services/AccountMoveCleanupService.ts`
- [X] T115 [US6] Add `importList` (own imports) and the admin procedures `adminList`, `adminGet` (the only output containing `downloadFailureExcerpt`) and `adminMetrics` under `packages/trpc/server/routers/viewer/accountMove/` per `contracts/trpc-api.md`, with handler tests asserting that no non-admin output type contains the excerpt and that sources are redacted (US6 AS2, AS3) (depends on T113, T114)
- [X] T116 [P] [US6] Add `adminTrustedHostsList`, `adminTrustedHostAdd` and `adminTrustedHostRemove` under `packages/trpc/server/routers/viewer/accountMove/` (bare `host[:port]` validation per `data-model.md` → `AccountMoveTrustedHost.host`, always-refused IP literals rejected, audit `TRUSTED_HOST_ADDED` / `TRUSTED_HOST_REMOVED`) with handler tests
- [X] T117 [P] [US6] Add the "your imports" list to `apps/web/modules/account-move/views/import-view.tsx` and the "provide the bundle again" state (source expired, US6 AS5) to `apps/web/modules/account-move/views/import-report-view.tsx`
- [X] T118 [P] [US6] Add the view `apps/web/modules/account-move/views/admin-account-moves-view.tsx` and hooks `apps/web/modules/account-move/hooks/useAccountMoveAdmin.ts` (list with way in, redacted source, target, initiator, status, run count, re-run; trusted hosts; measures) with `admin-account-moves-view.test.tsx`
- [X] T119 [P] [US6] Add the admin report view `apps/web/modules/account-move/views/admin-import-report-view.tsx` reusing `ImportReport.tsx` and rendering the excerpt as the text content of a `<pre>` (never `dangerouslySetInnerHTML`, never a link), with a test that markup in the excerpt is shown escaped
- [X] T120 [US6] Add the pages `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` and `account-moves/[importId]/page.tsx` (admin role checked in `page.tsx`, flag → `notFound()`), the *Account moves* admin nav item in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, and the strings in `packages/i18n/locales/en/common.json` (depends on T115, T116, T118, T119)

### Tests for User Story 6

- [X] T121 [US6] Add `packages/trpc/server/routers/viewer/accountMove/access.integration-test.ts`: a non-admin calling any `admin*` procedure is refused; user X calling `importGet` / `importRerun` with user Y's import id gets not found (security scenario S13, US6 AS4); a failed download shows status and classification to the user and the excerpt only to the admin (US6 AS1, AS2)

**Checkpoint**: All six user stories are functional (slice S17)

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end proof, the remaining security scenarios, documentation, final gates (slice S18, before the beta on 2027-02-22)

- [X] T122 [P] Add the Playwright happy path `apps/web/playwright/account-move.e2e.ts` (create export → copy link and move key → import into a second account → report shows seven steps → booking uid opens); runs with the `ready-for-e2e` label
- [X] T123 [P] Add `packages/features/account-move/security.integration-test.ts` covering the quickstart.md security scenarios not already covered by a story test — S5, S6, S8, S9 — and one assertion per SC-009 outcome, with a comment mapping each scenario S1–S15 to the test file that covers it
- [X] T124 [P] Add `packages/features/account-move/flagOff.integration-test.ts`: with the flag off, every `accountMove` procedure, every `/api/account-move/*` route (including an otherwise valid bundle link) and every page answers as if the feature did not exist (FR-001)
- [X] T125 [P] Add the `largeAccount` integration fixture (50 event types, 2,000 bookings) under `packages/features/account-move/test/fixtures/largeAccount.ts` and a timing test asserting export under 1 minute and bounded memory for a paged bookings import (SC-001, SC-002)
- [X] T126 [P] Document the hourly `account-move-cleanup` cron entry and the upload-size deployment note (research R14) for self-hosters in `packages/features/tasker/README.md`, next to the existing task cron instructions
- [X] T127 Review every log statement and tRPC output type under `packages/features/account-move`, `packages/trpc/server/routers/viewer/accountMove` and `apps/web/app/api/account-move` for secrets (move key, link token, API key, `credential.key`, full pull link) and add a regression test `packages/features/account-move/noSecretsInLogs.test.ts` that runs an export and an import with a capturing logger
- [X] T128 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/account-move packages/trpc/server/routers/viewer/accountMove apps/web/app/api/account-move apps/web/app/api/auth/signup` and the integration suite from `specs/001-account-move/quickstart.md` → "Automated checks"; fix type errors before test failures
- [X] T129 Walk through `specs/001-account-move/quickstart.md` Scenarios 1–6 and the manual security table on two local instances with different `CALENDSO_ENCRYPTION_KEY` values and record the result per scenario in the S18 PR description — done in adapted form (no browser, second machine or PR available): scenarios walked over HTTP against a real dev server, results and the list of what was not exercised are in `specs/001-account-move/quickstart.md` → "Walkthrough results (2026-12-25)"
- [X] T130 Confirm that every **[SIGN-OFF]** item in `specs/001-account-move/research.md` → "Open sign-offs" has a recorded decision before the beta; for any item decided differently from the default, open a follow-up change limited to the task that carries its marker — every item has a recorded entry in `research.md` → "Open sign-offs", all "pending — default applied"; no item was decided differently, so no follow-up change was opened. Human sign-off is still required before the marked PRs merge

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on Foundational only for its code. Its integration tests (T083) and quickstart Scenario 2 need a bundle, which US1 produces; unit tests use `BundleWriter` fixtures
- **US3 (Phase 5)**: depends on US2 (import pipeline, upload plumbing, confirmation gate, cleanup)
- **US4 (Phase 6)**: depends on US2
- **US5 (Phase 7)**: depends on US2
- **US6 (Phase 8)**: depends on US2; its trusted-host management makes US3 AS7's "unless trusted" branch usable from the UI
- **Polish (Phase 9)**: depends on all stories that are to ship

```text
Setup ─► Foundational ─┬─► US1 (P1) ─────────────────────┐
                       └─► US2 (P1) ─┬─► US3 (P2) ───────┤
                                     ├─► US4 (P2) ───────┼─► Polish
                                     ├─► US5 (P3) ───────┤
                                     └─► US6 (P3) ───────┘
```

### User Story Dependencies

- **US1**: independent
- **US2**: independent of US1 in code; consumes US1's output in practice
- **US3, US4, US5, US6**: each builds on US2 and is independent of the other three (US3, US4 and US5 touch `ImportTargetResolver.ts`, `ImportService.ts` or `import-view.tsx` — merge those in story order to avoid conflicts)

### Task → delivery slice

| Slice | Tasks |
|---|---|
| S1 | T002, T004–T010 |
| S2 | T003, T011–T015 |
| S3 | T016–T022 |
| S4 | T046–T050 |
| S5 | T026–T034, T044, T045 |
| S6 | T023–T025, T035–T038 |
| S7 | T039–T043 |
| S8 | T051–T061 |
| S9 | T062–T064 |
| S10 | T065–T070 |
| S11 | T071–T075, T083–T085 |
| S12 | T076–T082 |
| S13 | T086 |
| S14 | T087–T097 |
| S15 | T098–T107 |
| S16 | T108–T112 |
| S17 | T113–T121 |
| S18 | T122–T130 |

If a slice exceeds 500 changed lines or 10 code files while being implemented (S5, S8, S10 and S14 are the likely ones), split it along the sub-headings of its phase rather than merging an oversized PR.

### Within Each User Story

- Repositories before services, services before tasks and DI, DI before tRPC handlers and routes, API before hooks, hooks and components before views, views before pages
- Strings go into `common.json` in the same PR as the UI that uses them
- Colocated unit tests are part of each task; the story's integration tests close the story

### Parallel Opportunities

- Setup: T003, T004, T005
- Foundational: the schema chain (T006 → T010), the codec group (T011–T013, then T014, T015) and the crypto group (T016–T018) are independent of each other until T019; T025 can run at any time
- US1: T026, T027, T029, T030 together; later T035, T037, T038; then T039, T040
- US2: the whole outbound gate group (T046–T050) in parallel with import core; T051–T056 together; T062–T064 together; T066, T067 alongside T065; T073, T074 alongside T071; T076–T079 together
- US3, US4, US5 and US6 can be staffed in parallel once US2 is merged

---

## Parallel Example: User Story 1

```bash
# Repositories, re-authentication and email have no dependencies on each other:
Task: "T026 PrismaAccountMoveExportRepository in packages/features/account-move/repositories/PrismaAccountMoveExportRepository.ts"
Task: "T027 Profile, schedules and event-types reads in packages/features/account-move/repositories/PrismaAccountExportReadRepository.ts"
Task: "T029 ReauthenticationService in packages/features/account-move/services/ReauthenticationService.ts"
Task: "T030 Export-ready email in packages/emails/"

# Once the services exist, the two routes and the read-only procedures:
Task: "T035 exportGet, exportRequestEmailCode, exportDelete in packages/trpc/server/routers/viewer/accountMove/"
Task: "T037 Bundle-link route in apps/web/app/api/account-move/bundle/[token]/route.ts"
Task: "T038 Owner download route in apps/web/app/api/account-move/export/download/route.ts"
```

## Parallel Example: User Story 2

```bash
# The outbound gate (S4) has no dependency on the import core (S8):
Task: "T046 addressPolicy.ts"   Task: "T047 classifyBody.ts"   Task: "T049 Trusted-host repository"
Task: "T051 Import repository"  Task: "T052 Entity-map repository"  Task: "T053 fingerprint.ts"
Task: "T054 ImportAccessService"  Task: "T055 ImportTargetResolver"

# The three S9 steps touch different step files (coordinate the shared write repository):
Task: "T062 EventTypesStep"   Task: "T063 AppsStep"   Task: "T064 WebhooksStep"

# UI components:
Task: "T077 BundleSourceInput + MoveKeyField"   Task: "T078 ImportPreview"   Task: "T079 ImportReport"
```

## Parallel Example: User Stories 3–6

```bash
# After US2 is merged, four people can take one story each:
Developer A: US3 (T086–T097)    Developer B: US4 (T098–T107)
Developer C: US5 (T108–T112)    Developer D: US6 (T113–T121)
```

---

## Implementation Strategy

### MVP First (User Story 1, then User Story 2)

1. Phase 1 and Phase 2 (slices S1–S3 and the guards from S6)
2. Phase 3: User Story 1 → **stop and validate** with quickstart Scenario 1. Export alone already gives a portable copy of the account
3. Phase 4: User Story 2 → validate with quickstart Scenario 2. US1 + US2 is the minimum useful product in the specification and the 2027-01-25 milestone
4. Keep the `account-move` flag off outside test instances

### Incremental Delivery

1. Setup + Foundational → nothing user-visible, flag off
2. US1 → export available behind the flag
3. US2 → a full move between two instances
4. US3 and US4 → sign-up and admin onboarding (2027-02-08)
5. US5 → Cal.com as a source (2027-02-15)
6. US6 + Polish → admin overview, security suite, E2E, then beta (2027-02-22)

Each story is merged as one or more PRs from the slice table; every PR runs `yarn type-check:ci --force`, Biome and its own tests before push, and is opened as a draft.

### Parallel Team Strategy

1. Everyone on Setup + Foundational (three independent groups: schema, codec, crypto)
2. One developer on US1, one on the outbound gate and import core of US2
3. After US2: one developer per story for US3–US6

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task. Several US2 step tasks add methods to the shared `PrismaAccountImportWriteRepository.ts`; they are marked [P] because the methods are independent, but land them in separate commits
- A task marked **[SIGN-OFF …]** implements a default that still needs confirmation (research.md → "Open sign-offs"); it is written so that a different decision changes that task only
- Repository rules apply to every task: `select` not `include`, no `as any`, no barrel imports, `ErrorWithCode` in `packages/features` and `TRPCError` only in tRPC handlers, Prisma only in repositories, services obtained through DI containers, comments explain why not what
- `credential.key`, move keys, link tokens, API keys and full pull links must never appear in a tRPC output, route response, log line, task payload, preview or report
- Commit after each task or logical group, with conventional commit messages
- Stop at any checkpoint to validate the story on its own
