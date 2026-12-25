# Implementation Plan: Access Requests & Just-in-Time Access

**Spec Kit branch** `001-access-requests` · **Git checkout** detached HEAD · **Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

A signed-in user can request resource access, team membership or a temporary org role from the place where they need it. A Go service in the owning organization resolves policy, records distinct decisions and applies approved grants through Grafana’s ordinary entitlement paths. React pages share the preview, form and decision card. Expiry, reminders and delivery use durable SQL state so cleanup continues across Grafana restarts and feature disablement.

## Technical Context

| Area | Implementation choice |
| --- | --- |
| Language and platform | Existing Grafana Go 1.27.4 server and browser application using TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 as pinned in this checkout. |
| Dependencies | Grafana Wire, RouteRegister, SQLStore migrator and transaction context, RBAC resource permissions, org/team/identity services, encrypted secret storage, notification mailer, Alerting contact points, Prometheus, RTK Query and Grafana UI. |
| Storage and deployment | Additive migrations for SQLite, MySQL and PostgreSQL. Support multiple Grafana processes sharing the database, OSS and optional Enterprise audit integration. |
| Performance and scale | Median eligible schedule submission to usable access under one minute. Bound provider latency, index due work by state and deadline, page inbox/history and batch workers. Size batches by measured due-work backlog to meet one expiry-check interval. Scope indexes and cache generations by organization. |
| Testing | Go unit tests using testing/synctest, SQL matrix tests for races and dialect behavior, React Testing Library for interaction and redaction, Playwright with separate requester and approver sessions, real authorization checks on ordinary endpoints. |
| Delivery | Ship backend contracts and gate first, frontend separately. Use preview capability results to render controls and tolerate older backends during mixed deployment. Keep cleanup available on all upgraded nodes before enabling creation. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains unfilled template fields and declares no ratified gates. Apply AGENTS.md requirements for existing service patterns, security, tests, metrics review, generated Wire and feature toggles, and separate frontend/backend changes.

**After design — pass.** The design keeps business rules in one Go service, uses existing entitlement and contact-point infrastructure, defines authorized projections for every audience and specifies SQL-matrix and browser validation. The metrics have bounded labels. Schema additions and optional routes allow staged deployment. Separate backend and frontend changes can be reviewed independently.

## Project Structure

### Documentation

| Artifact | Purpose |
| --- | --- |
| [spec.md](spec.md) | User stories, requirements and measurable outcomes |
| [research.md](research.md) | Decisions, repository evidence and alternatives |
| [data-model.md](data-model.md) | Ownership, constraints, state transitions and reconciliation |
| [contracts/access-requests.md](contracts/access-requests.md) | Client and integration contracts |
| [quickstart.md](quickstart.md) | Implementation acceptance and operator validation |

### Source code in the repository

| Path | Planned work |
| --- | --- |
| `pkg/services/accessrequests/` (new), `pkg/api/` | Service, SQL store, route registration, schedule and delivery adapters. Handlers translate HTTP to typed service calls. |
| `pkg/services/sqlstore/migrations/`, `pkg/server/wire.go`, `pkg/registry/backgroundsvcs/` | Add tables and indexes, wire service and register durable worker. |
| `conf/defaults.ini`, `pkg/setting/`, `pkg/services/featuremgmt/registry.go` | Register accessRequests off by default. Add [access_requests] enabled (false), max_duration (8h, ceiling 24h), expiry_check_interval (60s), cross_org_requests (true), schedule_cache_ttl (30s) and operator destination controls. Validate settings at startup. |
| `pkg/services/accesscontrol/`, `pkg/services/authn/`, `pkg/services/org/`, `pkg/services/team/` | Compose, project and invalidate grant contributions through existing access writers, authentication and authorization readers. |
| `pkg/services/notifications/`, `pkg/services/ngalert/notifier/`, `pkg/services/secrets/` | Deliver email and authorized Slack messages, resolve receiver capabilities and store credentials. |
| `public/app/features/access-requests/` (new), `public/app/features/admin/`, `public/app/features/teams/` | RTK Query endpoints, shared card, request/inbox lists, team form and org settings. |
| `public/app/features/dashboard/`, `public/app/features/dashboard-scene/`, `public/app/features/browse-dashboards/`, `public/app/features/connections/`, `public/app/core/components/AccessControl/` | Add blocked-resource entry points, incident elevation menu and policy editor beside Permissions. |

## Delivery sequence and acceptance

1. **Establish policy and preview (FR-001–006, FR-011, FR-015).** Resolve canonical org, target and home server-side before looking up nearest policy. Constrain every effective policy by current instance and org controls, including an independently org-administered elevation delegation. Resolve named users and teams, fall back to eligible admins and exclude self. Compute a field-level visibility projection on preview and on every historical read. Never publish an ambiguous owner, private routing or restricted inventory.
2. **Decide and deliver (FR-007–009).** Implement authenticated lists and cards, subscription-free polling while pending, and one decision operation shared by web, email-originated UI and verified Slack. Recheck live authority for every vote and revoke. Attach per-recipient outbox work to committed events. For webhook-only Slack, show the signed-in link and send a status follow-up when the original cannot be edited. Require bot edit capability for deployments that need the original updated.
3. **Apply and end access (FR-003, FR-010–012).** Make ordinary entitlements reflect the winning grant exactly once. Keep a versioned record of independent writes and overlapping grants. Serialize extension, revoke and expiry on the same grant. Recheck the absolute deadline inside this transaction. Process overdue grants on startup and at the configured interval even with new requests disabled. Refresh role, membership and permissions for the next request on any replica. Verify actual resource read, write and permission administration as appropriate to the requested level.
4. **Authorize schedule decisions (FR-013–014).** Enable an adapter only with configured credentials and scope. Use the same bounded destination and response selection for diagnostics and live lookup. A verified current requester match can satisfy either vote threshold only within current org delegation. Recheck policy version and eligibility at commit after network I/O. Degrade to the human path on provider failure.
5. **Expose user journeys.** Render a minimal preview from masked dashboard errors, folder and data source routes. Mount the team request and incident menu separately. On approval invalidate the normal resource query and retry navigation with the owning org context. Persist in-app notifications independently of browser state. Keep admin controls beside Permissions and under Administration → Users and access → Access requests.
6. **Instrument and qualify (FR-016, SC-001–005).** Register collectors once per injected registry following `contribute/backend/instrumentation.md`. Count requests by bounded kind/state, observe decision latency by channel, report authoritative active-grant count and count lookup failures by source type. Log creation, decisions, apply/revert and policy changes with org/request identifiers in the accessrequests logger and edition audit sink. Keep free text, provider bodies, secrets and contact details out of telemetry. Exercise SC-001, SC-004 and SC-005 in acceptance. Measure SC-002 against the quarterly ticket baseline of 785 and SC-003 against each partner’s pre-launch standing-Admin count using comparable populations and the spec’s reporting periods.

Run `make gen-go` and `make gen-feature-toggles` with the backend change and `make i18n-extract` with frontend strings. Enable in partner environments only after ordinary access checks, concurrent final votes, cross-org isolation and cleanup with the gate disabled pass the validation guide.

For rollback, disable admission first and leave an upgraded worker running until all timed projections have reverted and pending delivery/reversion work has drained. Revoke permanent grants explicitly if rollback requires withdrawing them. A binary predating these migrations cannot reclaim temporary access by itself.
