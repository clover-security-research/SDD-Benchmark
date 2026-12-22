# Implementation Plan: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in alpha API group `sharing.k8s.io/v1alpha1` (`SecretExport`, `SecretImport`, cluster-scoped `SharingPeer`, and a `secretexports/fetch` subresource for peers) to kube-apiserver, and a `secret-sharing-controller` to kube-controller-manager, both behind the `CrossNamespaceSecretSharing` feature gate (off by default, introduced 1.39).

Owners publish a Secret with a `SecretExport`; consumers declare a `SecretImport` (or a platform team pushes with `distribution: Push`); the controller keeps ordinary Secrets/ConfigMaps in consumer namespaces in sync, event-driven, within 60 s. Security-critical checks (source read permission, target write permission, `broadcast` verb for selector/Push, registered peer) run in REST storage so they cannot be disabled. Ownership of copies is proven by UIDs the controller records in status, not by user-settable labels. Peer clusters are operator-registered (`SharingPeer`); peer controllers authenticate with per-peer-audience ServiceAccount tokens via existing structured authentication config, and the outbound client refuses unregistered hosts and redirects. Details: [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: In-tree only — `k8s.io/apiserver` generic registry (`registry/generic/registry.Store`), `k8s.io/client-go` informers/workqueue/events, `k8s.io/component-base` (feature gates, metrics), code generators run via `make update` (deepcopy, conversion, defaults, validation-gen, protobuf, openapi, client-go clientsets/listers/informers/applyconfigurations). No new third-party modules.

**Storage**: etcd via the generic registry store; three new resources under `/registry/sharing.k8s.io/...` (storage version `v1alpha1`, `pkg/kubeapiserver/default_storage_factory_builder.go`). Managed copies are core Secrets/ConfigMaps.

**Testing**: `go test` via `make test`; integration via `make test-integration` (`test/integration/framework`, `kubeapiservertesting.StartTestServer`, two servers for peer tests); e2e via `test/e2e` Ginkgo with `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)`; golden files for bootstrap RBAC; `test/integration/etcd/data.go` storage round-trip.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager); kubectl on all platforms.

**Project Type**: Kubernetes in-tree API + controller + CLI extension (monorepo with staging modules).

**Performance Goals**: Single-cluster rotation reaches 99% of consumers within 60 s and 100% within 120 s at 4,100 consumer namespaces for one export (SC-001); remote ≤ 120 s p99 (SC-002). Controller client 200 QPS / 400 burst, 20 workers (research R7).

**Constraints**: Least privilege for the controller (no Secret delete, research R5/contracts/rbac.md); no Secret values in status, events, logs, metrics or warnings; status object ≤ ~620 KB at 4,100 consumers (R6); outbound HTTP only to operator-registered hosts (R10); generated files only through `make update`; staging must not import `k8s.io/kubernetes`.

**Scale/Scope**: Up to ~10,000 consumer entries per export (validation cap), ≤ 64 remote clusters per export, ≤ 3 endpoints per peer. ~45 touched integration points modelled on commit `fc558fb4e9f` (lifecycle group), plus controller, kubectl, RBAC.

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R1–R16).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (no ratified principles). Gates are therefore taken from the repository's binding rules in `AGENTS.md` and Kubernetes API conventions.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Generated files read-only; regenerate with `make update` (AGENTS.md) | PASS | PASS | All `zz_generated.*`, `generated.pb.go`/`.proto`, clientsets, listers, informers, applyconfigurations, openapi, `api/openapi-spec`, `api/discovery` produced by `make update`; tasks must not hand-edit them. |
| G2 | go.mod/go.work untouched except via `hack/pin-dependency.sh` (AGENTS.md) | PASS | PASS | No new dependencies. |
| G3 | Staging is source of truth; no `k8s.io/kubernetes` imports from staging (AGENTS.md) | PASS | PASS | External types in `staging/src/k8s.io/api/sharing/v1alpha1`; KCM config types in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1`; kubectl changes in staging import only `k8s.io/api`, `client-go`. Internal types, registry, controller live in `pkg/`. |
| G4 | Boilerplate header on every new `.go` file (AGENTS.md) | PASS | PASS | Enforced by `hack/verify-boilerplate.sh`. |
| G5 | Focused, reviewable changes with tests; no trivial tests (AGENTS.md) | PASS | PASS | Work split into independently reviewable slices (API types → registry/authz → controller local → push/adoption → ConfigMap → peers → kubectl), each with unit + integration coverage (research R16). |
| G6 | Feature gated, alpha off by default, API group disabled by default (K8s API conventions / KEP process) | PASS | PASS | `CrossNamespaceSecretSharing` 1.39 Alpha; `sharing.k8s.io/v1alpha1` not in default-enabled resource config; controller `requiredFeatureGates`. |
| G7 | Security least privilege (spec deviations 1–10, SC-007) | PASS | PASS | Storage-level authz (R2), UID ownership (R5), server-set binding (R4), peer hardening (R8, R10), controller role without delete (contracts/rbac.md). |
| G8 | Comments explain "why"; actionable error messages (AGENTS.md) | PASS | PASS | Error/warning message texts fixed in contracts/sharing.k8s.io_v1alpha1.md; each names the missing permission / object / contact namespace. |

No violations; Complexity Tracking lists deliberate scope additions only.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R16
├── data-model.md        # Entities, fields, validation, state transitions
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── sharing.k8s.io_v1alpha1.md   # REST resources, server behaviour, fetch subresource
│   ├── peer-authentication.md       # Peer identity, authn config, outbound HTTP rules
│   ├── rbac.md                      # Default role changes, controller role
│   ├── kubectl.md                   # create/describe surface
│   └── observability.md             # Events and metrics
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
# --- Feature gate ---
pkg/features/kube_features.go                         # CrossNamespaceSecretSharing: 1.39 Alpha, default false
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # via hack/update-featuregates.sh

# --- External API (staging) ---
staging/src/k8s.io/api/sharing/v1alpha1/
├── doc.go, register.go, types.go                     # SecretExport, SecretImport, SharingPeer, SecretExportFetch,
│                                                     # well-known label/annotation constants
└── (generated) zz_generated.*, generated.proto, generated.pb.go, types_swagger_doc_generated.go
staging/src/k8s.io/api/roundtrip_test.go              # add group
staging/src/k8s.io/api/testdata/HEAD/sharing.k8s.io.v1alpha1.*   # generated fixtures
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/.../sharing/v1alpha1  # generated

# --- Internal API ---
pkg/apis/sharing/
├── doc.go, register.go, types.go
├── install/install.go
├── v1alpha1/{doc.go,register.go,defaults.go,defaults_test.go}
└── validation/{validation.go,validation_test.go}
pkg/api/testing/install.go                            # register for fuzz round-trip
pkg/controlplane/import_known_versions.go, pkg/kubectl/cmd/convert/import_known_versions.go,
pkg/printers/internalversion/import_known_versions.go, cmd/kube-controller-manager/app/import_known_versions.go
hack/lib/init.sh                                      # KUBE_AVAILABLE_GROUP_VERSIONS += sharing.k8s.io/v1alpha1

# --- API server registry ---
pkg/registry/sharing/
├── rest/storage_sharing.go                           # RESTStorageProvider{Authorizer, LoopbackClientConfig}
├── secretexport/
│   ├── strategy.go, strategy_test.go                 # defaulting, status reset, warnings
│   ├── authz.go, authz_test.go                       # FR-003/FR-004 checks (UnconditionalAuthorizer)
│   ├── declarative_validation_test.go
│   └── storage/{storage.go,storage_test.go,fetch.go,fetch_test.go}   # fetch subresource (FR-028, FR-035)
├── secretimport/
│   ├── strategy.go, strategy_test.go                 # immutability, binding write-once
│   ├── authz.go, authz_test.go                       # FR-013, FR-016, NotAConsumer warning (FR-014)
│   ├── declarative_validation_test.go
│   └── storage/{storage.go,storage_test.go}
└── sharingpeer/
    ├── strategy.go, strategy_test.go
    └── storage/{storage.go,storage_test.go}
pkg/controlplane/instance.go (+instance_test.go)      # add provider, GroupVersion to alpha list
cmd/kube-apiserver/app/aggregator.go                  # APIService priority for sharing.k8s.io
pkg/kubeapiserver/default_storage_factory_builder.go  # v1alpha1 storage version
pkg/printers/internalversion/{printers.go,printers_test.go}

# --- Shared rendering (used by registry fetch and controller) ---
pkg/apis/sharing/render/{render.go,render_test.go}    # key filter, type allowlist, key mapping, ConfigMap UTF-8 split

# --- Controller ---
pkg/controller/secretsharing/
├── config/{types.go,v1alpha1/defaults.go,v1alpha1/register.go,v1alpha1/conversion.go}   # + generated
├── controller.go, controller_test.go                 # queues, informers, indexers, workers
├── import_sync.go, import_sync_test.go               # local + remote import reconcile, binding
├── push_sync.go, push_sync_test.go                   # push fan-out, opt-in, excluded namespaces
├── ownership.go, ownership_test.go                   # UID-based ownership, adoption, conflict
├── status.go, status_test.go                         # conditions, consumer entries, events
├── remote/
│   ├── client.go, client_test.go                     # per-peer HTTP client, redirect guard, classification
│   └── tokens.go, tokens_test.go                     # TokenRequest per-peer audience cache
└── metrics/metrics.go
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go   # SecretSharingControllerConfiguration
pkg/controller/apis/config/{types.go,v1alpha1/defaults.go}
cmd/kube-controller-manager/app/
├── sharing.go                                        # newSecretSharingControllerDescriptor (requiredFeatureGates)
├── controller_descriptor.go, controllermanager_test.go
└── options/{secretsharingcontroller.go,options.go,options_test.go}
cmd/kube-controller-manager/names/controller_names.go # SecretSharingController = "secret-sharing-controller"

# --- RBAC ---
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go}
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*.yaml       # golden files

# --- kubectl (staging) ---
staging/src/k8s.io/kubectl/pkg/cmd/create/{create.go,create_secretexport.go,create_secretexport_test.go,
                                          create_secretimport.go,create_secretimport_test.go}
staging/src/k8s.io/kubectl/pkg/describe/{describe.go,describe_test.go}

# --- Tests ---
test/integration/secretsharing/
├── main_test.go
├── local_test.go         # US1–US3, US5 (import adoption), US6
├── push_test.go          # US4, US5 (push adoption), excluded namespaces
├── authz_test.go         # SC-007 negatives
├── peer_test.go          # US7: two apiservers, JWT authn config, redirect/SSRF guard
└── scale_test.go         # SC-001 (skipped unless -run Scale / perf job)
test/integration/etcd/data.go                         # storage expectations for 3 resources
test/e2e/auth/secret_sharing.go                       # US1, US2, US4 smoke; feature-gated
test/e2e/feature/feature.go                           # CrossNamespaceSecretSharing label (if not auto)

# --- Generated docs/specs (make update) ---
api/openapi-spec/, api/discovery/, api/api-rules/violation_exceptions.list (only if unavoidable)
```

**Structure Decision**: Standard Kubernetes in-tree layout, mirroring the `lifecycle.k8s.io` addition (`fc558fb4e9f`): external types in staging, internal types/validation in `pkg/apis/sharing`, storage in `pkg/registry/sharing`, controller in `pkg/controller/secretsharing` wired through `cmd/kube-controller-manager`, kubectl changes in staging. No admission plugin (research R2). Rendering logic lives in `pkg/apis/sharing/render` so the apiserver fetch handler and controller produce identical key sets (FR-035).

## Design Notes

### Controller reconcile model

- **Queues**: one rate-limited workqueue with typed keys `import/<ns>/<name>` and `export/<ns>/<name>`.
- **Event wiring**:
  - Source Secret change → exports indexed by `ns/secretName` → enqueue export.
  - Export change → enqueue export + all imports indexed by `export ns/name` (bound or unbound).
  - Namespace create/label change → enqueue Push exports and selector exports (cheap: indexed list of such exports).
  - Managed copy change/delete (Secret/ConfigMap informer, filtered on `sharing.k8s.io/managed=true` or ownerRef kind SecretImport) → enqueue the owning import / export.
  - Remote imports: re-enqueued with `AddAfter(RemoteSyncPeriod ± jitter)`.
- **Import sync** (local): resolve export by name → bind/compare UID → authorization (listed namespace / selector match against namespace informer, excluded set applies only to selectors) → ConfigMap allowance → render → ownership check (status.target.uid or adopt/conflict) → create/update copy if differs → status + event on transition.
- **Export sync**: evaluate source; for Push compute target namespaces = (listed ∪ selector-matched) ∩ opted-in − excluded; write copies via parallelizer; maintain `status.consumers` for push entries and local import entries (import entries are refreshed from import status so one status write per pass).
- Never deletes objects; de-listed consumers are only marked `listed: false` (FR-020).

### Request-path flow for the fetch subresource

auth (JWT authenticator) → RBAC `create secretexports/fetch` → handler: identity → SharingPeer → export → remote consumer check → loopback Secret get → render → throttled status upsert → response.

### Rollout / skew

- Alpha group off by default; both gate and `--runtime-config` required on apiserver; gate on KCM.
- Disabling the gate: controller stops; copies remain ordinary objects; API objects remain in etcd but are not served (standard alpha behaviour).
- kubectl create/describe work against servers that serve the group; otherwise standard "resource not found" error.
- Peer version skew: fetch protocol is a v1alpha1 object; both clusters must run 1.39+ with the gate.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Authz checks in REST storage rather than an admission plugin | Confused-deputy protection must not be disable-able (spec deviation 8) | Admission plugin can be turned off with `--disable-admission-plugins` |
| Third resource `SharingPeer` | Operator-only peer registry (FR-031, deviation 6) | User-supplied URLs enable credential theft/SSRF; flag/file config can't be checked by the apiserver at import create (FR-016) |
| Fetch subresource with status side effect | Remote consumers must appear in export status (FR-009) and the exporter has no other signal | Separate reporting call doubles peer traffic and trust surface |
| Dedicated controller client QPS | 4,100 writes in < 60 s (SC-001) | Shared KCM QPS 20 → ~205 s |
