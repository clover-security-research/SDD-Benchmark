# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature adds organization and repository **rulesets** to Gitea. Each ruleset has enforcement Active / Evaluate / Disabled, ref and repository targeting, and these rule types:

- restrict deletions, block force pushes, restrict creations
- require a pull request with N fresh approvals
- require status checks, including the new *external checks*
- require verified signatures, attributed by key
- push protection, a secret scan of added lines

Rulesets also carry a typed bypass list (user, team, admin role, deploy key/token, Gitea Actions) and delegated **bypass requests** with reviewer teams, a 7-day expiry and a 24-hour scoped approval window. Every evaluation is recorded in **Rule Insights**.

Technical approach:

- **Enforcement point**: the engine (`services/ruleset`) is called from the existing pre-receive hook (`routers/private/hook_pre_receive.go`). Every git push, web-editor commit, contents-API commit and PR merge already passes through it with the doer identity, including Actions task and deploy key via `ExtDoerData`. Explicit calls cover the web/API ref operations that skip the hook: branch delete and rename, tag create and delete.
- **Merge box**: PR merge checks (`services/pull`) consult the same engine.
- **Secret scanning**: new pure package `modules/secretscan`. It streams `git log -p` over the new commits only (`--not --all` inside the quarantine) and matches RE2 patterns. Secret values are never stored, only masked previews and HMAC fingerprints.
- **External checks**: run on a queue, using the existing `modules/egress` security policy (allow list, proxy, dial-time IP checks). Results are written as reserved `ruleset/<name>` commit statuses.
- **Storage**: four new tables plus one notification column in migration 370.
- **UI**: server-rendered Go templates.
- **API**: GitHub-shaped REST endpoints.

Details: [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`). TypeScript for one small editor helper. Go HTML templates.

**Primary Dependencies**: all existing, no new modules in `go.mod` or `package.json`.
- Web routing: chi.
- ORM: XORM.
- Matching and scanning: in-house `modules/glob`, stdlib `regexp` (RE2), `modules/git` / `gitcmd`.
- Outbound requests: `modules/egress` (outbound policy).
- Background and housekeeping: `modules/queue`, `modules/globallock`, `modules/secret`.
- Cross-cutting services: `services/audit`, `services/mailer`, `services/cron`.
- Metrics and frontend: `prometheus/client_golang`, Fomantic UI.

**Storage**: SQL via XORM. Supported targets: SQLite, MySQL, PostgreSQL and MSSQL. New tables `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request` and `repo_external_check`, plus column `notification.ruleset_bypass_request_id` (migration 370, `modelmigration/v29/v370.go`).

**Testing**: Go `testing` + testify unit tests, `tests/integration` (SQLite locally, all DBs in CI), `make test-migration`, Playwright e2e (`tests/e2e`).

**Target Platform**: Linux, macOS and Windows server (single Gitea binary). Git over HTTP(S) and SSH.

**Project Type**: Web service (monolith: Go backend, server-rendered templates, REST API).

**Performance Goals**:
- Ruleset evaluation adds ≤ 2s to pushes with < 100 new commits (SC-007): one streamed `git log -p` per ref, user keys cached per hook call, at most 75 rulesets loaded once per hook call.
- Insights rows are visible within 1 minute (SC-006). They are written synchronously.

**Constraints**:
- No secret value is persisted or displayed (FR-019).
- External check requests obey `[security] ALLOWED_HOST_LIST` / `EGRESS_MODE` / `[proxy]`, including on redirects (≤ 5).
- The hook must never block on the network: external checks run on a queue.
- RE2 only, so custom patterns cannot cause ReDoS.
- Pushes with more than 10 000 new commits are rejected for signature and push-protection rules instead of passing silently.

**Scale/Scope**:
- Up to 75 rulesets per owner.
- Organizations with hundreds of repositories.
- About 40 built-in secret patterns.
- Insights retention of 180 days by default.
- About 7 user stories and 46 functional requirements.

No `NEEDS CLARIFICATION` items remain. All open points were decided and recorded in [research.md](research.md) (R1–R18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding project rules are `AGENTS.md` and the `docs/` guidelines, so they are used as the gates.

| Gate (source) | Status | How the plan complies |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (`guidelines-backend.md`) | PASS | `modules/secretscan` and `modules/setting/ruleset.go` are pure. `models/ruleset` holds data access only. `services/ruleset` holds the engine. Routers call services. |
| Package naming: plural top level, singular sub-packages, snake_case aliases | PASS | `models/ruleset`, `services/ruleset`, `modules/secretscan`; `ruleset_model` / `ruleset_service` aliases |
| Transactions via `db.WithTx`; guard read-then-write with a conditional UPDATE or lock | PASS | Bypass decisions use a conditional UPDATE. Request creation uses `globallock`. Ruleset save and limit check run in `WithTx`. |
| XORM gotchas: declare migration indexes in models, no exemplar `Update` without WHERE, MSSQL TEXT conditions, stable pagination | PASS | Indexes are declared in both places. Lists order by `created_unix DESC, id DESC`. Text columns are never used in struct conditions. |
| Avoid migrations unless needed (`development.md`) | PASS (justified) | New persisted entities are required by FR-038/041/030. One migration (370). |
| Git: pass opened repos, use `RunWithStderr` (`guidelines-backend.md`) | PASS | The engine reuses the hook's opened repo and quarantine env. Scanner commands capture stderr. |
| API: GitHub-compatible, structs in `modules/structs`, swagger registered, pagination with `X-Total-Count`, PATCH for edits, `make generate-swagger` (`guidelines-backend.md`, AGENTS.md) | PASS | Deviations from GitHub are listed with reasons in [contracts/rest-api.md](contracts/rest-api.md) |
| New config documented in `app.example.ini` + docs PR (`development.md`) | PASS | [contracts/configuration.md](contracts/configuration.md) |
| Frontend: Go templates for simple pages, `tw-*` and `flex-*` helpers, `!` over `?.` when a value always exists, kebab-case ids, fetch-action (`guidelines-frontend.md`, AGENTS.md) | PASS | Server-rendered forms plus one small TS module. No Vue. |
| Locale: only edit `locale_en-US.json` (AGENTS.md) | PASS | Flat dotted keys, including `admin.dashboard.cleanup_ruleset_insights` (required by cron `RegisterTask`) |
| Tests: fewest and fastest, unit tests preferred, integration < 2s, e2e < 4s, deterministic waits (`testing.md`, AGENTS.md) | PASS | Strategy in research R18. Clock mocking via `timeutil.MockSet`. |
| Edge cases: only realistic ones; comment the ignored ones (AGENTS.md) | PASS | Only the spec's edge cases are handled. The commit cap is a constant with a short comment (R5). |
| Copyright header with the current year on new `.go` files; errors prefixed with their own function name; sizes as multiplications (AGENTS.md) | PASS | To be followed during implementation, e.g. `1024 * 1024` for the 1 MB limit |
| Security: no secret disclosure, SSRF protections, impersonation-resistant signatures, reserved status context, scoped Actions bypass (spec Assumptions) | PASS | Research R6, R7, R10, R13 |

**Result**: all gates pass and there are no unjustified violations. Items needing justification are in Complexity Tracking.

**Post-design re-check (after Phase 1)**: re-evaluated against data-model.md and contracts. Still PASS. The design adds no new dependencies, no Vue components and no second migration. Every UI action has an API equivalent (FR-046). Every user-facing string is localized.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md                         # This file
├── research.md                     # Phase 0: decisions R1–R18, prior art
├── data-model.md                   # Phase 1: tables, JSON shapes, state machine
├── quickstart.md                   # Phase 1: validation scenarios
├── contracts/
│   ├── rest-api.md                 # REST endpoints and schemas
│   ├── git-push.md                 # rejection output, push options
│   ├── external-check-protocol.md  # request/response for check services
│   ├── web-ui.md                   # routes, pages, permissions
│   └── configuration.md            # app.ini, audit actions, metrics
├── checklists/requirements.md      # from /speckit-specify
└── tasks.md                        # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/
├── secretscan/                    # NEW: built-in patterns, custom pattern compile, line scanner, masking, fingerprint
│   ├── patterns.go  scanner.go  mask.go  (+ _test.go)
├── setting/ruleset.go             # NEW: [ruleset] section (loaded in loadCommonSettingsFrom)
├── structs/repo_ruleset.go        # NEW: API structs
├── metrics/ruleset.go             # NEW: counters/histograms
└── private/pushoptions.go         # + "ruleset.bypass-reason" key

models/
├── ruleset/                       # NEW package
│   ├── ruleset.go                 # Ruleset, conditions, rules, bypass actors, matching, limit
│   ├── evaluation.go              # RulesetEvaluation + details, search options
│   ├── bypass_request.go          # RulesetBypassRequest, conditional decisions
│   ├── external_check.go          # RepoExternalCheck (encrypted secret)
│   └── main_test.go, *_test.go
├── fixtures/ruleset*.yml          # NEW fixtures
├── activities/notification.go     # + NotificationSourceRulesetBypassRequest, RulesetBypassRequestID
├── audit/action.go                # + ruleset / bypass request / external check actions
└── user/user_system.go            # + RulesetUserID (-6) "gitea-rulesets"

modelmigration/
├── migrations.go                  # + newMigration(370, "Add ruleset tables", v29.AddRulesetTables)
└── v29/v370.go, v370_test.go

services/
├── ruleset/                       # NEW package: the engine
│   ├── applicable.go              # load + match rulesets for repo/ref (cached per hook call)
│   ├── evaluate.go                # EvaluateRefUpdate / EvaluateRefOperation / CheckPullRequest
│   ├── rules.go                   # per-rule evaluators
│   ├── pushprotection.go          # git log -p streaming → secretscan
│   ├── signatures.go              # uses asymkey.VerifyCommitSignatureForUsers
│   ├── bypass.go                  # actor matching, approved-request filtering
│   ├── bypass_request.go          # create/decide/expire, notifications + mail
│   ├── external_check.go          # queue, egress client, HMAC, retries, statuses
│   ├── insights.go                # record, search, retention cleanup
│   ├── message.go                 # git rejection text
│   └── notifier.go                # PR opened/synchronized → external checks
├── asymkey/commit.go              # + VerifyCommitSignatureForUsers
├── repository/commitstatus/       # reserved "ruleset/" context guard
├── repository/branch.go           # DeleteBranch / RenameBranch call engine
├── release/release.go             # createTag / DeleteReleaseByID call engine
├── pull/check.go, merge.go, commit_status.go  # merge checks + EffectiveRequiredContexts
├── mailer/mail_ruleset.go         # NEW request/decision mails
├── convert/ruleset.go             # NEW model → API structs; convert/notification.go updated
├── cron/tasks_extended.go         # + cleanup_ruleset_insights
└── repository/delete.go, org/, user/  # deletion cascades

routers/
├── private/hook_pre_receive.go    # call ruleset engine per ref after protection checks; bypass-reason option
├── private/hook_post_receive.go   # enqueue external checks for targeted refs
├── web/web.go                     # routes + rulesetsEnabled middleware; metrics registration
├── web/org/setting_rulesets.go    # NEW org editor
├── web/org/rule_insights.go       # NEW org Insights
├── web/repo/setting/rulesets.go   # NEW repo editor
├── web/repo/setting/external_checks.go  # NEW
├── web/repo/rules.go              # NEW applicable rulesets, Insights, evaluation page, bypass requests
├── api/v1/api.go                  # routes
├── api/v1/repo/ruleset.go, external_check.go, bypass_request.go   # NEW
├── api/v1/org/ruleset.go          # NEW
└── api/v1/swagger/                # registrations (make generate-swagger)

templates/
├── org/settings/rulesets*.tmpl, org/rule_insights.tmpl, org/settings/navbar.tmpl, org/menu.tmpl
├── repo/settings/rulesets*.tmpl, repo/settings/external_checks.tmpl, repo/settings/navbar.tmpl
├── repo/rules/{list,view,insights,evaluation,bypass_request}.tmpl, repo/navbar.tmpl
├── shared/ruleset/{editor,evaluation_details,insights_list}.tmpl
├── repo/issue/view_content/pull_merge_box.tmpl   # ruleset rule failures
└── mail/repo/ruleset_bypass_{request,decision}.tmpl (+ .devtest.yml)

web_src/js/features/ruleset-editor.ts        # NEW, wired from web_src/js/index.ts
options/locale/locale_en-US.json             # new keys
custom/conf/app.example.ini                  # [ruleset], [cron.cleanup_ruleset_insights]

tests/
├── integration/ruleset_test.go, api_ruleset_test.go, ruleset_external_check_test.go
└── e2e/ruleset.test.ts
```

**Structure Decision**: This is Gitea's existing monolith layout. The feature adds one model package (`models/ruleset`), one service package (`services/ruleset`), one pure module (`modules/secretscan`), and new handlers and templates under the existing routers and templates trees. All of it follows the dependency direction in `docs/guidelines-backend.md`. Integration points into existing code are deliberately narrow:

- the pre-receive and post-receive hook handlers
- four web/API ref-operation services
- PR merge checks and required contexts
- the commit status creation choke point
- signature verification (a new function; existing behavior unchanged)
- notifications, audit, cron, metrics and settings registration

## Delivery order (maps to spec priorities)

1. **Foundation**: settings, migration and models, condition matching, engine skeleton in the hook with the deletion, non-fast-forward and creation rules, Insights recording, the org and repo editors and API. This delivers US1 except the PR rule, and the base of US6.
2. **US1 complete**: pull request rule (hook and merge box), required status checks (contexts), inherited read-only views, and the service-level ref operation checks.
3. **US2**: `modules/secretscan`, the push protection rule, the blocked push page and masking.
4. **US5**: bypass actors, including the Gitea Actions scope check.
5. **US3**: bypass requests, notifications and mail, push option, approved-window filtering, and expiry.
6. **US4**: signature attribution.
7. **US6**: Insights filters, org view and retention cron.
8. **US7**: external checks, reserved context, queue, Test connection.
9. **Cross-cutting**: audit actions, metrics, `app.example.ini`, swagger, locale, docs PR.

## Complexity Tracking

> These items are not constitution violations. They are listed because each one deviates from an existing local precedent.

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| First live Prometheus counters and histograms (`modules/metrics/ruleset.go`) | FR-045 asks for counters by outcome and type, decision time and external check latency | Gauges derived from the DB (the existing collector) cannot express latency, and would run aggregate queries over Insights on every scrape |
| New system user `RulesetUserID = -6` | `ruleset/<name>` statuses need a non-human, non-Actions creator so they are attributable and cannot be confused with workflow statuses | Using the Actions user would mislead readers. Using the ghost user loses meaning |
| New notification source plus a column on `notification` | FR-025 and FR-028 require in-app notifications that link to a bypass request | Reusing `IssueID` or `CommentID` would break the existing issue and comment joins and the API conversion |
| Service-level ruleset calls outside the hook (branch delete and rename, tag create and delete) | Those web/API paths run `git` directly and never trigger pre-receive. Without the calls, FR-011 would be bypassable | Routing them through a push would be a large refactor of existing behavior outside this feature's scope |
| New `VerifyCommitSignatureForUsers` beside `ParseCommitWithSignature` | FR-014 needs key-based matching against specific accounts, without the email association | Changing `ParseCommitWithSignature` would alter commit UI trust display and branch protection semantics |
