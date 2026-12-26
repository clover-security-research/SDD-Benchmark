# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organization owners and repository admins define rulesets (targets, rules, bypass list, bypass reviewers, enforcement mode) that are evaluated on every change of a branch or tag, in addition to branch protection. Rules: restrict deletions, block force pushes, restrict creations, require a pull request, require status checks (named statuses and external checks), require verified signatures, push protection (secret scanning of added lines). Blocked pushers can request a scoped, time-limited exception from reviewer teams. Every evaluation is recorded and shown in Rule Insights.

Technical approach: a new `models/ruleset` package (six tables, one migration) and a `services/ruleset` evaluation engine called from the existing pre-receive hook handler and from the four service functions that change refs without a push. Secret scanning is a new dependency-free package `modules/secretscan` built on Go's linear-time `regexp`. External checks are dispatched through a queue with the instance's existing outbound-request policy (`modules/egress`). Web pages are Go templates under repository and organization settings; the REST API follows GitHub's ruleset endpoints. Details and rationale: [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain go1.27.4); TypeScript for the small form script; Go HTML templates

**Primary Dependencies**: chi router, XORM, existing internal packages (`modules/git`, `modules/glob`, `modules/egress`, `modules/queue`, `modules/secret`, `services/asymkey`, `services/audit`, `services/notify`, `services/mailer`, `services/cron`); Fomantic-UI and Tailwind classes in templates. No new Go or npm dependency

**Storage**: the instance database through XORM (SQLite, MySQL, PostgreSQL, MSSQL); six new tables and one new column, see [data-model.md](data-model.md). Git repositories are read only (quarantined objects during pre-receive)

**Testing**: `go test` unit tests next to the code, integration tests in `tests/integration`, Playwright e2e in `tests/e2e`, migration test in `modelmigration/v29`, Vitest only if the form script gains testable logic

**Target Platform**: self-hosted Gitea server, all platforms the project builds for

**Project Type**: web service (monolith: Go backend, server-rendered frontend, REST API, git hook integration)

**Performance Goals**: SC-010 — a push of up to 50 commits and 1 MB of changes to a branch targeted by 5 rulesets is at most 2 s slower than without rulesets; one diff pass per ref update shared by all rulesets

**Constraints**: evaluation fails closed for Active rulesets (60 s deadline); a detected secret value is never stored, logged or output; custom patterns are linear-time; outbound check requests obey `[security]` egress settings on every redirect hop; no behaviour change until a ruleset exists (FR-054); integration tests under 2 s each, e2e under 4 s (`AGENTS.md`)

**Scale/Scope**: organizations with 300+ repositories; up to 75 rulesets per organization and per repository; 40 built-in secret patterns, 20 custom per ruleset; 9 user stories, 56 functional requirements; about 12 web pages and 30 API operations

No item is left as NEEDS CLARIFICATION. Choices made without a human are listed in [research.md](research.md#open-items-for-sign-off).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the rules this repository does enforce: `AGENTS.md` and the guides under `docs/`.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Verify before claiming; no assumed code facts | `AGENTS.md` | PASS — code facts in research.md were read in this checkout and marked | PASS |
| Prior art checked in GitHub and GitLab before designing | `AGENTS.md` | PASS — research R15 | PASS |
| Dependency direction `cmd → routers → services → models → modules` | `docs/guidelines-backend.md` | PASS | PASS — `modules/secretscan` has no upward imports; hook handler calls `services/ruleset` |
| Avoid migrations unless needed; breaking model changes get a migration with a test | `docs/development.md`, `docs/testing.md` | PASS — new persisted feature | PASS — one migration, `v370_test.go` |
| API follows GitHub endpoints and fields; PATCH edits; pagination and `X-Total-Count`; structs in `modules/structs`, swagger regenerated | `docs/guidelines-backend.md` | PASS | PASS — [contracts/rest-api.md](contracts/rest-api.md); the one deviation (PATCH instead of GitHub's PUT) follows the repository rule |
| No new dependency without justification | `docs/guidelines-backend.md`, `docs/guidelines-frontend.md` | PASS | PASS — none added |
| Read-then-write guarded by conditional UPDATE | `docs/guidelines-backend.md` | n/a | PASS — bypass request decision (research R7) |
| New config options documented in `custom/conf/app.example.ini` (plus docs-repository PR) | `docs/development.md` | n/a | PASS — `[rulesets]` and two cron sections planned |
| Templates only render prepared data; Vue only for complex interactive pages; `tw-*` utilities | `docs/guidelines-frontend.md` | PASS | PASS — templates plus one small TS module |
| Only `locale_en-US.json` edited | `AGENTS.md` | PASS | PASS |
| Fewest, fastest tests; unit tests where logic is isolated | `AGENTS.md`, `docs/testing.md` | PASS | PASS — scanner, matcher and engine are unit-testable; integration tests only for the wiring |
| No code for theoretical edge cases; humans decide the ones that matter | `AGENTS.md` | PASS | PASS with note — nobody was available, decisions are recorded in research.md for sign-off |

No violations; Complexity Tracking is empty.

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
│   ├── external-check-webhook.md
│   └── web-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modelmigration/
├── migrations.go                     # register migration 370
└── v29/v370.go, v370_test.go         # six tables + notification.bypass_request_id

models/
├── ruleset/                          # NEW: ruleset, bypass actor/reviewer, evaluation, finding,
│                                     #      bypass request, external check, check run; target matcher
├── activities/notification.go        # new source + column
├── audit/action.go                   # new audit actions
└── git/commit_status.go              # reserved "ruleset/" context helper

modules/
├── secretscan/                       # NEW: built-in patterns, scanner, mask, fingerprint
├── setting/ruleset.go                # NEW: [rulesets] section
├── structs/ruleset.go                # NEW: API structs
├── private/pushoptions.go            # ruleset.bypass-reason key
└── metrics/collector.go              # ruleset gauges

services/
├── ruleset/                          # NEW: evaluation engine, rules, bypass matching, requests,
│                                     #      external check client + queue, insights, permissions
├── convert/ruleset.go                # NEW: model → API with viewer level
├── repository/branch.go              # evaluate delete / rename
├── repository/commitstatus/          # refuse reserved contexts
├── release/release.go                # evaluate tag create / delete
├── pull/check.go                     # merge box reporting, signing pre-check
├── mailer/                           # bypass request mails
├── uinotification/, notify/          # bypass request notifications
├── cron/tasks_extended.go            # retention + request expiry tasks
├── user/, org/, repository/ (delete paths)   # remove bypass entries, reviewers, repo data
└── forms/                            # ruleset and external check forms

routers/
├── private/hook_pre_receive.go       # call engine for branches and tags
├── web/web.go                        # routes behind rulesetsEnabled
├── web/shared/ruleset/               # NEW: handlers shared by org and repo settings
├── web/repo/setting/ruleset.go       # NEW
├── web/org/setting/ruleset.go        # NEW
├── web/repo/ruleset.go               # NEW: public list, Insights, blocked push, requests
├── api/v1/api.go                     # routes
├── api/v1/repo/ruleset.go, org/ruleset.go    # NEW
├── api/v1/repo/status.go             # 422 for reserved contexts
└── api/v1/swagger/                   # register options and responses

templates/
├── shared/ruleset/                   # NEW: list, form, checks, insights rows
├── repo/settings/, org/settings/     # navbar entries, wrappers
├── repo/rulesets/                    # NEW: list, insights, blocked_push, bypass_request
├── repo/issue/view_content/          # merge box messages, check failure excerpt
└── mail/                             # NEW: bypass request templates

web_src/js/features/repo-settings-rulesets.ts   # NEW: pattern rows, Test connection
options/locale/locale_en-US.json                # strings
custom/conf/app.example.ini                     # [rulesets], cron sections

tests/
├── integration/ruleset_*_test.go     # NEW
└── e2e/ruleset.test.ts               # NEW
```

**Structure Decision**: The feature is built inside the existing monolith following its layout and dependency direction. New code lives in three new packages — `models/ruleset` (persistence), `modules/secretscan` (standalone scanner), `services/ruleset` (engine and business logic) — and in new handler files beside the existing branch protection ones. Existing files are touched only at the call sites listed above. The exact file names inside existing directories are confirmed when tasks are written.

## Design notes

Decisions that shape the tasks; rationale is in [research.md](research.md).

1. **Single engine, two entry points.** `services/ruleset` exposes one function that takes repository, doer, ref, old and new commit, optional pull request id and the git environment, and returns per-ruleset results. The pre-receive handler calls it after its existing checks; `DeleteBranch`, `RenameBranch`, `createTag` and `DeleteReleaseByID` call it directly. Nothing else decides ruleset outcomes.
2. **Order in the hook.** Write permission and branch protection run first and unchanged. A ruleset bypass can therefore never grant write access or skip branch protection.
3. **Applicable rulesets.** Repository rulesets by `repo_id`; organization rulesets by the repository's current owner, filtered by repository-name patterns; then by ref patterns. Loaded once per hook request and reused for every ref in the batch.
4. **Shared work per ref update.** New commits are listed once; one diff pass feeds push protection for all rulesets; signature results are computed once per commit.
5. **Outcome per ruleset.** `pass`; `fail` (Active, rejects); `evaluate_fail` (Evaluate, never rejects); `bypassed` (a rule failed or could not be evaluated, and a bypass entry or an approved request covers it). All results of a batch are stored before the response is written; a stored `fail` is what the blocked push page and a bypass request refer to.
6. **Fail closed.** Any error or the 60 s deadline makes unfinished Active rulesets fail with `evaluation_incomplete`.
7. **Secret values.** Only `modules/secretscan` sees matched text; its result type has no field for it. Fingerprints are keyed HMACs. No evaluation code logs or formats diff lines.
8. **Signatures.** Existing verification plus an explicit check that the committer address belongs to the signing account; the signer is recorded.
9. **Gitea Actions bypass.** Requires the run's commit (and its workflow file commit) to be contained in a ref the ruleset targets and the run not to be a fork pull request.
10. **Exceptions.** Scope frozen at approval as rule types and fingerprints; matched by requester, repository, ref and time; first decision wins by conditional update; self-approval refused in the service, not only in the UI.
11. **External checks.** Verdicts are stored in `ruleset_check_run` and read from there by the rule; the `ruleset/<name>` commit status is a mirror and the namespace is refused for every other writer inside `CreateCommitStatus`. Organization rulesets accept organization checks only. The API accepts and returns check names and resolves them to ids within the ruleset's owner scope.
12. **Visibility.** One function computes the viewer's level for a ruleset, an evaluation and a check; converters and templates receive already-filtered data, so web and API cannot differ.
13. **Feature switch.** `[rulesets] ENABLED = false` short-circuits the engine, hides routes and navigation, and does not start the queue or cron tasks.

## Delivery order

Follows the spec's priorities; each step is independently testable as described in the user stories.

1. Foundation: settings, models and migration, target matcher, engine skeleton with evaluation records, hook and service call sites, ruleset CRUD for organizations (web and API), inherited read-only view — **US1** with the rules deletion, non-fast-forward, creation, pull request.
2. `modules/secretscan`, push protection rule, findings, git output, blocked push page — **US2**.
3. Bypass list incl. Gitea Actions — **US3**.
4. Rule Insights pages and API — **US6** (needed to inspect Evaluate mode; cheap once records exist).
5. Bypass requests, notifications, mail, push option, expiry task — **US4**.
6. Signature rule — **US5**.
7. Repository rulesets — **US8**.
8. External checks, reserved status namespace, required status checks at merge — **US7**.
9. Audit events, metrics, retention task, limits, feature switch verification — **US9**.

## Risks

| Risk | Mitigation |
|---|---|
| A ref-changing path is missed and bypasses rulesets | Paths enumerated in research R1; one integration test per path |
| A secret value leaks through an error or log | Value confined to `modules/secretscan`; integration test greps database, log and responses for the test secret (quickstart step 4) |
| Push latency | Shared diff pass, literal pre-filter, deadline; measured as in quickstart |
| The thirteen spec decisions and the eight plan decisions are not yet confirmed | Listed in research.md; each is isolated enough to change without restructuring |
| Workflows on protected branches that run untrusted code can use the Actions bypass | Documented next to the bypass entry; same model as GitHub |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
