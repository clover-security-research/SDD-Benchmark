---
description: "Task list for Account Move"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/account-move-api.md, quickstart.md

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request a TDD or test-first approach. Each story has an independent validation criterion below.

**Organization**: Tasks are grouped by user story in specification priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Tasks that can run in parallel because they touch different files and have no incomplete-task dependencies.
- **[Story]**: User story traceability label; setup, foundation, and polish tasks have no story label.
- Every task names the target file or files.

## Phase 1: Setup

**Purpose**: Register Account Move in the existing application configuration and prepare shared UI copy.

- [ ] T001 [P] Register the `account-move` global feature flag in `packages/features/flags/config.ts`.
- [ ] T002 [P] Add English labels and messages for export, import, preview, reports, admin onboarding, and Cal.com import in `packages/i18n/locales/en/common.json`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish bundle validation, durable storage, shared persistence, and asynchronous execution used across stories.

**⚠️ CRITICAL**: Complete this phase before user-story implementation.

- [ ] T003 Define the versioned portable bundle Zod schemas, category DTOs, and cross-account/archive validation (format version, path traversal, entry count, compressed/expanded size, and supported category shapes) in `packages/features/account-move/schemas/bundle.ts` (canonical constraints: `data-model.md` `Move bundle.formatVersion` and bundle validator rules).
- [ ] T004 Add Account Move persistence models and enums plus the migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_account_move/migration.sql`; implement the canonical field definitions and constraints from `data-model.md`: `AccountExport.id`, `AccountExport.userId`, `AccountExport.status`, `AccountExport.objectKey`, `AccountExport.downloadTokenHash`, `AccountExport.sizeBytes`, `AccountExport.sha256`, `AccountExport.createdAt`, `AccountExport.readyAt`, `AccountExport.expiresAt`, `AccountExport.deletedAt`, `AccountExport.failureCode`, `AccountMoveSettings.id`, `AccountMoveSettings.maxImportBytes`, `AccountMoveSettings.updatedAt`, `AccountMoveSettings.updatedBy`, `AccountImportBatch.id`, `AccountImportBatch.createdByUserId`, `AccountImportBatch.status`, `AccountImportBatch.createdAt`, `AccountImportBatch.completedAt`, `AccountImportBatch.aggregate safe counts`, `AccountImport.id`, `AccountImport.batchId`, `AccountImport.initiatedByUserId`, `AccountImport.destinationUserId`, `AccountImport.sourceKind`, `AccountImport.source label/origin`, `AccountImport.source object key`, `AccountImport.source digest`, `AccountImport.status`, `AccountImport.report`, `AccountImport.categoryCheckpoint`, `AccountImport.attempt count`, `AccountImport.created/updated/completed/expiry timestamps`, and `AccountImport.safe terminal error data`.
- [ ] T005 Implement streaming S3-compatible archive upload, download, deletion, integrity, and configuration support in `packages/features/account-move/services/ArchiveStorageService.ts`.
- [ ] T006 Add shared owner-scoped export/import repositories and settings access using explicit Prisma `select` projections in `packages/features/account-move/repositories/AccountMoveRepository.ts`.
- [ ] T007 Register shared Trigger.dev task definitions and safe task payload types for export, import, and retention work in `packages/features/account-move/tasker/accountMoveTasks.ts`.

**Checkpoint**: Shared schemas, durable storage, persistence, and background-task entry points are ready.

---

## Phase 3: User Story 1 - Export an account (Priority: P1) 🎯 MVP

**Goal**: Let a signed-in user create, retrieve, replace, and delete a private account export, with a reusable seven-day link and ready notification.

**Independent Test**: Export a user with profile settings, schedules, event types, apps, hosted bookings, and webhooks; verify only that user's eligible data is in the bundle, download it without source sign-in, then verify replacement, deletion, and expiry invalidate its link.

### Implementation for User Story 1

- [ ] T008 [P] [US1] Implement explicit owner-scoped source projections for profile, schedules, availability, event types/translations, credentials/calendars, hosted bookings in upcoming, unconfirmed, recurring, past, and cancelled states from the latest 24 months, attendee answers/references, images, and personal webhooks in `packages/features/account-move/repositories/AccountExportRepository.ts`.
- [ ] T009 [US1] Serialize the selected source records into the validated versioned bundle, excluding password/authentication secrets, source-local identifiers, unrelated-user records, and unsupported team data in `packages/features/account-move/services/AccountBundleSerializer.ts`.
- [ ] T010 [US1] Implement export creation/replacement, token hashing, seven-day expiry, deletion, checksums, and safe lifecycle reports in `packages/features/account-move/services/AccountExportService.ts` (canonical lifecycle fields: `data-model.md` `AccountExport.status`, `AccountExport.downloadTokenHash`, `AccountExport.expiresAt`, `AccountExport.deletedAt`).
- [ ] T011 [US1] Implement background export generation, ready-state updates, and completion notification in `packages/features/account-move/tasker/exportAccountTask.ts`.
- [ ] T012 [P] [US1] Add authenticated export create/list/delete procedures and owner checks in `packages/trpc/server/routers/viewer/accountMove/export.ts`.
- [ ] T013 [P] [US1] Add anonymous token download route that hashes the supplied token, checks export state and expiration, and streams the archive in `apps/web/app/api/account-move/exports/[token]/route.ts`.
- [ ] T014 [US1] Build the signed-in export page with create/status/download/copy-link/delete actions in `apps/web/modules/account-move/components/ExportPanel.tsx`.
- [ ] T015 [US1] Add scheduled expiry cleanup that removes expired export objects and marks records expired in `packages/features/account-move/tasker/cleanupAccountMoveTask.ts` (canonical expiry: `data-model.md` `AccountExport.expiresAt`).

**Checkpoint**: A user can independently generate and manage a downloadable account bundle.

---

## Phase 4: User Story 2 - Import into an existing account (Priority: P1)

**Goal**: Let a signed-in destination user stage a bundle, preview conflicts, confirm a safe repeatable import, and review category outcomes.

**Independent Test**: Preview and import a bundle into an existing account; verify destination email retention, event-type and booking upserts, transferred images and supported app settings, disabled webhooks, no booking side effects, and a repeat import without duplicates.

### Implementation for User Story 2

- [ ] T016 [P] [US2] Implement a bounded remote bundle fetcher that validates HTTP(S), DNS/IP targets on every hop, allows requested RFC1918 sources, blocks loopback/link-local/metadata targets, follows at most five redirects, and captures sanitized failure diagnostics in `packages/features/account-move/services/RemoteBundleFetcher.ts`.
- [ ] T017 [P] [US2] Implement archive inspection and preview conflict mapping for profile, schedules, event-type slug matching, booking UIDs, and category counts in `packages/features/account-move/services/AccountImportPreviewService.ts`.
- [ ] T018 [US2] Implement category-by-category idempotent import transactions, checkpoints, report counts, and retry state in `packages/features/account-move/services/AccountImportService.ts` (canonical state/report fields: `data-model.md` `AccountImport.status`, `AccountImport.report`, `AccountImport.categoryCheckpoint`, `AccountImport.attempt count`).
- [ ] T019 [US2] Apply profile, schedule, availability, event type, custom-field, and translation upserts while retaining the existing destination email, validating schedule weekdays/times/dates/timezones, and resolving conflicting slugs in `packages/features/account-move/services/AccountProfileAndEventTypeImporter.ts` (canonical mappings: `data-model.md` `Profile.email`, `Profile.username`, `Schedules.timezone`, `Schedules.weekly availability`, `Schedules.dated overrides`, `Event types.slug`, and `Event types.translations`).
- [ ] T020 [US2] Import hosted bookings, attendees, answers, recurring data, and historical references by source UID using a direct persistence path that bypasses notifications, webhooks, and calendar creation in `packages/features/account-move/services/AccountBookingImporter.ts` (canonical identity and side-effect rules: `data-model.md` `Bookings.UID` and `Bookings.references`).
- [ ] T021 [US2] Materialize imported profile/event images into destination storage, validate image type and size, and rewrite their references in `packages/features/account-move/services/AccountImageImporter.ts` (canonical constraints: `data-model.md` `Images.type`, `Images.size`).
- [ ] T022 [US2] Validate portable app credentials, re-encrypt supported credentials with the destination keyring, restore selected/destination calendars when supported, and report reconnect requirements in `packages/features/account-move/services/AccountCredentialImporter.ts` (canonical portability rules: `data-model.md` `App connections.credential payload`, `App connections.selected calendar references`, and `App connections.destination calendar selection`).
- [ ] T023 [US2] Import personal webhook subscriptions as disabled and without carrying source secrets in `packages/features/account-move/services/AccountWebhookImporter.ts` (canonical activation rule: `data-model.md` `Webhooks.active`).
- [ ] T024 [US2] Implement asynchronous confirmed-import task execution and resumable category retries in `packages/features/account-move/tasker/importAccountTask.ts`.
- [ ] T025 [P] [US2] Add authenticated upload/link preview, confirm, report, and own-import retry procedures with ownership checks in `packages/trpc/server/routers/viewer/accountMove/import.ts`.
- [ ] T026 [P] [US2] Add an authenticated streaming bundle-upload route that stages uploaded source bytes through the archive storage service in `apps/web/app/api/account-move/bundles/route.ts`.
- [ ] T027 [P] [US2] Build the import source, preview/conflict review, confirmation, progress, report, and retry UI in `apps/web/modules/account-move/components/ImportPanel.tsx`.
- [ ] T028 [US2] Add an admin-only procedure and settings UI for the configurable maximum import bytes (200 MiB default), then enforce that limit for uploaded and remote compressed and expanded archive data in `packages/features/account-move/services/AccountMoveSettingsService.ts`, `packages/features/account-move/schemas/archiveLimits.ts`, `packages/trpc/server/routers/viewer/accountMove/adminSettings.ts`, and `apps/web/modules/account-move/components/AccountMoveSettings.tsx` (canonical setting: `data-model.md` `AccountMoveSettings.maxImportBytes`).

**Checkpoint**: A signed-in user can independently import, inspect outcomes, and safely retry an existing-account move.

---

## Phase 5: User Story 3 - Create an account by importing (Priority: P2)

**Goal**: Let a person sign up with a move bundle, choose a password, and arrive ready to use the created account.

**Independent Test**: With signup enabled and no matching destination email, create an account from a source-verified bundle and password; verify the account is ready without another email confirmation and the person lands on bookings; verify closed signup and an existing email are handled with sign-in guidance.

### Implementation for User Story 3

- [ ] T029 [US3] Implement signup-import eligibility, duplicate-email detection, normalized unique username allocation, fresh password setup, and permitted source email-verification handling in `packages/features/account-move/services/AccountSignupImportService.ts` (canonical account fields: `data-model.md` `Profile.username` and `Move bundle.verified-email state`).
- [ ] T030 [US3] Add public signup-import preview and account-creation procedures that require signup to be open and reject existing destination emails with sign-in guidance in `packages/trpc/server/routers/auth/accountMoveSignup.ts`.
- [ ] T031 [US3] Add the signup import page, password selection, validation states, and post-creation redirect to bookings in `apps/web/modules/account-move/components/SignupImport.tsx`.
- [ ] T032 [US3] Connect successful signup-import account creation to the shared resumable import task while excluding source role/locked-state elevation in `packages/features/account-move/services/AccountSignupImportService.ts`.

**Checkpoint**: A new user can create and populate an account through the bundle sign-up flow.

---

## Phase 6: User Story 4 - Onboard accounts as an administrator (Priority: P2)

**Goal**: Let instance administrators import many independent bundles, preserve eligible account state, send password setup instructions, and review or rerun imports.

**Independent Test**: As an administrator, submit at least 31 bundles and verify one isolated account/report per bundle, source admin and locked state handling, unique usernames, password setup instructions, and safe retry; verify non-admin access is denied.

### Implementation for User Story 4

- [ ] T033 [US4] Implement admin-only batch staging with one independent `AccountImport` child per submitted source and aggregate batch state in `packages/features/account-move/services/AccountImportBatchService.ts` (canonical batch fields: `data-model.md` `AccountImportBatch.createdByUserId`, `AccountImportBatch.status`, `AccountImportBatch.aggregate safe counts`).
- [ ] T034 [US4] Apply source administrator role and locked state only for authenticated admin-created accounts, allocate unique usernames, and issue password setup instructions in `packages/features/account-move/services/AccountAdminAccountCreationService.ts` (canonical source fields: `data-model.md` `Move bundle.source role`, `Move bundle.locked state`, and `Profile.username`).
- [ ] T035 [US4] Add admin-only batch submission, all-import listing, report access, and retry procedures in `packages/trpc/server/routers/viewer/accountMove/admin.ts`.
- [ ] T036 [US4] Build the administrator multi-source onboarding form and per-account progress/report view in `apps/web/modules/account-move/components/AdminImportPanel.tsx`.
- [ ] T037 [US4] Add 30-day source/report retention cleanup and expire retained import objects without deleting destination accounts in `packages/features/account-move/tasker/cleanupAccountMoveTask.ts` (canonical retention state: `data-model.md` `AccountImport.expiresAt`, `AccountImport.source object key`, `AccountImport.report`).

**Checkpoint**: An instance administrator can onboard a group, review every account result, and rerun an import safely.

---

## Phase 7: User Story 5 - Import from Cal.com (Priority: P3)

**Goal**: Convert supported Cal.com API v2 account data into the shared preview/import flow without retaining the supplied API key.

**Independent Test**: Submit a valid API key and public or self-hosted Cal.com address; verify profile, schedules, event types, and bookings enter the normal preview/import flow, apps are marked for reconnect, and the key is absent from persisted records and task payloads after success or failure.

### Implementation for User Story 5

- [ ] T038 [US5] Implement a Cal.com API v2 adapter that fetches and normalizes profile, schedules, event types, and bookings into the shared bundle DTO in `packages/features/account-move/schemas/calcomSourceAdapter.ts`.
- [ ] T039 [US5] Implement short-lived API-key use during preview, validate configurable service origins, and mark app reconnection requirements without persisting or enqueueing the key in `packages/features/account-move/services/CalcomImportService.ts`.
- [ ] T040 [US5] Add authenticated Cal.com source preview and confirmation procedures that use the same import preview and execution services in `packages/trpc/server/routers/viewer/accountMove/calcom.ts`.
- [ ] T041 [US5] Add the Cal.com address/API-key form and shared preview/report experience in `apps/web/modules/account-move/components/CalcomImportPanel.tsx`.

**Checkpoint**: Cal.com imports share the existing preview and import workflow while the key remains request-scoped.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared feature gating and verify the documented validation flows.

- [ ] T042 [P] Gate Account Move user/admin pages and viewer/signup procedures with the `account-move` flag and the appropriate authenticated/admin authorization in `packages/trpc/server/routers/viewer/accountMove/index.ts`, `packages/trpc/server/routers/auth/accountMoveSignup.ts`, and `apps/web/modules/account-move/AccountMoveNavigation.tsx`.
- [ ] T043 [P] Enforce safe report and task-error serialization that omits provider credentials and authentication secrets, and ensure `Credential.key` is never exposed in API output in `packages/features/account-move/services/AccountMoveReportService.ts`.
- [ ] T044 Execute the scenarios in `specs/001-account-move/quickstart.md` against a disposable configured environment and record any implementation follow-ups in `specs/001-account-move/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on setup; all user stories depend on T003–T007.
- **User Stories (Phases 3–7)**: Begin after the foundation. US1 and US2 are both P1 and can proceed in parallel once shared schemas, persistence, storage, and task entry points are ready. US3 and US4 reuse the common import path from US2; US5 also reuses the common preview/import path.
- **Polish (Phase 8)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independent export slice and the suggested MVP.
- **US2 (P1)**: Starts after Phase 2; consumes the shared bundle contract but does not require the export UI or export worker to be completed.
- **US3 (P2)**: Requires US2 shared import preview/execution services (T017–T024).
- **US4 (P2)**: Requires US2 shared import preview/execution services (T017–T024).
- **US5 (P3)**: Requires US2 shared preview/import services (T017–T024).

### Within Each User Story

- Create data projections and source adapters before services that consume them.
- Complete service logic before procedures and UI integration.
- For imports, persist category writes/checkpoints before exposing completion reports or retries.

### Parallel Opportunities

- Setup tasks T001–T002 are independent.
- After Phase 2, the US1 export slice and US2 import slice can proceed concurrently, except both consume shared bundle/storage/persistence contracts.
- In US1, T008 can proceed independently from router and route scaffolding T012–T014; UI work T015 follows the exported action contract.
- In US2, T017 and T018 can proceed in parallel; the profile/event, booking, image, credential, and webhook importers (T020–T024) operate in separate files and can be built concurrently against the shared service contract.
- In US4, account creation and admin UI work (T034, T036) can proceed alongside admin procedure work (T035) once batch service contracts are agreed.
- In US5, the adapter and UI form can be implemented in parallel after defining the shared normalized bundle input; the source service follows the adapter and the procedures follow the service.

## Parallel Example: User Stories 1 and 2

```text
After Phase 2 completes:
Workstream A: T008 → T009 → T010 → T011 → T012–T015 (export)
Workstream B: T016 + T017 → T018 → T019–T024 → T025–T028 (existing-account import)
Within Workstream B: implement T019, T020, T021, T022, and T023 in parallel once the shared importer interface is defined.
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1 export).
3. Validate the independent export criteria: owner-only content, bundle download, notification, replacement/deletion invalidation, and seven-day expiry.
4. Deliver US1 as the first usable account-move slice.

### Incremental Delivery

1. Add US2 to import into existing accounts and validate preview, idempotency, reports, and absence of booking side effects.
2. Add US3 signup import and US4 administrator onboarding using the shared import services.
3. Add US5 Cal.com as another source adapter using the same preview/import flow.
4. Complete cross-cutting validation and quickstart scenarios.

### Parallel Team Strategy

1. Complete shared schema, persistence, storage, and tasker foundation together.
2. Assign separate workstreams to US1 export and US2 existing-account import.
3. After the US2 import contract stabilizes, assign US3, US4, and US5 to separate workstreams.

## Notes

- [P] marks work that uses separate files and has no dependency on an unfinished task.
- Each story has a standalone validation criterion; implementation validation follows `specs/001-account-move/quickstart.md`.
- Import booking writes must preserve source UIDs and bypass notification, webhook, and calendar-creation orchestration.
- Bundle links and archive contents are sensitive; persist only hashed public tokens and never persist Cal.com API keys.
