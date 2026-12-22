# Implementation Plan for Access Requests and Just-in-Time Access

**Feature branch identifier** `001-access-requests` (checkout is detached)  
**Date** 2026-12-08  
**Input** [Feature specification](spec.md)

## Summary

Add an opt-in Grafana workflow for requesting supported resource access, team membership, and temporary organization roles. Resolve ownership and policy on the server, record decisions durably, and integrate grants with Grafana's existing authorization paths. Use a shared request card for denied links, inbox, request details, and entry points for team membership and elevation. Email links open the authenticated detail page. Slack and verified on-call schedules participate in the same decision workflow.

## Technical Context

- **Language and version** — Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 as pinned in the checkout.
- **Primary dependencies** — Grafana HTTP routing and Wire, access control and membership services, sqlstore migrations, notifications and contact points, Prometheus, React Router, RTK Query, Grafana UI and i18n.
- **Storage** — Grafana SQL database on SQLite, PostgreSQL and MySQL. Durable request, grant, ownership and delivery records support concurrent Grafana replicas.
- **Testing** — Go unit tests with deterministic clocks or synctest, SQL matrix tests for locking and migrations, React Testing Library with mocked HTTP, and Playwright for browser acceptance.
- **Platform and project type** — Existing Grafana server and browser frontend on self-managed and managed deployments.
- **Performance goals** — Verified on-call grants usable within one minute. Check expiry every 60 seconds by default. Bound external calls, paginate lists and index due work.
- **Constraints and scope** — Four resource kinds plus org elevation. Gate new intake at instance and org levels. Duration cap defaults to eight hours with a hard 24-hour ceiling. Preserve independent access and keep cleanup running after intake is disabled.

## Constitution Check

**Before research** — The constitution contains template placeholders only. Apply repository AGENTS.md conventions for service boundaries, migrations, security, metrics, tests and separate backend/frontend PRs.

**After design** — Pass. The design uses the existing application, database and access evaluation, with tests planned for all new behavior. Durable contributor tracking is required at ordinary mutation boundaries to preserve independent changes, including identical assignments. Read instrumentation guidance before adding metrics and regenerate Wire and feature flags during implementation. No constitution exceptions identified.

## Project Structure

```text
specs/001-access-requests/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── http.md
    └── experience.md
pkg/api/                            HTTP entry points and route registration
pkg/services/accessrequests/        Proposed policy, lifecycle, persistence and adapters
pkg/services/accesscontrol/         Resource authorization integration
pkg/services/org/                   Org membership and basic role integration
pkg/services/team/                  Team membership integration
pkg/services/sqlstore/migrations/    Schema registration
pkg/services/featuremgmt/           Feature toggle
pkg/setting/                        Instance configuration
pkg/server/                         Wire and worker lifecycle
conf/defaults.ini                   Instance defaults
public/app/features/access-requests/ Proposed shared UI and API client
public/app/features/                Existing resource pages and policy entry points
```

Extend existing routes, services and components through their normal entry points. Ship backend contracts and toggle first, then the frontend integration as a separate review unit.

## Design Sequence

1. Establish target resolution, policy inheritance, disclosure rules and authorization gates (FR-001–008, FR-017).
2. Implement serialized decisions, contributor-aware reconciliation, expiry, revoke and extensions (FR-009, FR-014–016).
3. Integrate durable notifications, Slack and bounded schedule adapters (FR-010–013).
4. Integrate resource and policy entry points, telemetry and audit, then validate all user journeys (FR-018 and SC-001–005).

SC-002 and SC-003 require post-rollout measurements against their specified baselines. Acceptance covers usability, latency and access preservation.
