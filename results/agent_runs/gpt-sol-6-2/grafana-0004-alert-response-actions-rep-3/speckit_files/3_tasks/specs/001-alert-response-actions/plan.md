# Implementation Plan — Alert Response Actions

**Spec Kit branch** `001-alert-response-actions` (detached checkout)  
**Date** 2026-12-08  
**Input** [Feature specification](spec.md)

## Summary

Add an org-scoped action library, shared run orchestration, rule attachments and notification response links to Grafana-managed alerting. All execution paths converge on one approval, authorization, dispatch and evidence pipeline. Use the existing alerting database and Grafana services so alerting replicas can coordinate without an additional broker.

## Technical Context

| Area | Design |
|---|---|
| Languages | Go 1.27.4, TypeScript 6, React 19.2.8, Node 26.13.0 and pnpm 12.21.0 |
| Dependencies | Grafana SQL store, access control, service accounts, secret storage, alerting notifier and notification templates, generated RTK Query clients, react-hook-form and Grafana UI |
| Storage | Portable Grafana migrations for SQLite, PostgreSQL and MySQL. HA uses the deployment's shared DB. |
| Testing | Go unit, integration and race tests, React Testing Library with MSW, alerting Playwright and receiver/provider contract checks |
| Platform | Grafana server and web UI, embedded Grafana Alertmanager, existing Grafana HA and Grafana Cloud deployment models |
| Performance | Three replicas and 100 continuously evaluated instances in the HA acceptance test. Keep I/O off evaluator paths and page history after permission filtering. |
| Constraints | Default 60 attempts per org per minute, 30-day terminal run retention, 4 KiB response preview, 60-second max HTTP timeout and two-hour approval window |
| Release | 13.3 preview off by default, 13.5 GA on by default. The instance setting defaults enabled. External notifier and Terraform releases are preview dependencies. |

## Constitution Check

The constitution file contains template placeholders and establishes no ratified gates. Before Phase 0, repository guidance permitted extending the existing alerting components and using colocated tests and existing dependencies.

After Phase 1, the design passes the applicable repository checks. It keeps business logic in the alerting service, uses portable migrations and generated clients, retains legacy rule compatibility and defines backend and frontend validation. Stage backend and frontend changes in separate reviewable PRs. Review metrics against the instrumentation guide and use the docs guide for product documentation.

## Project Structure

```text
specs/001-alert-response-actions/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── management-api.md
    └── response-links.md
```

| Source | Planned integration |
|---|---|
| `pkg/services/ngalert/{api,accesscontrol,store,models}` | Versioned API, rule-scoped authorization, canonical state and run storage |
| `pkg/services/ngalert/responseactions` (new) | Orchestration, approval, execution, evidence, links and retention |
| `pkg/services/ngalert/{schedule,state,state/historian}` | Live evaluation observation and timeline integration |
| `pkg/services/ngalert/{notifier,metrics}` and `emails/templates` | Alertmanager resolver, template preview, delivery and metrics |
| `pkg/services/sqlstore/migrations/ualert`, `pkg/setting`, `conf/defaults.ini`, `pkg/services/featuremgmt` | Schema, instance settings and rollout |
| `apps/alerting/rules`, `pkg/services/ngalert/api/tooling/definitions`, `pkg/services/provisioning/alerting` | Rule versions, conversion, legacy APIs and file provisioning |
| `public/app/features/alerting`, `packages/grafana-api-clients` | Generated API clients, library, rule editor, runs, alert actions and confirmation |
| `docs/sources/alerting`, Terraform provider repository | Usage and AWX, Rundeck, Jenkins, GitHub and Kubernetes examples, provider release |

## Design sequence

1. Extend the rule model, both AlertRule schema versions and legacy ruler/provisioning conversions. Preserve omitted fields during legacy writes, including when disabled. Apply explicit empty arrays as clears. Preserve attachments through reads, exports and version restore. Keep stable attachment UIDs during edits.
2. Add durable storage, feature settings and scoped roles. Capture live evaluated observations from `schedule/alert_rule.go` after state processing and before notification filtering. Use a transactional episode watermark and retry admission failures with the original observation. Connect run writes to all three views through one permission-filtered read path.
3. Add validators, notification-context rendering, encrypted snapshots, approval transitions and workers. Use SQL leases and fenced completion. Admit every attempt transactionally. Retry only automatic-origin network errors and unsuccessful 5xx, with one- and two-second backoff. Give external jobs a stable run idempotency key. Stop expired, rejected, deleted or revoked work at the last state check before dispatch.
4. Add notification issuance, sample preview, confirmation and approval notices. Release receiver changes with matching integration tests. Use current rule and org checks on confirmation, and require explicit user action. Integrate accessible history, action forms and run evidence with generated clients, Grafana UI and frontend OpenFeature hooks.
5. Add terminal-run pruning, usage statistics, trace-safe logs and bounded-label metrics. Count runs by type, trigger and state, durations by type, decisions and link operations. Register metrics once. Log org, rule, action, run, trigger, state and duration without payloads. Report counts by action type and attachment mode and the link-triggered run share. Validate upgrades, disabled-flag behavior and provider round trips before preview.

Requirements FR-001–012 are covered by the model, management contract and orchestration. FR-013–016 by the link contract and delivery integration. FR-017–023 by history, evidence, settings, authorization and telemetry. FR-024 depends on the provider and documentation deliverables. The quickstart covers SC-001–005.
