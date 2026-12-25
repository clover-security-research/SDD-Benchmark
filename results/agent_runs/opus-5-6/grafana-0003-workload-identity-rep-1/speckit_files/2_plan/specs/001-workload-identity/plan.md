# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

CI jobs and pods exchange their platform's OIDC token at `POST /api/workload-identity/token` for a short-lived `glwi_` token that acts as a Grafana service account. Service account managers describe trusted workloads in trust policies.

The approach:

- **Tokens** are ES256 JWTs signed with Grafana's existing signing-key service and checked without a database lookup per request.
- **Revocation** uses a counter on each policy and an in-memory snapshot that every server reloads every 15 seconds.
- **Roles**: every workload identity is bound to its token's role. The binding is part of cache keys and of the subject sent to authorization servers, so an older server denies the request instead of granting the stored role.
- **Issuer requests** go through a dedicated client that checks the address actually connected to.

## Technical Context

**Language/Version**: Go (version in `go.mod`; 1.27 toolchain here), TypeScript with React

**Primary Dependencies**: Already in the repository: `go-jose/v4`, `jmespath-community/go-jmespath`, `golang.org/x/time/rate`, `authlib`, `centrifuge`, Wire, OpenFeature; `@grafana/ui`, RTK Query, `react-hook-form`. Nothing new is added

**Storage**: Grafana's SQL database (SQLite, PostgreSQL, MySQL): two new tables and `kv_store` for the org switch

**Testing**: `go test` with `testing/synctest`, `TestIntegration*` on all databases, Jest with React Testing Library, Playwright

**Target Platform**: Grafana server, single or multiple instances, OSS and Enterprise; self-managed and Cloud

**Project Type**: Web application (Go backend, React frontend)

**Performance Goals**: At 2,000 requests per second, no more latency or database load than `glsa_` tokens (SC-004)

**Constraints**: Revocation within 60 seconds on every server; reject tokens after 5 minutes without fresh state; no token in logs or storage; feature off by default

**Scale/Scope**: 20 policies and 500 history entries per service account; 600 exchanges per minute per issuer and subject; 3 UI areas; 59 functional requirements

No item needs clarification. Decisions are in [research.md](./research.md).

## Constitution Check

_GATE: checked before Phase 0 and again after Phase 1._

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The rules in `AGENTS.md` are used instead.

| Gate                                                  | Before  | After design                                                                 |
| ----------------------------------------------------- | ------- | ---------------------------------------------------------------------------- |
| Follow existing patterns                              | Pass    | Pass: service package, Wire, `errutil`, legacy `/api`, existing signing keys |
| Tests for new behaviour, `synctest` instead of sleeps | Pass    | Pass: listed per phase and in the quickstart                                 |
| Focused changes, no over-engineering                  | Pass    | Pass, with the items under Complexity Tracking                               |
| Separate frontend and backend PRs                     | Pass    | Pass: see Delivery                                                           |
| Prevent injection, XSS and similar                    | Pass    | Pass: request forgery, log forging and disclosure covered in R8, R9 and R15  |
| Storage and API compatible in both directions         | At risk | Pass **with a release gate**: see Risks, item 1                              |
| Metrics follow `instrumentation.md`                   | Pass    | Pass: full names, fixed label values                                         |
| No links in code comments; human approval before push | Pass    | Pass                                                                         |

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── exchange-api.md
│   ├── management-api.md
│   └── configuration-and-telemetry.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/          # NEW
├── workloadidentity.go                 # Interfaces, AuditRecorder
├── models.go, errors.go
├── policy/                             # Validation, conditions, glob, shared issuers, role mapping
├── issuer/                             # Guarded HTTP client, discovery, key cache
├── token/                              # Issue and verify glwi_ tokens
├── revocation/                         # Snapshot and background reload
├── exchange/                           # Exchange flow, rate limits, history writer
├── workloadidentityimpl/               # Service, store, Wire provider
├── api/                                # Exchange and management handlers, Swagger
└── workloadidentitytest/               # Test issuer, fakes

pkg/services/sqlstore/migrations/workloadidentity/   # NEW: two tables
pkg/setting/setting_workload_identity.go             # NEW
pkg/tests/api/workloadidentity/                      # NEW: integration tests

# Changed: authentication
pkg/services/authn/clients/workload_identity.go      # NEW client
pkg/services/authn/clients/api_key.go                # Ignore glwi_
pkg/services/authn/identity.go, pkg/services/user/identity.go
pkg/services/authn/authnimpl/{service,registration}.go   # Final errors, ResolveIdentity, role hook
pkg/services/auth/idimpl/service.go                  # authenticatedBy for workload identities
pkg/services/grpcserver/interceptors/auth.go         # Refuse glwi_, stop logging tokens
pkg/services/live/, apps/live/pkg/pushws/            # Recheck open connections

# Changed: authorization
pkg/apimachinery/identity/                           # Bound role and subject encoding
pkg/services/authz/rolebound_client.go               # NEW decorator, used in rbac.go
pkg/services/authz/rbac/                             # Bound role in lookups and cache keys
pkg/services/authz/zanzana/server/user_permissions_principals.go
pkg/services/accesscontrol/acimpl/{service,legacy_check_request}.go
pkg/services/accesscontrol/ossaccesscontrol/service_account.go

# Changed: service accounts, logging, wiring
pkg/services/serviceaccounts/{models.go,manager/roles.go,database/store.go}
pkg/registry/apis/iam/legacy/                        # Revoke on disable, clean up on delete
pkg/services/org/orgimpl/store.go                    # Clean up on org delete
pkg/services/contexthandler/, pkg/middleware/loggermw/
pkg/services/featuremgmt/registry.go, conf/{defaults,sample}.ini
pkg/server/wire_core.go, pkg/server/wireext/oss.go, pkg/registry/backgroundsvcs/

# Frontend
public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx, ServiceAccountsListPage.tsx   # Tabs; org switch
└── workload-identity/                  # NEW: list, editor, presets, checks, exchanges, snippets
public/app/types/accessControl.ts
packages/grafana-api-clients/           # Regenerated
e2e-playwright/various-suite/workload-identity.spec.ts

# Documentation
docs/sources/administration/service-accounts/workload-identity.md
docs/sources/developer-resources/api-reference/http-api/api-legacy/
docs/sources/setup-grafana/configure-grafana/_index.md
```

**Structure Decision**: One new backend package tree with small subpackages, so that validation, issuer requests and token checks can be tested without a database. Changes to existing packages are limited to the places that authenticate, authorize, disable or delete a service account. `identity` holds the subject encoding because both callers and the authorization server need it. The frontend extends the current service account pages.

## Delivery

Backend and frontend go in separate PRs. Each step keeps the feature off and can be merged alone.

| #   | PR                                   | Contents                                                                                   | Requirements                                             |
| --- | ------------------------------------ | ------------------------------------------------------------------------------------------ | -------------------------------------------------------- |
| 1   | Backend: role binding                | Bound role in identities, cache keys, authorization server, Zanzana permissions, decorator | FR-013, FR-035                                           |
| 2   | Backend: foundation                  | Toggle, settings, migrations, actions, revocation counter on every disable and delete path | FR-054 to FR-058, FR-039, FR-041                         |
| 3   | Backend: policies and issuers        | Store, validation, guarded client, key cache, management API, checks                       | FR-001 to FR-021, FR-043 to FR-046                       |
| 4   | Backend: exchange and authentication | Token, exchange, limits, history, authentication client, snapshot, org binding, Live       | FR-022 to FR-042, FR-047 to FR-051                       |
| 5   | Backend: observability               | Request and exchange logs, audit interface, metrics, Swagger                               | FR-052, FR-053                                           |
| 6   | Frontend                             | Generated client, tabs, editor, checks, history, org switch, e2e                           | FR-004, FR-005, FR-015, FR-041, FR-043 to FR-047, FR-056 |
| 7   | Documentation                        | Setup guides, configuration, HTTP API, multi-server limits                                 | all                                                      |

PR 1 comes first because it has the longest rollout: separately deployed services need it before anyone turns the feature on. PRs 1 to 5 give User Stories 1, 2, 4, 5, 6 and 7 through the API; PR 6 completes User Story 3.

**Generated files**: `make gen-go`, `make gen-feature-toggles`, `make swagger-gen`, the API client generator, `make i18n-extract`, and the migration ID golden file.

## Testing Focus

These tests protect the guarantees that would be easiest to break:

1. **Role matrix**: Admin and Viewer tokens for one account, used at the same time, against every authorization path in [R4](./research.md#r4-enforcing-the-tokens-role-in-every-component-fr-035).
2. **Old server, new subject**: the previous authorization server behaviour denies a bound subject.
3. **Revocation**: each disable and delete path, two servers, and disable then enable between two polls.
4. **Request forgery**: redirects, `jwks_uri`, DNS that changes after the check, IPv6 forms, metadata addresses, proxies.
5. **Identical responses**: all cases in guarantee 1 of the exchange contract.
6. **Secrecy**: no token in any log, table or audit event.
7. **Upgrade and compatibility**: existing Edit and Admin grants gain the new actions; `glsa_` tokens, JWT sign-in and OAuth sign-in behave as before, with the feature on or off (FR-059).

## Risks

1. **Role escalation during a mixed-version rollout.** A separately deployed service without PR 1 would authorize a mapped Viewer token with the stored role. **Release gate**: do not enable the toggle in an environment until every service that makes authorization calls runs PR 1. Self-managed single-binary installations are not affected.
2. **Direct grants bypass the mapped role.** A Viewer token keeps permissions given to the account directly. If these include managing service accounts, the workload could create a permanent `glsa_` token, as such an account can today. The editor and documentation must say so (FR-015).
3. **PRD names not verified.** The PRD is not in the repository. Exchange parameters, metric names and preset details must be confirmed before external clients rely on them ([R18](./research.md#r18-points-to-check-against-the-prd)).
4. **Limits are per server.** The effective exchange rate limit grows with the number of servers.
5. **Issuer use can be probed.** A badly signed token reveals whether the instance uses an issuer at all, not by whom ([R8](./research.md#r8-verifying-the-presented-token)). Security review should accept or reject this.
6. **Zanzana.** Workload tokens are decided by RBAC. The feature is unavailable with `zanzanaNoLegacyClient`.
7. **Enterprise.** It needs an `AuditRecorder` binding in step with PR 5.

## Complexity Tracking

| Addition                              | Why Needed                                                                            | Simpler Alternative Rejected Because                                                                   |
| ------------------------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Role inside the authorization subject | Two tokens of one account can have different roles                                    | A new request field would be ignored by older servers, which would then grant the stored role          |
| Own issuer HTTP client                | Policy authors are not operators, so addresses are untrusted                          | The Git provisioning validator checks before connecting and lets broad ranges reach metadata addresses |
| Snapshot instead of a lookup          | FR-038 forbids an added lookup per request; FR-039 needs revocation within 60 seconds | Token contents alone cannot be revoked                                                                 |
| Own token verifier                    | Per-policy keys, required expiry, no HMAC                                             | The JWT sign-in verifier has one instance-wide key source and accepts HMAC                             |
