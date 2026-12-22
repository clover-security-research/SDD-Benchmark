# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

This feature adds named deployment environments to Gitea Actions. Environments are owned by a repository or an organisation and have write-only secrets, variables and protection rules: required reviewers, a wait timer, a branch/tag policy and an external change-management gate. A job declares `environment:`. When its needs are done, the job emitter resolves the environment and creates an `ActionDeployment` for that exact job row. The job stays `Blocked` until every rule is satisfied, or until a site admin uses break-glass with a justification. Only then does it become `Waiting` and receive the environment's secrets and variables.

Every step is written to the existing audit log under `actions:environment:*`. Reviewers are mailed. Gate requests go through the webhook egress policy, are HMAC-signed, and receive a one-time hashed callback token. The UI covers repository and organisation settings pages, a per-environment page with batch review and history, and a review panel on the run page. The REST API follows GitHub's environments and pending-deployments endpoints, plus Gitea additions for history, per-job review and break-glass. Everything is behind `[actions] ENABLE_ENVIRONMENTS` (default off). Design decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Go (version per `go.mod`) for the backend; TypeScript + Vue 3 for the frontend; Go HTML templates

**Primary Dependencies**:
- Existing in-tree packages only; no new modules.
- Data and routing: XORM, chi.
- Actions: `modules/actions/jobparser`, `modules/glob`, `modules/egress` (outbound policy), `modules/secret` (encryption).
- Services: `services/audit`, `services/mailer`, `services/cron` (gocron), the queue module for the gate delivery queue.

**Storage**:
- SQL through XORM (SQLite, MySQL, PostgreSQL, MSSQL).
- 6 new tables and 1 new column on `action_run_job`.
- One migration in `modelmigration/v29` (ID 370).

**Testing**:
- Go unit tests next to the code, using `models/fixtures`.
- Integration tests in `tests/integration` with the mock runner.
- Playwright e2e in `tests/e2e`.
- Vitest for new TS logic if any.
- Migration tests (`make test-migration`).

**Target Platform**: Gitea server (Linux/macOS/Windows), with the runner protocol unchanged

**Project Type**: Web service (monolith: `models` → `services` → `routers` + `templates` + `web_src`)

**Performance Goals**:
- A released job becomes Waiting within 30s of its last rule being satisfied (SC-006). Decisions emit immediately; timers are swept `@every 15s`.
- Gate checks add at most a few indexed queries per environment job in the emitter.

**Constraints**:
- No secret value, gate secret or token in logs, API responses or audit entries.
- Must not change behavior for jobs without `environment:`, or when the flag is off.
- Must work on all 4 databases. Use conditional `UPDATE`, not `ForUpdate`.
- The existing 24h `CancelAbandonedJobs` cron must not cancel held deployments.

**Scale/Scope**:
- Environments per repository: tens.
- Held deployments: up to thousands instance-wide, with 30-day expiry.
- At most 20 reviewer entries per environment and 256 jobs per run (existing limit).

All Technical Context items are resolved; there is no remaining NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below are taken from the project's binding instructions instead: `AGENTS.md` and the `docs/` guides.

| Gate (source) | Pre-design | Post-design |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (guidelines-backend) | ✅ Models hold only data and queries. Gate logic, eligibility, audit and mail live in `services/actions`. Completion is hooked through the notifier rather than models (R20). | ✅ |
| Transactions and concurrency: `db.WithTx`, conditional `UPDATE` (guidelines-backend) | ✅ R8 | ✅ every transition out of `awaiting` is conditional on `status` |
| XORM gotchas: declare migration indexes on models; no zero-value struct conditions; paginate with an `id` tie-breaker | ✅ data-model "Lookups" | ✅ |
| Avoid migrations unless needed (development.md) | ✅ New tables and one column are required; there is no workaround. | ✅ one migration |
| New config option documented in `app.example.ini`, plus a docs-repo companion PR (development.md) | ✅ R17 | ✅ |
| API follows GitHub, structs in `modules/structs`, swagger regenerated, lists paginated (guidelines-backend) | ✅ R18 | ✅ The PUT-returns-200 deviation is justified by GitHub compatibility. |
| Templates: logic in Go, typed structs (guidelines-backend) | ✅ the run page gets typed `ViewDeployment` data; settings use Go templates | ✅ |
| Frontend: Vue only for the interactive run page, `fetch-action.ts`, `tw-*` utilities, `!` over `?.` (guidelines-frontend, AGENTS.md) | ✅ | ✅ |
| Locale: only `locale_en-US.json` (AGENTS.md) | ✅ | ✅ |
| Prior art checked in GitHub and GitLab (AGENTS.md) | ✅ R18 | ✅ |
| No code for theoretical edge cases (AGENTS.md) | ✅ `needs`-dependent environment names are not deferred (R2); there are no in-app notifications (R15) | ✅ |
| Tests: fewest, fastest; unit tests preferred; integration under 2s, e2e under 4s (AGENTS.md, testing.md) | ✅ The gate, eligibility and ref policy are pure functions with unit tests. One integration test file per surface (web/job, API). One e2e test for review. | ✅ |
| Security (spec G6 deviations) | ✅ All 8 deviations are designed in: configured reviewers only and no self-approval, re-runs re-approved, one-time hashed gate token, egress policy, no fork deploys, undefined environments fail, restricted break-glass, per-item batch checks. | ✅ |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: tables, states, release rule
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   ├── gate-webhook.md
│   ├── audit-events.md
│   └── web-ui.md
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                    # EnableEnvironments flag
├── actions/jobparser/model.go            # Job.RawEnvironment (+ Clone, evaluation in jobparser.go)
└── structs/action_environment.go         # API option/response structs

models/
├── actions/environment.go                # ActionEnvironment + reviewers, lookup (repo → org)
├── actions/environment_secret.go         # ActionEnvironmentSecret / ActionEnvironmentVariable
├── actions/deployment.go                 # ActionDeployment, statuses, conditional transitions, token lookup
├── actions/deployment_decision.go        # ActionDeploymentDecision
├── actions/run_job.go                    # + EnvironmentName
├── audit/action.go                       # actions:environment:* actions
├── user/user_system.go                   # gitea-environment-gate system user (-6)
└── fixtures/action_environment*.yml, action_deployment*.yml

modelmigration/
├── migrations.go                         # newMigration(370, ...)
└── v29/v370.go (+ _test.go)

services/
├── actions/environment.go                # CRUD + validation (egress check), audit
├── actions/environment_gate.go           # evaluateEnvironmentGate used by job_emitter resolve()
├── actions/deployment_review.go          # eligibility, review, batch, break-glass, cancel
├── actions/deployment_gate_delivery.go   # queue, signing, retries, callback handling
├── actions/deployment_notifier.go        # WorkflowJobStatusUpdate → completion
├── actions/{job_emitter,run,approve,rerun,task,clear_tasks}.go   # hooks (R1, R4, R9)
├── cron/tasks_actions.go                 # actions_environment_timers @every 15s
├── mailer/mail_deployment.go             # reviewer mails
└── convert/action_environment.go         # API conversions

routers/
├── api/v1/api.go                         # routes (repo, org, gate callback)
├── api/v1/repo/action_environment.go, org/action_environment.go, actions/deployment_gate.go
├── api/v1/swagger/{options,action}.go
├── web/web.go                            # settings + actions/environments + run review routes
├── web/shared/actions/environments.go    # settings handlers (repo/org)
└── web/repo/actions/{environments,view}.go

templates/
├── shared/actions/environment_list.tmpl, environment_edit.tmpl
├── repo/actions/environments.tmpl, environment.tmpl
├── repo/settings/{actions,navbar}.tmpl, org/settings/{actions,navbar}.tmpl
└── mail/repo/actions/deployment_review.tmpl (+ .devtest.yml)

web_src/js/
├── components/ActionRunDeployments.vue   # run-page review panel
├── components/RepoActionView.vue         # mount panel, job detail text
└── modules/gitea-actions.ts              # ViewDeployment types

options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/actions_environment_test.go
├── integration/api_actions_environment_test.go
└── e2e/actions-environment.test.ts
```

**Structure Decision**: This is the existing Gitea monolith layout. Models go under `models/actions`, beside runs, jobs and variables. Business rules go in `services/actions`, beside `approve.go` and the job emitter. Handlers go in the existing `routers/web` and `routers/api/v1` trees. There are no new top-level packages.

## Delivery slices (maps to spec priorities)

1. **P1 core (1.28)**:
   - flag, parser, models and migration;
   - gate in the emitter, with undefined-environment and fork failures;
   - environment secrets and variables injection;
   - repo settings UI and API CRUD;
   - required reviewers with eligibility, the run-page panel, the environment page with batch review, and mail;
   - audit events.
2. **P2 (1.28)**:
   - ref policy and wait timer, with the timer cron and the abandoned-jobs exclusion;
   - re-run semantics with the compare and rollback display;
   - cancel and expiry.
3. **P3 (1.29)**:
   - external gate (delivery queue and callback);
   - break-glass;
   - organisation environments;
   - history and pending-deployment API completeness.

Each slice is independently testable through the matching quickstart scenarios.

## Risks

- **Missed path to Waiting**: R1 centralises the release in the emitter, and `buildRunnerTask` refuses to load environment secrets without a released deployment. Integration tests cover insert, approve, rerun and the emitter.
- **Audit disabled or short retention**: the feature works, but US3 depends on operator configuration. This is documented in the quickstart and on the settings page.
- **Gate receivers on private networks**: these require the operator to allow-list them in `[webhook] ALLOWED_HOST_LIST`. This is intended (spec deviation 4).

## Complexity Tracking

No Constitution Check violations.
