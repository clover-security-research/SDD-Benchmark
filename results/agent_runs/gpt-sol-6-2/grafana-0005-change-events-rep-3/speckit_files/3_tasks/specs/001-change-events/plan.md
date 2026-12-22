# Implementation Plan for Change Events

**Feature branch ID** `001-change-events` (detached checkout)  
**Date** 2026-12-08  
**Specification** [Change Events](spec.md)

## Summary

Add org-owned webhook sources that durably accept authenticated deliveries, normalize changes, and project them into existing Grafana annotations. Use background processing for org fan-out, optional enrichment, and bounded deploy silences. Expose source management in Grafana administration, file provisioning, and Terraform. Surface changes in dashboards, Explore, and alert rule details.

## Technical Context

| Area | Choice |
|---|---|
| Language and runtime | Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm |
| Existing dependencies | Grafana HTTP routing, Wire, SQLStore, annotations/accesscontrol, secrets manager, Grafana Alertmanager, Scenes, RTK Query, Grafana UI |
| Storage | SQL migrations for SQLite, PostgreSQL, and MySQL with existing annotation retention |
| Testing | Go unit tests with injected clocks or synctest, SQL matrix integration tests, Jest/RTL/MSW and Playwright |
| Target | Grafana server and browser, including multiple server instances using one SQL database |
| Performance | 50 valid deliveries/s per instance within rate limits, with 99% acknowledged in under 150 ms and visible in each healthy target within five seconds of acceptance |
| Limits | Default 600 deliveries/minute per source, 100 sources/org (zero means unlimited), 30-day source recovery, 24-hour signing overlap and enrichment cache, and fixed two-hour silence cap |
| Scope | Four delivery formats, admin and provisioning clients, timeline and marker views, alert details and silences, and preview/GA instrumentation |

## Constitution Check

**Before research.** The constitution file is an unfilled template and defines no enforceable project principles. Apply the repository AGENTS.md requirements for local conventions, tests, instrumentation, generated code, and separate backend/frontend PRs.

**After design.** Pass against repository requirements. Use existing auth, encryption, annotation and Alertmanager services, keep labels bounded in metrics, preserve annotation behavior, and provide backend and frontend coverage. Backend contracts and flag land first, frontend follows against the documented contract, and the separately released Terraform provider consumes the same API. No constitution exceptions were identified.

## Project Structure

| Path | Planned work |
|---|---|
| `pkg/services/changeevents/` (new) | Source policy, normalization, SQL persistence, worker, enrichment and window reconciliation |
| `pkg/api/`, `pkg/server/`, `pkg/registry/backgroundsvcs/` | Routes and middleware, Wire registration and managed worker lifecycle |
| `pkg/services/sqlstore/migrations/`, `pkg/services/secrets/manager/`, `pkg/services/annotations/` | Migration registration, encryption reuse, atomic annotation projection and retention integration |
| `pkg/services/accesscontrol/`, `pkg/services/provisioning/` | Fixed roles and shared management/provisioning validation |
| `pkg/services/ngalert/notifier/`, `pkg/services/ngalert/models/` | Org-scoped Alertmanager operations and typed change links |
| `pkg/services/featuremgmt/`, `pkg/setting/`, `conf/defaults.ini` | Toggle and configuration |
| `public/app/features/change-events/` (new), `public/app/routes/` | Shared queries, drawer, details, admin pages and setup |
| `public/app/features/dashboard-scene/`, `apps/dashboard/kinds/`, `kinds/dashboard/` | Coverage, editor preference, scene and schema round trips |
| `public/app/plugins/panel/timeseries/plugins/annotations/`, `public/app/features/explore/` | Change markers and previews, Explore drawer with active pane context, opt-in overlay |
| `public/app/features/alerting/unified/` | Six-hour rule context and silence links |
| `pkg/registry/usagestatssvcs/`, `docs/sources/` | Usage measurement and setup/migration documentation |

Planning artifacts live beside this plan: [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

## Phase 0 Research

The [research record](research.md) resolves persistence, permission, provisioning, authentication, enrichment, UI defaults, and deployment ordering decisions.

## Phase 1 Design

1. Gate routes, workers, provisioning, and UI under `changeEvents`. Add SQL schema and configuration, fixed reader/writer roles, existing secrets-manager encryption and transactional lifecycle rules. Generate feature toggles and Wire.
2. Implement header-first detection, bounded request parsing, provider verification, mapping, and durable accepted responses. Build idempotent fan-out and atomic per-target annotation projection. Use existing annotation access checks before filtering and pagination, and enforce live annotation retention on both list and detail reads.
3. Add isolated enrichment work and desired-state silence reconciliation. Capture the returned Alertmanager ID after updates, since it can change. Use stored acceptance sequence for each deployment key and run terminal operations even when enrichment fails. Maintain a typed silence origin reference and readable comment.
4. Expose lifecycle, rotation, test delivery, owner-only raw inspection and replay, file reconciliation and provider contract. Record actor-aware Enterprise audit events through the existing integration seam. Render plain text and validate external links. Use the admin permission check only for management, and expose dashboard coverage through a viewer-safe response.
5. Implement dashboard tri-state preference through active v1/v2 codecs and scene change tracking. Use Scenes navigation and annotation data layer. Preserve Explore's existing Grafana Annotations query and use annotation data frames for opt-in overlays. Use active pane filters and link previews to shared details. Show alert changes for the rule service over a rolling six-hour window and silence links in existing metadata UI.
6. Instrument delivery counters by format/result, oldest pending work age, enrichment requests by provider/status and current open windows. Register collectors once using existing Prometheus conventions, and exclude source/repository/org identifiers from labels. Use structured source/format/outcome delivery logs, with capability path segments redacted in request/access logging and documented proxy configuration. Track source counts by type through usage reporting and dashboard adoption/drawer opens via existing interaction reporting. Use preview onboarding sessions for SC-002 and compare usage, ticket counts and IRM incident drawer interactions against SC-004 at GA. Document native setup and migration from CI-created annotations.

Run the [quickstart](quickstart.md) against preview builds. Verify concurrency, permission, retention, and crash recovery on supported SQL backends and test both toggle states. Follow scoped alerting and docs guidance during implementation.
