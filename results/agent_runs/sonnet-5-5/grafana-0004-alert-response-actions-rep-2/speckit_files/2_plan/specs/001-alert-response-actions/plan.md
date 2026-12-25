# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` (no git branch exists; working copy is a detached HEAD) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Add an org-wide library of response actions (HTTP request and Grafana-internal), attach them to Grafana-managed alert rules (automatic or manual, optional approval), run them exactly once per firing episode across replicas, and expose confirm-first response links for Acknowledge/Silence/Run in Slack, Teams, email and webhook notifications.

Technical approach, all inside the existing Grafana stack (Go backend in `pkg/services/ngalert`, SQL database via `sqlstore` migrations, React/RTK Query frontend under `public/app/features/alerting/unified`):

- **Exactly-once across replicas** uses the SQL database alone. A per-instance *episode* row is claimed with a conditional `UPDATE`/insert, in the same transaction as the run row, which has a unique key. No lock service or queue is added (FR-010, Assumption 6).
- **Approvals** are counted and the run is moved to `running` inside one transaction guarded by a unique `(run, approver)` key and a state-conditional update (FR-013).
- **Approved request is frozen**: the rendered request is stored on the run when it is created, with secure values kept in an encrypted snapshot, so later edits to the action do not change what executes (FR-016).
- **Response links** are stateless HMAC-signed tokens. Every parameter lives inside the signed payload and GET never mutates. A POST on a confirmation page does the work (FR-020, FR-022).
- **Grafana actions** call ngalert services in-process under a dedicated per-org non-Admin service account with folder-scoped permissions (FR-035..037).
- **Whole feature** sits behind the `alertingResponseActions` toggle plus `[unified_alerting.response_actions]` settings.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node pinned in `.nvmrc`).

**Primary Dependencies**: Existing only: `pkg/services/sqlstore` + migrator, `pkg/services/secrets` (encryption, same path as `ngalert/notifier/crypto.go`), `pkg/services/accesscontrol`, `pkg/services/serviceaccounts`, `pkg/services/ngalert/state/template` (Go text/template with the notification template funcs), `pkg/services/cleanup`, Prometheus client via `ngalert/metrics`, RTK Query, `@grafana/ui`. Notification buttons depend on `github.com/grafana/alerting` (see Research R7).

**Storage**: Grafana SQL DB (SQLite, MySQL, Postgres). New tables `alert_response_action`, `alert_response_episode`, `alert_response_run`, `alert_response_approval`, `alert_response_ack`. New JSON column `response_actions` on `alert_rule` and `alert_rule_version`. Migrations in `pkg/services/sqlstore/migrations/ualert/`.

**Testing**: `go test` (store tests use SQL; concurrency tests under `TestIntegration*`; prefer `testing/synctest` over sleeps), Jest + React Testing Library, Playwright for the link confirmation and run-action flows.

**Target Platform**: Grafana server (single-node and HA with multiple replicas), browser UI.

**Project Type**: Web application (Go backend + React frontend inside the Grafana monorepo). Backend and frontend ship as separate PRs per AGENTS.md.

**Performance Goals**: Run visible on the timeline within 10 s of finishing for 95% of automatic runs (SC-008). Claiming an episode adds one indexed write per firing or resolving transition, not per evaluation. The evaluation hot path is unaffected when a rule has no attachments.

**Constraints**: No new infrastructure (FR-010). Secrets never in API, logs, metrics, run records or curl (SC-006). GET never mutates (SC-003). Response body capped at 4 KiB in storage only. Per-org cap defaults to 60 runs/min.

**Scale/Scope**: Thousands of rules per org; a few hundred actions per org; run volume bounded by the rate cap; retention 30 days default.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The gates used are the project principles in `AGENTS.md`:

| Gate | Status |
|------|--------|
| Follow existing patterns (Wire DI, services in `pkg/services/ngalert`, migrations in `ualert`, RTK Query) | Pass: see Project Structure |
| Tests for new functionality (Go: `synctest` not sleeps; frontend: repo testing skill) | Pass: test layout below |
| Keep changes focused / separate FE and BE PRs | Pass: backend and frontend delivered as separate PRs; slices below |
| Security (XSS, injection, SSRF-ish) | Pass: see R4, R5, R6 and the security notes below |
| Metrics conventions (`contribute/backend/instrumentation.md`) | Pass: fixed low-cardinality labels only (FR-044); to be re-checked against the doc at implementation |
| Backend test classification (`TestIntegration*` for DB-matrix tests) | Pass: concurrency/DB tests are `TestIntegration*` |
| Service compatibility with unified storage | Not applicable: no `pkg/storage/unified` change |

Post-design re-check: still passing. One flagged risk, with no gate violation: the buttons depend on an external module (R7).

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── response-links.md
│   └── rule-attachment.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── models/
│   ├── response_action.go          # Action, Input, Attachment, Run, Approval, Ack types, state enums
│   └── alert_rule.go               # + ResponseActions []ResponseActionAttachment on AlertRule
├── responseactions/                # new package: all business logic
│   ├── service.go                  # library CRUD, validation, delete-refusal, feature gating
│   ├── trigger.go                  # called by state manager/scheduler on firing/resolved transitions
│   ├── episode.go                  # episode claim (exactly-once)
│   ├── render.go                   # template rendering and request snapshot, masking, curl
│   ├── executor.go                 # HTTP executor, retries, redirects, host pinning, 4 KiB capture
│   ├── grafana_ops.go              # create silence, annotation, pause rule, API request
│   ├── identity.go                 # per-org actions service account and scoped requester
│   ├── approvals.go                # quorum, expiry, rejection
│   ├── links.go                    # sign/verify response links, confirm handlers
│   ├── worker.go                   # claims queued runs, lease, expiry sweeper, rate cap
│   └── *_test.go
├── store/
│   ├── response_actions.go         # actions + runs + approvals + acks + episodes (SQL)
│   └── response_actions_test.go    # TestIntegration* (concurrency)
├── api/
│   ├── api_response_actions.go     # /api/v1/response-actions/... (authenticated)
│   ├── api_response_links.go       # public link info/confirm endpoints
│   ├── api_ruler*.go, compat/*     # carry `response_actions` on rule read/write
│   └── hcl/                        # Terraform export of attachments
├── accesscontrol/                  # new actions + fixed roles (roles.go, models in pkg/services/accesscontrol/models.go)
├── metrics/response_actions.go
├── state/manager.go                # hook: emit firing/resolved transitions to trigger (no behaviour change when disabled)
└── ngalert.go                      # wiring

pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # tables + alert_rule columns
pkg/services/featuremgmt/registry.go                              # alertingResponseActions toggle (+ make gen-feature-toggles)
pkg/setting/setting_unified_alerting.go                           # [unified_alerting.response_actions]
pkg/services/cleanup/                                             # retention of runs
pkg/api/api.go                                                    # reqNoAuth index route for /alerting/response/*
apps/alerting/rules/                                              # CUE kind field `responseActions` (make gen-apps)

public/app/features/alerting/unified/
├── api/responseActionsApi.ts                 # RTK Query endpoints
├── response-actions/                         # library list/editor/test, runs list and run page
├── components/rule-editor/response-actions/  # "Response actions" rule form step
├── components/rule-viewer/ (Runs tab, Run action menu)
└── response-links/                           # public confirmation page (no-login)

docs/sources/alerting/                        # recipes: AWX, Rundeck, Jenkins, GitHub, Kubernetes; Terraform
```

**Structure Decision**: Single new backend package `pkg/services/ngalert/responseactions` for logic, with SQL in `ngalert/store` and HTTP in `ngalert/api`, mirroring how silences/provisioning are organised. Frontend lives under the existing alerting `unified` feature. The rule-attachment field is part of `models.AlertRule`, so it flows through versions, provisioning, export and the k8s rules app without a parallel path.

## Delivery slices (each a separate, shippable PR)

1. **BE-1 Foundation**: toggle, settings, permissions, migrations, models, store.
2. **BE-2 Library + execution**: action CRUD/test API, renderer, HTTP executor, run history API, worker, metrics, retention.
3. **BE-3 Attachments + automatic trigger**: `response_actions` on rules through ruler, provisioning, HCL export and k8s kind; episode claim and trigger hook; retries; rate cap.
4. **BE-4 Manual + approvals + Grafana ops**: manual run API, approval flow, actions identity and operations.
5. **BE-5 Links**: signer, public endpoints, acknowledge/silence, `responseLink` template func, buttons (after the `grafana/alerting` change lands, R7).
6. **FE-1..FE-4**: library and test UI; rule-editor step; runs UI and Run action menu and timeline; public confirmation page.
7. **Docs and Terraform**.

## Security notes carried into design

- SSRF: HTTP actions are authored by Editors and can reach internal hosts by design (same trust model as webhook contact points, which use the same HTTP client config, FR-030). Admin-controlled settings such as the existing outbound allow/deny behaviour are honoured. Rendered URL must be http(s) with a non-empty host.
- Secrets: stored via `secrets.Service`; masked at the model boundary (`Redacted()`), so no serializer can emit them. Secure headers are dropped on cross-host redirects.
- Links: HMAC key derived from the Grafana secret key with a dedicated purpose label; constant-time comparison; confirm endpoints are POST-only and rate-limited by IP.

## Complexity Tracking

No constitution violations. The new tables (five) and package are the minimum for exactly-once, approvals and history without new infrastructure.
