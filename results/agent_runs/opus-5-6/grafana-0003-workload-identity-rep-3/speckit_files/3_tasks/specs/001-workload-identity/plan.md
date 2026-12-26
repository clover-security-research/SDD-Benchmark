# Implementation Plan: Workload Identity for Service Accounts ("Keyless CI")

**Branch**: `001-workload-identity` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity/spec.md`

## Summary

Service account managers define trust policies saying which CI jobs or pods may act as a service account. A workload exchanges its OIDC token at `POST /api/workload-identity/token` for a short-lived `glwi_` token.

- **Service**: a new Go service, `pkg/services/workloadidentity/`, owns policies, issuer key fetching, matching, exchange and history.
- **Token**: a signed ES256 JWT using Grafana's existing key store, so using it needs no per-request lookup.
- **Cut-off**: each server caches policy state for at most 45 seconds and refuses tokens it cannot confirm.
- **Interface**: tabs on the existing service account page.

**The main risk is role separation (FR-016, FR-017).** Several authorization paths recalculate permissions from the service account's UID and ignore the role on the request. Without changes there, a "Viewer" token would have the service account's full access through `/apis`, plugin callbacks and remote authorization. [Research R6](./research.md#r6-enforcing-role-only-access-on-every-authorization-path-highest-risk) lists every path and a design in which older servers deny rather than allow. Prove this first.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6 and React 19

**Primary Dependencies**: Existing only: Wire, xorm migrator, `go-jose/v4`, `go-jmespath`, `authlib`, `golang.org/x/time/rate`, `golang-lru/v2`; Redux Toolkit Query, `@grafana/ui`, Emotion. No new modules.

**Storage**: Grafana's SQL database (SQLite, MySQL, Postgres). Three new tables and one permission migration ([data-model.md](./data-model.md))

**Testing**: `go test` with `testing/synctest` for time-based behaviour, `TestIntegration*` for the database matrix, Jest with React Testing Library, Playwright

**Target Platform**: Grafana server (`13.4.0-pre`), single or multi-server, with in-process or separately deployed authorization and unified storage

**Project Type**: Web application (Go backend, React frontend) in the existing monorepo

**Performance Goals**: 2,000 requests per second with workload tokens and no more database work than service account tokens (SC-005)

**Constraints**: Cut-off within 60 seconds on every server; no lookup per request; issuer requests limited to 10 seconds and 1 MiB; mixed server versions must fail closed; no tokens stored or logged

**Scale/Scope**: 20 policies and 500 history entries per service account; 55 functional requirements; two UI tabs, one editor and one org switch

No NEEDS CLARIFICATION items remain. Two inputs could not be checked because the PRD is not in the repository: request fields (§8.2) and metric names (§12). Proposed values are marked in the contracts.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and defines no gates. The rules in `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Follow existing patterns; logic in `pkg/services/<domain>` | Pass | Pass: new domain service, thin handlers, legacy REST beside service accounts |
| Tests for new behaviour; `synctest`, no sleeps | Pass | Pass: see [Testing](#testing) |
| Focused changes | Pass, with risk | Justified: authorization changes are wide but required, see [Complexity Tracking](#complexity-tracking) |
| Separate frontend and backend PRs | Pass | Pass: see [Delivery](#delivery) |
| Prevent XSS, SQL and command injection | Pass | Pass: bound parameters, claims rendered as text, address-checked issuer requests |
| Metrics conventions and bounded labels | Pass | Pass: [operations.md](./contracts/operations.md#metrics) |
| Unified storage works in mixed versions | Pass, with risk | Pass: server support ships first; older servers deny |
| Migrations tested on all databases | Pass | Pass: planned in PR 1 |
| Comments explain why; no links | Pass | Applies during implementation |
| Human approval before `git push` | Pass | Applies during implementation; nothing pushed |

**Result**: no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1–R17
├── data-model.md        # Tables, rules, retention, permission migration
├── quickstart.md        # End-to-end validation
├── contracts/
│   ├── token-exchange.md
│   ├── management-api.md
│   ├── workload-token.md
│   ├── operations.md    # Settings, logs, events, metrics
│   └── ui.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/workloadidentity/            # NEW
├── models.go, errors.go                  # Types, interface, errutil errors
├── api/                                  # Routes, form parsing, Swagger annotations
├── workloadidentityimpl/                 # Policies, exchange, history, checks, state cache
├── database/                             # SQL store
├── issuer/                               # Discovery, keys, address-checked dialer
├── matching/                             # Conditions, owner pinning, role mapping
├── token/                                # Sign and verify glwi_ tokens
└── workloadidentitytest/                 # Fakes and test issuer

pkg/apimachinery/identity/                # Role restriction and restricted-subject helper
pkg/services/authn/                       # Identity field, auth module constant
├── clients/workload_identity.go          # NEW client
├── clients/api_key.go, clients/ext_jwt.go
└── authnimpl/{registration,service}.go, authnimpl/sync/{user,rbac}_sync.go
pkg/services/user/identity.go             # Restriction and cache key
pkg/services/auth/idimpl/                 # Restricted identifier in ID tokens
pkg/services/accesscontrol/               # middleware, accesscontrol.go
├── acimpl/{service,accesscontrol}.go     # Role-only permissions and evaluation
└── ossaccesscontrol/service_account.go   # New actions in Edit and Admin
pkg/services/authz/                       # Client wrapper
├── rbac/                                 # Resolve restricted subject
└── zanzana/server/                       # Basic-role tuple for restricted subject
pkg/storage/unified/resource/             # Normalise UID; gRPC metadata
pkg/services/serviceaccounts/             # Actions, fixed roles, deletion
pkg/registry/apis/iam/legacy/             # Second deletion path
pkg/services/org/orgimpl/                 # Org deletion
pkg/services/cleanup/                     # Orphan cleanup
pkg/services/contexthandler/, pkg/middleware/loggermw/   # Attribution in request log
pkg/services/sqlstore/migrations/         # Tables, permission migration, golden file
pkg/services/featuremgmt/registry.go      # workloadIdentity toggle
pkg/setting/, conf/{defaults,sample}.ini
pkg/events/, pkg/server/                  # Audit events; Wire
pkg/tests/api/workloadidentity/           # NEW integration tests

packages/grafana-api-clients/             # Regenerated legacy client
public/app/features/serviceaccounts/
├── ServiceAccountPage.tsx, ServiceAccountsListPage.tsx
└── workloadIdentity/                     # NEW tabs, editor, checks, org switch
public/app/types/accessControl.ts
e2e-playwright/                           # One policy-editor journey

docs/sources/administration/service-accounts/        # Guide and limits
docs/sources/developer-resources/api-reference/      # HTTP API
docs/sources/administration/roles-and-permissions/   # New actions
docs/sources/setup-grafana/configure-grafana/        # Settings
.github/CODEOWNERS                        # Entry for the new package
```

**Structure Decision**: Extend the existing monorepo. New logic sits in one service package; changes elsewhere are integration points. Frontend work stays in the existing service accounts feature folder.

## Design Overview

**Exchange**: limit by source → parse → check the issuer is used by an enabled policy → verify signature → check times → limit by issuer and subject → match policies → map role → record → sign and return. See [token-exchange.md](./contracts/token-exchange.md).

**Request with a workload token**: verify locally → compare org → check cached policy state → load the service account (existing 5-second cache) → apply effective role → continue through the normal hooks. See [workload-token.md](./contracts/workload-token.md).

**Requirement coverage**

| Requirements | Design |
|---|---|
| FR-001–012 Policies | [Data model](./data-model.md#trust-policy-workload_identity_policy), [R8](./research.md#r8-shared-issuers-and-owner-pinning), [R9](./research.md#r9-condition-matching) |
| FR-013–017 Roles | [R5](./research.md#r5-which-role-a-token-carries), [R6](./research.md#r6-enforcing-role-only-access-on-every-authorization-path-highest-risk), [R10](./research.md#r10-role-mapping) |
| FR-018–028 Exchange and failures | [Token exchange](./contracts/token-exchange.md), [R7](./research.md#r7-matching-a-presented-token) |
| FR-029–033 Issuer requests | [R11](./research.md#r11-issuer-requests) |
| FR-034–038 Using tokens | [Workload token](./contracts/workload-token.md), [R2](./research.md#r2-workload-token-format), [R3](./research.md#r3-authenticating-requests) |
| FR-039–041 Cut-off | [R4](./research.md#r4-cut-off-within-60-seconds-without-per-request-lookups) |
| FR-042–046 History and checks | [Exchange record](./data-model.md#exchange-record-workload_identity_exchange), [R13](./research.md#r13-history), [Management API](./contracts/management-api.md) |
| FR-047–050 Permissions and administration | [R14](./research.md#r14-permissions-and-upgrade), [Operations](./contracts/operations.md) |
| FR-051–055 Limits, logs, metrics | [R12](./research.md#r12-limits), [R16](./research.md#r16-logs-audit-and-metrics), [Operations](./contracts/operations.md) |

SC-009 and SC-010 are measured after launch and depend on work outside this repository.

## Delivery

Each PR is safe to merge alone, and the feature stays off until the toggle is enabled.

| PR | Content | Depends on |
|---|---|---|
| 1 | Toggle, settings, tables, new actions, permission migration, deletion cleanup | – |
| 2 | RBAC and Zanzana servers understand restricted subjects | – |
| 3 | Unified storage server normalises restricted subjects | – |
| 4 | Role restriction on identities, caches, local checks, authorization clients, gRPC metadata, ID tokens; test matrix | 2 and 3 **released** where servers are deployed separately |
| 5 | Issuer client, matching, role mapping, token signing, authn client, exchange endpoint, cut-off, limits, history writes, logs, metrics | 1, 4 |
| 6 | Management API, checks, history reads, org setting, Swagger, events | 5 |
| 7 | Frontend: policies, checks, history, org switch | 6 |
| 8 | Documentation | 6, 7 |

PR 5 may be split further by package. **Rollout rule**: enable the toggle only after every Grafana, authorization and storage server is upgraded. Turn it off before a downgrade.

## Testing

- **Role separation (release blocker)**: restricted and unrestricted tokens for one account, alternating to expose shared caches, across legacy REST, `/apis`, plugin callbacks, cross-org helpers, local RBAC, RBAC server and Zanzana, plus an older server that does not know restricted subjects.
- **Tokens**: substitute ID tokens, plugin tokens, other instances' tokens, wrong `typ`, algorithm or key, and attribution named like identity claims.
- **Cut-off**: `synctest` for state age, slow and failing database refresh, two servers, and epoch races with an exchange in progress.
- **Issuer client**: DNS answers that change between lookups, redirects, IPv4-mapped and NAT64 addresses, slow, huge or malformed responses, key rotation and outages.
- **Disclosure**: compare response bodies for every case in FR-026; search database, history and logs for tokens.
- **Matching and mapping**: tables for owner pinning, claim types, globs and expressions; fuzz tests for glob and form parsing.
- **Database**: migrations and retention on all three databases; parallel creation at the 20-policy limit.
- **Frontend**: presets, warnings, permission states, failure display. One Playwright journey.

## Risks and accepted limits

| Item | Handling |
|---|---|
| An authorization path missed in R6 gives a Viewer token full access | Test matrix; security review of PR 4; restricted subject fails closed remotely |
| Enterprise access control is not visible here | Role-only requester has no unique ID; Enterprise owners must run the matrix before enabling |
| PRD request fields and metric names unknown | Marked in contracts; confirm before PR 5 merges |
| Limits are per server | Documented; may need a gateway limit for large installations |
| No proxy for issuer requests | Documented; pasted keys work without outbound access |
| Up to 10-minute plugin ID tokens and open Live or watch connections outlast cut-off | Same as `glsa_` today; documented. **Confirm this is acceptable under FR-039** |
| Refused token may continue as anonymous when anonymous access is on | Same as `glsa_` today; documented |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Changes across authentication, access control, authorization servers and unified storage | FR-016 and FR-017 apply to every API path, and several rebuild permissions from the UID | Setting only the role on the identity leaves full access through `/apis`, plugin callbacks and remote checks |
| Role encoded in the authorization subject | Older servers must deny, and remote caches must separate roles | A new protocol field is ignored by older servers, which would then grant full access |
| Own OIDC discovery client | FR-029–031 need address checks at connection time and specific refresh rules | Existing clients validate before connecting or do not restrict addresses |
| Separate epochs and state cache | FR-038, FR-039 and FR-041 together rule out both plain signed tokens and per-request lookups | Checking only signature and expiry leaves tokens usable for up to 12 hours |
