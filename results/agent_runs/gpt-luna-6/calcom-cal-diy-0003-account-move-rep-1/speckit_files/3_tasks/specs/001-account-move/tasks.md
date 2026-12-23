---
description: "Task list for Account Move feature implementation"
---

# Tasks: Account Move

**Input**: Design documents from `/specs/001-account-move/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request TDD or test-writing tasks. Use each story's independent test criterion for acceptance validation.

**Organization**: Tasks are grouped by user story so each increment can be implemented and reviewed independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits a separate file and has no incomplete-task dependency.
- **[Story]**: User story traceability label; setup, foundation, and polish tasks omit it.
- Every task includes the implementation file path(s) and relevant design citations.

## Phase 1: Setup

**Purpose**: Establish the feature package and required archive tooling.

- [ ] T001 Create the Account Move feature package metadata and source directories in `packages/features/account-move/package.json` and `packages/features/account-move/`.
- [ ] T002 Add the approved streaming ZIP reader/writer dependency to `package.json` and `yarn.lock`, selecting APIs that stream entries and enforce limits from `specs/001-account-move/research.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist lifecycle state and provide shared feature gating, storage, validation, and worker infrastructure required by every story.

- [ ] T003 Add export, batch, import, and import-item persistence models and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_account_move/migration.sql`; implement the canonical constraints for every field from `specs/001-account-move/data-model.md`: `AccountMoveExport.id`, `AccountMoveExport.userId`, `AccountMoveExport.artifactKey`, `AccountMoveExport.downloadTokenHash`, `AccountMoveExport.createdAt`, `AccountMoveExport.expiresAt`, `AccountMoveExport.sizeBytes`, `AccountMoveExport.status`, `AccountMoveExport.failureSummary`; `AccountMoveBatch.id`, `AccountMoveBatch.startedByUserId`, `AccountMoveBatch.createdAt`, `AccountMoveBatch.status`, `AccountMoveBatch.totalImports`; `AccountMoveImport.id`, `AccountMoveImport.batchId`, `AccountMoveImport.startedByUserId`, `AccountMoveImport.targetUserId`, `AccountMoveImport.sourceKind`, `AccountMoveImport.sourceArtifactKey`, `AccountMoveImport.sourceUrl`, `AccountMoveImport.formatVersion`, `AccountMoveImport.selectedSections`, `AccountMoveImport.status`, `AccountMoveImport.createdAt`, `AccountMoveImport.updatedAt`, `AccountMoveImport.sourceExpiresAt`, `AccountMoveImport.completedAt`, `AccountMoveImport.summary`; and `AccountMoveImportItem.id`, `AccountMoveImportItem.importId`, `AccountMoveImportItem.section`, `AccountMoveImportItem.sourceKey`, `AccountMoveImportItem.destinationKey`, `AccountMoveImportItem.outcome`, `AccountMoveImportItem.attemptCount`, `AccountMoveImportItem.message`, `AccountMoveImportItem.updatedAt`.
- [ ] T004 [P] Add the disabled-by-default `account-move` feature flag to `packages/features/flags/config.ts`, `apps/web/modules/feature-flags/hooks/useFlags.ts`, and `packages/prisma/migrations/<timestamp>_account_move_feature_flag/migration.sql`.
- [ ] T005 Implement the encrypted private artifact-store adapter and export/import source lifecycle repository in `packages/features/account-move/repositories/ArtifactStore.ts` and `packages/features/account-move/repositories/AccountMoveRepository.ts`; keep storage keys and raw tokens out of returned metadata per `specs/001-account-move/data-model.md` and `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T006 [P] Implement bounded ZIP entry streaming, manifest/hash validation, path and duplicate-entry rejection, format-version checks, and section schemas in `packages/features/account-move/format/BundleReader.ts`, `packages/features/account-move/format/manifestSchema.ts`, and `packages/features/account-move/format/sectionSchemas.ts`; enforce `Manifest.formatVersion`, `Manifest.source.instanceUrl`, `Manifest.sections`, and `Manifest.signature` rules from `specs/001-account-move/data-model.md` and the archive rules in `specs/001-account-move/contracts/bundle-format.md`.
- [ ] T007 [P] Implement the shared safe remote-fetch service for bundle links, media, signing-key documents, and Cal.com hosts in `packages/features/account-move/services/SafeFetchService.ts`; apply the URL, DNS, redirect, timeout, and streamed-byte constraints in `specs/001-account-move/contracts/account-move-api.md` and `specs/001-account-move/research.md`.
- [ ] T008 Implement durable export/import background task definitions and expiration cleanup in `packages/features/account-move/tasker/AccountMoveTasker.ts` and `packages/features/account-move/tasker/tasks.ts`; support resumable processing and seven-day export/30-day source retention from `specs/001-account-move/data-model.md`.
- [ ] T009 Implement server-side Account Move feature-flag guards and sanitized error mapping in `packages/features/account-move/services/AccountMoveAccessService.ts` and `packages/features/account-move/services/AccountMoveError.ts`; enforce the feature gate for all transfer operations per `specs/001-account-move/contracts/account-move-api.md`.

**Checkpoint**: Schema, private artifact handling, archive validation, safe retrieval, task execution, and feature gating are ready before story implementation.

---

## Phase 3: User Story 1 - Move an existing account (Priority: P1) 🎯 MVP

**Goal**: Let a signed-in account export its supported data and import a bundle into an existing account with preview, selected sections, durable reports, and safe retries.

**Independent Test**: Export an account containing profile settings, schedules, event types, apps, webhooks, images, and bookings; import selected sections into an existing account on a second instance; verify the target email remains unchanged, matching records update without duplication, reports show outcomes, booking links still resolve on the same domain, and the import produces no attendee messages, webhook deliveries, or new calendar events.

### Implementation for User Story 1

- [ ] T010 [P] [US1] Implement allow-listed profile, schedule, event-type, app, booking, webhook, and media export serialization in `packages/features/account-move/services/ExportBundleService.ts`; honor `Profile.email`, `Event Type and Translation.slug`, `Booking.uid`, and the canonical field rules for `Schedule and Availability`, `Connected App and Calendar Selection`, `Booking, Attendee, Answer, and Reference`, `Webhook Subscription`, and `Media Asset` in `specs/001-account-move/data-model.md`, plus source ownership and exclusions in `specs/001-account-move/spec.md`.
- [ ] T011 [US1] Implement streamed ZIP generation, manifest hashes, and signed source claims in `packages/features/account-move/services/ExportBundleService.ts` and `packages/features/account-move/format/BundleWriter.ts`; follow `specs/001-account-move/contracts/bundle-format.md` and ensure email-verification/role/locked claims are trusted only after signature validation per `specs/001-account-move/research.md`.
- [ ] T012 [US1] Implement one-current-export replacement, seven-day expiry, token hashing, deletion, and encrypted artifact cleanup in `packages/features/account-move/services/ExportLifecycleService.ts`; resolve `AccountMoveExport.userId`, `AccountMoveExport.artifactKey`, `AccountMoveExport.downloadTokenHash`, `AccountMoveExport.expiresAt`, `AccountMoveExport.sizeBytes`, `AccountMoveExport.status`, and `AccountMoveExport.failureSummary` from `specs/001-account-move/data-model.md`.
- [ ] T013 [P] [US1] Implement owner-scoped export creation, metadata, and deletion procedures in `packages/trpc/server/routers/viewer/accountMove/export.ts` following `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T014 [US1] Implement authenticated current-export download and unauthenticated token retrieval routes in `apps/web/app/api/account-move/exports/current/route.ts` and `apps/web/app/api/account-move/exports/[token]/route.ts`; enforce ownership, private no-store responses, token revocation, and expiry from `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T015 [US1] Implement bounded multipart upload and validated bundle-link intake routes in `apps/web/app/api/account-move/imports/file/route.ts` and `apps/web/app/api/account-move/imports/link/route.ts`; retain sources for 30 days and reject unsafe or unavailable sources per `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T016 [US1] Implement read-only import preview, validated section-selection confirmation, and `previewImport`/`confirmImport` procedures in `packages/features/account-move/services/ImportPreviewService.ts`, `packages/features/account-move/services/ImportSelectionService.ts`, and `packages/trpc/server/routers/viewer/accountMove/import.ts`; apply `AccountMoveImport.selectedSections`, `AccountMoveImport.formatVersion`, and `AccountMoveImport.summary` constraints from `specs/001-account-move/data-model.md` and expose no credential values per `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T017 [US1] Implement source-to-destination mapping and resumable profile, schedule, availability, event-type, translation, and media writes in `packages/features/account-move/services/ImportAccountDataService.ts`; enforce `Profile.email` retention, `Event Type and Translation.slug` matching/collision rules, `Schedule.sourceKey` and `Availability.eventTypeSourceKeys` mapping, and `Media Asset.archivePath`, `Media Asset.declaredMediaType`, `Media Asset.byteLength`, and `Media Asset.digest` validation from `specs/001-account-move/data-model.md`.
- [ ] T018 [US1] Implement compatible personal app credential restoration and calendar selections in `packages/features/account-move/services/ImportAppService.ts`; enforce `Connected App.appId`, `Connected App.credentialPayload`, `Calendar Selection.selectedCalendarId`, and `Calendar Selection.destinationCalendar` rules from `specs/001-account-move/data-model.md`, decrypt only during server processing, re-encrypt with destination keys, and report incompatible apps for reconnection as specified in `specs/001-account-move/research.md`.
- [ ] T019 [US1] Implement stable-UID booking, attendee, answer, and reference upserts in `packages/features/account-move/repositories/ImportedBookingRepository.ts` and `packages/features/account-move/services/ImportBookingService.ts`; enforce `Booking.uid`, `Booking.status`, `Booking.startTime`, `Booking.endTime`, `Booking.eventTypeSourceKey`, and `BookingReference` saved-reference association rules from `specs/001-account-move/data-model.md`, and bypass ordinary booking lifecycle hooks per `specs/001-account-move/plan.md`.
- [ ] T020 [US1] Implement disabled webhook creation and per-item outcome persistence in `packages/features/account-move/services/ImportWebhookService.ts` and `packages/features/account-move/repositories/ImportOutcomeRepository.ts`; enforce `Webhook Subscription.active` as disabled and resolve `AccountMoveImportItem.section`, `AccountMoveImportItem.sourceKey`, `AccountMoveImportItem.destinationKey`, `AccountMoveImportItem.outcome`, `AccountMoveImportItem.attemptCount`, and `AccountMoveImportItem.message` from `specs/001-account-move/data-model.md`.
- [ ] T021 [US1] Implement owner-authorized import status, list, report, and retry procedures in `packages/trpc/server/routers/viewer/accountMove/import.ts`; return sanitized step outcomes and enforce 30-day retry availability from `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T022 [P] [US1] Build the account-move settings page and export/import preview, section selection, progress, and report UI in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx` and `apps/web/modules/account-move/AccountMovePanel.tsx`; add all user-facing strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Existing users can complete a one-time export/import, inspect outcomes, and retry without duplicate data or booking side effects.

---

## Phase 4: User Story 2 - Create an account from a move bundle (Priority: P2)

**Goal**: Allow an eligible new user to create an account from a bundle, choose a password, and continue into imported bookings while safely handling duplicate or untrusted email claims.

**Independent Test**: With signup open and Account Move enabled, create an account from a valid bundle for a new email; verify account profile and imported data, then verify duplicate emails direct to sign-in and an absent, invalid, or unverifiable source signature requires normal email confirmation.

### Implementation for User Story 2

- [ ] T023 [P] [US2] Implement native bundle source-signature verification against the source HTTPS key document in `packages/features/account-move/services/SourceClaimVerificationService.ts`; accept trusted email verification only from a valid signature and use safe fallback behavior from `specs/001-account-move/contracts/bundle-format.md` and `specs/001-account-move/research.md`.
- [ ] T024 [US2] Implement import signup account creation using existing signup protections and `UserCreationService` in `apps/web/app/api/account-move/signup/route.ts`; require Account Move enabled and normal signup open, reject duplicate destination email, retain password choice, and bypass confirmation only for trusted signed claims per `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T025 [US2] Build the signup-by-import bundle/password flow and duplicate-email guidance in `apps/web/app/(use-page-wrapper)/signup/import/page.tsx` and `apps/web/modules/account-move/SignupImportForm.tsx`; add translated UI strings to `packages/i18n/locales/en/common.json`.
- [ ] T026 [US2] Bind successful signup imports to the created target user and route completion to bookings in `packages/features/account-move/services/SignupImportService.ts` and `apps/web/app/api/account-move/signup/route.ts`; apply profile, booking-page, and remaining selected bundle sections from `specs/001-account-move/spec.md` without importing self-service role or lock claims.

**Checkpoint**: A new user can create and enter an account from a bundle while the normal email-verification safeguards remain effective.

---

## Phase 5: User Story 3 - Onboard accounts as an instance admin (Priority: P2)

**Goal**: Let instance admins import many bundles as separate accounts and review independent progress, reports, and password setup instructions.

**Independent Test**: As an instance admin, submit 31 valid bundles and verify one account and report per bundle, signed role/locked claims are preserved only when trusted, password setup instructions are sent, and non-admin access to batch operations and instance-wide reports is denied.

### Implementation for User Story 3

- [ ] T027 [US3] Implement admin batch intake and per-bundle account creation orchestration in `packages/features/account-move/services/AdminBatchImportService.ts`; support at least 31 independent imports and enforce `AccountMoveBatch.startedByUserId`, `AccountMoveBatch.totalImports`, and `AccountMoveBatch.status` from `specs/001-account-move/data-model.md`.
- [ ] T028 [US3] Implement admin-only batch creation, listing, detail, and child retry procedures in `packages/trpc/server/routers/viewer/admin/accountMove.ts`; use `authedAdminProcedure`, recheck admin role on every read/retry, and return per-account sanitized reports per `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T029 [US3] Implement admin account provisioning with signed role/locked claim handling and password setup email dispatch in `packages/features/account-move/services/AdminAccountProvisioningService.ts`; only apply trusted source claims and create one target account per valid bundle according to `specs/001-account-move/spec.md` and `specs/001-account-move/research.md`.
- [ ] T030 [P] [US3] Build the admin batch submission, progress, and per-account report interface in `apps/web/app/(use-page-wrapper)/admin/account-move/page.tsx` and `apps/web/modules/account-move/AdminBatchImportTable.tsx`; add translated UI strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Admins can process and review multi-account imports; unauthorized users cannot access instance-wide actions or reports.

---

## Phase 6: User Story 4 - Move from Cal.com (Priority: P3)

**Goal**: Convert supported Cal.com data into the shared preview/import flow, report non-transferable connections, and discard the API key after source preparation.

**Independent Test**: Import from a Cal.com API v2 account with and without a custom host; verify supported profile, schedule, event-type, and booking data reaches preview, app connections are marked for reconnection, and the API key is not retained after either success or failure.

### Implementation for User Story 4

- [ ] T031 [P] [US4] Implement the version-pinned Cal.com API v2 adapter for profile, schedules, event types, and bookings in `packages/features/account-move/adapters/CalComApiAdapter.ts`; use per-resource version headers and normalize results to the native bundle schema per `specs/001-account-move/research.md`.
- [ ] T032 [US4] Implement Cal.com host validation, request-scoped API-key handling, conversion intake, and key disposal in `apps/web/app/api/account-move/imports/cal-com/route.ts` and `packages/features/account-move/services/CalComImportService.ts`; default to the standard host and apply safe-fetch protections from `specs/001-account-move/contracts/account-move-api.md`.
- [ ] T033 [US4] Add reconnect-required outcomes for Cal.com app connections and sanitized preparation failures in `packages/features/account-move/services/CalComImportService.ts`; ensure the common import report identifies unavailable apps and never retains the supplied key per `specs/001-account-move/spec.md`.
- [ ] T034 [P] [US4] Add the Cal.com API key, optional instance address, and preparation status UI to `apps/web/modules/account-move/CalComImportForm.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx`; add translated strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Cal.com users can prepare supported data for the same preview and import path without durable API-key storage.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete operational safety and user-facing consistency across the four stories.

- [ ] T035 [P] Add a public source signing-key document route and key rotation configuration in `apps/web/app/.well-known/account-move-keys.json/route.ts` and `packages/features/account-move/services/SourceSigningKeyService.ts` according to `specs/001-account-move/contracts/bundle-format.md`.
- [ ] T036 Review all Account Move routes, tRPC procedures, serializers, and logs for feature gating, owner/admin authorization, secret redaction, and bounded remote/archive processing in `apps/web/app/api/account-move/`, `packages/trpc/server/routers/viewer/accountMove/`, and `packages/features/account-move/` using `specs/001-account-move/contracts/account-move-api.md` as the security checklist.
- [ ] T037 Validate the documented export, retry, signup, admin batch, Cal.com, and hostile-input workflows against `specs/001-account-move/quickstart.md`; record implementation gaps in the relevant feature files before declaring the feature ready.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 establish package and archive tooling; T002 requires the repository's dependency approval gate to be satisfied during implementation.
- **Foundational (Phase 2)**: Depends on setup and blocks all story work. T004, T006, and T007 can proceed in parallel after T001; T003 establishes the persistence schema for T005 and T008.
- **User stories (Phases 3–6)**: Depend on the foundation. Stories 1, 2, and 3 use native bundle infrastructure; Story 4 uses the shared safe-fetch and import pipeline. Story 2 and Story 3 rely on Story 1's import application services for the remaining bundle sections.
- **Polish (Phase 7)**: Depends on relevant story routes and services being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; delivers the MVP export and existing-account import flow.
- **User Story 2 (P2)**: Starts after Phase 2 and reuses Story 1 bundle validation and import services; finish Story 1's shared import application tasks before signup integration.
- **User Story 3 (P2)**: Starts after Phase 2 and reuses Story 1 import processing and reporting; finish shared import application tasks before admin account provisioning.
- **User Story 4 (P3)**: Starts after Phase 2 and normalizes into Story 1's preview/import pipeline; it can be developed independently once that pipeline contract is available.

### Within Each User Story

- Story 1: export serialization precedes packaging/lifecycle; upload/link preparation precedes preview; confirmation precedes section writes; reports and retries use persisted outcomes.
- Story 2: source claim verification precedes signup account creation; successful account creation precedes applying the remaining import and completion routing.
- Story 3: batch intake/provisioning precedes report UI; all administrative reads and retries recheck role.
- Story 4: adapter normalization precedes shared preview; API-key disposal is guaranteed on both successful and failed preparation.

### Parallel Opportunities

- T004, T006, and T007 are independent foundational work after package scaffolding.
- T010 and T013 can be developed independently; export persistence and token route work follows their corresponding service/procedure contracts.
- T023 and the Story 1 UI task T022 are independent once the bundle contract is stable.
- Story 2 and Story 3 UI work can proceed in parallel with their backend tasks after shared import interfaces settle.
- T031 and T034 can proceed in parallel after the common Cal.com intake contract is agreed.

## Parallel Example: User Story 1

```text
Task T010: Implement allow-listed bundle serialization in packages/features/account-move/services/ExportBundleService.ts
Task T013: Implement owner-scoped export procedures in packages/trpc/server/routers/viewer/accountMove/export.ts
Task T022: Build the account-move settings UI in apps/web/modules/account-move/AccountMovePanel.tsx
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete User Story 1 export, existing-account import, preview, reporting, and safe retry work.
3. Validate Story 1's independent criterion and quickstart Scenarios A and B.
4. Deliver the core one-time Cal.diy-to-Cal.diy move before signup, bulk onboarding, or Cal.com conversion.

### Incremental Delivery

1. Add Story 1 for account export and existing-account import.
2. Add Story 2 for signup from a bundle, using trusted email evidence only.
3. Add Story 3 for admin batch onboarding with per-account outcomes.
4. Add Story 4 for Cal.com API conversion through the shared importer.
5. Complete cross-cutting signing-key publication and security review.

## Notes

- `[P]` identifies tasks that can proceed in parallel without editing the same file or depending on incomplete work.
- Data-model constraint citations identify the canonical field or entity rules; tasks should implement those rules rather than duplicating them as new requirements.
- One-time import/export must not introduce ongoing synchronization, per `specs/001-account-move/spec.md` FR-028.
