# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add named deployment environments to Gitea Actions. A job's `environment:` key resolves to a repository or organisation environment. The job stays blocked until every protection rule passes: branch/tag policy (checked first), required reviewers, wait timer, and an optional external gate. Environment secrets and variables are merged into a task only after those gates pass, and never for untrusted triggers. All steps are written to the existing audit log under a new `environment:*` action family.

Technical approach, from [research.md](research.md):

- New xorm models (`models/actions`) for environments, deployments, decisions and gate requests. Secrets and variables reuse the existing `secret.Secret` / `ActionVariable` tables through a new `EnvironmentID` scope column.
- A new `services/actions/environment` package holds the gate evaluator. It is called from the existing job emitter (`services/actions/job_emitter.go`) when a blocked job is about to become waiting. A cron task handles timers and expiry.
- `jobparser` is extended to read the job's `environment` key.
- Web UI under repo settings, run view and org settings. REST API under `/repos/{owner}/{repo}/environments` and `/orgs/{org}/environments`. A separate unauthenticated-by-session gate callback endpoint is authenticated by a per-run credential.
- The external gate uses `egress.NewWebhookPolicy()`, the same policy as webhooks.

## Technical Context

**Language/Version**: Go (version per `go.mod`), TypeScript and Vue 3 for the frontend, Go HTML templates

**Primary Dependencies**: xorm, chi router, `gitea.dev/modules/actions/jobparser`, `gitea.dev/modules/egress`, existing `models/audit`/`services/audit`, `models/secret`, `services/notify`, `services/cron`

**Storage**: Gitea's supported databases (SQLite, MySQL, PostgreSQL, MSSQL) through xorm. New tables are added with a migration in `modelmigration/v29`, as number 370. Environment secrets are encrypted with the existing `SECRET_KEY` mechanism.

**Testing**: `go test` unit tests next to the code, integration tests in `tests/integration` (`make test-sqlite#TestName`), and `pnpm exec vitest` for any new TS. An e2e test is optional for the approval page.

**Target Platform**: Linux, macOS and Windows server, plus the web UI

**Project Type**: Web service (monolith: Go backend, server-rendered templates, a Vue/TS frontend)

**Performance Goals**: Approval to job start under 30 s and timer accuracy within 1 min (SC-008). The gate evaluator runs on the existing job emitter queue and a once-a-minute cron.

**Constraints**:
- Off by default (FR-007) via a new `[actions] ENVIRONMENTS_ENABLED` setting.
- Workflows without `environment:` must behave identically (SC-009).
- Secrets never go into logs or audit metadata.
- Follows `AGENTS.md`: Conventional Commits, `make fmt`, lint targets, only `locale_en-US.json` edited, and 2026 headers on new Go files.

**Scale/Scope**: Tens of environments per repository and hundreds of pending deployments per instance. No special scaling work.

All previous NEEDS CLARIFICATION items are resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and defines no principles, so there are no gates to enforce. The repository's own rules in `AGENTS.md` and `docs/guidelines-*.md` act as the quality bar: no theoretical-edge-case code, fewest and fastest tests, and the unit-test and lint targets. **Result: PASS (no gates defined).**

Post-design re-check: the design adds no new top-level project, reuses the existing secrets, variables, audit, egress, notification and cron mechanisms, and introduces no new dependencies. **PASS.**

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── external-gate.md
│   └── audit-events.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/v370.go              # new tables + environment_id on secret/action_variable
models/actions/environment.go           # Environment, EnvironmentReviewer, rules
models/actions/deployment.go            # Deployment, DeploymentDecision, GateRequest
models/secret/secret.go                 # EnvironmentID scope, GetSecretsOfTask merge
models/actions/variable.go              # EnvironmentID scope
models/audit/action.go                  # environment:* actions
models/audit/scopes.go                  # (only if a new scope helper is needed)
modules/actions/jobparser/              # parse job `environment:` (name or {name,url})
modules/setting/actions.go              # ENVIRONMENTS_ENABLED
services/actions/environment/           # evaluator, approve/reject, break-glass, gate, expiry, rerun reuse
services/actions/job_emitter.go         # hook: block job until gates pass
services/actions/rerun.go               # approval reuse
services/cron/tasks_actions.go          # timer release + 30-day expiry
services/forms/                         # environment settings form
routers/web/repo/setting/environments.go
routers/web/repo/actions/view.go        # approve/reject/break-glass, batch approve
routers/web/org/setting/environments.go
routers/api/v1/repo/environment.go      # + org, admin override
routers/api/v1/api.go                   # routes
routers/api/actions/gate.go             # external gate callback
modules/structs/environment.go          # API structs
templates/repo/settings/environments*.tmpl, templates/repo/actions/*
templates/swagger/v1_json.tmpl          # via make generate-swagger
options/locale/locale_en-US.json
docs/                                   # none unless user docs live there
tests/integration/actions_environment_test.go, api_actions_environment_test.go
(unit tests next to each new package)
```

**Structure Decision**: Extend the existing Gitea layers (models, services, routers, templates). The only new package is `services/actions/environment`, which keeps gate logic out of the already large `job_emitter.go`.

## Complexity Tracking

No constitution violations. The only notable complexity is that the gate evaluator touches the job emitter. It is justified because it is the single point where a blocked job becomes runnable, so every gate must be enforced there (FR-011, FR-012).
