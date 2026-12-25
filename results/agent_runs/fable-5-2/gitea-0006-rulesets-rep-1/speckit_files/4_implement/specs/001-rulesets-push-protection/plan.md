# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organization owners and repository admins define rulesets that decide how branches and tags may change: restrict creation, deletion and force pushes, require a pull request, status checks and external checks, verified signatures, and block pushes that add credentials. Named actors can bypass a ruleset, blocked contributors can ask a reviewer team for a scoped 24-hour exception, and every evaluation is recorded in Rule Insights.

Technical approach: a new `models/ruleset` package (seven tables, one migration) and a `services/ruleset` evaluator that is called from the `pre-receive` hook after the existing branch-protection checks, from the four service functions that change refs without a push, and from the pull request merge check. Push protection uses a new dependency-free `modules/secretscan` package over `git log -p` of the new commits. External checks are delivered from a queue through the webhook egress policy. Web pages are Go templates; the API follows GitHub's ruleset endpoints. Branch protection is unchanged and still evaluated first.

The plan narrows or settles nine points the specification left open or, in one case (Gitea Actions bypass, FR-020), worded more widely than is safe. They are listed at the top of [research.md](research.md) and need review together with the specification's own ten decisions.

## Technical Context

**Language/Version**: Go 1.27 (backend), TypeScript 6.0 (frontend), Go HTML templates

**Primary Dependencies**: chi router, XORM, Git command line through `modules/git`, `modules/glob`, `modules/egress`, `modules/queue`, Prometheus client, Fomantic-UI and Tailwind CSS classes. No new Go or npm dependency.

**Storage**: The instance database through XORM (SQLite, PostgreSQL, MySQL, MSSQL); seven new tables created by migration 370. No new files on disk.

**Testing**: `go test` unit tests next to the code, integration tests in `tests/integration`, Playwright e2e tests in `tests/e2e`, migration test next to the migration

**Target Platform**: Gitea server on Linux, macOS, Windows and FreeBSD; all supported databases

**Project Type**: Web service with server-rendered UI, REST API and git hook integration

**Performance Goals**: A push of up to 50 commits and 1 MB of added text with all rules active finishes no more than 2 s slower than without rulesets (SC-010). Applying a ruleset to 300 repositories needs no per-repository write (SC-001): organization rulesets are resolved at evaluation time.

**Constraints**: Secret values are never stored, logged, mailed or returned (FR-016). External check requests obey the webhook egress policy on every hop (FR-027). Dependencies flow `cmd → routers → services → models → modules`. Push evaluation fails closed for active rulesets. Files over 1 MB and binary files are not scanned.

**Scale/Scope**: Up to 75 rulesets per organization or repository, 20 custom patterns per ruleset, 40 built-in patterns, organizations with several hundred repositories, Insights kept 180 days by default. About 16 web pages, 30 API endpoints, 7 tables.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so there are no ratified principles. The gates below are the repository's own rules from `AGENTS.md` and `docs/`.

| Gate | Source | Before research | After design |
|------|--------|-----------------|--------------|
| Read the `docs` guides for every area touched | AGENTS.md | PASS: backend, frontend, testing and development guides read | PASS |
| Check prior art in GitHub and GitLab before designing | AGENTS.md | PASS: research.md R2 | PASS |
| Verify before claiming | AGENTS.md | PASS: hook, ref-change, signature, egress, audit and token code read; findings cite files | PASS |
| Dependency direction `routers → services → models → modules` | guidelines-backend.md | PASS | PASS: `modules/secretscan` imports nothing from Gitea; `models/ruleset` holds data only |
| No dependency changes without need | guidelines-backend.md | PASS | PASS: none added |
| API modelled on GitHub, structs in `modules/structs`, swagger regenerated, lists paginated | guidelines-backend.md | PASS | PASS with one recorded deviation: `PATCH` instead of GitHub's `PUT` (research.md R13) |
| Migrations only when needed, new settings also in `app.example.ini` | development.md | PASS: new tables need one migration | PASS: one migration, one `[rulesets]` section, docs companion PR noted |
| Fewest, fastest tests; unit where logic is isolated | AGENTS.md, testing.md | PASS | PASS: matcher, scanner, masking and signature logic are unit tested; integration tests cover hook and API paths only |
| No code for theoretical edge cases | AGENTS.md | PASS | PASS: limits and checks added are those the specification's edge cases name |
| Go templates for forms, Vue only for complex pages, `tw-*` utilities | guidelines-frontend.md | PASS | PASS: templates plus one small TypeScript module |
| Only `locale_en-US.json` edited | AGENTS.md | PASS | PASS |

No violations; Complexity Tracking stays empty.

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
│   ├── external-check-protocol.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── secretscan/                  # new: built-in patterns, matcher, masking, fingerprint
├── setting/rulesets.go          # new: [rulesets] section
├── structs/repo_ruleset.go      # new: API structs
└── private/pushoptions.go       # push option ruleset.bypass-reason

models/
├── ruleset/                     # new: ruleset, bypass actor, reviewer, evaluation, finding,
│                                #      bypass request, external check, external check run
├── audit/action.go              # new audit actions
└── activities/notification.go   # notification source for bypass requests

modelmigration/
├── v29/v370.go                  # new tables
└── migrations.go

services/
├── ruleset/                     # new
│   ├── ruleset.go               # create, update, delete, validation, applicable rulesets
│   ├── evaluate.go              # EvaluateRefChange, rule checks, bypass matching, recording
│   ├── push_protection.go       # git log stream → secretscan → findings
│   ├── bypass_request.go        # submit, decide, expire, notify
│   ├── external_check.go        # CRUD, queue, delivery, test connection
│   ├── insights.go              # queries and redaction
│   └── metrics.go
├── asymkey/commit.go            # signer-first verification for the signature rule
├── repository/branch.go         # evaluator call in DeleteBranch, RenameBranch
├── repository/commitstatus/     # reserve ruleset/ contexts
├── release/release.go           # evaluator call in createTag, DeleteReleaseByID
├── pull/check.go, merge.go      # ruleset check for merges
├── audit/scoped.go              # scoped ruleset and external check actions
├── mailer/                      # bypass request mails
├── uinotification/              # bypass request notifications
├── cron/tasks_extended.go       # retention and expiry tasks
├── org/team.go, user/, …        # remove bypass entries with their team, user or deploy key
├── convert/                     # API conversion with redaction
└── forms/                       # ruleset, external check and request forms

routers/
├── private/hook_pre_receive.go  # evaluator call after branch protection
├── api/v1/repo/ruleset.go, org/ruleset.go, user/bypass_request.go, api.go, swagger/
└── web/repo/ruleset.go, repo/setting/ruleset.go, org/setting/ruleset.go,
    org/ruleset.go, user/bypass_request.go, web.go

templates/
├── repo/ruleset/                # list, insights, blocked push, bypass requests
├── repo/settings/ruleset*.tmpl, navbar.tmpl
├── org/settings/ruleset*.tmpl, navbar.tmpl
├── user/bypass_request/
├── mail/repo/bypass_request*.tmpl
└── swagger/v1_json.tmpl         # generated

web_src/js/features/repo-settings-ruleset.ts   # add and remove rows in the ruleset form
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/ruleset_test.go, api_ruleset_test.go
└── e2e/ruleset.test.ts
```

**Structure Decision**: The feature follows the repository's existing layers. New code is concentrated in three new packages, `modules/secretscan`, `models/ruleset` and `services/ruleset`; everything else is a call into the evaluator from an existing enforcement point or a router, template and API file next to its branch-protection counterpart.

## Design notes

### Evaluation flow

1. Collect the rulesets that apply to the repository and ref ([data-model.md](data-model.md), Ruleset). Skip everything when `[rulesets] ENABLED` is false or the push is to a wiki.
2. For each ruleset, find a matching bypass entry for the doer (research.md R6) and any approved request of the doer for this ruleset and ref (R8).
3. Run the ruleset's rules for the change. Push protection and signatures look at the new commits only (R7, R9).
4. Decide the outcome: no failures → `pass`; failures and a bypass entry → `bypassed`; failures all covered by an approved request → `bypassed (request)`; failures under `evaluate` → `evaluate-fail`; otherwise `fail`. An evaluation that cannot complete is a failure for an active ruleset and a recorded error for an evaluate one.
5. Record one evaluation per ruleset with its findings, count it in the metrics, and reject the change if any active ruleset failed, with the message in [contracts/git-push.md](contracts/git-push.md).

Normal write permission and branch protection are checked before step 1 and are never skipped by a bypass (FR-019).

### Enforcement points (FR-007)

| Change | Entry point |
|--------|-------------|
| git push over SSH and HTTP, web editor, file API, branch create and update, restore branch, merge upstream, pull request merge | `routers/private/hook_pre_receive.go` |
| Branch delete (web, API, after merge), branch rename | `services/repository/branch.go` |
| Tag create and delete, release publish and delete | `services/release/release.go` |
| Merge button state and merge API pre-check | `services/pull/check.go` |
| Pull mirror sync | not evaluated, by specification |

### Delivery order

Following the specification's priorities; each step is usable on its own.

1. Settings, models, migration, ruleset CRUD (service, API, settings pages), evaluator with the creation, deletion, force-push and pull-request rules, bypass list, Insights recording and pages, non-push enforcement points (User Stories 1, 3, 5, 8).
2. Push protection, blocked push page (User Story 2).
3. Bypass requests, notifications, mail, cron tasks (User Story 4).
4. Verified signatures (User Story 6).
5. External checks and the status-check rule (User Story 7).
6. Audit actions, metrics, `app.example.ini`, and the companion documentation PR `docs/development.md` requires.

### Risks

- **Coverage of ref changes**: a future code path that writes refs directly would escape rulesets. The unit test described in research.md R5 guards the known set.
- **Actions bypass**: narrowed against FR-020 (research.md R6, N1); needs PM confirmation because workflows on one release branch pushing to another protected branch will not be bypassed.
- **Reviewer access**: notifications and requests name a repository the reviewer may not be able to read (FR-022 requires it). The notification list must render such an entry without loading repository content.
- **Push latency**: scanning runs inside `pre-receive`. The scan timeout and the 1 MB file limit bound it. SC-010 is measured by hand with the quickstart scenario, not by a timing assertion in a test.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
