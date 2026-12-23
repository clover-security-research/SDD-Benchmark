# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Add an organization-wide response action library and a durable execution service for Grafana-managed alert rules. Extend the managed alert rule resource with action attachments, persist actions, runs, approvals, and response-link operations in SQL, and execute work through a clustered worker that uses durable claims and deduplication. Use Grafana's secret service for protected credentials, existing rule authorization for visibility, and generated alerting resource schemas and API clients for the UI and provisioning contract. A signed confirmation flow handles unauthenticated acknowledgement and silence; action execution and approval stay behind Grafana authentication.

## Technical Context

**Language/Version**: Go 1.27.4 (repository `go.mod`), TypeScript/React, CUE for alerting resource schemas.

**Primary Dependencies**: Existing Grafana alerting services (`pkg/services/ngalert`), Grafana SQL store and migrations, secret service, RBAC/access control, managed alert rule resource APIs (`apps/alerting/rules`), generated `@grafana/api-clients`, and existing notification/template integrations. No new runtime dependency is planned.

**Storage**: Grafana's SQL database for organization actions, encrypted secret material, run records and attempts, approvals, acknowledgement records, response-link idempotency, and durable worker/outbox state. Rule attachments remain part of the managed alert rule resource and its existing provisioning representation. Use the secret service for encryption at rest; never put plaintext protected values in logs, API responses, or run history views.

**Testing**: Go unit and SQL integration tests following Grafana backend testing classification; frontend Jest/React Testing Library tests with generated API clients and MSW; CUE/schema and generated-client validation; API contract and provisioning compatibility checks. Use `testing/synctest` for Go time-based behavior where supported. This plan records validation commands in `quickstart.md`; no tests are run as part of the planning step.

**Target Platform**: Grafana server deployments supported by the repository (Linux and other supported server platforms), single- and multi-replica deployments, and supported notification providers.

**Project Type**: Full-stack web application feature spanning Grafana backend services, resource/API schemas, notification integrations, and React alerting UI.

**Performance Goals**: Enforce the spec's default organization limit of 60 action runs per minute. Keep run enqueueing non-blocking for alert evaluation; run HTTP requests with a 10-second default timeout and 60-second maximum. Capture at most 4 KiB of each HTTP response body. Approval and run views use paginated history queries.

**Constraints**: Feature availability is operator-controlled and off by default for public preview; organization admins can disable response links. Do not execute local commands or scripts. HTTP action URLs are external destinations and require SSRF-safe validation and outbound request controls. Grafana API actions accept only same-instance relative paths and execute with an organization-managed identity. Every cross-replica state transition and approval decision must be idempotent. Keep request/response credentials redacted in viewer-facing data and safe curl output. Rule access controls run visibility.

**Scale/Scope**: Organization-shared action library; rule-scoped attachments; action runs and approvals across Grafana replicas; default 30-day history retention. Initial support is limited to Grafana-managed alert rules and the action/notification operations in the feature specification.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains template placeholders and no ratified project-specific principles or gates. No constitution rule can therefore be evaluated as a binding gate. Apply the repository's concrete `AGENTS.md` guidance: follow existing patterns, keep changes focused, write tests for implementation, honor backend/frontend testing conventions, and keep separate backend/frontend changes aligned with their release cadences.

**Pre-design gate**: PASS with the above repository guidance. No justified constitution exception is identified. The feature's full scope spans backend, frontend, alerting resource schemas, notification providers, and provisioning; implementation should coordinate those pieces while keeping deployable backend and frontend changes separable.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── response-actions-api.md
└── tasks.md                 # Phase 2 output; not created in this step
```

### Source Code (repository root)

```text
apps/alerting/rules/
├── kinds/v1beta1/alertRule_spec.cue       # action attachment schema
├── kinds/v0alpha1/alertRule_spec.cue      # compatibility schema if supported
└── pkg/apis/alerting/                     # generated API and schema types

pkg/services/ngalert/
├── responseactions/                       # action, run, approval, worker, and link services
├── api/                                    # authenticated action and run endpoints
├── schedule/                               # firing/resolution transition enqueue integration
├── notifier/                               # response-link template and payload integration
└── store/                                  # schema/service registration as appropriate

pkg/services/sqlstore/migrations/           # action/run/approval/link tables and indexes
pkg/services/featuremgmt/                   # generated response-actions feature toggle
public/app/features/alerting/unified/
├── components/response-actions/            # action library, editor, test, and run views
├── rule-editor/                             # attachment configuration
└── api/                                     # generated API client usage/wrappers
```

**Structure Decision**: Extend the existing managed-rule CUE/API model for attachments and place execution and history behavior in a focused `pkg/services/ngalert/responseactions` service integrated with the existing scheduler, alerting API, notifications, and SQL migration system. Keep the UI in the unified alerting feature. Reuse Grafana's generated resource/API client workflow instead of hand-maintaining frontend request types. The exact service registration and generated-file locations should follow current Wire and app-generation conventions discovered during implementation.

## Design Decisions

- Persist action definitions and execution history in Grafana SQL. Encrypt protected headers through the existing secret service. Rule attachments refer to an action UID; each run records the action revision and a safe request snapshot so edits do not rewrite history.
- Have the evaluator/scheduler publish transition events to a durable outbox. A unique key based on organization, rule UID, alert instance fingerprint, transition/episode identity, and attachment prevents duplicate automatic runs across repeated evaluations and replicas. A leased worker claims jobs atomically and rechecks feature state and rule/action availability before execution.
- Route manual runs and approval decisions through authenticated, permission-checked API operations. Pending approvals are persisted and expire after two hours. Only distinct eligible approvers other than the requester count; reject, expiry, and duplicate decisions are terminal/idempotent as specified.
- Implement acknowledgements and silences as signed response-link operations. GET renders a confirmation and never mutates alert state; an explicit POST performs the operation idempotently. Tokens bind organization, rule, alert instance, permitted operation, and allowed parameters. Recheck rule existence and organization disablement on confirmation. Run/approve links only carry navigation context and require normal Grafana authentication.
- Execute Grafana operations through internal service interfaces where available. For the generic authenticated Grafana API action, reject absolute URLs and constrain paths to the same Grafana instance; use the organization's managed service identity with the narrowest available permissions. Treat external HTTP actions as untrusted outbound requests: validate URL schemes/hosts, apply timeout and response limits, and follow Grafana's outbound network controls.
- Capture network and server failures for automatic HTTP actions with no more than two retries after the initial attempt. Keep attempts associated with the same run. Do not retry authorization failures, template failures, rejected approvals, or manual runs unless later product decisions explicitly change the spec.
- Enforce RBAC at API and service boundaries. Run-list queries must also verify read access to their associated rule; organization scope alone must not grant run visibility. Redact protected values from action reads, attempt data returned to viewers, logs, and curl output.
- Add an operator feature toggle for rollout (off by default during public preview), plus the operator execution limit/retention settings and organization link-disable setting. Clean expired runs and terminal link idempotency records according to retention without deleting history still needed by pending approvals.

## Complexity Tracking

No constitution violations requiring an exception were found. The feature does span several existing subsystems because the spec requires action authoring, clustered execution, approvals, rule attachments, notification actions, and history. The structure above keeps that work within the repository's alerting service and generated resource patterns.

## Post-design Constitution Check

PASS under the available repository guidance. The constitution remains an unfilled template, so there are no additional ratified gates to re-evaluate. The design uses existing languages, secret handling, SQL migrations, alerting resource schemas, RBAC, and frontend API-client conventions; no new dependency or new project type is proposed.
