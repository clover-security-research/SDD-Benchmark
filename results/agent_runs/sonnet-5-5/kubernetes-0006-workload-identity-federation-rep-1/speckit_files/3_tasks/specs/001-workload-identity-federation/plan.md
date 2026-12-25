# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Add a namespaced `WorkloadIdentityFederation` (`wif`) resource to `authentication.k8s.io/v1alpha1`, gated by the alpha feature gate `WorkloadIdentityFederation` (default off, 1.38). A new token authenticator, appended after the kube-apiserver token union (and outside its success cache), so every operator-configured authenticator wins, verifies the JWT signature, expiry and claims on every request against a per-issuer shared key set. It then maps the token to the referenced ServiceAccount's identity. Cross-namespace references need a consent annotation on the target ServiceAccount, and empty `subjects` needs an explicit opt-in field. Operator guardrails are kube-apiserver flags: per-namespace limit, cache TTL, permitted group prefixes, and issuer host allow/deny lists. SSRF-safe fetching is built into the issuer fetcher. A status writer, running off the request path, reports `IssuerReady`, `ServiceAccountFound` and `recentSubjects`. The work also includes RBAC bootstrap roles, metrics, `kubectl describe` and `kubectl create workloadidentityfederation`.

The design reuses the existing `oidc` authenticator machinery (discovery, JWKS, CEL claim mapping and validation, egress selector) rather than forking it. See [research.md](research.md) for the decisions.

## Technical Context

**Language/Version**: Go (version pinned by the repo's `go.mod`/`.go-version`)

**Primary Dependencies**: `github.com/coreos/go-oidc` (already vendored, used by the `oidc` authenticator), `k8s.io/apiserver` CEL authentication package, client-go informers/listers, `golang.org/x/time/rate`

**Storage**: etcd, via a new generic registry store for `workloadidentityfederations`. The issuer key cache is in memory only.

**Testing**: Go unit tests (`make test WHAT=...`), API roundtrip/fuzz/validation tests, `test/integration/apiserver/oidc` and `test/integration/auth` integration tests, an e2e test under `test/e2e/auth`, RBAC bootstrap policy testdata, and a kubectl create/describe test.

**Target Platform**: Linux kube-apiserver and kubectl

**Project Type**: Kubernetes monorepo: API types in staging, registry in `pkg/registry`, authenticator in staging apiserver, wiring in `pkg/kubeapiserver` and `cmd/kube-apiserver`

**Performance Goals**: at most 2 ms added p99 at 1,000 federated requests/s per API server, with signature verification on every request (SC-004). The first benchmark is a gate in the implementation tasks. If the budget is missed, the budget is revisited, never the verification (D4).

**Constraints**: Generated files only via `make update`. Do not hand-edit `go.mod`. Staging must not import `k8s.io/kubernetes`. License headers on all `.go` files. Alpha: off by default, objects ignored when the gate is off.

**Scale/Scope**: up to 50 federations per namespace (configurable); many federations sharing one issuer share one fetch loop; the last 20 subjects per federation in status.

All items resolved; no NEEDS CLARIFICATION remain (see research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines no project gates. In its place the plan is checked against the binding rules in `AGENTS.md` and Kubernetes API conventions:

| Gate | Status |
|------|--------|
| Generated files not hand-edited (`make update`) | Pass: types/protobuf/clients/openapi/conversion/deepcopy are generated |
| No `go.mod` edits, no `go mod tidy` | Pass: no new dependencies |
| Staging is source of truth, no `k8s.io/kubernetes` import from staging | Pass: authenticator logic lives in staging apiserver; wiring in `pkg/kubeapiserver` |
| Boilerplate headers | Pass: enforced in tasks |
| Focused, reviewable changes with tests | Pass: split into API, registry, authenticator, wiring, tooling PRs/commits |
| API conventions: alpha gate, versioned validation, status subresource | Pass |
| Existing behavior unchanged with gate off (SC-008) | Pass: all wiring is gate-conditional |

Post-design re-check: Pass. The one point needing SIG Auth sign-off is deviations D1–D5 from the PRD, already flagged in the spec.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── workloadidentityfederation-api.md
│   ├── operator-flags.md
│   └── kubectl.md
└── tasks.md             # created by /speckit-tasks, not this step
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/types.go            # WorkloadIdentityFederation types (generated files via make update)
staging/src/k8s.io/api/authentication/v1alpha1/register.go
pkg/apis/authentication/{types.go,register.go}                      # internal types
pkg/apis/authentication/v1alpha1/{register.go,defaults.go}
pkg/apis/authentication/validation/                                 # validation (+ declarative tags where supported)
pkg/apis/authentication/fuzzer/
pkg/registry/authentication/workloadidentityfederation/             # strategy.go, storage/ (main + status), per-namespace limit
pkg/registry/authentication/rest/storage_authentication.go          # serve v1alpha1 resource when gate on
pkg/features/kube_features.go                                       # WorkloadIdentityFederation gate
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/   # export issuer keyset/fetch + claim mapping pieces for reuse
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/
│                                                                   # authenticator, issuer manager (shared fetch loops),
│                                                                   # SSRF-safe transport, consent check, mapping guardrails,
│                                                                   # recent-subjects recorder, metrics
pkg/kubeapiserver/authenticator/config.go                           # append federation authenticator last in the union
pkg/kubeapiserver/options/authentication.go                         # operator flags
pkg/controlplane/apiserver/ + cmd/kube-apiserver/app/               # informer + status writer post-start hook, wiring
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,testdata}# admin/edit/view rules, gate-conditional
staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go
staging/src/k8s.io/kubectl/pkg/describe/describe.go
test/integration/apiserver/oidc/                                    # federation integration tests
test/integration/auth/                                              # RBAC/selfsubjectreview/tokenreview interactions
test/e2e/auth/                                                      # e2e
test/featuregates_linter/test_data/versioned_feature_list.yaml      # via make update
```

**Structure Decision**: Follow the existing split. Types in staging `k8s.io/api`, internal types and registry in `pkg/`, and reusable authenticator code in staging `k8s.io/apiserver` next to the `oidc` authenticator. Only wiring and flags live in `pkg/kubeapiserver`. The federation package depends on `oidc` and not the other way round.

## Complexity Tracking

No constitution violations. The two non-obvious complexities are justified in research.md: an exported shared issuer layer in the `oidc` package (needed for FR-018 and to avoid duplicating JWKS handling), and the off-path status writer (needed for FR-020 without blocking authentication).
