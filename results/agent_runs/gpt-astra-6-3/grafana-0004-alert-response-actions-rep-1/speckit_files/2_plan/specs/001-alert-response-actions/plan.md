# Implementation Plan: Alert Response Actions

**Branch** `001-alert-response-actions` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add an organization library and versioned rule attachments for Grafana-managed alerts. Route evaluation events, tests and confirmed user requests through one SQL-backed approval and execution service. Expose a single sanitized record across alerting views. Keep notification confirmation separate from job authorization.

## Technical Context

- **Language/version** Go 1.27.4, TypeScript 6, React 19, pnpm 12.21.0 and CUE.
- **Primary dependencies** ngalert, Grafana Alerting module, SQL store, secrets service, service accounts, access control, Grafana UI, RTK Query and Emotion.
- **Storage** Additive migrations for SQLite, PostgreSQL and MySQL. No new infrastructure.
- **Testing** Go testing/synctest, TestIntegration database matrix, Jest, RTL, MSW and browser acceptance.
- **Target platform and project type** Grafana server and web application including mobile confirmation, single server and HA.
- **Performance goals** One launch per eligible transition across three replicas and 100 episodes. Admit 60 attempts per rolling minute per organization by default. Bound worker concurrency, paginate history and prune in batches.
- **Constraints and scope** Preserve evaluation modes, isolate tenants, retain 30 days by default and never expose protected values. Exclude external rules, shell execution and preset gallery.

## Constitution Check

Before research, pass. The constitution contains only unratified placeholders. Apply AGENTS.md scope, security, testing, generation and separate frontend/backend review guidance.

After design, pass. The design uses existing services, bounded metric labels, additive compatibility and a database matrix. Coordinate external releases separately. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-alert-response-actions/` contains [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md) alongside this plan and specification.

### Source code (repository root)

| Path | Responsibility |
| --- | --- |
| pkg/services/ngalert/responseactions/ | New domain service, template renderer, policy checks, workers and adapters |
| pkg/services/ngalert/{models,store,state,schedule,accesscontrol,api,provisioning}/ | Persistence, evaluation observation, fixed roles, handlers and conversions |
| pkg/services/sqlstore/migrations/ | Tables, indexes and rule version columns |
| apps/alerting/rules/kinds/ | v0alpha1 and v1beta1 managed rule schemas |
| pkg/services/provisioning/alerting/ | File import and export mappings |
| pkg/services/ngalert/{notifier,remote,metrics}/ | Channel integration, remote parity and instrumentation |
| public/app/features/alerting/unified/ | RTK Query, library, settings, rule-editor, rule-list, rule-viewer and confirmation surfaces |
| docs/sources/alerting/ | Operations, permissions and recipes |

**Structure decision** Compose services in ngalert.go. Keep HTTP handlers thin and tests adjacent. Share the run detail component and server projection across views.

## Phase 0 findings

[Research](research.md) resolves coordination, compatibility, delivery and default choices. Validate the pinned module upgrade and provider fixtures before preview.

## Phase 1 design

1. **Foundation (FR-01–05, 08, 11, 21)** Register the toggle in pkg/services/featuremgmt and operator settings in conf/defaults.ini and pkg/setting. Add migrations and fixed roles first. Carry attachments through models/alert_rule.go, API tooling definitions, ruler, provisioning, app conversions and rule version writes. Validate references on write and dispatch. Regenerate with make gen-apps, make gen-feature-toggles, make swagger-gen and make gen-go if wiring changes.
2. **Execution (FR-06–13)** Persist observations before notification selection, independent of routing and mute state. Batch only relevant instances and perform no destination I/O on the evaluation path. Monitor observation failures and retry persistence using the original tick without changing evaluation results. Use the [transaction model](data-model.md) for quorum, retries and expiry. Render with restricted notification functions and immutable data. Validate final syntax and policy before each send. Honor configured internal destinations, proxy and TLS on every hop. Never forward sensitive headers across origins. Use a lazily created, uniquely mapped organization Admin service account with no user-visible token. Dispatch Grafana API calls internally through reviewed method/path allowlists with normalized local paths, fixed organization and no identity overrides, credential management or external redirects.
3. **Delivery (FR-14–17)** Wire the module callback and remote factory, default email templates and preview renderer. Resolve eligible approvers from current grants, target their configured delivery routes and omit sensitive details from messages. Use the [confirmation contract](contracts/interfaces.md) for grouped alerts and decisions. Persist acknowledgement events and use the existing Alertmanager silence service.
4. **Experience (FR-18–20)** Ship frontend separately behind the same controls. Reuse @grafana/alerting components, translated strings, useStyles2 and accessible confirmation forms. Provide library CRUD, test and settings, attachment editing, manual menus and shared paged history. Show last status only on rule detail. Invalidate RTK Query caches on writes and poll active runs until terminal. Run make i18n-extract.
5. **Operations (FR-21–23)** Register counters once for runs by type/trigger/state transition, decisions by outcome and link uses by operation, plus duration histogram by type. Use bounded enums per contribute/backend/instrumentation.md. Emit one terminal structured info summary with org, rule, action, run IDs, trigger, state and duration through the winning transition. Collect aggregate action counts by type, attachment counts by mode and link-triggered share of runs (zero for empty denominator). Exclude payloads and identifiers from metric labels. Coordinate 13.3 provider CRUD/import and nested rule group blocks against contract fixtures. Document AWX, Rundeck, Jenkins, GitHub and Kubernetes examples with secure headers, input mapping, allowed destinations and expected statuses.

## Release and verification

Deploy additive schema and compatible readers across replicas before enabling writers. Keep instance enablement true by default and alertingResponseActions off in 13.3 preview (March 24, 2027), stage Cloud April 7 and default on in 13.5 GA June 16 after [acceptance](quickstart.md). Require compatible channel and Terraform releases. Disable dispatch and link issuance/use on rollback, retain data, expire pending consent on schedule and fail queued work visibly to prevent surprise launches after re-enable.
