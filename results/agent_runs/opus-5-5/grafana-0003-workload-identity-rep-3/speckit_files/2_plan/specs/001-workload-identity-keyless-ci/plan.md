# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity-keyless-ci` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-keyless-ci/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service accounts gain **trust policies**. Each policy names an OIDC issuer, an audience, claim conditions, an optional
JMESPath role mapping and a maximum lifetime. An unauthenticated RFC 8693 endpoint (`POST /api/workload-identity/token`)
handles the exchange in this order:

1. It reads the presented token's issuer without verifying it.
2. It selects candidate policies from an in-memory snapshot, so an unknown issuer causes no network I/O.
3. It verifies the token with cached, SSRF-guarded issuer keys or a pasted key set.
4. It evaluates the conditions and resolves ambiguity across service accounts (SD-7).
5. It mints a `glwi_`-prefixed ES256 JWT signed with the instance signing keys.

A new authn client accepts `glwi_` tokens wherever `glsa_` tokens are accepted. The client:

- verifies the JWT statelessly;
- binds the request to the token's org;
- checks the token against the same snapshot. The snapshot refreshes every 15 seconds or less, which gives the 60-second
  revocation bound (SD-4).

Request-time checks make no per-request DB read (G6). The effective role is `min(token role, current SA role)` (SD-3).

The plan also includes:

- error disclosure rules that hide other tenants' data (SD-2);
- shared-issuer pinning (SD-1);
- exchange history that stores claims only, never the raw token (SD-6);
- metrics with closed label sets;
- a per-org switch kept in `kv_store`;
- a frontend that adds **Trust policies** and **Exchanges** tabs to the service-account page.

All research decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend. TypeScript 6 and React 19.2 for the frontend (`package.json`, Node pinned in `.nvmrc`).

**Primary Dependencies**:

- Existing Grafana services:
  - `pkg/services/signingkeys` for the instance ES256 keys and JWKS;
  - `pkg/services/authn` for the client registry;
  - `pkg/services/serviceaccounts` for SA lookup and routes;
  - `pkg/services/accesscontrol` for RBAC evaluation;
  - `pkg/infra/kvstore`, `pkg/infra/serverlock` and `pkg/infra/log`;
  - `pkg/middleware/requestmeta`.
- Libraries that are already direct dependencies:
  - `github.com/go-jose/go-jose/v4` for JWS and JWKS;
  - `github.com/jmespath-community/go-jmespath`, which `util.SearchJSONForStringAttr` uses for role mapping;
  - `github.com/gobwas/glob` for conditions;
  - `golang.org/x/time/rate` for rate limits;
  - `golang.org/x/sync/singleflight`;
  - Prometheus client.
- Frontend: `@grafana/ui`, RTK Query and `@grafana/i18n`.
- No new third-party dependencies.

**Storage**:

- SQL (SQLite, MySQL, Postgres) through `sqlstore`:
  - new tables `workload_trust_policy` and `workload_exchange`. They need a migration, which is a human gate (R-02);
  - the per-org switch lives in the existing `kv_store` table.
- In memory, per process: the revocation and policy snapshot, the issuer key cache, the instance-JWKS cache and the rate-limit buckets.

**Testing**:

- Go `testing` with testify, and `testing/synctest` for time-based behaviour (cache floors, snapshot staleness, rate limits).
- `TestIntegration*` store tests on the SQL matrix.
- API tests through `pkg/tests/testinfra` with an in-test `httptest` OIDC issuer.
- Jest and React Testing Library for the frontend, following the `frontend-testing-strategy` skill.

**Target Platform**: The Grafana server on Linux, macOS and Windows. It runs single-instance or HA (several instances on one DB). It covers OSS and Enterprise; Enterprise supplies an audit-log sink.

**Project Type**: Web service with an SPA frontend, in the existing monorepo (Go backend under `pkg/`, React under `public/app/`).

**Performance Goals**:

- Token verification on API requests adds no storage reads. The cost is one ES256 verify plus map lookups, under about 100 µs.
- It must sustain 2,000 req/s with workload tokens and no more DB reads than with `glsa_` (SC-004).
- An exchange with warm caches has a p95 under 50 ms, excluding the history write.

**Constraints**:

- Revocation takes effect within 60 s (FR-025).
- No outbound request happens for unknown issuers (FR-014).
- An unknown `kid` forces a refresh at most once per 30 s per issuer (FR-020).
- Issuer fetches block SSRF destinations by default, allow at most 256 KiB and 10 s, and recheck every redirect (FR-021).
- Raw identity tokens are never stored or logged (FR-029).
- Metric labels are bounded (FR-033).
- Backend and frontend ship as separate PRs (AGENTS.md).

**Scale/Scope**:

- Each service account has at most 20 policies.
- History keeps the newest 500 entries per service account.
- The snapshot size is bounded by the number of enabled policies on the instance, which is expected to be in the
  thousands. The snapshot loads with one indexed query plus one `kv_store` scan.
- The work touches about 12 new backend files, edits to about 10 existing backend files, and about 10 new frontend files.

There are no unresolved NEEDS CLARIFICATION items. Every unknown was resolved in research.md (R-01 to R-18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project principles. As a substitute,
the gates below come from the repository's binding guidance (`AGENTS.md`, `contribute/backend/instrumentation.md`,
`contribute/backend/style-guide.md`) and from the spec's security decisions.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns. Business logic belongs in `pkg/services/<domain>/`, not in handlers (AGENTS.md) | PASS | PASS | `pkg/services/workloadidentity/` with `api/`, `store/` and `issuer/`; thin handlers (R-01) |
| G2 | Wire DI; run `make gen-go` after changes (AGENTS.md) | PASS | PASS | Providers added to `pkg/server/wire.go`; `ProvideRegistration` gains a `workloadidentity.TokenVerifier` parameter; there is no cycle, because workloadidentity does not import authn |
| G3 | Feature toggle in `featuremgmt`; run `make gen-feature-toggles` (AGENTS.md) | PASS | PASS | `workloadIdentity`, experimental, default off (R-14) |
| G4 | Tests for new functionality: `synctest` instead of sleeps, and `TestIntegration*` only for SQL-matrix tests (AGENTS.md) | PASS | PASS | R-18; quickstart "Automated suites" |
| G5 | Security: prevent injection, XSS and SSRF; report security issues privately (AGENTS.md) | PASS | PASS | SD-1 to SD-7 are mapped to R-05, R-08, R-09, R-11 and R-12. Store queries are parameterised. The frontend renders claims as text only |
| G6 | Metrics conventions: registration, no duplicate registration, bounded cardinality (instrumentation.md) | PASS | PASS | R-16; closed label enums in [contracts/configuration.md](./contracts/configuration.md) |
| G7 | Separate PRs for frontend and backend (AGENTS.md) | PASS | PASS | Delivery order is in R-17 |
| G8 | Comments explain *why*, with no links (AGENTS.md) | PASS | PASS | Applies at implementation time |
| G9 | Human review before `git push` (AGENTS.md) | PASS | PASS | Applies at implementation time |
| G10 | New DB migrations are discouraged, and a human must regenerate the golden file (`migration_ids_golden_test.go`) | **JUSTIFIED** | **JUSTIFIED** | See Complexity Tracking. The implementation must stop and ask a maintainer to run `-update-golden` |
| G11 | Unified-storage compatibility rules (`pkg/storage/unified/AGENTS.md`) | N/A | N/A | No change to `pkg/storage/unified/` |
| G12 | i18n for UI strings (`make i18n-extract`) | PASS | PASS | R-17 |

**Result**: every gate passes. G10 is justified below.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-keyless-ci/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── exchange-api.md
│   ├── trust-policy-api.md
│   ├── workload-token.md
│   └── configuration.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/                 # NEW domain package
├── workloadidentity.go          # Service interfaces: PolicyService, Exchanger, TokenVerifier, Auditor
├── models.go                    # TrustPolicy, Condition, ExchangeRecord, IssuerKind, Outcome, errutil errors
├── settings.go                  # IsEnabled(features, cfg) helper
├── policy/
│   ├── validate.go              # field validation, shared-issuer pinning (SD-1), lifetime bounds
│   ├── rolemapping.go           # JMESPath eval and AST escalation check (SD-3)
│   ├── evaluate.go              # audience/condition evaluation, specificity, ambiguity (SD-7)
│   └── *_test.go
├── issuer/
│   ├── httpclient.go            # SSRF-guarded client: dial hook, redirects, size/time limits (SD-5)
│   ├── cache.go                 # discovery+JWKS cache, singleflight, 30 s forced-refresh floor
│   ├── check.go                 # Check issuer with classified errors
│   └── *_test.go
├── token/
│   ├── minter.go                # glwi_ ES256 via signingkeys ("wi" prefix)
│   ├── verifier.go              # stateless verify, instance JWKS cache
│   └── *_test.go
├── snapshot/
│   ├── snapshot.go              # in-memory policy/SA/org view, staleness, Invalidate()
│   └── snapshot_test.go
├── exchange/
│   ├── exchange.go              # RFC 8693 flow (contracts/exchange-api.md)
│   ├── disclosure.go            # error rendering rules (SD-2)
│   ├── ratelimit.go             # per-IP and per-(iss,sub) buckets
│   └── *_test.go
├── store/
│   ├── store.go                 # Store interface and SQL implementation (policies, history, DeleteBySA)
│   └── store_test.go            # TestIntegration*
├── orgsetting.go                # kv_store-backed per-org switch
├── history_pruner.go            # BackgroundService, serverlock, every 10 min
├── metrics.go                   # R-16
├── audit.go                     # Auditor interface plus OSS no-op
├── api/
│   ├── api.go                   # exchange route (unauthenticated), org switch routes
│   ├── policies.go              # policy CRUD, check, check-issuer, history handlers
│   └── *_test.go
└── testutil/
    ├── issuer.go                # httptest OIDC issuer for tests
    └── cmd/fakeissuer/main.go   # manual quickstart helper

pkg/infra/netutil/ssrf.go                       # NEW: IsBlockedIP, host/CIDR lists (reusable)
pkg/services/authn/clients/workload_identity.go # NEW authn client (priority 25) plus tests
pkg/services/authn/clients/constants.go         # EDIT: ClientWorkloadIdentity name
pkg/services/authn/authnimpl/registration.go    # EDIT: register client when enabled
pkg/services/login/authinfo.go                  # EDIT: WorkloadIdentityAuthModule = "workload_identity"
pkg/services/serviceaccounts/api/api.go         # EDIT: mount trust-policy and history routes (guarded)
pkg/services/serviceaccounts/manager/service.go # EDIT: DeleteBySA on SA delete; Invalidate on disable/role change
pkg/services/sqlstore/migrations/workloadidentity/migrations.go  # NEW tables
pkg/services/sqlstore/migrations/migrations.go  # EDIT: register migration (golden file: HUMAN GATE)
pkg/services/featuremgmt/registry.go            # EDIT: workloadIdentity (then make gen-feature-toggles)
pkg/setting/setting_workload_identity.go        # NEW [workload_identity] parsing and validation
conf/defaults.ini, conf/sample.ini              # EDIT: [workload_identity] section
pkg/middleware/requestmeta/request_metadata.go  # EDIT: ExtraLogFields plus AddLogFields
pkg/middleware/loggermw/logger.go               # EDIT: append ExtraLogFields
pkg/api/api.go                                  # EDIT: register workloadidentity API (or via its own RouteRegister)
pkg/server/wire.go                              # EDIT: providers, then make gen-go
pkg/tests/api/workloadidentity/                 # NEW end-to-end API tests (testinfra)

public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx                      # EDIT: Tokens | Trust policies | Exchanges tabs (toggle-gated)
└── workloadIdentity/                           # NEW
    ├── api.ts                                  # RTK Query endpoints (contracts/trust-policy-api.md)
    ├── presets.ts                              # GitHub, GitLab.com, GitLab SM, Kubernetes, Generic OIDC
    ├── TrustPoliciesTab.tsx, TrustPolicyForm.tsx, ConditionsEditor.tsx
    ├── CheckIssuerModal.tsx, CheckPolicyModal.tsx
    ├── ExchangesTab.tsx
    └── *.test.tsx
public/app/types/serviceaccount.ts              # EDIT: TrustPolicy/Exchange types
packages/grafana-e2e-selectors/…                # EDIT: selectors for new controls
docs/sources/administration/service-accounts/workload-identity/  # NEW docs page (follow docs/AGENTS.md)
```

**Structure Decision**: The feature uses the existing Grafana monorepo layout. Backend domain logic goes in a new
`pkg/services/workloadidentity/` package, split into sub-packages by trust boundary: policy, issuer, token, snapshot
and exchange. Existing packages get thin integration edits: authn, serviceaccounts, sqlstore migrations, setting,
middleware and featuremgmt. The frontend extends `public/app/features/serviceaccounts/`.

Delivery is split into two PRs, as AGENTS.md requires:

1. The backend PR: the toggle, storage, exchange, authn client, APIs, metrics and docs.
2. The frontend PR: the tabs, forms and dialogs.

## Implementation Phasing (input for `/speckit-tasks`)

1. **Foundation**: toggle, settings, migration (**stop for human golden-file regeneration**), store, models, metrics, `netutil/ssrf`.
2. **US1 and US2 (P1)**:
   - policy evaluation, issuer cache and guarded client, minter and verifier, snapshot;
   - exchange and disclosure, rate limits;
   - authn client with org binding;
   - request-log attribution;
   - exchange route.
3. **US3 (P1)**: policy CRUD API with pinning, limits and escalation checks; RBAC wiring; audit hook.
4. **US8 (P2)**: SA manager hooks (`DeleteBySA`, `Invalidate`), org switch API, fail-closed staleness, revocation tests.
5. **US4, US5 and US9 (P2/P3)**: role-mapping cap tests, pasted JWKS, Check issuer, multi-org ambiguity tests.
6. **US6 and US7 (P3)**: unconditional-issuer warnings, history API and pruner, Check policy.
7. **Frontend PR**: tabs, form with presets, conditions editor, dialogs, history table, i18n, e2e selectors.
8. **Docs**: admin guide and configuration reference.

## Risks and Open Points

- **Migration gate (R-02)**: work cannot continue past phase 1 until a maintainer approves and regenerates
  `testdata/migration_ids.txt`. If maintainers reject legacy tables, the fallback is to move to an `iam.grafana.app`
  kind. The `Store` interface keeps that change contained.
- **Toggle name**: `workloadIdentity` breaks the newer `component.featureName` convention. Renaming it is cheap (R-14).
- **HA rate limits**: the limits are per instance, so the effective limit is N × the configured value (R-10).
- **Proxy environments**: when an HTTP proxy is configured, the IP checks see the proxy. Host-list checks on the URL
  still apply, but the operator's proxy must enforce its own egress rules (R-05).
- **Snapshot load cost** on large multi-tenant instances: the query uses only indexed columns. The
  `snapshot_age_seconds` metric allows alerting when the snapshot goes stale.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New legacy SQL tables and migration (G10) | Trust policies need an atomic per-SA limit and a cross-org lookup by issuer. The revocation snapshot needs a single join with `user` and `org_user`. History needs append-heavy storage that is paged and pruned per SA. | `kv_store` only: listing history is N+1, and there is no transactional limit. App-platform kind in `apps/iam`: the SA API itself is still behind `ServiceAccountsAPI`, legacy and k8s authorization would have to be bridged, the snapshot would need a cross-namespace watch, and history would still not be solved. The `Store` interface keeps a later move possible. |
| In-process revocation snapshot (extra moving part) | FR-024 forbids a DB read on each request, and FR-025 requires revocation within 60 s. | Purely stateless tokens: revocation would take up to 12 h (SD-4). A DB check on each request: violates G6. Remote-cache denylist: adds a network hop on each request and needs a writer for every revocation path. |
| Custom SSRF-guarded HTTP client | The instance has no general outbound restriction (R-05), and SD-5 requires one. | Reusing `data_source_proxy_whitelist`: different semantics, and it allows everything by default. Relying on network egress rules: Grafana cannot enforce them. |
