# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

Let CI jobs and Kubernetes pods swap a platform OIDC token for a short-lived, stateless Grafana token (`glwi_…`) according to trust policies stored on a service account. The backend adds a new service package `pkg/services/workloadidentity/` (policy store, issuer/key cache, evaluator, token minter, revocation cache, history), an unauthenticated exchange route (`POST /api/workload-identity/token`), policy/history/check routes under the service-account API, and a new authn client that validates `glwi_` tokens without a per-request database read (signature + in-memory revocation watermarks refreshed by a background poll, bounded to 60 s). The frontend adds a *Trust policies* section and an *Exchanges* tab to the service account page. Everything is gated by the `workloadIdentity` feature toggle plus a `[workload_identity]` instance setting (default off) and a per-org switch. See [research.md](./research.md) for the decisions.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Existing: `go-jose/go-jose/v4` (JWT/JWKS verification and signing), Wire DI, `pkg/services/signingkeys` (token signing key, ES256), `pkg/services/authn` clients, `pkg/services/accesscontrol`, `pkg/infra/httpclient`, `pkg/util.SearchJSONForStringAttr` (JMESPath role mapping, shared with JWT login), `pkg/services/featuremgmt`, `pkg/infra/metrics`/Prometheus, RTK Query + `@grafana/ui` on the frontend. No new third-party modules.

**Storage**: Grafana SQL database via `sqlstore` and migrations in `pkg/services/sqlstore/migrations/` (SQLite/MySQL/Postgres). New tables: `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_revocation`, `workload_identity_org_setting`. Issuer key cache is in-process memory only.

**Testing**: `go test` (table tests, `testing/synctest` for TTL, refresh throttling and revocation timing; `TestIntegration*` for store tests across the DB matrix; stub OIDC issuer via `httptest`), Jest + React Testing Library for UI, Playwright for one end-to-end flow.

**Target Platform**: Grafana server (Linux), OSS build; Enterprise hooks for audit log through existing interfaces.

**Project Type**: Web application (Go backend + React frontend in the Grafana monorepo). Backend and frontend ship as separate PRs (AGENTS.md).

**Performance Goals**: ≥99% of exchanges < 1 s at 600/min for one issuer (SC-004); zero authentication-attributable DB reads at 2,000 req/s with workload tokens (SC-005).

**Constraints**: Revocation effective ≤ 60 s (FR-015); role never above the service account's (FR-007); outbound fetches obey SSRF policy (FR-021); bounded metric label cardinality (FR-030); presented tokens never logged or echoed (FR-024).

**Scale/Scope**: ≤20 policies per service account; 500 history rows per service account; multi-node (HA) safe because revocation state and history live in the DB.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it imposes no gates. The binding project rules are in `AGENTS.md`; they are used as the gates:

| Gate (AGENTS.md) | Status |
|---|---|
| Follow existing patterns (authn client, Wire, migrations, accesscontrol registration) | Pass – see structure below |
| Tests for new functionality; `synctest` instead of sleeps | Pass – planned in research R10 |
| Focused changes; separate FE/BE PRs | Pass – two PRs, backend first |
| Security (SSRF, injection, secret leakage) | Pass – R5 (SSRF-guarded client), R7 (error disclosure), R8 (token handling) |
| Metrics follow `contribute/backend/instrumentation.md` | Pass – R9; bounded labels, registered once |
| Backend test classification (`TestIntegration*` only for DB matrix) | Pass |
| Feature toggle via `featuremgmt` + `make gen-feature-toggles` | Pass |
| Unified-storage compatibility | N/A – no changes to `pkg/storage/unified/` |
| No links in comments; comments only for "why" | Noted for implementation |

**Post-design re-check**: Pass. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/
├── workloadidentity.go        # Service interfaces, models, errors, constants
├── model.go                   # Policy, Condition, ExchangeRecord, claims
├── store/                     # SQL store (policies, history, revocation, org setting)
├── issuer/                    # discovery + JWKS fetch, cache, SSRF-guarded client, Check issuer
├── evaluator/                 # condition matching, specificity, role mapping + cap, failure explanation
├── tokens/                    # glwi_ mint/verify, signing-key use, lifetime caps
├── revocation/                # watermark cache + background poll
├── api/                       # exchange handler, policy/history/check handlers, ratelimit
├── metrics.go
└── workloadidentityimpl/      # Service implementation + Wire provider, pruning job

pkg/services/authn/clients/workload_identity.go   # authn client (token prefix glwi_)
pkg/services/authn/authnimpl/registration.go      # register client (toggle-gated)
pkg/services/serviceaccounts/                     # new actions workloadidentity:read|write
pkg/services/accesscontrol/ossaccesscontrol/service_account.go  # grant to View/Admin
pkg/services/accesscontrol/acimpl/ + roles registration         # org admin grant
pkg/services/sqlstore/migrations/workloadidentity/              # new migrations
pkg/services/featuremgmt/registry.go                            # `workloadIdentity` toggle
pkg/setting/setting_workload_identity.go + conf/defaults.ini + conf/sample.ini
pkg/api/api.go, pkg/api/http_server.go, pkg/server/wire.go      # routes + DI

public/app/features/serviceaccounts/
├── components/TrustPolicies/   # list, editor form, presets, live preview, Check issuer / Check policy
├── components/ExchangesTab.tsx
├── api/workloadIdentityApi.ts  # RTK Query endpoints
└── ServiceAccountPage.tsx      # mount section below Tokens, add tab; org setting in list page
```

**Structure Decision**: One new backend service package following the layout of `pkg/services/serviceaccounts` and `signingkeys` (interface + impl + store, Wire-provided), one new authn client beside `api_key.go`, and a frontend feature extension inside the existing `serviceaccounts` feature folder. Integration code in shared packages stays minimal.

## Complexity Tracking

No constitution violations; nothing to justify.
