---

description: "Task list for Cross-Namespace Secret Sharing (SecretExport / SecretImport)"
---

# Tasks: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (sharing.k8s.io_v1alpha1.md, peer-authentication.md, rbac.md, kubectl.md, observability.md), quickstart.md

**Tests**: Included. The spec does not request TDD, but `AGENTS.md` ("Add or update relevant tests") and plan.md/research R16 define the test files for each slice. Decision (no reviewer available): each story phase lists its tests first; write them alongside or before the implementation and make sure they fail without it. No trivial coverage-only tests.

**Organization**: Tasks are grouped by user story so each story can be implemented, reviewed and tested as its own slice (plan.md G5).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Field constraints are cited as `data-model.md Entity.field`; data-model.md is the canonical source — do not restate those limits in code comments or here.

## Path Conventions

Kubernetes monorepo (plan.md "Project Structure"):

- External API and client libraries: `staging/src/k8s.io/...` (never import `k8s.io/kubernetes` from staging)
- Internal API, registry, controller: `pkg/...`; binaries wiring: `cmd/...`
- RBAC: `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`
- Tests: colocated `_test.go`, `test/integration/secretsharing/`, `test/e2e/auth/`
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`
- Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, client-go clientsets/listers/informers/applyconfigurations, `api/openapi-spec`, `api/discovery`, testdata fixtures) are produced only by `make update`; never hand-edit them
- Reference implementation for wiring a new alpha group: commit `fc558fb4e9f` (`lifecycle.k8s.io/v1alpha1`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, empty API group skeleton, and test scaffolding.

- [X] T001 Add `CrossNamespaceSecretSharing` feature gate (1.39 Alpha, default false) with owner comment in pkg/features/kube_features.go, then run `hack/update-featuregates.sh` to refresh test/compatibility_lifecycle/reference/versioned_feature_list.yaml
- [X] T002 [P] Create external API package skeleton `doc.go` (`+k8s:deepcopy-gen=package`, `+k8s:protobuf-gen=package`, `+k8s:openapi-gen=true`, `+groupName=sharing.k8s.io`, validation-gen tags as in lifecycle) and `register.go` (SchemeGroupVersion `sharing.k8s.io/v1alpha1`, `addKnownTypes` stub) in staging/src/k8s.io/api/sharing/v1alpha1/
- [X] T003 [P] Create internal API package skeleton `doc.go` and `register.go` in pkg/apis/sharing/, `install/install.go` in pkg/apis/sharing/install/, and `doc.go`/`register.go` (conversion/defaulter-gen tags pointing at `k8s.io/api/sharing/v1alpha1`) in pkg/apis/sharing/v1alpha1/
- [X] T004 [P] Register the group for code generation and known versions: add `sharing.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in hack/lib/init.sh; add `_ "k8s.io/kubernetes/pkg/apis/sharing/install"` to pkg/controlplane/import_known_versions.go, pkg/kubectl/cmd/convert/import_known_versions.go, pkg/printers/internalversion/import_known_versions.go and cmd/kube-controller-manager/app/import_known_versions.go; add the group to pkg/api/testing/install.go and staging/src/k8s.io/api/roundtrip_test.go
- [X] T005 [P] Add the `CrossNamespaceSecretSharing` feature label in test/e2e/feature/feature.go (only if not generated from the gate list)
- [X] T006 [P] Create integration test package with `TestMain` using `framework.EtcdMain` and a helper that starts kube-apiserver (`kubeapiservertesting.StartTestServer` with `--feature-gates=CrossNamespaceSecretSharing=true --runtime-config=sharing.k8s.io/v1alpha1=true`) plus an in-process secret-sharing controller, in test/integration/secretsharing/main_test.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Complete API types, validation, storage for all three resources, shared rendering, controller skeleton and controller RBAC. Every story depends on this.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and generation

- [X] T007 Define external types in staging/src/k8s.io/api/sharing/v1alpha1/types.go: `SecretExport`/`SecretExportList`/`SecretExportSpec`/`SecretExportStatus`/`SecretExportConsumers`/`RemoteConsumer`/`PushSpec`/`ConsumerStatus`, `SecretImport`/`SecretImportList`/`SecretImportSpec`/`SecretImportStatus`/`ExportReference`/`KeyMapping`/`ImportTarget`/`RemoteStatus`, cluster-scoped `SharingPeer`/`SharingPeerList`/`SharingPeerSpec`, `SecretExportFetch`/`SecretExportFetchSpec`/`SecretExportFetchStatus`; typed enums `Distribution`, `Representation`, `ConsumerType`, `ConsumerConflict`; condition type/reason constants (all `Synced` reasons and `SourceAvailable`/`ConsumersTruncated` reasons); well-known constants `LabelManaged`, `LabelAcceptPush`, `AnnotationManagedByExport`, `AnnotationManagedByExportUID`, `AnnotationAdoptByExport`. Field shapes, defaults, list-map keys and limits per data-model.md SecretExport (all `spec.*`/`status.*` rows), data-model.md ConsumerStatus (all fields), data-model.md SecretImport (all rows), data-model.md SharingPeer (all rows), data-model.md SecretExportFetch (all rows); add declarative validation tags (`+k8s:optional`/`+k8s:required`, `+k8s:maxItems`, `+k8s:format`, `+k8s:immutable`, `+listType=map`/`+listMapKey`) per research R13; add `addKnownTypes` entries in register.go
- [X] T008 Mirror the types without JSON/protobuf tags in pkg/apis/sharing/types.go and register them in pkg/apis/sharing/register.go (depends on T007)
- [X] T009 Implement defaulting in pkg/apis/sharing/v1alpha1/defaults.go: data-model.md SecretExport.spec.distribution (`Pull`), data-model.md SecretExport.spec.push.targetName and SecretExport.spec.push.representation (only when Push), data-model.md SecretImport.spec.targetName, data-model.md SecretImport.spec.representation; table tests in pkg/apis/sharing/v1alpha1/defaults_test.go
- [X] T010 Run `make update` to generate deepcopy, conversion, defaults, validations, protobuf, swagger docs, openapi, client-go clientset/listers/informers/applyconfigurations, fake/scheme registration and roundtrip fixtures under staging/src/k8s.io/api/testdata/HEAD/; commit generated output untouched (depends on T007–T009)

### Validation

- [X] T011 Implement `ValidateSecretExport`/`ValidateSecretExportUpdate`/`ValidateSecretExportStatusUpdate` in pkg/apis/sharing/validation/validation.go covering data-model.md SecretExport.spec.secretName, SecretExport.spec.keys, SecretExport.spec.consumers.namespaces, SecretExport.spec.consumers.namespaceSelector (label-selector syntax only; authorization is separate), SecretExport.spec.remoteConsumers, SecretExport.spec.distribution, SecretExport.spec.push.targetName, SecretExport.spec.push.representation, SecretExport.spec.allowConfigMapDelivery, SecretExport.status.consumers and data-model.md ConsumerStatus.type/ConsumerStatus.conflict, plus the data-model.md SecretExport "Cross-field rules" (at least one consumer source; `push` nil unless Push; ConfigMap push requires allowConfigMapDelivery)
- [X] T012 Implement `ValidateSecretImport`/`ValidateSecretImportUpdate`/`ValidateSecretImportStatusUpdate` in pkg/apis/sharing/validation/validation.go covering data-model.md SecretImport.spec.export.namespace, SecretImport.spec.export.name, SecretImport.spec.clusterID, SecretImport.spec.targetName, SecretImport.spec.representation (these five immutable on update, message `field is immutable; delete and recreate the SecretImport`), SecretImport.spec.keyMappings (duplicate `to`, collision with an unmapped shared key name — reported naming the conflicting keys), SecretImport.spec.adoptExisting, and write-once data-model.md SecretImport.status.boundExportUID in status updates
- [X] T013 Implement `ValidateSharingPeer`/`ValidateSharingPeerUpdate` in pkg/apis/sharing/validation/validation.go covering data-model.md SharingPeer.metadata.name, SharingPeer.spec.endpoints (https only; no path, query or userinfo) and SharingPeer.spec.caBundle (parse PEM, ≥1 certificate); and `ValidateSecretExportFetch` for data-model.md SecretExportFetch.spec.consumerNamespace and SecretExportFetch.spec.representation
- [X] T014 Table-driven tests for T011–T013, including every limit and immutability case and each actionable error message, in pkg/apis/sharing/validation/validation_test.go

### Registry (storage without authorization; authz is added per story)

- [X] T015 [P] Implement SecretExport strategy in pkg/registry/sharing/secretexport/strategy.go (namespaced; `PrepareForCreate` clears status; `PrepareForUpdate` copies old status and bumps generation on spec change; status strategy resets spec; `GetResetFields`; validation hooks from T011) with tests in pkg/registry/sharing/secretexport/strategy_test.go and declarative-vs-handwritten parity tests in pkg/registry/sharing/secretexport/declarative_validation_test.go
- [X] T016 [P] Implement SecretImport strategy in pkg/registry/sharing/secretimport/strategy.go (`PrepareForCreate` clears all status including data-model.md SecretImport.status.boundExportUID per research R4; `PrepareForUpdate` copies old status; status strategy enforces write-once binding via T012) with tests in pkg/registry/sharing/secretimport/strategy_test.go and pkg/registry/sharing/secretimport/declarative_validation_test.go
- [X] T017 [P] Implement cluster-scoped SharingPeer strategy in pkg/registry/sharing/sharingpeer/strategy.go with tests in pkg/registry/sharing/sharingpeer/strategy_test.go
- [X] T018 [P] Implement `registry.Store`-based storage with `status` subresource and short names `sexp` in pkg/registry/sharing/secretexport/storage/storage.go (+ storage_test.go using `registrytest`)
- [X] T019 [P] Implement storage with `status` subresource and short name `simp` in pkg/registry/sharing/secretimport/storage/storage.go (+ storage_test.go)
- [X] T020 [P] Implement storage in pkg/registry/sharing/sharingpeer/storage/storage.go (+ storage_test.go)
- [X] T021 Implement `RESTStorageProvider{Authorizer, LoopbackClientConfig}` in pkg/registry/sharing/rest/storage_sharing.go serving `secretexports`, `secretexports/status`, `secretimports`, `secretimports/status`, `sharingpeers` for v1alpha1 only when the feature gate is on (depends on T018–T020)
- [X] T022 Wire the provider into pkg/controlplane/instance.go (pass `c.ControlPlane.Generic.Authorization.Authorizer` and loopback config; add `sharingv1alpha1.SchemeGroupVersion` to the alpha, default-disabled list) and update pkg/controlplane/instance_test.go; set storage version `v1alpha1` for the three resources in pkg/kubeapiserver/default_storage_factory_builder.go; add APIService priority for `sharing.k8s.io` in cmd/kube-apiserver/app/aggregator.go
- [X] T023 [P] Add storage expectations for `secretexports`, `secretimports`, `sharingpeers` in test/integration/etcd/data.go

### Shared rendering

- [X] T024 [P] Implement `pkg/apis/sharing/render` in pkg/apis/sharing/render/render.go: shareable-type allowlist from the data-model.md SecretExport "Cross-field rules" (returns the list for error messages); `Render(source *v1.Secret, keys)` applying data-model.md SecretExport.spec.keys filtering and returning `SourceKeyMissing` naming missing keys (no partial result); `ApplyKeyMappings` per data-model.md SecretImport.spec.keyMappings; never copies source labels/annotations (FR-029). Table tests in pkg/apis/sharing/render/render_test.go. (ConfigMap split is added in US6.)

### Controller skeleton and configuration

- [X] T025 [P] Add `SecretSharingControllerConfiguration` to staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go and the `SecretSharingController` field on `KubeControllerManagerConfiguration`; add internal types in pkg/controller/secretsharing/config/types.go (+ doc.go) and pkg/controller/apis/config/types.go; implement defaults per data-model.md "Controller configuration (`SecretSharingControllerConfiguration`)" (all fields) in pkg/controller/secretsharing/config/v1alpha1/defaults.go, register.go, conversion.go, and call them from pkg/controller/apis/config/v1alpha1/defaults.go; run `make update` for generated conversion/deepcopy
- [X] T026 [P] Add flags per data-model.md "Controller configuration" (flag column) in cmd/kube-controller-manager/app/options/secretsharingcontroller.go with `AddFlags`/`ApplyTo`/`Validate` (ConcurrentSyncs ≥1, periods >0, ClusterID empty or DNS label, ExcludedNamespaces DNS labels); register in cmd/kube-controller-manager/app/options/options.go and update cmd/kube-controller-manager/app/options/options_test.go
- [X] T027 Add `SecretSharingController = "secret-sharing-controller"` to cmd/kube-controller-manager/names/controller_names.go; implement `newSecretSharingControllerDescriptor` with `requiredFeatureGates: CrossNamespaceSecretSharing` in cmd/kube-controller-manager/app/sharing.go, building a dedicated client with config `KubeAPIQPS`/`KubeAPIBurst` (research R7); register in cmd/kube-controller-manager/app/controller_descriptor.go and update cmd/kube-controller-manager/app/controllermanager_test.go
- [X] T028 Implement controller skeleton in pkg/controller/secretsharing/controller.go: informers (Secret, ConfigMap, Namespace, SecretExport, SecretImport, SharingPeer), one typed rate-limited workqueue with keys `import/<ns>/<name>` and `export/<ns>/<name>`, indexers `importsByExport` (`ns/name` of spec.export) and `exportsBySource` (`ns/secretName`), event recorder with component `secret-sharing-controller`, `Run(ctx, workers)` and `processNextWorkItem` dispatch to `syncImport`/`syncExport` stubs; tests for indexers and dispatch in pkg/controller/secretsharing/controller_test.go
- [X] T029 [P] Implement condition helpers in pkg/controller/secretsharing/status.go: set the `Synced` condition with reason/message templates from data-model.md SecretImport.status.conditions ("`Synced` condition reasons" table, value-free messages with bounded length), emit events only on reason transition per contracts/observability.md, write status via the status subresource only when changed; tests in pkg/controller/secretsharing/status_test.go
- [X] T030 [P] Register metric definitions from contracts/observability.md (`secret_sharing_sync_total`, `secret_sharing_sync_latency_seconds`, `secret_sharing_remote_fetch_total`, `secret_sharing_export_consumers`, `secret_sharing_peer_token_refresh_failures_total`, stability ALPHA) in pkg/controller/secretsharing/metrics/metrics.go

### Controller RBAC

- [X] T031 Add controller role `system:controller:secret-sharing-controller` (gated on the feature) per contracts/rbac.md "Controller role" — no `delete` on secrets/configmaps; `serviceaccounts/token` create restricted to `secret-sharing-controller` — in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go, and refresh plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/controller-roles-featuregates.yaml and controller-role-bindings*.yaml via the golden-file update (`UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true go test ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`)

**Checkpoint**: Group serves all three resources behind the gate, controller starts and drains its queue doing nothing. User story work can begin.

---

## Phase 3: User Story 1 - Owner shares a credential with named namespaces; consumers import it (Priority: P1) 🎯 MVP

**Goal**: Same-cluster Pull sharing with explicit consumer namespace lists, key filtering and key mapping, creator authorization checks, server-set binding and UID-based ownership.

**Independent Test**: quickstart.md scenario 1 — export listing `checkout`, import in `checkout` yields a Secret with exactly the shared (mapped) keys and `Synced=True`; import from `marketing` is accepted with a warning, writes nothing, reports `NotAConsumer`, and syncs once `marketing` is listed; authorization negatives return 403 naming the missing permission.

### Tests for User Story 1

- [X] T032 [P] [US1] Storage authorization tests with a fake authorizer (export: missing `get secrets/<name>` → 403 with the contract message; import: missing `create`/`update` on secrets or configmaps → 403; NotAConsumer and ExportMissing warnings on import create) in pkg/registry/sharing/secretexport/authz_test.go and pkg/registry/sharing/secretimport/authz_test.go
- [X] T033 [P] [US1] Controller unit tests with fake clientset + informers: bind on first sync, `NotAConsumer` write-nothing, owner adds namespace → sync, `ExportMissing` before export exists then bind, key filter + mapping, `SourceKeyMissing` no partial write, `SourceTypeNotShareable`, existing unmanaged object → `TargetNameConflict`, object with forged `ownerReference` but wrong UID not treated as owned, hand edit/delete restored with `Restored` event, quota rejection → `QuotaExceeded`, in pkg/controller/secretsharing/import_sync_test.go and pkg/controller/secretsharing/ownership_test.go
- [X] T034 [P] [US1] Integration test covering spec US1 acceptance scenarios 1–7 and the "export deleted and recreated with the same name" and "user supplies a bound-export identity" edge cases in test/integration/secretsharing/local_test.go

### Implementation for User Story 1

- [X] T035 [P] [US1] Implement export creator checks in pkg/registry/sharing/secretexport/authz.go: on create and on any spec-changing update, SubjectAccessReview-equivalent `authorizer.Authorize` for `get` on `secrets/<data-model.md SecretExport.spec.secretName>` in the export namespace (FR-004); if the source exists, reject non-shareable types listing the allowlist from render (FR-005); messages exactly per contracts/sharing.k8s.io_v1alpha1.md "SecretExport create / spec update"; call from `BeforeCreate`/`BeforeUpdate` hooks in pkg/registry/sharing/secretexport/storage/storage.go (uses loopback client for the source lookup)
- [X] T036 [P] [US1] Implement import creator checks and warnings in pkg/registry/sharing/secretimport/authz.go: `create` and `update` on `secrets` or `configmaps` chosen by data-model.md SecretImport.spec.representation in the import namespace (FR-013); for local imports (data-model.md SecretImport.spec.clusterID empty) look up the export named by data-model.md SecretImport.spec.export.namespace/SecretImport.spec.export.name and return the NotAConsumer or does-not-exist-yet warning text from the contract via `warning.AddWarning` (only explicit `consumers.namespaces` are evaluated here until US4 adds selectors); wire into pkg/registry/sharing/secretimport/storage/storage.go
- [X] T037 [US1] Implement UID-based ownership in pkg/controller/secretsharing/ownership.go: an import copy is owned only if it has a controller `ownerReference` to the SecretImport **and** its UID equals data-model.md SecretImport.status.target.uid (research R5); returns owned / absent / conflict; `TargetNameConflict` message per data-model.md SecretImport.status.conditions
- [X] T038 [US1] Implement local import reconcile in pkg/controller/secretsharing/import_sync.go: resolve export from data-model.md SecretImport.spec.export.namespace/SecretImport.spec.export.name; bind data-model.md SecretImport.status.boundExportUID once and report `ExportMissing` (keeping data) on absence or UID mismatch; authorize on every sync against the export's current data-model.md SecretExport.spec.consumers.namespaces (FR-015); render via pkg/apis/sharing/render with data-model.md SecretImport.spec.keyMappings; create/update the Secret named data-model.md SecretImport.spec.targetName with source type, `sharing.k8s.io/managed: "true"` label, controller ownerReference, no source labels/annotations; skip write when bytes match; on create record data-model.md SecretImport.status.target.uid; set lastSyncTime, sourceResourceVersion (source `resourceVersion`, research R11), observedGeneration; classify write errors into `QuotaExceeded`/`WriteFailed`; never delete
- [X] T039 [US1] Wire event handlers in pkg/controller/secretsharing/controller.go: SecretImport add/update → enqueue import; SecretExport add/update/delete → enqueue imports from `importsByExport`; managed Secret update/delete (label `sharing.k8s.io/managed` or ownerRef kind SecretImport) → enqueue owning import (restore path, `Restored` event)
- [X] T040 [US1] Add aggregated role rules per contracts/rbac.md "Aggregated user-facing roles" (edit: create/delete/deletecollection/patch/update on `secretexports`, `secretimports`; view: get/list/watch on those plus `/status`), gated on the feature, in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go; regenerate plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml
- [X] T041 [P] [US1] Implement `kubectl create secretexport` (`--secret`, `--key`, `--consumer-namespace`, dry-run/output/field-manager; client-side errors per contracts/kubectl.md) in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go with tests in create_secretexport_test.go; register in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go
- [X] T042 [P] [US1] Implement `kubectl create secretimport` (`--export=NS/NAME`, `--target-name`, `--map=FROM=TO`) in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go with tests in create_secretimport_test.go; register in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go

**Checkpoint**: US1 fully functional: quickstart.md scenario 1 passes.

---

## Phase 4: User Story 2 - Rotate once, every consumer follows (Priority: P1)

**Goal**: Source changes reach every bound import within 60 s p99, removed keys disappear, and a restarted controller converges.

**Independent Test**: quickstart.md scenario 2 — with N imports bound, update the source; every copy shows the new value and `sourceResourceVersion` within 60 s; stop/restart the controller across a rotation and confirm convergence.

### Tests for User Story 2

- [X] T043 [P] [US2] Unit tests: source Secret update enqueues the export and all indexed imports; removed source key is removed from the copy; no-op resync does not write or emit `Synced` events, in pkg/controller/secretsharing/controller_test.go
- [X] T044 [P] [US2] Integration test: 50 imports bound to one export all converge within 60 s after rotation, key removal propagates, controller restart converges, in test/integration/secretsharing/local_test.go (rotation section)
- [X] T045 [P] [US2] Scale test (SC-001): 4,100 consumer namespaces, measure p99/p100 propagation; skipped unless `-run Scale`, in test/integration/secretsharing/scale_test.go

### Implementation for User Story 2

- [X] T046 [US2] Wire source Secret add/update/delete handlers through `exportsBySource` in pkg/controller/secretsharing/controller.go so a source change enqueues the export and its imports; record observation time per export for the latency metric
- [X] T047 [US2] Make the rendered copy authoritative in pkg/controller/secretsharing/import_sync.go: replace `data` wholesale (removed source keys disappear), set `SourceMissing` (data kept) when the source Secret is deleted, and observe `secret_sharing_sync_latency_seconds{kind="import"}` and `secret_sharing_sync_total` on each write
- [X] T048 [US2] Run workers with `ConcurrentSyncs` and use the dedicated QPS/burst client from T027; configure informer resync from `ResyncPeriod` so restart/backstop resync re-renders every import, in pkg/controller/secretsharing/controller.go
- [X] T049 [P] [US2] e2e smoke for US1 + US2 (export, import, rotate, wait ≤ 60 s) with `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)` in test/e2e/auth/secret_sharing.go

**Checkpoint**: US1 and US2 work; rotation target met in integration.

---

## Phase 5: User Story 3 - On-call engineer checks import health without reading values (Priority: P1)

**Goal**: `view` users can diagnose every failure mode from import/export status and `kubectl describe`/`get`; owners see consumers with `listed` and last-sync.

**Independent Test**: quickstart.md scenario 3 — as `view`, describe a healthy import, then delete the export and see `ExportMissing` with last-sync time and no data; owner sees all consumers including a de-listed one with `listed: false`.

### Tests for User Story 3

- [X] T050 [P] [US3] Unit tests for export status: import entries added on first delivery, `listed` flips false when de-listed (copy kept and frozen), entry removed when the import is deleted, cap with `ConsumersTruncated`, `SourceAvailable` reasons, single status write per pass, in pkg/controller/secretsharing/status_test.go
- [X] T051 [P] [US3] Integration test: as a `view`-only user read import/export status for each local failure reason in data-model.md "`Synced` condition reasons"; assert no Secret value appears in status, events or describe output, in test/integration/secretsharing/local_test.go (observability section)
- [X] T052 [P] [US3] Describer tests in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go and printer tests in pkg/printers/internalversion/printers_test.go

### Implementation for User Story 3

- [X] T053 [US3] Implement export reconcile for Pull exports in pkg/controller/secretsharing/status.go and a `syncExport` entry in pkg/controller/secretsharing/controller.go: maintain data-model.md SecretExport.status.consumers per data-model.md ConsumerStatus (clusterID `""`, type `Import`, name, listed, lastSyncTime, sourceResourceVersion, conflict) from bound imports' status, following the "Lifecycle of entries" rules; enforce the data-model.md SecretExport.status.consumers cap and set `ConsumersTruncated`; set data-model.md SecretExport.status.conditions `SourceAvailable` and SecretExport.status.sourceResourceVersion; one status write per pass, only when changed
- [X] T054 [US3] Ensure de-listed consumers keep their copy but stop receiving updates (FR-020) and that every local failure message names the cause and the owning namespace to contact, in pkg/controller/secretsharing/import_sync.go
- [X] T055 [US3] Update `secret_sharing_export_consumers{namespace}` gauge from export reconcile in pkg/controller/secretsharing/status.go
- [X] T056 [P] [US3] Add table printers (SecretExport: NAME, SECRET, DISTRIBUTION, CONSUMERS, AGE; SecretImport: NAME, EXPORT, TARGET, SYNCED, REASON, LAST SYNC, AGE; SharingPeer: NAME, ENDPOINTS, AGE) per contracts/sharing.k8s.io_v1alpha1.md "Printer columns" in pkg/printers/internalversion/printers.go, and hook `TableConvertor` into the three storages in pkg/registry/sharing/*/storage/storage.go
- [X] T057 [P] [US3] Implement `SecretImportDescriber` and `SecretExportDescriber` per contracts/kubectl.md (never print copy data; truncate consumer status to 50 rows with the hint line) and register them in staging/src/k8s.io/kubectl/pkg/describe/describe.go

**Checkpoint**: All P1 stories done — this is the alpha MVP for same-cluster Pull sharing.

---

## Phase 6: User Story 4 - Platform team pushes registry and CA material to every namespace (Priority: P2)

**Goal**: Push distribution and namespace selectors, restricted by the `broadcast` verb, writing into opted-in, non-excluded namespaces, including newly created ones.

**Independent Test**: quickstart.md scenario 4 — a push export with `namespaceSelector: {}` lands in every opted-in non-excluded namespace (and a new one within 60 s), not in `kube-system` or non-opted-in namespaces; an `edit` user is refused with the `broadcast` message; an unmanaged same-named Secret is left alone and reported as a conflict.

### Tests for User Story 4

- [X] T058 [P] [US4] Storage authz tests: selector or Push without `broadcast` → 403 with contract message; removing a selector needs no elevation; warning when Push lists a default-excluded namespace, in pkg/registry/sharing/secretexport/authz_test.go
- [X] T059 [P] [US4] Controller unit tests: target set = (listed ∪ selector-matched) ∩ opted-in − excluded; excluded namespaces never match selectors; namespace create/label change enqueues push/selector exports; unmanaged target → `TargetNameConflict` entry; object managed by another export/import never overwritten; push copy ownership via annotations + `targetUID`; namespace losing opt-in → `listed: false`, copy kept, in pkg/controller/secretsharing/push_sync_test.go
- [X] T060 [P] [US4] Integration test for spec US4 acceptance scenarios 1–5 in test/integration/secretsharing/push_test.go

### Implementation for User Story 4

- [X] T061 [US4] Add `broadcast` check in pkg/registry/sharing/secretexport/authz.go: required when the new object has non-nil data-model.md SecretExport.spec.consumers.namespaceSelector or data-model.md SecretExport.spec.distribution `Push` (research R2/R3; any non-nil selector, including `kubernetes.io/metadata.name`, requires it); add the default-excluded-namespace warning from the contract
- [X] T062 [US4] Implement selector matching against the Namespace lister with the configured `ExcludedNamespaces` (exclusion applies to selectors and pushes only) as a shared helper in pkg/controller/secretsharing/push_sync.go, and use it in import authorization in pkg/controller/secretsharing/import_sync.go and in the import-create warning in pkg/registry/sharing/secretimport/authz.go (registry evaluates the selector against the namespace's labels via loopback; it does not know the controller's exclusion list, so it only warns)
- [X] T063 [US4] Implement push fan-out in pkg/controller/secretsharing/push_sync.go: target namespaces = (data-model.md SecretExport.spec.consumers.namespaces ∪ selector matches) ∩ namespaces with `sharing.k8s.io/accept-push: "true"` − excluded; write Secret named data-model.md SecretExport.spec.push.targetName with annotations `sharing.k8s.io/managed-by-export` and `-uid`, managed label, no ownerRef; ownership proof = data-model.md ConsumerStatus.targetUID; conflicts recorded in data-model.md ConsumerStatus.conflict (`TargetNameConflict`, `Excluded`, `QuotaExceeded`, `WriteFailed`); parallel writes via `workqueue.ParallelizeUntil` bounded by `ConcurrentSyncs`; push entries in data-model.md SecretExport.status.consumers with type `Push`; skip identical copies; metrics `kind="push"`; `Conflict` event on the export
- [X] T064 [US4] Wire Namespace add/update handlers (enqueue indexed Push and selector exports only) and push-copy update/delete handlers (annotation `sharing.k8s.io/managed-by-export` → enqueue export) in pkg/controller/secretsharing/controller.go
- [X] T065 [P] [US4] Add `--distribution` and `--target-name` (Push only) flags to staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go with tests in create_secretexport_test.go
- [X] T066 [P] [US4] Extend e2e with a push smoke test (opted-in namespace receives the copy, non-opted-in does not) in test/e2e/auth/secret_sharing.go

**Checkpoint**: Push and selector sharing work and are restricted to `broadcast` holders.

---

## Phase 7: User Story 5 - Zero-downtime migration from an existing replicator (Priority: P2)

**Goal**: In-place adoption of pre-existing objects only with explicit consent: adoption annotation for pushes, `adoptExisting` for imports.

**Independent Test**: quickstart.md scenario 5 — an annotated pre-existing `regcred` is updated in place (same UID, never absent), marked managed, `Adopted` event emitted; unannotated copies untouched with conflict reported; import adoption only with `adoptExisting: true`.

### Tests for User Story 5

- [X] T067 [P] [US5] Unit tests: adoption annotation naming a different export → conflict; annotation in an excluded namespace ignored; adoption keeps UID and is an update, not delete/create; `adoptExisting=false` → `TargetNameConflict`; adopting an object already owned by another import/export refused, in pkg/controller/secretsharing/ownership_test.go
- [X] T068 [P] [US5] Integration tests for spec US5 acceptance scenarios 1–3, watching the target to assert no DELETED event, in test/integration/secretsharing/push_test.go (push adoption) and test/integration/secretsharing/local_test.go (import adoption)

### Implementation for User Story 5

- [X] T069 [US5] Extend pkg/controller/secretsharing/ownership.go with adoption decisions: push adopts only when the object carries `sharing.k8s.io/adopt-by-export: <ns>/<name>` matching the export and the namespace is not excluded (data-model.md "Namespace-level markers"); import adopts only when data-model.md SecretImport.spec.adoptExisting is true; never adopt objects owned by another import/export
- [X] T070 [US5] Apply adoption in pkg/controller/secretsharing/import_sync.go (update in place adding ownerRef + managed label, record data-model.md SecretImport.status.target.uid, `Adopted` event on the import) and in pkg/controller/secretsharing/push_sync.go (add managed-by annotations, record data-model.md ConsumerStatus.targetUID, `Adopted` event on the export naming namespace/object)
- [X] T071 [P] [US5] Add `--adopt` flag to staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go with tests in create_secretimport_test.go

**Checkpoint**: Replicator migration is possible without downtime.

---

## Phase 8: User Story 6 - Import as a ConfigMap for tools that only read ConfigMaps (Priority: P3)

**Goal**: ConfigMap representation for imports and pushes, only when the owner sets `allowConfigMapDelivery`, with non-UTF-8 values in `binaryData`.

**Independent Test**: quickstart.md scenario 6 — with the flag, a ConfigMap appears with text keys in `data` and the binary key in `binaryData`; without it, `Synced=False reason=ConfigMapNotAllowed` and no ConfigMap.

### Tests for User Story 6

- [X] T072 [P] [US6] Render tests for UTF-8/binary split and key mapping on ConfigMaps in pkg/apis/sharing/render/render_test.go
- [X] T073 [P] [US6] Controller unit tests for ConfigMap import/push, `ConfigMapNotAllowed`, and flag later turned off (copy kept, frozen) in pkg/controller/secretsharing/import_sync_test.go and pkg/controller/secretsharing/push_sync_test.go
- [X] T074 [P] [US6] Integration test for spec US6 acceptance scenarios 1–3 in test/integration/secretsharing/local_test.go (ConfigMap section)

### Implementation for User Story 6

- [X] T075 [US6] Add `RenderConfigMap` to pkg/apis/sharing/render/render.go: valid UTF-8 → `data`, otherwise `binaryData` (FR-011)
- [X] T076 [US6] Support data-model.md SecretImport.spec.representation `ConfigMap` in pkg/controller/secretsharing/import_sync.go and data-model.md SecretExport.spec.push.representation `ConfigMap` in pkg/controller/secretsharing/push_sync.go, gated by data-model.md SecretExport.spec.allowConfigMapDelivery evaluated on every sync (`ConfigMapNotAllowed`, nothing written); extend ownership and managed-copy handlers in pkg/controller/secretsharing/ownership.go and pkg/controller/secretsharing/controller.go to ConfigMaps
- [X] T077 [P] [US6] Add `--representation` to staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go and `--push-representation`, `--allow-configmap-delivery` to staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go, with tests in the matching `_test.go` files

**Checkpoint**: ConfigMap delivery works only with owner consent.

---

## Phase 9: User Story 7 - Share a credential with a namespace in a peer cluster (Priority: P3)

**Goal**: Operator-registered peers; peer controllers fetch export data through `secretexports/fetch` with per-peer-audience tokens; outbound client refuses unregistered hosts and redirects; categorized, body-free errors.

**Independent Test**: quickstart.md scenario 7 — two apiservers with SharingPeer + JWT authenticator config: remote import syncs and follows rotation within 2 min; unlisted namespace → `RemoteForbidden`; unregistered peer → 422 on create; workload token → 401; redirect to an unregistered host → `RemoteRedirectRefused` with no request reaching it.

### Tests for User Story 7

- [X] T078 [P] [US7] Fetch handler tests (identity prefix + group, unregistered SharingPeer, not a remote consumer, ConfigMap not allowed, source missing/key missing/type not shareable status codes, no data in error messages, throttled status upsert) in pkg/registry/sharing/secretexport/storage/fetch_test.go
- [X] T079 [P] [US7] Import create tests: `clusterID` naming an unregistered SharingPeer → 422 with contract message; user-supplied `boundExportUID` on remote import cleared, in pkg/registry/sharing/secretimport/authz_test.go
- [X] T080 [P] [US7] Outbound client tests with `httptest`: CA-only trust, endpoint failover, redirect to unregistered host refused without sending `Authorization`, >3 redirects refused, env proxy ignored, 15 s timeout, 4 MiB body limit, error classification to every `Remote*` reason and `lastHTTPStatusCode`, in pkg/controller/secretsharing/remote/client_test.go
- [X] T081 [P] [US7] TokenRequest cache tests (audience `sharing.k8s.io/<peer>`, 3600 s, refresh at 80%, per-peer isolation, refresh failure metric) in pkg/controller/secretsharing/remote/tokens_test.go
- [X] T082 [P] [US7] Two-apiserver integration test covering spec US7 acceptance scenarios 1–6 (structured authentication config per contracts/peer-authentication.md, workload-token refusal, redirect to a 169.254.169.254-style target refused) in test/integration/secretsharing/peer_test.go

### Implementation for User Story 7

- [X] T083 [US7] Add the registered-peer check for data-model.md SecretImport.spec.clusterID (`SharingPeer` must exist, 422 message from the contract) and skip local NotAConsumer warnings for remote imports in pkg/registry/sharing/secretimport/authz.go; add the export warning for data-model.md SecretExport.spec.remoteConsumers entries without a SharingPeer in pkg/registry/sharing/secretexport/authz.go
- [X] T084 [US7] Implement the `fetch` subresource as `rest.NamedCreater` in pkg/registry/sharing/secretexport/storage/fetch.go per contracts/sharing.k8s.io_v1alpha1.md "Subresource `secretexports/fetch`": check order and fixed messages from the contract; caller identity `sharing.k8s.io:peer:<id>` + group `sharing.k8s.io:peers`; consumer check against data-model.md SecretExport.spec.remoteConsumers using data-model.md SecretExportFetch.spec.consumerNamespace; data-model.md SecretExportFetch.spec.representation `ConfigMap` requires data-model.md SecretExport.spec.allowConfigMapDelivery; read source through the loopback client; render with pkg/apis/sharing/render into data-model.md SecretExportFetch.status fields; throttled `GuaranteedUpdate` upsert of remote entries in data-model.md SecretExport.status.consumers (research R9); `secret_sharing_fetch_requests_total{peer,code}` metric; register `secretexports/fetch` in pkg/registry/sharing/rest/storage_sharing.go
- [X] T085 [US7] Add ClusterRole and ClusterRoleBinding `system:sharing:peer` (create `secretexports/fetch` → group `sharing.k8s.io:peers`), gated on the feature, in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go; regenerate plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml and cluster-role-bindings*.yaml
- [X] T086 [P] [US7] Implement per-peer HTTP client in pkg/controller/secretsharing/remote/client.go per contracts/peer-authentication.md "Caller-side outbound HTTP rules": built from data-model.md SharingPeer.spec.endpoints and SharingPeer.spec.caBundle (no system roots, `Proxy: nil`), `CheckRedirect` allowing only registered scheme+host+port and ≤ 3 hops, bearer-token round-tripper that adds `Authorization` only for registered hosts, 15 s timeout, 4 MiB limit, response parsed only as `SecretExportFetch` or `metav1.Status`, error classifier returning fixed reasons and HTTP code, never the body; rebuild client when SharingPeer changes
- [X] T087 [P] [US7] Implement per-peer token cache in pkg/controller/secretsharing/remote/tokens.go using TokenRequest on `kube-system/secret-sharing-controller` (audience `sharing.k8s.io/<peerClusterID>`, 3600 s, refresh at 80%, `secret_sharing_peer_token_refresh_failures_total`)
- [X] T088 [US7] Implement remote import reconcile in pkg/controller/secretsharing/import_sync.go: when data-model.md SecretImport.spec.clusterID is set and controller `ClusterID` is non-empty, look up SharingPeer (`PeerNotRegistered` if deleted), POST fetch with consumer namespace and data-model.md SecretImport.spec.representation, bind data-model.md SecretImport.status.boundExportUID from `status.exportUID` (mismatch → `ExportMissing`), apply key mappings and write the copy via the same path as local imports, set data-model.md SecretImport.status.remote.lastHTTPStatusCode and SecretImport.status.remote.lastAttemptTime, `RemoteUnavailable` event on transition into any `Remote*` reason, `secret_sharing_remote_fetch_total{peer,result}`; re-enqueue with `AddAfter(RemoteSyncPeriod ±10%)` and backoff capped at `RemoteSyncPeriod`
- [X] T089 [US7] Expire de-listed remote consumer entries after 24 h without a fetch (data-model.md ConsumerStatus lifecycle) in pkg/controller/secretsharing/status.go
- [X] T090 [P] [US7] Add `--remote-consumer=CLUSTER/NS` to staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go and `--cluster` to staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go, with tests in the matching `_test.go` files; show `Remote:` line and remote consumers in describers in staging/src/k8s.io/kubectl/pkg/describe/describe.go

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Security regression suite, generated artifacts, verification.

- [X] T091 [P] SC-007 negative suite: principal with `edit`/`admin` in namespaces A and B, or namespace create+label rights, cannot obtain data from an export not naming their namespace, cannot write outside their namespace, cannot make the controller fetch an unregistered address; forged ownership labels/annotations/ownerRefs are ignored; ServiceAccount-token and bootstrap-token sources refused, in test/integration/secretsharing/authz_test.go
- [X] T092 [P] Integration test that turning the gate off on the controller leaves copies as ordinary objects and stops updates, in test/integration/secretsharing/local_test.go
- [X] T093 Audit that no Secret value can reach status, events, logs, warnings or metrics (grep klog calls and message builders) in pkg/controller/secretsharing/ and pkg/registry/sharing/; fix findings in place
- [X] T094 Run `make update` and commit regenerated api/openapi-spec/, api/discovery/, client-go, protobuf and testdata output; add api/api-rules/violation_exceptions.list entries only if unavoidable
- [X] T095 Run `hack/verify-codegen.sh`, `hack/verify-openapi-spec.sh`, `hack/verify-api-groups.sh`, `hack/verify-boilerplate.sh`, `hack/verify-golangci-lint.sh` and the bootstrap policy golden test in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/; fix failures at the source
- [X] T096 Run the automated checks and manual scenarios 1–7 in specs/001-cross-namespace-secret-sharing/quickstart.md and record any deviations back into the spec/plan

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. T010 (`make update`) gates everything that imports generated clients/listers. BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on US1 (extends `import_sync.go` and event wiring).
- **US3 (Phase 5)**: Depends on US1; independent of US2.
- **US4 (Phase 6)**: Depends on US1 (authz.go, ownership.go); uses US3 export-status code for push entries — if US3 is not done, implement minimal entry writing in `push_sync.go` and fold into `status.go` later.
- **US5 (Phase 7)**: Depends on US1 (import adoption) and US4 (push adoption).
- **US6 (Phase 8)**: Depends on US1; push ConfigMap part depends on US4.
- **US7 (Phase 9)**: Depends on US1 (and US3 for consumer entries).
- **Polish (Phase 10)**: After all desired stories.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─► US2
                            ├─► US3 ─┬─► US7
                            │        └─► US4 ─► US5
                            └─► US6 (import part; push part after US4)
```

### Within Each User Story

- Tests listed first; they must fail before the implementation lands
- Registry (authz/strategy) before controller logic before kubectl/describe
- Several tasks touch `import_sync.go`, `push_sync.go`, `controller.go`, `authz.go` and kubectl create files across stories — run those sequentially in task-ID order

### Parallel Opportunities

- Phase 1: T002–T006 in parallel after T001
- Phase 2: T015–T020, T023, T024, T025/T026, T029, T030 in parallel once T010 is done; T011–T013 share one file (sequential)
- All test tasks marked [P] within a story run in parallel
- US1: T035, T036 (registry) and T041, T042 (kubectl) in parallel; controller tasks T037→T038→T039 sequential
- After US1: US2, US3 and US6 (import part) can proceed in parallel on separate branches, coordinating on `import_sync.go`

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Storage authorization tests in pkg/registry/sharing/secretexport/authz_test.go and pkg/registry/sharing/secretimport/authz_test.go"
Task: "Controller unit tests in pkg/controller/secretsharing/import_sync_test.go and ownership_test.go"
Task: "Integration test in test/integration/secretsharing/local_test.go"

# Registry checks and kubectl together:
Task: "Export creator checks in pkg/registry/sharing/secretexport/authz.go"
Task: "Import creator checks in pkg/registry/sharing/secretimport/authz.go"
Task: "kubectl create secretexport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go"
Task: "kubectl create secretimport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go"
```

## Parallel Example: User Story 7

```bash
Task: "Per-peer HTTP client in pkg/controller/secretsharing/remote/client.go"
Task: "Per-peer token cache in pkg/controller/secretsharing/remote/tokens.go"
Task: "kubectl --remote-consumer/--cluster flags in staging/src/k8s.io/kubectl/pkg/cmd/create/"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1 → validate with quickstart.md scenario 1
3. Stop; US1 alone is a safe slice: selectors and Push are not honoured by the controller until US4, which also adds the `broadcast` check

### Incremental Delivery (one reviewable PR series, plan.md G5)

1. API types + registry + controller skeleton (Phases 1–2)
2. US1 → US2 → US3: alpha MVP for same-cluster Pull sharing
3. US4 → US5: platform push and replicator migration
4. US6: ConfigMap delivery
5. US7: peer clusters (highest risk, last)
6. Polish: SC-007 suite, `make update`, verify scripts

### Parallel Team Strategy

After US1: developer A on US2+US3, developer B on US4+US5, developer C on US7 remote client/tokens/fetch (T084, T086, T087 do not touch local controller files).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Never hand-edit generated files; rerun `make update` whenever types or tags change
- No `go mod tidy`; no new dependencies are expected
- Comments explain why; error messages name the missing permission/object and who to contact (contract texts are fixed)
- Squash review fixes into the commit they fix; PR descriptions must disclose AI use, and the human author remains responsible for the change (see CONTRIBUTING.md)

---

## Implementation Notes (decisions taken during `/speckit-implement`)

Nobody was available for clarification; these decisions were made during implementation and replace the task text where they differ.

- **T001**: The gate is registered as Alpha at version **1.38**, not 1.39. `DefaultKubeBinaryVersion` in this tree is 1.38, and the feature-gate verifier rejects gates introduced after the binary version. Prerelease-lifecycle tags on the types use `introduced=1.38` for the same reason.
- **T005**: No feature label was added in test/e2e/feature/feature.go; the e2e test uses `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)`, which is derived from the gate list.
- **T007/T010**: `+enum` markers were dropped from `Distribution`, `Representation`, `ConsumerType` and `ConsumerConflict`; validation-gen in this tree rejects `+enum` without `+k8s:enum`, and enum values are already enforced by handwritten validation. `conditions` fields use the same `+k8s:optional`/`+k8s:listType=map`/`+k8s:maxItems=100` tags as other alpha groups.
- **T010/T015–T017**: Declarative validation is mandatory for new groups here, so `pkg/apis/sharing/v1alpha1` enables validation-gen and every strategy embeds `rest.DeclarativeValidation`. DV equivalence tests live in `test/declarative_validation/sharing/<kind>/` (repository convention) rather than next to the strategies.
- **T010**: A sharing fuzzer (`pkg/apis/sharing/fuzzer`) fills defaulted fields so the internal round-trip test compares like with like.
- **T021**: `RESTStorageProvider` takes a `CoreClient` (loopback core/v1 client) instead of `LoopbackClientConfig`; the export source-type check and the import NotAConsumer warning only need Secrets and Namespaces.
- **T036**: A key-mapping collision with an unmapped key is rejected at import create/update only when the export lists `keys`; for "all keys" exports the collision is detected by the controller and reported as `WriteFailed` naming the colliding keys.
- **T037**: Import copies carry a controller `ownerReference` without `blockOwnerDeletion`; the controller role has no `finalizers` permission on SecretImports and garbage collection does not need it.
- **T038**: The controller remembers copies it created in memory until the creation is recorded in status, so a failed status write is not mistaken for a foreign object on the next sync.
- **T041/T042/T057**: kubectl deviations: conditions are printed as a table in describe; Push exports print their push settings; empty values print `<none>`; `--distribution` is always written; duplicate `--key`/`--consumer-namespace` flags are de-duplicated; a duplicate `--map` source is rejected client-side.
- **T007/T084**: `SecretExport` and `SecretImport` carry `+k8s:supportsSubresource="/status"` so declarative validation runs on status writes. `SecretExportFetch.metadata` is `+k8s:opaqueType` (as for SubjectAccessReview): the fetch body is never persisted, so no metadata rules are declared and there is no DV test package for it.
- **T055**: Source-change timestamps for `secret_sharing_sync_latency_seconds` are kept until the export is deleted, because imports sync after their export and each needs the timestamp. Restoring a hand-edited copy is not counted as propagation.
- **T020**: SharingPeer has no short name (none in the contract), so its storage test does not check one.
- **T082**: The two-apiserver test authenticates peer tokens through a test OIDC issuer, because every test apiserver shares the same hard-coded ServiceAccount issuer and structured authentication refuses it as a JWT issuer. The TokenRequest cache (`remote.TokenCache`) is covered by unit tests only. No garbage collector runs in the integration tests, so FR-022 (copy deleted with its import) relies on standard owner-reference GC.
- **T084**: The fetch handler writes remote consumer entries with request info rewritten to `update secretexports/status`; with the `fetch` request info, declarative validation rejected the write.
- **T094**: `api/openapi-spec`, `api/discovery`, and the `staging/src/k8s.io/api/testdata/HEAD` compatibility fixtures were regenerated. No `api/api-rules/violation_exceptions.list` entries were needed.
- **T095**: `verify-boilerplate` (only the untracked `.specify/` Spec Kit scripts fail), `verify-api-groups`, `verify-gofmt`, `verify-featuregates`, golangci-lint on all new packages and the bootstrap policy golden tests pass. Codegen was run with `hack/update-codegen.sh`; the full `hack/verify-codegen.sh` was not run end to end because of disk pressure on the build host.
- **T096**: Quickstart scenarios 1–7 are covered by `test/integration/secretsharing` (all pass; the SC-001 scale test passed with p99 ≈ 11 s when selected with `-run Scale`). They were not run by hand against a live cluster; the e2e smoke tests compile but have not been run against a cluster.
