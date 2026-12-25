# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service accounts gain **trust policies** that say which platform-issued identity tokens (GitHub Actions, GitLab, Kubernetes, generic OIDC) may act as them. A workload posts its platform token to `POST /api/workload-identity/token` and receives a short-lived `glwi_` workload token that every service-account-token route accepts.

Technical approach, from [research.md](./research.md):

- A new backend package tree under `pkg/services/serviceaccounts/workloadidentity/` holds policy validation and evaluation, guarded issuer key retrieval, the exchange, token signing and verification, history, and the management API. Four new SQL tables store policies, history, revocations and the per-org switch.
- Workload tokens are ES256 JWS tokens signed with a dedicated key from the existing signing-key service, kept apart from every other instance-signed token by key purpose, `typ`, audience and prefix.
- A new authn client accepts them with no database read, checking an in-memory **trust snapshot** refreshed every 15 seconds, which is how disable, delete and revocation reach issued tokens within the 60-second bound. The request then flows through the same hooks as a service-account token, plus one new hook that caps the role.
- Issuer metadata and keys are fetched by a dedicated HTTP client that checks the address actually connected to, follows no redirects, and never returns response content.
- The UI extends the existing service account pages and ships as a separate frontend PR.

**The highest-risk item** is the role ceiling for down-scoped tokens (research R4): the `/apis` authorizer resolves a service account's role from the database on its own, so the ceiling must be threaded into it, and requests are denied where it cannot be applied. User Story 4 does not ship without the cross-authorizer test matrix passing.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, per `go.mod`); TypeScript + React (frontend, Node version per `.nvmrc`)

**Primary Dependencies**: all already in `go.mod` — `github.com/go-jose/go-jose/v4` (JWS/JWKS), `github.com/jmespath-community/go-jmespath` via `pkg/util.SearchJSONForStringAttr` (role mapping), `golang.org/x/time/rate` (rate limits), `golang.org/x/sync/singleflight`, Prometheus client, Wire DI, xorm via `pkg/infra/db`. Existing Grafana services: `signingkeys`, `serviceaccounts`, `accesscontrol` (+ `resourcepermissions`), `authn`, `serverlock`, `featuremgmt`, `setting`. Frontend: `@grafana/ui`, `@grafana/runtime`, Redux Toolkit / RTK Query, Emotion. **No new third-party dependency.**

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) — four new tables via `pkg/services/sqlstore/migrations/workloadidentity/` ([data-model.md](./data-model.md)). In-process memory for the trust snapshot, issuer key cache and rate-limit buckets. No use of the remote cache.

**Testing**: `go test` with testify; `testing/synctest` for all time-dependent logic; `httptest` TLS servers as fake issuers; `TestIntegration*` store tests across the SQL matrix; Jest + React Testing Library for the frontend (`frontend-testing-strategy` skill).

**Target Platform**: Grafana server (Linux primarily), single-instance and HA; OSS build, with an audit hook Enterprise can bind.

**Project Type**: Web application in a monorepo — Go backend (`pkg/`) and React frontend (`public/app/`), delivered as separate PRs.

**Performance Goals**: at 2,000 requests/s authenticated with workload tokens, authentication adds no database load beyond service-account tokens (SC-010) — zero database reads in the authn client; one ES256 verification per request. Exchange endpoint: p95 under 100 ms with warm issuer keys.

**Constraints**: issued tokens refused within 60 s of trust being withdrawn (design target ≤ 20 s); no outbound request to loopback, link-local or private addresses unless allow-listed; issuer requests bounded to 5 s and 1 MiB; no presented or issued token in storage, logs, or responses other than the exchange response; no metric label from token content; feature off by default.

**Scale/Scope**: ≤ 20 policies per service account; history 500 entries per service account (configurable to 10,000); 600 exchanges/min per issuer and subject; rate-limit maps capped at 50,000 keys. Scope: 12 HTTP routes, 1 authn client, 1 post-auth hook, 4 tables, 2 RBAC actions, 1 feature toggle, 7 settings, 4 metrics, and roughly 6 new frontend components.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been ratified. Nobody was available to supply them, so the gates below are taken from the repository's binding guidance in `AGENTS.md` (and the directory-scoped files it points to). If a constitution is ratified later, this section must be re-evaluated.

| # | Gate (source: `AGENTS.md`) | Initial | Post-design | How the design meets it |
|---|---|---|---|---|
| G1 | Follow existing patterns in the surrounding code | PASS | PASS | Service under `pkg/services/serviceaccounts/`; routes in the existing `/api/serviceaccounts` group with `accesscontrol.Middleware`; authn client beside its peers; signing via `signingkeys`; migrations in their own package; Wire providers |
| G2 | Tests for new functionality; `testing/synctest` instead of sleeps | PASS | PASS | Research R15; every time-based rule is tested under `synctest` |
| G3 | Keep changes focused, avoid over-engineering | PASS | PASS | No new dependency, no new service process, no shared-cache protocol; one audit interface with a no-op is the only extension point |
| G4 | Separate PRs for frontend and backend | PASS | PASS | Delivery phases A–E backend, F frontend; backend contract is complete alone |
| G5 | Security: prevent XSS, SQL injection, command injection | PASS | PASS | Parameterised queries only; token-derived values sanitised and rendered as text; no shell-outs; plus SSRF guard, disclosure levels, org and object scoping (research R4–R11) |
| G6 | Metrics follow `contribute/backend/instrumentation.md` | PASS | PASS | Names fixed by the spec; single registration through the injected registerer; closed label sets (contracts/configuration.md) |
| G7 | Comments explain why only; no links in comments | PASS | PASS | Applies at implementation; noted for tasks |
| G8 | Generated code kept current (`make gen-go`, `gen-feature-toggles`, `swagger-gen`, `i18n-extract`) | PASS | PASS | Listed per phase below |
| G9 | Backend test classification (`TestIntegration*` only for SQL-matrix tests) | PASS | PASS | Only the store tests are integration tests |
| G10 | Human approval before `git push` | PASS | PASS | Nothing in this plan pushes; applies at implementation |

No gate is violated, so Complexity Tracking is empty. No `NEEDS CLARIFICATION` remains (research.md).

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
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/serviceaccounts/workloadidentity/     # NEW
├── workloadidentity.go      # interfaces (Service, TokenVerifier, AuditRecorder), models, errors
├── policy/                  # validation, conditions + glob, shared-issuer pinning, role mapping, evaluation
├── issuer/                  # outbound guard (dialer control, allow-list), discovery + JWKS client, key cache, Check issuer
├── token/                   # workload token claims, signer, verifier
├── exchange/                # exchange flow, failure-description builder, rate limiters, claim sanitising
├── state/                   # trust snapshot and its refresher
├── store/                   # xorm store: policies, history, revocations, org setting
├── api/                     # HTTP handlers: exchange endpoint, management routes, org setting, presets
├── wiimpl/                  # ProvideService, background Run (snapshot refresh, pruning), metrics
└── witest/                  # fakes and the in-process test issuer

pkg/services/serviceaccounts/
├── models.go                # + ActionTrustPoliciesRead / ActionTrustPoliciesWrite
├── manager/roles.go         # + actions on fixed reader/writer roles
└── database/store.go        # + cascade deletes; watermark on disable

pkg/services/accesscontrol/ossaccesscontrol/service_account.go   # + actions on Edit / Admin levels
pkg/services/authn/
├── identity.go              # + WorkloadToken info, role ceiling accessor
├── clients/workload_identity.go   # NEW authn client
├── clients/api_key.go       # Test(): never claim glwi_ tokens
└── authnimpl/
    ├── registration.go      # register client + hook when enabled
    └── sync/                # NEW ApplyWorkloadTokenRoleHook (priority 105)
pkg/services/authz/rbac/     # honour role ceiling in-process; deny when it cannot be applied
pkg/services/contexthandler/contexthandler.go   # request-log attribution fields
pkg/services/login/          # + auth module constant "workload-identity"
pkg/services/featuremgmt/registry.go            # + workloadIdentity toggle (then make gen-feature-toggles)
pkg/services/sqlstore/migrations/
├── workloadidentity/migrations.go              # NEW: four tables
└── migrations.go            # register
pkg/setting/setting_workload_identity.go        # NEW: [workload_identity]
pkg/api/ (frontend settings DTO)                # + workloadIdentityEnabled
pkg/server/wire_core.go, pkg/registry/backgroundsvcs/   # providers, background service (then make gen-go)
conf/defaults.ini, conf/sample.ini              # [workload_identity]
docs/sources/                                    # configuration reference + service account docs (per docs/AGENTS.md)

public/app/features/serviceaccounts/            # frontend PR
├── ServiceAccountPage.tsx                       # tabs: Overview / Exchanges; trust-policies section under Tokens
├── ServiceAccountsListPage.tsx                  # org on/off switch
├── api/workloadIdentityApi.ts                   # NEW RTK Query slice
└── components/                                  # NEW: TrustPoliciesTable, TrustPolicyForm (preset picker, conditions editor,
                                                 #      live preview), CheckIssuerResult, CheckPolicyModal, ExchangesTab
public/app/types/accessControl.ts               # + two actions
public/locales/                                  # via make i18n-extract
```

Tests sit beside the code they cover (`*_test.go`, `*.test.tsx`), as elsewhere in the repository.

**Structure Decision**: Web application inside the existing monorepo. Backend logic is a new sub-tree of the service accounts domain (`pkg/services/serviceaccounts/workloadidentity/`) with small, targeted edits to authn, authz, access control, settings, migrations and wiring. Frontend work extends `public/app/features/serviceaccounts/`. No new Go module, app, or workspace is created, so `make update-workspace` is not needed.

**Dependency direction** (to avoid import cycles): `authn/clients` and `authn/authnimpl` depend only on the interface package `workloadidentity`; `wiimpl` depends on `serviceaccounts`, `signingkeys`, `db`; the service-account store touches the new tables by SQL only, as it already does for `api_key`.

## Design Overview

Detail lives in the Phase 0/1 artifacts; this is the map.

| Concern | Design | Reference |
|---|---|---|
| Exchange endpoint | Unauthenticated form POST; fixed processing order; three disclosure levels for failures | [contracts/token-exchange.md](./contracts/token-exchange.md), research R7–R9 |
| Workload token | `glwi_` + ES256 JWS, dedicated key purpose, `typ` and audience | [contracts/workload-token.md](./contracts/workload-token.md), research R2 |
| Accepting tokens | New authn client → trust snapshot → existing hooks → role-cap hook | research R3–R5 |
| Role ceiling everywhere | Identity role override for legacy RBAC; ceiling honoured by in-process `/apis` authorizer; deny where it cannot be applied | research R4 |
| Revocation in ≤ 60 s | Snapshot refresh 15 s, `tokens_valid_after` watermarks, revoked-ID set, refuse when stale 45 s | research R5, data-model §1, §6 |
| Issuer keys | Guarded client, no redirects, cache with 30 s refresh floor, pasted keys isolated per policy | research R6 |
| Policy rules | Exact issuer/audience; `equals`/`glob`/`in`; pinning on shared issuers; JMESPath role mapping, capped, fail closed | research R7, data-model §1 |
| Management API | Eight spec routes + org setting + presets; two RBAC actions on existing scopes | [contracts/management-api.md](./contracts/management-api.md), research R11 |
| History | Claims only, verified tokens only, narrowed and throttled failure rows, pruned under server lock | research R10, data-model §2 |
| Config, metrics, logs | `[workload_identity]`, four metrics with closed labels, `workloadidentity` logger, request-log attribution | [contracts/configuration.md](./contracts/configuration.md), research R12–R13 |

### Delivery phases (input for `/speckit-tasks`)

Each phase is independently testable and leaves the feature off by default.

| Phase | Content | User stories | Regeneration |
|---|---|---|---|
| A. Foundation | Feature toggle, settings, migrations, store, RBAC actions and role/level grants, cascade delete, package skeleton and Wire | — | `make gen-feature-toggles`, `make gen-go` |
| B. Policies | Validation, pinning, role-mapping compile, policy CRUD routes, presets, org setting route, save warnings | US2, US8 (part) | `make swagger-gen` |
| C. Exchange | Guarded issuer client and cache, token verification of presented tokens, evaluation, signer, exchange endpoint, descriptions, rate limits, history writes, metrics and logs | US1, US3, US5, US8 (part) | `make swagger-gen` |
| D. Acceptance and revocation | Authn client, API-key carve-out, trust snapshot and refresher, watermarks on disable, role-cap hook, **authorizer ceiling and its test matrix**, request-log attribution, revoke route | US1, US4, US7 | `make gen-go` |
| E. Checks and history | Check issuer, Check policy, history route, pruning job, audit recorder hook, docs | US5, US6 | `make swagger-gen` |
| F. Frontend (separate PR) | RTK Query slice, trust-policies section and form, Exchanges tab, check dialogs, org switch, permissions gating, i18n | US2, US4–US6 | `make i18n-extract` |

Phases A–C can be merged without D, but the feature must not be enabled anywhere until D is merged: before D, issued tokens are not accepted, and D is what makes acceptance safe.

### Risks

| Risk | Mitigation |
|---|---|
| A down-scoped token is evaluated with the service account's full role by an authorizer that ignores the request identity's role (confirmed for `pkg/services/authz/rbac`) | Research R4: ceiling threaded into the in-process authorizer and its cache keys; deny where it cannot be applied; cross-authorizer test matrix is a release gate for US4 |
| Per-user caches elsewhere (search permissions, Zanzana, Enterprise) hold full-role results reachable by a down-scoped token | Audit every cache keyed by `GetCacheKey()` during phase D; include the ceiling in the key or bypass for down-scoped tokens; covered by the same test matrix |
| Server-side request forgery through issuer or key locations | Connect-time address check, no redirects, no proxy, `https` only, allow-list empty by default, category-only results (research R6) |
| History flooding on shared issuers | Narrowed and throttled failure rows (research R10); residual risk flagged for security review |
| Existing Edit/Admin grants do not pick up the new actions | Verified by test in phase A; fallback code migration modelled on the existing service-account action-set migrator |
| Other code paths disable a service account without the watermark | Snapshot refresher stamps missing watermarks; the user-sync hook refuses disabled accounts independently |
| Spec deviations made without reviewers (12 decisions) | Listed in research.md "Decisions for reviewers"; to be confirmed before public preview |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
