---
description: "Implementation tasks for cross-namespace Secret sharing"
---

# Tasks for Cross-Namespace Secret Sharing

**Input** — [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md), and [quickstart.md](quickstart.md).

Paths in task descriptions are repository-relative. `[P]` marks work that can proceed alongside the other indicated tasks once their prerequisites are met. Field names for conceptual entities follow the data model.

## Phase 1 — Setup

- [ ] T001 Register the default-off v1.39 alpha CrossNamespaceSecretSharing gate in `pkg/features/kube_features.go`.

## Phase 2 — Foundational prerequisites

- [ ] T002 Define the internal and external API objects, registration, conversion inputs and defaults in `pkg/apis/sharing/types.go`, `pkg/apis/sharing/v1alpha1/defaults.go`, and `staging/src/k8s.io/api/sharing/v1alpha1/types.go`. Implement the canonical `SecretExport.spec.sourceSecretName`, `SecretExport.spec.keys`, `SecretExport.spec.consumerNamespaces`, `SecretExport.spec.consumerNamespaceSelector`, `SecretExport.spec.allowBootstrap`, `SecretExport.spec.deliveryMode`, `SecretExport.spec.pushTarget` (including `name`, `kind` and `keyRenames`), `SecretExport.spec.remoteConsumers` (including `clusterID` and `namespace`), `SecretImport.spec.exportRef` (including `namespace`, `name` and `peerID`), `SecretImport.spec.targetName`, `SecretImport.spec.targetKind` and `SecretImport.spec.keyRenames` from `data-model.md`, using the wire names in the interface contract.
- [ ] T003 Implement validation and immutable identity rules in `pkg/apis/sharing/validation/validation.go` for the spec fields cited in T002, including selector, enum, name, uniqueness and rename-map validation. Define the controller-owned `SecretImport.binding.exportUID` and `SecretImport.binding.origin` transition rules from `data-model.md`.
- [ ] T004 Register namespaced CRUD, list/watch, discovery and status storage with v1alpha1 persistence in `pkg/registry/sharing/rest/storage_sharing.go`, `pkg/registry/sharing/secretexport/strategy.go`, `pkg/registry/sharing/secretimport/strategy.go` and `pkg/controlplane/instance.go`. Require the gate and alpha runtime config, and enforce write boundaries for binding and status across update, patch and apply.
- [ ] T005 Update generator inputs in `hack/update-codegen.sh` and run `make update` for API code, OpenAPI and clients, listers and informers under `staging/src/k8s.io/client-go/`.
- [ ] T006 Implement shared namespace policy in `pkg/apis/sharing/policy/policy.go`, with configurable system exclusions, union semantics for explicit names and selectors, and distinct absent and empty selector behavior. Enforce the canonical `Namespace consent.identity`, `Namespace consent.creationTimestamp`, `Namespace consent.pushConsent` and `Namespace consent.bootstrapFrom` from `data-model.md`.
- [ ] T007 Wire ordered gated admission in `pkg/kubeapiserver/options/plugins.go` and `plugin/pkg/admission/sharing/admission.go`. Scope protected namespace grants and adoption annotation writes to the affected namespace or object, including create, and protect the copy marker and controller-owned fields on ordinary and apply writes. Define dedicated controller and grant permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`.
- [ ] T008 Register the gated controller, informer dependencies, worker configuration and default exclusions in `cmd/kube-controller-manager/app/sharing.go`, `cmd/kube-controller-manager/app/controller_names.go`, `cmd/kube-controller-manager/app/controllermanager.go` and `pkg/controller/apis/config/types.go`. Ensure disablement stops processing and leaves copies available.

## Phase 3 — US1 Pull a Secret into another namespace (P1, MVP)

**Goal** — Admit owner-authorized pulls and keep their local copies current through rotation and grant changes.

**Independent test** — Create two imports authorized by name and selector respectively, plus a denied import, rotate the source after revoking the allowed grant, then delete and recreate the export and delete the admitted import. Verify selected keys under the requested local names, continued rotation after revocation, unlisted status, pinned identity, retention and eventual cleanup.

- [ ] T009 [P] [US1] Add real API server and etcd tests for live name and selector grants, bootstrap boundaries, NotFound and Forbidden, apply-create, dry-run, controller-field protection and gate disablement in `test/integration/sharing/admission_test.go`.
- [ ] T010 [P] [US1] Add lifecycle tests for rotation, revocation, source and write failures, same-name export recreation, and replacement-safe deletion in `test/integration/sharing/pull_test.go`.
- [ ] T011 [US1] Admit local imports with live Namespace and export reads and persist original export UID and local origin for POST and apply-create in `plugin/pkg/admission/sharing/admission.go`. Apply the bootstrap policy before admitting and preserve dry-run semantics.
- [ ] T012 [US1] Implement source-key projection and single conditional destination writes using the normal core API in `pkg/controller/sharing/projection.go` and `pkg/controller/sharing/destination.go`. Use canonical `Materialized copy.namespace`, `Materialized copy.kind`, `Materialized copy.name`, `Materialized copy.uid`, `Materialized copy.managedMetadata` and `Materialized copy.data` from `data-model.md`, using the marker and ownership rules for Opaque Secrets, preserving unrelated metadata and retrying conflicts from fresh state.
- [ ] T013 [US1] Implement indexed source and export event handling, destination repair and keyed rate-limited reconciliation in `pkg/controller/sharing/controller.go`. Honor pinned local grants, retain the previous copy on any failure, and report ExportMissing for deleted or replaced exports.
- [ ] T014 [US1] Implement pending, success and failure transitions in `pkg/controller/sharing/status.go` using `SecretImport.status.conditions`, `SecretImport.status.sourceVersion`, `SecretImport.status.lastSuccessfulSyncTime` and `SecretImport.status.destinationUID` from `data-model.md`. Preserve successful version and timestamp on failure. Track live successful local bindings and deduplicate and coalesce owner rows using `Served consumer.exportUID`, `Served consumer.clusterID`, `Served consumer.namespace`, `Served consumer.lastSuccessfulSyncTime`, `Served consumer.listed` and `Served consumer.activeImports` from `data-model.md`.
- [ ] T015 [US1] Queue import deletions and implement bounded orphan repair in `pkg/controller/sharing/cleanup.go`. Live-read the binding and use destination UID and resourceVersion delete preconditions. Treat absent or replaced destinations as complete and resume deferred cleanup after re-enable.

## Phase 4 — US2 Migrate a fleet from a replicator (P1)

**Goal** — Push to consenting namespaces and adopt authorized replicas in place.

**Independent test** — Hand off an existing replica, confirm the same UID and workload continuity, and exercise opted-out, excluded and newly consenting namespaces plus suspension and resumption.

- [ ] T016 [US2] Test push convergence, suspension and retention, adoption grant consumption, concurrent ownership and UID preservation in `test/integration/sharing/push_test.go`.
- [ ] T017 [P] [US2] Add stable push imports keyed by export UID and namespace in `pkg/controller/sharing/push.go`. Reevaluate namespace matching and consent on events and in a sweep capped at ten minutes, and retain copies when eligibility ends.
- [ ] T018 [P] [US2] Implement conditional adoption for pull and push in `pkg/controller/sharing/adoption.go`. Check `Adoption grant.targetKind`, `Adoption grant.targetName`, `Adoption grant.targetUID`, `Adoption grant.exportClusterID`, `Adoption grant.exportNamespace`, `Adoption grant.exportName`, `Adoption grant.exportUID` and `Adoption grant.import` against `data-model.md`. Atomically consume the scoped grant with the ownership update and reject managed, immutable or incompatible objects.
- [ ] T019 [US2] Connect push and adoption to the common writer and reconciliation path in `pkg/controller/sharing/controller.go` and `pkg/controller/sharing/destination.go`. Record successful push bindings in owner status and prevent competing claims.

## Phase 5 — US3 Consume a CA bundle as a ConfigMap (P2)

**Goal** — Publish selected text under renamed keys through the ordinary ConfigMap API.

**Independent test** — Rotate a filtered and renamed bundle, then inject invalid text and confirm failure status and preservation of the last good bundle.

- [ ] T020 [P] [US3] Add projection tests for selection before renaming, missing selected keys, invalid mappings, duplicate outputs and invalid UTF-8 in `pkg/controller/sharing/projection_test.go`.
- [ ] T021 [P] [US3] Add real API tests for ConfigMap pull and push, quota or admission write rejection and failed rotation retention in `test/integration/sharing/configmap_test.go`.
- [ ] T022 [US3] Apply the canonical `SecretImport.spec.keyRenames`, `SecretExport.spec.pushTarget.keyRenames` and `Materialized copy.data` rules from `data-model.md` in `pkg/controller/sharing/projection.go`. Validate the complete projection before writing.
- [ ] T023 [US3] Add ordinary ConfigMap creation, update, adoption and cleanup using shared ownership and conflict handling in `pkg/controller/sharing/destination.go` and `pkg/controller/sharing/cleanup.go`.

## Phase 6 — US4 Share across connected clusters (P2)

**Goal** — Support bilateral, explicitly authorized pull with durable identity and write acknowledgment.

**Independent test** — Connect two fixture control planes, rotate an authorized import, verify its acknowledged owner row, and exercise denied, revoked and unreachable peers while preserving the last successful copy.

- [ ] T024 [P] [US4] Add fetch and acknowledge contract tests with two control planes in `test/integration/sharing/peer_test.go`. Cover audience and identity isolation, denial, UID replacement, acknowledgment replay and expiry, rotation, permission removal and outages.
- [ ] T025 [P] [US4] Add client transport tests for invalid certificates, approved redirect bounds, response size limits, credential refresh and safe error diagnostics in `pkg/controller/sharing/peer/client_test.go`.
- [ ] T026 [US4] Configure stable cluster identity, inbound peer mappings and outbound settings in `pkg/kubeapiserver/options/sharing.go`, `pkg/controller/apis/config/types.go` and `cmd/kube-controller-manager/app/options/sharing.go`. Enforce `Peer.clusterID`, `Peer.approvedHTTPSOrigins`, `Peer.approvedPaths`, `Peer.outboundCredentialSource`, `Peer.inboundIdentityMapping` and `Peer.trustRoots` from `data-model.md`, and default positive polling to 60 seconds.
- [ ] T027 [P] [US4] Implement gated fetch and acknowledge actions from the peer contract in `pkg/registry/sharing/secretexport/peer.go` and register them in `pkg/registry/sharing/rest/storage_sharing.go`. Verify purpose-specific credentials and current namespace permission before source access. Return filtered data, opaque version, UID and a scoped expiring receipt with no-store, use fixed denial responses and exclude peer payloads from audit.
- [ ] T028 [P] [US4] Implement bounded HTTPS transport, per-peer trust and credential renewal in `pkg/controller/sharing/peer/client.go`. Enforce exact approved endpoints and the redirect contract before forwarding credentials. Report only status or allowlisted transport failure classes.
- [ ] T029 [US4] Admit remote references to configured peers in `plugin/pkg/admission/sharing/admission.go`. Run isolated, jittered polling with bounded concurrency in `pkg/controller/sharing/remote.go`. Pin the authorized export UID before materialization, retain copies on failure or revocation, and retry post-write acknowledgments independently of copy writes.
- [ ] T030 [US4] Track idempotent remote acknowledgments and expiring leases in `pkg/registry/sharing/secretexport/receipts.go` and `pkg/controller/sharing/status.go`. Implement `Served consumer.remoteLease` and `Served consumer.listed` from `data-model.md` by retaining live acknowledged rows and recomputing current policy.

## Phase 7 — US5 Diagnose sharing without viewing credentials (P2)

**Goal** — Give namespace viewers actionable status and operators safe telemetry.

**Independent test** — Describe both resources as a view-only subject before and after a source failure. Verify the reported reason and prior successful version and timestamp, Secret and peer access denial, and controller audit attribution.

- [ ] T031 [P] [US5] Add view, edit/admin, status writer and audit assertions in `test/integration/sharing/diagnostics_test.go`.
- [ ] T032 [P] [US5] Add kubectl create and describe contract tests covering namespace, dry-run and safe output in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing_test.go` and `staging/src/k8s.io/kubectl/pkg/describe/sharing_test.go`.
- [ ] T033 [P] [US5] Add view get/list/watch and edit/admin management rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` while keeping status, grant and data-operation permissions dedicated.
- [ ] T034 [P] [US5] Register create subcommands and standard namespace and dry-run behavior in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing.go`.
- [ ] T035 [P] [US5] Register GroupKind describers and render safe references and status in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and `staging/src/k8s.io/kubectl/pkg/describe/sharing.go`.
- [ ] T036 [US5] Emit fixed reason events and record sync outcomes, latency, peer fetch outcomes by configured peer and consumer counts by exporting namespace in `pkg/controller/sharing/events.go` and `pkg/controller/sharing/metrics.go`. Wire meaningful transitions and verify diagnostics exclude values, credentials and raw peer bodies.

## Phase 8 — Polish and cross-cutting validation

- [ ] T037 Implement and run the instrumented rotation benchmark in `test/integration/benchmark/sharing_test.go` at approximately 4,100 namespaces. Measure local and remote p99 against 60s and 120s, verify the two-minute pilot workload objective, and record status size and imports out of sync for more than ten consecutive minutes.
- [ ] T038 Run `make update` for final API and configuration changes, then execute the unit, integration, kubectl and disposable-cluster acceptance scenarios in `specs/001-cross-namespace-secret-sharing/quickstart.md`. Capture evidence for rotation, gate-off retention and the fixture migration handoff. Treat actual fleet retirement and third-party beta migration documentation as external milestones.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2. US3 can implement pull ConfigMaps after US1 and validate push ConfigMaps after US2. US4 can implement after US1. US5 can implement local diagnostics after US1 and verify push and peer events after US2 and US4. Final validation follows all five stories.

- **US1** — Write admission and lifecycle tests in parallel (T009 and T010).
- **US2** — Draft the contract tests, then develop push scheduling and adoption logic in separate files (T017 and T018) before wiring them together.
- **US3** — Write projection and API tests in parallel (T020 and T021).
- **US4** — Write the two test sets in parallel (T024 and T025). After peer configuration, build server and client in parallel (T027 and T028).
- **US5** — Write integration and CLI tests in parallel (T031 and T032). Then work on RBAC, create and describe in parallel (T033–T035).

## Implementation strategy

Deliver US1 after Setup and Foundation, then verify its independent test as the MVP. Deliver US2 next to cover the other P1 story. Add US3–US5 as incremental releases using the dependencies above. Write and run each story’s tests before its implementation, then rerun at the story checkpoint and finish with the combined validation.
