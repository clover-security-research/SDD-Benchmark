# Implementation Plan: Access Requests

**Branch**: `001-access-requests` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add a Grafana access request workflow for resource permissions, team membership, and temporary organization role elevation. Implement a backend domain service with durable request, policy, decision, grant, event, and notification records; enforce home policy and authorization in the service; apply approved access through Grafana's existing folder, data source, team, organization, and access-control services. Expose authenticated HTTP APIs and a signed Slack action callback. Add a React feature for request submission, review, policy management, and grant lifecycle, with request entry points on denied resource pages. A leader-locked background service sends reminders and expires or reverts grants.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript/React as used by this Grafana checkout.

**Primary Dependencies**: Grafana `pkg/services/accesscontrol`, folder, datasource, team, org, notifications, alerting contact-point, and server-lock services; Grafana HTTP routing and React/Redux Toolkit frontend conventions.

**Storage**: Grafana SQLStore with a new, append-only migration for access-request domain tables. Use Grafana-owned service APIs for access mutations; do not write permission, membership, or role tables directly. Persist retryable notification work and request history with the feature records.

**Testing**: Go `testing` package and existing SQLStore test helpers; React Testing Library/Jest. Add service, API, background-worker, and UI tests as implementation work. This plan step does not execute tests.

**Target Platform**: Grafana server and browser UI; multi-organization instances and multi-node server deployments.

**Project Type**: Go web application backend plus React frontend in a monorepo.

**Performance Goals**: Confirmed on-call grants and resulting access within one minute; decision email/in-app notification within one minute; scheduled grant removal within two minutes for at least 95% of grants. Worker scans should process bounded batches and remain safe under retries.

**Constraints**: Request and decision operations must be tenant-scoped and authorization-checked server-side. Serialize competing decisions and grant lifecycle transitions. Do not expose credentials in summaries, API responses, logs, or audit history. Worker must coordinate across Grafana nodes. Global grant duration defaults to eight hours and is capped at 24 hours; request and policy durations must obey the lower applicable maximum.

**Scale/Scope**: Organization-scoped feature records across all organizations on one Grafana instance, with folder policy inheritance, team and datasource homes, cross-organization resource requests when enabled, and append-only decision/audit history.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders, so it defines no project principles or enforceable gates. Apply the repository guidance in `AGENTS.md`: follow local patterns, use existing services for access changes, keep changes focused, and cover new functionality with tests during implementation.

**Pre-research gate**: Pass. No operative constitution constraints are present. The proposed service boundary and use of existing Grafana services follow repository architecture.

**Post-design gate**: Pass. The design remains within the existing Go backend and React frontend projects. The access-request records require durable state and atomic decision/grant workflows; a single SQLStore migration is planned because no existing Grafana resource currently represents these lifecycle records. This is a justified use of the legacy SQL migration system given its transactional needs; keep the schema isolated and append-only.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── access-requests.openapi.yaml
```

### Source Code (repository root)

```text
pkg/services/accessrequests/
├── model.go                 # Domain records and state transitions
├── service.go               # Request, policy, decision, and grant orchestration
├── store.go                 # SQLStore persistence and transactional operations
├── policy.go                # Home resolution, inheritance, and policy validation
├── grant.go                 # Reversible access-change application and reversion
├── worker.go                # Reminder, expiry, and retry processing
├── notifier.go              # Email, in-app event, and Slack delivery adapters
├── oncall/                  # IRM, PagerDuty, Opsgenie, and custom resolver adapters
└── api/
    ├── api.go               # Authenticated routes and Slack callback
    └── api_test.go

pkg/services/sqlstore/migrations/
└── access_requests_mig.go   # Append-only access-request schema migration

pkg/api/
└── api.go                   # Register service routes in the core HTTP API

pkg/server/
├── wire_core.go             # Core service provider wiring
└── bootstrap/wire/sets.go   # OSS provider set; regenerate generated Wire output

public/app/features/access-requests/
├── api/                     # Typed request API hooks
├── pages/                   # Request, inbox, review, and policy pages
├── components/              # Request form, decision history, grant controls
└── types.ts

public/app/routes/routes.tsx # Feature routes
public/app/features/dashboard-scene/pages/
└── DashboardScenePageStateManager.ts # Dashboard access-request entry state
public/app/features/browse-dashboards/
└──                              # Folder request entry point
public/app/features/teams/
└──                              # Team policy and membership-request entry points
public/app/features/datasources/
└──                              # Data source request entry point
```

**Structure Decision**: Keep business rules in a new `pkg/services/accessrequests` domain package, expose the interface through Grafana's existing core HTTP API, and put request and policy UI in a dedicated React feature. Integrate request entry points into existing resource pages so the resource-specific authorization context is preserved. Register the worker and service in the existing server provider sets. Add the SQL migration to the central migration registry and its migration-ID golden data as required by repository conventions.

## Complexity Tracking

No constitution violations or additional project types are introduced.
