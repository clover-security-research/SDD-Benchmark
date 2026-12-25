---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md (R1-R12), data-model.md, contracts/ (api.md, peer-endpoint.md, operator-config.md), quickstart.md

**Tests**: The plan commits to behaviour-focused tests (admission rules, adoption, revocation, redirect policy, storage data). Test tasks are included per story, targeting FR behaviours only, not coverage padding.

**Organization**: Grouped by user story. Priority order is P1 (US1, US2, US3), P2 (US4, US5, US6, US8), P3 (US7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: US1-US8, from spec.md
- Field citations use `data-model.md` `Entity.field`; the canonical rules live there, not here.

## Path Conventions

Kubernetes monorepo, paths from repo root. Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, api docs, clients) come only from `make update`; never hand-edit them. Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`. Do not touch `go.mod`/`go.work`.

## Phase 1: Setup

**Purpose**: Feature gate and package skeletons

- [X] T001 Add the `CrossNamespaceSecretSharing` alpha gate (default false) in `pkg/features/kube_features.go` and its entry in `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [X] T002 [P] Create API package skeleton `staging/src/k8s.io/api/sharing/v1alpha1/` with `doc.go` and `register.go` (group `sharing.k8s.io`, kinds `SecretExport`, `SecretImport`, lists)
- [X] T003 [P] Create empty package skeletons with `doc.go` for `pkg/apis/sharing/`, `pkg/registry/sharing/`, `plugin/pkg/admission/secretsharing/`, `pkg/controller/secretsharing/`, `test/integration/secretsharing/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API group, storage, shared config and the controller/admission shells that every story needs

**⚠️ CRITICAL**: No user story work starts until this phase is complete

- [X] T004 Define versioned types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`: `SecretExport` and `SecretImport` spec/status per data-model.md (`SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.consumers.clusters[]`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.allowConfigMap`, `SecretExport.status.consumers[]`, `SecretExport.status.conditions[]`, `SecretImport.spec.exportRef.namespace/name`, `SecretImport.spec.exportRef.uid`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMappings[]`, `SecretImport.spec.remote`, `SecretImport.status.conditions[]`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceResourceVersion`, `SecretImport.status.observedExportGeneration`), each cited to its `data-model.md` definition, with list-map markers on `data-model.md` `SecretExport.status.consumers[]` (namespace+kind), plus the `SecretExportData` response type for the peer endpoint
- [X] T005 Define internal types in `pkg/apis/sharing/types.go`, `register.go`, and `install/install.go` mirroring T004 (depends on T004)
- [X] T006 [P] Add defaulting in `pkg/apis/sharing/v1alpha1/defaults.go` and `register.go`: `data-model.md` `SecretExport.spec.distribution` and `SecretImport.spec.representation` default to their documented values, `SecretExport.spec.push.targetName` defaults to `spec.secretName`, `SecretExport.spec.push.representation` default (depends on T005)
- [X] T007 [P] Implement `SecretExport` validation in `pkg/apis/sharing/validation/validation.go` enforcing the rules in `data-model.md` for `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.consumers.clusters[]`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.representation`, `SecretExport.spec.allowConfigMap`; excluded namespaces in the explicit list stay valid (depends on T005)
- [X] T008 [P] Implement `SecretImport` validation in `pkg/apis/sharing/validation/validation_import.go` for `data-model.md` `SecretImport.spec.exportRef.namespace/name`, `SecretImport.spec.targetName`, `SecretImport.spec.representation`, `SecretImport.spec.keyMappings[]` (collisions are a field error on `spec.keyMappings`), `SecretImport.spec.remote`; `SecretImport.spec.exportRef.uid` immutable on update; status updates restricted to status fields (depends on T005)
- [X] T009 [P] Table-driven validation tests for T007/T008 in `pkg/apis/sharing/validation/validation_test.go`, covering key-mapping collision, push-only/pull-only field combinations and uid immutability
- [X] T010 Add registry strategies in `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretimport/strategy.go` (namespaced, status strategy, gate-aware field clearing on create/update) (depends on T007, T008)
- [X] T011 [P] Add REST storage in `pkg/registry/sharing/secretexport/storage/storage.go` (`secretexports`, `/status`) and `pkg/registry/sharing/secretimport/storage/storage.go` (`secretimports`, `/status`) (depends on T010)
- [X] T012 Add `pkg/registry/sharing/rest/storage_sharing.go` (`RESTStorageProvider`, enabled only when the gate is on) and register it in `pkg/controlplane/instance.go`; add storage version override in `pkg/kubeapiserver/default_storage_factory_builder.go` if required (depends on T011)
- [X] T013 [P] Add API round-trip/fuzz coverage by registering `sharing` in `pkg/api/testing` and `pkg/apis/sharing/install/roundtrip_test.go`; add storage-data entries for both kinds in `test/integration/etcd/data.go`
- [X] T014 Run `make update` to generate deepcopy, conversion, defaults, protobuf, openapi, clients/informers/listers and API docs; keep generated output untouched (depends on T004-T008, T012)
- [X] T015 [P] Define admission plugin config types, defaults and validation (`excludedNamespaces`, `peers[]` with `id`, `endpoint`, `caBundleFile`, `serviceIdentity`) in `plugin/pkg/admission/secretsharing/apis/secretsharing/` plus `v1alpha1/` per contracts/operator-config.md; run `make update` afterwards
- [X] T016 Create the `SecretSharing` plugin shell in `plugin/pkg/admission/secretsharing/admission.go`: `Register`, gate-off no-op, informer and authorizer wiring (as `plugin/pkg/admission/certificates/subjectrestriction`), config loading from T015; register in `pkg/kubeapiserver/options/plugins.go` and the default-on list in `cmd/kube-apiserver/app/options/` (depends on T015)
- [X] T017 [P] Add the shared peers-file and excluded-namespace loader in `pkg/controller/secretsharing/config/` (`SecretSharingControllerConfiguration`: `excludedNamespaces`, `remoteSyncPeriod` default 60s, `peersConfigFile`, token file) with defaults, validation and generated config types; run `make update`
- [X] T018 Create the controller shell in `pkg/controller/secretsharing/controller.go`: informers (exports, imports, namespaces, secrets, metadata-only managed ConfigMaps), indexers (imports by export UID, managed objects by owner UID), rate-limited workqueue with a configurable worker count (default 50), and a full resync every 10 minutes (FR-020) (depends on T014)
- [X] T019 [P] Add controller descriptor `cmd/kube-controller-manager/app/secretsharing.go`, the entry in `cmd/kube-controller-manager/names/controller_names.go`, registration in `cmd/kube-controller-manager/app/controllermanager.go`, and the `--secret-sharing-*` flags in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` (gate-checked; raised client rate limits as `storageversionmigrator.go` does) (depends on T017, T018)
- [X] T020 [P] Add managed-object helpers in `pkg/controller/secretsharing/managed.go`: label `sharing.k8s.io/managed`, owner-kind/owner-uid/owner-ref annotations, type compatibility check, rendering of shared keys with the `SecretExport.spec.keys` filter and `SecretImport.spec.keyMappings[]` renames, content hash for write skipping; with `managed_test.go`
- [X] T021 [P] Add metrics in `pkg/controller/secretsharing/metrics/metrics.go` (`secret_sharing_syncs_total{result}`, `secret_sharing_sync_duration_seconds`, `secret_sharing_remote_fetches_total{cluster,code}`, `secret_sharing_consumers{namespace}`; alpha stability; no value-derived labels) and register them
- [X] T022 Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (+ `testdata/`): `edit`/`admin` CRUD on `secretimports` and `secretexports` (no `push`, no `secretexports/data`), `view` get/list/watch on both and `/status`, controller role `system:controller:secret-sharing` per contracts/api.md; all gate-conditional; regenerate testdata per the package's instructions
- [X] T023 [P] Add `test/integration/secretsharing/main_test.go` and `util.go`: test server helper starting kube-apiserver with the gate, runtime-config and admission config, and the controller in-process, plus helpers to create users with `edit`/`view`/admin roles

**Checkpoint**: API served, admission and controller shells loaded; user stories can begin

---

## Phase 3: User Story 1 - Share a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: Owner exports a Secret to listed namespaces (explicit or selector); consumers import it as a local Secret with optional key subset and renames.

**Independent Test**: Export to `checkout`, import there, see the Secret with shared keys; import from an unlisted namespace is rejected with the uniform message.

### Tests for User Story 1

- [X] T024 [P] [US1] Admission tests in `plugin/pkg/admission/secretsharing/admission_test.go`: uniform rejection text for missing vs unlisted vs excluded (FR-011), selector and empty-selector matching, creator lacking create/update on the target rejected, uid overwritten on create, gate-off no-op
- [X] T025 [P] [US1] Local sync tests in `pkg/controller/secretsharing/local_test.go`: copy creation, key subset, key renames, last-sync and source version in status
- [X] T026 [P] [US1] Integration test `test/integration/secretsharing/share_test.go` for quickstart scenario 1 and the acceptance cases in spec US1 (listed, unlisted, selector, permission on target)

### Implementation for User Story 1

- [X] T027 [US1] Implement SecretImport create checks in `plugin/pkg/admission/secretsharing/admission.go`: resolve export from the informer, match `SecretExport.spec.consumers.namespaces` and `SecretExport.spec.consumers.namespaceSelector` against the importer namespace, reject operator-excluded namespaces, emit the single uniform message from contracts/api.md, and stamp `SecretImport.spec.exportRef.uid` (mutating step)
- [X] T028 [US1] Add the creator-permission check in `plugin/pkg/admission/secretsharing/authz.go`: authorizer lookup for `create` and `update` on the target Secret or ConfigMap in the importer namespace as the request user; the error names the target and verb (depends on T027)
- [X] T029 [US1] Implement the local import syncer in `pkg/controller/secretsharing/local.go`: resolve export, verify UID matches `SecretImport.spec.exportRef.uid`, re-check consumer listing and exclusion, render keys via T020, create/update the Secret, set the `Synced` condition, `SecretImport.status.lastSyncTime` and `SecretImport.status.sourceResourceVersion` (never data); skip the write when the hash is unchanged (depends on T018, T020)
- [X] T030 [US1] Maintain `SecretExport.status.consumers[]` (namespace, kind `Import`, lastSyncTime, listed, message) in `pkg/controller/secretsharing/exportstatus.go` using status update with list-map semantics; emit the `Synced` event and metrics (depends on T029, T021)
- [X] T031 [US1] Add `kubectl create secretexport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` (`--secret`, `--namespaces`, `--keys`) and `create_secretimport.go` (`--from=ns/name`, `--target`, `--map-key`), register both in `create.go`, with unit tests using fake clients
- [X] T032 [P] [US1] Add `kubectl get` printers/columns in `pkg/printers/internalversion/printers.go`, with tests in `printers_test.go`

**Checkpoint**: US1 works end to end and is the MVP

---

## Phase 4: User Story 2 - Rotate once, everyone follows (Priority: P1)

**Goal**: Source changes reach every import within 60 s p99; removed keys disappear; failures keep last good data.

**Independent Test**: Several imports; change the source; all copies match within the bound; remove a key; break the key filter and observe `MissingKeys`.

### Tests for User Story 2

- [X] T033 [P] [US2] Unit tests in `pkg/controller/secretsharing/rotation_test.go`: source update enqueues each bound import as an independent item, key removal propagates, `SourceMissing` and `MissingKeys` keep last good data, unchanged data skips writes
- [X] T034 [P] [US2] Opt-in scale test `test/integration/secretsharing/scale_test.go` (skipped unless an env var is set): 4,100 namespaces with imports, assert p99 ≤ 60 s (research R9)

### Implementation for User Story 2

- [X] T035 [US2] Add source-Secret and export event handlers in `pkg/controller/secretsharing/controller.go` to enqueue bound imports (via the export-UID index) and push targets as independent queue items
- [X] T036 [US2] Handle `SourceMissing` and `MissingKeys` in `pkg/controller/secretsharing/local.go`: set `Synced=False` with the reason and a message naming the missing keys, keep last data, emit events; recover to `Synced=True` when fixed
- [X] T037 [US2] Tune worker count, client QPS/burst and flag (`--concurrent-secret-sharing-syncs`) in `cmd/kube-controller-manager/app/secretsharing.go` for the 60 s bound; verify with T034

**Checkpoint**: US1 and US2 both work

---

## Phase 5: User Story 3 - Observe import health without reading values (Priority: P1)

**Goal**: A `view`-only user sees sync state, time, source version, reasons and the export's consumer table, without Secret access.

**Independent Test**: As `view`, describe healthy, export-missing and broken-remote imports; Secret reads stay forbidden.

### Tests for User Story 3

- [X] T038 [P] [US3] Describer tests in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` for both kinds (conditions, reasons, consumer table with `listed`)
- [X] T039 [P] [US3] Integration test `test/integration/secretsharing/observe_test.go`: `view` user can get/list/watch imports, exports and status, cannot read the copy or `secretexports/data`; status, events and metrics contain no Secret values (FR-022)

### Implementation for User Story 3

- [X] T040 [US3] Add `describeSecretExport` and `describeSecretImport` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and register them in the describer map
- [X] T041 [US3] Define the documented reason constants (`Synced`, `ExportMissing`, `SourceMissing`, `NotAConsumer`, `MissingKeys`, `NonTextValue`, `Conflict`, `RemoteUnavailable`, `ExcludedNamespace`) in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and use them in controller status writes; keep messages actionable and value-free in `pkg/controller/secretsharing/status.go`
- [X] T042 [US3] Emit import events (`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`, `Conflict`) via the event recorder in `pkg/controller/secretsharing/events.go`, value-free (FR-029)

**Checkpoint**: P1 stories complete

---

## Phase 6: User Story 4 - Push into opted-in namespaces (Priority: P2)

**Goal**: Push exports write to every namespace that has the accept-push label and matches consumers; creating them needs the separate `push` verb.

**Independent Test**: Empty-selector push export; two labelled namespaces get copies, unlabelled and excluded ones do not; `edit`-only user is rejected; second claimant gets `Conflict`.

### Tests for User Story 4

- [X] T043 [P] [US4] Admission tests in `plugin/pkg/admission/secretsharing/push_test.go`: `push` verb required on create, on change to Push and on change from Push; `edit` alone rejected
- [X] T044 [P] [US4] Push syncer tests in `pkg/controller/secretsharing/push_test.go`: label gating, exclusion, target name default, first-claim-wins conflict, label removal leaves copy untouched
- [X] T045 [P] [US4] Integration test `test/integration/secretsharing/push_test.go` for quickstart scenario 4 including pick-up by the periodic sweep

### Implementation for User Story 4

- [X] T046 [US4] Enforce the `push` verb in `plugin/pkg/admission/secretsharing/admission.go` for `SecretExport.spec.distribution` create/update, naming the required verb in the error (R3)
- [X] T047 [US4] Implement `pkg/controller/secretsharing/push.go`: evaluate matching namespaces for `SecretExport.spec.consumers.namespaces` and `SecretExport.spec.consumers.namespaceSelector`, require label `sharing.k8s.io/accept-push=true`, skip excluded, write under `SecretExport.spec.push.targetName` as `SecretExport.spec.push.representation`, claim via the owner annotation, report `Conflict`, record `Push` entries in `SecretExport.status.consumers[]`
- [X] T048 [US4] Add namespace add/update handlers and a periodic push-target sweep (10 minutes, A10) in `pkg/controller/secretsharing/controller.go`
- [X] T049 [P] [US4] Add `--distribution=Push` to `create_secretexport.go` in `staging/src/k8s.io/kubectl/pkg/cmd/create/`, with tests

**Checkpoint**: US4 independent of US5-US8

---

## Phase 7: User Story 5 - Adopt existing objects (Priority: P2)

**Goal**: Existing same-type, unowned objects with the target name are updated in place, labelled, and kept in sync; incompatible or owned ones report `Conflict`.

**Independent Test**: Pre-create a stale Secret; import targeting it; same UID, fresh data, managed label, `Adopted` event; mismatched type or owned object unchanged with `Conflict`.

### Tests for User Story 5

- [X] T050 [P] [US5] Adoption tests in `pkg/controller/secretsharing/adopt_test.go`: in-place update (UID preserved, no delete), type mismatch, owned by another import or export, two imports with one target name
- [X] T051 [P] [US5] Integration test `test/integration/secretsharing/adopt_test.go` for quickstart scenario 5 asserting no moment where the object is missing (watch for DELETE events)

### Implementation for User Story 5

- [X] T052 [US5] Implement adoption in `pkg/controller/secretsharing/adopt.go` using `Update` (never delete/create), type-compatibility and owner-annotation checks, the `Adopted` event, and `Conflict` with an actionable message; the local (T029) and push (T047) writers call it
- [X] T053 [US5] Implement deletion of the managed object on import deletion in `pkg/controller/secretsharing/local.go`, re-reading and deleting with UID and resourceVersion preconditions only if the owner annotation still equals the import's UID (FR-018)

**Checkpoint**: US5 independent

---

## Phase 8: User Story 6 - ConfigMap form (Priority: P2)

**Goal**: Pull imports and Push exports can write ConfigMaps; the owner opts in for Pull; non-text values fail safely.

**Independent Test**: Export with `allowConfigMap`; ConfigMap import follows rotation; without opt-in the import is rejected; binary key gives `NonTextValue`.

### Tests for User Story 6

- [X] T054 [P] [US6] Unit tests in `pkg/controller/secretsharing/configmap_test.go`: text keys to `data`, invalid UTF-8 gives `NonTextValue` naming the key and keeps last good data
- [X] T055 [P] [US6] Integration test `test/integration/secretsharing/configmap_test.go` plus a case in `plugin/pkg/admission/secretsharing/admission_test.go`: ConfigMap import rejected unless `SecretExport.spec.allowConfigMap`

### Implementation for User Story 6

- [X] T056 [US6] Enforce `SecretExport.spec.allowConfigMap` for `SecretImport.spec.representation=ConfigMap` in `plugin/pkg/admission/secretsharing/admission.go`; the error tells the owner to set `allowConfigMap`
- [X] T057 [US6] Implement ConfigMap rendering and managed-object handling (metadata-only informer, label selector) in `pkg/controller/secretsharing/configmap.go` and wire it into the local and push syncers; set `NonTextValue` per R10
- [X] T058 [P] [US6] Add `--configmap` to `create_secretimport.go` and `--allow-configmap` to `create_secretexport.go` in `staging/src/k8s.io/kubectl/pkg/cmd/create/`, with tests

**Checkpoint**: US6 independent

---

## Phase 9: User Story 8 - Owner changes and removes access safely (Priority: P2)

**Goal**: Revocation stops updates but keeps the copy; export deletion and re-creation do not silently re-bind.

**Independent Test**: Remove a namespace from consumers; copy stays, rotation does not reach it, `listed: false`, `NotAConsumer`. Delete export gives `ExportMissing`; recreate does not re-attach.

### Tests for User Story 8

- [X] T059 [P] [US8] Unit tests in `pkg/controller/secretsharing/revoke_test.go`: revoked consumer not updated or deleted, newly added consumer syncs, UID mismatch gives `ExportMissing`, push namespace losing the label stays untouched
- [X] T060 [P] [US8] Integration test `test/integration/secretsharing/revoke_test.go` for quickstart scenario 3, plus gate-off restart (scenario 8, FR-028) leaving copies intact

### Implementation for User Story 8

- [X] T061 [US8] Implement revocation in `pkg/controller/secretsharing/local.go`: when no longer listed or excluded, skip all writes, set `NotAConsumer` (or `ExcludedNamespace`), set `listed=false` in `SecretExport.status.consumers[]`
- [X] T062 [US8] Implement `ExportMissing` handling for deleted exports and UID mismatch (A5) in `pkg/controller/secretsharing/local.go`, keeping last data; re-evaluate imports on export add/delete events in `controller.go`
- [X] T063 [US8] Ensure gate-off and controller restart never delete objects: verify no cleanup path runs when the gate is off in `cmd/kube-controller-manager/app/secretsharing.go` and `pkg/controller/secretsharing/controller.go`

**Checkpoint**: US8 independent

---

## Phase 10: User Story 7 - Share with peer clusters (Priority: P3)

**Goal**: Imports pull from operator-registered peers over HTTPS; peers serve only listed namespaces; credentials never leave registered endpoints.

**Independent Test**: Two clusters; remote import syncs and follows rotation within 2 minutes; unlisted namespace gets 403; unregistered endpoint rejected; foreign redirect not followed.

### Tests for User Story 7

- [X] T064 [P] [US7] Peer client tests in `pkg/controller/secretsharing/peer/client_test.go` using `httptest` servers: ≤3 redirects to registered hosts only, foreign redirect not followed and token not received, failure text is `HTTP <code>: <≤512 bytes>` or the dial/TLS error, wrong URL vs missing export vs untrusted CA distinguishable
- [X] T065 [P] [US7] Data-endpoint tests in `pkg/registry/sharing/secretexport/storage/data_test.go`: identity must match `clusterID`, namespace must be in `SecretExport.spec.consumers.clusters[]` for that cluster, excluded namespaces never qualify, only `SecretExport.spec.keys` served, uniform 403 for unknown cluster, not listed and export missing
- [X] T066 [P] [US7] Admission test cases in `plugin/pkg/admission/secretsharing/admission_test.go` for `SecretImport.spec.remote` matching a registered peer; unregistered rejected with no network call
- [X] T067 [P] [US7] Integration test `test/integration/secretsharing/peer_test.go` using two in-process apiservers (rotation, revoke by removing the remote namespace)

### Implementation for User Story 7

- [X] T068 [US7] Implement the read-only `data` subresource in `pkg/registry/sharing/secretexport/storage/data.go` per contracts/peer-endpoint.md (get only; authorizes `get` on `secretexports/data`; identity-to-peer mapping via `serviceIdentity`); register it in T012's storage map and add `SecretExportData` to the internal and versioned types; run `make update`
- [X] T069 [US7] Pass peer and excluded-namespace config from the admission plugin to the data subresource through a small interface defined in `pkg/registry/sharing/` and wired in `pkg/registry/sharing/rest/storage_sharing.go`
- [X] T070 [US7] Validate `SecretImport.spec.remote` against registered peers (ID, endpoint) in `plugin/pkg/admission/secretsharing/admission.go`
- [X] T071 [US7] Implement the peer HTTP client in `pkg/controller/secretsharing/peer/client.go`: pinned CA, per-request bearer token from the token file, `CheckRedirect` ≤3 hops restricted to registered hosts, bodies read only on non-2xx (limit 512 bytes)
- [X] T072 [US7] Implement the remote syncer in `pkg/controller/secretsharing/remote.go`: refresh each `remoteSyncPeriod`, re-check peer registration and exclusion every sync, set `RemoteUnavailable` with the client error text, record `secret_sharing_remote_fetches_total`, share rendering and adoption with the local path
- [X] T073 [P] [US7] Add remote-peer flags to `create_secretimport.go` in `staging/src/k8s.io/kubectl/pkg/cmd/create/` and remote-source output in `describe.go`, with tests

**Checkpoint**: All stories functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T074 [P] Add a smoke e2e (pull, rotate) in `test/e2e/auth/secret_sharing.go` tagged `[Feature:CrossNamespaceSecretSharing]` and alpha
- [X] T075 [P] Add RBAC assertions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` tests that no standard role has `push` or `secretexports/data`
- [X] T076 Audit `pkg/controller/secretsharing/` and the data subresource for log calls that could print Secret data; add a test where needed
- [X] T077 Run `make update` then `make verify`; fix boilerplate, import-boss, gofmt, featuregate-linter, API-lint and generated-file findings without hand-editing generated files
- [X] T078 Run `specs/001-secret-sharing/quickstart.md` scenarios 1-8 and the automated checks listed there; record failures as follow-up tasks
- [X] T079 Document operator settings (excluded namespaces, peers file, remote sync period) in flag help in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` and in the admission config doc comments, noting that excluded and peer lists must match on both components (R4)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything → **User Stories (3-10)** → **Polish (11)**
- Inside Phase 2: T004 → T005 → T006/T007/T008 → T010 → T011 → T012 → T014 → T018 → T019; T015 → T016; T013, T017, T020, T021, T022, T023 are independent of each other (those needing generated code wait for T014).

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies (MVP)
- **US2 (P1)**: extends the local syncer from US1 (T029); schedule after US1
- **US3 (P1)**: reads statuses written by US1/US2; schedule after US1
- **US4 (P2)**: after US1 (reuses rendering, status and the admission shell)
- **US5 (P2)**: after US1; T052 is called by the push writer (T047), so land T052 before finishing T047 when run in parallel
- **US6 (P2)**: after US1; touches the local and push syncers
- **US8 (P2)**: after US1; shares `local.go` with US2, so sequence edits to that file
- **US7 (P3)**: after US1; the remote syncer reuses rendering and adoption from US1/US5

### Within Each Story

Tests first (they should fail), then admission/validation, then controller, then kubectl. Tasks touching the same file (`local.go`, `admission.go`, `controller.go`) are not marked [P].

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T006, T007, T008, T009 after T005; T013, T015, T017, T020, T021, T023
- Within each story: all test tasks, plus the kubectl task (different files)
- After US1: US4, US6, US8 and US7 can proceed in parallel if edits to shared files are rebased in order

### Parallel Example: User Story 1

```text
Task: "Admission tests in plugin/pkg/admission/secretsharing/admission_test.go"
Task: "Local sync tests in pkg/controller/secretsharing/local_test.go"
Task: "Integration test in test/integration/secretsharing/share_test.go"
Task: "Printers in pkg/printers/internalversion/printers.go"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2 (API, storage, shells, RBAC)
2. Phase 3 (US1); stop and validate with quickstart scenario 1
3. Demo: share and consume with named namespaces

### Incremental Delivery

1. Foundation, then US1 (MVP)
2. US2 and US3 complete the P1 set (rotation, observability)
3. US4, US5, US6, US8 (P2) in any order after US1
4. US7 (P3) last, as it needs operator setup
5. Polish: e2e, verify, quickstart run

## Notes

- Generated files only via `make update`; no `go mod tidy`
- Commit after each task or logical group; no `@mentions` or issue-closing keywords in commit messages
- Constrained fields from `data-model.md` are cited by `Entity.field`; the canonical definition stays in that file
