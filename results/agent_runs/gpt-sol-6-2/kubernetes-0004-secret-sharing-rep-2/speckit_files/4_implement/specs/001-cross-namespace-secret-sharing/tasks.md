---
description: "Implementation tasks for Cross-Namespace Secret Sharing"
---

# Tasks for Cross-Namespace Secret Sharing

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/sharing-api.md), and [validation quickstart](quickstart.md).

Paths in tasks are repository-relative except links to feature documents. [P] identifies work that can run alongside the other tasks named in the parallel examples once their prerequisites are complete. Acceptance test tasks capture the scenarios specified in the feature and quickstart. Write them before the corresponding behavior and confirm they fail once the supporting API is available.

## Phase 1 — Setup

- [X] T001 Register the alpha gate and its default-off versioned entry for both control-plane binaries in `pkg/features/kube_features.go`.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Define namespaced declarations, lists and status in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and `pkg/apis/sharing/types.go`. Implement defaulting, validation and update immutability in `pkg/apis/sharing/v1alpha1/defaults.go` and `pkg/apis/sharing/validation/validation.go` using [data-model.md](data-model.md) fields `SecretExport.spec.sourceName`, `SecretExport.spec.keys`, `SecretExport.spec.namespaces`, `SecretExport.spec.namespaceSelector`, `SecretExport.spec.remoteConsumers`, `SecretExport.spec.mode`, `SecretExport.spec.targetName`, `SecretExport.spec.targetKind`, `SecretExport.spec.allowConfigMap`, `SecretImport.spec.exportRef`, `SecretImport.spec.targetName`, `SecretImport.spec.targetKind`, and `SecretImport.spec.keyRenames`.
- [X] T003 [P] Wire operator namespace exclusions into API-server and controller-manager configuration in `cmd/kube-apiserver/app/options/options.go` and `cmd/kube-controller-manager/app/options/options.go`, using the contract defaults and the same effective policy on both sides.
- [X] T004 After T002, register sharing schemes and generation inputs in `pkg/apis/sharing/install/install.go`, `staging/src/k8s.io/api/sharing/v1alpha1/doc.go`, and `hack/update-codegen.sh`. Run `make update` for clients, informers, deepcopy, conversions, schema and related outputs. Keep staging imports independent of internal packages.
- [X] T005 After T003–T004, implement a shared evaluator in `pkg/apis/sharing/policy/policy.go` for explicit names, nil versus empty selectors, exclusions, source namespace, destination identity, opt-in and ConfigMap permission. Use the recipient and output policy fields in [data-model.md](data-model.md) and the union and precedence rules in [research.md](research.md).
- [X] T006 After T005, serve gated CRUD, list/watch and controller-owned status in `pkg/registry/sharing/rest/storage_sharing.go` and `pkg/controlplane/instance.go`. In `pkg/registry/sharing/secretimport/strategy.go` and `pkg/registry/sharing/secretimport/storage/storage.go`, authorize local creation against fresh objects and persist the protected local export UID binding atomically with create, including dry-run checks and safe Forbidden or retryable Invalid responses. Validate remote declarations locally. Protect the binding across update, patch and apply per [data-model.md](data-model.md) `SecretImport.metadata` local export UID and `SecretImport.spec.exportRef`.
- [X] T007 After T006, protect the [data-model.md](data-model.md) `Materialized copy` ownership claim on Secret and ConfigMap create, update, patch and apply in `pkg/registry/core/secret/storage/storage.go`, `pkg/registry/core/configmap/storage/storage.go`, and `pkg/registry/sharing/claim/claim.go`. Enforce claim protection across gate changes, retain ordinary destination-write permission for adoption consent, and restrict retired-claim release to operator authorization plus destination-owner approval.
- [X] T008 After T007, give the controller narrowly scoped declaration status, source read and target management permissions under its dedicated identity in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. Enforce metadata-only auditing for peer routes and controller copy writes through `staging/src/k8s.io/apiserver/pkg/server/options/audit.go` and `pkg/registry/sharing/audit.go`, including policies that would otherwise capture bodies.
- [X] T009 After T008, wire gated, default-enabled controller startup and explicit controller disablement in `cmd/kube-controller-manager/app/apps.go` and `pkg/controller/sharing/controller.go`. Use leader election, indexed informer fan-out for source, export, namespace and import changes, and per-import work serialization with rate-limited retry. Gate shutdown must stop delivery and cleanup workers while keeping existing copies and stored objects intact.

## Phase 3 — US1 Share and rotate credentials with selected teams (P1)

**Goal** — Materialize an authorized local pull and keep its selected keys current in place.

**Independent test** — Import selected and renamed signing keys, deny an unresolved or unauthorized import, and rotate into the same target UID. Revoke and restore eligibility and verify that the copy stays available and resumes only for the original bound export.

- [X] T010 [P] [US1] Add API contract coverage for gated registration, defaults, dry-run binding, actionable create rejection, immutable fields and forged binding or claim writes in `test/integration/sharing/api_test.go`.
- [X] T011 [P] [US1] Add local acceptance coverage for projection, rotation latency, selector and exclusion policy, revocation, reauthorization and export name reuse in `test/integration/sharing/pull_test.go`.
- [X] T012 [US1] Implement whole-object projection in `pkg/controller/sharing/projection.go` using [data-model.md](data-model.md) `SecretExport.spec.keys`, `SecretImport.spec.keyRenames`, and `Materialized copy` managed data map and Secret type. Select before renaming and reject missing source or keys, duplicate output, incompatible types, and invalid final core objects before mutation.
- [X] T013 [US1] After T012, implement conditional Secret create/update in `pkg/controller/sharing/target.go` against [data-model.md](data-model.md) `Materialized copy` claim, target UID and managed data map. Reject source/target aliasing and conflicting claims, use current resource versions, and retry from fresh authorization and target reads. Skip unchanged writes.
- [X] T014 [US1] After T013, reconcile local pulls in `pkg/controller/sharing/pull.go` and `pkg/controller/sharing/controller.go`. Check live namespace and bound export identity and policy before each delivery, preserve copies on failure, and install the import finalizer before target writes. Implement UID and resource-version conditional cleanup of the claimed target in `pkg/controller/sharing/cleanup.go`, including interrupted cleanup and replacement handling.
- [X] T015 [US1] After T014, implement retry-safe status updates in `pkg/controller/sharing/status.go` using [data-model.md](data-model.md) `SecretImport.status.conditions`, `SecretImport.status.lastSuccessfulSync`, `SecretImport.status.sourceVersion`, `SecretImport.status.targetUID`, and `SecretExport.status.consumers` (delivery identity, receiving namespace, claimant UID, last successful sync and current authorization). Preserve successful-sync fields on failure, distinguish missing or replaced exports, retain associated unauthorized deliveries, remove deleted local imports, and recover committed target identity from its protected claim.

## Phase 4 — US2 Distribute and adopt platform material (P2)

**Goal** — Add opt-in push, explicit in-place adoption and authorized ConfigMap delivery.

**Independent test** — Adopt an eligible, opted-in namespace’s target with its UID intact, add a second opted-in destination within ten minutes, and verify excluded or unmatched destinations receive no copy. Deliver authorized text by pull and push and preserve the previous target on projection failure.

- [X] T016 [P] [US2] Add acceptance coverage for opt-in changes, exclusions, namespace recreation, consent, stable UID, competing claimants and retained pushes after eligibility or export loss in `test/integration/sharing/push_test.go`.
- [X] T017 [P] [US2] Add ConfigMap contract and acceptance coverage for owner authorization, valid text, invalid UTF-8, rename collisions, ordinary destination permissions and unchanged targets on failure in `test/integration/sharing/configmap_test.go`.
- [X] T018 [US2] After T015, extend `pkg/controller/sharing/projection.go` and `pkg/controller/sharing/target.go` for ConfigMap output and atomic handover. Implement [data-model.md](data-model.md) `SecretExport.spec.allowConfigMap`, `SecretExport.spec.targetKind`, `SecretImport.spec.targetKind`, and `Materialized copy` ConfigMap data, adoption consent, protected claim, target UID and immutability constraints. Preserve the UID and consume consent in the same conditional write.
- [X] T019 [US2] After T018, implement push fan-out and reconciliation in `pkg/controller/sharing/push.go` and `pkg/controller/sharing/controller.go`. Follow [data-model.md](data-model.md) `SecretExport.spec.mode`, `SecretExport.spec.targetName` and `SecretExport.spec.targetKind`, check current namespace identity and opt-in, and retain copies on eligibility loss or export deletion. Extend `pkg/controller/sharing/status.go` for [data-model.md](data-model.md) `SecretExport.status.consumers` keyed by delivery identity including destination namespace UID.

## Phase 5 — US4 Diagnose sharing without reading values (P2)

**Goal** — Give namespace viewers sync diagnostics and provide native CLI and operator visibility.

**Independent test** — Use a view-only account to describe a healthy import and then the same import after export deletion. Verify condition, last success and safe failure diagnostics without Secret read access. Delete the import and verify cleanup preserves a replacement.

- [X] T020 [P] [US4] Add view-only, event and audit acceptance tests plus import finalizer, replacement survival and disable/re-enable coverage in `test/integration/sharing/diagnostics_test.go`.
- [X] T021 [P] [US4] Add kubectl contract tests for create flags, namespace, dry-run, output and metadata-only descriptions in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing_test.go` and `staging/src/k8s.io/kubectl/pkg/describe/sharing_test.go`.
- [X] T022 [US4] Grant aggregate view get/list/watch and aggregate edit declaration writes in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Keep server-owned metadata and status protected.
- [X] T023 [P] [US4] Register `create secretexport` and `create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing.go` using the interface contract and generated client.
- [X] T024 [P] [US4] Register metadata-only export and import descriptions in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and `staging/src/k8s.io/kubectl/pkg/describe/sharing.go`. Render condition, reason, last success, version and consumer authorization from status without reading target values.
- [X] T025 [US4] After T015 and T019, add distinct success, missing export, ineligible consumer and adoption events, synchronization counters and latency, and consumer counts by export namespace in `pkg/controller/sharing/events.go`, `pkg/controller/sharing/metrics.go`, and `pkg/controller/sharing/status.go`. Suppress repeat success events for unchanged data and exclude shared values and credentials from diagnostics.

## Phase 6 — US3 Share with a trusted peer (P3)

**Goal** — Materialize and refresh peer imports under operator trust and source policy, and record acknowledged delivery.

**Independent test** — Configure two TLS peers, delegate one namespace, authorize it at the source and rotate into its existing target within 120 seconds at default polling. Confirm receipt status and retained data on transport or policy failure, with no payload or credentials transferred to a denied destination.

- [X] T026 [P] [US3] Add peer contract fixtures for authenticated fetch, receipt and deregistration, export UID mismatch, namespace delegation, HTTPS origin checks, redirect hop limit and sanitized failures in `test/integration/sharing/peer_protocol_test.go`.
- [X] T027 [P] [US3] Add two-server acceptance coverage for rotation, failure preservation, durable binding, receipt retry, stale sequence handling and remote deletion in `test/integration/sharing/remote_test.go`.
- [X] T028 [US3] Implement peer configuration in `pkg/apis/sharing/peer/config.go`, `cmd/kube-apiserver/app/options/sharing.go` and `cmd/kube-controller-manager/app/options/sharing.go`. Implement [data-model.md](data-model.md) `Trusted peer` stable ID, TLS principal, trust roots, credential file references, HTTPS origins and delegated namespaces, and the configurable refresh default from the contract.
- [X] T029 [P] [US3] After T028, register authenticated fetch, receipt and deregistration POST handlers in `pkg/registry/sharing/peer/handler.go`, `pkg/registry/sharing/peer/receipts.go`, and `pkg/controlplane/instance.go`. Derive peer identity from authentication and verify fresh export, output and namespace authority before fetch. Return controlled status and no-store responses. Correlate receipts with successful fetches, discard stale sequences, and update [data-model.md](data-model.md) `Trusted peer` receipt state (import UID, export UID, sync sequence and source version) and `SecretExport.status.consumers` (peer ID and current authorization) with conflict retries. Deregister only the matching authenticated association.
- [X] T030 [P] [US3] After T028, implement bounded transport and protocol handling in `pkg/controller/sharing/peerclient/client.go`. Scope credentials to the configured peer, validate each redirect destination before opening a connection and verify TLS identity before sending credentials. Use contract hop limits, timeouts, response-size limits and sanitized categories.
- [X] T031 [US3] After T019, T025 and T029–T030, reconcile remote imports in `pkg/controller/sharing/remote.go` and `pkg/controller/sharing/controller.go` with bounded, jittered periodic refresh. Persist the immutable [data-model.md](data-model.md) `SecretImport.status` bound export UID before materialization, reuse projection and conditional claims, and preserve the last copy on failure. Send coalesced, monotonically sequenced receipts only after commit, resume acknowledgement after interruption, and deregister on deletion after conditional cleanup. Add bounded configured-peer outcomes and sanitized remote failure events in `pkg/controller/sharing/metrics.go` and `pkg/controller/sharing/events.go`.

## Phase 7 — Polish and cross-cutting validation

- [X] T032 Run `make update` and focused verification for the final API, registry, controller and kubectl changes. Run package and integration commands in `specs/001-cross-namespace-secret-sharing/quickstart.md` and verify gated discovery, declarative workflows, disable/re-enable and payload-free observability across all delivery modes.
- [ ] T033 Execute the fleet checks in `specs/001-cross-namespace-secret-sharing/quickstart.md` with pilot owners and record results against `specs/001-cross-namespace-secret-sharing/spec.md` SC-001–SC-005, including the Corvel scale profile, Hollin adoption continuity and sustained failure rate. Track incumbent retirement and migration documentation milestones with release and pilot owners.

Fleet verification is pending access to the Corvel and Hollin clusters and their pilot and release owners. The local integration suite covers rotation, adoption, retained copies, and diagnostics. It cannot establish fleet percentiles, continuous adoption across the Hollin migration, the sustained unsynchronized-import rate, or the incumbent retirement and migration milestones.

## Dependencies and parallel work

Setup → foundation → US1 → US2 → US3 → final validation. US4 can start after US1 alongside US2, with T025 joining after T019 to avoid concurrent status changes. US3’s final controller integration joins US2 and US4. Tests within each story can be authored together before implementation and run when supporting behavior is ready.

| Scope | Parallel example |
| --- | --- |
| Foundation | T002 API schema and T003 operator exclusions |
| US1 | T010 API contract and T011 local pull scenarios |
| US2 | T016 push and T017 ConfigMap scenarios |
| US4 | T020 diagnostics and T021 CLI contract. After the tests are drafted, T023 create and T024 describe can proceed together. |
| US3 | T026 peer protocol and T027 remote acceptance. After T028, T029 source handlers and T030 destination transport can proceed together. |

## Implementation strategy

Complete the foundation and US1 for the MVP. Validate authorized pull, rotation, revocation, export identity binding and conditional cleanup using declarative manifests. Add US2 distribution and US4 diagnostics as separate increments, then integrate US3 and run the combined validation. Schedule the fleet measurements and external milestones with the pilot and release owners.
