---
description: "Implementation tasks for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/sharing.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. New paths below are proposed implementation locations. Use the repository license header for every new Go source. Each field group following a data-model citation refers to that document's named entity. Write the specified tests before their implementation and run them at each story checkpoint.

## Phase 1 — Setup

- [X] T001 Declare the sharing group and v1alpha1 generation markers in staging/src/k8s.io/api/sharing/v1alpha1/doc.go and pkg/apis/sharing/v1alpha1/doc.go following an existing built-in group. Register both packages with the repository generation inputs.
- [X] T002 [P] Register the default-off v1.39 alpha CrossNamespaceSecretSharing gate in pkg/features/kube_features.go.
- [X] T003 [P] Implement the shared validated operator policy loader in pkg/apis/sharing/policy/config.go per contracts/sharing.md, covering default exclusions, trusted labels and administrators, provisioning principals, UID-specific adoption approvals and connected peer trust settings. Wire policy options into cmd/kube-apiserver/app/options/options.go and cmd/kube-controller-manager/app/options/options.go.

## Phase 2 — Foundational prerequisites

- [X] T004 Define namespaced declaration, list, binding and status types in staging/src/k8s.io/api/sharing/v1alpha1/types.go and pkg/apis/sharing/types.go. Register internal and external schemes, conversions and defaults in pkg/apis/sharing/install/install.go and pkg/apis/sharing/v1alpha1/defaults.go. Use data-model.md for SecretExport.spec.secretName, SecretExport.spec.keys, SecretExport.spec.consumers.namespaces, SecretExport.spec.consumers.namespaceSelector, SecretExport.spec.remoteConsumers[], SecretExport.spec.distribution, SecretExport.spec.representation, SecretExport.spec.allowConfigMap, SecretExport.spec.targetName and SecretExport.spec.bootstrapNamespaces[].
- [X] T005 Implement structural and policy-aware declaration validation and update immutability in pkg/apis/sharing/validation/validation.go. Apply the SecretExport fields cited in T004 and data-model.md definitions for SecretImport.spec.exportRef.namespace, SecretImport.spec.exportRef.name, SecretImport.spec.targetName, SecretImport.spec.representation, SecretImport.spec.keyMapping, SecretImport.spec.adoptExisting, SecretImport.spec.remote.clusterID, SecretImport.spec.remote.server and SecretImport.spec.remote.caBundle.
- [X] T006 Generate and verify deepcopy, conversion, defaulting, protobuf, OpenAPI, apply, clientset, informer and lister outputs using make update from Makefile. Verify staging/src/k8s.io/client-go/kubernetes/clientset.go exposes the new version. Update generator inputs if outputs are missing.
- [X] T007 Build namespaced declaration stores and isolated status strategies in pkg/registry/sharing/rest/storage_sharing.go, pkg/registry/sharing/secretexport/strategy.go and pkg/registry/sharing/secretimport/strategy.go. Preserve server-owned fields across ordinary writes and the binding across status writes. Connect the admission checks in T013 before enabling tenant writes.
- [X] T008 Wire scheme installation, storage, version priority and gate-aware default resource configuration through pkg/controlplane/import_known_versions.go, pkg/controlplane/instance.go and pkg/controlplane/apiserver/aggregator.go. Honor explicit runtime-config disablement and expose discovery, schemas, watch and apply.
- [X] T009 Protect trusted namespace label and annotation transitions and sharing ownership metadata on Secrets and ConfigMaps through mandatory request validation in pkg/registry/core/namespace/strategy.go, pkg/registry/core/secret/strategy.go and pkg/registry/core/configmap/strategy.go. Cover create and all update paths including subresources, using authenticated identities and shared policy. Preserve ordinary unrelated writes.
- [X] T010 Register the gated, selectable default controller in cmd/kube-controller-manager/app/secretsharing.go and grant its dedicated identity scoped controller permissions in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go. Require successful API discovery before starting workers. In plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go grant viewer reads and editor declaration writes per contract, reserving status and peer operations for authorized principals.

## Phase 3 — US1 Share and rotate a team credential (P1, MVP)

**Independent test** — Publish two of three keys, map one, rotate after delisting and inspect both the target and owner summary. Verify a new import is denied. Delete the export and then the import, checking retention first and cleanup second.

- [X] T011 [P] [US1] Write real API authorization and binding contract tests in test/integration/secretsharing/admission_test.go for named and selector grants, bootstrap expiry, missing export, forged binding, namespace protection, editor permissions, adoption UID, apply, dry-run, status isolation and expected Kubernetes error codes.
- [X] T012 [P] [US1] Write lifecycle tests in test/integration/secretsharing/pull_test.go for filtered rotation, delisting, name reuse, missing keys, collisions, contested and replaced targets, retries and finalizer cleanup.
- [X] T013 [US1] Implement live requester authorization in pkg/registry/sharing/secretexport/storage.go and pkg/registry/sharing/secretimport/storage.go for source get on publication or policy expansion, target create and named update on adoption. Bind local creates atomically using live owner grants or the preauthorized 15-minute provisioning path. Enforce data-model.md fields Local binding.status.binding.exportUID and Local binding.authorizedTargetUID, reject client binding initialization, and preserve authorized unchanged apply. Validate destination permissions for remote imports too.
- [X] T014 [US1] Implement metadata watches, scoped payload reads, source and binding indices, bounded per-target queues, rotation coalescing and conflict retries with fresh reads in pkg/controller/secretsharing/controller.go. Resume stored bindings on restart. Match the recorded UID after delisting and mark a missing or replaced export ExportMissing.
- [X] T015 [US1] Implement atomic Secret projection and in-place authorized adoption in pkg/controller/secretsharing/target.go using data-model.md fields Materialized target.Secret.type, Materialized target.Secret.data, Ownership.managed-by label, Ownership.binding UID annotation, Ownership.source version annotation and Ownership.local import owner reference. Validate and map the full selected payload before writing, prune obsolete keys, preserve unrelated metadata, reject source or contested targets and skip unchanged writes. Recover committed writes from binding and version metadata.
- [X] T016 [US1] Implement cleanup in pkg/controller/secretsharing/finalizer.go per data-model.md field Ownership.import cleanup finalizer. Install protection before materialization and delete only the matching owned target with UID and resource-version preconditions. Retain materialized data on export deletion.
- [X] T017 [US1] Persist success after target commit and retain previous success on failure in pkg/controller/secretsharing/status.go using data-model.md fields Import status.conditions[Synced], Import status.reason, Import status.message, Import status.lastSyncTime, Import status.sourceResourceVersion and Import status.targetUID. Clear recovered failures. Batch optimistic export updates from per-binding receipts per data-model.md fields Export status.consumers[], Export status.consumers[].cluster, Export status.consumers[].namespace, Export status.consumers[].lastSyncTime and Export status.consumers[].listed. Recompute membership even without rotation.

## Phase 4 — US2 Replace a registry credential replicator (P1)

**Independent test** — Quiesce the former writer, adopt its registry Secret, rotate and watch an unchanged workload pull continuously. Check the target UID, adoption Event, exclusions and subsequent namespace enrollment.

- [X] T018 [P] [US2] Cover consent, exclusions, revoked approvals, replacement UIDs, late enrollment and repair scans with a controlled clock in test/integration/secretsharing/push_test.go.
- [X] T019 [P] [US2] Exercise in-place migration with a running workload and typed pull Secret in test/e2e/auth/secretsharing_migration.go. Observe target identity and availability across writer handoff and rotation.
- [X] T020 [US2] Implement namespace event discovery and ten-minute repair in pkg/controller/secretsharing/push.go. Index push records by export UID, join explicit and trusted selector grants, apply exclusions first, require destination consent and enqueue independent targets. Recheck eligibility and UID-specific adoption approval before writes. Retain copies on withdrawal, resume only matching bindings, and avoid cross-namespace owner references.
- [X] T021 [US2] Integrate push with typed Secret projection, per-binding receipts and Adopted transition Events in pkg/controller/secretsharing/push.go. Verify default target naming, managed label and preserved identity using the migration fixture.

## Phase 5 — US3 Consume a CA bundle as a ConfigMap (P2)

**Independent test** — Read the mapped CA with ConfigMap-only permissions. Verify sibling keys stay private and denied or invalid projections preserve the previous copy.

- [X] T022 [P] [US3] Test owner consent on pull admission and refresh, mapped text, invalid UTF-8, collisions and rollback of failed projections in test/integration/secretsharing/configmap_test.go.
- [X] T023 [P] [US3] Cover representation compatibility, text-only projection and removal of obsolete entries in pkg/controller/secretsharing/configmap_test.go.
- [X] T024 [US3] Enforce representation consent at admission in pkg/registry/sharing/secretimport/storage.go and immediately before shared target projection in pkg/controller/secretsharing/target.go. Implement the atomic projector in pkg/controller/secretsharing/configmap.go per data-model.md fields Materialized target.ConfigMap.data and Materialized target.ConfigMap.binaryData. Use for pull and eligible push with ordinary target RBAC.

## Phase 6 — US4 Import from a connected cluster (P2)

**Independent test** — Create offline, connect two trusted clusters and rotate. Confirm committed delivery and acknowledgement within 120 seconds. Revoke the grant and disconnect the peer separately, checking distinct failure reasons and last-good data.

- [X] T025 [P] [US4] Test Fetch, Acknowledge and Release against contracts/sharing.md in pkg/registry/sharing/secretexport/data_test.go, including identity binding, current pair grant, representation, stale receipts and replay ordering.
- [X] T026 [P] [US4] Test two issuers and clusters, offline creation, redirects, credential expiry, revocation, TLS outage, rotation, confirmation retry and nonblocking deletion in test/integration/secretsharing/remote_test.go.
- [X] T027 [US4] Implement offline connected-peer validation in pkg/apis/sharing/policy/peer.go and use it on remote import creation in pkg/registry/sharing/secretimport/storage.go. Enforce approved URLs and CA choices before accepting remote declarations.
- [X] T028 [US4] Register the POST data subresource and designated peer authorization in pkg/registry/sharing/rest/storage_sharing.go and pkg/registry/sharing/secretexport/data.go. Authenticate configured issuer, audience, subject and account UID, derive the caller cluster and verify exact namespace grant and representation on each fetch. Return only selected data, source type, UID, opaque version and a bound receipt.
- [X] T029 [US4] Persist private per-import receipt records in pkg/registry/sharing/secretexport/receipts.go. Validate, deduplicate and order acknowledgements against issued receipts, feed confirmed writes into public summaries, support scoped release and renewable expiry.
- [X] T030 [US4] Implement dedicated short-lived audience tokens and pinned HTTPS transport in pkg/controller/secretsharing/peer.go. Validate each method-preserving redirect before credential delivery, enforce the three-hop limit and derive requests from persisted imports. Configure dedicated peer identity use and token issuance restrictions in the two-cluster fixture in test/integration/secretsharing/remote_test.go.
- [X] T031 [US4] Implement configurable jittered polling (default 60 seconds), bounded retries, validated target writes and durable independent acknowledgement/release retries in pkg/controller/secretsharing/remote.go and cmd/kube-controller-manager/app/options/secretsharing.go. Apply contract failure mapping, preserve last success and permit local deletion during outages.

## Phase 7 — US5 Diagnose a stale import (P2)

**Independent test** — As a viewer, describe healthy, missing, denied and disconnected imports. Confirm actionable causes and retained success metadata without Secret access or disclosure of upstream diagnostics.

- [X] T032 [P] [US5] Exercise generic kubectl create, apply and describe with a viewer and synthetic sensitive peer errors in test/integration/secretsharing/diagnostics_test.go. Check Events, last success, actionable status and UTF-8 byte limits.
- [X] T033 [P] [US5] Test sync counters and durations, peer counts by configured cluster and code, and consumer gauges by export namespace in pkg/controller/secretsharing/metrics_test.go.
- [X] T034 [US5] Centralize value-free HTTP, TLS and connection cause mapping in pkg/controller/secretsharing/diagnostics.go. Integrate with status, logs and transition Events for Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted. Discard upstream text and headers and cap remote diagnostics at 512 UTF-8 bytes.
- [X] T035 [US5] Register and instrument the contract metrics in pkg/controller/secretsharing/metrics.go and wire local, push and remote paths. Verify Metadata-level audit coverage for sensitive requests and dedicated controller attribution in test/integration/secretsharing/diagnostics_test.go.

## Phase 8 — Polish and cross-cutting validation

- [X] T036 [P] Verify gate-off discovery, runtime disablement, controller deselection, rollback target availability, finalizer sequencing and re-enable/resume against real storage in test/integration/secretsharing/lifecycle_test.go.
- [X] T037 [P] Implement the high-fanout pilot exercise in test/e2e/auth/secretsharing_scale.go per specs/001-cross-namespace-secret-sharing/quickstart.md. Measure from source write to committed targets in roughly 4,100 namespaces, local p99 ≤60 s, healthy pilot copies <120 s, status size/write rate against storage limits, uninterrupted pulls and <1% continuously unsynced over ten minutes. Record zero consumer changes for payments rotation.
- [X] T038 Run focused unit and integration suites and the operator scenarios in specs/001-cross-namespace-secret-sharing/quickstart.md, including peer timing and canary rollback. Record observed results and outstanding pilot evidence there. Track three documented replicator migrations as a beta milestone.
- [X] T039 Run make update twice from Makefile and verify the second pass introduces no diff. Check generated API, client and RBAC fixtures, Go boilerplate and staging dependency direction.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 extend US1's admission, target and receipt interfaces. US2 and US3 can develop their own paths concurrently and jointly validate ConfigMap push. Integrate US4 with US3 for remote ConfigMap projection. US5's local diagnostics can start after US1. Its full checkpoint uses US2 adoption and US4 failure fixtures. All checkpoints precede final validation.

| Story | Parallel example |
|---|---|
| US1 | T011 admission cases alongside T012 lifecycle cases |
| US2 | T018 deterministic controller scenarios alongside T019 workload migration |
| US3 | T022 authorization integration alongside T023 projector tests |
| US4 | T025 exporter contract alongside T026 two-cluster acceptance |
| US5 | T032 viewer workflow alongside T033 metrics tests |

## Implementation strategy

Deliver phases 1–3 as the local pull MVP. Validate it with Secret targets before enabling the migration canary. Add registry push, CA projection and connected-peer imports incrementally, running each independent test against its own fixture. Complete viewer diagnostics, then exercise the combined pilot and rollback before broader rollout.
