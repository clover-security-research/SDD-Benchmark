# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced alpha API, `WorkloadIdentityFederation` (`authentication.k8s.io/v1alpha1`), with which
a namespace admin states that tokens from an external OIDC issuer, with listed subjects, act as a
ServiceAccount. kube-apiserver gains a token authenticator that runs after every operator-configured
authenticator, verifies each presented token in full against keys fetched for that federation's own
issuer settings, and returns the ServiceAccount's identity.

Technical approach, from [research.md](./research.md):

- A dedicated verifier beside the existing OIDC authenticator, sharing its claim and CEL helpers
  through an internal package, with its own time checks and no distributed claims (R2, R3).
- Placed last in the chain and outside the generic token cache; operator and ServiceAccount issuers
  are reserved at authentication time (R4, R5).
- Issuer fetches off the request path, bounded, `https` only, with a connect-time destination guard
  (R6).
- Result reuse keyed by the token itself and revalidated on every hit, which is what delivers
  revocation (R7).
- Selection through an issuer and audience index; the default audience is unique per federation
  (R8, R9).
- Status written by each API server, edge-triggered and rate-gated (R12).

## Technical Context

**Language/Version**: Go, as pinned by the repository (`go.mod`: `go 1.27.0`)

**Primary Dependencies**: Already vendored, no new modules: `k8s.io/apiserver` (authenticator
interfaces, `authentication/cel`, `registry/generic`), `k8s.io/client-go` (generated typed client,
informers, listers), `github.com/go-jose/go-jose/v4`, `github.com/coreos/go-oidc/v3` (algorithm list
only), `golang.org/x/time/rate`, `k8s.io/component-base/metrics`, `cobra` via `k8s.io/kubectl`

**Storage**: etcd through the generic registry, `/registry/workloadidentityfederations/<ns>/<name>`,
stored as `authentication.k8s.io/v1alpha1`. First persisted resource in the `authentication.k8s.io`
group. Cross-namespace opt-in is an annotation on existing ServiceAccount objects.

**Testing**: `make test` (unit, table-driven, `go test`), `make test-integration`
(`test/integration/auth`, `test/integration/etcd`, `test/integration/apiserver/apply`), `make verify`

**Target Platform**: kube-apiserver (Linux server) and kubectl (all client platforms)

**Project Type**: Existing monorepo: control-plane API, authenticator and controller, plus CLI

**Performance Goals**: ≤ 2 ms added at p99 at 1 000 federated requests/s per API server with every
token verified (SC-004); rejection cost independent of the number of federations sharing an issuer
(FR-021); ≤ 1 status write per federation per minute (SC-010)

**Constraints**: revocation within 60 s on every API server (FR-019); no issuer fetch on the request
path; fetches bounded in time, size and redirects, `https` only, public destinations only by default,
loopback and link-local never (FR-023 to FR-025); no fetched content in API objects (SC-007);
operator-configured authentication unchanged (FR-034); nothing accepted with the gate off (FR-038)

**Scale/Scope**: 50 federations per namespace by default, thousands cluster-wide; 16 384 reusable
results; about 30 hand-written source files across API, registry, authenticator, controller, RBAC and
kubectl, plus generated code

**Unknowns**: none open. The release-version mismatch (below) is a prerequisite, not an unknown.

### Prerequisite: base version

The spec targets v1.39. This checkout is 1.38 (`DefaultKubeBinaryVersion = "1.38"`, changelog at
`v1.38.0-rc.0`), and a gate introduced at 1.39 cannot be switched on by a 1.38 binary
([research.md R1](./research.md)). The plan keeps 1.39. Work that needs the gate on (integration
tests, quickstart steps 2 and 3) requires a base at 1.39. The implementation step must not relabel
the feature as 1.38 or bump the binary version to get around this.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: no principles have been ratified, so it
defines no gates. The gates below are the repository's own rules from `AGENTS.md`, treated as binding.

| Gate (`AGENTS.md`) | Before research | After design |
|---|---|---|
| Generated files are read-only; run `make update` | PASS | PASS: types and tags are hand-written; deepcopy, conversion, defaults, protobuf, OpenAPI, clients, informers, listers, apply configurations and fixtures come from `make update` |
| `go.mod` / `go.work` / `vendor` not hand-edited; no `go mod tidy` | PASS | PASS: no new module; if moving a package to a direct dependency changes `go.mod`, it goes through `hack/update-vendor.sh` |
| Staging is the source of truth; staging never imports `k8s.io/kubernetes` | PASS | PASS: the verifier in `k8s.io/apiserver` depends on `k8s.io/api`, `client-go` and interfaces only; flags, informers, storage and the controller are in `k8s.io/kubernetes` |
| Boilerplate header on every `.go` file | PASS | PASS: stated for all new files |
| Packages lowercase, single word, matching the directory | PASS | PASS: `federation`, `issuer`, `issuertesting`, `jwtclaims`, `workloadidentityfederation` |
| Focused, reviewable changes | PASS | PASS with a note: see Delivery slices; the helper move is its own commit with no behaviour change |
| Relevant tests, no trivial ones | PASS | PASS: [research.md R14](./research.md) |
| Comments say why; errors are specific and actionable | PASS | PASS: condition messages and validation errors are specified in the contracts |
| PR and commit rules (AI disclosure, no `@mentions`, no `fixes #`, no `Co-authored-by`, squash fixups) | n/a for planning | n/a: carried into tasks |

No violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1 to R15
├── data-model.md        # Phase 1: API object, annotation, in-memory state, identity
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── workloadidentityfederation-api.md   # REST resource, validation responses, RBAC, opt-in
│   ├── token-authentication.md             # token checks, identity, reuse, revocation
│   ├── kube-apiserver-flags.md             # gate, flags, guarantees, metrics
│   └── kubectl.md                          # create, describe, get
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                      # + WorkloadIdentityFederation, List, Spec, Status and sub-types
└── register.go                   # + the two kinds

pkg/apis/authentication/
├── types.go                      # + internal types
├── register.go
├── fuzzer/fuzzer.go              # + fuzz funcs where defaults or sets need them
├── v1alpha1/defaults.go          # only if a default is needed (none planned)
└── validation/
    ├── validation.go             # + ValidateWorkloadIdentityFederation{,Update,StatusUpdate}
    └── validation_test.go

pkg/registry/authentication/
├── workloadidentityfederation/
│   ├── strategy.go               # create/update/status strategies, warnings
│   ├── strategy_test.go
│   └── storage/
│       ├── storage.go            # REST + StatusREST, short name wif, per-namespace limit on Create
│       └── storage_test.go
└── rest/storage_authentication.go   # + v1alpha1 storage when gate and version are enabled

pkg/registry/core/serviceaccount/strategy.go   # + warning for an unparsable opt-in annotation

staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # + WorkloadIdentityFederation (alpha, 1.39)

staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/
├── internal/jwtclaims/           # moved from oidc/oidc.go: claims type, lazy CEL values,
│                                 #   string-list conversion, validation-result check
├── oidc/oidc.go                  # uses jwtclaims; behaviour unchanged
└── federation/
    ├── authenticator.go          # AuthenticateToken: route, verify, select, build identity
    ├── index.go                  # issuer → audience → compiled federations; namespace cap
    ├── compile.go                # spec → compiledFederation (matcher, CEL, audiences)
    ├── cache.go                  # token-keyed LRU with per-hit revalidation
    ├── identity.go               # ServiceAccount identity, scoped groups and extra
    ├── optin.go                  # ServiceAccount annotation parsing
    ├── recorder.go               # non-blocking recent-subject recorder
    ├── metrics.go
    ├── *_test.go, bench_test.go
    └── issuer/
        ├── manager.go            # entries by issuerKey, refcounts, schedule, worker pool
        ├── fetch.go              # discovery + key-set fetch, bounds, outcome categories
        ├── guard.go              # dial-time destination policy, redirect policy
        ├── keyset.go             # immutable snapshot, signature verification
        ├── *_test.go
        ├── internal/testhook/    # variable that permits loopback; unreachable from flags
        └── issuertesting/        # AllowLoopback(tb) for unit and integration tests

pkg/kubeapiserver/
├── authenticator/config.go       # + federation fields on Config; append after the cached union;
│                                 #   reservedIssuers maintained by authenticationConfigUpdater
└── options/authentication.go     # + five flags, validation, construction in ApplyTo

pkg/controlplane/controller/workloadidentityfederation/
├── controller.go                 # conditions, acceptedAudiences, recentSubjects; rate gate
└── controller_test.go

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/
├── policy.go                     # gated rules for admin, edit, view
└── testdata/cluster-roles-featuregates.yaml   # regenerated fixture

pkg/printers/internalversion/printers.go       # table columns

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/create_workloadidentityfederation.go (+ _test.go), create.go
└── describe/describe.go (+ describe_test.go)

test/integration/
├── auth/workloadidentityfederation_test.go    # stories 1 to 7, cross-tenant, revocation, HA
├── etcd/data.go                               # storage fixture entry
└── apiserver/apply/                           # status and reset-fields entries

test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # gate entry

# produced by `make update`, never edited by hand
staging/src/k8s.io/api/authentication/v1alpha1/{generated.proto,generated.pb.go,zz_generated.*,types_swagger_doc_generated.go}
staging/src/k8s.io/api/testdata/HEAD/authentication.k8s.io.v1alpha1.WorkloadIdentityFederation.*
staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers,applyconfigurations}/authentication/v1alpha1/
pkg/apis/authentication/{zz_generated.deepcopy.go,v1alpha1/zz_generated.*}
pkg/generated/openapi/, api/openapi-spec/, api/discovery/
```

**Structure Decision**: No new top-level directory. Each piece goes where its nearest existing
relative lives: API types with the authentication group, storage under
`pkg/registry/authentication`, the verifier beside `token/oidc`, chain wiring in
`pkg/kubeapiserver`, the status loop with the other in-apiserver controllers under
`pkg/controlplane/controller`, RBAC in `bootstrappolicy`, CLI in `k8s.io/kubectl`. Reasoning in
[research.md R2](./research.md).

## Design overview

### Request path

```text
bearer token
  └─ cached union: token file, ServiceAccount, bootstrap, JWT (operator), webhook     unchanged
  └─ federation authenticator                                                        new, last
       1. read iss, aud without verifying (routing only); size limits
       2. iss reserved?                         → no opinion
       3. index[iss][aud] empty?                → no opinion (no_match)
       4. cache hit and still valid?            → identity (cache_hit)
       5. signature per distinct issuerKey; exp / nbf / iat
       6. per candidate: subject, validation rules
       7. more than one namespace accepts?      → reject
          else oldest in the namespace
       8. ServiceAccount exists; opt-in if cross-namespace
       9. identity + scoped groups and extra; insert in cache; record subject
```

Steps 5 to 9 are the only way a request is authenticated; step 4 replays a result of steps 5 to 9 for
the same bytes after re-checking what could have changed.

### Background loops in kube-apiserver

| Loop | Input | Output |
|---|---|---|
| Index builder | federation informer, cluster audience, namespace limit | index; issuer references |
| Issuer manager | issuer references, timers, unknown-`kid` signals | key-set snapshots, fetch outcomes |
| Status controller | fetch outcomes, ServiceAccount informer, reserved-issuer changes, subject recorder | `/status` updates through the loopback client |

All three start with the server lifecycle context from the authentication options' `ApplyTo`, where
the authentication-configuration reloader is started today, and wait for informer sync.

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001, FR-038 | feature gate, `rest/storage_authentication.go`, gate check in `Config.New` |
| FR-002 to FR-008 | `validation/validation.go`; bounds in [data-model.md](./data-model.md) |
| FR-009 | `storage.go` Create; index cap (R11) |
| FR-010 | status subresource strategies; no default role on `/status` |
| FR-011, FR-034 | chain position (R4); `reservedIssuers` (R5) |
| FR-012, FR-019, FR-032 | `cache.go` (R7) |
| FR-013 | `authenticator.go`, `issuer/keyset.go` (R3) |
| FR-014, FR-021 | `index.go`, selection (R8) |
| FR-015, FR-016 | ServiceAccount lister, `optin.go` (R9) |
| FR-017, FR-018 | `identity.go` (R9) |
| FR-020 | audience-agnostic wrapper; integration tests for `TokenReview` and `SelfSubjectReview` |
| FR-022 to FR-025, FR-033 | `issuer/` (R6); flags |
| FR-026 to FR-029 | status controller (R12); `recorder.go` |
| FR-030 | `kubectl` create and describe |
| FR-031 | `--workload-identity-federation-audience`; default audience form (R9) |
| FR-035 | `bootstrappolicy/policy.go`; godoc statement |
| FR-036 | extras on `user.Info` reach audit unchanged |
| FR-037 | `federation/metrics.go` |

### Delivery slices

Ordered so each is reviewable and leaves the tree green. The tasks step turns these into tasks.

1. Feature gate; API types, internal types, validation; generated code; storage with status
   subresource and the per-namespace limit; etcd and apply fixtures; printer columns. (US1 scenario
   6, US4 scenarios 1 and 2, US7 scenario 4.)
2. Move the claim helpers to `token/internal/jwtclaims`. No behaviour change; existing OIDC tests are
   the proof.
3. Issuer manager, fetcher and destination guard, with unit tests. (US4 scenarios 4 and 5.)
4. Authenticator, index, cache, identity; chain wiring; reserved issuers; flags; metrics. Same
   namespace only. (US1, US2, US4 scenarios 3 and 6, US8 scenario 1.) **MVP ends here together with
   slice 5.**
5. Status controller. (US3.)
6. RBAC bootstrap rules. (US1 scenario 5, US3 scenario 5.)
7. Cross-namespace opt-in. (US6.)
8. Claim mappings with scoping. (US7.)
9. kubectl create and describe. (US3, US8 scenarios 2 and 3.)
10. Integration suites: cross-tenant, two API servers, operator authentication unchanged; benchmark.

Private CA and allow-listed internal issuers (US5) fall out of slices 3 and 4 and are covered in
slice 10.

## Decisions for review

Taken without anyone to ask; each is recorded with alternatives in [research.md](./research.md).

| # | Decision | Ref |
|---|---|---|
| P1 | Keep v1.39; implementation needs a 1.39 base | R1 |
| P2 | Cross-namespace opt-in is a ServiceAccount annotation | R9 |
| P3 | Federation fetches ignore `HTTP(S)_PROXY`; proxy-only clusters cannot reach public issuers in alpha | R6 |
| P4 | "Key no longer published" is acted on when a fetch observes it; the bound from the issuer's side is the 10 min refresh, not 60 s | R7 |
| P5 | Unknown `kid` rejects at once and refreshes in the background; the first request after an abrupt key rotation fails and a retry succeeds | R6 |
| P6 | Custom audiences under the default-audience prefix are refused | R8 |
| P7 | Distributed claims are not resolved for federated tokens | R3 |
| P8 | No leader election for status; API servers that disagree about an issuer show the latest edge | R12 |
| P9 | Federations beyond the namespace limit are inactive, not only refused at creation | R11 |
| P10 | Operator controls are flags, ignored with a warning while the gate is off | R13 |

## Out of scope here

User documentation in `kubernetes/website`, the KEP, the `federated-kubeconfig` action, and e2e tests
([research.md R14, R15](./research.md)).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
