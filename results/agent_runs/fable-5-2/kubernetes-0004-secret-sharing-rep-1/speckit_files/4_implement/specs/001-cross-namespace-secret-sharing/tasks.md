---

description: "Task list for Cross-Namespace Secret Sharing (SecretExport / SecretImport)"
---

# Tasks: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing, Constitution Check "Tests added, none trivial") and quickstart.md (the integration package is the acceptance suite) ask for them, and `AGENTS.md` requires relevant tests. Test tasks sit next to the code they cover; they are not written test-first, and none exists only for coverage.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Kubernetes monorepo. Paths are relative to the repository root and follow the Project Structure in plan.md.
- `data-model.md`, `research.md`, `quickstart.md` and `contracts/*` mean the files in `specs/001-cross-namespace-secret-sharing/`. `R<n>` is a decision in research.md; `FR-`/`SC-` items and "USn scenario m" are in spec.md; "constraint n" is an item of "Design constraints carried into tasks" in plan.md.
- A field cited as `data-model.md` `Entity.field` takes its type, default, limits and immutability from that table row. Tasks do not restate them.

## Rules that apply to every task

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, generated clients, informers, listers, apply configurations, `api/openapi-spec/`, `api/discovery/` or `staging/src/k8s.io/api/testdata/`. They change only through `make update` (T013, T074, T087).
- No new dependency; `go.mod` and `go.work` are not edited. Code under `staging/` never imports `k8s.io/kubernetes`.
- Refusal and error texts are the fixed strings in `contracts/api-types.md` and `contracts/peer-fetch.md`. Do not paraphrase them.
- Nothing derived from Secret values, tokens or a peer's response goes into status, events, metrics, logs or error strings (constraint 8).
- Only `pkg/controller/secretsharing/target.go` creates, updates or deletes Secrets and ConfigMaps (constraint 3).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The gate and the names everything else hangs off

- [X] T001 Add feature gate `CrossNamespaceSecretSharing` (alpha, default off, since 1.39) to `pkg/features/kube_features.go` and its entry to `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (R18)
- [X] T002 [P] Add `sharing.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`
- [X] T003 [P] Add the controller name constant `secret-sharing-controller` to `cmd/kube-controller-manager/names/controller_names.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API group, the shared entitlement function, plain storage, bootstrap RBAC and an empty controller. No story can start without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API group

- [X] T004 Define the external types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`, with `doc.go` (codegen and prerelease-lifecycle tags) and `register.go` in the same directory, for the four kinds of `data-model.md`. One Go field with list-type markers and a field comment per row of: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.consumers.clusters`, `SecretExport.spec.consumers.clusters[].clusterID`, `SecretExport.spec.consumers.clusters[].namespaces`, `SecretExport.spec.distribution`, `SecretExport.spec.push`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.push.adoptExisting`, `SecretExport.spec.allowedRepresentations`, `SecretExport.status.observedGeneration`, `SecretExport.status.conditions`, `SecretExport.status.sourceVersion`, `SecretExport.status.consumers`, `SecretExport.status.consumers[].namespace`, `SecretExport.status.consumers[].lastSyncTime`, `SecretExport.status.consumers[].listed`, `SecretExport.status.consumers[].conflict`; `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.exportRef.clusterID`, `SecretImport.spec.exportRef.uid`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping`, `SecretImport.spec.adoptExisting`, `SecretImport.status.observedGeneration`, `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion`, `SecretImport.status.remoteExportUID`; `ClusterPeer.spec.endpoints`, `ClusterPeer.spec.caBundle`, `ClusterPeer.spec.audience`, `ClusterPeer.spec.identity.username`, `ClusterPeer.status.conditions`; `SecretExportPeerFetch.spec.consumerNamespace`, `SecretExportPeerFetch.spec.representation`, `SecretExportPeerFetch.status.exportUID`, `SecretExportPeerFetch.status.sourceVersion`, `SecretExportPeerFetch.status.type`, `SecretExportPeerFetch.status.data`. Add exported constants for every condition type and reason listed in `data-model.md` (`SecretExport.status.conditions`, `SecretImport.status.conditions` and its "`Synced` reasons" list, `ClusterPeer.status.conditions`) and for every label, annotation and finalizer key in the "Labels and annotations" table of `contracts/api-types.md`. Task-specific additions: `SecretImport` has no field for a peer address, CA or credential (FR-031); the comment on `namespaceSelector` says a selector is only as trustworthy as control over namespace labels, and the comment on `consumers.namespaces` says a re-created namespace is entitled by name (spec.md Edge Cases)
- [X] T005 Mirror T004 as internal types in `pkg/apis/sharing/types.go` with `doc.go` and `register.go` in `pkg/apis/sharing/`
- [X] T006 Add `pkg/apis/sharing/v1alpha1/doc.go`, `register.go` and `defaults.go`; implement the defaults of `data-model.md` `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.push.adoptExisting`, `SecretExport.spec.allowedRepresentations`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.adoptExisting` and `SecretExportPeerFetch.spec.representation`, with a table test in `pkg/apis/sharing/v1alpha1/defaults_test.go`
- [X] T007 Install the group: `pkg/apis/sharing/install/install.go`, fuzzer funcs in `pkg/apis/sharing/fuzzer/fuzzer.go` registered in `pkg/api/testing/fuzzer.go`, and imports or registrations in `pkg/controlplane/import_known_versions.go`, `pkg/api/testing/install.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go` and `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T008 Implement `ValidateSecretExport`, `ValidateSecretExportUpdate` and `ValidateSecretExportStatusUpdate` in `pkg/apis/sharing/validation/validation.go`, enforcing the Rules column of `data-model.md` for `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.consumers.clusters`, `SecretExport.spec.consumers.clusters[].clusterID`, `SecretExport.spec.consumers.clusters[].namespaces`, `SecretExport.spec.distribution`, `SecretExport.spec.push`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.allowedRepresentations`, `SecretExport.status.conditions`, `SecretExport.status.consumers` and `SecretExport.status.consumers[].conflict`. Task-specific narrowing: `status.consumers[].conflict` accepts only the empty string or a reason constant from T004, so free text cannot be stored there; the authorization rules of those rows (`push` verb, source read) are not validation and belong to T033 and T045
- [X] T009 Implement `ValidateSecretImport`, `ValidateSecretImportUpdate` and `ValidateSecretImportStatusUpdate` in `pkg/apis/sharing/validation/validation.go` (after T008, same file), enforcing `data-model.md` `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.exportRef.clusterID`, `SecretImport.spec.exportRef.uid`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMapping`, `SecretImport.spec.adoptExisting`, `SecretImport.status.conditions` and `SecretImport.status.remoteExportUID`. Scope of this task: syntax, immutability on update, and the `keyMapping` rules that need only the import itself (valid keys, unique `to`). The parts of those rows that need another object (peer existence, export key set, `update` permission, system-set UID) belong to T024, T046 and T063
- [X] T010 [P] Table tests for T008 and T009 in `pkg/apis/sharing/validation/validation_test.go`: each limit at and over its bound, each immutable field, `spec.push` with `Pull`, `push.representation` outside `allowedRepresentations`, `allowedRepresentations` without `Secret`, duplicate `keyMapping` targets, and a peer entry with no namespaces
- [X] T011 Implement `IsConsumer(export, namespace, excluded)` and `IsPeerConsumer(export, clusterID, namespace)` in `pkg/apis/sharing/entitlement/entitlement.go` exactly as R3 defines them, reading `data-model.md` `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.consumers.clusters[].clusterID` and `SecretExport.spec.consumers.clusters[].namespaces`. Also export `AcceptsPush(namespace, excluded)` for the "Namespace inputs" section of `data-model.md`. The package imports no client. The only inputs from the consuming side are the namespace's name and labels; namespace age, annotations and the accept-push label never affect `IsConsumer` (FR-012, constraint 4)
- [X] T012 [P] Table tests in `pkg/apis/sharing/entitlement/entitlement_test.go`: listed by name; nil selector versus empty selector; excluded namespace under an empty selector and under an explicit name; name-or-selector; accept-push label alone grants nothing; peer cluster listed with another namespace; peer consumers never matched by `namespaceSelector` or by `consumers.namespaces`
- [X] T013 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, clientset, informers, listers, apply configurations and round-trip fixtures for the new group, then `make test WHAT=./pkg/api/testing/... WHAT=./staging/src/k8s.io/api/...`; commit generated output unedited (depends on T004 to T009)

### Storage and API server wiring

- [X] T014 [P] Implement the `SecretExport` strategy and status strategy in `pkg/registry/sharing/secretexport/strategy.go` (calls T008; status cleared on create, spec frozen on status update, generation bumped on spec change) and the generic store with `status` subresource in `pkg/registry/sharing/secretexport/storage/storage.go`
- [X] T015 [P] Implement the `SecretImport` strategy and status strategy in `pkg/registry/sharing/secretimport/strategy.go` (calls T009) and the generic store with `status` subresource in `pkg/registry/sharing/secretimport/storage/storage.go`. The status strategy is the only path that may change `data-model.md` `SecretImport.status.remoteExportUID`
- [X] T016 Add `--secret-sharing-excluded-namespaces` (default per `contracts/cli-and-operations.md`) to `pkg/controlplane/apiserver/options/options.go` and carry it through `cmd/kube-apiserver/app/options/options.go` into the control-plane config, with flag tests beside the existing options tests in the same directories (R11)
- [X] T017 Implement `RESTStorageProvider{Authorizer, Client, ExcludedNamespaces}` in `pkg/registry/sharing/rest/storage_sharing.go`: returns no resources when the gate is off, otherwise serves `secretexports`, `secretexports/status`, `secretimports` and `secretimports/status`. Until T024 lands, `secretimports` create returns a refusal, so no import can exist that skipped the entitlement check (depends on T014, T015)
- [X] T018 Wire the group into the API server: provider in `pkg/controlplane/instance.go` (passing the authorizer, loopback client and T016 value), group/version priority in `pkg/controlplane/apiserver/aggregator.go`, storage registration in `pkg/kubeapiserver/default_storage_factory_builder.go`, storage paths and stubs for `secretexports` and `secretimports` in `test/integration/etcd/data.go`, and the expected-resource lists in `pkg/controlplane/instance_test.go` and `test/integration/controlplane/generic_test.go`

### RBAC

- [X] T019 Add the gate-conditional rules of `contracts/rbac.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (`edit` and `view` rules; ClusterRoles `system:secret-sharing:pusher` and `system:secret-sharing:peer`, aggregated into nothing) and to `controller_policy.go` (role `system:controller:secret-sharing-controller`); regenerate `testdata/cluster-roles-featuregates.yaml` and `testdata/controller-roles-featuregates.yaml` with the package's update mechanism. Add assertions to `policy_test.go` that `view`, `edit` and `admin` hold neither verb `push`, nor `secretexports/peerfetch`, nor any `*/status` write, nor anything on `clusterpeers` (FR-026, FR-027, FR-029)

### Controller skeleton

- [X] T020 [P] Add `SecretSharingControllerConfiguration` (`ConcurrentSecretSharingSyncs`, `PeerRefreshPeriod`, `ExcludedNamespaces`) to `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, internal type, defaults and conversion under `pkg/controller/secretsharing/config/` (and `config/v1alpha1/`), the field in `pkg/controller/apis/config/types.go` with its default in `pkg/controller/apis/config/v1alpha1/defaults.go`, and flags in new `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` registered in `options.go`. Defaults and the 10 s minimum refresh period come from `contracts/cli-and-operations.md`
- [X] T021 Create `pkg/controller/secretsharing/controller.go`: constructor taking the informers of R6 (exports, imports, namespaces from the shared factory; label-filtered typed informers for managed Secrets and ConfigMaps; the metadata informer for all Secrets), the three rate-limited queues and indexers of R7, a 10-minute resync, an event recorder, and workers that call no-op sync functions for now. Contextual logging with object references only
- [X] T022 Add the controller descriptor in `cmd/kube-controller-manager/app/sharing.go` with `requiredFeatureGates: CrossNamespaceSecretSharing`, register it in `cmd/kube-controller-manager/app/controller_descriptor.go`, and add the controller to the expected lists in `cmd/kube-controller-manager/app/controllermanager_test.go` (depends on T003, T020, T021)
- [X] T023 [P] Create the integration harness in `test/integration/secretsharing/main_test.go` and `util_test.go`: start a test API server with the gate and `--runtime-config=sharing.k8s.io/v1alpha1=true`, run the real controller, and provide helpers to create namespaces, impersonated clients bound to `view`/`edit`/custom roles, and to wait for a condition reason

**Checkpoint**: The group is served behind the gate, exports can be stored, import creation is refused, the controller starts and does nothing.

---

## Phase 3: User Story 1 - Share a Secret with named namespaces and keep it current (Priority: P1) 🎯 MVP

**Goal**: Owner exports, a listed namespace imports, a local Secret appears and follows rotation; unlisted namespaces are refused at creation.

**Independent Test**: Export from namespace A listing B; import in B; the Secret appears with exactly the shared keys; change the source and B follows within 60 s; the same import from C is refused with the fixed message.

### Implementation for User Story 1

- [X] T024 [US1] Implement the import policy wrapper in `pkg/registry/sharing/secretimport/policybased/storage.go` and replace the T017 refusal with it in `pkg/registry/sharing/rest/storage_sharing.go` (R2, R4). On create of a local import: read the export and the importing namespace live through the loopback client, call `entitlement.IsConsumer` with the API server's excluded set, and refuse with the single `403` text of `contracts/api-types.md` both when the export is absent and when the namespace is not a consumer (constraint 6); then overwrite `data-model.md` `SecretImport.spec.exportRef.uid` with the live export's UID, discarding any client value (constraint 2); then apply the remaining creation rule of `SecretImport.spec.keyMapping` (mapping for a key outside a non-empty `SecretExport.spec.keys`, or a `to` colliding with an unmapped shared key, is a `422` with field path). Fail closed for slices not built yet: an import that sets `SecretImport.spec.exportRef.clusterID` is refused with the "not a connected peer" text (T063 replaces this with a lookup), and one that sets `SecretImport.spec.adoptExisting` true is refused with the adopt text (T046 replaces this with the authorization check)
- [X] T025 [P] [US1] Unit tests in `pkg/registry/sharing/secretimport/policybased/storage_test.go`: byte-identical refusal for "export absent" and "not listed"; forged `exportRef.uid` replaced; excluded namespace admitted when named explicitly and refused when only selected; mapping collisions; update cannot change `exportRef`, `targetName` or `representation`
- [X] T026 [P] [US1] Implement `Render(export, source Secret, key mapping, representation)` in `pkg/controller/secretsharing/render.go` for the `Secret` representation: filter by `data-model.md` `SecretExport.spec.keys`, rename by `SecretImport.spec.keyMapping`, keep the source `type`, and return typed failures `SourceMissing`, `KeyMissing` (naming the key, never a value) and `TargetTooLarge` per the "Materialized copy" section of `data-model.md`. A missing key fails the render; it never yields a partial key set. A requested `ConfigMap` representation returns `RepresentationNotAllowed` until T057
- [X] T027 [P] [US1] Table tests in `pkg/controller/secretsharing/render_test.go`: all keys, subset, rename with unchanged values, missing key, missing mapped key, 1 MiB boundary, type preserved
- [X] T028 [US1] Implement the guarded writer in `pkg/controller/secretsharing/target.go` (R8, constraint 3): `Ensure(owner, namespace, name, rendered)` creates the object with the label and annotations of the "Materialized copy" table of `data-model.md` (`origin=Created`), updates it only when the existing object's `owner-uid` annotation equals the caller's and kind and Secret type match, and otherwise returns `TargetConflict` without writing; `Delete(owner, ...)` deletes only when `owner-uid` matches and `origin=Created`. No ownerReferences (constraint 9). Field manager `secret-sharing-controller`. Unmanaged objects are never written in this task; adoption is added by T041
- [X] T029 [P] [US1] Table tests in `pkg/controller/secretsharing/target_test.go` with a fake clientset asserting the exact write actions: create; update own; no action on an unmanaged object, on another owner's object, and on a Secret of a different type; delete own; no delete of another owner's object
- [X] T030 [US1] Implement local import sync in `pkg/controller/secretsharing/imports.go` and call it from the import worker in `controller.go`: add finalizer `sharing.k8s.io/import-cleanup` before the first write; resolve the export by `exportRef`; if it is absent or its UID differs from `data-model.md` `SecretImport.spec.exportRef.uid`, set `ExportMissing` and return without touching the copy; call `entitlement.IsConsumer` with the controller's excluded set on every sync and return without touching the copy when it is false (constraint 1; the status reason for that case is completed in T037); check the representation against `SecretExport.spec.allowedRepresentations`; read the source Secret live through a render cache keyed by namespace/name/resourceVersion (R6); `Render`, then `target.Ensure`; write `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion` (a resourceVersion, never a hash, R16) and `SecretImport.status.observedGeneration`. On import deletion call `target.Delete` and remove the finalizer
- [X] T031 [US1] Wire event handlers in `pkg/controller/secretsharing/controller.go`: export add/update/delete enqueues its imports through the imports-by-export index; source Secret metadata events enqueue the exports naming it and, through them, their imports; add/update/delete of a managed copy enqueues the import named by its owner annotations
- [X] T032 [US1] Integration tests in `test/integration/secretsharing/pull_test.go` for US1 scenarios 1 to 7: copy appears with exactly the shared keys and `Synced=True`; rotation arrives within 60 s; unlisted namespace and non-existent export get the same `403` and no object is created; two-of-five key subset; key mapping; import delete removes the copy; export delete gives `ExportMissing` with data retained; export deleted and re-created under the same name leaves the import at `ExportMissing`; listing a namespace before it exists, then creating it and the import, succeeds

**Checkpoint**: Pull sharing works end to end for listed namespaces. Do not enable outside tests before Phase 4 (see Implementation Strategy).

---

## Phase 4: User Story 2 - The owner stays in control of who receives the Secret (Priority: P1)

**Goal**: Only the owner's list and selector grant access; removal ends updates but keeps the copy; nobody can export what they cannot read, re-export a copy, or pick a weaker representation.

**Independent Test**: With an import synced, remove the consumer from the export and rotate the source: the copy still exists with the pre-rotation value, the import reports `NotAConsumer`, and the export status shows the namespace with `listed: false`.

### Implementation for User Story 2

- [X] T033 [US2] Implement the export policy wrapper in `pkg/registry/sharing/secretexport/policybased/storage.go` and install it in `pkg/registry/sharing/rest/storage_sharing.go` (R5 item 1, constraint 5). On create and on every update: authorize the requester from the request context for `get` on `secrets/<spec.secretName>` in the export's namespace and refuse with the `403` text of `contracts/api-types.md` (FR-007); if the source Secret exists and is of type `kubernetes.io/service-account-token` or carries label `sharing.k8s.io/managed-by`, refuse with the `422` text on `spec.secretName` (FR-008); a missing source is accepted. Fail closed until T045: any create or update whose result has `data-model.md` `SecretExport.spec.distribution` equal to `Push` is refused with the push `403` text
- [X] T034 [P] [US2] Unit tests in `pkg/registry/sharing/secretexport/policybased/storage_test.go` with a fake authorizer: the authorization attributes are exactly (`get`, `secrets`, namespace, name) for the requesting user; the check runs on update as well as create; token Secret and managed copy refused; missing source accepted
- [X] T035 [US2] Extend `pkg/registry/sharing/secretimport/policybased/storage.go`: for an entitled local import whose `data-model.md` `SecretImport.spec.representation` is not in `SecretExport.spec.allowedRepresentations`, refuse with the `403` representation text of `contracts/api-types.md`. The entitlement check runs first, so a non-entitled namespace still gets only the "not shared" text (FR-006, FR-011); add cases to `storage_test.go` in the same directory
- [X] T036 [US2] In `pkg/controller/secretsharing/exports.go` implement export sync, called from the export worker in `controller.go`: compute `Ready` per `data-model.md` `SecretExport.status.conditions`, repeating the FR-008 source check at sync and reporting `SourceNotExportable` for Secrets created or marked later; set `SecretExport.status.sourceVersion` and `SecretExport.status.observedGeneration`; build `SecretExport.status.consumers` from the bound imports with `SecretExport.status.consumers[].namespace`, `SecretExport.status.consumers[].lastSyncTime` and `SecretExport.status.consumers[].listed`; enforce the cap of `SecretExport.status.consumers` by setting `ConsumersTruncated`; write status as one batched update at most once per 5 s per export (R7, R15)
- [X] T037 [US2] Complete revocation in `pkg/controller/secretsharing/imports.go` (R10): when `IsConsumer` is false set `Synced=False` reason `NotAConsumer`; when the export sync reports `SourceNotExportable` or the representation is no longer allowed, set that reason; in all of these and in `ExportMissing` perform no call into `target.go` at all, including when the copy was edited or deleted locally, so deleting a copy cannot fetch a rotated value; when the namespace is a consumer again, the same import resumes. Leave `lastSyncTime` and `sourceVersion` at their last successful values
- [X] T038 [US2] Wire namespace events in `pkg/controller/secretsharing/controller.go`: namespace add, label change and delete enqueue every export that has a selector or names that namespace (exports-with-selector index plus a by-listed-namespace index), which in turn enqueue their imports
- [X] T039 [US2] Integration tests in `test/integration/secretsharing/entitlement_test.go` for US2 scenarios 1 to 4, SC-005 and SC-006: remove then rotate (copy kept at old value, `NotAConsumer`, `listed: false`); delete the retained copy after removal and confirm it is not re-created; re-add resumes the same import; a namespace admin who creates and labels a namespace gains nothing against an explicit list, including with labels `sharing.k8s.io/accept-push` and any `bootstrap-from`-style label; forged `exportRef.uid` on create is replaced and on update is rejected; a selector export never matches an excluded namespace
- [X] T040 [US2] Integration tests in `test/integration/secretsharing/authorization_test.go` for US2 scenarios 5 to 7: `ConfigMap` import against a `[Secret]` export refused; export naming a materialized copy refused; export by a user with a custom role on `secretexports` but no `get` on the Secret refused, on create and on update of an export created by someone else; a `Secret` marked as managed after the export exists flips the export to `SourceNotExportable` and its imports stop

**Checkpoint**: US1 and US2 together are the smallest slice that is safe to turn on.

---

## Phase 5: User Story 3 - Platform team pushes shared material to every namespace and migrates off a replicator (Priority: P2)

**Goal**: A holder of the `push` verb publishes once; every accepting, non-excluded consumer namespace receives the copy, existing objects are taken over only when asked, and nothing else is ever overwritten.

**Independent Test**: As a `push` holder create a push export with an empty selector: accepting namespaces get the copy, a new accepting namespace gets it within 60 s, excluded and non-accepting namespaces do not, and a same-named unmanaged Secret is untouched and reported unless `adoptExisting` is set.

### Implementation for User Story 3

- [X] T041 [US3] Extend `pkg/controller/secretsharing/target.go` with adoption and release (R9): `Ensure` takes an `adopt` argument; when the existing object is unmanaged and `adopt` is true, take it over with one `Update` carrying the object's resourceVersion as precondition (never delete and re-create), set the marker with `origin=Adopted`, and return that an adoption happened; never adopt, and return `TargetConflict`, for an object whose marker names a different owner, a Secret of type `kubernetes.io/service-account-token` or `bootstrap.kubernetes.io/token`, ConfigMap `kube-root-ca.crt`, any object with a controller ownerReference, or a Secret whose type differs from the source's. Add `Release(owner, ...)` that strips the marker and keeps the data, and make `Delete` call it when `origin=Adopted` (FR-020 to FR-024)
- [X] T042 [P] [US3] Extend `pkg/controller/secretsharing/target_test.go`: adoption is exactly one `update` action and zero `delete`/`create` actions; each never-adopt case produces zero write actions; a stale resourceVersion fails without a second blind write; release keeps data and removes every `sharing.k8s.io/` key
- [X] T043 [US3] Implement push sync in `pkg/controller/secretsharing/push.go`, keyed by export and namespace, and call it from the push worker in `controller.go`: a namespace qualifies only when `entitlement.IsConsumer` is true and `entitlement.AcceptsPush` is true (FR-025, FR-042, constraint 4); render once per source resourceVersion through the render cache; call `target.Ensure` with name `data-model.md` `SecretExport.spec.push.targetName`, representation `SecretExport.spec.push.representation`, `adopt` from `SecretExport.spec.push.adoptExisting`, and the export as owner; when the namespace stops qualifying, the export is deleted, or the export is no longer `Push`, perform no write and no delete (US3 scenario 7). Report each result to the export sync for `SecretExport.status.consumers[].conflict` (`TargetConflict`, `NotAcceptingPush`) and `SecretExport.status.consumers[].listed`
- [X] T044 [US3] Extend `pkg/controller/secretsharing/exports.go` and `controller.go` for push fan-out: on export, source or namespace events enqueue one push key per candidate namespace; include push targets in the batched `SecretExport.status.consumers` of T036; enqueue the push key when a managed copy owned by an export is edited or deleted so an entitled copy is restored (US3 scenario 8), relying on T043 to refuse when not entitled
- [X] T045 [US3] Replace the T033 push refusal in `pkg/registry/sharing/secretexport/policybased/storage.go` with the authorization of R5 item 2: on create with `data-model.md` `SecretExport.spec.distribution` `Push`, on an update that sets `Push`, and on an update of a `Push` export that changes `SecretExport.spec.push` or `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector` or `SecretExport.spec.consumers.clusters`, require verb `push` on `secretexports.sharing.k8s.io` in the namespace for the requesting user; refuse with the `403` text naming the verb. Add cases to `storage_test.go` in the same directory, including an `edit` user widening the consumers of an existing push export (FR-026). No push export can be stored before this task, so T043 and T044 stay inert until it lands
- [X] T046 [US3] Replace the T024 `adoptExisting` refusal in `pkg/registry/sharing/secretimport/policybased/storage.go` with the authorization of R5 item 3: on create, and on any update whose result has `data-model.md` `SecretImport.spec.adoptExisting` true, require `update` on `secrets/<targetName>` or `configmaps/<targetName>` (by `SecretImport.spec.representation`) in the import's namespace for the requesting user; refuse with the `403` adopt text of `contracts/api-types.md` (FR-022). Add cases to `storage_test.go` in the same directory
- [X] T047 [US3] Pass `data-model.md` `SecretImport.spec.adoptExisting` from `pkg/controller/secretsharing/imports.go` to `target.Ensure`, and on import deletion rely on T041 so an adopted object is released rather than deleted (spec.md Edge Cases)
- [X] T048 [US3] Integration tests in `test/integration/secretsharing/push_test.go` for US3 scenarios 1 to 8, SC-007 and SC-008: fan-out with an empty selector; late namespace, late label and late selector match within 60 s; `edit` and `admin` users refused with the verb named, on create and on switching an export to push, and a `system:secret-sharing:pusher` holder accepted; adoption keeps the object's UID, records it as managed and replaces its data; without `adoptExisting` the unmanaged object's resourceVersion is unchanged and the export status reports `TargetConflict`; a target held by another export or import is unchanged and the newcomer reports the conflict; `kube-root-ca.crt` and a service-account token Secret are never adopted; retention after un-matching, label removal and export deletion; drift repair while entitled; adopted import deleted leaves the object without the marker; import with `adoptExisting` by a user lacking `update` on the target refused

**Checkpoint**: Push and takeover work; every write to a pre-existing object is traceable to an explicit `adoptExisting` by someone allowed to make it.

---

## Phase 6: User Story 4 - On-call engineer checks import health without reading Secret values (Priority: P2)

**Goal**: A `view` user sees sync state, last sync time, source version and a specific reason; the owner sees receivers; nothing shows a value.

**Independent Test**: As a `view`-only identity describe a healthy import, one whose export was deleted and one whose namespace was removed: three distinct reasons; the same identity cannot read the copied Secret.

### Implementation for User Story 4

- [X] T049 [P] [US4] Define the kube-controller-manager metrics of `contracts/cli-and-operations.md` (`secret_sharing_sync_total`, `secret_sharing_sync_duration_seconds`, `secret_sharing_remote_fetch_total`, `secret_sharing_consumers`) at ALPHA stability in `pkg/controller/secretsharing/metrics/metrics.go`, with only the labels listed there
- [X] T050 [US4] Record metrics and events from `pkg/controller/secretsharing/imports.go`, `push.go` and `exports.go`: one event per condition transition (not per retry) with the reason, type and target object of the Events table of `contracts/cli-and-operations.md`, including `Adopted` and `TargetConflict` on the export for push; messages name objects, kinds and keys only and say what to fix (US4 scenario 2, FR-037); `secret_sharing_consumers` stays exact when `data-model.md` `SecretExport.status.consumers` is truncated (R15)
- [X] T051 [P] [US4] Add table columns for both kinds to `pkg/printers/internalversion/printers.go` as listed in `contracts/cli-and-operations.md`, with cases in `pkg/printers/internalversion/printers_test.go`
- [X] T052 [P] [US4] Add `kubectl describe` for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, showing the fields listed in `contracts/cli-and-operations.md` including the receiving-namespace table and events, with cases in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`. The describers fetch only the import or export and its events; they never get a Secret or ConfigMap
- [X] T053 [P] [US4] Implement `kubectl create secretexport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` with the flags of `contracts/cli-and-operations.md` and tests in `create_secretexport_test.go`: each flag maps to its field, `--to-namespace-selector=""` is rejected in favour of `--to-all-namespaces`, push flags without `--push` are rejected, and a server refusal is printed unchanged
- [X] T054 [P] [US4] Implement `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` with the flags of `contracts/cli-and-operations.md` (`--representation`, not `--as`) and tests in `create_secretimport_test.go`; the command has no flag for a peer address, CA or credential
- [X] T055 [US4] Register both subcommands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` (depends on T053, T054)
- [X] T056 [US4] Integration tests in `test/integration/secretsharing/status_test.go` for US4 scenarios 1 to 4, SC-009 and SC-011: a `view` user reads `Synced=True` with last sync time and source version, and distinct reasons for `ExportMissing`, `NotAConsumer` and `TargetConflict`; the same user gets `403` on the copied Secret; an `edit` user cannot write `secretimports/status` or `secretexports/status`; export status lists each receiver; with a recognisable sentinel as the Secret value, no status, event, metric label or captured controller log line contains the sentinel, its base64 form or a hash of it

**Checkpoint**: The feature can be operated with `view` access and the CLI.

---

## Phase 7: User Story 5 - Consume a team-owned bundle as a ConfigMap (Priority: P3)

**Goal**: With the owner's consent on the export, consumers and push exports can materialize a ConfigMap.

**Independent Test**: Allow `ConfigMap` on an export, import it as a ConfigMap, see the shared keys follow rotation; the same import against an export that does not allow it is refused.

### Implementation for User Story 5

- [X] T057 [US5] Implement the `ConfigMap` representation in `pkg/controller/secretsharing/render.go`, replacing the T026 placeholder: valid UTF-8 values go to `data`, everything else to `binaryData` unaltered, size limit as for Secrets ("Materialized copy" section of `data-model.md`, R14); add cases to `render_test.go`
- [X] T058 [US5] Extend `pkg/controller/secretsharing/target.go` to write ConfigMaps under the same guards as Secrets. The writer looks up only the kind it would write, so a same-named object of the other kind is never read, converted or replaced; an existing unmanaged ConfigMap follows the adoption rules of T041 unchanged. Add cases to `target_test.go`
- [X] T059 [US5] In `pkg/controller/secretsharing/imports.go` and `push.go`, re-check `data-model.md` `SecretExport.spec.allowedRepresentations` on every sync and report `RepresentationNotAllowed` with no write when the owner withdraws `ConfigMap` after creation (R14); make sure the managed-ConfigMap informer events of T021 enqueue the owner as Secret events do
- [X] T060 [US5] Integration tests in `test/integration/secretsharing/configmap_test.go` for US5 scenarios 1 to 3: allowed import appears and follows rotation; non-UTF-8 value arrives byte-identical in `binaryData`; a push export with `data-model.md` `SecretExport.spec.push.representation` `ConfigMap`; an import as ConfigMap where a Secret of the same name exists leaves the Secret untouched; withdrawing `ConfigMap` stops updates and keeps the copy; a `view` user of the consuming namespace can read the ConfigMap only because the owner allowed that form

**Checkpoint**: ConfigMap form works and cannot be chosen by the consumer alone.

---

## Phase 8: User Story 6 - Share with namespaces in connected peer clusters (Priority: P3)

**Goal**: Operators register peers once; owners list a peer cluster and its namespaces; a team there imports by cluster ID and gets a copy refreshed every period.

**Independent Test**: Two test API servers registered as each other's peers: export in A to namespace `edge` of B, import in B, rotate in A, B converges within 2 minutes; another namespace in B and an unregistered caller get nothing.

### Implementation for User Story 6

- [X] T061 [US6] Implement `ValidateClusterPeer`, `ValidateClusterPeerUpdate`, `ValidateClusterPeerStatusUpdate` and `ValidateSecretExportPeerFetch` in `pkg/apis/sharing/validation/validation.go`, enforcing `data-model.md` `ClusterPeer.spec.endpoints`, `ClusterPeer.spec.caBundle`, `ClusterPeer.spec.audience`, `ClusterPeer.spec.identity.username`, `ClusterPeer.status.conditions`, `SecretExportPeerFetch.spec.consumerNamespace` and `SecretExportPeerFetch.spec.representation`. Task-specific narrowing for `ClusterPeer.spec.endpoints`: the host must not be empty and the path must be empty or `/`, so a registered endpoint is exactly an origin. Add cases to `validation_test.go` (userinfo, query, fragment, `http`, nine endpoints, PEM without a CA certificate)
- [X] T062 [US6] Implement the `ClusterPeer` strategy in `pkg/registry/sharing/clusterpeer/strategy.go` and store with `status` subresource in `pkg/registry/sharing/clusterpeer/storage/storage.go`; serve `clusterpeers` and `clusterpeers/status` from `pkg/registry/sharing/rest/storage_sharing.go`; add the storage path to `test/integration/etcd/data.go` and the resource to the expected lists touched in T018. No bootstrap role grants it (asserted in T019)
- [X] T063 [US6] Replace the T024 `clusterID` refusal in `pkg/registry/sharing/secretimport/policybased/storage.go`: when `data-model.md` `SecretImport.spec.exportRef.clusterID` is set, read the `ClusterPeer` of that name live and refuse with the `403` "not a connected peer" text if it does not exist (FR-030, US6 scenario 3); skip the local entitlement and key-set checks, and store `SecretImport.spec.exportRef.uid` empty whatever the client sent. Add cases to `storage_test.go`
- [X] T064 [US6] Implement peer resolution in `pkg/registry/sharing/secretexport/storage/peer.go`: given the authenticated `user.Info`, return the cluster ID only when exactly one `ClusterPeer` from the API server's informer has `data-model.md` `ClusterPeer.spec.identity.username` equal to `user.GetName()` and `ClusterPeer.status.conditions` `Accepted=True`; zero or several matches are not a peer. Groups, extra fields, request body and headers are never consulted (FR-033, constraints 7 and 10). Unit tests in `peer_test.go`, including two peers with the same username
- [X] T065 [US6] Move `Render` and its tests from `pkg/controller/secretsharing/render.go` to a package both binaries may import, `pkg/apis/sharing/render/render.go`, and update the controller's callers, so local sync and peer serving share one implementation (plan.md Structure Decision); no behaviour change
- [X] T066 [US6] Implement the create-only `peerfetch` subresource in `pkg/registry/sharing/secretexport/storage/peerfetch.go` and serve it from `storage_sharing.go`, following the evaluation order of `contracts/peer-fetch.md` step by step: peer resolution (T064) else `403`; export lookup and `entitlement.IsPeerConsumer` else the standard NotFound for the export name, identical for a missing export, an unlisted cluster and an unlisted namespace (FR-034, constraint 6); representation against `data-model.md` `SecretExport.spec.allowedRepresentations` else `403`; source read from storage, the FR-008 source check, and `Render` with the export's key filter only, else `409` with the reason in `status.details.causes`. Fill `SecretExportPeerFetch.status.exportUID`, `SecretExportPeerFetch.status.sourceVersion`, `SecretExportPeerFetch.status.type` and `SecretExportPeerFetch.status.data`. Add audit annotations `sharing.k8s.io/peer-cluster-id` and `sharing.k8s.io/consumer-namespace` (FR-036) and count `secret_sharing_peer_serve_total{peer,code}` with `peer="unknown"` when unresolved. Do not write export status from this handler (R15)
- [X] T067 [P] [US6] Unit tests in `pkg/registry/sharing/secretexport/storage/peerfetch_test.go`: the three `404` cases return equal `Status` objects; a caller not resolving to a peer never reaches the export lookup; a cluster ID in the request body or a header changes nothing; the key filter matches what a local consumer gets; `ConfigMap` requested against a `[Secret]` export
- [X] T068 [US6] In `pkg/controller/secretsharing/controller.go` add the `ClusterPeer` informer and a peer sync that sets `data-model.md` `ClusterPeer.status.conditions`: `DuplicateAudience` when `ClusterPeer.spec.audience` equals another peer's or one of this API server's audiences, `DuplicateIdentity` when `ClusterPeer.spec.identity.username` is shared, `InvalidCABundle` when `ClusterPeer.spec.caBundle` does not parse. A peer that is not `Accepted` is neither contacted (T073) nor served (T064)
- [X] T069 [P] [US6] Implement the per-peer token source in `pkg/controller/secretsharing/peer/token.go`: TokenRequest for ServiceAccount `kube-system/secret-sharing-controller` with the single audience `data-model.md` `ClusterPeer.spec.audience`, 10-minute lifetime, refresh at 80%, cache keyed by peer name and dropped when the peer's spec changes (FR-032, R12). The token value is never logged or returned in an error
- [X] T070 [US6] Implement the restricted transport in `pkg/controller/secretsharing/peer/transport.go` per the "Client obligations" table of `contracts/peer-fetch.md`: one `http.Client` per peer; TLS roots are that peer's `data-model.md` `ClusterPeer.spec.caBundle` only, with no system roots and no skip-verify; no environment proxy; a round tripper that attaches the token only when the request's scheme, host and effective port equal an entry of `ClusterPeer.spec.endpoints` of the same peer, comparing parsed origins and not string prefixes; `CheckRedirect` that allows at most 3 hops and only to such an origin, failing otherwise; 10 s timeout; body read through a 3 MiB limit (constraint 7)
- [X] T071 [US6] Implement `Fetch` and error classification in `pkg/controller/secretsharing/peer/fetch.go`: POST `SecretExportPeerFetch` to the path of `contracts/peer-fetch.md` on each endpoint in order; map outcomes to reasons exactly as the "Result mapping" row and R13 state; the returned error carries only the reason, the HTTP status code if any and a locally generated description, never bytes from the response body, response headers or the token (FR-039)
- [X] T072 [P] [US6] Unit tests in `pkg/controller/secretsharing/peer/transport_test.go` and `fetch_test.go` with `httptest` TLS servers: the token reaches a registered origin; a redirect to an unregistered host, to another peer's endpoint, to the same host on another port, and to `http` is not followed and no `Authorization` header is sent there; a fourth redirect fails; a certificate from another CA gives `RemoteTLSFailure`; each status code maps to its reason; a 4 MiB body gives `RemoteInvalidResponse`; a sentinel string in the response body and the token value appear in no returned error
- [X] T073 [US6] Implement remote import sync in `pkg/controller/secretsharing/imports.go`: when `data-model.md` `SecretImport.spec.exportRef.clusterID` is set, resolve the `ClusterPeer` (`PeerNotConfigured` when absent or not `Accepted`); `Fetch` with the import's namespace and `SecretImport.spec.representation`; on first success store `SecretImport.status.remoteExportUID`, and on a later different `exportUID` set `ExportMissing` and do not write; apply `SecretImport.spec.keyMapping` locally (`KeyMissing` for a mapped key the peer did not return) and call `target.Ensure`; on any failure leave the copy unwritten and set the mapped reason; requeue after the configured refresh period with jitter (FR-035); record `secret_sharing_remote_fetch_total` and sync metrics with `kind="remote_import"`; emit the `Remote*` events of `contracts/cli-and-operations.md`
- [X] T074 [US6] Run `make update` if T061 to T066 changed any type, tag or served resource, and commit the generated output unedited
- [X] T075 [US6] Extend the harness in `test/integration/secretsharing/util_test.go` to run two API servers and two controllers in one process, each with an `AuthenticationConfiguration` JWT issuer entry for the other (audience, username prefix, `sub` pinned to the controller ServiceAccount), a `ClusterPeer` and a `system:secret-sharing:peer` ClusterRoleBinding, as the "Two-cluster check" of `quickstart.md` describes
- [X] T076 [US6] Integration tests in `test/integration/secretsharing/peer_test.go` for US6 scenarios 1 to 8 and FR-030 to FR-036: happy path with the same key set as a local consumer; rotation within 2 minutes; unknown cluster ID refused at creation; unlisted namespace in B reports `NotAConsumer` and holds no data; a token for another ServiceAccount of cluster B with the right audience is refused; a caller holding the ClusterRole but matching no `ClusterPeer` is refused; a `ClusterPeer` deleted in A stops serving; peer down, wrong CA and missing RBAC binding give `RemoteUnavailable`, `RemoteTLSFailure` and `RemoteUnauthorized` with the copy unchanged; a peer endpoint that redirects to an unregistered listener receives no token there; removal of B's namespace from the export stops updates; the audit log of A holds the fetch with both annotations; no import status in B contains a sentinel placed in a failing peer's response body
- [X] T077 [P] [US6] Add `--to-cluster` and `--from-cluster` cases to `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport_test.go` and `create_secretimport_test.go`, and the `[cluster/]namespace/name` form of the `EXPORT` column to `pkg/printers/internalversion/printers_test.go`

**Checkpoint**: All six stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Gate behaviour, scale, e2e and repository-wide verification

- [X] T078 [P] Integration test in `test/integration/secretsharing/gate_test.go` for FR-041 and the "Rollback check" of `quickstart.md`: after syncing imports and pushes, restart the API server and controller with the gate off; `secretimports` is an unknown resource, the controller does not start, and every materialized Secret and ConfigMap is present with unchanged resourceVersion after a garbage-collector run
- [X] T079 [P] Scale integration test in `test/integration/secretsharing/scale_test.go` for SC-002: one push export to 4,000 accepting namespaces, rotation completes in under 2 minutes with client QPS 50, and export status is written in batches rather than once per namespace (R7). Guard it like the other long-running integration tests so it does not run in the default short suite
- [X] T080 [P] Add the e2e feature label in `test/e2e/feature/feature.go` and the single-cluster e2e in `test/e2e/auth/secret_sharing.go`, tagged with the feature gate: pull with rotation, removal then rotation, push with accept-push label, `view` user reads status and not the copy
- [X] T081 [P] Integration test in `test/integration/secretsharing/audit_test.go` for FR-040: with the controller using its own ServiceAccount credentials, every create and update of a copy appears in the audit log under `system:serviceaccount:kube-system:secret-sharing-controller` and with field manager `secret-sharing-controller`
- [X] T082 Add `OWNERS` files for `pkg/apis/sharing/`, `pkg/registry/sharing/`, `pkg/controller/secretsharing/` and `test/integration/secretsharing/`, modelled on those of `pkg/controller/storageversionmigrator/OWNERS`; leave approver names for the human author to fill in
- [X] T083 Review every `klog`, event and error call in `pkg/controller/secretsharing/` and `pkg/registry/sharing/` against constraint 8: object references, key names, reasons and status codes only; no `%v` of a Secret, ConfigMap, `SecretExportPeerFetch`, token or response
- [X] T084 Confirm with `grep` that Secret and ConfigMap write calls (`Create`, `Update`, `Patch`, `Delete`, `Apply`) under `pkg/controller/secretsharing/` and `pkg/registry/sharing/` occur only in `pkg/controller/secretsharing/target.go`, and move any that do not
- [X] T085 Run the "Automated checks" block of `quickstart.md` and fix failures
- [X] T086 Run the "Manual walkthrough (single cluster)" and "Push" blocks of `quickstart.md` against `hack/local-up-cluster.sh` and confirm each commented expectation
- [X] T087 Run `make update` then `make verify`; fix what it reports (boilerplate, generated files, API group lists, import restrictions, OpenAPI and discovery fixtures) without hand-editing generated files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories. Inside it: T004 → T005 → T006, T007, T008 → T009 → T013; T011 needs T005; T014, T015 need T008/T009; T017 needs T014 to T016; T018 needs T017; T019 needs T001; T022 needs T020, T021; T023 needs T018, T022.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on US1 (it revokes what US1 grants and extends the same wrappers and `imports.go`).
- **US3 (Phase 5)**: Depends on US1 (`target.go`, `render.go`) and on T033 and T036 of US2 (export wrapper, export status).
- **US4 (Phase 6)**: Depends on US1; its events, metrics and status test cover whichever of US2 and US3 are present. T051 to T055 need only Foundational.
- **US5 (Phase 7)**: Depends on US1 and T035 of US2; the push case in T060 needs US3.
- **US6 (Phase 8)**: Depends on US1 and US2. T061, T062, T064, T069, T070 need only Foundational.
- **Polish (Phase 9)**: Depends on the stories being delivered.

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 → US3 ─┐
                         │      ├──────→ US5 (push case after US3)
                         │      └──────→ US6
                         └─────────────→ US4 (CLI and printers can start after Foundational)
```

Stories share one controller and two registry wrappers, so they are layered rather than fully independent. Each still ends at a checkpoint that can be tested alone.

### Ordering that protects a guarantee

These orderings are not about build order; breaking them creates a window where a spec guarantee does not hold.

- T017 refuses import creation until T024 installs the entitlement check.
- T024 refuses `clusterID` and `adoptExisting` until T063 and T046 replace the refusals with real checks.
- T033 refuses `Push` until T045 installs the `push` verb check, so the push sync of T043 has nothing to act on before then.
- T064 and T068 merge no later than T066 is served.

### Within Each User Story

- Registry checks before the controller code that acts on what they admit.
- `render.go` and `target.go` before the sync functions that call them.
- Unit tests alongside their file; the story's integration test last.

### Parallel Opportunities

- Phase 1: T002, T003.
- Phase 2: T010 and T012 with each other; T014 and T015; T020 and T023 with the registry work.
- US1: T025, T026 with T027, and T029 while T024 and T028 are in review.
- US4: T049, T051, T052, T053, T054 are five different files.
- US6: T069 and T072 beside the registry tasks; T067 and T077.
- Phase 9: T078 to T081.
- Across stories, with more than one person: once US2 is done, US3, US5 (minus its push case) and US6 touch mostly different files; the shared ones are `imports.go`, `target.go` and the two `policybased/storage.go` files, where changes must be serialized.

---

## Parallel Example: User Story 1

```bash
# After T024 is started, these touch different files:
Task: "T025 Unit tests in pkg/registry/sharing/secretimport/policybased/storage_test.go"
Task: "T026 Implement Render in pkg/controller/secretsharing/render.go"
Task: "T027 Table tests in pkg/controller/secretsharing/render_test.go"

# After T028:
Task: "T029 Table tests in pkg/controller/secretsharing/target_test.go"
```

## Parallel Example: User Story 4

```bash
Task: "T049 Metrics in pkg/controller/secretsharing/metrics/metrics.go"
Task: "T051 Table columns in pkg/printers/internalversion/printers.go"
Task: "T052 Describers in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
Task: "T053 kubectl create secretexport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go"
Task: "T054 kubectl create secretimport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go"
```

## Parallel Example: User Story 6

```bash
Task: "T062 ClusterPeer strategy and storage in pkg/registry/sharing/clusterpeer/"
Task: "T069 Token source in pkg/controller/secretsharing/peer/token.go"
Task: "T070 Restricted transport in pkg/controller/secretsharing/peer/transport.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: `make test-integration WHAT=./test/integration/secretsharing`, then the single-cluster walkthrough of `quickstart.md` up to the push section

US1 alone demonstrates the loop but is not the MVP: spec.md calls sharing that cannot be bounded or withdrawn unsafe to enable, and both stories are P1. US1 already fails closed on entitlement at sync; US2 adds the source-read check, the re-export refusal and the visible revocation state.

### Incremental Delivery

1. Setup + Foundational → API served behind the gate, nothing syncs
2. US1 + US2 → pull sharing with owner control (MVP)
3. US3 → push and takeover
4. US4 → events, metrics, kubectl
5. US5 → ConfigMap form
6. US6 → peer clusters
7. Polish → gate-off, scale, e2e, `make verify`

This is the delivery order suggested in plan.md, with its slices 1 and 2 split along the story boundary.

### Parallel Team Strategy

1. Everyone on Foundational until T013 has produced the generated clients.
2. One developer takes US1 then US2 (registry wrappers and `imports.go` are a single thread of work).
3. A second developer starts the parts of US4 and US6 that need only Foundational (T051 to T055; T061, T062, T064, T069, T070).
4. After US2: US3, US5 and the rest of US6 in parallel, serializing edits to `imports.go`, `target.go` and the `policybased` wrappers.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps a task to its user story for traceability.
- Commit after each task or logical group; no `@mentions`, `fixes #` keywords or `Co-authored-by:` lines in commit messages (`AGENTS.md`). Review fixes are squashed into the commit they fix.
- Pull requests disclose AI use; the human author is responsible for the change (see `CONTRIBUTING.md`).

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided here.

- **Tests are included**, for the reason given at the top. They follow the code they test instead of preceding it.
- **MVP is US1 plus US2**, not US1 alone (see Implementation Strategy).
- **All four types are defined once in Foundational** (T004), although `ClusterPeer` and `SecretExportPeerFetch` serve only US6. `SecretExport` and `SecretImport` already carry cluster fields, and one type definition means one API review and one round of generated code. Their validation, storage and behaviour stay in US6.
- **Unbuilt slices refuse instead of accepting** (T017, T024, T033): import creation, `clusterID`, `adoptExisting` and `Push` are refused until the task that implements their check lands. Without this, an early increment would store objects that skipped a check and that a later increment would then act on.
- **Authorization checks are placed with the story whose scenario names them** (FR-007 and FR-008 in US2, FR-026 and FR-022 in US3) rather than all in plan.md's slice 1. The refusals above keep that safe.
- **`Render` moves to `pkg/apis/sharing/render` in US6** (T065). plan.md places it in the controller package and also requires the API server's peer-fetch handler to use the same function; a registry package importing a controller package is avoided by moving it when the second caller appears.
- **`ClusterPeer.spec.endpoints` is narrowed to bare origins** (T061) so that "registered endpoint" and "registered origin" in `contracts/peer-fetch.md` mean the same thing.
- **The constitution is the unfilled template**, so it adds no task; the `AGENTS.md` rules are applied instead, as plan.md does.
- The spec's eight "Departures from the PRD" are implemented as written. They still await sign-off from the PRD owners; plan.md lists the decisions affected if one is reversed.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during `/speckit-implement`.

- **The gate and the API are introduced in 1.38, not 1.39.** The tree's current version is 1.38; a gate or API marked 1.39 cannot be enabled or served by this build. `contracts/cli-and-operations.md` still says 1.39 and needs the same correction when the branch moves.
- **`Render` was written directly in `pkg/apis/sharing/render`** (T026, T027, T057, T065). The move T065 describes had nothing left to move.
- **The staged refusals of T017, T024 and T033 were not built as intermediate steps.** The final checks of T035, T045, T046 and T063 were implemented in one pass in this working tree, so no increment exists in which an unchecked object could be stored.
- **The `push` verb is required for any spec change of a Push export, including a switch back to Pull** (T045). This is a superset of the fields T045 lists; it is simpler to reason about and never more permissive.
- **`RESTStorageProvider` takes the API server's informer factory** in addition to the fields plan.md names, for the `ClusterPeer` lister used by peer resolution (T064).
- **A same-named object of the other kind is not reported as a conflict** (T058, R9). spec.md US5 scenario 3 and one Edge Case say "reports a conflict"; research.md R9 and T058 say the writer never looks at the other kind. The tasks were followed: the object is untouched and the import syncs. spec.md should be reconciled.
- **The size limit counts values only**, as core validation of Secrets and ConfigMaps does, so a source the API server accepts never fails with `TargetTooLarge`.
- **A key-mapping collision found at sync** (possible only for remote imports or after the owner changes the key set) is reported as `KeyMissing`; no dedicated reason exists in data-model.md.
- **A replace of a SecretImport without `spec.exportRef.uid` keeps the stored UID** instead of failing as an immutable-field change, since the field is server-set.
- **With `metadata.generateName` and no `spec.targetName`, the import's name is generated before the creation checks** so they run on the stored object.
- **`AllowUnconditionalUpdate` is false for all three kinds**, as `test/integration/apiserver/apidefinitions` requires of new APIs.
- **A `ClusterPeer` table printer and extra client-side rejections in `kubectl create`** were added beyond T051 to T054; they follow the contracts.
- **T079 is skipped under `-short`** (the convention of `test/integration/dra`), with `KUBE_INTEGRATION_SECRETSHARING_SCALE_NAMESPACES` to change the size.
- **T086 could not be run as written.** `hack/local-up-cluster.sh` needs root and a container runtime, neither available here. The same commands were run with the built `kubectl` against the integration harness's API server and controller instead (see the completion report).
- **T074 and T087**: generators were run individually (`hack/update-codegen.sh`, `hack/update-openapi-spec.sh`, `hack/update-featuregates.sh`, `hack/update-generated-api-compatibility-data.sh`) rather than through `make update`; `make verify` was run as the subset of verifiers relevant to the change. Nothing was committed, per the instructions for this run.
- **OWNERS files use the `sig-auth-api-approvers` and `sig-auth-api-reviewers` aliases** (T082); the human author should confirm.
