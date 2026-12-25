# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Add a per-org action library (HTTP request and Grafana-type actions), attachable to Grafana-managed rules in Automatic or Manual mode, with optional quorum approval, signed confirm-before-act response links (acknowledge, silence, run, approve) and a redacted run record. Implemented in the existing `pkg/services/ngalert` stack behind the `alertingResponseActions` toggle and an `[unified_alerting.response_actions]` settings section.

Technical approach (details in [research.md](./research.md)):

- New package `pkg/services/ngalert/responseactions` (service, executor, approvals, links, SSRF-safe client, service identity). Persistence via `sqlstore` migrations in `pkg/services/sqlstore/migrations/ualert/`.
- Automatic runs: the state manager's post-transition callback (the one that calls `a.send` in `schedule/alert_rule.go`) enqueues a run for Alerting/Normal transitions. A unique `dedupe_key` (org, rule UID, instance label fingerprint, episode start time, transition kind) plus an `INSERT` that relies on the unique index makes creation atomic across replicas. The winner executes it. Executing runs are leased in the DB so a crashed replica's run can be reclaimed.
- Approvals: one row per (run, approver) with a unique index; quorum check and `pending -> approved/executing` use a conditional `UPDATE ... WHERE state='pending'` so the run executes exactly once.
- Links: HMAC-SHA256 tokens, derived from the server `secret_key` through a purpose-specific key, covering all effect parameters plus expiry. Only the confirm POST has effects. Unauthenticated endpoints are limited to acknowledge and silence.
- Outbound HTTP: dedicated client with a dial-time address check, the same check on every redirect hop, and a destination policy.
- Grafana actions: per-org least-privilege service identity with fixed-role permissions, and an operation allow-list for *Grafana API request*.
- Frontend: library page, rule editor "Response actions" step, Runs views, run/approve UI in `public/app/features/alerting/unified`. These ship as a **separate PR** from the backend, per AGENTS.md.

## Technical Context

**Language/Version**: Go (version per `go.mod`), TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Existing: `sqlstore`/xorm migrator, `pkg/services/secrets`, `accesscontrol` RBAC, ngalert state manager and notifier (Alertmanager fork templates, Slack/Teams/email/webhook receivers), Wire DI, `pkg/api/routing`, RTK Query, `@grafana/ui`. No new third-party dependencies are planned.

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres). New tables: `response_action`, `response_action_attachment`, `response_action_run`, `response_action_approval`, `response_action_ack`. Secure headers go through `secrets.Service` (as contact-point secure settings do). Rule attachments are stored in `alert_rule` as a `response_actions` JSON column. Provisioning and the `rules.alerting.grafana.app` resource expose it as `responseActions`.

**Testing**: `go test` unit tests (`testing/synctest` for expiry, retry and backoff). `TestIntegration*` for DB-backed dedupe, concurrent approval and migration tests. Jest/RTL for the frontend. Playwright for one end-to-end path.

**Target Platform**: Grafana server (Linux, HA multi-replica) and the browser UI.

**Project Type**: Web application (Go backend plus React frontend in a monorepo).

**Performance Goals**: Rule evaluation unaffected (SC-009). Enqueue is asynchronous and bounded and never blocks the eval loop. Execution runs on a worker pool.

**Constraints**: Default 60 runs/min/org. Response body capped at 4 KiB, timeout 10 s (max 60 s). Pending runs expire after 2 h. Retries: 2, with backoff, for automatic runs on network or 5xx errors. Links expire after 7 d. Max unauthenticated silence 24 h. No new infrastructure beyond the DB and the existing HA mechanisms.

**Scale/Scope**: Per-org libraries with up to hundreds of actions. Run volume is bounded by the cap. Retention default is 30 d, pruned by a periodic cleanup job.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no ratified principles and there are no constitutional gates. The binding rules are therefore taken from `AGENTS.md` (and the alerting `AGENTS.md`), and the check is made against those:

| Rule | Status |
|---|---|
| Follow surrounding patterns (Wire, ngalert services, sqlstore migrations, RBAC fixed roles) | Pass |
| Tests for new functionality; `synctest` over sleeps | Pass (see Testing) |
| Separate frontend and backend PRs | Pass (two PRs; the backend lands first, behind the toggle) |
| Feature toggle via `featuremgmt` + `make gen-feature-toggles` | Pass |
| Metrics follow `contribute/backend/instrumentation.md` (registration, low cardinality) | Pass: labels are limited to type/trigger/state/decision/operation, never org, rule or action IDs |
| Security: no SSRF/XSS/command injection | Pass: FR-009 policy, templates auto-escape in the confirm page |
| Unified storage compat | N/A (no `pkg/storage/unified` change) |
| Complexity / over-engineering | See Complexity Tracking |

**Post-design re-check**: Pass. The design adds no violations. The justified complexity is listed below.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   └── response-links-and-payloads.md
├── checklists/
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── responseactions/                 # NEW
│   ├── service.go                   # orchestration: enqueue, request run, approve, reject, expire
│   ├── model.go                     # Action, Attachment, Run, Approval, Ack
│   ├── store.go / store_sql.go      # persistence, atomic dedupe/approval SQL
│   ├── executor.go                  # worker pool, leasing, retry/backoff, throttling
│   ├── http_action.go               # template render, request, redaction, curl
│   ├── grafana_action.go            # silence/annotation/pause/API request via service identity
│   ├── netpolicy.go                 # destination policy, dial control, redirect check
│   ├── links.go                     # sign/verify, responseLink template func
│   ├── identity.go                  # per-org service identity (least privilege)
│   ├── cleanup.go                   # retention + pending expiry
│   └── metrics.go
├── api/api_response_actions.go      # library, runs, approvals, test, link confirm
├── accesscontrol/response_actions.go# actions, scopes, fixed roles
├── models/alert_rule.go             # ResponseActions attachments field
├── schedule/alert_rule.go           # hook into post-transition callback
├── notifier/                        # button rendering + template func + webhook responseLinks
pkg/services/sqlstore/migrations/ualert/response_actions.go
pkg/services/featuremgmt/registry.go # alertingResponseActions toggle
pkg/setting/setting_unified_alerting.go # [unified_alerting.response_actions]
apps/alerting/rules/                 # responseActions on rule spec (kinds/CUE -> make gen-apps)
pkg/services/ngalert/api/tooling/    # swagger/provisioning definitions (make swagger-gen)
docs/sources/alerting/               # docs and recipes (follow docs/AGENTS.md)

public/app/features/alerting/unified/   # SEPARATE frontend PR
├── api/responseActionsApi.ts
├── components/response-actions/        # library, run drawer, approve, runs table
├── components/rule-editor/ResponseActionsStep.tsx
└── components/rule-viewer/             # Runs tab, timeline entries, Run action menu
```

**Structure Decision**: Web application inside the existing monorepo. The backend lives in a new focused package under `pkg/services/ngalert/` and wires into the scheduler, notifier and API. The frontend follows the alerting squad layout under `public/app/features/alerting/unified/`. Terraform support lives in the external provider and is tracked as a dependent deliverable that consumes the provisioning API.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New package + 5 tables | Run records, approvals and dedupe need relational atomicity (FR-008, FR-013) | Reusing annotations or the alert state table cannot give unique-index dedupe or quorum counting |
| Custom HTTP client with dial control | FR-009 requires per-address and per-redirect enforcement | The stock `httpclient` provider has no policy hook |
| Per-org service identity | FR-022/027 need runs that survive author departure with least privilege | Running as the author breaks on departure; Admin is forbidden by FR-027 |
