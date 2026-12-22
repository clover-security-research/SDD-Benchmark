# Implementation Plan for Change Events

**Spec Kit branch** — `001-change-events` (detached checkout)  
**Date** — 2026-12-08  
**Specification** — [Change Events](spec.md)

## Summary

Receive signed delivery notifications on one URL per source, normalize and durably accept them, and project changes into Grafana annotations for dashboard, Explore and alert rule investigation. Process enrichment and deploy silences asynchronously. Apply organization authorization when managing sources and when reading event projections.

## Technical Context

| Area | Design |
| --- | --- |
| Languages | Go 1.27.4, TypeScript/React, Node 26.13.0 and pnpm 12.21.0 as pinned in the checkout |
| Dependencies | Grafana HTTP routing, fixed RBAC roles, SQL store, secrets service, annotation repository, Grafana-managed Alertmanager, Dashboard Scenes and RTK Query |
| Storage | Existing SQLite, PostgreSQL and MySQL deployments via sqlstore migrations. Shared inbox, projection and lease state across replicas. |
| Testing | Go unit and SQL integration tests, React Testing Library with MSW, Playwright acceptance scenarios and a local load exercise |
| Target | Existing Grafana server and web UI, including multi-replica deployments |
| Performance | At 50 supported deliveries/sec across sources, acknowledgment p99 below 150 ms and base visibility within five seconds |
| Scale and defaults | 600 deliveries/minute/source, 100 sources/org (zero unlimited), 30-day deleted retention, enrichment on at instance level, quiet mode off. Validate fan-out with fourteen destinations. |
| Release | `changeEvents` off for 13.6 preview. Enable by default in 14.0 after acceptance and provider availability. |

## Constitution Check

The checked-in constitution is an unfilled template and defines no project-specific gates. Before research, repository AGENTS.md supplied the implementation constraints. The Phase 1 review confirms the design uses existing service boundaries, SQL migration and Wire conventions, standard frontend patterns, bounded telemetry labels and scoped permissions. Plan Go tests for state and time using injected clocks and `testing/synctest` where applicable. Use the repository frontend testing conventions and keep frontend and backend review changes separate. The design touches annotation and Alertmanager service interfaces and requires no unified storage protocol change. No exceptions identified.

## Project Structure

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── delivery.md
│   └── management-and-timeline.md
└── quickstart.md
pkg/api/                              HTTP routes and Swagger documentation
pkg/services/changeevents/            New domain service, adapters and workers
pkg/services/sqlstore/migrations/     Schema and indexes
pkg/services/annotations/             Annotation write/read and retention integration
pkg/services/ngalert/notifier/         Organization-scoped silence integration
pkg/services/provisioning/            File reconciliation
pkg/services/featuremgmt/             Release toggle
pkg/registry/backgroundsvcs/          Worker lifecycle
pkg/server/                           Wire integration
pkg/setting/ and conf/                Instance settings and provisioning samples
public/app/features/change-events/     Source management and shared timeline
public/app/features/dashboard-scene/   Changes query, creation and toolbar
public/app/features/explore/           Drawer and optional overlay
public/app/features/alerting/unified/  Rule timeline and silence link
docs/                                 Provider setup and migration guidance
```

Business rules live in the new domain service. Keep routes thin and reuse existing repositories and clients. Regenerate Wire, toggle metadata, API definitions and translation artifacts with existing make targets as applicable.

## Phase 0 findings

[Research decisions](research.md) resolve persistence, authorization, normalization, enrichment isolation, silence retry ownership and UI integration.

## Phase 1 design

1. **Sources and ingest (FR-001–008, FR-014–016).** Create source commands shared by API and provisioning, fixed reader/writer roles, encryption and secret rotation. Authenticate bounded request bytes, validate the detected format and enforce a shared atomic per-source quota. At acceptance read authoritative lifecycle and settings, snapshot recipients, then insert accepted work and return an ID. Claim jobs with bounded concurrency and retry expired leases. Redact credential-bearing paths at HTTP, proxy and telemetry boundaries. Start with a fixed one-minute shared rate bucket and return time until reset.
2. **Projection and reads (FR-008–011, FR-014).** Transactionally write an org-level API annotation and its projection mapping. Add inquiry endpoints using the caller's effective annotation rights. Keep raw access tied to the owning organization. Read indexed org/time candidates, apply service coverage, environment, kind and text filters before returning cursor pages. Reuse Dashboard Scenes serialization for Changes, handle linked-folder/dashboard updates and keep existing dashboards with editor-managed settings stable. Share drawer and marker detail UI across contexts. Keep existing annotation APIs compatible.
3. **Enrichment and silences (FR-012–013).** Give base projection its own processing budget. Run provider enrichment with separate leases, deadlines, origin restrictions, credential-scoped caching and sanitized diagnostics. Store desired silence operations and reconcile with the internal Alertmanager service for each destination. Persist the linked local change and returned silence identity. Serialize operations per deployment key so a slow start cannot supersede a later terminal action.
4. **Operations and distribution (FR-001, FR-016–017).** Register delivery and enrichment counters with finite format/provider and result/status enums, processing lag histogram in seconds, and an aggregate open-window gauge with a single cluster reporting owner or equivalent nonduplicating collection. Use the injected registry. Emit one info log per delivery with source UID when resolved, detected format and finite outcome. Integrate management mutations with Enterprise audit extension points and record actor and safe resource identifiers. Use usage stats for source counts by type per organization and enabled dashboard coverage. Use frontend interaction reporting for drawer opens. Measure SC-004 through rollout analytics, support-ticket classification and permitted IRM context correlation, with no automatic attachment. Publish setup and migration guidance that leaves historical annotations intact. Coordinate provider resource development and acceptance in the external Terraform repository.
5. **Verification (SC-001–004).** Run adapter/auth and permissions tests, multi-database lifecycle, lease/retry and retention tests, malicious origin/redirect and cache scope cases, UI acceptance and load tests from the [quickstart](quickstart.md). Measure usage and support outcomes over comparable reporting windows through GA.

The [data model](data-model.md) defines persistence and transitions. The [delivery](contracts/delivery.md) and [management and timeline](contracts/management-and-timeline.md) contracts define external behavior.
