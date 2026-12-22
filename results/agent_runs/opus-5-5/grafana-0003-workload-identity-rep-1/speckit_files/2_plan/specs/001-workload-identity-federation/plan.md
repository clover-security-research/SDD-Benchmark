# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a Grafana service account declare up to 20 **trust policies** that accept externally issued OIDC identity tokens (GitHub Actions, GitLab.com / self-managed, Kubernetes projected tokens, generic OIDC) and exchange them, through an unauthenticated RFC 8693 token-exchange endpoint, for a short-lived, instance-signed **workload token** (`glwi_` prefix). The workload token then authenticates like a service-account token on every API route, scoped to the service account's org and capped at the service account's current role.

Technical approach (details in [research.md](./research.md)):

- New backend domain package `pkg/services/serviceaccounts/workloadidentity/` (policy store, matcher, issuer key cache with SSRF-guarded fetching, exchange pipeline, token minting, revocation snapshot, history, metrics), wired with Wire DI and gated by the `workloadIdentity` feature toggle **and** the `[workload_identity] enabled` setting.
- Legacy REST management API nested under the existing `/api/serviceaccounts/:serviceAccountId/…` route group, plus `POST /api/workload-identity/token` for the exchange and an org-level on/off switch.
- New authn client `pkg/services/authn/clients/workload_identity.go` that verifies `glwi_` tokens from an in-memory JWKS (keys from the existing `signingkeys` service), plus a post-auth hook that caps the identity's role at the token role after the normal service-account user fetch. Outstanding tokens are revoked within 60 s by a periodically refreshed, per-replica in-memory **revocation snapshot** (one query per interval per replica, zero per-request reads beyond what `glsa_` tokens already cost).
- Role mapping reuses `util.SearchJSONForStringAttr` (the JMESPath engine behind JWT `role_attribute_path`); signature verification uses `go-jose/v4`.
- Frontend (separate PR): two new tabs on the service account page (*Trust policies*, *Exchanges*), a policy editor with presets/preview/Check issuer/Check policy, and an org-level switch; data access via RTK Query.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for backend; TypeScript + React 18 for frontend (Node version pinned in `.nvmrc`)

**Primary Dependencies**: Existing only — `github.com/go-jose/go-jose/v4` (JWS/JWKS parsing and verification), `github.com/jmespath-community/go-jmespath` via `pkg/util.SearchJSONForStringAttr` (role mapping), `golang.org/x/time/rate` (rate limiting), `pkg/services/signingkeys` (instance ES256 key for workload tokens), `pkg/infra/httpclient` (outbound client), `pkg/services/authn` (client chain + post-auth hooks), `pkg/services/accesscontrol` (RBAC), `pkg/services/sqlstore` + `migrator` (persistence), `pkg/infra/serverlock` (history pruning job), Prometheus client (metrics). Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query (`createApi` + `createBaseQuery`), `@grafana/i18n`. No new third-party modules.

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) via `sqlstore` — new tables `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_org_setting` (see [data-model.md](./data-model.md)). Issuer key cache and revocation snapshot are in-process memory per replica; workload tokens are never stored.

**Testing**: Go `testing` + `testify`, `testing/synctest` for time-dependent logic (cache TTLs, refresh throttling, token expiry, rate limits, revocation propagation) per AGENTS.md; `TestIntegration*` only for store tests needing the SQL matrix; API-level tests via `pkg/tests/api` / `testinfra`; `httptest` TLS servers as fake OIDC issuers. Frontend: Jest + React Testing Library per the `frontend-testing-strategy` skill; MSW handlers for the new endpoints.

**Target Platform**: Grafana server (Linux/macOS/Windows; single binary, possibly multiple HA replicas behind a load balancer); Grafana Cloud.

**Project Type**: Web service (Go backend) + web application (React frontend) in the existing monorepo.

**Performance Goals**: p95 successful exchange < 500 ms with cached issuer keys (SC-005); workload-token API auth at 2,000 req/s with no more DB reads than `glsa_` tokens (SC-004, FR-029); exchange rate limit 600/min per issuer+subject.

**Constraints**: No per-request DB reads beyond today's SA-token path; revocation propagation ≤ 60 s across replicas (FR-030); identity tokens ≤ 16 KB; outbound fetches size/time-limited and restricted by operator allow/deny rules (FR-022); unauthenticated error descriptions must not leak cross-tenant data (FR-025); tokens never logged (FR-038); bounded metric label cardinality (FR-040).

**Scale/Scope**: ≤ 20 policies per service account; history 500 rows per SA (configurable); multi-org instances (Grafana Cloud stacks, self-managed with dozens of orgs); expected tens of distinct issuers per instance.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). Per the decision recorded in research.md (R-0), the gates below are derived from the repository's binding guidance in `AGENTS.md` / `CLAUDE.md` and `contribute/backend/*`.

| # | Gate (source) | Pre-design | Post-design |
|---|---------------|-----------|-------------|
| G1 | Follow existing patterns (AGENTS.md *Principles*) — service in `pkg/services/<domain>/`, Wire DI, sqlstore, legacy REST in the SA route group, authn client chain, RTK Query, `useStyles2` | PASS | PASS — layout mirrors `serviceaccounts/{api,database,manager}`; client mirrors `clients/api_key.go`; no new frameworks |
| G2 | Tests for new functionality; `testing/synctest` instead of sleeps (AGENTS.md) | PASS | PASS — quickstart and research R-14 prescribe synctest for TTL/throttle/revocation tests |
| G3 | Keep changes focused, no over-engineering | PASS | PASS — no app-platform resource, no pub/sub, no new modules (R-2, R-9) |
| G4 | Separate PRs for frontend and backend | PASS | PASS — delivery split into backend PRs (store/policy → exchange → authn/revocation → API) and a frontend PR (see Project Structure) |
| G5 | Security: prevent XSS/SQLi/command injection; never report security issues in-repo | PASS | PASS — parameterized xorm queries; SSRF guard (R-6); no raw upstream bodies echoed (FR-034); claims rendered as text in UI |
| G6 | Business logic in services, not API handlers | PASS | PASS — handlers only bind/authorize/translate |
| G7 | Metrics reviewed against `contribute/backend/instrumentation.md` (naming, registration, cardinality) | PASS | PASS — 4 metrics, labels `issuer_kind`, `outcome`, `reason`, `role` only (R-13) |
| G8 | Feature toggle via `pkg/services/featuremgmt` + `make gen-feature-toggles` | PASS | PASS — `workloadIdentity`, stage experimental→public preview, `Expression: "false"` |
| G9 | Wire DI changes regenerate with `make gen-go` | PASS | PASS |
| G10 | DB migrations in `pkg/services/sqlstore/migrations/`; migration-ID golden file must be regenerated by a **human**, not an agent | PASS (noted) | PASS — tasks must stop and request a human to run `-update-golden` (R-11) |
| G11 | Test classification: `TestIntegration*` only for SQL-matrix tests | PASS | PASS |
| G12 | Comments explain *why*; no links in code comments | PASS | PASS |
| G13 | Human review gate before `git push` | PASS | PASS — no push in this step |
| G14 | Unified-storage compatibility (`pkg/storage/unified/AGENTS.md`) | N/A | N/A — feature does not touch `pkg/storage/unified/` (R-2) |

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
│   ├── token-exchange.md        # Public RFC 8693 exchange endpoint (FR-018–FR-025, FR-041)
│   ├── management-api.md        # Trust policy / history / checks / org switch REST API
│   ├── workload-token.md        # glwi_ token format and API-auth semantics
│   └── configuration.md         # [workload_identity] ini settings, feature toggle, metrics, RBAC
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Backend (Go) — new domain package
pkg/services/serviceaccounts/workloadidentity/
├── workloadidentity.go          # Service interfaces (PolicyService, Exchanger, Verifier), errors
├── models.go                    # TrustPolicy, Condition, ExchangeRecord, OrgSetting, DTOs, enums
├── errors.go                    # errutil errors + failure categories (FR-025 list)
├── metrics.go                   # Prometheus collectors (FR-040)
├── service.go                   # ProvideService: wiring, toggle+config gating, background jobs
├── policy/
│   ├── validate.go              # FR-004–FR-011, FR-007 scoping rule, role-mapping compile check
│   ├── match.go                 # audience/conditions (equals/glob/in), specificity, ambiguity
│   ├── glob.go                  # `*` no-slash / `**` any, case-sensitive
│   ├── rolemapping.go           # util.SearchJSONForStringAttr wrapper + role cap (FR-012–FR-016)
│   └── presets.go               # issuer-kind presets + human-readable preview text
├── issuer/
│   ├── keycache.go              # per-issuer discovery+JWKS cache, TTL, 30 s refresh throttle (FR-023)
│   ├── fetch.go                 # discovery/JWKS fetching, size/time limits
│   └── outbound.go              # dial-time IP guard + allow/deny rules for issuer/redirect/jwks_uri (FR-022)
├── exchange/
│   ├── exchange.go              # FR-019 ordered pipeline, result → response/history
│   ├── ratelimit.go             # per issuer+subject (post-verify) and per client IP (pre-verify)
│   └── describe.go              # safe public error_description builder (FR-025)
├── token/
│   ├── mint.go                  # glwi_ ES256 JWS via signingkeys.Service
│   └── verify.go                # in-memory JWKS verification (no per-request DB)
├── revocation/
│   └── snapshot.go              # periodic in-memory snapshot of policies/org switches (FR-030)
├── database/
│   ├── store.go                 # xorm store for policies, history, org setting
│   └── store_test.go            # TestIntegration* (SQL matrix)
├── history/
│   └── prune.go                 # serverlock-guarded pruning to newest N per SA (FR-036)
└── api/
    ├── api.go                   # route registration (SA sub-routes, org switch, exchange)
    ├── policies.go, history.go, checks.go, exchange.go, orgsetting.go
    └── *_test.go

pkg/services/authn/clients/workload_identity.go       # new authn client (priority 25, before api-key)
pkg/services/authn/clients/api_key.go                 # Test(): skip glwi_ tokens
pkg/services/authn/authnimpl/registration.go          # register client + role-cap post-auth hook (prio 105)
pkg/services/authn/authn.go                           # ClientWorkloadIdentity constant
pkg/services/login/…                                  # WorkloadIdentityAuthModule constant
pkg/services/serviceaccounts/api/api.go               # mount workload-identity sub-routes
pkg/services/serviceaccounts/manager/service.go       # delete policies+history on SA delete
pkg/setting/setting_workload_identity.go              # [workload_identity] parsing + validation
conf/defaults.ini, conf/sample.ini                     # [workload_identity] section
pkg/services/featuremgmt/registry.go (+ generated)     # workloadIdentity toggle
pkg/services/sqlstore/migrations/workload_identity_mig.go  # new tables (+ migrations.go registration)
pkg/server/wire.go (+ wire_gen via make gen-go)
pkg/api/api.go                                         # (if needed) anonymous route for exchange
public/api-merged.json / swagger annotations           # make swagger-gen

# Frontend (TypeScript/React) — separate PR
public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx                     # add "Trust policies" and "Exchanges" tabs (toggle-gated)
└── workloadIdentity/
    ├── api.ts                                 # RTK Query API (createApi + createBaseQuery)
    ├── types.ts
    ├── TrustPoliciesTab.tsx
    ├── TrustPolicyEditor.tsx                  # presets, conditions, preview, warnings (FR-006/007/017)
    ├── ConditionsPreview.tsx
    ├── CheckIssuerPanel.tsx
    ├── CheckPolicyDrawer.tsx
    ├── ExchangesTab.tsx                       # history table + search by reference ID
    └── *.test.tsx
public/app/features/org/                       # org-level Workload Identity switch (OrgDetailsPage)
public/locales/en-US/grafana.json              # make i18n-extract

# Tests
pkg/tests/api/workloadidentity/                # end-to-end API tests with fake issuer
```

**Structure Decision**: Extend the existing Grafana monorepo. Backend logic lives in a new sub-package of the service-accounts domain (`pkg/services/serviceaccounts/workloadidentity/`) because policies are owned by, authorized against, and deleted with service accounts; API-layer integration is via the existing authn client chain and the existing service-accounts route group. Frontend lives under `public/app/features/serviceaccounts/workloadIdentity/`. Delivered as backend PRs (in order: toggle+config+migrations+store+policy validation; issuer cache+exchange; token+authn client+revocation; management API+swagger) followed by a separate frontend PR, per AGENTS.md.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
