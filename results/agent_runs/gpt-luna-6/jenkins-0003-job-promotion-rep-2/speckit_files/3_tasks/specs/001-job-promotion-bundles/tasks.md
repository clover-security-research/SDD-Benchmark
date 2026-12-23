---
description: "Task list for Job Bundles and Controller Promotion"
---

# Tasks: Job Bundles and Controller Promotion

**Input**: Design documents from `/specs/001-job-promotion-bundles/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/promotion-api.md

**Tests**: No test tasks are included because the feature specification does not explicitly request test-first development or test-task generation.

**Organization**: Tasks are grouped by user story to support independent implementation and delivery after the shared promotion foundation is complete.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in its phase because it uses separate files and has no dependency on incomplete tasks.
- **[Story]**: User story label from spec.md.
- Every task identifies the implementation file path.

## Path Conventions

- Jenkins core production code: `core/src/main/java/`
- Jenkins core resources: `core/src/main/resources/`
- Jenkins CLI commands: `core/src/main/java/hudson/cli/`

---

## Phase 1: Setup

**Purpose**: Add the shared global configuration entry point used by all promotion workflows.

- [ ] T001 Implement promotion defaults and administrator-configurable limits in `core/src/main/java/jenkins/model/promotion/PromotionSettings.java`; define `maximumBundleBytes`, `stagingRetention`, and `requestExpiry` from `specs/001-job-promotion-bundles/data-model.md` (`PromotionSettings.maximumBundleBytes`, `PromotionSettings.stagingRetention`, `PromotionSettings.requestExpiry`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement common bundle, staging, security, preview, permission, and transaction capabilities required by every story.

- [ ] T002 [P] Define bundle provenance, schema, item list, plugin references, secret protection mode, and manifest digest in `core/src/main/java/jenkins/model/promotion/Bundle.java`, following `specs/001-job-promotion-bundles/data-model.md` (`Bundle.schemaVersion`, `Bundle.bundleId`, `Bundle.sourceController`, `Bundle.exportedBy`, `Bundle.exportedAt`, `Bundle.partial`, `Bundle.items`, `Bundle.pluginReferences`, `Bundle.secretProtection`, `Bundle.manifestDigest`).
- [ ] T003 [P] Define normalized item paths, item types, payload names and digests, secret-envelope references, and per-item plugin references in `core/src/main/java/jenkins/model/promotion/BundleItem.java`, following `specs/001-job-promotion-bundles/data-model.md` (`BundleItem.relativePath`, `BundleItem.itemType`, `BundleItem.configEntry`, `BundleItem.configDigest`, `BundleItem.secretEnvelopes`, `BundleItem.pluginReferences`).
- [ ] T004 [P] Define the portable secret field location, cipher suite, nonce, ciphertext, authenticated data, and key-wrap metadata in `core/src/main/java/jenkins/model/promotion/SecretEnvelope.java`, following `specs/001-job-promotion-bundles/data-model.md` (`SecretEnvelope.fieldPath`, `SecretEnvelope.algorithm`, `SecretEnvelope.nonce`, `SecretEnvelope.ciphertext`, `SecretEnvelope.associatedData`, `SecretEnvelope.keyWrap`).
- [ ] T005 Implement bounded staging, opaque preview records, and retention cleanup storage under `JENKINS_HOME` in `core/src/main/java/jenkins/model/promotion/PromotionStore.java`; apply the limits from `PromotionSettings` and persist no clear secret values.
- [ ] T006 [P] Centralize source, destination, create, update, and history permission checks in `core/src/main/java/jenkins/model/promotion/PromotionPermissions.java`, including the `EXTENDED_READ` versus `Item.CONFIGURE` rule for portable secret extraction.
- [ ] T007 [P] Define the folder persistence capability and standard `AbstractItem`/`ItemGroup` adapter in `core/src/main/java/jenkins/model/promotion/PromotionFolderSupport.java` for folder links and protection metadata.
- [ ] T008 [P] Define the extension point for discovering and replacing plugin-specific portable secret fields in `core/src/main/java/jenkins/model/promotion/PromotionSecretProvider.java`, with a core handler for `hudson.util.Secret`.
- [ ] T009 Implement AES-GCM field encryption, passphrase key derivation and wrapping, and destination-identity key wrapping in `core/src/main/java/jenkins/model/promotion/PromotionSecretCipher.java`; bind field ciphertext to bundle ID, item path, and field path and reject unsupported or out-of-range parameters before decryption.
- [ ] T010 [P] Define immutable preview and preview-item state, expiry, selected item set, target fingerprints, warnings, actions, and redacted differences in `core/src/main/java/jenkins/model/promotion/PromotionPreview.java`, following `specs/001-job-promotion-bundles/data-model.md` (`PromotionPreview.previewId`, `PromotionPreview.createdAt`, `PromotionPreview.expiresAt`, `PromotionPreview.actor`, `PromotionPreview.source`, `PromotionPreview.targetItemId`, `PromotionPreview.selectedPaths`, `PromotionPreview.items`, `PromotionPreview.sourceDigest`, `PromotionPreview.targetFingerprints`, `PromotionPreview.warnings`, `PromotionPreview.state`, `PreviewItem.relativePath`, `PreviewItem.itemType`, `PreviewItem.action`, `PreviewItem.changes`, `PreviewItem.warnings`).
- [ ] T011 Implement normalized-XML comparison and compatibility warning generation in `core/src/main/java/jenkins/model/promotion/PromotionDiff.java`; mask secret values and report missing plugins, credential IDs, and unmatched agent labels.
- [ ] T012 Implement deterministic parent-first item apply, config snapshots, created-item cleanup, reverse rollback, and redacted recovery journals in `core/src/main/java/jenkins/model/promotion/PromotionTransaction.java`.
- [ ] T013 Implement preview creation and apply revalidation in `core/src/main/java/jenkins/model/promotion/PromotionService.java`; reject stale targets, changed source/item sets, conflicts, expired previews, and permission changes before mutation, and delegate atomic changes to `PromotionTransaction`.
- [ ] T014 [P] Register the `/promotion` Stapler root action and API version base path in `core/src/main/java/jenkins/model/promotion/api/PromotionRootAction.java`.
- [ ] T015 [P] Define the post-commit applied-change listener extension point in `core/src/main/java/jenkins/model/promotion/PromotionAuditListener.java`; listener payloads must contain identifiers and redacted changes only.

**Checkpoint**: Shared staging, item authorization, secret protection, preview validation, and rollback are ready for story-specific workflows.

---

## Phase 3: User Story 1 - Promote from a linked controller (Priority: P1)

**Goal**: Let an authorized destination user link and verify a source controller, browse visible items, and stage a trusted signed pull for promotion.

**Independent Test**: Link two test controllers, promote a secret-bearing job with existing target history, and verify the preview masks secrets, apply preserves target build state, and a failed or unverified source cannot mutate the destination.

### Implementation for User Story 1

- [ ] T016 [P] [US1] Define controller identity metadata and fingerprint calculation in `core/src/main/java/jenkins/model/promotion/ControllerIdentity.java` using the instance identity certificate and observed URL, context path, and Jenkins version from the design.
- [ ] T017 [P] [US1] Define folder-scoped source link fields and connection states in `core/src/main/java/jenkins/model/promotion/ControllerLink.java`, following `specs/001-job-promotion-bundles/data-model.md` (`ControllerLink.linkId`, `ControllerLink.name`, `ControllerLink.sourceUrl`, `ControllerLink.identityFingerprint`, `ControllerLink.lastVerifiedAt`, `ControllerLink.connectionState`).
- [ ] T018 [P] [US1] Define trusted remote fingerprint, public key, accepting administrator, acceptance time, and revocation state in `core/src/main/java/jenkins/model/promotion/TrustedController.java`, following the `TrustedController` definition in `specs/001-job-promotion-bundles/data-model.md`.
- [ ] T019 [US1] Implement administrator acceptance, listing, lookup, and revocation of trusted controller identities in `core/src/main/java/jenkins/model/promotion/ControllerTrustService.java`.
- [ ] T020 [US1] Implement folder-scoped link creation, HTTPS validation, identity verification, redirect inspection, context-path checks, and connection retesting in `core/src/main/java/jenkins/model/promotion/PromotionLinkService.java`.
- [ ] T021 [US1] Implement canonical request signing and verification with trusted fingerprints, five-minute freshness, one-time nonces, and replay rejection in `core/src/main/java/jenkins/model/promotion/ControllerSignature.java`.
- [ ] T022 [US1] Implement source-side visible item browsing and bundle response generation for signed destination pulls in `core/src/main/java/jenkins/model/promotion/PromotionSourceService.java`; omit inaccessible descendants and mark partial exports.
- [ ] T023 [US1] Implement destination linked-source browse and pull orchestration in `core/src/main/java/jenkins/model/promotion/PromotionPullService.java`; require verified folder links, trusted source identity, signature freshness, and destination-key wrapping for portable secrets.
- [ ] T024 [US1] Implement source link add, verify, retest, remove, and browse/pull HTTP handlers in `core/src/main/java/jenkins/model/promotion/api/SourceControllerEndpoint.java`, enforcing folder configure permission.
- [ ] T025 [US1] Implement trusted controller accept, list, and revoke HTTP handlers in `core/src/main/java/jenkins/model/promotion/api/TrustedControllerEndpoint.java`, enforcing controller administration permission.
- [ ] T026 [US1] Add folder source-link management and linked-item selection views in `core/src/main/resources/jenkins/model/promotion/PromotionFolder/links.jelly` and `core/src/main/resources/jenkins/model/promotion/PromotionFolder/source-items.jelly`; show verification state and actionable connection errors without exposing secrets.

**Checkpoint**: A user can verify a trusted source, browse only visible items, and stage a linked promotion without applying unreviewed or untrusted content.

---

## Phase 4: User Story 2 - Export and import a portable bundle (Priority: P1)

**Goal**: Export jobs and folders into protected portable files, inspect and import them, review a redacted preview, and apply changes atomically.

**Independent Test**: Export and import a nested folder with a portable secret; verify manifest paths and provenance, preview warnings and secret masking, successful destination use of the secret, and preservation of target-only items.

### Implementation for User Story 2

- [ ] T027 [US2] Implement job/folder traversal, accessible-descendant filtering, manifest provenance, plugin references, and passphrase-protected bundle creation in `core/src/main/java/jenkins/model/promotion/BundleExportService.java`; require `Item.CONFIGURE` to extract portable secrets and set `partial` when descendants are omitted.
- [ ] T028 [US2] Implement streaming ZIP serialization and parsing in `core/src/main/java/jenkins/model/promotion/BundleCodec.java`; enforce actual compressed and expanded byte limits, entry-count bounds, unique normalized names, digest checks, schema support, safe generated staging paths, and XML validation.
- [ ] T029 [US2] Implement bundle inspection, passphrase validation, manifest summary, and redacted diagnostic results in `core/src/main/java/jenkins/model/promotion/BundleInspectionService.java` without importing or mutating destination items.
- [ ] T030 [US2] Implement bundle staging and selection under the destination folder in `core/src/main/java/jenkins/model/promotion/BundleImportService.java`; decrypt portable secrets only in memory and leave unselected or target-only items untouched.
- [ ] T031 [US2] Implement bundle upload, export download, and inspect HTTP handlers in `core/src/main/java/jenkins/model/promotion/api/BundleEndpoint.java`; enforce configured size limits and the documented authorization rules.
- [ ] T032 [US2] Implement preview read, refresh, and exact-preview apply HTTP handlers in `core/src/main/java/jenkins/model/promotion/api/PreviewEndpoint.java`; return structured conflict, stale-preview, expiry, apply, and rollback outcomes.
- [ ] T033 [US2] Add export, import, and preview review pages in `core/src/main/resources/jenkins/model/promotion/PromotionBundle/index.jelly` and `core/src/main/resources/jenkins/model/promotion/PromotionBundle/preview.jelly`; show per-item actions, masked diffs, warnings, and partial-export status.

**Checkpoint**: A user can transfer a portable bundle through preview and atomic apply, with no secret disclosure and no changes to omitted items.

---

## Phase 5: User Story 3 - Require a second person for protected folders (Priority: P2)

**Goal**: Turn promotions into protected folders into expiring requests that a different authorized user can review and approve.

**Independent Test**: Protect a folder, submit a promotion as one user, verify no immediate mutation and refusal of self-approval, then approve as another authorized user and verify the approved item set and current linked source content are applied.

### Implementation for User Story 3

- [ ] T034 [P] [US3] Define requester, approver, target folder, source, approved item set, preview, expiry, lifecycle state, and redacted failure fields in `core/src/main/java/jenkins/model/promotion/PromotionRequest.java`, following `specs/001-job-promotion-bundles/data-model.md` (`PromotionRequest.requestId`, `PromotionRequest.requester`, `PromotionRequest.approver`, `PromotionRequest.targetFolderId`, `PromotionRequest.source`, `PromotionRequest.approvedItemSet`, `PromotionRequest.previewId`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt`, `PromotionRequest.state`, `PromotionRequest.failureReason`).
- [ ] T035 [US3] Implement protected-ancestor detection, request creation, open-request preview refresh, seven-day maximum expiry, deny, self-approval rejection, and approval state transitions in `core/src/main/java/jenkins/model/promotion/PromotionRequestService.java`.
- [ ] T036 [US3] Implement approval-time linked-source refresh and enforce that the source item path/type set exactly matches the approved set before applying in `core/src/main/java/jenkins/model/promotion/PromotionApprovalService.java`; fail closed and require renewed review when the set changed.
- [ ] T037 [US3] Implement request list, refresh, approve, and deny HTTP handlers in `core/src/main/java/jenkins/model/promotion/api/PromotionRequestEndpoint.java`; enforce protected-folder configure permission and requester/approver separation.
- [ ] T038 [US3] Add protected-folder controls and request/review pages in `core/src/main/resources/jenkins/model/promotion/PromotionFolder/protection.jelly` and `core/src/main/resources/jenkins/model/promotion/PromotionRequest/index.jelly`; show state, expiry, source, selected paths, and redacted preview.

**Checkpoint**: Protected-folder submissions remain unapplied until an eligible second person approves the unchanged item set.

---

## Phase 6: User Story 4 - Promote with a browser handoff or release automation (Priority: P2)

**Goal**: Support a one-use source-to-destination browser handoff and authenticated automation that can preview and apply in one operation.

**Independent Test**: Start a source-side promotion and confirm the destination requires its own signed-in session to review; submit an authorized automation import in preview-and-apply mode and confirm the initiating automation identity is recorded.

### Implementation for User Story 4

- [ ] T039 [US4] Implement short-lived one-use signed handoff creation and destination verification in `core/src/main/java/jenkins/model/promotion/PromotionHandoffService.java`; bind the handoff to selected source paths and a verified destination.
- [ ] T040 [US4] Implement handoff creation and destination form-post HTTP handlers in `core/src/main/java/jenkins/model/promotion/api/PromotionHandoffEndpoint.java`; consume each token once and stage a preview under the authenticated destination session.
- [ ] T041 [US4] Add the source-side promote-to-destination handoff form in `core/src/main/resources/jenkins/model/promotion/PromotionHandoff/index.jelly`.
- [ ] T042 [US4] Implement authenticated preview-and-apply orchestration for release automation in `core/src/main/java/jenkins/model/promotion/PromotionAutomationService.java`; always create and evaluate a preview first, and return an open request for protected destinations.
- [ ] T043 [US4] Implement the `job-bundle-export` CLI command in `core/src/main/java/hudson/cli/JobBundleExportCommand.java`; accept `--output` and `--passphrase-stdin` without placing passphrases in process arguments.
- [ ] T044 [P] [US4] Implement the `job-bundle-inspect` CLI command in `core/src/main/java/hudson/cli/JobBundleInspectCommand.java` with text and JSON output and redacted errors.
- [ ] T045 [P] [US4] Implement the `job-bundle-import` CLI command in `core/src/main/java/hudson/cli/JobBundleImportCommand.java`; preview by default and support the protected-folder request behavior.
- [ ] T046 [P] [US4] Implement the `promotion-preview-apply` CLI command in `core/src/main/java/hudson/cli/PromotionPreviewApplyCommand.java` to apply the exact staged preview ID.
- [ ] T047 [P] [US4] Implement the `promotion-request-list` CLI command in `core/src/main/java/hudson/cli/PromotionRequestListCommand.java` with optional folder and state filters.
- [ ] T048 [P] [US4] Implement the `promotion-request-approve` CLI command in `core/src/main/java/hudson/cli/PromotionRequestApproveCommand.java` using the caller's destination identity and permissions.
- [ ] T049 [P] [US4] Implement the `promotion-request-deny` CLI command in `core/src/main/java/hudson/cli/PromotionRequestDenyCommand.java` using the caller's destination identity and permissions.

**Checkpoint**: Browser handoff and release automation use the same destination authorization, preview, protection, and audit behavior as interactive promotion.

---

## Phase 7: User Story 5 - Review promotion history (Priority: P2)

**Goal**: Provide item readers with append-only, redacted records for each committed creation or update and expose promotion counters and audit callbacks.

**Independent Test**: Apply create and update promotions, including one protected request, and verify item history identifies actors, source or bundle, manifest, changes, requester, and approver while failed or denied requests create no applied history.

### Implementation for User Story 5

- [ ] T050 [P] [US5] Define item path, actor, requester/approver, source, manifest digest, action, redacted changes, and transaction ID in `core/src/main/java/jenkins/model/promotion/PromotionHistoryEntry.java`, following `specs/001-job-promotion-bundles/data-model.md` (`PromotionHistoryEntry.entryId`, `PromotionHistoryEntry.itemPath`, `PromotionHistoryEntry.appliedAt`, `PromotionHistoryEntry.actor`, `PromotionHistoryEntry.requester`, `PromotionHistoryEntry.approver`, `PromotionHistoryEntry.source`, `PromotionHistoryEntry.manifestDigest`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.changes`, `PromotionHistoryEntry.transactionId`).
- [ ] T051 [US5] Implement append-only per-item history persistence in `core/src/main/java/jenkins/model/promotion/PromotionHistoryStore.java`; append only after a full transaction commits and exclude unchanged, denied, expired, stale, and failed items.
- [ ] T052 [US5] Implement item-read-authorized history lookup and redacted history serialization in `core/src/main/java/jenkins/model/promotion/PromotionHistoryService.java`.
- [ ] T053 [US5] Wire committed item changes to history persistence and `PromotionAuditListener` callbacks in `core/src/main/java/jenkins/model/promotion/PromotionService.java`; emit no applied event before full commit.
- [ ] T054 [US5] Implement item history HTTP retrieval in `core/src/main/java/jenkins/model/promotion/api/PromotionHistoryEndpoint.java`, requiring `Item.READ` on the requested item.
- [ ] T055 [US5] Add the item promotion history view in `core/src/main/resources/jenkins/model/promotion/PromotionHistory/index.jelly` with actor, source, manifest, redacted diff, and approver details.
- [ ] T056 [US5] Implement counters for exports, creates, updates, pulls, opened/approved/expired requests, and preview-to-apply duration in `core/src/main/java/jenkins/model/promotion/PromotionStatistics.java`, following the Statistics definition in `specs/001-job-promotion-bundles/data-model.md`.
- [ ] T057 [US5] Implement durable or controller-lifetime statistics aggregation in `core/src/main/java/jenkins/model/promotion/PromotionStatisticsStore.java`; store identifiers and redacted outcomes only.
- [ ] T058 [US5] Implement management-authorized statistics retrieval in `core/src/main/java/jenkins/model/promotion/api/PromotionStatisticsEndpoint.java`.

**Checkpoint**: Every committed create or update is attributable and visible to authorized item readers, and requested operational counters are available to controller managers.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Finish lifecycle cleanup and ensure expired staging and requests do not outlive configured retention.

- [ ] T059 Implement periodic cleanup of expired previews, staged bundle payloads, and consumed handoffs, plus expiration transitions for open requests, in `core/src/main/java/jenkins/model/promotion/PromotionMaintenance.java`; honor configured retention and retain redacted rollback-failure journals for administrator recovery.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes global limits and retention settings.
- **Foundational (Phase 2)**: T002-T015 depend on T001 where configuration is needed and block every story. Bundle models precede codec and encryption work; the store and permission/folder capabilities precede the shared preview and transaction services.
- **User Stories (Phase 3+)**: Each story depends on Phase 2. Story implementation may proceed in priority order; all five can be staffed in parallel after the shared foundation, with shared source files coordinated as listed below.
- **Polish (Phase 8)**: T059 depends on the preview store and request/handoff models from the story phases.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 for bundle, preview, permission, and apply services. Its source browsing and pull paths use the shared codec and transaction path.
- **US2 (P1)**: Depends on Phase 2 only; it implements file-based bundle workflows and can be delivered without linked-controller support.
- **US3 (P2)**: Depends on Phase 2 and integrates with US1 for linked-source approval refresh and with US2 for bundle-origin requests.
- **US4 (P2)**: Depends on US1 and US2 service/API capabilities for handoff and automation; CLI bundle commands use US2 services and request commands use US3 services.
- **US5 (P2)**: Depends on successful apply and request state transitions from US1-US3; history and metrics are emitted after those services commit.

### Within Each User Story

- Implement models and persisted state before services that consume them.
- Implement services before their HTTP, UI, or CLI adapters.
- Apply and approval paths must use the shared permission checks, preview state, secret masking, and transaction coordinator.
- Keep source identity, secret envelope, and redacted history behavior consistent across HTTP and CLI entry points.

### Parallel Opportunities

- T002-T004 can be implemented in parallel as separate bundle model files.
- T006-T008 and T014-T015 can proceed in parallel with the independent model work in Phase 2.
- In US1, T016-T018 can proceed in parallel; link, trust, signature, endpoints, and Jelly views then follow their service dependencies.
- In US2, export, codec, and inspection work can proceed in parallel after the foundational models; import and the API/UI adapters follow the shared codec and preview service.
- In US3, request model work is independent; request services and endpoints follow it.
- In US4, after the handoff and automation APIs are available, the seven CLI command files can be implemented in parallel because each command has its own file.
- In US5, the history model and statistics model can proceed in parallel; storage, APIs, and UI follow their respective services.

---

## Parallel Examples

### User Story 1

```text
T016 ControllerIdentity.java
T017 ControllerLink.java
T018 TrustedController.java
```

### User Story 2

```text
T027 BundleExportService.java
T029 BundleInspectionService.java
```

### User Story 4

```text
T044 JobBundleInspectCommand.java
T045 JobBundleImportCommand.java
T046 PromotionPreviewApplyCommand.java
T047 PromotionRequestListCommand.java
T048 PromotionRequestApproveCommand.java
T049 PromotionRequestDenyCommand.java
```

### User Story 5

```text
T050 PromotionHistoryEntry.java
T056 PromotionStatistics.java
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2 shared infrastructure.
2. Complete US1 linked promotion as the initial MVP because it is the primary dev-to-production workflow.
3. Add US2 portable export/import as the next P1 increment for disconnected transfer and backup workflows.

### Incremental Delivery

1. Deliver the common preview, permission, secret, staging, and rollback foundation.
2. Deliver linked controller promotion (US1 MVP), then portable bundles (US2).
3. Add protected-folder approval in US3.
4. Add source handoff, release automation, and documented CLI commands in US4.
5. Add item history, statistics, and audit integration in US5.

---

## Notes

- `[P]` marks tasks that touch independent files and have no dependency on incomplete tasks.
- Every user-story task has its corresponding `[US#]` label; setup, foundation, and polish tasks do not.
- The `data-model.md` citations in model tasks are authoritative for field constraints; tasks do not duplicate those rules as competing definitions.
- No test tasks are generated; the feature specification does not explicitly request test-first development or test-task generation.
