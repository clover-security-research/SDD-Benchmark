# Implementation Plan | Alert Response Actions

**Feature** `001-alert-response-actions` · **Checkout** detached HEAD `688b14290a6` · **Date** 2026-12-08 · **Input** [feature specification](spec.md)

## Summary

Add organization-owned response actions to Grafana-managed alerts. Persist attachments on rules and coordinate executions, approvals and retries through Grafana's SQL database. Expose one run history across rule and instance views, and extend the notification renderer with explicit confirmation links. Deliver the backend and frontend in separate PRs, with the preview flag off during integration.

## Technical Context

| Area | Choice |
|---|---|
| Language and framework | Go 1.27.4 with ngalert, Grafana HTTP API and App SDK rules. TypeScript 6 and React 19 with pnpm 12.21.0 and Node 26.13.0. |
| Dependencies | Grafana SQLStore, secrets and access-control services, pinned `github.com/grafana/alerting` notification library, generated RTK Query clients, React Hook Form, Grafana UI and Emotion. |
| Storage | Grafana's supported SQLite, MySQL and PostgreSQL databases. Retain history for 30 days by default. |
| Testing | Go service and API tests, SQL integration matrix, Jest/React Testing Library with MSW, controlled notification and destination fixtures. |
| Target and scope | Grafana server and web UI, both standalone and HA. Grafana-managed rules, existing Slack/Teams/email/webhook integrations and Terraform preview support. |
| Capacity and constraints | Default cap 60 outbound attempts per org in rolling 60 seconds, 10-second default and 60-second maximum HTTP timeout, 4 KiB response body preview, two-hour approval deadline. Use bounded in-process workers and SQL coordination. |

## Constitution Check

The constitution file is an unfilled template. The repository and scoped alerting AGENTS instructions govern the plan.

| Gate | Before research | After design |
|---|---|---|
| Follow Grafana conventions and keep scope focused | Pass, plan within ngalert and unified alerting | Pass, reuse SQLStore, App SDK conversions, ngalert lifecycle, generated clients and existing notifier services. |
| Test new behavior and compatibility | Pass, plan targeted backend and frontend coverage | Pass, quickstart covers database concurrency, rule round-trips, authorized visibility and notification confirmation. |
| Protect credentials and authorization | Pass, require encrypted settings and org/folder scopes | Pass, use scoped execution identity, policy-aware transport, approval transactions and one redaction path. |
| Separate frontend/backend PRs and follow instrumentation guidance | Pass | Pass, backend and contract land under disabled flag, frontend consumes the generated client, metrics use bounded enums. |

## Project Structure

| Area | Repository paths |
|---|---|
| Response action service and persistence | New `pkg/services/ngalert/responseactions/`, existing `pkg/services/ngalert/{api,accesscontrol,store,metrics}/`, `pkg/services/sqlstore/migrations/ualert/` |
| Rule and scheduler integration | `pkg/services/ngalert/{models,prom,schedule,store/rules}/`, `pkg/services/ngalert/api/compat/`, `pkg/services/provisioning/alerting/`, `apps/alerting/rules/`, `pkg/registry/apps/alerting/rules/` |
| Notification and email | `pkg/services/ngalert/notifier/`, `emails/templates/ng_alert_notification.mjml` and generated email assets |
| Frontend | `public/app/features/alerting/routes.tsx`, `public/app/features/alerting/unified/{api,components,rule-editor,rule-list,navigation}/`, `packages/grafana-api-clients/` |
| Settings, telemetry and release docs | `pkg/services/featuremgmt/`, `pkg/setting/`, `conf/defaults.ini`, `pkg/infra/usagestats/`, `docs/sources/alerting/` |
| Design artifacts | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), [validation guide](quickstart.md) |

## Phase 0 | Research

Use [research decisions](research.md) to resolve service boundaries, durable episode identity, retries, scoped identity, authenticated links and release dependencies.

## Phase 1 | Design

### Backend foundation and rule round-trip

Introduce additive SQL migrations, response action library storage and ngalert API registration. Add fixed roles for library read, library write and approval with default Viewer/Editor/Admin grants as specified, plus a manual run permission for Editors and Admins. Compose each run, test and approval operation with existing rule-folder checks. Test the API with explicit user/team permissions and mixed-visibility listing pages. Wire dependencies and generated API clients through existing workflows.

Extend the shared AlertRule model and SQL current/version rows. Update compatibility conversion in `pkg/services/ngalert/prom/`, legacy provisioning converters, rule App SDK version schemas and generated types, storage bridges and file provisioning. Verify group writes, provenance, update masks or absent/empty field handling, version restore, import/export and old records.

### Execution and approval

Observe live successful evaluations in `pkg/services/ngalert/schedule/alert_rule.go` after `ProcessEvalResults`. Use canonical labels and the scheduled evaluation tick. Handle resolution from the live missing-series path, retain active episodes through Recovering and fence old rule evaluation revisions. Exclude backtesting, evaluation previews and deletion cleanup. Use the shared episode transition transaction for enqueue. Exercise late and repeated observations, transient database failure and scheduler restarts.

Use ngalert's lifecycle context for bounded polling of approved and retry-due runs. Reserve attempts and enforce org limits transactionally. Apply a dispatch deadline, classify outcomes, and use backoff for observed retryable automatic failures. Keep approval notices as durable work with bounded retries alongside the run. Use the same execution entry for test, manual, link, firing and resolve runs. Use the secrets service, existing notification template language and scoped Grafana service identity. Apply runtime destination policy using the actual network/proxy route. Support built-in silences, annotations and pause through their existing Grafana services. Treat custom Grafana requests as scoped operations with an explicit route authorization and normal service checks.

### Notification and UI contracts

Extend the org-aware notifier adapter in `pkg/services/ngalert/notifier/alertmanager.go`. Coordinate the pinned upstream alerting module change for per-alert rendering hooks, reusable webhook networking, default Slack/Teams/webhook controls and the template helper. Update the HTML email template and generated output. Extend `notifier/templates.go` for inert preview data and reuse the existing silence service for confirmation. Verify notification grouping, subpath deployments, signed-out confirmation and Slack thread behavior. The module pin and Terraform provider integration are release dependencies.

Build the organization library and Runs pages, rule attachment editor, run detail and approval surfaces in unified alerting. Integrate the Runs tab and existing instance timeline through the common run API, alongside manual invocation in the list and instance view. Use generated clients and colocated MSW behavior tests. Make permission and feature gates consistent across routes, navigation and backend.

### Operational rollout and acceptance

Add a server and frontend feature toggle, retention and attempt-limit settings, separately revocable org-level response links, and batched history deletion. Use `pkg/services/ngalert/metrics/` for run counts by type, trigger and state, duration by type, decisions and link use. Use only bounded enum labels. Emit one sanitized logical terminal summary with the specified IDs, trigger, state and duration, tied to the terminal transition. Use the existing usage stats registration for action type totals, attachment mode totals and share of link-triggered runs. Keep notification preview and simulations out of live usage counts.

Publish alerting and Terraform documentation with AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes. Validate all preview surfaces with the coordinated provider release before enabling preview. Track the 13.5 default-on change separately. Use [the quickstart](quickstart.md) to verify the acceptance criteria, including the two usability targets.

### Requirement coverage

| Requirements | Design and verification |
|---|---|
| FR-001–007 | Library, executor, test runs and rule round-trip. Validate author/test, provisioning and scoped internal operations. |
| FR-008–012 | Episode journal, dispatch and approval state machine. Validate HA, retries, quorum and expiration races. |
| FR-013–016 | Per-alert rendering, template helper and confirmation contract. Validate each channel, anonymous use, custom scopes, attribution and revocation. |
| FR-017–020 | Run and attempt records, redaction, folder access, retention and fixed roles. Validate all history surfaces and curl reproduction. |
| FR-021–023 | Feature rollout, shared limit, Terraform, docs and telemetry. Validate preview dependencies and operator controls. |

## Complexity Tracking

No constitution exceptions. The durable episode, claim and approval records address HA and persistence within Grafana's existing database and process lifecycle.
