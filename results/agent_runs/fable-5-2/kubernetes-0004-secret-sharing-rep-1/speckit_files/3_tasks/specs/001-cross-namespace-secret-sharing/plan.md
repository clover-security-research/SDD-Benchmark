# Implementation Plan: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Owners publish one Secret with a `SecretExport`; consumers declare a `SecretImport` and get an
ordinary Secret (or, with the owner's consent, ConfigMap) that follows rotation. Push exports
materialize copies in every accepting consumer namespace. Operator-registered peer clusters can
import by cluster ID. Alpha in 1.39 behind `CrossNamespaceSecretSharing`, off by default.

Technical approach ([research.md](./research.md)):

- A built-in API group `sharing.k8s.io/v1alpha1` with `SecretExport`, `SecretImport` and the
  cluster-scoped `ClusterPeer`, plus a create-only `secretexports/peerfetch` subresource.
- Creation-time entitlement, binding and the extra authorization checks are enforced in the
  registry layer of kube-apiserver, where they cannot be disabled and read live state.
- One controller in kube-controller-manager, `secret-sharing-controller`, re-evaluates entitlement
  on every sync and is the only writer of copies. Every write goes through a single guarded
  function.
- Peer traffic is controller-to-apiserver over HTTPS, authenticated by a short-lived,
  per-peer-audience ServiceAccount token that the serving API server validates through its existing
  structured authentication configuration and then matches against `ClusterPeer`.

The plan follows the spec's "Departures from the PRD" as written. They are still awaiting
confirmation from the PRD owners; if any is reversed, the affected decisions are R3, R5, R9, R10,
R12, R13 and R14 in research.md.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: In-tree only: `k8s.io/apimachinery`, `k8s.io/apiserver` (generic
registry, authorizer, audit), `k8s.io/client-go` (generated clients, informers, metadata informer,
workqueue), `k8s.io/component-base` (feature gates, metrics, logging), `k8s.io/kubectl`. No new
vendored dependency.

**Storage**: etcd through the generic registry store. Three stored kinds, one storage version
(`v1alpha1`). Copies are ordinary Secrets and ConfigMaps.

**Testing**: `go test` through `make test` (unit) and `make test-integration` (test API server plus
real controller; two API servers in one process for peer scenarios); e2e under `test/e2e/auth`
gated on the feature.

**Target Platform**: Kubernetes control plane: kube-apiserver and kube-controller-manager; kubectl
on client platforms.

**Project Type**: Core Kubernetes API group, built-in controller, and CLI extension in the existing
monorepo.

**Performance Goals**: Same-cluster propagation within 60 s at p99; peer propagation within 2 min;
a push rotation to 4,000 namespaces in under 2 min (needs `--kube-api-qps` ≥ 50 on
kube-controller-manager, see R7); full resync every 10 min.

**Constraints**: Gate off by default and inert when off; no Secret value, credential or peer
response content in status, events, metrics or logs; no write to an object the feature does not
manage unless takeover was requested and authorized; outbound credentials only to
operator-registered addresses, lifetime 10 min; generated files only via `make update`; staging
must not import `k8s.io/kubernetes`.

**Scale/Scope**: Thousands of namespaces per push export (status list capped at 8,000 entries),
tens of peers, three kinds plus one subresource. Touches API machinery registration, registry,
one controller, bootstrap RBAC, kubectl, and tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template: it defines no principles, so
it imposes no gates. The binding project rules are those in `AGENTS.md`; they are used as the gates.

| Gate (from `AGENTS.md`) | Before Phase 0 | After Phase 1 | How the plan complies |
|-------------------------|----------------|---------------|-----------------------|
| Generated files are read-only | PASS | PASS | All `zz_generated.*`, `generated.pb.go`, clients, informers, listers, apply configurations, OpenAPI and discovery fixtures come from `make update` |
| `go.mod`/`go.work` are generated | PASS | PASS | No new dependency; no manual edits |
| Staging is the source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | External types in `staging/src/k8s.io/api/sharing/v1alpha1`; kubectl code uses only client-go and the staged API |
| Boilerplate header on every `.go` file | PASS | PASS | Applies to all new files; checked by `make verify` |
| Changes focused and reviewable | PASS | PASS | Work is sliceable into API, registry, controller, peers, kubectl (see Structure Decision) |
| Tests added, none trivial | PASS | PASS | Tests target entitlement, authorization, the guarded writer, peer transport and the acceptance scenarios |
| Packages lowercase, single word, matching directory | PASS | PASS | `sharing`, `secretsharing`, `entitlement`, `secretexport`, `secretimport`, `clusterpeer` |
| Comments explain why; errors actionable | PASS | PASS | Refusal messages are fixed in [contracts/api-types.md](./contracts/api-types.md) |

No violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-types.md
│   ├── peer-fetch.md
│   ├── rbac.md
│   └── cli-and-operations.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/sharing/v1alpha1/        # NEW external types, register.go, doc.go (+ generated)
staging/src/k8s.io/api/testdata/                # generated round-trip fixtures
staging/src/k8s.io/client-go/                   # generated clientset, informers, listers, applyconfigurations
staging/src/k8s.io/kubectl/pkg/cmd/create/
├── create_secretexport.go (+ _test.go)         # NEW
├── create_secretimport.go (+ _test.go)         # NEW
└── create.go                                   # register subcommands
staging/src/k8s.io/kubectl/pkg/describe/        # describers for SecretExport, SecretImport
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go   # SecretSharingControllerConfiguration

pkg/apis/sharing/                               # NEW internal group
├── types.go, register.go, doc.go
├── install/
├── v1alpha1/                                   # defaults, conversion registration
├── validation/                                 # field and cross-field validation
├── entitlement/                                # IsConsumer / IsPeerConsumer (pure, shared by registry, controller, peerfetch)
└── fuzzer/

pkg/registry/sharing/                           # NEW
├── rest/storage_sharing.go                     # RESTStorageProvider{Authorizer, Client, ExcludedNamespaces}; empty when gate off
├── secretexport/
│   ├── strategy.go
│   ├── storage/                                # store, status, peerfetch subresource
│   └── policybased/                            # get-secret, push and source-kind checks
├── secretimport/
│   ├── strategy.go
│   ├── storage/
│   └── policybased/                            # entitlement, UID binding, peer existence, adopt check
└── clusterpeer/
    ├── strategy.go
    └── storage/

pkg/controller/secretsharing/                   # NEW
├── controller.go                               # informers, indexers, queues, resync
├── exports.go                                  # entitlement fan-out, batched export status
├── imports.go                                  # local and remote import sync, finalizer
├── push.go                                     # per export/namespace sync
├── render.go                                   # key filter, mapping, representation, size (also used by peerfetch)
├── target.go                                   # the single guarded writer: create, update, adopt, release, delete
├── peer/                                       # token source, restricted transport, fetch, error classification
├── metrics/
└── config/                                     # internal + v1alpha1 component config

pkg/controlplane/instance.go                    # add sharingrest provider
pkg/controlplane/apiserver/options/ (and cmd/kube-apiserver/app/options/)   # --secret-sharing-excluded-namespaces
pkg/controlplane/import_known_versions.go       # install the group
pkg/controlplane/apiserver/aggregator.go        # group/version priority
pkg/kubeapiserver/default_storage_factory_builder.go   # storage registration
pkg/features/kube_features.go                   # CrossNamespaceSecretSharing
test/compatibility_lifecycle/reference/versioned_feature_list.yaml
pkg/printers/internalversion/printers.go        # table columns
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   # policy.go, controller_policy.go, testdata/
cmd/kube-controller-manager/names/controller_names.go
cmd/kube-controller-manager/app/sharing.go      # NEW descriptor, requiredFeatureGates
cmd/kube-controller-manager/app/controller_descriptor.go, options/   # register, flags
hack/lib/init.sh                                # KUBE_AVAILABLE_GROUP_VERSIONS
api/openapi-spec/, api/discovery/               # generated

test/integration/secretsharing/                 # NEW acceptance suite, incl. two-apiserver peer tests
test/integration/etcd/data.go                   # storage paths for the three kinds
test/e2e/auth/secret_sharing.go                 # NEW single-cluster e2e, feature-tagged
```

**Structure Decision**: Follow the layout every built-in group uses (`storagemigration` is the
closest recent example): external types in staging, internal types and validation under
`pkg/apis/sharing`, storage under `pkg/registry/sharing` with `policybased` wrappers as in
`pkg/registry/rbac`, the controller under `pkg/controller/secretsharing` wired through a
kube-controller-manager descriptor, and kubectl additions in the staged kubectl module. Two pieces
of logic are deliberately shared rather than duplicated: `pkg/apis/sharing/entitlement` (used at
creation, at sync and by peer serving) and `render.go` (used by sync and by peer serving), so a
local consumer and a peer consumer cannot get different answers or different key sets.

Suggested delivery order, each slice testable alone: (1) gate, API types, registry with
entitlement and authorization checks, RBAC; (2) controller for pull imports and revocation;
(3) push and takeover; (4) status, events, metrics, kubectl; (5) ConfigMap representation;
(6) `ClusterPeer`, peerfetch and the remote import path.

## Design constraints carried into tasks

These are the points where a plausible-looking implementation would break a spec guarantee:

1. **Entitlement is checked at creation and on every sync**, with the same function. A sync that
   finds the namespace not entitled, the export missing, or the bound UID changed performs no
   write to the copy, including drift repair (FR-014, FR-018, FR-019).
2. **`exportRef.uid` is set by the server**; client values are discarded on create, and the field,
   with the rest of `exportRef`, is immutable (FR-013).
3. **One writer**: `target.go` is the only code that creates, updates or deletes Secrets and
   ConfigMaps. It refuses on owner-UID mismatch, on the never-adopt list, on kind or type mismatch,
   and adopts only by in-place update (FR-021 to FR-024, SC-007, SC-008).
4. **Selectors exclude the operator's namespaces; explicit names do not**; push additionally
   requires the accept-push label. Neither label confers entitlement by itself (FR-003, FR-012,
   FR-025, FR-042).
5. **Authorization checks use the requester's identity** from the request context and are repeated
   on update, not only on create (FR-007, FR-022, FR-026).
6. **Refusals for non-entitled imports and peer fetches are identical to "does not exist"**
   (FR-011, FR-034).
7. **Peer identity comes from `ClusterPeer`, never from the request**; the outbound client attaches
   the token only to registered origins, trusts only the peer's CA, and limits redirects to
   registered origins (FR-031 to FR-033).
8. **Nothing derived from Secret values or peer responses is written to status, events, metrics,
   logs or error strings**; `sourceVersion` is a resourceVersion, not a hash (FR-039, SC-011).
9. **Gate off means no API and no controller, and no deletion path**: no ownerReferences on copies
   (FR-041).
10. **The API server finds `ClusterPeer` objects through an informer** for peer resolution; a peer
    removed by the operator stops being served once the cache catches up, and the caller's RBAC
    binding and issuer entry are independent switches the operator can also remove.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
