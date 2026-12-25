# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-workload-identity-federation/spec.md`

## Summary

Add a namespaced `WorkloadIdentityFederation` resource that lets a team accept OIDC tokens from an external issuer as one ServiceAccount.

The kube-apiserver gains a token authenticator that runs after every existing one. It finds candidate federations through an informer-backed index, verifies the token against keys fetched for that federation's own issuer settings, and re-checks the federation, ServiceAccount and operator settings on every use, including cached results. Issuers are fetched by a hardened client that checks the address it actually connects to. Operators control the feature through a reloadable configuration file.

The main choice is **not** to build on `oidc.New`: it assumes trusted configuration and would, for example, fetch URLs named inside a token ([research R1](./research.md)).

## Technical Context

**Language/Version**: Go 1.27.4 (`.go-version`)

**Primary Dependencies**: All already vendored: `go-jose/v4`, `cel.dev/cel-go` through `k8s.io/apiserver/pkg/authentication/cel`, client-go informers and leader election. No new modules.

**Storage**: etcd through the generic registry, stored as `authentication.k8s.io/v1alpha1`. Issuer keys and the token cache are in memory only.

**Testing**: `make test`, `make test-integration`, a Go benchmark, and one feature-gated e2e test

**Target Platform**: kube-apiserver on Linux; kubectl on all its platforms

**Project Type**: API server feature plus CLI commands, in the existing monorepo

**Performance Goals**: At most 2 ms added at p99, at 1,000 requests per second with fresh tokens (SC-004). A prototype measured 0.9 ms (R12).

**Constraints**: Access ends within 60 seconds of revocation, even with a stalled watch. No behaviour change with the gate off. No response content in status.

**Scale/Scope**: 50 federations per namespace by default; thousands per cluster; one shared fetcher per distinct issuer settings

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and sets no principles. The gates below come from `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Generated files come from `make update`, never edited by hand | Pass | Pass |
| No manual `go.mod` changes | Pass | Pass: no new modules |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass: API types, the config kind and `ClaimsEvaluator` are in staging; everything needing ServiceAccounts or the registry is in-tree |
| License header on every `.go` file | Pass | Pass |
| Focused, reviewable changes | At risk | Pass: split into the PRs below |
| Relevant tests, no trivial ones | Pass | Pass: see [quickstart.md](./quickstart.md) |
| Actionable error messages | Pass | Pass: messages set in [contracts/api.md](./contracts/api.md) |

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R18
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── operator-config.md
│   ├── kubectl.md
│   └── metrics-and-audit.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

New files and directories are marked `+`. Generated output is left out.

```text
staging/src/k8s.io/
├── api/authentication/v1alpha1/              types.go, register.go: the resource
├── apiserver/
│   ├── pkg/apis/apiserver/                   WorkloadIdentityFederationConfiguration: internal, v1alpha1, validation
│   ├── pkg/apis/apiserver/validation/        export mapping and rule validation without a username
│   ├── pkg/authentication/cel/               report actual evaluation cost
│   └── plugin/pkg/authenticator/token/oidc/  + claims_evaluator.go, extracted from oidc.go
└── kubectl/pkg/
    ├── cmd/create/                           + create_workloadidentityfederation.go
    └── describe/describe.go                  describer

pkg/
├── apis/authentication/                      internal type, conversion, fuzzer, validation
├── features/kube_features.go                 WorkloadIdentityFederation gate
├── registry/authentication/
│   ├── + workloadidentityfederation/         strategy, storage, per-namespace limit
│   └── rest/storage_authentication.go        first v1alpha1 storage for this group
├── printers/internalversion/printers.go      table columns
├── kubeapiserver/
│   ├── authenticator/config.go               append federation; publish the operator's current JWT config
│   ├── options/authentication.go             wiring
│   ├── options/ + workload_identity_federation.go   flags, file loading and reload
│   └── default_storage_factory_builder.go    storage version
└── controlplane/
    ├── instance.go, apiserver/apis.go        pass settings to the REST provider
    └── apiserver/server.go, config.go        post-start hook, serving check

plugin/pkg/auth/
├── authenticator/token/ + workloadidentity/
│   ├── authenticator.go                      verification order (R3)
│   ├── index.go                              issuer buckets, versions
│   ├── cache.go                              exact-token cache (R4)
│   ├── freshness.go                          revocation bound (R5)
│   ├── settings.go                           operator snapshot, permission filter
│   ├── issuers.go                            shared issuer state, refresh (R8)
│   ├── fetcher.go, addresses.go              hardened client (R7)
│   ├── status.go, recorder.go                conditions, recent subjects (R10)
│   └── metrics.go
└── authorizer/rbac/bootstrappolicy/          admin, edit and view rules, testdata

test/
├── integration/apiserver/ + workloadidentity/
├── integration/etcd/data.go                  storage round trip
├── compatibility_lifecycle/reference/        feature list
└── e2e/auth/ + workload_identity_federation.go
```

**Structure Decision**: The authenticator goes beside the bootstrap-token authenticator in `plugin/pkg/auth/authenticator/token/`, because like it, it depends on cluster objects and cannot live in staging. It is one package: its parts share the settings snapshot and issuer state, and have no other users.

## Design

### Request path

```text
bearer token
  -> existing chain with its cache (unchanged) --accepts--> done
  -> federation, only if API audiences match
       cached exact token? -> re-check expiry, index version, key, ServiceAccount, freshness
       otherwise           -> index by iss + aud, filter by subject
                           -> signature, once per issuer settings
                           -> time, issuer, audience, subject from verified claims
                           -> per federation, oldest first:
                                rules -> ServiceAccount, opt-in, freshness -> mappings -> permission filter
                           -> identity, audit annotations, recorder (non-blocking)
```

### Wiring

- `BuildGenericConfig` calls `Authentication.ApplyTo` before the REST storage exists, so `ApplyTo` creates one federation component holding the settings, index and issuer state. It is kept on the completed options for `CreateConfig` to hand to the registry strategy and the post-start hook. This avoids changing the exported signature of `BuildGenericConfig`.
- The authenticator uses the shared `versionedInformers`. Until they sync, federated tokens are refused.
- The post-start hook starts issuer refresh, the freshness loop, the recorder and the leader-elected status writer. It does not block readiness, so a dead external issuer cannot stop an API server from starting.
- `updateAuthenticationConfig` publishes issuers, audiences and `extra` keys whenever the operator's JWT configuration is swapped. Federation reads them for FR-003 and FR-025.
- The generic control plane sample does not serve Services, so `.svc` issuer hosts are supported only in kube-apiserver.

### Security properties and where they are enforced

| Property | Enforced in | Requirement |
|---|---|---|
| No identity from unverified claims | `authenticator.go`, `cache.go` | FR-014, FR-015 |
| ServiceAccount consent, on every use | `authenticator.go` | FR-023 |
| Groups and extra limited to what the operator permits | `settings.go` | FR-024, FR-025 |
| No connection to internal addresses | `addresses.go`, in the dialer | FR-028, FR-029 |
| No response content in status | Typed errors from `fetcher.go` | FR-033 |
| Cost bounded for hostile input | `authenticator.go`, `issuers.go`, CEL limits | FR-008, FR-018 |
| Revocation within 60 seconds | `freshness.go`, `issuers.go`, settings reload | FR-020 |

### Delivery order

Each PR builds, passes `make verify`, and does nothing with the gate off.

1. **OIDC refactor**: extract `ClaimsEvaluator`, export validation, report CEL cost. No behaviour change; existing OIDC tests are the check.
2. **API**: gate, types, validation, registry, RBAC, printers, generated code. The resource can be stored but authenticates nobody.
3. **Operator settings**: config kind, flags, reload, settings-dependent validation, per-namespace limit.
4. **Issuer fetching**: address policy, fetcher, issuer state, `IssuerReady`. No authentication yet, so SSRF review stands alone.
5. **Authentication**: index, verification, cache, freshness, consent, permission filter, audit, metrics, benchmark. Completes stories 1, 2, 4, 5, 6 and 7 on the server.
6. **Status**: `ServiceAccountFound`, `ClaimMappingsPermitted`, recent subjects. Completes story 3.
7. **kubectl**: create and describe, plus the e2e test.

PRs 4 and 5 need SIG Auth security review.

## Decisions to confirm

Made without anyone to ask. The first three change what users see.

| Decision | Effect |
|---|---|
| No HTTP proxy support for issuer fetches (R7) | Clusters whose API servers reach the internet only through a proxy cannot use alpha |
| With a token webhook configured, every mapped `extra` key needs operator permission (R16) | The webhook's keys cannot be known, so the safe reading of FR-025 applies |
| Shared-issuer rules also apply to existing federations (R14) | Adding a shared issuer immediately disables existing `*` subjects for it |
| Metric names are ours, not the PRD's (R18) | The PRD is not in this repository; compare before merging |
| Distributed claims are not supported (R1) | Differs from `AuthenticationConfiguration`, which would fetch URLs from the token |
| The per-namespace limit can overshoot slightly with several API servers (R14) | At most one extra per additional server |

## Complexity Tracking

No gate is violated. Two parts are more complex than the obvious version, for these reasons:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Freshness table beside the informers | FR-020 sets a hard 60-second bound | Informers have no upper bound on staleness if a watch stalls |
| Leader-elected status writer | API servers can disagree about whether an issuer is reachable | Every server writing would flap the condition and multiply writes |
