# Implementation Plan: Alert Response Actions

**Feature** `001-alert-response-actions` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add an organization-wide action library to Grafana-managed alerting. One Go service admits requests from rule evaluation, responders, tests and confirmed links. It validates the execution context, collects any required votes and claims work in Grafana SQL. Notification delivery supplies per-instance links. The frontend reads the same run record from the instance, rule and library.

## Technical Context

| Area | Design constraint |
|---|---|
| Platform | Grafana server and browser UI. Use the checkout's Go 1.27.4, TypeScript/React, Node 26.13.0 and pnpm 12.21.0. |
| Dependencies | Existing rule model, state manager, embedded Alertmanager integrations, secrets service, service accounts, scoped RBAC, provisioning, Prometheus metrics, RTK Query and Grafana UI. |
| Storage | Additive Grafana SQL migrations for SQLite, MySQL and PostgreSQL. All replicas share admission and claim records. |
| Limits | Default 60 outgoing executions per organization per minute across replicas, including tests and retries. Queue eligible work until budget is available. Default HTTP timeout 10 s, maximum 60 s across redirects. Two-hour approval deadline, 4 KiB response preview, default history retention 720 h. |
| Verification | Go unit and SQL integration tests, deterministic clocks for races and timers, Jest/RTL with MSW for UI, instrumented destination and three Grafana replicas for acceptance. |

## Constitution Check

Before research, the constitution in `.specify/memory/constitution.md` contains an unratified template. The applicable gates come from AGENTS.md. Use existing alerting services, test new behavior, separate backend and frontend reviews, follow scoped alerting and documentation guidance, and review metric registration and cardinality against `contribute/backend/instrumentation.md`.

After design, the gates pass for planning. The backend exposes additive contracts first. The UI consumes these in a separate change. SQL coordination runs inside Grafana and requires no new service. The validation guide covers concurrency, permissions, redaction and compatibility. No constitutional exception is required.

## Project Structure

| Responsibility | Repository integration |
|---|---|
| Rule model and transitions | `pkg/services/ngalert/{models,rules,state,schedule,store}`, `apps/alerting/rules/kinds`, ruler and provisioning DTOs in `pkg/services/ngalert/api/tooling/definitions` |
| Admission, approval, dispatch and cleanup | New `pkg/services/ngalert/responseactions`, wired through `pkg/services/ngalert/ngalert.go`; SQL migrations in `pkg/services/sqlstore/migrations/ualert` |
| API and authorization | `pkg/services/ngalert/{api,accesscontrol,provisioning}`, file loader in `pkg/services/provisioning/alerting` |
| Notification links and templates | `pkg/services/ngalert/notifier`, notification receiver integrations and email templates |
| Frontend | `public/app/features/alerting/unified/{api,components,rule-editor,rule-list,navigation}`, existing rule-detail and alert-instance surfaces |
| Operations | `pkg/setting`, `conf/defaults.ini`, `pkg/services/featuremgmt`, `pkg/services/ngalert/metrics`, usage statistics and `docs/sources/alerting` |

## Delivery sequence

1. Land the optional rule fields, library, encrypted configuration, RBAC grants and SQL lifecycle behind the disabled release flag. Regenerate rule schemas and adapters, Swagger, Wire where affected and feature toggles. Verify old rules and clients through read, update, export and import. Enable only after every writer understands attachments.
2. Connect admission to evaluation and manual/test APIs. Implement the four Grafana operations and HTTP transport, transactional votes and bounded attempt history. Gate execution at admission and immediately before dispatch. On disable, suspend queued dispatch and continue deadlines and retention.
3. Integrate per-alert links with real and preview templates, grouped notifications, approval routing and thread feedback. Deploy authenticated and public confirmation routes alongside the API.
4. Deliver the UI separately. Include library CRUD and test, attachment inputs and mode in rule editing, manual Run buttons, confirmation, approval progress, rule-detail last status, and three permission-filtered entrances to the same run. Display errors and sanitized exchanges with Copy as curl.
5. Publish file provisioning examples and AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes. Coordinate provider acceptance fixtures for the 13.3 resource and rule-group block. The provider release is an external deliverable. Register bounded metrics once per Grafana registry and validate the terminal summary and usage counts.
6. Target 13.3 preview on March 24, 2027 with `alertingResponseActions` off by default and Cloud availability April 7. Review design-partner results and preset gallery at GA review. Target 13.5 on June 16 with the toggle on by default. Keep the instance setting enabled by default throughout.

## Design artifacts

[Research decisions](research.md) · [Data model and concurrency](data-model.md) · [Interface contracts](contracts/response-actions.md) · [Validation guide](quickstart.md)

## Release acceptance tracking

| Milestone | Target | Evidence and status |
| --- | --- | --- |
| Grafana 13.3 preview | March 24, 2027 | Preview toggle defaults off and the instance setting defaults on. Release pending. |
| Grafana Cloud | April 7, 2027 | Cloud rollout pending. |
| Partner validation | Before GA review | 0 of 4 unaided exercises recorded. At least 3 successful exercises required. |
| Preset gallery | GA review | Review pending. |
| Grafana 13.5 default-on | June 16, 2027 | Pending acceptance review and release decision. |
