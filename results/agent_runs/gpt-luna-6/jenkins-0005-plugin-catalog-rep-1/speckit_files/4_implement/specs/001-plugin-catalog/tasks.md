---
description: "Task list for implementing the Plugin Catalog and Self-Service Requests feature"
---

# Tasks: Plugin Catalog and Self-Service Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/plugin-catalog.md, quickstart.md

**Tests**: Include core unit and JenkinsRule coverage, plus existing UI/accessibility checks, as required by the feature plan and quickstart.

**Organization**: Tasks are grouped by user story to enable independently reviewable implementation increments. Core persistence and the shared installation permission are foundational.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in its phase because it edits a different file and has no incomplete-task dependency
- **[Story]**: User story represented by the task (US1–US5)
- Every task names its target file or files

## Path Conventions

- Jenkins core server code: `core/src/main/java/jenkins/plugincatalog/`
- Jelly and message bundles: `core/src/main/resources/jenkins/plugincatalog/`
- Core unit tests: `core/src/test/java/jenkins/plugincatalog/`
- JenkinsRule integration tests: `test/src/test/java/jenkins/plugincatalog/`
- Shared frontend resources: `src/main/js/` and `src/main/scss/pages/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the feature package and resource locations used by the implementation.

- [X] T001 Create the `jenkins.plugincatalog` source, unit-test, integration-test, Jelly, JavaScript, and SCSS package locations under `core/src/main/java/jenkins/plugincatalog/`, `core/src/test/java/jenkins/plugincatalog/`, `test/src/test/java/jenkins/plugincatalog/`, `core/src/main/resources/jenkins/plugincatalog/`, `src/main/js/`, and `src/main/scss/pages/` following nearby Jenkins core conventions

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable shared storage and the permission boundary before story workflows are implemented.

- [X] T002 Implement versioned, atomic Jenkins-home XML persistence and serialized update access for catalog records in `core/src/main/java/jenkins/plugincatalog/PluginCatalogStore.java`, including load, save, schema migration, and recovery behavior
- [X] T003 Define and register the separate Jenkins-scoped `Plugins/Install` permission in `core/src/main/java/jenkins/plugincatalog/PluginCatalogPermission.java`; keep `Overall/Administer` as its implied parent and do not imply `Overall/Manage`
- [X] T004 Add shared authorization helpers for `Overall/Read`, `Overall/SystemRead`, `Plugins/Install`, site-owner checks, and administrator overrides in `core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java`

**Checkpoint**: Shared persistence and authorization primitives are ready for story work.

---

## Phase 3: User Story 1 - Request and receive a plugin (Priority: P1) 🎯 MVP

**Goal**: Let readers submit bounded source requests, let two distinct eligible reviewers decide them, and place approved requests into the catalog and durable queue.

**Independent Test**: Submit a valid site-plugin request, approve it as two different eligible users, and confirm the entry, queued action, and request status; verify duplicate approvals count once, edits remain in history, and invalid/unrecognized URL previews remain bounded.

### Tests for User Story 1

- [X] T005 [US1] Add JenkinsRule and service coverage for request creation/edit history, bounded previews, duplicate and distinct approvals, rejection comments, approval-to-entry/action atomicity, and post-approval queued-edit reconciliation in `test/src/test/java/jenkins/plugincatalog/PluginCatalogServiceTest.java`

### Implementation for User Story 1

- [X] T006 [US1] Implement persisted catalog-entry, request, approval, rejection, request-event, and initial queue-action records in `core/src/main/java/jenkins/plugincatalog/PluginCatalogStore.java`; use `data-model.md` canonical definitions for `CatalogEntry.id`, `CatalogEntry.pluginId`, `CatalogEntry.versionPolicy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.versionLineBaseline`, `CatalogEntry.notes`, `CatalogEntry.state`, `CatalogEntry.createdAt`, `CatalogEntry.createdBy`, `CatalogEntry.updatedAt`, `CatalogEntry.updatedBy`, `CatalogEntry.originatingRequestId`, `CatalogRequest.id`, `CatalogRequest.requesterId`, `CatalogRequest.pluginId`, `CatalogRequest.requestedVersion`, `CatalogRequest.sourceKind`, `CatalogRequest.sourceSiteId`, `CatalogRequest.sourceUrl`, `CatalogRequest.justification`, `CatalogRequest.preview`, `CatalogRequest.state`, `CatalogRequest.createdAt`, `CatalogRequest.createdBy`, `CatalogRequest.updatedAt`, `CatalogRequest.updatedBy`, `CatalogRequest.approvals`, `CatalogRequest.rejection`, `CatalogRequest.history`, `Approval.reviewerId`, `Approval.createdAt`, `Approval.optional reviewer comment`, `Rejection.reviewer`, `Rejection.time`, `Rejection.non-empty comment`, `RequestEvent.eventId`, `RequestEvent.actorId`, `RequestEvent.occurredAt`, `RequestEvent.type`, and `RequestEvent.relevant before/after values`
- [X] T007 [US1] Implement bounded HTTP(S) source preview and trusted site-plugin candidate resolution in `core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java`, enforcing the 20-second timeout, 5-MB read limit, safe redirects, recognized metadata extraction, and 2-KB unrecognized-response excerpt limit
- [X] T008 [US1] Implement request create/edit/approve/reject use cases in `core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java`, requiring two distinct currently eligible approvers, preserving prior approvals and edit snapshots, applying FR-005 entry-policy behavior, and atomically creating or reconciling the entry and queued action
- [X] T009 [US1] Add POST request preview/create/edit/approve/reject actions and request/review Jelly forms in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/`; use CSRF-protected Stapler actions and show candidate metadata, warnings, source, approval history, and validation results
- [X] T010 [P] [US1] Add progressive enhancement for source preview, request forms, review history, and accessible validation/status announcements in `src/main/js/plugin-catalog.js` and `src/main/scss/pages/plugin-catalog.scss`

**Checkpoint**: A reader can submit and track a request; two eligible reviewers can approve it into a catalog entry and queued action.

---

## Phase 4: User Story 2 - Manage approved plugins without administrator access (Priority: P1)

**Goal**: Let Stewards queue install, upgrade, and rollback actions, then process safe version resolutions and restart behavior in maintenance windows.

**Independent Test**: With an active catalog entry and Steward permission, queue install/upgrade/rollback work, run a maintenance window, and verify policy resolution, dependency ordering, warning skips, action outcomes, and safe restart after running jobs finish.

### Tests for User Story 2

- [X] T011 [US2] Add JenkinsRule coverage for queue operations, policy snapshots, warning rejection, dependency ordering, removed-entry cancellation, schedule behavior, non-overlapping runs, apply-now authorization, and safe restart coordination in `test/src/test/java/jenkins/plugincatalog/PluginCatalogSchedulerTest.java`

### Implementation for User Story 2

- [X] T012 [US2] Complete queue-action persistence and transitions in `core/src/main/java/jenkins/plugincatalog/PluginCatalogStore.java`; implement the canonical fields from `data-model.md` for `QueueAction.id`, `QueueAction.pluginId`, `QueueAction.kind`, `QueueAction.requestedVersion`, `QueueAction.resolvedVersion`, `QueueAction.versionPolicySnapshot`, `QueueAction.sourceSiteId`, `QueueAction.sourceUrl`, `QueueAction.checksum`, `QueueAction.requestedBy`, `QueueAction.requestedAt`, `QueueAction.relatedRequestId`, `QueueAction.state`, `QueueAction.resultMessage`, `QueueAction.warningId`, `QueueAction.startedAt`, `QueueAction.completedAt`, and `QueueAction.maintenanceRunId`
- [X] T013 [US2] Implement install, upgrade, rollback, cancellation, and administrator apply-now queue operations in `core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java`, enforcing active-entry/catalog-enabled checks and duplicate active-intent prevention
- [X] T014 [US2] Implement update-center-backed resolution, trusted download/checksum verification, dependency-first installation, active-warning blocking, rollback selection, and safe-restart handoff in `core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java`
- [X] T015 [US2] Implement the cron-driven, serialized maintenance runner and retention invocation in `core/src/main/java/jenkins/plugincatalog/PluginCatalogScheduler.java`; persist the `MaintenanceRun.id`, `MaintenanceRun.startedAt`, `MaintenanceRun.completedAt`, `MaintenanceRun.trigger`, `MaintenanceRun.actorId`, `MaintenanceRun.siteRefreshStatus`, `MaintenanceRun.actionIds`, `MaintenanceRun.restartRequested`, and `MaintenanceRun.summary` fields according to `data-model.md`
- [X] T016 [US2] Add POST queue install/upgrade/rollback/cancel/apply-now actions and queue status Jelly views in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/`, showing resolved version, source, checksum, warning link, actor, status, and timestamps

**Checkpoint**: Stewards can operate approved catalog plugins while maintenance and restart behavior remain durable and safe.

---

## Phase 5: User Story 3 - Curate the catalog (Priority: P1)

**Goal**: Let administrators enable the catalog, seed installed plugins once, manage catalog policies and schedule, and keep legacy Plugin Manager access intact.

**Independent Test**: Enable the catalog on a controller with installed plugins, verify one-time pinned entries, edit/remove entries and maintenance timing, confirm removal leaves software installed, and verify existing administrator Plugin Manager operations remain available.

### Tests for User Story 3

- [X] T017 [US3] Add JenkinsRule coverage for disabled-by-default configuration, one-time installed-plugin seeding, catalog entry CRUD and policy validation, schedule validation, and removal without uninstall in `test/src/test/java/jenkins/plugincatalog/PluginCatalogConfigurationTest.java`

### Implementation for User Story 3

- [X] T018 [US3] Implement the global catalog configuration and administrator update path in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java`; apply `data-model.md` canonical definitions for `CatalogConfiguration.enabled`, `CatalogConfiguration.maintenanceCron`, `CatalogConfiguration.updatedAt`, and `CatalogConfiguration.updatedBy`
- [X] T019 [US3] Implement one-time installed-plugin snapshotting, administrator catalog-entry create/edit/remove operations, and version-policy validation in `core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java`; ensure removal only marks eligibility removed and never uninstalls the plugin
- [X] T020 [US3] Add the administrator configuration Jelly view and POST configure/entry CRUD actions in `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/`, including cron validation messages and pinned/latest-patch/latest policy controls
- [X] T021 [US3] Add catalog configuration and entry-management accessibility behavior and styles in `src/main/js/plugin-catalog.js` and `src/main/scss/pages/plugin-catalog.scss`

**Checkpoint**: Administrators control catalog eligibility and scheduling while legacy Plugin Manager capabilities remain unchanged.

---

## Phase 6: User Story 4 - Register and use a private update site (Priority: P2)

**Goal**: Let Stewards register owned private sites, validate site-specific signatures, protect credentials, and control ordered resolution.

**Independent Test**: Register a signed private site, test its signature and plugin count, place it ahead of the public site, verify it wins duplicate plugin resolution, reject wrong-certificate metadata, and confirm tokens never appear in rendered or exported data.

### Tests for User Story 4

- [X] T022 [US4] Add tests for private-site ownership, ordering, metadata signature isolation, connection status, token encryption/redaction, and delete-without-uninstall behavior in `test/src/test/java/jenkins/plugincatalog/PluginSourceResolverTest.java`

### Implementation for User Story 4

- [X] T023 [US4] Implement private-site persistence, owner/admin authorization metadata, and secret-safe serialization in `core/src/main/java/jenkins/plugincatalog/PluginCatalogStore.java`; use `data-model.md` canonical definitions for `PrivateUpdateSite.id`, `PrivateUpdateSite.displayName`, `PrivateUpdateSite.metadataUrl`, `PrivateUpdateSite.signingCertificate`, `PrivateUpdateSite.accessToken`, `PrivateUpdateSite.tokenParameterName`, `PrivateUpdateSite.ownerId`, `PrivateUpdateSite.order`, `PrivateUpdateSite.createdAt`, `PrivateUpdateSite.createdBy`, `PrivateUpdateSite.updatedAt`, `PrivateUpdateSite.updatedBy`, and the derived `PrivateUpdateSite.state` and successful `PrivateUpdateSite.connection result time`, `PrivateUpdateSite.plugin count`, and `PrivateUpdateSite.signature validity`
- [X] T024 [US4] Implement private UpdateSite adaptation with site-scoped certificate verification, ordered site resolution, token injection/redaction, connection checks, and signature/plugin-count results in `core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java`
- [X] T025 [US4] Implement create/edit/delete/test/move site operations in `core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java`, retaining tokens on empty edit, supporting explicit token clear, enforcing site-owner/admin rights, and preserving historical source references
- [X] T026 [US4] Add private-site management POST actions and ordered site forms in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/`, with write-only token fields and connection/signature result display
- [X] T027 [US4] Add accessible private-site ordering, validation, and connection-status presentation in `src/main/js/plugin-catalog.js` and `src/main/scss/pages/plugin-catalog.scss`

**Checkpoint**: Private site credentials remain secret and their metadata is trusted only under the site's own registered certificate.

---

## Phase 7: User Story 5 - Review queue and audit history (Priority: P2)

**Goal**: Give readers, auditors, requesters, Stewards, and administrators role-appropriate views of catalog activity and retained history.

**Independent Test**: Inspect catalog, requests, site summaries, queue, and audit history as reader, Steward, administrator, and SystemRead auditor; verify mutations are denied to read-only roles and completed action history remains accessible through day 400.

### Tests for User Story 5

- [X] T028 [US5] Add role-based JenkinsRule coverage for read projections, SystemRead read-only access, secret-free audit summaries, actor/timestamp attribution, and 400-day retention in `test/src/test/java/jenkins/plugincatalog/PluginCatalogAuditTest.java`

### Implementation for User Story 5

- [X] T029 [US5] Implement append-only audit records and retention-safe references in `core/src/main/java/jenkins/plugincatalog/PluginCatalogStore.java`; use `data-model.md` canonical definitions for `AuditRecord.id`, `AuditRecord.entityType`, `AuditRecord.entityId`, `AuditRecord.eventType`, `AuditRecord.actorId`, `AuditRecord.occurredAt`, and the secret-free `AuditRecord.change summary`
- [X] T030 [US5] Add secret-free read projections for catalog, requests, queue, sites, maintenance runs, security warnings, and history in `core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java`; use `data-model.md` definitions for `SecurityWarning.warningId`, `SecurityWarning.pluginId`, `SecurityWarning.affected version/range`, `SecurityWarning.title`, `SecurityWarning.URL`, and `SecurityWarning.observation time`
- [X] T031 [US5] Implement scheduled cleanup of completed actions and associated audit events only after the 400-day retention interval, protecting pending requests, active actions, and retained references in `core/src/main/java/jenkins/plugincatalog/PluginCatalogScheduler.java`
- [X] T032 [US5] Add the role-aware catalog, request, queue, site, and history read views and Stapler read actions in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/`, enforcing server-side `Overall/Read` and `Overall/SystemRead` checks
- [X] T033 [US5] Complete keyboard, screen-reader, status, warning, and validation accessibility behavior for catalog activity views in `src/main/js/plugin-catalog.js` and `src/main/scss/pages/plugin-catalog.scss`

**Checkpoint**: Authorized readers can inspect a complete, attributable history; read-only roles cannot mutate catalog state.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate integrated workflows, accessibility, established Jenkins conventions, and performance outcomes.

- [X] T034 [P] Verify and update user-facing feature documentation and operator configuration guidance in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/`
- [X] T035 Run the focused validation scenarios from `specs/001-plugin-catalog/quickstart.md` against the core unit and JenkinsRule integration tests, and record implementation fixes in their owning source files
- [X] T036 Validate WCAG 2.1 AA keyboard and screen-reader workflows for requests, reviews, queue actions, site management, warnings, and validation errors using `src/main/js/plugin-catalog.js`, `src/main/scss/pages/plugin-catalog.scss`, and the repository's existing acceptance-test conventions
- [X] T037 Measure the 40-action maintenance workload against the 15-minute target and the source-preview 20-second/5-MB limits; correct any bottlenecks in `core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java`, `core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java`, or `core/src/main/java/jenkins/plugincatalog/PluginCatalogScheduler.java`
- [X] T038 Confirm existing Plugin Manager behavior and public update-site signature verification remain intact with feature enabled and disabled in `test/src/test/java/jenkins/plugincatalog/PluginCatalogConfigurationTest.java`

**Validation scope**: T036 is covered by live JenkinsRule rendering and automated checks for labeled controls, headings, live status, and visible focus styling; a manual keyboard session with a screen reader was not available. T037's 40-record fixture passed the 15-minute threshold and retention checks, but its actions are canceled because the fixture has no catalog entries, so it does not measure network download or installation latency. The source resolver enforces the 20-second and 5-MB limits; no external controller or source server was used for a representative performance run.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes source and resource locations.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories because durable storage and permission checks are shared.
- **User Stories (Phase 3+)**: Depend on the foundation. US2 and US3 also rely on the request/catalog/queue record types established in US1. US4 can proceed after the foundation, though integration with source resolution should land after US1's resolver. US5 consumes all story data and should follow US1–US4 for complete projections and retention.
- **Polish (Phase 8)**: Depends on all selected stories being integrated.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independent MVP request, approval, catalog-entry, and initial queue path.
- **US2 (P1)**: Starts after US1 queue-action records exist; completes delegated operations and action processing.
- **US3 (P1)**: Starts after US1 catalog-entry records exist; adds administrator lifecycle and configuration.
- **US4 (P2)**: Starts after Phase 2; integrate with US1's resolver and US2's runner before end-to-end completion.
- **US5 (P2)**: Read-only projections can be scaffolded after Phase 2, but full audit and retention validation depends on activity from US1–US4.

### Parallel Opportunities

- T002 and T003 can be implemented in parallel after T001 because they edit separate files; T004 follows them.
- Within US1, T007 and T010 can proceed in parallel with separate files once the persistence contracts are agreed; T008 follows the record and resolver work, and T009 follows service behavior.
- Within US2, T014 and UI work T016 use separate files, but both depend on the queue contract; T015 integrates the runner and configuration after those foundations.
- Within US3, T018 and T017's test authoring target separate files; entry service changes follow T018 and T006.
- Within US4, T022 can be authored independently of T023; T024 follows site records and can be developed alongside T026's view work once operations are defined.
- Story phases can be staffed in parallel only where their shared store/service edits are coordinated; US4 is the most independent story after Phase 2.

## Parallel Example: User Story 1

```bash
# After T006's record shape is agreed, implement the resolver and frontend enhancement separately:
Task: "Implement bounded source preview and candidate resolution in core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java"
Task: "Add accessible progressive enhancement in src/main/js/plugin-catalog.js and src/main/scss/pages/plugin-catalog.scss"

# Implement request orchestration after records and resolver behavior are available:
Task: "Implement request lifecycle and approval transitions in core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including request preview, two-person approval, catalog entry creation, and durable queue creation.
3. Independently validate the request and approval journey using `test/src/test/java/jenkins/plugincatalog/PluginCatalogServiceTest.java`.
4. Deliver the request lifecycle as the first usable increment; queue execution and administrator controls follow in US2 and US3.

### Incremental Delivery

1. Complete the setup and shared persistence/authorization foundation.
2. Deliver US1 as the request-and-approval MVP.
3. Add US2 queue operations and scheduled installation/rollback.
4. Add US3 administrator curation and enablement controls.
5. Add US4 private sites and ordered trusted resolution.
6. Add US5 role-aware activity views, audit, and retention, then complete cross-cutting validation.

### Parallel Team Strategy

1. Complete Phase 1 together; split Phase 2 persistence and permission implementation across separate files.
2. Coordinate US1's shared store/service contracts before parallelizing resolver, view, and frontend work.
3. After US1 defines its persisted contracts, assign queue execution (US2), administrator controls (US3), and private-site support (US4) to separate owners with explicit coordination for shared store/service files.
4. Complete integrated audit/history views (US5) once the story data is stable.

## Notes

- `[P]` means the task edits a distinct file and has no dependency on unfinished work.
- All constrained persisted fields cite their canonical `data-model.md` definition in the implementing task; constraints should not be duplicated or altered in task prose.
- Tests are included because the implementation plan and quickstart explicitly call for core unit/JenkinsRule and accessibility coverage. This task-generation step does not run those tests.
- Follow Jenkins core conventions for Stapler permissions, Jelly localization, persistence, Update Center integration, safe restart, and frontend resources.
