# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Add an alpha, gated `authentication.k8s.io/v1alpha1` `WorkloadIdentityFederation` namespaced API plus a
token authenticator that runs after every operator-configured authenticator. For a candidate federation
(matched by issuer URL), the API server verifies the presented token's signature and time claims on every
request using a key set shared per issuer, evaluates audience, subject and CEL claim rules, requires the
target ServiceAccount to currently exist, and returns that ServiceAccount's identity plus mapped
non-reserved groups and extra. Design departures required by the spec are implemented as specified:
cross-namespace consent through a new `federate` RBAC verb recorded against the creator (R7), a
post-verification-only evaluation cache (R5), no deleted-SA grace period, and restricted issuer fetch
destinations (R8). Status (`IssuerReady`, `ServiceAccountFound`, `recentSubjects`) is written by an
in-apiserver controller with write limiting. kubectl gains `create wif` and `describe`.

## Technical Context

**Language/Version**: Go (version from repo `go.mod`/`.go-version`)

**Primary Dependencies**: `k8s.io/apiserver` (authenticator chain, CEL authn compiler, egress selector,
generic registry), `k8s.io/api`, `k8s.io/client-go` generated informers/listers, `github.com/coreos/go-oidc`
(vendored, already used by the OIDC authenticator), `k8s.io/kubectl`, `k8s.io/component-base/metrics`

**Storage**: etcd via the generic registry (`WorkloadIdentityFederation`); in-memory issuer key sets and
caches (not persisted)

**Testing**: `go test` unit tests; `test/integration/apiserver/oidc` and `test/integration/auth`
integration tests; benchmark for FR-025; bootstrap-policy and metrics golden fixtures

**Target Platform**: Linux `kube-apiserver` (all supported platforms), `kubectl`

**Project Type**: Kubernetes monorepo: API type + apiserver registry + authenticator + CLI

**Performance Goals**: ≤ 2 ms p99 added latency at 1 000 federated req/s per API server, ≥ 90% repeated
subjects (FR-025); revocation ≤ 60 s (FR-024)

**Constraints**: Every token verified per request (no cache substitutes); bounded status writes (≤ 1 per
federation per 60 s per API server); fetch bodies ≤ 1 MiB and condition text ≤ 1 KiB; no unbounded
metric labels; stays out of `tokencache`

**Scale/Scope**: 140-cluster fleets; default ≤ 50 federations per namespace; cache ≤ 10 000 entries

No NEEDS CLARIFICATION remain; see [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template (no ratified principles), so there
are no project-constitution gates. The repository's `AGENTS.md` constraints are used as the gate set:

| Gate | Status |
|---|---|
| Generated files never hand-edited (`zz_generated.*`, `generated.pb.go`); run `make update` | Pass: tasks use codegen only |
| `go.mod`/`go.work` untouched; no `go mod tidy`; use `hack/pin-dependency.sh` + `hack/update-vendor.sh` if needed | Pass: no new dependencies planned (go-oidc already vendored) |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | Pass: engine is in staging and takes interfaces; wiring is in `pkg/` |
| License header on every new `.go` file | Pass (task requirement) |
| Focused changes, meaningful tests only | Pass: tests map to FRs/SCs |
| Error messages actionable | Pass: contracts specify message forms |

Post-design re-check: still pass. Open item for human review: SIG Auth sign-off on `federate` (A1) and a
KEP (A10); neither blocks the plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-v1alpha1.md
│   ├── operator-surface.md
│   ├── kubectl.md
│   └── issuer-fetch.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/          # types.go, register.go (+ generated: deepcopy, protobuf, swagger)
pkg/apis/authentication/                                  # internal types, register.go
pkg/apis/authentication/v1alpha1/                         # defaults, conversion (generated conversion)
pkg/apis/authentication/validation/                       # WIF validation (CEL via apiserver compiler adapter)
pkg/registry/authentication/workloadidentityfederation/   # strategy, storage, cap, consent, creator stamping
pkg/registry/authentication/rest/storage_authentication.go  # v1alpha1 storage map, gate check, authorizer
pkg/controlplane/instance.go                              # pass authorizer/config to provider
pkg/kubeapiserver/options/authentication.go               # flags, validation
pkg/kubeapiserver/authenticator/config.go                 # outer union, outside tokencache
pkg/controlplane/apiserver/config.go                      # informers + post-start hook for status writer
pkg/features/kube_features.go                             # gate registration
staging/src/k8s.io/apiserver/pkg/features/kube_features.go  # gate definition
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/   # refactor: export issuer verifier + claim mapper (no behaviour change)
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/  # engine: index, issuer registry, SSRF-safe fetch, cache, consent, metrics
pkg/controlplane/controller/workloadidentityfederation/   # status writer (conditions, recentSubjects)
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/          # policy.go + testdata fixtures (admin/edit/view, federate)
staging/src/k8s.io/client-go/{kubernetes,applyconfigurations,informers,listers}/  # generated
staging/src/k8s.io/kubectl/pkg/cmd/create/                # create_workloadidentityfederation.go
staging/src/k8s.io/kubectl/pkg/describe/describe.go       # describer
pkg/printers/internalversion/                             # printer columns
test/integration/apiserver/oidc/ , test/integration/auth/ # integration tests
test/instrumentation/testdata/                            # metrics stability list
api/openapi-spec/, api/discovery/                         # generated
```

**Structure Decision**: Follow the existing Kubernetes layout: public types in staging `k8s.io/api`,
internal/versioned/validation in `pkg/apis`, REST in `pkg/registry`, wiring in `pkg/kubeapiserver` and
`pkg/controlplane`, reusable authenticator logic in staging `k8s.io/apiserver` so it cannot import
`k8s.io/kubernetes`. The status writer lives in `pkg/controlplane/controller` like other control-plane
controllers.

## Key Design Decisions (see research.md)

1. Types in `authentication.k8s.io/v1alpha1`; CEL/mapping logic reused from the OIDC authenticator via a
   behaviour-preserving refactor (R1, R2).
2. Engine appended outside the `tokencache` wrapper and after webhook (R3).
3. Per-request verification; cache only post-verification claim evaluation, keyed by verified-claims hash,
   bounded by token expiry; SA looked up per request (R5, R6).
4. Consent: `federate` verb on target SA, checked at write and (≤ 30 s cached) at use, as the recorded
   creator; creator stored in system-owned `status.federationCreator` (R7).
5. Issuer fetch: shared per `(url, discoveryURL, caHash)`, connect-time IP policy, per-hop redirect checks,
   no env proxy, `.svc` opt-in (R8); condition text strictly URL/status/≤1 KiB/error (R9).
6. Status writer with 60 s write limiting, merge-on-flush (R10); cap in registry create (R11).

## Risks

- **2 ms budget**: unproven until the benchmark runs (A2). Mitigation: claim-evaluation cache; budget
  revisited if missed, not verification.
- **Webhook sees federated tokens first** (R3). Documented.
- **Soft cap under concurrent creates** (R11).
- **Refactoring `oidc.go`** risks regressions; mitigated by existing tests running unchanged.
- **Multi-writer status**: deterministic messages and merge-on-flush (R9, R10).

## Complexity Tracking

No constitution violations to justify.
