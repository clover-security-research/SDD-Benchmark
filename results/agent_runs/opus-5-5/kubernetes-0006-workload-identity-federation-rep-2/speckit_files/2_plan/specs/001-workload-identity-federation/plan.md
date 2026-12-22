# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced `WorkloadIdentityFederation` resource (`authentication.k8s.io/v1alpha1`, gate `WorkloadIdentityFederation`, alpha in 1.39, off by default). It lets a namespace admin trust short-lived OIDC tokens from a named external issuer, restricted to explicit subject patterns, as a specific ServiceAccount.

Technical approach:

- **API and registry**: built-in type with `/status`, hand-written validation that reuses the structured authentication configuration's CEL validation, and a registry strategy that enforces same-namespace token rights or cross-namespace consent (a ServiceAccount annotation), reserved issuers, group-prefix policy and the per-namespace limit.
- **Authenticator**: appended last to kube-apiserver's token union, so operator-configured authenticators always win. Indexed by exact `iss`. Verifies every token's signature and a 60 s-skew time window. Reuses only CEL evaluation results, keyed on the referenced claims and the federation and ServiceAccount resourceVersions. Produces the bound-ServiceAccount identity plus federation extra. Fails closed on ambiguity and on informer staleness.
- **Issuer fetching**: one shared key cache per (issuer URL, discovery URL, CA), 10-minute refresh, rate-limited single-flight refresh on unknown `kid` that refuses rather than queues, 1 MiB / 10 s limits. Outbound connections go through a dial-time destination policy (SSRF defence) checked on every resolved address and redirect hop. No environment proxies.
- **Status**: a leader-elected condition controller in kube-apiserver owns `IssuerReady` and `ServiceAccountFound`. Every API server flushes recent subjects and `Ambiguous`/`MappingValid` observations at most every 30 s per federation.
- **Operator settings**: a new `WorkloadIdentityFederationConfiguration` file (`apiserver.config.k8s.io/v1alpha1`).
- **Tooling and defaults**: `kubectl create wif`, a describer, printer columns, RBAC defaults, metrics with bounded labels.

All nine security departures from the PRD recorded in the spec are implemented as specified. Research decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27.0`), Kubernetes v1.39 development branch.

**Primary Dependencies** (all already vendored, no new modules):
- `k8s.io/apiserver`: token union, `authenticator.WrapAudienceAgnosticToken`, structured authn validation and the CEL compiler (`pkg/authentication/cel`), OIDC authenticator (refactored to export a `ClaimsEvaluator`), egress selector
- `github.com/coreos/go-oidc/v3` v3.22.0 (verifier over a custom `KeySet`), `github.com/go-jose/go-jose/v4` v4.1.9
- `golang.org/x/time/rate`, `golang.org/x/sync/singleflight`, `k8s.io/utils/lru`
- `k8s.io/client-go` informers/listers, `tools/leaderelection`
- `k8s.io/component-base/metrics`, `featuregate`

**Storage**: etcd through the standard generic registry (`authentication.k8s.io/v1alpha1` storage version). In-memory per API server: federation index, issuer key cache, evaluation-reuse LRU, observation buffer.

**Testing**: `go test` unit tests and benchmarks (`make test`), integration tests (`make test-integration`, `test/integration/auth`, `test/integration/etcd`), e2e (`test/e2e/auth`, `[Feature:WorkloadIdentityFederation]`), `make verify` (codegen, OpenAPI, featuregates, boilerplate, golangci-lint), and API round-trip/fuzz tests via `pkg/api/testing`.

**Target Platform**: kube-apiserver (Linux, all supported architectures); kubectl (Linux/macOS/Windows).

**Project Type**: Kubernetes core: API type + registry + authenticator in kube-apiserver + CLI (kubectl) changes in staging.

**Performance Goals**: ≤ 2 ms p99 added latency at 1 000 federated rps per API server with fresh tokens (SC-003). Target ≤ 1 ms in `BenchmarkAuthenticate`. Non-federated tokens: unchanged latency (only reached when every other authenticator failed; ≤ 20 µs for an unknown `iss`). Gate off: zero change (SC-007).

**Constraints**: revocation ≤ 60 s (FR-019); per-token signature verification, never an identity cache (FR-020); issuer fetch ≤ 1 MiB / 10 s per document, ≥ 10-minute refresh, unknown-`kid` refresh ≤ 6/min burst 3 per issuer, refusing when empty; status writes ≤ 1 per 30 s per federation per API server; metric labels bounded; no response bodies in status; staging must not import `k8s.io/kubernetes`; generated files only via `make update`.

**Scale/Scope**: ≤ 50 federations per namespace by default (operator-tunable); ≤ 200 distinct issuers cluster-wide by default; design partners up to 140 clusters and 100+ product teams per central CI namespace; evaluation-reuse LRU 10 000 entries.

No NEEDS CLARIFICATION items remain. Every open point was decided in [research.md](./research.md), and those needing stakeholder confirmation are tagged **(confirm at KEP)** there.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. Gates are taken from the repository's binding instructions (`AGENTS.md`) and standard Kubernetes API/feature policy instead. Running `/speckit-constitution` to ratify these is recommended but out of scope for this step.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Generated files read-only; regenerate via `make update` (AGENTS.md) | PASS | PASS | Contracts list generated outputs as products of `make update` only |
| G2 | `go.mod`/`go.work` not hand-edited, no `go mod tidy` (AGENTS.md) | PASS | PASS | No new dependencies; all used modules are already vendored |
| G3 | Staging is source of truth and never imports `k8s.io/kubernetes` (AGENTS.md) | PASS | PASS | Staging changes are limited to API types (`k8s.io/api`), the config kind, the exported validation helper (`k8s.io/apiserver`) and kubectl. Kube-specific logic stays in `pkg/` |
| G4 | Boilerplate header on every new `.go` file (AGENTS.md) | PASS | PASS | Enforced by `hack/verify-boilerplate.sh` in quickstart §6 |
| G5 | Focused, reviewable changes; tests that matter, no trivial coverage tests (AGENTS.md) | PASS | PASS | Work splits into independently reviewable commits (staging refactor → API → registry → authenticator → issuer → status → kubectl/RBAC → tests). Test plan targets spec scenarios and security properties (research R21) |
| G6 | Actionable, specific error messages (AGENTS.md) | PASS | PASS | Error contract in [contracts/workloadidentityfederation-api.md](./contracts/workloadidentityfederation-api.md) and [contracts/kubectl.md](./contracts/kubectl.md) |
| G7 | Alpha features gated, off by default, no behaviour change when off (Kubernetes feature policy, FR-033) | PASS | PASS | Gate in `pkg/features`; resource, authenticator, informers, controller and flag all conditional (R4, R17) |
| G8 | Packages lowercase single word matching directory (AGENTS.md) | PASS | PASS | `federation`, `issuer`, `workloadidentityfederation` |
| G9 | No privilege escalation by namespace-scoped users (Kubernetes API review norm, spec security decisions) | PASS | PASS | R3 authz/consent on every spec change, R15 group policy, R16 reserved issuers, R7 destination policy |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── workloadidentityfederation-api.md
│   ├── authentication-behavior.md
│   ├── operator-configuration.md
│   └── kubectl.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# API types (external, staging) + generated
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                                  # + WorkloadIdentityFederation{,Spec,Status,List} and nested types, constants
└── register.go                               # + addKnownTypes
staging/src/k8s.io/api/testdata/HEAD/         # regenerated roundtrip fixtures
staging/src/k8s.io/client-go/                 # regenerated clientset/listers/informers/applyconfigurations
api/openapi-spec/, api/discovery/             # regenerated

# Internal API, conversion, defaults, validation
pkg/apis/authentication/
├── types.go, register.go                     # internal types
├── v1alpha1/defaults.go                      # serviceAccountRef.namespace defaulting
├── validation/validation.go                  # ValidateWorkloadIdentityFederation{,Update,StatusUpdate}, subject grammar
└── fuzzer/fuzzer.go                          # fuzz funcs for new types
pkg/api/testing/                              # roundtrip/defaulting coverage via existing harness

# Registry
pkg/registry/authentication/
├── rest/storage_authentication.go            # + v1alpha1Storage gated on WorkloadIdentityFederation
└── workloadidentityfederation/
    ├── strategy.go                           # create/update/status strategies, limit, reserved issuers, group policy
    ├── authz.go                              # serviceaccounts/token SAR + consent check (VAP authz.go pattern)
    ├── strategy_test.go, authz_test.go
    └── storage/storage.go, storage_test.go
pkg/printers/internalversion/printers.go      # table columns

# Authenticator, issuer cache, status flushing (kube-apiserver only)
pkg/serviceaccount/federation/
├── authenticator.go                          # AuthenticateToken, candidate selection, ambiguity
├── index.go                                  # informer-driven atomic index, compiled federations
├── subject.go                                # pattern grammar shared with validation
├── evaluation.go                             # ClaimsEvaluator adapter + reuse LRU (referenced-claims key)
├── consent.go                                # annotation parsing, memoized per SA resourceVersion
├── status.go                                 # observation buffer + 30 s flusher
├── metrics.go
└── *_test.go                                 # incl. BenchmarkAuthenticate
pkg/serviceaccount/federation/issuer/
├── cache.go                                  # IssuerKey → Entry, refcount, cap ordering
├── entry.go                                  # discovery+JWKS fetch, refresh, singleflight, limiter, oidc.KeySet
├── client.go                                 # destination-policy dialer, redirects, TLS, egress selector for .svc
├── policy.go                                 # default deny ranges, allow-lists
├── diagnostics.go                            # FetchResult → categorized reason/message (no bodies)
└── *_test.go

# Condition controller
pkg/controlplane/controller/workloadidentityfederation/
├── controller.go                             # leader-elected; IssuerReady, ServiceAccountFound, clears Ambiguous/MappingValid
└── controller_test.go
pkg/controlplane/apiserver/server.go          # post-start hooks: informers + controller (gated)

# Wiring and options
pkg/features/kube_features.go                 # WorkloadIdentityFederation gate (1.39 alpha)
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # regenerated
pkg/kubeapiserver/authenticator/config.go     # append federation authenticator last (gated)
pkg/kubeapiserver/options/authentication.go   # --workload-identity-federation-config-file, plumbing

# Staging apiserver: config kind + shared CEL helpers
staging/src/k8s.io/apiserver/pkg/apis/apiserver/
├── types.go, v1alpha1/types.go, v1alpha1/defaults.go, register.go   # WorkloadIdentityFederationConfiguration
└── validation/validation.go                  # + ValidateWorkloadIdentityFederationConfiguration,
                                              #   + ValidateClaimValidationRulesAndMappings (exported wrapper)
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/
├── claims_evaluator.go                       # extracted ClaimsEvaluator (groups, extra, validation rules)
└── oidc.go                                   # jwtAuthenticator uses ClaimsEvaluator, no behaviour change

# RBAC defaults
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml   # regenerated

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/create/
├── create.go                                 # register subcommand
├── create_workloadidentityfederation.go
└── create_workloadidentityfederation_test.go
staging/src/k8s.io/kubectl/pkg/describe/describe.go, describe_test.go

# Tests
test/integration/auth/workloadidentityfederation_test.go
test/integration/etcd/data.go                 # + storage entry
test/e2e/auth/workload_identity_federation.go
```

**Structure Decision**: Kubernetes monorepo layout. External API and reusable apiserver/kubectl code go in `staging/src/k8s.io/*`. Kube-apiserver-specific logic goes in `pkg/` beside the existing ServiceAccount authenticator (`pkg/serviceaccount`) and registry (`pkg/registry/authentication`). Controllers that run inside kube-apiserver go in `pkg/controlplane/controller`, matching existing placement.

## Implementation sequencing (input for /speckit-tasks)

1. **Staging refactor** (no behaviour change): extract `ClaimsEvaluator` and export `ValidateClaimValidationRulesAndMappings`. Existing tests must pass unchanged.
2. **Feature gate + API types + `make update`**: internal types, defaults, validation, fuzzer, registry, storage, printers, etcd data, RBAC.
3. **Config kind + flag**.
4. **Issuer package**: policy, client, entry, cache, diagnostics.
5. **Authenticator**: index, consent, evaluation reuse, authenticator, metrics; wire into `config.go`.
6. **Status**: flusher, leader-elected controller, post-start hooks, readiness check.
7. **kubectl**: create, describe.
8. **Integration and e2e tests**, then the benchmark gate (SC-003).

Stories map as follows: US1 = steps 1-5; US2 = step 5 (index/consent) + integration timing; US3 = steps 4 and 6 + describer; US4 = registry authz/consent; US5 = reserved issuers + destination allow-lists; US6 = group policy; US7 = default audience + kubectl.

## Risks

| Risk | Mitigation |
|---|---|
| Staging `oidc` refactor regresses structured authentication | Pure extraction; full existing `oidc_test.go` suite unchanged; separate commit |
| HA status flapping or write amplification | Single leader for conditions; per-server 30 s batching with conflict-drop (R12) |
| SSRF bypass (rebinding, IPv6 forms, redirects) | Dial-time check on resolved address, `Unmap()`, per-hop re-dial, proxies disabled; dedicated tests (R7) |
| Latency budget with per-token verification | Benchmark gate; CEL reuse keyed on referenced claims; federation authenticator last (R8) |
| Informer partition keeps revoked access | Fail closed after 30 s unsynced (R9) |
| Interpretations needing confirmation | FR-028 per-server write bound, cross-namespace consent-only rule, no proxy support, `MappingValid` condition: listed in research as **(confirm at KEP)** |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
