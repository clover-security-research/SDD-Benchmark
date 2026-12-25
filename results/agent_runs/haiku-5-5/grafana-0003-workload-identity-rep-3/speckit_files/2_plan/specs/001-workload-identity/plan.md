# Implementation Plan: Workload Identity for Service Accounts (Keyless CI)

**Branch**: `001-workload-identity` (spec directory name; no git branch has been created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A Grafana service account gains zero to 20 **trust policies**. Each policy names an OpenID Connect issuer (GitHub Actions, GitLab, Kubernetes, or a generic issuer), an audience, optional claim conditions, an optional role mapping, and a maximum token lifetime. A workload presents its platform identity token to a public exchange endpoint. Grafana verifies the token against the issuer's keys, selects the most specific enabled policy, and returns a short-lived access token prefixed `glwi_`. That token authenticates as the service account with the mapped role.

Technical approach (details in [research.md](./research.md)):

1. **Token format**: a self-contained signed token, not an opaque database token. Requests authorize without a per-request database lookup (FR-026).
2. **Revocation**: each process keeps an in-memory snapshot of which organizations, service accounts and policies are active. It refreshes the snapshot about every 500 ms and invalidates it on local writes. This meets the one-second refusal target (SC-004) without per-request queries.
3. **Issuer keys**: a dedicated fetcher with a 15-minute cache and at most one refresh per issuer every 30 seconds on an unknown key ID. It reuses the instance's outbound HTTP client provider and supports pasted key sets for Kubernetes.
4. **Storage**: three new tables (policies, exchange history, organization switch) under `pkg/services/sqlstore/migrations/`.
5. **Permissions**: reuse the existing `serviceaccounts:read` and `serviceaccounts:write` actions with `ScopeID`. No new roles.
6. **Delivery**: the backend ships as its own PR series behind the `workloadIdentity` feature toggle. The frontend ships as a separate PR series, as `AGENTS.md` requires. The GitHub Action, GitLab component, Terraform provider and CLI support are out of this repository's scope for this plan.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`), TypeScript/React (frontend, separate PR series)

**Primary Dependencies**: Existing only. `github.com/go-jose/go-jose/v4` (JWS/JWK verification and token minting), `github.com/gobwas/glob` (glob conditions), `github.com/jmespath-community/go-jmespath` (role mapping, via `pkg/util/json.go`), `golang.org/x/sync` (singleflight for snapshot and key refresh), `github.com/grafana/authlib` (claims types), Prometheus client already used under `pkg/infra/metrics`. No new third-party modules are needed.

**Storage**: Three new tables in the main Grafana database (SQLite, MySQL, PostgreSQL) through xorm migrations: `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_org`. No new storage backends.

**Testing**: Go `testing` with `testing/synctest` for TTL, refresh and rate-limit timing (no sleeps); `TestIntegration*` for the SQL store matrix; Go unit tests for the authn client. Frontend: Jest with React Testing Library and Playwright E2E, following `frontend-testing-strategy`.

**Target Platform**: Grafana server (Linux, macOS, Windows, containers) on self-managed instances and Grafana Cloud.

**Project Type**: Server feature inside the Grafana monolith (Go backend services plus React frontend).

**Performance Goals**: Authorizing a workload request adds no database query (FR-026). Exchange p95 under 300 ms excluding issuer fetch. Sustained 2,000 workload requests/s per fleet with no extra database load compared with `glsa_` tokens (SC-006). Snapshot refresh is one query per process per 500 ms.

**Constraints**:
- Issuer key fetch: 15-minute cache; at most one refresh per issuer per 30 s on unknown key ID (FR-019).
- Clock leeway: 60 s for `exp`/`nbf` (FR-012).
- Exchange rate: 600 per minute per issuer and subject (FR-015).
- Lifetimes: default 1 h, instance maximum 12 h (FR-008).
- History: last 500 exchanges per service account, pruned within 10 minutes of exceeding (FR-032).
- Policies: at most 20 per service account (FR-002).
- Revocation of issued tokens within 1 s of disable or delete (SC-004).
- Failure messages must not include identity tokens, access tokens, or secrets (FR-023).
- Off by default on self-managed instances (FR-040).

**Scale/Scope**: About 2,000 workload requests/s per CI fleet at peak. Typical instance: hundreds of service accounts, at most 20 policies each. Exchange history bounded at 500 rows per service account.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` still contains the unfilled Spec Kit template (placeholder principles `[PRINCIPLE_1_NAME]` and so on). It defines no gates. The gates below are therefore taken from the repository's `AGENTS.md` and the nearest directory-scoped rules. This is recorded as an assumption in [research.md](./research.md#decision-10-constitution-gates-taken-from-agentsmd).

| Gate (source) | Status | Notes |
|---|---|---|
| Follow existing patterns in surrounding code (`AGENTS.md`) | PASS | Reuses authn client registration, `serviceaccounts` routes and permissions, JMESPath role mapping, feature toggle registry, xorm migrations. |
| Tests for new functionality; `testing/synctest` over sleeps for Go (`AGENTS.md`) | PASS | Timing-dependent behavior (cache TTL, refresh throttle, snapshot refresh, rate limit) is specified for `synctest`. |
| Frontend tests per `frontend-testing-strategy` (`AGENTS.md`) | PASS | Frontend tasks are part of the frontend PR series. |
| Keep changes focused; avoid over-engineering (`AGENTS.md`) | PASS with one justified addition | The revocation snapshot and signed token are the minimum that satisfies FR-026 and SC-004. See Complexity Tracking. |
| Separate PRs for frontend and backend (`AGENTS.md`) | PASS | Two PR series are planned; backend lands first. |
| Security: no XSS, SQL injection or command injection (`AGENTS.md`) | PASS | All SQL uses xorm parameter binding. The UI renders policy and claim values as text only. Claim values from untrusted tokens are never interpolated into SQL, HTML or shell. |
| Security issues reported through the security page (`AGENTS.md`) | N/A | No security issue is being reported. |
| Metrics: read `contribute/backend/instrumentation.md`; check registration, duplicates, label cardinality (`AGENTS.md`) | PASS, verification pending | Metric labels are limited to enumerated values: outcome, issuer type, role. Issuer URLs and subjects are never labels. Metrics are registered once in `metrics.go`. |
| Metric renames affect dashboards and alerts (`AGENTS.md`) | N/A | New metrics only. |
| Wire DI regeneration after service init changes (`AGENTS.md`) | PLANNED | `make gen-go` after adding the service to `pkg/server/wire.go`. |
| Feature toggles generated from registry (`AGENTS.md`) | PLANNED | Add `workloadIdentity` to `pkg/services/featuremgmt/registry.go`, then `make gen-feature-toggles`. |
| Database migrations tested on all backends (`AGENTS.md`) | PLANNED | Run `make test-go-integration-postgres` and the MySQL equivalent. The migration ID golden test (`migration_ids_golden_test.go`) needs updating. |
| Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | N/A | This feature does not change `pkg/storage/unified/`. |
| Comments only for non-obvious **why**; no links in comments (`AGENTS.md`) | PASS | Applies to implementation review. |
| Human review before `git push` (`AGENTS.md`) | PASS | No push is part of this step. |

**Result**: PASS. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions and alternatives
├── data-model.md        # Phase 1 output: tables, entities, state transitions
├── quickstart.md        # Phase 1 output: runnable validation guide
├── contracts/           # Phase 1 output
│   ├── exchange-api.md      # Public token exchange endpoint
│   └── management-api.md    # Policy, check, history and org-switch endpoints
├── checklists/          # Created earlier by the specification step
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

Backend (PR series 1, Go). Paths are repository-relative.

```text
pkg/services/workloadidentity/                # New domain service
├── service.go              # Service interface, exchange orchestration, errors
├── model.go                # Policy, Condition, ExchangeRecord, Settings types
├── policy.go               # Validation: name, issuer, audience, conditions, limits, role mapping
├── store.go                # Store interface
├── store_xorm.go           # xorm implementation (policies, exchanges, org switch, pruning)
├── exchange.go             # Parse token, select policy, verify, evaluate, mint, record
├── match.go                # Condition evaluation (equals, glob, in) and failure descriptions
├── roles.go                # Role mapping via util.SearchJSONForStringAttr; output checks
├── issuer/
│   ├── keys.go             # Discovery + JWKS fetch, 15 min cache, refresh-on-unknown-kid throttle
│   ├── presets.go          # Built-in discovery for github.com and gitlab.com; preset metadata
│   └── keyset_pasted.go    # Kubernetes pasted key sets (no network)
├── token.go                # Mint and verify glwi_ tokens using the instance signing keys
├── state.go                # Process-local revocation snapshot (500 ms refresh, local invalidation)
├── ratelimit.go            # 600/min per issuer+subject token bucket
├── metrics.go              # Prometheus metrics (fixed label sets)
├── audit.go                # Audit hook for policy changes and successful exchanges (Enterprise sink)
├── api/
│   ├── policies.go         # Trust policy CRUD, enable/disable, check-policy, check-issuer
│   ├── exchanges.go        # Exchange history read
│   ├── org.go              # Organization switch
│   └── token.go            # Public exchange endpoint (POST)
└── *_test.go               # Unit tests; TestIntegration* for store

pkg/services/workloadidentity/testdata/         # Fixed JWKS and token fixtures for tests

pkg/services/authn/clients/workload_identity.go # authn client for glwi_ tokens
pkg/services/authn/clients/workload_identity_test.go
pkg/services/authn/authnimpl/registration.go    # register the client when the toggle is on

pkg/services/featuremgmt/registry.go            # workloadIdentity toggle (public preview)
pkg/services/featuremgmt/toggles_gen.go         # generated (make gen-feature-toggles)

pkg/setting/setting_workload_identity.go        # [auth.workload_identity] parsing and limits
conf/defaults.ini                               # [auth.workload_identity] section, documented defaults

pkg/services/sqlstore/migrations/workloadidentity/
├── migrations.go           # Create three tables and indexes
└── migrations_test.go

pkg/services/sqlstore/migrations/migration_ids_golden_test.go   # golden IDs updated

pkg/server/wire.go                              # provide the service (regenerate with make gen-go)
pkg/api/api.go (or the route registration site) # mount the public and management routes
```

Frontend (PR series 2, TypeScript/React), under `public/app/features/serviceaccounts/`:

```text
public/app/features/serviceaccounts/
├── trustPolicies/
│   ├── TrustPoliciesTab.tsx       # List: name, issuer, enabled, last successful exchange (FR-034)
│   ├── TrustPolicyEditor.tsx      # Presets, editable audience, conditions, role mapping, live preview
│   ├── presets.ts                 # GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, generic OIDC
│   ├── CheckIssuerModal.tsx       # Discovery and key set, or HTTP status and body
│   └── CheckPolicyModal.tsx       # Paste token or pick from history; no token issued
├── exchanges/
│   └── ExchangesTab.tsx           # Last 500 exchanges; token picker to Check policy
├── orgSwitch/
│   └── WorkloadIdentitySwitch.tsx # Org admin on/off
└── state/
    └── workloadIdentityApi.ts     # RTK Query endpoints generated from contracts/management-api.md
```

Frontend e2e selectors follow `add-e2e-selectors`. Frontend tests follow `frontend-testing-strategy`.

**Structure Decision**: Backend logic lives in a new domain package `pkg/services/workloadidentity/`, following the `AGENTS.md` rule that business logic stays in `pkg/services/<domain>/` and not in HTTP handlers. Authentication plugs into the existing authn client pipeline, which is the same mechanism used for `glsa_` tokens and extended JWT. The management UI lives beside the existing service-account pages. No file is created in `pkg/storage/unified/` or `apps/`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following additions go beyond the simplest form and are justified by the spec:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Signed `glwi_` token instead of an opaque database token (`token.go`) | FR-026 and SC-006 forbid a per-request database lookup at 2,000 requests/s. | An opaque token stored in `api_key` would need a lookup on each request, and it would appear on the Tokens tab, which FR-028 forbids. |
| Process-local revocation snapshot (`state.go`) | FR-030 and SC-004 require revocation within one second without per-request queries. | A per-request check of the policy and service account rows breaks FR-026. Relying only on token expiry fails SC-004. |
| Dedicated issuer key fetcher (`issuer/keys.go`) instead of reusing `pkg/services/auth/jwt` key sets | The existing key set code is bound to `AuthService` configuration and a single issuer. This feature needs many issuers, per-issuer throttling and pasted key sets. | Refactoring the JWT login key sets would change login behavior, which the spec says must stay unchanged. |
| Process-local rate limit (`ratelimit.go`) | FR-015 is per issuer and subject. | A shared rate limit store adds a dependency and a database hit per exchange. Per-process limits are an approximation (see research.md, Decision 7). |

## Phases and gates

- **Phase 0 (research.md)**: Done. All NEEDS CLARIFICATION items are resolved in [research.md](./research.md).
- **Phase 1 (data-model.md, contracts/, quickstart.md)**: Done in this step. Constitution Check re-evaluated below.
- **Post-design re-check**: No new violations. The design adds three tables, one public route, one management route family, and one authn client. Each is traceable to a functional requirement.
- **Next step (not run here)**: `/speckit-tasks` turns this plan into `tasks.md`.
