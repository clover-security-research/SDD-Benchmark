# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` (spec directory; no git branch was created) | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an alpha, feature-gated, namespaced API resource `WorkloadIdentityFederation` (`authentication.k8s.io/v1alpha1`) and a kube-apiserver token authenticator that accepts OIDC tokens from the issuers named by those objects as an existing ServiceAccount.

Technical approach (details in [research.md](./research.md)):

- The authenticator is appended **after** every existing token authenticator and **outside** the generic token cache, so operator-configured authentication is untouched and no result outlives its token.
- Per-token claim handling reuses the existing OIDC plugin (`k8s.io/apiserver/plugin/pkg/authenticator/token/oidc`) with a key set the feature owns; two small default-off options are added to that plugin. Every token is fully verified; a result is reused only for the byte-identical token, for at most 60 s, with live state re-checked each time.
- Everything that touches the network is new: a per-`(url, discoveryURL, certificateAuthority)` issuer state with periodic and rate-limited refresh, and a transport that checks the connected IP address on every hop and never retains response bodies.
- Identity is always the referenced ServiceAccount; mapped groups are forced under `federation:<namespace>:`; cross-namespace references require an annotation on the ServiceAccount.
- Status (conditions, effective audiences, recent subjects, per-API-server reports) is written by the API server through the status subresource at a bounded rate.
- kubectl gains `create workloadidentityfederation` and a describer; `admin` gets write, `edit`/`view` get read.

## Technical Context

**Language/Version**: Go, as pinned by the repository (`go 1.27.0` in the generated `go.mod`)

**Primary Dependencies**: all already vendored — `k8s.io/apiserver` (authenticator interfaces, OIDC plugin, authentication CEL, generic registry), `k8s.io/client-go` (generated clients/informers/listers for the new type), `github.com/coreos/go-oidc/v3` v3.22.0, `github.com/go-jose/go-jose/v4` v4.1.9, `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`. No new module dependency; `go.mod`/`go.work`/`vendor` change only through `hack/update-vendor.sh` if code generation requires it.

**Storage**: etcd through the generic registry store; resource prefix `/workloadidentityfederations`, stored as `authentication.k8s.io/v1alpha1`. Consent is an annotation on existing `core/v1` ServiceAccounts. No other persistent state.

**Testing**: Go unit tests (`make test WHAT=...`), integration tests against a real kube-apiserver and etcd (`make test-integration WHAT=./test/integration/apiserver/federation`, modelled on `test/integration/apiserver/oidc`), a Go benchmark for the authentication path, `make verify`. No e2e in alpha (R17).

**Target Platform**: kube-apiserver (Linux control plane) and kubectl (all supported client platforms).

**Project Type**: Kubernetes core feature — API type + API server registry + authenticator plugin + bootstrap RBAC + CLI, inside the existing monorepo and its staging modules.

**Performance Goals**: SC-009 — at most 2 ms added at p99 at 1,000 federated requests/s per API server with every token verified. Candidate selection is a map lookup by issuer; CEL is compiled when an object changes, not per request; no network I/O on the request path except a single-flight, rate-limited key refresh for an unknown key ID.

**Constraints**:
- FR-018: revocation effective ≤ 60 s (design: informer latency; hard cap 60 s on reuse).
- FR-022/FR-023: no outbound connection to non-permitted destinations; direct dial only; `https` only; ≤ 3 redirects; 10 s; 1 MiB.
- FR-026: no response body or header content in any API object.
- FR-019/SC-010: zero change for tokens accepted today; gate off ⇒ no new code path active.
- Bounded resource use: ≤ 50 federations per namespace (default), bounded field sizes, reuse cache ≤ 32,768 entries, status writes ≤ 2/min per federation per API server.
- Repository rules: generated files only via `make update`; license boilerplate on every `.go` file; staging never imports `k8s.io/kubernetes`.

**Scale/Scope**: thousands of namespaces × up to 50 federations each held in one informer cache per API server; distinct issuer states typically tens to low hundreds. Roughly 8 new packages, about 15 hand-written files changed in existing packages, plus generated code. 35 functional requirements, 8 user stories.

No item remains marked NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates. Writing a constitution is a separate Spec Kit step and was not done here. The gates below are the repository's binding rules from `AGENTS.md`; the plan is checked against those.

| # | Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Generated files are read-only; regenerate with `make update` | PASS — plan lists generated outputs as products of `make update` only | PASS |
| G2 | `go.mod`/`go.work` are generated; no `go mod tidy` | PASS — no new dependency | PASS — `go-jose/v4` and `go-oidc/v3` are already direct requirements |
| G3 | Staging is the source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | PASS — API types, clients, kubectl and the two OIDC options live in staging; lister/ServiceAccount-aware code lives in `plugin/pkg` and `pkg` (R3) |
| G4 | License boilerplate on every `.go` file | PASS (implementation rule) | PASS |
| G5 | Changes focused and reviewable | PASS with a note | PASS with a note — one feature, but large; the task breakdown must follow the commit sequence under "Delivery slices" |
| G6 | Add or update relevant tests; no trivial tests | PASS | PASS — R17 and quickstart map tests to acceptance scenarios and to the security invariants |
| G7 | Comments explain why; error messages actionable and specific | PASS | PASS — message texts fixed in `contracts/api-resource.md` and `contracts/observability.md` |
| G8 | Packages lowercase, single word, matching directory | PASS | PASS — `federation`, `issuer`, `workloadidentityfederation`, `storage` |
| G9 | Commit/PR hygiene (AI disclosure, no `@mentions`/`fixes #`, squash fixups) | n/a for this step | n/a — applies at implementation and PR time |

Result: no violations; Complexity Tracking is empty.

Not a gate, but stated for honesty: upstream Kubernetes would require a KEP and API review for a new API type and a new authentication path. That process is outside this repository checkout and outside this plan; the spec's "Decisions that depart from the PRD" and the items marked **[review]** in research.md are the inputs to it.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R18
├── data-model.md        # Phase 1: resource, annotation, settings, in-memory state
├── quickstart.md        # Phase 1: how to validate
├── contracts/
│   ├── api-resource.md        # endpoints, example, refusals, warnings, RBAC
│   ├── authentication.md      # acceptance checks, identity, timing guarantees
│   ├── operator-settings.md   # flags, destination policy
│   ├── kubectl.md             # create / describe / whoami
│   └── observability.md       # status messages, metrics, audit
├── checklists/requirements.md # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

`+` new, `~` modified, `(gen)` produced by `make update`.

```text
staging/src/k8s.io/api/authentication/v1alpha1/
├── ~ types.go                    # WorkloadIdentityFederation, List, Spec, Status and nested types
├── ~ register.go
└── (gen) generated.proto, generated.pb.go, zz_generated.*, types_swagger_doc_generated.go

pkg/apis/authentication/
├── ~ types.go                    # internal types
├── ~ register.go
├── ~ fuzzer/fuzzer.go
├── v1alpha1/ (gen) zz_generated.conversion.go, zz_generated.defaults.go, zz_generated.validations.go
└── validation/
    ├── + workloadidentityfederation.go        # spec/status validation, warnings, limits
    └── + workloadidentityfederation_test.go

pkg/registry/authentication/
├── ~ rest/storage_authentication.go           # v1alpha1 storage, feature-gated; receives settings
└── + workloadidentityfederation/
    ├── strategy.go, strategy_test.go          # create/update/status strategies, warnings
    └── storage/storage.go, storage_test.go    # REST + StatusREST, per-namespace limit on Create

pkg/registry/core/serviceaccount/
└── ~ strategy.go                              # warning for malformed consent annotation

plugin/pkg/auth/authenticator/token/federation/        # + new package
├── authenticator.go, authenticator_test.go    # candidate selection, checks, identity
├── index.go, index_test.go                    # informer-driven federation index
├── subjects.go, subjects_test.go              # exact / prefix matching
├── cache.go, cache_test.go                    # reuse cache
├── status.go, status_test.go                  # reporter: conditions, recentSubjects, apiServers
├── metrics.go
├── settings.go                                # Settings struct shared with options and registry
├── benchmark_test.go
└── issuer/                                    # + new package
    ├── manager.go, manager_test.go            # per-issuer state, refcount, refresh, backoff
    ├── keyset.go, keyset_test.go              # oidc.KeySet over go-jose, staleness, kid refresh limiter
    ├── fetch.go, fetch_test.go                # discovery + JWKS, structured outcome
    ├── guard.go, guard_test.go                # dial-time destination policy, redirect policy
    └── outcome.go, outcome_test.go            # outcome → condition reason/message

staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/
└── ~ oidc.go, oidc_test.go                    # Options.DisableDistributedClaims, Options.DisableMetrics

pkg/kubeapiserver/
├── ~ authenticator/config.go                  # outer union with the federation authenticator; reserved-issuer set
└── ~ options/authentication.go (+ _test.go)   # five flags, validation, wiring of informers and loopback client

pkg/controlplane/
├── ~ apiserver/config.go                      # carry Settings to the storage provider
├── ~ instance.go                              # pass Settings to authenticationrest.RESTStorageProvider
└── ~ storageversionhashdata/data.go

pkg/features/
└── ~ kube_features.go                         # WorkloadIdentityFederation gate (alpha, off)

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/
├── ~ policy.go                                # gated rules for view / aggregate-to-admin
└── ~ testdata/cluster-roles-featuregates.yaml

pkg/printers/internalversion/
└── ~ printers.go, printers_test.go            # table columns

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/
│   ├── ~ create.go
│   └── + create_workloadidentityfederation.go, create_workloadidentityfederation_test.go
└── describe/
    └── ~ describe.go, describe_test.go

staging/src/k8s.io/client-go/                  # (gen)
├── kubernetes/typed/authentication/v1alpha1/
├── informers/authentication/…
├── listers/authentication/v1alpha1/
└── applyconfigurations/authentication/v1alpha1/

test/integration/
├── + apiserver/federation/main_test.go, federation_test.go, egress_test.go
└── ~ etcd/data.go

(gen) api/openapi-spec/, api/discovery/, pkg/generated/openapi/,
      staging/src/k8s.io/api/testdata/HEAD/, test/compatibility_lifecycle/reference/versioned_feature_list.yaml
~ hack/.import-aliases                         # authenticationv1alpha1
```

**Structure Decision**: The feature follows the layout every built-in API uses: external types in `staging/src/k8s.io/api`, internal types and validation in `pkg/apis`, storage in `pkg/registry`, generated clients in `client-go`. The authenticator is a k/k plugin package next to the bootstrap-token authenticator because it needs listers and ServiceAccounts (R3); its network-facing half is a separate `issuer` subpackage so the destination guard and fetcher can be reviewed and tested without the authentication logic. Wiring stays in the two files that already wire authenticators (`pkg/kubeapiserver/authenticator/config.go`, `pkg/kubeapiserver/options/authentication.go`).

## Design overview

### Request path

```text
bearer token
  └─ tokenunion (new, outer)
       ├─ tokencache( tokenunion( token file, SA legacy, SA, bootstrap, operator JWT, webhook ) )   ← unchanged
       └─ audience-agnostic( federation authenticator )
            1. parse JWS shape; read unverified iss, aud → candidates = index[iss] ∩ audiences
            2. for each candidate, in creation order:
                 reuse-cache hit?  → re-check federation generation, issuer state, ServiceAccount UID, consent → done
                 inner oidc authenticator (KeySet = issuer state): signature, iss, aud, exp, CEL rules, mappings
                 time policy: exp/iat present, iat/nbf ≤ now+60s, exp−iat ≤ max lifetime
                 subject match on the verified sub
                 ServiceAccount lister: exists; cross-namespace → consent annotation
                 build identity (ServiceAccount user, prefixed groups, extra, federation key, credential ID)
                 record recent subject; store reuse entry
            3. none passed → not authenticated (401)
```

### Background work (per API server, under the server lifecycle context)

| Loop | Trigger | Effect |
|---|---|---|
| Index worker | federation informer events | compile mappings, resolve effective audiences, acquire/release issuer state, apply namespace limit and reserved-issuer check |
| Issuer refresher | create/update, 10 min timer, unknown `kid` (limited), backoff after failure | discovery + JWKS fetch through the guarded transport |
| Status reporter | issuer outcome change, ServiceAccount informer events, recent-subject buffer, 30 s tick | `UpdateStatus` via loopback client, rate-limited |

### Security invariants the implementation must keep (each has a test)

1. No identity is produced from unverified claims; unverified `iss`/`aud` only narrow the candidate list.
2. Keys are used only within the issuer state identified by the full `(url, discoveryURL, certificateAuthority)` triple.
3. The resulting user is always a ServiceAccount that exists now; cross-namespace only with that ServiceAccount's annotation.
4. Every mapped group starts with `federation:<federation namespace>:`; system extra keys cannot be set or overridden by tenants.
5. Issuer URLs of ServiceAccount tokens and operator authenticators are never served by a federation.
6. The destination check is made on the connected address for every connection, including redirects and `jwks_uri`; loopback, link-local and API-server endpoints cannot be allowed by any setting.
7. Nothing from an issuer response reaches an API object except status code, size, media type and key count.
8. A token that fails verification causes no status write and at most a rate-limited key refresh.
9. With the gate off, none of the new code runs and no existing behaviour changes.

### Delivery slices

Ordered so each is reviewable alone and leaves the tree building and passing `make verify`; `/speckit-tasks` should keep this order.

1. Feature gate; API types (external, internal), validation, generated code, fixtures.
2. Registry (strategy, storage, per-namespace limit), storage provider wiring, settings flags, printers, RBAC rules. — *Resource usable, no authentication yet.*
3. `issuer` package: guard, fetcher, outcome rendering, key set, manager.
4. OIDC plugin options; federation authenticator, index, reuse cache; wiring into the authenticator chain. — *US1, US2, US5, US6, US7, US8.*
5. Cross-namespace consent (annotation, ServiceAccount warning). — *US4.*
6. Status reporter and metrics. — *US3.*
7. kubectl `create` and `describe`. — *US1 scenario 6, US3.*
8. Integration suite and benchmark.

### Risks

| Risk | Mitigation |
|---|---|
| Destination guard has a bypass (address forms, redirects, rebinding) | Deny-by-default on "not public global unicast"; check at dial time; table test over every range and embedded-IPv4 form; integration test observing that no connection reaches a listener |
| Control planes with proxy-only egress cannot reach public issuers | Documented alpha limitation (R5); flagged for review |
| `federation:` prefix collides with an operator's existing SSO group prefix | Documented as reserved when the gate is on (R9); flagged for review |
| Per-namespace limit raced by concurrent creates | Authenticator activates only the first `max` per namespace regardless (R13) |
| Status write load with many API servers and busy federations | Fixed per-federation and global write limits (R14); `recentSubjects` placement revisited for beta, as the spec says |
| SC-009 not met | Benchmark in slice 8; reuse cache covers repeated tokens; if still missed, the latency target yields, not verification (spec) |
| Spec says v1.39, tree is at 1.38 | Gate registered at the tree's binary version (R16); flagged for review |

## Post-design Constitution Check

Re-evaluated after Phase 1 against the table above: all gates PASS, none needs justification. The design adds no dependency, edits no generated file by hand, keeps staging free of `k8s.io/kubernetes` imports, and uses single-word package names.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
