# Implementation Plan: Access Requests

**Branch**: `001-access-requests` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-access-requests/spec.md`

## Summary

Add a first-party, organization-scoped access request service for temporary resource permissions, team membership, and organization role elevation. The backend owns request and policy state, approval decisions, grant attribution, notifications, and expiry/revocation. It delegates effective permission and membership changes to Grafana's existing access-control, organization, and team services. A React feature provides request, review, policy, grant, and organization settings views. Email uses Grafana's notification service; Slack actions and on-call checks use explicit provider adapters because the repository has no core inbound Slack decision or generic on-call eligibility service.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6 (repo package alias), React

**Primary Dependencies**: Grafana service registry/Wire, `pkg/services/accesscontrol`, organization/team/folder/data source services, `pkg/services/notifications`, Grafana React/UI and RTK Query conventions, Slack interaction signing, provider-specific on-call adapters

**Storage**: Grafana SQL store and registered migrations, compatible with SQLite, MySQL, and PostgreSQL. Store request, policy, decision/event, grant, grant-owned mutation, and notification delivery state separately from domain permission tables. Store provider secrets through Grafana's secure settings/secrets mechanisms.

**Testing**: Go unit and SQLite tests plus SQL migration coverage; backend integration tests for cross-service access changes; frontend Jest and React Testing Library tests. Use `testing/synctest` rather than sleeps for time-driven Go tests where applicable. This plan does not run tests.

**Target Platform**: Grafana OSS/Enterprise server and browser frontend; instance and organization feature settings gate availability.

**Project Type**: Grafana monorepo web application (Go backend and React/TypeScript frontend)

**Performance Goals**: 95% of grants ended or reverted within two minutes of expiry; confirmed on-call requests granted within one minute. Background processing must batch due grants/reminders and be idempotent across replicas.

**Constraints**: Preserve normal Grafana authorization semantics; support multi-org routing; do not reveal data source credential secrets; reject self-approval and stale approvers; expiry/revocation must preserve independently granted permissions and role changes; Slack callbacks must be signature-verified and replay-safe; custom HTTPS on-call lookups must be timeout-bounded and protected against SSRF. No ratified constitution principles are present in `.specify/memory/constitution.md`; it contains only template placeholders.

**Scale/Scope**: New request/policy APIs and frontend feature; persistent records for requests, decisions, grants, events, and deliveries; approval policy administration for folders, teams, data sources, and organizations; cross-org request routing; Slack and four on-call provider families; one lifecycle-bound expiry/reminder worker. Exact tenant volumes are not specified, so indexes and bounded batch processing are required.

## Constitution Check

The constitution file is unfilled template text, so it defines no enforceable project-specific gates. No design violation is identified. This plan follows repository `AGENTS.md`: use existing domain services and patterns, keep changes within the backend and frontend feature areas, include focused tests during implementation, and do not push without human review.

**Gate: PASS** — no ratified constitution constraint is violated; repository guidance is reflected in the design.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── access-requests.openapi.yaml
└── tasks.md                 # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
pkg/services/accessrequests/             # Domain models, service interfaces, validation, policy resolution
pkg/services/accessrequests/accessrequestsimpl/ # SQL store, service implementation, grant adapters, worker
pkg/services/sqlstore/migrations/        # Registered schema migration for requests, policies, events, grants
pkg/api/accessrequests/                  # HTTP handlers and request/response DTOs
pkg/server/wire.go                       # Service and API dependency registration
public/app/features/access-requests/     # React pages, components, API client, state, tests
public/app/routes.ts                     # Feature routes, including denied-resource request entry points
pkg/services/featuremgmt/                # Instance feature toggle registration
conf/defaults.ini                        # Instance maximum duration and cross-org defaults if config-backed
```

**Structure Decision**: Follow Grafana's Go service/API separation and feature-local frontend structure. Keep Access Requests as a focused backend domain service rather than adding workflow logic to dashboard, folder, data source, team, or organization APIs. The implementation must call those domains through their supported service interfaces. Register its SQL migration through the existing migration registry and its lifecycle worker through Grafana's background service/Wire conventions.

## Design Decisions

- Request creation resolves the target organization, request home, inherited policy, current approvers, and sanitized resource summary on the server. Client-supplied home or organization values are treated as hints and must be validated against the target and the integrated-workflow authorization.
- Store immutable approval requirements and resolved approvers on each request so later policy edits do not silently change an in-flight decision. Re-check the deciding user's current authority at decision time. Organization administrators remain an organization-wide fallback.
- Model two-approval decisions as separate decision records: any authorized denial finalizes denial; approval finalizes only when the required count is reached. Persist transition and notification outbox changes transactionally; dispatch notifications asynchronously and idempotently.
- Apply permissions through Grafana's permission services and store the grant-owned assignment/provenance separately. Revoke only the assignment created for that grant. For organization roles, record the previous and granted roles and restore only if the current role still equals the grant's role. Record whether a cross-org membership was created by the grant and remove it only when it remains unchanged and has no independent use.
- Provide a supported team membership mutation interface in the team service rather than calling HTTP handlers, private SQL, or implementation hooks. Temporary membership is attributed to its grant; permanent membership is accepted only by policy.
- Run due-grant expiry and reminders in a cancellable background service with a short interval, bounded batches, a server lock/claim strategy, UTC timestamps, and conditional state transitions. Design for at-least-once scans and idempotent effects so multiple Grafana replicas cannot double-apply decisions or removals.
- Use a server-side `OnCallProvider` interface. IRM, PagerDuty, Opsgenie, and custom HTTPS adapters must return a positive, unambiguous match before automatic approval; any timeout, error, or uncertainty takes the normal approval path. Keep credentials server-side, apply strict timeouts, and constrain custom HTTPS egress.
- Slack decisions use an explicit interaction endpoint associated with a notification created for the request. Verify Slack's signed request, timestamp, action, request/notification association, and mapped Grafana identity; reject replayed or unauthorized actions. The current Slack contact-point delivery path does not provide inbound decision callbacks by itself, so implementation must establish an action-capable destination/configuration and keep Grafana decisions available if that integration is not configured.
- Direct-link request context is served by a dedicated authenticated endpoint that does not require the target's read permission. It returns only a sanitized summary, and must not use that exception to expose dashboard data, datasource credentials, or unrelated organization metadata.

## Constitution Check (post-design)

The post-design review reaches the same result: the constitution remains unratified template text, and the proposed separation, explicit authorization checks, migration-backed persistence, and focused tests align with repository guidance.

**Gate: PASS** — no unresolved constitution violation or technical clarification remains. The implementation-specific compatibility checks are recorded in [research.md](research.md).

## Complexity Tracking

No constitution violations require an exception. The multiple provider adapters, persistent grant provenance, and locked expiry worker are required by the feature's on-call, cross-org, and safe-expiry requirements; they remain inside the existing Grafana service architecture.
