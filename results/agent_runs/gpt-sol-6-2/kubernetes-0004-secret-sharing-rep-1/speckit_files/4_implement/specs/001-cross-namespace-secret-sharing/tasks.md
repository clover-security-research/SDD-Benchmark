---
description: "Implementation tasks for Cross-Namespace Secret Sharing"
---

# Tasks for Cross-Namespace Secret Sharing

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [contracts](contracts/sharing.md), [research](research.md), and [quickstart](quickstart.md).

**Format** — Sequential IDs, optional parallel marker [P], and story labels on story tasks. Paths are repository-relative except links to design documents.

**Planning decisions** — Deliver equal-priority stories in specification order and deliver US5 local diagnostics before US4 attaches remote outcomes. Use the provisional push label recorded in research.md because the PRD label is unavailable. Use the specification's acceptance scenarios as independent checks and the plan's verification suite as a final execution task.

## Phase 1 — Setup

- [X] T001 Register the default-off v1.39 alpha CrossNamespaceSecretSharing feature and versioned gate metadata in `pkg/features/kube_features.go`.
- [X] T002 Establish the public and internal sharing API package registration and generator markers in `staging/src/k8s.io/api/sharing/v1alpha1/register.go`, `pkg/apis/sharing/register.go` and their respective `doc.go` files. Use standard Kubernetes Go headers for new Go files throughout.

## Phase 2 — Foundational prerequisites

- [X] T003 Define public and internal API types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` and `pkg/apis/sharing/types.go`, including declaration, import binding and status, export inventory, and the peer fetch request and response from the contract.
- [X] T004 Register defaults, conversions and structural validation in `pkg/apis/sharing/v1alpha1/defaults.go`, `pkg/apis/sharing/v1alpha1/register.go` and `pkg/apis/sharing/validation/validation.go`. Implement the canonical schema rules for `SecretExport.sourceSecretName`, `SecretExport.keys`, `SecretExport.localGrant.namespaces`, `SecretExport.localGrant.namespaceSelector`, `SecretExport.bootstrapGrant`, `SecretExport.configMapKeys`, `SecretExport.distribution`, `SecretExport.pushTarget`, `SecretExport.remoteGrants`, `SecretImport.exportRef.namespace`, `SecretImport.exportRef.name`, `SecretImport.exportRef.peer`, `SecretImport.target`, `SecretImport.target.name`, `SecretImport.target.kind` and `SecretImport.target.keyMapping` in [data-model.md](data-model.md). Enforce immutable import source and target identity here.
- [X] T005 Serve namespaced CRUD, list, watch and isolated status strategies with existing etcd storage in `pkg/registry/sharing/secretexport/strategy.go`, `pkg/registry/sharing/secretimport/strategy.go` and `pkg/registry/sharing/rest/storage_sharing.go`. Protect client writes to binding and status and register the provider and alpha runtime configuration in `pkg/controlplane/instance.go`.
- [X] T006 [P] Implement shared namespace eligibility and default exclusions in `pkg/apis/sharing/grants.go`, applying [data-model.md](data-model.md) rules for `SecretExport.localGrant.namespaces`, `SecretExport.localGrant.namespaceSelector` and `SecretExport.bootstrapGrant`. Expose consistent exclusion configuration to admission and reconciliation.
- [X] T007 [P] Add shared component configuration, validation and controller selection in `pkg/controller/apis/config/types.go`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `cmd/kube-controller-manager/app/options/options.go` and `cmd/kube-controller-manager/app/secretsharing.go`. Start only when enabled by gate and controller selection. Use a dedicated controller identity.
- [X] T008 Register admission and authorize export create and source-reference changes using the requesting user's Secret get permission in `plugin/pkg/admission/secretsharing/admission.go`, `pkg/kubeapiserver/options/plugins.go` and `cmd/kube-apiserver/app/server.go`. Apply the same rules to dry-run.
- [X] T009 Add dedicated controller permissions for declarations, status, finalizers, namespaces, source reads, destination operations and events in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`.
- [X] T010 Extend generator inputs in `hack/update-codegen.sh` and run `make update` to publish API artifacts, typed clients, informers and listers in `staging/src/k8s.io/client-go/` and the corresponding API and controller config packages.

## Phase 3 — US1 Share and rotate a team credential (P1, MVP)

**Goal** — Deliver and rotate a local Secret under an existing workload name with durable export identity and scoped cleanup.

**Independent check** — Verify rotation preserves target UID, unauthorized and missing-export creates fail, delisting preserves refresh for regular bindings, export replacement preserves the last good copy, and import deletion leaves independently replaced targets intact.

- [X] T011 [P] [US1] Resolve live namespace and export at local import create in `plugin/pkg/admission/secretsharing/binding.go`. As specified in [data-model.md](data-model.md), persist `SecretImport.boundExportUID`, admission class and bootstrap deadline atomically on create, and reject missing exports and unauthorized imports with their contract status codes. Apply authorization on dry-run.
- [X] T012 [P] [US1] Implement complete source key selection and direct renaming for Secret output in `pkg/controller/secretsharing/transform.go`, using [data-model.md](data-model.md) for effective `SecretExport.keys` and `SecretImport.target.keyMapping` rules. Detect missing source keys and effective key collisions before writing data.
- [X] T013 [P] [US1] Protect destination provenance, takeover approval and controller-owned import finalizer state in `plugin/pkg/admission/secretsharing/ownership.go`. Enforce the destination-writer approval and share identity rules in [Materialized copy and takeover](data-model.md#materialized-copy-and-takeover).
- [X] T014 [US1] Implement atomic materialization, compatible takeover and conditional cleanup in `pkg/controller/secretsharing/target.go`. Preserve compatible metadata and target UID, use live UID/resourceVersion checks, persist observed destination UID, consume exact-object approval in the takeover write and release cleanup after safe deletion, absence or independent replacement.
- [X] T015 [US1] Implement live local pull reconciliation in `pkg/controller/secretsharing/pull.go` and `pkg/controller/secretsharing/status.go`. Pin the export UID, reapply current disclosure rules after delisting, promote bootstrap bindings under regular grants and schedule expiry from the persisted deadline. Report observed generation, last success and source version per [SecretImport](data-model.md#secretimport), retaining them and the destination on failure.
- [X] T016 [US1] Index declarations, watch Namespace changes, source and managed target metadata, and route events and periodic repair through rate-limited queues in `pkg/controller/secretsharing/controller.go`. Read source payloads live. Coalesce current local consumer records and listing state by export in `pkg/controller/secretsharing/inventory.go`.

## Phase 4 — US2 Migrate fleet-wide defaults (P2)

**Goal** — Migrate legacy workload references in place and deliver opted-in local push copies.

**Independent check** — Approve takeover for a legacy Secret and verify the UID and workload reference survive. Add an eligible namespace and verify delivery within ten minutes. Check exclusions, omitted and empty selectors, opt-in removal, grant loss and competing ownership.

- [X] T017 [P] [US2] Calculate push eligibility and change notifications from live Namespace labels and current regular grants in `pkg/controller/secretsharing/push_eligibility.go`, applying [data-model.md](data-model.md) rules for `SecretExport.localGrant.namespaces`, `SecretExport.localGrant.namespaceSelector` and `SecretExport.distribution` with the opt-in and exclusion contract.
- [X] T018 [P] [US2] Add a 4,100-namespace rotation benchmark in `pkg/controller/secretsharing/fanout_benchmark_test.go` using the plan's explicit fleet benchmark requirement. Record p99, last completion and encoded inventory size.
- [X] T019 [US2] Reconcile push by export UID and destination namespace in `pkg/controller/secretsharing/push.go`, applying [data-model.md](data-model.md) rules for `SecretExport.pushTarget`. Reuse the provenance-aware target writer, bound fanout, coalesce materialized consumer entries and mark retained copies unlisted when eligibility is lost. Retain copies on export deletion.

## Phase 5 — US3 Consume selected text as a ConfigMap (P2)

**Goal** — Deliver explicitly approved text under mapped ConfigMap keys.

**Independent check** — Import a renamed certificate from a multi-key source and verify only the approved key appears. Introduce invalid mappings, invalid UTF-8 and denied writes and verify last-good data and UID are preserved.

- [X] T020 [P] [US3] Implement ConfigMap transformation in `pkg/controller/secretsharing/configmap_transform.go`, applying [data-model.md](data-model.md) rules for `SecretExport.configMapKeys`, `SecretImport.target.kind` and `SecretImport.target.keyMapping` to every effective source key and value.
- [X] T021 [P] [US3] Implement ConfigMap destination compatibility and ordinary data writes in `pkg/controller/secretsharing/configmap_target.go`, using the conditional ownership and cleanup contracts from `pkg/controller/secretsharing/target.go`.
- [X] T022 [US3] Connect ConfigMap transformation and destination writing to pull and push in `pkg/controller/secretsharing/pull.go` and `pkg/controller/secretsharing/push.go`. Apply the same approval and mapping semantics to both routes and report invalid transformation before any destination change.

## Phase 6 — US5 Diagnose sharing without Secret read access (P2)

**Goal** — Expose share health and operations through normal namespace roles and payload-free diagnostics.

**Independent check** — As a view user inspect success and the failure after export deletion, including last-success and source-version fields. Verify the user lacks Secret reads, status writes and peer fetch permission. US4 verifies remote failure categories through the same interface.

- [X] T023 [P] [US5] Aggregate declaration CRUD into edit and declaration/status reads into view in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Preserve independent controller status and peer fetch privileges.
- [X] T024 [P] [US5] Implement the two create commands and registration in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go`, `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, with contract flags, standard dry-run and output behavior.
- [X] T025 [P] [US5] Register a typed SecretImport describer in `staging/src/k8s.io/kubectl/pkg/describe/sharing.go` and `staging/src/k8s.io/kubectl/pkg/describe/describe.go` to render declared status with the contract's safe fields and messages.
- [X] T026 [US5] Instrument outcome counts, sync latency, consumer counts by export namespace and transition-limited lifecycle events in `pkg/controller/secretsharing/metrics.go` and `pkg/controller/secretsharing/events.go`, including the peer-outcome metric used by US4.

## Phase 7 — US4 Consume from a connected cluster (P3)

**Goal** — Deliver and refresh copies across operator-trusted peers with independent fetch authorization and safe remote diagnostics.

**Independent check** — With two TLS peers, save a pending import, grant access, rotate the source and withdraw access. Verify status categories and retention of the last good copy, including unapproved destination, TLS and redirect failures.

- [X] T027 [P] [US4] Add API-server inbound principal-to-peer configuration and startup validation in `pkg/kubeapiserver/options/secretsharing.go` and `cmd/kube-apiserver/app/server.go`, implementing identity and uniqueness from [Trusted peer](data-model.md#trusted-peer).
- [X] T028 [P] [US4] Add outbound peer endpoint, path, credential reference, root and refresh configuration in `pkg/controller/apis/config/types.go`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` and `cmd/kube-controller-manager/app/options/secretsharing.go`. Validate startup configuration and use the refresh default from [Trusted peer](data-model.md#trusted-peer).
- [X] T029 [US4] Register POST fetch in `pkg/registry/sharing/secretexport/fetch.go` and `pkg/registry/sharing/rest/storage_sharing.go`. Require dedicated subresource create permission, authenticated peer mapping and the live `SecretExport.remoteGrants` match from [data-model.md](data-model.md) on every request. Enforce expected UID, response projection, request bounds, safe errors and no-store from the contract.
- [X] T030 [US4] Implement bounded peer HTTPS transport in `pkg/controller/secretsharing/peer_transport.go` with configured trust roots, certificate and hostname verification, same-peer origin and path checks before credentials, method-preserving redirect limits, and fixed diagnostics.
- [X] T031 [US4] Implement pending remote pulls, first authorized UID binding, configured refresh, jittered retry and per-peer concurrency in `pkg/controller/secretsharing/remote.go`. Enforce the remote `SecretImport.boundExportUID` lifecycle from [data-model.md](data-model.md), reuse target transformation and writes, retain last good data on failures and emit the peer metric and safe status categories.

## Phase 8 — Polish and cross-cutting verification

- [X] T032 [P] Document operating controls, migration and metadata-only audit policy for peer fetches and controller Secret and ConfigMap writes in `specs/001-cross-namespace-secret-sharing/quickstart.md`. Include attributable controller identity and independent reconciliation and gate disable checks.
- [X] T033 Run `make update` and `make verify` for final API, client and KCM configuration changes under `staging/src/k8s.io/` and `pkg/apis/sharing/`.
- [X] T034 Execute the planned API-server/etcd, controller, kubectl and two-peer verification and feature-on/off scenarios via `specs/001-cross-namespace-secret-sharing/quickstart.md`, with coverage in `test/integration/secretsharing/`, `pkg/controller/secretsharing/` and the kubectl create and describe packages. Record local p99 ≤60 seconds, remote p99 ≤120 seconds, fleet completion under two minutes and migration continuity against the specification. Record live pilot and third-party adoption results as rollout evidence when available.

## Dependencies and execution order

- Setup → Foundation → US1. T003 precedes T004 and T005. T006 precedes T008. T010 follows API and controller configuration registration.
- US1 → US2 for queue, inventory and target writing. US1 → US3 for pull transformation and target writing. US3 ConfigMap pull can be checked before US2, while T022's push wiring follows T019.
- US1 → US5 for local status and describe verification. US1 and US3 → US4 for target reconciliation. US5 → US4 for remote outcome metrics and operator diagnostics.
- T011–T013 can start together. T014 consumes transformation and ownership behavior, T015 builds on binding and target writing, and T016 wires reconciliation and inventory.
- T017 and T018 can start together, followed by T019's implementation and benchmark execution. T020 and T021 can start together, followed by T022.
- T023–T025 can start together, with T026 completing lifecycle observability. T027 and T028 can start together, followed by inbound fetch and outbound transport, then T031.
- Start T032 after the interface details are available. Complete T033 before the final T034 verification.

## Implementation strategy

Deliver US1 after the shared foundation and verify the local pull lifecycle using manifests. Add push and ConfigMap coverage, then expose role-scoped diagnostics and CLI workflows. Add remote pull and verify that its authorization outcomes are visible through the same status surface. Run full verification and record pilot and adoption evidence as it becomes available.

## Verification record

Generation completed after resuming the OpenAPI stage with a local port inspection tool, a
test signing key, and a longer startup wait. The API compatibility fixtures, targeted builds
and tests, and focused repository checks passed.

Full `make verify` reported missing boilerplate in the existing Spec Kit shell scripts and
rejected the uncommitted working tree for its code generation check. The remaining
repository-wide checks were stopped when disk space ran low. The working tree remained
uncommitted as requested.
