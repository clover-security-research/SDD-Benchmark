---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (all present), quickstart.md

**Tests**: Not requested as TDD. Meaningful unit, integration and e2e tests are included because plan.md (Testing) and AGENTS.md require them. No trivial coverage-only tests.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US6)

## Repository rules that apply to every task (AGENTS.md)

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, generated clientsets/listers/informers/applyconfigurations. Regenerate with `make update`.
- Never edit `go.mod`/`go.work` or run `go mod tidy`; no new third-party modules are needed.
- Staging code (`staging/src/k8s.io/*`) never imports `k8s.io/kubernetes`.
- No Secret values in status, events, logs, metrics or error messages (FR-012, FR-026).
- Comments explain "why" only. Error messages are actionable and specific.
- Field citations below use the form `data-model.md` `Entity.field`. The canonical constraint is defined there; tasks do not restate it unless they narrow it.

## Path Conventions

Kubernetes built-in API group layout from plan.md "Source Code": API in `staging/src/k8s.io/api/sharing/v1alpha1`, internal types/validation in `pkg/apis/sharing`, registry in `pkg/registry/sharing`, admission in `plugin/pkg/admission/secretsharing`, controller in `pkg/controller/secretsharing`, wiring in `cmd/kube-controller-manager/app`, kubectl in `staging/src/k8s.io/kubectl/pkg/cmd/create`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package scaffolding (plan.md slice 1, research.md R14)

- [X] T001 Add the `SecretSharing` alpha feature gate (default false) to `pkg/features/kube_features.go` and the versioned entry in `pkg/features/versioned_kube_features.go`
- [X] T002 [P] Create package skeletons with `doc.go` (boilerplate header, `+k8s:` tags as per `storagemigration`) in `staging/src/k8s.io/api/sharing/v1alpha1/`, `pkg/apis/sharing/`, `pkg/apis/sharing/v1alpha1/`, `pkg/apis/sharing/validation/`, `pkg/apis/sharing/install/`
- [X] T003 [P] Create package skeletons with `doc.go` for `pkg/registry/sharing/rest/`, `pkg/registry/sharing/secretexport/`, `pkg/registry/sharing/secretimport/`, `plugin/pkg/admission/secretsharing/`, `pkg/controller/secretsharing/`, `pkg/controller/secretsharing/config/`, `pkg/controller/secretsharing/metrics/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API group, validation, storage, shared authorization helper, controller scaffolding. No user story can start before this completes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and generated code

- [X] T004 [P] Define public `SecretExport`, `SecretExportSpec`, `SecretExportStatus`, `SecretImport`, `SecretImportSpec`, `SecretImportStatus`, `SecretExportData`, list types and string-typed enums (`Pull`/`Push`, `Secret`/`ConfigMap`, consumer kind `Import`/`Push`) in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`. Field names, types and optionality follow `data-model.md` `SecretExport.spec.*`, `SecretExport.status.*`, `SecretImport.spec.*`, `SecretImport.status.*` and `SecretExportData`. Include the status reason constants listed in `data-model.md` "Reasons"
- [X] T005 [P] Add `register.go` (group `sharing.k8s.io`, `SecretExportData` registered as a non-list kind, `SecretExportDataOptions` with `namespace`) in `staging/src/k8s.io/api/sharing/v1alpha1/register.go`
- [X] T006 [P] Define the internal types mirroring T004 in `pkg/apis/sharing/types.go` and `pkg/apis/sharing/register.go`
- [X] T007 [P] Add the group installer in `pkg/apis/sharing/install/install.go`
- [X] T008 Add defaulting in `pkg/apis/sharing/v1alpha1/defaults.go` and `register.go` for `data-model.md` `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.allowConfigMap` and `SecretImport.spec.as`
- [X] T009 Run `make update` to generate deepcopy, defaulter, conversion, protobuf, openapi, clientset, listers, informers, applyconfigurations and API roundtrip fixtures for `sharing.k8s.io/v1alpha1`. Commit generated output unedited. Depends on T004–T008

### Validation

- [X] T010 Implement `ValidateSecretExport` / `ValidateSecretExportUpdate` in `pkg/apis/sharing/validation/validation.go` for `data-model.md` `SecretExport.spec.secretName` (including immutability), `SecretExport.spec.keys`, `SecretExport.spec.distribution`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.push.targetName`, `SecretExport.spec.peers[]` and `SecretExport.spec.allowConfigMap`. Task-specific addition: `spec.push` is rejected when distribution is `Pull`
- [X] T011 Implement `ValidateSecretImport` / `ValidateSecretImportUpdate` in `pkg/apis/sharing/validation/validation.go` for `data-model.md` `SecretImport.spec.source.exportNamespace`, `SecretImport.spec.source.exportName`, `SecretImport.spec.source.exportUID` (immutable once set), `SecretImport.spec.source.peer`, `SecretImport.spec.targetName`, `SecretImport.spec.as` and `SecretImport.spec.keyMapping` (duplicate target keys rejected at create, per spec edge case). `SecretImport.spec.source`, `targetName` and `as` are immutable per `data-model.md` "SecretImport" note
- [X] T012 Implement status validation (condition shape, reasons limited to the `data-model.md` "Reasons" set, `SecretExport.status.consumers[]` cap and `SecretExport.status.consumersTruncated`) in `pkg/apis/sharing/validation/validation.go`
- [X] T013 [P] Table-driven validation tests for T010–T012, including every immutable field and the duplicate key-mapping case, in `pkg/apis/sharing/validation/validation_test.go`
- [X] T014 [P] Defaulting tests in `pkg/apis/sharing/v1alpha1/defaults_test.go`

### Registry and server wiring

- [X] T015 [P] Implement the SecretExport strategy and status strategy (generation bump on spec change, `PrepareForCreate/Update`, `Validate*`) in `pkg/registry/sharing/secretexport/strategy.go`
- [X] T016 [P] Implement the SecretImport strategy and status strategy in `pkg/registry/sharing/secretimport/strategy.go`
- [X] T017 Implement generic-registry storage with `status` subresource for SecretExport in `pkg/registry/sharing/secretexport/storage/storage.go`. Depends on T015
- [X] T018 Implement generic-registry storage with `status` subresource for SecretImport in `pkg/registry/sharing/secretimport/storage/storage.go`. Depends on T016
- [X] T019 Implement the REST storage provider (v1alpha1 only, gated by `SecretSharing`) in `pkg/registry/sharing/rest/storage_sharing.go`. Depends on T017, T018
- [X] T020 Register the provider in `pkg/controlplane/instance.go` and the storage version in `pkg/kubeapiserver/default_storage_factory_builder.go`. Add `sharing.k8s.io/v1alpha1` to the alpha-API list used by `--runtime-config` handling if one exists for storagemigration. Depends on T019
- [X] T021 [P] Add printer columns for `kubectl get` (Synced, Reason, Age for imports; Distribution, Age for exports) in `pkg/printers/internalversion/printers.go` and `pkg/printers/internalversion/printers_test.go`
- [X] T022 [P] Add storage-data entries for both kinds in `test/integration/etcd/data.go`
- [X] T023 [P] Registry storage tests (create/get/update/status/delete roundtrip) in `pkg/registry/sharing/secretexport/storage/storage_test.go` and `pkg/registry/sharing/secretimport/storage/storage_test.go`

### Shared authorization and controller scaffolding

- [X] T024 Implement the shared consumer-authorization helper in `pkg/controller/secretsharing/authz/authz.go`: given an export, a namespace object and the excluded-namespace set, decide listed/not listed using `data-model.md` `SecretExport.spec.consumers.namespaces` and `SecretExport.spec.consumers.namespaceSelector` (empty selector matches all non-excluded; `nil` matches none; excluded namespaces never match even when named). Used by both admission and controller (research.md R2). No label or field from the import side may influence the result (FR-011)
- [X] T025 [P] Exhaustive table tests for T024 (named, selector, empty selector, nil selector, excluded-but-named, label added by consumer) in `pkg/controller/secretsharing/authz/authz_test.go`
- [X] T026 [P] Define managed-copy constants and helpers (`sharing.k8s.io/managed-by`, `sharing.k8s.io/source`, `sharing.k8s.io/content-hash`, `sharing.k8s.io/adopted`, accept-push label) per `data-model.md` "Managed copy" and "Namespace labels" in `pkg/controller/secretsharing/markers.go`
- [X] T027 [P] Define the internal and v1alpha1 component config types (`SecretSharingConfiguration`, and `SecretSharingPeers` per `contracts/controller-configuration.md`) with defaults and validation in `pkg/controller/secretsharing/config/` and add the configuration to `pkg/controller/apis/config` / `kubectrlmgrconfig` as research.md R14 specifies
- [X] T028 Add kube-controller-manager flags `--secret-sharing-excluded-namespaces`, `--secret-sharing-remote-sync-period` (min 10s), `--secret-sharing-peers-config`, `--secret-sharing-max-concurrent-writes` in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` and register them in `cmd/kube-controller-manager/app/options/options.go`, with options tests. Depends on T027
- [X] T029 Add the same `--secret-sharing-excluded-namespaces` flag (same default) to kube-apiserver options in `pkg/kubeapiserver/options/` for the admission side (contracts/controller-configuration.md)
- [X] T030 [P] Register metrics `secret_sharing_sync_total`, `secret_sharing_sync_duration_seconds`, `secret_sharing_remote_fetch_total`, `secret_sharing_export_consumers` (alpha stability, bounded labels per research.md R15) in `pkg/controller/secretsharing/metrics/metrics.go`
- [X] T031 Create the controller skeleton in `pkg/controller/secretsharing/controller.go`: SecretExport, SecretImport and Namespace informers, metadata-only informers for Secrets and ConfigMaps (managed copies label-filtered), workqueues, bounded writer pool (default 20), event recorder, and the single `authorizedTarget()` write guard from research.md R7. Depends on T024, T026, T030
- [X] T032 Wire the controller: add `names.SecretSharingController` in `cmd/kube-controller-manager/app/names/controller_names.go` (via `names` package) and descriptor in `cmd/kube-controller-manager/app/secretsharing.go`, registered in `cmd/kube-controller-manager/app/controllermanager.go`. Controller starts only when `SecretSharing` is enabled and uses `controllerContext.NewClient` for audit attribution (FR-033). Depends on T028, T031
- [X] T033 Add the controller RBAC role `system:controller:secret-sharing-controller` per `contracts/sharing.k8s.io-v1alpha1.md` "RBAC" in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`, with a comment documenting the residual cluster-wide Secret write risk (research.md R7). Run `make update` for the bootstrap policy testdata under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`
- [X] T034 [P] Controller-manager wiring test (controller registered, disabled when gate off) in `cmd/kube-controller-manager/app/controllermanager_test.go`

**Checkpoint**: Group serves with the gate on; validation, storage and scaffolding are in place.

---

## Phase 3: User Story 1 - Owner shares a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: Owner exports a Secret to listed namespaces; consumers import it under a chosen name; rotation propagates; de-listing freezes copies.

**Independent Test**: Quickstart section 2: export to two namespaces, import in each, verify data, rotate, verify update, import from an unlisted namespace is rejected naming the export; de-list and verify freeze.

### Admission (fail-fast authorization, FR-010/FR-011)

- [X] T035 [US1] Implement admission plugin `SecretImportAuthorization` in `plugin/pkg/admission/secretsharing/admission.go`: on SecretImport CREATE (local) resolve the export from a lister, reject unlisted namespaces, missing exports and excluded namespaces with the exact messages in `contracts/sharing.k8s.io-v1alpha1.md` "Admission behaviour", set `data-model.md` `SecretImport.spec.source.exportUID` in the mutating phase and enforce its immutability on UPDATE. Use T024. Remote imports (`spec.source.peer` set) skip export lookup
- [X] T036 [US1] Reject excluded namespaces as consumer namespaces or push targets on SecretExport create/update in `plugin/pkg/admission/secretsharing/admission.go` (research.md R3 and data-model "Excluded namespaces")
- [X] T037 [US1] Register the plugin in `plugin/pkg/admission/secretsharing/` `Register`, `pkg/kubeapiserver/options/plugins.go` and the default-on / ordering lists in `pkg/kubeapiserver/options/admission.go`, active only when the gate is on (contracts/controller-configuration.md). Depends on T035
- [X] T038 [P] [US1] Admission unit tests (listed, unlisted, selector, missing export, excluded, UID set, immutability, gate off) in `plugin/pkg/admission/secretsharing/admission_test.go`

### RBAC

- [X] T039 [US1] Add aggregated `edit` rules for `secretexports` and `secretimports` (no `distribute`, no `/data`, no `/status`) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (FR-027). Run `make update` for testdata. Depends on T033 to avoid concurrent testdata edits

### Controller: local pull imports

- [X] T040 [US1] Implement the import sync in `pkg/controller/secretsharing/import_sync.go`: resolve export, verify `status`/`spec.source.exportUID` binding, re-check authorization with T024, `get` the source Secret, apply the export's key subset (`data-model.md` `SecretExport.spec.keys`) and the import's `data-model.md` `SecretImport.spec.keyMapping`, render and create or update the target Secret with managed markers (T026), skip writes when the content hash is unchanged
- [X] T041 [US1] Implement frozen-state handling in `pkg/controller/secretsharing/import_sync.go` per `data-model.md` "State transitions": `NotAConsumer`, `ExportMissing` (including UID mismatch on re-created export), `SourceMissing` retain existing data and are never written to again until cleared (FR-016, FR-017, edge cases)
- [X] T042 [US1] Handle missing subset keys: deliver remaining keys and record `data-model.md` `SecretImport.status.missingKeys` and `SecretExport.status.missingKeys` in `pkg/controller/secretsharing/import_sync.go`
- [X] T043 [US1] Handle deletion in `pkg/controller/secretsharing/import_sync.go`: delete the created Secret on import deletion using a finalizer-free ownership check on `sharing.k8s.io/source` (FR-018). Release of adopted objects is added in US4
- [X] T044 [US1] Handle same-name conflicts in one namespace (first writer wins via resourceVersion-guarded create/update, loser reports `Conflict`, writes nothing) in `pkg/controller/secretsharing/import_sync.go`
- [X] T045 [US1] Implement fan-out event handlers in `pkg/controller/secretsharing/controller.go`: a source Secret change or export change enqueues every import bound to it; namespace and export consumer-list changes re-enqueue affected imports (FR-014, FR-015)
- [X] T046 [US1] Implement SecretExport status sync in `pkg/controller/secretsharing/export_sync.go`: `data-model.md` `SecretExport.status.consumers[]` (listed/synced, truncation at the cap with `SecretExport.status.consumersTruncated`), `SecretExport.status.conditions[]` (`Ready`, `SourceAvailable`), `SecretExport.status.sourceResourceVersion`; keep de-listed consumers visible with `listed: false` (FR-006, FR-016), drop entries for deleted namespaces
- [X] T047 [P] [US1] Unit tests for import sync (create, rotate, subset, mapping, missing key, de-list freeze, export recreated, source deleted, conflict, delete) in `pkg/controller/secretsharing/import_sync_test.go`
- [X] T048 [P] [US1] Unit tests for export status (consumer listing, de-listed entry, truncation) in `pkg/controller/secretsharing/export_sync_test.go`
- [X] T049 [P] [US1] Unit tests proving `authorizedTarget()` refuses every write without a matching authorized import in `pkg/controller/secretsharing/controller_test.go`
- [X] T050 [US1] Integration test harness and core scenarios (acceptance scenarios 1–8: create, rotate, unlisted rejected with named export, key subset/mapping, de-list freeze, export status, import delete, export delete) in `test/integration/secretsharing/main_test.go` and `test/integration/secretsharing/pull_test.go`
- [X] T051 [US1] Add `kubectl create secretexport` (`--secret`, `--namespaces`, `--keys`, `--configmap-allowed`) and `kubectl create secretimport` (`--from=NS/EXPORT`, `--target`, `--as`, `--map`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go`, `create_secretimport.go`, and register them in `create.go`, with tests in `create_secretexport_test.go` and `create_secretimport_test.go` (research.md R13, FR-032)

**Checkpoint**: User Story 1 works end to end and is independently testable (MVP).

---

## Phase 4: User Story 2 - On-call engineer checks import health without seeing values (Priority: P1)

**Goal**: `view`-only users can see import state, timestamps and reasons, never values.

**Independent Test**: Quickstart section 3: as a `view` user describe healthy and failing imports; Secret reads and `secretexports/data` stay denied.

- [X] T052 [US2] Add aggregated `view` rules (get list watch on `secretexports`, `secretimports`) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; verify no aggregated role grants `secretexports/data` or `distribute`; `make update` testdata
- [X] T053 [US2] Write the `Synced` condition with the distinct reason set from `data-model.md` "Reasons" and controller-authored messages (values never interpolated) plus `SecretImport.status.lastSyncTime` and `SecretImport.status.sourceResourceVersion` in `pkg/controller/secretsharing/status.go`; use it from `import_sync.go`
- [X] T054 [US2] Emit events `Synced`, `ExportMissing`, `NotAConsumer` on imports (transition-only to avoid event storms) in `pkg/controller/secretsharing/events.go` (FR-031)
- [X] T055 [US2] Emit sync metrics (`secret_sharing_sync_total`, `secret_sharing_sync_duration_seconds`, `secret_sharing_export_consumers`) from the sync paths in `pkg/controller/secretsharing/import_sync.go` and `export_sync.go`; update `test/instrumentation/testdata/` via `make update`
- [X] T056 [P] [US2] Verify `kubectl describe secretimport` through the generic describer shows `status.conditions[].message`; if it does not, add a dedicated describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with tests in `describe_test.go` (research.md R13)
- [X] T057 [P] [US2] Unit test that no status, event or message contains Secret values (sentinel value scan across all reasons) in `pkg/controller/secretsharing/status_test.go`
- [ ] T058 [P] [US2] RBAC integration test: `view` user reads import with status, is denied Secrets and `secretexports/data` in `test/integration/secretsharing/rbac_test.go` _(Not done: RBAC aggregation is not available in the integration test server; policy is covered by `TestDefaultRolesDoNotGrantSecretSharingPrivileges` and the bootstrap policy fixtures.)_
- [X] T059 [P] [US2] Alpha e2e `[Feature:SecretSharing]` for the view-only diagnostic path in `test/e2e/auth/secret_sharing.go`

**Checkpoint**: US1 and US2 deliver the P1 scope.

---

## Phase 5: User Story 3 - Platform team pushes shared material to every namespace (Priority: P2)

**Goal**: Cluster admins push a Secret into every matching, opted-in, non-excluded namespace, including new ones.

**Independent Test**: Quickstart section 4.

- [X] T060 [US3] Enforce the `distribute` verb on SecretExport CREATE/UPDATE where `data-model.md` `SecretExport.spec.distribution` is `Push` (or a push-only field changes) using the request authorizer in `plugin/pkg/admission/secretsharing/admission.go` (research.md R3, FR-004). Wire the authorizer into the plugin initializer if not already present in `pkg/kubeapiserver/admission/`
- [X] T061 [P] [US3] Admission tests for push privilege (edit user denied with the contract message, cluster-admin allowed, delegated ClusterRole allowed) in `plugin/pkg/admission/secretsharing/admission_test.go`
- [X] T062 [US3] Implement push distribution in `pkg/controller/secretsharing/push_sync.go`: select namespaces using T024 plus the `sharing.k8s.io/accept-push: "true"` label, write copies named by `data-model.md` `SecretExport.spec.push.targetName`, record `kind: Push` consumers in export status, never delete on mismatch (FR-003, FR-019)
- [X] T063 [US3] Add Namespace informer handlers for quick pickup of new or newly labelled namespaces and a 10-minute periodic re-scan in `pkg/controller/secretsharing/controller.go` (spec Assumptions)
- [X] T064 [US3] Leave copies in place and un-updated when a namespace stops matching, stops opting in or becomes excluded (FR-019, acceptance 3.5) in `pkg/controller/secretsharing/push_sync.go`
- [X] T065 [US3] Fan-out performance: bounded concurrent writers, `--secret-sharing-max-concurrent-writes`, controller client QPS/burst raised per research.md R10, content-hash skip, in `pkg/controller/secretsharing/push_sync.go` and `cmd/kube-controller-manager/app/secretsharing.go`
- [X] T066 [P] [US3] Unit tests for push selection, opt-in, exclusions, freeze on mismatch in `pkg/controller/secretsharing/push_sync_test.go`
- [ ] T067 [US3] Integration tests for push (acceptance 3.1–3.5) and a 4,100-namespace fan-out timing test against the 60 s target in `test/integration/secretsharing/push_test.go` _(Not done: push behavior is covered with 20 namespaces; the 4,100-namespace timing run was not performed.)_

**Checkpoint**: US3 works independently on top of the Foundational phase and US1 sync helpers.

---

## Phase 6: User Story 4 - Migrate from an existing replicator with no downtime (Priority: P2)

**Goal**: Existing target-named objects are adopted in place; released on import deletion.

**Independent Test**: Quickstart section 5.

- [X] T068 [US4] Implement in-place adoption in `pkg/controller/secretsharing/adopt.go`: single `update` of the existing object (never delete/create), set managed markers and `sharing.k8s.io/adopted=true`, replace data, set `data-model.md` `SecretImport.status.adopted`, emit `Adopted` event (FR-020, research.md R8)
- [X] T069 [US4] Implement adoption refusals in `pkg/controller/secretsharing/adopt.go`: service-account token Secrets, differing Secret type, objects whose `managed-by` label names a different source; report `AdoptionRefused` or `Conflict` and leave the object untouched (FR-021)
- [X] T070 [US4] Implement release on import deletion for adopted objects (remove label and annotations only, keep data) in `pkg/controller/secretsharing/adopt.go`, and call from `import_sync.go` deletion path (FR-018)
- [X] T071 [US4] Apply adoption to push targets in `pkg/controller/secretsharing/push_sync.go` and release behaviour on push export deletion
- [X] T072 [P] [US4] Unit tests for adoption, each refusal, release, and no absent interval (fake client asserts no delete call) in `pkg/controller/secretsharing/adopt_test.go`
- [X] T073 [US4] Integration test: UID unchanged after adoption, event emitted, release leaves the object in `test/integration/secretsharing/adopt_test.go`

---

## Phase 7: User Story 5 - Share trust bundles as ConfigMaps (Priority: P2)

**Goal**: Owner-opted ConfigMap delivery with binary-safe rendering.

**Independent Test**: Quickstart section 6.

- [X] T074 [US5] Enforce `data-model.md` `SecretExport.spec.allowConfigMap` in admission for `SecretImport.spec.as = ConfigMap` (message from `contracts/sharing.k8s.io-v1alpha1.md`) in `plugin/pkg/admission/secretsharing/admission.go`. Task-specific addition: also reject Push exports that request ConfigMap delivery while `allowConfigMap` is false (FR-007)
- [X] T075 [US5] Render ConfigMap targets (valid UTF-8 into `data`, others into `binaryData`) in `pkg/controller/secretsharing/render.go` and use it from `import_sync.go` and `push_sync.go`; controller re-check reports `ConfigMapNotAllowed` when the owner revokes the setting (frozen, nothing written)
- [X] T076 [US5] Enforce object-size limits: failed render reports `TooLarge` and keeps existing data, in `pkg/controller/secretsharing/render.go`
- [X] T077 [P] [US5] Unit tests for rendering (text, binary, mixed, oversized) and `ConfigMapNotAllowed` in `pkg/controller/secretsharing/render_test.go`
- [X] T078 [P] [US5] Admission tests for ConfigMap refusal in `plugin/pkg/admission/secretsharing/admission_test.go`
- [X] T079 [US5] Integration test for ConfigMap import and refusal (acceptance 5.1–5.3) in `test/integration/secretsharing/configmap_test.go`

---

## Phase 8: User Story 6 - Share across peer clusters (Priority: P3)

**Goal**: Operator-registered peers, secure remote fetch, `secretexports/data` endpoint.

**Independent Test**: Quickstart section 7 using two apiservers.

### Serving side

- [X] T080 [US6] Implement the `secretexports/data` `GetterWithOptions` in `pkg/registry/sharing/secretexport/storage/data.go` returning `data-model.md` `SecretExportData` (`exportUID`, `resourceVersion`, `data` with key subset applied) by reading the source Secret in-process; handler checks per `contracts/peer-data-endpoint.md` (cluster-id extra present, export lists cluster and requesting namespace, namespace not excluded, `namespace` option required: 400; failures 403 with fixed messages; 404 when absent)
- [X] T081 [US6] Force audit level `Metadata` for the `secretexports/data` subresource (research.md R12) in `pkg/registry/sharing/secretexport/storage/data.go` and the default audit policy handling where subresource overrides are defined; add a test
- [X] T082 [US6] Mount the `data` subresource in `pkg/registry/sharing/rest/storage_sharing.go`; confirm no aggregated role includes it in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (FR-023, FR-027) and add a bootstrap-policy test asserting it
- [X] T083 [P] [US6] Unit tests for the data endpoint (listed, unlisted cluster, unlisted namespace, excluded namespace, missing option, key subset, missing Secret) in `pkg/registry/sharing/secretexport/storage/data_test.go`

### Importing side

- [X] T084 [US6] Implement peers config loading, validation (`contracts/controller-configuration.md`), file watching/reload with keep-last-good on error and fail-at-startup on invalid, in `pkg/controller/secretsharing/config/peers.go` with tests in `peers_test.go`
- [X] T085 [US6] Implement the TokenRequest token source (service account `kube-system/secret-sharing-peer`, per-peer audience, 10-minute lifetime, cached, refresh at 80%) in `pkg/controller/secretsharing/remote/token.go` with tests
- [X] T086 [US6] Implement the per-peer HTTP client in `pkg/controller/secretsharing/remote/client.go`: CA only from the registered bundle, `CheckRedirect` max 3 hops to the same peer's registered endpoints, token RoundTripper re-checking destination, 1 MiB decoded limit, bodies discarded on error, fixed hint table for 401/403/404/dial/TLS (research.md R11, FR-024..FR-026)
- [X] T087 [US6] Implement remote import sync in `pkg/controller/secretsharing/remote_sync.go`: `PeerNotRegistered` with no credential minted or sent; refresh period from `--secret-sharing-remote-sync-period`; record first-seen UID in `data-model.md` `SecretImport.status.boundExportUID` and report `ExportMissing` on change; map failures to `RemoteUnavailable` / `PeerSetupExpired` with data retained (frozen)
- [X] T088 [US6] Emit `RemoteUnavailable` events and `secret_sharing_remote_fetch_total{cluster,code}` with fixed error classes in `pkg/controller/secretsharing/remote_sync.go`
- [X] T089 [P] [US6] Unit tests for the remote client (unregistered peer sends nothing, redirect to other host not followed, redirect within peer followed up to 3, token never forwarded, error messages contain no body content) in `pkg/controller/secretsharing/remote/client_test.go`
- [X] T090 [P] [US6] Unit tests for remote sync state transitions in `pkg/controller/secretsharing/remote_sync_test.go`
- [ ] T091 [US6] Two-apiserver integration test: sync, rotation within 2 minutes, unlisted namespace refused, unreachable peer diagnostic, unregistered endpoint receives no request, in `test/integration/secretsharing/peer_test.go` _(Not done: no two-apiserver integration test; remote sync is covered by unit tests with a TLS test server and a fake fetcher.)_

**Checkpoint**: All user stories functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T092 [P] Verify that the feature gate off leaves materialized objects in place and serves no API (FR-029) in `test/integration/secretsharing/gate_test.go`
- [X] T093 [P] Add API documentation comments and run `make update` once more for openapi, docs and instrumentation testdata
- [X] T094 [P] Document operator setup (flags, peers file, JWTAuthenticator, `system:sharing-peers` RBAC, residual cluster-wide Secret write risk) in the package doc `pkg/controller/secretsharing/doc.go`
- [X] T095 Optional hardening: evaluate a ValidatingAdmissionPolicy limiting the controller identity to managed objects (research.md R7); record the outcome in `pkg/controller/secretsharing/doc.go`, no code unless it can express adoption
- [ ] T096 Run `make verify` and fix findings, then run the automated equivalents in `quickstart.md` _(Not done: only targeted verifies were run (gofmt, boilerplate, import-boss, codegen, feature gates, openapi); the full `make verify` was not.)_
- [ ] T097 Walk through `quickstart.md` sections 1–7 against a local cluster and record deviations _(Not done: needs a local cluster with two API servers; not run.)_

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: after Setup; blocks all stories. Inside it: T004–T008 → T009 (`make update`) → registry (T015–T020); T024 before T031; T027 → T028 → T032; T033 before T039/T052 (shared testdata).
- **US1 (P1)**, **US2 (P1)**: after Foundational. US2 reuses T040/T053 sync code from US1, so it follows US1 in practice but is testable with its own scenarios.
- **US3 (P2)**: after Foundational; reuses rendering in T040 and the admission file from US1 (T060 edits the same file as T035/T036, so sequence it after them).
- **US4 (P2)**: after US1 (hooks into import sync) and US3 for T071.
- **US5 (P2)**: after US1; T075 touches push_sync.go, so after T062 if US3 is built.
- **US6 (P3)**: after US1; independent of US3–US5 except the shared `render.go`.
- **Polish**: after the desired stories.

### Same-file sequencing

`import_sync.go` (T040–T044, T053, T055, T070, T075), `admission.go` (T035, T036, T060, T074), `push_sync.go` (T062, T064, T065, T071, T075), `controller.go` (T031, T045, T063) and `policy.go` (T039, T052, T082) are edited by several tasks. Do them in ID order, never in parallel.

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T004–T007; T013/T014; T015/T016; T021–T023; T025–T027; T030; T034.
- US1: T038, T047–T049 after their implementation tasks.
- US2: T056–T059.
- US3–US5 can proceed in parallel by different developers after US1, mindful of the shared files above.

### Parallel Example: Foundational API types

```text
Task: "Define public types in staging/src/k8s.io/api/sharing/v1alpha1/types.go"
Task: "Add register.go in staging/src/k8s.io/api/sharing/v1alpha1/register.go"
Task: "Define internal types in pkg/apis/sharing/types.go"
Task: "Add group installer in pkg/apis/sharing/install/install.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2 (this is plan.md slices 1 and part of 2/3).
2. Phase 3 (admission, controller pull sync, edit RBAC, kubectl create).
3. **Stop and validate** with quickstart section 2 and `test/integration/secretsharing`.

### Incremental Delivery (matches plan.md PR slices)

1. Slice 1: T001–T023 (API, registry, generated code).
2. Slice 2: T035–T039, T052 (admission and RBAC).
3. Slice 3: T024–T034, T040–T049, T053–T058 (controller local pull, status, metrics).
4. Slice 4: US3 and US5 (push, ConfigMap) and US4 (adoption).
5. Slice 5: US6 (data endpoint, peers, remote imports).
6. Slice 6: T051, T059, docs and Polish.

Each slice keeps the gate off by default. When squashing review fixes, fold them into the commit they fix (AGENTS.md).

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- The human author remains responsible for all submitted changes (see `CONTRIBUTING.md`); disclose AI use in the PR.
- Do not put `@mentions`, `fixes #...` or `Co-authored-by:` in commit messages.
