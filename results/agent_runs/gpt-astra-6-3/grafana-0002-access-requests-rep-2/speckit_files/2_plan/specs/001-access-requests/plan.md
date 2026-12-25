# Implementation Plan: Access Requests and Just-in-Time Access

**Branch** `001-access-requests` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [IAM-2210](spec.md)

## Summary

Build a Go service for owner-routed requests, independent decisions and time-limited ordinary access. A shared React card follows the user from a blocked link to the decision history. Persist approval separately from verified application so a delayed grant never appears usable.

## Technical Context

- **Language and dependencies** Go 1.27.4, Wire, Grafana SQL store, managed permissions, org and team services, secrets, SMTP, alerting contact points, Prometheus. TypeScript 6, React 19.2.8, RTK Query, Grafana UI, Emotion and i18n.
- **Platform and scope** Grafana web application, OSS and Enterprise, single or multiple replicas, SQLite, MySQL and PostgreSQL. Five target kinds, one or two human approvals or confirmed duty. Paginate inboxes and index due work. No traffic estimate assumed.
- **Performance** Start application immediately on settlement. Budget five seconds for schedule checks and poll waiting pages every five seconds while visible. Target usable on-call access under one minute. Schedule removal by deadline with a 60-second default recovery sweep and bounded concurrent workers.
- **Testing** Go unit tests with synctest, SQL matrix integration tests, Jest and React Testing Library, Playwright and provider fixtures. See [validation](quickstart.md).

## Constitution Check

Before research, pass. The constitution contains only unfilled placeholders. Apply AGENTS.md for service boundaries, security, tests, generation and separate backend and frontend reviews. After design, pass. Existing workspaces suffice, privileged operations remain server-side and validation covers provider failures and independent changes. No exceptions.

## Project Structure

### Documentation (this feature)

Under specs/001-access-requests/ retain [spec.md](spec.md), plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/access-requests.md](contracts/access-requests.md) and [quickstart.md](quickstart.md).

### Source code (repository root)

| Location | Responsibility |
| --- | --- |
| pkg/services/accessrequests/ | Domain, SQL store, policy resolution, providers, application and background workers, colocated tests |
| pkg/api/ and pkg/server/wire.go | Thin HTTP handlers, routes, DI and background registration |
| pkg/services/sqlstore/migrations/ | Additive tables and indexes |
| pkg/services/accesscontrol/, pkg/services/org/, pkg/services/team/ | Authoritative writes, provenance and cache invalidation |
| pkg/setting/, conf/defaults.ini, pkg/services/featuremgmt/ | Operator settings and accessRequests toggle |
| public/app/features/accessRequests/ and public/app/routes/routes.tsx | Shared card, queries, pages, notices, policy forms and signed-in routes |
| public/app/features/{dashboard,dashboard-scene,browse-dashboards,teams,datasources}/ | Blocked links, menu and settings integration |

## Phase 0 and Phase 1 design

[Research](research.md) resolves provider, consistency and trust choices. Implement the [model](data-model.md) behind the [contract](contracts/access-requests.md) in two independently deployable changes.

1. Backend first. Resolve canonical targets in the owning org before reading policy. Traverse folder ancestors with cycle detection. Use the closest complete rule, then org defaults, then supported timed kinds for one hour capped by instance limits. Enforce operator and org gates before local rules. Revalidate on every application attempt. Route all channels through one settlement transaction and enqueue application, notices and audit together.
2. Register workers independently of intake flags. Disablement stops new applications and extensions, retains read and revoke routes and drains cleanup. Deploy cleanup-capable binaries everywhere before enabling. Roll back by disabling intake and confirming timed cleanup before removing workers.
3. Frontend separately. Intercept denied links before management route guards and Connections redirects while preserving normal resource guards. Integrate DashboardPageError.tsx, BrowseDashboardsPage.tsx, TeamPages.tsx, EditDataSource.tsx and DashboardControlsMenu.tsx. Render only server-projected fields. Clear cached projections on identity or org changes. Hide entry points when capabilities are absent.

Register metrics once via injected registry following contribute/backend/instrumentation.md. Count transitions by kind and state, observe submission-to-decision seconds by channel, gauge active grants from SQL without summing replicas, and count lookup failures by provider enum. Emit structured creation, decision, application, removal and policy events to server logs and an Enterprise audit adapter with UTC time, org, actor, subject, outcome and event ID. Exclude bodies, credentials and justification.

## Complexity Tracking

No constitution violations.
