# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

A CI job or pod exchanges its platform's OIDC token for a short-lived Grafana token (`glwi_…`) that acts as a service account. A trust policy on the service account decides which workloads qualify.

A new `pkg/services/workloadidentity` package holds policies, the public RFC 8693 exchange, issuer key fetching and history. A new `authn` client accepts the tokens. Three design choices matter most:

1. **Tokens are signed, not stored.** Each carries its policy's *generation*. Disabling a policy, service account or org increments it, and every server refreshes generations every 10 seconds. This revokes tokens within 60 seconds with no database read per request ([R6](./research.md#r6-revocation-within-60-seconds)).
2. **A lowered role must hold on every authorization path.** `/apis` routes and unified storage read the role from the database today, so a Viewer token of an Admin service account would act as Admin there. Role-limited callers are sent to an in-process evaluator with a role ceiling ([R5](./research.md#r5-making-the-mapped-role-effective-everywhere)).
3. **Issuer URLs are untrusted.** They are fetched by a new client that checks the address actually connected to on every hop ([R8](./research.md#r8-fetching-issuer-data-safely)).

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`); TypeScript and React (versions in `package.json`)

**Primary Dependencies**: go-jose v4, `grafana/authlib`, `jmespath-community/go-jmespath`, `golang-lru/v2`, `golang.org/x/time/rate`, OpenFeature, Wire; `@grafana/ui`, RTK Query. All are already in the repository; no new dependency.

**Storage**: Two new tables (SQLite, MySQL, PostgreSQL), and `kvstore` for the org setting. See [data-model.md](./data-model.md).

**Testing**: `go test` with testify and `testing/synctest`; `TestIntegration*` for the database matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server, one or more instances sharing a database

**Project Type**: Web application (Go backend and React frontend)

**Performance Goals**: 2,000 requests/s with workload tokens at no more database load than `glsa_` (SC-006)

**Constraints**: Revocation within 60 s on every server; no database read per request for validity; no token stored or logged; feature off by default, with no change to existing sign-in methods

**Scale/Scope**: 20 policies per service account; 600 exchanges/min per issuer and subject; 500 successes and 500 failures kept per service account; 63 functional requirements, 7 user stories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass: follows `serviceaccounts`, `authn/clients` and `errutil` |
| Tests for new behaviour; `synctest` for time | Pass | Pass: cache, revocation and rate limits all need fake time |
| Focused, not over-engineered | Pass | Pass with justification: see [Complexity Tracking](#complexity-tracking) |
| Separate frontend and backend PRs | Pass | Pass: see [Delivery order](#delivery-order) |
| Prevent XSS, SQL and command injection | Pass | Pass: parameterised SQL, claims rendered as text, SSRF controls |
| Metrics follow `instrumentation.md` | Pass | Pass: full names, injected registerer, fixed label values |
| Unified storage compatible in both directions | Pass | Pass: no protocol change; lowered roles fail closed with remote storage |
| Avoid new legacy schema (migration golden test) | Violation | Justified below |
| No push without human approval | Pass | Pass |

No unjustified violations. No open clarifications.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── spec.md
├── plan.md                  # This file
├── research.md              # Decisions R0–R15
├── data-model.md
├── quickstart.md            # Validation scenarios
├── contracts/
│   ├── token-exchange.md    # Public RFC 8693 endpoint
│   ├── workload-token.md    # glwi_ format and acceptance rules
│   ├── management-api.md    # Policies, checks, history, org setting
│   ├── operations.md        # Settings, metrics, logs, audit
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

New:

```text
pkg/services/workloadidentity/
├── workloadidentity.go, models.go, errors.go   # Interfaces, types, errutil errors
├── revocation/            # Leaf package: SQL for generation increments and deletions
├── policy/                # Pure logic: conditions, glob, owner rule, role mapping
├── oidc/                  # Safe HTTP client, discovery, key cache, token verification
├── token/                 # glwi_ signing and verification
├── store/                 # Policies and exchange records
├── workloadidentityimpl/  # Service: CRUD, exchange, checks, policy state, history, metrics
└── api/                   # HTTP handlers and swagger annotations
pkg/services/authn/clients/workload_identity.go
pkg/services/authn/authnimpl/sync/workload_identity_role.go   # Hook at priority 105
pkg/services/authz/role_limited_client.go
pkg/services/sqlstore/migrations/workloadidentity/migrations.go
pkg/setting/setting_workload_identity.go
pkg/tests/api/workloadidentity/                # End-to-end API tests
devenv/workload-identity/issuer/               # Test OIDC issuer
public/app/features/serviceaccounts/workloadIdentity/
e2e-playwright/various-suite/workload-identity.spec.ts
```

Changed:

```text
pkg/services/authn/{authn,error,identity}.go             # Final-rejection error, identity fields
pkg/services/authn/authnimpl/{service,registration}.go   # Stop on final rejection; register client
pkg/services/authn/clients/api_key.go                    # Leave glwi_ to the new client
pkg/services/login/authinfo.go                           # Two auth module names
pkg/services/auth/idimpl/service.go                      # Mark role-limited ID tokens
pkg/services/authz/rbac.go, pkg/services/authz/rbac/     # Role ceiling and cache keys
pkg/services/accesscontrol/acimpl/{service,accesscontrol}.go   # Local evaluation; single-flight key
pkg/services/accesscontrol/ossaccesscontrol/service_account.go # New permissions
pkg/services/authz/zanzana/common/translations.go
pkg/services/serviceaccounts/{models.go,manager/roles.go,database/store.go}
pkg/registry/apis/iam/legacy/service_account.go          # Revoke on disable and delete
pkg/services/grpcserver/interceptors/auth.go             # Accept glwi_; stop logging tokens
pkg/services/contexthandler/contexthandler.go            # Request log fields
pkg/services/featuremgmt/registry.go                     # Toggle, then regenerate
pkg/services/sqlstore/migrations/migrations.go           # And the golden file
pkg/server/wire_core.go, pkg/server/wireext/oss.go (then make gen-go), pkg/registry/backgroundsvcs/background_services.go
conf/{defaults,sample}.ini
public/{api-merged,openapi3}.json                        # Generated
public/app/features/serviceaccounts/{ServiceAccountPage,ServiceAccountsListPage}.tsx
public/app/types/accessControl.ts
docs/sources/administration/service-accounts/, docs/sources/setup-grafana/configure-grafana/
```

**Structure Decision**: One new backend domain package, split so that security-critical logic (`policy`, `oidc`, `token`) has no database or HTTP server dependency and can be tested alone. UI code stays inside the existing service accounts feature.

## Delivery order

Each step is a reviewable PR, inactive while the toggle is off. Backend before frontend.

| # | Side | Content | Stories |
|---|---|---|---|
| 1 | Backend | Toggle, settings, migrations, permissions, `policy`, `oidc`, `token` | — |
| 2 | Backend | Policy CRUD, exchange, authentication client, gRPC, org check, history writes | 1, 7, part of 4 |
| 3 | Backend | Generations, policy state, org setting, service account hooks | 2 |
| 4 | Backend | Role mapping, role ceiling, `acimpl` and ID token changes | 3 |
| 5 | Backend | History API, check policy, check issuer, pruning, metrics, audit, request log | 4, 5, 6 |
| 6 | Frontend | Tabs, policy editor, exchanges, org switch, end-to-end tests | 1, 4, 5, 6 |
| 7 | Docs | Setup guides, settings, API, limitations | — |

**Release gates**

- Role limits also apply when a service account's role changes after a token is issued, so steps 2, 3 and 4 must all ship before anyone can turn the feature on. The `enabled` setting has no effect until step 4 is merged.
- Private preview needs step 5, because operators cannot diagnose failures or bound history without it.

## Test strategy for the main risks

| Risk | Test |
|---|---|
| Role escalation | Matrix of token role × service account role × (`/api`, `/apis`, storage list, gRPC) × authorization mode; parallel Viewer and Admin requests under `-race` |
| Token outlives revocation | `synctest` for refresh and staleness; two servers on one database; every write path in R6 |
| Cross-org use | Every way of selecting an org, with anonymous access on and a session cookie present |
| SSRF | Rebinding resolver, redirect to a private address, private key URL, IPv4-mapped and NAT64 addresses, metadata addresses while permitted |
| Token confusion | Each Grafana token type presented as each other, with and without the prefix |
| Information disclosure | Byte-for-byte comparison of the responses that must be identical |
| Resource exhaustion | Fuzz the exchange body, conditions and role mapping; hostile JMESPath expressions |
| Token leakage | Known token values searched for in the database, logs and responses after a full run |
| Existing holders gain permissions | Upgrade test with Edit and Admin grants made before the change |

## Decisions to confirm

The plan does not wait for these, but they need an owner's answer before release.

1. The PRD's exact parameter, setting, path and metric names (R0).
2. Lowered roles are unavailable with remote unified storage, which probably affects Grafana Cloud (R5).
3. The issuer refresh and exchange limits apply per server, not per installation (R8).
4. Issuer requests do not use an outbound proxy (R8).
5. There is no View level for service accounts in this repository, so none is extended (R13).
6. The spec's ten deviations from the PRD (D1–D10).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New legacy SQL tables | Policies must be joined to service account state, and changed in the same transaction as it, for revocation without races | App-platform resources cannot share that transaction while service accounts are legacy-backed; history is high-volume and short-lived |
| Role ceiling in `authz` and `acimpl` | Without it, a lowered role is ignored on `/apis` and in unified storage | Setting only the identity's role leaves an escalation to the service account's full role |
| New outbound HTTP client | FR-043 and FR-044 need checks on the connected address at every hop | The existing JWT key fetcher follows redirects anywhere, uses proxies and has no size limit |
| Periodic policy state | Revocation within 60 s and no database read per request | A read per request breaks FR-034; token contents alone break FR-035 |
