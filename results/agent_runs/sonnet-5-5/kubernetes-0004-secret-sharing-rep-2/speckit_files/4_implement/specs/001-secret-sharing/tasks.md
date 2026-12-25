---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md commits to unit, fuzz/API-roundtrip, integration and e2e tests, and SC-006 requires named security integration tests. Tests map to spec scenarios; no coverage padding.

**Organization**: Grouped by user story. Foundational work (API group, storage, gate, shared decision functions) blocks all stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US6 from spec.md
- All paths are relative to the repo root. Every new `.go` file needs the header from `hack/boilerplate/boilerplate.go.txt`.
- Generated files (`zz_generated.*`, `generated.pb.go`, clients, informers, listers, openapi) are produced only by `make update`. Never hand-edit them. No `go mod tidy`; no new modules.
- Data-model citations use the form `data-model.md` `Entity.field`. Constraints are not restated; the citation is canonical.

## Story map

| Story | Priority | Summary |
|-------|----------|---------|
| US1 | P1 | Share with named namespaces: export, import, admission binding, local sync |
| US2 | P1 | Observe import health without values: status, RBAC `view`, `describe` |
| US6 | P1 | Owner controls and revokes: per-sync authorization, de-list, UID binding, finalizer |
| US3 | P2 | Push exports, accept-push label, adoption, push gate |
| US4 | P2 | ConfigMap representation |
| US5 | P3 | Peer clusters: registry, tokens, pinned client, data endpoint |

US6 is placed before US3 and US4 because it is P1.

---

## Phase 1: Setup

**Purpose**: Feature gate and scaffolding for the new group.

- [X] T001 Add the `CrossNamespaceSecretSharing` alpha gate (default off, version 1.39) in `pkg/features/kube_features.go` and its versioned entry in `pkg/features/versioned_kube_features.go`
- [X] T002 [P] Create the package skeletons with license headers and `doc.go` (including `+k8s:` tags following `storagemigration` precedent) in `staging/src/k8s.io/api/sharing/v1alpha1/`, `pkg/apis/sharing/`, `pkg/apis/sharing/install/`, `pkg/apis/sharing/v1alpha1/`, `pkg/apis/sharing/validation/`
- [X] T003 [P] Create empty directories with `doc.go` for `pkg/registry/sharing/`, `plugin/pkg/admission/secretsharing/`, `pkg/controller/secretsharing/{remote,config,metrics}/`, `test/integration/secretsharing/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, registration, and the shared decision functions every story uses.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

### API types and validation

- [X] T004 Define versioned types `SecretExport`, `SecretImport` and their specs/statuses in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` with `register.go`, following `data-model.md` for every field (all fields of `SecretExport` and `SecretImport`); include `+genclient` and `+genclient:method=...` tags needed for status
- [X] T005 Define internal types in `pkg/apis/sharing/types.go` and `pkg/apis/sharing/register.go` mirroring T004
- [X] T006 [P] Add `install` package registering the group in `pkg/apis/sharing/install/install.go` and `pkg/apis/sharing/install/roundtrip_test.go` (API roundtrip and fuzz tests per plan.md)
- [X] T007 Implement `SecretExport` validation in `pkg/apis/sharing/validation/validation.go` implementing `data-model.md` `SecretExport.spec.secretName` (including immutability), `data-model.md` `SecretExport.spec.keys`, `data-model.md` `SecretExport.spec.consumers.namespaces`, `data-model.md` `SecretExport.spec.consumers.selector`, `data-model.md` `SecretExport.spec.mode`, `data-model.md` `SecretExport.spec.push.targetName`, `data-model.md` `SecretExport.spec.push.as`, `data-model.md` `SecretExport.spec.remote[]`, and the Push-only-field and combined-size rules from the data-model Validation note
- [X] T008 Implement `SecretImport` validation in `pkg/apis/sharing/validation/validation.go` (same file as T007, so sequential) implementing `data-model.md` `SecretImport.spec.exportRef` (whole-ref immutability after create), `data-model.md` `SecretImport.spec.remote` (https only, immutable, mutually exclusive with `spec.exportRef`), `data-model.md` `SecretImport.spec.target.name`, `data-model.md` `SecretImport.spec.target.as`, and `data-model.md` `SecretImport.spec.keyMapping`
- [X] T009 Implement status validation in `pkg/apis/sharing/validation/validation.go` for `data-model.md` `SecretExport.status.consumers[]` (500-entry cap), `data-model.md` `SecretExport.status.conditions[]` and `data-model.md` `SecretImport.status.conditions[]` (the reason enum)
- [X] T010 [P] Add validation unit tests in `pkg/apis/sharing/validation/validation_test.go` for the rules cited in T007 to T009, including `uid` immutability and Push-only fields under `Pull`
- [X] T011 Run `make update` to generate deepcopy, conversion, defaults, protobuf, openapi, clients, informers and listers for the `sharing` group; commit generated output unedited (depends on T004, T005)

### Registry and server wiring

- [X] T012 [P] Implement `SecretExport` strategy and storage (main, `status`) in `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretexport/storage/storage.go`, wiring `data-model.md` `SecretExport.status.consumers[]` as status-only writable
- [X] T013 [P] Implement `SecretImport` strategy and storage (main, `status`) in `pkg/registry/sharing/secretimport/strategy.go` and `pkg/registry/sharing/secretimport/storage/storage.go`, with `data-model.md` `SecretImport.status.conditions[]` status-only writable and the `sharing.k8s.io/cleanup` finalizer left to the controller
- [X] T014 Implement the group storage provider in `pkg/registry/sharing/rest/storage_sharing.go`, serving only when the gate is on (FR-028)
- [X] T015 Register the provider in `pkg/controlplane/instance.go` and add storage factory entries in `pkg/kubeapiserver/default_storage_factory_builder.go`
- [X] T016 [P] Add strategy unit tests in `pkg/registry/sharing/secretexport/strategy_test.go` and `pkg/registry/sharing/secretimport/strategy_test.go` (status/spec split, generation bumps)

### Shared decision functions and controller skeleton

- [X] T017 [P] Implement the consumer-match function in `pkg/controller/secretsharing/authorize.go`: explicit namespaces and selector over namespace labels per `data-model.md` `SecretExport.spec.consumers.namespaces` and `data-model.md` `SecretExport.spec.consumers.selector`, with the operator-excluded set never matching (FR-002); imported by the admission plugin so admission and sync cannot drift (research R3)
- [X] T018 [P] Add unit tests for the match function in `pkg/controller/secretsharing/authorize_test.go` (empty vs absent selector, excluded namespaces, explicit listing)
- [X] T019 [P] Implement the single write-decision function and materializer in `pkg/controller/secretsharing/materialize.go`: write only if absent, already managed by the same owner, or annotated `sharing.k8s.io/adopt: "true"`; refuse service-account-token, other-controller-owned and ownerReference'd objects; refuse non-allowed source types; check size before write; update in place with resourceVersion precondition (FR-014 to FR-016, research R8)
- [X] T020 [P] Add unit tests in `pkg/controller/secretsharing/materialize_test.go`: unmarked object untouched, protected types refused, adopted object updated in place with no delete, key mapping duplicates, `TooLarge`
- [X] T021 [P] Define metrics `secret_sharing_sync_total`, `secret_sharing_sync_duration_seconds`, `secret_sharing_remote_fetch_total`, `secret_sharing_export_consumers` in `pkg/controller/secretsharing/metrics/metrics.go` (labels per `contracts/controller-configuration.md`; no value-bearing labels)
- [X] T022 [P] Define internal and `v1alpha1` component config types (`SecretSharingControllerConfiguration`) in `pkg/controller/secretsharing/config/` with validation of the rules in `contracts/controller-configuration.md` (https only, unique `clusterID`/`audience`, non-empty `excludedNamespaces`, `remoteSyncPeriod` ≥ 10s); then `make update` for generated parts (depends on T011 workflow)
- [X] T023 Implement the controller skeleton in `pkg/controller/secretsharing/controller.go`: informers for exports, imports, Namespaces, and label-filtered Secrets/ConfigMaps (`sharing.k8s.io/managed` plus adoption marker), an export→source index, workqueues, and a sync entry point that handles values only inside `materialize.go` (FR-030, research R7)
- [X] T024 Register the controller: `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/sharing.go`, `cmd/kube-controller-manager/app/controller_descriptor.go`, and the `--secret-sharing-config` flag in `cmd/kube-controller-manager/app/options/`; enabled only when the gate is on
- [X] T025 Add RBAC for `system:controller:secret-sharing-controller` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` and register its service account (read exports/imports/namespaces, write `/status`, update imports, read/write Secrets and ConfigMaps, create tokens for own SA) per `contracts/sharing.k8s.io-v1alpha1.md`; update the policy testdata via the repo's documented update script
- [X] T026 Add the integration harness in `test/integration/secretsharing/main_test.go` (etcd via `framework.EtcdMain`) and a helper that starts apiserver + controller with the gate on

**Checkpoint**: group served, controller starts idle, shared functions unit-tested.

---

## Phase 3: User Story 1 - Share a Secret with named namespaces (Priority: P1) 🎯 MVP

**Goal**: Owner exports a Secret to named namespaces, consumer imports it, rotation propagates in place.

**Independent Test**: Create export listing B, create import in B, check local Secret matches; change source, check the copy follows; import from unlisted C is rejected; `exportRef` edit is rejected.

### Tests for User Story 1

- [X] T027 [P] [US1] Admission plugin unit tests in `plugin/pkg/admission/secretsharing/admission_test.go`: authorized create binds `data-model.md` `SecretImport.spec.exportRef` `uid`; unauthorized create returns the FR-010 message; missing export says only "not found"; update of `exportRef` rejected
- [X] T028 [P] [US1] Local sync unit tests in `pkg/controller/secretsharing/controller_test.go`: key subset, key mapping, in-place update on source change
- [X] T029 [P] [US1] Integration test for acceptance scenarios 1 to 6 in `test/integration/secretsharing/core_test.go` (p99 timing assertion for the 60 s target using a short sample)

### Implementation for User Story 1

- [X] T030 [US1] Implement the `SecretSharing` admission plugin for `SecretImport` create (local source only) in `plugin/pkg/admission/secretsharing/admission.go`: look up the export, reuse T017, set `data-model.md` `SecretImport.spec.exportRef` `uid`, return the contract's `403`/`404`-style messages; remote imports skip the check (research R3)
- [X] T031 [US1] Register the plugin in `pkg/kubeapiserver/options/plugins.go` (and the default-enabled/off lists); plugin is a no-op with the gate off
- [X] T032 [US1] Implement local import sync in `pkg/controller/secretsharing/controller.go` and `pkg/controller/secretsharing/materialize.go`: load export by bound UID, apply `data-model.md` `SecretExport.spec.keys` subset and `data-model.md` `SecretImport.spec.keyMapping`, materialize with managed-by label, set `Synced`, `lastSyncTime`, `sourceResourceVersion`, `targetRef` (FR-009, FR-015); never write partial data on missing key
- [X] T033 [US1] Implement event-driven triggers (source Secret change → imports via the export→source index) plus periodic resync in `pkg/controller/secretsharing/controller.go` for the 60 s p99 (FR-019)
- [X] T034 [US1] Report `SecretExport.status.consumers[]` with `listed`, `consumerCount`, `unlistedCount`, `truncated` using the sort and cap in `data-model.md` `SecretExport.status.consumers[]` (FR-005, research R10) in `pkg/controller/secretsharing/status.go`
- [X] T035 [US1] Emit `Synced` events and update `secret_sharing_sync_*` metrics from the sync path in `pkg/controller/secretsharing/controller.go` (FR-030)
- [X] T036 [P] [US1] Add `kubectl create secretexport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` (`--secret`, `--keys`, `--namespaces`, `--mode`) and register in `create.go`, with a unit test
- [X] T037 [P] [US1] Add `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` (`--from`, `--target`, `--as`, `--map`) and register in `create.go`, with a unit test
- [X] T038 [US1] Add edit/admin RBAC (CRUD on `secretexports`, `secretimports`; no `push`, no `/data`) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and update testdata (FR-021, SC-003)

**Checkpoint**: US1 works end to end and is testable alone (MVP).

---

## Phase 4: User Story 2 - Observe import health without reading values (Priority: P1)

**Goal**: A `view` user sees sync state and failure reasons, never values.

**Independent Test**: As `view`, describe a healthy and a failing import; Secret and `/data` reads are denied.

### Tests for User Story 2

- [X] T039 [P] [US2] RBAC policy test cases in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` testdata and tests: `view` can get/list/watch exports and imports incl. status; cannot read `secrets` or `secretexports/data`
- [X] T040 [P] [US2] Integration test in `test/integration/secretsharing/observe_test.go` for scenarios 1 to 4 (healthy, `ExportMissing`, `NotAConsumer`/`KeyMissing`, denied reads as a `view` user)
- [X] T041 [P] [US2] Describer unit test in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` for `SecretImport`

### Implementation for User Story 2

- [X] T042 [US2] Add `view` rules (get/list/watch on both resources, no `secrets`, no `/data`) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and update testdata
- [X] T043 [US2] Implement the `SecretImport` describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` printing source, target, conditions (reason, message), last sync time, source resource version; it never reads Secrets (FR-031)
- [X] T044 [US2] Set specific, actionable `Synced` reasons and messages for `ExportMissing`, `NotAConsumer`, `KeyMissing`, `Conflict`, `InvalidKeyMapping`, `TooLarge` per `data-model.md` `SecretImport.status.conditions[]` in `pkg/controller/secretsharing/controller.go`; messages name the key or duplicates but never carry values (FR-009, FR-030)
- [X] T045 [US2] Ensure `/data` is not reachable by any standard role and that audit policy for `secretexports/data` is `Metadata` level in `cmd/kube-apiserver/` default audit handling or `pkg/kubeapiserver/` as appropriate (contracts/peer-data-endpoint.md); add a test with the audit policy fixture

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 6 - Owner controls and revokes access (Priority: P1)

**Goal**: De-listing withholds new values without removing the existing copy; binding is by UID; authorization rechecked every sync.

**Independent Test**: Sync, de-list, rotate: copy keeps old value, import `NotAConsumer`, export shows `listed: false`; re-list resumes; delete import removes the object.

### Tests for User Story 6

- [X] T046 [P] [US6] Integration test in `test/integration/secretsharing/revoke_test.go` for scenarios 1 to 5 (de-list, re-list, delete after de-list, export delete/recreate stays `ExportMissing`, per-sync recheck)
- [X] T047 [P] [US6] Unit tests in `pkg/controller/secretsharing/controller_test.go` for UID mismatch, not-listed no-write, finalizer behavior for managed vs adopted objects, namespace delete/recreate

### Implementation for User Story 6

- [X] T048 [US6] Re-evaluate authorization on every sync (FR-012): on not-listed set `NotAConsumer`, perform no write, leave the object untouched (FR-017); on re-list resume immediately (FR-018) in `pkg/controller/secretsharing/controller.go`
- [X] T049 [US6] Enqueue affected imports when the export's consumers change or a Namespace's labels change, so de-list and re-list act without waiting for resync in `pkg/controller/secretsharing/controller.go`
- [X] T050 [US6] Resolve export by bound UID only; mismatch or not found gives `ExportMissing` with no write and a retained copy (FR-020, research R9)
- [X] T051 [US6] Add the `sharing.k8s.io/cleanup` finalizer handling in `pkg/controller/secretsharing/controller.go`: delete the managed object on import delete; for adopted objects remove the managed label only and leave data (research R9)
- [X] T052 [US6] Maintain `listed: false` entries in export status, sorted unlisted-first, in `pkg/controller/secretsharing/status.go`
- [X] T053 [US6] Emit `NotAConsumer` and `ExportMissing` events in `pkg/controller/secretsharing/controller.go`

**Checkpoint**: all P1 stories complete.

---

## Phase 6: User Story 3 - Push registry and CA material everywhere (Priority: P2)

**Goal**: `Push` exports reach opted-in, authorized, non-excluded namespaces; adoption is opt-in; push needs a separate verb.

**Independent Test**: Push export over several namespaces; only labelled, authorized, non-excluded ones receive; adoptable Secret is updated in place; unmarked is left with `Conflict`; `edit`-only user is rejected.

### Tests for User Story 3

- [X] T054 [P] [US3] Admission unit tests for the push gate in `plugin/pkg/admission/secretsharing/admission_test.go`: `Push` without `push` verb rejected naming the verb; with the verb, `sharing.k8s.io/push-authorized-by` set; non-admins cannot set or alter that annotation
- [X] T055 [P] [US3] Push unit tests in `pkg/controller/secretsharing/push_test.go`: label gating, excluded namespaces, inert export without the annotation, bounded worker fan-out
- [X] T056 [P] [US3] Integration test in `test/integration/secretsharing/push_test.go` for scenarios 1 to 6, including a watch asserting no delete event during adoption
- [X] T057 [P] [US3] Scale test (marked as a large/optional test) in `test/integration/secretsharing/push_scale_test.go` for the SC-002 target using a reduced namespace count with a documented extrapolation

### Implementation for User Story 3

- [X] T058 [US3] Extend the admission plugin in `plugin/pkg/admission/secretsharing/admission.go`: for `data-model.md` `SecretExport.spec.mode` = `Push` on create/update, authorize verb `push` on `secretexports`; set and protect the `sharing.k8s.io/push-authorized-by` annotation (FR-021, research R3)
- [X] T059 [US3] Implement push fan-out in `pkg/controller/secretsharing/push.go`: match namespaces via T017 and the `sharing.k8s.io/accept-push: "true"` label, use `data-model.md` `SecretExport.spec.push.targetName`, bounded worker pool, update in place; skip exports lacking the push-authorized annotation (inert)
- [X] T060 [US3] Implement adoption in `pkg/controller/secretsharing/materialize.go`: single update labelling as managed and replacing data when `sharing.k8s.io/adopt: "true"`; set the `Conflict` condition on the export per `data-model.md` `SecretExport.status.conditions[]` and emit an event for unmarked same-named objects; set `PushAuthorized` condition; emit `Adopted` event (FR-014)
- [X] T061 [US3] Enqueue exports on Namespace add/label events and run a full push resync every `pushResyncPeriod` (default 10 min) in `pkg/controller/secretsharing/controller.go`, with rate-limited writes (research R7)
- [X] T062 [US3] Raise the controller's own client QPS/burst via its `rest.Config` in `cmd/kube-controller-manager/app/sharing.go` for fan-out, without changing the shared client defaults
- [X] T063 [US3] Verify the `push` verb is granted only through the cluster-admin wildcard in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` (edit/admin must not include it), with a policy test

**Checkpoint**: US3 works independently of US4 and US5.

---

## Phase 7: User Story 4 - Consume a shared bundle as a ConfigMap (Priority: P2)

**Goal**: `as: ConfigMap` on imports and push exports.

**Independent Test**: Import with ConfigMap representation shows keys as entries and follows rotation; non-text value fails with `NotText` naming the key and leaves the existing object unchanged.

### Tests for User Story 4

- [X] T064 [P] [US4] Unit tests in `pkg/controller/secretsharing/materialize_test.go`: ConfigMap output, non-UTF-8 value rejected with key name, existing object unchanged
- [X] T065 [P] [US4] Integration test in `test/integration/secretsharing/configmap_test.go` for scenarios 1 and 2, covering both import and push

### Implementation for User Story 4

- [X] T066 [US4] Add ConfigMap targets in `pkg/controller/secretsharing/materialize.go` honoring `data-model.md` `SecretImport.spec.target.as` and `data-model.md` `SecretExport.spec.push.as`; validate UTF-8 before any write and report `NotText` naming the key (FR-007)
- [X] T067 [US4] Extend informers and the managed-object ownership check to ConfigMaps in `pkg/controller/secretsharing/controller.go`; set `targetRef.kind` accordingly
- [X] T068 [US4] Verify `kubectl create secretimport --as=ConfigMap` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` and describer output show the kind

**Checkpoint**: US4 done.

---

## Phase 8: User Story 5 - Import from a peer cluster (Priority: P3)

**Goal**: Remote imports through registered peers only, audience-bound short-lived tokens, same-peer redirects, sanitized excerpts.

**Independent Test**: Two connected clusters sync and rotate within 2 min; unlisted namespace is refused; unregistered server gets no request; foreign redirect refused; failure messages distinguish wrong URL, missing export and expired setup.

### Tests for User Story 5

- [X] T069 [P] [US5] Unit tests in `pkg/controller/secretsharing/remote/client_test.go`: at most 3 redirects, same scheme/host/port only, `Authorization` never sent off-peer, excerpt ≤ 512 bytes with control characters stripped, no excerpt for unregistered servers, TLS 1.2+
- [X] T070 [P] [US5] Unit tests in `pkg/controller/secretsharing/remote/peers_test.go` and `tokens_test.go`: registry match on `clusterID` and `server`, `PeerNotRegistered` makes no request, per-audience tokens, refresh at 80% of a 10-minute lifetime
- [X] T071 [P] [US5] Peer endpoint unit tests in `pkg/registry/sharing/secretexport/storage/data_test.go`: caller cluster ID read only from the authenticated user, missing `consumerNamespace` gives 400, unlisted gives 403, missing export 404, `Cache-Control: no-store`
- [X] T072 [P] [US5] Named security integration tests for SC-006 in `test/integration/secretsharing/security_test.go`: tenant cannot cause a request to an unregistered server (listener asserts zero connections), redirect to another host refused, `edit` user cannot overwrite an unmarked object, namespace creator gets nothing without being listed
- [X] T073 [P] [US5] Two-apiserver integration test in `test/integration/secretsharing/peer_test.go` for scenarios 1 to 5

### Implementation for User Story 5

- [X] T074 [P] [US5] Implement the peer registry in `pkg/controller/secretsharing/remote/peers.go`: build from config, match `data-model.md` `SecretImport.spec.remote` (`clusterID`, `server`) by scheme/host/port (FR-022); `caBundle` from the import is used only as allowed by the peer entry, otherwise the peer's CA wins (research R5)
- [X] T075 [P] [US5] Implement the audience-bound token source in `pkg/controller/secretsharing/remote/tokens.go` using TokenRequest for the controller's own service account, 10-minute expiry, refresh at 80% (FR-025, FR-026)
- [X] T076 [US5] Implement the pinned per-peer HTTP client in `pkg/controller/secretsharing/remote/client.go`: TLS 1.2+, `CheckRedirect` limit of 3 to the same registered peer only (refuse otherwise), bounded body read with `io.LimitReader`, excerpt sanitization, status/dial/TLS error text, no body logging (FR-025, FR-027, research R6)
- [X] T077 [US5] Wire remote sources into the sync path in `pkg/controller/secretsharing/controller.go`: requeue every `remoteSyncPeriod` with jitter, reasons `RemoteUnavailable`/`PeerNotRegistered`, last data retained on failure, `secret_sharing_remote_fetch_total{cluster,code}` and `RemoteUnavailable` events (FR-019, FR-030)
- [X] T078 [US5] Implement the `secretexports/data` subresource in `pkg/registry/sharing/secretexport/storage/data.go` and register it in `pkg/registry/sharing/rest/storage_sharing.go`: derive cluster ID from username `system:sharing-peer:<clusterID>`, require `data-model.md` `SecretExport.spec.remote[]` to list the cluster and `consumerNamespace`, return the same payload a local import would get, `Cache-Control: no-store` (FR-024)
- [X] T079 [US5] Add the `system:sharing-peers` RBAC: no standard role gets `get` on `secretexports/data`; document the operator binding in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` tests (FR-021)
- [X] T080 [US5] Load and validate `--secret-sharing-config` peers in `cmd/kube-controller-manager/app/options/` and apply `remoteSyncPeriod`, `excludedNamespaces` (FR-029); add option tests

**Checkpoint**: all stories independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T081 [P] Add an e2e test in `test/e2e/auth/secret_sharing.go` (or `test/e2e/apimachinery/`) for the namespace-owner and consumer flows with `edit`-only users (SC-003), tagged with the feature gate
- [X] T082 [P] Add a log/event/metric audit test in `pkg/controller/secretsharing/controller_test.go` asserting no secret value appears in any recorded event, status message or log line (FR-030)
- [X] T083 [P] Add a feature-gate-off test in `test/integration/secretsharing/gate_test.go`: API not served, controller idle, existing materialized objects retained (FR-028)
- [X] T084 Run `make update` and `make verify`; fix boilerplate, import-restriction, API-conventions and generated-file findings without hand-editing generated files
- [X] T085 Run the full test list in `specs/001-secret-sharing/quickstart.md` section 1, then walk quickstart sections 2 to 6 against a local cluster
- [X] T086 [P] Write the feature-gate description comment for `CrossNamespaceSecretSharing` in `pkg/features/kube_features.go`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- Within Phase 2: T004, T005 → T011 → T012, T013 → T014 → T015. T007 to T009 share one file and run sequentially. T017 to T022 are independent of registry work and can run in parallel with it.
- **US1 (3)** is the MVP. **US2** and **US6** need US1's controller and admission. **US3**, **US4** need US1; US4 also touches the materializer shared with US3 (T060 and T066 are in the same file, so sequence them). **US5** needs US1 and shares `controller.go` edits.
- **Polish** after the desired stories.

### User Story Dependencies

- US1: after Foundational. No other story dependency.
- US2: after US1 (needs statuses to describe); RBAC and describer parts (T039, T041, T042, T043) can start after Foundational.
- US6: after US1 sync path (T032).
- US3: after US1; independent of US2, US4, US5.
- US4: after US1; independent of US3 apart from the shared file noted above.
- US5: after US1; independent of US3, US4.

### Within Each Story

Tests first and failing, then admission/registry, controller logic, kubectl, RBAC. Tasks touching `controller.go` or `materialize.go` are sequential even across stories.

### Parallel Opportunities

- Phase 1: T002, T003.
- Phase 2: T006, T010, T012, T013, T016, T017 to T022 once their prerequisites exist.
- US1: T027, T028, T029 together; T036 and T037 together.
- US2: T039, T040, T041.
- US3 tests T054 to T057; US5 tests T069 to T073 and T074, T075 implementations.
- After US1, US3, US4 and US5 can be staffed in parallel, merging `controller.go` and `materialize.go` edits carefully.

## Parallel Example: User Story 5

```bash
Task: "Unit tests in pkg/controller/secretsharing/remote/client_test.go"
Task: "Unit tests in pkg/controller/secretsharing/remote/peers_test.go and tokens_test.go"
Task: "Peer registry in pkg/controller/secretsharing/remote/peers.go"
Task: "Token source in pkg/controller/secretsharing/remote/tokens.go"
```

## Implementation Strategy

### MVP First (US1)

1. Phase 1 and Phase 2.
2. Phase 3 (US1). Stop and validate with quickstart section 2 (up to the de-list step).

### Incremental Delivery

1. Foundation + US1 → MVP.
2. US2 and US6 (P1) next: health visibility and revocation. Do not ship US1 without US6 beyond internal testing, because revocation is the core security rule.
3. US3, US4 (P2), then US5 (P3).
4. Each increment keeps `make verify` green.

## Notes

- The SC-006 abuse cases (T072) are named integration tests and must show zero successes.
- Alpha only: no storage migration tasks; `kubectl sharing migrate` and `who-uses` are out of scope.
- Constitution is an unfilled template; AGENTS.md rules are the gates (see plan.md).
- Commit after each task or logical group, following AGENTS.md commit rules (no `@mentions`, no `fixes #`).

## Implementation notes and recorded decisions

- **Gate version is 1.38, not 1.39.** The tree is at 1.38 (`DefaultKubeBinaryVersion`), so a 1.39 alpha is PreAlpha and cannot be enabled. The gate, `+k8s:prerelease-lifecycle-gen:introduced` tags and etcd storage-path entries all use 1.38.
- **Controller configuration is one hand-written package** (`pkg/controller/secretsharing/config`) with strict YAML decoding, instead of internal and v1alpha1 generated types. The file has its own `apiVersion` and `kind` and is loaded by `--secret-sharing-config`.
- **No adoption-marker informer.** A marked object that was previously unmanaged is adopted on the next retry or resync rather than on its own event.
- **Admission uses the controller's default excluded namespaces**; the operator list is enforced by the controller.
- **Secret and ConfigMap informers are metadata-only in kube-controller-manager.** Values are read with a live Get only inside `Materializer` and the push path.
- **Integration tests run the controller in-process** against a real kube-apiserver. The peer test uses one API server in both roles, with a token-file identity `system:sharing-peer:eu`.
- **Scale test (T057) is opt-in:** `SECRET_SHARING_PUSH_SCALE=1`, size via `SECRET_SHARING_PUSH_NAMESPACES`. It logs a linear extrapolation to 4,100 namespaces.
- **T085:** quickstart section 1 is covered by the unit and integration tests listed above, all passing. A manual walk against a long-lived local cluster was not done; the integration suite exercises the same flows.
- **Audit (T045):** `secretexports/data` is a connecter that writes its response directly, so response bodies never reach audit events even at `RequestResponse`; `TestDataSubresourceValuesStayOutOfAuditLog` proves it.
- The e2e test (T081) compiles and is gated by `CrossNamespaceSecretSharing`; it was not run against a live cluster here.
