# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Add an app-platform Change Events app that owns organization-scoped sources, canonical events, destination-local event projections, and deployment windows. A durable ingest path classifies and authenticates GitHub, GitLab, Argo CD, or Generic deliveries, normalizes supported events, and persists them for controller-based enrichment and destination processing. Change Events projects searchable organization markers into Grafana's annotation experience and uses existing annotation read permissions. Quieting is coordinated through a trusted internal Alertmanager silence boundary. A React management and reader experience, file provisioning, instance controls, and a stable source API complete the feature; the Terraform provider consumes that API from its separate repository.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript/React (Grafana frontend)

**Primary Dependencies**: Grafana App SDK and app-platform resource APIs; existing annotation and ngalert services; React, Grafana UI, generated app API clients, and RTK Query patterns. Reuse `github.com/google/go-github/v82` for GitHub enrichment and Go `net/http` for other provider APIs; no new dependency is planned.

**Storage**: Namespaced app-platform resources for ChangeSource, canonical ChangeEvent, destination-local ChangeEventProjection, and DeploymentWindow. Annotation records are linked projections in the annotation app. Credential values live in Grafana's secret storage; resources contain secret references only.

**Testing**: Go `testing` with app/resource, provider, worker, handler, and cross-service tests; frontend Jest and React Testing Library with generated API clients/MSW. Add integration coverage for webhook-to-marker and quieting workflows. Tests are part of the implementation plan; none were run for this planning step.

**Target Platform**: Grafana server, Linux and other supported server platforms; delivery senders reach an HTTPS ingest endpoint.

**Project Type**: Grafana monorepo feature spanning a Go app-platform backend and React frontend.

**Performance Goals**: At least 95% of valid accepted events visible within five seconds at 50 deliveries/second per instance. Default source rate limit is 600 deliveries/minute; enrichment is capped at 20 commits per event.

**Constraints**: Public-preview disabled by default and GA enabled by default; default quiet window 15 minutes, maximum two hours; previous signing credential valid for 24 hours after rotation; deleted sources recoverable for 30 days and continue ingesting; default source quota 100 per organization, zero means unlimited. Credentials and raw delivery material must not leak through annotation projections, logs, metrics, or replay commands. Metrics must have no per-source labels.

**Scale/Scope**: Initial support for GitHub deployment/status, default-branch push and release; GitLab deployment, default-branch push and release; Argo CD sync/deployed notifications; and the documented Generic schema. One source can accept multiple formats and fan out to the owning organization plus selected destinations.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the unfilled Spec Kit template: it contains placeholder principles and governance, so there are no ratified project-specific gates to evaluate. Against the repository's supplied `AGENTS.md` guidance:

- **Existing structure and languages**: Pass. Backend work follows Go app-platform conventions; UI work follows TypeScript/React and Grafana feature conventions.
- **Security and access control**: Pass by design. Secrets are referenced from secret storage, webhook auth is source-scoped, event reads use annotation read authorization, source management has separate permissions, and internal silence writes do not expose public silence authority.
- **Persistence and compatibility**: Pass by design. New resources use app-platform kinds rather than adding a legacy SQL migration. Annotation-compatible marker projection keeps existing reader behavior.
- **Focused dependencies and boundaries**: Pass. The feature is isolated in a new app and frontend feature; existing Grafana services are called through explicit boundaries; no new dependency is selected.
- **Generated artifacts and tests**: Plan requires CUE/API client generation and targeted Go/frontend/integration coverage during implementation.

No constitution violation is identified.

**Post-design recheck**: Pass. The data model keeps secrets separate from source resources, gives destination readers destination-local event projections, and retains no creator-owned state. The API contract separates source-writing permissions from annotation-reader access, keeps ingestion free of Grafana user credentials, and routes alert quieting through an internal service. App-platform resource storage avoids a new legacy migration; no new dependency or standalone project was introduced.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── change-events-api.md
```

### Source Code (repository root)

```text
apps/changeevents/
├── kinds/                              # CUE schemas and app manifest
└── pkg/
    ├── app/                            # app registration and custom routes
    ├── apis/changeevents/v1alpha1/     # generated resource types and clients
    └── changeevents/
        ├── providers/                   # GitHub, GitLab, Argo CD, Generic adapters
        ├── service/                     # source lifecycle, normalization, fan-out
        ├── controller/                  # enrichment, annotation projection, quieting
        └── metrics/                     # bounded-cardinality operational metrics

pkg/services/featuremgmt/registry.go    # Change Events release toggle
pkg/services/provisioning/              # file-provisioning integration
pkg/services/ngalert/notifier/           # trusted internal silence operations
apps/annotation/                        # organization marker integration/search

public/app/features/change-events/       # source management, timeline, event detail
public/app/features/annotations/api.ts   # shared annotation result integration
public/app/features/dashboard-scene/     # default Change annotation layer
public/app/features/explore/             # change-tag annotation search
public/app/features/alerting/unified/    # recent service changes in rule view
```

**Structure Decision**: Add a dedicated `apps/changeevents` app and a colocated frontend feature. This matches the repository's app-platform direction for new organization-owned resources, keeps provider logic and credentials out of general annotation storage, and makes source API schemas available to generated clients and external Terraform consumers. Connect to annotations and alerting using existing service boundaries. The Terraform provider implementation itself is outside this checkout; this repository supplies its management contract.

## Complexity Tracking

No constitution violations require an exception. The multi-surface scope is required by FR-001 through FR-024; no additional project or framework is introduced.

