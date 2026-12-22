# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add organization- and repository-level **rulesets** that stack on top of existing branch protection and
are enforced for every ref update: deletion/creation/force-push restrictions, require pull request,
required status checks, verified signatures bound to the committer's account, and **push protection**
that scans lines added by new commits for secrets. Rulesets have bypass actors (users, teams, repo admin
role, deploy keys/tokens, trusted Gitea Actions runs), delegated **bypass requests** decided by reviewer
teams, organization/repository **external checks** reported as `ruleset/<name>` commit statuses, and
**Rule Insights** recording every evaluation.

Technical approach (details in [research.md](research.md)): a new `services/ruleset` evaluator runs in
the existing pre-receive handler (`routers/private/hook_pre_receive.go`) after branch protection, which
already sees every push path (SSH/HTTP, web editor, file API, merges); hook-less paths (branch
delete/rename, release tag create/delete) call the same service directly. New commits and added lines
come from one streamed `git log -p` in the quarantine environment; secrets are matched by a new
dependency-free `modules/secretscan` (RE2 patterns, redaction, keyed fingerprints). Data lives in four new
tables (`models/ruleset`) with JSON rule columns; UI uses Go templates; API follows GitHub's ruleset
shape; outbound checks use the webhook egress policy (`modules/egress`).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`, toolchain go1.27.4); TypeScript for small frontend glue; Go HTML templates

**Primary Dependencies**: existing only — chi web routing, XORM, `modules/git` (git CLI), `modules/glob`, `modules/egress`, `modules/queue`, `modules/secret`, `services/asymkey`, `services/notify`, `services/mailer`, `services/audit`, `services/cron`; Go stdlib `regexp` (RE2), `crypto/hmac`. No `go.mod`/`package.json` changes.

**Storage**: SQL via XORM (SQLite, MySQL, PostgreSQL, MSSQL); migration #370 in `modelmigration/v29/v370.go` adds `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request`, `ruleset_external_check` and `notification.ruleset_bypass_request_id`

**Testing**: Go unit tests (`go test`), integration tests in `tests/integration/` (`make test-integration#TestRuleset…`), Playwright e2e (`tests/e2e/ruleset.test.ts`), migration test (`modelmigration/v29/v370_test.go`), `make swagger-check`

**Target Platform**: Gitea server (Linux/macOS/Windows), git ≥ 2.34 on the server for SSH-signature verification (already required for SSH signing)

**Project Type**: Web service (monolith: Go backend + server-rendered templates + REST API v1 + git hooks)

**Performance Goals**: evaluation adds < 2 s to a push of ≤ 50 commits / ≤ 5 MB (SC-007); Insights visible < 1 min (synchronous insert, SC-004); ≤ 2 indexed queries to load rulesets per push

**Constraints**: no full secret value ever persisted or emitted (SC-008); push evaluated before any ref moves; per-hook evaluation time budget (`EVALUATION_TIMEOUT` 30 s) → reject in Active mode; external checks obey webhook egress allow list including redirects; dependency direction `cmd → routers → services → models → modules` (`services/ruleset` must not import `services/pull`)

**Scale/Scope**: organizations with 300+ repositories; ≤ 75 rulesets per owner (org or repo); ~40 built-in secret patterns; 7 user stories, 38 FRs; ~8 new web pages, ~25 API endpoints

No NEEDS CLARIFICATION remain; open choices were decided in [research.md](research.md) (R1–R15).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template (no ratified principles). The binding project
rules are `AGENTS.md` and the `docs/` guides, so they serve as the gates:

| Gate (source) | Status | How the design complies |
|---|---|---|
| Read area guides (AGENTS.md) | PASS | `guidelines-backend.md`, `guidelines-frontend.md`, `testing.md`, `development.md` reviewed; plan follows them |
| Prior art in GitHub/GitLab (AGENTS.md) | PASS | GitHub rulesets shape and names reused; GitLab push rules/secret push protection checked (R1) |
| Dependency direction `cmd → routers → services → models → modules` (backend guide) | PASS | `modules/secretscan` has no model deps; `models/ruleset` only models/modules; `services/ruleset` used by `services/pull`, `services/repository`, `services/release`, `routers/*`, never the reverse |
| Package naming: plural top-level, singular sub-packages, snake_case aliases (backend guide) | PASS | `models/ruleset` (`ruleset_model`), `services/ruleset` (`ruleset_service`), `modules/secretscan` |
| Transactions & race safety (backend guide) | PASS | `db.WithTx` for ruleset save and evaluation batch; conditional `UPDATE` for request decisions (data-model) |
| XORM gotchas (backend guide) | PASS | explicit `WHERE` on updates; indexes declared in models and migration; no TEXT columns in struct conditions (MSSQL); paginated queries order by `id` tiebreaker |
| Git usage (backend guide) | PASS | quarantine env for all hook-time git commands; one streamed process for diff; `RunWithStderr` where stderr is not handled |
| API rules: structs in `modules/structs`, swagger registration, PATCH edits, pagination + `X-Total-Count`, `default` error response (backend guide) | PASS | [contracts/rest-api.md](contracts/rest-api.md) |
| Avoid migrations unless necessary (development.md) | PASS (justified) | new persisted entities cannot be stored otherwise; one migration |
| New config options documented in `app.example.ini` + docs cheat-sheet companion PR (development.md) | PASS | `[rulesets]` section and `[cron.delete_old_ruleset_evaluations]` |
| Frontend: no Vue+Fomantic mix, `fetch-action`, `tw-*`/`flex-*`, `.tw-hidden` helpers (frontend guide) | PASS | Go templates + small vanilla TS module (R14) |
| Locale: only `locale_en-US.json` (AGENTS.md) | PASS | |
| Tests: fewest, fastest; unit where possible; integration < 2 s, e2e < 4 s (AGENTS.md, testing.md) | PASS | R15; one e2e test |
| Errors prefix names the enclosing function; sizes as `1 * 1024 * 1024` (AGENTS.md) | PASS | noted for implementation |
| No theoretical edge cases (AGENTS.md) | PASS | only spec edge cases handled; team/user deletion handled lazily instead of cascades |
| Copyright header with current year on new `.go` files (AGENTS.md) | PASS | 2026 |

**Post-design re-check (after Phase 1)**: PASS — data model, contracts and quickstart introduce no
new dependency, no reverse imports, and one justified migration. The one notable addition is a new
system user `RulesetCheckUserID = -6` (R9), which follows the existing `user_system.go` pattern.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── git-push.md
│   ├── external-check.md
│   └── web-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── secretscan/                      # NEW: patterns, scanner, diff parser, redaction, fingerprint (+ testdata corpus)
├── setting/rulesets.go              # NEW: [rulesets] settings; loaded from setting.go LoadSettings()
├── egress/policies.go               # + NewRulesetCheckPolicy()
├── structs/repo_ruleset.go          # NEW: API request/response structs
└── private/pushoptions.go           # + "ruleset.bypass-reason" key constant

models/
├── ruleset/                         # NEW: ruleset.go, conditions.go, rule.go, evaluation.go,
│                                    #      bypass_request.go, external_check.go (+ tests, fixtures)
├── activities/notification.go       # + NotificationSourceRulesetBypassRequest, RulesetBypassRequestID
├── audit/action.go                  # + ruleset / bypass / external check actions
├── user/user_system.go              # + RulesetCheckUserID (-6) system user
├── fixtures/ruleset*.yml            # NEW test fixtures
└── repo deletion bean list          # + ruleset tables (repo and org deletion cleanup)

modelmigration/
├── migrations.go                    # + newMigration(370, "Add rulesets tables", v29.AddRulesetTables)
└── v29/v370.go, v370_test.go        # NEW

services/
├── ruleset/                         # NEW: crud.go (validation, limits, audit), match.go, evaluate.go
│                                    #      (rules, bypass actors, approvals), commits.go (git log parsing),
│                                    #      signature.go, message.go (git output), bypass_request.go,
│                                    #      external_check.go (client, queue, dispatcher), notifier.go,
│                                    #      insights.go (filtering/visibility)
├── asymkey/commit.go                # + helper exposing instance-key verification flag
├── pull/check.go, merge.go          # CheckPullBranchProtections → ruleset merge check
├── repository/branch.go             # delete/rename → ruleset_service.CheckRefChange
├── release/release.go               # tag create/delete → ruleset_service.CheckRefChange
├── repository/commitstatus/         # reserve "ruleset/" context prefix
├── notify/{notifier,null,notify}.go # + RulesetBypassRequested / RulesetBypassDecided
├── uinotification/notify.go         # in-app notifications
├── mailer/mail_ruleset.go           # NEW emails
├── convert/{ruleset,notification}.go# API conversion (+ visibility filtering)
├── audit/scoped.go                  # + presets
├── cron/tasks_extended.go           # + delete_old_ruleset_evaluations
└── forms/ruleset_form.go            # NEW web forms

routers/
├── private/hook_pre_receive.go      # call ruleset evaluator after branch protection; push options
├── api/v1/api.go                    # route registration
├── api/v1/repo/ruleset*.go          # NEW repo rulesets, checks, evaluations, bypass requests
├── api/v1/org/ruleset*.go           # NEW org equivalents
├── api/v1/swagger/{options,repo,org}.go
├── web/web.go                       # routes + rulesetsEnabled middleware
├── web/repo/setting/ruleset.go      # NEW repo settings pages
├── web/org/setting/ruleset.go       # NEW org settings pages
├── web/repo/ruleset.go              # NEW insights, blocked push page, request page/decision
├── web/org/ruleset.go               # NEW org insights
└── init.go                          # start external check queue

templates/
├── shared/ruleset/{edit,list,checks,insights_table,evaluation_details}.tmpl   # NEW
├── repo/settings/{rulesets,ruleset_checks}.tmpl, navbar.tmpl                   # NEW / + entry
├── org/settings/{rulesets,ruleset_checks}.tmpl, navbar.tmpl                    # NEW / + entry
├── repo/rules/{insights,blocked,request}.tmpl, repo/navbar.tmpl                # NEW / + entry
├── org/rules/insights.tmpl                                                     # NEW
├── mail/repo/ruleset_bypass_{request,decision}.tmpl (+ .devtest.yml)           # NEW
├── user/notification/notification_div.tmpl                                     # + new source
└── swagger/v1-swagger.generated.json                                           # regenerated

web_src/js/features/repo-settings-ruleset.ts     # NEW: row add/remove, test connection
options/locale/locale_en-US.json                 # new strings (incl. admin.dashboard.delete_old_ruleset_evaluations)
custom/conf/app.example.ini                      # [rulesets], [cron.delete_old_ruleset_evaluations]

tests/
├── integration/ruleset_*_test.go                # push rules, push protection, bypass, actions, signatures, checks, API
└── e2e/ruleset.test.ts                          # org ruleset creation + inherited read-only view
```

**Structure Decision**: Gitea's existing layered monolith (`modules` → `models` → `services` →
`routers`, templates and `web_src`) is extended in place; new code is grouped in dedicated
`ruleset`/`secretscan` packages per layer, mirroring how branch protection and webhooks are organized.

## Implementation Phases (for /speckit-tasks)

1. **Foundation** — settings, migration, `models/ruleset` CRUD + matching, `services/ruleset` CRUD with
   validation/limits/audit, API + settings UI for rulesets (US1 management).
2. **Core enforcement (US1)** — evaluator in pre-receive (deletion, creation, force push, PR, status
   checks), merge-box check, hook-less paths, evaluation recording, git output.
3. **Push protection (US2)** — `modules/secretscan`, commit/diff streaming, blocked push page.
4. **Bypass actors (US4)** then **bypass requests (US3)** — notifier, mail, request pages/API, push option.
5. **Verified signatures (US5)**.
6. **External checks (US6)** — egress policy, queue/dispatcher, reserved prefix, UI/API, test connection.
7. **Rule Insights (US7)** — repo/org pages, API filters, visibility, retention cron.
8. Docs (`app.example.ini`), swagger, e2e, performance check per [quickstart.md](quickstart.md).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New DB migration (development.md: avoid migrations) | rulesets, evaluations, requests and checks are new persisted entities | storing them in existing tables (e.g. `protected_branch` config JSON) would break branch protection's first-match semantics and lacks owner-level scope |
| New column on `notification` | in-app notifications must link to a bypass request (FR-020) | `NotificationSourceRepository` has no field to identify the request |
| New system user `RulesetCheckUserID` | external check statuses need a non-human creator so the reserved `ruleset/` prefix can be enforced (FR-030) | reusing the Actions user would mislabel results and let Actions forge them |
