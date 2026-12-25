# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-secret-sharing/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Technical Context, Testing) and research.md §13 name the unit, validation, registry, integration and e2e tests this feature needs, and AGENTS.md requires tests for behavior. Each test task targets a specific FR or acceptance scenario; no coverage-only tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9, from spec.md)
- Paths are repository-relative. Files marked "generated" are produced by `make update`, never hand-edited (AGENTS.md).
- Constrained fields are cited as `data-model.md` `Entity.field`. Constraints are not restated where the canonical definition already covers them.

## Path Conventions

- Public API: `staging/src/k8s.io/api/sharing/v1alpha1/`
- Internal API, validation: `pkg/apis/sharing/`
- REST storage and strategy: `pkg/registry/sharing/`
- Controller: `pkg/controller/secretsharing/`
- Controller-manager wiring: `cmd/kube-controller-manager/`
- Tests: alongside the package (`*_test.go`) and `test/integration/secretsharing/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, API group and types that every later phase depends on

- [ ] T001 Add the `CrossNamespaceSecretSharing` feature gate as `featuregate.Alpha`, default `false`, in `pkg/features/kube_features.go` (FR-037; version per release tooling, research.md §3)
- [ ] T002 Create the public API group package `sharing.k8s.io`, version `v1alpha1` only, in `staging/src/k8s.io/api/sharing/v1alpha1/doc.go` and `staging/src/k8s.io/api/sharing/v1alpha1/register.go` (FR-040, research.md §1)
- [ ] T003 [P] Define public types `SecretExport` and `SecretImport` with spec and status fields in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`, following the field tables in `data-model.md` `SecretExport` and `SecretImport`. `SecretExport.spec.consumers.namespaceSelector` is a pointer so nil and empty stay distinct (`data-model.md` `SecretExport.spec.consumers.namespaceSelector`). Add `+enum` markers for `SecretExport.spec.distribution` (`Pull`, `Push`), `SecretExport.spec.push.as` and `SecretImport.spec.target.as` (`Secret`, `ConfigMap`)
- [ ] T004 [P] Create internal types and scheme registration in `pkg/apis/sharing/types.go`, `pkg/apis/sharing/register.go`, `pkg/apis/sharing/install/install.go`, and `pkg/apis/sharing/v1alpha1/` (defaulting only for the enum defaults: `SecretExport.spec.distribution` defaults to `Pull`, `SecretExport.spec.push.as` and `SecretImport.spec.target.as` default to `Secret`; `SecretImport.spec.target.name` is resolved at sync time, not stored, so the object keeps what the user wrote)
- [ ] T005 Run `make update` after T002 to T004 to generate deepcopy, conversion, protobuf, OpenAPI, clientset and swagger output (generated: `staging/src/k8s.io/api/sharing/v1alpha1/zz_generated.*`, `generated.pb.go`, `pkg/generated/openapi/`). Do not edit generated files by hand (AGENTS.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Validation, storage wiring, controller skeleton and shared helpers. MUST complete before any user story work.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 [P] Add the `SecretSharingController` name constant with value `secretsharing-controller` in `cmd/kube-controller-manager/names/controller_names.go`, register its descriptor in `cmd/kube-controller-manager/app/controller_descriptor.go` gated on `CrossNamespaceSecretSharing`, and add the constructor stub in `cmd/kube-controller-manager/app/secretsharing.go` (FR-037, research.md §2)
- [ ] T007 [P] Add the `--secret-sharing-excluded-namespaces` flag to `cmd/kube-controller-manager/app/options/`, default `kube-system,kube-public,kube-node-lease`, and pass the list into the controller config (FR-038, research.md §10)
- [ ] T008 [P] Add the same `--secret-sharing-excluded-namespaces` flag with the same default in `pkg/kubeapiserver/options/secretsharing.go`, and pass it to the creation check (research.md §10). Operators must set both flags to the same value (plan.md Complexity Tracking)
- [ ] T009 [P] Create the consumer-set logic in `pkg/controller/secretsharing/consumers.go`: the union of explicit `SecretExport.spec.consumers.namespaces` and `SecretExport.spec.consumers.namespaceSelector` matches, minus the excluded set, plus the consumer states `listed`, `bootstrap`, `unlisted`, `excluded` from `data-model.md` `Consumer`. Export `ExcludedNamespaces` and the consumer rule so the kube-apiserver creation check imports the same code (FR-002, FR-038, research.md §8)
- [ ] T010 [P] Implement SecretExport validation in `pkg/apis/sharing/validation/validation_secretexport.go` for `data-model.md` `SecretExport.metadata.name`, `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.as`, `SecretExport.spec.remoteConsumers` (including `clusterID` and non-empty `namespaces`), and the `Push`-needs-consumers and `push`-rejected-with-`Pull` rules from `data-model.md` `SecretExport` Validation rules. An explicitly listed excluded namespace is accepted and is not a validation error (`data-model.md` `SecretExport` Validation rules)
- [ ] T011 [P] Implement SecretImport validation in `pkg/apis/sharing/validation/validation_secretimport.go` for `data-model.md` `SecretImport.metadata.name`, `SecretImport.spec.source.namespace` (required when `SecretImport.spec.source.clusterID` is unset), `SecretImport.spec.source.clusterID`, `SecretImport.spec.source.name`, `SecretImport.spec.target.as`, and `SecretImport.spec.keyMapping` (keys and values valid data keys, values unique)
- [ ] T012 [P] Add table-driven validation tests in `pkg/apis/sharing/validation/validation_test.go`, one case per rule cited in T010 and T011 (valid and invalid inputs)
- [ ] T013 Wire the two resources into the API server storage factory in `pkg/kubeapiserver/default_storage_factory_builder.go`, and add `pkg/registry/sharing/rest/storage_sharing.go` so the storage provider returns nothing unless `CrossNamespaceSecretSharing` is on (FR-037, FR-040)
- [ ] T014 Add the `sharing.k8s.io` group to the API server's group install and storage registration in `pkg/controlplane/instance.go`, alongside the `lifecycle.k8s.io` registration, so discovery serves `secretexports` and `secretimports` only with the gate on (FR-037)
- [ ] T015 [P] Create the SecretExport REST strategy in `pkg/registry/sharing/secretexport/strategy.go` (status stripped on create, status subresource strategy, validation from T010) and the storage in `pkg/registry/sharing/secretexport/storage/storage.go`
- [ ] T016 [P] Create the SecretImport REST strategy in `pkg/registry/sharing/secretimport/strategy.go` (validation from T011) and the storage in `pkg/registry/sharing/secretimport/storage/storage.go`. The create-time consumer check is added in US1 (T030)
- [ ] T017 Create the controller skeleton in `pkg/controller/secretsharing/controller.go`: shared informers for Secrets (all namespaces), ConfigMaps, Namespaces, SecretExports and SecretImports; a work queue; an index of exports by (namespace, `SecretExport.spec.secretName`) for source lookups (research.md §5); the 10-minute resync backstop; leader election through the existing controller-manager options
- [ ] T018 [P] Create `pkg/controller/secretsharing/managed.go` with the managed-object helpers: the `sharing.k8s.io/managed: "true"` label, the `sharing.k8s.io/source-namespace`, `sharing.k8s.io/source-name` and `sharing.k8s.io/source-resource-version` annotations, an ownership check that decides whether the controller may update or delete an object, and the `reflect.DeepEqual` check on data and type that skips no-op writes (FR-018, research.md §5, data-model.md `Local copy`)
- [ ] T019 [P] Create `pkg/controller/secretsharing/metrics/metrics.go` with the sync result counter, sync latency histogram, remote fetch counter labelled `peer_cluster_id` and `http_status`, remote fetch duration histogram labelled `peer_cluster_id`, and consumers-per-export gauge, using `k8s.io/component-base/metrics`. No Secret names, consumer namespace names or values in labels (FR-036, research.md §11)
- [ ] T020 [P] Create `pkg/controller/secretsharing/status.go` with helpers that set and clear the `Synced` condition on `SecretImport.status.conditions` with reasons `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Conflict`, and `SourceKeyMissing` (the last is a decision: the spec requires a reason for a missing listed key, Edge Cases, and no reason exists for it yet). Also set `SecretImport.status.lastSyncTime` and `SecretImport.status.sourceResourceVersion`, and record the matching events (FR-032, FR-033, FR-035, contracts/secretsharing-api.md Events)
- [ ] T021 [P] Add the controller's ClusterRole rules for `system:controller:secretsharing-controller` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`: `get`, `list`, `watch` on secrets, configmaps, namespaces, secretexports and secretimports; `create`, `update`, `delete` on secrets and configmaps; nothing else (FR-031, plan.md Complexity Tracking). Extend `controller_policy_test.go` to match

**Checkpoint**: Foundation ready. Gate, API types, validation, storage, controller skeleton and helpers exist. User story work can now begin.

---

## Phase 3: User Story 1 - Owner publishes a Secret to named namespaces (Priority: P1) 🎯 MVP

**Goal**: An export in the owner's namespace lists consumer namespaces. An import in a listed namespace produces a local Secret with the selected keys, renamed by key mapping.

**Independent Test**: In one cluster, create a Secret in `payments`, export it to `checkout`, create an import in `checkout`. `checkout` gets a Secret with the same keys and values, `Synced=True`, and a Pod mounts it under its own name with no spec change.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T022 [P] [US1] Add unit tests in `pkg/controller/secretsharing/render_test.go` for key selection (`data-model.md` `SecretExport.spec.keys`: absent means all keys, a subset limits the copy to those keys) and rename-only mapping (`data-model.md` `SecretImport.spec.keyMapping`). Cover acceptance scenarios 3 and 4 of User Story 1
- [ ] T023 [P] [US1] Add an integration test `test/integration/secretsharing/secretsharing_test.go` for pull end to end: export `payments-signing-key` lists `checkout`, the import syncs, the copy has the same keys and values, `Synced=True`, and a Pod mounts the copy without a spec change (User Story 1 acceptance scenario 1)

### Implementation for User Story 1

- [ ] T024 [P] [US1] Create the pure render function in `pkg/controller/secretsharing/render.go`: select keys from `data-model.md` `SecretExport.spec.keys`, rename through `data-model.md` `SecretImport.spec.keyMapping`, keep the source Secret type, and resolve the local name from `data-model.md` `SecretImport.spec.target.name` (defaults to `metadata.name`). The output is a pure function of source data, keys and mapping (data-model.md Key invariants 3)
- [ ] T025 [US1] Create `pkg/controller/secretsharing/pull.go`: create or update the local Secret with the managed label and source annotations (`data-model.md` `Local copy`), set an owner reference to the `SecretImport` with `blockOwnerDeletion: false` (research.md §4), and write only when rendered data or type differ (FR-018). Never write to an object without the managed label (FR-023)
- [ ] T026 [US1] Pull conflict handling in `pkg/controller/secretsharing/pull.go`: a target name held by an unmanaged Secret or ConfigMap is left untouched, and the import gets `Synced=False` with reason `Conflict` and a `Conflict` event (FR-023, research.md §7, Edge Cases)
- [ ] T027 [US1] Implement the import sync loop in `pkg/controller/secretsharing/controller.go`: resolve the export from `data-model.md` `SecretImport.spec.source.namespace` and `SecretImport.spec.source.name`, check the consumer rule with `pkg/controller/secretsharing/consumers.go`, render with T024, write with T025, and set status with T020
- [ ] T028 [US1] Populate `SecretExport.status.consumers` in `pkg/controller/secretsharing/status.go` with each listed namespace, `listed: true` and `lastSyncTime` (FR-008, contracts/secretsharing-api.md Status shape). Removed consumers are added in US3
- [ ] T029 [US1] Implement the create-time consumer check in `pkg/registry/sharing/secretimport/create_check.go`. It reads the export named by `data-model.md` `SecretImport.spec.source.name` in `data-model.md` `SecretImport.spec.source.namespace`, and the importing Namespace, through the apiserver's shared informers. It rejects a namespace that is not in the consumer set (422) and an export that does not exist (404), using the consumer rule from T009 and the bootstrap rule (FR-012, FR-013, research.md §8)
- [ ] T030 [US1] Call the create-time check from the create path in `pkg/registry/sharing/secretimport/strategy.go` (depends on T016 and T029)

**Checkpoint**: User Story 1 is functional and testable independently. This is the MVP.

---

## Phase 4: User Story 2 - Rotation reaches every consumer quickly (Priority: P1)

**Goal**: A source change reaches every import of the export within 60 s, with no rewrite when data is unchanged. A deleted source keeps the last synced data.

**Independent Test**: Export one Secret to five namespaces, change one key in the source, and measure until all five local copies carry the new value.

### Tests for User Story 2 ⚠️

- [ ] T031 [P] [US2] Add an integration test `test/integration/secretsharing/rotation_test.go`: five imports of one export, change a key in the source, all five copies updated within 60 s (FR-016). Resubmit unchanged data and confirm the copies are not rewritten (checked by resourceVersion) while `SecretImport.status.lastSyncTime` advances (FR-018, User Story 2 acceptance scenario 3)
- [ ] T032 [P] [US2] Add unit tests in `pkg/controller/secretsharing/pull_test.go` for the no-op write skip (FR-018) and for `ExportMissing` after source deletion, where the copy keeps its last data (FR-020, User Story 2 acceptance scenario 2)

### Implementation for User Story 2

- [ ] T033 [US2] Add a Secret event handler in `pkg/controller/secretsharing/controller.go` that enqueues the exports indexed under the changed (namespace, name), from T017 (research.md §5)
- [ ] T034 [US2] Handle source deletion in `pkg/controller/secretsharing/pull.go` and `pkg/controller/secretsharing/status.go`: keep the local copy, set `Synced=False` with reason `ExportMissing`, and emit an `ExportMissing` event (FR-020, data-model.md State transitions)
- [ ] T035 [US2] Handle key changes in `pkg/controller/secretsharing/render.go` and `pkg/controller/secretsharing/pull.go`: a key removed from the source is removed from the copy on the next sync; a key listed in `data-model.md` `SecretExport.spec.keys` but missing from the source sets `Synced=False` with reason `SourceKeyMissing` and keeps the last synced data (Edge Cases)
- [ ] T036 [US2] Update `SecretImport.status.lastSyncTime` and `SecretImport.status.sourceResourceVersion` on every successful sync, including no-op syncs, in `pkg/controller/secretsharing/controller.go` (FR-032, User Story 2 acceptance scenario 3)
- [ ] T037 [US2] Add the periodic resync backstop flag (default 10 min for local copies) in `cmd/kube-controller-manager/app/options/` and wire it into the informer factory in `pkg/controller/secretsharing/controller.go` (Assumptions, Sync timing)

**Checkpoint**: Rotation works for all imports of an export. Removing and deleting are covered in US3.

---

## Phase 5: User Story 3 - Owner can remove a consumer without breaking running workloads (Priority: P1)

**Goal**: Removing a namespace from the list never changes its copies. Deleting an import removes only the copy the controller created. Deleting an export leaves copies in place.

**Independent Test**: Import into `checkout`, remove `checkout` from the list, confirm the copy still exists, is unchanged, and still updates on source change.

### Tests for User Story 3 ⚠️

- [ ] T038 [P] [US3] Add unit tests in `pkg/controller/secretsharing/consumers_test.go` for the consumer state transition to `unlisted` when a namespace leaves the list while it still holds an import or copy (`data-model.md` `Consumer`, FR-019)
- [ ] T039 [P] [US3] Add an integration test `test/integration/secretsharing/removal_test.go` covering: removing a consumer changes nothing in its namespace (SC-003); the copy still updates on source change; deleting the import removes only the controller-created copy; an unmanaged object with the same name is untouched; deleting the export keeps copies (FR-020, FR-021)

### Implementation for User Story 3

- [ ] T040 [US3] Mark removed consumers as `listed: false` in `SecretExport.status.consumers` in `pkg/controller/secretsharing/status.go`, keeping them while an import or copy remains (FR-019, `data-model.md` `Consumer`, contracts/secretsharing-api.md Status shape)
- [ ] T041 [US3] Make the removal path a no-op on copies in `pkg/controller/secretsharing/controller.go`: a consumer change enqueues the export for status only and never writes or deletes a local object (FR-019, SC-003)
- [ ] T042 [US3] Handle import deletion in `pkg/controller/secretsharing/pull.go`: the garbage collector removes the owned copy (research.md §4), and the controller checks the managed label and source annotations before any delete, so only its own object is removed (FR-021)
- [ ] T043 [US3] Handle export deletion in `pkg/controller/secretsharing/controller.go`: enqueue bound imports so they report `ExportMissing`, and leave their copies in place (FR-020, Edge Cases)
- [ ] T044 [US3] Clear the status entry for a consumer once the team has removed its copy or import, in `pkg/controller/secretsharing/status.go` (`data-model.md` `Consumer lifecycle`)

**Checkpoint**: Removal and deletion behave as specified. Push, ConfigMap and remote stories are independent.

---

## Phase 6: User Story 4 - Push registry and CA material into every new namespace (Priority: P1)

**Goal**: A push export writes a copy into every namespace that is a listed consumer and carries `sharing.k8s.io/accept-push: "true"`. Existing unmanaged copies are adopted.

**Independent Test**: Push export with an empty selector. Two labelled namespaces get the copy, one unlabelled namespace gets none. Adding the label gives a copy within one resync.

### Tests for User Story 4 ⚠️

- [ ] T045 [P] [US4] Add unit tests in `pkg/controller/secretsharing/push_test.go` for the target set `(explicit ∪ selector) ∖ excluded`, intersected with `accept-push`, and for label removal keeping the existing copy (User Story 4 acceptance scenario 2, Edge Cases)
- [ ] T046 [P] [US4] Add an integration test `test/integration/secretsharing/push_test.go` for: copies in labelled namespaces only; the copy appears after the label is added (within one resync); adoption of an unmanaged `regcred` with an `Adopted` event and no pod restart (FR-023, User Story 4 acceptance scenario 4); `push.targetName` naming (User Story 4 acceptance scenario 3); and a ConfigMap push (User Story 4 acceptance scenario 5)

### Implementation for User Story 4

- [ ] T047 [US4] Create `pkg/controller/secretsharing/push.go` for fan-out: compute the target set from T009, intersect with namespaces labelled `sharing.k8s.io/accept-push: "true"`, and name each copy `data-model.md` `SecretExport.spec.push.targetName`, defaulting to `data-model.md` `SecretExport.spec.secretName` (FR-005, FR-006). Copies have no owner reference (research.md §4)
- [ ] T048 [US4] Implement adoption in `pkg/controller/secretsharing/push.go`: an unmanaged object with the target name gets the managed label, its data replaced, and an `Adopted` event on the export and on the copy. Do not delete and recreate (FR-023, research.md §6)
- [ ] T049 [US4] Add a Namespace event handler in `pkg/controller/secretsharing/controller.go` that enqueues exports whose selector or `accept-push` rule could match the changed namespace (research.md §5)
- [ ] T050 [US4] Pace push writes with a per-namespace rate limit through the workqueue in `pkg/controller/secretsharing/push.go` so a 4,000-namespace fan-out does not burst the apiserver (research.md §6, SC-002)
- [ ] T051 [US4] Support `data-model.md` `SecretExport.spec.push.as` set to `ConfigMap` in `pkg/controller/secretsharing/push.go` and `pkg/controller/secretsharing/render.go`: shared keys become string data entries, with no type (FR-011, data-model.md `Local copy` Type row)
- [ ] T052 [US4] Treat a removed `accept-push` label as a removed consumer in `pkg/controller/secretsharing/push.go`: the copy is kept and the namespace is `listed: false` (Edge Cases, User Story 3)

**Checkpoint**: Push works for labelled namespaces with adoption and pacing.

---

## Phase 7: User Story 5 - Consumer imports a CA bundle as a ConfigMap (Priority: P2)

**Goal**: A pull import with `SecretImport.spec.target.as: ConfigMap` produces a ConfigMap with the shared keys as string data and updates on rotation.

**Independent Test**: Export a CA key, import with `as: ConfigMap`, confirm the ConfigMap has the key as `data` and updates on rotation.

### Tests for User Story 5 ⚠️

- [ ] T053 [P] [US5] Add unit test cases to `pkg/controller/secretsharing/render_test.go` for the ConfigMap representation: the type is dropped and only data entries remain (`data-model.md` `Local copy` Type row, Edge Cases on source type changes)
- [ ] T054 [P] [US5] Add an integration test `test/integration/secretsharing/configmap_test.go`: an import with `as: ConfigMap` produces a ConfigMap with string data, the source rotates and the ConfigMap updates, and an unmanaged ConfigMap with the same name is not overwritten (User Story 5 acceptance scenarios 1 and 2, FR-023)

### Implementation for User Story 5

- [ ] T055 [US5] Add the ConfigMap branch to `pkg/controller/secretsharing/render.go`, selected by `data-model.md` `SecretImport.spec.target.as`
- [ ] T056 [US5] Extend `pkg/controller/secretsharing/pull.go` to create and update ConfigMaps with the same managed label, annotations, owner reference and no-op write rule as Secrets, and the same conflict handling as T026 for unmanaged ConfigMaps

**Checkpoint**: ConfigMap representation works for pull imports.

---

## Phase 8: User Story 6 - Share a Secret with a peer cluster (Priority: P2)

**Goal**: A remote import in a consuming namespace fetches from a peer cluster's export without any credential in the consuming namespace. The peer serves only to a configured cluster and a listed namespace.

**Independent Test**: Two test clusters with the operator setup. Export lists the remote cluster and namespace. The remote import syncs, reports `Synced=True`, and refreshes after a source change.

### Tests for User Story 6 ⚠️

- [ ] T057 [P] [US6] Add unit tests in `pkg/controller/secretsharing/remote_test.go` for error shaping (HTTP status and first 512 bytes of the body, or the dial or TLS error, with no values) and the redirect limit (3 hops allowed, a fourth fails with `redirect limit reached`) (FR-015, FR-034, contracts/peer-share-endpoint.md Errors)
- [ ] T058 [P] [US6] Add unit tests in `pkg/controller/secretsharing/peerserver/handler_test.go` for the authorization order in contracts/peer-share-endpoint.md: 401 with no authenticated identity; 403 when the identity is not a configured peer; 403 when the namespace is not listed for that cluster; 403 for an excluded namespace; 404 for a missing export. The handler never falls back to another identity or namespace (FR-025)
- [ ] T059 [P] [US6] Add a unit test in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go` asserting that the default `view`, `edit` and `admin` ClusterRoles do not match `secretexports/peerdata` (FR-027, research.md §9 Verify 2)
- [ ] T060 [P] [US6] Add an integration test `test/integration/secretsharing/remote_test.go` with two in-process API servers: the remote import syncs to `Synced=True` with a last sync time; removing the requesting namespace from `data-model.md` `SecretExport.spec.remoteConsumers` makes the next sync fail with `RemoteUnavailable` and the local copy stays (User Story 6 acceptance scenarios 1, 2, 3)

### Implementation for User Story 6

- [ ] T061 [US6] Run the Verify spike from research.md §9 items 1: confirm the structured authentication configuration maps the issuer claim to a cluster ID readable from request user info `extra`. Record the result in `specs/001-secret-sharing/research.md`. If it does not, use the issuer-to-cluster-ID map on the peer instead (research.md §9 Verify 1)
- [ ] T062 [US6] Add the operator peer configuration to `cmd/kube-controller-manager/app/options/`: per peer `clusterID` (DNS label, `data-model.md` Peer cluster), `server`, optional `caBundle`, and `audience`. System roots apply when no `caBundle` is set (FR-015)
- [ ] T063 [US6] Create `pkg/controller/secretsharing/remote.go` with an HTTP client that trusts the peer's `caBundle` or system roots, follows at most 3 redirects, and shapes errors as in contracts/peer-share-endpoint.md Errors. Remote messages never include Secret values (FR-034)
- [ ] T064 [US6] Add projected-token handling in `pkg/controller/secretsharing/remote.go`: a `TokenRequest` for the controller's own service account with the peer's `audience`, re-issued before expiry. A failed refresh sets `RemoteUnavailable` on affected imports with the reason in the message (Edge Cases, research.md §9)
- [ ] T065 [US6] Refresh remote imports from `data-model.md` `SecretImport.spec.source.clusterID` every 60 s by default, operator-configurable, in `pkg/controller/secretsharing/controller.go` and `pkg/controller/secretsharing/remote.go` (FR-017). Connectivity loss sets `RemoteUnavailable` and never deletes a copy (FR-022)
- [ ] T066 [US6] Create `pkg/controller/secretsharing/peerserver/handler.go` for `GET /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/peerdata?consumerNamespace=`. It checks the steps in contracts/peer-share-endpoint.md in order, renders with `pkg/controller/secretsharing/render.go`, and returns `SecretSharePayload` (FR-025, FR-026)
- [ ] T067 [US6] Register the `peerdata` subresource on `secretexports` in `pkg/registry/sharing/secretexport/storage/storage.go`, served only with the gate on, and route it to the handler from T066 (contracts/secretsharing-api.md Resources)
- [ ] T068 [US6] Add the remote fetch metrics calls from T019 to `pkg/controller/secretsharing/remote.go` (`secretsharing_remote_fetch_total` and `secretsharing_remote_fetch_duration_seconds`, contracts/peer-share-endpoint.md Metrics)

**Checkpoint**: Remote sharing works and is authorized per cluster and namespace.

---

## Phase 9: User Story 7 - Consumer gets a fast, clear failure when not allowed (Priority: P2)

**Goal**: Creation errors name the export and the namespace and state the reason, for both unlisted namespaces and missing exports.

**Independent Test**: Create an import in an unlisted namespace and one with a typo in the export name. Compare the messages.

### Tests for User Story 7 ⚠️

- [ ] T069 [P] [US7] Add a create-check matrix in `pkg/registry/sharing/secretimport/create_check_test.go`: listed (allowed), unlisted (422), missing export (404), excluded (422), bootstrap inside the 15-minute window (allowed), bootstrap outside the window (422). Assert the message shapes in contracts/secretsharing-api.md Creation-time errors (research.md §13)
- [ ] T070 [P] [US7] Add integration cases to `test/integration/secretsharing/create_test.go`: an unlisted namespace is rejected at creation (SC-004), and a typo in the export name is rejected with a not-found message naming the export and `payments` (User Story 7 acceptance scenarios 1 and 2)

### Implementation for User Story 7

- [ ] T071 [US7] Refine the messages in `pkg/registry/sharing/secretimport/create_check.go` to match contracts/secretsharing-api.md Creation-time errors exactly, including the bootstrap-window case (FR-024)

---

## Phase 10: User Story 8 - On-call engineer checks import health without reading values (Priority: P2)

**Goal**: A view-only user sees import health, last sync time, source version and reason with no Secret values. `kubectl describe` and list output carry no data.

**Independent Test**: With view access and no Secret read access, describe a healthy import and a failed one. Output shows status, last sync time and reason, with no values.

### Tests for User Story 8 ⚠️

- [ ] T072 [P] [US8] Add a describe test in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` that asserts the output for `SecretExport` and `SecretImport` contains status, consumers and conditions, and no data values (FR-029, User Story 8 acceptance scenario 1)
- [ ] T073 [P] [US8] Add an integration test `test/integration/secretsharing/rbac_test.go`: a view-only user can read exports and imports including status, and cannot read the Secret the controller produced unless the namespace's existing Secret permissions allow it (FR-028, FR-029, User Story 8 acceptance scenario 3)

### Implementation for User Story 8

- [ ] T074 [US8] Add `describe` output for `SecretExport` and `SecretImport` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`: status, `SecretExport.status.consumers`, conditions and reasons, and never Secret data (research.md §12)
- [ ] T075 [US8] Add table columns for both kinds in `pkg/printers/internalversion/printers.go` (name, `Synced` status, reason, `SecretImport.status.lastSyncTime`), with no data column (research.md §12)
- [ ] T076 [US8] Add `get`, `list`, `watch` on `secretexports` and `secretimports` (including `status`) to the default `view` ClusterRole, and `create`, `update`, `delete` to `edit`, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Add no Secret read permission (FR-028, FR-029)

---

## Phase 11: User Story 9 - Operator enables the feature safely (Priority: P3)

**Goal**: The gate controls the whole feature. Default exclusions apply everywhere. Turning the gate off leaves copies as ordinary objects that no longer update.

**Independent Test**: Enable the gate, create an export and import, disable the gate, confirm the copy remains and stops updating.

### Tests for User Story 9 ⚠️

- [ ] T077 [P] [US9] Add an integration test `test/integration/secretsharing/gate_test.go`: with the gate off the resource types are not served and the controller does not run; with the gate on they are served; after turning the gate off, copies remain present and do not update (FR-037, FR-039, User Story 9 acceptance scenarios 1 and 2)
- [ ] T078 [P] [US9] Add unit cases to `pkg/controller/secretsharing/consumers_test.go` for the default exclusions: an empty selector never matches `kube-system`, `kube-public` or `kube-node-lease`, and an explicit listing of an excluded namespace yields the `ExcludedNamespaceListed` condition and no copy (FR-038, Edge Cases)

### Implementation for User Story 9

- [ ] T079 [US9] Set the `SecretExport.status.conditions` entry `ExcludedNamespaceListed` with `ExcludedNamespace` reason and the namespace-named message in `pkg/controller/secretsharing/status.go`, using the exclusion set from T009 (contracts/secretsharing-api.md Status shape)
- [ ] T080 [US9] Confirm in `cmd/kube-controller-manager/app/controller_descriptor.go` that the controller is not constructed when the gate is off, and that the excluded-namespace flag from T007 reaches the controller config (FR-037, FR-038)

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Generated output, verification, and checks that span stories

- [ ] T081 Run `make update` after all phases to refresh generated deepcopy, conversion, protobuf, OpenAPI, clients and swagger, and confirm no generated file differs from the generator output
- [ ] T082 [P] Add round-trip fuzzing coverage for both kinds in `pkg/apis/sharing/fuzzer/fuzzer.go` and confirm `pkg/apis/sharing/v1alpha1` passes the round-trip test
- [ ] T083 [P] Audit logging, events, status, metrics and error messages in `pkg/controller/secretsharing/` and `pkg/controller/secretsharing/peerserver/` for Secret values, consumer namespace names in metric labels, and source names in metric labels (FR-029, FR-034, FR-036, Key invariants 4). Fix any findings
- [ ] T084 Run `make test WHAT=./pkg/controller/secretsharing GOFLAGS=-v`, `make test WHAT=./pkg/apis/sharing/validation`, and `make test WHAT=./pkg/registry/sharing/...`, and fix failures
- [ ] T085 Run `make test-integration WHAT=./test/integration/secretsharing` and fix failures
- [ ] T086 Walk through `specs/001-secret-sharing/quickstart.md` sections 1 to 10 against a local cluster built with the gate on, and record any step that differs from the expected output in the quickstart
- [ ] T087 Run `make verify` and resolve every reported issue (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 can run immediately. T005 depends on T002 to T004.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational. US1 is the MVP. US2 and US3 extend US1's sync loop, so they follow it in practice. US4, US5 and US6 extend the same render and write paths.
- **Polish (Final Phase)**: Depends on the stories you intend to ship.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after Foundational. Builds on T027 from US1 (the sync loop), so it is best done right after US1.
- **US3 (P1)**: Starts after Foundational. Uses the status code from US1 (T028) and the sync loop from US2.
- **US4 (P1)**: Starts after Foundational. Reuses render (T024) and the namespace-pacing workqueue. Independent of US2 and US3 except for shared controller files.
- **US5 (P2)**: Starts after US1, since it extends pull (T025, T026) with the ConfigMap representation.
- **US6 (P2)**: Starts after Foundational and US1 (T024 render, T029 check). Independent of US4 and US5.
- **US7 (P2)**: Starts after US1 (T029 is the check it refines).
- **US8 (P2)**: Starts after Foundational. Independent of other stories.
- **US9 (P3)**: Starts after Foundational and T006 and T007. Verifies the gate across stories.

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Models (render, consumers) before services (pull, push, remote)
- Services before controller wiring
- Core implementation before integration

### Parallel Opportunities

- Setup: T003 and T004 in parallel, after T002
- Foundational: T006, T007, T008, T009, T010, T011, T012, T015, T016, T018, T019, T020, T021 are in different files and can run in parallel after T005
- Each story's test tasks marked [P] can run in parallel
- Once Foundational is done, US1, US4, US6 (remote), US8 and US9 can be staffed in parallel, since they touch different files

---

## Parallel Example: User Story 1

```bash
# Launch the two US1 tests together (they fail until implementation lands):
Task: "Unit tests for key selection and rename in pkg/controller/secretsharing/render_test.go"
Task: "Integration test for pull end to end in test/integration/secretsharing/secretsharing_test.go"

# Then, after T024 render.go lands, pull.go and the check run in different files:
Task: "Create the pull writer in pkg/controller/secretsharing/pull.go"
Task: "Create the create-time check in pkg/registry/sharing/secretimport/create_check.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run T022 and T023, then the pull steps of quickstart.md section 2
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: pull to named namespaces (MVP)
3. US2 and US3: rotation and removal safety, which make pull safe to run in production
4. US4: push and adoption, which unlocks the registry and CA migration
5. US5, US6, US7, US8, US9 in priority order
6. Polish once the stories you ship are complete

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task
- `[Story]` maps each task to one user story from spec.md for traceability
- Each user story is independently testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group. Commit messages carry no `@mentions`, no `fixes #` and no `Co-authored-by:` (AGENTS.md)
- Decisions made without a reviewer in the loop, recorded here for review:
  - Tests are included because the plan and research name a test strategy, even though the spec does not explicitly request TDD.
  - `SourceKeyMissing` is added as a sync reason (T020, T035). The spec requires a reason and lists the minimum set.
  - `SecretImport.spec.target.name` is resolved at sync time rather than defaulted in the stored object (T004, T024).
  - The creation check and the excluded-namespace helper live in the apiserver registry path and share code with the controller through `pkg/controller/secretsharing/consumers.go` (T009, T029).
- Outside the task list: the API review request for `sharing.k8s.io` (research.md §1 Risk) must go out before the controller work merges. The release tooling sets the gate version (research.md §3 and Open items).
- `.specify/memory/constitution.md` is still the unfilled template, so no constitution principles were checked.
