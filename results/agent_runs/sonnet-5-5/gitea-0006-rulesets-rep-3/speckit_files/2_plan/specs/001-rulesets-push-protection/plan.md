# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add organization- and repository-level rulesets (branch/tag targeting, rules, bypass list, bypass reviewers, Active/Evaluate/Disabled enforcement) evaluated in the existing `pre-receive` hook path (`routers/private/hook_pre_receive.go`) and on web-editor/API/merge writes, in addition to branch protection. A new `services/ruleset` package owns evaluation, secret scanning, bypass grants and external checks; new `models/ruleset` tables store rulesets, bypass requests, evaluations and external checks. Web UI (org + repo settings, Insights tab, blocked-push page), REST API and operator settings follow existing Gitea patterns. See [research.md](research.md) for decisions.

## Technical Context

**Language/Version**: Go 1.27 (go.mod), TypeScript/Vue for frontend, Go HTML templates

**Primary Dependencies**: xorm, chi router, Gitea `modules/git` (gitcmd), `modules/egress` (webhook policy), `services/audit`, notification/mailer services, Prometheus collector in `modules/metrics`, existing GPG/SSH verification in `models/asymkey`

**Storage**: Gitea database (SQLite/MySQL/PostgreSQL/MSSQL) via new tables created by a migration in `modelmigration/v29`; no new external store

**Testing**: `go test` unit tests (pattern matching, scanner, evaluator, grant logic), integration tests in `tests/integration` (push rejection, API, permissions), Playwright e2e for the blocked-push page and bypass flow, migration test per `docs/testing.md`

**Target Platform**: Linux/macOS/Windows Gitea server, release 1.27

**Project Type**: Web application (Go backend + server-rendered templates + Vue/TS)

**Performance Goals**: Evaluation adds ≤1 s for pushes of up to 50 commits without external systems (SC-008); organization ruleset visible in repos within 1 min (SC-001)

**Constraints**: Fail closed on evaluator error for refs under Active rulesets; secret values never leave the blocked-push page/authorized viewers unmasked (FR-021); no behaviour change until a ruleset exists (FR-035)

**Scale/Scope**: Up to 75 rulesets per owner (configurable), 300+ repositories per org ruleset

No NEEDS CLARIFICATION remain.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template and defines no gates. The binding project rules come from `AGENTS.md` and `docs/guidelines-*.md`, and are applied here:

- Verify before claiming; check prior art (GitHub rulesets, GitLab push rules) — recorded in research.md. PASS
- Avoid migrations unless needed: new tables are unavoidable, a single migration is used. PASS (justified)
- Only edit `locale_en-US.json`; `make generate-swagger` after API work; `make fmt` / lint targets. PASS (tasks phase)
- Fewest, fastest tests, unit-first. PASS

Post-design re-check: PASS, no violations; Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── hook-and-git-interface.md
│   └── external-check.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/v370.go           # create tables; register in modelmigration/migrations.go
models/ruleset/                      # Ruleset, Target, Rule, BypassActor, BypassRequest, Evaluation, ExternalCheck
models/audit/action.go               # new audit actions
modules/setting/ruleset.go           # [ruleset] operator settings
modules/structs/ruleset.go           # API structs
modules/private/hook.go              # carry ref/user context if new fields are needed
services/ruleset/                    # matcher, evaluator, rules, scanner (+patterns), bypass, externalcheck, retention cron, metrics
services/audit/                      # record ruleset events
services/mailer/, services/notify    # bypass-request mail and in-app notification
routers/private/hook_pre_receive.go  # call evaluator for branches and tags
routers/web/repo/setting/ruleset.go  # repo settings, external checks
routers/web/repo/ruleset_insights.go # repo Insights tab, blocked-push page, bypass request
routers/web/org/setting/ruleset.go   # org rulesets, org Insights
routers/api/v1/{repo,org}/ruleset.go # REST API
services/pull/                       # status-check and approval gating hook-in for merges
services/repository/files, routers/api/v1/repo/file.go  # evaluate web editor/contents API writes
templates/repo/settings/ruleset*.tmpl, templates/org/settings/ruleset*.tmpl, templates/repo/ruleset/*.tmpl
web_src/js/features/ruleset-*.ts     # target/rule editor interactions
options/locale/locale_en-US.json
docs/                                # none beyond user docs in the docs repo; settings documented in app.example.ini config cheat sheet
tests/integration/ruleset_*_test.go, tests/e2e/ruleset.test.ts
```

**Structure Decision**: Extend Gitea's existing layered layout (models → services → routers/templates), with one new model package and one new service package. Evaluation is a pure function of (ruleset set, push facts) so it is unit-testable apart from git.

## Complexity Tracking

No constitution violations to justify.
