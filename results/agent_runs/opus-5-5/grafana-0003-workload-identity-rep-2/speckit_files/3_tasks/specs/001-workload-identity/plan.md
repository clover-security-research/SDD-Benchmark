# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service accounts get **trust policies**. Each policy names an OIDC issuer (GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes or a generic issuer), an audience, claim conditions, an optional JMESPath role mapping and a maximum lifetime. A workload sends its own OIDC token to a new unauthenticated RFC 8693 endpoint (`POST /api/workload-identity/token`). Grafana verifies the signature with keys from the issuer's discovery document, which are cached and fetched over restricted outbound HTTP, or with a pasted key set for Kubernetes. It then picks the matching policy without leaking cross-org information, caps the role at the service account's own role, and returns a short-lived **`glwi_` token**: an ES256 JWS signed with the instance's `signingkeys`. A new authn client accepts these tokens as service-account identities bound to one org. Revocation and the role ceiling come from a 30-second in-memory snapshot, so no DB read is needed per request. Policies and a capped per-service-account exchange history are stored in two new SQL tables. RBAC adds `serviceaccounts.trustpolicies:read|write` to the existing service-account permission sets. The UI adds **Trust policies** and **Exchanges** to the service account page. Everything is gated by the `workloadIdentity` toggle and `[workload_identity] enabled`. Design decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend. TypeScript 6 / React 19.2 for the frontend (`package.json`).

**Primary Dependencies**: The existing modules `github.com/go-jose/go-jose/v4` (JWS/JWKS), `github.com/jmespath-community/go-jmespath` via `pkg/util.SearchJSONForStringAttr` (role mapping), `golang.org/x/time/rate` (rate limits), `golang.org/x/sync/singleflight`, and `prometheus/client_golang`. Grafana services: `signingkeys`, `serviceaccounts`, `authn`, `accesscontrol`/`resourcepermissions`, `infra/httpclient`, `infra/localcache`, `infra/kvstore`, `featuremgmt`, and Wire DI. Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query (`createApi` + `createBaseQuery`), and `@grafana/i18n`. **No new third-party modules.**

**Storage**: SQL through `sqlstore`/migrator (SQLite, MySQL, PostgreSQL). New tables `workload_identity_trust_policy` and `workload_identity_exchange`. The org switch is in `kvstore`. The issuer key cache, the revocation snapshot and the rate limiters are in memory per replica ([data-model.md](./data-model.md)).

**Testing**: `go test` with `testing/synctest` for time-based behaviour, `TestIntegration*` for SQL stores and migrations, API tests in `pkg/tests/api/workloadidentity/` against an `httptest` TLS OIDC issuer, Jest + React Testing Library, and Playwright.

**Target Platform**: Grafana server (Linux/macOS/Windows; OSS, Enterprise, Cloud). Supported browsers for the UI.

**Project Type**: Web application (Go backend + React frontend in one monorepo).

**Performance Goals**: Exchange p95 < 150 ms with a warm key cache (< 1 s on a cold fetch). Workload-token authentication adds no DB queries per request in the steady state, and 2,000 req/s with `glwi_` tokens costs no more than with `glsa_` tokens (SC-005).

**Constraints**: Revocation of issued tokens within 60 s (TTL 30 s + jitter). New exchanges are refused immediately. Forced JWKS refresh at most once per 30 s per issuer. Outbound fetches are `https` only, 1 MiB, 5 s per request, ≤ 3 redirects, and link-local and metadata addresses are blocked. No raw OIDC token is ever stored or logged. Error responses never reveal another org's configuration. Metric labels are fixed enums only.

**Scale/Scope**: ≤ 20 policies per service account, ≤ `history_size` (500) records per service account, and up to 600 exchanges/min per subject. Roughly 5 backend packages, 1 authn client, 2 migrations, about 12 REST routes, and 1 frontend feature folder with about 8 components.

All Technical Context items are resolved. No unresolved clarification markers remain (see [research.md](./research.md), R1–R18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. As the spec states, the binding principles are therefore those in `AGENTS.md`, which are listed as gates below.

| # | Gate (source: AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns in the surrounding code | ✅ | ✅ | Legacy SA REST routes and middleware (R1, management-api), the authn client pattern (R10), `signingkeys` like `idimpl` (R9), the migrator (R13), the managed-permission action-set migration modelled on `service_account_action_set_migration.go` (R14) |
| G2 | Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill | ✅ | ✅ | R18; quickstart §4 |
| G3 | Keep changes focused, no over-engineering | ✅ | ✅ | No new third-party modules; kvstore instead of a third table; per-replica caches instead of a distributed invalidation bus (R11) |
| G4 | Separate PRs for frontend and backend | ✅ | ✅ | R17: the backend PR(s) come first, then the frontend PR against the contract |
| G5 | Security: prevent XSS, SQL injection, command injection (plus this feature's SSRF and disclosure risks) | ✅ | ✅ | Parameterised xorm queries; no remote bodies are shown in the UI (R5); the outbound dialer blocks metadata addresses; error redaction (exchange-api); domain separation for tokens (R9) |
| G6 | Comments only explain *why*; no links in comments | ✅ | ✅ | Applies during implementation; noted for `/speckit-tasks` |
| G7 | Human approval before `git push` | ✅ | ✅ | This step does not push |
| G8 | Metrics reviewed against `contribute/backend/instrumentation.md` (registration, cardinality) | ✅ | ✅ | R16: registered once through the injected registerer, enum-only labels, `grafana_` namespace |
| G9 | Wire DI changes → `make gen-go`; toggles → `make gen-feature-toggles`; i18n → `make i18n-extract` | ✅ | ✅ | Listed in the project structure and quickstart |
| G10 | DB migrations in `pkg/services/sqlstore/migrations/`, tested on the DB matrix | ✅ | ✅ | R13, `TestIntegration*` store tests |
| G11 | Test classification: `TestIntegration*` only for tests that need SQL | ✅ | ✅ | R18 |
| G12 | Unified storage compatibility rules | N/A | N/A | The feature does not touch `pkg/storage/unified/` (R1) |

**Result**: PASS. There are no violations, so Complexity Tracking is empty.

**Spec deviations carried into the design** (already recorded in the spec's Assumptions; they need product/security sign-off, but they do not block the gates): the role-mapping ceiling, owner pinning, redacted caller errors, refusal of ambiguous matches, no raw-token storage, 60-second revocation, and no remote bodies in Check issuer. Additional decisions made in this plan: a `exchange_rate_limit_per_ip` setting (R12), extra `allow_insecure_http_issuers` and `blocked_cidrs` settings (R5), loopback and RFC 1918 issuers allowed (R5), and the frontend settings field named `serviceAccountWorkloadIdentityEnabled` to avoid the Azure field (R15).

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── exchange-api.md
│   ├── management-api.md
│   ├── workload-token.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/                 # NEW domain package
├── workloadidentity.go                        # Service, PolicyStore, ExchangeStore, RevocationChecker, AuditSink interfaces
├── models.go                                  # TrustPolicy, Condition, ExchangeRecord, IssuerKind, Outcome, DTOs
├── errors.go                                  # errutil errors (messageIds workloadidentity.*)
├── attribution.go                             # request-context Attribution (FR-037)
├── policy/                                    # pure logic, no I/O
│   ├── validate.go  validate_test.go          # FR-002/004/007/008/009, issuer normalization, JWKS parsing
│   ├── glob.go      glob_test.go              # R6
│   ├── evaluate.go  evaluate_test.go          # audience, conditions, check results
│   ├── select.go    select_test.go            # FR-015/016/018 selection and tie-breaks
│   ├── role.go      role_test.go              # JMESPath mapping + ceiling (FR-006/012)
│   └── describe.go  describe_test.go          # redacted error_description (FR-019)
├── issuer/
│   ├── fetcher.go   fetcher_test.go           # restricted HTTP client, dialer Control, error classes (FR-011a)
│   ├── cache.go     cache_test.go             # TTL, forced-refresh limit, singleflight (FR-010/011)
│   └── verify.go    verify_test.go            # alg allow-list, exp/nbf leeway (FR-014)
├── wtoken/
│   ├── token.go     token_test.go             # glwi_ sign/verify via signingkeys, domain separation (FR-021/022)
├── database/
│   ├── store.go     store_test.go             # policies + exchanges, pruning, 20-limit (TestIntegration*)
├── workloadidentityimpl/
│   ├── service.go   service_test.go           # Wire provider; policy CRUD, checks, org setting
│   ├── exchange.go  exchange_test.go          # orchestrates the normative exchange order
│   ├── revocation.go revocation_test.go       # 30 s snapshot (FR-025)
│   ├── ratelimit.go ratelimit_test.go         # FR-020
│   ├── metrics.go                             # FR-035
│   └── audit_noop.go                          # OSS AuditSink
└── api/
    ├── api.go       api_test.go               # management routes + RBAC wiring
    └── exchange.go  exchange_test.go          # POST /api/workload-identity/token

pkg/services/authn/clients/workload_identity.go (+_test.go)   # NEW authn client, priority 25
pkg/services/authn/clients/api_key.go                          # Test(): skip glwi_ prefix
pkg/services/authn/authnimpl/registration.go                   # register client when enabled
pkg/services/authn/authn.go                                    # ClientWorkloadIdentity constant
pkg/middleware/loggermw/logger.go                              # wi_* log fields
pkg/services/serviceaccounts/models.go                         # new action constants
pkg/services/serviceaccounts/manager/roles.go                  # fixed role grants
pkg/services/serviceaccounts/database/store.go                 # cascade delete
pkg/services/accesscontrol/ossaccesscontrol/service_account.go # Edit/Admin action sets
pkg/services/org/orgimpl/store.go                              # org delete cascade
pkg/services/sqlstore/migrations/workloadidentity/migrations.go  # NEW tables
pkg/services/sqlstore/migrations/accesscontrol/workload_identity_permissions.go  # managed-role backfill
pkg/services/sqlstore/migrations/migrations.go                 # register both
pkg/services/featuremgmt/registry.go (+ generated files)       # workloadIdentity toggle
pkg/setting/setting_workload_identity.go (+_test.go)           # [workload_identity]
conf/defaults.ini, conf/sample.ini                             # new section
pkg/api/dtos/frontend_settings.go, pkg/api/frontendsettings/frontendsettings.go # serviceAccountWorkloadIdentityEnabled
pkg/server/wire.go (+ wire_gen via make gen-go)                # providers + route registration
pkg/tests/api/workloadidentity/                                # NEW end-to-end API tests + testissuer helper

public/app/features/serviceaccounts/workloadIdentity/          # NEW (separate frontend PR)
├── api.ts                                                     # RTK Query endpoints
├── types.ts  presets.ts                                       # preset issuers/suggested conditions
├── TrustPoliciesSection.tsx  TrustPolicyEditor.tsx  ConditionsEditor.tsx
├── UnrestrictedPolicyConfirm.tsx  CheckIssuerDrawer.tsx  CheckPolicyDrawer.tsx
├── ExchangesSection.tsx  ExchangeDetailsDrawer.tsx  OrgWorkloadIdentityToggle.tsx
└── *.test.tsx
public/app/features/serviceaccounts/ServiceAccountPage.tsx     # mount sections behind flags
public/app/features/serviceaccounts/ServiceAccountsListPage.tsx # org toggle (org admins)
public/app/types/accessControl.ts                              # new actions
packages/grafana-runtime/src/config.ts, packages/grafana-data/src/types/config.ts  # new setting
packages/grafana-e2e-selectors/src/selectors/pages.ts          # selectors
public/locales/en-US/grafana.json                              # via make i18n-extract
e2e-playwright/various-suite/service-account-workload-identity.spec.ts

docs/sources/administration/service-accounts/workload-identity.md        # user docs (follow docs/AGENTS.md)
docs/sources/developer-resources/api-reference/http-api/api-legacy/serviceaccount.md  # API docs
```

**Structure Decision**: This is a web application inside the existing Grafana monorepo. The backend follows the `pkg/services/<domain>/` + `<domain>impl/` + `database/` + `api/` layout used by service accounts and other domains, with logic-only subpackages (`policy`, `issuer`, `wtoken`) so they can be unit tested without the DB. The authn integration is a standard authn client. The frontend lives under the existing `public/app/features/serviceaccounts/` feature. Delivery order: (1) backend core, storage, migrations and RBAC; (2) exchange, authn client and revocation; (3) management API, checks and history; (4) the frontend PR; (5) docs. Each backend PR keeps the toggle off by default.

## Complexity Tracking

No Constitution Check violations. This section is intentionally empty.
