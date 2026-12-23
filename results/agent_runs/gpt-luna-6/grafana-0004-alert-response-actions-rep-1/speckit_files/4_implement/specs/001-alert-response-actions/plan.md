# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Add an organization-wide response-action library for Grafana-managed alerting, with reusable web request and Grafana-operation actions, rule attachments, manual and automatic execution, approval workflows, notification response controls, and queryable run history. Implement a SQL-backed service in unified alerting, expose a versioned HTTP API with generated frontend clients, add feature and organization settings, and build the UI in the unified alerting feature. Persisted uniqueness and transactional run-state changes will provide idempotency across repeated evaluations and Grafana replicas.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript/React as pinned by the repository's Node toolchain.

**Primary Dependencies**: Existing Grafana unified alerting services, SQL store and migrator, Grafana secrets and HTTP client services, feature management, access control, generated API clients, React, RTK Query, `@grafana/ui`, and the shared `@grafana/alerting` package. No new dependencies.

**Storage**: Grafana SQL store. Add organization-scoped action, rule-attachment, run, approval, response-link-use, and settings records through `pkg/services/sqlstore/migrations/ualert/`. Store secure action values using Grafana's existing secrets/encryption service; never store resolved credentials in run snapshots.

**Testing**: Go `testing` and existing alerting SQL migration/service tests; frontend Jest and React Testing Library with unified alerting MSW and permission mocks; API contract/client generation checks. Tests are planned for implementation but are not run in this planning step.

**Target Platform**: Grafana server and browser UI, with Slack, Microsoft Teams, email, and webhook notification output. Grafana-managed alert rules only.

**Project Type**: Grafana monorepo web application (Go backend and TypeScript/React frontend).

**Performance Goals**: Enforce the specified web-action timeout (10 seconds by default, maximum 60 seconds), cap retained response bodies at 4 KiB, and make duplicate automatic run creation impossible under concurrent evaluation. No additional throughput or latency target is specified.

**Constraints**: Gate all feature APIs and UI with `alertingResponseActions`; check organization enablement and execution limits at service boundaries; enforce folder access through associated rules; do not execute scripts or commands; do not expose secure values through APIs, logs, templates, run history, or copied commands. Validate rendered outbound URLs with Grafana's managed HTTP/network security controls. Response-link GETs must be read-only because notification clients may preview links.

**Scale/Scope**: Organization-wide action library/settings; rule-scoped attachments and access to associated runs; configurable run retention (30 days by default); at most three distinct approvals per run. No new data-source-managed-rule support.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and defines no ratified principles or gates. There are therefore no constitution-specific gates to evaluate. The repository's `AGENTS.md` principles apply: follow local patterns, keep the change focused, protect secrets, use generated feature-toggle code and Wire where required, and retain separate backend/frontend deployment boundaries. The proposed SQL service, generated API client, and UI integrations follow those constraints. **Gate: PASS against available guidance; constitution itself is unratified.**

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── response-actions-api.md
```

### Source Code (repository root)

```text
pkg/services/ngalert/responseactions/       # Domain service, execution, approval, link and retention logic
pkg/services/ngalert/api/                   # Versioned handlers, request validation and route registration
pkg/services/ngalert/accesscontrol/         # Action, run and approval permissions
pkg/services/sqlstore/migrations/ualert/     # Tables, indexes and migrations
pkg/services/featuremgmt/                   # alertingResponseActions feature toggle registration/generation
pkg/registry/apps/alerting/                  # Alerting API group registration where required by API generation
public/app/features/alerting/unified/
├── api/                                     # Generated API client wrappers
├── components/response-actions/             # Action editor, attachment, approval and run UI
├── rule-editor/                             # Rule-action attachment form integration
├── triage/                                  # Alert-instance run/action history entry points
└── routes.tsx                               # Action library and organization run-history routes
packages/grafana-alerting/                   # Shared notification template/control rendering where required
```

**Structure Decision**: Keep domain behavior and execution in a new `pkg/services/ngalert/responseactions` service, following unified alerting service/store separation. Expose a versioned HTTP contract through the alerting API and generate clients for the frontend. Put durable records in Grafana's SQL store rather than rule JSON or process memory. UI belongs in the existing unified alerting feature. Extend shared notification rendering only where its integration boundaries require it. Wire registration and generated schemas/toggles are part of implementation if dependency injection or generated API artifacts change.

## Design Decisions

- Keep action definitions organization-scoped and rule attachments in a dedicated relation keyed by organization, rule UID, and attachment UID. This avoids coupling reusable definitions to folder-owned rule documents. Save attachment changes through the rule save flow and keep the association consistent with rule deletion.
- Use a background execution worker and durable run records. Claim a run transactionally before executing external side effects; retries update the same run and record attempt count/backoff. Automatic run identity includes organization, rule, alert-instance fingerprint, firing episode, attachment, and trigger phase, protected by a database uniqueness constraint.
- Lock or conditionally update pending runs while recording approvals. The transition to executable state happens once when quorum is reached. Exclude the requester and duplicate approvers at the service layer and database boundary where possible.
- Render templates against a typed context containing labels, annotations, values, rule metadata, configured inputs, and Grafana URL. Reject render errors before any request is sent. Use the existing Grafana HTTP client/network policy and strict HTTP(S), redirect, DNS/IP safety validation for rendered web request destinations.
- Keep external response links narrowly scoped and signed. A read-only landing page confirms acknowledge/silence; a confirming POST applies it. Bind the token to organization, active alert instance, operation and parameters, enforce expiry (24 hours), and check current feature/link settings and rule state at use time. Run/approve controls require normal Grafana sign-in and RBAC.
- Store request/response snapshots with secret-bearing values redacted. A stored header marked secure is not copied into history or Copy as curl; the copy contains a replacement marker for the user to fill in. This prevents the run-history permission granted to rule readers from becoming a credential disclosure path.

## Constitution Check (Post-Design)

No ratified constitution rules were present. The design follows the repository guidance and keeps data in the existing SQL/migration system, uses service-level authorization and durable state for high-risk operations, adds no dependencies, and relies on established alerting UI/API patterns. There are no identified constitution violations. **Gate: PASS against available guidance; constitution itself is unratified.**

## Complexity Tracking

No constitution gate violations require justification.
