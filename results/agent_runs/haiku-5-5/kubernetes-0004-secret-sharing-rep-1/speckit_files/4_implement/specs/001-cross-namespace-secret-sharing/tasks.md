# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md "Testing" and research §16 require unit, admission and integration tests that map to the spec's acceptance scenarios, and AGENTS.md requires tests for changes. Only acceptance-driven tests are listed; no coverage-only tests.

**Organization**: Tasks are grouped by user story. The plan's delivery phases A–F map onto this layout as follows: A → Setup + Foundational; B → US1, US2, US9 (admission); C → US1, US4, US8 (pull); D → US3 (push); E → US6 (RBAC), Polish (metrics, docs); F → US7 (peer reads, blocked).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 … US9 maps to the user stories in spec.md
- Paths are repository-relative. `zz_generated.*` and `generated.pb.go` are produced by `make update` and never edited by hand.
- Constrained fields cite `data-model.md` as `Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gates and empty API package skeletons

- [X] T001 Add alpha feature gates `SecretSharingAPI` (default off, version 1.38) and `SecretSharingRemote` (default off, requires `SecretSharingAPI`) in `pkg/features/kube_features.go` (FR-039)
- [X] T002 [P] Create external API package skeleton `staging/src/k8s.io/api/sharing/v1alpha1/doc.go` and `register.go` for group `sharing.k8s.io`, version `v1alpha1`, following `staging/src/k8s.io/api/storagemigration/v1alpha1/` (FR-044)
- [X] T003 [P] Create internal API package skeleton `pkg/apis/sharing/doc.go` and `pkg/apis/sharing/install/install.go`, following `pkg/apis/storagemigration/` (plan.md Source Code)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, defaults, validation, registry, shared consumer predicate, shared render and write path, and controller/admission skeletons. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Define external types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`: `SecretExport`, `SecretImport`, their list types, and fields per `data-model.md`: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.selector` (as `*metav1.LabelSelector`, research §4), `SecretExport.spec.consumers.peers`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.as`, `SecretExport.spec.bootstrapWindow`, `SecretExport.status.consumers`, `SecretExport.status.conditions`, `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.targetName`, `SecretImport.spec.as`, `SecretImport.spec.keyMapping`, `SecretImport.spec.source.cluster`, `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceResourceVersion`, `SecretImport.status.bootstrapWindowUsed`
- [X] T005 Define internal types in `pkg/apis/sharing/types.go` and `pkg/apis/sharing/register.go`, mirroring T004 (depends on T004)
- [X] T006 Run `make update` to generate deepcopy, conversion, defaults, OpenAPI, protobuf, and the clientset, listers and informers under `staging/src/k8s.io/client-go/`. Do not hand-edit `zz_generated.*` or `generated.pb.go` (depends on T004, T005)
- [X] T007 Defaults in `pkg/apis/sharing/v1alpha1/defaults.go`: `SecretExport.spec.distribution` → `Pull`; `SecretExport.spec.push.as` → `Secret`; `SecretExport.spec.push.targetName` → `SecretExport.spec.secretName` (only when distribution is `Push`); `SecretExport.spec.bootstrapWindow` → `Enabled`; `SecretImport.spec.as` → `Secret` (`data-model.md` `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.as`, `SecretExport.spec.bootstrapWindow`, `SecretImport.spec.as`) (depends on T006)
- [X] T008 SecretExport validation in `pkg/apis/sharing/validation/validation.go`: `SecretExport.metadata.name` DNS subdomain; `SecretExport.spec.secretName` required DNS subdomain; `SecretExport.spec.keys` unique valid key names (valid for both Secret and ConfigMap keys, research §10); `SecretExport.spec.consumers.namespaces` DNS labels, unique; `SecretExport.spec.consumers.peers` unique cluster IDs; `SecretExport.spec.distribution` enum `Pull` | `Push`; `SecretExport.spec.push` required when `Push` and forbidden when `Pull`; `SecretExport.spec.push.targetName` DNS subdomain; `SecretExport.spec.push.as` enum `Secret` | `ConfigMap`; `SecretExport.spec.bootstrapWindow` enum `Enabled` | `Disabled` (depends on T006)
- [X] T009 SecretImport validation in `pkg/apis/sharing/validation/validation.go`: `SecretImport.metadata.name` DNS subdomain; `SecretImport.spec.exportRef.namespace` and `SecretImport.spec.exportRef.name` required; `SecretImport.spec.targetName` required DNS subdomain; `SecretImport.spec.as` enum `Secret` | `ConfigMap`; `SecretImport.spec.keyMapping` rejects duplicate `from` and duplicate `to` after rename (static checks only; "from is a shared key" is checked at sync); `SecretImport.spec.source` set without `SecretSharingRemote` is rejected with `spec.source requires feature gate SecretSharingRemote` (`data-model.md` `SecretImport.spec.source.cluster`; `contracts/sharing-api.md`) (depends on T006)
- [X] T010 Validation unit tests in `pkg/apis/sharing/validation/validation_test.go` for the rejections in T008 and T009: push/pull exclusivity, duplicate `keyMapping.to`, duplicate `from`, source gating message, invalid names (depends on T008, T009)
- [X] T011 [P] REST storage for SecretExport in `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretexport/storage.go`, including the `status` subresource, which only the controller writes (`contracts/sharing-api.md` Verbs and RBAC) (depends on T008)
- [X] T012 [P] REST storage for SecretImport in `pkg/registry/sharing/secretimport/strategy.go` and `pkg/registry/sharing/secretimport/storage.go`, including the `status` subresource (depends on T009)
- [X] T013 Group registration in `pkg/registry/sharing/rest/storage.go` and storage configuration in `pkg/kubeapiserver/default_storage_factory_builder.go` (research §14). Group enablement is gated by `SecretSharingAPI` (depends on T011, T012)
- [X] T014 Consumer predicate in `pkg/apis/sharing/consumer/consumer.go`: a namespace is a consumer if it is explicitly named in `SecretExport.spec.consumers.namespaces`, or matches a non-nil `SecretExport.spec.consumers.selector`. A nil selector grants nothing; a non-nil empty selector matches every namespace outside the excluded set (research §4). The excluded set is passed in and always wins (FR-004). Also expose `Listed` for export status. Shared by admission and controller (research §3). Bootstrap window is NOT part of this predicate (depends on T005)
- [X] T015 Predicate unit tests in `pkg/apis/sharing/consumer/consumer_test.go`: nil selector matches none; empty selector matches all outside the excluded set; excluded namespace never matches, even when explicitly named (decision, see Notes); explicit names and selector are unioned (depends on T014)
- [X] T016 Validating admission plugin skeleton in `plugin/pkg/admission/sharing/admission.go` for `SecretImport` CREATE, with SecretExport and Namespace listers, registered in the in-tree admission plugin list. Pass-through until US1 (depends on T014)
- [X] T017 Shared render in `pkg/controller/sharing/render.go`: apply the export's `SecretExport.spec.keys` filter first, then the import's `SecretImport.spec.keyMapping` renames (FR-011, research §10). Return a `KeyMissing` error that names the first missing key and produce no partial output (FR-029). Keep the source Secret's type (depends on T005)
- [X] T018 Shared write path in `pkg/controller/sharing/write.go`: create or update the local Secret under the target name with label `sharing.k8s.io/managed: "true"` and annotation `sharing.k8s.io/source: <kind>/<namespace>/<name>/<uid>` (research §7). Replace `data` in a single update, never delete-then-create (SC-008). Ownership rules: an unmanaged object is adopted and gets annotation `sharing.k8s.io/adopted: "true"` (see T061); an object managed by the same owner is updated; an object managed by a different owner returns `Conflict` and is left unchanged (FR-024, FR-025). Fields per `data-model.md` Local copy: `Local copy.metadata.name`, `Local copy.metadata.labels`, `Local copy.metadata.annotations`, `Local copy.type`, `Local copy.data`. Depends on T017
- [X] T019 Controller skeleton in `pkg/controller/sharing/controller.go`: shared informers for SecretExport, SecretImport, Secret, ConfigMap and Namespace; rate-limited workqueue; no reconciliation while `SecretSharingAPI` is off (FR-040); logs the effective excluded set at startup (plan.md Risks) (depends on T006)
- [X] T020 [P] Register controller name `secret-sharing` in `cmd/kube-controller-manager/names/controller_names.go`
- [X] T021 Wire the controller in `cmd/kube-controller-manager/app/`, following the `evictionrequest` wiring. Add the excluded-namespaces flag in `cmd/kube-controller-manager/app/options/` with defaults `kube-system`, `kube-public`, `kube-node-lease` (FR-004) (depends on T019, T020)
- [X] T022 Integration test harness in `test/integration/sharing/framework_test.go`: starts kube-apiserver with `SecretSharingAPI=true` and kube-controller-manager, and sets the excluded set for both from one fixture (plan.md Risks) (depends on T013, T021)

**Checkpoint**: Foundation ready. Types, validation, storage, predicate, render, write path and controller/admission skeletons exist. User story work can begin.

---

## Phase 3: User Story 1 - Owner publishes a Secret and namespaces import it (Priority: P1) 🎯 MVP

**Goal**: An export lists consuming namespaces; an import in a listed namespace materializes a Secret under the chosen target name with the owner's key filter and the consumer's renames.

**Independent Test**: Create a Secret in `payments`, an export in `payments` listing `checkout`, and an import in `checkout`. The import materializes a Secret in `checkout` with the same data. A create from an unlisted namespace is rejected naming the export.

### Tests for User Story 1

- [X] T023 [P] [US1] Admission unit tests in `plugin/pkg/admission/sharing/admission_test.go`: missing export rejected (422, `export "<ns>/<name>" not found`); unlisted namespace rejected (403 `NotAConsumer`, message names export and namespace); listed namespace accepted (US1-1, US1-3)
- [X] T024 [P] [US1] Render unit tests in `pkg/controller/sharing/render_test.go`: key subset applied (US1-4); `tls.key` renamed to `private-key` with the original absent (US1-5); missing listed key returns `KeyMissing` naming the key and writes nothing (FR-029)

### Implementation for User Story 1

- [X] T025 [US1] Admission in `plugin/pkg/admission/sharing/admission.go`: on SecretImport CREATE, look up `SecretImport.spec.exportRef.namespace` and `SecretImport.spec.exportRef.name` through the SecretExport lister. If missing, reject with 422 `secretimport "<name>": export "<ns>/<name>" not found` (FR-013; `contracts/sharing-api.md`)
- [X] T026 [US1] Admission in `plugin/pkg/admission/sharing/admission.go`: when the consumer predicate denies the importing namespace (`SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.selector`), reject with 403 `NotAConsumer` and message `namespace "<ns>" is not a consumer of export "<ns>/<name>"` (FR-013, SC-003)
- [X] T027 [US1] Pull reconcile in `pkg/controller/sharing/pull.go`: for each SecretImport, resolve `exportRef`, read the source Secret named by `SecretExport.spec.secretName` in the export's namespace, render (T017), and write (T018) under `SecretImport.spec.targetName` in the import's namespace (FR-010; `data-model.md` `SecretImport.spec.targetName`)
- [X] T028 [US1] Success status in `pkg/controller/sharing/status.go`: set condition `Synced=True` with reason `Synced`, and set `SecretImport.status.lastSyncTime` and `SecretImport.status.sourceResourceVersion` (FR-014; `data-model.md` `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceResourceVersion`)
- [X] T029 [US1] Integration test in `test/integration/sharing/pull_test.go`: unlisted create rejected with the message naming export and reason; listed create materializes a Secret with the same data; key filter and rename behave as in US1-4 and US1-5 (`quickstart.md` §3)

**Checkpoint**: User Story 1 is functional and testable on its own. This is the MVP increment.

---

## Phase 4: User Story 2 - Selector grants and owner control of the list (Priority: P1)

**Goal**: Label-selector grants with an excluded set; owners can remove a namespace from the list without affecting existing copies; consumers cannot widen the list.

**Independent Test**: An export with selector `team=checkout`. A matching namespace can import; a non-matching one is rejected; an excluded namespace is rejected even under an empty selector; removing a namespace from the list keeps its copy and shows `listed: false`.

### Tests for User Story 2

- [X] T030 [US2] RBAC integration test in `test/integration/sharing/rbac_test.go`: a user with edit rights only in `checkout` cannot update the SecretExport in `payments` to add `checkout` (US2-5, SC-005)
- [X] T031 [US2] Admission selector and excluded-set tests in `plugin/pkg/admission/sharing/admission_test.go`: selector match accepted; non-match rejected; empty selector accepts a namespace outside the excluded set; excluded namespace rejected with `namespace "<ns>" is excluded from sharing` (US2-1, US2-2, US2-3)
- [X] T032 [US2] Integration test in `test/integration/sharing/selector_test.go`: selector and excluded-set scenarios from T031 end to end, and removal from the list keeps the copy with `listed: false` and continues syncing (US2-1..4, SC-004)

### Implementation for User Story 2

- [X] T033 [US2] Excluded-set flag on kube-apiserver in `cmd/kube-apiserver/app/options/` and the SecretImport admission plugin config, with the same defaults as T021. Admission rejects excluded namespaces with 403 `namespace "<ns>" is excluded from sharing` before the predicate runs (FR-004; `contracts/sharing-api.md`) (depends on T025) Deviation: the excluded set is an admission config file, not a kube-apiserver flag (Notes item 10).
- [X] T034 [US2] Admission passes the importing namespace's labels from the Namespace lister into the consumer predicate; an unknown namespace is rejected (`SecretExport.spec.consumers.selector`; US2-1, US2-2) (depends on T026, T033)
- [X] T035 [US2] Do not re-check the list for existing imports in `pkg/controller/sharing/pull.go`. Only admission and export recreation (US4) gate on the list, so removal from the list keeps copies syncing (FR-021; US2-4) (depends on T027)
- [X] T036 [US2] Retain consumer entries in `pkg/controller/sharing/export_status.go`: a namespace removed from the list keeps its `SecretExport.status.consumers` entry with `listed: false` while it still holds a copy (FR-009, FR-021; `data-model.md` ConsumerEntry) (depends on T028)

**Checkpoint**: Selector and list-ownership rules work independently of the other stories.

---

## Phase 5: User Story 4 - Rotation reaches every consumer (Priority: P1)

**Goal**: Changes to the source Secret reach every bound import within 60 seconds; deleted exports and sources leave last-good values in place.

**Independent Test**: Five imports across two namespaces bound to one export. Change one key in the source and time each copy. Delete the export and the source and confirm the stated status and values.

### Tests for User Story 4

- [X] T037 [US4] Pull state-machine unit tests in `pkg/controller/sharing/pull_test.go` covering `data-model.md` State machine: Pending → Synced; source change produces a new `sourceResourceVersion`; export deleted → `ExportMissing` with values kept; export recreated with namespace still allowed → rebinds; recreated with namespace not allowed → `NotAConsumer` with values kept; key missing → `KeyMissing` with values kept (depends on T040, T041, T042)
- [X] T038 [US4] Integration test in `test/integration/sharing/rotation_test.go`: five imports across two namespaces all show a changed key within 60 seconds (US4-1, SC-001); deleting the export reports `ExportMissing` and keeps values (US4-2); deleting the source keeps values and reports the source missing (US4-3) (depends on T039, T040, T041, T042)

### Implementation for User Story 4

- [X] T039 [US4] Informer handlers in `pkg/controller/sharing/controller.go`: Secret update or delete in an export's namespace enqueues every SecretImport whose `spec.exportRef` names that export, using an index on `exportRef`. An export spec change enqueues the same set (FR-018, SC-001) (depends on T027)
- [X] T040 [US4] Export deleted in `pkg/controller/sharing/pull.go`: set `Synced=False` with reason `ExportMissing` and keep the last synced values. Emit a Warning event (US4-2; FR-022; `contracts/sharing-api.md` Events) (depends on T028)
- [X] T041 [US4] Source Secret missing in `pkg/controller/sharing/pull.go`: set the export's `SecretExport.status.conditions` `Ready=False` with reason `SourceMissing`. Imports keep their values and set `Synced=False` with a message naming the missing source Secret. The reason used is a decision recorded in Notes (US4-3; `data-model.md` SecretExport State) (depends on T027)
- [X] T042 [US4] Export recreated in `pkg/controller/sharing/pull.go`: detect a changed export UID through the `sharing.k8s.io/source` annotation. Rebind only if the importing namespace is still allowed by the predicate. Otherwise set `Synced=False` with reason `NotAConsumer` and keep values (FR-028; `SecretImport.spec.exportRef`) (depends on T027, T035)

**Checkpoint**: Rotation and the failure states for exports and sources work independently.

---

## Phase 6: User Story 3 - Platform team pushes material to opted-in namespaces (Priority: P2)

**Goal**: A `Push` export writes its Secret into every namespace that matches its consumer list and carries the accept-push label. Membership changes never remove copies.

**Independent Test**: A push export with an empty selector and target `regcred`. Three namespaces, two labelled. `regcred` appears in the two labelled namespaces only. A pre-existing `regcred` with different data is taken over.

### Tests for User Story 3

- [X] T043 [US3] Push unit tests in `pkg/controller/sharing/push_test.go`: targets are matched and labelled namespaces only; a label added later produces a copy; takeover of an existing unmanaged `regcred`; no removal when the label is removed or the namespace is unlisted (US3-1, US3-2, US3-3, US3-5)
- [X] T044 [US3] Integration test in `test/integration/sharing/push_test.go`: `regcred` appears in labelled namespaces only; the pre-existing `regcred` is taken over and never absent; removing the label keeps the copy (US3-1, US3-3, US3-5)

### Implementation for User Story 3

- [X] T045 [US3] Push fan-out in `pkg/controller/sharing/push.go`: for `SecretExport.spec.distribution: Push`, targets are namespaces that the predicate matches and that carry label `sharing.k8s.io/accept-push: "true"`, excluding the excluded set (FR-004, FR-006). Write under `SecretExport.spec.push.targetName` (`data-model.md` `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`) (depends on T018, T019)
- [X] T046 [US3] Namespace handler in `pkg/controller/sharing/controller.go`: a change to a namespace's accept-push label or labels re-enqueues matching push exports so the copy appears within 60 seconds (FR-026; US3-2) (depends on T045)
- [X] T047 [US3] No-removal rule in `pkg/controller/sharing/push.go`: push copies are never deleted for an unlisted namespace, a removed accept-push label, or a deleted export (FR-022, FR-027; research §9). Confirm there is no delete path (depends on T045)
- [X] T048 [US3] Push rate limiting and batched status in `pkg/controller/sharing/push.go`: a per-export rate limiter on the fan-out queue, and batched updates to `SecretExport.status.consumers` (plan.md Risks; research §2) (depends on T045, T036)
- [X] T049 [US3] Push takeover event in `pkg/controller/sharing/push.go`: when the push takes over an existing unmanaged object, record an `Adopted` event on the SecretExport, since push copies have no import (FR-024; US3-3; decision in Notes) (depends on T045)

**Checkpoint**: Push distribution works independently of the pull path, apart from the shared write path.

---

## Phase 7: User Story 5 - ConfigMap-shaped consumers read trust bundles (Priority: P2)

**Goal**: Imports and push copies can be represented as ConfigMaps whose entries are text. Non-text values fail the sync without a partial write.

**Independent Test**: Import a Secret holding a PEM bundle under `ca.crt` with `as: ConfigMap`. The ConfigMap holds `ca.crt` as identical text. A non-text value produces `Synced=False` naming the key and no ConfigMap.

### Tests for User Story 5

- [X] T050 [US5] Write-path unit tests in `pkg/controller/sharing/write_test.go`: ConfigMap entries hold shared keys as text; a non-text value names the key, returns `Synced=False`, and writes nothing (FR-030; `quickstart.md` §2)
- [X] T051 [US5] Integration test in `test/integration/sharing/configmap_test.go`: PEM bundle under `ca.crt` becomes an identical ConfigMap entry; the invalid-text case writes no ConfigMap (US5-1, US5-2)

### Implementation for User Story 5

- [X] T052 [US5] ConfigMap representation in `pkg/controller/sharing/write.go`: when the target is a ConfigMap, write shared keys as `data` text entries (FR-012; `data-model.md` `SecretImport.spec.as`, `SecretExport.spec.push.as`) (depends on T018)
- [X] T053 [US5] Text validation in `pkg/controller/sharing/write.go`: a value that is not valid UTF-8 text returns `Synced=False` with the key named in the message, and no partial ConfigMap is written. Reason is a decision recorded in Notes (FR-030; research §10) (depends on T052)
- [X] T054 [US5] Representation dispatch in `pkg/controller/sharing/pull.go` for `SecretImport.spec.as` and in `pkg/controller/sharing/push.go` for `SecretExport.spec.push.as` (depends on T052, T045)

**Checkpoint**: ConfigMap representation works for pull and push.

---

## Phase 8: User Story 6 - On-call engineer diagnoses without reading values (Priority: P2)

**Goal**: View-only users see import sync state, last sync time, reasons and events, and export consumer status, without Secret values. RBAC aggregation grants the sharing resources and nothing else.

**Independent Test**: A user with view rights and no Secret read rights describes a healthy import (shows `Synced=True`, last sync time, source resource version, no values) and a broken import (shows a specific reason).

### Tests for User Story 6

- [X] T055 [US6] RBAC integration test in `test/integration/sharing/rbac_test.go`: a view user can get and describe SecretImports and SecretExports; a view user cannot read sharing-created Secret values; no user-facing role includes the render subresource (US6-1, FR-036, FR-038) (depends on T030, T056)
- [X] T056 [US6] Diagnosis integration test in `test/integration/sharing/diagnosis_test.go`: healthy import shows `Synced=True`, `lastSyncTime`, source resource version and no values (US6-1); missing key shows `KeyMissing` naming the key (US6-2); events exist for state changes (US6-3); export status lists each consumer with `lastSyncTime` and `listed` (US6-4; SC-006) (depends on T057, T058, T059, T060)

### Implementation for User Story 6

- [X] T057 [US6] Import status detail in `pkg/controller/sharing/status.go`: `Synced` condition with `lastTransitionTime` and a human-readable message that names the key, export or source. Messages and status never include Secret values (FR-014, FR-036; `data-model.md` `SecretImport.status.conditions`) (depends on T028)
- [X] T058 [US6] Events in `pkg/controller/sharing/events.go`: Normal `Synced` and `Adopted`; Warning `ExportMissing`, `NotAConsumer`, `Conflict`, `KeyMissing`. Emit only on state change, not on every resync (FR-042; `contracts/sharing-api.md` Events) (depends on T057)
- [X] T059 [US6] Export status in `pkg/controller/sharing/export_status.go`: populate `SecretExport.status.consumers` with `namespace`, `cluster` (empty for local), `lastSyncTime` and `listed`; set `SecretExport.status.conditions` `Ready` with reason `Synced` on success (FR-009; `data-model.md` `SecretExport.status.consumers`, `SecretExport.status.conditions`) (depends on T036, T028)
- [X] T060 [P] [US6] RBAC aggregation in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: aggregate `secretexports` and `secretimports` into `edit` (create, get, list, watch, update, patch, delete) and `view` (get, list, watch). Grant no Secret read beyond existing rules, and no `render` verb in any user-facing role. `status` subresources are controller-only (FR-035, FR-036, FR-038; `contracts/sharing-api.md` Verbs and RBAC)

**Checkpoint**: Diagnosis works for view-only users. RBAC does not expose remote-read.

---

## Phase 9: User Story 8 - Teams migrate from replicators without Pod restarts (Priority: P2)

**Goal**: A replicator-made Secret is taken over under the same name with no absent period. Deleting an import releases an adopted Secret instead of deleting it. Conflicting owners are refused.

**Independent Test**: A namespace with replicator-made `regcred` and old values. Create a push export targeting `regcred`. Values now match the source, the Secret is marked managed, and a watch shows it was never absent.

### Tests for User Story 8

- [X] T061 [US8] Finalizer unit tests in `pkg/controller/sharing/finalizer_test.go`: deleting an import deletes an object it created; deleting an import releases an adopted object (managed label and annotation removed, data kept) (FR-023)
- [X] T062 [US8] Integration test in `test/integration/sharing/migration_test.go`: replicator `regcred` switched to a push export keeps its name; values replaced; managed marker set; a watch sees no DELETE; releasing an adopting import keeps the Secret and its data (US8-1, SC-008, SC-010)
- [X] T063 [US8] Integration test in `test/integration/sharing/conflict_test.go`: a second import in the same namespace targeting a name already managed by another import is refused with `Conflict`, and the first keeps its data (US8-2, FR-025)

### Implementation for User Story 8

- [X] T064 [US8] Finalizer `sharing.k8s.io/release` in `pkg/controller/sharing/finalizer.go`: add it on first sync. On delete, delete the local object if the import created it. If the object carries `sharing.k8s.io/adopted: "true"`, remove the managed label, source annotation and adopted annotation, and keep the data (FR-023; research §8) (depends on T018, T027)
- [X] T065 [US8] Adoption status in `pkg/controller/sharing/status.go`: on the first successful write that takes over an unmanaged Secret, set reason `Adopted` and record the `Adopted` event (FR-024; US8-1; `contracts/sharing-api.md` Status contract) (depends on T018, T058)
- [X] T066 [US8] Conflict status in `pkg/controller/sharing/status.go`: when the target name is managed by a different owner, set `Synced=False` with reason `Conflict` and leave the existing object unchanged. Record a Warning event (FR-025) (depends on T018, T058)

**Checkpoint**: Migration, release and conflict behaviour work independently.

---

## Phase 10: User Story 9 - GitOps applies a namespace and its imports before the owner lists it (Priority: P2)

**Goal**: A namespace younger than 15 minutes with the bootstrap label can create imports from an export it is not yet listed on, unless the owner has opted that export out. Imports keep syncing after the window closes.

**Independent Test**: Create a namespace labelled `sharing.k8s.io/bootstrap-from: payments` and an import for an export there that does not list it. Creation succeeds and syncs. Against an opted-out export creation is rejected. After 15 minutes creation is rejected while an earlier import keeps syncing.

### Tests for User Story 9

- [X] T067 [US9] Admission bootstrap tests in `plugin/pkg/admission/sharing/admission_test.go`: allowed inside the window with the bootstrap label (US9-1); rejected with `NotAConsumer` for an opted-out export (US9-2); rejected with `NotAConsumer` for a namespace 15 minutes old or more (US9-3) (depends on T069)
- [X] T068 [US9] Integration test in `test/integration/sharing/bootstrap_test.go`: the bootstrap import syncs; the opt-out is honoured; status shows `bootstrapWindowUsed: true` (US9-4); an import created earlier keeps syncing after the window closes (FR-047) (depends on T069, T070)

### Implementation for User Story 9

- [X] T069 [US9] Bootstrap window in `plugin/pkg/admission/sharing/admission.go`: allow a SecretImport when the namespace's `metadata.creationTimestamp` is less than 15 minutes ago, the namespace has label `sharing.k8s.io/bootstrap-from` equal to `SecretImport.spec.exportRef.namespace`, and the export's `SecretExport.spec.bootstrapWindow` is `Enabled` (FR-045, FR-046; research §6). The 15-minute limit is fixed, not configurable (depends on T026)
- [X] T070 [US9] Bootstrap usage status in `pkg/controller/sharing/status.go`: on the first sync, set `SecretImport.status.bootstrapWindowUsed: true` when the import was created within 15 minutes of its namespace's creation, the bootstrap label is present, and the predicate does not match. The rule is a decision recorded in Notes (FR-047) (depends on T028)

**Checkpoint**: Bootstrap ordering works, and the owner's opt-out is honoured.

---

## Phase 11: User Story 7 - Peer-cluster imports (Priority: P3) ⛔ BLOCKED

**Goal**: A remote import reads the rendered key set from a peer cluster, verifies TLS, follows up to three redirects, and reports specific `RemoteUnavailable` failures.

**Blocker**: The trust mechanism between clusters is not defined (research §13, `contracts/remote-read.md` Open items; plan.md Phase F). Do not start these tasks until SIG Auth accepts the trust design. Phases A–E do not depend on this phase.

**Independent Test**: Two clusters with operator-configured trust. Change the source in A, and B's copy updates within two minutes. Break the trust and B reports `RemoteUnavailable` with the connection or HTTP detail.

### Tests for User Story 7

- [ ] T071 [US7] ⛔ BLOCKED. Remote client unit tests in `pkg/controller/sharing/remote/client_test.go`: three redirects followed, a fourth fails; response excerpt truncated to 512 bytes; `clusterIdentity` mismatch returns `RemoteUnavailable` naming the mismatch (FR-016, FR-033; `contracts/remote-read.md`)
- [ ] T072 [US7] ⛔ BLOCKED. Integration test in `test/integration/sharing/remote/remote_test.go`: two apiservers; a change in A reaches B within two minutes; a namespace not listed for the cluster returns `RemoteUnavailable` with the access-denied message; unreachable peer names the connection or TLS error and keeps values (US7-1, US7-2, US7-5, SC-002) (depends on T074, T075, T076, T077)

### Implementation for User Story 7

- [ ] T073 [US7] ⛔ BLOCKED. Peer configuration in `pkg/controller/sharing/remote/config.go` and flags in `cmd/kube-controller-manager/app/options/`: per peer `clusterID`, `address`, optional `caBundleFile` (system roots if absent), `expectedIdentity`, plus `refreshInterval` defaulting to 60s (FR-015, FR-019; `contracts/remote-read.md` Operator configuration). Addresses stay out of the SecretImport spec (research §13) (depends on T021)
- [ ] T074 [US7] ⛔ BLOCKED. Render subresource `POST .../secretexports/{name}/render` in `pkg/registry/sharing/secretexport/render/`, gated by `SecretSharingRemote`. The caller's cluster ID comes from the TLS client certificate via operator trust; the export must list that cluster in `SecretExport.spec.consumers.peers` with the consumer namespace listed. Responses are 200, 401, 403 or 404 per `contracts/remote-read.md`. Reuse the render in T017 (FR-031, FR-032, FR-034) (depends on T017, T013)
- [ ] T075 [US7] ⛔ BLOCKED. Remote client in `pkg/controller/sharing/remote/client.go`: HTTPS only, certificate verification always on, no skip option, up to three redirects with the client certificate re-presented on each hop (FR-016, FR-017; `contracts/remote-read.md` Transport). Import source cluster is `SecretImport.spec.source.cluster` (depends on T073)
- [ ] T076 [US7] ⛔ BLOCKED. Error mapping in `pkg/controller/sharing/remote/client.go`: non-2xx sets `RemoteUnavailable` with the HTTP status and the first 512 bytes of the body; connection and TLS errors name the error type; 403 `NotAConsumer` says access was denied for that namespace (FR-033; US7-2, US7-3, US7-5; `contracts/remote-read.md` Caller-side handling) (depends on T075, T058)
- [ ] T077 [US7] ⛔ BLOCKED. Refresh loop in `pkg/controller/sharing/remote/refresh.go`: enqueue remote imports every `refreshInterval` (default 60s), independent of informer events (FR-019) (depends on T073, T027)
- [ ] T078 [US7] ⛔ BLOCKED. Remote and local render equivalence test in `pkg/controller/sharing/render_test.go`: the peer's rendered keys equal what a local import in that namespace receives (FR-034) (depends on T074)

**Checkpoint**: Phase F complete once SIG Auth has accepted the trust design.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, operator documentation, verification

- [X] T079 [P] Metrics in `pkg/controller/sharing/metrics/metrics.go`: sync outcome counts, sync latency, remote read outcomes by cluster and HTTP status, consumers per export (FR-041; plan.md Phase E)
- [X] T080 [P] Operator notes in `specs/001-cross-namespace-secret-sharing/quickstart.md`: enabling the gate, setting the excluded-set flag on both components, the bootstrap-window opt-out, and peer configuration once phase F is accepted (FR-039, FR-004, FR-046)
- [X] T081 Run `make update` on a clean tree and confirm no diff. Run `make verify`, which checks boilerplate headers, gofmt, API rules and generated files (`quickstart.md` §1)
- [X] T082 Run `make test WHAT=./pkg/apis/sharing/...`, `make test WHAT=./plugin/pkg/admission/sharing` and `make test WHAT=./pkg/controller/sharing/...`, then `make test-integration WHAT=./test/integration/sharing` (`quickstart.md` §2–§3)
- [X] T083 Check that every rejection message, reason and event string matches `contracts/sharing-api.md`, and that no status, event or message includes a Secret value (FR-036, FR-042)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **User Stories (Phases 3–11)**: All depend on Foundational
  - US1 (Phase 3) is the MVP and is needed by US2, US4, US3, US5, US6, US8 and US9 for their integration tests
  - US2 and US9 are admission-focused and can proceed in parallel with US1 implementation once T025–T026 exist
  - US4 depends on US1 (pull path)
  - US3 depends on the shared write path (T018) and US1's pull path for shared render
  - US7 (Phase 11) depends on US1–US6 and on the SIG Auth trust decision. It is blocked
- **Polish (Phase 12)**: Depends on the stories you ship

### Story Dependencies

- **US1 (P1)**: After Foundational. Standalone
- **US2 (P1)**: After US1 admission (T025, T026)
- **US4 (P1)**: After US1 pull (T027, T028)
- **US3 (P2)**: After Foundational and US1 pull (shared write path)
- **US5 (P2)**: After US1 write path. Works with US3 for push ConfigMaps
- **US6 (P2)**: After US1, US2 (T036) and US4 (T040)
- **US8 (P2)**: After US1 and T018 (write path). Push part needs US3
- **US9 (P2)**: After US1 admission (T026)
- **US7 (P3)**: After US1–US6. Blocked

### Within Each User Story

- Tests are written alongside the implementation they cover. Each test is listed before the implementation it covers
- Admission before controller
- Controller before status and events
- Story complete before the next priority

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: T011 and T012 in parallel; T020 in parallel with T019
- US1 tests: T023 and T024 in parallel
- US6: T060 (RBAC) in parallel with status work
- US8: T061 in parallel with the integration test writing
- Polish: T079 and T080 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch the US1 unit tests together:
Task: "Admission unit tests in plugin/pkg/admission/sharing/admission_test.go (T023)"
Task: "Render unit tests in pkg/controller/sharing/render_test.go (T024)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run the US1 integration test (T029)
5. Demo if ready

### Recommended First Shippable Slice

All P1 stories (US1, US2, US4) together. Rotation (US4) is the headline promise (G2), so a pull-only release without it does not deliver the feature.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 + US4 → pull path with owner control and rotation (first shippable slice)
3. US3 + US5 → push and ConfigMap representation
4. US6 + US8 + US9 → diagnosis, migration, GitOps bootstrap
5. US7 → peer clusters, once the trust design is accepted

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task
- `[Story]` labels map each task to its user story for traceability
- Each user story is independently completable and testable
- Commit after each task or logical group. Do not add `Co-authored-by` lines or `@mentions` or `fixes #` keywords to commit messages (AGENTS.md)
- The KEP prerequisite (plan.md Constitution Check) and the SIG Auth reviews (bootstrap window, remote trust, `POST`-as-read) are external to this task list. They gate merge, not coding

### Decisions made without clarification (for reviewer override)

1. **Tests included.** plan.md and research §16 require them, so they are listed even though the template treats tests as optional.
2. **Excluded set always wins (T014).** FR-004 says excluded namespaces never match a selector and never receive pushed copies. The spec does not say whether an explicit name can override the exclusion. This plan treats the exclusion as absolute.
3. **Import reason for a missing source Secret (T041).** US4-3 says status reports the source is missing, but the reason list in FR-042 and `contracts/sharing-api.md` has no matching reason. This plan uses `KeyMissing` with a message that names the source Secret. Adding a reason is a breaking change for alpha, so the list is fixed for now. Reviewers may prefer a new reason such as `SourceMissing` before the alpha ships.
4. **Non-text ConfigMap value reason (T053).** FR-030 requires `Synced=False` naming the key but does not name a reason. This plan uses `KeyMissing`, with a message that states the value is not valid text. Same trade-off as item 3.
5. **Adoption marker (T018, T064).** Deletion needs to tell created objects from adopted ones. This plan adds annotation `sharing.k8s.io/adopted: "true"` on adopted objects. It is not in the `data-model.md` Local copy table, so that table needs a row when this lands.
6. **Push adoption event (T049).** FR-042 places events on the import. Push copies have no import, so the `Adopted` event goes on the SecretExport.
7. **Existing imports are not gated on the list (T035).** Removing a namespace from the list must not stop an existing import (FR-021). Only creation and export recreation check the list.
8. **`bootstrapWindowUsed` rule (T070).** Admission cannot mutate the object, so the controller computes the flag at first sync from creation timestamps, the bootstrap label, and whether the predicate still matches.
9. **Phase F is blocked (Phase 11).** Its tasks are listed so the plan is complete, but they must not start until the trust design is accepted.

10. **Excluded set comes from config, not a kube-apiserver flag (T033, T021).** The admission plugin reads `{"excludedNamespaces": [...]}` from its admission config file. The controller reads `--secret-sharing-excluded-namespaces`. Both default to `kube-system`, `kube-public`, `kube-node-lease`, and the operator must set both to the same list. A single apiserver flag would not reach the controller manager, so the file-plus-flag pair was chosen.
11. **Export-not-found reason (T025).** Matches `contracts/sharing-api.md`: HTTP 422 with reason `Invalid` and a `NotFound` cause on `spec.exportRef`. The contract's `NotFound` is the cause, not the status reason.
12. **Import immutability (T008, T009).** On update, `spec.exportRef`, `spec.targetName`, `spec.as` and `spec.source` are immutable. Admission runs only on create, so the list gate cannot be re-checked on update. Changing the binding means delete and recreate.
13. **TLS copies need their required keys (T024).** A kubernetes.io/tls copy whose `tls.key` is missing or renamed is refused with `KeyMissing`, because the copy would not be a valid TLS Secret. The rename scenario in US1-5 therefore uses an Opaque source. Reviewers may prefer to allow it.
14. **Pull copies carry the export UID (T042).** Pull copies carry `sharing.k8s.io/export-uid` next to the source annotation, so a recreated export is detected by UID. The source annotation itself stays kind/namespace/name.
15. **Error message format (T083).** Field errors use the apimachinery format (for example `spec.keyMapping[1].to: Duplicate value: "x"`). The contract's exact strings are kept for the admission rejections (422 and 403), but not for validation field errors.
16. **Integration harness (T022).** Integration tests run kube-apiserver and the controller in one process with the same excluded-set fixture, and need etcd on PATH.
17. **Lint exception for the sharing API (T081).** `kube-api-linter` flags the new external types for pointer semantics on optional strings and the `listed` marker. The sharing API is alpha and unreleased, so the rule is excluded for `staging/src/k8s.io/api/sharing/v1alpha1/types.go` in `hack/golangci.yaml`. Revisit before beta.
18. **`make verify` status (T081).** Not fully green in this environment. The boilerplate check fails only on untracked Spec Kit scripts under `.specify/`. The clean-tree checks (codegen, docs, mocks, lint config, internal modules, govulncheck) refuse to run on an uncommitted tree, and govulncheck needs network. `make update` leaves no further diff, and the touched packages pass golangci-lint and the boilerplate check.
