# Implementation Plan: Access Requests

**Branch**: `[001-access-requests]` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add a time-bounded access request workflow for resource permissions, team membership, and organization role elevation. Implement the workflow as a Go domain service backed by Grafana app platform resources, expose authenticated request and policy operations through Grafana's HTTP API, and add React pages and resource entry points. Reuse existing access-control, organization, team, email, and contact-point services. Keep each temporary grant attributable to its request, and process decisions, notifications, reminders, and expiry idempotently.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript/React (Grafana 13.4.0-pre frontend)

**Primary Dependencies**: Grafana app platform API/resource storage; `pkg/services/accesscontrol`; `pkg/services/org`; `pkg/services/team`; `pkg/services/notifications`; Grafana alerting contact-point delivery for Slack; React, Grafana UI, and RTK Query patterns

**Storage**: Namespaced app platform resources keyed by owning organization. Use resource-version conditional updates for request state and policy revisions. Do not add legacy SQL tables. Preserve an explicit grant-source record and a retryable lifecycle state for cross-service grant operations.

**Testing**: Go `testing` package for domain/store/API tests; frontend Jest and React Testing Library; integration tests for app platform persistence and resource grant adapters; focused end-to-end validation for request, decision, grant, and expiry flows.

**Target Platform**: Grafana OSS server and browser UI; supports SQLite, MySQL, and PostgreSQL through the app platform storage layer.

**Project Type**: Grafana web application with Go backend and TypeScript/React frontend

**Performance Goals**: A successful on-call lookup and grant must make access available within one minute (SC-002); process expiries at their approved end time and reminders at the 15-minute point (FR-016, FR-018). Paginate request history and bound background work per pass.

**Constraints**: Enforce the instance duration ceiling (default 8 hours, hard maximum 24 hours), owning-organization scoping, server-side eligibility checks, and fail-closed on-call resolution. Decisions, grants, notifications, expiry, and revocation must tolerate retries, duplicate actions, and multiple Grafana replicas. Preserve access that has an independent source.

**Scale/Scope**: Per-organization policies and request histories with paginated list APIs; three resource kinds, team membership, and Editor/Admin role elevation. No instance-wide request volume target is specified, so indexes and background page sizes must be configurable or conservative and validated against representative data.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only template placeholders, so it establishes no ratified project principles or gates. Apply repository-level guidance: follow existing Go and React patterns, keep business logic in services, use Wire for service registration, test new functionality, preserve security boundaries, and keep the feature changes focused.

**Pre-design gate**: Pass. No constitution-defined gate can be evaluated as a violation; the design follows the repository's stated architecture and security principles.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── access-requests-http.md
```

### Source Code (repository root)

```text
pkg/registry/apis/accessrequests/       # app platform resource definitions and API registration
pkg/services/accessrequests/             # models, policy resolution, workflow and grant orchestration
pkg/api/access_requests.go               # HTTP handlers and route integration
pkg/server/bootstrap/wire/               # service provider registration (generated Wire output as required)
pkg/services/sqlstore/migrations/        # no new migration planned
public/app/features/accessRequests/      # API client, pages, policy UI and request timeline
public/app/features/dashboard/           # resource access-denied request entry point
public/app/features/datasources/         # data source access-denied request entry point
public/app/features/teams/               # team membership request entry point
```

**Structure Decision**: Keep request workflow logic in a dedicated `pkg/services/accessrequests` domain package. Define durable request, policy, grant, and delivery records as app platform resource types under `pkg/registry/apis/accessrequests`; use the standard API server/resource-version mechanisms rather than a new legacy SQL schema. Add route handlers in `pkg/api` and register dependencies through the existing Wire bootstrap. Put user-facing flows in a dedicated React feature package, with small integration points in existing resource pages and error states. The background lifecycle worker implements `registry.BackgroundService` and uses `serverlock` to coordinate replicas.

## Design Decisions

- Resolve the approval home and owning organization on the server from stable resource/team identifiers. Integrated workflows may nominate an intended home, which the service validates against the target and actor's organization scope.
- Snapshot the applicable policy revision and eligible approvers at submission. Exclude the requester before counting approvals; organization administrators remain eligible for requests in their organization.
- Model decisions and grant lifecycle as version-checked state transitions. Persist the decision before invoking the grant adapter; use idempotent operations and retryable grant states so a crash cannot create duplicate membership or permissions.
- Treat grants as separately attributable access contributions. Resource authorization must include request-owned permissions without overwriting direct ACL entries. Team and organization grant adapters call their existing domain services and record independent ownership changes so expiry or revocation removes only the contribution owned by that grant.
- Run reminder and expiry processing in a bounded, leader-coordinated background service. Perform on-call resolution synchronously at submission behind an injected resolver interface; timeout, invalid results, and provider errors continue through human review.
- Reuse Grafana's email notification service and configured Slack contact point delivery. Slack actions use a signed, short-lived action token and pass through the same authorization and decision service as Grafana requests; retries and replays are idempotent.
- Additive API/resource changes only. Do not change the unified storage protobuf contract or move storage responsibility between its independently deployable client and server components in the same rollout.

## Constitution Re-check

**Post-design gate**: Pass against the available repository guidance. App platform persistence avoids a legacy-schema migration; existing authorization and membership services remain the authority for grants; the durable grant ledger is necessary to satisfy FR-017 and SC-003. The only material design risk is the work required to expose and track grant-source attribution across resource, team, and organization authorization paths; keep that integration behind grant adapters and prove independent-access preservation in lifecycle tests.

## Complexity Tracking

No constitution violations are identified. The cross-domain grant adapters and durable lifecycle records are required to meet the specification's expiry, retry, and independent-access guarantees.
