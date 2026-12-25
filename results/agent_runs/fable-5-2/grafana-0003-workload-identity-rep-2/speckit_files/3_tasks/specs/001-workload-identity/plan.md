# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a service account accept the short-lived identity token a workload's platform already issues. A **trust policy** on the service account names an issuer, an audience, optional claim conditions and an optional role mapping. A workload posts its platform token to an unauthenticated RFC 8693 exchange endpoint and receives a short-lived, instance-signed **workload token** (`glwi_` + ES256 JWS) that is accepted wherever service-account tokens are.

Technical approach, from [research.md](./research.md):

- New backend domain package `pkg/services/workloadidentity/` holding the policy store, issuer key provider, exchange service, token signer/verifier and HTTP handlers.
- New authn client that verifies workload tokens with in-process copies of the instance's public keys and then reuses the existing service-account identity pipeline, so a request costs one data-store lookup fewer than a service-account token.
- Two SQL tables (trust policies, exchange history), an org switch in `kv_store`, two new RBAC actions wired into the existing service-account permission levels and fixed roles.
- UI as new tabs on the service account page, delivered in a separate frontend PR.
- Everything behind the `workloadIdentity` toggle and `[auth.workload_identity] enabled`.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript with React (frontend), Node 26.13.0 (`.nvmrc`)

**Primary Dependencies**: Backend: existing `authn`, `signingkeys`, `serviceaccounts`, `accesscontrol`, `sqlstore`, `kvstore`, `httpclient` and `featuremgmt` services, Wire DI; libraries already in `go.mod`: `go-jose/v4`, `jmespath-community/go-jmespath` (via `util.SearchJSONForStringAttr`), `gobwas/glob`, `golang.org/x/time/rate`. No new Go modules. Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, RTK Query with `createBaseQuery`, `react-hook-form`

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL) through `sqlstore` and xorm migrations: new tables `workload_identity_trust_policy` and `workload_identity_exchange`; existing `kv_store` for the per-org switch; existing `signing_key` table through the signing key service; in-process caches for issuer keys, instance public keys and rate limiters

**Testing**: `go test` with `testify`; `testing/synctest` for time-dependent logic; `httptest` TLS servers as fake issuers; `TestIntegration*` store and migration tests on the SQL matrix; Jest and React Testing Library for the UI

**Target Platform**: Grafana server on Linux, macOS and Windows; OSS build with the same code running in enterprise and cloud builds; single-instance and HA deployments

**Project Type**: Web application in a monorepo (Go backend under `pkg/`, React frontend under `public/app/`)

**Performance Goals**: Requests authenticated with a workload token make no more data-store lookups than service-account tokens at 2,000 requests per second (SC-005); steady-state token verification is in-memory; an exchange with warm issuer keys does a bounded number of indexed queries and no outbound call

**Constraints**: The exchange endpoint is unauthenticated, so nothing about policies, service accounts or orgs may be returned before signature and validity are verified; tokens never appear in logs or history; HTTPS-only issuers; 60 s clock leeway; issuer key refresh at most once per 30 s per issuer; workload tokens usable only in their own org; lifetime never above the instance ceiling (default 12 h); backend and frontend in separate PRs; code comments only where they explain why

**Scale/Scope**: Up to 20 policies per service account; instance-wide policy lookup by issuer on each exchange; 600 exchanges per minute per issuer and subject by default; 500 history entries per service account by default; about 10 management and exchange routes, 2 tables, 1 authn client, 1 post-auth hook, 3 UI tabs with 4 dialogs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so the project has no ratified principles and there are no constitution gates to fail. Filling it in belongs to `/speckit-constitution`, which is not part of this step. In its place the repository's own rules in `AGENTS.md` were used as gates.

| Gate (from `AGENTS.md`) | Before research | After design |
|-------------------------|-----------------|--------------|
| Follow existing patterns in the surrounding code | PASS | PASS: service layout mirrors `signingkeys`/`serviceaccounts`; routes use `accesscontrol.Middleware`; authn client and hook follow the API key client; migrations, settings and toggle follow existing files |
| Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill | PASS | PASS: see research R19 and the test files in the structure below |
| Keep changes focused, no over-engineering | PASS | PASS: no new modules, no new infrastructure; caches and limiters are in-process |
| Separate PRs for frontend and backend | PASS | PASS: backend first behind the toggle, UI second |
| Security: prevent XSS, SQL injection, command injection | PASS | PASS: parameterised xorm queries; issuer responses rendered as text, size-limited; outbound fetch rules in research R9; unauthenticated surface ordering in research R8 |
| Metrics follow `contribute/backend/instrumentation.md` | PASS | PASS with a follow-up: names and registration are checked against that document when implemented (research R17) |
| Wire, feature toggle, swagger and i18n generation | PASS | PASS: `make gen-go`, `make gen-feature-toggles`, `make swagger-gen`, `make i18n-extract` are part of the work |
| Database migrations tested on the SQL matrix | PASS | PASS |
| No `git push` without human approval | PASS | PASS: this step does not commit or push |

No violations; Complexity Tracking is empty.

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
│   ├── trust-policy-api.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/                  # new
├── workloadidentity.go          # Service and Store interfaces, actions, errors
├── models.go                    # TrustPolicy, Condition, ExchangeRecord, commands, DTOs
├── wiimpl/
│   ├── service.go               # policy CRUD and validation, org switch, Wire provider
│   ├── exchange.go              # exchange flow (research R8)
│   ├── conditions.go            # equals / glob / in, shared-issuer rule
│   ├── rolemapping.go           # JMESPath role mapping and ceiling
│   ├── token.go                 # workload token signing and verification
│   ├── ratelimit.go             # per issuer+subject and per-IP limiters
│   ├── check.go                 # Check issuer, Check policy
│   ├── cleanup.go               # history trimming
│   ├── metrics.go
│   └── *_test.go
├── issuer/
│   ├── provider.go              # key cache, refresh window, built-in key locations
│   ├── discovery.go             # discovery and JWKS fetch rules, outbound client
│   └── *_test.go
├── database/
│   ├── store.go                 # trust policy and exchange queries
│   └── store_test.go            # TestIntegration*
├── wiapi/
│   ├── api.go                   # management routes and swagger annotations
│   ├── exchange.go              # POST /api/workload-identity/token
│   └── *_test.go
└── witest/
    ├── fake.go                  # fake Service for other packages
    └── issuer.go                # httptest TLS issuer with token minting

pkg/services/authn/clients/
├── workload_identity.go         # new authn client and role hook
├── workload_identity_test.go
├── api_key.go                   # Test() skips the glwi_ prefix
└── constants.go

pkg/services/authn/
├── authn.go                     # ClientWorkloadIdentity name
└── authnimpl/registration.go    # register client and post-auth hook (priority 105)

pkg/services/login/                              # WorkloadIdentityAuthModule constant
pkg/services/contexthandler/contexthandler.go    # request log attribution fields
pkg/services/serviceaccounts/
├── models.go                    # new action constants
├── manager/roles.go             # fixed roles gain the new actions
└── database/store.go            # ServiceAccountDeletions covers the new tables
pkg/services/accesscontrol/ossaccesscontrol/service_account.go   # Edit / Admin action lists
pkg/services/sqlstore/migrations/
├── migrations.go                # register new migrations
├── workloadidentity/migrations.go               # two tables
└── accesscontrol/               # managed-role migration for the new actions
pkg/services/featuremgmt/registry.go             # workloadIdentity toggle (+ generated files)
pkg/services/cleanup/cleanup.go                  # call history trimming
pkg/setting/setting_workload_identity.go         # [auth.workload_identity] (+ test)
pkg/api/frontendsettings/frontendsettings.go, pkg/api/dtos/frontend_settings.go   # workloadIdentity frontend settings
pkg/server/wire.go, wire_gen.go                  # DI (make gen-go)
conf/defaults.ini, conf/sample.ini
public/api-merged.json, public/openapi3.json     # make swagger-gen

public/app/features/serviceaccounts/             # frontend PR
├── ServiceAccountPage.tsx       # tabs: Tokens, Trust policies, Exchanges
├── ServiceAccountsListPage.tsx  # org on/off switch for org admins
└── workloadidentity/
    ├── api.ts                   # RTK Query slice
    ├── types.ts
    ├── presets.ts               # issuer presets and suggested conditions
    ├── TrustPoliciesTab.tsx
    ├── TrustPolicyForm.tsx      # preset picker, conditions editor, preview
    ├── CheckIssuerModal.tsx
    ├── CheckPolicyModal.tsx
    ├── ExchangesTab.tsx
    └── *.test.tsx
public/app/store/configureStore.ts, public/app/core/reducers/root.ts   # register the API slice
public/locales/en-US/grafana.json                # make i18n-extract
docs/sources/                                    # user docs, per docs/AGENTS.md
```

**Structure Decision**: Web application inside the existing monorepo. Backend code goes in a new domain package `pkg/services/workloadidentity/` plus small edits to the authn, service account, access control, settings, migration and DI packages listed above. Frontend code goes under the existing `public/app/features/serviceaccounts/` feature. No new Go module, workspace or app.

## Design Summary

Details are in the Phase 0 and Phase 1 documents; this section ties them to the spec.

| Area | Design | Requirements |
|------|--------|--------------|
| Trust policies | SQL table, validated on save, 20 per account enforced in a transaction; shared-issuer condition rule by issuer host | FR-001 to FR-011 |
| Exchange | Unauthenticated form endpoint; fixed order: request shape → unverified parse → candidate lookup by issuer → per-policy key source verification → validity → rate limit → evaluation → role and lifetime → sign → record | FR-012 to FR-026 |
| Issuer keys | In-process cache per issuer, built-in locations for GitHub and GitLab.com, discovery with issuer equality elsewhere, pasted keys bound to their policy | FR-013, FR-019, FR-020, FR-027 to FR-030 |
| Token use | `glwi_` ES256 JWS with dedicated key prefix, `typ` and audience; authn client before the API key client; org check; existing account load and permission sync; role hook | FR-031 to FR-035 |
| Lifecycle and history | Candidate lookup excludes disabled policies, disabled accounts and switched-off orgs; history table without tokens; clean-up job; checks that issue nothing | FR-036 to FR-041 |
| Permissions and controls | Two new actions in the existing levels and fixed roles plus a managed-role migration; ownership checks on every route; org switch; settings and toggle | FR-042 to FR-046 |
| Observability | Four metrics with bounded labels; one log line per exchange; request log attribution; audit through the existing request audit on editions that have it | FR-047 to FR-049 |

### Delivery order

1. **Backend foundation**: toggle, settings, migrations, models, store, permissions.
2. **Policy management API** (User Story 2), including validation and the org switch.
3. **Issuer keys, exchange and workload token authentication** (User Stories 1, 3, 4, 5), with rate limiting, metrics and logs.
4. **History, Check issuer, Check policy, clean-up** (User Stories 4, 6).
5. **Frontend PR**: tabs, policy form with presets, checks, history, org switch (User Stories 2, 4, 6, 7).
6. **Docs**: configuration, HTTP API and a setup guide per platform.

Steps 1 to 4 are one or more backend PRs that are inert while the toggle is off.

### Security notes for implementers and reviewers

- The exchange endpoint is the only unauthenticated surface. Keep the order of checks in research R8; do not add policy-dependent output before verification completes.
- Accept only asymmetric algorithms for platform tokens and only ES256 for workload tokens; never derive the algorithm from the key or the token alone.
- A policy is evaluated, described and recorded only if the token verified with that policy's own key source.
- Cross-token confusion tests are required in both directions (workload token against other verifiers; other instance-signed tokens against the workload client).
- Outbound fetches: HTTPS only, no redirects, size and time limits, link-local addresses refused, bodies returned to the UI as size-limited text.
- Pasted key sets: reject private or symmetric key material at save time.
- Org and ownership are part of every policy query (`org_id`, `service_account_id`, `uid`).

### Open items carried to later steps

The nine planning decisions listed under "Decisions for feature owners to confirm" in [research.md](./research.md), in particular: existing tokens stop when their service account is disabled or deleted and are capped by its current role (stricter than the spec's "keep working until they expire"); history retention pools and the 10-policy cap on failure detail; and the enterprise-side requirement that audit logging must not capture the exchange request body.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
