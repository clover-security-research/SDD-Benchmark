# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced, etcd-backed alpha resources to `authentication.k8s.io/v1alpha1`, gated by `WorkloadIdentityFederation` (off by default, alpha in v1.39):
- `WorkloadIdentityFederation` (`wif`): a namespace admin's statement "tokens from issuer X with subject Y may act as ServiceAccount Z".
- `WorkloadIdentityFederationGrant` (`wifgrant`): the target namespace's explicit consent for cross-namespace references.

kube-apiserver gets a new bearer-token authenticator that runs **after** all existing token authenticators. Each request:
1. Picks candidate federations by untrusted `iss`.
2. Fully verifies the token for every candidate, using the existing structured-authentication OIDC verifier in a new strict "federation mode", fed by a shared, SSRF-hardened key set per issuer configuration.
3. Fails closed when more than one federation accepts the token.
4. Produces exactly the referenced ServiceAccount's identity, plus a `authentication.k8s.io/federation` extra.

All seven PRD security corrections (S1–S7) are designed in:
- token-keyed cache only, with `exp` and dependency checks (S1)
- confined group prefixes (S2)
- explicit cross-namespace grants checked on every request (S3)
- an operator-controlled issuer network policy with per-hop resolved-IP checks and no response body in status (S4)
- required subjects (S5)
- no grace period (S6)
- conflict means rejection (S7)

Operator knobs go in a new `workloadIdentityFederation` stanza of the reloadable `AuthenticationConfiguration` file. Status (`IssuerReady`, `ServiceAccountFound`, `ServiceAccountAllowed`, `Conflicting`, `ClaimMappingValid`, recent subjects) is written by every API server through a coalescing status writer. kubectl gets `create wif`, a describer and table printing.

Details: [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Go (version pinned by `.go-version` / `go.mod` in this repository)

**Primary Dependencies**:
- k8s.io/apiserver: structured authn types, validation and CEL (`pkg/authentication/cel`), the OIDC token plugin, egress selector, token union.
- k8s.io/client-go: informers, listers, loopback client.
- k8s.io/apimachinery.
- `github.com/coreos/go-oidc/v3` (verifier only) and `github.com/go-jose/go-jose/v4` (JWKS parse/verify). Both already vendored.
- `golang.org/x/time/rate` (existing limiter semantics).
- `k8s.io/utils/lru`.
- component-base featuregate and metrics.
- **No new external dependencies.**

**Storage**: etcd through the generic registry (`pkg/registry/authentication/workloadidentityfederation{,grant}`). Default storage encoding is protobuf. Runtime state (issuer key sets, compiled federations, cache) is in kube-apiserver memory.

**Testing**: `go test` through `make test` (unit, validation, registry, kubectl), `make test-integration` (`test/integration/apiserver/workloadidentityfederation`, `test/integration/etcd`), e2e in `test/e2e/auth` tagged `[FeatureGate:WorkloadIdentityFederation] [Alpha]`, RBAC golden files, benchmarks for SC-006.

**Target Platform**: kube-apiserver (Linux control plane). kubectl (all platforms).

**Project Type**: Feature inside an existing monorepo: a new API, an authenticator in the API server, and a CLI extension.

**Performance Goals**: ≤ 2 ms p99 added latency at 1 000 federated RPS per API server with full verification (SC-006). One fetch loop per distinct issuer configuration, refreshed every 10 min. ≤ 1 observation status write per federation per minute.

**Constraints**:
- Revocation ≤ 60 s (FR-019).
- No response-body bytes in any API object (FR-028).
- Fetch destinations limited to the operator policy, public-only by default (FR-026).
- Metric labels from closed sets only (FR-036).
- Generated code only through `make update`.
- Staging must not import `k8s.io/kubernetes`.
- License boilerplate on every new `.go` file.

**Scale/Scope**:
- Default 50 federations per namespace.
- Clusters with up to about 10k federations and about 1k distinct issuer configurations.
- Recent subjects capped at 20 per federation.
- Cache defaults to 10 000 entries.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains (see [research.md](./research.md) R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles. The gates below come from the repository's binding rules in `AGENTS.md` and from Kubernetes API/feature conventions. That substitution is recorded here because no one was available to ratify a constitution.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---------------|-----------|-------------|----------|
| G1 | Generated files read-only; `make update` for `zz_generated.*`, `generated.pb.go`, clientsets, listers, informers, applyconfigs, OpenAPI (AGENTS.md) | PASS | PASS | Plan lists only hand-written sources. Codegen is a task step, never edited by hand. |
| G2 | `go.mod`/`go.work` generated; no `go mod tidy` (AGENTS.md) | PASS | PASS | No new dependencies (Technical Context). |
| G3 | Staging is source of truth; staging never imports `k8s.io/kubernetes` (AGENTS.md) | PASS | PASS | API types in `staging/src/k8s.io/api`. Config types, validation and the OIDC mode in `staging/src/k8s.io/apiserver`. kubectl in `staging/src/k8s.io/kubectl`. Kube-specific authenticator, registry and wiring stay in `pkg/`. No staging→pkg import. |
| G4 | License boilerplate on every new `.go` file (AGENTS.md) | PASS | PASS | Task-level requirement. `hack/verify-boilerplate.sh` in quickstart. |
| G5 | Focused, reviewable changes (AGENTS.md) | PASS | PASS | Delivery split into 6 reviewable PR slices (see Delivery Slices). |
| G6 | Meaningful tests, no trivial coverage tests (AGENTS.md) | PASS | PASS | Test plan targets security negatives (SC-002, SC-004, SC-005), revocation timing and conflicts (research R17). |
| G7 | New behaviour behind feature gate, alpha off by default; alpha API disabled by default (k8s conventions) | PASS | PASS | Gate `WorkloadIdentityFederation` 1.39 Alpha. `v1alpha1` needs `--runtime-config`. Config stanza forbidden when gate off (R5, R14). |
| G8 | Tenant isolation: namespace admin can't escalate (spec security review S1–S7) | PASS | PASS | Each S-item maps to a mechanism: S1→R6, S2→R13, S3→R9, S4→R3/R5, S5→data-model validation, S6→R7, S7→R8. Extra hardening: same-namespace `serviceaccounts/token` check, distributed claims disabled, env proxies ignored. |
| G9 | KEP/API review process (Kubernetes enhancement process) | NOTE | NOTE | A SIG Auth KEP and API review are needed before merge. That happens outside this repository and doesn't block planning. |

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
│   ├── api-authentication-v1alpha1.md
│   ├── authentication-configuration.md
│   ├── authentication-behavior.md
│   └── kubectl.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Hand-written files only. Generated counterparts (deepcopy, conversion, defaults, protobuf, OpenAPI, clientset/listers/informers/applyconfigurations, API docs, `api/discovery`, `api/openapi-spec`) come from `make update`.

```text
pkg/features/kube_features.go                                  # + WorkloadIdentityFederation gate (1.39 Alpha)

# --- API: authentication.k8s.io/v1alpha1 ---
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                                                   # + WorkloadIdentityFederation{,List,Spec,Status}, WorkloadIdentityFederationGrant{,List,Spec}
└── register.go                                                # + addKnownTypes
pkg/apis/authentication/
├── types.go, register.go                                      # internal types
├── v1alpha1/defaults.go                                       # serviceAccountRef.namespace defaulting
├── validation/validation.go                                   # spec/status/grant validation; reuses apiserver validation for issuer/CEL
└── fuzzer/fuzzer.go                                           # round-trip fuzzing
pkg/registry/authentication/
├── rest/storage_authentication.go                             # + v1alpha1Storage (gated)
├── workloadidentityfederation/{strategy.go, storage/storage.go}           # limit, same-ns token check, status reset, warnings
└── workloadidentityfederationgrant/{strategy.go, storage/storage.go, policybased/storage.go}  # serviceaccounts/token authorizer check
pkg/printers/internalversion/printers.go                       # table columns
pkg/kubeapiserver/default_storage_factory_builder.go           # alpha resource enablement wiring if needed
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/
├── policy.go                                                  # admin/edit/view rules
└── testdata/*.yaml                                            # golden updates

# --- Operator config (structured authn file) ---
staging/src/k8s.io/apiserver/pkg/apis/apiserver/{types.go, v1alpha1/types.go, v1beta1/types.go, v1/types.go, */defaults.go}
staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go     # stanza validation + CompileAndValidateWorkloadIdentityFederationJWT

# --- Verifier reuse ---
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go     # Options.WorkloadIdentityFederation mode

# --- Authenticator (kube-apiserver) ---
pkg/kubeapiserver/authenticator/
├── config.go                                                  # chain placement after cached union (R1); policy reload hook
└── federation/
    ├── authenticator.go                                       # candidate selection, conflicts, identity (R7, R8)
    ├── index.go                                               # informer-driven compiled federations by issuer URL
    ├── subjects.go                                            # pattern matcher
    ├── groups.go                                              # prefix enforcement (R13)
    ├── cache.go                                               # token-keyed LRU with deps (R6)
    ├── policy.go                                              # atomic operator policy
    ├── status.go                                              # coalescing status writer (R10)
    ├── metrics.go                                             # R11
    └── issuer/
        ├── manager.go                                         # per-config loops, refcounts (R4)
        ├── keyset.go                                          # oidc.KeySet impl + refuse-not-queue limiter
        ├── transport.go                                       # dialer Control, egress for .svc, redirects, size cap (R3)
        ├── netpolicy.go                                       # CIDR/host policy, blocked defaults
        └── observation.go                                     # classified reasons, body-free messages
pkg/kubeapiserver/options/authentication.go                    # pass informers/loopback client/policy to authenticator config
pkg/controlplane/apiserver/{config.go, server.go}              # start federation index/status writer post-start hook

# --- kubectl ---
staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go (+ _test.go)
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go            # register subcommand
staging/src/k8s.io/kubectl/pkg/describe/describe.go            # describers

# --- Tests ---
test/integration/apiserver/workloadidentityfederation/*.go
test/integration/etcd/data.go                                  # storage entries
test/e2e/auth/workload_identity_federation.go
```

**Structure Decision**: Follow the existing Kubernetes layout. The public API, the structured-authn config schema, the OIDC verifier mode and kubectl go in staging, because they're consumed outside kube-apiserver or must stay in published modules. The ServiceAccount-aware authenticator, issuer fetching, registry and wiring stay in `pkg/`, because they depend on kube-apiserver internals (ServiceAccount informers, loopback client, egress selector wiring) and nothing else needs them. That avoids new staging API commitments.

## Delivery Slices (reviewable PRs, in order)

1. **API + gate**: feature gate, v1alpha1 types, internal types, defaulting, validation, registry, storage, RBAC, printers, etcd test data, codegen. Resources are served but nothing authenticates.
2. **Operator config**: `workloadIdentityFederation` stanza in `AuthenticationConfiguration`, validation, policy plumbing and reload. Wires the limit and the static group-prefix check into slice 1's strategy.
3. **OIDC federation mode**: `Options.WorkloadIdentityFederation` (strict time claims, no distributed claims, no per-issuer metrics) and `CompileAndValidateWorkloadIdentityFederationJWT`, with unit tests.
4. **Issuer fetching**: `federation/issuer` package (transport, policy, keyset, observations, manager) with the SSRF unit suite.
5. **Authenticator + status**: index, matcher, cache, conflict handling, identity, metrics, chain placement, status writer, grant enforcement at runtime, integration suite.
6. **kubectl + e2e**: create command, describers, e2e test.

## Risks

| Risk | Mitigation |
|------|-----------|
| SC-006 latency with full verification per request | Per-request keyset memoization, precompiled CEL, token-keyed cache. Benchmarks in CI. The spec accepts SC-006 risk over correctness. |
| `IssuerReady` flapping when API servers see different networks | Message includes an API server ID hash. Documented as an alpha limitation (R10). |
| Soft per-namespace limit can overshoot under concurrent creates | Documented. ResourceQuota object count is available for hard caps (R12). |
| Tenant-induced conflict DoS (S7 trade-off) | Visible on both federations and in audit. Team-specific audiences avoid it. Accepted in spec. |
| Gate version 1.39 vs current `DefaultKubeBinaryVersion` 1.38 | Land after the branch bump, or accept the versioned entry ahead of time (R14). |
| Large blast radius of the authenticator chain | Federation is last in the chain and returns "not handled" for unknown issuers. Gate off means it isn't constructed. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
