---

description: "Task list for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires an integration test for every security invariant, and quickstart.md lists scenarios that must exist. Unit tests belong to the task that adds the code; integration tests are separate tasks.

**Organization**: Tasks are grouped by user story. US1 creates the served API and the controller, so every other story builds on it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to
- Paths are relative to the repository root
- `R1` to `R17` refer to [research.md](research.md); `FR-` and `SC-` to [spec.md](spec.md)
- Every field named as `Entity.field` is defined in [data-model.md](data-model.md), which is the only source for its constraints. `ManagedCopy` means its "Managed copy" section.

## Decisions made while writing tasks

Nobody was available to confirm these.

1. **The MVP is US1 plus US2.** US1 alone cannot clean up after a deleted import. The plan also calls the pair the smallest useful release.
2. **All remote API surface is added in US6**, not with the other types. The plan says to omit these fields if US6 moves to a later alpha, so omitting them is the starting point.
3. **All local export checks, including the push-namespace check, are built in US1.** They form one security boundary. US3 adds push delivery behind it.
4. **Until its story lands, an accepted but unsupported request writes nothing.** ConfigMap imports report `RepresentationNotAllowed` until US5; `adopt: true` still yields `Conflict` until US3.

## Decisions made during implementation

Nobody was available to confirm these either.

5. **The version bump to 1.39 is part of this change** (T001). It should become its own commit, or disappear in a rebase onto the release bump.
6. **All fields were written at once**, since every story was implemented together. The interim behaviour in decision 4 never existed.
7. **Remote imports have their own queue and workers.** A peer that does not respond must not delay local deliveries. After a connection failure, a peer is left alone for 5 seconds.
8. **A shortened recipient list prefers remote entries**, then failing and unlisted ones. Local entries can be computed again, but the list is the only record of remote ones.
9. **`lastSyncTime` of a remote recipient is the last confirmed contact**, at most 5 minutes behind, because the source cluster does not know when the copy was written.
10. **Lists have upper bounds**: 1,024 keys, 10,000 namespaces, 1,024 remote clusters. The scale target is 5,000 consumers.
11. **`kube-root-ca.crt` is refused as a ConfigMap target for pushes, too.** The root CA publisher would fight over it.
12. **Declarative validation tags enforce most rules.** Handwritten validation has only what tags cannot express, to avoid duplicate errors.
13. **API rule exceptions**: six `names_match` entries for the kube-controller-manager configuration, like all other controllers have.
14. **The kube-apiserver test server keeps an explicit `--service-account-issuer`.** It used to overwrite the flag, which made tests with two clusters impossible.
15. **The scale tests are enabled with `SECRET_SHARING_SCALE_TEST=true`** and are skipped otherwise.
16. **The e2e test for push needs the namespace `e2e-secret-sharing-push` to be designated** and is skipped otherwise.
17. **The documentation draft is in [website/](website/content/en/docs/tasks/administer-cluster/secret-sharing/)**, because its real place is another repository.

18. **The source is confirmed directly before every write.** T085 found a hole in R3: after a consumer was removed and listed again, a cache that was behind could still deliver a value from the time in between. The controller now gets the source once more before it writes, and the `shareddata` handler requires the same export generation before and after it reads the source. This costs one request per write.
19. **Specs for other groups keep the APIs that 1.39 removes.** The OpenAPI files were generated with `KUBE_APISERVER_SERVE_REMOVED_APIS_FOR_ONE_RELEASE=true` because this clone has no version tag. Removing `coordination.k8s.io/v1beta1` and others belongs to the release bump.
20. **The version bump breaks `TestEtcdStoragePath/1.38`** for `certificates.k8s.io`, `storagemigration.k8s.io` and `resource.k8s.io`, also without this feature. The fix is to drop storage version pins of other SIGs, which is up to them. The removal version of two `certificates.k8s.io/v1beta1` fixtures was wrong and is corrected.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Make the gate and the API group exist

- [X] T001 Confirm `DefaultKubeBinaryVersion` is `1.39` in `staging/src/k8s.io/component-base/version/base.go`. It is `1.38` in this tree, so rebase onto the release bump, or carry the bump as its own prerequisite commit. Do not register the gate at 1.38 (R16)
- [X] T002 Add the `CrossNamespaceSecretSharing` gate, alpha and off by default at 1.39, with its dependency entry in `pkg/features/kube_features.go` (FR-040)
- [X] T003 [P] Register `sharing.k8s.io/v1alpha1` in `hack/lib/init.sh` and give it a unique group priority in `cmd/kube-apiserver/app/aggregator.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, validation, shared evaluation logic, settings and roles

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and validation

- [X] T004 Create `doc.go`, `register.go` and `types.go` in `staging/src/k8s.io/api/sharing/v1alpha1/` for `SecretExport`, `SecretImport` and their lists, plus constants for the labels, annotations, finalizer, condition reasons and enums in data-model.md. Use `+k8s:` declarative validation tags where they can express a rule. Leave out the remote fields listed in T062. Follow `staging/src/k8s.io/api/lifecycle/v1alpha1/`
- [X] T005 Create the internal API in `pkg/apis/sharing/` (`doc.go`, `register.go`, `types.go`, `install/install.go`, `v1alpha1/doc.go`, `v1alpha1/register.go`, `v1alpha1/defaults.go`). Implement the defaults defined in data-model.md for `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.targetKind`, `SecretExport.spec.push.adopt`, `SecretImport.spec.target.kind`, `SecretImport.spec.target.adopt` and `SecretImport.spec.target.deletionPolicy` (depends on T004)
- [X] T006 Register the group in `pkg/api/testing/install.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go` and `staging/src/k8s.io/api/roundtrip_test.go` (depends on T005)
- [X] T007 Run `make update` and commit its output separately from `staging/src/k8s.io/api/sharing/v1alpha1/types.go`. If the API linter objects, add justified entries to `hack/kube-api-linter/exceptions.yaml` and rerun (depends on T003, T005, T006)
- [X] T008 Implement `SecretExport` create, update and status-update validation with unit tests in `pkg/apis/sharing/validation/validation.go` and `validation_test.go`, for these fields as defined in data-model.md: `SecretExport.spec.secretName`, `SecretExport.spec.keys`, `SecretExport.spec.configMapKeys`, `SecretExport.spec.consumers.namespaces`, `SecretExport.spec.consumers.namespaceSelector`, `SecretExport.spec.distribution`, `SecretExport.spec.push.targetName`, `SecretExport.spec.push.targetKind`, `SecretExport.spec.push.adopt`, `SecretExport.status.conditions` and `SecretExport.status.consumers`. Trusted-key checks depend on operator settings and belong to T021 (FR-001, FR-003; depends on T007)
- [X] T009 Implement `SecretImport` create, update and status-update validation with unit tests in the same `pkg/apis/sharing/validation/` files, for these fields as defined in data-model.md: `SecretImport.spec.exportRef.namespace`, `SecretImport.spec.exportRef.name`, `SecretImport.spec.target.name`, `SecretImport.spec.target.kind`, `SecretImport.spec.target.adopt`, `SecretImport.spec.target.deletionPolicy`, `SecretImport.spec.keyMappings`, `SecretImport.status.exportUID`, `SecretImport.status.conditions`, `SecretImport.status.target` and `SecretImport.status.withheldKeys` (FR-009, FR-012; depends on T008)
- [X] T010 [P] Add declarative validation equivalence tests in `test/declarative_validation/sharing/secretexport/declarative_validation_test.go` and `test/declarative_validation/sharing/secretimport/declarative_validation_test.go`, following `test/declarative_validation/lifecycle/` (depends on T009)

### Shared logic and settings

- [X] T011 [P] Implement operator settings in `pkg/util/secretsharing/settings.go` and `settings_test.go`: excluded namespaces, push namespaces and trusted label keys, with the defaults in contracts/operator-and-cli.md, value validation, and shared flag registration for both binaries (FR-004, FR-017, FR-018)
- [X] T012 Implement the pure consumer evaluator in `pkg/util/secretsharing/consumers.go` and `consumers_test.go`. Inputs are an export, a namespace object, the mode and the settings. Cover named and selector union, omitted versus empty selector, a key that lost its trusted status, exclusions (a named excluded namespace may still pull) and `accept-push`. It must return "not a consumer" on any malformed input (FR-003 to FR-006, FR-016 to FR-018; depends on T007, T011)
- [X] T013 [P] Implement steps 1, 3 and 4 of "Key computation" for Secret targets in `pkg/util/secretsharing/keys.go` and `keys_test.go`, returning either a complete data set or one typed reason, never both. Include required keys per Secret type (R13) and the mapping rules for `SecretImport.spec.keyMappings` defined in data-model.md. ConfigMap targets return `RepresentationNotAllowed` until T055 (depends on T007)
- [X] T014 [P] Implement copy markers and ownership proof in `pkg/util/secretsharing/markers.go` and `markers_test.go`, using the labels and annotations defined in data-model.md as `ManagedCopy.managed-by`, `ManagedCopy.origin`, `ManagedCopy.origin-uid`, `ManagedCopy.target`, `ManagedCopy.adopted`, `ManagedCopy.source-version` and `ManagedCopy.last-sync-time`. Provide set, remove, "is owned by this import" and "is owned by this push export" per R7. Never accept the label alone as proof (FR-021; depends on T007)
- [X] T015 [P] Implement source eligibility in `pkg/util/secretsharing/source.go` and `source_test.go`: refuse ServiceAccount and bootstrap token types, Secrets with managed-copy markers, and Secrets whose UID is recorded by an import in their namespace (FR-007, FR-008; depends on T007)

### Roles and test harness

- [X] T016 Add gated rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (`view`, `edit`) and `controller_policy.go` (`secret-sharing-controller`) exactly as in contracts/api.md, leaving out peers. Refresh `testdata/cluster-roles-featuregates.yaml` and `testdata/controller-roles-featuregates.yaml` with the package's `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA` mechanism. Assert that no aggregated role can write status (FR-037, FR-038; depends on T002)
- [X] T017 [P] Create the integration harness in `test/integration/secretsharing/main_test.go` and `util_test.go`. Start a real API server with the gate, the API group and RBAC, and KCM running only this controller with `--use-service-account-credentials`. Add helpers for impersonated clients, waiting on `Synced` reasons, and recording every write to a named copy (depends on T007)

**Checkpoint**: Types compile and round-trip; evaluator, key and marker unit tests pass

---

## Phase 3: User Story 1 - Share a Secret with chosen namespaces (Priority: P1) 🎯 MVP (with US2)

**Goal**: An owner publishes a Secret to named namespaces, and only those namespaces get a copy

**Independent Test**: With one export listing one namespace, the listed namespace's import becomes `Synced=True` with only the shared keys and the source type. The unlisted import is rejected and nothing is written

### Tests for User Story 1

> Write these first and confirm they fail

- [X] T018 [P] [US1] API admission tests in `test/integration/secretsharing/admission_test.go`: every local row of "Creation and update outcomes" in contracts/api.md except bootstrap, exercised through create, update, patch, server-side apply and dry-run. Compare the missing-export and unlisted responses for the same requested name byte for byte (FR-002, FR-007 to FR-012; US1 scenarios 2, 4, 5, 6)
- [X] T019 [P] [US1] Delivery tests in `test/integration/secretsharing/import_test.go`: happy path, key subset, key mapping, source type, `SourceMissing`, `KeyMissing`, `SecretTypeKeysMissing`, a pre-existing unrelated target, two imports with one target, and an export replaced between import creation and first sync (US1 scenarios 1, 3; FR-012, FR-019)

### Implementation for User Story 1

- [X] T020 [P] [US1] Implement strategies with unit tests in `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretimport/strategy.go`. Main-resource writes cannot change status, except that import `PrepareForCreate` keeps a server-set `SecretImport.status.exportUID` as defined in data-model.md (R8). Return the warnings required by R13 and R14
- [X] T021 [US1] Implement authorizing export storage and status REST in `pkg/registry/sharing/secretexport/storage/storage.go` with tests. On create and spec change, check requester `get` on the Secret, trusted selector keys, push namespace and source eligibility. Accept an unchanged invalid selector and skip checks for metadata-only updates. Wrap `Update` with `rest.WrapUpdatedObjectInfo`, following `pkg/registry/rbac/rolebinding/policybased/storage.go`. `NewREST` must be the only constructor and must return wrapped storage (R2; depends on T012, T015, T020)
- [X] T022 [US1] Implement authorizing import storage and status REST in `pkg/registry/sharing/secretimport/storage/storage.go` with tests. Check `create` (unnamed), `update` and `delete` (named) on the target kind before looking up the export. Reject a caller-supplied `SecretImport.status.exportUID` (rule defined in data-model.md), then evaluate consumers against a live export and namespace and bind the UID. Use one shared function for the "does not exist or does not list" error (FR-010 to FR-012; depends on T012, T020)
- [X] T023 [US1] Implement the gated storage provider in `pkg/registry/sharing/rest/storage_sharing.go`, taking the authorizer, settings, and live Secret, namespace and import readers (depends on T021, T022)
- [X] T024 [US1] Add the shared flags to `cmd/kube-apiserver/app/options/options.go`, `validation.go` and their tests. Pass the settings through `cmd/kube-apiserver/app/server.go` into `controlplane.Extra` and the provider in `pkg/controlplane/instance.go`. Add the version to the disabled-by-default list and update `pkg/controlplane/instance_test.go`. Flags must be accepted when the gate is off (depends on T011, T023)
- [X] T025 [US1] Register storage versions in `pkg/kubeapiserver/default_storage_factory_builder.go` and add `secretexports` and `secretimports` to `test/integration/etcd/data.go` (depends on T024)
- [X] T026 [P] [US1] Add controller configuration in `pkg/controller/secretsharing/config/` (`doc.go`, `types.go`, `v1alpha1/`), and embed it in `pkg/controller/apis/config/types.go`, `pkg/controller/apis/config/v1alpha1/defaults.go` and `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`. Include the shared settings and worker count, but not the remote refresh period. Then run `make update`
- [X] T027 [US1] Add KCM flags in `cmd/kube-controller-manager/app/options/secretsharingcontroller.go`, wire them into `options.go` and extend `options_test.go`, with the defaults and bounds in contracts/operator-and-cli.md (depends on T011, T026)
- [X] T028 [US1] Create the controller skeleton in `pkg/controller/secretsharing/controller.go` and `doc.go`: import queue keyed by namespace and name, shared informers for sharing types, Secrets and namespaces, cache-sync wait, 10-minute resync and import event handlers
- [X] T029 [US1] Implement local import sync in `pkg/controller/secretsharing/import.go` and `import_test.go`, following the numbered steps in "Controller" in plan.md. Read the source first, then GET the export live, check its UID, and compute from that live object. Create or update with UID and `resourceVersion` preconditions; requeue on `AlreadyExists` or conflict. Replace the data entirely so unshared keys disappear, but preserve unrelated metadata. Any existing object that is not provably owned is `Conflict`. A fake-client unit test must fail if the source and export reads are swapped (FR-005, FR-019 to FR-021, R3; depends on T012 to T015, T028)
- [X] T030 [US1] Implement import status in `pkg/controller/secretsharing/import_status.go` and `import_status_test.go` for these fields as defined in data-model.md: `SecretImport.status.conditions`, `SecretImport.status.lastSyncTime`, `SecretImport.status.sourceVersion`, `SecretImport.status.target` and `SecretImport.status.observedGeneration`. Give each local reason in the "`Synced` reasons" table a fixed, actionable message without values or raw errors. Skip unchanged writes (FR-032, FR-035; depends on T029)
- [X] T031 [US1] Register `secret-sharing-controller` behind the gate in `cmd/kube-controller-manager/names/controller_names.go`, `cmd/kube-controller-manager/app/controller_descriptor.go`, a new `cmd/kube-controller-manager/app/sharing.go`, and `cmd/kube-controller-manager/app/controllermanager_test.go` (depends on T027, T030)
- [X] T032 [US1] Add a table test to `test/integration/secretsharing/isolation_test.go` that varies every consumer-controlled input (namespace names and labels, import fields, Secret labels and annotations) from an unlisted namespace and asserts zero deliveries (FR-006, SC-003; depends on T031)

**Checkpoint**: US1 scenarios pass. Do not release yet: deleting an import still leaves its copy behind

---

## Phase 4: User Story 2 - Rotate once, revoke safely (Priority: P1) 🎯 MVP

**Goal**: One source change reaches all current consumers within a minute; a removed consumer keeps its copy and gets nothing newer

**Independent Test**: Rotate with two consumers, remove one, rotate again. Only the remaining consumer has the second value

### Tests for User Story 2

- [X] T033 [P] [US2] Rotation and revocation tests in `test/integration/secretsharing/revocation_test.go`: rotation, unlist then immediately rotate (repeated under load, asserting on recorded writes), relist, selector label change, unsharing a key, export deletion, and export recreation without rebinding (FR-012, FR-022 to FR-024, SC-004; US2 scenarios 1 to 4)
- [X] T034 [P] [US2] Cleanup and rollback tests in `test/integration/secretsharing/lifecycle_test.go`: import deletion with `Delete` and `Orphan`, a missing or foreign target at deletion, namespace termination, status lost after a copy write (simulate by clearing `status.target`), drift repair, and copies surviving with unchanged UIDs while the group is unserved and GC runs (FR-021, FR-025, FR-040, R6; US2 scenario 5)

### Implementation for User Story 2

- [X] T035 [US2] Add indexes and event handlers in `pkg/controller/secretsharing/handlers.go` and `handlers_test.go`, so that export, source Secret, target and namespace-label changes enqueue exactly the affected imports (R4)
- [X] T036 [US2] Set throughput in `cmd/kube-controller-manager/app/sharing.go` and `pkg/controller/secretsharing/controller.go`: a dedicated client at `QPS*30` and `Burst*100`, transient backoff capped at 30 s, and no fast retry for policy failures (R5; depends on T035)
- [X] T037 [US2] Implement the `sharing.k8s.io/release-target` finalizer and release logic in `pkg/controller/secretsharing/cleanup.go` and `cleanup_test.go`. Update `import.go` to add the finalizer before the first write. Honour `SecretImport.spec.target.deletionPolicy` as defined in data-model.md, delete only objects with proven ownership using a UID precondition, and otherwise remove markers or leave the object alone. Act only on an observed deletion timestamp, never on a missing import (depends on T029)
- [X] T038 [US2] Implement the export status queue in `pkg/controller/secretsharing/export_status.go` and `export_status_test.go`, writing at most once per 10 s per export. Derive entries from imports bound by UID, and implement these fields as defined in data-model.md: `SecretExport.status.consumers`, `SecretExport.status.consumerCount`, `SecretExport.status.unlistedCount`, `SecretExport.status.failingCount`, `SecretExport.status.consumersTruncated` and `SecretExport.status.observedGeneration`. Show removed namespaces as `listed: false` (FR-023, FR-034, R15; depends on T030, T035)
- [X] T039 [US2] Add the opt-in 5,000-consumer benchmark in `test/integration/secretsharing/scale_test.go`, excluded from default runs, for named and selector consumers at default flags. Fail when p99 delivery latency is 60 s or more, and log request counts (SC-001; depends on T036, T038)

**Checkpoint**: MVP complete. Quickstart scenarios 1 and 3 pass

---

## Phase 5: User Story 3 - Push platform credentials to every namespace (Priority: P2)

**Goal**: A designated namespace pushes copies to accepting namespaces and takes over replicator-made copies in place

**Independent Test**: Push from a designated namespace to several labelled namespaces, some holding replicator copies. An ordinary namespace's push export is rejected

### Tests for User Story 3

- [X] T040 [P] [US3] Push tests in `test/integration/secretsharing/push_test.go`: rejection outside push namespaces, delivery refused when only KCM lacks the designation, missing accept label, excluded namespaces, new namespaces, label removal, export deletion, and a copy whose markers were stripped (FR-016 to FR-018, FR-023, FR-024; US3 scenarios 1, 2, 5, 6)
- [X] T041 [P] [US3] Adoption tests in `test/integration/secretsharing/adoption_test.go` for imports and pushes: UID unchanged and never absent, default-off `Conflict`, every refusal case, release of adopted objects, status lost after an adopting write, and handover by orphaning one import and adopting with another (FR-019, FR-020, FR-025; US3 scenarios 3, 4)

### Implementation for User Story 3

- [X] T042 [US3] Implement the adoption decision in `pkg/util/secretsharing/adoption.go` and `adoption_test.go` from the "Adoption is allowed" rule in data-model.md. It applies to `SecretImport.spec.target.adopt` and `SecretExport.spec.push.adopt`, both defined there
- [X] T043 [US3] Use the adoption decision in `pkg/controller/secretsharing/import.go`. Record adoption in the same write as the data and in `SecretImport.status.target` as defined in data-model.md. In `cleanup.go`, release and never delete an object that either record says was adopted (R7; depends on T042)
- [X] T044 [US3] Implement the push queue and sync in `pkg/controller/secretsharing/push.go` and `push_test.go`, keyed by export and namespace. Reuse the source-then-live-export order from T029, always GET the namespace live, and check push designation at delivery. Honour `SecretExport.spec.push.targetName` and `SecretExport.spec.push.targetKind` as defined in data-model.md; ConfigMap pushes report `RepresentationNotAllowed` until T057. Two exports with one target resolve to `Conflict` for the second (depends on T042)
- [X] T045 [US3] Extend `pkg/controller/secretsharing/handlers.go` and `controller.go` so export, source, target and namespace events enqueue push keys, including a new namespace or a newly added accept label (depends on T044)
- [X] T046 [US3] Report push recipients in `pkg/controller/secretsharing/export_status.go`, reading sync metadata from the copies and retaining removed namespaces and conflicts (depends on T044)
- [X] T047 [US3] Extend `test/integration/secretsharing/scale_test.go` with an opt-in run that adopts 4,100 existing copies while watching for any deletion or UID change (SC-005; depends on T043, T045)

**Checkpoint**: Quickstart scenario 2 passes

---

## Phase 6: User Story 4 - See import health without seeing values (Priority: P2)

**Goal**: A `view` user can tell why an import is failing, and an owner can see all recipients

**Independent Test**: With only `view`, identify the cause of each deliberately broken import from `kubectl describe`, with no Secret value shown

### Tests for User Story 4

- [X] T048 [P] [US4] Observability tests in `test/integration/secretsharing/observability_test.go`: a `view` user reads each reachable FR-032 reason but cannot read Secrets or write status. Search status, events, logs, metrics and audit output for sentinel source values (FR-032, FR-035, SC-007; US4 scenarios 1 to 3)

### Implementation for User Story 4

- [X] T049 [P] [US4] Implement the sync, duration, delivery latency and consumer-count metrics from contracts/operator-and-cli.md in `pkg/controller/secretsharing/metrics/metrics.go` with tests, and record them from `pkg/controller/secretsharing/`. Leave the remote metric to T073 (FR-036)
- [X] T050 [P] [US4] Emit the events in contracts/operator-and-cli.md from `pkg/controller/secretsharing/events.go` with tests, only on data changes or reason transitions (FR-036)
- [X] T051 [US4] Set `SecretExport.status.conditions`, as defined in data-model.md, in `pkg/controller/secretsharing/export_status.go` for a missing or ineligible source, push not allowed and untrusted selector keys (depends on T050)
- [X] T052 [P] [US4] Add table columns for both kinds in `pkg/printers/internalversion/printers.go` and `printers_test.go`, showing reason, last sync and recipient counts
- [X] T053 [P] [US4] Implement `kubectl create secretexport` and `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go`, `create_secretimport.go` and their `_test.go` files, and register them in `create.go`. Follow contracts/operator-and-cli.md but leave `--to-remote` and `--from-cluster` to T074 (FR-039)
- [X] T054 [P] [US4] Add describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and `describe_test.go`, printing key names only and stating when the consumer list is truncated (FR-034, FR-039)

**Checkpoint**: Every local failure class can be diagnosed with `view`

---

## Phase 7: User Story 5 - Consume a public bundle as a ConfigMap (Priority: P3)

**Goal**: Keys the owner has marked public can be consumed as a ConfigMap

**Independent Test**: Export a certificate and a private key, permit only the certificate, and import both ways. The ConfigMap never contains the private key

### Implementation for User Story 5

- [X] T055 [US5] Implement step 2 of "Key computation" and the UTF-8 check in `pkg/util/secretsharing/keys.go` and `keys_test.go`, enforcing `SecretExport.spec.configMapKeys` as defined in data-model.md and returning withheld keys. Mapping a withheld key has no effect (FR-014, FR-015)
- [X] T056 [US5] Support ConfigMap targets in `pkg/controller/secretsharing/import.go`, `cleanup.go`, `handlers.go` and `import_status.go`, including ownership, adoption and drift repair, and set `SecretImport.status.withheldKeys` as defined in data-model.md (depends on T055)
- [X] T057 [US5] Support ConfigMap targets in `pkg/controller/secretsharing/push.go` and `export_status.go` (depends on T055, T056)
- [X] T058 [P] [US5] Add integration tests in `test/integration/secretsharing/configmap_test.go` for permitted, unpermitted and mixed keys, non-UTF-8 values, `kube-root-ca.crt`, withdrawn permission, and pushed ConfigMaps (US5 scenarios 1 to 3)

**Checkpoint**: US5 scenarios pass for imports and pushes

---

## Phase 8: User Story 6 - Share across connected clusters (Priority: P3)

**Goal**: A team imports from a connected cluster by naming only its ID

**Independent Test**: Across two API servers, a listed namespace syncs and rotates. An unlisted namespace, an ordinary ServiceAccount of the peer and an unregistered redirect all get nothing

### Tests for User Story 6

- [X] T059 [P] [US6] Two-server tests in `test/integration/secretsharing/remote_test.go`: sync, rotation under 2 minutes, revocation, replaced export, peer deleted mid-fetch, and an unknown peer with a request count of zero (FR-022 to FR-027; US6 scenarios 1, 2)
- [X] T060 [P] [US6] Peer trust tests in `test/integration/secretsharing/peer_auth_test.go`: ordinary ServiceAccount, wrong audience, a username mapping that collapses identities, duplicate issuers and a local cluster administrator are all refused. Missing, unlisted and UID-mismatch responses are byte-identical for the same requested name. The controller cannot mint a token for another ServiceAccount (FR-028, FR-029, FR-031, FR-038; US6 scenario 3)
- [X] T061 [P] [US6] Transport tests in `test/integration/secretsharing/peer_transport_test.go`: an unregistered redirect listener receives no connection, the redirect limit holds, and each failure category is reported without the body, redirect target or raw error (FR-030, FR-033; US6 scenarios 4, 5)

### Implementation for User Story 6

- [X] T062 [US6] Add the remote API surface to `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and `pkg/apis/sharing/types.go`: `SecretSharingPeer`, `SharedDataRequest` from contracts/shared-data.md, `SecretExport.spec.consumers.remote`, `SecretImport.spec.sourceCluster`, `SecretImport.status.remoteFailure`, and the `cluster` field and `Remote` mode of consumer entries. Fields are defined in data-model.md. Update both `register.go` files and run `make update`
- [X] T063 [US6] Extend `pkg/apis/sharing/validation/validation.go` and `validation_test.go`, and add `test/declarative_validation/sharing/secretsharingpeer/declarative_validation_test.go`, for these fields as defined in data-model.md: `SecretExport.spec.consumers.remote`, `SecretImport.spec.sourceCluster`, `SecretImport.status.remoteFailure`, `SecretSharingPeer.spec.outbound.server`, `SecretSharingPeer.spec.outbound.caBundle`, `SecretSharingPeer.spec.outbound.redirectServers` and `SecretSharingPeer.spec.inbound.issuer`. Also validate `SharedDataRequest` per contracts/shared-data.md, including rejection of caller-supplied status (depends on T062)
- [X] T064 [US6] Implement peer strategy and storage in `pkg/registry/sharing/secretsharingpeer/strategy.go` and `storage/storage.go` with tests. Serve it from `pkg/registry/sharing/rest/storage_sharing.go`, and register it in `pkg/kubeapiserver/default_storage_factory_builder.go`, `pkg/printers/internalversion/printers.go` and `test/integration/etcd/data.go` (depends on T063)
- [X] T065 [P] [US6] Add verified `iss` and `sub` extras behind an `oidc.Options` boolean in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` and `oidc_test.go`, with key constants in `staging/src/k8s.io/apiserver/pkg/authentication/user/user.go`. Set the boolean from the gate in `pkg/kubeapiserver/authenticator/config.go`; staging must not read the gate. Test that claim mappings cannot override the extras (FR-029, R10)
- [X] T066 [P] [US6] Add the unbound, unaggregated `system:secret-sharing-peer` ClusterRole and peer read access for the controller in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `controller_policy.go`. Add the `kube-system` token Role and its binding when `NamespaceRoles()` and `NamespaceRoleBindings()` are called in `namespace_policy.go`, without mutating the package maps. Update `testdata/` and test the namespace roles with the gate on and off (FR-031, FR-038)
- [X] T067 [P] [US6] Add `secretexports/shareddata` to the `Metadata` rule that covers Secrets, ahead of the known-API rules, in `cluster/gce/gci/configure-helper.sh` (FR-035, R17)
- [X] T068 [US6] Skip the local listing check and export binding for remote imports in `pkg/registry/sharing/secretimport/storage/storage.go`, while keeping the target permission check. Make `pkg/controller/secretsharing/import.go` branch on `SecretImport.spec.sourceCluster`, defined in data-model.md, before any local lookup, so a remote import is never resolved against a local export of the same name (depends on T063)
- [X] T069 [US6] Implement the remote consumer check in `pkg/util/secretsharing/consumers.go` and the `shareddata` handler in `pkg/registry/sharing/secretexport/storage/shareddata.go` with tests, following "Server rules, in order" and "Refusals" in contracts/shared-data.md. Never authorize against the first export read. Derive `version` from both the export spec and the source, compute keys with the shared function, and set `Cache-Control: no-store` (FR-027, FR-029, FR-031; depends on T064, T065)
- [X] T070 [US6] Record remote recipients from the `shareddata` handler when the version changes or every 5 minutes, with conflict retry. Make `pkg/controller/secretsharing/export_status.go` merge rather than overwrite them, re-evaluate `listed`, and expire them after 30 days (R15; depends on T069)
- [X] T071 [P] [US6] Implement the in-memory token source in `pkg/controller/secretsharing/peer/token.go` and `token_test.go`: audience per peer, 10-minute lifetime, refusal of lifetimes over 1 hour. A missing controller ServiceAccount is an `InternalError` whose message names `--use-service-account-credentials` (FR-028; depends on T062)
- [X] T072 [P] [US6] Implement the HTTP client and failure categories in `pkg/controller/secretsharing/peer/client.go`, `errors.go` and their tests, following "Client rules" in contracts/shared-data.md. Check every redirect against the registered origins before connecting, use no system roots or environment proxy, and never log bodies or credentials (FR-030, FR-033, R11; depends on T062)
- [X] T073 [US6] Implement remote sync in `pkg/controller/secretsharing/remote.go` and `remote_test.go`: jittered polling, UID binding on first success, local ConfigMap key enforcement, and a live peer check immediately before writing. Make peer changes enqueue affected imports. Set `SecretImport.status.remoteFailure` as defined in data-model.md, and add the per-peer fetch metric in `metrics/metrics.go`, never labelled with an unknown ID (depends on T068, T071, T072)
- [X] T074 [US6] Add `--secret-sharing-remote-refresh-period` in `pkg/controller/secretsharing/config/`, `pkg/controller/apis/config/`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and `cmd/kube-controller-manager/app/options/secretsharingcontroller.go`. Add `--to-remote` and `--from-cluster` to the `kubectl` create commands and remote details to `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, with tests (FR-039, FR-041; depends on T053, T054, T073)

**Checkpoint**: US6 scenarios pass across two API servers

---

## Phase 9: User Story 7 - Bootstrap from GitOps (Priority: P3)

**Goal**: A new labelled namespace can create its imports before the owner lists it, and receives data only after approval

**Independent Test**: Create a labelled namespace and an import before approval. No data arrives until the owner lists the namespace, then it syncs without a re-apply

### Tests for User Story 7

- [X] T075 [P] [US7] Integration tests in `test/integration/secretsharing/bootstrap_test.go`: missing and unlisted exports give identical accepted responses and status messages, a wrong label or an old namespace is rejected, waiting imports get no data and do not appear in export status, approval after the 15-minute window still works, and data arrives within 60 s of approval (FR-013; US7 scenarios 1 to 3)

### Implementation for User Story 7

- [X] T076 [US7] Add the bootstrap exception to `pkg/registry/sharing/secretimport/storage/storage.go` with an injected clock and boundary tests. Use a live namespace read, and leave `SecretImport.status.exportUID` (defined in data-model.md) empty when not listed
- [X] T077 [US7] Handle unbound local imports in `pkg/controller/secretsharing/import.go` and `import_test.go`: report `AwaitingApproval` with one fixed message, and bind the UID through `/status` only when a live export lists the namespace. Complete that status write before delivering data, and never rebind (depends on T076)
- [X] T078 [US7] Enqueue unbound imports by export reference on export creation and consumer changes in `pkg/controller/secretsharing/handlers.go`, and exclude them from `export_status.go` (depends on T077)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T079 [P] Extend `test/integration/secretsharing/isolation_test.go` with bootstrap labels, push labels and peer requests, so SC-003 covers every consumer-controlled input in one place
- [X] T080 [P] Extend `test/integration/secretsharing/observability_test.go` to search for sentinel values and peer tokens in remote status, events, logs, metrics and audit output (FR-035)
- [X] T081 [P] Add gated e2e tests in `test/e2e/auth/secretsharing.go`: share, rotate and revoke with a Pod mounting the copy, push with adoption without a Pod restart, and import deletion
- [X] T082 [P] Draft operator and user documentation for the separate `kubernetes/website` repository under `content/en/docs/tasks/administer-cluster/secret-sharing/`. Cover every FR-041 topic, custom audit policies (FR-035), finalizer behaviour when only the controller is off, unique issuers, partial TLS exports, and the accepted risk of reused namespace names. A human submits it
- [X] T083 Add gate-off tests in `test/integration/secretsharing/disablement_test.go`: the API is not served, both binaries accept the flags, existing copies are untouched, and re-enabling re-evaluates authorization before any write (FR-040)
- [X] T084 Run both opt-in benchmarks in `test/integration/secretsharing/scale_test.go` and record hardware, p99 latency and request counts for the KEP. If p99 is 60 s or more, revisit R5 before merging
- [X] T085 Run `make update`, the "Automated checks" in `specs/001-cross-namespace-secret-sharing/quickstart.md`, and `make verify`. Fix any failures in the commits that caused them
- [X] T086 Run the "Local cluster" scenarios in `specs/001-cross-namespace-secret-sharing/quickstart.md` by hand and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─► US2 (MVP) ─┬─► US3 ─► US5 ─► US6
                                           ├─► US4 ────────► US6
                                           └─► US7
All chosen stories ─► Polish
```

- **Setup**: T001 blocks enabling the gate, not writing the types.
- **Foundational**: blocks every story.
- **Polish**: T079 and T080 need US3, US6 and US7. Drop the matching parts if a story is deferred.

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | Creates the served API and controller |
| US2 (P1) | US1 | Adds fan-out, cleanup and recipient status to the same controller |
| US3 (P2) | US2 | Extends handlers, cleanup and export status |
| US4 (P2) | US2 | Reports on existing behaviour. Can be done before or beside US3; the plan puts it first |
| US5 (P3) | US2; US3 for T057 | Push ConfigMaps need the push queue |
| US6 (P3) | US2, US4, US5 | Uses the metrics and `kubectl` commands, and enforces `configMapKeys` |
| US7 (P3) | US2 | Independent of US3 to US6 |

US6 can be left out of the first alpha without changes elsewhere.

### Within Each User Story

- Write integration tests first. They must fail for the expected reason before implementation.
- Then API storage, then controller, then wiring.
- Tasks that edit the same file are sequential, even across stories. `import.go`, `handlers.go` and `export_status.go` are the usual collisions.

### Parallel Opportunities

- **Foundational**: T013, T014 and T015 together; T012 alongside once T011 is done. T010, T016 and T017 are also independent of each other.
- **US3 with US4 or US7**: possible with two people who coordinate on `handlers.go` and `export_status.go`.
- **US6**: T065, T066 and T067 touch unrelated subsystems and can be reviewed by their own SIGs.

---

## Parallel Examples

```bash
# User Story 1
Task: "T018 API admission tests in test/integration/secretsharing/admission_test.go"
Task: "T019 Delivery tests in test/integration/secretsharing/import_test.go"
Task: "T020 Strategies in pkg/registry/sharing/{secretexport,secretimport}/strategy.go"
Task: "T026 Controller configuration in pkg/controller/secretsharing/config/"

# User Story 2
Task: "T033 Revocation tests in test/integration/secretsharing/revocation_test.go"
Task: "T034 Lifecycle tests in test/integration/secretsharing/lifecycle_test.go"

# User Story 3
Task: "T040 Push tests in test/integration/secretsharing/push_test.go"
Task: "T041 Adoption tests in test/integration/secretsharing/adoption_test.go"

# User Story 4
Task: "T049 Metrics in pkg/controller/secretsharing/metrics/metrics.go"
Task: "T052 Table columns in pkg/printers/internalversion/printers.go"
Task: "T053 kubectl create commands"
Task: "T054 kubectl describers"

# User Story 5
Task: "T055 ConfigMap key computation in pkg/util/secretsharing/keys.go"
Task: "T058 ConfigMap tests in test/integration/secretsharing/configmap_test.go"

# User Story 6, after T062
Task: "T071 Token source in pkg/controller/secretsharing/peer/token.go"
Task: "T072 HTTP client in pkg/controller/secretsharing/peer/client.go"

# User Story 7
Task: "T075 Bootstrap tests in test/integration/secretsharing/bootstrap_test.go"
Task: "T076 Bootstrap exception in pkg/registry/sharing/secretimport/storage/storage.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Setup and Foundational.
2. Complete US1, then US2.
3. **Stop and validate**: run quickstart scenarios 1 and 3, and the T039 benchmark. If throughput misses the target, fix it before adding push.

### Incremental Delivery

1. Add US4 and US3 in either order. Together they let partners retire replicators.
2. Add US5 and US7.
3. Add US6 last, after SIG Auth has reviewed the authenticator change (T065).

### Before Starting

Spec departures D1 to D12 and the five points under "Needs sign-off" in plan.md are unconfirmed. Most affect T004, T012, T021 or T022, so confirm them before Phase 2 is merged. An approved KEP is also required.

---

## Notes

- Each reviewable commit builds and passes its tests. Generated output goes in its own commit.
- `AGENTS.md` governs commit messages: no `@mentions`, `fixes #` or `Co-authored-by:`. Pull requests disclose AI use.
- Every new `.go` file needs the license header.
- Never edit `zz_generated.*` or `generated.pb.go` by hand.

---

## Results

### Scale (T084)

One machine with 192 cores and 743 GB of memory ran etcd, kube-apiserver and kube-controller-manager with default flags. Measured after decision 18.

| Scenario | p50 | p99 | max | Requests | Initial delivery |
|---|---|---|---|---|---|
| 5,000 named consumers, one rotation | 12.4 s | **29.1 s** | 29.4 s | 20,599 | 38.5 s |
| 5,000 selected consumers, one rotation | 17.0 s | **37.9 s** | 38.3 s | 25,861 | 47.4 s |
| 4,100 adoptions | | | 26.7 s | 16,441 | |

Each consumer costs one GET of the export, one GET and one PUT of a Secret and, for imports, one status update. A selector adds one GET of the namespace. No UID changed during the adoption and no copy was ever absent. Without decision 18, p99 was 20.8 s and 29.2 s. The target is 60 s, so R5 stays as it is. A smaller control plane will be slower, which is worth measuring before beta.

### Local cluster (T086)

`hack/local-up-cluster.sh` needs root and a container runtime, which were not available. The scenarios ran against etcd and the real `kube-apiserver`, `kube-controller-manager` and `kubectl` binaries, without a kubelet.

| Scenario | Result |
|---|---|
| 1. Share, rotate, revoke | Pass. `marketing` was rejected. `checkout` had `v2` after 0.4 s. `refunds` kept `v1` with `NotAConsumer`, and the export showed it as not listed. |
| 2. Push and adopt | Pass. Without `--adopt` the Secret was unchanged and a `Conflict` event appeared. With it, the data changed and the UID did not. |
| 3. Rollback | Pass. With the gate off, all copies had the same UID and resource version after 75 s with a running garbage collector, and also after the gate was enabled again. |

### Not run

- `test/e2e/auth/secretsharing.go` compiles and passes vet, but needs a cluster with nodes.
- `make verify` ran as individual scripts. `verify-golangci-lint.sh` was replaced with golangci-lint on the changed packages. `verify-boilerplate.sh` and `verify-shellcheck.sh` only complain about the scripts in `.specify/`.
