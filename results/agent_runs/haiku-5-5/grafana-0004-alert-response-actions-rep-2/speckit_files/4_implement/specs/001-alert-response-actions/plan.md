# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` (spec directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Alert Response Actions lets a rule author attach reusable actions to a Grafana-managed alert rule. Each attachment runs in **Automatic** mode (once per alert instance per firing episode) or **Manual** mode (from the alert instance menu or from a notification button). Notifications carry signed response links for Acknowledge and Silence, which work without a Grafana login but only act after an explicit confirmation. Every run is recorded with the request as sent, the response, its trigger, its requester and its approvals.

Technical approach (details and alternatives in [research.md](./research.md)):

- **Backend, inside the existing ngalert service**, as a new package `pkg/services/ngalert/responseactions/`. It is wired through the existing Wire graph and needs **no new infrastructure** (FR-054). Coordination across replicas uses unique-key claims and compare-and-set updates in the existing SQL database, not leader election or a queue.
- **Automatic runs** are dispatched from the scheduler's state-transition hook (`pkg/services/ngalert/schedule/alert_rule.go`). A run is "claimed" by inserting a run row whose unique key is `(org, rule, alert instance fingerprint, attachment, firing episode start)`. The insert winner executes the action; duplicates are rejected by the database.
- **Approvals** are a compare-and-set transition from *Pending approval* to *Approved* on the run row, so the final approval executes exactly once on whichever replica receives it.
- **Response links** are HMAC-signed tokens that bind organisation, rule, alert instance and operation. The confirmation page is server-rendered HTML (no login); only a POST with the confirmed token changes state.
- **Secure header values** are encrypted with the existing secrets service, following the contact-point secure-settings pattern, and are redacted in every read path.
- **Frontend**, in `public/app/features/alerting/unified/`, adds the action library, the rule editor's Response actions step, the rule Runs tab, the Response actions → Runs page and the run detail page. It ships as separate pull requests (spec Assumptions; AGENTS.md).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`, currently `go 1.27.4`); TypeScript 5.x with React and Redux Toolkit on the frontend (versions pinned in `package.json`)

**Primary Dependencies**: Existing in-repo packages only. Backend: Wire DI (`github.com/google/wire`), xorm for SQL, `pkg/services/secrets` for envelope encryption, `pkg/services/ngalert/state/template` for notification template functions, `github.com/prometheus/client_golang` for metrics. Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/api-clients` (generated RTK clients), RTK Query, Emotion. The external `github.com/grafana/alerting` module (pinned in `go.mod`) provides notification integrations, including the webhook contact point and the Slack, Teams and email payloads; see R-08 in [research.md](./research.md).

**Storage**: SQL database used by Grafana (SQLite by default; MySQL and PostgreSQL in the CI matrix). New tables are added by migrations in `pkg/services/sqlstore/migrations/ualert/`. Run records are kept 30 days by default and removed by a periodic job. See [data-model.md](./data-model.md).

**Testing**: Go `testing` and `testify`. Time-dependent logic uses `testing/synctest` rather than sleeps (AGENTS.md). Database-dependent tests use the `TestIntegration*` naming and the backend matrix. Frontend: Jest with React Testing Library and MSW, following the `frontend-testing-strategy` and `panel-testing-strategy` skills where they apply, and the Alerting `TESTING.md` guide. End-to-end: Playwright (`pnpm e2e:playwright`).

**Target Platform**: Grafana server (Linux, containers, HA deployments with several replicas); Grafana frontend in modern browsers. Response link pages must also render for users with no Grafana session.

**Project Type**: Web service (Go backend) with a single-page React frontend in the same repository.

**Performance Goals**: SC-003: 95% of runs have a visible record within 5 s of the response. SC-002: a responder without an account creates a silence in under 30 s. The state-transition hook must not add more than one database write per new firing episode to the evaluation path, and the work after the claim runs asynchronously so evaluation is never blocked by an HTTP target.

**Constraints**:
- No new infrastructure, queue, worker or leader election (FR-054, SC-008).
- Exactly-once automatic execution across replicas (FR-012, SC-001).
- Approval quorum never crossed by a run before it is met (FR-020, FR-022, SC-004).
- Secure header values never returned by any interface (FR-006, FR-040, SC-005).
- Outbound HTTP uses the webhook contact point's proxy, TLS and timeout settings (FR-056).
- Per-organisation execution limit of 60 per minute, counted across replicas (FR-053).
- Organisation-level disable takes effect within one minute (SC-009).
- Metrics follow `contribute/backend/instrumentation.md`: bounded label values only.

**Scale/Scope**: Per organisation, a bounded library of actions (tens), attachments per rule (a few), and runs at most 60 execution-triggering requests per minute per organisation. Runs are retained 30 days. The feature covers Grafana-managed rules only (FR-016). Data-source-managed rules are out of scope.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` still contains the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`), so it ratifies no principles and yields no gates. In its place, the repository's `AGENTS.md` rules are applied as the gates for this plan:

| Gate (source) | Status | Notes |
| ----------------------------------------------------------------- | ------ | ----- |
| Follow existing patterns in surrounding code (AGENTS.md Principles) | PASS | New logic lives in an ngalert sub-package, with store, models, API and Wire wiring placed where ngalert already puts them. |
| Tests for new functionality, with `synctest` instead of sleeps (AGENTS.md) | PASS (planned) | Test plan per story is in [quickstart.md](./quickstart.md) and in the tasks step. |
| Keep changes focused; no over-engineering (AGENTS.md) | PASS | No queue, no new service, no new config beyond the settings listed in R-13. |
| Separate PRs for frontend and backend (AGENTS.md, spec Assumptions) | PASS (planned) | Backend PRs and frontend PRs are separate; see Structure Decision. |
| Security: no XSS, SQL injection or command injection (AGENTS.md) | PASS (by design) | Confirmation page uses `html/template`; all SQL via xorm parameters; actions cannot run commands (FR-055). |
| Metrics review against `contribute/backend/instrumentation.md` (AGENTS.md Code Review Rules) | PASS (by design) | Label values limited to fixed sets (run type, trigger, state, operation); no rule UIDs, action names or label values as labels. Metric names are registered once, without prefix wrappers. |
| Security issues reported through the security page, not in-repo (AGENTS.md) | N/A | No vulnerability content is in this plan. |
| No Markdown files created outside Spec Kit docs; no links in code comments (AGENTS.md) | PASS | Spec Kit documents under `specs/` are exempt per the request; code comments will explain *why* only and carry no links. |
| Human review before `git push` (AGENTS.md Human Review Gates) | PASS (planned) | This step does not push. |

**Result**: PASS before Phase 0. Post-design re-check after Phase 1 (data model, contracts, quickstart): PASS. The design adds no service, queue, lock or config beyond the settings in R-13, and every new write path is covered by a unique key or a compare-and-set, so no new violations were introduced. No violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions R-01 to R-16
├── data-model.md        # Phase 1 output: entities, tables, state machine
├── quickstart.md        # Phase 1 output: runnable validation guide
├── contracts/           # Phase 1 output: external interfaces
│   ├── http-api.md      #   REST endpoints for library, attachments, runs, approvals
│   ├── response-links.md#   link URL format, signed fields, confirmation flow
│   └── notification-surfaces.md  # template functions, buttons, webhook responseLinks
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Backend (Go, Wire-wired; each item is a new file unless marked "extend"):

```text
pkg/services/ngalert/responseactions/            # new package root
├── service.go                                   # Wire provider; composes the sub-services below
├── actions/                                     # library: CRUD, validation, input checks, secure settings
├── engine/                                      # template render, HTTP send, redirect, status check,
│                                                #   4 KiB body capture, retry policy, curl rendering
├── operations/                                  # built-in Grafana operations (silence, annotation,
│                                                #   pause rule, Grafana API request)
├── runs/                                        # run state machine, claim, lease, sweeper, retention, rate limit
├── approvals/                                   # approval decisions, quorum compare-and-set, expiry
├── links/                                       # HMAC signer, link validation, public confirmation handlers
│   └── templates/                               #   html/template files for the confirmation page
└── dispatch/                                    # trigger entry point used by the scheduler and the API

pkg/services/ngalert/models/response_action*.go  # models: Action, Attachment, Run, ApprovalDecision, Link
pkg/services/ngalert/store/response_action*.go   # SQL store for the models above (xorm)
pkg/services/ngalert/api/api_response_actions.go # REST handlers for /api/v1/response-actions/...
pkg/services/ngalert/api/tooling/definitions/response_actions.go  # swagger definitions (make swagger-gen)
pkg/services/ngalert/metrics/response_actions.go # counters, histogram (registered once)
pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # new tables (registered in ualert.go)
pkg/services/ngalert/accesscontrol/                              # extend: new actions and fixed roles
pkg/services/accesscontrol/models.go                             # extend: action constants
pkg/services/featuremgmt/registry.go                             # extend: alertingResponseActions toggle
pkg/setting/ (unified alerting settings)                         # extend: response_actions section
conf/defaults.ini                                                # extend: [unified_alerting.response_actions]
```

Existing files extended (each is a hook point; no rewrite):

```text
pkg/services/ngalert/schedule/alert_rule.go      # after ProcessEvalResults: dispatch automatic triggers on new firing episodes
pkg/services/ngalert/state/template/funcs.go     # add responseLink template functions (rendered at send time)
pkg/services/ngalert/notifier/templates.go       # validate response-link template calls on save and preview
pkg/services/ngalert/api/api.go                  # register REST routes and public link routes
pkg/services/ngalert/api/api_ruler.go            # attachments accepted in the rule API
pkg/services/ngalert/provisioning/alert_rules.go # attachments accepted in file provisioning
apps/alerting/rules/kinds/v1beta1/               # new responseActions field in the AlertRule spec (make gen-cue)
pkg/registry/apps/alerting/rules/alertrule/      # map the spec field to and from the attachment model
pkg/services/ngalert/store/rules/                # cascade attachment removal when a rule is deleted
pkg/services/ngalert/state/historian/            # run and acknowledgement entries on the alert timeline (R-09)
```

Frontend (TypeScript/React; a separate pull request):

```text
public/app/features/alerting/unified/response-actions/
├── library/          # action list, action editor (inputs, secure headers, approval quorum), Test button
├── runs/             # Response actions → Runs page, run detail page, Copy as curl
├── attach/           # Response actions step in the rule editor (Automatic/Manual, run on resolve)
├── instance/         # Run action menu entry on the alert instance and alert list
└── api/              # RTK Query endpoints generated from the swagger output where available (R-15)
public/app/features/alerting/unified/rule-editor/    # extend: step wiring
public/app/features/alerting/unified/rule-details/   # extend: Runs tab
```

**Structure Decision**: The backend lives inside the existing `pkg/services/ngalert/` tree and is split into a `responseactions/` package with sub-packages per responsibility. Models, store, REST handlers and migrations follow the existing ngalert conventions, so the feature reads like the rest of alerting. The frontend lives in a feature folder under `public/app/features/alerting/unified/`, which keeps it next to the rule editor and alert list it extends. Backend and frontend ship as separate pull requests. Backend work is split into at least these PRs: (1) feature toggle, configuration, migrations, models, store and access control; (2) library and engine; (3) scheduler dispatch, automatic runs and retention; (4) links, notifications and template functions; (5) approvals and manual runs; (6) rule API, provisioning and rule resource. The frontend follows the backend endpoints it consumes.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The one deliberately heavier choice, a per-organisation service identity with the Admin role for Grafana operations (FR-008), follows the existing `SchedulerUserFor` precedent and is recorded as the spec's flagged Access Control decision (spec Assumptions, "Privilege of Grafana operations"). It is not a constitution violation and is recorded in [research.md](./research.md) R-10.
