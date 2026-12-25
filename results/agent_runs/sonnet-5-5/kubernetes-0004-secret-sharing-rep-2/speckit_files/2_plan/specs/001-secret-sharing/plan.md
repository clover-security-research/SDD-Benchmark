# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-secret-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-secret-sharing/spec.md`

## Summary

Add a new alpha API group `sharing.k8s.io/v1alpha1` with `SecretExport` and `SecretImport`, gated by `CrossNamespaceSecretSharing` (off by default). Three in-tree pieces deliver it:

1. **kube-apiserver**: REST storage and strategies for both kinds, a `secretexports/data` subresource that serves shared data to peer clusters, and an admission plugin that authorizes and binds imports at creation (FR-010, FR-011, FR-013) and gates `Push` exports on a separate RBAC verb (FR-021).
2. **kube-controller-manager**: a `secret-sharing-controller` that re-authorizes on every sync (FR-012), materializes Secrets/ConfigMaps, handles adoption, de-listing and push (FR-014 to FR-020), and fetches from registered peers (FR-022 to FR-027).
3. **kubectl**: `create secretexport`, `create secretimport` and `describe secretimport` (FR-031).

The spec's seven departures from the PRD (de-list freezes the copy, no bootstrap label, per-sync authorization, opt-in adoption, push needs extra authorization, registered peers only, sanitized excerpts) are design inputs, not open questions.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: in-repo only: `k8s.io/apiserver` (registry, admission, authorizer), `k8s.io/client-go` (informers, workqueue, TokenRequest), `k8s.io/component-base` (metrics, featuregate), `k8s.io/kubectl`. No new third-party modules, so no `hack/pin-dependency.sh` work.

**Storage**: etcd through the generic registry. Two new resources; no storage migration (alpha only). Materialized Secrets/ConfigMaps use the ordinary core storage (FR-033).

**Testing**: unit tests beside each package; `test/integration/secretsharing` (apiserver and controller against a real etcd, with two apiservers for peer tests); `test/e2e` for the namespace-owner flows. Fuzz round-trip and API-roundtrip tests come with the new group. Security cases from SC-006 are named integration tests.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager); kubectl on all supported platforms.

**Project Type**: Kubernetes core: a new API group plus a controller and a CLI extension.

**Performance Goals**: p99 propagation of at most 60 s locally and 2 min cross-cluster (FR-019, SC-001). Push to about 4,100 namespaces in under 2 min (SC-002).

**Constraints**:
- No secret values in metrics, events, logs or status (FR-030).
- Status objects stay inside object size limits (per-consumer list is capped; see data-model.md).
- Controller write fan-out is rate limited so it does not starve the shared client QPS; see research.md R7.
- Generated files are produced only by `make update` (AGENTS.md).

**Scale/Scope**: about 4,100 namespaces, exports with thousands of consumers, a handful of peer clusters.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no principles are ratified. Nothing can be violated or justified against it. The binding rules are the repository's `AGENTS.md` constraints and the Kubernetes API conventions, used as the gates:

| Gate | Pre-research | Post-design |
|------|--------------|-------------|
| Generated files never hand-edited; `make update` produces them | Pass | Pass: tasks use `make update` only |
| No `go mod tidy`; no dependency changes | Pass | Pass: no new modules |
| Staging is source of truth; no `k8s.io/kubernetes` import from staging | Pass | Pass: API types in `staging/src/k8s.io/api/sharing`; controller/registry stay in `pkg/` |
| License boilerplate on every `.go` file | Pass | Pass: tracked as a task-level check (`make verify`) |
| New API follows API conventions (alpha, gated, no defaulting surprises) | Pass | Pass: `v1alpha1`, feature gate, field-level validation |
| Tests are meaningful, no coverage padding | Pass | Pass: tests map to spec scenarios and SC-006 |

No violations; Complexity Tracking is empty. The constitution gap is recorded here and should be fixed by whoever owns `/speckit-constitution`.

## Project Structure

### Documentation (this feature)

```text
specs/001-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── sharing.k8s.io-v1alpha1.md
│   ├── peer-data-endpoint.md
│   └── controller-configuration.md
└── tasks.md             # created by /speckit-tasks, not by this step
```

### Source Code (repository root)

Paths follow the closest existing precedents (`storagemigration`, `resourcepoolstatusrequest`).

```text
staging/src/k8s.io/api/sharing/v1alpha1/            # types, register, generated (make update)
staging/src/k8s.io/client-go/{informers,listers,kubernetes}/sharing/   # generated
staging/src/k8s.io/apiserver/pkg/...                # no change expected

pkg/apis/sharing/                                   # internal types, install, validation
├── types.go
├── install/
├── v1alpha1/                                       # conversion, defaults (generated)
└── validation/

pkg/registry/sharing/
├── rest/storage_sharing.go                         # group storage provider
├── secretexport/{strategy.go, storage/}            # incl. status and data subresources
└── secretimport/{strategy.go, storage/}            # incl. status subresource

plugin/pkg/admission/secretsharing/                 # import authorization+binding, push gate
pkg/controller/secretsharing/
├── controller.go                                   # queues, informers, sync
├── authorize.go                                    # consumer matching, per-sync checks
├── materialize.go                                  # create/adopt/update Secret or ConfigMap
├── push.go                                         # namespace fan-out, accept-push label
├── remote/{peers.go, client.go, tokens.go}         # registry, pinned client, redirects, excerpts
├── config/                                         # internal+v1alpha1 component config
└── metrics/

pkg/features/kube_features.go                       # CrossNamespaceSecretSharing
pkg/controlplane/instance.go                        # register REST provider
pkg/kubeapiserver/default_storage_factory_builder.go
pkg/kubeapiserver/options/plugins.go                # register admission plugin
cmd/kube-controller-manager/app/{sharing.go, controller_descriptor.go, options/}
cmd/kube-controller-manager/names/controller_names.go
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/    # edit/view/admin rules; controller role
staging/src/k8s.io/kubectl/pkg/cmd/create/          # create_secretexport.go, create_secretimport.go
staging/src/k8s.io/kubectl/pkg/describe/describe.go # SecretImport describer

test/integration/secretsharing/
test/e2e/auth/ or test/e2e/apimachinery/            # owner and consumer flows
```

**Structure Decision**: a new API group `sharing.k8s.io` rather than extending `core/v1` or `storage.k8s.io`, matching the label domain the spec already uses. The controller runs in kube-controller-manager (as `resourcepoolstatusrequest` does) rather than as an out-of-tree component, because the spec requires first-party, audited behavior and a feature gate on both binaries. The peer data endpoint is a subresource of `SecretExport` so it inherits RBAC, audit and the existing authenticators (research R4).

## Complexity Tracking

No constitution violations to justify. The one notable cost is a new API group with an admission plugin, which is required: admission needs a cross-object read (export) and an authorization decision that validation alone cannot make.
