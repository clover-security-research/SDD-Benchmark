---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Include story-specific tests because the design calls for API/control-plane integration coverage and multi-cluster protocol coverage, and each story specifies an independent test criterion. Write and run these tests before the story implementation tasks.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it changes separate files and has no incomplete-task dependency.
- **[Story]**: User story served by the task (US1–US4).
- Every task names the repository file or files to change. `data-model.md` citations identify canonical constraints; generated outputs are produced by repository generators, never hand-edited.

## Path Conventions

This is a Kubernetes monorepo feature. Public API source is under `staging/src/k8s.io/api/`; internal API, registry, admission, control-plane, and controller code is under the repository root packages shown below.

---

## Phase 1: Setup (Shared API and Configuration Sources)

**Purpose**: Establish the public API source, feature gate, and operator configuration inputs used by all stories.

- [X] T001 [P] Define `SecretExport`, `SecretImport`, list types, status fields, and `SecretExportData` in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and register the group in `staging/src/k8s.io/api/sharing/v1alpha1/register.go`; keep the public shape aligned with `data-model.md`: `SecretExport.source.secretName`, `SecretExport.source.keys`, `SecretExport.consumers.namespaces`, `SecretExport.consumers.selector`, `SecretExport.consumers.peerClusters[]`, `SecretExport.delivery.mode`, `SecretExport.delivery.push.targetName`, `SecretExport.delivery.push.representation`, `SecretExport.status.conditions`, `SecretExport.status.consumerStatuses[]`, `SecretExport.status.observedGeneration`, `SecretImport.source.clusterID`, `SecretImport.source.namespace`, `SecretImport.source.name`, `SecretImport.source.exportUID`, `SecretImport.target.name`, `SecretImport.target.representation`, `SecretImport.keyMappings[]`, `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceRevision`, and `SecretImport.status.observedExportUID`.
- [X] T002 [P] Register the default-off alpha `SecretSharing` feature gate in `pkg/features/kube_features.go`.
- [X] T003 [P] Add excluded namespace, remote refresh interval, and peer endpoint/trust/credential fields to `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and register them in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/register.go`; use `data-model.md`'s `Operator peer configuration` constraints for excluded namespace names, peer entries, and the remote refresh interval.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide API validation, storage registration, generated clients, and shared data conversion before story controllers are implemented.

- [X] T004 Implement internal sharing API types, scheme registration, defaults, conversion, and validation in `pkg/apis/sharing/types.go`, `pkg/apis/sharing/register.go`, `pkg/apis/sharing/validation/validation.go`, and `pkg/apis/sharing/v1alpha1/conversion.go`; resolve the canonical constraints in `data-model.md` for `SecretExport.source.secretName`, `SecretExport.source.keys`, `SecretExport.consumers.namespaces`, `SecretExport.consumers.selector`, `SecretExport.consumers.peerClusters[]`, `SecretExport.delivery.mode`, `SecretExport.delivery.push.targetName`, `SecretExport.delivery.push.representation`, `SecretImport.source.clusterID`, `SecretImport.source.namespace`, `SecretImport.source.name`, `SecretImport.source.exportUID`, `SecretImport.target.name`, `SecretImport.target.representation`, and `SecretImport.keyMappings[]`.
- [X] T005 Add namespace-scoped export/import REST storage, CRUD strategies, and `/status` subresources in `pkg/registry/sharing/rest/storage_sharing.go`, `pkg/registry/sharing/secretexport/strategy.go`, `pkg/registry/sharing/secretexport/storage/storage.go`, `pkg/registry/sharing/secretimport/strategy.go`, and `pkg/registry/sharing/secretimport/storage/storage.go`.
- [X] T006 Install the `sharing.k8s.io/v1alpha1` API group in `pkg/controlplane/apiserver/apis.go` and `pkg/registry/sharing/rest/storage_sharing.go`; require both `SecretSharing` and API resource enablement before exposing the resources.
- [X] T007 Run `make update` after the API sources are in place and review generated deep-copy, OpenAPI, conversion, client-go typed client, informer, lister, and apply-configuration outputs in `staging/src/k8s.io/api/sharing/v1alpha1/`, `staging/src/k8s.io/client-go/kubernetes/typed/sharing/`, `staging/src/k8s.io/client-go/informers/externalversions/sharing/`, and related generated package directories; do not edit generated outputs by hand.
- [X] T008 Implement shared selected-key projection, key renaming, Secret-to-ConfigMap UTF-8 validation, and target data conversion helpers in `pkg/controller/secretsharing/materialize.go`; follow `data-model.md`'s `Materialized Secret or ConfigMap.data` and `Materialized Secret or ConfigMap.metadata` rules, including source Secret type preservation and no partial writes for invalid ConfigMap data.
- [X] T009 Validate excluded namespaces, default peer settings, HTTPS peer endpoints, and the remote refresh interval in `cmd/kube-controller-manager/app/options/options.go`, citing `data-model.md`'s `Operator peer configuration` constraints for excluded namespace names, peer entries, and remote refresh interval.
- [X] T010 Wire the `secretsharing` controller descriptor and `SecretSharing` gate into `cmd/kube-controller-manager/app/controller_descriptor.go` and `cmd/kube-controller-manager/app/core.go`, and pass the sharing component configuration to the controller in `cmd/kube-controller-manager/app/secret_sharing.go`.

**Checkpoint**: The API is registered and gated, generated clients are available, and shared validation/conversion primitives can be used by story controllers.

---

## Phase 3: User Story 1 - Import an owner-approved Secret (Priority: P1) 🎯 MVP

**Goal**: Let an authorized namespace request selected keys from a local export and materialize them under its chosen local Secret or ConfigMap name.

**Independent Test**: Create an export selecting a subset of source keys for one namespace, create an import with a key rename and ConfigMap representation, and confirm only the mapped keys appear. Attempt the same import from an unapproved namespace and confirm admission rejects it with an actionable reason.

### Tests for User Story 1

- [X] T011 [P] [US1] Add API validation and import-admission tests for source namespace scoping, authorization union, excluded namespaces, bootstrap age/label, and immutable export UID in `pkg/apis/sharing/validation/validation_test.go` and `plugin/pkg/admission/secretsharing/admission_test.go`.
- [X] T012 [P] [US1] Add local import integration coverage for selected keys, key renaming, Secret/ConfigMap targets, rejected unauthorized creation, source updates, export deletion, and management-identity-safe cleanup in `test/integration/sharing/local_import_test.go`.

### Implementation for User Story 1

- [X] T013 [P] [US1] Implement feature-gated import admission in `plugin/pkg/admission/secretsharing/admission.go` and register the plugin in `plugin/pkg/admission/plugins.go`; synchronously resolve the export and destination namespace, enforce explicit namespace/selector authorization and operator exclusions, enforce the under-15-minute `sharing.k8s.io/bootstrap-from` exception, and bind accepted imports to the immutable export UID per `data-model.md` fields `SecretImport.source.exportUID` and `SecretImport.source.namespace`.
- [X] T014 [P] [US1] Add export, import, source Secret, and Namespace informer handlers, indexes, cache-sync barriers, and rate-limited keyed queues in `pkg/controller/secretsharing/controller.go` so source and authorization changes enqueue affected local imports without periodic full scans.
- [X] T015 [US1] Reconcile local imports in `pkg/controller/secretsharing/import_controller.go`: read only export-selected keys, fail clearly on unavailable or invalid selections without publishing unintended keys, apply the shared materializer, create or update the requested target in the import namespace, and preserve unrelated metadata while recording import-UID management identity.
- [X] T016 [US1] Implement local import lifecycle handling in `pkg/controller/secretsharing/import_controller.go`: continue syncing previously admitted imports after consumer rules change, retain the last successful target for a missing or replacement-UID export, and on import deletion remove only a target whose management identity still matches that import UID.

**Checkpoint**: An authorized import synchronizes selected and renamed keys locally; unauthorized new imports are rejected, and deletion or source identity changes do not remove unrelated or last-good data.

---

## Phase 4: User Story 2 - Publish material automatically to namespaces (Priority: P2)

**Goal**: Push an export to selected namespaces that opted in, use one configured local target name and representation, and preserve availability when adopting an existing target.

**Independent Test**: Configure a push export and matching accepting namespace, then verify the object appears without an import and updates after a source change. Confirm an unaccepted, excluded, or no-longer-selected namespace receives no new updates, and target adoption preserves the existing object's UID.

### Tests for User Story 2

- [X] T017 [P] [US2] Add push integration coverage for namespace selection plus acceptance, default exclusions, empty selectors, automatic delivery without an import, source refresh, target adoption without UID change, and retained-but-stale targets after deselection in `test/integration/sharing/push_test.go`.

### Implementation for User Story 2

- [X] T018 [P] [US2] Add push selection indexes and event handlers for exports, source Secrets, and Namespaces in `pkg/controller/secretsharing/push_controller.go`; require both export selection and `sharing.k8s.io/accept-push=true`, with configured exclusions overriding selectors and acceptance, including empty selectors.
- [X] T019 [US2] Reconcile push targets in `pkg/controller/secretsharing/push_controller.go` and `pkg/controller/secretsharing/push_target.go`: apply the export's single configured target name and representation, default to source Secret name and Secret, adopt existing targets by in-place update, preserve UID and unrelated metadata, and stop refreshing while retaining existing data when a namespace becomes ineligible.

**Checkpoint**: Eligible namespaces receive and refresh push targets without imports; adoption has no delete/recreate gap, and ineligible namespaces retain but do not refresh prior targets.

---

## Phase 5: User Story 3 - Share material between connected clusters (Priority: P3)

**Goal**: Allow a configured peer cluster to fetch only the keys an export authorizes for the actual importing namespace and refresh its local target safely.

**Independent Test**: Configure two test clusters as peers, authorize one cluster/namespace pair, and verify its import synchronizes. Verify another cluster or namespace is denied, redirects are followed only up to three hops without TLS downgrade or cross-origin credential forwarding, and a failed refresh leaves last-good data available with a safe status reason.

### Tests for User Story 3

- [X] T020 [P] [US3] Add `SecretExport/data` contract tests for authenticated peer identity, exact cluster/namespace authorization, selected-key-only responses, and missing/denied source behavior in `pkg/registry/sharing/secretexport/storage/data_test.go`.
- [X] T021 [P] [US3] Add remote client tests for peer trust validation, same-peer redirects up to three hops, fourth-hop rejection, HTTPS downgrade rejection, cross-origin credential isolation, bounded error reads, and safe error parsing in `pkg/controller/secretsharing/remote_client_test.go`.
- [X] T022 [P] [US3] Add multi-cluster protocol integration coverage for authorized remote import refresh, unauthorized peer/namespace denial, redirect limits, and last-good target retention on failure in `test/integration/sharing/remote_fetch_test.go`.

### Implementation for User Story 3

- [X] T023 [P] [US3] Implement the `SecretExport/data` REST subresource and response type in `pkg/registry/sharing/secretexport/data.go` and `pkg/registry/sharing/secretexport/storage/data.go`; authenticate the peer identity, authorize the exact cluster ID/consumer namespace pair, and return only selected source keys plus an opaque revision, using `data-model.md` fields `SecretExport.consumers.peerClusters[]` and `SecretImport.source.clusterID`.
- [X] T024 [P] [US3] Implement the peer HTTPS client in `pkg/controller/secretsharing/remote_client.go` using peer-specific trust roots and credentials; validate peer identity after redirects, allow at most three redirects, reject HTTPS downgrade, never forward credentials across origins, cap error-body reads at 512 bytes, and discard arbitrary peer response text.
- [X] T025 [US3] Add remote import reconciliation and refresh scheduling in `pkg/controller/secretsharing/remote_controller.go`; use the configured interval (maximum 60 seconds), refresh through the remote client, materialize through `materialize.go`, retain last-good data on failure, and keep the remote revision opaque.

**Checkpoint**: Authorized remote consumers refresh within the configured interval; unauthorized pairs and unsafe redirect paths fail without exposing values or replacing last-good data.

---

## Phase 6: User Story 4 - Diagnose sharing without reading values (Priority: P3)

**Goal**: Expose useful synchronization and consumer status to namespace viewers without granting access to Secret or ConfigMap contents.

**Independent Test**: With a view-only identity, inspect a healthy import and one with a controlled source or peer failure; verify health, last-sync time, revision, and actionable reason are visible, while reading the materialized Secret or ConfigMap remains denied.

### Tests for User Story 4

- [X] T026 [P] [US4] Add import/export status tests for healthy sync, last-sync time, opaque source revision, missing export, authorization changes, and safe failure reasons in `pkg/controller/secretsharing/status_test.go`.
- [X] T027 [P] [US4] Add API integration coverage showing a namespace viewer can inspect sharing resources/status but cannot read the materialized Secret or ConfigMap in `test/integration/sharing/status_rbac_test.go`.

### Implementation for User Story 4

- [X] T028 [P] [US4] Write import status conditions, last successful sync time, source revision, observed export UID, missing-export/UID-mismatch reasons, and safe local/remote failure messages through the `SecretImport/status` subresource in `pkg/controller/secretsharing/import_status.go`; never put payload bytes or arbitrary peer response text in status, following `data-model.md` fields `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceRevision`, and `SecretImport.status.observedExportUID`.
- [X] T029 [P] [US4] Reconcile export readiness conditions, observed generation, and `SecretExport.status.consumerStatuses` in `pkg/controller/secretsharing/export_status.go`, recording local and peer consumer namespaces, current authorization/selection, and last successful synchronization time; retain no-longer-authorized entries while an import or push target remains tracked per `data-model.md` fields `SecretExport.status.conditions`, `SecretExport.status.observedGeneration`, `SecretExport.status.consumerStatuses[].namespace`, `SecretExport.status.consumerStatuses[].clusterID`, `SecretExport.status.consumerStatuses[].authorized`, and `SecretExport.status.consumerStatuses[].lastSyncTime`.
- [X] T030 [P] [US4] Update default namespaced RBAC roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` so namespace editors can manage SecretExport/SecretImport resources and viewers can inspect their status without adding Secret or ConfigMap read permissions.

**Checkpoint**: Viewers can diagnose synchronization and authorization state from API objects alone; payload access remains governed by ordinary Secret/ConfigMap RBAC.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Document the alpha operator and user workflow once all stories are available.

- [X] T031 [P] Document enabling the `SecretSharing` gate, peer/exclusion/refresh configuration, namespace labels, resource examples, status interpretation, and ordinary Secret/ConfigMap access boundaries in `docs/concepts/configuration/secret-sharing.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001–T003 define independent public API, gate, and operator configuration sources.
- **Foundational (Phase 2)**: Depends on Setup. T004–T010 provide internal API behavior, storage, generated clients, shared conversion, config validation, and controller wiring; this phase blocks all stories.
- **User Stories (Phase 3+)**: Depend on Phase 2. US1 and US2 can proceed in parallel. US3 uses the import API and materialization path established in Phase 2 and can proceed alongside US1/US2. US4 completes and exposes status/RBAC across the implemented stories and follows US1–US3.
- **Polish (Phase 7)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another user story.
- **US2 (P2)**: Starts after Phase 2; uses foundational selection and materialization primitives and does not depend on US1 reconciliation.
- **US3 (P3)**: Starts after Phase 2 and uses the shared import representation/materializer from Phase 2; may be implemented alongside US1/US2, then integrated with the remote status path.
- **US4 (P3)**: Starts after Phase 2; final status behavior depends on the reconciliation outcomes from US1, US2, and US3.

### Dependency Graph

```text
Phase 1 Setup → Phase 2 Foundation → US1 (P1) ─┐
                                  ├→ US2 (P2) ─┼→ US4 (P3) → Polish
                                  └→ US3 (P3) ─┘
```

### Within Each User Story

- **US1**: Admission and informer/queue tests can begin in parallel. Write and run tests before implementation; local reconciliation follows foundational materialization helpers.
- **US2**: Write and run push tests before implementation; selection/event handling precedes push target reconciliation.
- **US3**: The endpoint contract test, client test, and protocol integration test can start in parallel. Write and run tests before implementation; the source data subresource and HTTPS client can then proceed in parallel, with remote reconciliation after both.
- **US4**: Write and run status and view-RBAC tests first; import status, export consumer status, and RBAC changes touch separate files and can proceed in parallel after the relevant controllers exist.

### Parallel Opportunities

- Setup tasks T001, T002, and T003 touch separate sources and can run in parallel.
- After Phase 2, US1 tests (T011–T012), US2 test (T017), and US3 tests (T020–T022) can start in parallel.
- US1 and US2 are independently deliverable after foundational shared materialization is complete.
- US3 remote endpoint (T023) and peer client (T024) are independent until remote reconciliation (T025).
- US4 status tests (T026–T027) can run in parallel; status writers and RBAC (T028–T030) can proceed in parallel once their respective controller interfaces are defined.

---

## Parallel Example: User Story 1

```text
After Phase 2 completes, write and run these tests before implementation:
Task: T011 — admission and validation cases in pkg/apis/sharing/validation/validation_test.go and plugin/pkg/admission/secretsharing/admission_test.go
Task: T012 — local import journey in test/integration/sharing/local_import_test.go

Then start these separate-file implementation tasks together:
Task: T013 — synchronous import admission in plugin/pkg/admission/secretsharing/admission.go
Task: T014 — informer indexes, handlers, and local queues in pkg/controller/secretsharing/controller.go

Complete T015 and T016 in order in pkg/controller/secretsharing/import_controller.go.
```

## Parallel Example: User Story 3

```text
After Phase 2 completes, add and run T020–T022 in parallel. Then implement these separate-file tasks together:
Task: T023 — source SecretExport/data endpoint in pkg/registry/sharing/secretexport/data.go
Task: T024 — peer HTTPS transport in pkg/controller/secretsharing/remote_client.go

After both complete, implement T025 remote import refresh and materialization.
```

## Parallel Example: User Story 2

```text
After Phase 2 completes, add and run T017 push integration coverage.
Then implement T018 push event selection and T019 target reconciliation in sequence.
```

## Parallel Example: User Story 4

```text
After the delivery controllers are available, add and run these tests together:
Task: T026 — status condition and consumer tracking tests in pkg/controller/secretsharing/status_test.go
Task: T027 — view-only API/RBAC test in test/integration/sharing/status_rbac_test.go

Then implement T028 import status, T029 export status, and T030 RBAC in their separate files.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2, including generated API/client outputs.
2. Complete Phase 3 (US1): owner-authorized local imports, key selection/mapping, Secret or ConfigMap materialization, and safe import cleanup.
3. Validate US1 independently using its criterion and the local-import steps in `quickstart.md`.
4. Deliver the P1 import journey before adding push or remote delivery.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Add US1 tests, then implement and validate local pull imports as the MVP.
3. Add US2 tests, then implement and validate automatic delivery/adoption independently.
4. Add US3 tests, then implement and validate peer authorization, transfer safety, refresh, and failure retention independently.
5. Add US4 tests, then implement status and view-only diagnostics across all delivery modes.
6. Complete the operator/user documentation in Phase 7.

### Parallel Team Strategy

1. Complete Phase 1 and Phase 2 together so all API and shared helpers are stable.
2. Assign US1 and US2 to separate owners after the foundation is ready.
3. Develop US3's data endpoint and remote client in parallel, then integrate them through remote reconciliation.
4. Implement US4 status and RBAC after each controller exposes the result information it owns.

---

## Notes

- `[P]` tasks touch separate files and have no dependency on unfinished tasks.
- Every constrained field in the data model is explicitly cited in its API source or validation task; those citations are canonical and task descriptions do not duplicate constraint prose.
- Generated Go, OpenAPI, client, informer, lister, and apply-configuration files are produced with `make update`; do not edit generated files manually.
- Feature-gate disablement stops API serving and reconciliation while leaving materialized Secrets and ConfigMaps available as ordinary objects.
