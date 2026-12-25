# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity-keyless-ci` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-keyless-ci/spec.md`

## Summary

Add a `workloadidentity` backend service that stores per-service-account trust policies, verifies third-party OIDC identity tokens (GitHub Actions, GitLab, Kubernetes, generic) and exchanges them at a public RFC 8693 endpoint for a short-lived `glwi_`-prefixed JWT signed with the instance signing key. A new authn client verifies those tokens statelessly, with a periodically refreshed in-memory revocation snapshot (60 s bound, no per-request DB read), and yields a service-account identity bound to one org. A policy editor and exchange history are added to the service account page. The feature is gated by toggle `workloadIdentity` (off by default). See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: `go-jose/v4` (JWT/JWKS, already used by `pkg/services/auth/jwt` and `ext_jwt.go`), `pkg/services/signingkeys`, `pkg/services/authn` (client framework), `pkg/services/accesscontrol`, `pkg/infra/httpclient`, `pkg/util` `SearchJSONForStringAttr` (JMESPath role expression), Wire DI, xorm migrator; frontend: RTK Query, `@grafana/ui`, `@grafana/i18n`

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres) via `sqlstore` and migrator: tables `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_org_setting`. Issuer key cache and revocation snapshot are in-process memory.

**Testing**: `go test` (unit; `TestIntegration*` for DB store), `testing/synctest` for cache TTL, refresh throttle, revocation interval and pruning; Jest + React Testing Library for UI; Playwright smoke for the editor

**Target Platform**: Grafana server (Linux), single or HA multi-instance

**Project Type**: Web service with a React frontend in a monorepo (backend and frontend land as separate PRs)

**Performance Goals**: 2,000 req/s with workload tokens with zero added DB queries versus service-account tokens (SC-005); exchange p95 under 200 ms with warm key cache

**Constraints**: revocation within 60 s without per-request DB reads; no SSRF through Check issuer or key discovery; fail closed on role mapping; no cross-org or cross-tenant disclosure

**Scale/Scope**: 20 policies per service account, 500 history rows per service account, pruning at least every 10 min

## Constitution Check

`.specify/memory/constitution.md` is the unmodified template, so it defines no project principles and imposes no gates. The plan instead follows the repository's `AGENTS.md`: follow existing patterns, tests with new code, focused changes, separate frontend and backend PRs, Wire regeneration, feature toggle generation, and metric conventions in `contribute/backend/instrumentation.md`.

**Gate result**: PASS (no applicable gates). Re-check after Phase 1: PASS; no complexity violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-keyless-ci/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── token-exchange.md
│   ├── management-api.md
│   └── workload-token.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/
├── workloadidentity.go        # Service interface, models, errors, action/scope constants
├── service.go                 # ProvideService: wiring, background loops (revocation refresh, pruning)
├── policy.go                  # validation (presets, FR-006 conditions, 20 limit), matcher, specificity ranking
├── conditions.go              # equals/glob/in evaluation, per-condition results (Check policy, FR-023)
├── rolemap.go                 # role mapping via util.SearchJSONForStringAttr + role cap
├── verifier.go                # JWT signature/exp/nbf(60s)/aud verification against issuer keys
├── issuerkeys/                # discovery, JWKS fetch, cache (15m), 30s refresh throttle, SSRF guard, Check issuer
├── exchange.go                # RFC 8693 flow, ambiguity (FR-012), lifetime clamp, failure messages (FR-023)
├── token.go                   # mint/verify glwi_ tokens with the signingkeys service
├── revocation.go              # in-memory snapshot of disabled SA/policy/org + role ceilings
├── history.go                 # exchange recording, 500-row pruning, token expiry purge
├── metrics.go                 # counters/histogram (FR-030)
├── store.go + database/       # SQL store (xorm), *_test.go integration tests
├── api/                       # HTTP handlers: public exchange, management, check endpoints
└── workloadidentitytest/      # fakes

pkg/services/authn/clients/workload_identity.go (+ _test)   # authn client
pkg/services/authn/authn.go                                  # ClientWorkloadIdentity constant
pkg/services/authn/authnimpl/registration.go                 # register client
pkg/services/sqlstore/migrations/workloadidentity/           # migrations; hook in migrations.go
pkg/services/featuremgmt/registry.go                         # toggle `workloadIdentity` (+ make gen-feature-toggles)
pkg/services/serviceaccounts/manager/roles.go                # new actions added to fixed reader/writer roles
pkg/setting/setting_workload_identity.go                     # [workload_identity] settings; conf/defaults.ini, conf/sample.ini
pkg/api/api.go                                               # public exchange route, frontend index routes
pkg/server/wire.go + wire_gen.go                             # `make gen-go`
pkg/services/authn/authnimpl/service.go                      # ignore org header for workload identities
pkg/middleware/loggermw                                      # attribution claims in request logs (FR-031)

public/app/features/serviceaccounts/
├── components/TrustPolicies/   # list, editor, presets, preview, Check issuer, Check policy
├── components/ExchangeHistory/
├── state/                      # RTK Query endpoints for the management API
└── ServiceAccountPage.tsx      # mount below the token list; org switch on settings page
```

**Structure Decision**: One new domain package under `pkg/services/` (per AGENTS.md "business logic in `pkg/services/<domain>/`") with a thin authn client under the existing `clients/` directory. Frontend extends the existing `serviceaccounts` feature. Backend and frontend ship as separate PRs; clients (FR-032: GitHub Action, GitLab component, Terraform provider, CLI, Kubernetes operator support) live in other repositories and are out of this repository's plan beyond the contract in `contracts/token-exchange.md`.

## Complexity Tracking

No constitution violations. Notable deliberate choices (stateless tokens plus in-memory revocation snapshot, separate exchange-history table) are justified in research.md against the performance and revocation requirements.
