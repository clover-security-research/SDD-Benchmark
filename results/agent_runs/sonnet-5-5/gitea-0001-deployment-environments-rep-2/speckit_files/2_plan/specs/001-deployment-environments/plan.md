# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add named deployment environments to Gitea Actions. A job declaring `environment: <name>` resolves an environment (repo first, then org), is gated by its protection rules (branch policy → required reviewers → wait timer → external gate), and only then receives environment secrets and variables. Approach: new `models/actions` tables for environments, rules, deployments, approvals and gates; the job emitter holds jobs in a new `StatusBlocked`-compatible "waiting for deployment" state until a deployment-evaluation service releases them; secrets resolution gains an environment layer; every gate-affecting action writes its audit event inside the same DB transaction via a new fail-closed audit helper; external gates reuse the existing egress (webhook) policy; REST API under `/repos/{owner}/{repo}/environments` and `/orgs/{org}/environments`. The whole feature sits behind an instance setting, off by default.

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`), TypeScript + Vue 3 for UI, Go HTML templates

**Primary Dependencies**: xorm (ORM), chi router, existing `models/actions`, `models/secret`, `services/actions`, `services/audit`, `modules/egress` (outbound policy), notification service, `modules/actions/jobparser`

**Storage**: Application DB (SQLite/MySQL/PostgreSQL/MSSQL) via new migration in `modelmigration/v29`; secrets encrypted with the existing secret-key mechanism (as `models/secret`)

**Testing**: Go unit tests (`go test -run`), integration tests in `tests/integration`, migration test per `docs/testing.md`, vitest for any TS, Playwright e2e for the approval page only

**Target Platform**: Linux/macOS/Windows Gitea server; runners unchanged (secrets delivered via existing task payload)

**Project Type**: Web application (Go backend + server-rendered templates + Vue islands)

**Performance Goals**: Release within 1 minute of last rule satisfied (SC-008); evaluation runs in the job-emitter queue and a cron task for timers/expiry

**Constraints**: Fail closed on audit/gate errors; no secret values in API/audit; multi-DB migration; no history rewriting; follow AGENTS.md conventions (locale only `locale_en-US.json`, `make fmt`, `make generate-swagger`, lint targets)

**Scale/Scope**: Orgs with ~40+ repos; handfuls of environments per repo; ≤6 approvals; bulk approve ~10 runs

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template (no ratified principles), so there are no constitutional gates. The binding project rules are in `AGENTS.md` and `docs/guidelines-*.md`; the gates below are derived from them.

| Gate | Status |
|------|--------|
| Prior art checked (GitHub Environments, GitLab Environments/Protected Environments) | Pass — see research.md R1 |
| Migration justified (new persisted entities, no workaround possible) | Pass — research.md R2 |
| Reuse existing audit, notification, permission, egress, secrets code (A13) | Pass |
| Fewest/fastest tests, unit-first | Pass — quickstart.md |
| No theoretical edge cases; spec edge cases are realistic | Pass |
| Docs concise, user-facing; locale only en-US | Pass |

Post-design re-check: Pass. One deviation, justified below (new transactional audit helper).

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
│   └── external-gate.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/                       # new migration: environment tables
models/actions/environment.go             # Environment, rules, reviewers, branch policies
models/actions/deployment.go              # Deployment, approval, gate, break-glass
models/secret/                            # environment scope in secret/variable lookup
models/audit/action.go                    # new `environment:*` action family
services/audit/                           # fail-closed transactional Record variant
services/actions/environment.go           # resolve + rule evaluation
services/actions/deployment.go            # approve/reject/bulk/break-glass/rerun release/expiry
services/actions/gate.go                  # external gate request, credential, callback
services/actions/job_emitter.go           # hold jobs with unresolved deployment
services/actions/rerun.go                 # approval reuse (FR-035)
modules/actions/jobparser/                # parse job `environment:` (string or {name,url})
modules/setting/actions.go                # ENABLED toggle, gate deadline, expiry, rerun window
routers/web/repo/setting/environments.go  # repo settings UI (envs, secrets, vars, rules)
routers/web/org/setting/environments.go   # org-shared environments
routers/web/repo/actions/                 # pending deployments, approve/reject/bulk
routers/api/v1/repo/environment.go        # REST API (+ org, gate callback)
templates/repo/settings/environments*.tmpl, templates/repo/actions/
options/locale/locale_en-US.json
tests/integration/actions_environment_test.go
services/actions/*_test.go, models/actions/*_test.go
```

**Structure Decision**: Extend the existing Gitea layering (models → services → routers → templates); no new top-level packages.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New audit helper that returns an error and joins the caller's transaction | FR-032/SC-004: gate actions must not succeed unrecorded; existing `audit.Record` only logs write failures | Reusing `Record` would allow unrecorded approvals |
