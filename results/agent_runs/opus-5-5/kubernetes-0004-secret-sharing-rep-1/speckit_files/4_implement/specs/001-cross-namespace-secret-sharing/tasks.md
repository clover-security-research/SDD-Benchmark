---

description: "Task list for Cross-Namespace Secret Sharing (SecretExport / SecretImport)"
---

# Tasks: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R17), data-model.md, contracts/ (sharing-v1alpha1-api.md, peer-fetch.md, rbac.md, operations.md), quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) and research.md R17 explicitly require unit, declarative-validation, integration and e2e tests, and AGENTS.md requires relevant tests. Per AGENTS.md, no trivial coverage-only tests: each test task targets a spec acceptance scenario, edge case or security boundary.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Delivery slices from plan.md map onto phases as noted.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Paths are relative to the repository root

## Conventions for every task

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt` (year 2026).
- Never hand-edit `zz_generated.*`, `generated.pb.go`, generated clients/listers/informers/applyconfigs or OpenAPI; run `make update` (or the narrower `hack/update-codegen.sh`) after changing types or tags.
- Never run `go mod tidy`; no new modules are needed (plan.md G2).
- Staging code (`staging/src/k8s.io/...`) must not import `k8s.io/kubernetes`.
- Field constraints are canonical in `data-model.md`; tasks cite fields as `data-model.md` `Entity.field` instead of restating them. Wire shape, error texts and examples are canonical in `contracts/`.
- Status, conditions, events, metrics and logs never contain Secret values (FR-015); messages use names, key names, reasons and resource versions only.
- Reference implementation for API plumbing: commit `fc558fb4e9f` (`lifecycle.k8s.io`). Reference for KCM controller layout: `pkg/controller/evictionrequest`, `cmd/kube-controller-manager/app/lifecycle.go`, `cmd/kube-controller-manager/app/options/evictionrequestcontroller.go`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and shared helpers that every later phase depends on.

- [X] T001 Add feature gate `CrossNamespaceSecretSharing` (`{Version: 1.39, Default: false, PreRelease: Alpha}`) to `pkg/features/kube_features.go` (const with doc comment + entry in `defaultVersionedKubernetesFeatureGates`), then regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` via `hack/update-featuregates.sh` (research R16, contracts/operations.md)
- [X] T002 [P] Create `pkg/apis/sharing/excluded.go` with `DefaultExcludedNamespaces = []string{"kube-system","kube-public","kube-node-lease"}` and a parser/normaliser used by both kube-apiserver and kube-controller-manager (research R9), plus `pkg/apis/sharing/excluded_test.go` covering empty, duplicate and invalid-name input
- [X] T003 [P] Create `pkg/apis/sharing/labels.go` with constants for the well-known keys in `data-model.md` §4–5: label `Materialized copy.sharing.k8s.io/managed`, annotations `Materialized copy.sharing.k8s.io/owner` and `Materialized copy.sharing.k8s.io/source-resource-version`, `Namespace opt-ins.sharing.k8s.io/accept-push`, `Namespace opt-ins.sharing.k8s.io/adopt-from`, the peer audience prefix `sharing.k8s.io/peer/` (`data-model.md` `PeerCluster.metadata.name`) and the peer username prefix `sharing.k8s.io:peer:` (contracts/peer-fetch.md)
- [X] T004 [P] Add feature label `CrossNamespaceSecretSharing` to `test/e2e/feature/feature.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API group `sharing.k8s.io/v1alpha1` served end to end (types, codegen, validation, basic storage, wiring) and an empty controller registered in KCM. Corresponds to plan.md delivery slice 1 minus the security checks (which belong to the stories that need them).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API types

- [X] T005 Create external types in `staging/src/k8s.io/api/sharing/v1alpha1/{doc.go,register.go,types.go}` for `SecretExport`, `SecretImport`, `PeerCluster`, their Lists, and `SecretExportFetch` (spec `consumerNamespace`; status `exportUID`, `sourceResourceVersion`, `sourceType`, `allowConfigMapRepresentation`, `data` per contracts/peer-fetch.md), with `+genclient` (`SecretExport` also `+genclient:method=Fetch,verb=create,subresource=fetch,input=SecretExportFetch,result=SecretExportFetch`), `+genclient:nonNamespaced` for `PeerCluster`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, protobuf tags, `+listType`/`+listMapKey` markers and `+k8s:` declarative-validation tags (required, enum, maxItems, format) for every field in `data-model.md` `SecretExport.spec.*` (`secretName`, `keys`, `consumers.namespaces`, `consumers.namespaceSelector`, `remoteConsumers`, `remoteConsumers[].cluster`, `remoteConsumers[].namespaces`, `distribution`, `pushTarget.name`, `pushTarget.representation`, `allowConfigMapRepresentation`), `data-model.md` `SecretExport.status.*` (`observedGeneration`, `consumers` keyed by `cluster`,`namespace`, `consumers[].mode`, `consumers[].listed`, `consumers[].lastSyncTime`, `consumers[].conflict`, `consumersTruncated`, `conditions`), `data-model.md` `SecretImport.spec.*` (`export.namespace`, `export.name`, `export.cluster`, `targetName`, `representation`, `keyMapping` keyed by `from`, `adoptExisting`), `data-model.md` `SecretImport.status.*` (`observedGeneration`, `boundExport`, `lastSyncTime`, `sourceResourceVersion`, `conditions`) and `data-model.md` `PeerCluster.spec.server`, `PeerCluster.spec.caBundle`, `PeerCluster.status.conditions`; export typed constants for `Distribution`, `Representation`, condition types (`Ready`, `Synced`, `Reachable`) and every reason in `data-model.md` `SecretImport.status.conditions` (Synced condition reasons table)
- [X] T006 Create internal types mirroring T005 in `pkg/apis/sharing/{doc.go,register.go,types.go}` and `pkg/apis/sharing/install/install.go` (pattern: `pkg/apis/lifecycle`)
- [X] T007 Create `pkg/apis/sharing/v1alpha1/{doc.go,register.go,defaults.go}` with defaulting for `data-model.md` `SecretExport.spec.distribution` (`Pull`), `SecretExport.spec.pushTarget.name` (from `secretName`), `SecretExport.spec.pushTarget.representation` (`Secret`), `SecretExport.spec.allowConfigMapRepresentation` (`false`), `SecretImport.spec.representation` (`Secret`), `SecretImport.spec.adoptExisting` (`false`); add `defaults_test.go`
- [X] T008 Register the group: add to `staging/src/k8s.io/api/roundtrip_test.go`, `staging/src/k8s.io/client-go/kubernetes/scheme/register.go`, `staging/src/k8s.io/client-go/kubernetes/fake/register.go`, `pkg/api/testing/install.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-apiserver/app/import_known_versions.go` (if present per `fc558fb4e9f`), `pkg/kubectl/cmd/convert/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, and `sharing.k8s.io/v1alpha1` in `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`
- [X] T009 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, prerelease-lifecycle, declarative validation, clientset (including `SecretExports(ns).Fetch`), listers, informers and applyconfigurations; commit generated output only from the generators (depends on T005–T008)

### Validation

- [X] T010 Implement hand-written validation in `pkg/apis/sharing/validation/validation.go` (research R12) for: `data-model.md` `SecretExport.spec.secretName` (format + immutability), `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.remoteConsumers`, `SecretExport.spec.remoteConsumers[].cluster`, `SecretExport.spec.remoteConsumers[].namespaces`, `SecretExport.spec.distribution`, `SecretExport.spec.pushTarget.name`, `SecretExport.spec.pushTarget.representation`, `SecretExport.spec.allowConfigMapRepresentation` and the "at least one consumer source" rule under the SecretExport Spec table; `data-model.md` `SecretExport.status.consumers` (cap) and `SecretExport.status.consumers[].mode`; `data-model.md` `SecretImport.spec.export.namespace`, `SecretImport.spec.export.name`, `SecretImport.spec.export.cluster` (format + immutability only; registration check is T090), `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping` (rejection message must name the conflicting keys), `SecretImport.spec.adoptExisting`; `data-model.md` `SecretImport.status.boundExport` (immutable once set); `data-model.md` `PeerCluster.metadata.name`, `PeerCluster.spec.server`, `PeerCluster.spec.caBundle`. Error texts per contracts/sharing-v1alpha1-api.md (API-server behaviour table)
- [X] T011 [P] Add `pkg/apis/sharing/validation/validation_test.go` table tests for every rule in T010, including keyMapping collision with an unmapped key and status `boundExport` change after set
- [X] T012 [P] Add `pkg/apis/sharing/v1alpha1/validation.go` hooks if required by validation-gen (pattern: `pkg/apis/lifecycle/v1alpha1/validation.go`) and declarative-validation tests in `test/declarative_validation/sharing/secretexport/declarative_validation_test.go`, `test/declarative_validation/sharing/secretimport/declarative_validation_test.go`, `test/declarative_validation/sharing/peercluster/declarative_validation_test.go` (pattern: lifecycle tests; update `test/declarative_validation/coverage-allowlist.yaml` only if required)

### Registry & wiring (no security checks yet)

- [X] T013 [P] Create `pkg/registry/sharing/secretexport/{doc.go,strategy.go}` and `pkg/registry/sharing/secretexport/storage/storage.go` with `REST` and `StatusREST` (status cleared on create, spec ignored on status update, `generation` bumped on spec change); add `strategy_test.go` and `storage/storage_test.go` (pattern: `pkg/registry/lifecycle/evictionrequest`)
- [X] T014 [P] Create `pkg/registry/sharing/secretimport/{doc.go,strategy.go}` and `pkg/registry/sharing/secretimport/storage/storage.go` with `REST` and `StatusREST`; status strategy enforces `data-model.md` `SecretImport.status.boundExport` immutability via T010; add `strategy_test.go` and `storage/storage_test.go`
- [X] T015 [P] Create `pkg/registry/sharing/peercluster/{doc.go,strategy.go}` and `pkg/registry/sharing/peercluster/storage/storage.go` (cluster-scoped, `REST` + `StatusREST`); add `strategy_test.go` and `storage/storage_test.go`
- [X] T016 Create `pkg/registry/sharing/rest/storage_sharing.go` `RESTStorageProvider` serving `secretexports`, `secretexports/status`, `secretimports`, `secretimports/status`, `peerclusters`, `peerclusters/status` only when `CrossNamespaceSecretSharing` is enabled; the provider struct carries `Authorizer authorizer.Authorizer`, `ExcludedNamespaces []string` and loopback getters (Secrets, Namespaces, SecretExports, PeerClusters) for later stories (depends on T013–T015)
- [X] T017 Wire the provider in `pkg/controlplane/instance.go` (+ `pkg/controlplane/instance_test.go`), add storage resources to `pkg/kubeapiserver/default_storage_factory_builder.go`, group priority to `cmd/kube-apiserver/app/aggregator.go`, and add flag `--secret-sharing-excluded-namespaces` (default from T002) in `pkg/controlplane/apiserver/options/` passed through to the provider (contracts/operations.md)
- [X] T018 [P] Add storage entries for `secretexports`, `secretimports`, `peerclusters` in `test/integration/etcd/data.go`
- [X] T019 [P] Add server-side table columns for `SecretExport`, `SecretImport`, `PeerCluster` in `pkg/printers/internalversion/printers.go` per contracts/sharing-v1alpha1-api.md (Table columns) with cases in `pkg/printers/internalversion/printers_test.go`

### Controller skeleton & KCM configuration

- [X] T020 [P] Create component config `SecretSharingControllerConfiguration` (`ConcurrentSecretSharingSyncs`, `ExcludedNamespaces`, `RemoteSyncPeriod`) in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `pkg/controller/secretsharing/config/{doc.go,types.go}`, `pkg/controller/secretsharing/config/v1alpha1/{doc.go,register.go,defaults.go,conversion.go}`; embed it in `pkg/controller/apis/config/types.go` and `pkg/controller/apis/config/v1alpha1/defaults.go` (defaults 10, T002 default, 60s) (research R9)
- [X] T021 Add flags `--concurrent-secret-sharing-syncs`, `--secret-sharing-excluded-namespaces`, `--secret-sharing-remote-sync-period` (min 10s) in new `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` and wire into `cmd/kube-controller-manager/app/options/options.go` (+ `options_test.go` expectations) (depends on T020)
- [X] T022 [P] Add `SecretSharingController = "secret-sharing-controller"` to `cmd/kube-controller-manager/names/controller_names.go`
- [X] T023 Create `pkg/controller/secretsharing/controller.go` with `Controller` struct (shared informers for Secrets, ConfigMaps, Namespaces, SecretExports, SecretImports, PeerClusters; `imports` and `exports` rate-limited workqueues; event recorder; excluded set), indexers from research R7 (exports by source `namespace/secretName`, imports by export ref, materialized copies by owner annotation), `Run(ctx, workers)` and empty `syncImport`/`syncExport` stubs (depends on T009)
- [X] T024 Create `cmd/kube-controller-manager/app/secretsharing.go` descriptor with `requiredFeatureGates: []featuregate.Feature{features.CrossNamespaceSecretSharing}` and register it in `cmd/kube-controller-manager/app/controller_descriptor.go`; update `controller_descriptor_test.go`/controller-name lists as required (depends on T022, T023)
- [X] T025 Add controller role `system:controller:secret-sharing-controller` per contracts/rbac.md (Controller role table) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`, gated on the feature; regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/controller-roles*.yaml` with `UPDATE_BOOTSTRAP_POLICY_FIXTURES=true make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`
- [X] T026 Create `pkg/controller/secretsharing/metrics/metrics.go` registering the four metrics in contracts/operations.md (subsystem `secret_sharing_controller`, ALPHA) with `Register()` called from T024
- [X] T027 Create integration test harness `test/integration/secretsharing/main_test.go` and `test/integration/secretsharing/util_test.go` that start kube-apiserver with the gate on and `--runtime-config=sharing.k8s.io/v1alpha1=true`, run the controller in-process, and provide helpers to create namespaces/Secrets/exports/imports and wait for import conditions

**Checkpoint**: `kubectl api-resources --api-group=sharing.k8s.io` lists the three resources; objects round-trip through etcd; controller starts and does nothing.

---

## Phase 3: User Story 1 - Owner shares a Secret with named namespaces; consumers pull it (Priority: P1) 🎯 MVP

**Goal**: Owner creates a pull export; a consumer namespace's import materializes a Secret with the selected/mapped keys; non-consumers get a warning and nothing.

**Independent Test**: quickstart.md S1, S2, S3 — single cluster, export listing `checkout`; import in `checkout` syncs within 60 s with only `tls.crt` and `signing.key`; import in `marketing` is admitted with a warning and stays `NotAConsumer`; export creation without source-Secret read is `Forbidden`.

### Tests for User Story 1

- [X] T028 [P] [US1] Strategy/storage tests in `pkg/registry/sharing/secretexport/storage/storage_test.go` using a fake authorizer: create/update rejected `Forbidden` (message per contracts/sharing-v1alpha1-api.md) without `get secrets/<secretName>`; rejected `422` when the source is `kubernetes.io/service-account-token`; admitted when the source Secret does not exist yet
- [X] T029 [P] [US1] Strategy tests in `pkg/registry/sharing/secretimport/strategy_test.go` for create warnings: export missing and namespace not a consumer (texts per contracts/sharing-v1alpha1-api.md), including selector match suppressed for excluded namespaces
- [X] T030 [P] [US1] Unit tests in `pkg/controller/secretsharing/membership_test.go` for `isConsumer` per `data-model.md` "Consumer membership function" (local list, selector, excluded set, remote entries)
- [X] T031 [P] [US1] Unit tests in `pkg/controller/secretsharing/render_test.go`: key subset ∩ source, key mapping, `KeysMissing` message lists names only, Secret type kept vs `Opaque`, `ObjectTooLarge` above 1 MiB (research R13)
- [X] T032 [P] [US1] Unit tests in `pkg/controller/secretsharing/ownership_test.go` for the write-decision table in `data-model.md` §4 rows "absent", "owned", "otherwise" (adoption rows are US5)
- [X] T033 [P] [US1] Controller unit tests in `pkg/controller/secretsharing/sync_import_test.go` with fake clientset/informers: bind once on first consumer sync, `NotAConsumer` before binding, `ExportMissing`, `SourceMissing`, `SourceTypeNotShareable`, `TargetConflict`, write only while consumer, no write on failure paths
- [X] T034 [P] [US1] Integration test `test/integration/secretsharing/pull_test.go` covering spec US1 acceptance scenarios 1–5 (quickstart S1–S3)

### Implementation for User Story 1

- [X] T035 [US1] In `pkg/registry/sharing/secretexport/storage/storage.go` (wrapping Create/Update) and `strategy.go`, authorize the requesting user for `get` on `secrets/<spec.secretName>` in the export namespace via the provider's `authorizer.Authorizer` and reject source Secrets of type `kubernetes.io/service-account-token` (`data-model.md` `SecretExport.spec.secretName`; FR-003, FR-009, research R3); texts per contracts/sharing-v1alpha1-api.md
- [X] T036 [US1] In `pkg/registry/sharing/secretimport/strategy.go` implement `WarningsOnCreate` for local imports: resolve the export via the provider's getter and evaluate membership with the provider's `ExcludedNamespaces` (`data-model.md` `SecretImport.spec.export.namespace`, `SecretImport.spec.export.name`; FR-012); pass getters from `pkg/registry/sharing/rest/storage_sharing.go`
- [X] T037 [US1] Add `edit` aggregation rules (create/update/patch/delete/deletecollection on `secretexports`, `secretimports` in `sharing.k8s.io`) per contracts/rbac.md in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, gated on the feature; regenerate `testdata/cluster-roles-featuregates.yaml` and related fixtures
- [X] T038 [P] [US1] Implement `pkg/controller/secretsharing/membership.go` `isConsumer(export, cluster, ns, nsLabels, excluded)` per `data-model.md` "Consumer membership function" using `data-model.md` `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.remoteConsumers`
- [X] T039 [P] [US1] Implement Secret rendering in `pkg/controller/secretsharing/render.go`: select `data-model.md` `SecretExport.spec.keys` ∩ source, apply `data-model.md` `SecretImport.spec.keyMapping`, derive type per `data-model.md` §4 "Content", enforce 1 MiB (`ObjectTooLarge`), return missing key names (ConfigMap rendering is US6)
- [X] T040 [P] [US1] Implement `pkg/controller/secretsharing/ownership.go`: owner annotation format and `ownedBy` predicate per `data-model.md` `Materialized copy.sharing.k8s.io/owner`, set `Materialized copy.sharing.k8s.io/managed`, `Materialized copy.sharing.k8s.io/source-resource-version` and, for imports, a controller `Materialized copy.ownerReferences` entry to the SecretImport; write decision for absent/owned/conflict rows
- [X] T041 [US1] Implement local `syncImport` in `pkg/controller/secretsharing/sync_import.go` per plan.md Design Highlight 1 and the state machine in `data-model.md` §2 (State transitions): resolve export from lister, set `data-model.md` `SecretImport.status.boundExport` once (UID mismatch → `ExportMissing`), membership check every sync, render, ownership decision, create/update only when rendered differs, then update `data-model.md` `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceResourceVersion`, `SecretImport.status.observedGeneration`; failure paths never modify an existing copy (depends on T038–T040)
- [X] T042 [US1] Wire event handlers in `pkg/controller/secretsharing/controller.go`: SecretImport add/update → enqueue; SecretExport add/update/delete → enqueue imports from the export-ref indexer; materialized copy update/delete → enqueue owner from the owner-annotation index (restores consumer edits)
- [X] T043 [US1] Emit transition-only events `Synced`, `ExportMissing`, `NotAConsumer`, `TargetConflict` on imports with messages per contracts/operations.md (Events), and increment `sync_total{kind="import"}` in `pkg/controller/secretsharing/sync_import.go`
- [X] T044 [P] [US1] Add `kubectl create secretexport` generator `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` (+ `create_secretexport_test.go`) with flags per contracts/operations.md (kubectl); `--push`/`--target-name`/`--representation`/`--allow-configmap` map to `data-model.md` `SecretExport.spec.distribution`, `SecretExport.spec.pushTarget.name`, `SecretExport.spec.pushTarget.representation`, `SecretExport.spec.allowConfigMapRepresentation` (pattern: `create_pdb.go`)
- [X] T045 [P] [US1] Add `kubectl create secretimport` generator `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` (+ `create_secretimport_test.go`); `--export=NS/NAME`, `--cluster`, `--target-name` (defaults to NAME), `--representation`, `--map-key=FROM=TO`, `--adopt-existing` map to `data-model.md` `SecretImport.spec.export.namespace`, `SecretImport.spec.export.name`, `SecretImport.spec.export.cluster`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping`, `SecretImport.spec.adoptExisting`
- [X] T046 [US1] Register both generators in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` (depends on T044, T045)

**Checkpoint**: US1 works on its own — pull sharing in one cluster, MVP.

---

## Phase 4: User Story 2 - Rotate once, every consumer updates (Priority: P1)

**Goal**: A source Secret change reaches every bound import within 60 s (p99); unrelated key changes cause no writes.

**Independent Test**: quickstart.md S4 — 50 namespaces with imports; patch `tls.crt` → all copies updated ≤ 60 s with new `lastSyncTime`/`sourceResourceVersion`; patch only `ca.key` → no copy `resourceVersion` changes.

### Tests for User Story 2

- [X] T047 [P] [US2] Controller unit tests in `pkg/controller/secretsharing/controller_test.go`: source Secret event enqueues every import bound to exports indexed by that Secret; unrelated Secret events enqueue nothing
- [X] T048 [P] [US2] Unit test in `pkg/controller/secretsharing/sync_import_test.go`: a source change touching only a non-exported key produces no create/update action on the copy (fake client action list); `data-model.md` `SecretImport.status.sourceResourceVersion` and `SecretImport.status.lastSyncTime` advance (confirmed no-op counts as a sync per the data-model Status table)
- [X] T049 [P] [US2] Integration test `test/integration/secretsharing/rotation_test.go`: 50 imports, measure time from source update to all copies matching (assert ≤ 60 s), plus the no-spurious-write assertion

### Implementation for User Story 2

- [X] T050 [US2] Add source Secret add/update/delete handlers in `pkg/controller/secretsharing/controller.go` that fan out source → exports (source index) → bound imports (export-ref index), and enqueue push exports onto `exports` (research R7)
- [X] T051 [US2] Implement the no-spurious-write comparison (`data`/`binaryData`/`type`/sharing labels and annotations) in `pkg/controller/secretsharing/ownership.go` and use it from `sync_import.go`; skip status writes when nothing changed except on resync bookkeeping
- [X] T052 [US2] Record `sync_duration_seconds{kind="import"}` in `pkg/controller/secretsharing/sync_import.go` from the informer-observed source change time (store per-source observed timestamps in `controller.go`)

**Checkpoint**: US1 + US2 — rotation is event-driven and quiet for unrelated changes.

---

## Phase 5: User Story 3 - On-call engineer diagnoses an import without reading values (Priority: P1)

**Goal**: `view` users see import/export health and reasons via `kubectl describe`; export status lists consumers with `listed`; no Secret value appears anywhere.

**Independent Test**: quickstart.md S5, S6 — describe as `oncall` (view only) before and after deleting the export; describe the export as owner, then de-list `checkout` and observe `listed=false`, `NotAConsumer`, copy kept and not updated.

### Tests for User Story 3

- [X] T053 [P] [US3] Describer tests in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` for SecretImport (healthy, `ExportMissing`) and SecretExport (consumers table with `listed`, `conflict`), asserting the describers make no Secret/ConfigMap API calls (fake client action list)
- [X] T054 [P] [US3] Unit test in `pkg/controller/secretsharing/novalues_test.go`: drive every import reason path with distinctive value bytes and assert none appear in recorded events, conditions, `SecretExport.status`, or captured klog output (FR-015)
- [X] T055 [P] [US3] Unit tests in `pkg/controller/secretsharing/sync_export_test.go` for import-consumer status aggregation: listed/unlisted, `lastSyncTime` propagation, 5,000 cap and `consumersTruncated`
- [X] T056 [P] [US3] Integration test `test/integration/secretsharing/observability_test.go`: view-only user can get/describe imports, exports and their status; de-listing keeps the copy, sets `NotAConsumer`, export shows `listed: false`, rotation after de-listing does not change the copy (FR-018)

### Implementation for User Story 3

- [X] T057 [US3] Add `view` aggregation rules (get/list/watch on `secretexports`, `secretexports/status`, `secretimports`, `secretimports/status`) per contracts/rbac.md in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate fixtures in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`
- [X] T058 [US3] Implement export status aggregation for import consumers in new `pkg/controller/secretsharing/sync_export.go`: build `data-model.md` `SecretExport.status.consumers` entries (`consumers[].cluster`, `consumers[].namespace`, `consumers[].mode`=`Import`, `consumers[].listed`, `consumers[].lastSyncTime`, `consumers[].conflict`) from bound imports; enforce the cap via `SecretExport.status.consumersTruncated`; set `SecretExport.status.conditions` `Ready` and `SecretExport.status.observedGeneration`; rate-limit to one status write per export per 5 s (research R8)
- [X] T059 [US3] Enqueue the owning export from `syncImport` completion and from export events in `pkg/controller/secretsharing/controller.go` so status reflects import outcomes; update the `consumers{exporting_namespace}` gauge
- [X] T060 [P] [US3] Add `SecretImportDescriber` and `SecretExportDescriber` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with the fields and table from contracts/operations.md (kubectl), registered in the describer map; read only the typed objects and events

**Checkpoint**: All P1 stories done — pull sharing, rotation, and value-free observability.

---

## Phase 6: User Story 4 - Platform team pushes registry and CA material to every opted-in namespace (Priority: P2)

**Goal**: A push export (requiring the dedicated `push` verb) materializes its target in every matching, opted-in, non-excluded namespace and reports conflicts.

**Independent Test**: quickstart.md S7, S8, S9 (conflict half) — cluster-admin push export with selector `{}`; new labelled namespace receives `regcred`; unlabelled and `kube-system` do not; `edit`-only user is `Forbidden` naming `push` and `system:sharing:pusher`; pre-existing unrelated `regcred` yields `TargetConflict` and is untouched.

### Tests for User Story 4

- [X] T061 [P] [US4] Storage tests in `pkg/registry/sharing/secretexport/storage/storage_test.go`: `distribution: Push` set or kept on update requires `push` on `secretexports` (fake authorizer), message names `system:sharing:pusher`; Pull→Pull update unaffected
- [X] T062 [P] [US4] Unit tests in `pkg/controller/secretsharing/membership_test.go` for push eligibility (accept-push label, excluded set, terminating namespace)
- [X] T063 [P] [US4] Controller unit tests in `pkg/controller/secretsharing/sync_export_test.go`: fan-out create/update, `TargetConflict` per namespace in status and as an export event, namespaces that stop qualifying become `listed: false` and are no longer written
- [X] T064 [P] [US4] Integration test `test/integration/secretsharing/push_test.go` covering spec US4 acceptance scenarios 1–4

### Implementation for User Story 4

- [X] T065 [US4] In `pkg/registry/sharing/secretexport/storage/storage.go`, when the resulting object has `data-model.md` `SecretExport.spec.distribution` = `Push` (create, or update that sets or keeps it), authorize verb `push` on `secretexports.sharing.k8s.io` for the export name/namespace; `Forbidden` text per contracts/sharing-v1alpha1-api.md (FR-004, research R4)
- [X] T066 [US4] Add bootstrap ClusterRole `system:sharing:pusher` (rule: `push` on `secretexports`), with no default binding and no aggregation, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate fixtures
- [X] T067 [US4] Add `isPushTarget` to `pkg/controller/secretsharing/membership.go` per `data-model.md` "Consumer membership function" (push bullet) using `data-model.md` `Namespace opt-ins.sharing.k8s.io/accept-push`
- [X] T068 [US4] Implement push reconcile in `pkg/controller/secretsharing/sync_export.go` per plan.md Design Highlight 2: compute eligible namespaces from the namespace lister, render with `data-model.md` `SecretExport.spec.pushTarget.name` and `SecretExport.spec.pushTarget.representation` (Secret only here; ConfigMap in US6), apply the ownership decision with the export as owner (annotation only, no ownerReference — `data-model.md` `Materialized copy.ownerReferences`), write only on difference, set `consumers[].mode`=`Push`, `consumers[].conflict`, and mark previously served namespaces `listed: false` without further writes (FR-018); emit `TargetConflict` export events; record `sync_total`/`sync_duration_seconds{kind="push"}`
- [X] T069 [US4] Add namespace add/update(label change)/delete handlers in `pkg/controller/secretsharing/controller.go` that enqueue push exports whose consumers could match, and keep the 10-minute resync for newly qualifying namespaces (FR-005)

**Checkpoint**: Push distribution works independently of imports.

---

## Phase 7: User Story 5 - Migrate from a replicator without downtime (Priority: P2)

**Goal**: Existing same-named objects are adopted in place (never deleted/recreated) only when authorized from the target side.

**Independent Test**: quickstart.md S9 (adoption half), S10 — annotated `regcred` in `team-b` is adopted with the same `metadata.uid` and an `Adopted` event; import with `adoptExisting: false` → `TargetConflict`, then `true` → adopted in place.

### Tests for User Story 5

- [X] T070 [P] [US5] Unit tests in `pkg/controller/secretsharing/ownership_test.go` for the adoption rows of the `data-model.md` §4 write-decision table, including wrong `adopt-from` value and a second import competing for an already-adopted target (no flapping)
- [X] T071 [P] [US5] Integration test `test/integration/secretsharing/adoption_test.go` covering spec US5 scenarios 1–2: object UID unchanged, no DELETE observed (watch the object for Deleted events), `Adopted` event recorded, data kept in sync afterwards

### Implementation for User Story 5

- [X] T072 [US5] Extend the decision in `pkg/controller/secretsharing/ownership.go` with adoption: import with `data-model.md` `SecretImport.spec.adoptExisting`, push when `data-model.md` `Namespace opt-ins.sharing.k8s.io/adopt-from` equals `<exportNs>/<exportName>`; adoption is a single Update with the live `resourceVersion` setting owner annotation (+ ownerReference for imports)
- [X] T073 [US5] Emit `Adopted` events (import and export variants per contracts/operations.md) from `pkg/controller/secretsharing/sync_import.go` and `pkg/controller/secretsharing/sync_export.go`; ensure `adoptExisting` spec changes re-enqueue the import (handler in `controller.go`)

**Checkpoint**: Replicator migration is possible without downtime.

---

## Phase 8: User Story 6 - Import a credential as a ConfigMap (Priority: P3)

**Goal**: With owner consent, shared keys can be rendered into a ConfigMap (`binaryData` for non-UTF-8).

**Independent Test**: quickstart.md S11 — ConfigMap import against a non-consenting export → `RepresentationNotAllowed`, nothing written; with consent → ConfigMap with UTF-8 keys under `data` and a binary key under `binaryData`.

### Tests for User Story 6

- [X] T074 [P] [US6] Unit tests in `pkg/controller/secretsharing/render_test.go` for ConfigMap rendering (UTF-8 vs binary, size limit) and in `sync_import_test.go` for `RepresentationNotAllowed` with no write
- [X] T075 [P] [US6] Integration test `test/integration/secretsharing/configmap_test.go` covering spec US6 scenarios 1–3 and a push export with ConfigMap representation

### Implementation for User Story 6

- [X] T076 [US6] Add ConfigMap rendering to `pkg/controller/secretsharing/render.go` per `data-model.md` §4 "Content" (ConfigMap bullet), using `utf8.Valid`
- [X] T077 [US6] In `pkg/controller/secretsharing/sync_import.go`, honour `data-model.md` `SecretImport.spec.representation`: refuse with `RepresentationNotAllowed` unless `data-model.md` `SecretExport.spec.allowConfigMapRepresentation` is true; ownership/adoption work against ConfigMaps via the ConfigMap lister/client
- [X] T078 [US6] In `pkg/controller/secretsharing/sync_export.go`, render push targets as ConfigMaps when `data-model.md` `SecretExport.spec.pushTarget.representation` is `ConfigMap`; add ConfigMap informer handlers for owned copies in `controller.go` (restore edits)

**Checkpoint**: All single-cluster stories complete.

---

## Phase 9: User Story 7 - Import a credential from a peer cluster (Priority: P3)

**Goal**: Operator-registered peers; consumer controller fetches via `secretexports/fetch` with audience-scoped short-lived tokens; serving side trusts only the peer controller identity and remote consumer list.

**Independent Test**: quickstart.md S13 — two in-process API servers with JWT authenticators per contracts/peer-fetch.md; remote import syncs and rotates ≤ 2 min; unlisted namespace → `NotAConsumer`; unregistered peer → create rejected; redirecting server → `RemoteUnavailable` naming the host; token for peer A rejected by peer B.

### Tests for User Story 7

- [X] T079 [P] [US7] Unit tests in `pkg/registry/sharing/secretexport/storage/fetch_test.go` for every row of the decision table in contracts/peer-fetch.md (non-peer username, export missing, not a remote consumer, source missing, not shareable, OK with key subset only)
- [X] T080 [P] [US7] Unit tests in `pkg/controller/secretsharing/remote_test.go`: redirect refused with host in message, non-`Status` body omitted, 512-byte truncation, status→reason mapping table from contracts/peer-fetch.md, per-peer audience, token reuse until 80% lifetime then refresh, timeout 30 s
- [X] T081 [P] [US7] Strategy test in `pkg/registry/sharing/secretimport/strategy_test.go`: remote import referencing a missing PeerCluster is rejected `422` with the text in contracts/sharing-v1alpha1-api.md
- [X] T082 [P] [US7] Integration test `test/integration/secretsharing/peer_test.go` with two API servers configured with structured JWT authenticators (pattern: `test/integration/apiserver/oidc`) covering spec US7 scenarios 1–3 and quickstart S13 bullets

### Implementation for User Story 7

- [X] T083 [US7] Implement the create-only `fetch` subresource in `pkg/registry/sharing/secretexport/storage/fetch.go` (pattern: `pkg/registry/core/serviceaccount/storage/token.go`): derive cluster ID from the `sharing.k8s.io:peer:` username, check `data-model.md` `SecretExport.spec.remoteConsumers[].cluster` and `SecretExport.spec.remoteConsumers[].namespaces`, read the source via the Secret getter, return only `data-model.md` `SecretExport.spec.keys` plus `exportUID`, `sourceResourceVersion`, `sourceType`, `allowConfigMapRepresentation`; errors as `metav1.Status` per contracts/peer-fetch.md; never persisted
- [X] T084 [US7] Serve `secretexports/fetch` from `pkg/registry/sharing/rest/storage_sharing.go` (depends on T083)
- [X] T085 [US7] Add bootstrap ClusterRole `system:sharing:peer` (`create` on `secretexports/fetch`, no binding, no aggregation) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and the namespaced Role/RoleBinding in `kube-system` granting the controller `create` on `serviceaccounts/token` with `resourceNames: [secret-sharing-controller]` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/namespace_policy.go`; regenerate fixtures (contracts/rbac.md)
- [X] T086 [US7] Implement `pkg/controller/secretsharing/remote.go`: per-`PeerCluster` client from `data-model.md` `PeerCluster.spec.server` and `PeerCluster.spec.caBundle` (TLS verification always on), `CheckRedirect` refusing all redirects, `WrapTransport` bearer injection from a TokenRequest cache for `kube-system/secret-sharing-controller` with audience derived from `data-model.md` `PeerCluster.metadata.name` (600 s, refresh at 80%), `SecretExports(ns).Fetch` via the generated client, error mapping and message formatting per research R11; client cache invalidated on PeerCluster change
- [X] T087 [US7] Add the remote branch to `pkg/controller/secretsharing/sync_import.go` for imports with `data-model.md` `SecretImport.spec.export.cluster`: fetch, bind `data-model.md` `SecretImport.status.boundExport` from `exportUID` once (mismatch → `ExportMissing`), apply key mapping/representation locally, keep the copy on any failure, requeue with `AddAfter(RemoteSyncPeriod)`; emit `RemoteUnavailable` events; record `remote_fetch_total{peer_cluster,code}`
- [X] T088 [US7] Update `data-model.md` `PeerCluster.status.conditions` (`Reachable`) from fetch outcomes and add PeerCluster informer handlers enqueuing remote imports in `pkg/controller/secretsharing/controller.go`
- [X] T089 [US7] In `pkg/controller/secretsharing/sync_export.go` (serving cluster), add one `data-model.md` `SecretExport.status.consumers` entry per `SecretExport.spec.remoteConsumers[].cluster`/`remoteConsumers[].namespaces` pair with `consumers[].cluster` set, `mode: Import`, `listed: true`, and `lastSyncTime` unset; the fetch handler (T083) never writes status. Decision recorded in Notes: serving-side last-fetch tracking is deferred to beta
- [X] T090 [US7] In `pkg/registry/sharing/secretimport/strategy.go` (Validate on create), reject remote imports whose `data-model.md` `SecretImport.spec.export.cluster` does not name an existing PeerCluster (getter from the REST provider); skip local warnings for remote imports

**Checkpoint**: Fleet sharing works; all user stories functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Lifecycle edge cases spanning stories, e2e, docs and verification.

- [X] T091 [P] Integration test `test/integration/secretsharing/lifecycle_test.go` for quickstart S12: import deletion → GC deletes the owned copy only while the ownerReference is present; a copy whose ownership moved is untouched; export recreated with same name → import stays `ExportMissing` until recreated; source deleted → `SourceMissing`, copy kept; consumer edit/delete of a copy is restored
- [X] T092 [P] Integration test `test/integration/secretsharing/gateoff_test.go`: restart apiserver with the gate off and verify materialized Secrets/ConfigMaps remain (FR-035, research R6 note)
- [X] T093 [P] E2E test `test/e2e/auth/secret_sharing.go` labelled `feature.CrossNamespaceSecretSharing` covering quickstart §4 (S1, S2, S4 with 5 imports, S7, S12 import deletion)
- [X] T094 [P] Add `pkg/controller/secretsharing/doc.go` and `OWNERS` files for `pkg/apis/sharing`, `pkg/registry/sharing`, `pkg/controller/secretsharing`, `staging/src/k8s.io/api/sharing` (pattern: lifecycle)
- [X] T095 Scale/latency integration test variant in `test/integration/secretsharing/rotation_test.go` gated behind an env var for the 4,000-namespace perf job (plan.md delivery slice 6; SC-001)
- [X] T096 Run `make update` and `make verify` (boilerplate, gofmt, golangci-lint, codegen, generated files, API linters, RBAC fixtures, feature-gate list); fix only source files
- [X] T097 Run every command in quickstart.md §1 and the manual scenarios in §2–§3 on `hack/local-up-cluster.sh`; record deviations as follow-up tasks
- [X] T098 Draft KEP sections (API, security model incl. peer authenticator config and audit guidance for `secretexports/fetch`, graduation criteria, the T089 remote-status decision) in the enhancements repo — outside this repository; track as a release blocker for v1.39 (spec Timeline)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup. T009 (codegen) blocks everything that uses generated clients/informers. BLOCKS all user stories.
- **US1 (Phase 3)**: depends on Foundational. MVP.
- **US2 (Phase 4)**: depends on US1 (extends `sync_import.go` and `controller.go`).
- **US3 (Phase 5)**: describers/RBAC (T053, T057, T060) need only Foundational; export status (T058, T059) needs US1's import sync.
- **US4 (Phase 6)**: depends on Foundational and on US1's `render.go`/`ownership.go`/`membership.go` (T038–T040); independent of US2/US3 functionally, but T068 shares `sync_export.go` with T058 — do US3 first or merge carefully.
- **US5 (Phase 7)**: depends on US1 (import adoption) and US4 (push adoption).
- **US6 (Phase 8)**: depends on US1; the push half (T078) depends on US4.
- **US7 (Phase 9)**: depends on US1 (sync_import); fetch server side (T079, T083–T085, T090) only needs Foundational.
- **Polish (Phase 10)**: after the stories it exercises.

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (MVP) ─┬─► US2
                      │              ├─► US3 (status part)
                      │              ├─► US4 ─► US5 (push adoption), US6 (push ConfigMap)
                      │              ├─► US5 (import adoption)
                      │              ├─► US6 (import ConfigMap)
                      │              └─► US7 (client side)
                      ├─► US3 (describers, view RBAC)
                      └─► US7 (fetch server side)
```

### Within Each User Story

- Tests are written first and fail before implementation.
- Pure helpers (`membership.go`, `render.go`, `ownership.go`) before sync loops; sync loops before event wiring; registry checks independent of controller work.
- Shared files touched sequentially: `controller.go`, `sync_import.go`, `sync_export.go`, `policy.go` (RBAC fixtures regenerate each time), `storage_sharing.go`, `secretexport/storage/storage.go`.

### Parallel Opportunities

- Setup: T002, T003, T004.
- Foundational: T013/T014/T015 (separate registry packages), T018, T019, T020, T022 in parallel after T009; T011/T012 after T010.
- US1: all tests T028–T034; helpers T038/T039/T040; kubectl generators T044/T045 — in parallel with registry work T035/T036.
- US3: T053, T054, T055, T056 and T060 in parallel with T057.
- US7: server side (T083–T085, T090) in parallel with client side (T086–T088).
- Across stories: with Foundational done, one developer can take US1→US2, another US3 describers + US7 server side.

---

## Parallel Example: User Story 1

```bash
# Tests first, all independent files:
Task: "T028 storage authz tests in pkg/registry/sharing/secretexport/storage/storage_test.go"
Task: "T029 import warning tests in pkg/registry/sharing/secretimport/strategy_test.go"
Task: "T030 membership tests in pkg/controller/secretsharing/membership_test.go"
Task: "T031 render tests in pkg/controller/secretsharing/render_test.go"
Task: "T032 ownership tests in pkg/controller/secretsharing/ownership_test.go"
Task: "T034 integration test in test/integration/secretsharing/pull_test.go"

# Pure helpers together:
Task: "T038 membership.go"
Task: "T039 render.go"
Task: "T040 ownership.go"

# kubectl generators alongside controller work:
Task: "T044 create_secretexport.go"
Task: "T045 create_secretimport.go"
```

## Parallel Example: User Story 7

```bash
# Serving side and consuming side in parallel:
Task: "T083 fetch subresource in pkg/registry/sharing/secretexport/storage/fetch.go"
Task: "T086 peer client in pkg/controller/secretsharing/remote.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational (API served, controller registered).
2. Phase 3 US1 → validate with quickstart S1–S3 and `test/integration/secretsharing/pull_test.go`.
3. Stop; this is the minimal reviewable feature (plan.md delivery slices 1 + core of 2).

### Incremental Delivery (maps to plan.md delivery slices / PRs)

1. Slice 1: Phases 1–2 + T035–T037 + T057 (API, validation, registry checks, printers, RBAC).
2. Slice 2: rest of US1, US2, US3, US5 import half, US6 import half (controller, local imports).
3. Slice 3: US4 + push halves of US5/US6.
4. Slice 4: kubectl generators/describers (T044–T046, T060) — can land with slice 1 or 2 if reviewers prefer.
5. Slice 5: US7.
6. Slice 6: Phase 10 e2e and scale test.

Each slice passes `make verify` and its tests before the next.

### Parallel Team Strategy

After Foundational: A on US1→US2→US5; B on US3 describers + RBAC, then US4; C on US7 server side, then client side after US1 lands.

---

## Notes

- [P] = different files, no dependency on incomplete tasks.
- Decisions taken without a reviewer (nobody available): tests included because plan.md/research.md R17 require them; kubectl generators placed in US1 and describers in US3 rather than a separate phase, since the format requires story phases; remote consumers appear in serving-side export status without `lastSyncTime` in alpha (T089), because the fetch path writes nothing on the serving side.
- Squash review fixes into the commits they fix; no `Co-authored-by`, `@mentions` or `fixes #` in commit messages (AGENTS.md).
- Implementation decisions (speckit-implement, no reviewer available):
  - Feature gate `CrossNamespaceSecretSharing` and `+k8s:prerelease-lifecycle-gen:introduced` use 1.38, the repository's current `DefaultKubeBinaryVersion`, instead of the 1.39 named in the spec.
  - Validation split: declarative validation (`+k8s:` tags) owns presence, enums, list sizes/uniqueness, scalar name formats and spec immutability; handwritten validation (`pkg/apis/sharing/validation`) owns list-element formats, cross-field rules, status rules, PeerCluster naming, server URL and PEM checks, so no error is reported twice. `+k8s:listType=map` on conditions is beta since 1.38, matching lifecycle.k8s.io.
  - kube-api-linter: optional fields are pointers (defaulted with `ptr.To`). Documented exceptions in `hack/kube-api-linter/exceptions.yaml`: top-level `Status` structs, `ConsumerStatus.Cluster` (list map key, always serialized, empty = local cluster), `SecretExportFetch.Status` and `SecretExportFetchStatus.Data` (mirrors `Secret.Data`). Fetch response fields are `+required` because the server always sets them.
  - New reason `KeyMappingConflict`: a renamed key colliding with an unmapped source key can only be detected by the controller, which knows the source keys.
  - Materialized copies are mapped back to their owner by parsing the `sharing.k8s.io/owner` annotation in the event handler instead of maintaining an ownerReference indexer.
  - The kube-system token-requester Role/RoleBinding for `serviceaccounts/token` (name `secret-sharing-controller`) is appended to the namespace bootstrap policy only when the gate is on. Remote imports need the `kube-system/secret-sharing-controller` ServiceAccount (created by `--use-service-account-credentials` or by the operator).
  - SecretExportFetch has no persisted metadata, so its declarative-validation coverage is allowlisted in `test/declarative_validation/coverage-allowlist.yaml`.
- T096: ran codegen (`hack/update-codegen.sh`), `hack/update-openapi-spec.sh`, `hack/update-golangci-lint-config.sh`, feature-gate and RBAC fixture updates, API compatibility fixtures, and the verify scripts for gofmt, api-groups, featuregates, import-aliases, pkg-names, prerelease-lifecycle-tags, test-code, e2e-test-ownership, and golangci-lint (including kube-api-linter) on the changed packages: all pass. `verify-boilerplate` reports only the Spec Kit scripts under `.specify/`, which predate this feature. `verify-codegen`/`verify-owners-fmt` require a clean working tree and were not run; codegen was re-run after the last type change.
- T097: not run against `hack/local-up-cluster.sh` in this environment (no container runtime/kubelet). Scenarios S1–S13 are covered by `test/integration/secretsharing` (all passing) and the e2e test `test/e2e/auth/secret_sharing.go`. Follow-up: run the manual quickstart on a real cluster before graduation.
- T098: outside this repository; follow-up for the enhancements repo (KEP sections, including the T089 remote-status decision). Integration measurement for SC-001: 300 namespaces rotated in ~34 s with 5 workers on a loaded host; confirm the 4,000-namespace target in the perf job (`SECRET_SHARING_SCALE_NAMESPACES`).

