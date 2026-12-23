# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Add organization-owned change sources with authenticated webhook delivery, normalized and searchable change events, dashboard and Explore visibility, and optional rollout quiet periods. Use a Go domain service and structured event store for source and event lifecycle, expose authenticated management and provisioning contracts, adapt event reads to Grafana's annotation query/marker flow, and create Alertmanager silences for quiet periods. Keep provider parsing, persistence, delivery fan-out, enrichment, and silence integration behind service interfaces so the public ingress handler remains small.

## Technical Context

**Language/Version**: Go 1.27.4 (repository `go.mod`); TypeScript/React for the frontend, using the repository-pinned Node toolchain.

**Primary Dependencies**: Grafana's existing `pkg/services/annotations` and `annotation.grafana.app` read/marker APIs; `pkg/services/ngalert/notifier` SilenceService; Grafana access control, secret storage, feature management, provisioning, `pkg/apiserver/auditing.Logger`, and instrumentation services. No new third-party webhook framework is required; use standard Go HTTP/HMAC primitives and provider-specific adapters.

**Storage**: SQL-backed change-source and change-event domain records with migrations in the Grafana service storage conventions. Encrypt source and provider credentials through Grafana secret handling; store only a non-reversible verifier for delivery credentials where verification permits. Change event retention follows the configured annotation retention policy. Map event markers into the existing annotation query shape rather than making event-specific fields depend on the annotation resource's narrower schema.

**Testing**: Go unit and integration tests following backend package conventions; frontend Jest/React Testing Library tests for source flows, query/filter behavior, drawers, and integration surfaces. Use database integration classification for SQL migration and multi-destination persistence behavior.

**Target Platform**: Grafana server on supported Linux deployments and Grafana's browser UI.

**Project Type**: Grafana monorepo web application with Go backend and TypeScript/React frontend.

**Performance Goals**: Under 50 deliveries per second per instance, p95 valid-event visibility within five seconds; the ingress path must acknowledge unsupported recognized event types without persisting an event. Per-source limit defaults to 600 requests/minute.

**Constraints**: Source count defaults to 100 per organization (zero means unlimited); source credential overlap is 24 hours; deleted sources recover for 30 days and remain processable during that period; quiet periods default to 15 minutes and cap at two hours. A source can target its owning organization plus at least 14 more. Enrichment is best effort. Source IDs, organization IDs, repository names, event names, deployment IDs, and credentials must not be metric label values.

**Scale/Scope**: One Grafana instance, multiple organizations, multiple senders per source, six supported normalized event kinds plus custom changes, and dashboard, Explore, Changes drawer/timeline, and alert-rule detail read surfaces. Terraform provider implementation is maintained outside this Grafana checkout; this repository must publish the management API/resource contract that provider work consumes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The repository's `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders; it defines no ratified principles or enforceable gates. No project-specific constitution violations can therefore be evaluated. Plan choices follow the supplied repository `AGENTS.md`: use surrounding Grafana patterns, keep feature logic in services rather than handlers, honor annotation authorization and event retention, follow metric cardinality guidance, and keep source ownership organization-scoped. Gate: **PASS with no ratified constitution rules to apply**. Re-check after design: **PASS**; the proposed design retains the same boundaries and does not introduce an additional project or unapproved dependency.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
└── tasks.md              # Phase 2 output; not created in this plan step
```

### Source Code (repository root)

```text
pkg/services/changeevents/                 # Source/event domain service, normalization, delivery, retention
pkg/services/changeevents/store/            # SQL persistence
pkg/services/changeevents/silence.go        # Quiet-period orchestration through ngalert SilenceService
pkg/api/change_events.go                    # Webhook ingress and management API transport adapters
pkg/api/api.go                              # Versioned route registration
pkg/server/wire.go                          # Backend service dependency registration
pkg/services/featuremgmt/registry.go         # changeEvents toggle declaration
pkg/services/provisioning/changeevents/      # File-based source provisioning
public/app/features/changeEvents/            # Source management UI, event query client, drawer, timeline
public/app/features/annotations/             # Annotation-compatible marker/query adapter integration
public/app/features/dashboard/               # New-dashboard annotation default and dashboard drawer entry point
public/app/features/explore/                 # Changes drawer/search entry point; graph overlay stays opt-in
public/app/features/alerting/unified/         # Related changes on alert-rule details
pkg/services/sqlstore/migrations/             # SQL schema migrations
pkg/services/featuremgmt/toggles_gen.json      # Generated feature-toggle metadata
```

**Structure Decision**: Put domain and persistence logic in a focused backend service package and keep HTTP handlers as transport adapters. Source CRUD uses the versioned management API defined in `contracts/http-api.md`, backed by the same service used by file provisioning. Use the existing Alertmanager `SilenceService` through the change-events domain service. Use the existing frontend feature boundaries for annotations, dashboard, Explore, and unified alerting, with shared change-event components/client under `public/app/features/changeEvents/`. The existing Terraform provider is not present in this repository; provider changes are a separate consumer of the published management contract.

## Complexity Tracking

No constitution gate violations identified; no complexity exception is required.
