# Implementation Plan — Change Events

**Feature branch** — `001-change-events` (Spec Kit identifier, detached Git checkout)  
**Date** — 2026-12-08  
**Specification** — [Change Events](spec.md)

## Summary

Add organization-owned Change Sources to Grafana. Accept authenticated GitHub, GitLab, Argo CD and Generic deliveries into a durable SQL journal. Project normalized changes into organization-wide annotations, then enrich eligible events asynchronously and reconcile deployment windows with Grafana Alertmanager. Expose source management, a dashboard and Explore drawer, event detail and a service-scoped alert view. [Research decisions](research.md)

## Technical Context

| Area | Design |
|---|---|
| Language and runtime | Go 1.27.4 from `go.mod`. TypeScript 6 and React 19 from `package.json`. Node 26.13.0 and pnpm 12.21.0. |
| Dependencies | Grafana HTTP routing, Wire and background services, sqlstore, annotation repository/API, access control, secrets service, Grafana Alertmanager, React, RTK Query, Emotion and Grafana Scenes/UI. |
| Storage | Existing SQLite, PostgreSQL and MySQL support for sources, delivery identity, durable work and window state. Existing annotation storage and cleanup for reader history. |
| Testing | Go unit tests with `testing/synctest` or controlled time, SQL integration tests for the supported database matrix, React Testing Library/MSW/Jest and Playwright. |
| Target and project type | Grafana backend and browser UI in this monorepo, with file provisioning and an HTTP resource contract for Terraform. |
| Performance | At 50 deliveries/sec per instance across sources within quota, 99% of accepted deliveries acknowledge in under 150 ms and markers are visible within five seconds of acknowledgement, independent of enrichment. |
| Constraints | Default 600 deliveries/minute per source and 100 sources per org (zero disables the source cap), 30-day recoverable deletion, five-minute Generic clock skew, 24-hour rotation overlap, configurable enrichment, silence duration up to two hours. |
| Scale and scope | Support one owner plus at least 14 authorized targets per delivery. The public preview defaults off and GA defaults on. Native Terraform resource distribution depends on coordination with the external provider. |

## Constitution Check

**Before research** — `.specify/memory/constitution.md` is an unratified placeholder. Apply the repository's `AGENTS.md` as the operative engineering guidance. Reuse existing integration points, structure backend and frontend work for separate reviews, include tests, and preserve existing permission boundaries.

**After design** — Pass. The design uses existing Grafana services, adds indexed SQL state for durability, and includes verification for supported databases, permissions, retention and frontend surfaces. Any annotation adapter changes across separately deployed storage layers must be compatible in both deployment orders per `pkg/storage/unified/AGENTS.md`. Keep source and actor identifiers out of metric labels. Use the repository's generated Wire and feature flag outputs. No constitution exceptions are required.

## Project Structure

### Feature design

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [HTTP and provisioning contracts](contracts/http.md)
- [UI contract](contracts/ui.md)
- [Validation quickstart](quickstart.md)

### Repository integration

| Location | Responsibility |
|---|---|
| `pkg/services/changeevents/` (new) | Source management and normalization, durable acceptance, processing, enrichment and deployment-window state. |
| `pkg/api/`, `pkg/services/accesscontrol/` | HTTP registration and access evaluation. Keep domain logic in the service. |
| `pkg/services/sqlstore/migrations/`, `pkg/services/secrets/` | Schema, indexes, encrypted credential references. |
| `pkg/services/annotations/`, `pkg/services/ngalert/notifier/` | Idempotent annotation projection and narrow organization-scoped Alertmanager adapter. |
| `pkg/server/`, `pkg/registry/backgroundsvcs/`, `pkg/services/provisioning/` | Compose dependencies, register workers and load provisioned sources. |
| `pkg/services/featuremgmt/`, `pkg/setting/`, `conf/defaults.ini`, `pkg/infra/usagestats/` | Feature gate, defaults and usage reporting. |
| `public/app/features/change-events/` (new), `public/app/routes/routes.tsx` | Shared components, client and organization Settings route. |
| `public/app/features/dashboard-scene/`, `public/app/features/explore/`, `public/app/features/alerting/unified/` | Dashboard marker queries and controls, Explore controls and change tag, rule detail and silence links. |
| `e2e-playwright/`, `docs/` | User journeys, provider onboarding, and migration from custom CI annotation steps. |

## Design phases

### Phase 0 — Research

Resolve queue durability, application authorization, annotation storage compatibility, secrets protection, Alertmanager reconciliation and UI integration using the checkout's existing conventions. [Research](research.md)

### Phase 1 — Design

1. Define source, delivery, destination projection, deployment window and enrichment records, including identity, retention and lifecycle. [Data model](data-model.md)
2. Define authenticated management and timeline APIs, credential-authenticated ingest, file provisioning, Terraform integration and UI behaviors. [HTTP contract](contracts/http.md) · [UI contract](contracts/ui.md)
3. Validate backend and frontend separately, then exercise normal ingest through annotation visibility, fan-out, enrichment and silences. [Quickstart](quickstart.md)

## Implementation boundaries for the next Spec Kit step

- **FR-001–007, FR-013–015** — Build SQL state, permissions, provisioning, secrets and ingest first. Commit source and quota validations atomically with acceptance. Capture per-target outcomes independently. Gate ingress and worker effects on the feature toggle.
- **FR-008–010** — Project into annotations and implement safe detail and timeline routes before adding viewer surfaces. Keep raw/replay routes behind origin write plus destination annotation read checks. Add Settings, dashboard, Explore and alert surfaces in the frontend review.
- **FR-011–012** — Run enrichment independently of marker writes. Reconcile silence operations through an intent checkpoint, authoritative lookup and organization-scoped Alertmanager operations. Cover restart, stale workers, interrupted effects and concurrent disable.
- **FR-016** — Instrument delivery outcomes by bounded format/result, processing lag, provider/status and open windows. Redact credentials and payloads in logs, record actor in enterprise management audit, and instrument source-count, annotation-adoption and drawer interactions. Track setup, scale, notification and GA outcomes using the quickstart and post-release measurement.
