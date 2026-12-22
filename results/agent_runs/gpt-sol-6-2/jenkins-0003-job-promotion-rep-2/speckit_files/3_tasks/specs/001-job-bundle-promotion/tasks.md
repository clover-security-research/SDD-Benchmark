---
description: "Implementation tasks for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks for Job Bundles & Controller-to-Controller Promotion

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/promotion.md), and [validation guide](quickstart.md).

**Format** — Each task has a sequential ID. [P] marks tasks that can run concurrently after their prerequisites. Story labels match the specification.

**Planning decisions** — The implementation paths below assign proposed class and view names within the plan's modules. Automated test tasks cover the specification's mandatory acceptance scenarios, including authorization, rollback, and retention.

## Phase 1 — Setup

- [ ] T001 Establish the promotion package, Stapler message bundle, and harness fixture conventions in `core/src/main/java/jenkins/promotion/`, `core/src/main/resources/jenkins/promotion/Messages.properties`, and `test/src/test/java/jenkins/promotion/` using the existing Java 21 Maven reactor and Folder test fixtures.

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Add administrator-only configuration for archive and expanded byte budgets, staging retention, and request expiry with FR-020 defaults in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java` and `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly`.
- [ ] T003 [P] Define the item adapter boundary for safe configuration load, scoped snapshots, child registration, local settings, and deferred effects in `core/src/main/java/jenkins/promotion/PromotionItemAdapter.java`.
- [ ] T004 Implement private, owner-scoped staging with streamed byte accounting, active reservations, and scheduled and startup cleanup in `core/src/main/java/jenkins/promotion/PromotionStaging.java`. Implement the [canonical staging fields](data-model.md) for `Staging and journal.Owner`, `Staging and journal.cleanup deadline`, `Staging and journal.input references`, and `Staging and journal.reservation`.

## Phase 3 — US1 Import a bundle (P1, MVP)

**Goal** — Export and import portable job and folder bundles through a shared preview and apply flow.

**Independent test** — Move a passphrase-protected job between two unlinked controllers, confirm masked differences, and build successfully with the imported secret while preserving existing build history, next number, and workspace. Restore a nested 312-job folder and verify that an injected failure rolls back the entire import.

### Acceptance tests

- [ ] T005 [P] [US1] Cover the bundle and inspection contracts, including binary CLI streams, omission of inaccessible subtrees, secret authorization and masking, and rejection of malformed paths, members, and byte budgets in `core/src/test/java/jenkins/promotion/PortableJobBundleTest.java`.
- [ ] T006 [P] [US1] Cover preview and apply with separate controller homes, dependency warnings, nested ACLs, target drift, folder properties and views, 312-job import, metadata preservation, late rollback, restart recovery, and visibility-filtered history in `test/src/test/java/jenkins/promotion/BundleImportPromotionTest.java`.

### Implementation

- [ ] T007 [P] [US1] Implement the v1 ZIP manifest, canonical paths, member validation, integrity checks, and bounded streaming in `core/src/main/java/jenkins/promotion/JobBundle.java`. Implement the [canonical bundle fields](data-model.md) for `Bundle.Version`, `Bundle.source URL`, `Bundle.fingerprint`, `Bundle.exporter`, `Bundle.export time`, `Bundle.plugin versions`, `Bundle.item paths/types/XML members`, and `Bundle.integrity metadata`.
- [ ] T008 [P] [US1] Implement typed secret collection, separate transfer authorization, unsupported-field redaction, passphrase KDF and authenticated protection, and target-local rewrapping in `core/src/main/java/jenkins/promotion/BundleSecrets.java`. Implement [`Bundle.protected secrets`](data-model.md) and preserve external credential references.
- [ ] T009 [US1] Implement export traversal and inspection with Item/ExtendedRead, visibility, and ancestor filtering in `core/src/main/java/jenkins/promotion/BundleExport.java`. Expose eligible job and folder actions, scripted export, and protected passphrase CLI input through `core/src/main/java/jenkins/promotion/BundleExportAction.java`, `core/src/main/java/hudson/cli/ExportJobBundleCommand.java`, and `core/src/main/java/hudson/cli/InspectJobBundleCommand.java`.
- [ ] T010 [US1] Resolve canonical relative paths and create/update/unchanged operations, check root Administer, nested Create, descriptor applicability, and Configure, and render masked side-by-side diffs and plugin, credential, and label warnings in `core/src/main/java/jenkins/promotion/PromotionPreview.java`. Implement the [canonical preview fields](data-model.md) for `Preview.Actor`, `Preview.destination`, `Preview.input reference`, `Preview.operations`, `Preview.masked diff`, `Preview.warnings`, `Preview.destination baseline`, `Preview.internal review fingerprint`, and `Preview.expiry`.
- [ ] T011 [US1] Add transaction-aware XML updates and child creation with safe loading, staged parent ACLs, folder views and properties, destination-local policy preservation, and qualified adapter support in `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/ItemGroupMixIn.java`, and `core/src/main/java/jenkins/promotion/PromotionItemAdapter.java`.
- [ ] T012 [US1] Serialize affected item mutations and build admission, revalidate permissions and destination baseline, journal and roll back live state and membership, recover before publication on restart, and quarantine failed rollbacks in `core/src/main/java/jenkins/promotion/PromotionTransaction.java`, `core/src/main/java/jenkins/promotion/PromotionJournal.java`, and `core/src/main/java/hudson/model/Queue.java`. Implement the [canonical journal fields](data-model.md) for `Staging and journal.prior configurations`, `Staging and journal.transaction-owned creates`, and `Staging and journal.commit state`. Preserve build metadata and release deferred effects after commit.
- [ ] T013 [US1] Coordinate durable history with the transaction and render records with current Item/Read and configuration visibility in `core/src/main/java/jenkins/promotion/PromotionHistory.java` and `core/src/main/resources/jenkins/promotion/PromotionHistory/index.jelly`. Implement the [canonical history fields](data-model.md) for `History.Transaction`, `History.item`, `History.operation`, `History.importer`, `History.approver`, `History.source attribution`, `History.committed time`, `History.item-scoped manifest`, and `History.masked diff`.
- [ ] T014 [US1] Connect eligible folder and root upload, preview and explicit commit actions with standard crumb checks, localized feedback, sanitized failures, and staging cleanup in `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly`. Add shared-service bundle import to `core/src/main/java/hudson/cli/ImportJobBundleCommand.java`.

## Phase 4 — US2 Pull from a linked controller (P1)

**Goal** — Let a destination-only user browse and pull through a verified, scoped controller link.

**Independent test** — Accept a scoped link between two controllers, then promote a job as a target-only release lead without a source login or passphrase. Rotate the source identity and verify that browse and pull fail until trust is restored.

### Acceptance tests

- [ ] T015 [P] [US2] Cover the controller identity, browse, and pull contract with two controllers, scoped descendant filtering, revoked grants, identity changes, stale or repeated requests, authorized and denied redirects, and sanitized errors in `test/src/test/java/jenkins/promotion/LinkedPullPromotionTest.java`.

### Implementation

- [ ] T016 [P] [US2] Store folder links and source grants with scoped acceptance, revocation, and configuration authorization in `core/src/main/java/jenkins/promotion/PromotionTrust.java`. Implement the [canonical link and grant fields](data-model.md) for `Link and grant.Destination folder`, `Link and grant.name`, `Link and grant.source URL`, `Link and grant.pinned identity`, `Link and grant.target identity`, `Link and grant.allowed roots`, `Link and grant.secret scope`, and `Link and grant.administrator attribution`.
- [ ] T017 [P] [US2] Implement versioned identity verification with Jenkins proxy support, pinned identity validation, outbound policy checks on every connection and redirect, and allowlisted HTTP status diagnostics in `core/src/main/java/jenkins/promotion/PromotionConnection.java`.
- [ ] T018 [US2] Implement authenticated browse and pull with bounded validity, restart-safe replay protection, live grants, whole-selection validation, ancestry filtering, and destination-bound secret protection in `core/src/main/java/jenkins/promotion/LinkedPromotion.java`. Feed staged pulls into the shared preview and import service.
- [ ] T019 [US2] Add folder-owner link add/edit/test and fingerprint comparison, source administrator acceptance/revocation, and the destination source tree and selection flow in `core/src/main/java/jenkins/promotion/PromotionLinksAction.java`, `core/src/main/resources/jenkins/promotion/PromotionLinksAction/index.jelly`, and `core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly`.

## Phase 5 — US3 Approve a protected-folder promotion (P1)

**Goal** — Route imports into protected folders through independent, preview-bound approval.

**Independent test** — Submit into a protected descendant, reject requester approval, change linked content without changing paths and verify fresh review, refresh while retaining ID and deadline, and reject approval at expiry without changing items.

### Acceptance tests

- [ ] T020 [P] [US3] Cover request routes and CLI, nearest governing folders, independent approval, stale and duplicate claims, changed XML or secrets with identical paths, missing selections, revoked links, permission loss, expiry, and upload survival across staging cleanup in `test/src/test/java/jenkins/promotion/ProtectedFolderPromotionTest.java`.

### Implementation

- [ ] T021 [P] [US3] Add Configure-gated protection settings and resolve the nearest protected ancestor for each affected item in `core/src/main/java/jenkins/promotion/PromotionProtection.java` and `core/src/main/resources/jenkins/promotion/PromotionProtection/config.jelly`.
- [ ] T022 [P] [US3] Persist requests with protected upload retention, durable revision claims, and synchronous and scheduled expiry in `core/src/main/java/jenkins/promotion/PromotionRequestStore.java`. Implement the [canonical request fields](data-model.md) for `Request.ID`, `Request.requester`, `Request.destination`, `Request.source selection or protected upload`, `Request.reviewed preview and revision`, `Request.governing folders`, `Request.approver`, `Request.timestamps`, `Request.state`, and `Request.deadline`.
- [ ] T023 [US3] Route protected imports through the shared request gate and implement requester refresh, separation of duties, all-folder approver eligibility, permission rechecks, complete linked re-pulls, canonical review comparison, and transaction recovery coordination in `core/src/main/java/jenkins/promotion/PromotionApproval.java` and `core/src/main/java/jenkins/promotion/PromotionAction.java`. Preserve request identity and deadline on refresh and record sanitized failure after rollback.
- [ ] T024 [US3] Add visible request list/detail, crumb-protected revision-aware approve and refresh actions, and CLI listing and approval in `core/src/main/java/jenkins/promotion/PromotionRequestsAction.java`, `core/src/main/resources/jenkins/promotion/PromotionRequestsAction/index.jelly`, `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java`, and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java`.

## Phase 6 — US4 Start promotion from the source (P2)

**Goal** — Start at the source and continue at a destination-authenticated preview.

**Independent test** — Follow Promote to… to the destination, verify arrival has no import effect, then confirm under an authorized destination session. Repeat with unauthorized, expired, consumed, and crumb-free requests and verify no import or promotion request is created.

### Acceptance tests

- [ ] T025 [P] [US4] Cover the handoff redemption contract with distinct source and destination users, destination login and confirmation, binding, expiry, replay, and rejected POSTs in `test/src/test/java/jenkins/promotion/SourceHandoffPromotionTest.java`.

### Implementation

- [ ] T026 [P] [US4] Implement controller-authenticated handoff issuance and single-use redemption in `core/src/main/java/jenkins/promotion/PromotionHandoff.java`. Implement the [canonical handoff fields](data-model.md) for `Handoff.Opaque reference`, `Handoff.destination binding`, `Handoff.selection`, `Handoff.expiry`, and `Handoff.consumed state`.
- [ ] T027 [US4] Add Promote to… for eligible source exports and route destination arrival through normal login, destination permission checks, and crumb-protected confirmation into the shared preview in `core/src/main/java/jenkins/promotion/PromotionHandoffAction.java` and `core/src/main/resources/jenkins/promotion/PromotionHandoffAction/confirm.jelly`.

## Phase 7 — US5 Run a scripted import (P2)

**Goal** — Let release automation preview and apply with Jenkins API-token attribution and the shared protection gate.

**Independent test** — Apply the same bundle with one API token to ordinary and protected destinations. Verify HTTP 200 and owner-attributed history for the ordinary import, and HTTP 202 with an open request and no item changes for the protected import.

### Acceptance tests

- [ ] T028 [P] [US5] Exercise the scripted import contract with multipart input, linked selection, preview ID, explicit immediate-apply intent, token attribution, protected routing, and malformed, oversized, and stale input in `test/src/test/java/jenkins/promotion/ScriptedImportPromotionTest.java`.

### Implementation

- [ ] T029 [US5] Implement folder-relative POST preview and import routes with shared permissions, input validation, explicit intent, token-owner attribution, request revision responses, and contract HTTP statuses in `core/src/main/java/jenkins/promotion/PromotionApi.java` and `core/src/main/java/jenkins/promotion/PromotionAction.java`.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T030 [P] Publish sanitized verification and import diagnostics, export/pull and request lifecycle counts, committed create/update counts, median preview-to-apply duration, and a post-commit audit event in `core/src/main/java/jenkins/promotion/PromotionTelemetry.java`, `core/src/main/java/jenkins/promotion/PromotionTransaction.java`, `core/src/main/java/jenkins/promotion/BundleExport.java`, `core/src/main/java/jenkins/promotion/LinkedPromotion.java`, and `core/src/main/java/jenkins/promotion/PromotionRequestStore.java`.
- [ ] T031 [P] Document operator workflows, CLI, trust and protection, retention, v1 archive encoding and canonicalization, encryption suite, secret eligibility, and Job Import migration in `docs/job-promotion.md`, `docs/job-bundle-format.md`, and `docs/job-import-migration.md`. Record release ownership and the SC-006 support-ticket baseline and follow-up measurement in `docs/job-promotion.md`.
- [ ] T032 Run the reactor and two-controller checks from `specs/001-job-bundle-promotion/quickstart.md`, qualify supported item and folder transactions and restart recovery on Linux and Windows, validate Java 21/25 CI, and record the 312-job, median timing, and five-operator trial results against SC-001 through SC-005 in `specs/001-job-bundle-promotion/quickstart.md`.

## Dependencies and execution order

**Completion graph** — Setup → Foundation → US1 → US2 → US3. US2 also enables US4. US5 requires US1 for upload, US2 for linked input, and US3 for protected routing. US3, US4, and US5 feed final qualification.

Within each story, write its acceptance tests before implementing the corresponding behavior. Run the tests against the baseline where possible, then run the independent scenario at the story checkpoint. Shared-file wiring follows the underlying services.

## Parallel execution examples

| Phase or story | Work that can run concurrently |
|---|---|
| Foundation | T002 configuration and T003 item adapter design. T004 uses T002 settings. |
| US1 | T005 format/CLI tests and T006 integration tests. Then T007 archive and T008 secret handling. |
| US2 | After T015, T016 grant persistence and T017 connection verification. |
| US3 | After T020, T021 protection policy and T022 request persistence. |
| US4 | T025 handoff tests can run alongside US3 implementation after US2. Follow with T026 and T027. |
| US5 | T028 scripted tests can run alongside US4. T029 follows US3 and T028. |
| Polish | T030 telemetry and T031 documentation after the story implementations. T032 follows both. |

## Implementation strategy

Complete setup, foundation, and US1 to deliver the portable bundle MVP. Validate the unlinked-controller workflow and transactional rollback before adding controller trust. Deliver US2 next, then US3 to qualify protected destinations. Add US4 and US5 as additional entry points into the same destination workflow. Finish with compatibility, performance, and operator qualification.
