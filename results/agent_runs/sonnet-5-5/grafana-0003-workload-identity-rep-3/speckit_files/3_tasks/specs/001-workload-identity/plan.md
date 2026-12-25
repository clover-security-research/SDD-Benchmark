# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

Let a service account accept short-lived OIDC tokens from CI systems and exchange them (RFC 8693) for short-lived, stateless `glwi_` Grafana tokens. Admin-defined trust policies per service account govern the exchange. The approach has these parts:

- A new backend service, `pkg/services/workloadidentity`. It owns policies, history, issuer key caching with SSRF-safe fetching, policy evaluation, token minting and the revocation signal.
- An unauthenticated exchange endpoint.
- A new authn client that verifies `glwi_` tokens locally. It uses no per-request DB read and a short-lived in-memory revocation cache.
- Policy and history endpoints under the service-account API, with new RBAC actions.
- A policy editor and Exchanges tab on the service account page, behind the `workloadIdentity` toggle and the `[workload_identity]` setting.

Frontend and backend land as separate PRs, per AGENTS.md.

## Technical Context

**Language/Version**: Go (version per `go.mod`); TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Existing Grafana pieces only:
- Wire DI.
- `go-jose` (JWT/JWKS).
- `pkg/services/authn` client framework.
- `accesscontrol` (RBAC).
- `sqlstore` migrations and xorm.
- `pkg/services/auth/jwt` role-attribute-path evaluation (JMESPath).
- `pkg/services/signingkeys` (token signing).
- `pkg/infra/httpclient`.
- Prometheus metrics (see `contribute/backend/instrumentation.md`).
- Frontend: RTK Query, `@grafana/ui`, Emotion.
- No new third-party modules are expected.

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres) for policies and exchange history. In-process memory for issuer key cache, rate limiters and revocation signals.

**Testing**:
- Go: `go test`, with `TestIntegration*` for DB-backed stores, `testing/synctest` for cache, rate-limit and TTL logic, and table-driven policy evaluation tests.
- Frontend: Jest + React Testing Library.
- Optional Playwright smoke.

**Target Platform**: Grafana server (Linux) and browser UI; also Grafana Cloud multi-instance deployments

**Project Type**: Web service (Go backend + React frontend in the existing monorepo)

**Performance Goals**: Workload-token auth is CPU-only (local signature verify + in-memory revocation check). It sustains 2,000 req/s with latency comparable to service-account tokens. The exchange default limit is 600/min per issuer+subject.

**Constraints**:
- 60 s clock leeway.
- Revocation takes effect within 60 s without a per-request DB read.
- Bounded outbound fetches (timeout, size, redirects).
- Low-cardinality metric labels.
- The unauthenticated endpoint must not allow unbounded work or history growth.

**Scale/Scope**: At most 20 policies per service account. History is capped at 500 per service account (configurable) and pruned every 10 minutes. Token lifetime defaults to 1 h, with a 12 h instance cap.

All former unknowns are resolved in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific gates. The binding rules are the repository's `AGENTS.md` and contribute guides. Gate status:

| Rule (source) | Status |
|---|---|
| Follow existing patterns (Wire DI, services in `pkg/services/<domain>`, logic outside API handlers) | PASS (see Project Structure) |
| Tests for new functionality; `synctest` over sleeps; correct `TestIntegration*` classification | PASS (planned in research.md D12) |
| Metrics follow `contribute/backend/instrumentation.md` (registration, low cardinality) | PASS (D10) |
| Feature toggle via `make gen-feature-toggles` | PASS (D11) |
| Frontend and backend in separate PRs | PASS (two delivery slices) |
| Security (SSRF, XSS, no cross-tenant disclosure) | PASS (FR-012/021 designs in D4, D7) |
| No push without human approval | Not applicable to planning |

Post-design re-check: no violations, so the Complexity Tracking table is empty. A new service package and a new authn client are the minimum needed, because existing clients cannot verify stateless tokens.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── token-exchange.md
│   ├── management-api.md
│   └── configuration.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/
├── workloadidentity.go          # Service interface, errors, constants (glwi_ prefix)
├── models.go                    # TrustPolicy, ExchangeRecord, commands/queries
├── service.go                   # Exchange orchestration, policy CRUD, Check policy/issuer
├── evaluate.go                  # Issuer/audience/condition matching, specificity, ambiguity (FR-005/009/010)
├── rolemap.go                   # Role mapping, capped to SA role (FR-006/017)
├── issuer/                      # Discovery + JWKS cache, SSRF-safe dialer, refresh limiter (FR-012/013/025)
├── token/                       # Mint and verify glwi_ tokens, revocation cache (FR-014/018/019)
├── store/                       # sqlstore-backed policies + history, pruning (FR-022/023/030)
├── ratelimit.go                 # Per issuer+subject limiter (FR-016)
├── metrics.go                   # FR-028 metrics
└── api/                         # Exchange handler + policy/history handlers

pkg/services/authn/clients/workload_identity.go   # authn.Client for glwi_ tokens; no DB read
pkg/services/authn/authn.go                       # ClientWorkloadIdentity constant
pkg/services/authn/authnimpl/registration.go      # Register the client
pkg/services/serviceaccounts/models.go            # New actions: trustpolicies:read / :write
pkg/services/accesscontrol/ossaccesscontrol/      # Default grants (FR-026)
pkg/services/sqlstore/migrations/                 # workload_identity_policy, workload_identity_exchange tables
pkg/services/featuremgmt/registry.go              # `workloadIdentity` toggle (+ generated files)
pkg/setting/setting_workload_identity.go          # [workload_identity] settings
conf/defaults.ini, conf/sample.ini                # New section
pkg/api/api.go, pkg/server/wire.go                # Routes, DI
pkg/services/org/ (+ org preferences/settings)    # Per-org off switch (FR-027)

public/app/features/serviceaccounts/
├── workloadidentity/             # Policy list, editor, presets, Check issuer/policy, Exchanges tab
├── api / state                   # RTK Query endpoints
public/locales/en-US/grafana.json # i18n via make i18n-extract
```

**Structure Decision**: Single monorepo, backend and frontend. The new domain service sits under `pkg/services/workloadidentity` and plugs into the existing authn client chain, service-account API and RBAC. The UI extends `public/app/features/serviceaccounts`. Delivery is two PRs: backend first, then frontend.

## Complexity Tracking

No constitution violations. This table is not needed.
