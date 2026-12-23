# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-alert-response-actions/spec.md`

## Summary

Add organization-scoped reusable actions for Grafana-managed alert rules, with HTTP and bounded Grafana operations, alert-templated inputs, approval gates, safe response links, and retained run history. Implement the durable action domain alongside unified alerting (`pkg/services/ngalert`), expose authenticated APIs and generated clients, integrate firing/resolution transitions and notification templates, and add UI under `public/app/features/alerting/unified`. Use Grafana's shared SQL migrations, access control, feature-toggle, and secrets-manager patterns. Execution is queued and deduplicated in shared storage so multiple Grafana nodes cannot launch an automatic action twice for one alert episode.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`), TypeScript/React (version pinned by repository toolchain)

**Primary Dependencies**: Grafana `pkg/services/ngalert`, Grafana API/router and RBAC services, SQL store/migrations, Grafana Secrets Manager (GSM), generated `@grafana/api-clients`, React, RTK Query, `react-hook-form`; no new external dependencies

**Storage**: Shared SQL database for action definitions, rule attachments, runs, approvals, response-link consumption, settings, and atomic uniqueness/leases; encrypted protected values stored using GSM references/ciphertext; bounded response payload persisted with run record

**Testing**: Go unit and integration tests using repository `testing`/SQL-store conventions; frontend Jest/React Testing Library with MSW and alerting factories; API contract and provisioning round-trip coverage

**Target Platform**: Grafana server and web frontend; single- and multi-node Grafana deployments

**Project Type**: Go/TypeScript monorepo web application

**Performance Goals**: Enforce the configured organization-wide run limit (default 60 accepted runs/minute); enforce 10-second default and 60-second maximum HTTP timeout; retain no more than 4 KiB of response body per run; keep execution off alert-evaluation request paths

**Constraints**: Feature flag gates APIs, UI, notification operations, and workers consistently; default off during public preview and on at general availability. Only Grafana-managed rules are eligible. Automatic run creation and response-token consumption must be atomic across nodes. Protected credentials must never appear in returned models, logs, history, exports, or copied commands. Worker execution uses an organization-scoped system identity, not the action author's account. Response-link GET/preview must not mutate alert state; explicit confirmation is required. Reject unsafe HTTP destinations and revalidate redirect targets to prevent requests to loopback, private, link-local, and cloud metadata addresses. Do not support local process execution.

**Scale/Scope**: Organization-level action library and settings; folder/rule-authorized attachments and run reads; high-availability-safe action execution; six user journeys in the feature spec. Initial release excludes data-source-managed rules, local scripts, preset gallery, escalation schedules, and paging.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified project principles or gates. Apply the repository's root `AGENTS.md` and alerting-specific `public/app/features/alerting/unified/AGENTS.md` instead:

- Follow surrounding Go/TypeScript patterns and keep the feature within the alerting domain: **PASS**.
- Enforce access control and secret handling; avoid unsafe request execution: **PASS**, with security boundaries specified above and in [research.md](research.md).
- Add tests for new behavior and use existing backend/frontend conventions: **PASS**; test targets are specified in [quickstart.md](quickstart.md).
- Keep frontend and backend changes separable by deployment cadence where practical: **PASS**; API contract is the boundary.
- No new dependencies are planned: **PASS**.

**Post-design recheck**: **PASS**. All core entities stay in the alerting domain, with only API/client generation and feature-toggle registration crossing established repository boundaries. The design uses the shared store for HA guarantees, the existing secrets manager for protected values, and generated frontend clients as directed by repository guidance.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── alert-response-actions.openapi.yaml
    └── provisioning.md
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── actions/                 # action domain, store, queue/worker, templates, links, limits
├── api/                     # authenticated API routes and response-link confirmation handlers
├── state/                   # firing/resolution transition integration
├── notifier/                # response-link template helpers and notification data
└── provisioning/            # action definitions and rule-attachment provisioning
pkg/services/sqlstore/migrations/ualert/ # schema migrations and indexes
pkg/services/featuremgmt/                 # response-actions feature toggle
public/app/features/alerting/unified/
├── actions/                 # action library, editor, run details/history, approval UI
├── rule-editor/              # action attachment and trigger configuration
├── api/                      # generated-client wrapper/hooks only when needed
└── routes.tsx                # feature-gated action routes
packages/grafana-api-clients/ # generated API client output, following its API-generation workflow
```

**Structure Decision**: Keep domain and lifecycle integration in the existing unified alerting service rather than creating a standalone service. Add a focused `ngalert/actions` package with explicit interfaces for persistence, execution, identity, and alert-state context. Register it through existing service initialization and SQL migration patterns. Frontend additions live in the unified alerting feature and consume generated API clients. The API schema is the backend/frontend contract; provisioning extends existing alert-rule provisioning shapes.

## Complexity Tracking

No constitution violations or extra project layers are proposed.
