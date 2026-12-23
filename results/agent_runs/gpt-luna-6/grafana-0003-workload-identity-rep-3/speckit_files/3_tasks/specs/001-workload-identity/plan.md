# Implementation Plan: Workload Identity for Service Accounts

**Branch**: `001-workload-identity` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

Allow a CI job or Kubernetes workload to exchange a signed OIDC identity token for a short-lived Grafana credential scoped to one service account, organization, and effective role. Add trust-policy and exchange-history management to the existing service-account experience; verify external tokens with issuer discovery and cached signing keys; persist workload credentials separately from managed service-account tokens so the `glwi_` credentials can carry a policy-selected role and remain out of the ordinary token list. See [research.md](research.md) for the decisions and alternatives.

## Technical Context

**Language/Version**: Go 1.27.4 for backend services; TypeScript/React for the service-account interface; Node.js package engine range `>=22 <27`.

**Primary Dependencies**: Grafana service-account manager, SQL store and migrations, access control middleware, authn clients and `authn.Identity`, Grafana secrets service, feature management, Prometheus metrics, `go-jose/v4` already present in the root Go module, React, Redux Toolkit, and `getBackendSrv()`.

**Storage**: SQL tables for organization enablement, trust policies, workload credentials, and exchange history. Store credential digests rather than plaintext workload credentials. Encrypt retained external identity tokens with Grafana's secrets service. Bound history to the latest 500 records per service account. Use Grafana's shared cache abstraction for issuer metadata/JWKS and distributed rate-limit state where supported.

**Testing**: Go unit tests with SQLite for policy evaluation, token verification, service behavior, and persistence; `TestIntegration*` coverage for SQL backend compatibility; authn and API integration tests; React Testing Library/Jest tests for service-account policy and history flows. Validation commands are listed in [quickstart.md](quickstart.md).

**Target Platform**: Grafana server across supported SQL dialects and deployment modes, the browser-based service-account page, and external OIDC clients making HTTPS requests to Grafana.

**Project Type**: Grafana monorepo web application with Go backend, TypeScript/React frontend, SQL persistence, and external HTTP interfaces.

**Performance Goals**: At 2,000 workload exchanges per second, p95 request completion time with workload credentials must be no more than 10% above existing service-account token authentication. Keep issuer discovery and key retrieval off the steady-state exchange path through a 15-minute cache.

**Constraints**: Disabled by default at instance scope; organization-level disablement is also enforced. Maximum 20 policies per service account; 500 visible history entries per service account; 12-hour default instance lifetime ceiling; 1-hour default policy lifetime; 60-second maximum clock skew; 600 exchanges per issuer/subject per minute; unknown-key refresh no more than once per issuer per 30 seconds. OIDC requests must be bounded and safe for configured public and private issuers. Never log bearer tokens or raw identity claims. Metrics labels must remain low-cardinality and exclude issuer URLs, subjects, organization IDs, and credentials.

**Scale/Scope**: One Grafana instance and its organizations, service accounts, policies, and workload exchanges. The specified traffic target is 2,000 exchanges/second. Client integrations span GitHub Actions, GitLab CI, Terraform, grafanactl, Grafana Operator, and Alloy; changes for products maintained in separate repositories require coordinated follow-up work there.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template and defines no project principles or gates. The design follows the repository's applicable `AGENTS.md` rules: reuse surrounding Grafana patterns, keep business logic in services, use SQL migrations and Wire DI for backend dependencies, protect external input and credentials, and follow the backend metric cardinality guidance. No constitution gate violations identified.

**Post-design re-check**: PASS. Phase 1 retains the same boundaries and adds explicit credential redaction, encrypted retained identity tokens, per-service-account authorization, and low-cardinality metrics. No additional constitution violations identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── workload-identity.openapi.yaml
```

### Source Code (repository root)

```text
pkg/services/serviceaccounts/
├── api/                         # Trust-policy, check, history, and org-setting handlers/routes
├── database/                    # SQL store for policies, workload credentials, and history
├── manager/                     # Existing service-account management; authorize and cascade
└── workloadidentity/            # Exchange, OIDC validation, policy evaluator, cache and limiter

pkg/services/authn/
└── clients/workload_identity.go  # Authenticate glwi_ credentials and set effective role

pkg/services/sqlstore/migrations/ # Tables, indexes, and cleanup registration
pkg/services/featuremgmt/         # Generated instance feature toggle, if required for rollout
pkg/setting/                      # Instance enablement and operational limits
pkg/server/bootstrap/wire/        # Dependency injection for service, authn client, and API

public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx        # Trust-policy and exchange-history sections
├── components/                   # Editor, issuer/policy check, and history views
└── state/                        # Backend request state and actions

apps/iam/kinds/                   # Only if the chosen management API is later moved to app-platform CUE resources
```

**Structure Decision**: Keep management in the existing service-account domain because the service-account API, resource Admin permission/action set, access-control scopes, and page already provide the correct ownership and authorization boundary. Use service-account Read for inspection and a dedicated workload-identity write action registered only for service-account Admin (or org Admin) for mutations and checks; general service-account Write is broader than FR-019 permits. Put the workload exchange and policy evaluation in a focused `workloadidentity` service package. Add an authn client dedicated to `glwi_` and a separate SQL credential table; do not model these grants as ordinary `api_key` service-account tokens because ordinary auth derives role from the service-account user and ordinary token APIs expose those rows. Use Grafana SQL migration, secrets, cache, and dependency-injection conventions. Do not create IAM CUE resources in this plan; the existing manager UX uses the legacy service-account page and API.

## Complexity Tracking

No constitution violations require justification.
