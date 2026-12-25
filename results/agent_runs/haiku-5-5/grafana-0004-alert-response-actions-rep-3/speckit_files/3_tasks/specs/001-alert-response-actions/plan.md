# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` (directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 decisions are in [research.md](./research.md), Phase 1 artifacts in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Alert Response Actions lets teams define reusable response actions once (HTTP requests, or Grafana operations such as create silence, add annotation, pause rule or a Grafana API request), attach them to Grafana-managed alert rules in Automatic or Manual mode, and run them from Grafana, Slack, Microsoft Teams or email. It adds: a per-organisation action library; rule attachments; a run engine that deduplicates automatic runs per firing episode using shared database state; optional approval with quorum; tamper-evident, signed response links (Acknowledge and Silence need no Grafana login, and every link shows a confirmation page before changing state); a run record with a `curl` export and secure-value masking; and a per-organisation rate limit. It is gated by the feature toggle `alertingResponseActions` (preview in 13.3, default on in 13.5).

**Technical approach (from research.md)**: Implement the domain in a new Go package `pkg/services/ngalert/responseactions/`, hooked into the existing alert state transition path (`ProcessEvalResults` in `pkg/services/ngalert/schedule/alert_rule.go`). Every Grafana instance evaluates rules as it does today. Instance-level deduplication and approval state live in new `ualert` tables, claimed with conditional updates, so there is no leader, no worker and no shared cache. Links are HMAC-signed with the instance's existing `security.secret_key`. Secure values use the existing alerting secret encryption. Notifications reuse the existing Go template pipeline, and attachments are exposed through the existing ruler and Grafana-managed rule APIs. Frontend work is a new feature folder under `public/app/features/alerting/unified/`.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`) for the backend; TypeScript with React function components for the frontend (Node v26.13.0 per `.nvmrc`)

**Primary Dependencies**: Existing in-repo packages only: `pkg/services/ngalert` (schedule, state, notifier, store, api), `pkg/services/sqlstore/migrator` (`ualert` migrations), `pkg/services/accesscontrol` (fixed roles and permissions), `pkg/services/featuremgmt` (toggles), `pkg/setting` (`SecretKey`, operator config), `pkg/services/ngalert/notifier` (crypto service for secure values). Frontend: `@grafana/ui`, `@grafana/alerting`, Redux Toolkit and RTK Query, Emotion (`useStyles2`). No new third-party dependencies are planned; if one is needed it goes through a separate decision.

**Storage**: Grafana database (SQLite by default; MySQL and PostgreSQL through the same migrator). New tables: `alert_response_action`, `alert_response_attachment`, `alert_response_run`, `alert_response_approval`, `alert_response_ack`. Existing `alert_instance.fired_at` is reused as the firing-episode identifier. See [data-model.md](./data-model.md).

**Testing**: Go: `go test` unit tests (`make test-go-unit`), `TestIntegration*` for the database matrix (`make test-go-integration`, `make test-go-integration-postgres`), `testing/synctest` for every time-based test (backoff, approval expiry, retention, rate-limit window). Frontend: Jest and React Testing Library (`pnpm exec jest --no-watch`), MSW mocks per `public/app/features/alerting/unified/TESTING.md`. E2E: Playwright (`pnpm e2e:playwright`) for the confirmation page and run list.

**Target Platform**: Linux server (Grafana backend, `make run` on localhost:3000 for development); browsers for the confirmation, run and library pages; Slack, Microsoft Teams and email clients for notification buttons.

**Project Type**: Web service (Grafana server with an HTTP API and an embedded React UI). No separate worker process.

**Performance Goals**: The rate limit is 60 executions per minute per organisation by default (FR-032). Confirmation page and link handling p95 under 300 ms excluding target latency. An automatic run starts within one evaluation interval of the transition. SC-001: notification to confirmed silence under 30 seconds.

**Constraints**: No command execution on the server (FR-033). Multi-instance safe without leader election or a shared cache (FR-044, FR-045). A target timeout cannot exceed 60 seconds (FR-002). Response bodies are stored truncated to 4 KiB (FR-034). Run records are kept 30 days by default (FR-037). Secure header values are never returned by any API (FR-004, SC-007). Each completed run writes one structured log line (FR-050). No new Prometheus label dimensions beyond `type`, `trigger`, `state` (and `decision` or `operation` where FR-049 requires them), per `contribute/backend/instrumentation.md`.

**Scale/Scope**: Grafana-managed alert rules only (Assumptions). Expected: tens of actions and hundreds of attachments per organisation; burst of up to one run per firing instance, bounded by the rate limit. Out of scope: data-source-managed rules, IRM escalation, AI-suggested actions, server-side command actions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no ratified version), so it defines no gates. The gates below are taken from the repository's `AGENTS.md` and the directory-scoped agent files, and they apply instead:

| Gate | Source | Status | How the plan satisfies it |
|------|--------|--------|---------------------------|
| Frontend and backend in separate PRs | `AGENTS.md`, Principles | PASS (planned) | Backend PR (`pkg/`, migrations, API) and frontend PR (`public/app/`) are separate. Sequenced so the backend API lands first. |
| Tests for new functionality; `synctest` for time-based Go tests | `AGENTS.md`, Principles | PASS (planned) | Every backoff, expiry, window and retention test uses `testing/synctest`. Frontend tests follow `frontend-testing-strategy`. |
| Wire DI regenerated when service init changes | `AGENTS.md`, Key Notes | PASS (planned) | If the new service is registered in `pkg/server/wire.go`, run `make gen-go`. |
| Feature toggles generated | `AGENTS.md`, Key Notes | PASS (planned) | Add `alertingResponseActions` to `pkg/services/featuremgmt/toggles_gen.csv` and run `make gen-feature-toggles`. |
| Migrations tested on the database matrix | `AGENTS.md`, Key Notes | PASS (planned) | New `ualert` migrations are added to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`. Integration tests run on SQLite, MySQL and PostgreSQL. |
| Metrics registered and named per instrumentation guide | `AGENTS.md`, Code Review Rules | PASS (planned) | Metrics are registered once in `pkg/services/ngalert/metrics`, with low-cardinality labels only. Reviewed against `contribute/backend/instrumentation.md` before merge. |
| No comments with links; comments only for non-obvious "why" | `AGENTS.md`, Comments | PASS (planned) | Enforced in review. |
| Security: no injection, no secrets in responses, no server commands | `AGENTS.md` Principles; spec FR-004, FR-033, FR-038 | PASS (planned) | No shell execution. Secure values are encrypted and masked. Links are signed and compared with `hmac.Equal`. Template rendering uses `text/template` with `missingkey=error`. |
| Security issues reported privately | `AGENTS.md` Principles | N/A | No security issue is being reported here. |
| Unresolved elevated identity for Grafana API request (spec Assumptions) | spec Assumptions | OPEN RISK, not a blocker for the preview | Preview ships the PRD behaviour behind the toggle. GA gate: Access Control review of the dedicated Admin identity (see research.md, Decision 7). |

**Result**: No unjustified violations. Complexity Tracking is empty. The open risk is recorded and must be closed before GA.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── spec.md               # Feature specification (input)
├── plan.md               # This file (/speckit-plan output)
├── research.md           # Phase 0 output: decisions and alternatives
├── data-model.md         # Phase 1 output: tables and state machine
├── quickstart.md         # Phase 1 output: validation guide
├── contracts/            # Phase 1 output: HTTP, link, webhook and rule-attachment contracts
│   ├── response-links.md
│   ├── response-actions-api.md
│   ├── rule-attachments.md
│   └── notifications-and-webhook.md
├── checklists/
│   └── requirements.md
└── tasks.md              # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
pkg/services/ngalert/responseactions/          # NEW: domain package (backend PR)
├── models.go                                  # Action, Attachment, Run, Approval, Ack types and state machine
├── store.go                                   # Database access (library, attachments, runs, approvals, acks)
├── links.go                                   # Signing and verification of response links (HMAC)
├── engine.go                                  # Automatic trigger on firing and resolve; dedupe; claim and dispatch
├── executor_http.go                           # HTTP request actions (render templates, send, record)
├── executor_grafana.go                        # Grafana operations: silence, annotation, pause rule, API request
├── approvals.go                               # Quorum, eligibility, expiry, double-approve handling
├── ratelimit.go                               # Per-organisation window counted from the run table
├── retention.go                               # Deletes runs older than the configured retention
├── metrics.go                                 # Registered metrics (or placed in pkg/services/ngalert/metrics)
└── *_test.go                                  # Unit tests; TestIntegration* for store tests

pkg/services/ngalert/api/
├── responseactions_library.go                 # NEW: /api/v1/response-actions CRUD, Test endpoint
├── responseactions_runs.go                    # NEW: run list, run detail, Copy as curl, manual run
├── responseactions_links.go                   # NEW: GET confirmation page; POST confirm (link-authenticated)
└── generated_base_api_*.go                    # Regenerated only if routes are added to the generated base (make swagger-gen)

pkg/services/ngalert/schedule/alert_rule.go   # MODIFIED: call responseactions engine from ProcessEvalResults callback
pkg/services/ngalert/state/manager.go         # MODIFIED: expose firing-episode start and resolve transitions to the engine
pkg/services/ngalert/notifier/templates.go    # MODIFIED: responseLink template function; preview support
pkg/services/ngalert/notifier/                # MODIFIED: Slack, Teams and email button data; webhook responseLinks
pkg/services/ngalert/api/api_ruler.go        # MODIFIED: read and write rule attachments (legacy ruler API)
pkg/services/ngalert/api/lotex_ruler.go      # MODIFIED: as above
pkg/services/ngalert/store/rules/            # MODIFIED: attachments follow rule versioning (see data-model.md)
pkg/services/ngalert/metrics/                # MODIFIED: new metrics (FR-049)
pkg/services/sqlstore/migrations/ualert/     # NEW: response_actions_mig.go (tables and indexes)
pkg/services/sqlstore/migrations/testdata/migration_ids.txt  # MODIFIED: new migration IDs
pkg/services/featuremgmt/toggles_gen.csv     # MODIFIED: alertingResponseActions (generated code follows)
pkg/services/accesscontrol/                  # MODIFIED: permissions and three fixed roles (action reader, writer, approver)
pkg/setting/setting.go                       # MODIFIED: [unified_alerting.response_actions] operator settings

public/app/features/alerting/unified/response-actions/   # NEW: frontend feature folder (frontend PR)
├── library/                                   # Action list and editor, Test button, secure-header marker
├── attachments/                               # Rule editor step "Response actions"
├── runs/                                      # Rule Runs tab, library run list, run detail, Copy as curl
├── approvals/                                 # Pending approval UI and "Already approved by you" message
└── *.test.tsx                                 # Jest and React Testing Library tests

public/app/features/alerting/unified/          # MODIFIED: Run action menu on alert instance and alert list
public/app/features/alerting/unified/api/      # MODIFIED: RTK Query endpoints for the new API

e2e-playwright/alerting-suite/response-actions*.spec.ts  # NEW: Playwright tests for the confirmation page and run list
```

**Structure Decision**: Keep the feature inside the existing `pkg/services/ngalert` domain (it is alerting behaviour triggered by state transitions and reuses its notifier, secrets and API layers), not a new `apps/` app. Rule attachments reach the `apps/alerting/rules` Grafana-managed rule resource in a follow-up change, after the ruler API path (FR-048) works, to keep the first PR set small. Two PR sets, backend then frontend, follow `AGENTS.md`. Both PRs are opened only after human review, per the repository's push gate.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No unjustified violations. The following deliberate choices are recorded because they add a table or a code path:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| A `runs` table used as a durable queue, claimed by every instance | FR-044 forbids a separate worker, shared cache and leader election, and FR-045 requires DB-only dedupe | An in-memory queue loses runs on restart and cannot dedupe across instances. A leader-based runner breaks FR-044. |
| Dedicated `alert_response_ack` table in addition to the timeline annotation | Acknowledgements must be queryable and idempotent (FR-022, SC-005) | Annotation-only storage cannot enforce one acknowledgement per actor and instance episode. |
| A dedicated `alert_response_approval` table | Quorum counting needs a unique constraint per (run, approver) | Counting in the run row would race under concurrent approvals (spec edge case). |
