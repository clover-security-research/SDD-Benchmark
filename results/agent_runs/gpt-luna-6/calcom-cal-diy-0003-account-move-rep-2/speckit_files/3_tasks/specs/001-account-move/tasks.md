---
description: "Task list for Account Move implementation"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/, and quickstart.md

**Tests**: No test tasks are included because the feature specification does not explicitly request test implementation or TDD.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch different files and have no unfinished task dependencies
- **[Story]**: User story label for story-phase work
- Each task names the implementation file or directory

## Path Conventions

- Feature services, repositories, bundle handling, source adapters and task handlers: `packages/features/account-move/`
- Persistence and feature flag: `packages/prisma/`, `packages/features/flags/`
- Authenticated API: `packages/trpc/server/routers/viewer/`
- Web pages and streaming routes: `apps/web/app/`
- English UI strings: `packages/i18n/locales/en/common.json`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the feature module structure used by later story implementation.

- [ ] T001 Create the account-move feature directories for `services/`, `repositories/`, `bundle/`, `sources/`, and `tasks/` under `packages/features/account-move/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the shared persistence, rollout control, storage boundary, and bundle validation needed by all user stories.

- [ ] T002 Add Prisma persistence models and the account-move migration for exports, imports, category results, source-to-target mappings, and the disabled-by-default global feature row in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_account_move/migration.sql`; define fields and constraints from `data-model.md` for `Export.id`, `Export.ownerUserId`, `Export.status`, `Export.objectKey`, `Export.downloadTokenHash`, `Export.createdAt`, `Export.expiresAt`, `Export.manifestDigest`, `Export.signingKeyId`, `Export.progress`, `Export.failureCode`, `Export.failureDetail`, `Import.id`, `Import.startedByUserId`, `Import.targetUserId`, `Import.sourceKind`, `Import.sourceObjectKey`, `Import.sourceInstance`, `Import.sourceDigest`, `Import.status`, `Import.progress`, `Import.createdAt`, `Import.updatedAt`, `Import.expiresAt`, `Import.failureCode`, `Import.failureDetail`, `ImportCategoryResult.importId`, `ImportCategoryResult.category`, `ImportCategoryResult.createdCount`, `ImportCategoryResult.updatedCount`, `ImportCategoryResult.skippedCount`, `ImportCategoryResult.failedCount`, `ImportCategoryResult.warnings`, `ImportCategoryResult.errors`, `ImportCategoryResult.completedAt`, `ImportRecordMapping.importId`, `ImportRecordMapping.entityKind`, `ImportRecordMapping.sourceId`, `ImportRecordMapping.targetId`, and `ImportRecordMapping.targetKey`
- [ ] T003 Register the typed global `account-move` flag and admin flag metadata in `packages/features/flags/config.ts`
- [ ] T004 Define the private durable filesystem storage adapter, opaque object-key interface, size configuration, and cleanup operations in `packages/features/account-move/services/AccountMoveStorageService.ts`
- [ ] T005 Implement version 1 NDJSON+gzip bundle schemas, stream codec, checksum and manifest signature validation, compressed/decompressed and per-image limits, and rejection of malformed or unsupported bundles in `packages/features/account-move/bundle/schema.ts` and `packages/features/account-move/bundle/codec.ts`; follow `data-model.md` Move bundle fields `formatVersion`, `sourceInstance`, `exportId`, `createdAt`, `sourceEmail`, `sourceEmailVerifiedAt`, `categories`, `recordCounts`, `streamDigest`, `signingKeyId`, `signature`, and `records[]`
- [ ] T006 Add shared owner-scoped persistence methods for export/import state, category progress, mappings, and report retention in `packages/features/account-move/repositories/AccountMoveRepository.ts`

**Checkpoint**: Shared persistence, rollout control, artifact storage, and bundle validation are available before story implementation.

---

## Phase 3: User Story 1 - Export an account (Priority: P1) 🎯 MVP

**Goal**: Let a signed-in user generate, monitor, download, share, replace, and delete a portable export of only their own supported account data.

**Independent Test**: Export a test account, inspect its bundle for only the owner's allowlisted records and hosted bookings, download it, and fetch the repeatable unauthenticated link before expiry; verify replacement/deletion revokes the old link.

### Implementation for User Story 1

- [ ] T007 [P] [US1] Implement explicit owner-scoped Prisma `select` projections and serialize only the user's portable profile/settings, schedules/exceptions, event types/translations, app/calendar selections, webhook subscriptions, and hosted bookings from the prior 24 months with attendee answers/references; exclude other users' records, passwords, MFA secrets, backup codes, API keys, sessions, teams, and organization data in `packages/features/account-move/services/AccountExportSerializer.ts`
- [ ] T008 [P] [US1] Implement dedicated connected-app credential normalization for supported apps, omission warnings for unsupported apps, and bundle-only secret handling in `packages/features/account-move/services/ExportCredentialService.ts`
- [ ] T009 [US1] Implement export orchestration, active-export replacement, progress updates, seven-day expiry, random bearer token hashing, and failure reporting in `packages/features/account-move/services/AccountExportService.ts`; enforce the `account-move` flag for export operations
- [ ] T010 [US1] Implement asynchronous export generation and bounded record streaming to private storage in `packages/features/account-move/tasks/export.ts`
- [ ] T011 [US1] Add owner-scoped `getExport`, `createExport`, and `deleteExport` procedures in `packages/trpc/server/routers/viewer/accountMove/router.ts`
- [ ] T012 [US1] Add authenticated owner-only streaming download and public repeatable bearer-link download with `Cache-Control: no-store`, attachment metadata, expiry, and revocation checks in `apps/web/app/api/account-move/exports/[exportId]/download/route.ts` and `apps/web/app/api/account-move/exports/[token]/route.ts`
- [ ] T013 [US1] Add export request, progress, download, link-copy, replacement, and delete controls with translated strings in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/account-move/page.tsx` and `packages/i18n/locales/en/common.json`
- [ ] T014 [US1] Implement scheduled cleanup of expired export artifacts and invalidation of expired links in `packages/features/account-move/tasks/cleanup.ts`

**Checkpoint**: User Story 1 works independently: an owner can create and retrieve an export, while data isolation and link expiry/revocation are enforced.

---

## Phase 4: User Story 2 - Import into an existing account (Priority: P1)

**Goal**: Let a signed-in user stage a bundle, review proposed changes, apply it safely, inspect per-category results, and rerun while the source is retained.

**Independent Test**: Upload a valid bundle, review the preview, apply it to an existing destination account, verify destination email preservation and category outcomes, then rerun and confirm idempotent updates without booking side effects.

### Implementation for User Story 2

- [ ] T015 [P] [US2] Implement guarded HTTPS bundle-link fetching, redirect/DNS/IP validation, private-source allowlisting, and sanitized upstream failures in `packages/features/account-move/sources/BundleLinkSource.ts`
- [ ] T016 [US2] Implement upload/link staging, validation-before-mutation, preview generation, conflict detection, and exact staged-digest confirmation in `packages/features/account-move/services/BundleImportService.ts`; enforce owner authorization and the `account-move` flag
- [ ] T017 [US2] Implement import application orchestration and bounded category transactions for profile, schedules, availability, event types, translations, progress, and per-item outcomes; invoke the dedicated credential, media, booking, and webhook processors in `packages/features/account-move/services/BundleImportApplyService.ts`
- [ ] T018 [US2] Implement source-to-target mapping reuse, slug matching and deterministic conflict renaming, booking UID upserts, and retry-safe category processing in `packages/features/account-move/services/ImportMappingService.ts`
- [ ] T019 [US2] Implement destination-side connected-app credential encryption and calendar remapping, reporting unsupported connections without returning secret values in `packages/features/account-move/services/ImportCredentialService.ts`
- [ ] T020 [US2] Implement destination-owned avatar and event-image persistence, URL rewriting, and per-image warnings in `packages/features/account-move/services/ImportMediaService.ts`
- [ ] T021 [US2] Implement booking import writes that preserve UIDs, attendee links, answers, and available calendar references without notifications, webhook delivery, or duplicate calendar events in `packages/features/account-move/services/ImportBookingService.ts`
- [ ] T022 [US2] Implement disabled webhook subscription creation without scheduling deliveries in `packages/features/account-move/services/ImportWebhookService.ts`
- [ ] T023 [US2] Register import apply and retry jobs with tasker progress persistence and 30-day staged-source retention in `packages/features/account-move/tasks/import.ts`
- [ ] T024 [US2] Add owner-scoped upload/link creation, preview, confirmation, report, and rerun procedures in `packages/trpc/server/routers/viewer/accountMove/router.ts`
- [ ] T025 [US2] Add authenticated multipart upload and request size/content validation route in `apps/web/app/api/account-move/imports/upload/route.ts`
- [ ] T026 [US2] Add import source selection, preview of create/update/skip/rename outcomes, confirmation, progress, sanitized report, and rerun UI with translated strings in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/account-move/import/page.tsx` and `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 2 works independently for a signed-in user, including reruns, sanitized reporting, ownership checks, and booking/webhook side-effect suppression.

---

## Phase 5: User Story 3 - Create an account by importing (Priority: P2)

**Goal**: Let a person create a destination account with a bundle and password when signup is enabled, while safely handling verified email claims and duplicate destination emails.

**Independent Test**: With signup enabled, submit a valid bundle and password for an unused email and verify account creation, import application, destination landing page, trusted-email verification behavior, and duplicate-email guidance; verify signup-disabled rejection.

### Implementation for User Story 3

- [ ] T027 [US3] Implement trusted issuer signature verification against destination configuration and signed source-email claim validation in `packages/features/account-move/services/BundleTrustService.ts`
- [ ] T028 [US3] Implement signup bundle validation, duplicate-email sign-in guidance, password hashing, bundle-derived profile creation, ordinary verification fallback, and signup/feature-flag gates in `packages/features/account-move/services/SignupImportService.ts`
- [ ] T029 [US3] Add signup-by-import submission handling and multipart bundle route using existing signup policies in `apps/web/app/api/account-move/signup/route.ts`
- [ ] T030 [US3] Add the import-bundle signup entry, password/profile choices, duplicate-email guidance, and translated strings in `apps/web/app/(use-page-wrapper)/signup/page.tsx` and `packages/i18n/locales/en/common.json`
- [ ] T031 [US3] Connect successful signup imports to target-account assignment, import task queuing, and redirect to the Bookings page in `packages/features/account-move/services/SignupImportService.ts`

**Checkpoint**: User Story 3 creates a new account only under existing signup policy and queues the same import application/report flow.

---

## Phase 6: User Story 4 - Import a group of accounts (Priority: P2)

**Goal**: Let instance administrators submit multiple bundles, preserve source admin/locked status for this path, and review or rerun each account's outcome.

**Independent Test**: As an instance admin, submit multiple bundles and confirm a separate target account/report and password-setup email for each; verify source admin/locked status and deny non-admin access to group controls and instance-wide reports.

### Implementation for User Story 4

- [ ] T032 [US4] Implement admin-authorized creation of one isolated target account and import per uploaded bundle/link, preserving source admin and locked status only in this path in `packages/features/account-move/services/GroupImportService.ts`
- [ ] T033 [US4] Add admin-guarded `createGroupImport`, paginated `listImports`, cross-instance `getImportReport`, and `rerunImport` procedures in `packages/trpc/server/routers/viewer/accountMove/adminRouter.ts`
- [ ] T034 [US4] Send each newly imported account owner the existing password-setup email after account creation in `packages/features/account-move/services/GroupImportService.ts`
- [ ] T035 [US4] Add group bundle/link submission, per-account progress and results, source/way-in labels, and rerun controls with translated strings in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-move/page.tsx` and `packages/i18n/locales/en/common.json`; enforce admin authorization on the page

**Checkpoint**: User Story 4 provides isolated group outcomes and blocks non-admin access at both the page and procedure boundaries.

---

## Phase 7: User Story 5 - Move from Cal.com (Priority: P3)

**Goal**: Read supported account data from Cal.com using a temporary API key and route it through the normal preview, apply, and report flow.

**Independent Test**: Import a Cal.com account using the default and an allowlisted self-hosted address, verify supported profile/schedule/event/booking data and reconnection warnings, and confirm the key is not retained or exposed on success or failure.

### Implementation for User Story 5

- [ ] T036 [P] [US5] Implement Cal.com source API adapter for supported profile, schedule, event-type, and booking reads, with API-key redaction and normalized bundle records in `packages/features/account-move/sources/CalComSource.ts`
- [ ] T037 [US5] Implement SSRF-safe service URL validation, DNS and redirect revalidation, metadata endpoint rejection, response limits, and deployment allowlist enforcement in `packages/features/account-move/sources/CalComSourceGuard.ts`
- [ ] T038 [US5] Implement request-scoped Cal.com key use, staging without key persistence, standard preview/apply/report integration, and app reconnection warnings in `packages/features/account-move/services/CalComImportService.ts`
- [ ] T039 [US5] Add owner-scoped Cal.com preview procedure accepting editable service URL and transient API key in `packages/trpc/server/routers/viewer/accountMove/router.ts`
- [ ] T040 [US5] Add Cal.com source form, default/editable service URL, API-key input, preview, reconnection warning, and translated strings in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/account-move/import/calcom/page.tsx` and `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 5 reuses the standard import experience and does not persist the supplied source API key.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared integration and operational behavior across the stories.

- [ ] T041 Ensure the `account-move` feature flag is checked server-side on all tRPC procedures, streaming/bearer routes, signup entry points, admin operations, and background task entry points in `packages/trpc/server/routers/viewer/accountMove/`, `apps/web/app/api/account-move/`, and `packages/features/account-move/tasks/`
- [ ] T042 Implement import source/report expiration and artifact cleanup after 30 days, including retained mapping and category-result cleanup in `packages/features/account-move/tasks/cleanup.ts`
- [ ] T043 Add structured, secret-safe progress and failure logging for export/import tasks while redacting bearer tokens, credentials, API keys, bundle contents, and remote response bodies in `packages/features/account-move/tasks/export.ts` and `packages/features/account-move/tasks/import.ts`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 creates the feature module directories.
- **Foundational (Phase 2)**: T002–T006 depend on T001 and block story implementation; T002, T003, T004, and T005 touch separate files and can proceed in parallel; T006 depends on T002 persistence.
- **User Stories (Phase 3+)**: All stories depend on Phase 2. User Stories 1 and 2 are priority P1 and can proceed independently after the foundation. User Stories 3, 4, and 5 can also proceed independently after the foundation, with the integration dependencies below.
- **Polish (Phase 8)**: T041–T043 depend on the feature entry points and task handlers they finalize; complete after the desired user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; independent of other stories.
- **User Story 2 (P1)**: Starts after Phase 2; uses the bundle codec/storage/repository and does not require User Story 1 to be complete because it accepts uploads and external bundle links.
- **User Story 3 (P2)**: Starts after Phase 2; T031 uses User Story 2's import apply flow, so complete US2 apply/task work (T017–T023) before T031.
- **User Story 4 (P2)**: Starts after Phase 2; reuses User Story 2's bundle validation/apply/report flow, so complete T016–T024 before group imports are considered complete.
- **User Story 5 (P3)**: Starts after Phase 2; T038–T040 reuse the standard preview/apply/report flow from User Story 2, so complete T016–T024 before end-to-end Cal.com import.

### Within Each User Story

- Implement shared schemas and persistence before services that use them.
- Implement source staging and preview before import confirmation and apply.
- Apply records and persist mappings before enabling retries or reporting completion.
- Complete the service/API behavior before wiring its page controls.

### Parallel Opportunities

- After T001, foundational tasks T002–T005 can run in parallel; T006 follows T002.
- In US1, T007 and T008 use different files and can be implemented in parallel; integrate both into export orchestration after they are ready.
- In US2, guarded link fetching T015 can proceed in parallel with unrelated category processor work; category-specific import tasks T019–T022 can be implemented in parallel after shared import and mapping contracts are established.
- In US5, T036 and T037 can be implemented in parallel because they are separate source adapter files.
- After the foundation, story work can be staffed in parallel, respecting each story's stated reuse dependencies.

---

## Parallel Example: User Story 1

```bash
# These tasks use different files and can begin together after Phase 2:
Task: "T008 Implement bundle-only connected-app credential normalization in packages/features/account-move/services/ExportCredentialService.ts"
Task: "T007 Implement owner-scoped export serialization in packages/features/account-move/services/AccountExportSerializer.ts"
```

## Parallel Example: User Story 2

```bash
# These tasks use different files and can begin together after shared import contracts are established:
Task: "T019 Implement destination credential restoration in packages/features/account-move/services/ImportCredentialService.ts"
Task: "T020 Implement destination-owned media persistence in packages/features/account-move/services/ImportMediaService.ts"
Task: "T021 Implement side-effect-free booking import in packages/features/account-move/services/ImportBookingService.ts"
Task: "T022 Implement disabled webhook import in packages/features/account-move/services/ImportWebhookService.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: User Story 1 export creation, progress, download, share link, revocation, and expiry.
3. Validate export ownership and bundle contents against the independent test criterion.
4. Deliver the export increment before adding import paths.

### Incremental Delivery

1. Complete setup and foundation.
2. Deliver US1 export as the first user-visible increment.
3. Deliver US2 existing-account bundle import and reruns.
4. Add US3 signup-by-import and US4 admin group import using the standard bundle apply flow.
5. Add US5 Cal.com source support using the standard preview/apply/report flow.
6. Complete Phase 8 cross-cutting rollout, retention, and secret-safe logging work.

### Parallel Team Strategy

1. Complete shared persistence, flag, storage, and bundle codec foundations.
2. Assign US1 and US2 to separate owners after foundations are complete.
3. Begin US3 and US4 after the US2 apply/report interfaces are stable; US5 source adapter and guard work can proceed separately before connecting to US2.

## Notes

- `[P]` tasks use different files and have no dependency on incomplete tasks.
- Story labels map implementation tasks to the corresponding specification user story.
- Import tests are intentionally omitted because the specification does not request test tasks; each story retains an independent validation criterion.
- Schema field constraints are cited to `data-model.md` in the implementing persistence and bundle codec tasks.
