# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced alpha resources to `authentication.k8s.io/v1alpha1` — `WorkloadIdentityFederation` (short name `wif`) and `WorkloadIdentityFederationConsent` — behind the `WorkloadIdentityFederation` feature gate (alpha, v1.39, off by default). A new token authenticator, appended to kube-apiserver's bearer-token chain *after* (and outside the success/failure cache of) every operator-configured authenticator, selects candidate federations by the token's unverified `iss`, fully verifies each token on every request by reusing the existing structured-authentication JWT authenticator (`staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc`) fed with a shared, policy-hardened per-issuer key set, and returns the exact ServiceAccount identity a bound token would produce, plus namespace-prefixed mapped groups and a `authentication.k8s.io/federation` extra. All outbound issuer fetches go through an SSRF-hardened HTTP client (operator allowlists, resolved-IP checks on every dial and redirect, size/time bounds). An in-apiserver status reporter writes `IssuerReady`/`ServiceAccountFound`/ambiguity/warning conditions and coalesced `recentSubjects` without ever echoing response bodies. kubectl gains `create workloadidentityfederation`, printer columns and a describer. The ten PRD departures D1–D10 in the spec are binding.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`), Kubernetes v1.39 development branch

**Primary Dependencies**: In-tree only. `k8s.io/apiserver` (token union/cache, structured-authn types and validation, `pkg/authentication/cel`, `plugin/pkg/authenticator/token/oidc`, egress selector), `github.com/coreos/go-oidc` (already vendored; `oidc.KeySet` interface), `go-jose` (already vendored, used by go-oidc), `k8s.io/client-go` generated clients/informers/listers, `k8s.io/component-base` (feature gates, metrics). No new third-party dependencies.

**Storage**: etcd via the generic registry (`k8s.io/apiserver/pkg/registry/generic/registry.Store`); two new resources at `/registry/workloadidentityfederations/<ns>/<name>` and `/registry/workloadidentityfederationconsents/<ns>/<name>`. Issuer state and key sets are in-memory only.

**Testing**: `go test` unit tests (`make test WHAT=...`), integration tests under `test/integration/` with a real etcd and in-process kube-apiserver (`make test-integration`), e2e tests under `test/e2e/auth` tagged `[Feature:WorkloadIdentityFederation]` `[FeatureGate:WorkloadIdentityFederation]` `[Alpha]`, `make verify` (codegen, API compatibility fixtures, OpenAPI, feature-gate lists, bootstrap-policy fixtures).

**Target Platform**: kube-apiserver (Linux); kubectl (all platforms).

**Project Type**: Distributed system control plane — new built-in API, authenticator, registry, in-process controller, CLI subcommands.

**Performance Goals**: SC-004 — ≤ 2 ms added p99 at 1,000 federated req/s per API server with fresh tokens and full verification on every request. Zero additional outbound fetches for tokens whose `iss` matches no federation; per-issuer key refreshes rate-limited.

**Constraints**: Revocation within 60 s (informer-driven, no grace); no verification bypass by any cache (D1); no response body content, resolved IPs or policy contents in status (D5); metric labels must not carry subjects, namespaces or issuer URLs; feature gate off ⇒ resources not served and authenticator not installed; staging must not import `k8s.io/kubernetes`; generated files only via `make update`.

**Scale/Scope**: Defaults: ≤ 50 federations per namespace, ≤ 500 distinct issuers per cluster, ≤ 64 subjects per federation, ≤ 20 recent subjects. ~140-cluster fleets (story 7) are per-cluster independent.

All Technical Context items are resolved; see [research.md](./research.md) for the decisions behind each.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding rules in `AGENTS.md` and Kubernetes API/feature conventions.

| Gate | Source | Pre-design | Post-design |
|------|--------|-----------|-------------|
| Generated files (`zz_generated.*`, `generated.pb.go`, clients, informers, listers, applyconfigs, OpenAPI) produced only by `make update` | AGENTS.md | PASS — plan lists them as generated outputs | PASS — [data-model.md](./data-model.md) specifies codegen tags only |
| No `go mod tidy`; go.mod/go.work untouched unless via `hack/pin-dependency.sh` | AGENTS.md | PASS — no new dependencies | PASS |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | AGENTS.md | PASS — API types in `staging/src/k8s.io/api`; only an exported validation helper is added to staging apiserver; authenticator lives in `pkg/` | PASS |
| Boilerplate header on every new `.go` file | AGENTS.md | PASS — checked by `make verify` | PASS |
| Package names lowercase single word matching directory | AGENTS.md | PASS — `federation`, `issuer`, `workloadidentityfederation`, `workloadidentityfederationconsent`, `federationstatus` | PASS |
| Tests added for behavior, not coverage padding | AGENTS.md | PASS — security tests map to SC-005/006/007 | PASS — [quickstart.md](./quickstart.md) |
| Error messages actionable and specific | AGENTS.md | PASS — FR-003/FR-031 messages enumerated in contracts | PASS |
| Feature gated, alpha off by default, alpha API disabled by default | k8s API conventions | PASS | PASS |
| Security departures D1–D10 preserved | spec.md | PASS | PASS — each maps to a design element in research.md §R-SEC |

No violations. One scoped deferral (result cache, FR-017 "MAY") is recorded under Complexity Tracking for visibility, not as a violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── api-v1alpha1.md          # REST resources, fields, validation, status contract
│   ├── authentication.md        # Authenticator behavior, identity, ordering, failures
│   ├── issuer-fetch-policy.md   # Outbound fetch rules and status error categories
│   ├── kube-apiserver-flags.md  # Operator configuration and metrics
│   └── kubectl.md               # CLI commands, printer columns, describe output
├── checklists/requirements.md   # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
# API types (staging is source of truth)
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                     # + WorkloadIdentityFederation{,Spec,Status,List}, ...Consent{,Spec,List}
├── register.go                  # + addKnownTypes
└── (generated: generated.proto/.pb.go, zz_generated.*, swagger docs, prerelease-lifecycle)
staging/src/k8s.io/api/testdata/HEAD/authentication.k8s.io.v1alpha1.WorkloadIdentityFederation{,Consent}.{json,yaml,pb}
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/.../authentication/v1alpha1/  # generated

# Internal API, defaults, validation
pkg/apis/authentication/
├── types.go                     # + internal types
├── register.go
├── v1alpha1/{defaults.go,register.go}   # default serviceAccountRef.namespace is NOT defaulted in storage (see research R-7)
├── validation/validation.go     # + ValidateWorkloadIdentityFederation{,Update,StatusUpdate}, ...Consent
└── fuzzer/fuzzer.go

# Structured-authn reuse (staging, no k8s.io/kubernetes imports)
staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go
                                 # + exported ValidateFederatedJWTAuthenticator(compiler, jwt, disallowedIssuers, fldPath) mapping errors onto WIF field paths

# Registry
pkg/registry/authentication/
├── rest/storage_authentication.go       # + v1alpha1Storage gated on feature + resource config
├── workloadidentityfederation/
│   ├── strategy.go              # status reset, generation bump, cluster-dependent validation (own issuers, limits)
│   └── storage/storage.go       # REST + StatusREST, table convertor
└── workloadidentityfederationconsent/
    ├── strategy.go
    └── storage/storage.go

# Authenticator
pkg/kubeapiserver/authenticator/
├── config.go                    # + Config.WorkloadIdentityFederation; chain: union(cache(existing...), federation)
└── federation/
    ├── authenticator.go         # iss index → candidates → per-federation oidc authenticator → SA/consent resolution → identity
    ├── index.go                 # informer handlers; builds immutable per-generation evaluators; issuer refcounts
    ├── subjects.go              # exact/prefix subject matcher
    ├── metrics.go
    └── issuer/
        ├── pool.go              # shared state keyed by (url, discoveryURL, CA hash): discovery, JWKS, 10m refresh
        ├── keyset.go            # oidc.KeySet over snapshot; unknown-kid refresh via per-issuer limiter
        ├── client.go            # hardened http.Client: dial-time IP policy, redirect policy, size/time limits
        └── errors.go            # error categories → status message + hint

# Operator configuration
pkg/kubeapiserver/options/authentication.go   # + WorkloadIdentityFederationOptions flags, Validate, ApplyTo wiring
pkg/features/kube_features.go                 # + WorkloadIdentityFederation (Alpha 1.39)
pkg/controlplane/instance.go                  # register v1alpha1 resources in alpha-disabled-by-default list
pkg/controlplane/apiserver/aggregator.go      # (authentication.k8s.io/v1alpha1 priority already present)

# Status reporter (in kube-apiserver)
pkg/controlplane/controller/federationstatus/
└── controller.go                # conditions + coalesced recentSubjects via loopback client

# RBAC
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go     # admin: write; admin/edit/view: read
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml

# kubectl / printers
staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go (+ _test.go)
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go          # register subcommand
staging/src/k8s.io/kubectl/pkg/describe/describe.go          # WorkloadIdentityFederation describer
pkg/printers/internalversion/printers.go (+ _test.go)        # get columns

# Tests
pkg/apis/authentication/validation/validation_test.go
pkg/registry/authentication/workloadidentityfederation/strategy_test.go
pkg/kubeapiserver/authenticator/federation/*_test.go
pkg/kubeapiserver/authenticator/federation/issuer/*_test.go
test/integration/auth/workloadidentityfederation_test.go
test/integration/etcd/data.go                                 # storage path fixtures
test/e2e/auth/workloadidentityfederation.go
```

**Structure Decision**: Follow the existing Kubernetes layout for a built-in, feature-gated API: versioned types in `staging/src/k8s.io/api`, internal types/validation in `pkg/apis/authentication`, storage in `pkg/registry/authentication`, authenticator wiring in `pkg/kubeapiserver/authenticator` (next to the existing chain it extends), kubectl changes in `staging/src/k8s.io/kubectl`. The authenticator lives in `pkg/` rather than staging because it depends on kube-apiserver-only wiring (ServiceAccount issuer list, controlplane informers, feature gate in `pkg/features`); it reuses staging's OIDC authenticator and CEL environment instead of reimplementing them.

## Complexity Tracking

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Second new resource (`WorkloadIdentityFederationConsent`) | D2/FR-008: cross-namespace targets need consent recorded by an admin of the target namespace | ServiceAccount annotation: `edit` can modify ServiceAccounts, so it is not an admin-level consent (spec Assumptions D2) |
| Custom hardened HTTP client instead of reusing the structured-authn client | D5/FR-026–029: namespace admins, not operators, choose issuer URLs | Structured-authn's client trusts operator input and follows redirects freely |
| Deferral: no claim-mapping result cache in alpha; `--workload-identity-federation-cache-ttl` flag and `cache_hit` metric value not shipped in alpha | FR-017 makes caching optional; every request is already fully verified (FR-016) and SC-004 is expected to hold without it (research R-4) | Shipping a no-op TTL flag or a never-emitted metric value would be misleading. FR-039/FR-040 entries for the cache are explicitly deferred to beta, to be revisited with scale data. `/speckit-analyze` should treat this as an accepted, recorded deviation |
