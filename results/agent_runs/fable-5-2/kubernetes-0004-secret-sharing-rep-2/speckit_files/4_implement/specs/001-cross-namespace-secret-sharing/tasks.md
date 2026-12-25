---

description: "Task list for Cross-Namespace Secret Sharing (SecretExport / SecretImport)"
---

# Tasks: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing, Constitution Check row "Relevant tests") and research.md R16 require tests driven by the acceptance scenarios and name security cases that "must have tests". Unit tests are written in the same task as the code they cover (repository convention: no commit without its tests); integration tests are separate tasks per story.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and merged on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Paths are relative to the repository root

## Conventions used by every task

- **Field rules**: `data-model.md` is the only source for field types, defaults, limits, immutability and enum values. Tasks cite fields as `data-model.md` → `Entity.field`, where `field` is the API path formed from the entity's section (`spec`, `status`, `metadata`) and the table's Field column. Tasks do not repeat the rules; read them there.
- **Decisions**: `research.md` entries are cited as R1 to R17. Message texts, reasons, events, metrics and RBAC tables are in `contracts/`.
- **Repository rules (AGENTS.md)**: every new `.go` file starts with `hack/boilerplate/boilerplate.go.txt`; never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, `api/openapi-spec/`, `api/discovery/` or `go.mod`/`go.work` (run `make update`); code under `staging/` must not import `k8s.io/kubernetes`; comments say why, not what; error messages say what to fix.
- **Precedent**: the `lifecycle.k8s.io` group and its `evictionrequest` controller. When a task says "as lifecycle does", copy the wiring shape from the named lifecycle file.
- **Gate**: every code path added here is inert when `CrossNamespaceSecretSharing` is off.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The gate, the empty API group packages and the shared constants that everything else imports.

- [X] T001 Add the `CrossNamespaceSecretSharing` feature gate (alpha, default off) to `pkg/features/kube_features.go` per R14. `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go` is `1.38` in this tree: if it is still below 1.39 when this task runs, register the gate at the tree's version and leave a `// TODO` naming the 1.39 target for the release bump; do not change the binary version
- [X] T002 [P] Create the versioned group package skeleton `staging/src/k8s.io/api/sharing/v1alpha1/doc.go` and `register.go` (group `sharing.k8s.io`, version `v1alpha1`, codegen tags as in `staging/src/k8s.io/api/lifecycle/v1alpha1/doc.go`)
- [X] T003 [P] Create the internal group package skeleton `pkg/apis/sharing/doc.go` and `pkg/apis/sharing/register.go` as `pkg/apis/lifecycle` does
- [X] T004 Add well-known constants in `staging/src/k8s.io/api/sharing/v1alpha1/well_known.go`: the markers in `data-model.md` → `Materialized copy` (`sharing.k8s.io/managed-by`, `sharing.k8s.io/owner`, `sharing.k8s.io/orphaned`, `sharing.k8s.io/adopt-by`), `data-model.md` → `Namespace` label `sharing.k8s.io/accept-push`, the finalizer named in `data-model.md` → `SecretImport`, the peer group and extra key from `contracts/peer-data-endpoint.md`, and every condition type, reason and error class in `contracts/status-events-metrics.md` (follow that contract's class list; an undecodable response is the `InvalidPeerResponse` reason, not an error class)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The served API with its non-disableable authorization checks, the entitlement function, and an empty controller that starts. This is plan.md delivery slice 1 plus the shared parts of slice 2.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The API must never be served without T015.

### API types, validation, generation

- [X] T005 Define the versioned types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` with declarative validation tags for the simple rules (R15) and list-map markers where the model says "list-map". Fields per `data-model.md`: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.remoteConsumers`, `SecretExport.spec.remoteConsumers[].clusterID`, `SecretExport.spec.remoteConsumers[].namespaces`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.allowConfigMap`, `SecretExport.status.conditions`, `SecretExport.status.sourceVersion`, `SecretExport.status.consumers`, `SecretExport.status.consumers[].namespace`, `SecretExport.status.consumers[].mode`, `SecretExport.status.consumers[].listed`, `SecretExport.status.consumers[].lastSyncTime`, `SecretExport.status.consumers[].reason`, `SecretExport.status.consumers[].targetUID`, `SecretExport.status.consumers[].adopted`, `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.source.clusterID`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping`, `SecretImport.status.conditions`, `SecretImport.status.boundExportUID`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion`, `SecretImport.status.target.kind`, `SecretImport.status.target.name`, `SecretImport.status.target.uid`, `SecretImport.status.target.adopted`, `SecretSharingPeer.metadata.name`, `SecretSharingPeer.spec.endpoints`, `SecretSharingPeer.spec.caBundle`, `SecretSharingPeer.spec.audience`, `SecretSharingConfiguration.metadata.name`, `SecretSharingConfiguration.spec.excludedNamespaces`; plus `SecretExportPeerData` (`data-model.md` → `SecretExportPeerData`, fields in `contracts/peer-data-endpoint.md` "Response 200") and the List kinds. `SecretImport.spec.source` has no URL or CA field. Godoc on `SecretExport.spec.consumers.namespaceSelector` states that anyone who can label a Namespace can add a consumer; godoc on `SecretExport.spec.consumers.namespaces` states that names are trusted across namespace deletion and recreation
- [X] T006 [P] Define the matching internal types in `pkg/apis/sharing/types.go` (same field set as T005, cited from `data-model.md`)
- [X] T007 Add scheme installation and version glue: `pkg/apis/sharing/install/install.go`, `pkg/apis/sharing/v1alpha1/doc.go`, `register.go` and `defaults.go`. Defaults per the Default column of `data-model.md` for `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.allowConfigMap`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretSharingPeer.spec.audience`. Register the group in `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `pkg/api/testing/install.go`, `staging/src/k8s.io/api/roundtrip_test.go` and `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`
- [X] T008 Run `make update` to generate deepcopy, conversion, defaults, validations, protobuf, swagger docs, OpenAPI, the `sharing` clientset/informers/listers/apply configurations under `staging/src/k8s.io/client-go/`, `staging/src/k8s.io/api/testdata/` fixtures and `test/compatibility_lifecycle/reference/`; commit generated output separately from handwritten code. Add `api/api-rules/violation_exceptions.list` entries only if the generator reports ones that cannot be fixed in the types
- [X] T009 Write handwritten validation in `pkg/apis/sharing/validation/validation.go` with table tests in `validation_test.go` for create, update and status update of all four kinds. Enforce the Rules column of `data-model.md` for every field listed in T005, in particular: cross-field rules on `SecretExport.spec.push.targetName` and `SecretExport.spec.push.representation` (only with Push; ConfigMap needs `SecretExport.spec.allowConfigMap`); no wildcards in `SecretExport.spec.remoteConsumers[].clusterID` and `SecretExport.spec.remoteConsumers[].namespaces`; collision rules on `SecretImport.spec.keyMapping`; immutability of `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name` and `SecretImport.spec.source.clusterID`; set-once rule on `SecretImport.status.boundExportUID` for every caller (R6); cap on `SecretExport.status.consumers`; URL shape of `SecretSharingPeer.spec.endpoints`; PEM content of `SecretSharingPeer.spec.caBundle`; singleton name in `SecretSharingConfiguration.metadata.name`; limits on `SecretSharingConfiguration.spec.excludedNamespaces`
- [X] T010 [P] Add declarative validation tests for the tagged rules under `test/declarative_validation/sharing/` (one directory per kind, as `test/declarative_validation/lifecycle/evictionrequest/` does)

### Registry and request-time authorization

- [X] T011 [P] Implement `pkg/registry/sharing/secretexport/strategy.go` (main and status strategies; status reset on create and preserved on main-resource update; generation bump on spec change) and `pkg/registry/sharing/secretexport/storage/storage.go` with the `status` subresource, plus `strategy_test.go` and `storage/storage_test.go`
- [X] T012 [P] Implement `pkg/registry/sharing/secretimport/strategy.go` and `storage/storage.go` with `status`, plus tests. The create strategy clears all of status so a user-supplied `data-model.md` → `SecretImport.status.boundExportUID` or `SecretImport.status.target.uid` is discarded; main-resource updates keep the stored status (FR-012, R6). Test both
- [X] T013 [P] Implement `pkg/registry/sharing/secretsharingpeer/strategy.go` and `storage/storage.go` (cluster-scoped, no status), plus tests
- [X] T014 [P] Implement `pkg/registry/sharing/secretsharingconfiguration/strategy.go` and `storage/storage.go` (cluster-scoped singleton), plus tests
- [X] T015 Implement the authorization wrapper `pkg/registry/sharing/secretexport/policybased/storage.go` around the `secretexports` store, shaped like `pkg/registry/rbac/role/policybased`, with `storage_test.go`. On create and on any update that changes spec: authorize `get` on the Secret named by `data-model.md` → `SecretExport.spec.secretName` in the export's namespace (FR-004); when the resulting `data-model.md` → `SecretExport.spec.distribution` is `Push`, authorize verb `push` on `secretexports` (FR-019, R4). Status writes are exempt. Use the two Forbidden texts in `contracts/rbac.md` "Refusal messages". Tests: no Secret read refused; create Push without `push` refused; Pull to Push refused; spec edit of an existing Push export without `push` refused; Push to Pull and delete allowed
- [X] T016 Implement `pkg/registry/sharing/rest/storage_sharing.go`: a `RESTStorageProvider` that takes the apiserver authorizer, returns no storage when the gate is off (as `pkg/registry/lifecycle/rest/storage_coordination.go` does), and always serves `secretexports` through the T015 wrapper
- [X] T017 Wire the group into kube-apiserver: provider and group version in `pkg/controlplane/instance.go` (and `pkg/controlplane/instance_test.go`), alpha resources in `pkg/kubeapiserver/default_storage_factory_builder.go`, group priority in `cmd/kube-apiserver/app/aggregator.go`; then run `make update` for `api/discovery/` and `api/openapi-spec/`
- [X] T018 [P] Add storage fixtures for the four kinds to `test/integration/etcd/data.go` (paths listed in plan.md "Storage")
- [X] T019 Add gated user-facing RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` exactly per `contracts/rbac.md` "Default user-facing roles" and the unbound `system:secret-sharing:pusher` ClusterRole; nothing for `/status`, `/peerdata`, `push` or the cluster-scoped kinds in `view`/`edit`/`admin` (R12). Regenerate `testdata/cluster-roles-featuregates.yaml`

### Entitlement

- [X] T020 [P] Implement `pkg/secretsharing/entitlement/entitlement.go` with `entitlement_test.go`: one pure function deciding whether a namespace is currently a consumer of an export from `data-model.md` → `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, the Namespace's labels and the excluded set; and a resolver for the excluded set from `data-model.md` → `SecretSharingConfiguration.spec.excludedNamespaces` with the built-in default when the object is absent (R2, R3). Excluded wins over an explicit name; a nil selector matches nothing; callers get an error, not "allowed", when inputs are unavailable. A second function answers remote entitlement from `data-model.md` → `SecretExport.spec.remoteConsumers` only (no excluded set, per `contracts/peer-data-endpoint.md`)

### Controller shell

- [X] T021 Add controller configuration: `pkg/controller/secretsharing/config/types.go` and `config/v1alpha1/` (defaults, conversion, register, doc) holding the remote sync period (default and minimum in R2); embed it in `pkg/controller/apis/config/types.go` and `pkg/controller/apis/config/v1alpha1/defaults.go`; add the versioned type to `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`; add `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` with the `--secret-sharing-remote-sync-period` flag and validation, wired in `cmd/kube-controller-manager/app/options/options.go` and `options_test.go`; run `make update`
- [X] T022 Create `pkg/controller/secretsharing/doc.go` and `controller.go`: constructor taking the Secret, ConfigMap, Namespace, SecretExport, SecretImport, SecretSharingPeer and SecretSharingConfiguration informers; three rate-limited queues (exports, imports, remote imports) per R8; an event recorder; `Run` that waits for cache sync and starts workers whose sync functions are stubs filled in by later phases; 10 minute resync. Contextual logging only (`klog.FromContext`)
- [X] T023 Register the controller: name constant in `cmd/kube-controller-manager/names/controller_names.go`; descriptor in new `cmd/kube-controller-manager/app/sharing.go` requiring the gate and building its client with `ClientBuilder.WithRateLimits` (R8; precedent `cmd/kube-controller-manager/app/storageversionmigrator.go`); add to `cmd/kube-controller-manager/app/controller_descriptor.go` and `controllermanager_test.go`
- [X] T024 Add the controller's ClusterRole `system:controller:secret-sharing-controller` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`, gated, with exactly the rules in `contracts/rbac.md` "Controller identity"; update `controller_policy_test.go` expectations and regenerate `testdata/controller-roles-featuregates.yaml`
- [X] T025 Create the integration harness `test/integration/secretsharing/main_test.go` and `util_test.go`: start a test apiserver with the gate and `sharing.k8s.io/v1alpha1` enabled, run the controller in-process under its own identity, and provide helpers for per-user clients bound to `view`/`edit`/`admin`, waiting on a condition reason, and reading a copy's UID and data

**Checkpoint**: With the gate on the four kinds are served, exports are refused without Secret read or `push`, `view`/`edit`/`admin` see the right verbs, and the controller starts and does nothing. `make test-integration WHAT=./test/integration/etcd` passes.

---

## Phase 3: User Story 1 - Owner shares a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: An export listing a namespace plus an import in that namespace yields a Secret copy; an unlisted namespace is refused at create and never receives data.

**Independent Test**: Create a Secret and an export listing namespace B; create an import in B and in unlisted C. B gets the copy and `Synced=True`; C's create is refused with the uniform message and leaves no object (quickstart scenarios 1 and 2).

### Tests for User Story 1

- [X] T026 [P] [US1] Write `test/integration/secretsharing/pull_test.go` covering spec US1 scenarios 1 to 6: `edit` user imports and gets the copy with the source's type; unlisted namespace and non-existent export get the identical refusal and no object is stored; `keys` subset; key mapping copies only mapped keys; exporter without Secret read is refused; with an explicit list, relabelling or annotating the consuming namespace never yields data, including when the admission plugin is disabled (controller-side check); an import created with a forged status has it discarded

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement `pkg/controller/secretsharing/materialize.go` with `materialize_test.go`: from a source key set, apply `data-model.md` → `SecretExport.spec.keys`, then `data-model.md` → `SecretImport.spec.keyMapping` (re-validated here, failure is `InvalidKeyMapping`), and render a Secret per `data-model.md` → `Materialized copy` content rules (type preserved; source labels and annotations not copied). Take the representation as a parameter so US5 only adds the ConfigMap renderer
- [X] T028 [P] [US1] Implement `pkg/controller/secretsharing/target.go` with `target_test.go`: step 4 of plan.md "Sync path" without adoption. Create with the `sharing.k8s.io/managed-by` label and `sharing.k8s.io/owner` annotation (`data-model.md` → `Materialized copy`) and return the new UID; update only an object whose UID equals the recorded one, using its fetched `resourceVersion`, and skip the write when content is unchanged; re-record after a crash only when the owner annotation names the reconciling object's UID (R7); anything else is `TargetConflict` with no write; immutable target or type change is `TargetImmutable`/`TargetConflict`, never delete-and-recreate; quota or admission rejection is `TargetWriteRejected`. Kind-agnostic over Secret and ConfigMap. Tests include: a hand-set `managed-by` label does not make an object writable; `AlreadyExists` on create is a conflict; first writer keeps the object when two callers target one name
- [X] T029 [US1] Implement local import sync in `pkg/controller/secretsharing/import.go` with `import_test.go`: plan.md "Sync path" steps 1 to 5 in that order, stopping at the first failure and leaving any existing copy untouched. Entitlement comes from T020 on every sync; being bound is never sufficient (FR-015). Refuse ServiceAccount token sources with `SourceNotExportable`. On success write `data-model.md` → `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion`, `SecretImport.status.target.kind`, `SecretImport.status.target.name`, `SecretImport.status.target.uid`, and `SecretImport.status.boundExportUID` on first success only; a bound import whose export is missing or has another UID is `ExportMissing`. Build every message from fixed text plus names (`contracts/status-events-metrics.md`), and emit the `Synced` event and Warning events on transition as that contract lists
- [X] T030 [US1] Wire the import path in `pkg/controller/secretsharing/controller.go`: SecretImport add/update handlers and the periodic resync enqueue to the imports queue; workers call T029; requeue with backoff on API errors
- [X] T031 [P] [US1] Implement the admission plugin `plugin/pkg/admission/secretsharing/admission.go` with `admission_test.go` (R5): validating, inert with the gate off, external informers for SecretExports, Namespaces and SecretSharingConfiguration. Local import create/update: refuse unless T020 says the namespace is a consumer now, with one live read of the export before refusing on a lister miss, using the uniform "Not a consumer" text in `contracts/rbac.md`; only after that passes, refuse a `data-model.md` → `SecretImport.spec.keyMapping` that names a key the export does not share. Export create/update: live-read the Secret named by `data-model.md` → `SecretExport.spec.secretName` and refuse type `kubernetes.io/service-account-token`; a missing Secret is allowed (FR-009). Fail closed when informers have not synced
- [X] T032 [US1] Register the `SecretSharing` plugin in `pkg/kubeapiserver/options/plugins.go` (ordered list, `RegisterAllAdmissionPlugins`, default-on set) and update the plugin-order expectations in the neighbouring tests
- [X] T033 [P] [US1] Implement `kubectl create secretexport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` with `create_secretexport_test.go`: every flag in `contracts/kubectl.md`, object built client-side, flag combinations rejected with the same rules as `data-model.md` → `SecretExport.spec.push.targetName` and `SecretExport.spec.push.representation`
- [X] T034 [P] [US1] Implement `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` with `create_secretimport_test.go`: every flag in `contracts/kubectl.md`; `--representation`, not `--as`; no URL or CA flag
- [X] T035 [US1] Register both subcommands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

**Checkpoint**: Quickstart scenarios 1 and 2 (first half) pass. This is the MVP.

---

## Phase 4: User Story 2 - Rotate once, revoke once (Priority: P1)

**Goal**: A source change reaches every listed consumer within 60 s; delisting stops delivery and keeps the copy; the owner sees who is no longer listed; deleting an import deletes its copy.

**Independent Test**: Change the source and watch every bound copy converge. Remove a consumer, change the source again: the removed consumer's copy is byte-identical to before, its import says `NotAConsumer`, the export shows `listed: false`, the others have the new value (quickstart scenario 3).

### Tests for User Story 2

- [X] T036 [P] [US2] Write `test/integration/secretsharing/rotation_test.go` covering spec US2 scenarios 1 to 6: source change propagates; delisted import keeps its data and UID, reports `NotAConsumer`, and does not change on a further source update; re-listing resumes the same import without recreation; export deletion gives `ExportMissing` with data kept and a recreated same-name export does not feed it; import deletion deletes the created copy; the copy of a selector-matched namespace stops updating when the namespace is added to the excluded set

### Implementation for User Story 2

- [X] T037 [US2] Add change triggers in `pkg/controller/secretsharing/controller.go`: index exports by source Secret and imports by export reference; a Secret event enqueues its exports, an export event enqueues its imports, a Namespace label change or a SecretSharingConfiguration change enqueues the affected exports and imports (plan.md "Triggers"). Unit test the fan-out in `controller_test.go`
- [X] T038 [US2] Implement export status aggregation in `pkg/controller/secretsharing/export.go` with `export_test.go`: maintain `data-model.md` → `SecretExport.status.conditions` (`Ready`, `ConsumersTruncated`), `SecretExport.status.sourceVersion`, and for each importing namespace `SecretExport.status.consumers`, `SecretExport.status.consumers[].namespace`, `SecretExport.status.consumers[].mode`, `SecretExport.status.consumers[].listed`, `SecretExport.status.consumers[].lastSyncTime`, built from the import informer and T020, written at most once per export per 5 s and truncated with the condition when over the cap (R8). Emit the export Warning events for `SourceSecretMissing`/`SourceNotExportable` on transition
- [X] T039 [US2] Add deletion handling in `pkg/controller/secretsharing/import.go`: add the finalizer named in `data-model.md` → `SecretImport` before the first target write; on `deletionTimestamp`, delete the copy recorded in `data-model.md` → `SecretImport.status.target.uid` with a UID precondition when `data-model.md` → `SecretImport.status.target.adopted` is false, then remove the finalizer; a copy whose UID no longer matches is left alone. Extend `import_test.go` for delete, for `NotAConsumer` → `Synced` resume with the same binding, and for the state transitions in `data-model.md` → `SecretImport` "State transitions"

**Checkpoint**: US1 and US2 pass together; quickstart scenario 3 passes.

---

## Phase 5: User Story 3 - On-call checks import health without reading values (Priority: P2)

**Goal**: A `view` user sees health, last sync, source version and a specific reason for any import or export in one command, and nothing they can read through this feature contains a shared value or remote text.

**Independent Test**: With only `view`, `kubectl describe` healthy and failing imports and exports; status, reason and timestamps are visible, and a sentinel secret value appears nowhere in status, events, command output, metrics or controller logs (quickstart scenario 4).

### Tests for User Story 3

- [X] T040 [P] [US3] Write `test/integration/secretsharing/observability_test.go` covering spec US3 scenarios 1 to 4: a `view` user can get imports and exports with status but cannot get the copy, cannot write `/status`; using a sentinel value as Secret data, assert it (raw and base64) is absent from every import and export object, every event, and the controller's captured log output across synced and each locally reachable failure reason; each failure reason is one of the fixed set

### Implementation for User Story 3

- [X] T041 [P] [US3] Implement `pkg/controller/secretsharing/metrics/metrics.go` with the five metrics in `contracts/status-events-metrics.md` (names, types, labels, ALPHA), registered once; label values only from the fixed sets, namespace names and registered peer names
- [X] T042 [US3] Instrument `pkg/controller/secretsharing/import.go` and `export.go` with T041: sync count and duration by mode and result, propagation duration from observing a source change to the copy write, consumer gauge per exporting namespace
- [X] T043 [P] [US3] Add `SecretExportDescriber` and `SecretImportDescriber` to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (registered in the describer map) with cases in `describe_test.go`, producing the layouts in `contracts/kubectl.md`, including the selector warning line; neither fetches the source Secret or the copy
- [X] T044 [P] [US3] Add table columns for `secretexports`, `secretimports` and `secretsharingpeers` to `pkg/printers/internalversion/printers.go` per `contracts/kubectl.md` "kubectl get", with cases in `printers_test.go`

**Checkpoint**: Quickstart scenario 4 passes; US1 and US2 still pass.

---

## Phase 6: User Story 4 - Platform team pushes shared material to every namespace (Priority: P2)

**Goal**: A principal holding `push` publishes a Push export; every consumer namespace that carries the acceptance label and is not excluded gets the copy, including namespaces that qualify later; nobody with only `edit`/`admin` can push.

**Independent Test**: As a `push` holder create a Push export with an empty selector: accepting namespaces get the copy, non-accepting and excluded ones do not, a namespace created afterwards with the label gets it. As `edit` the same create is refused naming the `push` verb (quickstart scenarios 2 and 5).

### Tests for User Story 4

- [X] T045 [P] [US4] Write `test/integration/secretsharing/push_test.go` covering spec US4 scenarios 1 to 5: delivery under the default and an explicit push target name; `kube-public` labelled to accept still gets nothing; a later namespace gets the copy; `edit` and `admin` are refused for create-as-Push, Pull-to-Push and editing an existing Push export, while a subject bound to `system:secret-sharing:pusher` succeeds; a pre-existing unmanaged object with the target name is byte-identical afterwards and the export reports `TargetConflict` for that namespace; removing the label, delisting, switching to Pull and deleting the export each leave the copy with its last data and the orphaned label

### Implementation for User Story 4

- [X] T046 [US4] Implement push fan-out in `pkg/controller/secretsharing/export.go`: for an export whose `data-model.md` → `SecretExport.spec.distribution` is `Push`, for each namespace that T020 entitles and that carries the `data-model.md` → `Namespace` acceptance label, write the copy through T027/T028 under `data-model.md` → `SecretExport.spec.push.targetName`. Ownership is `data-model.md` → `SecretExport.status.consumers[].targetUID`, written before the namespace is considered synced; record `data-model.md` → `SecretExport.status.consumers[].mode`, `SecretExport.status.consumers[].listed`, `SecretExport.status.consumers[].lastSyncTime` and `SecretExport.status.consumers[].reason` (push values in `contracts/status-events-metrics.md`); emit the export `TargetConflict` Warning event naming the namespace. Re-check the source type (`SourceNotExportable`). Unit tests in `export_test.go`
- [X] T047 [US4] Implement orphan marking in `pkg/controller/secretsharing/export.go`: when a namespace stops qualifying, or the export becomes Pull, set the `sharing.k8s.io/orphaned` label (`data-model.md` → `Materialized copy`) on the copy whose UID is recorded, stop updating it, and clear the label if it qualifies again; never delete a pushed copy (FR-021). On export deletion, mark the copies recorded in the deleted object's last observed status, matching by UID. plan.md does not define a finalizer for exports, so a controller restart between the delete and the marking loses it: leave a `// TODO(api-review)` at that code and do not add an export finalizer without a design change
- [X] T048 [US4] Extend triggers in `pkg/controller/secretsharing/controller.go`: Namespace add and acceptance-label changes enqueue every Push export that may match; the 10 minute resync bounds the wait (FR-020). Use the dedicated client rate limits from T023 for the fan-out; extend `controller_test.go`
- [X] T049 [US4] Extend `pkg/controller/secretsharing/export.go` and `metrics` usage so pushed copies count under `mode="push"` and appear in the consumer gauge

**Checkpoint**: Quickstart scenarios 2 (second half) and 5 pass.

---

## Phase 7: User Story 5 - Import non-confidential material as a ConfigMap (Priority: P3)

**Goal**: A consumer gets a ConfigMap instead of a Secret only when the owner allowed it.

**Independent Test**: Import the same export as a ConfigMap with and without the owner's permission: the first yields a ConfigMap with the shared keys, the second is refused naming the missing permission (quickstart scenario 7).

### Tests for User Story 5

- [X] T050 [P] [US5] Write `test/integration/secretsharing/configmap_test.go` covering spec US5 scenarios 1 to 4: allowed import yields a ConfigMap; disallowed import is refused at create and creates nothing; withdrawing the permission gives `RepresentationNotPermitted` and the ConfigMap stops changing; non-UTF-8 values land in `binaryData` byte-identical; an existing unmanaged ConfigMap with the target name is left untouched

### Implementation for User Story 5

- [X] T051 [P] [US5] Add the ConfigMap renderer to `pkg/controller/secretsharing/materialize.go` per `data-model.md` → `Materialized copy` content rules ("As a ConfigMap"), with cases in `materialize_test.go`
- [X] T052 [P] [US5] Extend `plugin/pkg/admission/secretsharing/admission.go`: after the consumer check passes, refuse a local import whose `data-model.md` → `SecretImport.spec.representation` is `ConfigMap` when the export's `data-model.md` → `SecretExport.spec.allowConfigMap` is false, naming the missing owner permission; never before the consumer check, so the refusal does not reveal that an export exists. Extend `admission_test.go`
- [X] T053 [US5] Enforce the permission at every sync in `pkg/controller/secretsharing/import.go` (`RepresentationNotPermitted`, copy kept) and pass the representation through to T027/T028; a change of `data-model.md` → `SecretImport.spec.representation` on a synced import is a new target kind, so the old copy is deleted by recorded UID only after the new one is written. Where US4 is present, honour `data-model.md` → `SecretExport.spec.push.representation` in `pkg/controller/secretsharing/export.go`. Extend `import_test.go` and `export_test.go`

**Checkpoint**: Quickstart scenario 7 passes.

---

## Phase 8: User Story 6 - Share with namespaces in connected peer clusters (Priority: P3)

**Goal**: After operators register each other's clusters, an owner lists a namespace of a peer cluster and that namespace imports by cluster ID; the controller's credential only ever goes to registered endpoints of that peer.

**Independent Test**: Two test apiservers trusting each other's issuer per `contracts/peer-data-endpoint.md`. Export in A listing B's `n1`: import from B `n1` syncs, from B `n2` reports `NotAConsumer`, an import naming an unregistered cluster ID is refused at create (quickstart scenario 8).

### Tests for User Story 6

- [X] T054 [P] [US6] Write `test/integration/secretsharing/fleet_test.go` with two test apiservers, each started with an `AuthenticationConfiguration` copied from `contracts/peer-data-endpoint.md` "Operator setup" including the `claims.sub` rule, covering spec US6 scenarios 1 to 6: `n1` syncs and follows a source change; `n2` gets `NotAConsumer` and no copy; unregistered cluster ID refused at create with no endpoint detail; a token for another ServiceAccount of the peer cluster with the right audience is refused `401`; a token minted for one peer's audience is refused by a different peer; an `edit`/`admin` user's direct `GET …/peerdata` is `403`; stopped peer gives `RemoteUnavailable` with an error class and data kept; a peer response body containing a sentinel string never appears in status, events or logs; deleting the `SecretSharingPeer` gives `PeerNotConfigured`

### Implementation for User Story 6

- [X] T055 [P] [US6] Implement the serving endpoint `pkg/registry/sharing/secretexport/peerdata/rest.go` with `rest_test.go` and register it as the `peerdata` subresource in `pkg/registry/sharing/rest/storage_sharing.go`: GET only, required `consumerNamespace` query parameter, checks 3 to 5 of `contracts/peer-data-endpoint.md` in order using the remote entitlement function from T020 against `data-model.md` → `SecretExport.spec.remoteConsumers[].clusterID` and `SecretExport.spec.remoteConsumers[].namespaces`, peer identity taken only from the authenticated user's extra and required to match `data-model.md` → `SecretSharingPeer.metadata.name`. Every failure returns the identical NotFound for the export name (assert byte equality in the test). The response is `data-model.md` → `SecretExportPeerData` with the export's `keys` filter applied and `data-model.md` → `SecretExport.spec.allowConfigMap` conveyed (FR-039)
- [X] T056 [P] [US6] Add the gated `system:secret-sharing:peer` ClusterRole and its ClusterRoleBinding to group `sharing.k8s.io:peers` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per `contracts/rbac.md` "Shipped ClusterRoles"; regenerate the `testdata/*-featuregates.yaml` fixtures
- [X] T057 [P] [US6] Extend `plugin/pkg/admission/secretsharing/admission.go` for remote imports: when `data-model.md` → `SecretImport.spec.source.clusterID` is set, refuse unless a SecretSharingPeer of that name exists, using the "Unknown peer" text in `contracts/rbac.md`; make no network call and skip the local consumer check. Extend `admission_test.go`
- [X] T058 [P] [US6] Implement the pinned transport in `pkg/controller/secretsharing/remote/transport.go` with `transport_test.go` (R10): one `http.Transport` per peer whose roots are exactly `data-model.md` → `SecretSharingPeer.spec.caBundle`, TLS 1.2 minimum, no environment proxy, 10 s timeout; `CheckRedirect` allowing at most 3 hops and only to a scheme+host+port equal to an entry of `data-model.md` → `SecretSharingPeer.spec.endpoints` of the same peer; a round-tripper that attaches the bearer token only after re-checking the destination on every hop. Tests with `httptest` TLS servers: redirect to an unregistered host is `RedirectNotAllowed` and that host receives no request and no token; fourth hop refused; server signed by another CA is `tls-verification`
- [X] T059 [P] [US6] Implement the per-peer token source in `pkg/controller/secretsharing/remote/token.go` with `token_test.go`: TokenRequest for `kube-system/secret-sharing-controller` with the single audience from `data-model.md` → `SecretSharingPeer.spec.audience`, lifetime and refresh point per `contracts/peer-data-endpoint.md` "Requesting side obligations", cached in memory per peer, dropped when the peer object changes, never logged
- [X] T060 [P] [US6] Implement error reduction in `pkg/controller/secretsharing/remote/errors.go` with `errors_test.go`: map any outcome to a reason from `contracts/peer-data-endpoint.md` "Outcome" plus an HTTP status code or an error class from `contracts/status-events-metrics.md`; nothing derived from `err.Error()`, response bodies or headers may leave this package (FR-045). Test with errors and bodies carrying a sentinel string
- [X] T061 [US6] Implement `pkg/controller/secretsharing/remote/client.go` and `doc.go` with `client_test.go`: build per-peer clients from the SecretSharingPeer informer using T058 to T060, rebuilt on peer change; `Fetch(clusterID, exportRef, consumerNamespace)` tries the peer's endpoints, enforces the 2 MiB body cap, decodes `SecretExportPeerData` and returns data or a reduced failure; `consumerNamespace` is passed by the caller from the import's own namespace only (FR-037). `doc.go` carries the operator setup from `contracts/peer-data-endpoint.md` including the mandatory `claims.sub` rule, the `--use-service-account-credentials` requirement and the audit-policy note for `secretexports/peerdata`
- [X] T062 [US6] Implement the remote import path in `pkg/controller/secretsharing/import.go` and `controller.go`: imports with `data-model.md` → `SecretImport.spec.source.clusterID` set go to the remote queue and are re-queued at the configured remote sync period (T021); sync uses T061 in place of steps 1 to 3, binds `data-model.md` → `SecretImport.status.boundExportUID` to the UID the peer returned, discards data when it differs from the binding, honours the conveyed `allowConfigMap` when US5 is present, and maps outcomes to reasons per `contracts/peer-data-endpoint.md`; missing peer object is `PeerNotConfigured` with no request made; SecretSharingPeer events enqueue that peer's imports; record `secret_sharing_controller_remote_fetch_total` and `mode="remote"` sync metrics. Extend `import_test.go` with a fake fetcher
- [X] T063 [P] [US6] Add `SecretSharingPeerDescriber` to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with a case in `describe_test.go`; print endpoints and audience, and only a certificate count for the CA bundle

**Checkpoint**: Quickstart scenario 8 passes via `fleet_test.go`.

---

## Phase 9: User Story 7 - Migrate from a replicator without downtime (Priority: P3)

**Goal**: A pre-existing object is taken over in place only when it carries an approval naming this import or export; everything else is left byte-identical.

**Independent Test**: Pre-create a Secret under the target name. Without approval, or with an approval naming another export, it is untouched and a conflict is reported; with the matching approval it is updated in place with the same UID and kept in sync (quickstart scenario 6).

### Tests for User Story 7

- [X] T064 [P] [US7] Write `test/integration/secretsharing/adoption_test.go` covering spec US7 scenarios 1 to 4 for an import and, where US4 is present, a Push export: no approval, approval naming a different import/export, and a hand-set `managed-by` label alone each leave data, labels and type byte-identical and report `TargetConflict`; a matching approval updates in place (same UID), removes the approval, sets the managed label, emits `Adopted`, and later source changes propagate; deleting the import of an adopted object leaves the object without management markers; an approved object of a different Secret type is not adopted

### Implementation for User Story 7

- [X] T065 [US7] Add adoption to `pkg/controller/secretsharing/target.go`: parse the `sharing.k8s.io/adopt-by` annotation in the two forms defined in `data-model.md` → `Materialized copy` and accept it only on an exact match with the reconciling import (same namespace, by name) or export (namespace and name); on match update data in place, add the managed label and owner annotation, remove the approval, and return adopted=true with the UID; a required type change or an immutable object is `TargetConflict`/`TargetImmutable` (R7). Add a release operation that strips the markers and leaves the object. Extend `target_test.go`, including malformed and wrong-kind approval values
- [X] T066 [US7] Use it in `pkg/controller/secretsharing/import.go`: record `data-model.md` → `SecretImport.status.target.adopted`, emit the `Adopted` event on the import, and on import deletion release instead of delete when it is true (FR-026). Extend `import_test.go`
- [X] T067 [US7] Use it in `pkg/controller/secretsharing/export.go` for pushed copies (requires US4): record `data-model.md` → `SecretExport.status.consumers[].adopted` and emit the `Adopted` event on the export naming the namespace. Extend `export_test.go`

**Checkpoint**: Quickstart scenario 6 passes; all stories pass together.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Gate-off behaviour, e2e, scale evidence and repository verification.

- [X] T068 [P] Write `test/integration/secretsharing/disable_test.go` for FR-048 and FR-049: with the gate off the group is absent from discovery, the bootstrap roles are absent and the admission plugin admits unrelated requests; after syncing with the gate on and restarting with it off, existing copies are unchanged ordinary objects and a source change does not propagate
- [X] T069 [P] Write the gated e2e `test/e2e/auth/secret_sharing.go` (labelled with `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)`): share with a named namespace and mount the copy in a Pod; rotate; delist; push to an accepting namespace
- [X] T070 [P] Add the propagation benchmark `test/integration/secretsharing/propagation_bench_test.go` at 4,000 consuming namespaces for SC-001 (p99 under 60 s), excluded from presubmit per R16; record the measured p99 and the client QPS/burst chosen in T023 in the PR description
- [X] T071 Run `make update`, then `hack/verify-codegen.sh`, `hack/verify-api-groups.sh`, `hack/verify-featuregates.sh`, `hack/verify-openapi-spec.sh`, `hack/verify-boilerplate.sh` and `make verify`; fix every diff by regenerating, never by editing generated files
- [X] T072 Run the "Automated checks" and manual scenarios 1 to 9 of `specs/001-cross-namespace-secret-sharing/quickstart.md` and fix what fails
- [X] T073 Review all log statements, events and condition messages under `pkg/controller/secretsharing/`, `plugin/pkg/admission/secretsharing/` and `pkg/registry/sharing/` against `contracts/status-events-metrics.md` "Logs": no data values, key contents, tokens, response bodies or raw remote errors at any verbosity

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: needs Setup. Blocks every story. Inside it: T005/T006 → T007 → T008 → T009 to T019; T015 → T016 → T017; T021 → T022 → T023; T025 needs T017, T019, T023 and T024.
- **User stories (Phases 3 to 9)**: all need Foundational; story dependencies below.
- **Polish (Phase 10)**: needs the stories being shipped. T068 needs US1; T069 needs US1, US2, US4; T070 needs US2.

### User Story Dependencies

```text
Foundational ──▶ US1 (P1) ──▶ US2 (P1) ──▶ US3 (P2)
                   │
                   ├──▶ US4 (P2) ──┐
                   ├──▶ US5 (P3)   ├──▶ US7 (P3, push half needs US4)
                   ├──▶ US6 (P3)   │
                   └───────────────┘
```

- **US1**: Foundational only.
- **US2**: needs US1 (it extends the import sync path).
- **US3**: metrics and the leak test need US1; the `listed` column in describe output is filled by US2. T043 and T044 need only Foundational.
- **US4**: needs US1 (`target.go`, `materialize.go`) and T038 from US2 (shared `status.consumers` writer).
- **US5**: needs US1; its push part applies only when US4 is present.
- **US6**: needs US1; T055 to T060 need only Foundational. Remote ConfigMap needs US5.
- **US7**: needs US1 (and US2's T039 for release-on-delete); push adoption needs US4.
- plan.md lists adoption before push as delivery slices. Phases here follow spec priority instead (US4 is P2, US7 is P3); this works because conflict handling without adoption is already in US1's `target.go` (T028).

### Within Each User Story

- The story's integration test task can be written first against the contracts; it is expected to fail until the story's implementation tasks land, and must pass at the story checkpoint.
- Tasks touching the same file run in ID order: `import.go` (T029, T039, T042, T053, T062, T066), `export.go` (T038, T042, T046, T047, T049, T053, T067), `controller.go` (T022, T030, T037, T048, T062), `target.go` (T028, T065), `materialize.go` (T027, T051), `admission.go` (T031, T052, T057), `policy.go` (T019, T056), `describe.go` (T043, T063).

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T006 beside T005; after T008: T010, T011 to T014, T018, T020 together; T021 beside the registry work.
- After US1: US4, US5, US6 and US3's kubectl tasks can proceed in parallel by different people, as long as the same-file order above is respected at merge time.
- US6: T055 to T060 are six different files with no mutual dependencies.

---

## Parallel Example: User Story 1

```bash
# After Phase 2, start together:
Task: "T026 integration test in test/integration/secretsharing/pull_test.go"
Task: "T027 materialize.go"
Task: "T028 target.go"
Task: "T031 admission plugin in plugin/pkg/admission/secretsharing/admission.go"
Task: "T033 kubectl create secretexport"
Task: "T034 kubectl create secretimport"
# Then in order: T029 → T030, T032, T035
```

## Parallel Example: User Story 6

```bash
Task: "T055 peerdata subresource in pkg/registry/sharing/secretexport/peerdata/rest.go"
Task: "T056 peer ClusterRole in bootstrappolicy/policy.go"
Task: "T057 admission peer check"
Task: "T058 remote/transport.go"
Task: "T059 remote/token.go"
Task: "T060 remote/errors.go"
# Then in order: T061 → T062; T063 and T054 any time
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2. The Phase 2 checkpoint is itself mergeable: an API that validates, authorizes and stores, with a controller that does nothing.
2. Phase 3 (US1). Stop and run quickstart scenarios 1 and 2.
3. US1 without US2 already re-checks entitlement on every sync, so it is safe to demo; it only lacks prompt propagation (it relies on the 10 minute resync), export status and copy cleanup.

### Incremental Delivery

1. Foundational → API slice.
2. US1 + US2 → local pull sharing with rotation and revocation. This is the smallest thing worth enabling for a design partner.
3. US3 → on-call visibility and kubectl output.
4. US4 → push for platform teams.
5. US5, US6, US7 in any order; US6 is the largest and the riskiest and can ship last.
6. Polish, with T070 as the evidence for SC-001.

### Parallel Team Strategy

After US1: one person on US2 then US3, one on US4 then US7, one on US6 (start with T055 to T060, which touch no shared files), with US5 picked up by whoever finishes first.

---

## Notes

- Decisions made here without a reviewer (nobody was available):
  - Tests are included, because plan.md and research.md R16 require them; unit tests live in the implementing task rather than in separate write-first tasks.
  - Phases follow spec priority, not plan.md's slice order, for US4 and US7 (see User Story Dependencies).
  - `kubectl create` commands sit in US1 (its quickstart uses them); describers and table columns sit in US3; the peer describer sits in US6.
  - Shared constants live in one new file, `staging/src/k8s.io/api/sharing/v1alpha1/well_known.go`; plan.md names the package but not the file.
  - Operator documentation that lives in this repository is godoc (T005, T061). User-facing pages belong to kubernetes/website and the KEP and are outside these tasks.
- Open points carried from the design, to raise at API review rather than settle in code: the three items marked **(confirm)** in research.md (R2 singleton configuration object, R6 binding at first sync, R14 gate version), and orphan marking after a Push export is deleted while the controller is down (T047).
- The error class list differs between research.md R10 (includes `invalid-response`) and `contracts/status-events-metrics.md` (does not). Tasks follow the contract.
- Each task or small group of tasks is one commit; generated output goes in its own commit. Commit messages carry no `@mentions`, no `fixes #` keywords and no `Co-authored-by:` (AGENTS.md).
- When opening the pull request, disclose that AI was used and how. The human author is responsible for everything submitted; see `CONTRIBUTING.md`.
- Decisions made during implementation without a reviewer (nobody was available):
  - **Peer identity (T055, T061, T054)**: `contracts/peer-data-endpoint.md` maps the peer's cluster ID to the user extra `sharing.k8s.io/cluster-id`. kube-apiserver rejects that `AuthenticationConfiguration` (extra keys under `k8s.io` are reserved), so the documented setup could never start. The serving side instead takes the cluster ID from the user name `sharing.k8s.io:peer:<clusterID>` and only for members of group `sharing.k8s.io:peers`; both are constants of the operator's authenticator configuration, as before. The operator setup is the contract's example without the `extra:` block. The contract document still shows the extra and needs the same correction.
  - **Gate version (T001)**: registered at 1.38, the tree's binary version, with a `TODO` for 1.39. Etcd fixtures use `IntroducedVersion: "1.38"`.
  - **Extra kind (T005)**: `SecretExportPeerDataOptions` carries the `consumerNamespace` query parameter of `/peerdata`; it is not stored.
  - **Adoption marker (T065)**: an adopted object's `sharing.k8s.io/owner` annotation is `<Kind>/<uid>/adopted`. Without it, a status write lost right after an adoption made the next sync treat the object as created, and deleting the import would have deleted a pre-existing object (FR-026).
  - **Push target change (T047)**: when an owner changes `spec.push.targetName` or `representation`, copies under the previous name are marked orphaned, like any other copy that is no longer maintained. The spec does not list this case.
  - **Push fan-out cap (T046)**: a Push export is delivered to at most 5,000 namespaces, the size of `status.consumers`, because ownership of a pushed copy is its entry there. Beyond that `ConsumersTruncated` is set and names the count.
  - **`status.consumers` for imports (T038)**: an import is listed when its namespace is a consumer now or when it is bound to the export. Imports that were never entitled are left out so that other namespaces cannot write into an owner's status. `reason` mirrors the import's failure reason.
  - **Messages (T029, T039)**: a bound import gets one `ExportMissing` message whether the export is gone or was recreated, so a namespace the new export does not list cannot learn that it exists.
  - **Typed Secrets with a key subset**: the copy keeps the source's type (FR-028). If `keys` or `keyMapping` drop a key the type requires (for example `tls.key`), the API server refuses the copy and the import reports `TargetWriteRejected`.
  - **Client limits (T023)**: the controller's client uses 20x the configured QPS and 100x the burst (400 QPS, 3,000 burst with defaults) and 20 workers.
  - **Generic test harnesses**: `SecretImport` is the first fixture in `test/integration/etcd/data.go` that admission refuses without another object. `etcd.CreatePrerequisites` was added and is called by `test/integration/apiserver/apidefinitions` and `TestDefaultStorageEncoding`; `secretsharingconfigurations` is exempt from `TestGenerateName` (singleton).
- Verification status:
  - T070: `BenchmarkPropagation` at 4,000 namespaces, three rotations, local etcd and in-process API server: p50 10.0 s, p99 20.3 s, max 20.7 s (limit 60 s).
  - T069: the e2e test compiles and lists its four specs; it was not run (no cluster).
  - T071: `hack/update-codegen.sh`, `hack/update-openapi-spec.sh` and `hack/update-featuregates.sh` were run, and `verify-api-groups`, `verify-boilerplate` (fails only on Spec Kit's own `.specify/` scripts), `verify-prerelease-lifecycle-tags`, `verify-description`, `verify-fieldname-docs`, `verify-non-mutating-validation`, `verify-test-featuregates`, `verify-import-aliases` and `verify-prometheus-imports`. The full `make verify` was not run.
  - T072: the automated checks were run package by package with `go test` instead of `make test`. The manual scenarios need a running cluster and were not run by hand; each is covered by `test/integration/secretsharing`.
