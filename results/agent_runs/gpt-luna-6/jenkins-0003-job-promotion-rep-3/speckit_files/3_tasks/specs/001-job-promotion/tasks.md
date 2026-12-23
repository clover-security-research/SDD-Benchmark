---
description: "Task list for Job Bundles and Promotion"
---

# Tasks: Job Bundles and Promotion

**Input**: Design documents from `/specs/001-job-promotion/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/promotion-api.md](contracts/promotion-api.md)

**Tests**: The specification defines independent acceptance criteria and the quickstart defines validation scenarios, but it does not request test-first development. No test implementation tasks are included.

**Organization**: Tasks are grouped by user story and follow the implementation locations in `plan.md`: Jenkins core Java classes, Jelly resources, and controller-managed state.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature entry point and shared resource location in the existing Jenkins core module.

- [ ] T001 Create the `/promotion` Stapler root action and shared route entry point in `core/src/main/java/jenkins/promotion/PromotionRootAction.java`.
- [ ] T002 Add the promotion resource bundle base and feature navigation labels in `core/src/main/resources/jenkins/promotion/Messages.properties`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide durable settings, record storage, lifecycle cleanup, and shared authorization used by every story.

- [ ] T003 Implement administrator-only promotion settings and defaults in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java`; apply the canonical field rules in `data-model.md` for `Global Promotion Settings.maxBundleSizeBytes`, `Global Promotion Settings.stagingRetentionHours`, `Global Promotion Settings.requestExpiryDays`, `Global Promotion Settings.remoteConnectTimeout`, and `Global Promotion Settings.remoteReadTimeout`.
- [ ] T004 Implement versioned controller-level record persistence and isolated staging, journal, and recovery locations under `$JENKINS_HOME` in `core/src/main/java/jenkins/promotion/PromotionRecordStore.java`.
- [ ] T005 Add startup reconciliation for incomplete transaction records and scheduled cleanup of expired staging, recovery snapshots, and promotion requests in `core/src/main/java/jenkins/promotion/PromotionLifecycle.java`.
- [ ] T006 Implement shared item-path resolution and source-read, destination-create, destination-configure, and item-read permission checks in `core/src/main/java/jenkins/promotion/PromotionAuthorization.java`.

**Checkpoint**: Shared storage, configuration, recovery entry points, and permission checks are ready before story implementations begin.

---

## Phase 3: User Story 1 - Promote jobs between linked controllers (Priority: P1) 🎯 MVP

**Goal**: Let a destination user establish a trusted source link, select items, review a complete preview, and apply the promotion atomically while retaining destination job history and workspace.

**Independent Test**: Link two controllers, promote a job, verify the preview before apply, then confirm the destination job's build history, next build number, and workspace remain intact. Force one selected item to fail loading and confirm every destination item remains unchanged.

### Implementation for User Story 1

- [ ] T007 [P] [US1] Create the portable and linked-transfer manifest model in `core/src/main/java/jenkins/promotion/BundleManifest.java`; implement the canonical rules for `Bundle.formatVersion`, `Bundle.bundleId`, `Bundle.sourceControllerId`, `Bundle.sourceControllerUrl`, `Bundle.exportedBy`, `Bundle.exportedAt`, `Bundle.pluginVersions`, `Bundle.items`, `Bundle.secretPayload`, and `Bundle.archiveDigest` from `data-model.md`.
- [ ] T008 [P] [US1] Create the item manifest model in `core/src/main/java/jenkins/promotion/BundleItem.java`; implement the canonical rules for `BundleItem.relativePath`, `BundleItem.itemType`, `BundleItem.configEntry`, `BundleItem.configDigest`, `BundleItem.secretReferences`, `BundleItem.credentialIds`, and `BundleItem.requiredPlugins` from `data-model.md`.
- [ ] T009 [P] [US1] Create the folder-scoped accepted source-link record in `core/src/main/java/jenkins/promotion/SourceControllerLink.java`; implement the canonical rules for `Source-Controller Link.linkId`, `Source-Controller Link.ownerFolderPath`, `Source-Controller Link.name`, `Source-Controller Link.sourceUrl`, `Source-Controller Link.sourceControllerId`, `Source-Controller Link.sourcePublicKey`, `Source-Controller Link.state`, `Source-Controller Link.createdBy`, `Source-Controller Link.createdAt`, `Source-Controller Link.acceptedBy`, `Source-Controller Link.acceptedAt`, and `Source-Controller Link.lastVerifiedAt` from `data-model.md`.
- [ ] T010 [P] [US1] Create staged preview and per-item comparison models in `core/src/main/java/jenkins/promotion/PromotionPreview.java` and `core/src/main/java/jenkins/promotion/PreviewItem.java`; implement the canonical rules for `Promotion Preview.previewId`, `Promotion Preview.revision`, `Promotion Preview.destinationFolderPath`, `Promotion Preview.sourceKind`, `Promotion Preview.sourceReference`, `Promotion Preview.createdBy`, `Promotion Preview.createdAt`, `Promotion Preview.expiresAt`, `Promotion Preview.items`, `Promotion Preview.manifestDigest`, `Promotion Preview.state`, `PreviewItem.relativePath`, `PreviewItem.itemType`, `PreviewItem.destinationPath`, `PreviewItem.outcome`, `PreviewItem.diff`, `PreviewItem.warnings`, `PreviewItem.sourceVersion`, and `PreviewItem.destinationVersion` from `data-model.md`.
- [ ] T011 [P] [US1] Create the durable transaction model in `core/src/main/java/jenkins/promotion/PromotionTransaction.java`; implement the canonical rules for `Promotion Transaction.transactionId`, `Promotion Transaction.previewId`, `Promotion Transaction.previewRevision`, `Promotion Transaction.initiator`, `Promotion Transaction.state`, `Promotion Transaction.itemChanges`, `Promotion Transaction.startedAt`, `Promotion Transaction.completedAt`, and `Promotion Transaction.failure` from `data-model.md`.
- [ ] T012 [P] [US1] Create immutable per-item provenance records in `core/src/main/java/jenkins/promotion/PromotionHistoryEntry.java`; implement the canonical rules for `Promotion History Entry.historyId`, `Promotion History Entry.itemFullName`, `Promotion History Entry.transactionId`, `Promotion History Entry.importer`, `Promotion History Entry.sourceKind`, `Promotion History Entry.sourceControllerId`, `Promotion History Entry.manifestDigest`, `Promotion History Entry.relativePath`, `Promotion History Entry.outcome`, `Promotion History Entry.previewedChanges`, `Promotion History Entry.approver`, `Promotion History Entry.approvedAt`, and `Promotion History Entry.committedAt` from `data-model.md`.
- [ ] T013 [US1] Implement controller identity comparison, canonical signed pull requests, timestamp freshness, and one-time nonce tracking in `core/src/main/java/jenkins/promotion/PromotionLinkProtocol.java`.
- [ ] T014 [US1] Implement the proxy-aware outbound source client with bounded redirects, connect/read timeouts, response-size limits, redirect-target policy checks, and final controller identity verification in `core/src/main/java/jenkins/promotion/PromotionSourceClient.java`.
- [ ] T015 [US1] Implement source identity, administrator acceptance, signed selected-item retrieval, and source-started destination handoff in `core/src/main/java/jenkins/promotion/PromotionSourceAction.java`; render source-item promotion controls in `core/src/main/resources/jenkins/promotion/PromotionSourceAction/index.jelly` and require destination authentication/authorization before showing its preview.
- [ ] T016 [US1] Implement destination link testing, creation, activation-state lookup, revocation, and folder-scoped persistence in `core/src/main/java/jenkins/promotion/PromotionLinkService.java`.
- [ ] T017 [US1] Expose authenticated link test/create/list/revoke JSON routes with folder configuration checks in `core/src/main/java/jenkins/promotion/PromotionRootAction.java`.
- [ ] T018 [US1] Implement source-link setup, identity comparison, and link status views in `core/src/main/resources/jenkins/promotion/PromotionRootAction/links.jelly`.
- [ ] T019 [US1] Implement trusted-link source item browsing and per-item source permission filtering in `core/src/main/java/jenkins/promotion/PromotionBrowseService.java`.
- [ ] T020 [US1] Implement staging and destination comparison for linked-source manifests, including create/update/unchanged classification, plugin and label warnings, secret-redacted diffs, destination-version capture, and conversion of incoming secret values to destination Jenkins `Secret` protection in `core/src/main/java/jenkins/promotion/PromotionPreviewService.java`.
- [ ] T021 [US1] Implement serialized multi-item apply with full prevalidation, in-place item updates, imported folder-level settings, new-item creation, durable snapshots, rollback, startup recovery compatibility, and preservation of build records, next build numbers, and workspaces in `core/src/main/java/jenkins/promotion/PromotionTransactionService.java`.
- [ ] T022 [US1] Expose linked-source preview retrieval and apply routes; revalidate permissions and preview/source/destination revisions, then persist per-item history and publish item-change audit events only after transaction commit in `core/src/main/java/jenkins/promotion/PromotionRootAction.java`.
- [ ] T023 [US1] Implement destination item selection, preview comparison, warning display, and apply controls in `core/src/main/resources/jenkins/promotion/PromotionRootAction/promotion.jelly`.

**Checkpoint**: A trusted linked-source promotion is independently previewable and applies atomically with destination data preserved.

---

## Phase 4: User Story 2 - Export and import a portable bundle (Priority: P2)

**Goal**: Allow authorized users to export visible item configurations into an encrypted portable archive and import it with previewed secret re-protection and missing-credential reporting.

**Independent Test**: Export a nested folder with a passphrase, import it into another controller, verify visible paths/configuration and secret-backed behavior, confirm missing credential IDs are reported, and confirm malformed, wrong-passphrase, or oversized archives cause no destination changes.

### Implementation for User Story 2

- [ ] T024 [P] [US2] Implement versioned ZIP-compatible archive encoding/decoding for `manifest.json`, item XML, checksums, item type validation, normalized paths, duplicate detection, entry limits, and compressed/expanded size bounds in `core/src/main/java/jenkins/promotion/PromotionBundleCodec.java`.
- [ ] T025 [P] [US2] Implement passphrase-derived AES-GCM secret envelope encryption/decryption with random salt and nonce, authenticated integrity checks, and destination Jenkins `Secret` re-protection in `core/src/main/java/jenkins/promotion/PromotionSecretCodec.java`.
- [ ] T026 [US2] Implement permission-filtered recursive item export, bundle provenance/plugin inventory, credential-reference collection, and extraction of portable secret values in `core/src/main/java/jenkins/promotion/PromotionExportService.java`.
- [ ] T027 [US2] Implement uploaded bundle parsing and import staging, validating passphrase, manifest/digests, selected paths, secret references, plugin/type compatibility, missing credential IDs, and unmatched labels before returning the shared preview in `core/src/main/java/jenkins/promotion/PromotionImportService.java`.
- [ ] T028 [US2] Expose authenticated JSON bundle export and multipart bundle upload preview operations with required passphrase handling and safe error responses in `core/src/main/java/jenkins/promotion/PromotionBundleAction.java`.
- [ ] T029 [US2] Add portable bundle export, upload, destination-folder selection, and passphrase fields to `core/src/main/resources/jenkins/promotion/PromotionRootAction/bundles.jelly`.

**Checkpoint**: Portable bundles preserve authorized visible configuration and protected secret behavior without copying credential records.

---

## Phase 5: User Story 3 - Request approval for protected folders (Priority: P3)

**Goal**: Turn imports into reviewable pending requests for protected folders, allow requesters to refresh the preview, and let a different authorized reviewer apply only the reviewed item list.

**Independent Test**: Protect a folder, submit a request as one user, refresh it after changing the linked source, deny requester/self and unauthorized approval, approve as a different authorized user, and verify attribution and seven-day expiry.

### Implementation for User Story 3

- [ ] T030 [P] [US3] Create the durable approval request model in `core/src/main/java/jenkins/promotion/PromotionRequest.java`; implement the canonical rules for `Promotion Request.requestId`, `Promotion Request.protectedFolderPath`, `Promotion Request.requester`, `Promotion Request.sourceReference`, `Promotion Request.itemPaths`, `Promotion Request.previewId`, `Promotion Request.previewRevision`, `Promotion Request.state`, `Promotion Request.createdAt`, `Promotion Request.expiresAt`, `Promotion Request.refreshedAt`, `Promotion Request.approver`, and `Promotion Request.approvedAt` from `data-model.md`.
- [ ] T031 [US3] Implement protected-folder policy persistence and owner configuration checks in `core/src/main/java/jenkins/promotion/PromotionProtectionService.java`.
- [ ] T032 [US3] Implement request creation from protected-target applies for linked sources and uploaded bundles, fixed item-list binding, linked-source preview refresh without extending original expiry, and automatic expiration in `core/src/main/java/jenkins/promotion/PromotionRequestService.java`.
- [ ] T033 [US3] Implement approval and rejection with different-user enforcement, protected-folder permission checks, latest linked-source retrieval or retained uploaded-bundle staging, exact item-list validation, and transaction-service application in `core/src/main/java/jenkins/promotion/PromotionRequestService.java`.
- [ ] T034 [US3] Expose authenticated request list/detail/refresh/approve/reject JSON routes with visibility and authorization checks in `core/src/main/java/jenkins/promotion/PromotionRequestAction.java`.
- [ ] T035 [US3] Implement protected-folder controls and pending request review/refresh/approve/reject views in `core/src/main/resources/jenkins/promotion/PromotionRequestAction/index.jelly`.

**Checkpoint**: Protected imports require a distinct authorized reviewer and retain a fixed, refreshed, expiring review scope.

---

## Phase 6: User Story 4 - Automate promotion and review its history (Priority: P4)

**Goal**: Make the same permission-checked workflows usable by automation identities and let item readers inspect attributable promotion history.

**Independent Test**: Preview and apply a bundle using an automation account/API token, confirm the history names that identity and source details, then verify an item reader can view history and a non-reader cannot.

### Implementation for User Story 4

- [ ] T036 [US4] Implement item-scoped promotion history retrieval with `Item.READ` enforcement and redacted response serialization in `core/src/main/java/jenkins/promotion/PromotionHistoryAction.java`.
- [ ] T037 [US4] Implement authenticated automation routes for bundle inspection, preview/apply, request listing/approval, and history access by delegating to the same services and preserving the API-token user's Jenkins identity in `core/src/main/java/jenkins/promotion/PromotionAutomationAction.java`.
- [ ] T038 [US4] Add the item promotion history view for importer, source/bundle, manifest, redacted changes, and approver in `core/src/main/resources/jenkins/promotion/PromotionHistoryAction/index.jelly`.
- [ ] T039 [US4] Add localized history, automation, approval, validation, and safe-error messages in `core/src/main/resources/jenkins/promotion/Messages.properties`.

**Checkpoint**: Interactive and automation operations share authorization and every committed item change is reviewable by authorized item readers.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Keep the implementation and operational guide aligned with the normative contract and security boundaries.

- [ ] T040 [P] Update the feature validation guide with final UI/API routes, setup requirements, and the linked, portable bundle, approval, and automation scenarios in `specs/001-job-promotion/quickstart.md`.
- [ ] T041 Implement shared sanitization for archive, import, and remote-source failure details, then apply it to persisted failures and JSON error responses so they omit secret values, passphrases, raw secret-bearing XML, and unsafe remote detail in `core/src/main/java/jenkins/promotion/PromotionErrorSanitizer.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java`.
- [ ] T042 Reconcile implemented route names, payload fields, status codes, authorization rules, retention defaults, and audit behavior with `specs/001-job-promotion/contracts/promotion-api.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the shared route and resource entry points.
- **Foundational (Phase 2)**: Depends on Setup; record storage, lifecycle handling, configuration, and authorization block all stories.
- **User Story 1 (Phase 3)**: Depends on Foundation; delivers the MVP linked-controller path and shared preview/apply transaction.
- **User Story 2 (Phase 4)**: Depends on the shared manifest, preview, and transaction services from US1.
- **User Story 3 (Phase 5)**: Depends on preview/apply and transaction services from US1; supports linked and uploaded sources from US2.
- **User Story 4 (Phase 6)**: Depends on committed history, request operations, and authenticated endpoints from US1–US3.
- **Polish (Phase 7)**: Depends on the desired user stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundation. It has no dependency on another story and is the MVP.
- **US2 (P2)**: Uses US1's common manifest, preview, and atomic apply path; portable archive workflows are independently usable after those shared services exist.
- **US3 (P3)**: Uses US1's transaction and preview paths and US2's upload path when requests originate from bundles.
- **US4 (P4)**: Exposes and reviews the operations implemented by US1–US3, with each operation attributed to the authenticated caller.

### Parallel Opportunities

- Setup T001 and T002 can be prepared in parallel because they touch separate Java and resource files.
- In US1, T007–T012 are separate record files and can be implemented in parallel once the feature package and persistence conventions are established. T013 and T014 can also be developed in parallel.
- In US2, T024 and T025 are independent codec files; T026 and T027 follow once the codec interfaces and shared manifest/preview services are available.
- In US3, T030 can proceed alongside T031; request workflow tasks follow both models/policy.
- In US4, T036 and T037 are separate endpoint classes, and T038 can proceed against their response fields.

---

## Parallel Example: User Story 1

```text
After T001–T006:
Task: T007 BundleManifest.java model
Task: T008 BundleItem.java model
Task: T009 SourceControllerLink.java model
Task: T010 PromotionPreview.java and PreviewItem.java models
Task: T011 PromotionTransaction.java model
Task: T012 PromotionHistoryEntry.java model

Then implement T013/T014 remote trust primitives in parallel; integrate them into T015–T023 in dependency order.
```

## Parallel Example: User Story 2

```text
After US1 shared manifest/preview services:
Task: T024 PromotionBundleCodec.java
Task: T025 PromotionSecretCodec.java

Then implement export/import services and expose them through T028 and T029.
```

## Parallel Example: User Story 3

```text
After US1 transaction services:
Task: T030 PromotionRequest.java
Task: T031 PromotionProtectionService.java

Then implement T032/T033 request workflows, followed by their action routes and Jelly view.
```

## Parallel Example: User Story 4

```text
After request and history records are available:
Task: T036 PromotionHistoryAction.java
Task: T037 PromotionAutomationAction.java
Task: T038 PromotionHistoryAction/index.jelly
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including trusted links, preview, and atomic apply.
3. Validate US1 independently against its criterion in a two-controller setup.
4. Deliver the linked-controller promotion workflow as the first usable increment.

### Incremental Delivery

1. Complete Setup and Foundation.
2. Deliver US1 as the linked promotion MVP.
3. Add US2 for encrypted portable bundles.
4. Add US3 for protected-folder approval.
5. Add US4 for automation workflows and history review.

### Parallel Team Strategy

1. Complete Setup and Foundation before story work.
2. Within US1, parallelize the independent record classes and remote trust primitives; integrate service and UI work in dependency order.
3. After US1 shared services are stable, parallelize the separate US2 codec tasks and the US3 request model/protection policy.
4. Finish with US4 history and automation surfaces, then reconcile the API contract and quickstart.
