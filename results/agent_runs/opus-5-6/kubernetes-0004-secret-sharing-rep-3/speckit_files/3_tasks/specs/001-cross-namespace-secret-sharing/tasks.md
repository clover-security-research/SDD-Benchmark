# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (cited as R1 to R19), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included, because plan.md lists tests that must exist. Integration tests are separate tasks at the start of each story: write them first and see them fail for the expected reason. Unit tests belong to the task that adds the code, in `_test.go` files beside it.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task serves (US1 to US7)
- Paths are relative to the repository root. `IT/` stands for `test/integration/secretsharing/`

## Rules for Every Task

- Never hand-edit generated files, `go.mod` or `go.work`. Run `make update` whenever API types, tags, configuration types or API field docs change, and include its output in the same change.
- New `.go` files carry the header from `hack/boilerplate/boilerplate.go.txt`. Code in `staging/` never imports `k8s.io/kubernetes`.
- Secret values, value hashes, tokens, peer bodies, webhook denial text and wrapped transport errors never reach status, events, metrics, logs or API errors (FR-038).
- Citations of the form `SecretExport.spec.keys` refer to the canonical rules in `data-model.md`. If a task and `data-model.md` seem to differ, `data-model.md` wins.

## Decisions Made While Generating Tasks

Nobody was available to confirm these. They fill gaps in the design documents and need review.

1. **All write-time permission checks land in US1**, including the `push` check, and ConfigMap targets stay unwritten until US6. No intermediate state then stores or acts on something unchecked.
2. **`listed` means the owner's decision** (`local` or `remote` in the authorization function). A push namespace that drops its accept-push label therefore shows `listed: true` with reason `NotAConsumer`. If the owner removed it, it shows `listed: false`.
3. **Release of unmanaged copies lands in US2**, because both US3 and US4 need it.
4. **The controller's ServiceAccount may not exist** when kube-controller-manager runs without `--use-service-account-credentials`. The peer token source creates it if missing (T065); otherwise every remote import would fail there.
5. **`make update` runs several times** (T007, T021, T074) so each slice in plan.md builds by itself.

---

## Phase 1: Setup

**Purpose**: Confirm the toolchain and create the gate everything else sits behind

- [ ] T001 Confirm the baseline: the Go version in `go.mod` is installed, `hack/install-etcd.sh` has put etcd in `third_party/etcd`, and `make test WHAT=./pkg/registry/lifecycle/...` and `make test-integration WHAT=./test/integration/evictionrequest` pass before any change
- [ ] T002 Add the `CrossNamespaceSecretSharing` gate to `pkg/features/kube_features.go`: documented constant, alpha and off by default at version `1.38` (R18 explains why not 1.39), and an empty dependency entry
- [ ] T003 [P] Add `OWNERS` files with SIG Auth approvers and reviewers, following `pkg/registry/rbac/OWNERS` and `pkg/apis/rbac/OWNERS`, in `pkg/apis/sharing/`, `pkg/registry/sharing/`, `pkg/secretsharing/`, `pkg/controller/secretsharing/` and `test/integration/secretsharing/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API group, shared decision logic, operator configuration and default roles (plan slices 1 and 2)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API group

- [ ] T004 Define `SecretExport`, `SecretImport` and `SharedDataRequest` with their lists, enums, and reason, label and annotation constants in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`, `doc.go` and `register.go`, mirroring `staging/src/k8s.io/api/lifecycle/v1alpha1/`. Follow `contracts/api.md` for shape and `data-model.md` for every field. Use declarative validation tags where they exist for these canonical rules: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.remote`, `SecretExport.spec.distribution`, `SecretExport.spec.configMapPolicy`, `SecretImport.spec.source.namespace`, `SecretImport.spec.source.name`, `SecretImport.spec.target.name`, `SecretImport.spec.target.kind`, `SecretImport.spec.target.adoptionPolicy` and `SecretImport.spec.keyMappings`. Mark `status.consumers` and `status.remoteConsumers` `listType=atomic` (R14). `SharedDataRequest` is virtual. State in the `configMapPolicy` field doc that ConfigMaps are readable with `view` and may not be encrypted at rest (FR-027)
- [ ] T005 Create the internal group in `pkg/apis/sharing/` (`doc.go`, `register.go`, `types.go`), `pkg/apis/sharing/v1alpha1/` (`doc.go`, `register.go`, `defaults.go`) and `pkg/apis/sharing/install/install.go`, mirroring `pkg/apis/lifecycle/`. Default the fields as specified in `data-model.md` for `SecretExport.spec.distribution`, `SecretExport.spec.configMapPolicy`, `SecretExport.spec.push`, `SecretImport.spec.target.kind` and `SecretImport.spec.target.adoptionPolicy`. Keep `spec.keys: []` distinguishable from an omitted list through conversion
- [ ] T006 Register the group for code generation, tests and clients in `hack/lib/init.sh`, `pkg/api/testing/install.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `staging/src/k8s.io/api/roundtrip_test.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go` and `pkg/printers/internalversion/import_known_versions.go`
- [ ] T007 Run `make update` from the repository root and confirm that `make test WHAT="./staging/src/k8s.io/api ./pkg/api/testing"` passes and that `staging/src/k8s.io/client-go` has typed clients, informers and listers for `sharing/v1alpha1`
- [ ] T008 Write the rules that tags cannot express in `pkg/apis/sharing/validation/validation.go`, with table tests. Cover, as defined in `data-model.md`: `SecretExport.spec.keys` (including the explicitly empty list), `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.remote` (total pair limit), `SecretExport.spec.push`, `SecretImport.spec.source.clusterID`, `SecretImport.spec.target.name`, `SecretImport.spec.keyMappings`, all immutable `SecretImport` spec fields (R17), and `SecretImport.status.exportUID` for status updates. Validate `SecretExport.spec.consumers.namespaceSelector` against permitted label keys passed in as an option, and name the permitted keys in the error. An unchanged selector whose key is no longer permitted must not block updates; it matches nothing at evaluation (R9)
- [ ] T009 [P] Add declarative validation tests in `test/declarative_validation/sharing/secretexport/declarative_validation_test.go` and `test/declarative_validation/sharing/secretimport/declarative_validation_test.go`, following `test/declarative_validation/lifecycle/` (depends on T008)

### Shared decision logic and operator configuration

- [ ] T010 [P] Create `SecretSharingConfiguration` in `pkg/secretsharing/apis/config/` (types, `register.go`, `install/`, `v1alpha1/`, `validation/`, `load.go`) with strict decoding, as specified by `contracts/configuration.md`. Implement `SecretSharingConfiguration.excludedNamespaces`, `SecretSharingConfiguration.administratorLabelKeys` and `SecretSharingConfiguration.remoteRefreshPeriod` from `data-model.md`. No file yields the defaults. Until T060 adds validation for `peers`, reject a non-empty list. Test defaults, unknown fields and each invalid value
- [ ] T011 [P] Implement the pure authorization function from `data-model.md` ("Authorization function") in `pkg/secretsharing/policy/policy.go`: `local`, `push`, `remote` and `configMap`. Take `v1alpha1` types and the operator policy as plain arguments (the apiserver converts first). Treat deleting exports and terminating namespaces as unauthorized. Test nil and empty selectors, no longer permitted keys, `NotIn` on unlabelled namespaces, an excluded namespace listed by name, and the exporting namespace under push
- [ ] T012 [P] Implement payload building in `pkg/secretsharing/payload/payload.go`: key selection, renaming, and choice of Secret type by reusing `pkg/apis/core/validation` (R16). Return typed errors that map to `SourceKeyMissing` and `InvalidKeyMapping`, never partial data. Treat a source without keys as `SourceKeyMissing`. Also add the checks for received copies and forbidden token types (R8), and the manager annotation format and parser (R6). Error text may name keys but not values

### Storage, flags and roles

- [ ] T013 Create the strategies `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretimport/strategy.go` with `storage/storage.go` for each, including `/status`. Main resources ignore status writes, and status endpoints ignore spec writes. The one exception is that `PrepareForCreate` on imports keeps `status.exportUID` for the wrapper in T025 (R3). Enforce `SecretImport.status.exportUID` as defined in `data-model.md`. Constructors take the operator policy so that validation can use `administratorLabelKeys` and the registered cluster IDs. Maintain `metadata.generation`. Add strategy and storage tests
- [ ] T014 Create `pkg/registry/sharing/rest/storage_sharing.go` and register it in `pkg/controlplane/instance.go` with the group disabled by default. Pass in the operator policy, authorizer and a loopback client. Update `pkg/kubeapiserver/default_storage_factory_builder.go` and give the group priority 15600 in `cmd/kube-apiserver/app/aggregator.go`
- [ ] T015 Add `--secret-sharing-config-file` to kube-apiserver in `cmd/kube-apiserver/app/options/options.go`, `cmd/kube-apiserver/app/options/validation.go` and `cmd/kube-apiserver/app/server.go`. Load it at startup, fail on an invalid file, and reject the flag when the gate is off. Extend `cmd/kube-apiserver/app/options/options_test.go` (depends on T010, T014)
- [ ] T016 [P] Add the `view`, `edit` and `system:controller:secret-sharing-controller` rules from `contracts/api.md` ("Default roles"), only when the gate is on, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `controller_policy.go`. Regenerate the `testdata/*-featuregates.yaml` fixtures with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`, and check that no user-facing role has `push`, `/status` writes or `shareddata`
- [ ] T017 [P] Add storage fixtures for `secretexports` and `secretimports` to `test/integration/etcd/data.go` and pass `make test-integration WHAT=./test/integration/etcd` (depends on T014)

### Controller configuration

- [ ] T018 [P] Define the component configuration (concurrent syncs, default 50, and the config file path) in `pkg/controller/secretsharing/config/types.go` and `pkg/controller/secretsharing/config/v1alpha1/`, following `pkg/controller/evictionrequest/config/`. Wire it into `pkg/controller/apis/config/types.go`, `pkg/controller/apis/config/v1alpha1/defaults.go` and `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`
- [ ] T019 Add `--concurrent-secret-sharing-syncs` (range 1 to 200) and `--secret-sharing-config-file` in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go`, wire them into `cmd/kube-controller-manager/app/options/options.go`, and extend `cmd/kube-controller-manager/app/options/options_test.go`. An invalid file must stop startup (depends on T010, T018)
- [ ] T020 Create the integration harness in `IT/main_test.go` and `IT/util_test.go`: start a kube-apiserver with the gate, RBAC, the API group and an optional config file; provide `edit` and `view` clients per namespace; start the controller in-process with an injectable REST transport so that a test can stall chosen watches; and wait helpers for conditions and copies. The controller start function is filled in by T031
- [ ] T021 Run `make update` from the repository root, then `make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/secretsharing/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy ./cmd/kube-apiserver/app/options ./cmd/kube-controller-manager/app/options"` and `make test-integration WHAT=./test/integration/etcd`

**Checkpoint**: The API can be served behind the gate, but nothing is synced. Do not ship this state alone: the permission checks arrive in T024 and T025

---

## Phase 3: User Story 1 - Share a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: An owner exports a Secret to named or selected namespaces, and those namespaces import a synced local copy without a ticket.

**Independent Test**: With `edit` users in two namespaces, create an export and an import and see the copy appear. A third, unlisted namespace gets nothing.

### Tests for User Story 1 ⚠️

- [ ] T022 [P] [US1] Write admission tests as `edit` users in `IT/admission_test.go`: byte-identical `403` for missing and unlisted exports (US1.2, US1.3); no read access to the source (US1.6); missing create or update permission on the target; create-through-apply hits the same checks; user-supplied `status.exportUID` is discarded; labels and age of a namespace give no access (US1.7); a selector with an unpermitted key; an unregistered `clusterID`; a namespaced Role with `*` on everything cannot create a push export, convert to one, or edit one; received copies cannot be exported even after their annotations are stripped; token Secrets are refused; GC-only updates pass
- [ ] T023 [P] [US1] Write sync tests in `IT/share_test.go`: the copy appears with `Synced=True` (US1.1); key subset with mapping (US1.4); source, target name and kind are immutable (US1.5); a namespace listed before it exists syncs on first import (US1.8), with a warning when the export is created; a newly added consumer can import at once (FR-015); type falls back to `Opaque`; source labels and annotations are not copied; an unmanaged Secret with the target name is left untouched

### Implementation for User Story 1

- [ ] T024 [P] [US1] Implement the export storage wrapper in `pkg/registry/sharing/secretexport/storage/policybased/storage.go` for `Create` and `Update`, including create-through-apply, modelled on `pkg/registry/rbac/role/policybased/storage.go`. Apply the export rows of the check table in R2, with `push` at cluster scope and also for changes that convert a push export to pull. Refuse received copies and token Secrets with `422` (R8), and warn about listed namespaces that do not exist (`SecretExport.spec.consumers.namespaces` in `data-model.md`). Unit-test each row and the GC exemption
- [ ] T025 [P] [US1] Implement the import storage wrapper in `pkg/registry/sharing/secretimport/storage/policybased/storage.go`. Check target permissions first, then use live reads of the export and namespace and the `policy` package (R4). Produce the `403` for missing, deleting and unlisted exports from one code path. Overwrite the whole status with `SecretImport.status.exportUID` for local imports and clear it for remote ones, as defined in `data-model.md`; never skip this step for privileged callers. Reject a target that is the source Secret itself (`SecretImport.spec.target.name` in `data-model.md`). Updates that change the spec repeat the target check only. Unit tests use a fake authorizer
- [ ] T026 [US1] Put both wrappers in place in `pkg/registry/sharing/rest/storage_sharing.go` so that no unwrapped main-resource storage is served, and make T022 pass
- [ ] T027 [P] [US1] Implement batched, ordered live reads in `pkg/controller/secretsharing/snapshot.go` exactly as in R5: export, Secret, export again, then the namespace if labels matter. Restart on a changed UID or Secret name. A request joins the next round to start, never one in progress. A failed read is an error, not an empty result (FR-025). Unit-test with controlled interleavings: removal then rotation between any two reads, and a request that arrives during a round
- [ ] T028 [P] [US1] Implement writing of import copies in `pkg/controller/secretsharing/copies.go`: create with label, manager annotation and controller ownerReference as in the "Managed copy" table of `data-model.md`; update with a resourceVersion precondition; report `NameConflict` for unmanaged targets, other managers, `immutable: true` and a different type; map quota, policy, size and terminating-namespace failures to `WriteRefused` with HTTP code and API reason only. Identify the manager by UID, never by label (FR-022). Never delete. Unit tests cover each outcome
- [ ] T029 [P] [US1] Implement import status in `pkg/controller/secretsharing/status.go`: the `Synced` condition (`SecretImport.status.conditions`) with the reasons from the "Import sync states" table, plus `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion` and `SecretImport.status.target`, each as defined in `data-model.md`. Write through `/status` from a separate queue
- [ ] T030 [US1] Implement local import reconciliation in `pkg/controller/secretsharing/import.go`: evaluate reasons in the table order of `data-model.md`, compare the export UID with `status.exportUID`, never sync a local import whose UID is empty, and skip live reads when caches show the copy is current. Report ConfigMap targets as `ConfigMapNotPermitted` until T056. Ignore remote imports until T066 (depends on T027, T028, T029)
- [ ] T031 [US1] Create `pkg/controller/secretsharing/controller.go` with informers, the indexes and separate queues from plan.md ("Controller"), per-item backoff, namespace, Secret, export and import handlers, and a 10-minute resync. Complete the harness start function in `IT/util_test.go`
- [ ] T032 [US1] Register `secret-sharing-controller` behind the gate in `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/sharing.go`, `cmd/kube-controller-manager/app/controller_descriptor.go` and `cmd/kube-controller-manager/app/controllermanager_test.go`, using the client rate limits in R15. Make T023 pass
- [ ] T033 [P] [US1] Add `kubectl create secretexport` and `kubectl create secretimport` with all flags in `contracts/cli-and-observability.md` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` and `create_secretimport.go`, with tests, and register them in `create.go`. Omit `spec.keys` when no `--key` is given, and reject `--consumer-selector` together with `--all-namespaces-consumer`

**Checkpoint**: Quickstart step 1 works. This is the smallest demonstrable slice

---

## Phase 4: User Story 2 - Rotate once, and stop sharing when asked (Priority: P1)

**Goal**: Rotations reach current consumers within a minute. Removed consumers keep their last copy and never get a later value.

**Independent Test**: Rotate with several consumers, remove one, rotate again. It keeps the old value while the others update.

### Tests for User Story 2 ⚠️

- [ ] T034 [P] [US2] Write `IT/rotation_test.go`: rotation reaches all listed consumers (US2.1); removal keeps the copy and reports `NotAConsumer` and `listed: false` (US2.2); listing again resumes (US2.4); deleted and recreated exports yield `ExportMissing` with the copy kept (US2.5); missing source or key keeps the last complete copy (US2.6); a namespace label change that ends a selector match counts as removal; edited or deleted copies are restored only while authorized; quota failure in one namespace does not delay another
- [ ] T035 [P] [US2] Write the leak test in `IT/revocation_test.go`: stall the controller's export watch, remove a consumer, rotate, and assert that the new value never appears in the removed namespace (US2.3, SC-003). Repeat with a controller restart between removal and rotation
- [ ] T036 [P] [US2] Write `IT/cleanup_test.go` with the garbage collector running: deleting an import deletes the copy created for it and nothing else (US2.7); deleting it with `--cascade=orphan` semantics releases the copy

### Implementation for User Story 2

- [ ] T037 [US2] Handle loss and return of authorization in `pkg/controller/secretsharing/import.go` and `controller.go`: every stop reason leaves the copy untouched, copies are restored on drift only after a fresh authorized snapshot, and changes to namespace labels, exports and source Secrets each enqueue the affected imports
- [ ] T038 [US2] Implement local export status in `pkg/controller/secretsharing/status.go`: `SecretExport.status.consumers`, `SecretExport.status.conditions` and `SecretExport.status.observedGeneration` as defined in `data-model.md`, with the entry limit and coalescing in R14, written as a merge patch that leaves `remoteConsumers` alone. Entries carry `listed` as in decision 2 above. Unit-test the limit, `ConsumersTruncated`, coalescing and entry removal when an import is deleted
- [ ] T039 [US2] Implement release in `pkg/controller/secretsharing/copies.go`: when a live read confirms that the recorded manager is gone or no longer wants the target, remove the sharing label and annotations and leave data unchanged (R6). Skip objects that garbage collection is about to delete through their ownerReference. Make T034 to T036 pass

**Checkpoint**: Quickstart steps 1 and 2 work. US1 and US2 together are the MVP worth piloting

---

## Phase 5: User Story 3 - Push platform material to every namespace (Priority: P2)

**Goal**: An administrator publishes one Secret to every namespace that accepts pushes, including future ones.

**Independent Test**: Push with an empty selector as administrator and see delivery only to opted-in namespaces. An `edit` user cannot do the same.

### Tests for User Story 3 ⚠️

- [ ] T040 [P] [US3] Write `IT/push_test.go`: delivery only to labelled, non-excluded namespaces (US3.1, US3.4); a namespace created later receives it (US3.2); an `edit` user is refused with a message naming `push` (US3.3); removing the accept-push label keeps the copy, stops updates and is reported as in decision 2 (US3.5); deleting the export or converting it to pull releases copies in place (FR-019); changing `targetName` releases the old copies; the exporting namespace is skipped, so the source Secret is untouched even with an empty selector and adoption requested; two push exports with one target leave the first in charge

### Implementation for User Story 3

- [ ] T041 [US3] Extend `pkg/controller/secretsharing/copies.go` to write push copies: no ownerReference, manager kind `SecretExport`, metadata as in the push column of "Managed copy" in `data-model.md`, and the target name and kind from `SecretExport.spec.push` in `data-model.md`. A copy stripped of its manager annotation is a `NameConflict` (R6)
- [ ] T042 [US3] Implement `pkg/controller/secretsharing/push.go`: one queue item per export and namespace, eligibility from `policy`, snapshots from `snapshot.go` with the namespace always read live, and failures reported per namespace. Report ConfigMap targets as not permitted until T056 (depends on T041)
- [ ] T043 [US3] Connect push in `pkg/controller/secretsharing/controller.go` and `status.go`: enqueue on namespace creation, label or phase change, on export change, and on drift found through the manager UID index; add push consumer entries with reasons to `SecretExport.status.consumers` (`data-model.md`); release copies through T039. Make T040 pass

**Checkpoint**: Quickstart step 3 works

---

## Phase 6: User Story 4 - Move off an existing replicator without downtime (Priority: P2)

**Goal**: Existing same-named Secrets are taken over in place, only on request.

**Independent Test**: Sync onto a pre-created Secret without and with takeover. The first reports a conflict; the second updates in place.

### Tests for User Story 4 ⚠️

- [ ] T044 [P] [US4] Write `IT/takeover_test.go`: conflict without a request (US4.1); in-place takeover with the same object UID, a watch that never sees a delete, and exactly one `Adopted` event across a controller restart (US4.2); the first manager keeps a contested target even with adoption requested (US4.3); deleting the import leaves an adopted Secret without sharing metadata (US4.4), also when its annotations were stripped first; immutable, differently typed and otherwise controller-owned targets are never adopted; push adoption works and needs T043

### Implementation for User Story 4

- [ ] T045 [US4] Implement takeover in `pkg/controller/secretsharing/copies.go` under the rules in R7, for imports (`SecretImport.spec.target.adoptionPolicy` in `data-model.md`) and push exports (`SecretExport.spec.push` in `data-model.md`). Keep unrelated labels and annotations, mark the copy as adopted, and add no ownerReference. Unit-test each refusal
- [ ] T046 [US4] Record adoption in `pkg/controller/secretsharing/status.go` and `import.go`: set `SecretImport.status.target` (`data-model.md`), let it take precedence over stripped annotations, emit `Adopted` after the update succeeds and once per object UID on the import or export and on the target, and release rather than delete adopted copies when the import goes. Make T044 pass

**Checkpoint**: Quickstart step 4 works

---

## Phase 7: User Story 5 - Diagnose an import without reading values (Priority: P2)

**Goal**: A `view` user can tell whether an import is healthy and why not.

**Independent Test**: As a `view` user, inspect one healthy import and one per failure reason. The cause is clear and no value is visible.

### Tests for User Story 5 ⚠️

- [ ] T047 [P] [US5] Write `IT/diagnose_test.go`: as a `view` user, read a healthy import (US5.1) and one import per local failure reason, each with a distinct reason and a next step in the message (US5.2); status writes by `edit` and `view` are refused
- [ ] T048 [P] [US5] Write the sentinel scan in `IT/sentinel_test.go`: use a known value as Secret data and in the denial text of a webhook that rejects the copy, then search import and export status, events, metrics, captured logs, API errors and audit output for the raw and base64 forms (FR-038). Make the scan reusable for T058

### Implementation for User Story 5

- [ ] T049 [US5] Write the message for every reason in `pkg/controller/secretsharing/status.go`, each with cause and next step as in `contracts/cli-and-observability.md`, and emit the listed events on state changes only, with the objects given there. Unit-test that every reason constant has a message
- [ ] T050 [P] [US5] Add the metrics from `contracts/cli-and-observability.md` in `pkg/controller/secretsharing/metrics/metrics.go`, with label values limited to the known sets, and tests
- [ ] T051 [US5] Record the metrics from `pkg/controller/secretsharing/controller.go`, `import.go`, `push.go` and `status.go`; measure duration from the observed source change to the write (depends on T049, T050)
- [ ] T052 [P] [US5] Add `kubectl get` columns for both kinds in `pkg/printers/internalversion/printers.go` and `printers_test.go`, as in `contracts/cli-and-observability.md`
- [ ] T053 [P] [US5] Add describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with tests that fail if the source or copy is ever requested
- [ ] T054 [US5] Run T047 and T048 in `test/integration/secretsharing` and fix every leak or missing reason they show

**Checkpoint**: Quickstart step 5 works for local failures. US5.3 (peer bodies) is covered by T058 because it needs peers

---

## Phase 8: User Story 6 - Consume shared data as a ConfigMap (Priority: P3)

**Goal**: A consumer can take the data as a ConfigMap if the owner allows it.

**Independent Test**: Import the same export as a ConfigMap before and after the owner permits it.

### Tests for User Story 6 ⚠️

- [ ] T055 [P] [US6] Write `IT/configmap_test.go`: permitted output with byte-identical text and binary values (US6.1); refusal with `ConfigMapNotPermitted` and no object (US6.2); withdrawing permission keeps the copy but stops a later rotation, also with the export watch stalled (US6.3); a push export with ConfigMap output needs no `configMapPolicy`, which stays closed to imports of the same export (FR-026)

### Implementation for User Story 6

- [ ] T056 [US6] Add ConfigMap encoding (R16) to `pkg/secretsharing/payload/payload.go` with round-trip tests, and ConfigMap writing, conflicts, adoption and release to `pkg/controller/secretsharing/copies.go`. In `import.go` and `push.go`, replace the temporary refusals from T030 and T042 with the `configMap` policy decision on every snapshot, enforcing `SecretExport.spec.configMapPolicy` and `SecretImport.spec.target.kind` as defined in `data-model.md`
- [ ] T057 [US6] Add the ConfigMap informer, manager index and drift handling in `pkg/controller/secretsharing/controller.go`, and make T055 pass

**Checkpoint**: Quickstart step 6 works

---

## Phase 9: User Story 7 - Import from a connected peer cluster (Priority: P3)

**Goal**: After operators connect two clusters, teams import across them by naming the cluster.

**Independent Test**: Share to one remote namespace and see sync and rotation. Unlisted namespaces, unregistered clusters and ordinary workloads of the peer are refused.

### Tests for User Story 7 ⚠️

- [ ] T058 [P] [US7] Write `IT/remote_test.go` with two API servers that have distinct ServiceAccount issuers: first sync and rotation (US7.1); an unknown cluster contacts nothing (US7.2); an unreachable peer and an unlisted consumer keep the copy with the right category (US7.6); rotation arrives within 2 minutes (SC-002); ConfigMap permission applies remotely (FR-027); a recreated remote export yields `ExportMissing` or, where the peer's `404` hides the cause, `RemoteUnavailable` with `NotSharedOrMissing`, and never new data; one dead peer delays neither another peer nor local sync. Extend `IT/sentinel_test.go` with peer response bodies and audit output (US5.3)
- [ ] T059 [P] [US7] Write `IT/endpoint_test.go` for `shareddata`, using the authentication setup documented in `contracts/configuration.md`, stored in `IT/testdata/peer-authentication.yaml`: another ServiceAccount from the peer is refused with the `sub` rule and, in a second run, without it (US7.3); a token for peer A fails at peer B (US7.4); cluster-admin is refused; identical `404` for missing, unlisted and wrong UID; removal followed by rotation returns nothing; audit events carry both annotations and no body (FR-040)

### Implementation for User Story 7

- [ ] T060 [P] [US7] Add `SecretSharingConfiguration.peers` (`data-model.md`) to `pkg/secretsharing/apis/config/`, with the URL, cluster ID and trust-root rules in `contracts/configuration.md`, replacing the temporary rejection from T010. Test duplicates, `http`, user info, queries, fragments and bad PEM. Have the import strategy in `pkg/registry/sharing/secretimport/strategy.go` accept only registered IDs for `SecretImport.spec.source.clusterID` (`data-model.md`)
- [ ] T061 [US7] Implement the endpoint in `pkg/registry/sharing/secretexport/storage/shareddata.go` as specified in `contracts/api.md`: check the caller's username and UID before any lookup, take the cluster only from the username, read in the R5 order, return one `404` for all hidden cases, never return renamed or unshared keys, and set the audit annotations. Unit-test the identity check and every outcome
- [ ] T062 [US7] Add the coalescing recorder for `SecretExport.status.remoteConsumers` (`data-model.md`) to `pkg/registry/sharing/secretexport/storage/shareddata.go`, with the interval and expiry in R14, conflict retries and a flush on shutdown. In `pkg/registry/sharing/secretexport/strategy.go`, recompute `listed` for remote entries when the spec changes. Test expiry and that a slow status write never delays a response
- [ ] T063 [US7] Serve `secretexports/shareddata` from `pkg/registry/sharing/rest/storage_sharing.go`, and add the unbound, unaggregated `system:sharing-peer` role in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` with its fixtures. Make T059 pass
- [ ] T064 [P] [US7] Implement the peer client and failure categories in `pkg/controller/secretsharing/peer/client.go` as in R13: one client per peer, TLS always verified, automatic redirects off, up to 3 approved `307` or `308` redirects, the token attached only after the location check, and time and size limits. Test against hostile servers in `client_test.go`: an unapproved host and another path on an approved host see no `Authorization` header (US7.5); a redirect loop; an oversized body; an expired certificate; a body with sensitive text that must not appear in the error
- [ ] T065 [P] [US7] Implement the token source in `pkg/controller/secretsharing/peer/token.go` as in R12, with one cached token per peer audience, renewal before expiry, and rejection of tokens valid for over an hour. Create the `kube-system/secret-sharing-controller` ServiceAccount if missing (decision 4). Use `RootClientBuilder`, passed in from `cmd/kube-controller-manager/app/sharing.go`
- [ ] T066 [US7] Implement `pkg/controller/secretsharing/remote.go`: one queue and worker set per peer, refresh at `SecretSharingConfiguration.remoteRefreshPeriod` (`data-model.md`), probing and backoff as in R13, a fresh successful fetch before every write, and the client rules in `contracts/api.md`. Set `SecretImport.status.exportUID` after the first successful fetch and before the first write, and set `SecretImport.status.remoteFailure`, both as defined in `data-model.md`. Report `UnknownPeer` without any connection if the ID is no longer registered. Rename keys locally (depends on T064, T065)
- [ ] T067 [US7] Start the peer queues in `pkg/controller/secretsharing/controller.go`, and record remote fetch metrics and `RemoteUnavailable` events in `pkg/controller/secretsharing/metrics/metrics.go` and `status.go`. Make T058 pass (depends on T063, T066)
- [ ] T068 [P] [US7] Add `secretexports/shareddata` in group `sharing.k8s.io` to the `Metadata` audit rule for Secrets in `cluster/gce/gci/configure-helper.sh`, ahead of the broader rules (FR-040)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Proof across stories, documentation and final verification (plan slice 7)

- [ ] T069 [P] Write the gate test in `IT/gate_test.go`: with the gate off nothing is written and copies survive a running garbage collector; after it is turned on again, a consumer removed in the meantime gets no new value (FR-042)
- [ ] T070 [P] Write `BenchmarkRotation` in `IT/benchmark_test.go` with 5,000 consuming namespaces. Report the p99 and maximum delay and the export's size in etcd against the limits in `quickstart.md` ("Scale"). Fix any miss before going on
- [ ] T071 [P] Add an e2e test for sharing, rotation, removal and push in `test/e2e/auth/secret_sharing.go`, restricted by the feature gate label
- [ ] T072 [P] Add tests for the create, get and describe commands to `test/cmd/create.sh`, run only when the server supports the resources
- [ ] T073 [P] Write the draft guide in `specs/001-cross-namespace-secret-sharing/docs/guide.md` (FR-045): sharing; removing a consumer, including that it keeps the last value until rotation; namespace names being reused; recreated exports; replicator migration, stopping the replicator first; ConfigMap exposure (FR-027); push permission and restricting push namespaces; controlling designated label keys with a ValidatingAdmissionPolicy (R9); peer setup and disconnection, including unique issuers; and audit rules. Copy the peer authentication example from `IT/testdata/peer-authentication.yaml`
- [ ] T074 Run `make update` and `make verify` from the repository root. Resolve API linter findings in the types, and add an entry to `hack/kube-api-linter/exceptions.yaml` only with a reason
- [ ] T075 Run every automated check and the local-cluster steps in `specs/001-cross-namespace-secret-sharing/quickstart.md`, including "Turning it off", and correct the code or the quickstart where they disagree

---

## Merge Blockers Outside This Task List

These need people or other branches, so they are not checkboxes and do not hold up implementation:

- Rebase onto the 1.39 development branch, move the gate entry and the `prerelease-lifecycle-gen:introduced` markers to 1.39, and run `make update` (R18).
- An accepted KEP, API review and SIG Auth security review.
- PRD owners' confirmation of the departures in spec.md, and review of the **(assumed)** items in research.md and the decisions above.
- The pull request must disclose AI use. Its human author is responsible for all submitted changes; see `CONTRIBUTING.md`.

---

## Dependencies & Execution Order

### Phase and Story Dependencies

```text
Setup ─> Foundational ─> US1 ─> US2 ─┬─> US3 ─┐
                                     ├─> US4 ─┤
                                     ├─> US5 ─┼─> Polish
                                     ├─> US6 ─┤
                                     └─> US7 ─┘
```

- **US1** needs only the foundation. **US2** extends the US1 controller.
- **US3 to US7** need US2: US3 and US4 use release (T039), and the others use its status handling. They can be built in any order, with these exceptions:
  - The push case in T044 needs US3. Skip it if US4 comes first.
  - The push parts of T051 and T055 to T057 need US3.
  - T058 reuses the scan from T048 (US5), and its ConfigMap case needs US6.
- **Polish** needs every story that is being delivered. T069 needs only US2.

### Within Each Story

- Integration tests first, then packages without dependencies, then reconcilers, then wiring.
- `copies.go`, `status.go`, `import.go` and `controller.go` in `pkg/controller/secretsharing/` are shared by most stories. Stories built in parallel will conflict there and need to coordinate.

### Parallel Opportunities

- **Setup and Foundational**: T003 alongside T002. After T007: T010, T011, T012, T016 and T018. After T008: T009. After T014: T017.
- **Across stories**: after US2, the packages that touch no shared controller file (T050, T052, T053, T060, T064, T065, T068) can start at once.

---

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-005, FR-007 (exports) | T004, T008, T011, T012, T022, T024 |
| FR-006 (consumer status) | T038, T043, T062 |
| FR-008 to FR-012, FR-015 (imports) | T008, T011, T012, T022, T023, T025 |
| FR-013, FR-014 (authorization over time) | T027, T030, T034, T035, T037, T061, T066 |
| FR-016 to FR-019 (push) | T024, T040 to T043 |
| FR-020 to FR-025 (local copies) | T012, T027, T028, T036, T039, T044 to T046 |
| FR-026 to FR-028 (ConfigMap) | T004, T055 to T057, T058, T073 |
| FR-029 to FR-035 (peers) | T058 to T067 |
| FR-036 to FR-039 (observability) | T029, T047 to T054, T064, T067 |
| FR-040 (audit) | T059, T061, T068, T073 |
| FR-041 (roles) | T016, T047 |
| FR-042 (gate) | T002, T014, T032, T069 |
| FR-043 (excluded namespaces) | T010, T011, T040 |
| FR-044, FR-045 (kubectl, documentation) | T033, T052, T053, T072, T073 |

SC-001 is measured by T070, SC-002 by T058 and SC-003 by T035 and T059. SC-008 to SC-010 depend on pilots and other projects, and cannot be verified here.

---

## Parallel Examples

```text
US1: T022 + T023 (tests), then T024 + T025 + T027 + T028 + T029 + T033
US2: T034 + T035 + T036 (tests), then T037 to T039 in order
US3: T040, then T041 to T043 in order; run beside T050, T052 and T053
US4: T044, then T045 and T046 in order
US5: T047 + T048 (tests), then T049 + T050 + T052 + T053
US6: T055, then T056 and T057 in order
US7: T058 + T059 (tests), then T060 + T064 + T065 + T068
Polish: T069 + T070 + T071 + T072 + T073
```

---

## Implementation Strategy

### MVP First

1. Complete Setup, Foundational and US1 (T001 to T033). Validate with quickstart step 1.
2. Add US2 (T034 to T039) **before any pilot**. US1 already refuses unauthorized writes, but only US2 proves revocation under a lagging cache and shows owners who still receives the data.

### Incremental Delivery

Each story after US2 is a separate increment that can be reviewed alone behind the gate. Suggested order: US3, US4, US5, US6, US7. Plan slice 3 ships US1, US2, US4 and US5 together; choose that order instead if replicator migration matters more than push.

### Commits

Commit after each task or logical group. Fold review fixes into the commits they correct. Commit messages contain no mentions and no issue-closing keywords.
