# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-secret-sharing/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and research Decision 15 name the unit, integration and e2e suites for this feature, so each story carries its test tasks. Write them first and confirm they fail before the implementation tasks for that story.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be built and tested independently.

**Generated files**: Never hand-edit `zz_generated.*`, `generated.pb.go`, OpenAPI, discovery, client, or RBAC testdata files. Where a task says `make update`, that is the only way those files change.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1 to US9). Setup, Foundational and Polish tasks carry no story label.
- Citations use the form `[data-model.md: Entity.field]`, which points at the canonical field rule. Do not copy the rule into the task.

## Path Conventions

Kubernetes in-tree layout, following the `lifecycle.k8s.io/v1alpha1` precedent (plan.md, Structure Decision). API types in `staging/src/k8s.io/api/sharing/v1alpha1/`, internal and validation code in `pkg/apis/sharing/`, storage in `pkg/registry/sharing/`, controller in `pkg/controller/sharing/`, admission in `plugin/pkg/admission/sharing/importgate/`, tests in `test/integration/sharing/` and `test/e2e/sharing/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate and package skeletons that every later task depends on

- [X] T001 Add the `SecretSharing` alpha feature gate, default `false`, in `pkg/features/kube_features.go`, mirroring the `EvictionRequestAPI` entry (around line 1643)
- [X] T002 [P] Create `staging/src/k8s.io/api/sharing/v1alpha1/doc.go` with the package doc and generator tags (`+groupName=sharing.k8s.io`, deepcopy, protobuf, openapi), following the `staging/src/k8s.io/api/lifecycle/v1alpha1/doc.go` precedent
- [X] T003 [P] Create `pkg/apis/sharing/doc.go` and `pkg/apis/sharing/v1alpha1/doc.go`, following the `pkg/apis/lifecycle` precedent
- [X] T004 [P] Create `pkg/controller/sharing/doc.go` with the package doc for the secret-sharing controller

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, generated code, validation, storage, gate wiring, controller and RBAC skeletons. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Define the external API types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`: `SecretExport` (spec and status), `SecretImport` (spec and status), `ConsumerStatus`, `KeyRename`, the `Pull`/`Push` distribution and `Secret`/`ConfigMap` form enums, the `SecretExportShare` payload for the peer endpoint, and list types. Shape per [data-model.md: SecretExport.spec.sourceSecretName], [data-model.md: SecretExport.spec.keys], [data-model.md: SecretExport.spec.distribution], [data-model.md: SecretExport.spec.pushTargetName], [data-model.md: SecretExport.spec.consumers.namespaces], [data-model.md: SecretExport.spec.consumers.namespaceSelector], [data-model.md: SecretExport.spec.consumers.clusters], [data-model.md: SecretExport.spec.as], [data-model.md: SecretExport.status.sourceReady], [data-model.md: SecretExport.status.consumers], [data-model.md: SecretImport.spec.export.namespace], [data-model.md: SecretImport.spec.export.name], [data-model.md: SecretImport.spec.export.cluster], [data-model.md: SecretImport.spec.server], [data-model.md: SecretImport.spec.caBundle], [data-model.md: SecretImport.spec.targetName], [data-model.md: SecretImport.spec.as], [data-model.md: SecretImport.spec.keyMapping], [data-model.md: SecretImport.status.conditions], [data-model.md: SecretImport.status.lastSyncTime], [data-model.md: SecretImport.status.sourceVersion], [data-model.md: SecretImport.status.copyKind], [data-model.md: ConsumerStatus.cluster], [data-model.md: ConsumerStatus.namespace], [data-model.md: ConsumerStatus.lastSyncTime], [data-model.md: ConsumerStatus.listed], [data-model.md: ConsumerStatus.excluded]
- [X] T006 [P] Write `staging/src/k8s.io/api/sharing/v1alpha1/register.go` registering `SecretExport`, `SecretImport`, their lists and `SecretExportShare` with the scheme
- [X] T007 Run `make update` to generate deepcopy, protobuf (`generated.proto`, `generated.pb.go`), `types_swagger_doc_generated.go`, `zz_generated.model_name.go`, `zz_generated.prerelease-lifecycle.go`, the client-go typed clients, listers and informers, and the `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` entry. Depends on T001, T002, T005, T006. Do not hand-edit the output
- [X] T008 [P] Write the internal types in `pkg/apis/sharing/types.go`, `pkg/apis/sharing/register.go`, and `pkg/apis/sharing/install/install.go` following `pkg/apis/lifecycle/install`
- [X] T009 [P] Write `pkg/apis/sharing/v1alpha1/register.go` and `pkg/apis/sharing/v1alpha1/defaults.go`. Defaults: `SecretExport.spec.distribution` to `Pull` and `SecretExport.spec.as` / `SecretImport.spec.as` to `Secret` (the defaults are in the data model, so cite them here) [data-model.md: SecretExport.spec.distribution] [data-model.md: SecretExport.spec.as] [data-model.md: SecretImport.spec.as]
- [X] T010 Write the shared validation rules in `pkg/apis/sharing/validation/validation.go`: valid object names for `SecretImport.spec.targetName` and `SecretExport.spec.pushTargetName`; key name validity and duplicate refusal for `SecretExport.spec.keys`; `SecretExport.spec.pushTargetName` refused when distribution is `Pull`; `SecretImport.spec.keyMapping` with unique `to` values and valid names; `SecretImport.spec.server` must be `https` when `SecretImport.spec.export.cluster` is set (FR-035). Citations: [data-model.md: SecretExport.spec.keys] [data-model.md: SecretExport.spec.pushTargetName] [data-model.md: SecretImport.spec.targetName] [data-model.md: SecretImport.spec.keyMapping] [data-model.md: SecretImport.spec.server] [data-model.md: SecretImport.spec.export.cluster]
- [ ] T011 Write `pkg/apis/sharing/v1alpha1/validation.go` as the versioned wrapper around T010, with error messages that name the offending field and value (AGENTS.md)
- [X] T012 Run `make update` again to generate `zz_generated.conversion.go`, `zz_generated.defaults.go` and `zz_generated.validations.go` under `pkg/apis/sharing/`. Depends on T008 to T011
- [X] T013 [P] Write unit tests in `pkg/apis/sharing/validation/validation_test.go` for the T010 rules only: duplicate `keys`, `pushTargetName` on `Pull`, duplicate `keyMapping` `to` values, `server` scheme when a cluster is set, and invalid names
- [X] T014 [P] Write `pkg/registry/sharing/secretexport/strategy.go`: create and update validation for `SecretExport.spec.sourceSecretName`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector` and `SecretExport.spec.consumers.clusters`; status is ignored on spec updates because only the controller writes it (contract). Citations: [data-model.md: SecretExport.spec.sourceSecretName] [data-model.md: SecretExport.spec.consumers.namespaces] [data-model.md: SecretExport.spec.consumers.namespaceSelector] [data-model.md: SecretExport.spec.consumers.clusters]
- [X] T015 [P] Write `pkg/registry/sharing/secretimport/strategy.go`: make `SecretImport.spec.export.namespace`, `SecretImport.spec.export.name` and `SecretImport.spec.export.cluster` immutable after create, so an import stays bound to the export it was created against (FR-011). Status is ignored on spec updates. Citations: [data-model.md: SecretImport.spec.export.namespace] [data-model.md: SecretImport.spec.export.name] [data-model.md: SecretImport.spec.export.cluster]
- [X] T016 [P] Write the REST storage in `pkg/registry/sharing/secretexport/rest/` and `pkg/registry/sharing/secretimport/rest/`, with the `secretexports/status` and `secretimports/status` subresources. The `secretexports/shared` subresource is added in US8
- [X] T017 Register `secretexports` and `secretimports` in `pkg/kubeapiserver/default_storage_factory_builder.go`
- [X] T018 Gate `sharing.k8s.io/v1alpha1` in kube-apiserver the same way `EvictionRequestAPI` gates the lifecycle group (find it with `grep -rn EvictionRequestAPI pkg cmd`), so the API is not served when `SecretSharing` is off (FR-042, FR-043)
- [ ] T019 [P] Add kube-apiserver flags in `cmd/kube-apiserver/app/options/`: `--secret-sharing-peer-client-ca-file`, `--secret-sharing-peers-file`, and `--secret-sharing-excluded-namespaces` with default `kube-system,kube-public,kube-node-lease` (FR-044)
- [X] T020 [P] Write the controller options struct in `pkg/controller/sharing/config/config.go`: excluded namespaces, peers file path, remote refresh period (default 60s, FR-038), include-error-body (default true, FR-039), and the push resync period (10 minutes, FR-018)
- [X] T021 [P] Add `SecretSharingController` to `cmd/kube-controller-manager/names/controller_names.go` and write `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` with flags backed by T020: `--secret-sharing-excluded-namespaces`, `--secret-sharing-peers-file`, `--secret-sharing-remote-refresh`, `--secret-sharing-include-error-body`
- [X] T022 Write the controller skeleton in `pkg/controller/sharing/controller.go`: informers for `SecretExport`, `SecretImport`, `Secret`, `ConfigMap` and `Namespace`; work queues keyed by export or import; sync dispatch; the gate check at start (FR-043). Reconcile bodies are added in later stories
- [X] T023 Register the controller in `cmd/kube-controller-manager/app/controller_descriptor.go`, behind the `SecretSharing` gate. Depends on T021 and T022
- [X] T024 Add the controller's ClusterRole in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`: `get, list, watch, create, update` on Secrets and ConfigMaps cluster-wide, `delete` on the same, `get, list, watch` on Namespaces and the sharing kinds and their status, and event create and patch. Delete is limited to managed objects in code (research Decision 8), because RBAC cannot filter by annotation
- [X] T025 Add aggregated view and edit rules for `secretexports`, `secretimports` and their status in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, using the existing `aggregate-to-view` and `aggregate-to-edit` labels (FR-030, FR-041). Do not aggregate `secretexports/shared`, which is for peer clusters only
- [X] T026 Run `make update` to regenerate the RBAC testdata under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`, the OpenAPI and discovery output, and the feature list. Depends on T018 to T025

**Checkpoint**: Foundation ready. The API serves when the gate is on, validation and storage work, and the controller and RBAC skeletons compile. User story implementation can now begin.

---

## Phase 3: User Story 1 - Owner shares a Secret with chosen namespaces (Priority: P1) 🎯 MVP

**Goal**: An owner's export is consumed by an import in a listed namespace, which writes a local Secret under the target name with the same keys, filtered and renamed as configured.

**Independent Test**: Create a Secret and an export in `payments` listing `checkout`, create an import in `checkout`, and confirm a Pod in `checkout` reads the same key values with no Pod spec change.

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before the implementation tasks below

- [ ] T027 [P] [US1] Write the integration test in `test/integration/sharing/pull_test.go`: an import in a listed namespace creates a Secret with the source's keys and values (US1 scenario 1, SC-003)
- [X] T028 [P] [US1] Write the unit test in `pkg/controller/sharing/pull_test.go` for the copy builder: the key filter (empty means all keys) and the key rename that drops the original key (US1 scenarios 2 and 3). Citations: [data-model.md: SecretExport.spec.keys] [data-model.md: SecretImport.spec.keyMapping]

### Implementation for User Story 1

- [X] T029 [US1] Write the copy builder in `pkg/controller/sharing/pull.go`: apply the `SecretExport.spec.keys` filter, then the `SecretImport.spec.keyMapping` rename, and set the `sharing.k8s.io/managed-by` annotation on the result. Citations: [data-model.md: SecretExport.spec.keys] [data-model.md: SecretImport.spec.keyMapping] [data-model.md: SecretImport.spec.targetName]
- [X] T030 [US1] Write the create path in `pkg/controller/sharing/pull.go`: create the Secret named `SecretImport.spec.targetName` in the importing namespace when none exists [data-model.md: SecretImport.spec.targetName]
- [X] T031 [US1] Wire the SecretImport informer handlers in `pkg/controller/sharing/controller.go` to enqueue each import by namespace and name, and resolve the bound export through the lister on `SecretImport.spec.export.namespace` and `SecretImport.spec.export.name`. Citations: [data-model.md: SecretImport.spec.export.namespace] [data-model.md: SecretImport.spec.export.name]

**Checkpoint**: User Story 1 works on its own. A listed namespace gets a filtered, renamed copy.

---

## Phase 4: User Story 2 - Owner rotates once and every consumer follows (Priority: P1)

**Goal**: A change to the source Secret reaches every bound copy within 60 seconds and no copy is left stale after a successful sync. A failed sync never blanks a copy.

**Independent Test**: Change a value in the source and time how long each of three consumer copies takes to show the new value.

### Tests for User Story 2 ⚠️

- [ ] T032 [P] [US2] Write the integration test in `test/integration/sharing/pull_test.go`: three consumer namespaces all show a new value within 60 seconds (US2 scenario 1, SC-001), and several quick updates end on the latest value (US2 scenario 2, FR-016)
- [ ] T033 [P] [US2] Write the unit test in `pkg/controller/sharing/pull_test.go`: a source change during a write causes a requeue, and an error before the write leaves the copy untouched (FR-025, research Decision 7)

### Implementation for User Story 2

- [X] T034 [US2] Add a Secret informer handler in `pkg/controller/sharing/controller.go` that maps a source change to every SecretImport and push export bound to it, using an index on export namespace and name keyed by `SecretExport.spec.sourceSecretName`. Citation: [data-model.md: SecretExport.spec.sourceSecretName]
- [X] T035 [US2] Update `pkg/controller/sharing/pull.go` so reconcile reads the latest source from the cache and writes with a `resourceVersion` precondition. After a successful write, requeue only if the source changed during the write (FR-016, research Decision 7)
- [X] T036 [US2] Make every error path in `pkg/controller/sharing/pull.go` return before any write, so a failed sync never deletes or blanks a copy (FR-025)
- [X] T037 [US2] Write `pkg/controller/sharing/status.go` to set `SecretExport.status.sourceReady` to `False` with reason `SourceMissing` when the source Secret is absent. Distribute nothing in that state and leave existing copies as they are (FR-007). Citation: [data-model.md: SecretExport.status.sourceReady]

**Checkpoint**: User Stories 1 and 2 both work. Rotation reaches every copy and source-missing is reported.

---

## Phase 5: User Story 3 - Unauthorized import is refused up front (Priority: P1)

**Goal**: An import in an unlisted namespace, or against a missing export, is refused at creation with one message that does not reveal whether the export exists.

**Independent Test**: Create an import in `refunds` for an export in `payments` that lists only `checkout`, and confirm creation is refused with the `NotAConsumer` message. Create one against a missing export and confirm the message is identical.

### Tests for User Story 3 ⚠️

- [X] T038 [P] [US3] Write the unit test in `plugin/pkg/admission/sharing/importgate/admission_test.go`: an unlisted namespace is refused, and a missing export gets the same message (FR-009, FR-010). Citations: [data-model.md: SecretExport.spec.consumers.namespaces] [data-model.md: SecretImport.spec.export.name]
- [ ] T039 [P] [US3] Write the integration test in `test/integration/sharing/api_test.go`: an unlisted namespace and a missing export both get the refusal, and the message names the export and the reason (US3 scenarios 1 and 2, SC-004)
- [ ] T040 [P] [US3] Write the integration test in `test/integration/sharing/api_test.go`: a listed consumer cannot change the export's consumer list, because RBAC denies it (US3 scenario 3, FR-004)

### Implementation for User Story 3

- [X] T041 [US3] Write `plugin/pkg/admission/sharing/importgate/admission.go`: a validating admission on SecretImport CREATE. Look up the export and evaluate `SecretExport.spec.consumers.namespaces` and `SecretExport.spec.consumers.namespaceSelector` (an empty selector matches all non-excluded namespaces). Apply the excluded set (FR-044). Refuse with the fixed template in `contracts/api-sharing-v1alpha1.md`. Citations: [data-model.md: SecretExport.spec.consumers.namespaces] [data-model.md: SecretExport.spec.consumers.namespaceSelector] [data-model.md: SecretImport.spec.export.namespace] [data-model.md: SecretImport.spec.export.name]
- [X] T042 [US3] In `plugin/pkg/admission/sharing/importgate/admission.go`, check `SecretImport.spec.keyMapping` against the shared keys of the source Secret, so a mapping that names a key not shared is refused with the key named. If the source is missing, skip the check and let the controller report `SourceMissing`. Citation: [data-model.md: SecretImport.spec.keyMapping]
- [X] T043 [US3] In `plugin/pkg/admission/sharing/importgate/admission.go`, refuse a second import in the same namespace with the same `SecretImport.spec.targetName`, using the Conflict message in the contract (edge case). Citation: [data-model.md: SecretImport.spec.targetName]
- [X] T044 [US3] Register the importgate plugin in `pkg/kubeapiserver/options/plugins.go` (`AllOrderedPlugins`), enabled only when the `SecretSharing` gate is on

**Checkpoint**: User Stories 1 to 3 work. Unauthorized imports are refused up front.

---

## Phase 6: User Story 4 - Platform team pushes shared material into every accepting namespace (Priority: P2)

**Goal**: A push export writes one Secret into every matching namespace that carries the accept label, under the push target name. An existing unmanaged Secret with that name is adopted with no gap. An existing Secret that another export manages is never overwritten.

**Independent Test**: Create a push export and a labelled existing namespace, pre-create an unmanaged Secret with the target name in one namespace, and confirm both get the Secret. The unmanaged one is adopted with no moment when the name is absent.

### Tests for User Story 4 ⚠️

- [ ] T045 [P] [US4] Write the integration test in `test/integration/sharing/push_test.go`: a labelled matching namespace gets the Secret and an unlabelled matching namespace does not (US4 scenario 1, scenario 2, FR-017, FR-026)
- [ ] T046 [P] [US4] Write the integration test in `test/integration/sharing/push_test.go`: a pre-created unmanaged Secret is adopted, its data replaced, `managed-by` set, an `Adopted` event emitted, and a watch shows no delete (US4 scenario 3, FR-019, SC-007)
- [X] T047 [P] [US4] Write the unit test in `pkg/controller/sharing/pull_test.go`: a target held by a different export produces a Conflict and no write (FR-020)

### Implementation for User Story 4

- [X] T048 [US4] Write the adoption rules in `pkg/controller/sharing/pull.go`: when an unmanaged Secret of the required kind exists, take it over with one `Update` that carries the `resourceVersion` precondition, set `managed-by` and the source UID, and emit `Adopted`. Never delete and recreate (research Decision 5, FR-019)
- [X] T049 [US4] Write the conflict rule in `pkg/controller/sharing/pull.go`: a target managed by a different export is a Conflict. Do not write, and do not change the object (FR-020)
- [X] T050 [US4] Write `pkg/controller/sharing/push.go`: candidate namespaces come from `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector` and `SecretExport.spec.consumers.clusters`, minus the excluded set. Write only into namespaces labelled `sharing.k8s.io/accept-push: "true"` (FR-026, FR-044). Citations: [data-model.md: SecretExport.spec.consumers.namespaceSelector] [data-model.md: SecretExport.spec.consumers.namespaces]
- [X] T051 [US4] In `pkg/controller/sharing/push.go`, use `SecretExport.spec.pushTargetName`, defaulting to `SecretExport.spec.sourceSecretName`, as the target name. Write through the T048 and T049 path (FR-017). Citations: [data-model.md: SecretExport.spec.pushTargetName] [data-model.md: SecretExport.spec.sourceSecretName]
- [X] T052 [US4] In `pkg/controller/sharing/controller.go`, add Namespace informer handlers and a 10-minute periodic resync that enqueue push exports, so a namespace that gains the label or starts matching is picked up within 10 minutes (FR-018, research Decision 7)

**Checkpoint**: User Stories 1 to 4 work. Push reaches labelled namespaces and adoption leaves no gap.

---

## Phase 7: User Story 5 - Consumer receives a ConfigMap for tools that only read ConfigMaps (Priority: P2)

**Goal**: An import or push with `as: ConfigMap` writes the shared keys as ConfigMap data, with non-UTF-8 values in `binaryData` unchanged. A target held as the wrong kind is a conflict and is not changed.

**Independent Test**: Import a CA bundle with `as: ConfigMap` and confirm the ConfigMap has the shared keys as data entries and updates after a source change.

### Tests for User Story 5 ⚠️

- [ ] T053 [P] [US5] Write the integration test in `test/integration/sharing/pull_test.go`: an `as: ConfigMap` import has the shared keys as data and follows a source change (US5 scenario 1)
- [X] T054 [P] [US5] Write the unit test in `pkg/controller/sharing/pull_test.go`: a UTF-8 value goes to `data`, and a non-UTF-8 value goes to `binaryData` with its bytes unchanged (US5 scenario 2, FR-014)
- [ ] T055 [P] [US5] Write the integration test in `test/integration/sharing/pull_test.go`: a target that exists as a Secret when a ConfigMap is needed is a Conflict and keeps its kind (FR-020, edge case)

### Implementation for User Story 5

- [X] T056 [US5] Write the ConfigMap copy builder in `pkg/controller/sharing/pull.go`: valid UTF-8 values go to `data`, others to `binaryData`, bytes unchanged (FR-014). Citations: [data-model.md: SecretImport.spec.as] [data-model.md: SecretImport.status.copyKind]
- [X] T057 [US5] Add the kind check to the ownership path in `pkg/controller/sharing/pull.go`: an existing object of a different kind is a Conflict and is not changed (FR-020)
- [X] T058 [US5] Make `pkg/controller/sharing/push.go` honour `SecretExport.spec.as` by using the T056 builder for push copies (FR-012). Citation: [data-model.md: SecretExport.spec.as]

**Checkpoint**: User Stories 1 to 5 work. ConfigMap form and kind conflicts behave as specified.

---

## Phase 8: User Story 6 - On-call engineer diagnoses an import without reading values (Priority: P2)

**Goal**: A view-only user can see whether an import is healthy, when it last synced, and why it failed, and cannot read any shared value through status or events.

**Independent Test**: As a view-only user, read an import's status and events and confirm no Secret value appears in them.

### Tests for User Story 6 ⚠️

- [ ] T059 [P] [US6] Write the integration test in `test/integration/sharing/api_test.go`: a healthy import shows `Synced` True with `lastSyncTime` and `sourceVersion` (US6 scenario 1, SC-006)
- [ ] T060 [P] [US6] Write the integration test in `test/integration/sharing/api_test.go`: after the export is deleted, the import shows `ExportMissing` with the last successful sync time. A new export with the same name does not attach (US6 scenario 2, FR-011, FR-023)
- [ ] T061 [P] [US6] Write the integration test in `test/integration/sharing/api_test.go`: a view-only user reads status and events and no shared value appears in them (US6 scenario 3, FR-029, FR-030)

### Implementation for User Story 6

- [X] T062 [US6] Write `pkg/controller/sharing/status.go` to set the `SecretImport` `Synced` condition with reasons `Synced`, `ExportMissing`, `SourceMissing`, `Conflict` and `RemoteUnavailable`, plus `status.lastSyncTime` and `status.sourceVersion` (the source `resourceVersion`). Messages carry names, keys, counts and reasons only (FR-027, FR-028, FR-029; research Decision 6). Citations: [data-model.md: SecretImport.status.conditions] [data-model.md: SecretImport.status.lastSyncTime] [data-model.md: SecretImport.status.sourceVersion]
- [X] T063 [US6] In `pkg/controller/sharing/status.go`, write `SecretExport.status.consumers` rows with `ConsumerStatus.namespace`, `ConsumerStatus.cluster`, `ConsumerStatus.lastSyncTime`, `ConsumerStatus.listed` and `ConsumerStatus.excluded` (FR-006, FR-045). Citations: [data-model.md: SecretExport.status.consumers] [data-model.md: ConsumerStatus.excluded]
- [X] T064 [US6] Emit the events in `pkg/controller/sharing/controller.go` and `pkg/controller/sharing/pull.go`: `Synced`, `ExportMissing`, `Conflict` and `Adopted`, with the types from the contract's events table and messages without values (FR-028, FR-029)
- [X] T065 [US6] Bind each import to its export by UID in `pkg/controller/sharing/pull.go`. On a UID mismatch or a missing export, set `ExportMissing`, leave the copy frozen with its last data, and stop updating it (FR-011, FR-023). Citation: [data-model.md: SecretImport.spec.export.name]

**Checkpoint**: User Stories 1 to 6 work. Status and events are readable by view-only users without values.

---

## Phase 9: User Story 7 - Owner removes a team without breaking its running workloads (Priority: P2)

**Goal**: Delisting a namespace never deletes or stops updating its copy. The copy goes only when the team deletes its import, and then the import's own copy is removed.

**Independent Test**: Remove a namespace from the export's consumers and confirm its local copy still exists, still has current data, and that the export status shows `listed: false`.

### Tests for User Story 7 ⚠️

- [ ] T066 [P] [US7] Write the integration test in `test/integration/sharing/pull_test.go`: after delisting, the local copy stays, keeps following the source, and the export row shows `listed: false` with `lastSyncTime` (US7 scenarios 1 and 2, SC-005, FR-022)
- [ ] T067 [P] [US7] Write the integration test in `test/integration/sharing/pull_test.go`: deleting an import removes the copy it created or adopted (US7 scenario 3, FR-024)

### Implementation for User Story 7

- [X] T068 [US7] Ensure `pkg/controller/sharing/pull.go` never re-evaluates the consumer list for existing imports, so delisting neither deletes nor stops updates (FR-022, research Decision 4)
- [X] T069 [US7] In `pkg/controller/sharing/status.go`, set `ConsumerStatus.listed` to `false` for a namespace that still has an import but is no longer listed, and drop the row when the namespace is deleted (edge case). Citation: [data-model.md: ConsumerStatus.listed]
- [X] T070 [US7] Add the finalizer `sharing.k8s.io/import-cleanup` to SecretImport in `pkg/controller/sharing/controller.go`. On deletion, remove the copy synchronously, then remove the finalizer (FR-024, research Decision 5). The copy must be identified as this import's: the copy's annotations in data-model.md record only the export, so record the import's UID on the copy and add that annotation to the "Local copy" table in `data-model.md` in the same change

**Checkpoint**: User Stories 1 to 7 work. Delisting is safe and deleting an import cleans up after itself.

---

## Phase 10: User Story 8 - Consumer imports from a peer cluster (Priority: P3)

**Goal**: A remote import fetches a peer export over mutual TLS, follows at most 3 https redirects, and reports failures with the HTTP status and at most 512 bytes of the body while keeping its last good data.

**Independent Test**: Connect two clusters, create a remote import, and confirm the local copy matches the peer. Remove the peer's listing and confirm the import reports `RemoteUnavailable` with a clear message.

### Tests for User Story 8 ⚠️

- [X] T071 [P] [US8] Write the unit test in `pkg/controller/sharing/remote_test.go` with `httptest` TLS servers: up to 3 redirects are followed, a 4th is refused and the message names the limit, and a non-https redirect is refused and the message names the scheme (US8 scenario 2, FR-036)
- [X] T072 [P] [US8] Write the unit test in `pkg/controller/sharing/remote_test.go`: a non-2xx response reports `RemoteUnavailable` with the status and at most 512 bytes of body, a successful body is never echoed, dial and TLS errors are reported, and the last good data is kept (US8 scenario 3, FR-025, FR-039)
- [ ] T073 [P] [US8] Write the integration test in `test/integration/sharing/remote_test.go`: a remote import with an `http` server is refused at creation, and the message says https is required (US8 scenario 4, FR-035)
- [ ] T074 [P] [US8] Write the integration test in `test/integration/sharing/remote_test.go`: the peer endpoint returns the same denial for an unknown identity, an unlisted namespace and a missing export (FR-037)

### Implementation for User Story 8

- [X] T075 [US8] Write the `secretexports/shared` get-only subresource in `pkg/registry/sharing/secretexport/rest/shared.go`. It returns `SecretExportShare` with only the shared keys and the source `resourceVersion`, and denies every failure with the same 403 (FR-037). Citations: [data-model.md: SecretExport.spec.consumers.clusters] [data-model.md: SecretExport.spec.keys]
- [X] T076 [US8] Write `pkg/registry/sharing/peers/peers.go` (new package, not named in plan.md): load `--secret-sharing-peers-file` on the apiserver, map the client certificate identity to `PeerCluster.clusterID`, and reject an unmapped identity (FR-037, research Decisions 9 and 11). Citation: [data-model.md: PeerCluster.clusterID]
- [X] T077 [US8] Write `pkg/controller/sharing/config/peers.go`: parse the controller's peer file with `PeerCluster.clusterID`, `serverAddress`, `caBundleFile`, `clientCertFile` and `clientKeyFile`. A remote import's `SecretImport.spec.export.cluster` must match a configured peer (FR-040). Citations: [data-model.md: PeerCluster.clusterID] [data-model.md: SecretImport.spec.export.cluster]
- [X] T078 [US8] Write `pkg/controller/sharing/remote.go`: an HTTP client with TLS trust from `SecretImport.spec.caBundle`, or system roots if unset, and the local client certificate. Require https for the first request and every redirect. Follow at most 3 redirects. Each redirect target must chain to the same peer CA and return the same peer cluster ID (FR-034, FR-035, FR-036, research Decision 10). Citation: [data-model.md: SecretImport.spec.caBundle]
- [X] T079 [US8] In `pkg/controller/sharing/remote.go`, on success write the copy through `pull.go` and set `status.sourceVersion` from the response `metadata.resourceVersion`. On failure set `Synced` False with `RemoteUnavailable`. Include the status and up to 512 bytes of body for non-2xx responses unless include-error-body is off. Never echo a successful response, and keep the last good data (FR-025, FR-028, FR-039)
- [X] T080 [US8] In `pkg/controller/sharing/controller.go`, requeue remote imports on the `--secret-sharing-remote-refresh` period, default 60 seconds (FR-038)
- [ ] T081 [US8] In `plugin/pkg/admission/sharing/importgate/admission.go`, for a remote import, check that the export lists the calling cluster and namespace in `SecretExport.spec.consumers.clusters`, using the same refusal template (FR-033, FR-009). Citation: [data-model.md: SecretExport.spec.consumers.clusters]

**Checkpoint**: User Stories 1 to 8 work. Remote sharing works within the redirect and scheme limits.

---

## Phase 11: User Story 9 - GitOps creates a namespace and its imports together (Priority: P3)

**Goal**: A namespace less than 15 minutes old with a bootstrap label can create an import from that namespace's export even if it is not listed. The export shows the namespace as `listed: false` until the owner lists it.

**Independent Test**: Create a namespace with `sharing.k8s.io/bootstrap-from: payments` and an import right away. Confirm the import is admitted and syncs, then confirm that a namespace older than 15 minutes is refused.

### Tests for User Story 9 ⚠️

- [X] T082 [P] [US9] Write the unit test in `plugin/pkg/admission/sharing/importgate/admission_test.go`: a namespace under 15 minutes old with a matching bootstrap label is admitted, a namespace 15 minutes or older is refused, and a label naming another namespace is refused (US9 scenarios 1 and 3, FR-021)
- [ ] T083 [P] [US9] Write the integration test in `test/integration/sharing/api_test.go`: a bootstrap-admitted import syncs, and the export status shows the namespace with `listed: false` (US9 scenarios 1 and 2)

### Implementation for User Story 9

- [X] T084 [US9] In `plugin/pkg/admission/sharing/importgate/admission.go`, add the bootstrap rule: a namespace less than 15 minutes old (from `metadata.creationTimestamp`) with `sharing.k8s.io/bootstrap-from` equal to `SecretImport.spec.export.namespace` is admitted. The 15-minute value is a constant (FR-021, research Decision 13). Citation: [data-model.md: SecretImport.spec.export.namespace]
- [X] T085 [US9] In `pkg/controller/sharing/status.go`, show a bootstrap-admitted namespace as `ConsumerStatus.listed` `false` until the owner lists it (FR-021). Citation: [data-model.md: ConsumerStatus.listed]

**Checkpoint**: All user stories work independently.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Observability, gate-off behaviour, end-to-end coverage, scale evidence and validation

- [X] T086 [P] Write `pkg/controller/sharing/metrics/metrics.go` with `secret_sharing_sync_total{result}`, `secret_sharing_sync_duration_seconds`, `secret_sharing_remote_fetch_total{peer,outcome}` and `secret_sharing_export_targets{export}` (FR-031, research Decision 14). Run `make update` to regenerate `hack/tools/instrumentation/documentation/documentation.md`
- [ ] T087 [P] Write the gate-off integration test in `test/integration/sharing/api_test.go`: with `SecretSharing` off the API is not served, the controller does not start, existing copies remain and none are deleted (FR-042, FR-043)
- [X] T088 [P] Write the e2e suite in `test/e2e/sharing/sharing.go` tagged `[Feature:SecretSharing]`: single-cluster pull, rotation, refusal and delisting (SC-003, SC-005)
- [X] T089 [P] Write the scale benchmark in `pkg/controller/sharing/controller_benchmark_test.go` at about 4,100 namespaces, measuring the memory of the cluster-wide Secret informer (research Decision 8). This is a beta gate, so record the result in the KEP and do not block alpha on it
- [ ] T090 Run `make update` and `make verify`. Confirm the generated output has no diff and every new `.go` file has the license header from `hack/boilerplate/boilerplate.go.txt`. Add `hack/kube-api-linter/exceptions.yaml` or `api/api-rules/violation_exceptions.list` entries only if the linter flags a rule and the exception is justified (plan.md Project Structure)
- [ ] T091 Run the steps in `specs/001-secret-sharing/quickstart.md` (steps 1 to 12) and record the output for each step. Record the SIG review items from `research.md` (Open items 1 to 5) in the KEP notes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 11)**: All depend on Foundational. Stories US1, US2 and US3 are P1 and come first. US4 to US7 are P2. US8 and US9 are P3
- **Polish (Phase 12)**: Depends on the user stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent of other stories
- **US2 (P1)**: Builds on US1's copy builder (T029 to T030). Independently testable as rotation of an existing import
- **US3 (P1)**: Starts after Foundational. Independent of US1 and US2 (admission only)
- **US4 (P2)**: Reuses the US1 copy builder and US2 reconcile path, and the US4 adoption rules (T048, T049)
- **US5 (P2)**: Extends the US1 copy builder and the US4 ownership path
- **US6 (P2)**: Status and events over US1 to US5 reconcile paths. Its status writer (T062) is used by later stories
- **US7 (P2)**: Uses the US1 copy path and US6 status
- **US8 (P3)**: Reuses the US1 copy builder and US6 status. Needs the Foundational peer file loader
- **US9 (P3)**: Extends the US3 admission plugin and the US6 status writer

### Within Each User Story

- Tests are written first and must fail before the implementation tasks run
- The same file is never edited by two parallel tasks. Tasks on `admission.go`, `pull.go`, `status.go` and `controller.go` run in order
- The story is complete before the next priority starts

### Parallel Opportunities

- Setup tasks T002, T003 and T004 run in parallel
- Foundational tasks T006, T008, T009, T013, T014, T015, T016, T019, T020 and T021 run in parallel once their inputs exist
- Test tasks within a story run in parallel with each other
- Different stories can run in parallel by different owners once Foundational is done, except where a dependency is listed above

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Integration test in test/integration/sharing/pull_test.go: listed namespace gets the Secret (T027)"
Task: "Unit test for the copy builder in pkg/controller/sharing/pull_test.go (T028)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test User Story 1 on its own, using quickstart steps 1 to 4

### Incremental Delivery

1. Setup and Foundational: the API serves and the gate works
2. US1 and US2 (P1, pull): owners share and rotate
3. US3 (P1, admission): unauthorized imports are refused
4. US4 and US5 (P2, push and ConfigMap): replicator migration path
5. US6 and US7 (P2, status and delisting): operability and safe removal
6. US8 and US9 (P3, remote and bootstrap)
7. Polish: metrics, gate-off, e2e, scale, validation

---

## Notes

- `[P]` means different files and no dependency on an incomplete task
- `[Story]` maps each task to its user story for traceability
- Each user story is independently completable and testable
- Commit after each task or logical group, following the repository's commit rules
- Decisions taken in place of open questions, recorded here as the task generator's choices:
  - **Tests included.** The plan requires unit, integration and e2e suites (Testing section, research Decision 15), so test tasks are kept
  - **Copy ownership by import.** data-model.md's copy annotations name the export, not the importing `SecretImport`, so deletion of an import needs the import's UID on the copy. T070 adds it and updates `data-model.md` in the same change
  - **Source missing at admission.** The keyMapping check is skipped when the source Secret is absent, and the controller reports `SourceMissing` instead (T042)
  - **Peer identity package.** `pkg/registry/sharing/peers/` is a new package not named in plan.md (T076)
  - **HTTPS validation placement.** The https rule for `SecretImport.spec.server` is enforced in shared validation (T010), so it applies at creation through the API, and the remote admission check (T081) covers only the clusters listing
  - **Adoption is not an exception to FR-020.** A target held by another export is a conflict in both push and pull (T047, T049)
