# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A service account can hold up to 20 trust policies. A workload presents the OIDC token its platform issued to an unauthenticated RFC 8693 endpoint; Grafana verifies it with the policy issuer's keys, evaluates the policy, and returns a short-lived token (`glwi_` + ES256-signed JWT from the instance signing keys) that authenticates as the service account with a role no higher than the service account's own.

Technical approach, from [research.md](./research.md):

- A new Go package under `pkg/services/serviceaccounts/workloadidentity/` holds policies, issuer keys, evaluation, exchange, token signing and validation, history and the HTTP API. Two SQL tables are added; the organization switch uses the key-value store; issued tokens are not stored.
- A new authn client accepts `glwi_` tokens and returns a service-account identity, so every route that accepts service-account tokens accepts them. Revocation within one minute comes from the user lookup that already runs per request plus a 30-second in-memory view of policy and organization state.
- The token's role is applied in two places: on the identity before permissions are loaded, and in the AuthZ access client, because the AuthZ service reads the role from the database and would otherwise ignore it.
- Issuer fetches use a dedicated HTTP client that checks the address at connection time against a default-deny list for loopback, private and link-local destinations, with an operator allowlist.
- The UI is added to the existing service-account pages and ships as a separate pull request after the backend.

**Points that need a decision from people before general availability** (details in research.md, "Open items"):

1. On deployments using a remote AuthZ service or Zanzana as the engine, a token whose mapped role is *lower* than the service account's role is denied on routes that engine authorizes, because the AuthZ request cannot carry a role bound today (R6). Tokens carrying the service account's own role are unaffected.
2. Editing a policy's issuer, audience, conditions, role mapping or key set invalidates tokens already issued through it within one minute (R7). The spec requires this only for disable and delete.
3. Failure entries in the exchange history are written within a per-service-account budget (R13).
4. The spec's ten deviations from the PRD have not been reviewed by the PRD author; the plan implements the spec as written.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, per `go.mod`); TypeScript with React (frontend, Node version per `.nvmrc`)

**Primary Dependencies**: Already in `go.mod`, no new modules: `go-jose/go-jose/v4` (JWS, JWT, JWKS), `gobwas/glob`, `jmespath-community/go-jmespath` via `pkg/util`, `golang.org/x/time/rate`, `prometheus/client_golang`, Wire. Grafana services reused: `signingkeys`, `authn`, `accesscontrol`, `authz`, `serviceaccounts`, `kvstore`, `featuremgmt`, `setting`, `sqlstore` migrations. Frontend: `@grafana/ui`, `@grafana/i18n`, Redux Toolkit / RTK Query.

**Storage**: Grafana SQL database (SQLite, PostgreSQL, MySQL) through `sqlstore`: new tables `sa_trust_policy`, `sa_token_exchange`; `kvstore` for the per-organization switch. In-memory per process: issuer key cache, policy/organization state cache, rate-limit buckets. See [data-model.md](./data-model.md).

**Testing**: `go test` with `testing/synctest` for time-dependent behaviour; `TestIntegration*` for the SQL store and migrations across the database matrix; Jest with React Testing Library for the frontend (per the `frontend-testing-strategy` skill).

**Target Platform**: Grafana server (Linux, macOS, Windows builds), single node or several nodes behind a load balancer; web UI in supported browsers.

**Project Type**: Web application — Go backend and React frontend in one monorepo, delivered as separate backend and frontend pull requests.

**Performance Goals**: Using a workload token costs no more database work per request than a service-account token (FR-025, SC-005: 2,000 requests per second). Exchange rate limit default 600 per minute per issuer and subject. Issuer fetch bounded at 5 seconds.

**Constraints**: Issued tokens refused within one minute of revocation (FR-024). Outbound fetches only to permitted destinations, HTTPS only, size- and time-limited (FR-020). No reusable credential in the history or logs (FR-028). Metric labels from fixed lists only (FR-030). Unified storage and search are not touched, so no cross-service compatibility constraints apply. Feature off by default behind both a setting and the `workloadIdentity` toggle (FR-034).

**Scale/Scope**: Up to 20 policies per service account; 500 successes and 500 failures of history per service account; presented tokens up to 16 KiB; 35 functional requirements across backend, authn, authorization, configuration, UI and docs.

No item is left as NEEDS CLARIFICATION; each was resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: it names no principles and no gates. Nothing was invented for it (research.md R19). The gates below are the repository's own rules from `AGENTS.md`, which the user input requires the plan to follow.

| Gate (source: `AGENTS.md`) | Before research | After design |
|----------------------------|-----------------|--------------|
| Follow existing patterns in the surrounding code | Pass | Pass — package layout, authn client, fixed roles, migrations, settings file, metrics and frontend feature folder all mirror existing neighbours (R1, R4, R14, R15). |
| Write tests for new functionality; `testing/synctest` instead of sleeps in Go; frontend testing skill | Pass | Pass — R18; quickstart lists the commands. |
| Keep changes focused, avoid over-engineering | Pass | Pass with justification — see Complexity Tracking for the two places where the design is larger than the simplest option. |
| Separate pull requests for frontend and backend | Pass | Pass — backend first, then frontend (Project Structure). |
| Security: prevent XSS, SQL injection, command injection | Pass | Pass — parameterised queries through `sqlstore`; token-derived text is length-limited and stripped before it reaches logs, errors or the UI; React escapes rendered claim values; outbound fetches restricted (R9). |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass — full names, `promauto.With(reg)`, fixed label values (R16). |
| Comments only for non-obvious "why"; no links in comments | Pass | Pass — applies at implementation. |
| Backend test classification (`TestIntegration*` only for database-matrix tests) | Pass | Pass — R18. |
| Regenerate generated code (`make gen-go`, `make gen-feature-toggles`, `make swagger-gen`, `make i18n-extract`) | Pass | Pass — listed under Generated artefacts. |
| No `git push` without human approval | Pass | Pass — nothing is pushed by this step. |

No gate is violated. Result: **PASS**.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── token-exchange.md
│   ├── workload-token.md
│   ├── management-api.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/serviceaccounts/
├── models.go                         # + trust-policy actions
├── manager/roles.go                  # + actions in fixed reader/writer roles
├── database/store.go                 # + policy and history rows in ServiceAccountDeletions
└── workloadidentity/                 # NEW
    ├── workloadidentity.go           # interfaces, models, errors
    ├── metrics.go
    ├── audit.go                      # recorder interface, OSS no-op
    ├── service.go                    # wiring, background pruning
    ├── store/                        # trust policies, exchange history, org setting
    ├── policy/                       # validation, conditions, shared-issuer rule, role mapping
    ├── issuer/                       # discovery, key cache, restricted HTTP client
    ├── exchange/                     # RFC 8693 handler logic, selection, disclosure, rate limits
    ├── token/                        # signing and validation of glwi_ tokens, state cache
    └── api/                          # management routes, check issuer, check policy, exchanges

pkg/services/authn/
├── identity.go                       # + workload-token field on Identity
├── clients/workload_identity.go      # NEW authn client
├── clients/api_key.go                # Test() skips the glwi_ prefix
└── authnimpl/registration.go         # register client and role hook (priority between 100 and 110)

pkg/services/authz/
├── rbac.go                           # wrap access and user-permissions clients with the role bound
└── rbac/                             # in-process service honours the bound; cache keys include it

pkg/services/accesscontrol/ossaccesscontrol/service_account.go   # + actions in Edit/Admin levels
pkg/services/contexthandler/contexthandler.go                    # + request-log fields
pkg/services/user/identity.go                                    # carry the workload-token field
pkg/services/featuremgmt/registry.go                             # + workloadIdentity toggle
pkg/services/sqlstore/migrations/workloadidentity/               # NEW migrations
pkg/services/sqlstore/migrations/migrations.go                   # register them
pkg/setting/setting_workload_identity.go                         # NEW settings section
pkg/server/wire_core.go                                          # providers
pkg/server/wireext/oss.go                                        # OSS no-op audit recorder
conf/defaults.ini, conf/sample.ini                               # [service_accounts.workload_identity]

public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx            # tabs incl. Exchanges; Trust policies section below Tokens
├── ServiceAccountsListPage.tsx       # organization switch
├── api/workloadIdentityApi.ts        # NEW RTK Query endpoints
└── components/workloadidentity/      # NEW: TrustPoliciesSection, TrustPolicyEditor, presets,
                                      #      ConditionsPreview, CheckIssuer, CheckPolicy, ExchangesTab
public/app/types/accessControl.ts     # + actions
public/locales/en-US/grafana.json     # via make i18n-extract

docs/sources/administration/service-accounts/   # new page: workload identity
docs/sources/setup-grafana/configure-grafana/   # settings reference
```

Tests sit beside the code (`*_test.go`, `*.test.tsx`), as elsewhere in the repository.

**Generated artefacts** (regenerated, not hand-edited): Wire (`make gen-go`), feature toggles (`make gen-feature-toggles`), OpenAPI (`make swagger-gen`), locale strings (`make i18n-extract`), the migration ID golden file.

**Structure Decision**: Web application inside the existing monorepo. Backend code goes into a new sub-package of `pkg/services/serviceaccounts/`, with small edits to `authn`, `authz`, `accesscontrol`, `featuremgmt`, `setting`, migrations and Wire. Frontend code goes into the existing `public/app/features/serviceaccounts/` feature. No new Go module, no new App SDK app.

**Delivery order**:

1. *Backend pull request(s)* — toggle, settings, migrations, permissions; policy store and management API (US2); issuer keys and restricted client (US5); exchange endpoint, token signing, authn client and role enforcement (US1, US4); history, Check issuer, Check policy (US3, US6); revocation and organization switch (US7); metrics, logs, docs for configuration and API.
2. *Frontend pull request* — trust-policy section and editor (US2, US5), *Exchanges* tab and Check policy (US3, US6), organization switch (US7), user documentation.

The role enforcement on the AuthZ path (research.md R6) must be in the same pull request as the authn client, never later: without it a role-mapped token has the service account's full role on `/apis` routes.

## Requirement coverage

| Requirements | Where | Design reference |
|--------------|-------|------------------|
| FR-001 to FR-010 | `policy/`, `store/`, `api/`, editor | data-model.md; R10, R11 |
| FR-011 to FR-017 | `exchange/` | contracts/token-exchange.md; R8, R12 |
| FR-018 to FR-021 | `issuer/`, `api/` | R9; contracts/management-api.md |
| FR-022 | `api/`, `policy/` | contracts/management-api.md |
| FR-023 to FR-025 | `token/`, `authn/clients`, `authz/` | contracts/workload-token.md; R4 to R7 |
| FR-026 to FR-029 | `store/`, `exchange/`, pruning in `service.go` | data-model.md; R13 |
| FR-030 | `metrics.go`, `contexthandler`, `audit.go` | contracts/configuration.md; R16 |
| FR-031 to FR-033 | `models.go`, `roles.go`, `ossaccesscontrol`, `api/` | R14 |
| FR-034 | `setting`, `featuremgmt`, `conf/` | contracts/configuration.md; R15 |
| FR-035 | frontend | R17 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two parts of the design are larger than the simplest option and are recorded here so reviewers can see why.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Role bound carried into the AuthZ access client and the in-process RBAC service, with denial where the engine cannot honour it | The AuthZ service takes the basic role from the database and caches by user; a token mapped to Viewer would otherwise write through `/apis` routes | Setting the role on the identity alone covers only legacy permission evaluation |
| Dedicated HTTP client with a connection-time destination check, instead of the shared client or a check before the request | Redirects, `jwks_uri` and names that resolve differently at connection time must all be covered (FR-020, SC-007) | The shared client follows redirects anywhere; a check before the request does not see where the connection really goes |
