# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-secret-sharing` (name from Spec Kit; no branch created by this step, checkout is detached at `d576041686e`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an alpha, in-tree `sharing.k8s.io/v1alpha1` API group with two namespaced kinds: `SecretExport`
(owner side) and `SecretImport` (consumer side). The owner publishes a Secret to an explicit
set of namespaces, selected namespaces, or peer-cluster namespaces. Consumers create an import that
writes a local copy under a target name. Push exports write one copy into every namespace that
matches the export's consumers and carries the accept label. A new kube-controller-manager
controller keeps copies current, and a validating admission plugin refuses unauthorized imports at
creation. Remote sharing uses mutual TLS to a peer cluster, with a served subresource on the owner's
apiserver and a polling fetch on the consumer's controller manager. Everything sits behind the
`SecretSharing` alpha gate (default off).

The approach follows the `lifecycle.k8s.io/v1alpha1` (EvictionRequest) precedent: API types in
staging, internal and validation code in `pkg/apis`, registry strategies, storage registration, a KCM
controller, admission, and integration and e2e suites. Design decisions are in
[research.md](research.md); the data model is in [data-model.md](data-model.md); the contracts are
in [contracts/](contracts/); validation steps are in [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Go, the version pinned by the root `go.mod` (`k8s.io/kubernetes` module).

**Primary Dependencies**: Existing in-tree libraries only: `k8s.io/apimachinery`, `k8s.io/client-go`
(informers, listers, work queues), `k8s.io/apiserver` (admission, registry, authn), `k8s.io/component-base`
(feature gates, metrics). No new third-party modules are planned.

**Storage**: The standard apiserver registry over etcd for the two new kinds. Copies are ordinary
Secrets and ConfigMaps. No new storage backend and no stored-data migration (the spec's Upgrade
assumption).

**Testing**: `make test WHAT=<pkg>` for unit tests; `make test-integration WHAT=./test/integration/sharing`
for integration tests; Ginkgo e2e under `test/e2e/sharing/` tagged `[Feature:SecretSharing]`;
`make verify` for generated files, API rules and lint.

**Target Platform**: Linux control plane: kube-apiserver, kube-controller-manager.

**Project Type**: In-tree Kubernetes API group with a controller and an admission plugin (control-plane feature).

**Performance Goals**: Single cluster: 99% of source changes reach every copy within 60 seconds (SC-001).
Two clusters: 99% within 2 minutes (SC-002). Push targets reconcile within 10 minutes (FR-018, SC-008).
Remote poll every 60 seconds by default (FR-038).

**Constraints**: Alpha, gate off by default (FR-042). No Secret value in status, events or messages (FR-029).
A failed sync never deletes or blanks a copy (FR-025). Remote URLs are https only, with at most 3
redirects (FR-035, FR-036). Namespace consumers cannot widen an export's list (FR-004). Creation
refusal is identical for a missing export and an unlisted namespace (FR-010).

**Scale/Scope**: Corvel scale from the PRD: about 4,100 namespaces, with the replicator retired. Scale
benchmark is required before beta (research Decision 8). Alpha scope is namespace-to-namespace
and single-peer remote flows; per-namespace push target names, templating and a `who-uses` command
are out of scope (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution (`.specify/memory/constitution.md`) is still the unfilled Spec Kit template,
with `[PRINCIPLE_*]` placeholders and no ratified principles. These gates therefore come from the
repository's `AGENTS.md`, which is the operative contributor rule set.

| Gate (source: AGENTS.md) | Status before Phase 0 | Status after Phase 1 | Notes |
|---|---|---|---|
| Generated files are read-only (`zz_generated.*`, `generated.pb.go`); regenerate with `make update` | PASS | PASS | Plan generates types, deepcopy, conversion, validations, protobuf, OpenAPI, discovery, client-go, docs via `make update`. No hand edits. |
| go.mod and go.work are generated; never `go mod tidy` | PASS | PASS | No new modules planned. If one is needed, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is the source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | PASS | API types go in `staging/src/k8s.io/api/sharing/v1alpha1/`. Only `pkg/` and `plugin/` import the internal code. |
| Every new `.go` file has the boilerplate header from `hack/boilerplate/boilerplate.go.txt` | PASS | PASS | Enforced in implementation and by `make verify`. |
| Changes focused and reviewable | VIOLATION (justified) | VIOLATION (justified) | Large surface area: new API group, controller, admission, registry, remote serving. See Complexity Tracking. |
| Tests added or updated; no trivial coverage-only tests | PASS | PASS | Tests target the spec's FRs and SCs (refusal message, adoption, delisting, gate off). |
| Markdown files: Spec Kit documents exempt from the no-new-Markdown rule | PASS | PASS | This plan, research, data model, contracts and quickstart are Spec Kit documents. No other Markdown is added. |
| AI disclosure and author responsibility in any PR (`CONTRIBUTING.md`) | N/A now | Deferred | Applies when the implementation PR is opened, not at plan time. |
| Unresolved clarifications | PASS | PASS | No `NEEDS CLARIFICATION` markers remain. Decisions are recorded in research.md. |

**Result**: No gate fails. One justified complexity violation is recorded below. SIG review items
(research.md, "Open items") are not gates, but they block the KEP, not this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-secret-sharing/
├── spec.md                          # Feature specification (input)
├── checklists/requirements.md       # Spec quality checklist (input)
├── plan.md                          # This file (/speckit-plan output)
├── research.md                      # Phase 0 output: decisions and alternatives
├── data-model.md                    # Phase 1 output: entities, fields, rules, state
├── quickstart.md                    # Phase 1 output: validation run guide
├── contracts/
│   ├── api-sharing-v1alpha1.md      # In-cluster API contract (refusals, status, events)
│   └── peer-share-endpoint.md       # Peer serving and remote fetch contract
└── tasks.md                         # Phase 2 output (/speckit-tasks) - NOT created by /speckit-plan
```

### Source Code (repository root)

Paths follow the `lifecycle.k8s.io/v1alpha1` precedent. Names are proposed; the final ones are set
during implementation.

```text
staging/src/k8s.io/api/sharing/v1alpha1/
├── doc.go, register.go, types.go                   # SecretExport, SecretImport, status, PeerCluster
├── types_swagger_doc_generated.go                  # generated
├── zz_generated.deepcopy.go, zz_generated.model_name.go, zz_generated.prerelease-lifecycle.go  # generated
└── generated.proto, generated.pb.go               # generated from generated.proto

staging/src/k8s.io/client-go/kubernetes/typed/sharing/v1alpha1/   # generated clients and listers/informers

pkg/apis/sharing/
├── doc.go, register.go, types.go, install/install.go
├── validation/validation.go                        # shared rules: names, keys, keyMapping, https server
└── v1alpha1/
    ├── register.go, doc.go, defaults.go, validation.go
    └── zz_generated.conversion.go, zz_generated.defaults.go, zz_generated.validations.go   # generated

pkg/registry/sharing/
├── secretexport/strategy.go, rest (incl. status and shared subresource)
└── secretimport/strategy.go, rest (incl. status)

pkg/kubeapiserver/default_storage_factory_builder.go   # register secretexports and secretimports
cmd/kube-apiserver/app/                                # gate wiring, peer client CA flag, admission plugin registration
cmd/kube-apiserver/app/options/                        # --secret-sharing-peer-client-ca-file, peer file, excluded namespaces

pkg/features/kube_features.go                          # SecretSharing gate, alpha, default false
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # generated by make update

pkg/controller/sharing/
├── doc.go, OWNERS
├── controller.go                                   # informers, work queue, sync loop, finalizer handling
├── pull.go                                         # source change -> copies, adoption, conflict rules
├── push.go                                         # push targets, 10-minute resync, accept label
├── remote.go                                       # peer fetch, https-only, redirect policy, 512-byte excerpt
├── status.go                                       # condition and status row updates; no values
├── metrics/metrics.go                              # secret_sharing_* metrics
└── config/                                         # controller options: excluded namespaces, peers file, refresh

cmd/kube-controller-manager/names/controller_names.go          # SecretSharingController name
cmd/kube-controller-manager/app/controller_descriptor.go       # register the controller
cmd/kube-controller-manager/app/options/secretsharingcontroller.go   # flags and defaults

plugin/pkg/admission/sharing/importgate/
├── admission.go                                    # SecretImport CREATE: consumer, bootstrap, keyMapping, https
└── admission_test.go

api/discovery/, api/openapi-spec/                     # generated
hack/tools/instrumentation/documentation/documentation.md   # generated metrics docs
hack/kube-api-linter/exceptions.yaml, api/api-rules/violation_exceptions.list   # only if the API linter needs entries (generated tooling)

test/integration/sharing/
├── api_test.go                                     # create, refusal message, status shape, RBAC
├── pull_test.go                                    # rotation, key filter, keyMapping, ConfigMap binary data
├── push_test.go                                    # accept label, bootstrap admission, adoption without gap
└── remote_test.go                                  # httptest-based peer behaviour through the apiserver

test/e2e/sharing/
└── sharing.go                                      # [Feature:SecretSharing] single-cluster flows
```

**Structure Decision**: New in-tree API group, following `lifecycle.k8s.io/v1alpha1`: types in
`staging/src/k8s.io/api/sharing/v1alpha1/`, internal and validation in `pkg/apis/sharing/`, storage in
`pkg/registry/sharing/` and `pkg/kubeapiserver/default_storage_factory_builder.go`, controller in
`pkg/controller/sharing/`, admission in `plugin/pkg/admission/sharing/importgate/`, and tests in
`test/integration/sharing/` and `test/e2e/sharing/`. The controller runs in kube-controller-manager
(research Decision 3). The peer endpoint is a subresource of the owner's apiserver (research Decision 9).

**Implementation order** (for `/speckit-tasks`, not a task list):

1. Gate, types, generated code and API validation (no behaviour yet).
2. Registry and storage for both kinds, with status subresources.
3. Admission refusal for imports (FR-009, FR-010, FR-013 mapping check, FR-035).
4. Pull controller: copies, key filter, rename, ConfigMap form, adoption rules, finalizer delete.
5. Push controller: accept label, namespace selector, 10-minute resync, bootstrap admission.
6. Status and events for exports (consumer rows, `listed`, `excluded`).
7. Peer serving subresource and the remote fetch (https-only, 3 redirects, 512-byte excerpt).
8. Metrics, docs, scale benchmark.
9. Integration, e2e, quickstart run.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Changes are large: new API group, controller, admission plugin, registry, storage registration, apiserver subresource, remote client and generated code across `staging/`, `pkg/`, `plugin/`, `cmd/`, `test/` | The spec's Goals (G1 to G6) need admission-time refusal, a controller with latency targets, an in-cluster API with RBAC, and peer serving. Each one is required by a Must in the spec. | An out-of-tree CRD operator was rejected: it cannot refuse at creation without its own webhook, and it cannot give the feature gate and admission-time refusal the spec requires (research Decision 1). Splitting the work across PRs (API and storage; controller; admission; remote) reduces review size without changing the design. |
| Cluster-wide Secret write access for the controller's service account | Copies must be written into any namespace that matches, including namespaces created later (FR-017, FR-021). | Restricting to a fixed namespace list was rejected: the consumer set is dynamic and includes new namespaces. The replicator controller it replaces has the same reach. Research Decision 8 records the memory cost and the SIG review. |
| Subresource on the owner's apiserver for peer serving, plus a client-cert mapping file | The peer must be authenticated by mTLS identity (FR-037) and must not need a second listener or token store. | A separate HTTPS server in kube-controller-manager was rejected: a new listener, new authn code and a second audit path (research Decision 9). |
