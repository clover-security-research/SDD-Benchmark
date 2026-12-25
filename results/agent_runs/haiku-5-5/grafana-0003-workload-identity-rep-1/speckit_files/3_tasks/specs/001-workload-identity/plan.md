# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

**Note**: Filled in by `/speckit-plan`. Decisions made without a human to answer are recorded in
[research.md](./research.md); the spec tensions there need product sign-off before the affected work starts.

## Summary

Service accounts accept short-lived OIDC identity tokens from CI systems and Kubernetes. A trust policy on a
service account names the issuer, audience, conditions, optional role mapping and maximum lifetime. A workload
exchanges its platform token at `POST /api/workload-identity/token` (RFC 8693) and receives a `glwi_` JWT signed
with the instance's existing signing key. The token carries organization, service account, role and attribution
claims, so requests need no per-request database lookup. Failures return an invalid-grant description that names
the policy and each failed check. Managers get a policy check tool and an exchange history on the service
account page.

Technical approach (from research.md): a new `pkg/services/serviceaccounts/workloadidentity` package holds the
policy store, exchange logic, per-issuer key fetcher with the 15-minute cache and 30-second refresh throttle, a
JMESPath role mapper, and an in-process rate limiter. A new authn client accepts `glwi_` bearer tokens ahead of the
API key client. Management routes live beside the existing service-account routes. The UI extends
`public/app/features/serviceaccounts/`. Backend and frontend ship as separate pull requests.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend; TypeScript and React for the frontend

**Primary Dependencies**: go-jose v4 (JWT and JWKS, already used by `pkg/services/authn/clients/ext_jwt.go`);
`github.com/jmespath-community/go-jmespath` (role mapping, already a direct dependency); `signingkeys` service
(instance signing key); Wire for DI; Emotion and existing `@grafana/ui` components on the frontend

**Storage**: SQL via the existing migration framework (SQLite by default; PostgreSQL and MySQL supported). Three
new tables: `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_org_setting`. Issuer key
cache is in memory per process.

**Testing**: `go test` with `testing/synctest` for TTL, refresh throttle, rate-limit and clock-leeway tests;
`TestIntegration*` for the SQL matrix; Jest via `pnpm exec jest --no-watch` for frontend unit tests; Playwright
E2E via `pnpm e2e:playwright`

**Target Platform**: Linux server (Grafana OSS and Enterprise builds); browser UI

**Project Type**: web-service (Go HTTP API and embedded React single-page app)

**Performance Goals**: Authenticated requests with a workload token sustain the same peak rate as service-account
token requests on the same deployment with no measurable increase in stored-data work per request (SC-007).
Exchange latency dominated by issuer key fetch; cached-key exchanges add no network call.

**Constraints**: No stored policy or service-account lookup per request (FR-020). Issued lifetime ≤ policy maximum
≤ instance maximum (default 12 hours; default issued 1 hour, SC-004). Key cache 15 min; refresh ≥30 s apart per
issuer (FR-016). Clock leeway 60 s (FR-010). 600 exchanges/min per issuer+subject (FR-034). History: newest 500
per service account, pruned at least every 10 min (FR-035). At most 20 policies per service account (FR-001).
Feature off by default; the org switch is off until an org admin turns it on (FR-027).

**Scale/Scope**: Per instance, up to 20 policies per service account; history of 500 records per service account.
Preview scope: GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, generic OIDC. Excludes SPIFFE and cloud
federation, Grafana Cloud `glc_` tokens, and changes to the JWT login.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles are placeholders and no principle
has been ratified. There is therefore no constitutional gate to pass or violate. Gates below are taken from
`AGENTS.md` and the spec instead, and this is recorded as a finding for the team to fix.

| Gate (source) | Status | How the design meets it |
|---|---|---|
| Follow existing patterns (AGENTS.md) | PASS | Reuses service-account routes, authn client registration, migrations, signingkeys, ext_jwt verification style |
| Tests for new functionality; synctest over sleeps (AGENTS.md) | PASS (planned) | Time-based behavior tested with `testing/synctest` |
| Keep changes focused (AGENTS.md) | PASS | No new accesscontrol actions; no change to the JWT or OAuth login (spec scope) |
| Separate frontend and backend PRs (AGENTS.md) | PASS (planned) | Backend PR first; frontend PR follows the API contract |
| Metrics review against `contribute/backend/instrumentation.md` (AGENTS.md) | PASS (planned) | Bounded labels only (research R10); registration reviewed |
| No comments with links (AGENTS.md) | PASS (planned) | Enforced in review |
| Wire regeneration after service init change (AGENTS.md) | PLANNED | `make gen-go` after wiring the new service and authn client |
| Feature toggle generation (AGENTS.md) | PLANNED | `make gen-feature-toggles` after adding `workloadIdentity` |
| Migrations tested on Postgres and MySQL (AGENTS.md) | PLANNED | `make devenv sources=postgres_tests,mysql_tests`, then integration tests |
| Unified storage compatibility (AGENTS.md) | N/A | No changes under `pkg/storage/unified/` |
| Access Control review of role mapping and stored tokens (spec) | OPEN | Flagged in spec; research spec tensions 2 and 3 |

**Initial gate result**: no violations to justify. **Re-check after Phase 1 design**: unchanged; the design adds no
complexity beyond the spec, and the contracts keep the failure text and permission model the spec requires.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── spec.md              # Feature specification (input)
├── plan.md              # This file
├── research.md          # Phase 0 decisions and spec tensions
├── data-model.md        # Phase 1: tables, validation, state transitions, token claims
├── quickstart.md        # Phase 1: end-to-end validation scenarios
├── contracts/
│   ├── token-exchange.md    # RFC 8693 exchange endpoint and error text
│   └── management-api.md    # Policy, check, history and org-switch routes
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
pkg/services/serviceaccounts/
├── workloadidentity/                  # NEW: feature package (business logic lives here, not in handlers)
│   ├── service.go                     # Policy CRUD, org switch, limits (20 per SA), validation
│   ├── store.go                       # Policy, exchange history, org-setting persistence; pruning
│   ├── exchange.go                    # Exchange flow: resolve policies, verify, evaluate, issue, record
│   ├── policy.go                      # Issuer presets, conditions, selection rule (most specific, then newest)
│   ├── glob.go                        # `*` and `?` matcher (research R4)
│   ├── rolemapping.go                 # JMESPath compile-on-save and evaluate-on-exchange (research R3)
│   ├── issuerkeys.go                  # Per-issuer key cache: 15 min TTL, 30 s refresh throttle
│   ├── verify.go                      # Signature, exp/nbf with 60 s leeway, audience
│   ├── token.go                       # Issue and parse glwi_ JWTs with the signing key
│   ├── ratelimit.go                   # 600/min per issuer+subject sliding window
│   ├── metrics.go                     # Bounded-label metrics (research R10)
│   └── *_test.go                      # Unit tests, synctest for time behavior
├── api/
│   └── workloadidentity.go            # NEW: management and check handlers; registration in api.go
└── api/api.go                         # EDIT: register management routes beside service-account routes

pkg/services/authn/
├── authn.go                           # EDIT: add ClientWorkloadIdentity constant
├── clients/workload_identity.go       # NEW: authn client for glwi_ bearer tokens
└── authnimpl/registration.go          # EDIT: register before the API key client

pkg/services/sqlstore/migrations/
└── workload_identity_mig.go           # NEW: three tables and indexes

pkg/services/featuremgmt/
└── registry.go                        # EDIT: add workloadIdentity (generated files via make gen-feature-toggles)

pkg/setting/
└── setting_workload_identity.go       # NEW: [workload_identity] settings (max lifetime, key cache, limit, history size)
conf/defaults.ini                      # EDIT: [workload_identity] section

public/app/features/serviceaccounts/   # Frontend PR (separate)
├── ServiceAccountPage.tsx             # EDIT: Trust policies section and Exchanges tab
└── components/WorkloadIdentity/       # NEW: policy form, preset picker, live condition preview,
                                       #      role-result preview, policy check, issuer check, history table
public/app/features/serviceaccounts/api/ # NEW or EDIT: RTK Query endpoints for the management API
e2e/ (Playwright specs)                # NEW: service account trust policy and exchange history flows
```

**Structure Decision**: Business logic stays in `pkg/services/serviceaccounts/workloadidentity/`, handlers stay
thin in `pkg/services/serviceaccounts/api/`, and authentication lives in `pkg/services/authn/`, following the
existing layering in AGENTS.md. The feature is a sub-package of `serviceaccounts` because it is owned by the
service-account domain and reuses its permissions. The OSS build provides the policy, exchange and history logic;
Enterprise audit log entries (FR-029) attach through the existing extension mechanism and are a no-op in OSS.

## Implementation phases (for the tasks step)

1. **Foundations**: feature toggle, settings, migration, store, policy model, validation, role mapping and glob.
2. **Exchange path**: issuer key cache, verification, selection, token issue, `glwi_` authn client, wiring, Wire
   regeneration. Exit criterion: GitHub Actions scenario in quickstart passes against a test issuer.
3. **Management and history**: management routes, policy check, issuer check, history, pruning, rate limit,
   metrics, org switch.
4. **Frontend PR**: trust policy UI, preview of conditions and mapped role, checks, Exchanges tab, E2E.
5. **Documentation and release**: docs under `docs/sources/` (follow `docs/AGENTS.md`), toggle stage review, and
   the Cloud enablement date (2027-03-01) handled outside this repository.

## Complexity Tracking

No constitutional violations to justify. Two choices add weight and are worth a reviewer's eye:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own per-issuer key fetcher instead of reusing `authlib` key retriever | Per-issuer cache and 30 s refresh throttle across many issuers (FR-016) | `authlib` retriever is bound to one configured JWKS URL; the JWT login key set is bound to `[auth.jwt]` |
| Signed token instead of opaque token | No per-request lookup (FR-020, SC-007) | Opaque token needs a database read on every request, which the spec forbids |

## Open items carried forward

- Product decision on unmatched-exchange history (research spec tension 1).
- Access Control review: role mapping may raise the role; whether to cap (spec Assumptions).
- Access Control review: stored identity tokens in history; encryption at rest (research spec tension 2).
- Per-process rate limit and key cache: acceptable for the preview; a shared limiter is out of scope unless load
  testing shows otherwise.
- Constitution file is unfilled; it should be ratified before the next plan so gates are checked against it.
