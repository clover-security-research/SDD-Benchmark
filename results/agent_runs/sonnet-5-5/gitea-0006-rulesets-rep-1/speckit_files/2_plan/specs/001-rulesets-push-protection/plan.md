# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add organization- and repository-scoped rulesets that are evaluated in addition to branch protection on every ref update (git push via the `pre-receive` hook, web editor, contents API, PR merge). A new `services/ruleset` package holds the evaluator, rule implementations (deletion/creation/force-push, require PR, status checks, verified signatures by key, push protection scanner), bypass resolution (actors + approved bypass requests), external check dispatch and Insights recording. New `models/ruleset` tables store definitions, bypass requests, evaluations and external checks. Web UI (org/repo settings + Insights tab), REST API under `/api/v1`, settings, metrics, audit events and a cron cleanup complete the feature. Design decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), TypeScript + Vue 3 / Go HTML templates for UI

**Primary Dependencies**: chi router, XORM, existing `services/audit`, `modules/egress`, `modules/secret`, `services/mailer`, `services/notify`, `models/asymkey`, `prometheus` metrics (`modules/metrics`); no new third-party dependencies planned

**Storage**: Gitea database (SQLite/MySQL/PostgreSQL/MSSQL) via XORM; new migration `343` in `modelmigration/v1_27`

**Testing**: Go unit tests (`go test -run`), integration tests in `tests/integration`, migration test in `modelmigration/v1_27`, Playwright e2e for the main UI flows (`make test-e2e`)

**Target Platform**: Linux/macOS/Windows Gitea server (single binary, hooks call back through the private API)

**Project Type**: web-service (monolithic Go backend + server-rendered templates + Vue islands)

**Performance Goals**: ≤1 s added to a typical push (≤100 new commits) (SC-010); one `git rev-list`/diff pass shared by signature, push-protection and PR checks

**Constraints**: Fail closed on Active rulesets; secrets never stored or shown unmasked outside the blocked-push page; external checks asynchronous (never block the pre-receive hook); DB-agnostic queries (incl. MSSQL limits)

**Scale/Scope**: 75 rulesets per owner (configurable), 100+ repositories per org ruleset, 180-day Insights retention

No NEEDS CLARIFICATION remain; open items were decided in research.md.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so the binding gates are the repository's `AGENTS.md` and `docs/` guidelines:

| Gate | Status |
|------|--------|
| Dependency direction `cmd → routers → services → models → modules` | Pass: models in `models/ruleset`, logic in `services/ruleset`, pure scanners/patterns in `modules/secretscan`, config in `modules/setting` |
| Migration only for persisted struct changes, with migration test | Pass: new tables only; `modelmigration/v1_27/v343.go` + test |
| API: structs in `modules/structs`, swagger registered, pagination, status codes per guideline | Planned; `make generate-swagger` |
| Prior art (GitHub rulesets/push protection, GitLab push rules) | Done, see research.md |
| No theoretical edge-case code; comments minimal | Applied; edge cases limited to those in spec |
| Locale only in `locale_en-US.json`; docs concise | Planned |
| Fewest/fastest tests, unit where possible | Planned in quickstart |
| `make fmt`, `lint-go/js/css/templates`, `generate-swagger` | Listed as completion gates |

Post-design re-check: Pass; the one flagged risk (internal-address external checks, spec Assumption) is mitigated in research.md R7. No complexity violations.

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
│   ├── external-check.md
│   └── git-hook-output.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v1_27/v343.go (+ _test.go)    # new tables
models/ruleset/                               # Ruleset, Rule, bypass actors/reviewers, BypassRequest, Evaluation, ExternalCheck + queries, targeting matcher
modules/secretscan/                           # built-in patterns + line scanner (pure, unit-tested)
modules/setting/ruleset.go                    # [ruleset] ENABLED, BUILTIN_SECRET_PATTERNS, EXTERNAL_CHECK_TIMEOUT, INSIGHTS_RETENTION, MAX_PER_OWNER
modules/structs/ruleset.go                    # API request/response structs
modules/private/hook.go                       # + push-option/bypass reason + actor kind fields on HookOptions
services/ruleset/                             # evaluator, rules, bypass, push protection, externalcheck, insights, notifications, cron cleanup, metrics
routers/private/hook_pre_receive.go           # call evaluator for branch/tag/deletion
routers/private/hook_post_receive.go          # trigger external checks, print blocked/bypass links
routers/api/v1/{org,repo}/ruleset*.go         # REST (+ swagger registration)
routers/web/{org,repo}/setting/ruleset*.go    # settings pages; routers/web/{org,repo}/ruleset_insights.go, bypass request pages
services/repository/files, services/pull      # call evaluator for web-editor/API commits and merges; PR status-check gate
services/audit + models/audit                 # new actions
templates/{org,repo}/settings/ruleset*.tmpl, templates/repo/ruleset/  ; web_src/js/features/ruleset-*.ts (+ Vue only where needed)
options/locale/locale_en-US.json
tests/integration/ruleset_*_test.go ; tests/e2e/ruleset.test.ts
docs: changelog entry not needed; user docs live in the separate docs repo
```

**Structure Decision**: Follow Gitea's existing layered layout (models → services → routers) with one new model package, one new service package and one pure module package; no new top-level directories.

## Complexity Tracking

No constitution violations to justify.
