---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because plan.md (Testing) and `AGENTS.md` ask for them. Each story starts with an integration test that fails until the story is done. Unit tests belong to the task that adds the code.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with adjacent [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves
- `R1` to `R18` are sections of research.md. `FR-` and `SC-` numbers are from spec.md.

## Rules for every task

- Paths are relative to the repository root. `STAGING` means `staging/src/k8s.io`.
- Never hand-edit generated files. Run `make update` and commit its output with the change that caused it.
- Every new `.go` file needs the header from `hack/boilerplate/boilerplate.go.txt`.
- Tests that enable the gate must first set emulation version 1.39, as R2 describes. Real binaries cannot enable it until master opens for 1.39.
- Shared values, peer credentials and raw error text from a peer or the local API never go into status, events, logs, metrics or returned errors (FR-039).
- Until its story lands, the controller writes nothing for a push export, a ConfigMap target, a remote import or an import with no `exportUID`.

## Decisions made while generating tasks

- **One package beyond the plan's layout**: `pkg/apis/sharing/projection/` holds the source type, copy, key and content rules. The controller and the data endpoint both need them, and a registry package should not import a controller.
- **Flags arrive with their story**: push source designation with US3, peer settings with US6. No flag exists before it does something.
- **kubectl flags arrive with their story** too, on top of the base commands from US1.
- **Wiring the plan does not list**, found in this checkout: three more `import_known_versions.go` files, `STAGING/kubectl/pkg/scheme/install.go`, and the API linter exceptions.

---

## Phase 1: Setup

**Purpose**: Gate and empty API group

- [X] T001 Declare `CrossNamespaceSecretSharing` (alpha at 1.39, default off, no dependencies) in `pkg/features/kube_features.go`, in all three places `EvictionRequestAPI` appears there. Do not change `DefaultKubeBinaryVersion` (R2)
- [X] T002 Create the empty `sharing.k8s.io/v1alpha1` group, following `lifecycle.k8s.io`: `doc.go` and `register.go` in `STAGING/api/sharing/v1alpha1/`, `pkg/apis/sharing/` and `pkg/apis/sharing/v1alpha1/`; `pkg/apis/sharing/install/install.go`; and the group version in `hack/lib/init.sh`
- [X] T003 [P] Add `OWNERS` files for the new directories `pkg/apis/sharing/`, `pkg/registry/sharing/`, `pkg/controller/secretsharing/`, `plugin/pkg/admission/secretsharing/` and `test/integration/secretsharing/`, copying the approver aliases used by `plugin/pkg/admission/certificates/OWNERS`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The served API, its permissions, the shared rules and a controller that starts but delivers nothing

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and validation

- [X] T004 Define the external types in `STAGING/api/sharing/v1alpha1/types.go`, with `introduced=1.39` lifecycle tags, protobuf tags, list-type markers and declarative validation tags where they can express the rule (R18). Constrained fields and their canonical definitions:
  - Export spec, from `data-model.md`: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.distribution`, `SecretExport.spec.push`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.as`, `SecretExport.spec.push.adoptionPolicy`, `SecretExport.spec.configMapPolicy`, `SecretExport.spec.remoteConsumers`
  - Export status, from `data-model.md`: `SecretExport.status.observedGeneration`, `SecretExport.status.conditions`, `SecretExport.status.consumerCounts`, `SecretExport.status.consumers`, `SecretExport.status.consumersTruncated`
  - Import spec, from `data-model.md`: `SecretImport.spec.source.type`, `SecretImport.spec.source.remote.clusterID`, `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.exportUID`, `SecretImport.spec.targetName`, `SecretImport.spec.as`, `SecretImport.spec.keyMapping`, `SecretImport.spec.adoptionPolicy`
  - Import status, from `data-model.md`: `SecretImport.status.observedGeneration`, `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceResourceVersion`, `SecretImport.status.target.uid`, `SecretImport.status.target.adopted`
  - `SecretExportData` and its query options type (`consumerNamespace`, `as`), from `contracts/peer-data.md`; tag the options type for conversion from `net/url.Values`, as `PodLogOptions` is
  - Constants for every condition reason, label and annotation in `data-model.md`
- [X] T005 Add matching internal types in `pkg/apis/sharing/types.go` and register them in `pkg/apis/sharing/register.go`; add `pkg/apis/sharing/v1alpha1/defaults.go` with the defaults in `data-model.md` for `SecretExport.spec.distribution`, `SecretExport.spec.push`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.as`, `SecretExport.spec.push.adoptionPolicy`, `SecretExport.spec.configMapPolicy`, `SecretImport.spec.source.type`, `SecretImport.spec.as` and `SecretImport.spec.adoptionPolicy`, with a `defaults_test.go`
- [X] T006 Write handwritten validation in `pkg/apis/sharing/validation/validation.go` for the cross-field and update rules that tags cannot express, with table tests in `validation_test.go`. Rules are canonical in `data-model.md`:
  - `SecretExport.spec.keys` (nil versus empty list), `SecretExport.spec.consumers.namespaceSelector` (exclusive with `SecretExport.spec.consumers.namespaces` when empty), `SecretExport.spec.push` (only with `Push`), `SecretExport.spec.push.as` and `SecretExport.spec.configMapPolicy` (dependence on each other and on keys), and immutability of `SecretExport.spec.push.targetName` and `SecretExport.spec.push.as`
  - `SecretImport.spec.source.remote.clusterID` (by source type), `SecretImport.spec.keyMapping` (unique `to`), and immutability of `SecretImport.spec.source.type`, `SecretImport.spec.source.remote.clusterID`, `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.exportUID`, `SecretImport.spec.targetName` and `SecretImport.spec.as`
  - `SecretExport.status.consumers` size limit on status updates
- [X] T007 Wire the group into `pkg/controlplane/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `cmd/kube-apiserver/app/aggregator.go` (unused priority), `STAGING/kubectl/pkg/scheme/install.go` and `STAGING/api/roundtrip_test.go`
- [X] T008 Add `pkg/apis/sharing/fuzzer/fuzzer.go` so that defaulted fields round-trip, and register it and the install package in `pkg/api/testing/`
- [X] T009 Run `make update`; add justified entries to `hack/kube-api-linter/exceptions.yaml` only for findings that `data-model.md` requires; confirm `make test WHAT="./pkg/apis/sharing/... ./pkg/api/testing ./staging/src/k8s.io/api"` passes
- [X] T010 [P] Add declarative validation tests for both kinds in `test/declarative_validation/sharing/secretexport/declarative_validation_test.go` and `test/declarative_validation/sharing/secretimport/declarative_validation_test.go`, following `test/declarative_validation/lifecycle/`

### Shared rules

- [X] T011 [P] Implement consumer matching in `pkg/apis/sharing/consumers/consumers.go`, with table tests in `consumers_test.go`. Inputs are a `v1alpha1` export spec, a namespace, and the excluded and trusted-label settings. Results distinguish listed, not listed and untrusted selector key. Provide separate functions for pull and remote matching, and for "does this need the live Namespace". Implement the union, omitted, empty and exclusion rules of FR-003, FR-004 and FR-045, with fields defined in `data-model.md` as `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector` and `SecretExport.spec.remoteConsumers`
- [X] T012 [P] Implement source and Secret projection rules in `pkg/apis/sharing/projection/projection.go`, with tests in `projection_test.go`: refuse token types and any Secret with a marker from the Local copy section of `data-model.md` (FR-005); select keys per `data-model.md` `SecretExport.spec.keys`; rename per `data-model.md` `SecretImport.spec.keyMapping`; detect missing keys, key conflicts, missing keys for typed Secrets and excess size. Return typed results carrying a reason and an offending key or limit, never a value

### Registry and permissions

- [X] T013 [P] Implement the `SecretExport` strategy in `pkg/registry/sharing/secretexport/strategy.go`, and main and status storage in `pkg/registry/sharing/secretexport/storage/storage.go`, with tests. Spec writes cannot change status and status writes cannot change spec
- [X] T014 [P] Implement the `SecretImport` strategy in `pkg/registry/sharing/secretimport/strategy.go`, and storage in `pkg/registry/sharing/secretimport/storage/storage.go`, with tests. An update that omits `exportUID` keeps the stored value (R15; `data-model.md` `SecretImport.spec.exportUID`)
- [X] T015 Add `pkg/registry/sharing/rest/storage_sharing.go`, serving nothing when the gate is off. Install it and add the version to the alpha list in `pkg/controlplane/instance.go`; update `pkg/controlplane/instance_test.go` and `test/integration/etcd/data.go` (depends on T013, T014)
- [X] T016 [P] Add table columns for both kinds in `pkg/printers/internalversion/printers.go`, with tests in `printers_test.go`: source, distribution, listed count and Ready for exports; export, target, Synced and reason for imports
- [X] T017 Add gated RBAC per the Permissions section of `contracts/api.md`: `view` and `edit` rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and the controller ClusterRole in `controller_policy.go`. Leave the peer ClusterRole and token Role to US6. Add a test in `policy_test.go` that enables the gate at emulation 1.39, because `AllAlpha` does not enable a gate newer than the binary. Assert that neither `view` nor `edit` includes `secretexports/data`, status writes or `bind`, and that roles are unchanged with the gate off

### Controller manager

- [X] T018 Add component config with excluded namespaces, trusted selector labels and concurrent syncs in `pkg/controller/secretsharing/config/` (including `v1alpha1/`), `pkg/controller/apis/config/` (types, defaults, conversion and fuzzer) and `STAGING/kube-controller-manager/config/v1alpha1/types.go`. Add flags with the names and defaults in `contracts/operations.md`, and validation, in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go`; wire them into `options.go` and update `options_test.go`
- [X] T019 Create `pkg/controller/secretsharing/controller.go` with shared typed informers (R7), separate local and export-status queues, workers and clean shutdown. Cap local backoff at 30 s. Handlers queue work, but syncs do nothing yet
- [X] T020 [P] Create `pkg/controller/secretsharing/reasons.go` with one fixed message template and next step for every import and export reason in `data-model.md`, taking only safe arguments (key, limit, category, HTTP status, names), with tests that every reason has a message
- [X] T021 Create `pkg/controller/secretsharing/import_status.go`, which updates conditions and `SecretImport.status.*` as defined in `data-model.md` (`SecretImport.status.observedGeneration`, `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceResourceVersion`, `SecretImport.status.target.uid`, `SecretImport.status.target.adopted`), skips no-op writes, and emits the events in `contracts/operations.md` only on a state change (FR-040), with tests (depends on T020)
- [X] T022 Register the controller: name in `cmd/kube-controller-manager/names/controller_names.go`, gated descriptor and constructor in `cmd/kube-controller-manager/app/sharing.go` using `WithRateLimits(QPS*20, Burst*100)` (R6), entry in `controller_descriptor.go`, and `controllermanager_test.go` (depends on T018, T019)
- [X] T023 Run `make update`, then add the integration harness in `test/integration/secretsharing/main_test.go` and `util_test.go`: API server at `BinaryVersion` 1.39 with RBAC and the group enabled, an in-process controller that can be stopped and restarted, clients for real `view` and `edit` users bound per namespace, and polling helpers. Prove it with a test that `edit` users can create and `view` users can only read (FR-042)

**Checkpoint**: Both kinds can be created and validated, and the controller runs without writing copies

---

## Phase 3: User Story 1 - Share a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: An owner exports a Secret, a listed namespace imports it, and an unlisted namespace gets nothing.

**Independent Test**: With two `edit` users, export from one namespace and import in another; the local Secret appears with the right keys. A third, unlisted namespace is refused with a message that does not reveal whether the export exists.

### Tests for User Story 1

- [X] T024 [US1] Write `test/integration/secretsharing/pull_test.go`, covering US1 acceptance scenarios 1 to 6 as real `edit` users. Compare refusals for missing and unlisted exports for equality apart from requester-supplied names. Also cover a direct call that bypasses admission (plugin disabled) by an unlisted namespace, which must deliver nothing

### Implementation for User Story 1

- [X] T025 [P] [US1] Create the admission configuration API in `plugin/pkg/admission/secretsharing/apis/secretsharing/` (internal, `v1alpha1`, install, validation), following `plugin/pkg/admission/eventratelimit/apis/`, with the group, fields and defaults in `contracts/operations.md`; load it strictly in `plugin/pkg/admission/secretsharing/config.go`
- [X] T026 [US1] Implement the plugin in `plugin/pkg/admission/secretsharing/admission.go`, with tests in `admission_test.go`, for all rows of Admission behavior in `contracts/api.md` except bootstrap (US7). It reads live through the external client and refuses when a check cannot complete (R3):
  - Mutating: on create, overwrite `exportUID` with the resolved UID, or clear it when unresolved or remote (R15; `data-model.md` `SecretImport.spec.exportUID`)
  - Validating: requester checks on create and every spec change, exempting metadata-only updates (R14); source type and copy check; trusted selector keys; consumer check with the fixed refusal text; key collisions; `bind` for setting an empty `exportUID`
  - Test that the controller's own `exportUID` update passes with only the permissions granted in T017
- [X] T027 [US1] Register `SecretSharing` as a default-on plugin in `pkg/kubeapiserver/options/plugins.go`, ordered so that validation sees the final object, and update `plugins_test.go`; confirm it does nothing with the gate off
- [X] T028 [P] [US1] Implement copy ownership in `pkg/controller/secretsharing/target.go`, with tests in `target_test.go`, for import copies per the Local copy section of `data-model.md` and R8: markers, ownership proof, adoption and every adoption refusal, whole-data replacement that keeps consumer-added labels and annotations, `resourceVersion` preconditions, and create races. The `managed-by` label alone never permits a write or delete (FR-019). Adoption follows `data-model.md` `SecretImport.spec.adoptionPolicy`
- [X] T029 [US1] Implement local delivery in `pkg/controller/secretsharing/deliver.go`, with tests in `deliver_test.go`, following plan.md Delivery and R5: read the source live, then the export and any needed namespace live, then check UID, `secretName`, consumer match, type, keys and representation. Test with recorded client actions that the source read precedes the authorization read, that any error other than "not found" writes nothing, and that a source renamed between the reads writes nothing (depends on T028)
- [X] T030 [US1] Connect import events and the local queue to delivery and status in `pkg/controller/secretsharing/controller.go`. On import deletion, strip markers from an adopted object and keep it, including one whose import was deleted while the controller was down (FR-022). Classify local write errors as `WriteFailed` or `InvalidContent` without quoting the API's error text (depends on T021, T029)
- [X] T031 [P] [US1] Add `kubectl create secretexport` and `kubectl create secretimport` in `STAGING/kubectl/pkg/cmd/create/create_secretexport.go` and `create_secretimport.go`, with tests, and register them in `create.go`. Include `--secret`, `--key`, `--to-namespace`, `--to-namespace-selector`, `--to-all-namespaces`, `--from`, `--target`, `--map-key`, import `--adopt-existing`, and the standard create flags, as in `contracts/operations.md`
- [X] T032 [US1] Run `make update` and make `test/integration/secretsharing/pull_test.go` pass

**Checkpoint**: A Secret can be shared between namespaces and no unlisted namespace can obtain it

---

## Phase 4: User Story 2 - Rotate once, and stop sharing when the owner says so (Priority: P1)

**Goal**: Rotation reaches every current consumer within 60 seconds. A removed consumer keeps its copy but gets nothing newer.

**Independent Test**: Rotate with two consumers, remove one, rotate again. Only the remaining consumer has the newest value, and the export shows the removed one as `listed: false`.

### Tests for User Story 2

- [X] T033 [US2] Write `test/integration/secretsharing/rotation_test.go`, covering US2 acceptance scenarios 1 to 6, plus: removal and rotation back to back never leaks the new value; source deleted, then restored; named key missing, then restored; copy edited and copy deleted by hand; and a deleted copy is not restored for a removed consumer

### Implementation for User Story 2

- [X] T034 [US2] Add indexes (exports by source Secret, imports by export, imports by target) and handlers for Secrets, ConfigMaps, exports, namespaces and copies in `pkg/controller/secretsharing/controller.go`, implementing the plan.md Triggers table for pull, with tests in `controller_test.go`. Index lookups must avoid scanning all objects per event
- [X] T035 [US2] Handle loss and return of authorization in `pkg/controller/secretsharing/deliver.go`, with tests: `NotAConsumer`, `ExportMissing` (permanent for a recreated export), `SourceMissing`, `KeyMissing` and `SelectorKeyNotTrusted` all leave the copy untouched, and relisting resumes without user action (FR-016, FR-017, FR-023)
- [X] T036 [US2] Replace a copy when the source type changes, in `pkg/controller/secretsharing/target.go`, with tests: dry-run create, delete with UID and `resourceVersion` preconditions, create, `Recreated` event (R16). A failed dry run leaves the copy in place, and an interrupted replacement recovers on retry. Never replace an adopted object of a different type; report `TargetConflict`
- [X] T037 [US2] Implement export status in `pkg/controller/secretsharing/export_status.go`, with tests in `export_status_test.go`: compute from informers, write at most once every 5 s per export, and follow the entry, count and truncation-order rules in `data-model.md` for `SecretExport.status.consumers`, `SecretExport.status.consumerCounts`, `SecretExport.status.consumersTruncated`, `SecretExport.status.conditions` and `SecretExport.status.observedGeneration`. Test with 4,100 consumers, and with many never-approved imports alongside one removed consumer
- [X] T038 [US2] Make `test/integration/secretsharing/rotation_test.go` pass, and assert the 60 s bounds for propagation and revocation

**Checkpoint**: Both P1 stories work. This is the smallest version worth giving to users

---

## Phase 5: User Story 3 - Push platform credentials to every namespace (Priority: P2)

**Goal**: A designated namespace pushes a Secret into every accepting namespace and takes over replicator copies in place.

**Independent Test**: Push with adoption over existing copies and observe the same UIDs and no delete events, then rotation. The same push from an undesignated namespace writes nothing.

### Tests for User Story 3

- [X] T039 [US3] Write `test/integration/secretsharing/push_test.go`, covering US3 acceptance scenarios 1 to 5. Watch adopted copies for the whole test to prove they are never absent. Also cover: accept label withdrawn, namespace excluded, export's own namespace, import and push competing for one target, export deleted, change from `Push` to `Pull`, and import from a `Push` export (FR-006)

### Implementation for User Story 3

- [X] T040 [US3] Add push source namespaces (default none) to the component config, and `--secret-sharing-push-source-namespaces` to `cmd/kube-controller-manager/app/options/secretsharingcontroller.go`, updating the files listed in T018; run `make update`
- [X] T041 [US3] Add push matching to `pkg/apis/sharing/consumers/consumers.go`, with tests: consumer match, accept label exactly `"true"`, not excluded, and not the export's own namespace (FR-028)
- [X] T042 [US3] Add pushed-copy ownership to `pkg/controller/secretsharing/target.go`, with tests: annotation proof against the live export UID, no owner reference, and adoption per `data-model.md` `SecretExport.spec.push.adoptionPolicy`. Losing the export never deletes a copy (R8)
- [X] T043 [US3] Implement `pkg/controller/secretsharing/push.go`, with tests in `push_test.go`: a separate push queue keyed by export and namespace, designation check, the delivery order of T029 with a live namespace read, and target naming per `data-model.md` `SecretExport.spec.push.targetName`. Record the last sync time on the copy and refresh it without causing a self-triggered write loop (depends on T041, T042)
- [X] T044 [US3] Queue push work on export, source, namespace creation, namespace label and copy changes in `pkg/controller/secretsharing/controller.go`, and index pushed copies by export UID
- [X] T045 [US3] Include push in `pkg/controller/secretsharing/export_status.go`: pushed namespaces and their conflicts, `listed: false` while a formerly pushed copy remains, `PushSourceNotDesignated`, and export events that name the namespace
- [X] T046 [P] [US3] Add `--push`, `--push-target` and export `--adopt-existing` to `STAGING/kubectl/pkg/cmd/create/create_secretexport.go`, with tests; refuse push options given without `--push`
- [X] T047 [US3] Make `test/integration/secretsharing/push_test.go` pass

**Checkpoint**: Replicator migration works without a gap, and app teams cannot push

---

## Phase 6: User Story 4 - Diagnose an import without seeing values (Priority: P2)

**Goal**: A `view` user can find the cause of any failure from status alone, and no value appears anywhere outside the Secrets.

**Independent Test**: As a `view` user, describe healthy and failed imports and identify each cause. Search status, events, logs and metrics for a marker value and find nothing.

### Tests for User Story 4

- [X] T048 [US4] Write `test/integration/secretsharing/diagnose_test.go`: a `view` user sees the reason and next step for each local failure reason in `data-model.md`; a marker value is absent from status, events, captured logs at high verbosity, and `/metrics` across all those paths, including a validating webhook that echoes the object in its refusal; and repeated failing syncs emit one event

### Implementation for User Story 4

- [X] T049 [P] [US4] Add the sync, latency and consumer metrics from `contracts/operations.md` in `pkg/controller/secretsharing/metrics/metrics.go`, with tests in `metrics_test.go`; leave remote fetches to US6
- [X] T050 [US4] Record those metrics in `pkg/controller/secretsharing/controller.go`, `push.go` and `export_status.go`. Latency runs from observing the source change to a successful write, and survives retries (depends on T049)
- [X] T051 [P] [US4] Add describers for both kinds in `STAGING/kubectl/pkg/describe/describe.go`, with tests in `describe_test.go`: conditions with next steps, last sync, source version, key names, consumers with `listed`, truncation notice, and events. They never read the Secret (FR-046)
- [X] T052 [US4] Fix any reason, message or log statement that `diagnose_test.go` shows to be missing, vague or unsafe, in `pkg/controller/secretsharing/reasons.go` and its callers

**Checkpoint**: Every local failure explains itself without exposing a value

---

## Phase 7: User Story 5 - Consume a bundle as a ConfigMap (Priority: P3)

**Goal**: A consumer gets a ConfigMap, but only where the owner named the keys and permitted it.

**Independent Test**: Import as a ConfigMap from an export that permits it and one that does not. Only the first produces a ConfigMap.

### Tests for User Story 5

- [X] T053 [US5] Write `test/integration/secretsharing/configmap_test.go`, covering US5 acceptance scenarios 1 to 3, plus: permission withdrawn (existing ConfigMap kept, no updates), pushed ConfigMap, non-text value, adoption of an existing ConfigMap, and a requester who cannot write ConfigMaps (FR-014)

### Implementation for User Story 5

- [X] T054 [US5] Add ConfigMap projection and the permission check to `pkg/apis/sharing/projection/projection.go`, with tests, per `data-model.md` `SecretExport.spec.configMapPolicy`; a non-UTF-8 value returns `InvalidContent` naming the key
- [X] T055 [US5] Support ConfigMap targets in `pkg/controller/secretsharing/target.go`, `deliver.go` and `push.go`, with tests, per `data-model.md` `SecretImport.spec.as` and `SecretExport.spec.push.as`. Ownership and adoption rules match those for Secrets, where they apply
- [X] T056 [P] [US5] Add `--allow-configmap` and `--push-as` to `create_secretexport.go` and `--target-as` to `create_secretimport.go` in `STAGING/kubectl/pkg/cmd/create/`, with tests and the help warning required by FR-026
- [X] T057 [US5] Make `test/integration/secretsharing/configmap_test.go` pass

**Checkpoint**: ConfigMap copies exist only with the owner's consent

---

## Phase 8: User Story 6 - Share across connected clusters (Priority: P3)

**Goal**: A namespace imports from an operator-registered peer, and neither users nor peers can redirect, replay or impersonate.

**Independent Test**: With two API servers that trust each other, import and rotation work. An unregistered cluster ID, an unlisted namespace and any other ServiceAccount's token are all refused.

### Tests for User Story 6

- [X] T058 [US6] Write `test/integration/secretsharing/peer_test.go` with two API servers, each trusting the other through the `AuthenticationConfiguration` in `contracts/operations.md`. Cover US6 acceptance scenarios 1 to 6 and rotation within 2 minutes. Include another ServiceAccount's token both with and without the operator's subject rule, a stalled peer that must not delay local sync, and a recreated remote export
- [X] T059 [P] [US6] Write `test/integration/secretsharing/peer_security_test.go`: under a policy that logs everything at `RequestResponse`, the marker is absent from `secretexports/data` audit events; responses for missing and unshared exports are identical; and a hostile fake peer's text (body, status line, headers, redirect address) never reaches status, events, logs or metrics

### Serving side

- [X] T060 [P] [US6] Cap the audit level at `Metadata` for `secretexports/data` by wrapping the policy evaluator in `pkg/controlplane/apiserver/config.go`, directly after `s.Audit.ApplyTo`, with tests in `config_test.go` that lower levels are preserved and other resources are unaffected (R12)
- [X] T061 [US6] Implement the endpoint in `pkg/registry/sharing/secretexport/storage/data.go`, with tests in `data_test.go`, following every step of Processing order in `contracts/peer-data.md` and R10 and R11: exact username check, live reads that bypass the watch cache, second export read for authorization, identical 404s, 503 on a persistent mismatch, `Cache-Control: no-store`. Reuse the `consumers` and `projection` packages. Remote consumers are defined in `data-model.md` as `SecretExport.spec.remoteConsumers`
- [X] T062 [US6] Serve it as `secretexports/data` in `pkg/registry/sharing/rest/storage_sharing.go`, with a dedicated Secret store built from the `secrets` REST options, with the watch cache and object-count metric disabled (R11)
- [X] T063 [US6] Add gated RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`: ClusterRole `system:secret-sharing-peer` and its group binding in `policy.go`, and the `kube-system` token Role and binding limited to `secret-sharing-controller` in `namespace_policy.go`. That file registers roles in `init()`, before gates are parsed, so evaluate the gate inside `NamespaceRoles()` and `NamespaceRoleBindings()`, and do not modify the shared maps. Extend the T017 test

### Consuming side

- [X] T064 [US6] Add `SecretSharingPeersConfiguration` to `STAGING/kube-controller-manager/config/v1alpha1/types.go` and the internal config; add the peers file and remote sync period to the component config and flags, updating the files listed in T018. At startup, decode strictly and fail on every condition listed under Peer registration file in `contracts/operations.md`; run `make update`
- [X] T065 [P] [US6] Implement per-peer tokens in `pkg/controller/secretsharing/remote/token.go`, with tests in `token_test.go`: derived audience, 1-hour life, refresh at 80%, memory only, never shared between peers (R9)
- [X] T066 [US6] Implement the client in `pkg/controller/secretsharing/remote/client.go`, with tests in `client_test.go`, per R13 and Client behavior in `contracts/peer-data.md`: exact redirect matching, no credential sent to an unapproved endpoint, no environment proxy, size and time limits, 4 in flight per peer, backoff up to 5 min. Errors are a category and an HTTP status only. Received type, keys and size are checked again (depends on T064, T065)
- [X] T067 [US6] Add remote sync to `pkg/controller/secretsharing/deliver.go` and `controller.go`, with tests: its own queue, jittered period, `UnknownPeer` without a request, `exportUID` bound before the first write (`data-model.md` `SecretImport.spec.exportUID`), `ExportMissing` on a changed UID, last copy kept on any failure, and `lastSyncTime` refreshed as defined in `data-model.md` `SecretImport.status.lastSyncTime`
- [X] T068 [P] [US6] Add the remote fetch metric to `pkg/controller/secretsharing/metrics/metrics.go` and record it in `remote/client.go`, with `peer` limited to registered IDs or `unknown`
- [X] T069 [P] [US6] Add `--to-peer` to `create_secretexport.go` and `--from-cluster` to `create_secretimport.go` in `STAGING/kubectl/pkg/cmd/create/`, with tests
- [X] T070 [US6] Make `test/integration/secretsharing/peer_test.go` and `test/integration/secretsharing/peer_security_test.go` pass

**Checkpoint**: Sharing works across two clusters, and every impersonation, replay and redirect case is refused

---

## Phase 9: User Story 7 - Create a namespace and its imports in one GitOps commit (Priority: P3)

**Goal**: An import in a new, labelled namespace is accepted early and waits for the owner.

**Independent Test**: Apply a labelled namespace and an import before the owner lists it. The import exists with no data, then syncs once listed.

### Tests for User Story 7

- [X] T071 [US7] Write `test/integration/secretsharing/bootstrap_test.go`, covering US7 acceptance scenarios 1 to 3, plus: approval after the 15 minutes have passed, identical status for a missing and an unlisted export, a label naming a different namespace, and no `exportUID` or data before approval

### Implementation for User Story 7

- [X] T072 [P] [US7] Accept qualifying imports in `plugin/pkg/admission/secretsharing/admission.go`, with fake-clock tests, using the bootstrap rule in `contracts/api.md`; leave `exportUID` empty, and keep the fixed refusal for all others
- [X] T073 [P] [US7] Handle local imports with no `exportUID` in `pkg/controller/secretsharing/deliver.go`, with tests: report `AwaitingApproval` until a live check shows the namespace is listed, bind the UID, then deliver through the normal path (`data-model.md` `SecretImport.spec.exportUID`). An export created later must wake waiting imports
- [X] T074 [US7] Make `test/integration/secretsharing/bootstrap_test.go` pass

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T075 [P] Write `test/integration/secretsharing/lifecycle_test.go`: with the gate off, the API, roles and behavior are unchanged; copies survive disabling the feature; imports and their namespaces can be deleted with the controller stopped; and no finalizers are ever set (FR-022, FR-044)
- [X] T076 [P] Write `test/integration/secretsharing/adversarial_test.go` for SC-004 and SC-007: a user who may update exports but not read the Secret, forged markers, a forged `exportUID`, re-exporting a copy, self-chosen namespace labels, and `edit` users calling `secretexports/data` or writing status
- [X] T077 [P] Write `test/integration/secretsharing/scale_test.go` for 4,100 namespaces with default client limits, checking quickstart scenario 9 and SC-002. Skip it in short mode, and record the measured time next to the 41 s estimate in `specs/001-cross-namespace-secret-sharing/research.md` R6
- [X] T078 [P] Add e2e tests for stories 1, 2, 3, 5 and 7 in `test/e2e/auth/secret_sharing.go`, labelled with the feature gate. A running Pod must mount the copy and keep working after removal. They cannot run before master opens for 1.39 (R2); until then, only check that they compile
- [X] T079 [P] Add create and describe checks for both kinds to `test/cmd/create.sh`, using client-side dry run so they do not need the gate
- [X] T080 [P] Complete the FR-047 source material in `specs/001-cross-namespace-secret-sharing/contracts/operations.md`: replicator migration steps, ending access (remove, then rotate), removing retired namespace names, choosing trustworthy labels and push sources, and the ConfigMap warning. Publication happens in `kubernetes/website`
- [X] T081 Run `make update` and `make verify`, and fix the findings, including import restrictions, `hack/kube-api-linter/exceptions.yaml`, `test/compatibility_lifecycle/reference/` and metrics documentation
- [X] T082 Run every command under Automated checks in `specs/001-cross-namespace-secret-sharing/quickstart.md`, and scenarios 1 to 5 and 7 to 9 on a live cluster if the binary is at 1.39. Report what could not be run and why

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 (P1) ─► US2 (P1) ─┬─► US3 (P2) ─┐
                             │                 ├─► US4 (P2) ─┤
                             │                 ├─► US5 (P3) ─┼─► Polish
                             │                 └─► US6 (P3) ─┤
                             └─► US7 (P3) ───────────────────┘
```

### User Story Dependencies

- **US1**: Foundational only.
- **US2**: US1, whose delivery and ownership code it extends.
- **US3**: US2, for triggers and export status.
- **US4**: US2. T048 and T050 also cover push if US3 is present; otherwise, US3 adds its own metrics calls.
- **US5**: US2. The push parts of T053, T055 and T056 need US3.
- **US6**: US2. Remote ConfigMaps need US5, and T068 needs T049.
- **US7**: US1 for acceptance and delivery. Prompt sync on approval needs the export trigger from T034.

These are real code dependencies: the stories share one controller. Each can still be tested and released alone once its prerequisites are in.

### Within Each User Story

- Write the integration test first and confirm that it fails for the expected reason.
- Tasks that edit `controller.go`, `deliver.go` or `target.go` run in order, even across stories.
- The last task of a story makes its integration test pass.

### Parallel Opportunities

- **Setup**: T003 alongside T002.
- **Foundational**, after T009: T010, T011, T012, T013, T014, T016 and T020 together.
- **After US2**: US3 to US7 can be staffed separately, but expect merges in the three shared controller files.
- **Polish**: T075 to T080 together.

## Parallel Examples

```text
Foundational: T011 consumers | T012 projection | T013 export registry | T014 import registry | T020 reasons
US1: T025 admission configuration | T028 target.go | T031 kubectl create
US2: none; its tasks share the controller files
US3: T046 kubectl push flags | T040 to T045 controller work
US4: T049 metrics | T051 describers
US5: T056 kubectl flags | T054 and T055 projection and delivery
US6: T060 audit cap | T061 to T063 serving side | T065 tokens | T069 kubectl flags
US7: T072 admission | T073 delivery
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational.
2. Complete US1, then stop and validate with quickstart scenario 1. This is the smallest demonstration.
3. Complete US2 before giving it to users. Without rotation and revocation, a share is only a safer one-time copy.

### Incremental Delivery

Then US3 for the largest partner, US4 for on-call engineers, and US5, US6 and US7 in any order. Each checkpoint leaves the tree passing.

### Pull Requests

| PR | Tasks | plan.md slice |
|---|---|---|
| 1 | T001 to T012 | 1 |
| 2 | T013 to T017, T025 to T027 | 2 |
| 3 | T018 to T024, T028 to T030, T032 | 3 |
| 4 | T033 to T038 | 4 |
| 5 | T039 to T045, T047 | 5 |
| 6 | T048 to T050, T052 | 3 (metrics and diagnosis) |
| 7 | T053 to T055, T057 | 6 |
| 8 | T060 to T063 | 7 |
| 9 | T058, T059, T064 to T068, T070 | 8 |
| 10 | T071 to T074 | 2 and 3 (bootstrap) |
| 11 | T031, T046, T051, T056, T069 | 9 |
| 12 | T075 to T082 | 10 |

Every PR must disclose AI use, as `AGENTS.md` requires, and its human author is responsible for the change (see `CONTRIBUTING.md`).

### Before merging

These are outside the task list and are tracked in plan.md under Prerequisites and Open Items: master open for 1.39, an accepted KEP with API review, metric names and key mapping reconciled with the PRD, and spec owner confirmation of the stricter requester checks.
