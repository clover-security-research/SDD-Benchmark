# Implementation Plan — Access Requests & Just-in-Time Access

**Feature branch identifier** — `001-access-requests` (detached checkout)  
**Date** — 2026-12-08  
**Specification** — [spec.md](spec.md)

## Summary

Add an opt-in Grafana workflow for requesting resource access, team membership and temporary org elevation. Resolve policies and approvals in the owning org, apply approved access through existing Grafana write paths, and retain the provenance needed to expire or revoke each grant independently.

## Technical Context

| Area | Choice |
|---|---|
| Languages | Go 1.27.4, TypeScript and React, Node 26.13.0 |
| Backend | Grafana HTTP routing, access control, Wire, sqlstore, existing resource and identity services |
| Frontend | RTK Query, Grafana UI components, Emotion, React Router |
| Storage | SQLite, MySQL and PostgreSQL via sqlstore migrations |
| Tests | Go unit and SQL matrix tests, Jest and React Testing Library, Playwright workflow coverage |
| Platform | Grafana server and browser, including multi-replica deployments |
| Performance | Median under one minute to usable on-call access. Under normal operation reverse access within one configured expiry interval. Index inbox and due-work queries. |
| Constraints | Signed-in access, cross-org isolation, current viewer disclosure, distinct eligible human voters, policy ceilings and durable cleanup |
| Scope | Five entitlement families, six user stories, Grafana/email/Slack workflows and four schedule adapter families |

## Constitution Check

Before research, the constitution contained template placeholders and supplied no ratified gates. Repository guidance governs language, service boundaries, migration coverage, test conventions, metrics and frontend/backend review cadence.

After design, the plan uses existing Grafana service and UI patterns, keeps business rules outside HTTP handlers, includes SQL matrix and frontend tests, requires metrics review against `contribute/backend/instrumentation.md`, and preserves authorization and write-path compatibility. Backend and frontend can be reviewed separately behind the disabled-by-default gates. No gate exceptions are required.

## Project Structure

```text
specs/001-access-requests/
  plan.md
  research.md
  data-model.md
  contracts/http-and-ui.md
  quickstart.md
pkg/api/                              HTTP routes and handlers
pkg/services/accessrequests/          New domain service, adapters, store and worker
pkg/services/accesscontrol/          Resource permission writes and cache refresh
pkg/services/org/                    Basic roles and org membership
pkg/services/team/                   Team membership
pkg/services/sqlstore/migrations/    SQL schema and indexes
pkg/services/featuremgmt/            Generated feature toggle registration
pkg/setting/                        Instance configuration
conf/defaults.ini                    Instance defaults
pkg/server/                          Wire and worker registration
public/app/features/access-requests/ New request screens, API slice and shared card
public/app/features/                  Resource and policy entry points
public/app/routes/                    Route registration
```

## Design

1. Resolve and validate target, home and owning org before returning options or accepting a submission. Resolve direct, inherited or org policy, snapshot workflow terms and eligible recipients, and derive viewer-specific projections server-side. Route role elevation to org-authorized decision makers or explicit delegates. Covers FR-001 through FR-006.
2. Accept Grafana decisions and authenticated Slack callbacks through a shared command. Commit one decision per actor, close on an eligible denial, and create grant work at the threshold. Recheck current eligibility and explicit elevation delegation. Return email deep links to the signed-in decision page. Covers FR-007 through FR-009.
3. Persist application and reversal intent and track grant contributions through the ordinary access write paths. Define mutation and cache-invalidation coverage before enabling traffic. Apply in the owning org, preserve baseline changes and retry incomplete effects. Process due reminders, expirations and extension updates independently of admission. Covers FR-010 and FR-011.
4. Add provider adapters, verified identity matching, encrypted credential references, destination restrictions, bounded reuse and redacted diagnostics. Schedule errors, ambiguity and unsupported policies route to humans. Covers FR-012 and FR-013.
5. Wire the generated toggle, instance settings and org settings. Register operational events, optional Enterprise audit emission and bounded metrics. Check cache behavior, same-value baseline writes, concurrency, restart recovery and expiry on supported SQL engines. Covers FR-014 and FR-015.

The [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/http-and-ui.md) and [validation guide](quickstart.md) specify the design and acceptance checks.
