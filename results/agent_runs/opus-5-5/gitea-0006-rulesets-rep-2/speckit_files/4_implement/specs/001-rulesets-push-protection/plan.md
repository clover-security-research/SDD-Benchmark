# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add organization- and repository-level **rulesets** to Gitea. A ruleset has an enforcement mode (Active/Evaluate/Disabled), ref and repository targeting, a set of rules, bypass actors and bypass reviewer teams. The rules are restrict deletions/creations, block force pushes, require a pull request, require status checks, require verified signatures, and push protection for secrets. All rules are enforced in one place: the existing pre-receive hook handler (`routers/private/hook_pre_receive.go`), which every server-side ref change reaches (git over HTTP/SSH, web editor, contents API and PR merges). Rulesets run after branch protection, so both must pass. The same evaluator gives early feedback in the merge box, auto-merge and the web editor.

Supporting pieces:

- **Secret scanning**: a new `modules/secretscan` scans only added lines, streamed from a single quarantine-aware `git log -p` per ref update. It stores redacted values and keyed fingerprints, never the full secret.
- **Signatures**: a new key-based signature verifier in `services/asymkey` ignores commit emails.
- **Bypass**: delegated bypass requests use conditional-update state transitions, in-app notifications and email.
- **External checks**: dispatched through a retrying queue over the existing `[security]` egress policy. Merge gating reads Gitea's own check result table, and the `ruleset/` status context is reserved.
- **Rule Insights**: one rule suite per ref update with per-ruleset evaluations, retention by cron, and restricted finding details.

Details and rationale are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`, toolchain go1.27.4); TypeScript for one small frontend module; Go HTML templates

**Primary Dependencies**:

- Backend: chi router, XORM, in-tree `modules/glob`, `modules/egress` (outbound policy and proxy), `modules/queue`, `modules/secret` (AES), `services/cron`, `services/notify`, `services/mailer` and `services/audit`.
- Signatures: the GPG/SSH verification code already in `services/asymkey` (`ProtonMail/go-crypto`, `sshsig`).
- Frontend: Fomantic UI forms, `fetch-action.ts`.
- No new third-party dependencies.

**Storage**: SQL database through XORM. Supports SQLite, MySQL, PostgreSQL and MSSQL. Adds 8 new tables (migration 370, `modelmigration/v29/v370.go`) and no schema changes to existing tables.

**Testing**: `go test` unit tests next to the code; integration tests in `tests/integration/` (SQLite locally, all DBs in CI); Playwright e2e in `tests/e2e/`; migration test in `modelmigration/v29/`

**Target Platform**: Linux, macOS and Windows server (Gitea binary); git ≥ 2.34 on the server

**Project Type**: Web service (monolith: Go backend with server-rendered templates and REST API)

**Performance Goals**:

- Ruleset evaluation adds ≤ 2 s to a push of up to 100 commits and 10 MB of changes (SC-009).
- Pushes to refs matched by no ruleset add only one indexed query per repository/owner.
- A ruleset that targets 300+ repositories costs nothing per repository at save time, because targeting is evaluated at push time (SC-001).

**Constraints**:

- The full secret is never persisted, logged, emailed or rendered (FR-014, SC-010).
- Pre-receive must stay within the git push timeout.
- Memory stays bounded for large diffs (streaming parse; files > 1 MB and binary files are skipped).
- Outbound check requests follow `[security] EGRESS_MODE` / `ALLOWED_HOST_LIST` on every hop.
- MSSQL limits: no TEXT columns in conditions; inserts are kept below 1000 rows.

**Scale/Scope**:

- Up to 75 rulesets per owner (configurable).
- Organizations with hundreds of repositories.
- Insights retained 180 days by default, on the order of one evaluation row per push per applicable ruleset.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The binding project rules are in `AGENTS.md` and the `docs/` guides; the gates below are derived from them.

| Gate (source) | Status | How the design complies |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (guidelines-backend) | PASS | `modules/secretscan` and `modules/setting/ruleset.go` have no upward imports; `models/ruleset` is data only; evaluation, dispatch and notifications are in `services/ruleset`; routers only call services. |
| Package naming: plural top-level, singular sub-packages, snake_case aliases (guidelines-backend) | PASS | `models/ruleset`, `services/ruleset`, `modules/secretscan`; imported as `ruleset_model`, `ruleset_service`. |
| Transactions via `db.WithTx`; read-then-write guarded by conditional UPDATE (guidelines-backend) | PASS | Ruleset save (ruleset, actors and reviewers) runs in one transaction; bypass decisions use `UPDATE … WHERE status='pending' AND expires_unix > now`. |
| XORM gotchas: explicit WHERE, migration `SyncWithOptions(IgnoreDrop…)`, indexes declared in models, stable pagination by `id`, no TEXT in conditions (guidelines-backend) | PASS | data-model.md uses VARCHAR for filtered columns; lists order by `id DESC`. |
| Git: pass open repos, handle stderr with `RunWithStderr` (guidelines-backend) | PASS | The hook reuses `ctx.env` and the already opened repository; secret scanning uses one streaming `git log` process per ref update. |
| API: GitHub-compatible paths/fields, structs in `modules/structs`, swagger registered, pagination with `X-Total-Count`, method/status conventions (guidelines-backend) | PASS | contracts/rest-api.md follows GitHub rulesets / rule-suites; Gitea additions don't collide. |
| Templates prepare data in Go, structs not maps, no `"root" $` (guidelines-backend) | PASS | Handlers build view structs; finding visibility is decided in Go, not in templates. |
| Frontend: templates for simple pages, no Vue+Fomantic mix, `tw-*`/`flex-*`, `!` over `?.`, fetch wrappers (guidelines-frontend, AGENTS.md) | PASS | One vanilla TS module for dynamic rows; everything else is server-rendered. |
| New config documented in `app.example.ini` + cheat sheet companion PR (development.md) | PASS | contracts/configuration.md; the companion docs PR is a task. |
| Migrations only when needed; models declare migration-created indexes (development.md) | PASS | New tables only; justified because the data is new. |
| Locale: edit only `locale_en-US.json` (AGENTS.md) | PASS | |
| Tests: fewest/fastest, unit where isolated, integration < 2 s, e2e < 4 s, deterministic waits (AGENTS.md, testing.md) | PASS | research R18; the external check stub is an in-process `httptest.Server`; waits poll the result table, not `sleep`. |
| Don't code for unrealistic edge cases (AGENTS.md) | PASS | Every edge case handled comes from spec.md; e.g. no ruleset priority ordering, and no success output on pushes. |
| Prior art checked in GitHub and GitLab (AGENTS.md) | PASS | research R19. |
| No new `go.mod` dependencies without justification (guidelines-backend) | PASS | None added (no gitleaks; patterns are in-tree). |
| Copyright header with current year on new `.go` files; Conventional Commits with `enhance` (AGENTS.md) | PASS | Implementation-phase rule; noted for tasks. |

No violations, so the Complexity Tracking section is empty.

**Post-design re-check (after Phase 1)**: all gates still PASS. The design adds no layers and no new dependencies. Two existing models get small extensions: a notification source enum value and audit action constants. The reserved-context check in `commitstatus.CreateCommitStatus` changes existing behavior for API callers, but only for the new `ruleset/` prefix, which no existing feature uses.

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
│   ├── web-ui.md
│   └── configuration.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── secretscan/                      # NEW: built-in patterns, scanner, redaction, fingerprint (+ tests)
│   ├── patterns.go
│   ├── scanner.go
│   └── scanner_test.go
├── setting/ruleset.go               # NEW: [rulesets] section
└── structs/repo_ruleset.go          # NEW: API request/response structs

models/
├── ruleset/                         # NEW package
│   ├── ruleset.go                   # Ruleset, conditions, rules JSON, matching helpers
│   ├── bypass.go                    # RulesetBypassActor, RulesetBypassReviewer
│   ├── bypass_request.go            # RulesetBypassRequest + state transitions
│   ├── insights.go                  # RulesetRuleSuite, RulesetEvaluation, search options
│   ├── external_check.go            # RulesetExternalCheck, RulesetCheckResult
│   └── *_test.go, main_test.go
├── fixtures/ruleset*.yml            # NEW fixtures
├── activities/notification.go       # + NotificationSourceBypassRequest
└── audit/action.go                  # + ruleset audit actions

modelmigration/
├── migrations.go                    # + newMigration(370, …)
└── v29/v370.go, v370_test.go        # NEW tables

services/
├── ruleset/                         # NEW package
│   ├── ruleset.go                   # CRUD, validation, limits, inherited lookup, cleanup on user/team/key deletion
│   ├── evaluate.go                  # pure evaluator over RefUpdateFacts → per-ruleset outcomes
│   ├── push.go                      # pre-receive integration: gather facts, record suite, format message
│   ├── merge.go                     # PR approvals + status checks (hook and CheckPullMergeable)
│   ├── secrets.go                   # streaming git log -p → secretscan
│   ├── bypass.go                    # actor matching incl. Gitea Actions provenance
│   ├── bypass_request.go            # create/decide/apply/expire
│   ├── external_check.go            # client (egress policy), queue, retries, results, test connection
│   ├── insights.go                  # search + visibility filtering
│   ├── notify.go                    # notifier implementation for requests/decisions
│   └── *_test.go
├── asymkey/commit.go                # + VerifyCommitSignatureByKey
├── repository/commitstatus/         # reserve ruleset/ prefix
├── repository/files/update.go, patch.go  # pre-check rulesets
├── pull/check.go, merge.go          # merge gating via services/ruleset
├── context/repo.go                  # CanCommitToBranch honours rulesets
├── mailer/mail_ruleset.go           # NEW bypass request/decision mails
├── notify/notifier.go, notify.go    # + RulesetBypassRequested/Decided
├── cron/tasks_extended.go           # + cleanup_ruleset_insights, expire_ruleset_bypass_requests
├── audit/scoped.go                  # + scoped ruleset actions
├── user/delete.go, org/team.go      # remove bypass actors/reviewers
└── convert/ruleset.go, notification.go

routers/
├── private/hook_pre_receive.go      # call services/ruleset after branch protection; read ruleset.bypass-reason
├── web/web.go                       # new routes (contracts/web-ui.md)
├── web/repo/setting/rulesets.go     # NEW repo settings + external checks
├── web/repo/rules.go                # NEW rules list, insights, blocked push page, bypass requests, check results
├── web/org/setting_rulesets.go      # NEW org settings + org external checks
├── web/org/rules_insights.go        # NEW org insights
├── api/v1/api.go                    # new routes (contracts/rest-api.md)
├── api/v1/repo/ruleset.go           # NEW
├── api/v1/org/ruleset.go            # NEW
├── api/v1/repo/status.go            # 422 for reserved context
├── api/v1/swagger/{options,repo,org}.go
└── init.go                          # init external check queue

templates/
├── repo/settings/rulesets*.tmpl, external_checks*.tmpl, navbar.tmpl
├── repo/rules/{list,insights,suite,bypass_requests,check_result}.tmpl
├── org/settings/rulesets*.tmpl, navbar.tmpl
├── org/rules_insights.tmpl
├── mail/repo/ruleset_bypass_{request,decision}.tmpl (+ .devtest.yml)
├── user/notification/notification_div.tmpl
└── swagger/v1-*.generated.json      # regenerated

web_src/js/features/repo-settings-ruleset.ts  # NEW dynamic pattern/actor rows
options/locale/locale_en-US.json              # new strings
custom/conf/app.example.ini                    # [rulesets]

tests/
├── integration/ruleset_*_test.go    # one file per user story + API
└── e2e/repo-rulesets.test.ts
```

**Structure Decision**: Follow Gitea's existing layered monolith. New domain packages are `models/ruleset` (persistence) and `services/ruleset` (evaluation, bypass, checks, insights), plus a dependency-free `modules/secretscan`. Integration happens at the hooks that already exist:

- the pre-receive handler,
- `CheckPullMergeable`,
- the files service,
- the commit status service,
- the notifier and mailer,
- cron, audit, and user/team deletion.

Web and API handlers sit next to their branch protection counterparts.

## Implementation Phasing (guidance for /speckit-tasks)

1. **Foundation**: settings, migration and models, `modules/secretscan`, the evaluator core with ref/repo matching, and the pre-receive integration for *deletion / creation / non_fast_forward*. This is enough for US1's rejection path. Then repo and org CRUD (web and API), the inherited read-only view, and audit.
2. **US1 complete**: *pull_request* rule in the hook and merge path, web editor and contents API pre-checks, Evaluate recording.
3. **US2**: push protection scanning, the blocked push page and restricted details.
4. **US3**: bypass requests (web, API, push option), notifications and mail, approval application, the expiry cron.
5. **US4**: bypass actors including Gitea Actions provenance.
6. **US5**: key-based signature verifier and signer records.
7. **US6**: external checks (client, queue, results, reserved context, test connection, merge gating).
8. **US7**: Insights list and filters (repo and org), the retention cron.
9. Docs: `app.example.ini` and the cheat sheet companion PR; swagger regeneration.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
