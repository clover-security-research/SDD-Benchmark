# Tasks: Cross-Namespace Secret Sharing

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/sharing.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] identifies independent work within the batches below. Write the specified acceptance tests before implementation and rerun each group at its checkpoint. Model citations use resource-relative names with implicit spec and explicit status paths.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Map the built-in group generation inputs from pkg/registry/storagemigration/rest/storage_storagemigration.go and register sharing package generation markers in staging/src/k8s.io/api/sharing/v1alpha1/doc.go and pkg/apis/sharing/v1alpha1/doc.go using hack/boilerplate/boilerplate.go.txt for all new Go files.
- [ ] T002 Register default-off CrossNamespaceSecretSharing in pkg/features/kube_features.go with versioned defaults in pkg/features/versioned_kube_features.go using the supported development version for local checks and targeting v1.39 alpha.

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T003 [P] Exercise both resources' discovery, CRUD/watch, status isolation, defaults, invalid fields, apply and gate/runtime-config combinations from contracts/sharing.md in test/integration/secretsharing/api_test.go.
- [ ] T004 [P] Test view/edit/admin, controller and peer verb boundaries, source and target permission checks and provenance spoof rejection in test/integration/secretsharing/authorization_test.go.
- [ ] T005 Define internal and external resources, lists, status and peer envelopes in pkg/apis/sharing/types.go and staging/src/k8s.io/api/sharing/v1alpha1/types.go per contracts/sharing.md and data-model.md SecretExport.remoteConsumers[].clusterID, SecretExport.remoteConsumers[].namespaces, SecretExport.status.recipients, SecretImport.status.conditions, SecretImport.status.lastSyncTime and SecretImport.status.sourceResourceVersion.
- [ ] T006 Implement defaults in pkg/apis/sharing/v1alpha1/defaults.go and export validation in pkg/apis/sharing/validation/validation.go per data-model.md SecretExport.secretName, SecretExport.keys, SecretExport.namespaces, SecretExport.namespaceSelector, SecretExport.mode, SecretExport.targetName, SecretExport.as and SecretExport.remoteConsumers.
- [ ] T007 Implement import validation, immutable updates and mapping edits in pkg/apis/sharing/validation/validation.go per data-model.md SecretImport.exportRef, SecretImport.exportRef.namespace, SecretImport.exportRef.name, SecretImport.peer, SecretImport.peer.clusterID, SecretImport.peer.server, SecretImport.peer.caBundle, SecretImport.targetName, SecretImport.as, SecretImport.keyMapping and SecretImport.binding.
- [ ] T008 Wire schemes and conversions in pkg/apis/sharing/install/install.go, pkg/apis/sharing/register.go, pkg/apis/sharing/v1alpha1/register.go and staging/src/k8s.io/api/sharing/v1alpha1/register.go. Run make update and inspect OpenAPI, protobuf, clients, apply configurations, listers and informers under staging/src/k8s.io/client-go and related generated trees.
- [ ] T009 [P] Implement shared explicit, selector, exclusion and timed bootstrap evaluation in pkg/apis/sharing/eligibility/eligibility.go using data-model.md SecretExport.namespaces and SecretExport.namespaceSelector with injectable server time.
- [ ] T010 [P] Add aggregated grants and least-privilege dedicated controller permissions including events and scoped ledger access in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go per contracts/sharing.md.
- [ ] T011 [P] Protect ledger records, operation annotations and management labels on creation and mutation in plugin/pkg/admission/secretsharing/admission.go and register in pkg/kubeapiserver/options/plugins.go.
- [ ] T012 Implement namespaced main/status strategies in pkg/registry/sharing/secretexport/strategy.go and pkg/registry/sharing/secretimport/strategy.go with generation tracking, field resets, contracted errors and requesting-user source read checks on publication and source changes.
- [ ] T013 Resolve live post-mutation import creates including dry-run and apply in pkg/registry/sharing/secretimport/storage/storage.go per data-model.md SecretImport.binding.namespaceUID and SecretImport.binding.exportUID. Check destination create and existing Secret update rights, reject supplied identities and bypassing upserts, allow unchanged round trips, enforce local eligibility and keep remote admission offline.
- [ ] T014 Install gated main/status stores in pkg/registry/sharing/rest/storage.go, pkg/controlplane/instance.go and pkg/controlplane/apiserver/aggregator.go. Wire runtime enablement and exclusion defaults in cmd/kube-apiserver/app/options/options.go and reject enabled startup without provenance protection.
- [ ] T015 Register the gated descriptor and dedicated service account in cmd/kube-controller-manager/app/secretsharing.go with matching exclusions and push pause in cmd/kube-controller-manager/app/options/secretsharing.go. Keep workers idle until caches sync and verify T003–T004 before enabling writes.

## Phase 3: User Story 1 - Share and rotate a team credential (P1) 🎯 MVP

**Goal** Deliver filtered local Pull copies with durable identity.
**Independent test** Run the payments scenario in quickstart.md. Compare both versions after delisting, deny unrelated and new delisted imports, then verify export loss and selective cleanup.

### Tests

- [ ] T016 [P] [US1] Cover immediate additions, exclusions and overrides, expressions, bootstrap boundaries, UID recreation, spoofed patch/apply and 403/404/422 responses in test/integration/secretsharing/binding_test.go.
- [ ] T017 [P] [US1] Exercise renamed keys, rotations, delisting, missing sources, isolation, retry, deletion and replacement survival in test/integration/secretsharing/pull_test.go.
- [ ] T018 [P] [US1] Simulate competing claims, stale work and crashes before and after target persistence and cleanup in pkg/controller/secretsharing/claims_test.go.

### Implementation

- [ ] T019 [US1] Persist protected kube-system ConfigMap claims in pkg/controller/secretsharing/claims.go per data-model.md Destination and claim lifecycle. Hash the destination tuple, compare full identity and writer UID, CAS operation ID, disposition, phase and target UID, and recover interrupted operations only with matching provenance.
- [ ] T020 [US1] Filter source snapshots then rename and validate complete Secret payloads in pkg/controller/secretsharing/projection.go per data-model.md SecretExport.keys and SecretImport.keyMapping. Reject missing keys, collisions, invalid typed projections and local token management.
- [ ] T021 [US1] Create or reconcile claimed Secrets atomically in pkg/controller/secretsharing/delivery.go with contracted label and operation annotation. Recheck live namespace, binding and source revision, suppress equal writes, reject unsafe targets and retry conflicts from fresh state without converting creates to adoption.
- [ ] T022 [US1] Implement startup and deletion reconciliation in pkg/controller/secretsharing/cleanup.go with UID and resourceVersion preconditions, retained claims on export loss, stale namespace cancellation and confirmed release before ledger removal.
- [ ] T023 [US1] Reconcile bound imports and batch recipient status with bounded flush and conflict retries in pkg/controller/secretsharing/status.go per data-model.md SecretExport.status.recipients[].clusterID, SecretExport.status.recipients[].namespace, SecretExport.status.recipients[].listed, SecretExport.status.recipients[].lastSyncTime and SecretExport.status.recipients[].reason. Aggregate latest success, expire bootstrap eligibility precisely and remove last releases.
- [ ] T024 [US1] Connect pkg/controller/secretsharing/controller.go to cmd/kube-controller-manager/app/secretsharing.go with source, export UID and target indexes, metadata Secret watches, namespace and sharing handlers, bounded destination queues, per-rotation snapshots, stale revision rejection and independent backoff. Keep delisted bindings active and record Synced or ExportMissing via T023 without feedback loops.

## Phase 4: User Story 2 - Migrate registry distribution (P1)

**Goal** Preserve registry access during adoption and automatic distribution.
**Independent test** Watch a legacy UID during migration. Verify no gap, unchanged type, Adopted, new consent within ten minutes and no excluded or unconsented deliveries.

### Tests

- [ ] T025 [P] [US2] Exercise Pull and Push adoption, writer shutdown, withdrawal, pause, mode changes, overrides and namespace churn in test/integration/secretsharing/migration_test.go.
- [ ] T026 [P] [US2] Cover ownership conflicts, immutable targets, interrupted adoption and metadata-only release in pkg/controller/secretsharing/adoption_test.go.

### Implementation

- [ ] T027 [US2] Extend pkg/controller/secretsharing/claims.go and pkg/controller/secretsharing/delivery.go for authorized in-place Secret adoption. Persist original UID and intent before mutation, verify consent and ownership, preserve registry type and report Adopted.
- [ ] T028 [US2] Implement Push matching, exact consent label rechecks, self-conflict detection, pause, namespace events and five-minute rescans in pkg/controller/secretsharing/push.go and pkg/controller/secretsharing/controller.go per data-model.md SecretExport.mode and SecretExport.targetName.
- [ ] T029 [US2] Release withdrawn pushes and deleted adopted imports without deleting data in pkg/controller/secretsharing/cleanup.go and aggregate eligible attempts including failures in pkg/controller/secretsharing/status.go.

## Phase 5: User Story 3 - Diagnose stale copies (P1)

**Goal** Let viewers diagnose failures without Secret access.
**Independent test** As view, describe healthy, missing, refused and offline fixtures. Check retained success, recovery and absence of sentinel values. Repeat live peer cases after US5.

### Tests

- [ ] T030 [P] [US3] Assert transition events, audit identity, metrics, redaction and recovery using injected delivery results in test/integration/secretsharing/operations_test.go.
- [ ] T031 [P] [US3] Test both describe outputs and four diagnostic states without Secret reads in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go.

### Implementation

- [ ] T032 [US3] Implement safe error templates and transition events per contracts/sharing.md in pkg/controller/secretsharing/diagnostics.go. Update pkg/controller/secretsharing/status.go per data-model.md SecretImport.status.conditions[].type, SecretImport.status.conditions[].status, SecretImport.status.conditions[].reason, SecretImport.status.conditions[].message, SecretImport.status.conditions[].observedGeneration, SecretImport.status.conditions[].lastTransitionTime, SecretImport.status.lastSyncTime and SecretImport.status.sourceResourceVersion across pending, verified success, failure and recovery.
- [ ] T033 [US3] Register and instrument contracted counters, latency histogram and recipient gauges in pkg/controller/secretsharing/metrics.go and pkg/controller/secretsharing/controller.go with bounded labels and stale series cleanup.
- [ ] T034 [US3] Register safe status and event describers for both resources in staging/src/k8s.io/kubectl/pkg/describe/describe.go using generated sharing clients.

## Phase 6: User Story 4 - Deliver a trust bundle (P2)

**Goal** Project public text to ConfigMaps.
**Independent test** Select only a CA beside a private key. Rotate Pull and Push copies and verify exact text, no private or stale bytes and unchanged copies on invalid data.

### Tests

- [ ] T035 [P] [US4] Exercise text validation, removed keys, mapping collisions and binaryData clearing in pkg/controller/secretsharing/projection_test.go.
- [ ] T036 [P] [US4] Verify both modes, existing ConfigMap conflicts, immutable targets, recovery and deletion in test/integration/secretsharing/projection_test.go.

### Implementation

- [ ] T037 [US4] Add filtered UTF-8 projection to pkg/controller/secretsharing/projection.go per data-model.md SecretExport.as and SecretImport.as.
- [ ] T038 [US4] Route ConfigMap watches and claimed writes through pkg/controller/secretsharing/controller.go and pkg/controller/secretsharing/delivery.go with atomic data replacement, binaryData clearing, no adoption and kind-aware cleanup in pkg/controller/secretsharing/cleanup.go.

## Phase 7: User Story 5 - Share across connected clusters (P2)

**Goal** Refresh authorized remote copies and confirm persistence.
**Independent test** Admit two namespaces offline, connect peers and verify only the approved namespace receives data. Rotate during outage, restore, confirm receipt and revoke access while retaining the copy.

### Tests

- [ ] T039 [P] [US5] Test contracts/sharing.md fetch and receipt authorization, forged identity rejection, filtered responses, replay, expiry and lost acknowledgements in pkg/registry/sharing/secretexport/storage/peer_test.go.
- [ ] T040 [P] [US5] Use TLS listeners to test narrowing trust, three allowed redirects, fourth-hop refusal, unregistered paths, timeouts, credential isolation and sanitized diagnostics in pkg/controller/secretsharing/peer_test.go.
- [ ] T041 [P] [US5] Exercise paired servers, offline admission, namespace authorization, revocation, outage recovery, metrics and concurrent local and remote status in test/integration/secretsharing/peers_test.go.

### Implementation

- [ ] T042 [US5] Load operator-only peer mappings in pkg/apis/sharing/peer/config.go and wire both components in cmd/kube-apiserver/app/options/options.go and cmd/kube-controller-manager/app/options/secretsharing.go per contracts/sharing.md including positive refresh validation and fail-closed absent configuration.
- [ ] T043 [US5] Register named fetch and receipt POST handlers in pkg/registry/sharing/rest/storage.go and pkg/registry/sharing/secretexport/storage/peer.go. Enforce dedicated subresource authorization, authenticated principal mapping and live data-model.md SecretExport.remoteConsumers membership before source reads. Return filtered uncached 201 envelopes and protected request-bound expiring receipt records with idempotent consumption.
- [ ] T044 [US5] Implement bounded per-peer TLS POSTs in pkg/controller/secretsharing/peer.go per contracts/sharing.md and data-model.md SecretImport.peer.server and SecretImport.peer.caBundle. Validate each origin, path and redirect before attaching credentials, disable ambient proxies and map failures through T032–T033.
- [ ] T045 [US5] Schedule jittered refreshes in pkg/controller/secretsharing/controller.go using live import identities, shared projection and claim checks. Retain good copies on failure and retry receipts after verified persistence independently of healthy polling.
- [ ] T046 [US5] Merge fetch and receipt updates with local status in pkg/controller/secretsharing/status.go and pkg/registry/sharing/secretexport/storage/peer.go per data-model.md SecretExport.status.recipients[].lastFetchTime, SecretExport.status.recipients[].lastSyncTime and SecretExport.status.recipients[].listed. Handle delisting and negotiated inactivity expiry.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T047 [P] Implement SC-01–05 scenarios in test/e2e/apimachinery/secretsharing.go using quickstart.md timing, four-team and 4,100-namespace dual rotations, continuity watches, daily failure histories and viewer exercises.
- [ ] T048 [P] Benchmark serialized recipient size, queue saturation, status batching and restart recovery in pkg/controller/secretsharing/scale_test.go against storage limits and plan.md throughput budgets.
- [ ] T049 Tune workers, QPS and flush cadence from measurements in cmd/kube-controller-manager/app/options/secretsharing.go and pkg/controller/secretsharing/status.go. Recheck API fairness and all SC-01–05 thresholds under load.
- [ ] T050 Run make update and inspect generated changes. Execute unit, integration and disposable cluster checks in specs/001-cross-namespace-secret-sharing/quickstart.md including push pause, ordered rollback and re-enable with preserved records and usable copies.
- [ ] T051 Document trusted provisioning, ConfigMap visibility, metadata-only audit, peer provisioning, legacy writer shutdown and rollout in specs/001-cross-namespace-secret-sharing/quickstart.md. Track SC-06 Corvel and partner milestones separately pending external evidence.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US4. US1 → US3 → US5. Finish both branches before polish. US5 can exercise Secret pulls independently of US4. Run combined remote ConfigMap checks after both land. Within each phase run tests first, then implementation in order. Serialize edits to shared controller and status files. T009–T011 can run together after generation. T049 waits for T047 and T048.

## Parallel examples by user story

| Story | Independent test work |
|---|---|
| US1 | T016 binding, T017 rotation and T018 claim recovery |
| US2 | T025 migration and T026 adoption races |
| US3 | T030 operations and T031 kubectl |
| US4 | T035 projection and T036 destination lifecycle |
| US5 | T039 provider, T040 transport and T041 paired integration |

## Implementation Strategy

Validate the gated local Pull MVP through T024 on a disposable cluster. Add migration and viewer diagnostics incrementally, then text delivery and connected peers. Keep the alpha gate off by default. Run each independent scenario before expanding scope and repeat the full matrix before rollout.
