---

description: "Task list for job bundle promotion"
---

# Tasks: Job Bundle Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: No test tasks are included because the feature specification does not explicitly request test implementation. Each story has an independent test criterion below, and implementation should follow the scenarios in quickstart.md.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because the files differ and there is no dependency on unfinished tasks
- **[Story]**: User story served by the task (US1–US5)
- Each task names the target file or files in `core/`.

## Path Conventions

- Jenkins core production Java: `core/src/main/java/jenkins/promotion/`
- Promotion UI resources: `core/src/main/resources/jenkins/promotion/`
- HTTP and Stapler adapters: `core/src/main/java/jenkins/promotion/web/`
- Server-side CLI commands: `core/src/main/java/jenkins/promotion/cli/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature package and user-facing message resources in Jenkins core.

- [X] T001 [P] Document the promotion package purpose and subpackage layout in `core/src/main/java/jenkins/promotion/package-info.java`
- [X] T002 [P] Add promotion UI labels and safe user-facing error message keys in `core/src/main/resources/jenkins/promotion/Messages.properties`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement generic item-group support, permission checks, shared models, persistence, and the preview/apply engine required by the stories.

**⚠️ CRITICAL**: Complete this phase before implementing user story behavior.

- [X] T003 Define the generic promotion-container capability for child enumeration, supported types, destination-native creation, settings persistence, and owner checks in `core/src/main/java/jenkins/promotion/PromotionContainer.java`
- [X] T004 [P] Implement reusable current-user checks for source read, destination create/configure, container configure, and item read operations in `core/src/main/java/jenkins/promotion/security/PromotionPermissions.java`
- [X] T005 [P] Implement controller identity and source-link models, including validation and confidential credential references, in `core/src/main/java/jenkins/promotion/model/ControllerIdentity.java` and `core/src/main/java/jenkins/promotion/model/SourceControllerLink.java`; cite canonical fields from `data-model.md`: `Controller Identity.controllerId`, `Controller Identity.displayName`, `Controller Identity.rootUrl`, `Controller Identity.protocolVersion`, `Controller Identity.publicKeyFingerprint`, `Source Controller Link.linkId`, `Source Controller Link.localContainerId`, `Source Controller Link.peerControllerId`, `Source Controller Link.peerRootUrl`, `Source Controller Link.approvedSourceRoots`, `Source Controller Link.credentialRef`, `Source Controller Link.createdBy`, `Source Controller Link.acceptedBy`, `Source Controller Link.createdAt`, `Source Controller Link.acceptedAt`, `Source Controller Link.state`
- [X] T006 [P] Implement preview and per-item result models with outcome enums, digests, expiry, redacted differences, and compatibility findings in `core/src/main/java/jenkins/promotion/model/PromotionPreview.java` and `core/src/main/java/jenkins/promotion/model/PromotionItemResult.java`; cite canonical fields from `data-model.md`: `Promotion Preview.previewId`, `Promotion Preview.destinationContainerId`, `Promotion Preview.source`, `Promotion Preview.createdBy`, `Promotion Preview.createdAt`, `Promotion Preview.expiresAt`, `Promotion Preview.itemListDigest`, `Promotion Preview.contentDigest`, `Promotion Preview.items[].path`, `Promotion Preview.items[].type`, `Promotion Preview.items[].outcome`, `Promotion Preview.items[].differences`, `Promotion Preview.items[].missingPlugins`, `Promotion Preview.items[].missingCredentialIds`, `Promotion Preview.items[].unmatchedLabels`, `Promotion Preview.items[].warnings`
- [X] T007 [P] Implement administrator settings and validated defaults for maximum bundle size, staging retention, and request expiry in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java`; cite canonical fields from `data-model.md`: `Promotion Settings.maximumBundleBytes`, `Promotion Settings.stagingRetention`, `Promotion Settings.requestExpiry`
- [X] T008 Implement bounded encrypted staging storage and scheduled cleanup for bundle snapshots and previews under `JENKINS_HOME` in `core/src/main/java/jenkins/promotion/service/PromotionStagingStore.java`
- [X] T009 Implement shared preview orchestration to normalize source records, compare destination items, redact diffs, and report missing plugins, credential IDs, and unmatched labels in `core/src/main/java/jenkins/promotion/service/PromotionPreviewService.java`
- [X] T010 Implement transactional apply with digest and permission rechecks, stable path locks, in-place XML updates, destination-native creation, before-state snapshots, and compensating rollback in `core/src/main/java/jenkins/promotion/service/PromotionApplyService.java`
- [X] T011 Implement the shared service facade used by web and CLI adapters for export, preview, apply, requests, and history in `core/src/main/java/jenkins/promotion/service/PromotionService.java`

**Checkpoint**: Shared models, staging, authorization, preview, and transactional apply are ready for story work.

---

## Phase 3: User Story 1 - Promote a job between linked controllers (Priority: P1) 🎯 MVP

**Goal**: Select an item from an already trusted source link, preview changes, and apply them while retaining destination runtime data.

**Independent Test**: With two controllers and an active source link, promote a source job that already exists at the destination. The preview reports create/update/unchanged results and compatibility findings; after applying, the job configuration is updated while its destination build history, next build number, and workspace remain. An unreachable source or missing item produces an actionable error and no destination changes.

### Implementation for User Story 1

- [X] T012 [P] [US1] Implement bounded outbound calls to the fixed linked-source browse and export protocol endpoints using Jenkins proxy configuration, TLS validation, redirect rejection, and context-path-aware URLs in `core/src/main/java/jenkins/promotion/transport/PromotionSourceClient.java`
- [X] T013 [US1] Implement active-link item browsing and selected-item retrieval with source-root and current source permission enforcement in `core/src/main/java/jenkins/promotion/service/LinkedPromotionService.java`
- [X] T014 [P] [US1] Add Stapler actions for browsing linked items, generating a preview, and applying a reviewed preview through `PromotionService` in `core/src/main/java/jenkins/promotion/web/PromotionAction.java`
- [X] T015 [P] [US1] Add preview and linked-item browser views with create/update/unchanged summaries, redacted differences, and compatibility warnings in `core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly` and `core/src/main/resources/jenkins/promotion/PromotionAction/preview.jelly`
- [X] T016 [P] [US1] Implement HTTP handlers for linked item browsing, linked export retrieval, and preview creation in `core/src/main/java/jenkins/promotion/web/PromotionApi.java`
- [X] T017 [P] [US1] Map source unreachable, unavailable item, stale preview, and apply failure outcomes to actionable UI and API responses without exposing configuration or secrets in `core/src/main/java/jenkins/promotion/web/PromotionErrors.java`

**Checkpoint**: A destination user can complete the linked preview-and-promote workflow and verify existing destination job state is retained.

---

## Phase 4: User Story 2 - Export and import a portable bundle (Priority: P1)

**Goal**: Export visible jobs and folders to a portable archive, protect transferable secrets, and preview/import nested content without deleting destination-only items.

**Independent Test**: Export a folder with nested jobs and secret values, inspect the bundle without revealing those values, then import it to another controller with the passphrase. The preview includes visible nested paths, credential/plugin findings, and partial-export status where needed; successful import re-protects secrets for the destination, and destination-only items remain unchanged.

### Implementation for User Story 2

- [X] T018 [P] [US2] Implement versioned bundle manifest and item metadata models, including relative paths, source/export metadata, plugin references, credential IDs, secret-envelope metadata, and integrity data, in `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java`; cite canonical fields from `data-model.md`: `Bundle.formatVersion`, `Bundle.items[].relativePath`, `Bundle.bundleId`, `Bundle.sourceController`, `Bundle.exporter`, `Bundle.exportedAt`, `Bundle.items`, `Bundle.pluginVersions`, `Bundle.credentialIds`, `Bundle.secretEnvelope`, `Bundle.integrity`

- [X] T019 [P] [US2] Implement permission-filtered traversal of jobs and nested item groups, normalized item config extraction, item type recording, and partial-export reporting in `core/src/main/java/jenkins/promotion/bundle/PromotionBundleExporter.java`
- [X] T020 [P] [US2] Implement a registry for recognized `hudson.util.Secret` configuration values and passphrase-based authenticated encryption for the separate secret payload in `core/src/main/java/jenkins/promotion/security/BundleSecretCodec.java`
- [X] T021 [P] [US2] Implement versioned ZIP writing and validation for manifest integrity, normalized paths, duplicate entries, supported item types, compressed/expanded size, and malformed archives in `core/src/main/java/jenkins/promotion/bundle/PromotionBundleCodec.java`
- [X] T022 [US2] Implement import normalization that restores secrets as destination-local `Secret` values, excludes credentials-store values, and preserves bundle-relative paths in `core/src/main/java/jenkins/promotion/bundle/PromotionBundleImporter.java`
- [X] T023 [P] [US2] Add UI and HTTP operations for permission-checked bundle export, bundle preview, passphrase input, and preview application in `core/src/main/java/jenkins/promotion/web/PromotionBundleAction.java` and `core/src/main/java/jenkins/promotion/web/PromotionApi.java`
- [X] T024 [P] [US2] Implement the `promotion-export` and `promotion-inspect` server-side CLI commands with streamed bundle I/O, non-echoing passphrase input, and redacted output in `core/src/main/java/jenkins/promotion/cli/PromotionExportCommand.java` and `core/src/main/java/jenkins/promotion/cli/PromotionInspectCommand.java`
- [X] T025 [P] [US2] Implement the `promotion-import` CLI command with preview-only default behavior, optional apply, destination permission rechecks, and protected-folder request behavior in `core/src/main/java/jenkins/promotion/cli/PromotionImportCommand.java`

**Checkpoint**: Portable export, inspect, preview, and import work across controllers with safe secret transfer and all-or-restore behavior.

---

## Phase 5: User Story 3 - Request and approve changes to a protected folder (Priority: P2)

**Goal**: Hold changes targeting protected folders for second-person approval, support refreshing open linked requests, apply current approved content, and expire old requests.

**Independent Test**: Protect a destination folder, open a request as user A, and verify no item changes occur. Refresh its preview after a source update, reject self-approval, then approve as user B with folder configure permission. Apply current linked content only when the reviewed item list is unchanged; after seven days the request cannot be applied.

### Implementation for User Story 3

- [X] T026 [P] [US3] Implement the promotion request model and legal state transitions, including expiry and approval metadata, in `core/src/main/java/jenkins/promotion/model/PromotionRequest.java`; cite canonical fields from `data-model.md`: `Promotion Request.requestId`, `Promotion Request.destinationContainerId`, `Promotion Request.sourceType`, `Promotion Request.sourceReference`, `Promotion Request.requesterId`, `Promotion Request.requestedAt`, `Promotion Request.itemListDigest`, `Promotion Request.reviewDigest`, `Promotion Request.preview`, `Promotion Request.approverId`, `Promotion Request.approvedAt`, `Promotion Request.expiresAt`, `Promotion Request.state`, `Promotion Request.lastFailure`

- [X] T027 [P] [US3] Implement folder and ancestor protection lookup and persisted protected-folder settings through `PromotionContainer` in `core/src/main/java/jenkins/promotion/service/PromotionProtectionService.java`
- [X] T028 [P] [US3] Implement durable request storage, permission-filtered listing, expiry transitions, and request cleanup in `core/src/main/java/jenkins/promotion/service/PromotionRequestStore.java`
- [X] T029 [US3] Implement protected import handling that creates an OPEN request with the reviewed bundle snapshot or linked-source reference and never applies immediately in `core/src/main/java/jenkins/promotion/service/PromotionRequestService.java`
- [X] T030 [US3] Implement requester refresh for OPEN linked-source requests and approval/apply for a different authorized user, including atomic state transitions and approved-list revalidation in `core/src/main/java/jenkins/promotion/service/PromotionApprovalService.java`
- [X] T031 [P] [US3] Add folder protection controls and request list/detail/refresh/approve UI actions in `core/src/main/java/jenkins/promotion/web/PromotionRequestAction.java` and `core/src/main/resources/jenkins/promotion/PromotionRequestAction/`
- [X] T032 [P] [US3] Implement HTTP operations for request listing, linked request refresh, and second-person approval with current-state conflict responses in `core/src/main/java/jenkins/promotion/web/PromotionApi.java`
- [X] T033 [P] [US3] Implement `promotion-request-list`, `promotion-request-refresh`, and `promotion-request-approve` CLI commands using the shared request service and authorization rules in `core/src/main/java/jenkins/promotion/cli/PromotionRequestListCommand.java`, `core/src/main/java/jenkins/promotion/cli/PromotionRequestRefreshCommand.java`, and `core/src/main/java/jenkins/promotion/cli/PromotionRequestApproveCommand.java`

**Checkpoint**: Protected destinations create durable review requests, enforce distinct approvers, and apply only valid, current approvals.

---

## Phase 6: User Story 4 - Promote without accounts on both controllers (Priority: P2)

**Goal**: Establish mutually accepted, source-root-scoped controller trust and support destination-only users plus source-initiated handoff.

**Independent Test**: Pair two controllers by comparing identities and accepting a scoped invitation on the source. As a user who exists only on the destination, browse and promote from the accepted source link; verify destination attribution. Start a source-side promotion and continue at the destination after signing in there. Wrong URLs, context paths, sign-in pages, and mismatched identities show diagnostic failures and make no changes.

### Implementation for User Story 4

- [X] T034 [US4] Implement one-time link invitations, source administrator acceptance, source-root allowlists, peer credential persistence, link completion, and identity verification in `core/src/main/java/jenkins/promotion/service/ControllerLinkService.java`
- [X] T035 [P] [US4] Add identity, invitation, accept, complete, test, edit, revoke, and remove HTTP operations with permission checks and safe diagnostic details in `core/src/main/java/jenkins/promotion/web/PromotionLinkApi.java`
- [X] T036 [P] [US4] Add folder-scoped link management UI that displays both identities, context paths, approved roots, link state, and actionable connection diagnostics in `core/src/main/java/jenkins/promotion/web/PromotionLinkAction.java` and `core/src/main/resources/jenkins/promotion/PromotionLinkAction/`
- [X] T037 [P] [US4] Implement source-side promotion handoff that directs the user to the destination preview and requires the user's normal destination session in `core/src/main/java/jenkins/promotion/web/PromotionHandoffAction.java`
- [X] T038 [P] [US4] Enforce that linked retrieval authenticates only the accepted peer, is scoped to approved source roots, and never requires or accepts per-user source credentials in `core/src/main/java/jenkins/promotion/transport/LinkedControllerAuthenticator.java`

**Checkpoint**: Trusted links are mutually accepted and scoped, destination-only users can promote, and source-side starts hand off to destination authentication.

---

## Phase 7: User Story 5 - Run promotion from release automation and review history (Priority: P3)

**Goal**: Support API-token automation through the same preview/protection rules and provide permission-filtered per-item promotion history with audit attribution.

**Independent Test**: Submit an import using an API token with destination permissions, confirm it follows preview and protection behavior, apply it, then read the item's history as an authorized user. The entry identifies initiator, source, manifest, reviewed changes, and approver when applicable; a user without item read access cannot view it.

### Implementation for User Story 5

- [X] T039 [P] [US5] Implement promotion history entry model and stable item identity fields in `core/src/main/java/jenkins/promotion/model/PromotionHistoryEntry.java`; cite canonical fields from `data-model.md`: `Promotion History Entry.entryId`, `Promotion History Entry.transactionId`, `Promotion History Entry.item`, `Promotion History Entry.operation`, `Promotion History Entry.initiator`, `Promotion History Entry.source`, `Promotion History Entry.manifestDigest`, `Promotion History Entry.changes`, `Promotion History Entry.timestamp`, `Promotion History Entry.approver`

- [X] T040 [US5] Implement per-item history persistence after successful transaction commit, stable item identity tracking, and rename/delete lifecycle maintenance in `core/src/main/java/jenkins/promotion/service/PromotionHistoryStore.java` and `core/src/main/java/jenkins/promotion/listeners/PromotionItemListener.java`
- [X] T041 [P] [US5] Add permission-checked HTTP history retrieval and single-operation automation import that returns the preview and apply/request result through the shared service in `core/src/main/java/jenkins/promotion/web/PromotionApi.java`
- [X] T042 [P] [US5] Add an item history action and redacted history view for users with item read access in `core/src/main/java/jenkins/promotion/web/PromotionHistoryAction.java` and `core/src/main/resources/jenkins/promotion/PromotionHistoryAction/`
- [X] T043 [P] [US5] Add the post-commit audit extension event with identifiers and redacted summaries only in `core/src/main/java/jenkins/promotion/audit/PromotionAuditEvent.java`
- [X] T044 [P] [US5] Record export/import/linked-pull/request lifecycle counters and preview-to-apply duration using Jenkins metrics conventions in `core/src/main/java/jenkins/promotion/metrics/PromotionMetrics.java`

**Checkpoint**: Automation uses the shared authorization and request flow, and committed item changes have permission-filtered history and audit attribution.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete operator-facing configuration, lifecycle cleanup, and documented scenario coverage across the delivered stories.

- [X] T045 Add administrator controls for maximum bundle size, staging retention, and request expiry in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java` and `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly`
- [X] T046 Add final permission, input-size, redaction, URL, and safe-error review across `core/src/main/java/jenkins/promotion/`
- [X] T047 Align the command names, request lifecycle behavior, and configured defaults in `specs/001-job-bundle-promotion/quickstart.md` with the implemented CLI/API contracts

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can start in parallel.
- **Foundational (Phase 2)**: Depends on Setup. T004–T007 are independent model/security/configuration work after package setup; T008–T011 follow the models and capability/permission contracts and block all user stories.
- **User Stories (Phase 3+)**: All depend on the foundational service, staging, permission, and transaction work.
- **Polish (Phase 8)**: Depends on the desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 and an active trusted link. Can be exercised with a pre-paired source; US4 implements the interactive pairing and trust-management flow.
- **US2 (P1)**: Depends on Phase 2. Independent of linked promotion and approval workflows.
- **US3 (P2)**: Depends on Phase 2 plus preview/apply services from US1/US2; protected requests cover both linked sources and uploaded bundles.
- **US4 (P2)**: Depends on Phase 2 and US1's linked browse/preview flow; adds mutual pairing, destination-only identity, and source handoff.
- **US5 (P3)**: Depends on Phase 2 and the import/apply/request paths from US1–US3 so automation and history use the same service behavior.

### Dependency Graph

```mermaid
flowchart LR
    Setup --> Foundation
    Foundation --> US1
    Foundation --> US2
    US1 --> US3
    US2 --> US3
    US1 --> US4
    US1 --> US5
    US2 --> US5
    US3 --> US5
    US3 --> Polish
    US4 --> Polish
    US5 --> Polish
```

### Within Each User Story

- Models and shared services precede the adapters that call them.
- Validate current permissions and preview/request digests at every state-changing boundary.
- Persist history and emit audit events only after a complete apply transaction commits.

### Parallel Opportunities

- Setup tasks T001–T002 can run in parallel.
- Foundational model tasks T005–T007 can run in parallel after the package/capability shape is agreed; security checks T004 can proceed independently.
- In US2, exporter, secret codec, and archive codec tasks T019–T021 touch different files and can proceed in parallel.
- In US3, request UI/API/CLI adapters can proceed after request services are defined; T033 can be implemented alongside the adapters.
- In US5, audit event and metrics tasks T043–T044 can run in parallel.
- US1 and US2 can proceed in parallel after Phase 2; US3–US5 can start as their listed service dependencies become available.

## Parallel Execution Examples

### User Story 1

```text
After T013:
Task T014: Add linked-item Stapler actions in PromotionAction.java
Task T016: Add linked-item HTTP handlers in PromotionApi.java
Task T017: Map linked-promotion failures safely in PromotionErrors.java
```

### User Story 2

```text
After T018:
Task T019: Implement permission-filtered item traversal and config extraction in PromotionBundleExporter.java
Task T020: Implement secret payload encryption in BundleSecretCodec.java
Task T021: Implement archive writing and validation in PromotionBundleCodec.java
```

### User Story 3

```text
After T026:
Task T027: Implement protection lookup in PromotionProtectionService.java
Task T028: Implement durable request storage in PromotionRequestStore.java
After T030:
Task T031: Add folder request UI actions in PromotionRequestAction.java
Task T032: Add request HTTP operations in PromotionApi.java
Task T033: Add request CLI commands in the promotion/cli package
```

### User Story 4

```text
After T034:
Task T035: Add link management HTTP operations in PromotionLinkApi.java
Task T036: Add folder link management UI in PromotionLinkAction.java
Task T037: Add source-side handoff in PromotionHandoffAction.java
Task T038: Enforce accepted-peer authentication in LinkedControllerAuthenticator.java
```

### User Story 5

```text
After T040:
Task T041: Add history and automation HTTP operations in PromotionApi.java
Task T042: Add the item history action and view in PromotionHistoryAction.java
Tasks T043 and T044: Add audit events and promotion metrics
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 with a pre-paired trusted source.
3. Validate preview and in-place update behavior, including destination history, next build number, and workspace retention.
4. Deliver US1 as the linked promotion MVP, then add portable bundle workflows in US2.

### Incremental Delivery

1. Complete setup and foundation.
2. Deliver US1 linked preview and apply, then US2 portable export/import.
3. Add protected-folder requests with US3 and full trust setup/handoff with US4.
4. Add API-token automation, item history, audit events, and metrics with US5.
5. Complete operator configuration and cross-cutting review.

## Notes

- The [P] marker denotes distinct-file work with no dependency on an unfinished task.
- Story tasks carry `[US1]` through `[US5]`; setup, foundation, and polish tasks do not.
- Field constraints are cited at the implementing model task and remain defined canonically in `data-model.md`.
- Test implementation tasks are omitted; use the independent criteria and scenarios in `quickstart.md` during implementation validation.
