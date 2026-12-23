# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Implement Change Events as a Go service in Grafana's backend with SQL-backed sources, normalized events, destination mappings, lifecycle audit records, and quiet-period state. Authenticate and normalize provider webhooks at a dedicated delivery endpoint; persist accepted events before returning, then process enrichment and quiet-period reconciliation asynchronously. Expose event reads through an adapter to Grafana's annotation query path so dashboard and Explore views keep annotation-read authorization. Add a focused React feature for source management, the Changes timeline and details, and integrate it with dashboard annotations and alert-rule details. Keep one canonical HTTP management contract for the UI, file provisioning, and the external Grafana Terraform provider.

## Technical Context

**Language/Version**: Go 1.27.4 for backend code; TypeScript/React with Node.js 26.13.0 and pnpm for the frontend.

**Primary Dependencies**: Grafana's existing HTTP routing and Wire DI, SQLStore and migrations, access-control and feature-toggle services, annotation service, alerting silence service, React, Redux Toolkit/RTK Query, OpenFeature, and generated `@grafana/api-clients` where available.

**Storage**: Grafana SQLStore for source configuration, canonical normalized events, destination-organization mappings, delivery idempotency, quiet-period reconciliation state, and append-only source audit entries. Store signing and enrichment credentials using Grafana's encrypted secrets service. Keep event payload retention aligned with annotation retention and deleted-source recovery policy.

**Testing**: Go `testing` for parser, authentication, service, migration, API, worker, and database integration coverage; Jest and React Testing Library for source-management, dashboard annotation, timeline, Explore, and alert-rule behavior. Use repository-standard service fakes and API client mocks.

**Target Platform**: Grafana OSS and Enterprise server instances with the browser UI; webhook receivers must work behind Grafana's configured root URL and reverse proxy.

**Project Type**: Existing Go and TypeScript monorepo web application.

**Performance Goals**: Meet SC-001: at least 95% of valid deliveries at up to 50 deliveries/second per instance appear in Grafana within five seconds. Keep the configured per-source limit at 600 deliveries/minute by default. Complete matching quiet-period closure within one minute.

**Constraints**: Preserve annotation-read permissions for event reads and dashboard-edit permissions for annotation configuration. Never log credentials or raw secret-bearing URLs. Authenticate over the exact raw request body where the provider protocol requires a signature; bound request bodies and rate-limit before expensive parsing or enrichment. Keep metrics dimensions bounded. Source deletion continues to accept deliveries during its 30-day recovery period, while disablement rejects them immediately. Event enrichment and cross-organization quiet-period side effects must not make base event persistence depend on external provider availability.

**Scale/Scope**: Four delivery formats (GitHub, GitLab, Argo CD, generic CI); GitHub deployment, deployment-status, default-branch push, release, and workflow-run events; GitLab deployment, default-branch push, and release events; four Argo CD sync/deploy events; seven normalized change kinds; up to 100 sources per organization by default; multiple destination organizations per source.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template and defines no project principles or gates. Apply the repository guidance supplied in `AGENTS.md`: follow surrounding Grafana patterns, keep work focused, include tests for new behavior, use Wire generation for backend service wiring, generate feature-toggle code after registering a flag, and protect secrets and tenant boundaries.

**Pre-Phase 0 gate**: Pass. The design uses existing Grafana services and conventions; no constitution rule is available to trigger a violation.

**Post-Phase 1 gate**: Pass. The proposed SQL service and annotation adapter preserve existing read permissions and annotation behavior. The feature is behind the preview toggle, with bounded operational metrics and an auditable lifecycle. Terraform provider code is maintained outside this Grafana checkout; this plan defines and supports its API contract.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── change-events.openapi.yaml
    └── source-provisioning.schema.json
```

### Source Code (repository root)

```text
pkg/services/changeevents/             # domain models, provider normalization, service, SQL store, workers
pkg/services/changeevents/api/         # source management and event read handlers
pkg/services/changeevents/accesscontrol/ # source reader/writer permissions and fixed roles
pkg/services/annotations/              # annotation-compatible Change Event read adapter
pkg/services/sqlstore/migrations/       # source, event, destination, delivery, quiet-period, audit tables
pkg/services/provisioning/changeevents/ # server-admin-only file provisioning into the canonical service
pkg/api/                                # webhook and management route registration
pkg/server/                             # Wire providers and lifecycle registration
pkg/services/featuremgmt/registry.go    # grafana.changeEvents preview flag
public/app/features/change-events/      # RTK Query API, source UI, Changes timeline, event detail
public/app/features/annotations/        # annotation query/read integration
public/app/features/dashboard/          # legacy dashboard annotation defaults and editor integration
public/app/features/dashboard-scene/   # Scene/v2 dashboard annotation defaults and editor integration
public/app/features/explore/            # Changes drawer and annotation search integration
public/app/features/alerting/unified/   # recent-changes section on rule details
apps/                                   # no new standalone app; keep service in Grafana's existing server
```

Backend tests sit beside their Go package sources and in the existing `pkg/api` and SQL migration test suites. Frontend tests sit beside feature components and API modules. The typed Terraform resource is delivered in the separate Grafana Terraform provider repository and consumes the management API contract defined here.

**Structure Decision**: Add a self-contained backend domain under `pkg/services/changeevents/` and a focused frontend feature under `public/app/features/change-events/`. Integrate with annotations and alerting through their service boundaries rather than embedding event ingestion or credentials in those existing domain models. Register standard Grafana API routes in `pkg/api`, persistence in SQLStore migrations, and one provisioning adapter that invokes the same service as API clients.
