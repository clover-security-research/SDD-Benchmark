---

description: "Task list for Cross-Namespace Secret Sharing (SecretExport / SecretImport)"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md (Testing), research.md R21 and quickstart.md §1 name the unit, integration and e2e suites, and the security outcomes (SC-005, SC-006, SC-009, SC-011) are only demonstrable through them. Tests are not written first: each story's tests follow its implementation and target rules and invariants, not coverage (`AGENTS.md`).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Paths are relative to the repository root and follow plan.md "Project Structure".
- Design documents are cited by file name and live in `specs/001-cross-namespace-secret-sharing/`: `data-model.md`, `research.md` (R1–R21), `contracts/api-types.md`, `contracts/rbac.md`, `contracts/fetch-subresource.md`, `contracts/observability.md`, `quickstart.md`.
- Field constraints are **not** repeated here. A citation of the form data-model.md `Entity.field` means: implement that field exactly as its row and the "Validation" list under that entity in `data-model.md` define it.
- Rules that apply to every task (from `AGENTS.md`):
  - Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
  - Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, OpenAPI, discovery, client-go typed clients/informers/listers/applyconfigurations or `testdata/`; the `make update` tasks produce them.
  - Never edit `go.mod`/`go.work`/`vendor`; this feature adds no dependencies.
  - Nothing under `staging/` imports `k8s.io/kubernetes`.
  - Comments explain why, not what. Error messages name the object and the reason.
  - No Secret value, fragment or hash of one in any status, event, metric label, log line or error (FR-041, research.md R10/R18).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The gate and the group registration every later task hangs off

- [X] T001 Add feature gate `CrossNamespaceSecretSharing` (alpha, default off, since 1.39) to `pkg/features/kube_features.go`, in both the constant block and the versioned spec map, keeping alphabetical order (research.md R2)
- [X] T002 [P] Add `sharing.k8s.io/v1alpha1` to the available group/version list in `hack/lib/init.sh` and the alias `"k8s.io/api/sharing/v1alpha1": "sharingv1alpha1"` to `hack/.import-aliases`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The served, gated API group with plain storage, default roles, and an empty controller wired into kube-controller-manager. No sharing behaviour yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types

- [X] T003 Create the external API package `staging/src/k8s.io/api/sharing/v1alpha1/` (`doc.go` with the code-generator tags used by `staging/src/k8s.io/api/coordination/v1alpha2/doc.go`, `register.go`, `types.go`) defining `SecretExport`, `SecretExportList`, `SecretImport`, `SecretImportList` with prerelease-lifecycle tags for 1.39 and list-type/list-map-key markers. Fields and their types, optionality, list semantics and enum values come from data-model.md `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.remoteConsumers`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.push.adoptExisting`, `SecretExport.spec.allowedRepresentations`, `SecretExport.status.conditions`, `SecretExport.status.observedGeneration`, `SecretExport.status.consumers`, `SecretExport.status.consumerCount`, `SecretExport.status.truncated`, and data-model.md `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.sourceCluster`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping`, `SecretImport.spec.adoptExisting`, `SecretImport.status.boundExportUID`, `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion`, `SecretImport.status.observedGeneration`; YAML shape per contracts/api-types.md. Also declare the exported constants for the label, annotation and condition-reason strings in data-model.md "Materialized copy", "Namespace", "SecretImport `Synced` condition" and "SecretExport `Ready` condition". `SecretSharingPeer` and `SecretExportFetch` are added in T072, not here
- [X] T004 Create the internal API package `pkg/apis/sharing/` (`doc.go`, `register.go`, `types.go`) mirroring T003 field for field, and `pkg/apis/sharing/v1alpha1/` (`doc.go`, `register.go`, `defaults.go`) with the defaults stated in data-model.md for `SecretExport.spec.distribution`, `SecretExport.spec.push.representation`, `SecretExport.spec.push.adoptExisting`, `SecretImport.spec.representation` and `SecretImport.spec.adoptExisting`. Do not default `SecretExport.spec.push.targetName` into the object; its data-model.md default is applied by readers (T054) so that a declarative client does not see a server-written spec field
- [X] T005 Create `pkg/apis/sharing/install/install.go` and register the group in `pkg/controlplane/import_known_versions.go`, `pkg/api/testing/install.go`, `pkg/kubectl/cmd/convert/import_known_versions.go` and the group list in `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T006 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, client-go typed clients/informers/listers/applyconfigurations and API testdata for `sharing.k8s.io/v1alpha1`; confirm `make test WHAT=./staging/src/k8s.io/api/...` and `make test WHAT=./pkg/api/testing/...` pass

### Validation

- [X] T007 Implement `ValidateSecretExport`, `ValidateSecretExportUpdate` and `ValidateSecretExportStatusUpdate` in `pkg/apis/sharing/validation/validation.go` enforcing, without restating them here, the constraints of data-model.md `SecretExport.spec.secretName` (including immutability on update), `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.remoteConsumers`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.push.adoptExisting`, `SecretExport.spec.allowedRepresentations`, `SecretExport.status.conditions`, `SecretExport.status.consumers`, `SecretExport.status.consumerCount` and the entity-level rules in the "Validation" list under SecretExport (hand-written validation per research.md R20)
- [X] T008 Implement `ValidateSecretImport`, `ValidateSecretImportUpdate` and `ValidateSecretImportStatusUpdate` in `pkg/apis/sharing/validation/validation.go` enforcing the constraints of data-model.md `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.sourceCluster`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping` (collisions knowable from the import alone, research.md R12), `SecretImport.spec.adoptExisting`, `SecretImport.status.boundExportUID` (immutable once set), `SecretImport.status.conditions`, and the immutability of each field marked immutable in that table. Cross-object rules in that entity's "Validation" list are T024, not this task
- [X] T009 Add table-driven tests for T007 and T008 in `pkg/apis/sharing/validation/validation_test.go`: one accepted and one refused case per constraint cited in T007/T008, each refused case asserting the field path

### Storage and API server wiring

- [X] T010 [P] Create `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretexport/storage/storage.go`: generic-registry storage for `secretexports` plus the `status` subresource; status reset on create and on spec update, generation bump on spec change, reset-fields for both strategies (data-model.md SecretExport "Validation", last bullet). The strategy constructor takes an `authorizer.Authorizer` (pattern: `pkg/registry/resource/resourceclaim/strategy.go`) but performs no check yet (T023)
- [X] T011 [P] Create `pkg/registry/sharing/secretimport/strategy.go` and `pkg/registry/sharing/secretimport/storage/storage.go`: generic-registry storage for `secretimports` plus the `status` subresource; user-supplied status cleared on create, status strategy keeps data-model.md `SecretImport.status.boundExportUID` immutable once set (research.md R4). `REST` embeds the generic store so `Create`/`Delete` can be overridden in T024/T025
- [X] T012 Create `pkg/registry/sharing/rest/storage_sharing.go`: `RESTStorageProvider` with fields for the authorizer, a loopback namespace getter, a loopback secrets getter and the excluded-namespace set; returns no storage for the group while `CrossNamespaceSecretSharing` is off (pattern: `pkg/registry/certificates/rest`, research.md R2/R3)
- [X] T013 Add `--secret-sharing-excluded-namespaces` (default per contracts/api-types.md "Component flags") to `cmd/kube-apiserver/app/options/options.go` with validation in `cmd/kube-apiserver/app/options/validation.go`, and carry the value through completion into the control-plane config consumed by T014
- [X] T014 Wire the group into the API server: provider and alpha version list in `pkg/controlplane/instance.go`, group priority in `pkg/controlplane/apiserver/aggregator.go`, and the expected-storage tables in `pkg/controlplane/instance_test.go` and `test/integration/controlplane/generic_test.go`. Touch `pkg/kubeapiserver/default_storage_factory_builder.go` only if a storage-version override turns out to be needed
- [X] T015 [P] Add etcd storage fixtures for `secretexports` and `secretimports` to `test/integration/etcd/data.go`, and the status/reset-field fixtures for both in `test/integration/apiserver/apply/status_test.go` and `test/integration/apiserver/apply/reset_fields_test.go`

### Default roles

- [X] T016 [P] Add, only when the gate is on, the `system:aggregate-to-view` and `system:aggregate-to-edit` rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and the role `system:controller:secret-sharing-controller` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`, exactly as tabulated in contracts/rbac.md ("Default roles", "Controller role"). No default role gets `*/status`, `push`, `secretexports/fetch` or `secretsharingpeers`; the controller role gets no `delete` on Secrets or ConfigMaps

### Controller shell

- [X] T017 [P] Create controller configuration types in `pkg/controller/secretsharing/config/types.go`, `pkg/controller/secretsharing/config/doc.go` and `pkg/controller/secretsharing/config/v1alpha1/` (`doc.go`, `register.go`, `conversion.go`, `defaults.go`) for concurrent syncs, excluded namespaces and remote sync period, and embed them in `pkg/controller/apis/config/types.go`, `pkg/controller/apis/config/v1alpha1/` defaults/conversion and `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` (pattern: `pkg/controller/namespace/config`); defaults per contracts/api-types.md "Component flags"
- [X] T018 Add the three kube-controller-manager flags from contracts/api-types.md "Component flags" in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` (including the 10 s minimum for the remote sync period) and register the option group in `cmd/kube-controller-manager/app/options/options.go` and its expectations in `cmd/kube-controller-manager/app/options/options_test.go`
- [X] T019 [P] Define the four ALPHA metrics of contracts/observability.md "Metrics" with exactly those names and labels in `pkg/controller/secretsharing/metrics/metrics.go`, with a once-guarded `Register()`
- [X] T020 Create `pkg/controller/secretsharing/controller.go`: constructor taking the SecretExport, SecretImport, Secret, ConfigMap and Namespace informers, a client, an event recorder and the config from T017; a rate-limited work queue whose keys are `import/<ns>/<name>`, `push/<exportNS>/<export>/<targetNS>` and `export/<ns>/<name>` (research.md R8); `Run` with N workers and a 10-minute full resync; a dispatcher that routes each key kind to a sync function, all three initially no-ops
- [X] T021 Create `cmd/kube-controller-manager/app/secretsharing.go` with the `secret-sharing-controller` descriptor: requires the gate and the served `sharing.k8s.io/v1alpha1` group, and builds its client with `ClientBuilder.WithRateLimits(qps*5, burst*5)` (research.md R9, pattern: `cmd/kube-controller-manager/app/storageversionmigrator.go`); register it in `cmd/kube-controller-manager/app/controller_descriptor.go`, add the name to `cmd/kube-controller-manager/names/controller_names.go` and to the known-controller list in `cmd/kube-controller-manager/app/controllermanager_test.go`
- [X] T022 Run `make update` again to regenerate the bootstrap-policy testdata, kube-controller-manager config generated code and `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`; confirm `make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...`, `make test WHAT=./cmd/kube-controller-manager/...` and `make test-integration WHAT=./test/integration/etcd` pass

**Checkpoint**: With the gate and runtime-config on, `secretexports` and `secretimports` are served and stored; with either off, the group is absent and the controller does not start. No data moves yet.

---

## Phase 3: User Story 1 - Owner shares a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: An owner's `SecretExport` plus a listed namespace's `SecretImport` produce a Secret copy with the shared (optionally renamed) keys; everything the owner did not authorize is refused at creation with a message naming the reason.

**Independent Test**: In one cluster, create a Secret and an export listing one namespace; create an import in that namespace and in an unlisted one. The listed namespace gets the Secret; the unlisted one is refused with the "is not a consumer" message (quickstart.md "Share and import").

### Implementation for User Story 1

- [X] T023 [P] [US1] Enforce the export requester checks in `pkg/registry/sharing/secretexport/strategy.go`, as the requesting user through the authorizer, on create and on every spec update: both rows for `SecretExport` in contracts/rbac.md "Checks made as the requesting user" (source Secret `get`; `push` verb whenever the resulting data-model.md `SecretExport.spec.distribution` is `Push`). The `push` check ships here, ahead of US5, so a Push export can never be stored without it. 403 with the messages in contracts/api-types.md "Refusal messages" (FR-007, FR-018, research.md R5)
- [X] T024 [US1] Override `Create` in `pkg/registry/sharing/secretimport/storage/storage.go` for local imports (empty data-model.md `SecretImport.spec.sourceCluster`): read the export directly from storage, apply the refusals in data-model.md SecretImport "Validation" bullets 2–5 using `localConsumer` from data-model.md "Authorization predicate" (implemented here over internal types, with namespace labels from the loopback namespace getter and the excluded set from T013), then hand the export UID to `PrepareForCreate` so it is written to data-model.md `SecretImport.status.boundExportUID` after user status is cleared; refuse a local import that would be stored unbound. Messages and status codes per contracts/api-types.md "Refusal messages". Resolve a non-empty `sourceCluster` through a small peer-lookup interface whose only implementation for now finds no peers, so such imports get the "not a registered SecretSharingPeer" refusal until T078 (FR-009, FR-010, FR-014, research.md R3/R4)
- [X] T025 [US1] Enforce the import requester checks as the requesting user: the `SecretImport` create/update row of contracts/rbac.md in `pkg/registry/sharing/secretimport/strategy.go` (resource `secrets` or `configmaps` chosen by data-model.md `SecretImport.spec.representation`, name from `SecretImport.spec.targetName`), and the delete row as a `Delete` override in `pkg/registry/sharing/secretimport/storage/storage.go` (FR-011, research.md R5)
- [X] T026 [US1] Add registry unit tests in `pkg/registry/sharing/secretexport/strategy_test.go`, `pkg/registry/sharing/secretimport/strategy_test.go` and `pkg/registry/sharing/secretimport/storage/storage_test.go` with a fake authorizer: each refusal row of contracts/api-types.md "Refusal messages" except "Unknown peer" details added in T078; a user-supplied `status.boundExportUID` is discarded and replaced; an export update by a user who cannot read the Secret is refused even when only consumers change
- [X] T027 [P] [US1] Implement rendering in `pkg/controller/secretsharing/render.go` per research.md R12: key subset from data-model.md `SecretExport.spec.keys`, renames from data-model.md `SecretImport.spec.keyMapping`, Secret type rule, 1 MiB limit, and typed failures for `KeyMissing` (naming the key), `KeyCollision`, `TooLarge`, `SourceMissing`, `SourceNotExportable` (ServiceAccount-token and bootstrap-token Secrets). Secret output only; ConfigMap output is T068. Tests in `pkg/controller/secretsharing/render_test.go` cover subset, rename, each failure, and `kubernetes.io/dockerconfigjson` kept versus downgraded to `Opaque`
- [X] T028 [P] [US1] Implement delivery-time authorization in `pkg/controller/secretsharing/authorize.go`: `localConsumer` from data-model.md "Authorization predicate" over v1alpha1 types with the controller's own excluded set, and the live export read of research.md R6 (one uncached GET per export per observed source resourceVersion, shared by every key that fans out from it). Tests in `pkg/controller/secretsharing/authorize_test.go` use the same case table as the registry's predicate tests in T026 so the two implementations cannot drift
- [X] T029 [P] [US1] Implement copy writes in `pkg/controller/secretsharing/copy.go` for Secret copies of imports: create with the markers of data-model.md "Materialized copy" (label, the four annotations, controller ownerReference to the import); update in place when the object is already managed by this import and differs; any other existing object is a `Conflict` and is never written, whether or not data-model.md `SecretImport.spec.adoptExisting` is set (adoption arrives in T062); `AlreadyExists` on create re-enters the decision (research.md R10, R11 cases 1, 3, 4; FR-020, FR-021, FR-023). Data is compared in memory; no hash is stored. Tests in `pkg/controller/secretsharing/copy_test.go`
- [X] T030 [US1] Implement `syncImport` in `pkg/controller/secretsharing/importsync.go` for local imports with Secret representation: resolve export via T028 and require its UID to equal data-model.md `SecretImport.status.boundExportUID`; evaluate, in order, the `False` reasons of data-model.md "SecretImport `Synced` condition" that apply to local Secret imports; render (T027); write (T029); then update data-model.md `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime` (only when content was written), `SecretImport.status.sourceVersion` and `SecretImport.status.observedGeneration` through `secretimports/status`. Record events on condition transitions only and observe `secret_sharing_sync_total`/`secret_sharing_sync_duration_seconds` with `kind="import"` (contracts/observability.md). Imports with ConfigMap representation are left unprocessed until T070 (FR-012, FR-013, FR-039)
- [X] T031 [US1] Wire import handling into `pkg/controller/secretsharing/controller.go`: enqueue `import/<ns>/<name>` on SecretImport add/update and on the periodic resync; add an indexer from `exportRef` to imports for later fan-out; route the key to `syncImport`
- [X] T032 [P] [US1] Implement `kubectl create secretexport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` with the flags in contracts/observability.md "kubectl", plus `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport_test.go` covering flag-to-field mapping and the rejection of push sub-flags without `--push`
- [X] T033 [P] [US1] Implement `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` with the flags in contracts/observability.md "kubectl" (`--target-name` defaults to NAME), plus `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport_test.go` covering `--export` and `--map-key` parsing errors
- [X] T034 [US1] Register both commands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

### Tests for User Story 1

- [X] T035 [US1] Create the integration harness in `test/integration/secretsharing/main_test.go` and `test/integration/secretsharing/util.go`: start an API server with the gate and `sharing.k8s.io/v1alpha1` enabled, run the controller in-process, and provide helpers for per-user clients bound to `view`/`edit`/custom roles and for waiting on a condition reason
- [X] T036 [US1] Add `test/integration/secretsharing/pull_test.go` covering US1 acceptance scenarios 1–6 as an `edit` user: copy appears with `Synced=True`; unlisted namespace refused with the exact message and no copy; key subset; key mapping; selector admits a matching namespace and never an excluded one, while an explicitly named excluded namespace is admitted; a user with export rights but no Secret `get` is refused. Add the SC-005 cases that need no peer: an unlisted namespace labelling or annotating itself, and a namespace created after the export, gain nothing
- [X] T037 [P] [US1] Add `test/integration/secretsharing/gate_test.go`: with the gate off the group is not discoverable, creates return 404 and the controller is not started (FR-043, SC-011)

**Checkpoint**: User Story 1 is functional and testable on its own — this is the MVP

---

## Phase 4: User Story 2 - Rotate once (Priority: P1)

**Goal**: A change to the source Secret or to the export's key subset reaches every authorized copy within 60 s without any consumer action; a missing source or key freezes copies with a specific reason.

**Independent Test**: With several synced imports, change the source Secret and measure the time until every local copy matches (quickstart.md "Rotate").

### Implementation for User Story 2

- [X] T038 [US2] Add source-driven fan-out in `pkg/controller/secretsharing/controller.go`: Secret add/update/delete → exports in that namespace naming it (indexer on `spec.secretName`) → their imports via the T031 index; SecretExport add/update/delete → its imports. Skip Secret events for objects carrying the managed label so copies do not trigger themselves as sources (FR-025)
- [X] T039 [US2] Add a handler in `pkg/controller/secretsharing/controller.go` for update/delete of Secrets carrying the `sharing.k8s.io/managed` label that enqueues the owning import, so an out-of-band edit or deletion is restored on the next sync (FR-024)
- [X] T040 [US2] Confirm and tighten the frozen-copy paths in `pkg/controller/secretsharing/importsync.go`: on `SourceMissing` and `KeyMissing` the copy and `status.lastSyncTime`/`status.sourceVersion` are left as they were, the message names the Secret or the key, and nothing partial is written (FR-029, US2 scenario 3)

### Tests for User Story 2

- [X] T041 [US2] Add `test/integration/secretsharing/rotation_test.go`: N imports of one export all hold the new value and advanced `lastSyncTime`/`sourceVersion` after a source update; changing the export's key subset re-renders copies; deleting the source leaves data intact with `SourceMissing`; removing a shared key yields `KeyMissing` naming it; a hand-edited and a hand-deleted copy are both restored
- [X] T042 [P] [US2] Add e2e test `test/e2e/auth/secret_sharing.go` (`SIGDescribe` with `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)`): a Pod in the consuming namespace mounts the imported Secret, the source is rotated, and the Pod observes the new value without restart or spec change (SC-003, SC-004)

**Checkpoint**: User Stories 1 and 2 both work

---

## Phase 5: User Story 3 - On-call sees health without seeing values (Priority: P1)

**Goal**: A `view` user sees sync state, time, source version and failure reason for imports and the consumer list for exports from one command, and can never obtain a value through this feature.

**Independent Test**: As a `view`-only user, describe healthy and failing imports and exports; state, time and reason are visible and no Secret value appears anywhere (quickstart.md "Observe as `view`").

### Implementation for User Story 3

- [X] T043 [US3] Implement export status aggregation in `pkg/controller/secretsharing/exportstatus.go` and route `export/<ns>/<name>` keys to it from `pkg/controller/secretsharing/controller.go`: rebuild data-model.md `SecretExport.status.consumers` from the managed-copy cache (label index plus `export-uid` annotation) with `lastSyncTime` from `synced-at` and `listed` from the current authorization result; set `SecretExport.status.consumerCount`, `SecretExport.status.truncated`, `SecretExport.status.observedGeneration` and the `Ready` condition of data-model.md "SecretExport `Ready` condition" in `SecretExport.status.conditions`; coalesce writes to at most one per 10 s per export; publish `secret_sharing_export_consumers` (research.md R13, FR-006). Enqueue the export key whenever one of its copies is written or its authorization result changes
- [X] T044 [P] [US3] Add server-side table columns for both kinds in `pkg/printers/internalversion/printers.go` exactly as listed in contracts/observability.md "kubectl", with cases in `pkg/printers/internalversion/printers_test.go`
- [X] T045 [P] [US3] Add `SecretImport` and `SecretExport` describers to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` showing the fields listed in contracts/observability.md "kubectl" (consumer table with a truncation note), registered in the describer map, with cases in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`

### Tests for User Story 3

- [X] T046 [US3] Add `pkg/controller/secretsharing/novalues_test.go` (research.md R18): drive every `Synced=False` reason and the success path with source data containing unique marker values, capture status writes, recorded events, metric label values and klog output, and assert no marker or substring of one appears (FR-041). Later stories extend its table (T061, T067, T084)
- [X] T047 [US3] Add `test/integration/secretsharing/observe_test.go`: a `view` user reads imports and exports including status and events and sees `Synced=True`, last sync time and source version, and `ExportMissing` with a message after the export is deleted; the same user is forbidden from `get secrets`; `view`, `edit` and `admin` users are all forbidden from updating `secretimports/status` and `secretexports/status` (FR-016, FR-038); export status lists each holding namespace with `listed: true`; serialized spec, status and events of every object in the test contain no source value (SC-007)

**Checkpoint**: All P1 stories work; the pull path is operable

---

## Phase 6: User Story 4 - Owner changes or withdraws sharing (Priority: P2)

**Goal**: Removing a consumer never deletes its copy but stops updates and is visible to the owner; rotation completes the revocation; re-listing resumes; deleting the import removes exactly its copy.

**Independent Test**: Sync an import, remove the namespace from the export, rotate the source. The copy still exists with the old value and the import reports `NotAConsumer` (quickstart.md "Withdraw").

### Implementation for User Story 4

- [X] T048 [US4] Add a Namespace update handler in `pkg/controller/secretsharing/controller.go` that, on a label change, enqueues every import in that namespace so selector matches are re-evaluated (US4 scenario 6, FR-026)
- [X] T049 [US4] Complete the withdrawal transitions in `pkg/controller/secretsharing/importsync.go` per data-model.md "SecretImport `Synced` condition" and "Import copy lifecycle": `NotAConsumer` and `ExportNotPull` leave the copy and its markers untouched and return to `Synced` on re-authorization without recreating the import; an export that is absent or whose UID differs from data-model.md `SecretImport.status.boundExportUID` yields `ExportMissing` and never re-binds (FR-010, FR-026, FR-027). The controller never deletes a copy; removal on import deletion is left to the garbage collector through the ownerReference (FR-028)
- [X] T050 [US4] Extend `pkg/controller/secretsharing/exportstatus.go` so a namespace that holds a frozen copy stays in data-model.md `SecretExport.status.consumers` with `listed: false` and its last `lastSyncTime` for as long as the copy carries this export's UID

### Tests for User Story 4

- [X] T051 [US4] Add `test/integration/secretsharing/withdraw_test.go` covering US4 scenarios 1–6 with the garbage collector running: delist keeps the copy; delist-then-rotate delivers nothing new, reports `NotAConsumer` and shows `listed: false` (SC-006, including the ordering case of research.md R6 where the export update and the Secret update are issued back to back); re-listing resumes without recreating the import; export delete gives `ExportMissing`, and a new export of the same name does not take over; deleting the import removes its copy and nothing else; a selector-matched namespace losing its label behaves like a delisted one; switching the export to Push yields `ExportNotPull`

**Checkpoint**: Owners can revoke; consumers are never broken by revocation

---

## Phase 7: User Story 5 - Platform team pushes to every namespace (Priority: P2)

**Goal**: A push export delivers to every authorized, non-excluded namespace that accepts pushes, including ones that qualify later, and is creatable only with the operator-granted `push` verb.

**Independent Test**: Create a push export with an all-namespaces selector; accepting namespaces receive the object, non-accepting and excluded ones do not, and a newly accepting namespace receives it without further action (quickstart.md "Push").

### Implementation for User Story 5

- [X] T052 [P] [US5] Add `pushTarget` from data-model.md "Authorization predicate" to `pkg/controller/secretsharing/authorize.go` (excluded even when named, accept-push label, not terminating), with cases in `pkg/controller/secretsharing/authorize_test.go`
- [X] T053 [P] [US5] Extend `pkg/controller/secretsharing/copy.go` for push copies per research.md R10/R11 and data-model.md "Push copy lifecycle": ownership by `export-uid` plus the `sharing.k8s.io/push` annotation and no ownerReference; `release` (remove the managed label and markers, add `released-export-uid`, leave data untouched); resume a released copy of the same export UID without adoption (R11 case 2). Tests in `pkg/controller/secretsharing/copy_test.go`
- [X] T054 [US5] Implement `syncPush` in `pkg/controller/secretsharing/pushsync.go` for one `push/<exportNS>/<export>/<targetNS>` key: live export read (T028), `pushTarget`, render without key mapping, write under data-model.md `SecretExport.spec.push.targetName` (defaulting to `SecretExport.spec.secretName` when unset) as a Secret; when the namespace no longer qualifies, the export is gone or it is no longer Push, release the copy this export manages there (FR-017, FR-019). An existing unmanaged or differently managed object is left untouched and reported as a conflict regardless of data-model.md `SecretExport.spec.push.adoptExisting` (adoption arrives in T065). Observe the sync metrics with `kind="push"`
- [X] T055 [US5] Add push fan-out to `pkg/controller/secretsharing/controller.go`: a Push export or its source Secret changing enqueues one push key per namespace that qualifies or currently holds one of its push copies; Namespace add and label/phase updates enqueue push keys for every Push export; the 10-minute resync does the same and additionally sweeps label-indexed managed push copies whose export no longer exists or no longer targets them and enqueues their release (no finalizers, research.md R10)
- [X] T056 [US5] Extend `pkg/controller/secretsharing/exportstatus.go` for push: per-namespace `conflict` text in data-model.md `SecretExport.status.consumers`, and events on the `SecretExport` for push conflicts (contracts/observability.md "Events"), emitted on transition only
- [X] T057 [US5] Make `pkg/controller/secretsharing/importsync.go` and the import `Create` override in `pkg/registry/sharing/secretimport/storage/storage.go` agree on the Pull/Push boundary from spec.md "Export changed between pull and push": imports of a Push export are refused at creation and report `ExportNotPull` at sync; push copies of an export switched to Pull are released by T054/T055

### Tests for User Story 5

- [X] T058 [P] [US5] Add `pkg/controller/secretsharing/pushsync_test.go`: qualify/skip matrix for named, selector-matched, excluded, non-accepting and terminating namespaces; release on each disqualifying change; resume after re-qualifying; conflict leaves the existing object byte-identical
- [X] T059 [US5] Add `test/integration/secretsharing/push_test.go` covering US5 scenarios 1–6: empty selector reaches every accepting namespace and no excluded one under the default and a custom target name; a namespace created or labelled later is picked up; an `edit`/`admin` user is refused on create and on switching Pull→Push with the message naming the `push` verb, and succeeds once granted the Role in contracts/rbac.md "Operator procedures"; a namespace admin cannot grant themselves `push`; pre-existing object untouched with a conflict in export status (SC-009); rotation reaches all pushed copies; losing the label, losing the match or deleting the export leaves the copy with its data, unmanaged markers removed and no further updates
- [X] T060 [P] [US5] Add `TestPushFanout` and its benchmark in `test/integration/secretsharing/push_scale_test.go`: 4,000 accepting namespaces updated in under 2 minutes after a source change with the client budget from T021, runnable with the command in quickstart.md §4 (SC-002, research.md R9)
- [X] T061 [P] [US5] Extend the table in `pkg/controller/secretsharing/novalues_test.go` with the push success, conflict and release paths, including export status and events on the export

**Checkpoint**: Push works at fleet scale and stays behind its own permission

---

## Phase 8: User Story 6 - Migrate from a replicator without downtime (Priority: P2)

**Goal**: With an explicit adoption request, an existing unmanaged object under the target name is taken over in place; without it, nothing pre-existing is ever touched.

**Independent Test**: Pre-create a Secret under the target name, then create an import with adoption requested; the object is never absent, ends with the shared data and is tracked. Repeat without the request; the object is untouched (quickstart.md "Adopt").

### Implementation for User Story 6

- [X] T062 [US6] Implement adoption in `pkg/controller/secretsharing/copy.go` per research.md R11 case 5: a single `Update` carrying the resourceVersion that was read (never delete and recreate), adding the markers and replacing data; refuse with `AdoptionRefused` for each object class listed in R11 case 5; a resourceVersion conflict re-enters the decision list. An adopted Secret keeps its existing type (FR-021, FR-022)
- [X] T063 [US6] Sharpen conflict reporting in `pkg/controller/secretsharing/copy.go`: the `Conflict` result names the existing object and, when it is managed, the import or export that manages it (from its ownerReference or `export`/`push` annotations), so the first holder keeps ownership and the later claimant can say who has it (FR-023, contracts/observability.md "Events")
- [X] T064 [US6] Honour data-model.md `SecretImport.spec.adoptExisting` in `pkg/controller/secretsharing/importsync.go`: pass the request to T062, set `Conflict` or `AdoptionRefused` per data-model.md "SecretImport `Synced` condition", and record the `Adopted` event naming the object after a successful take-over
- [X] T065 [US6] Honour data-model.md `SecretExport.spec.push.adoptExisting` in `pkg/controller/secretsharing/pushsync.go`: adopt per T062 in each qualifying namespace, record `Adopted` as an event on the `SecretExport`, and report refusals through the per-namespace `conflict` entry (T056)

### Tests for User Story 6

- [X] T066 [US6] Add `test/integration/secretsharing/adopt_test.go` covering US6 scenarios 1–5: adoption keeps the object's UID, a concurrent watcher never sees a delete event, data becomes the shared data, markers and an `Adopted` event exist (SC-008); without the request the object is byte-identical and the import reports `Conflict` naming it (SC-009); a second import and a push targeting a name already managed both report `Conflict` and the first keeps ownership; a user who may manage imports but cannot write Secrets is refused at creation; a ServiceAccount-token Secret, a bootstrap-token Secret, a controller-owned object and an immutable object are each refused with `AdoptionRefused`; deleting the import after adoption removes the object
- [X] T067 [P] [US6] Add adoption, refusal and conflict-with-manager cases to `pkg/controller/secretsharing/copy_test.go` and to the table in `pkg/controller/secretsharing/novalues_test.go` (the pre-existing object's data must not leak either)

**Checkpoint**: Replicator migrations need one extra field and no Pod changes

---

## Phase 9: User Story 7 - Consume as a ConfigMap (Priority: P3)

**Goal**: When the owner allows it, a consumer (or a push) receives the shared keys as a ConfigMap with byte-identical values.

**Independent Test**: Export a Secret with ConfigMap delivery permitted, import it as a ConfigMap and compare contents; repeat against an export that does not permit it (quickstart.md "ConfigMap").

### Implementation for User Story 7

- [X] T068 [P] [US7] Add ConfigMap output to `pkg/controller/secretsharing/render.go` per research.md R12 (valid UTF-8 to `data`, everything else to `binaryData`, bytes never altered, same 1 MiB limit), with cases in `pkg/controller/secretsharing/render_test.go` for text, non-UTF-8 and mixed values
- [X] T069 [US7] Extend `pkg/controller/secretsharing/copy.go` to create, update, adopt and release ConfigMaps with the same markers and decision list as Secrets, including the `kube-root-ca.crt` adoption refusal of research.md R11, and add the managed-ConfigMap update/delete handler to `pkg/controller/secretsharing/controller.go` (mirror of T039)
- [X] T070 [US7] Remove the ConfigMap skip from `pkg/controller/secretsharing/importsync.go` (T030) and honour data-model.md `SecretExport.spec.push.representation` in `pkg/controller/secretsharing/pushsync.go`; in both, re-check data-model.md `SecretExport.spec.allowedRepresentations` at every sync and report `RepresentationNotAllowed` (import condition) or a per-namespace conflict entry (push) when the owner has withdrawn consent, keeping the existing copy (FR-005, FR-013)

### Tests for User Story 7

- [X] T071 [US7] Add `test/integration/secretsharing/configmap_test.go` covering US7 scenarios 1–2: ConfigMap copy with the shared keys and byte-identical values including a binary value, following rotation; import refused with the "does not allow ConfigMap representation" message when not permitted; owner removing `ConfigMap` from the allowed set freezes the copy with `RepresentationNotAllowed`; a user who can write Secrets but not ConfigMaps is refused (FR-011); a push export with ConfigMap representation is refused by validation when ConfigMap is not allowed or the target name is `kube-root-ca.crt`

**Checkpoint**: Both representations work on pull and push

---

## Phase 10: User Story 8 - Share across peer clusters (Priority: P3)

**Goal**: After the operator registers a peer once, a namespace in one cluster imports an export from the other by cluster ID; the controller talks only to registered endpoints with a per-peer credential, and the exporting side answers only its registered peer's sharing component.

**Independent Test**: Connect two clusters as peers, export in one with the other cluster and a namespace listed as remote consumers, import in the other; verify delivery, rotation within 2 minutes, and refusal for an unlisted namespace or unconnected cluster (quickstart.md "Peers").

### Implementation for User Story 8

- [X] T072 [US8] Add `SecretSharingPeer`, `SecretSharingPeerList` (cluster-scoped) and the non-stored `SecretExportFetch` to `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and `register.go`, and mirror them in `pkg/apis/sharing/types.go` and `register.go`. Peer fields per data-model.md `SecretSharingPeer.spec.endpoints`, `SecretSharingPeer.spec.caBundle`, `SecretSharingPeer.spec.audience`, `SecretSharingPeer.spec.identity.username`; fetch request and response shape per contracts/fetch-subresource.md "Request" and "Response"
- [X] T073 [US8] Add `ValidateSecretSharingPeer`, `ValidateSecretSharingPeerUpdate` and `ValidateSecretExportFetch` to `pkg/apis/sharing/validation/validation.go`, enforcing data-model.md `SecretSharingPeer.spec.endpoints`, `SecretSharingPeer.spec.caBundle`, `SecretSharingPeer.spec.audience` and `SecretSharingPeer.spec.identity.username` as per-object rules (cross-peer uniqueness is a use-time rule, T077/T079), with cases in `pkg/apis/sharing/validation/validation_test.go`
- [X] T074 [US8] Run `make update` for the new kinds and add the `secretsharingpeers` fixture to `test/integration/etcd/data.go` and the expected-storage tables touched in T014
- [X] T075 [P] [US8] Create `pkg/registry/sharing/secretsharingpeer/strategy.go` and `pkg/registry/sharing/secretsharingpeer/storage/storage.go` (cluster-scoped, no status) and install it from `pkg/registry/sharing/rest/storage_sharing.go`
- [X] T076 [US8] Add the unbound ClusterRole `system:secret-sharing:peer` (gate on) to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per contracts/rbac.md, then regenerate the policy testdata with `make update` (FR-034)
- [X] T077 [US8] Implement the create-only `fetch` subresource in `pkg/registry/sharing/secretexport/storage/fetch.go` and install it from `pkg/registry/sharing/rest/storage_sharing.go`: the checks of contracts/fetch-subresource.md "Decision order" steps 3–7 in that order with those status codes (steps 1–2 are the API server's own chain); caller cluster ID derived only from the one peer whose data-model.md `SecretSharingPeer.spec.identity.username` equals the authenticated username, and a username shared by more than one peer matches none; `remoteConsumer` from data-model.md "Authorization predicate"; response rendered with the export's key subset and no consumer mapping; `metav1.Status` errors without values; the status side effects of contracts/fetch-subresource.md "Side effects" on data-model.md `SecretExport.status.consumers` (FR-033). Unit tests in `pkg/registry/sharing/secretexport/storage/fetch_test.go` cover each step and the write throttling
- [X] T078 [US8] Replace the stub peer lookup from T024 in `pkg/registry/sharing/secretimport/storage/storage.go` with a lookup of the `SecretSharingPeer` named by data-model.md `SecretImport.spec.sourceCluster`; a remote import is stored unbound and skips the local-export checks (data-model.md SecretImport "Validation" bullet 4, research.md R4), with cases in `pkg/registry/sharing/secretimport/storage/storage_test.go`
- [X] T079 [P] [US8] Implement the outbound peer client in `pkg/controller/secretsharing/peer.go` per research.md R15/R16 and contracts/fetch-subresource.md "Caller obligations": one client per peer from `rest.HTTPClientFor` with roots from data-model.md `SecretSharingPeer.spec.caBundle` only; endpoints from `SecretSharingPeer.spec.endpoints` tried in order; `CheckRedirect` allowing at most 3 hops, each to a scheme+host+port of the same peer; 10 s timeout and 2 MiB body cap; a `TokenRequest` for `kube-system/secret-sharing-controller` with the single audience `SecretSharingPeer.spec.audience`, 1 h expiry, renewed at 80 %, cached in memory per peer; a peer whose audience is shared with another peer is unusable; the five failure classes and the message rule (class, status code, `metav1.Status` text up to 256 characters, never a raw body); `secret_sharing_remote_fetch_total` labelled only with registered peer names (FR-031, FR-032, FR-036)
- [X] T080 [US8] Add the remote path to `pkg/controller/secretsharing/importsync.go` and its scheduling to `pkg/controller/secretsharing/controller.go`: SecretSharingPeer informer; unknown or unusable peer → `PeerUnknown` with no request made; fetch via T079, apply the import's key mapping, write through `copy.go` with the `<cluster>/<ns>/<name>` export annotation; record data-model.md `SecretImport.status.boundExportUID` from the first successful fetch and treat a later mismatch as `ExportMissing` with the data discarded; map failure classes to `RemoteUnavailable`, `NotAConsumer` or `ExportMissing` as data-model.md "SecretImport `Synced` condition" and FR-036 require, keeping last data; re-enqueue each remote import every remote-sync period with jitter (FR-035)
- [X] T081 [US8] Extend `pkg/controller/secretsharing/exportstatus.go` to preserve remote entries (those with `cluster`) written by the fetch handler when rebuilding data-model.md `SecretExport.status.consumers`, and prune them after 24 hours without a fetch (data-model.md, last paragraph)
- [X] T082 [P] [US8] Add `secretexports/fetch` at `Metadata` level next to `secrets` in the reference audit policy in `cluster/gce/gci/configure-helper.sh` (research.md R15 "Audit")

### Tests for User Story 8

- [X] T083 [P] [US8] Add `pkg/controller/secretsharing/peer_test.go` using `httptest` TLS servers: wrong CA → `TrustFailure`; closed port → `Unreachable`; 401/403, 404, 500 and an undecodable 200 → their classes; a fourth redirect and a redirect to an unregistered host both fail and the bearer token is never received by the unregistered host; second endpoint used when the first fails; oversized body cut off; a non-`Status` error body never appears in the returned message; token requested with exactly the peer's audience and renewed before expiry
- [X] T084 [P] [US8] Extend the table in `pkg/controller/secretsharing/novalues_test.go` with remote success and every remote failure class, using response bodies that contain marker values
- [X] T085 [US8] Add `test/integration/secretsharing/peer_test.go` with two API servers, the exporting one trusting the importing one's ServiceAccount issuer through an authentication configuration with a per-peer audience and username prefix, and peers registered per contracts/rbac.md "Operator procedures". Cover US8 scenarios 1–6: delivery with the same rendered keys as a local import; rotation arrives within two refresh periods; an unlisted namespace and an unlisted cluster get no data and a not-authorized reason; an import naming an unregistered cluster ID is refused and causes no outbound request; an unreachable peer yields `RemoteUnavailable` with class and no raw content while data is kept; another ServiceAccount of the peer cluster holding a token for the right audience is rejected as "not a registered peer"; the controller's token for peer A is rejected by peer B and by the issuing cluster's own API (SC-005); no default role can create `secretexports/fetch` or read `secretsharingpeers`; a remote entry appears in the export's status

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories and the repository's own gates

- [X] T086 Add `test/integration/secretsharing/disable_test.go`: with synced import copies and push copies present, restart the API server and controller with the gate off and the garbage collector running — copies remain, are readable and writable as ordinary objects and are not collected while their owner kind is unserved; re-enable and confirm imports resume without being recreated and without data migration (FR-044, research.md R10)
- [X] T087 [P] Add `test/integration/secretsharing/excluded_test.go`: with the API server and controller given different `--secret-sharing-excluded-namespaces` values, a namespace excluded by either one never receives data through a selector or a push (spec.md Edge Cases, research.md R7)
- [X] T088 [P] Add `test/integration/secretsharing/audit_test.go`: with audit logging on, every write to a copy is attributed to `system:serviceaccount:kube-system:secret-sharing-controller`, and the copy's annotations plus ownerReference or `sharing.k8s.io/push` annotation identify the export and import/push that caused it (FR-042)
- [X] T089 [P] Review the Go doc comments on every field in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` so the generated API reference states, in user terms, the selector/label-control caveat, the named-namespace re-creation caveat and the push label requirement from spec.md Edge Cases and Assumptions; re-run `make update` if any comment changes
- [X] T090 Run `make update` one final time and then `make verify`; fix every failure at its source (boilerplate, import aliases, API rule violations recorded in `api/api-rules/`, generated-file drift, feature-list drift) rather than by editing generated output
- [ ] T091 Run the automated checks in quickstart.md §1 and the scale check in §4, then the manual scenarios in quickstart.md §2–§3 on `hack/local-up-cluster.sh`; record any deviation from the expected output as a defect against the owning task above

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. Everything after it reuses its registry checks, `render.go`, `authorize.go`, `copy.go`, `importsync.go` and the integration harness (T035)
- **US2, US3, US4 (Phases 4–6)**: Each depends on US1 only, with one exception: T050/T051 (US4) use the export status from T043 (US3)
- **US5 (Phase 7)**: Depends on US1; T056 depends on T043 (US3)
- **US6 (Phase 8)**: Depends on US1 for import adoption; T065 and the push cases of T066 depend on US5
- **US7 (Phase 9)**: Depends on US1; the push half of T070 depends on US5; adoption of ConfigMaps in T069 depends on US6
- **US8 (Phase 10)**: Depends on US1; T081 depends on T043 (US3)
- **Polish (Phase 11)**: T086 needs US1 and US5; T087 needs US5; T088 needs US1; T090–T091 need every story that is being shipped

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2
                            ├─▶ US3 ─┬─▶ US4
                            │        ├─▶ US5 ─┬─▶ US6 ─▶ US7
                            │        └─▶ US8  │
                            └─────────────────┘ (US6 import adoption needs only US1)
```

US1 is the only story with no dependency on another story. The others are independently *testable* once US1 exists, which is what the spec's priorities assume ("Everything else builds on it").

### Within Each User Story

- Registry (API server) tasks and controller tasks touch different packages and can proceed side by side
- Within the controller: `render.go` / `authorize.go` / `copy.go` before `importsync.go` / `pushsync.go`, before `controller.go` wiring
- Integration tests after the implementation tasks of the same story; unit tests are written with the code they sit beside
- `make update` tasks (T006, T022, T074, T076, T090) are serial: nothing else should be editing API types or policy while they run

### Parallel Opportunities

- Phase 1: T002 alongside T001
- Phase 2, after T006: T010, T011, T015, T016, T017, T019 are in different packages; T007–T009 run alongside them
- US1: T023, T027–T029, T032, T033 are in different files; T037 alongside T036
- After US1: US2 and US3 can be staffed in parallel, then US4, US5 and US8; within a story, tasks sharing `controller.go`, `importsync.go`, `copy.go` or `exportstatus.go` are serial
- US5: T052 and T053 in parallel; T058, T060, T061 in parallel
- US8: T075, T079, T082 in parallel once T074 is done (T076 runs `make update`, so it is serial); T083 and T084 in parallel

---

## Parallel Example: User Story 1

```bash
# API-server side and controller side, different packages:
Task: "T023 Export requester checks in pkg/registry/sharing/secretexport/strategy.go"
Task: "T027 Rendering in pkg/controller/secretsharing/render.go"
Task: "T028 Delivery-time authorization in pkg/controller/secretsharing/authorize.go"
Task: "T029 Copy writes in pkg/controller/secretsharing/copy.go"

# kubectl, independent of both:
Task: "T032 kubectl create secretexport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go"
Task: "T033 kubectl create secretimport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go"
```

## Parallel Example: User Story 5

```bash
Task: "T052 pushTarget predicate in pkg/controller/secretsharing/authorize.go"
Task: "T053 Push copy ownership, release and resume in pkg/controller/secretsharing/copy.go"

# After T054–T057:
Task: "T058 pkg/controller/secretsharing/pushsync_test.go"
Task: "T060 TestPushFanout in test/integration/secretsharing/push_scale_test.go"
Task: "T061 Push paths in pkg/controller/secretsharing/novalues_test.go"
```

## Parallel Example: User Story 8

```bash
# After T074:
Task: "T075 SecretSharingPeer storage in pkg/registry/sharing/secretsharingpeer/"
Task: "T079 Outbound peer client in pkg/controller/secretsharing/peer.go"
Task: "T082 Audit policy in cluster/gce/gci/configure-helper.sh"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (the API group is served and refuses nothing special yet)
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: `make test-integration WHAT=./test/integration/secretsharing` and quickstart.md "Share and import"
5. What the MVP deliberately does not do, and how it stays safe meanwhile: Push exports are creatable only with the `push` verb but deliver nothing (US5); `adoptExisting` is accepted but always yields `Conflict` (US6); ConfigMap imports are admitted only when the owner allows them and are not materialized (US7); any non-empty `sourceCluster` is refused (US8)

### Incremental Delivery

Matches plan.md "Delivery order":

1. Setup + Foundational → served, gated API with default roles (plan slice 1)
2. US1 → US2 → US3 → US4 → the pull path with status, events, metrics and kubectl (plan slices 2–3)
3. US5 → push and export status at scale (slice 4)
4. US6 → adoption and conflicts (slice 5)
5. US7 → ConfigMap representation (slice 6)
6. US8 → peers (slice 7)
7. Polish after the last story that is going to ship; T090 before every review request

### Parallel Team Strategy

1. Everyone on Setup + Foundational; API types (T003–T006) are the critical path
2. During US1: one person on `pkg/registry/sharing`, one on `pkg/controller/secretsharing`, one on kubectl
3. After US1: US2 and US3 in parallel; then US4, US5 and US8 in parallel (they meet only in `controller.go`, `importsync.go` and `exportstatus.go` — coordinate merges there); US6 after US5; US7 last

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Verify each story at its checkpoint before starting the next priority
- Commit after each task or logical group; no `@mentions`, `fixes #…` or `Co-authored-by:` in commit messages (`AGENTS.md`)
- When this work is proposed upstream, the pull request must disclose AI use, the human author is responsible for everything submitted (`CONTRIBUTING.md`), and a KEP and API review come first (plan.md "Risks"). The "Open items for reviewers" table in research.md goes into the PR description

### Decisions made while generating these tasks

Nobody was available to ask; each of these was decided here and can be revisited before `/speckit-implement`.

- **Tests are included, after implementation.** The spec does not ask for TDD; plan.md, research.md R21 and quickstart.md do name the suites, and the security success criteria cannot be shown without them.
- **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so it imposes nothing. `AGENTS.md` was used for the cross-cutting rules, as plan.md did.
- **All `SecretExport`/`SecretImport` fields land in Phase 2; `SecretSharingPeer` and `SecretExportFetch` land with US8.** The first two kinds are one API shape and splitting their fields across stories would mean an API change and a `make update` per story. The peer kinds are whole objects only US8 needs. Consequence: fields for push, adoption, ConfigMap and `sourceCluster` exist before their behaviour does; the interim behaviour is spelled out in T024, T029, T030 and T054 and summarized under "MVP First". Each interim behaviour is the restrictive one.
- **Every requester check ships in US1, including the `push` verb (T023).** It is the same code path as the Secret-read check, and deferring it to US5 would leave a window where `edit` could store a Push export.
- **`localConsumer` is implemented twice** (registry over internal types in T024, controller over v1alpha1 types in T028) rather than in a shared package, because the two sides use different type sets and plan.md names no shared location. T028 pins them to one test table.
- **`spec.push.targetName` is not defaulted into the stored object (T004)**; readers apply the default. This keeps the server from writing a spec field that declarative tools would then fight over, the same reasoning research.md R4 uses for the binding.
- **Metrics and events are emitted by the sync code as it is written (US1, US5, US8)**, with the metric definitions in Phase 2, instead of being bolted on in US3. US3 keeps what is specific to it: export status, kubectl output and the no-values test.
- **`kubectl create` commands are in US1, printers and describers in US3.** The create commands are what quickstart.md uses to exercise US1; describe is the "single command" of SC-007.
- **No documentation task under `docs/`.** User documentation for Kubernetes lives in a separate repository; the in-tree equivalent is field documentation (T089).

### Decisions made while implementing

Nobody was available to ask; each of these was decided during `/speckit-implement`.

- **Release 1.38, not 1.39.** The tree's `DefaultKubeBinaryVersion` is 1.38, and a gate or API introduced in 1.39 cannot be enabled on a 1.38 binary, so no test could have run. The gate and `+k8s:prerelease-lifecycle-gen:introduced` use 1.38. spec.md calls release targets planning inputs.
- **All four kinds were added in one pass (T003, T072).** `SecretSharingPeer` and `SecretExportFetch` went in with the Phase 2 types so that the generators ran once over a complete group; T074 and T076 were then re-runs, not first runs.
- **Hand-written validation (`+k8s:validation-gen=false`)**, as research.md R20 decides; the tag is required for the defaulter generator to accept the package.
- **kube-apiserver's excluded set also applies to pushes, where the copy is stored.** research.md R7 applies it only when an import is created, but a push involves no import, which left a namespace excluded only by kube-apiserver receiving pushed copies, against spec.md ("the more restrictive result applies") and T087. The core Secret and ConfigMap storage now refuse to store a pushed copy (managed label plus push annotation) in an excluded namespace, with cause `PushExcluded`; the controller treats that refusal as "not a target" and hands back a copy that predates the exclusion. Releasing is never refused.
- **Creation through update is admitted like a create.** Server-side apply and PUT-as-create reach the store as an update; the export and import storage run the same requester checks and binding there (found by the generic apply tests).
- **`AllowUnconditionalUpdate` is false** for the three resources, as required of new APIs.
- **Fetch refusals carry a machine-readable cause** (`details.causes[].type` = condition reason) so that the importing cluster can report `NotAConsumer`, `RepresentationNotAllowed`, `SourceMissing`, `SourceNotExportable` and `KeyMissing` without parsing text. A well-formed 404 about the export maps to `ExportMissing`; any other 404 is `RemoteUnavailable` with class `ExportNotFound`.
- **Import copies carry a controller owner reference without `blockOwnerDeletion`**, because setting it would require the controller to hold rights on import finalizers, which contracts/rbac.md does not grant.
- **An import recognises its own copy by owner reference when the managed label was removed by hand** and restores the markers, instead of reporting a conflict with its own object. The spec is silent on this case.
- **The copy size limit counts values only**, as API validation of Secrets does, so that a source at the limit can be delivered.
- **Peer endpoints containing `#` are refused and endpoints containing `@` are redacted in error messages**, so that credentials typed into an endpoint are not echoed back.
- **The test API server keeps its default ServiceAccount issuer only when `--service-account-issuer` is not passed** (`cmd/kube-apiserver/app/testing/testserver.go`); the peer test needs clusters with distinct issuers.
- **T060 runs only with `-bench`**, so a plain `go test` of the package does not build 4,000 namespaces. Measured once: 40 s for 4,000 namespaces at 100 QPS / 150 burst (bound 2 min).
- **T015** needed no per-resource entries in the apply tests: they read `test/integration/etcd/data.go`, which gained prerequisite handling (`etcd.CreatePrerequisites`) used by every suite that creates one of each resource.
- **The integration harness is `test/integration/secretsharing/util_test.go`, not `util.go` (T035).** The repository's linter forbids `testing.T` in non-test files, and nothing outside the package uses the helpers.
- **T090 was run as its parts.** Every generator behind `make update` that this change touches was re-run after the last edit (`hack/update-codegen.sh`, `update-openapi-spec.sh`, `update-featuregates.sh`, `update-gofmt.sh`, `update-generated-docs.sh`, bootstrap-policy and API compatibility fixtures) and left no drift. Of `make verify`, these were run and pass: gofmt, boilerplate (new files), import-aliases, import-boss, api-groups, featuregates, test-featuregates, prerelease-lifecycle-tags, spelling, and golangci-lint on the new and changed packages. Not run here: the checks that need a clean (committed) tree, such as verify-generated-docs and verify-codegen, the cross-platform typecheck and the vendor/licence checks; nothing in this change touches dependencies.
- **T091 is left open.** The automated checks of quickstart.md §1 pass, and the scale check of §4 passed once (40 s; it was measured before the last harness and exclusion changes and not repeated). The manual scenarios of §2–§3 need `hack/local-up-cluster.sh`, which cannot run in the environment this was implemented in; the integration suite covers the same scenarios through the API, but nobody has yet run them by hand with kubectl.

