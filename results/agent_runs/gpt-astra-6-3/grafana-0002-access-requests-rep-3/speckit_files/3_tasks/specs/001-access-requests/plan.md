# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [IAM-2210](spec.md)

**Input**: `specs/001-access-requests/spec.md`

## Summary

Add a Go service that resolves blocked links in the owning organization, routes requests to independent reviewers or a verified schedule, and applies ordinary Grafana rights for an approved window. React pages and Slack share one decision engine. Persist grant contributions separately from standing rights so expiry, extension and revocation survive concurrent edits and restarts.

## Technical Context

- **Language/Version** — Go 1.27.4, TypeScript 6, React 19.2.8, pnpm 12.21.0.
- **Primary Dependencies** — Grafana HTTP routing, Wire, sqlstore, access control, organization and team services, secrets, notifications, Prometheus, RTK Query, Grafana UI and Emotion.
- **Storage** — Additive migrations for SQLite, MySQL and PostgreSQL. No external queue.
- **Testing** — Go testing/synctest, SQL matrix, Jest with React Testing Library and Playwright.
- **Target Platform** — Single and multi-replica Grafana servers and supported browsers, with optional Enterprise and Cloud integrations.
- **Project Type** — Existing web application and HTTP API.
- **Performance Goals** — Median confirmed schedule submission to usable rights under 60 seconds. Under normal load remove due rights within one cleanup interval. Index due work and wake at the earliest deadline as well as scanning every minute.
- **Constraints** — Default off, independent review, least disclosure, next-check consistency across replicas and continuous cleanup while disabled.
- **Scale/Scope** — Five target kinds, four schedule provider families, multiple organizations. Page participant queries and batch worker claims. No assumed tenant size.

## Constitution Check

**Before research — Pass.** The constitution contains only template placeholders and imposes no ratified gates. Apply AGENTS.md conventions for service boundaries, focused tests, generation, instrumentation and separate backend and frontend PRs.

**After design — Pass.** The design keeps policy in Go, uses existing storage and UI frameworks and isolates optional integrations behind adapters. [Validation](quickstart.md) covers repository test categories and release criteria. No unified storage protocol change or new module is planned.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── access-requests.md
└── quickstart.md
```

### Source Code (repository root)

```text
conf/defaults.ini
pkg/
├── api/                              HTTP handlers and route registration
├── server/                           Wire and background service registration
├── setting/                          operator settings
└── services/
    ├── accessrequests/                new domain, store, workers and adapters
    ├── accesscontrol/                 permission integration and refresh
    ├── org/ and team/                 standing change coordination
    ├── featuremgmt/                   accessRequests toggle
    └── sqlstore/migrations/           schema and indexes
public/app/
├── core/                             navigation and route integration
└── features/accessRequests/           new pages, shared card, API and tests
e2e-playwright/                        multi-user flows
```

**Structure Decision** — Keep integration code beside the owning feature and tests beside production files. Register dependencies in Wire. Generate toggles and Wire bindings with `make gen-feature-toggles` and `make gen-go`. Extract localized strings with `make i18n-extract`.

## Delivery design

1. **Backend foundation (FR-01–10).** Resolve exact organization, target identity and home before projecting any fields. Share validation between preview, submission, policy edits and application. Configure operator bounds in [the contract](contracts/access-requests.md). Store policy revisions and redacted snapshots as described in [the model](data-model.md).
2. **Review and lifecycle (FR-11–22).** Serialize decisions and grant mutations, process durable deliveries independently and reconcile incomplete changes. Wire Enterprise audit through an injected sink with an OSS no-op alongside mandatory server history. Register collectors once with promauto.With(reg) following contribute/backend/instrumentation.md. Use gauges for database request counts by kind/state and active grants (take max across replicas), a decision latency histogram by channel and failure counter by provider. Track overdue removals and oldest failure age. Keep IDs, URLs and emails out of labels.
3. **Frontend PR (US1–5).** After backend deployment, expose only server-advertised capabilities. Reuse a localized, keyboard-accessible card and forms across entry points, inbox and confirmation. Poll visible pending pages with backoff, refresh session context and retry the original safe local route only after effective application. Display shortfalls, partial votes, failures and end times. Preserve standard navigation on older servers.
4. **Rollout.** Qualify each permission provider and cross-replica refresh before enabling its surface. Target 13.2 preview February 10, Cloud opt-in March 15 and 13.4 GA May 12, 2027. Disable intake first on rollback. Keep a compatible worker and schema until grants drain or are revoked, including permanent memberships. Verify reconciliation before rolling back worker binaries.

## Complexity Tracking

No constitution exceptions. [Research](research.md) records the operational tradeoffs.
