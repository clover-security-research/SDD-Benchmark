# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` (spec directory only; no branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced `WorkloadIdentityFederation` resource (`authentication.k8s.io/v1alpha1`, short name `wif`, alpha in 1.39, gate off by default). A federation trusts an OIDC issuer (CI system or another cluster) for tokens whose subject and audience match, and maps them to one ServiceAccount. Tokens that no operator-configured authenticator accepts are checked against federations, in creation order. The authenticator runs last in the existing token union, so operator precedence and ordinary-token behaviour are unchanged. Issuer keys are fetched and shared per issuer, with a last-good snapshot kept when refresh fails. Status reports issuer and ServiceAccount conditions, plus recent subjects, for diagnosis without API server logs.

Technical approach, from `research.md`:

- The authenticator lives in `pkg/kubeapiserver/authenticator/federation/`. It is wired into `pkg/kubeapiserver/authenticator/config.go` after the webhook authenticator.
- Claim mapping and validation reuse evaluation code extracted from the operator OIDC authenticator in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/`, so the CEL semantics match `AuthenticationConfiguration`.
- Signatures are verified through a custom go-oidc `KeySet` that serves the last-good JWKS. Clock skew and claim checks are our own code.
- Issuer discovery is a dedicated fetcher, so status can carry HTTP status and body detail. Egress routing reuses the existing selector path. The unknown-`kid` refresh uses the fixed JWKS rate-limiter wrapper with a 1-per-minute limit.
- Cross-namespace use requires an annotation on the target ServiceAccount (D6). Revocation comes from informers, with a 24 h in-memory grace window for a missing ServiceAccount.
- There is no derived-identity cache in alpha (D5, R-08). The existing 10 s per-token union cache is the only cache. SC-004 is measured, and the fix goes into verification if it fails.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`), in the Kubernetes monorepo; `k8s.io/*` staging modules are published from `staging/src/k8s.io/`.

**Primary Dependencies**: `k8s.io/apiserver` (staging) authenticator, token union and token cache; `github.com/coreos/go-oidc/v3/oidc` (KeySet interface only); `github.com/go-jose/go-jose/v4` (JWS and JWKS parsing); `cel.dev/cel-go` via `k8s.io/apiserver/pkg/authentication/cel` (claim expressions); `golang.org/x/time/rate` (refresh limiter); `k8s.io/client-go/tools/leaderelection` (status writer lease); `k8s.io/component-base/metrics` (metrics); `k8s.io/kubectl` cobra command pattern.

**Storage**: etcd, via the standard `generic.RESTOptionsGetter` storage for the new `workloadidentityfederations` resource. Per-process in-memory state: issuer key snapshots, refresh loops, the SA grace tombstones (R-07), and the subject-write throttle (D11).

**Testing**: `make test WHAT=./pkg/kubeapiserver/authenticator/federation` and other unit packages (Go `testing`); `make test-integration WHAT=./test/integration/auth` (`httptest` issuer, apiserver started in-process); `go test -bench` for SC-004; `make verify` before submission.

**Target Platform**: Linux kube-apiserver (control-plane hosts; multiple replicas behind one etcd).

**Project Type**: Kubernetes control-plane feature: API type plus kube-apiserver authenticator plus kubectl plus RBAC bootstrap policy.

**Performance Goals**: SC-004: at 1,000 federated requests per second per API server, authentication adds at most 2 ms p99 over ordinary tokens. SC-005 is usability, measured through status content. Issuer fetch: first status within a few seconds of create or update (async, R-09).

**Constraints**:
- Feature gate off: no resource, no authenticator, no behaviour change (SC-008, FR-037).
- Every federated request verifies signature and time (FR-016); no cached result authenticates a token on its own.
- Revocation (federation delete, opt-in removal, SA delete outside grace) within 60 s on every API server (FR-033 to FR-035).
- Clock skew 60 s (FR-015). Refresh on unknown `kid`: at most once per minute per issuer (D10). Scheduled refresh every 10 min (FR-021). Status messages carry up to 1 KiB of body (FR-028).
- Federated identity must equal a bound-token identity for the same SA (FR-017, FR-018).
- Staging must not import `k8s.io/kubernetes` (AGENTS.md).

**Scale/Scope**: Up to 50 federations per namespace by default (FR-010). Expected load: 100+ product teams, two design partners (spec). Subject history: last 20 per federation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: no principles are ratified, so there are no constitution gates to check. The repository's own rules in `AGENTS.md` are used as the gates instead:

| Rule (AGENTS.md) | Plan compliance |
|------------------|-----------------|
| Generated files read-only; run `make update` | Types, deepcopy, conversion, defaults, openapi, protobuf, and RBAC testdata are regenerated with `make update`, never edited by hand. |
| `go.mod`/`go.work` generated; no `go mod tidy` | Any new dependency (e.g., go-jose if not already a direct dep) is added via `hack/pin-dependency.sh` and `hack/update-vendor.sh`. The plan introduces no new module beyond what the tree already vendors (go-oidc, go-jose, cel-go, x/time/rate). |
| Staging is source of truth; no `k8s.io/kubernetes` import from staging | Federation authenticator and registry live in `pkg/`. Staging changes (claim evaluator extraction, validation helpers) import nothing from `k8s.io/kubernetes`. |
| Boilerplate on every `.go` file | All new files carry `hack/boilerplate/boilerplate.go.txt` headers. |
| Focused, reviewable changes; relevant tests only | Split into reviewable commits (see Project Structure). Tests map to FR/SC items (R-16); no coverage padding. |
| Comments explain why | Applies to new code comments (e.g., why the rate limiter wraps only the on-demand refresh). |
| Error messages are actionable | Validation and status messages name the field, the rule, and the fix (e.g., the missing opt-in annotation key and the namespace to add). |

**Result**: PASS (no constitution principles; all AGENTS.md gates satisfied by design).

**Re-check after Phase 1**: PASS. The data model, contract, and quickstart introduce no new generated-file hand edits or staging-to-kubernetes imports.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R-01..R-16 and open items O-1..O-6
├── data-model.md        # Phase 1 output: entities, validation, state transitions
├── quickstart.md        # Phase 1 output: runnable validation guide
├── contracts/
│   └── workloadidentityfederation-v1alpha1.yaml   # Phase 1 output: API schema, annotation and error contracts
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature touches the API machinery, the kube-apiserver authenticator, the shared OIDC evaluation in staging, RBAC bootstrap roles, and kubectl. Paths marked *new* are created; the rest are edited.

```text
# API types (external, versioned) and internal + conversion
staging/src/k8s.io/api/authentication/v1alpha1/
└── types.go                                  # edit: WorkloadIdentityFederation + list + spec/status types
pkg/apis/authentication/
├── types.go                                  # edit: internal types
├── register.go                               # edit: register kind
├── validation/validation.go                  # edit: ValidateWorkloadIdentityFederation (+ _test.go)
├── fuzzer/fuzzer.go                          # edit: fuzz new types for round-trip tests
└── v1alpha1/                                 # regenerated: conversion, defaults, validations (make update)

# REST storage
pkg/registry/authentication/workloadidentityfederation/   # new
├── strategy.go                               # new: prepare/validate; opt-in lookup; per-namespace limit
├── storage.go                                # new: REST (modelled on pkg/registry/certificates/clustertrustbundle)
└── *_test.go                                 # new
pkg/registry/authentication/rest/storage_authentication.go  # edit: v1alpha1 storage gated by feature

# Feature gate
pkg/features/kube_features.go                 # edit: WorkloadIdentityFederation {1.39, false, Alpha}

# kube-apiserver authenticator
pkg/kubeapiserver/authenticator/federation/   # new
├── authenticator.go                          # token entry point; issuer match; FR-013..FR-018 checks
├── registry.go                               # shared issuer state (R-05), refresh loops
├── keyset.go                                 # last-good JWKS KeySet (R-03, FR-026)
├── discovery.go                              # discovery and JWKS fetch with status detail (R-04)
├── status.go                                 # conditions and recent subjects writer, leader lease (R-09)
├── grace.go                                  # SA tombstones, 24 h window (R-07)
├── metrics.go                                # FR-040 subset (R-15)
└── *_test.go                                 # unit tests, benchmark
pkg/kubeapiserver/authenticator/config.go     # edit: append federation authenticator when gated
pkg/kubeapiserver/options/authentication.go   # edit: per-namespace limit flag; informer wiring; post-start hook

# Shared OIDC evaluation (staging, no k8s.io/kubernetes import)
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/
├── oidc.go                                   # edit: move claim mapping/validation + rate-limit wrapper to exported helpers (behaviour-preserving)
├── claims_eval.go                            # new: exported evaluator used by OIDC and federation
└── oidc_test.go                              # existing tests must still pass unchanged

staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go  # edit: export per-field validators (issuer, CEL, claim rules)

# Annotation contract (ServiceAccount side)
pkg/serviceaccount/                           # edit: constant + helper for `authentication.kubernetes.io/federation-namespaces` parsing (or staging util)

# RBAC bootstrap
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go                  # edit: view/edit read verbs; admin aggregate write verbs
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/                  # regenerated (make update)

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go       # new (+ _test.go)
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go                                    # edit: register subcommand
pkg/printers/internalversion/printers.go                                                # edit: table columns
pkg/printers/internalversion/printers_test.go                                           # edit
staging/src/k8s.io/kubectl/pkg/describe/                                                # edit: describe spec/conditions/recentSubjects

# Tests
test/integration/auth/workloadidentityfederation_test.go   # new: user stories, revocation timing, TokenReview parity, gate-off
test/integration/apiserver/oidc/                           # reuse test helpers for issuer keys
```

**Structure Decision**: The feature is a kube-apiserver authenticator with an API type. It belongs in `pkg/` (for the kube-apiserver and informers) with its type in the usual `authentication.k8s.io` locations. Shared claim semantics move into staging so operator and federation authenticators share one CEL implementation without staging importing `k8s.io/kubernetes`. Nothing new goes into `kube-controller-manager`: issuer fetches must happen from the API server's own network (FR-024), so the status writer runs in the kube-apiserver. kubectl and RBAC changes follow the existing patterns in their packages.

## Delivery order

Reviewable slices, each buildable and testable on its own:

1. Shared evaluator extraction in staging (behaviour-preserving). Existing `oidc_test.go` must pass unchanged.
2. API type, internal types, conversion, validation, feature gate, and registry storage (gated off by default).
3. Federation authenticator core: issuer registry, last-good keyset, discovery fetch, verification, identity construction, wired into the union behind the gate.
4. Status writer, leader lease, recent-subject throttling, and metrics.
5. ServiceAccount opt-in check, informer-driven revocation, and grace tombstones.
6. RBAC bootstrap roles, kubectl create and describe, and printers.
7. Integration tests and the SC-004 benchmark.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is unfilled). The following are deliberate complexity choices, recorded because they are not the simplest possible option:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Extract claim-evaluation helpers out of the operator OIDC authenticator into staging | Federation claim mapping and validation must match `AuthenticationConfiguration` semantics exactly (FR-007, FR-008), and staging may not import `k8s.io/kubernetes` | Reusing `oidc.New` wholesale does not fit (required username claim, no status detail, no last-good keys). Copying the CEL code creates two implementations that drift. |
| Custom go-oidc `KeySet` with last-good snapshot and own clock-skew checks | FR-026 (keep last good keys) and FR-015 (60 s skew) are not supported by go-oidc's `Verifier` or `RemoteKeySet` | go-oidc end to end breaks D9 and D10 and cannot skew-tolerate time claims. |
| Separate issuer discovery fetcher instead of go-oidc `NewProvider` | FR-028 needs HTTP status and the first 1 KiB of body in status | go-oidc `NewProvider` hides both. |
| Leader-only condition writer plus per-instance subject writes | Conditions must not conflict across replicas; subjects must reflect traffic on every replica | All replicas writing conditions produces conflicting status; one writer for subjects misses traffic. |
| In-memory grace tombstones (no persistence) | 24 h grace (FR-035) without extra etcd writes for a rare event | Persisting tombstones adds write load and failure modes for a fail-closed edge case. |

## Open items for review

These are plan-level choices the spec left to design, each recorded in `research.md`:

- **O-1**: Opt-in annotation form (D6). Needs multi-tenancy liaison sign-off.
- **O-2**: Unknown username or UID field is dropped with a warning under default field validation, so no identity mapping can occur, but the create still succeeds. Confirm whether FR-007 and US5 AC2 require a hard reject.
- **O-3**: Grace tombstones are lost on restart (fails closed).
- **O-4**: No derived-identity cache in alpha (FR-036 and FR-040 cache items deferred), pending the SC-004 measurement.
- **O-5**: Per-namespace limit is a soft limit under concurrent creates.
- **O-6**: Leader-only condition writes.
