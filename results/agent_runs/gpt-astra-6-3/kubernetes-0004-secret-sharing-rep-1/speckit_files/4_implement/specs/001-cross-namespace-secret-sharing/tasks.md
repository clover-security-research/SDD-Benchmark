# Tasks: Cross-Namespace Secret Sharing

**Input** [Plan](plan.md), [specification](spec.md), [decisions](research.md), [model](data-model.md), [API](contracts/api.md) and [quickstart](quickstart.md).

## Format and paths

Paths start at the repository root. [P] identifies independent work within the indicated wave. Use Go 1.27 workspace dependencies and the repository license header for new Go files. Keep staging independent of Kubernetes internals. Model citations use dotted paths for nested fields and descriptive names for internal records.

## Phase 1: Setup

- [X] T001 Register the default-off v1.39 alpha gate CrossNamespaceSecretSharing in `pkg/features/kube_features.go`.
- [X] T002 Map the native group, controller and generation registration points from `specs/001-cross-namespace-secret-sharing/research.md` against `pkg/controlplane/instance.go` and `cmd/kube-controller-manager/app/controllermanager.go` before wiring them.

## Phase 2: Foundational prerequisites

Block all stories until the API is protected. Fail closed for delivery modes without their authorization handlers.

- [X] T003 [P] Exercise API discovery, defaulting, conversion, OpenAPI, namespaced CRUD, all-namespace watches, apply, dry run, status isolation and disabled serving in `test/integration/secretsharing/api_test.go` against contracts/api.md.
- [X] T004 [P] Exercise editor, viewer, controller and peer permissions, protected labels, forged markers, finalizer removal and binding patches in `test/integration/secretsharing/permissions_test.go`.
- [X] T005 Define versioned resources, lists, status, recipient pages and fetch messages with schema and client markers in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and internal counterparts in `pkg/apis/sharing/types.go` per contracts/api.md and data-model.md SecretExport.metadata, SecretImport.metadata, SecretExport.spec, SecretImport.spec, SecretExport.status and SecretImport.status.
- [X] T006 Register group, version, conversions and defaults in `staging/src/k8s.io/api/sharing/v1alpha1/register.go`, `pkg/apis/sharing/install/install.go` and `pkg/apis/sharing/v1alpha1/defaults.go` with package generation directives in corresponding doc.go files. Run `make update` for deep copies, conversion, schemas and client-go clients, apply configurations, listers and informers.
- [X] T007 [P] Validate publication policy and updates in `pkg/apis/sharing/validation/export.go` per data-model.md SecretExport.spec.secretName, SecretExport.spec.keys, SecretExport.spec.distribution, SecretExport.spec.namespaces, SecretExport.spec.bootstrapNamespaces, SecretExport.spec.namespaceSelector, SecretExport.spec.remoteConsumers, SecretExport.spec.remoteConsumers.clusterID, SecretExport.spec.remoteConsumers.namespace, SecretExport.spec.publicKeys, SecretExport.spec.push, SecretExport.spec.push.name and SecretExport.spec.push.kind.
- [X] T008 [P] Validate immutable requests and mappings in `pkg/apis/sharing/validation/import.go` per data-model.md SecretImport.spec.exportRef, SecretImport.spec.exportRef.namespace, SecretImport.spec.exportRef.name, SecretImport.spec.target, SecretImport.spec.target.name, SecretImport.spec.target.kind, SecretImport.spec.rename, SecretImport.spec.peer, SecretImport.spec.peer.clusterID, SecretImport.spec.peer.server and SecretImport.spec.peer.caBundle.
- [X] T009 [P] Implement shared exclusion parsing and grant evaluation with injectable clock in `pkg/apis/sharing/policy/grants.go` per data-model.md SecretExport.spec.namespaces, SecretExport.spec.namespaceSelector and SecretExport.spec.bootstrapNamespaces. Wire --secret-sharing-excluded-namespaces with plan defaults into `cmd/kube-apiserver/app/options/options.go` and `cmd/kube-controller-manager/app/options/options.go`.
- [X] T010 [P] Implement always-effective ownership and provisioning label protections per contracts/api.md in `plugin/pkg/admission/secretsharing/admission.go` and register in `pkg/kubeapiserver/options/plugins.go`, including dormant targets when disabled.
- [X] T011 Implement ordinary and status strategies in `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretimport/strategy.go`. Isolate generation, cleanup finalizers and server state per data-model.md SecretImport.binding, SecretImport.status and SecretExport.status across all mutation paths.
- [X] T012 Build gated REST storage in `pkg/registry/sharing/rest/storage_sharing.go` with final-object authorization hooks, named source get and destination create/existing update checks on create and edits including patch/apply. Wire scheme, discovery and enabled defaults in `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`.
- [X] T013 Register least-privilege view/edit, controller and separate peer rules per contracts/api.md in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. Regenerate fixtures via repository tooling and verify T003–T004.

## Phase 3: User Story 1 - Share and rotate a signing key (P1, MVP)

**Goal** Deliver approved local Secret projections through rotation and cleanup.

**Independent test** Run the payments flow in quickstart.md via manifests. Verify two mounted keys, outsider denial, continued rotation after delisting, retained copy on export deletion and cleanup on import deletion.

### Tests

- [X] T014 [P] [US1] Cover contracts/api.md admission codes, grant precedence, bootstrap just before and at 15 minutes, retry after approval, delisting and namespace/export recreation in `test/integration/secretsharing/pull_test.go`.
- [X] T015 [P] [US1] Cover missing inputs, rename collisions, type fallback, token rejection, size, immutable targets, competing claims, interrupted writes, foreign replacements and cleanup races in `pkg/controller/secretsharing/delivery_test.go`.
- [X] T016 [P] [US1] Verify mounted key selection, rotation and absence of denied copies in `test/e2e/auth/secretsharing.go`.

### Implementation

- [X] T017 [US1] Bind local pulls after live namespace, export, mode, mapping and ownership checks in `pkg/registry/sharing/secretimport/storage.go`. Return contract errors and preserve existing approvals per data-model.md SecretImport.binding.namespaceUID, SecretImport.binding.exportUID and SecretImport.binding.grantType.
- [X] T018 [US1] Persist private value-free records and expose controller-only mutations and UID-scoped snapshot pagination with expired-token handling in `pkg/registry/sharing/recipients/storage.go`. Follow data-model.md Delivery lifecycle.exportUID, Delivery lifecycle.cluster, Delivery lifecycle.namespaceUID, Delivery lifecycle.importUID, Delivery lifecycle.namespaceName, Delivery lifecycle.importName, Delivery lifecycle.grantType, Delivery lifecycle.listed, Delivery lifecycle.active, Delivery lifecycle.targetUID, Delivery lifecycle.lastSyncTime, Delivery lifecycle.sourceResourceVersion and Delivery lifecycle.conditions.
- [X] T019 [US1] Implement shared live source filtering in `pkg/registry/sharing/projection/filter.go` and full payload rename and core type/size validation in `pkg/controller/secretsharing/projection.go` per data-model.md SecretExport.spec.keys, SecretImport.spec.rename and Delivery lifecycle.payload.
- [X] T020 [US1] Implement finalizer-first reconciliation, live policy and identity checks, overlap rejection, conditional create/update, conflict reread, interrupted claim recovery and preconditioned deletion in `pkg/controller/secretsharing/delivery.go` per data-model.md SecretImport.status.targetUID and Delivery lifecycle.target.metadata (managed-by, delivery-uid, namespace-uid, export-uid). Preserve foreign replacements and reclaim only absent targets.
- [X] T021 [US1] Maintain freshness on success or equality, specific failure transitions and recovery in `pkg/controller/secretsharing/status.go` per data-model.md SecretImport.status.observedGeneration, SecretImport.status.targetUID, SecretImport.status.lastSyncTime, SecretImport.status.sourceResourceVersion, SecretImport.status.conditions and SecretImport.status.conditions.Synced. Recompute listing independently, retire deleted export records and batch summaries per data-model.md SecretExport.status.observedGeneration, SecretExport.status.conditions and SecretExport.status.recipientCounts.
- [X] T022 [US1] Build synced source/export/target indexes, namespace and metadata watches, live value reads, deduplicated bounded workers and capped retries in `pkg/controller/secretsharing/controller.go`. Suppress status loops and suspend stale bindings without pruning copies.
- [X] T023 [US1] Register secret-sharing-controller with dedicated credentials, gate, opt-out and API availability checks in `cmd/kube-controller-manager/app/secretsharing.go` and `cmd/kube-controller-manager/app/controllermanager.go`. Verify T014–T016.

## Phase 4: User Story 2 - Replace a registry replicator (P1)

**Goal** Rotate credentials under existing workload names without interruption.

**Independent test** Watch an approved registry target retain its UID and type, time late opt-in within ten minutes and verify exclusions, absent consent and withdrawal.

### Tests

- [X] T024 [P] [US2] Exercise adoption approval, wrong UID, concurrent claims, consent changes, exclusions and rescan recovery in `test/integration/secretsharing/push_test.go`.
- [X] T025 [P] [US2] Watch object continuity, Adopted events and unchanged workload restart counts during migration in `test/e2e/auth/secretsharing_push.go`.

### Implementation

- [X] T026 [US2] Implement namespace change fan-out, five-minute rescans, live consent checks and pause with retention in `pkg/controller/secretsharing/push.go` and connect to `pkg/controller/secretsharing/controller.go` per data-model.md SecretExport.spec.push.name, SecretExport.spec.push.kind and Delivery lifecycle.deliveryUID.
- [X] T027 [US2] Extend `pkg/controller/secretsharing/delivery.go` for pull and push adoption per contracts/api.md. Atomically consume publication-specific approval on mutable unclaimed Secrets, preserve identity, emit Adopted once and verify adopted import cleanup.

## Phase 5: User Story 5 - Diagnose a stale copy (P1)

**Goal** Give support value-free diagnostics and operators measurable delivery health.

**Independent test** Describe healthy and simulated missing, denied and disconnected imports as a viewer. Verify preserved freshness and correct classification without Secret reads or logs.

### Tests

- [X] T028 [P] [US5] Test both create commands, namespace, flags, output and dry-run modes against contracts/api.md in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing_test.go`.
- [X] T029 [P] [US5] Test paginated describe including 410 restart, synthetic peer failures and zero source reads in `staging/src/k8s.io/kubectl/pkg/describe/sharing_test.go`.
- [X] T030 [P] [US5] Assert transition events, metric labels, audit identity and fixture redaction across diagnostics in `test/integration/secretsharing/diagnostics_test.go`.

### Implementation

- [X] T031 [P] [US5] Implement both contract commands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing.go` and register in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [X] T032 [P] [US5] Implement freshness, conditions and complete recipient rows in `staging/src/k8s.io/kubectl/pkg/describe/sharing.go` and register in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [X] T033 [US5] Instrument workers and status transitions in `pkg/controller/secretsharing/metrics.go` and `pkg/controller/secretsharing/status.go` with all four contract metrics, active counts, bounded labels and safe Normal/Warning events. Avoid duplicate adoption events. Add metadata-only fetch and Secret write audit policy example to `specs/001-cross-namespace-secret-sharing/quickstart.md`.

## Phase 6: User Story 3 - Deliver a team trust bundle (P2)

**Goal** Publish only approved text to collectors.

**Independent test** Rotate a certificate alongside a private key through both modes. Verify only the certificate appears and invalid text leaves the previous version intact.

### Tests

- [X] T034 [P] [US3] Cover missing, stale and renewed consent, key changes and refused ConfigMap adoption in `test/integration/secretsharing/public_test.go`.
- [X] T035 [P] [US3] Verify collector-visible text, invalid UTF-8 retention and recovery in `test/e2e/auth/secretsharing_bundle.go`.

### Implementation

- [X] T036 [US3] Enforce disclosure on admission and each live projection in `pkg/registry/sharing/secretimport/storage.go` and `pkg/registry/sharing/projection/filter.go` per data-model.md SecretExport.spec.publicKeys and SecretExport.spec.keys.
- [X] T037 [US3] Route both delivery modes through text validation and conditional ConfigMap replacement and cleanup in `pkg/controller/secretsharing/projection.go` and `pkg/controller/secretsharing/delivery.go` per data-model.md Delivery lifecycle.ConfigMap.data and Delivery lifecycle.ConfigMap.binaryData.

## Phase 7: User Story 4 - Share across regions (P2)

**Goal** Refresh approved remote copies and retain last success through outages or denial.

**Independent test** Run east/west from quickstart.md, time rotation within 120 seconds, disconnect and recover, then revoke the pair and verify no further values arrive.

### Tests

- [X] T038 [P] [US4] Exercise contracts/api.md Fetch and Release, identity isolation, offline admission, per-request denial, UID replacement, filtering, cache headers and stale records in `test/integration/secretsharing/peer_test.go`.
- [X] T039 [P] [US4] Test TLS, trust mismatch, resolved address restrictions, three versus four redirects, credential isolation, malformed or oversized responses, timeout and safe status mapping in `pkg/controller/secretsharing/peer_test.go`.

### Implementation

- [X] T040 [US4] Parse and validate separate operator files and exact identity, trust, origin and CIDR mappings in `pkg/apis/sharing/policy/peers.go`. Wire --secret-sharing-peer-config in `cmd/kube-apiserver/app/options/options.go` and `cmd/kube-controller-manager/app/options/options.go`. Validate remote requests offline in `pkg/registry/sharing/secretimport/storage.go` per data-model.md SecretImport.spec.peer.
- [X] T041 [US4] Register gated POST fetch storage in `pkg/registry/sharing/secretexport/fetch.go` and `pkg/registry/sharing/rest/storage_sharing.go`. Implement authenticated pair, mode, UID and disclosure checks, selected response, scoped Release, safe errors and no-store per contracts/api.md. Record successful peer deliveries and mark silence stale after three periods without losing history.
- [X] T042 [US4] Implement dedicated certificate transport in `pkg/controller/secretsharing/peer.go` per contracts/api.md including system roots fallback, validated direct dialing, manual redirect checks, response and time bounds, suppressed bodies/traces, safe error categories and peer metrics.
- [X] T043 [US4] Wire positive --secret-sharing-remote-sync-period with 60s default through `pkg/controller/apis/config/types.go`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `pkg/controller/apis/config/v1alpha1/defaults.go` and `cmd/kube-controller-manager/app/options/options.go`. Run `make update`.
- [X] T044 [US4] Spread polls and retry recovery in `pkg/controller/secretsharing/remote.go`, connect to `pkg/controller/secretsharing/controller.go`, pin first success by status CAS before writing per data-model.md SecretImport.status.remoteExportUID, revalidate projections, retain on denial and attempt Release during cleanup.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T045 [P] Exercise independent gate changes, opt-out, policy unavailability, restart recovery and dormant protections in `test/integration/secretsharing/lifecycle_test.go`.
- [X] T046 [P] Measure both 4,100-namespace rotations in `test/e2e/auth/secretsharing_scale.go`, checking SC-001/002 latency, gaps, edits and restarts. Tune workers and throttling in `pkg/controller/secretsharing/controller.go` for at least 69 updates/s plus bookkeeping and repeat.
- [X] T047 Run `make update`, inspect generated changes, run focused Go unit and race suites across changed packages, integration and e2e suites and both cluster exercises in `specs/001-cross-namespace-secret-sharing/quickstart.md`. Verify SC-005 with live peers and no denied data.
- [X] T048 Record pilot evidence or pending external milestones separately in `specs/001-cross-namespace-secret-sharing/quickstart.md`. Track SC-004 daily distinct imports across midnight, support classifications, Hollin PR count, Corvel retirement and migration publications against SC-002–005.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3. US1 → US5. US3 + US5 → US4 → polish. Follow the phase order for serial delivery. US5 uses fixture statuses until live verification in T047. US2 and US5 can overlap after US1 with adoption event integration coordinated before T033.

Write each phase’s tests first, confirm the expected failures, implement in order and rerun that phase’s checks before advancing. In foundation run T003–T004 together, then T005–T006 before T007–T010. Complete T011–T013 before delivery work.

## Parallel examples by story

| Story | Independent work |
|---|---|
| US1 | T014 admission, T015 delivery and T016 workload tests |
| US2 | T024 policy and T025 continuity tests |
| US5 | T028–T030 contract tests, then T031 and T032 CLI changes |
| US3 | T034 consent and T035 collector tests |
| US4 | T038 server and T039 client tests |

## Implementation Strategy

Validate the local pull MVP through T023 with manifests and the gate off by default. Add registry migration and viewer tooling, then public bundles and peer polling. Keep incomplete modes unavailable. Run T045 and T046 on separate clusters before final verification. Treat pilot adoption as release evidence independent of automated checks.
