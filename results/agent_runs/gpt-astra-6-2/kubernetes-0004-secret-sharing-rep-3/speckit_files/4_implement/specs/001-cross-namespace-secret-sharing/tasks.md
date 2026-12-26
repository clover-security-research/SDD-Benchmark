---
description: "Implementation tasks for Cross-Namespace Secret Sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [contracts](contracts/sharing.md) and [quickstart](quickstart.md). Paths below are relative to the repository root. Within each phase, [P] marks work that can proceed alongside the other indicated tasks. Write story tests first and confirm the expected failure before implementing the behavior.

## Phase 1: Setup

- [X] T001 Register the default-off alpha gate in `pkg/features/kube_features.go` and expose it to both control-plane binaries using the repository’s versioned gate conventions.
- [X] T002 Set up the sharing group packages and registration in `staging/src/k8s.io/api/sharing/v1alpha1/register.go`, `pkg/apis/sharing/register.go` and `pkg/apis/sharing/install/install.go`, following the certificates group and applying `hack/boilerplate/boilerplate.go.txt` to new Go sources.

## Phase 2: Foundational prerequisites

- [X] T003 Define versioned and internal resources, lists, status types and generator annotations in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and `pkg/apis/sharing/types.go`. Use namespaced ObjectMeta and TypeMeta and model every field in [data-model.md](data-model.md).
- [X] T004 Implement export defaulting, conversion and validation in `pkg/apis/sharing/v1alpha1/defaults.go` and `pkg/apis/sharing/validation/validation.go` per `data-model.md` `SecretExport.spec.secretName`, `data-model.md` `SecretExport.spec.keys`, `data-model.md` `SecretExport.spec.consumerNamespaces`, `data-model.md` `SecretExport.spec.namespaceSelector`, `data-model.md` `SecretExport.spec.bootstrapNamespaces`, `data-model.md` `SecretExport.spec.remoteConsumers`, `data-model.md` `SecretExport.spec.remoteConsumers.clusterID`, `data-model.md` `SecretExport.spec.remoteConsumers.namespace`, `data-model.md` `SecretExport.spec.configMapKeys`, `data-model.md` `SecretExport.spec.mode`, `data-model.md` `SecretExport.spec.targetName`, `data-model.md` `SecretExport.spec.targetKind`, `data-model.md` `SecretExport.spec.keyMapping`.
- [X] T005 Implement import defaulting and validation in `pkg/apis/sharing/v1alpha1/defaults.go` and `pkg/apis/sharing/validation/validation.go` per `data-model.md` `SecretImport.spec.exportRef.namespace`, `data-model.md` `SecretImport.spec.exportRef.name`, `data-model.md` `SecretImport.spec.targetName`, `data-model.md` `SecretImport.spec.targetKind`, `data-model.md` `SecretImport.spec.keyMapping`, `data-model.md` `SecretImport.spec.peer`, `data-model.md` `SecretImport.spec.peer.clusterID`, `data-model.md` `SecretImport.spec.peer.server`, `data-model.md` `SecretImport.spec.peer.caBundle`, `data-model.md` `SecretImport.spec.binding.namespaceUID`, `data-model.md` `SecretImport.spec.binding.exportUID`. Enforce immutable identity across updates and distinguish server-owned fields from client inputs.
- [X] T006 Wire group/version registration, generator inputs, conversion and OpenAPI into the existing built-in API pipeline following `pkg/apis/certificates/install/install.go`. Run `make update` through `Makefile` and verify typed clients, listers, informers, apply configurations, schemas, serialization and round-trip defaults.
- [X] T007 Implement namespaced generic CRUD/watch stores and main/status field isolation in `pkg/registry/sharing/secretexport/storage/storage.go` and `pkg/registry/sharing/secretimport/storage/storage.go`; install gated discovery, storage encoding and version priority through `pkg/registry/sharing/rest/storage_sharing.go` and `pkg/controlplane/instance.go`. Keep authorization-dependent operations closed until their checks are installed.
- [X] T008 [P] Add gated view/edit and dedicated controller permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go` per contracts/sharing.md, including status isolation and separate peer grants.
- [X] T009 [P] Wire shared operator settings for exclusions and protected namespace metadata into `cmd/kube-apiserver/app/options/options.go` and `pkg/controller/apis/config/types.go`, its staged version and controller-manager options/defaults. Use the contract defaults and validate configuration consistently.

## Phase 3: US1 — Rotate a team credential once (P1, MVP)

**Goal and independent test** — Publish one key of a two-key Secret and rotate it under the consumer’s existing local name. Delist the namespace and verify that only the existing binding continues. Delete and recreate the export, verify ExportMissing and retained data, then delete the import and verify cleanup.

- [X] T010 [P] [US1] Cover admission, dry-run, Secret read permission, protected metadata, absent/empty selectors, explicit exclusions, and bootstrap immediately before and at expiry in `test/integration/secretsharing/admission_test.go`.
- [X] T011 [P] [US1] Exercise rotation, delisting, UID reuse, atomic projection failure, conflicting claims, cleanup races and restart after partial writes in `test/integration/secretsharing/local_test.go`.
- [X] T012 [P] [US1] Test create command registration, repeated flags, namespaced output and client/server dry-run in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing_test.go`.
- [X] T013 [US1] Protect configured selector keys and bootstrap annotation on namespace create/update/patch in `plugin/pkg/admission/secretsharing/admission.go`; register and configure the plugin in `pkg/kubeapiserver/options/plugins.go`. Require operator-authorized changes and reject untrusted selector evidence.
- [X] T014 [US1] Authorize publication creation/policy changes via caller get on the source Secret. In `plugin/pkg/admission/secretsharing/admission.go` use authoritative export/namespace reads for local import creation, stamp both UIDs, and validate final mutated objects, mapping changes and dry-runs. Implement owner-granted bootstrap and selector/name union per data-model.md; return actionable field or authorization errors before persistence.
- [X] T015 [US1] Build whole-Secret filtering, renaming, type preservation and final payload validation in `pkg/controller/secretsharing/projection.go`; reject missing keys and collisions including unmapped names.
- [X] T016 [US1] Implement conditional target creation/update and finalizer cleanup in `pkg/controller/secretsharing/target.go` per `data-model.md` Target (managed-by label, binding/export/namespace UID annotations and import controller owner reference). Confirm full projection, preserve unrelated metadata, handle immutable/foreign targets and retry safely using UID/resourceVersion preconditions.
- [X] T017 [US1] Implement indexed informer fan-out and rate-limited per-binding workers in `pkg/controller/secretsharing/controller.go`; enqueue source, policy, namespace and target changes, verify live binding identities before delivery, retain targets across delisting/export loss, suppress unchanged writes and resweep every ten minutes.
- [X] T018 [US1] Persist delivery outcomes and coalesce exporter status updates in `pkg/controller/secretsharing/status.go` per `data-model.md` `SecretImport.status.conditions`, `data-model.md` `SecretImport.status.conditions.status`, `data-model.md` `SecretImport.status.conditions.reason`, `data-model.md` `SecretImport.status.conditions.message`, `data-model.md` `SecretImport.status.conditions.observedGeneration`, `data-model.md` `SecretImport.status.conditions.lastTransitionTime`, `data-model.md` `SecretImport.status.lastSyncTime`, `data-model.md` `SecretImport.status.sourceResourceVersion`, `data-model.md` `SecretImport.status.targetUID` and `data-model.md` `SecretExport.status.consumers`, `data-model.md` `SecretExport.status.consumers.clusterID`, `data-model.md` `SecretExport.status.consumers.namespace`, `data-model.md` `SecretExport.status.consumers.lastSyncTime`, `data-model.md` `SecretExport.status.consumers.listed`. Include binding identity and target name/kind, recompute local recipients and preserve successful fields on failure.
- [X] T019 [US1] Register the default-on-when-gated descriptor and dedicated client identity in `cmd/kube-controller-manager/app/secretsharing.go` and `cmd/kube-controller-manager/names/controller_names.go`; support independent controller disablement, gated startup and resume.
- [X] T020 [US1] Register both create commands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and implement typed construction, printers and dry-run in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing.go` according to contracts/sharing.md.

## Phase 4: US2 — Migrate a registry credential in place (P1)

**Goal and independent test** — Watch a pilot pull Secret and continuously pull an image during adoption. Require uninterrupted pulls and stable UID. Add a matching opted-in namespace and check delivery within ten minutes.

- [X] T021 [P] [US2] Test opt-in, exclusions, loss of eligibility, claim release/resumption and incompatible or competing adoption in `test/integration/secretsharing/push_test.go`.
- [X] T022 [P] [US2] Exercise same-name adoption with continuous image pulls, UID watch and new namespace delivery in `test/e2e/auth/secretsharing_push.go`.
- [X] T023 [US2] Implement consent-checked in-place adoption in `pkg/controller/secretsharing/target.go` for pull and push. Check export UID consent, kind/type, current claim and controller owner on the same conditional write, consume consent and emit Adopted after success.
- [X] T024 [US2] Reconcile push destinations in `pkg/controller/secretsharing/push.go` and wire namespace/export events into `pkg/controller/secretsharing/controller.go`. Recheck eligibility, exclusions and opt-in before writing; retain data and conditionally release inactive claims, with no cross-namespace owner reference. Publish per-destination status.

## Phase 5: US3 — Use a team CA bundle (P2)

**Goal and independent test** — Rotate a public certificate and read the complete approved bundle under the collector’s renamed ConfigMap key in both distribution modes.

- [X] T025 [P] [US3] Cover consent withdrawal, invalid UTF-8, mapping collisions and preservation of the previous complete target and successful status in `pkg/controller/secretsharing/configmap_test.go`.
- [X] T026 [P] [US3] Verify pull and push ConfigMap delivery and rotation through the real API in `test/integration/secretsharing/bundle_test.go`.
- [X] T027 [US3] Extend `pkg/controller/secretsharing/projection.go` and `pkg/controller/secretsharing/target.go` to require owner approval for every selected source key before renaming, validate UTF-8 and replace ConfigMap data atomically with the shared ownership and cleanup checks.

## Phase 6: US4 — Share a regional credential (P2)

**Goal and independent test** — Connect two clusters, rotate a granted key, interrupt connectivity and confirm the previous copy remains usable. Restore connectivity and verify recovery, then revoke the exact remote grant.

- [X] T028 [P] [US4] Test data/receipt RBAC, exact peer grants, stale or mismatched receipts, deletion and offline inventory recovery in `test/integration/secretsharing/peer_test.go`.
- [X] T029 [P] [US4] Use fake clocks and transports to cover offline admission, endpoint/trust mismatch, redirect bounds, peer credential isolation, timeout, denial, export replacement and retry in `pkg/controller/secretsharing/peer_test.go`.
- [X] T030 [US4] Load operator-owned peer identity and transport configuration through `cmd/kube-apiserver/app/options/options.go` and `pkg/controller/apis/config/types.go` and versioned options. Implement `data-model.md` Peer (unique clusterID, authenticated inbound principal, approved HTTPS endpoints, trust anchors and scoped outbound credentials); validate import references locally in `plugin/pkg/admission/secretsharing/admission.go` without contacting the peer.
- [X] T031 [US4] Implement and register data GET and create-only receipt handlers in `pkg/registry/sharing/secretexport/storage/peer.go` and `pkg/registry/sharing/rest/storage_sharing.go` per contracts/sharing.md. Enforce separate RBAC and principal/grant checks each time, filter payloads, disable caching and persist identity-checked idempotent receipts with stale-update rejection.
- [X] T032 [US4] Implement scoped per-peer transports, pre-redirect checks, configured refresh interval, staggered polling, timeouts and bounded backoff in `pkg/controller/secretsharing/peer.go`. Pin remote export UID on first successful fetch per `data-model.md` SecretImport.status, recheck representation consent and classify failures without retaining response text.
- [X] T033 [US4] Integrate remote writes and publisher acknowledgments in `pkg/controller/secretsharing/receipt.go` and `pkg/controller/secretsharing/controller.go`. Send receipts after confirmed writes, independently retry deletion receipts and reconcile active inventory on reconnect; project last confirmed remote delivery into exporter status.

## Phase 7: US5 — Diagnose a stale copy (P2)

**Goal and independent test** — Describe healthy and failing imports as a namespace viewer. Identify the last successful version/time and failure reason and confirm denial of Secret and peer payload access.

- [X] T034 [P] [US5] Verify describe for healthy, pending and failed imports using view-readable resources in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`.
- [X] T035 [P] [US5] Exercise edit/view/controller/peer RBAC, safe bounded failure text, event transitions and synthetic-value omission from telemetry in `test/integration/secretsharing/diagnostics_test.go`.
- [X] T036 [US5] Register and implement the import GroupKind describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with reference, conditions, successful time/version and events.
- [X] T037 [US5] Unify safe reason/message and transition event reporting in `pkg/controller/secretsharing/status.go`; distinguish HTTP, connection and TLS failures, cap diagnostic text at 512 bytes, preserve prior successes and rate-limit repeated events per contracts/sharing.md.
- [X] T038 [US5] Register and instrument sync counts, latency, per-peer fetch outcomes and per-exporting-namespace consumer gauges in `pkg/controller/secretsharing/metrics.go`; bound label values and remove stale gauges. Configure Metadata-level audit rules for payload-bearing operations before broader rules in `cluster/gce/gci/configure-helper.sh` and verify attribution to the controller identity.

## Phase 8: Polish and cross-cutting validation

- [X] T039 [P] Exercise disabled discovery, independent controller disablement, gate rollback, retained targets and re-enable recovery in `test/integration/secretsharing/gate_test.go`.
- [X] T040 [P] Build the real-write 4,100-namespace pilot in `test/integration/secretsharing/scale_test.go` with a concurrent reader, long recipient names and actual etcd request limits. Measure status size, queue delay and throttling; tune coalescing, worker and client budgets in `pkg/controller/secretsharing/controller.go` until the plan and quickstart latency, availability and unsynced thresholds pass.
- [X] T041 Run `make update` and the focused unit, staged CLI and integration suites plus both cluster scenarios in `specs/001-cross-namespace-secret-sharing/quickstart.md`. Record measured local p99, slowest local/peer delivery, failed pulls, UID changes and continuous unsynced intervals against spec.md SC-001–SC-005; distinguish pilot evidence from partner-owned retirement and beta migration milestones.

## Dependencies and parallel execution

Setup → Foundation → US1 (local MVP). US1 supplies the ownership, projection and status paths used by US2, US3 and US4. Validate US3 push after US2. US5 describe can start against US1 status; complete remote diagnostics after US4. All stories feed Phase 8. Serialize edits to shared controller and projection files.

| Story | Parallel example |
|---|---|
| US1 | T010 admission, T011 reconciliation and T012 CLI fixtures |
| US2 | T021 control-plane tests and T022 workload handover |
| US3 | T025 projection tests and T026 API scenarios |
| US4 | T028 subresource tests and T029 transport tests |
| US5 | T034 CLI tests and T035 authorization/telemetry tests |

## Implementation strategy

Validate local pull independently after US1. Deliver push migration next, then approved ConfigMaps, peer delivery and viewer diagnostics. Use each phase’s independent test as its checkpoint. Complete rollback, two-cluster recovery and fleet-scale validation before the alpha pilot.
