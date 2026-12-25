# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organization owners and repository admins define rulesets (targets, rules, bypass list, bypass reviewer teams, enforcement state) that are evaluated, together with existing branch protection, on every change of a branch or tag. Rules cover deletions, creations, force pushes, required pull requests, required status checks (including external check services), verified signatures and push protection (secret scanning). Every evaluation is recorded for Rule Insights; blocked contributors can request a narrowly scoped, time-limited bypass that a reviewer team decides.

Technical approach: a new `ruleset` domain following the repository's layering (`models/ruleset` → `services/ruleset` → `routers`), a dependency-free scanner in `modules/secretscan`, and one evaluation entry point that the pre-receive hook and the four ref-changing services that do not run hooks call before a ref moves. External checks reuse the webhook outbound-request policy (`modules/egress`), the queue module and commit statuses. No new Go or JS dependencies.

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4) backend; TypeScript frontend, Go HTML templates

**Primary Dependencies**: chi router, XORM, existing `modules/egress` (outbound policy), `modules/queue`, `modules/glob`, `modules/secret`, `modules/globallock`, `services/notify`, `services/audit`, `services/mailer`, Prometheus client (already vendored); Fomantic UI + Tailwind (`tw-*`) for templates. Nothing new is added to `go.mod` or `package.json`.

**Storage**: Relational database through XORM (SQLite, MySQL, PostgreSQL, MSSQL). Six new tables and one new column, created by migration 370 in `modelmigration/v29`. See [data-model.md](data-model.md).

**Testing**: Go unit tests next to the code (`go test -run '^TestName$' ./path/`), integration tests in `tests/integration/`, one Playwright e2e test in `tests/e2e/`, migration test `modelmigration/v29/v370_test.go`

**Target Platform**: Self-hosted Gitea server (Linux, macOS, Windows), all four supported databases

**Project Type**: Web service (server-rendered web UI, REST API v1, git over HTTP and SSH)

**Performance Goals**: A push of up to 100 commits to a targeted ref completes within 2 seconds of its time without rulesets (SC-011). Ruleset lookup per push is one query per owner and one per repository, cached for the request.

**Constraints**: Secret scanning is bounded (RE2 patterns, per-push time budget, 1 MB file limit, capped line length and custom pattern count/size). Full secret values are never persisted or logged. Outbound requests only through the egress policy. Dependency direction `routers → services → models → modules`; `services/ruleset` must not import `services/pull` or `services/repository`.

**Scale/Scope**: Up to 75 rulesets per owner (operator setting), organizations with 300+ repositories, Insights retention 180 days. Roughly 10 web pages, 25 API operations, 7 rule types, 40 built-in secret patterns.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: it defines no principles, so it imposes no gates. The repository's own rules in `AGENTS.md` and `docs/` are used as the gates instead.

| Gate (source) | Status | Notes |
|---|---|---|
| Layering and dependency direction (`docs/guidelines-backend.md`) | PASS | `models/ruleset`, `modules/secretscan`, `services/ruleset`, routers on top; evaluation reads approvals and statuses through models, not `services/pull` |
| Avoid migrations unless needed; declare indexes on models (`docs/development.md`, backend guide) | PASS | One migration for genuinely new tables; no change to existing columns apart from one added notification column |
| API modelled on GitHub, PATCH for edits, pagination with `X-Total-Count`, swagger structs (`docs/guidelines-backend.md`) | PASS | See [contracts/rest-api.md](contracts/rest-api.md); one documented deviation (PATCH instead of GitHub's PUT) |
| Check prior art in GitHub and GitLab before designing (`AGENTS.md`) | PASS with caveat | Compared in [research.md](research.md) from knowledge of their public documentation; the documentation was not re-fetched in this step |
| No code for theoretical edge cases; decisions on edge cases that matter go to humans (`AGENTS.md`) | PASS | Open decisions are listed in [research.md](research.md#decisions-that-need-confirmation) |
| Config options also in `custom/conf/app.example.ini` plus companion docs PR (`docs/development.md`) | PASS | Planned in [contracts/settings.md](contracts/settings.md) |
| Frontend: Go templates for simple pages, `fetch-action`, `tw-*` utilities, no new framework mix (`docs/guidelines-frontend.md`) | PASS | Templates plus one small TS feature module; no Vue component needed |
| Fewest, fastest tests; unit tests where logic is isolated (`docs/testing.md`, `AGENTS.md`) | PASS | Scanner, matching and bypass scoping are unit-tested; integration tests only for hook, API and permission behavior |
| Only `locale_en-US.json` edited | PASS | |

Post-design re-check (after Phase 1): no new violations. Complexity Tracking stays empty.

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
│   ├── web-routes.md
│   ├── git-push.md
│   ├── external-check.md
│   └── settings.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modelmigration/
├── migrations.go                      # register migration 370
└── v29/v370.go, v370_test.go          # new tables + notification column

models/
├── ruleset/                           # NEW: Ruleset, Evaluation, Finding, BypassRequest, ExternalCheck, ExternalCheckRun
├── activities/notification.go         # new notification source for bypass requests
└── audit/action.go                    # ruleset, bypass request and external check actions

modules/
├── secretscan/                        # NEW: built-in patterns, custom pattern validation, scanner, masking, fingerprint
├── setting/ruleset.go                 # NEW: [rulesets] section
├── egress/policies.go                 # NewExternalCheckPolicy (same lists and proxy as webhooks)
├── private/pushoptions.go             # push option for bypass requests
└── structs/ruleset.go                 # NEW: API request/response structs

services/
├── ruleset/                           # NEW
│   ├── ruleset.go                     # create/update/delete, validation, limits, audit
│   ├── match.go                       # repository and ref targeting, applicable rulesets
│   ├── evaluate.go                    # evaluation entry point, per-rule checks, recording
│   ├── bypass.go                      # bypass actors, requests, decisions, exemptions
│   ├── scan.go                        # runs modules/secretscan over new commits
│   ├── externalcheck.go               # CRUD, test connection, dispatch queue, result recording
│   ├── insights.go                    # listing with per-viewer redaction
│   ├── notifier.go                    # notify.Notifier: dispatch external checks, clean up on delete
│   ├── metrics.go                     # Prometheus counters and histograms
│   └── cleanup.go                     # retention and expiry
├── asymkey/commit.go                  # key-based verification attributed to the key owner
├── repository/branch.go, transfer.go  # evaluate delete/rename; guard repo rename and default-branch change
├── release/release.go                 # evaluate tag create/delete outside hooks
├── repository/commitstatus/           # reserve the ruleset/ context prefix
├── pull/check.go, commit_status.go    # ruleset status checks and approvals in mergeability
├── mailer/                            # bypass request and decision mails
├── uinotification/                    # bypass request notifications
├── cron/tasks_extended.go             # cleanup task
└── convert/                           # model → API struct conversion

routers/
├── private/hook_pre_receive.go        # call ruleset evaluation after branch/tag protection
├── web/shared/ruleset/                # NEW: handlers shared by repo and org settings
├── web/repo/setting/ruleset.go        # NEW
├── web/org/setting/                   # ruleset and external check pages
├── web/repo/ruleset.go                # NEW: read-only rules, Rule Insights, blocked push page, bypass requests
├── web/org/ruleset.go                 # NEW: organization Rule Insights
├── web/web.go                         # routes
└── api/v1/{repo,org}/ruleset.go, api.go, swagger/   # API

templates/
├── shared/ruleset/                    # editor form, list, insights table (used by repo and org)
├── repo/settings/, org/settings/      # navbar entries, pages
├── repo/ruleset/                      # rules, insights, blocked push, bypass request
└── mail/repo/ruleset/                 # bypass request and decision mails

web_src/js/features/ruleset-settings.ts    # dynamic rows in the editor form
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/ruleset_test.go, api_ruleset_test.go
└── e2e/ruleset.test.ts
```

**Structure Decision**: The feature follows the existing layout of the Gitea monolith: one new model package, one new module, one new service package, and handlers in the existing `routers/web`, `routers/api/v1` and `routers/private` trees. Organization- and repository-level pages share handlers and templates under `routers/web/shared/ruleset` and `templates/shared/ruleset`, as secrets and Actions settings already do.

## Design Overview

Details are in [research.md](research.md); the points below are the ones that shape every task.

### One evaluation entry point

`services/ruleset.Evaluate` takes the repository, the actor (including deploy key or Actions task identity), a list of ref changes (ref, old commit, new commit), the pull request being merged (if any), the push options and the git environment of the quarantined objects. It returns the violations and records one evaluation per (ref, applicable ruleset).

Callers, all before the ref moves:

| Path | Where |
|---|---|
| git push over HTTP/SSH, web editor, API file changes, branch creation, branch update, pull request merge, update-by-rebase, merge-upstream | `routers/private/hook_pre_receive.go` (these all push through hooks today) |
| Branch deletion in UI/API, including delete-after-merge | `services/repository/branch.go` `DeleteBranch` |
| Branch rename (evaluated as delete + create) | `services/repository/branch.go` `RenameBranch` |
| Tag creation through release or tag UI/API | `services/release/release.go` `createTag` |
| Tag deletion through release or tag UI/API | `services/release/release.go` `DeleteReleaseByID` |

Not evaluated, as the spec decides: wiki repositories, pull-mirror synchronization, `refs/for/*` and `refs/pull/*`.

Order in the hook: access control, then the existing branch/tag protection (unchanged), then rulesets. `preReceiveBranch` currently returns early on its allowed paths; it is restructured so that an allowed result falls through to the ruleset evaluation. Rulesets never relax branch protection, and branch protection never relaxes rulesets (FR-004).

The pre-receive hook is all-or-nothing in git: one violating ref rejects the whole push. All refs are still evaluated so the output lists every violation; see the decision in research.md.

### Security-relevant design rules

These carry the spec's protective requirements into the implementation and must not be dropped by later steps.

- **Authorization is checked in the service layer for every operation**, web and API alike: organization rulesets and organization external checks need an organization owner; repository ones need repository admin. Inherited rulesets are read-only in repository routes. Object IDs in URLs (ruleset, evaluation, bypass request, external check) are always loaded together with their repository or owner, never by ID alone.
- **A merge is recognised only when the pull request's base repository and base branch equal the ref being changed.** The pull request ID reaches the hook through server-set environment only (SSH and HTTP pushes set it to 0 or leave it unset; verified in `cmd/serv.go` and `routers/web/repo/githttp.go`). Without the base-branch comparison, updating a pull request's *head* branch would pass *Require a pull request* on that head branch.
- **Bypass list entries are matched after access control and per ruleset.** Matching never grants access and never skips branch protection or another ruleset.
- **Gitea Actions bypass** applies only when the pusher is an Actions task of this repository, the run's workflow content comes from this repository, the run is not triggered by a pull request event, and the workflow commit is reachable from the current tip of a branch the ruleset covers.
- **Approved bypass requests are consumed by a conditional update** (`... WHERE id = ? AND consumed_unix = 0`), and decisions by a conditional update on `status = pending`, so concurrent pushes or decisions cannot both succeed. Requesters cannot decide their own request.
- **Secret values exist only in memory during the scan.** Stored: pattern ID, file, line, commit, masked preview, keyed fingerprint (HMAC with a key derived from `SECRET_KEY`, so stored fingerprints cannot be brute-forced offline). The fingerprint is never returned by any page or API. Log and error messages never include the matched text.
- **Finding location and masked preview are loaded only for authorized viewers** (pusher, bypass reviewers of that ruleset who can read the repository, repository admins). Other readers get rule and secret type. The blocked push page answers 404 to everyone else.
- **Organization Rule Insights filters by repositories the viewer can read in the query itself**, so neither rows nor counts leak.
- **External check requests use the webhook egress policy at dial time**, which also covers redirects and DNS rebinding; redirects are limited to 5 and to `http`/`https`. Addresses are pre-checked on save and test for a clear error. Response bodies are read through a size limit.
- **A required external check is satisfied only by the system's own run record** (keyed by check ID, repository and commit), not by the commit status text. The `ruleset/` commit status context prefix is refused for every caller except the external check service, and repository-level check names may not collide with organization-level ones.
- **Shared secrets of external checks are encrypted with `modules/secret`** and never rendered or returned after saving.
- **Signature verification by key accepts only keys whose ownership the account has proven**, an unexpired key, and an active, login-allowed owner; the verified identity is the key owner.
- **A repository admin cannot take a repository out of an Active organization ruleset**: repository rename and default-branch change are refused for non-owners when coverage by an Active organization ruleset would be lost.

## Phases

- **Phase 0 (done)**: [research.md](research.md) — prior art, verified facts about the codebase, design decisions, decisions that need confirmation.
- **Phase 1 (done)**: [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).
- **Phase 2**: `/speckit-tasks` (separate step). Suggested slicing by user story priority: foundation (settings, models, migration, matching, evaluation skeleton, recording) → US1 → US2 → US3 → US5 → US4 → US6 → US7 → audit, metrics, cleanup.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
