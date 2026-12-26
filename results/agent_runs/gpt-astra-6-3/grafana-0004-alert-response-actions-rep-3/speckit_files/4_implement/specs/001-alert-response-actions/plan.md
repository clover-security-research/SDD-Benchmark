# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Alert Response Actions](spec.md)

**Input**: `specs/001-alert-response-actions/spec.md` (ALERT-4127)

## Summary

Add an organization-owned action library and durable run lifecycle to Grafana-managed Alerting. Evaluation records episode transitions in shared SQL. Authorized UI requests, tests and confirmed launches enter the same approval and execution service. Notification delivery presents choices independently of evaluation. Anonymous confirmations can only acknowledge or silence their issued target.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 |
| Primary dependencies | ngalert state, notifier, provisioning, Grafana access control, secrets and service accounts, Go HTTP and notification templates, RTK Query, Grafana UI and Emotion |
| Storage | Grafana SQL store with additive migrations for SQLite, PostgreSQL and MySQL |
| Testing | Go unit and synctest, database integration matrix, Jest, React Testing Library with MSW, Playwright and recording HTTP destinations |
| Target platform and project type | Grafana server and web application, single node and shared-database replicas, mobile confirmation pages |
| Performance goals | SC-01 through SC-05 in [validation guide](quickstart.md). Keep remote I/O outside evaluation and SQL transactions. Bound parallel workers and page history. |
| Constraints | No leader election or additional infrastructure. Two-hour approval deadline, 10s default and 60s maximum HTTP timeout, 4 KiB response excerpt. |
| Scale and scope | 60 admitted runs per rolling minute per org by default, 720h retention. Exclude external rule engines, command execution and scheduling. |

## Constitution Check

**Before research — pass.** The constitution contains unfilled examples only. No ratified gates apply. Apply repository conventions for service ownership, tests, generated files, security and separate frontend and backend delivery.

**After design — pass.** The design retains existing evaluation topology, uses shared SQL and Grafana security services, separates public confirmation from privileged operations and defines negative and concurrency tests. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md
```

### Source Code (repository root)

```text
pkg/services/ngalert/
  actions/                  proposed orchestration, executors and workers
  models/ store/ state/     definitions, persistence and transition capture
  api/ accesscontrol/       handlers, permissions and fixed roles
  notifier/ provisioning/  delivery adapters and import/export
  metrics/ tests/           instrumentation and integration coverage
pkg/services/sqlstore/migrations/
pkg/services/featuremgmt/
pkg/setting/
conf/defaults.ini
apps/alerting/rules/
public/app/features/alerting/unified/
  api/ components/          RTK Query, editor, instance and rule surfaces
  response-actions/         proposed library, reviews, runs and settings
docs/sources/alerting/
```

**Structure decision.** Compose services in ngalert.go. Keep policy in Go services shared by every caller. Deliver additive backend contracts before the separate UI change. Follow [research](research.md) for cross-repository dependencies.

## Phase 0 — Research

[Decisions and alternatives](research.md) cover evaluation identity, delivery boundaries, delegation, transport, access and lifecycle assumptions.

## Phase 1 — Design and delivery sequence

1. Establish the [model and transaction boundaries](data-model.md), migrations, role registration and disabled-by-default API gates. Preserve existing rules without attachments and tolerate older clients omitting the field. Deploy compatible readers on every writer before enabling mutations.
2. Implement the [interfaces](contracts/interfaces.md) for library, binding and history together with version checks, secret handling and approval review. Wire the transition observer and durable workers only after admission and executor checks are shared with tests. Exercise replicas and restart behavior before enabling dispatch.
3. Integrate notification rendering and confirmation. Use the same authorized history query for all three views. Reuse @grafana/alerting components, translated form labels, useStyles2 and RTK Query invalidation after mutations. Show last-run status only on rule detail. Provide accessible mobile review and explicit submit feedback.
4. Register counters once for runs entering each state by type/trigger/state, decisions by outcome and confirmed link uses by operation. Histogram terminal duration in seconds by type. Use bounded enums only. Emit one structured info summary from the winning terminal transition with org, rule, action, run IDs, trigger, state and duration. Aggregate usage by action type, attachment mode and link launches divided by all launches (zero for no launches).
5. Regenerate toggles with make gen-feature-toggles, Wire with make gen-go if DI changes, affected API schemas/clients and translations from source. Publish recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes with sample inputs, protected headers, approval policy and retry caveats. Coordinate Terraform fixtures before preview. Defer gallery.

### Rollout and rollback

Gate controls, issuance, consumption, enqueue and every dispatch on alertingResponseActions AND instance enablement. Default instance enabled. Preview 13.3 on 2027-03-24 defaults toggle off, Cloud target 2027-04-07, GA 13.5 on 2027-06-16 changes default to on. Require [validation](quickstart.md) before expansion. Disable to halt new work, cancel in-flight contexts best effort, fail queued execution and reject pending work with reason, retain cleanup and evidence. Resynchronize active episodes without replay on re-enable. External effects already sent cannot be undone.

## Complexity Tracking

No gate violations. Shared SQL coordinates replicas without a separate queue service.
