# Implementation Plan: Workload Identity for Service Accounts

**Branch**: `001-workload-identity` (repository is on a detached HEAD; branch not created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: Filled in by `/speckit-plan`. Design decisions and their reasons are in [research.md](./research.md). Entities are in [data-model.md](./data-model.md). The HTTP contract is in [contracts/workload-identity-api.yaml](./contracts/workload-identity-api.yaml). The validation guide is in [quickstart.md](./quickstart.md).

## Summary

Let a CI job or Kubernetes pod exchange its own platform identity token (GitHub Actions, GitLab, Kubernetes, or generic OIDC) for a short-lived Grafana access token that acts as a service account. No Grafana credential is stored in the workload.

Technical approach, from the research:

- **Trust policies** attach to a service account and say which issuer, audience and claim conditions a token must satisfy, plus an optional role mapping and a maximum lifetime. Max 20 per service account (R5, R6).
- **Exchange** is a public endpoint. It verifies the identity token against the issuer's keys (cached 15 minutes, refreshed at most every 30 seconds), evaluates every enabled policy for that issuer, and issues a `glwi_`-prefixed ES256 JWT signed by the instance's `signingkeys` key (R1, R2, R7, R8).
- **API requests** with the access token are verified locally by a new authn client. They never read the database, which meets SC-004. The org in the token must match the request's org (R3, R4).
- **Diagnostics and history**: Check issuer and Check policy never issue a token. Exchange history is capped at 500 per service account, with the presented identity token encrypted at rest (R10, R12).
- **Gating**: Feature flag `workloadIdentity` plus `[auth.workload_identity] enabled`, off by default on self-managed instances. Org-level off switch in kvstore (R11, R13).
- **Frontend** ships as a separate PR, adding tabs to the service account page (R15).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`, currently `go 1.27.4`) for the backend. TypeScript/React for the frontend (versions pinned by `.nvmrc` and `package.json`).

**Primary Dependencies**: Backend: `github.com/go-jose/go-jose/v4` (identity token verification and access token signing), `github.com/gobwas/glob` (glob operator), `pkg/util` JMESPath-style `SearchJSONForStringAttr` (role mapping), existing `pkg/services/signingkeys`, `pkg/services/secrets`, `pkg/services/kvstore`, `pkg/services/accesscontrol`, Wire DI. Frontend: React function components, Redux Toolkit with RTK Query, Emotion via `useStyles2`, React Testing Library.

**Storage**: SQL via xorm, with a new feature-owned migration package (`workload_identity_trust_policy`, `workload_identity_exchange`). Org switch in `kvstore`. Issuer key cache is in memory per process. Supports SQLite, MySQL and PostgreSQL.

**Testing**: Go: `testing` with `testing/synctest` for time-based behavior, table-driven tests, `TestIntegration*` for the database matrix, generated RS256 and ES256 keys for verifier tests. Frontend: Jest (`pnpm exec jest --no-watch`) and Playwright (`pnpm e2e:playwright`).

**Target Platform**: Linux server (Grafana backend), with the Grafana frontend in modern browsers. Cloud and self-managed.

**Project Type**: Web service with a web frontend. Backend changes and frontend changes ship as separate PRs (`AGENTS.md`).

**Performance Goals**: Exchange completes in under 5 seconds end to end (SC-001). Workload token adds at most 5 ms at p95 to an API request compared with a service account token (SC-004). Local signature verification is in the tens of microseconds, so the budget is met without a database read. 2,000 requests per second of workload-token traffic adds no measurable data store load (SC-004).

**Constraints**: API requests with workload tokens do not read the database (spec Assumptions). Exchange rate limit is 600 per minute per issuer and subject (FR-019). Issuer refresh at most once per 30 seconds per issuer (FR-012). Identity tokens accept 60 seconds of clock skew (FR-011). Outbound issuer fetches are `https` only, with no redirects, 5-second timeout and a 64 KiB body cap (R7). Issued access tokens remain valid until expiry after a policy is disabled (spec Assumptions). Metric labels are bounded enums only (`instrumentation.md`). The feature is off by default on self-managed (FR-034).

**Scale/Scope**: Up to 20 trust policies per service account, 500 exchange records per service account, 600 exchanges per minute per issuer and subject. Five issuer presets. About 37 functional requirements, 8 success criteria. Grafana Cloud enablement planned for 2027-03-01 (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status**: The project constitution at `.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so it cannot produce gate results. In its place, the gates below are taken from the repository's `AGENTS.md`. The reviewer should confirm this is acceptable, or ratify a constitution.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | Notes |
| --- | --- | --- | --- |
| Follow existing patterns in surrounding code | PASS | PASS | Authn client mirrors `ext_jwt.go`. Routes mirror `serviceaccounts/api`. Migrations mirror `signingkeys`. Flags mirror `featuremgmt/registry.go`. |
| Tests for new functionality; `testing/synctest` for time-based Go tests | PASS | PASS | Research R16 lists the test plan. |
| Frontend testing via `frontend-testing-strategy` skill | PASS | PASS | Jest and Playwright planned in R15 and R16. |
| Keep changes focused; avoid over-engineering | PASS with note | PASS | New package and one new authn client. No new service framework. Rate limit is per process, deliberately simple (R9). |
| Separate PRs for frontend and backend | PASS | PASS | Backend PR and frontend PR (R15). |
| Security: XSS, SQL injection, command injection | PASS | PASS | Parameterized xorm queries only. Claim values rendered as text in React (no `dangerouslySetInnerHTML`). No shell execution. SSRF controls in R7. |
| Metrics against `contribute/backend/instrumentation.md` (registration, duplicates, cardinality) | PASS | PASS | Registered once with the injected registerer. Labels bounded (R14). |
| Comments only explain *why*; no links in comments | PASS | PASS | Applies to implementation. |
| No `git push` without human approval | PASS | PASS | No push in this step. |
| Wire DI regenerated after service init changes | Planned | Planned | `make gen-go` when the new service is provided. |
| Feature toggles regenerated after registry changes | Planned | Planned | `make gen-feature-toggles`. |
| Migration golden test updated | Planned | Planned | `migration_ids_golden_test.go`. |
| Unified storage backwards compatibility | N/A | N/A | `pkg/storage/unified/` is not changed. |
| Backend integration tests classified `TestIntegration*` | PASS | PASS | Store tests (R16). |
| Enterprise audit log | PASS with note | PASS with note | OSS side needs only the server log and an interface. Enterprise hook confirmed in tasks (R14). |

**Result**: PASS with the notes above. No unjustified violations. The Complexity Tracking table below is therefore not needed for gates, but the open risks in research R17 remain and need review before public preview.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output (/speckit-plan)
├── data-model.md            # Phase 1 output (/speckit-plan)
├── quickstart.md            # Phase 1 output (/speckit-plan)
├── contracts/
│   └── workload-identity-api.yaml   # Phase 1 output (/speckit-plan)
├── checklists/
│   └── requirements.md      # Existing
└── tasks.md                 # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

This is a Go backend with a React frontend in one monorepo. The backend and frontend ship as separate PRs, so the tree is split accordingly.

```text
pkg/
├── services/
│   ├── workloadidentity/                    # NEW: feature package (business logic)
│   │   ├── service.go                       # Policy CRUD, save-time validation, org/SA lookup
│   │   ├── store.go                         # xorm store: policies, exchanges, trimming (in tx)
│   │   ├── store_integration_test.go        # TestIntegration*: DB matrix, 20-policy limit, 500 trim
│   │   ├── evaluate.go                      # Operators (equals/glob/in), audience, role mapping, specificity
│   │   ├── evaluate_test.go
│   │   ├── exchange.go                      # Exchange flow: parse, candidates, verify, evaluate, issue, record
│   │   ├── exchange_test.go
│   │   ├── issuer.go                        # Discovery, built-in GitHub/GitLab keys, JWKS cache, refresh floor
│   │   ├── issuer_test.go                   # synctest for TTL and refresh floor
│   │   ├── token.go                         # Issue and format glwi_ tokens via signingkeys
│   │   ├── ratelimit.go                     # Per-process token bucket keyed by (issuer, sub)
│   │   ├── ratelimit_test.go                # synctest
│   │   ├── orgswitch.go                     # kvstore-backed org on/off
│   │   ├── metrics.go                       # Registered once with injected registerer
│   │   └── api/
│   │       ├── api.go                       # Management routes: trust policies, checks, history, org switch
│   │       ├── exchange.go                  # Public POST /api/workload-identity/token
│   │       └── api_test.go
│   ├── authn/
│   │   └── clients/
│   │       ├── workload_identity.go         # NEW: verifies glwi_ access tokens locally (no DB read)
│   │       └── workload_identity_test.go    # Generated RS256/ES256 keys; alg none/HS256; org mismatch
│   ├── authn/authnimpl/
│   │   └── registration.go                  # MODIFIED: register client when flag and setting on
│   ├── serviceaccounts/
│   │   └── api/api.go                       # MODIFIED: nest trust-policies and workload-exchanges routes
│   ├── sqlstore/migrations/
│   │   ├── workloadidentity/
│   │   │   └── migrations.go                # NEW: two tables and indexes
│   │   ├── migrations.go                    # MODIFIED: wire AddMigration
│   │   └── migration_ids_golden_test.go     # MODIFIED: add new migration IDs
│   └── featuremgmt/
│       └── registry.go                      # MODIFIED: add workloadIdentity flag (then make gen-feature-toggles)
├── setting/
│   └── setting_workload_identity.go         # NEW: [auth.workload_identity] parsing and defaults
└── server/
    └── wire.go                              # MODIFIED: provide the new service (then make gen-go)

conf/
└── defaults.ini                             # MODIFIED: [auth.workload_identity] defaults

public/app/features/serviceaccounts/        # Frontend PR (separate)
├── ServiceAccountPage.tsx                  # MODIFIED: add "Trust policies" and "Exchanges" tabs
├── workloadIdentity/                       # NEW
│   ├── TrustPoliciesTab.tsx
│   ├── TrustPolicyForm.tsx                  # Presets, conditions, role mapping, live preview
│   ├── TrustPolicyForm.test.tsx
│   ├── CheckIssuerPanel.tsx
│   ├── CheckPolicyPanel.tsx
│   ├── ExchangesTab.tsx
│   ├── ExchangesTab.test.tsx
│   └── workloadIdentityApi.ts               # RTK Query endpoints, generated types
└── ...

e2e/                                         # Playwright (frontend PR)
└── workload-identity.spec.ts               # Self-serve policy path (US2), selectors via add-e2e-selectors
```

**Structure Decision**: Backend logic in one new package, `pkg/services/workloadidentity/`, with its HTTP handlers in `api/` under the same package. The verifier is an authn client in `pkg/services/authn/clients/`, next to `ext_jwt.go`, because the authn service dispatches clients. Management routes nest under the existing service account route group, so they reuse the UID resolver and access-control evaluators. Migrations live in their own package under `sqlstore/migrations/` like `signingkeys`. The frontend lives under the existing `serviceaccounts` feature folder, in its own `workloadIdentity/` subfolder.

Not chosen:
- A new app under `apps/` (App SDK, CUE kinds). It would give the Kubernetes-style API shape, but it adds CUE and codegen work and a second route surface, and the spec targets the existing service account pages. It can be reconsidered for GA.
- Putting code in `pkg/services/serviceaccounts/`. That package is already large, and a separate package keeps the diff reviewable.

## Complexity Tracking

No constitution violations to justify. The design adds one feature package, one authn client, one migration package, one setting section and one feature flag. Each is the smallest unit that follows an existing pattern in this repository. The open risks in research R17 (per-process rate limit, admin-raised roles, failure-text deviation from PRD §4.4, malformed-token history gap) are listed for review, not justified here.
