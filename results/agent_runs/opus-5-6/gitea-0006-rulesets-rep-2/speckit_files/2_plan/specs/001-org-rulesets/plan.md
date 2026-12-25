# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-org-rulesets` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-org-rulesets/spec.md`

## Summary

Organization owners and repository admins define rulesets that restrict how branches and tags change. One evaluator in a new `services/ruleset` package decides every ref update. The pre-receive hook calls it for pushes, merges and web edits; the few services that move refs without the hook (branch rename and deletion, tag creation and deletion) call it directly. Merge pre-checks and the pull request page use the same evaluator as a dry run.

Around it sit five pieces: a secret scanner (`modules/secretscan`), a signer-first signature check (`services/asymkey`), bypass actors and violation-scoped requests, queued external checks, and Rule Insights backed by an evaluation table. Existing branch and tag protection stays as it is and applies as well. Decisions and their reasons are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27; TypeScript and Go HTML templates for the UI

**Primary Dependencies**: existing only: chi, XORM, `42wim/sshsig`, `ProtonMail/go-crypto`, `prometheus/client_golang`, `modules/egress`, `modules/queue`, `modules/globallock`. No new Go or npm dependency.

**Storage**: SQLite, PostgreSQL, MySQL and MSSQL through XORM. Seven new tables and one new `notification` column, in migration 370 (`modelmigration/v29`).

**Testing**: Go unit tests beside the code, integration tests in `tests/integration`, Vitest for form logic, one Playwright flow in `tests/e2e`

**Target Platform**: Gitea server on Linux, macOS and Windows, with Git 2.34 or later (the current minimum)

**Project Type**: web service with server-rendered UI, REST API and Git hooks

**Performance Goals**: under 2 s added to 95% of pushes of up to 100 commits (SC-007); evaluations visible within 5 s (SC-008)

**Constraints**: fail closed for Active rulesets; no full secret at rest or in output; no network call inside the hook; no behavior change until a ruleset exists

**Scale/Scope**: 300 or more repositories per organization, 75 rulesets per owner by default, 40 built-in patterns, 58 functional requirements

There are no open NEEDS CLARIFICATION items.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The project rules in `AGENTS.md` and `docs/` are used instead.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Dependencies flow `routers → services → models → modules` | `guidelines-backend.md` | Pass | Pass: `services/pull`, `services/repository` and `services/release` import `services/ruleset`, never the reverse (R2) |
| Prior art checked in GitHub and GitLab | `AGENTS.md` | Pass | Pass (R1); API vocabulary follows GitHub |
| Migrations only when needed | `development.md` | Pass | Pass: new tables plus one column, no data rewrite |
| API structs, swagger, pagination and `X-Total-Count` | `guidelines-backend.md` | Pass | Pass ([rest-api.md](contracts/rest-api.md)) |
| Read-then-write guarded by conditional update or lock | `guidelines-backend.md` | Pass | Pass: decisions, one-time approvals, limits and check names (R8, R13) |
| No code for theoretical edge cases | `AGENTS.md` | Pass | Pass: each guard maps to a requirement or a path found in the code |
| Fewest, fastest tests; unit first | `AGENTS.md` | Pass | Pass (see Test Strategy) |
| No new dependency without need | `guidelines-backend.md` | Pass | Pass |

No violations, so Complexity Tracking is omitted.

## Project Structure

### Documentation (this feature)

```text
specs/001-org-rulesets/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── external-check.md
│   └── git-and-web.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

New files and packages:

```text
models/ruleset/                  # tables and queries: ruleset, bypass, evaluation, request, check
modelmigration/v29/v370.go       # new tables, notification column
modules/secretscan/              # patterns, matching, masking, fingerprint, redaction; no DB or git
modules/setting/ruleset.go       # [ruleset]
modules/structs/ruleset.go       # API types
services/ruleset/
├── ruleset.go                   # create, update, delete, validation, repository exceptions
├── evaluate.go                  # Evaluate and DryRun; loads applicable rulesets, records outcomes
├── commits.go                   # new-commit ranges and per-push memoization
├── rule_*.go                    # one file per rule type
├── bypass.go                    # bypass actor matching, including Gitea Actions
├── bypass_request.go            # create, decide, match, consume, expire
├── check.go                     # external check CRUD, runner, queue
├── policy_change.go             # rename and default-branch guard
├── insights.go                  # filtered queries and field redaction by viewer
├── cleanup.go                   # retention, deleted actors, transfer
├── metrics.go                   # Prometheus counters and histograms
└── notifier.go                  # starts external checks
routers/api/v1/{org,repo}/ruleset.go
routers/web/shared/ruleset/      # handlers shared by organization and repository settings
routers/web/repo/ruleset.go      # blocked page, Insights, requests
templates/shared/ruleset/        # list, edit form, checks, insights table
templates/{org,repo}/settings/rulesets.tmpl
templates/repo/ruleset/          # blocked push and insights pages
templates/org/ruleset/insights.tmpl
templates/mail/repo/ruleset_bypass.tmpl
web_src/js/features/ruleset.ts   # rule toggles, add and remove rows
tests/integration/ruleset_*_test.go
tests/e2e/ruleset.test.ts
```

Existing files that change:

| Area | Files | Change |
|---|---|---|
| Push hook | `routers/private/hook_pre_receive.go`, `modules/private/hook.go`, `modules/private/pushoptions.go`, `cmd/hook.go`, `modules/repository/env.go` | Evaluate the batch after the existing checks pass; carry the merged head commit; add the `ruleset.bypass-reason` option |
| Branches | `services/repository/branch.go`, `routers/web/repo/branch.go`, `routers/api/v1/repo/branch.go`, `routers/web/repo/setting/default_branch.go` | Evaluate rename and deletion; guard default-branch changes, passing the acting user |
| Tags | `services/release/release.go` | Evaluate tag creation and deletion, which run Git without the hook |
| Repository settings | `services/repository/transfer.go`, `routers/api/v1/repo/repo.go` | Guard rename and the API's separate default-branch path; clean up on transfer |
| Pull requests | `services/pull/check.go`, `services/pull/merge.go`, `services/pull/commit_status.go`, `routers/web/repo/issue_view.go`, `routers/web/repo/pull_merge_box.go`, `routers/web/repo/pull_merge_form.go` | Dry run before merge, blockers in the merge box, blocked merge methods |
| Web editor | `services/context/repo.go`, `services/repository/files/{update,patch}.go` | Offer a new branch when a direct commit would be blocked |
| Signatures | `services/asymkey/signer.go` (new), `models/asymkey/` | Find the signer from the signature, then check the claimed email |
| Commit status | `services/repository/commitstatus/commitstatus.go`, `routers/api/v1/repo/status.go`, `services/actions/commit_status.go` | Reserve `ruleset/`; hold the shared pull request status filter |
| Git | `modules/git/catfile_batch*.go` | Batch reader that accepts the quarantine environment |
| Notifications | `models/activities/notification.go`, `services/convert/notification.go`, `services/notify/`, `services/uinotification/`, `services/mailer/` | Bypass request created and decided |
| Clean-up | `services/user/delete.go`, `services/org/{org,team}.go`, `services/asymkey/deploy_key.go`, `services/repository/delete.go` | Remove references to deleted entities |
| Operations | `models/audit/action.go`, `services/cron/`, `models/user/user_system.go`, `routers/init.go`, `custom/conf/app.example.ini` | Audit actions, cron tasks, system user for check statuses, start-up, settings |
| Routing and text | `routers/web/web.go`, `routers/api/v1/api.go`, `routers/api/v1/swagger/`, settings `navbar.tmpl` files, `options/locale/locale_en-US.json` | Routes, swagger, menus, strings |

**Structure Decision**: use Gitea's existing layers. Rule logic lives only in `services/ruleset`, so the hook, the services that skip it, merge pre-checks and the UI cannot disagree. `modules/secretscan` stays free of database and Git access so it can be unit tested on its own.

## Design Overview

### Evaluating an update

1. The caller supplies repository, doer, ref updates, Git environment and, for merges, the pull request and merged head commit.
2. Load non-disabled organization and repository rulesets that match the repository name and ref. If there are none, return at once.
3. For each ref and ruleset, match bypass actors. A match records `bypassed` and skips that ruleset's rules.
4. Otherwise run every rule, collecting all violations. Commit scans and signature results are shared across rulesets within the push.
5. For Active rulesets, subtract violations covered by the requester's valid approvals.
6. In one transaction, record every evaluation and, only if the whole batch is accepted, consume one-time approvals. If this fails, an Active ruleset rejects the update.
7. Return the decision. On rejection, print the violations and one blocked-page link, creating requests if the push option was given.

An Evaluate ruleset, or an Active one with an exception for this repository, follows the same steps but never blocks. Errors there are logged and recorded where possible.

### Order of work

Each phase leaves a working system and maps to the spec's stories.

| Phase | Content | Stories |
|---|---|---|
| 1. Foundation | Settings, models, migration, ruleset CRUD, targeting, evaluator, evaluation records | — |
| 2. Core rules | Deletions, force pushes, creations, pull request; hook and all non-hook paths; rename guard; exceptions; user, team and role bypass; settings UI and API | US1 |
| 3. Push protection | Scanner, findings, blocked push page | US2 |
| 4. Requests | Create, decide, match, consume, notifications, mail | US3 |
| 5. Signatures | Signer-first check, strict option, merge method display | US4 |
| 6. Automation | Gitea Actions and deploy key entries | US5 |
| 7. Checks | Commit statuses, external checks, reserved names | US6 |
| 8. Insights | Filters, organization view, retention, metrics | US7 |

Phases 3, 5, 6 and 7 depend only on phase 2 and can proceed in parallel. Phases 2 and 3 are both P1, and release is not useful without them. Every API or page that exposes evaluations must apply viewer redaction from the phase that introduces it, not from phase 8.

## Test Strategy

- **Unit**: pattern matching and precedence, secret patterns against reference sets, masking, fingerprints and redaction, new-line detection, approval matching, Gitea Actions trust, signer and email cases, redirect handling, viewer redaction.
- **Integration**: one table-driven test runs each way of moving a ref (HTTP, SSH, web editor, API, merge, automatic merge, update by merge and rebase, fork sync, branch rename and delete, tag and release create and delete) against a blocking ruleset. Others cover each story's acceptance scenarios, concurrent decisions and one-time use.
- **Evasion suite**: one test per route named in SC-002, plus those found during planning (R3, R5, R7, R9).
- **Leak test**: push distinctive secrets through blocked, bypassed and Evaluate paths, then search database rows, API responses, pages, captured mail and logs for the full value (SC-004).
- **Performance**: a benchmark of a 100-commit push with all rules and patterns enabled (SC-007).
- **Databases**: CI runs the integration tests on all four engines. Conditional updates and JSON columns are the parts to watch.

## Risks

| Risk | Mitigation |
|---|---|
| A future feature moves refs without the evaluator | The table-driven test above, and a comment on the Git helpers that skip hooks |
| Built-in patterns block ordinary work | Reference set with a limit under 1% (SC-003); require context for ambiguous formats; per-instance switch |
| A large first push exceeds the time limit | Five-minute limit with a clear message; owners can use Evaluate or a bypass entry during imports |
| Evaluation table growth | Retention task, indexes on filter columns, caps on stored details |
| `SECRET_KEY` rotation | Shared secrets must be re-entered and open secret approvals stop matching; both fail closed |

## Decisions for the Product Owner

Besides D1 to D11 in the spec, planning settled these points, which change visible behavior:

1. *Require a pull request* allows creating a matching branch only when it adds no new commits; otherwise every new `release/*` branch would need a bypass (R6).
2. A GPG key accepted only because its email matched must be verified once before it satisfies *Require verified signatures*. SSH signing keys already need this (R5).
3. A renamed or moved file with unchanged content is not scanned again (R4).
4. Repository rulesets can require only repository checks, and an approval used by a push that another hook then rejects stays used (R8, R9).
5. The spec names release 1.27, but the checkout already carries later migrations (`v29`). Migration 370 targets current `main`; a 1.27 release would need a separate backport decision.
