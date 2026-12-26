# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Owners publish a Secret with a `SecretExport`; consuming namespaces get an always-current copy through a `SecretImport` (pull) or, for platform teams, through push. Peer clusters can import by cluster ID.

Technical approach, in four parts (reasons in [research.md](./research.md)):

1. **API**: new built-in group `sharing.k8s.io/v1alpha1` with `SecretExport`, `SecretImport` (namespaced) and `SecretSharingPeer` (cluster-scoped), behind the alpha gate `CrossNamespaceSecretSharing`.
2. **Write-time rules in the registry**: the storage layer checks, as the requesting user, that they can read the source Secret, write the target kind, and hold the `push` verb where needed; it refuses imports the export does not authorize and stamps the export UID into `status.boundExportUID`. It cannot be switched off separately from the resource.
3. **One controller** in kube-controller-manager (`secret-sharing-controller`) re-evaluates authorization on every sync, renders and writes copies, adopts only on request, releases push copies, and fetches from peers.
4. **Peer interface**: create-only subresource `secretexports/fetch` on the exporting API server, reached only at operator-registered endpoints with a per-peer, audience-bound ServiceAccount token.

## Technical Context

**Language/Version**: Go 1.27 (as pinned by the repository's `go.mod`)

**Primary Dependencies**: In-tree only — `k8s.io/apiserver` (generic registry, authorizer), `k8s.io/client-go` (informers, workqueue, `rest`), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`. No new modules; `go.mod`/vendor are not touched by hand.

**Storage**: etcd through the generic registry (`sharing.k8s.io` resources). Copies are ordinary Secrets and ConfigMaps. No new storage, no new encryption.

**Testing**: `make test` (unit), `make test-integration` (`test/integration/secretsharing`, `test/integration/etcd`), e2e in `test/e2e/auth`, `make verify`.

**Target Platform**: Kubernetes control plane — kube-apiserver and kube-controller-manager; kubectl client. No kubelet or node changes.

**Project Type**: Built-in Kubernetes API group + controller + CLI commands.

**Performance Goals**: Source change reaches same-cluster copies within 60 s p99 and peer copies within 2 min; 4,000+ pushed namespaces updated in under 2 min (needs ~100 writes/s, see research R9).

**Constraints**: Off by default with zero behaviour change (SC-011). No Secret value or derivative in status, events, metrics or logs. Authorization evaluated at delivery time. No finalizers. Controller holds cluster-wide Secret/ConfigMap read and write, so every action on a user's behalf is bounded by the checks in research R5, R6 and R11.

**Scale/Scope**: Thousands of namespaces, tens of thousands of imports, up to 64 remote clusters per export, export status capped at 5,000 consumer entries. Roughly: 3 API kinds, 1 subresource, 1 controller, 1 feature gate, 4 component flags, 2 kubectl create commands, 2 describers.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. It was left as is (filling it is `/speckit-constitution`'s job). The repository's own rules in `AGENTS.md` were used as the gates instead:

| Gate (from `AGENTS.md`) | Pre-research | Post-design |
|-------------------------|--------------|-------------|
| Generated files are never hand-edited; `make update` produces them | PASS | PASS — the plan lists generated outputs separately and assigns them to `make update` |
| `go.mod` / `go.work` not edited by hand | PASS | PASS — no new dependencies |
| Staging is the source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | PASS — external types, clients and kubectl code live under `staging/`; registry and controller under `pkg/` |
| License boilerplate on every `.go` file | PASS | PASS — carried into tasks |
| Packages lowercase, single word, match directory | PASS | PASS — `sharing`, `secretexport`, `secretimport`, `secretsharingpeer`, `secretsharing` |
| Focused, reviewable changes; relevant tests, no coverage-only tests | PASS | PASS — delivery is sliced by user story (below); tests target rules and invariants |
| Actionable, specific error messages | PASS | PASS — refusal messages defined in `contracts/api-types.md` |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R21
├── data-model.md        # Phase 1: entities, predicates, states
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api-types.md         # resource schemas, refusal messages, flags
│   ├── fetch-subresource.md # peer-facing interface
│   ├── rbac.md              # roles, requester checks, operator procedures
│   └── observability.md     # events, metrics, kubectl output
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

New, hand-written:

```text
staging/src/k8s.io/api/sharing/v1alpha1/        # doc.go, register.go, types.go
pkg/apis/sharing/                               # internal types, register.go, doc.go
├── install/
├── v1alpha1/                                   # defaults.go, register.go, doc.go
└── validation/
pkg/registry/sharing/
├── rest/                                       # RESTStorageProvider (gate, authorizer, loopback clients)
├── secretexport/                               # strategy.go, storage/ (status, fetch)
├── secretimport/                               # strategy.go, storage/ (Create/Delete overrides, status)
└── secretsharingpeer/                          # strategy.go, storage/
pkg/controller/secretsharing/
├── controller.go                               # informers, queue, workers
├── authorize.go                                # consumer predicates, live export read
├── render.go                                   # key subset, mapping, type, size
├── copy.go                                     # create / update / adopt / release
├── importsync.go  pushsync.go  exportstatus.go
├── peer.go                                     # per-peer client, token, redirects, error classes
├── metrics/
└── config/                                     # controller configuration types (+ v1alpha1)
cmd/kube-controller-manager/app/secretsharing.go
cmd/kube-controller-manager/app/options/secretsharingcontroller.go
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go
test/integration/secretsharing/
test/e2e/auth/secret_sharing.go
```

Existing files edited by hand:

```text
pkg/features/kube_features.go                                   # gate, alpha 1.39
pkg/controlplane/instance.go                                    # provider, alpha version list
pkg/controlplane/apiserver/aggregator.go                        # group priority
cmd/kube-apiserver/app/options/                                 # --secret-sharing-excluded-namespaces
pkg/kubeapiserver/default_storage_factory_builder.go            # only if a storage override is needed
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go
cmd/kube-controller-manager/app/controller_descriptor.go        # register descriptor
cmd/kube-controller-manager/names/controller_names.go
cmd/kube-controller-manager/app/options/options.go
pkg/controller/apis/config/types.go                             # + v1alpha1 defaults
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go
pkg/printers/internalversion/printers.go
staging/src/k8s.io/kubectl/pkg/describe/describe.go
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go
cluster/gce/gci/configure-helper.sh                             # audit policy: secretexports/fetch at Metadata
hack/lib/init.sh                                                # group/version list
test/integration/etcd/data.go
```

Produced by `make update` (never edited):

```text
zz_generated.* and generated.proto/pb.go for the new packages
staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers,applyconfigurations}/sharing/
pkg/generated/openapi/, api/openapi-spec/, api/discovery/, api/api-rules/
staging/src/k8s.io/api/testdata/
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/
test/compatibility_lifecycle/reference/versioned_feature_list.yaml
```

**Structure Decision**: Follow the layout every built-in group uses (compare `coordination`, `storagemigration`, `resource`): versioned types in staging, internal types and validation in `pkg/apis`, storage in `pkg/registry`, reconciler in `pkg/controller` started from `cmd/kube-controller-manager`, CLI in the kubectl staging repo. Nothing new at the repository root.

## Design Notes

Details live in the Phase 0/1 documents; this is the map from requirements to where they are enforced.

| Requirement | Enforced by |
|-------------|-------------|
| FR-001–FR-005, FR-008 (shape) | types + `pkg/apis/sharing/validation` |
| FR-007, FR-011, FR-018 (requester rights) | registry strategies, via the authorizer |
| FR-009, FR-010 (admission and binding) | `secretimport/storage` `Create` override; status strategy immutability |
| FR-013–FR-015 (delivery-time authorization) | `authorize.go`; live export read per source version; excluded set in both components |
| FR-016, FR-034, FR-037, FR-038 | bootstrap policy |
| FR-017, FR-019 (push, release) | `pushsync.go`, resync sweep |
| FR-020–FR-024 (copies, adoption, conflicts) | `copy.go` with optimistic concurrency |
| FR-025–FR-029 (lifecycle) | event-driven queue; owner references + garbage collector |
| FR-030–FR-033, FR-035, FR-036 (peers) | `SecretSharingPeer`, `peer.go`, `secretexports/fetch` |
| FR-006, FR-012, FR-039–FR-042 | `exportstatus.go`, conditions, events, metrics |
| FR-043, FR-044 | feature gate in storage provider and controller descriptor; no finalizers |
| FR-045 | kubectl create commands, describers, table printers |

Delivery order (each slice is independently testable and matches a spec priority):

1. API group, gate, validation, storage, default roles (no controller): objects can be created and are refused correctly — US1 refusals, FR-043.
2. Controller pull path, status, events, metrics — US1, US2, US3, US4.
3. kubectl create/describe/printers — FR-045, SC-007.
4. Push, release, export status at scale — US5.
5. Adoption and conflicts — US6.
6. ConfigMap representation — US7.
7. Peers: `SecretSharingPeer`, fetch subresource, outbound client — US8.

Risks to raise in review (also listed in research "Open items"):

- The controller's cluster-wide Secret access is the feature's largest trust concentration; the checks around it are the review focus.
- Per-controller client rate above the global default.
- `SecretSharingPeer` makes kube-controller-manager dial operator-registered external endpoints, a new egress path for that component.
- Fetch responses contain Secret data; audit policies must treat `secretexports/fetch` like `secrets`.
- A KEP and API review are required before any of this merges upstream; this plan does not replace them.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
