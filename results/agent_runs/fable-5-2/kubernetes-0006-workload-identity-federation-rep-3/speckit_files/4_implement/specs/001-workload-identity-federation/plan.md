# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced, alpha `WorkloadIdentityFederation` resource (`authentication.k8s.io/v1alpha1`, short
name `wif`, feature gate `WorkloadIdentityFederation`, off by default) with which a namespace admin
declares that tokens from an external OIDC issuer, for listed subjects, authenticate as a
ServiceAccount.

Technical approach (details and rationale in [research.md](./research.md)):

- A new token authenticator inside kube-apiserver, placed after every existing authenticator and
  outside the shared token cache. It routes a token to candidate federations by its unverified issuer
  and subject, then verifies the signature against the candidate's own key source and re-checks every
  claim on the verified token before any author-supplied expression runs. Work per request is capped.
- Key sources are shared by federations with identical issuer configuration and are fetched through a
  guarded HTTP client that checks the address actually connected to, so namespace users cannot aim the
  control plane at loopback, link-local or operator-unpermitted internal addresses.
- Claim mapping and validation reuse the existing structured-authentication validation, CEL compiler
  and evaluation code; the evaluation half of the OIDC plugin is extracted into an exported helper
  without changing its behaviour.
- The identity is the referenced ServiceAccount's, read live from the informer; mapped groups are
  forced into `system:federated:<namespace>:<group>`; cross-namespace references need an acceptance
  annotation on the target ServiceAccount.
- Results are reused only for the byte-identical token, for at most 10 seconds and never past expiry,
  and are re-validated against informer state on every hit, so revocation follows the informer.
- Status (three conditions, effective audiences, up to 20 recent subjects) is written by each API
  server on transitions only, merged and rate-limited.
- `kubectl create workloadidentityfederation`, a describer and printer columns; default RBAC for
  `admin` / `edit` / `view`; four kube-apiserver flags; alpha metrics with closed label sets.

## Technical Context

**Language/Version**: Go, the version pinned by this repository (`go 1.27.0` in `go.mod`)

**Primary Dependencies**: Already vendored, no new modules: `k8s.io/apiserver` (authenticator
interfaces, structured-authentication validation, `authentication/cel`, generic registry),
`github.com/coreos/go-oidc/v3`, `github.com/go-jose/go-jose/v4`, `cel.dev/cel-go`, `k8s.io/client-go`
(generated typed client, informer, lister), `k8s.io/component-base` (feature gates, metrics),
`golang.org/x/time/rate`

**Storage**: etcd through the generic registry, `/registry/workloadidentityfederations/<ns>/<name>`,
storage version `authentication.k8s.io/v1alpha1`. Key sets, the federation index and the result cache
are in memory per API server

**Testing**: `make test` (unit, table-driven), `make test-integration` (in-process kube-apiserver with
an in-process TLS test issuer, `test/integration/auth`), `make verify`. No e2e suite in alpha

**Target Platform**: kube-apiserver (Linux control plane) and `kubectl` (all client platforms)

**Project Type**: Change to an existing monorepo: API types, API server registry and authenticator,
generated clients, CLI

**Performance Goals**: ≤ 2 ms added at p99 at 1,000 federated requests/s per API server with every
token verified (SC-008); per-request cost independent of the number of federations sharing an issuer
(FR-022); status writes ≤ about 1 per federation per minute per API server (SC-012)

**Constraints**: Revocation within 60 s (FR-021); no authentication on unverified token contents
(FR-016); issuer fetches restricted by connected address, ≤ 3 `https` redirects, ≤ 128 KiB / 1 MiB,
10 s (FR-024, FR-025); no response content in status (FR-028); metric labels from closed sets (FR-034);
existing authenticators' behaviour unchanged (SC-009); generated files only via `make update`;
staging code must not import `k8s.io/kubernetes`

**Scale/Scope**: Default 50 federations per namespace, design point of 500 federations on one public
issuer; 64 subjects, 16 audiences, 64 rules and 64 extra mappings per federation; 16 candidates and 4
key sources examined per request; result cache of 16,384 entries. One new API kind, one new
authenticator package, four flags, one kubectl subcommand

No item is left as NEEDS CLARIFICATION; open points were decided in [research.md](./research.md) and
the ones worth a reviewer's attention are marked there with "⚠ confirm".

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template and defines no principles. The gates
below are the repository's own rules from `AGENTS.md`, which the implementation must follow.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | How the plan complies |
|---|---|---|---|
| Generated files are read-only; run `make update` | PASS | PASS | New types carry generator tags; clients, informers, listers, apply configurations, deepcopy, conversion, defaults, protobuf and OpenAPI are regenerated |
| `go.mod` / `go.work` are generated; no `go mod tidy` | PASS | PASS | No new dependency; all libraries are already vendored |
| Staging is the source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | API types, well-known issuer constants, the `ClaimsMapper` extraction and kubectl changes live in staging and import only staging; the authenticator lives in `plugin/pkg/auth` and imports staging |
| License boilerplate on every `.go` file | PASS | PASS | Applies to all new files |
| Changes focused and reviewable | PASS | PASS | Work splits into independently reviewable commits (see Delivery slices) |
| Relevant tests, no trivial ones | PASS | PASS | Tests target validation, verification, destination guard, revocation, status content and the integration scenarios in [quickstart.md](./quickstart.md) |
| Comments explain why; actionable error messages | PASS | PASS | Validation and status messages are specified in [contracts/api-resource.md](./contracts/api-resource.md) |
| Packages lowercase, single word, matching directory | PASS | PASS | `federation`, `issuer`, `workloadidentityfederation` (registry convention), `storage` |
| PR discloses AI use; no `@mentions`, `fixes #`, or `Co-authored-by` in commits | n/a here | n/a here | Applies when commits and the PR are created; planning creates neither |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-resource.md
│   ├── authentication.md
│   ├── operator-config.md
│   └── kubectl.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                         # + WorkloadIdentityFederation, List, spec/status types
├── register.go                      # + register the new kinds
└── wellknown.go                     # new: public issuer URLs, annotation and extra-key names

pkg/apis/authentication/
├── types.go, register.go            # + internal types
├── v1alpha1/                        # conversion/defaults regenerated
└── validation/validation.go         # + ValidateWorkloadIdentityFederation{,Update,StatusUpdate}

pkg/registry/authentication/
├── workloadidentityfederation/
│   ├── strategy.go                  # new: spec/status strategies, warnings, reset fields
│   └── storage/storage.go           # new: REST + status REST, short name, per-namespace limit on create
└── rest/storage_authentication.go   # + v1alpha1 storage, gated

pkg/features/kube_features.go        # + WorkloadIdentityFederation (alpha, off)
pkg/kubeapiserver/
├── options/authentication.go        # + four flags, validation, wiring of informers and client
└── authenticator/config.go          # + federation authenticator after the cached union; operator-issuer getter

plugin/pkg/auth/authenticator/token/federation/
├── authenticator.go                 # new: request path, time/audience checks, identity construction
├── index.go                         # new: issuer → subject index (exact map + prefix trie)
├── manager.go                       # new: informer-driven index and key-source lifecycle, limit, conflicts
├── resultcache.go                   # new: token-hash LRU with live re-validation
├── status.go                        # new: condition and recent-subject reporter
├── metrics.go                       # new
└── issuer/
    ├── guard.go                     # new: address classification and dial-time enforcement
    ├── fetch.go                     # new: bounded discovery/key fetch, failure categories
    └── source.go                    # new: key source (oidc.KeySet), refresh schedule, kid-miss limiter

staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go
                                     # extract exported ClaimsMapper; jwtAuthenticator calls it

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (+ testdata)
                                     # admin: write; admin/edit/view: read (gated)
pkg/printers/internalversion/printers.go          # table columns
pkg/controlplane/instance.go, pkg/controlplane/apiserver/apis.go
                                     # pass federation settings to the storage provider; start the manager

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/create_workloadidentityfederation.go   # new; registered in create.go
└── describe/describe.go                              # + describer

test/integration/auth/workloadidentityfederation_test.go   # new
test/integration/etcd/data.go                               # storage path fixture
test/integration/apiserver/apply/{reset_fields,status}_test.go

# Regenerated by `make update` (not hand-edited)
staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers,applyconfigurations}/authentication/v1alpha1/
staging/src/k8s.io/api/authentication/v1alpha1/{generated.*,zz_generated.*,types_swagger_doc_generated.go}
staging/src/k8s.io/api/testdata/, api/openapi-spec/, api/discovery/, pkg/generated/openapi/
test/compatibility_lifecycle/reference/versioned_feature_list.yaml
```

**Structure Decision**: Follow the repository's existing layout for each concern rather than introduce
a new top-level area. API types go beside the other `authentication.k8s.io` versions; storage follows
`pkg/registry/<group>/<resource>/{strategy.go,storage/}`; the authenticator sits next to the bootstrap
token authenticator under `plugin/pkg/auth/authenticator/token/` because it needs the ServiceAccount
and federation informers and kube-only feature gates, which the generic OIDC plugin in staging must
not depend on. Only the reusable claim-evaluation code is touched in staging.

## Design Overview

### Request path

```text
bearer token
  └─ existing token authenticators (cached union)  ── success ──► unchanged identity
        │ declined / failed
        ▼
  federation authenticator (feature gate on, informers synced)
        1 shape checks (size, 3 segments, iss/sub strings)            ── fail ──► not authenticated
        2 result cache by sha256(token) + live re-validation          ── hit  ──► identity
        3 index lookup by unverified iss, sub, aud  → ≤16 candidates, oldest first
        4 per candidate: verify signature with its key source (≤4 sources, memoised)
             → verified iss/sub/aud/exp/nbf/iat/lifetime
             → ServiceAccount exists (+ acceptance if cross-namespace)
             → claim validation rules, then group/extra mappings
        5 first full pass → identity, cache, record subject            none pass ──► 401
```

### Components and responsibilities

| Component | Responsibility | Requirements |
|---|---|---|
| API types, validation, strategy, storage | Shape, write-time rejection and warnings, status isolation, per-namespace limit, gating | FR-001–FR-009, FR-011, FR-013 |
| Manager | Watches federations; decides which are active (limit, issuer conflict, compile, audience); builds the immutable index; owns key-source lifecycle | FR-004, FR-006, FR-018, FR-021, FR-023 |
| Issuer guard / fetch / source | Destination policy at dial time, redirect and size limits, failure categorisation, key refresh and kid-miss limiting, per-configuration key isolation | FR-023–FR-026, FR-028 |
| Authenticator | The request path above; identity construction with forced group marker and system extra keys | FR-010, FR-012, FR-014–FR-020, FR-022 |
| Result cache | Identical-token reuse bounded by expiry and informer state | FR-016, FR-021 |
| Status reporter | Conditions on transition, merged recent subjects, write rate limits | FR-027–FR-030 |
| Options and wiring | Flags, startup validation, chain placement, operator-issuer getter, post-start hook | FR-014, FR-033 |
| Metrics | Outcomes, fetches, cache size, status writes | FR-034 |
| RBAC bootstrap policy | Default role rules | FR-002, FR-003 |
| kubectl | `create`, `describe`, table columns | FR-031, FR-032 |

### Delivery slices

Ordered so each is reviewable and testable on its own; `tasks.md` will break these down.

1. **API and storage**: feature gate, types, generated code, validation, strategy, storage with limit,
   RBAC rules, printer columns, etcd/apply fixtures. Federations can be stored and read; nothing
   authenticates. (US1-5..6, US5-1..2)
2. **Claims mapper extraction** in the OIDC plugin, with existing tests unchanged.
3. **Issuer package**: guard, bounded fetch, key source. Unit-tested in isolation, including every
   never-permitted range, redirects and DNS answers that change between lookups. (US4-2, FR-024/025)
4. **Authenticator, index, manager, chain wiring, flags**: same-namespace authentication, revocation,
   ordering after operator authenticators, audience and lifetime rules, result cache. (US1, US2, US5)
5. **Status reporter and metrics**. (US3, FR-030, FR-034)
6. **Cross-namespace acceptance**. (US6)
7. **Claim mappings and rules with the group marker**. (US7)
8. **kubectl create and describe**. (US1-7, FR-031/032)
9. **Integration suite and benchmark** covering [quickstart.md](./quickstart.md). (US8, SC-*)

### Security properties the tests must pin

These are the departures the spec made from the PRD; each needs a test that would fail if the property
regressed.

| Property | Where enforced |
|---|---|
| No authentication from unverified claims; a forged token copying a recent subject is rejected | authenticator steps 3–4; result cache keyed by full token |
| Keys never shared across differing issuer configurations | key-source identity |
| Federation never overrides or rescues a token of another authenticator | chain placement; disallowed-issuer check at write time and at run time |
| Cross-namespace reference inert without acceptance; no existence oracle | authenticator step 4; single status reason |
| Mapped groups cannot be unmarked, `system:` or operator groups | identity construction |
| Control plane never connects to loopback/link-local/unpermitted internal addresses, including via redirect, `jwks_uri` or DNS rebinding | dial-time guard |
| Status contains no response body, header bytes, resolved addresses or redirect targets | fetch result type carries only category, code, bucket, count |
| Unauthenticated traffic cannot drive issuer fetches above a fixed rate or trigger expression evaluation | shape checks, kid-miss limiters, ordering of step 4 |
| Token lifetime and expiry enforced per token, including on reuse | time checks; cache TTL bounded by `exp` |

### Known limitations carried forward

Recorded with rationale in [research.md](./research.md); none blocks alpha.

- Overlapping federations in different namespaces can misdirect or, through the candidate caps, deny a
  later team's tokens (R3, R15). Spec open risk; flagged for security review.
- Public issuers are unreachable from control planes that only have proxied or tunnelled egress (R6).
- A configured webhook token authenticator sees federated tokens before federation does (R1).
- API servers with different network views can alternate the `IssuerReady` condition (R13).
- Write access to federations equals token-minting for every ServiceAccount in the namespace; true of
  the default `admin` role already, relevant to custom roles (R8).
- Author-controlled extra attributes may mislead external authorizers that ignore the federation key
  (spec open risk; documentation).
- The tree is at 1.38 while the PRD names 1.39; version labels follow the tree at merge time (R18).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
