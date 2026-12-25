# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` (checkout is a detached HEAD; no branch exists) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Add an alpha, namespaced `WorkloadIdentityFederation` (`wif`) resource to `authentication.k8s.io/v1alpha1`, behind the `WorkloadIdentityFederation` feature gate. It is served by kube-apiserver and consumed by a new bearer-token authenticator that runs after every operator-configured authenticator.

Approach, with reasons in [research.md](research.md):

- **Authenticator.** It lives in `k8s.io/kubernetes` (`pkg/kubeapiserver/authenticator/federation`) because it reads WIF, ServiceAccount and consent state from the loopback informers. It reuses the OIDC authenticator's JWT verification, claim-mapping and CEL machinery. That machinery is first extracted from `jwtAuthenticator` into an exported, behaviour-preserving helper (SC-007).
- **Verification on every request.** Signature, time window, audience, subject and validation rules are checked on every request. The only cache holds derived mapping output, keyed on a hash of the verified payload. It is capped at the token's `exp` and is never consulted before verification (FR-011, FR-020).
- **Revocation.** The WIF object, ServiceAccount and consent annotation are read from informer listers on every request, so revocation takes effect as fast as the watch delivers (≤60 s, FR-018).
- **Issuer manager.** One manager per API server keeps a ref-counted, per-issuer-URL entry. It holds a shared remote key set, fetch scheduling (create/update, every 10 min, rate-limited on unknown `kid`) and the SSRF policy. A status controller fans each fetch result out to every federation using that issuer. It writes only on change, and batches `recentSubjects` per federation.
- **Operator surface.** Four kube-apiserver flags for the namespace limit, cache lifetime, group prefixes and issuer host policy. RBAC bootstrap policy, `kubectl create workloadidentityfederation`, `kubectl describe wif` and the metrics from FR-024 are included.

## Technical Context

**Language/Version**: Go (version pinned by the repo's `.go-version`); no new language or toolchain.

**Primary Dependencies**: Existing only: `github.com/coreos/go-oidc` (via the vendored OIDC authenticator), `k8s.io/apiserver` authentication CEL, `k8s.io/client-go` informers and listers, `k8s.io/component-base` metrics and featuregate, `k8s.io/kubectl` create/describe helpers. No new modules, so `hack/pin-dependency.sh` and `hack/update-vendor.sh` are not needed.

**Storage**: etcd through the generic registry (`authentication.k8s.io/workloadidentityfederations`). The resource is namespaced with a status subresource. The consent marker is an annotation on `ServiceAccount` (no new field). Issuer keys and the mapping cache are in-memory only.

**Testing**: `go test` unit tests (validation, strategy, authenticator, issuer manager, SSRF policy, kubectl); `test/integration/apiserver/oidc` style integration tests with a fake issuer; API roundtrip/fuzz tests via the existing `pkg/api/testing`; `test/integration/auth` RBAC bootstrap golden files; `test/cmd` kubectl shell tests; a benchmark proving FR-019. E2E is deferred (alpha, no node dependency).

**Target Platform**: Linux, kube-apiserver (control plane). kubectl on all client platforms.

**Project Type**: Kubernetes core (multi-module monorepo with `staging/`); API type, registry, authenticator, controller, CLI.

**Performance Goals**: ≤2 ms p99 added latency at 1,000 federated req/s per API server with a distinct token per request (FR-019, SC-003). Proven by benchmark, see R-5.

**Constraints**: Signature and time checks on every request; no outbound fetch triggered by unauthenticated tokens from unknown issuers; bounded response sizes; revocation ≤60 s; zero behaviour change with the gate off (SC-007); generated files only via `make update`.

**Scale/Scope**: ≤50 federations per namespace by default; hundreds of namespaces; many federations per issuer URL; `recentSubjects` ≤20 per object.

All Technical Context items are resolved; the design decisions behind them are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template, so it defines no project principles. It is not amended here (out of scope for this step). The repository's checked-in rules in `AGENTS.md` serve as the gates:

| Gate | Status |
|------|--------|
| Generated files (`zz_generated.*`, `generated.pb.go`, clients, openapi) only via `make update` | Pass: tasks run `make update`; nothing is hand-edited |
| `go.mod`/`go.work` untouched; no `go mod tidy` | Pass: no new dependencies |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | Pass: API types and the OIDC refactor live in staging. Anything using kube informers or feature gates lives under `pkg/`. |
| License boilerplate on every `.go` file | Pass: carried into tasks |
| Focused, reviewable changes; tests added with the code | Pass: delivered as separable commits (API, registry, issuer manager, authenticator, kubectl, RBAC) |
| API conventions: alpha, gate off by default, gate-off behaviour defined | Pass: FR-001, SC-007 |

Result: no violations; Complexity Tracking not needed. Re-checked after Phase 1: still passes. The design adds no module or dependency, and the new packages sit in existing trees.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-workloadidentityfederation.md
│   ├── operator-flags.md
│   ├── metrics.md
│   └── cli-and-rbac.md
├── checklists/requirements.md
└── tasks.md              # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/          # types.go, register.go (+ generated)
pkg/apis/authentication/                                  # internal types, register.go
pkg/apis/authentication/v1alpha1/                         # defaults/conversion wiring (+ generated)
pkg/apis/authentication/validation/                       # WIF validation (subjects, refs, CEL, limits)
pkg/registry/authentication/workloadidentityfederation/   # strategy.go, status strategy, storage/
pkg/registry/authentication/rest/storage_authentication.go  # serve v1alpha1 resource when gate on
pkg/features/kube_features.go                             # WorkloadIdentityFederation (Alpha 1.38)
pkg/kubeapiserver/options/authentication.go               # flags + ApplyTo wiring
pkg/kubeapiserver/authenticator/config.go                 # append federation token authenticator last
pkg/kubeapiserver/authenticator/federation/               # authenticator, consent, ordering, mapping cache
pkg/kubeapiserver/authenticator/federation/issuer/        # shared issuer manager, fetcher, SSRF policy
pkg/controlplane/controller/workloadidentityfederation/   # status controller (post-start hook)
pkg/controlplane/instance.go                              # storage provider + hook registration
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/          # admin/edit/view rules + testdata golden files
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/  # extract exported claims mapper (no behaviour change)
staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/        # export reusable mapping/rule validation
staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go
staging/src/k8s.io/kubectl/pkg/describe/describe.go       # WIF describer
test/integration/apiserver/federation/                    # end-to-end with fake issuers
test/cmd/                                                 # kubectl create/describe shell tests
```

**Structure Decision**: Follow the existing pattern for an alpha API in a built-in group: versioned types in staging, internal types and registry in `pkg/`, gate in `pkg/features`. The authenticator is in `pkg/kubeapiserver/authenticator/` next to the other built-ins. Only the generic OIDC pieces (claim mapping and CEL validation) are shared through staging, which avoids duplicating CEL semantics (FR-006, FR-007).

## Complexity Tracking

No constitution violations; nothing to justify.
