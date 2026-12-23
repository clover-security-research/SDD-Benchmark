# Implementation Plan: Workload Identity Federation

**Branch**: `001-workload-identity` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

Add OIDC workload federation for Grafana service accounts. A new workload-identity domain owns trust policies, issuer discovery/JWKS caching, exchange evaluation, short-lived workload credentials, and exchange history. Grafana HTTP APIs expose unauthenticated identity exchange and authenticated policy/history management; successful exchanges authenticate through the existing service-account identity and authorization path. A service-account UI supports policy setup, diagnostics, and exchange history. Reuse Go, `go-jose`, Grafana's SQL store, feature-toggle/configuration systems, access control, and React conventions already in the repository.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript/React using the repository-pinned Node version.

**Primary Dependencies**: Grafana service and API patterns; `github.com/go-jose/go-jose/v4` for JWT/JWKS; Grafana HTTP/cache facilities; Grafana SQL store and migrations; access control; React, Redux Toolkit, and Grafana UI. No new OIDC provider library is required for the planned validation path.

**Storage**: SQL store tables for trust policies, short-lived workload credentials, and exchange history. Issuer discovery and JWKS use Grafana's cache abstraction with policy/configured static JWKS support for unreachable Kubernetes issuers. Store only a one-way credential verifier, never the bearer value.

**Testing**: Go `testing` package with unit tests for claim validation, policy selection, role mapping and rate limits; database tests using the existing SQL store test patterns; API authorization/contract tests; React Testing Library tests for policy management and diagnostics. Exercise migrations using repository migration tests. No tests are run during this planning step.

**Target Platform**: Grafana OSS and Grafana Cloud server deployments; CI workloads, Kubernetes workloads, and generic OIDC issuers. Self-managed instances default to disabled. GitHub Actions preview support is for github.com.

**Project Type**: Existing Go web service and React frontend within the Grafana monorepo. Client integrations named in FR-025 (Terraform provider, Grafana Operator, Alloy, CI components/actions, and grafanactl) are separate deliverables where their source is outside this checkout; this repository defines the exchange contract and Grafana-side UI/API.

**Performance Goals**: Preserve service-account request authorization cost at 2,000 workload-authenticated API requests per second (SC-005). Exchange limits default to 600 requests/minute per issuer+subject. Avoid remote issuer calls on the request path when keys are cached; bound credential verification lookup/cache behavior and index by credential verifier/ID.

**Constraints**: Instance feature default off; maximum token lifetime defaults to 12 hours; policy lifetime defaults to one hour; validation leeway at most 60 seconds; issuer metadata cache defaults to 15 minutes; unknown signing keys trigger at most one refresh per issuer every 30 seconds; at most 20 policies per service account; history returns at most 500 entries per account. Require signature, exact issuer, expiry, not-before, audience containment, and all configured conditions. Never put workload credentials in the static service-account token list. Validate claim and request sizes and keep issuer fetching limited to discovery/JWKS endpoints with bounded redirects/timeouts.

**Scale/Scope**: Trust and credentials are scoped to one service account and organization. Policy matching may span enabled policies across accounts unless a service-account UID is supplied; choose greatest condition count then latest update time. Store every exchange, retain only the configured history bound (default 500), and surface workload attribution in request activity and audit records. Deliver the Grafana API, auth integration, manager UI, instance/org controls, setup guidance, and contract; downstream client integrations remain coordinated releases in their respective repositories.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only unfilled template placeholders, so it does not define ratified project principles or usable gates. Apply the concrete repository instructions supplied in `AGENTS.md`:

| Gate | Result | Evidence |
|---|---|---|
| Follow existing patterns | PASS | Keep service logic in Go domain packages, HTTP handlers in API packages, React UI in `public/app/features/serviceaccounts/`, and SQL changes in migrations. |
| Focused change | PASS | Add one workload-identity domain and integrate at the existing service-account/authn boundaries; no replacement of existing static token management. |
| Security | PASS | Use verified issuer keys and standard JWT time/audience checks, hash credential secrets, enforce account/org scope, bound external fetches and inputs, and gate exchange/configuration. |
| Test new functionality | PASS | Plan unit, database, API authorization, and frontend tests following repository conventions. |
| Separate frontend and backend release cadence | PASS | Keep backend and frontend implementation separable; API contract is the integration boundary. |
| Generated wiring/configuration | PASS | Update Wire sets and generate Go wiring; register feature toggle through the feature-toggle workflow. |

No constitution violation is identified. Re-evaluate after design: PASS, subject to retaining these boundaries and security controls.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── workload-identity-http.md
└── spec.md
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/
├── api/                         # Exchange and policy/history HTTP handlers
├── database/                    # SQL store for policies, credentials, and history
├── issuer/                      # Discovery, JWKS retrieval/cache, and JWT checks
├── manager/                     # Policy evaluation, matching, exchange, and history
├── models.go                    # Domain models and command/query types
└── service.go                   # Domain interface

pkg/services/authn/clients/
└── workload_identity.go         # Resolve workload credential into service-account identity

pkg/services/sqlstore/migrations/
└── workload_identity_mig.go     # Schema migration registration

pkg/server/bootstrap/wire/
└── sets.go                       # Dependency-injection registration

public/app/features/serviceaccounts/
└── workload-identity/            # Policy editor, issuer/claim check, and exchange history UI

conf/defaults.ini                 # Instance defaults and limits
docs/sources/administration/      # Setup and operator configuration guidance
```

**Structure Decision**: Use a new `pkg/services/workloadidentity/` domain to isolate federation, issuer traffic, credential issuance, and history from the existing static-token service at `pkg/services/serviceaccounts/`. Reuse service-account UID resolution and scoped access control in its API. Add a purpose-built `authn` client that yields the existing `TypeServiceAccount` identity shape and carries workload attribution; do not extend static-token rows or list endpoints. Place manager UI under the existing service-account feature. Register dependencies through Wire and store schemas through SQL store migrations. Client SDKs and platform integrations absent from this checkout consume the contract defined in this plan.

## Complexity Tracking

No constitution violations identified. The separate workload-identity domain is justified by the distinct trust-policy lifecycle, outbound issuer fetch/cache behavior, ephemeral credential validation, and exchange-history retention requirements.
