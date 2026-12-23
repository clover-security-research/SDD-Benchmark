# Implementation Plan: Workload Identity for Service Accounts

**Branch**: `001-workload-identity` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

Add OIDC workload identity exchange to Grafana service accounts. A disabled-by-default instance feature gate and per-organization setting protect the new capability. Service-account managers configure issuer-bound policies, claim conditions, role mappings, and maximum lifetimes through the existing service account API and detail page. An unauthenticated exchange endpoint validates an external OIDC identity, selects the most specific matching policy, and returns a short-lived Grafana-signed bearer credential. A dedicated authn client maps that credential to the existing service-account identity and request authorization path. Persist policies and bounded exchange history alongside the existing service-account service; encrypt the presented identity token because the history contract allows managers to inspect and re-check it. See [research.md](research.md) for design decisions and alternatives.

## Technical Context

**Language/Version**: Go 1.27.4 for backend; TypeScript/React in the Grafana frontend (Node.js engine range `>=22 <27`).

**Primary Dependencies**: Existing service-account service, API and access-control middleware; Grafana authn and signing-key services; `github.com/go-jose/go-jose/v4` for JWT/JWS handling; Grafana Secrets Manager encryption contracts for sensitive stored values; existing React, Redux Toolkit, and Grafana UI packages.

**Storage**: Grafana SQL store for trust policies, organization enablement and exchange records. Encrypt presented identity tokens and manager-supplied signing keys with Grafana Secrets Manager’s encryption manager, scoped by organization. Grafana’s signing-key service holds workload credential signing keys; no credential secret is persisted as a service-account token.

**Testing**: Go unit and SQL integration tests following service-account/migration conventions; React Testing Library tests for the service-account detail experience; API contract and end-to-end exchange scenarios in [quickstart.md](quickstart.md).

**Target Platform**: Grafana OSS, Enterprise and Grafana Cloud server deployments, gated off by default at the instance level and additionally controllable per organization.

**Project Type**: Existing Go web service and TypeScript/React monorepo.

**Performance Goals**: Preserve the spec’s target of 2,000 Grafana requests per second without measurable request latency regression for workload credentials compared with equivalent service-account credentials. Apply the default exchange limit of 600 exchanges per minute per issuer and subject.

**Constraints**: Exchange must not require an authenticated Grafana session. Enforce policy, audience, signature, time (at most 60 seconds leeway), role and organization boundaries. Limit each service account to 20 policies and retain only its newest 500 exchange records. Issuer discovery and JWKS retrieval must be bounded and protected against unsafe redirects and resource exhaustion; private OIDC issuers remain supported. Never log bearer tokens or raw presented identity tokens.

**Scale/Scope**: Add trust policy CRUD, issuer and policy checks, exchange, history, org-level disablement, and setup documentation in the existing service-account domain. The Grafana Terraform provider, grafanactl, Kubernetes operator and Grafana Alloy are maintained outside this checkout; this repository defines their stable exchange/API contract and documents supported setup flows, while client-code changes remain in their owning repositories.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template, so it defines no ratified project principles or gates. Apply the repository’s `AGENTS.md` guidance as the effective project constraints:

- **Existing patterns**: Pass. Extend the existing service-account package, authn client registry, access-control checks, API annotations, SQL migration framework, and service-account UI.
- **Focused change**: Pass with justified schema additions. Policies and exchange history belong to service accounts and require durable org-scoped storage; they do not justify a new service or frontend application.
- **Security**: Pass subject to design gates. Verify signed OIDC tokens before claim evaluation; constrain discovery and key refresh; encrypt retained presented tokens; keep workload credentials separate from individually managed service-account tokens; preserve organization scoping.
- **Tests for new behavior**: Pass. Add unit, SQL-backed integration, API and frontend tests with the implementation. No tests are run during this planning step.
- **Compatibility**: Pass. Keep existing static service-account token behavior and API contracts intact; workload credentials resolve through the normal authorization path.

No constitution violations are identified. Re-check after design artifacts below.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── openapi.yaml
```

### Source Code (repository root)

```text
pkg/services/serviceaccounts/
├── workloadidentity/                 # policy, exchange, matching and history service
│   ├── models.go
│   ├── service.go
│   └── database/
├── api/
│   └── workload_identity.go          # permission-checked management/check/history routes
└── database/                         # deletion cleanup integration for new owned rows

pkg/services/authn/
├── authnimpl/registration.go          # register the workload credential authn client
├── clients/workload_identity.go       # verify Grafana-issued workload credentials
└── identity.go                         # carry validated workload attribution to request records

pkg/services/sqlstore/migrations/
└── workload_identity_mig.go          # append-only tables and indexes

pkg/services/featuremgmt/
└── registry.go                        # instance feature flag source definition

public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx             # trust policy and exchange-history sections
├── components/
└── state/                             # service-account workload identity API calls

docs/sources/administration/service-accounts/
└── workload-identity.md               # policy setup, exchange and troubleshooting
```

The actual implementation should follow nearby filenames and constructor/wiring conventions. Routes and responses must also be represented by Go Swagger annotations so generated OpenAPI remains authoritative. Changes to client implementations in other repositories are outside this plan’s source tree.

**Structure Decision**: Extend Grafana’s existing backend service-account domain and frontend feature. Keep OIDC verification and matching testable behind service interfaces, add a focused SQL store and authn client, and reuse existing permissions and request authorization. This avoids a parallel identity system while separating public token exchange from authenticated policy administration.

## Complexity Tracking

No constitution gates fail and no extra project or independently deployable service is proposed. The dedicated tables and authn client are required for per-account policy ownership, history retention, and bearer credential validation.
