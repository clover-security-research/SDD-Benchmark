# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add organization- and repository-level rulesets to Gitea. A ruleset targets repositories (organization rulesets only) and refs, carries an enforcement mode (Active, Evaluate, Disabled), a set of rules, and a bypass list. Active rulesets are enforced on pushes in the existing pre-receive hook and on pull request merges in the existing merge gate, next to today's branch protection. Every evaluation is recorded for Rule Insights. Push protection scans the added lines of new commits for secrets. Signed-commit rules verify by signing key. Contributors can request a one-off, 24-hour bypass that reviewers approve. External checks run an HTTP service on pushes and pull request updates and publish the result as a commit status.

The approach follows the decisions in `research.md`: extend the existing hook, merge, notification, audit and commit status paths rather than add parallel ones; keep rules as validated JSON on the ruleset row; store evaluation and bypass records in their own tables.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain go1.27.4); TypeScript and Vue for the small interactive parts of the UI.

**Primary Dependencies**: Existing stack only: chi routing, XORM ORM, Go `html/template`, the Gitea git command wrapper (`modules/git`, `modules/git/gitcmd`), the queue and cron services, the mailer, the notifier and `services/audit`. Standard library `regexp` (RE2) for secret and custom patterns. No new third-party modules are planned.

**Storage**: Database (SQLite, MySQL, PostgreSQL, MSSQL) through XORM with one new migration in `modelmigration/v29` (ID 370). No new file storage.

**Testing**: `go test` unit tests next to the code; integration tests in `tests/integration/` (real git push over HTTP and SSH); Playwright e2e in `tests/e2e/` for the settings pages; migration tests in `modelmigration/`.

**Target Platform**: Linux, macOS and Windows servers, as the rest of Gitea.

**Project Type**: Web application (server-rendered Go templates with TypeScript enhancements, REST API, git hooks).

**Performance Goals**: Push evaluation adds one `rev-list` and one `diff` pass over the new commits only (no full history scan). Rule Insights shows an evaluation within 10 seconds of the push (SC-005). Pushes without any active ruleset or any added secret text take no extra git process beyond the existing hook work.

**Constraints**:
- Feature is inert until a ruleset exists (FR-042). With no rulesets, the new code path returns before any git command.
- Secret values are never shown in full (FR-035). Masking is applied before any value reaches a template, a log line, an API response or an email.
- Files over 1 MB and binary files are not scanned (FR-015).
- Organization ruleset limit: 75 per owner by default (FR-009).
- Evaluation records kept 180 days by default (FR-033).
- External check requests time out after 10 seconds and are retried up to 3 times with backoff (FR-028).
- Commit-signature matching uses the signing key, not the commit email (FR-013).

**Scale/Scope**: Organizations with 300+ repositories (SC-001). Up to 75 rulesets per owner. Evaluation records per instance grow with pushes and are purged after the retention window.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has no ratified principles, no gates and no governance rules. No gate can be evaluated against it. Recorded decision: the repository's `AGENTS.md` and the `docs/` guides are the governing conventions for this plan. Checked against them:

- Feature inert until used, no effect on existing repositories: consistent with FR-042.
- No new Markdown outside `specs/`: this plan adds only Spec Kit documents.
- Migrations: the constraint "avoid migrations unless the alternative is a workaround" is met because the feature needs new tables. The migration goes in `modelmigration/`.
- API conventions (`docs/guidelines-backend.md`): request and response bodies become structs in `modules/structs/`, registered in `routers/api/v1/swagger/`.
- Templates: Go prepares the data, templates only render it (`docs/guidelines-backend.md`).

Result: PASS under the repository conventions. No violations, so Complexity Tracking is empty.

**Post-design re-check**: PASS. The design adds no new service, daemon or external dependency beyond the HTTP client and HMAC signing that the external-check requirement needs. The single new package family (`models/ruleset`, `services/ruleset`, `modules/secretscan`) follows the existing `models` → `services` → `routers` layering.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── spec.md              # Feature specification (input)
├── plan.md              # This file
├── research.md          # Phase 0: decisions and prior art
├── data-model.md        # Phase 1: entities, tables, indexes, state transitions
├── quickstart.md        # Phase 1: how to run and validate the feature
├── contracts/
│   ├── rest-api.md      # Phase 1: REST endpoints (org and repo rulesets, bypass requests, external checks, Rule Insights)
│   ├── git-push.md      # Phase 1: push rejection output, push options, Actions bypass identity
│   └── external-check.md# Phase 1: outbound HTTP contract for external checks
├── checklists/
│   └── requirements.md  # Specification quality checklist
└── tasks.md             # Created later by /speckit-tasks, not by this step
```

### Source Code (repository root)

Existing files that change are marked **(extend)**. New files and packages are marked **(new)**.

```text
models/
├── ruleset/                         # (new) rulesets, rules, targets, bypass entries, requests, evaluations, external checks
│   ├── ruleset.go                   # Ruleset model, enforcement mode, validation, count per owner
│   ├── ruleset_list.go              # Queries: rulesets applying to a repo (own + inherited), by owner
│   ├── bypass_request.go            # Bypass request state machine, 24 h approval window, 7 d expiry
│   ├── evaluation.go                # Rule Insights records and filters, retention purge
│   ├── external_check.go            # External check rows, encrypted-at-rest secret handling
│   └── *_test.go
├── git/
│   └── commit_status.go             # (extend) no schema change; external check results reuse commit statuses
├── audit/
│   └── action.go                    # (extend) ruleset created/updated/deleted, bypass request approved/denied, external check added/removed
└── migrations/                      # none; see modelmigration

modelmigration/
└── v29/
    ├── v370.go                      # (new) create ruleset, ruleset_repo_override, ruleset_bypass_request, ruleset_evaluation, external_check tables
    └── v370_test.go                 # (new) migration test via modelmigration/migrationtest

modules/
├── secretscan/                      # (new) pure scanner: pattern catalog, masking, line scanning
│   ├── patterns.go                  # Built-in patterns for the FR-014 categories, each with a credential type name
│   ├── scan.go                      # Scan added lines; skip binary and >1 MB inputs
│   ├── mask.go                      # Masked match rendering (shared by all surfaces)
│   └── *_test.go
├── structs/
│   └── ruleset.go                   # (new) API request and response structs for rulesets, bypass requests, external checks
├── setting/
│   └── ruleset.go                   # (new) [ruleset] config section (ENABLED, MAX_PER_OWNER, EVALUATION_RETENTION_DAYS, BUILTIN_SECRET_PATTERNS, external check timeout)
└── private/
    └── pushoptions.go               # (extend) push option for bypass requests

services/
├── ruleset/                         # (new) business logic
│   ├── evaluate.go                  # Evaluate one push or merge against all applicable rulesets; returns per-ruleset outcomes
│   ├── rules_refs.go                # Restrict deletions, block force pushes, restrict creations
│   ├── rules_pull.go                # Require a pull request, require status checks (merge only)
│   ├── rules_signature.go           # Require verified signatures; calls services/asymkey key-based verification
│   ├── rules_secret.go              # Push protection; collects added lines via git, calls modules/secretscan
│   ├── bypass.go                    # Bypass list matching: user, team, repo admin, deploy key/token, Gitea Actions
│   ├── bypass_request.go            # Submit, approve, deny, expire; reviewer resolution (team or repo admins)
│   ├── notify.go                    # In-product and email notifications for bypass requests
│   ├── external_check.go            # Dispatch external checks, HMAC signing, retries, status publishing
│   ├── cron.go                      # Expire pending requests, purge old evaluations
│   └── *_test.go
├── asymkey/
│   └── commit.go                    # (extend) add key-based verification entry point that ignores author/committer email
├── pull/
│   └── check.go                     # (extend) CheckPullMergeable calls services/ruleset for merge-time rules
├── audit/                           # (extend) record ruleset and bypass events through the existing audit API
├── mailer/
│   └── mailer.go                    # (extend) bypass request mail
└── cron/
    └── tasks.go                     # (extend) register ruleset cron tasks

routers/
├── private/
│   ├── hook_pre_receive.go          # (extend) call services/ruleset after existing branch protection checks
│   ├── hook_proc_receive.go         # (extend) same evaluation for proc-receive pushes
│   └── hook_post_receive.go         # (extend) queue external checks for pushed targeted refs
├── web/
│   ├── org/setting/rulesets.go      # (new) organization ruleset list, create, edit, delete (owners only)
│   ├── repo/setting/rulesets.go     # (new) repository ruleset pages, inherited view, Evaluate override display
│   ├── repo/rule_insights.go        # (new) repository Rule Insights and bypass requests list
│   ├── repo/blocked_push.go         # (new) blocked-push page; masked findings only
│   ├── org/rule_insights.go         # (new) organization Rule Insights (filters)
│   └── repo/setting/external_checks.go # (new) external check CRUD and Test connection
├── api/v1/
│   ├── org/rulesets.go              # (new) organization ruleset endpoints
│   ├── repo/rulesets.go             # (new) repository ruleset endpoints, bypass requests, external checks, rule evaluations
│   └── swagger/options.go           # (extend) register request and response structs
└── ...

templates/
├── org/settings/rulesets/           # (new) list, edit form
├── org/rule_insights.tmpl           # (new)
├── repo/settings/rulesets/          # (new) list, edit form, inherited section, external checks
├── repo/rule_insights/              # (new) insights table and bypass request list
├── repo/blocked_push.tmpl           # (new)
├── shared/rulesets/                 # (new) partials shared by org and repo pages
└── mail/repo/bypass_request.tmpl    # (new) reviewer email

web_src/js/
└── features/repo-rulesets.ts        # (new) rule form toggles, Test connection button, pattern preview

options/locale/locale_en-US.json     # (extend) strings; other locales synced automatically

tests/
├── integration/
│   ├── ruleset_push_test.go         # (new) force push, secret push, Actions bypass, bypass request flow
│   └── api_ruleset_test.go          # (new) API create, list inheritance, limits
└── e2e/
    └── ruleset.test.ts              # (new) create a ruleset through the org settings UI
```

**Structure Decision**: Single Gitea application using the existing layering: `models` (data) → `services` (logic) → `routers` (HTTP, git hooks, API) → `templates` and `web_src`. The new logic sits in `services/ruleset` and `models/ruleset`. The pure scanner sits in `modules/secretscan` so it has no database or git dependency and can be unit tested in isolation. Existing hook, merge, notification, audit and commit-status code is extended in place rather than duplicated.

## Decisions Recorded in This Plan

These were decided without a human reviewer, as required by the planning run. Each is also explained in `research.md`.

1. **Repository override of inherited rulesets**: only organization owners grant it (spec FR-005). Stored in `ruleset_repo_override`.
2. **Secret masking**: first 4 characters plus asterisks, applied at scan time. Full values are never stored, logged or rendered (spec FR-035).
3. **Regex engine**: Go `regexp` (RE2) for built-in and custom patterns. It runs in linear time, so a user-supplied pattern cannot cause catastrophic backtracking.
4. **Signature rule**: a new key-based verification function is added. The existing `verifyCommits` path for branch-protection signed commits is not changed in this feature (see Risks).
5. **Bypass request approval**: stored per ruleset ID and branch name, not per commit. The 24-hour window starts at approval.
6. **Gitea Actions bypass**: applies only when the Actions task's repository equals the target repository (`user_model.GetActionsUserTaskID` and the task's repo ID).
7. **External check result**: a commit status with context `ruleset/<name>`, so the existing required-status mechanism is reused.
8. **Rule storage**: rules, targets and bypass entries are JSON columns on the ruleset row, validated in Go on save. They are never queried in SQL, so normalizing them would add tables with no benefit.

## Risks and Follow-ups

- **SSRF through external checks**: FR-028 requires that check URLs reach internal hosts. Repository admins can therefore make the Gitea server send requests to internal addresses. The `[ruleset]` section can disable external checks (operator switch) and the plan does not add a further address filter, because the requirement excludes one. This should be reviewed by the security team before release.
- **Existing signed-commit branch protection** still compares the commit email in `services/asymkey/commit.go`. This feature leaves that path unchanged. Follow-up: align it with the key-based rule.
- **Evaluate-mode cost**: Evaluate rulesets run the same git work as Active ones. Acceptable because evaluation is the rollout path, but it is measured in the integration tests.
- **Push-option mechanics** (`routers/private/hook_proc_receive.go`) must be confirmed against the current push-option handling during implementation.

## Complexity Tracking

No constitution violations to justify.
