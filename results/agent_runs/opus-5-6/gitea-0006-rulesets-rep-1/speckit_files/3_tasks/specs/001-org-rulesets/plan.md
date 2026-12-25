# Implementation Plan: Organization Rulesets & Push Protection

**Branch**: `001-org-rulesets` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-org-rulesets/spec.md`

## Summary

Organizations and repositories get rulesets: named policies over branches or tags that apply together with existing protection, record every evaluation, and allow narrow, reviewed exceptions. Push protection rejects credentials before a ref moves.

One evaluator in a new `services/ruleset` package decides every change. It is called from the pre-receive hook, and directly from the services that rename or delete branches and create or delete tags, because those do not run the hook. Merges are additionally pre-checked so that a refusal is explained, recorded and open to a bypass request. No new dependency is needed.

## Technical Context

**Language/Version**: Go as in `go.mod` (1.27 toolchain here); TypeScript; Go HTML templates

**Primary Dependencies**: existing only: chi, XORM, `modules/glob`, `modules/egress`, `modules/queue`, `42wim/sshsig`, ProtonMail go-crypto, Prometheus client, Fomantic-UI CSS

**Storage**: SQLite, PostgreSQL, MySQL, MSSQL through XORM; six new tables, one new column

**Testing**: `go test`, integration tests, Playwright e2e, migration tests

**Target Platform**: Gitea server, all supported platforms; Git ≥ 2.34

**Project Type**: web service with server-rendered UI and REST API

**Performance Goals**: at most 2 s added in 95% of pushes of up to 100 commits (SC-007)

**Constraints**: Active rules fail closed, Evaluate rules never block; 30 s evaluation limit per batch; credentials never persisted or logged; no behavior change before the first ruleset exists, other than the reserved `ruleset/` status prefix

**Scale/Scope**: organizations with 300+ repositories; 75 rulesets per owner; one Insights row per ruleset and ref change, kept 180 days

No open clarifications: all were resolved in [research.md](research.md).

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1.*

`.specify/memory/constitution.md` is an unfilled template and defines no principles. The binding rules are therefore `AGENTS.md` and `docs/`:

| Gate | Before | After design |
|---|---|---|
| Dependencies flow `cmd → routers → services → models → modules` | pass | pass: `services/ruleset` must not import `services/pull`, `release` or `repository`; those import it |
| Prior art in GitHub and GitLab checked | pass | pass: R10, R15 |
| Claims verified in code | pass | pass: ref-write inventory in R1 |
| Reuse over new code; no code for theoretical cases | pass | pass: egress, queue, signing, audit, notifications reused; each guard in R1/R5 has a reachable path |
| Migrations only where needed | pass | pass: one, additive |
| API modelled on GitHub, swagger, pagination | pass | pass |
| Fewest, fastest tests, unit where isolated | pass | pass: see Testing |
| Only `locale_en-US.json` edited; docs concise | pass | pass |

No violations.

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
│   ├── git-and-web.md
│   └── configuration.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/
├── secretscan/                      # NEW patterns, scanning, masking, fingerprint
├── setting/ruleset.go               # NEW [ruleset]
├── structs/ruleset.go               # NEW API types
├── metrics/ruleset.go               # NEW counters, histograms
├── commitstatus/                    # reserved prefix constant
├── private/hook.go, pushoptions.go  # PR head commit, bypass-reason option
└── repository/env.go                # GITEA_PR_HEAD_COMMIT_ID
models/
├── ruleset/                         # NEW ruleset, matching, evaluation, bypass_request, check, signed_commit
├── git/commit_status.go             # refuse reserved contexts
├── activities/notification.go       # new source and link
└── audit/action.go                  # new actions
modelmigration/v29/v370.go           # NEW, registered in migrations.go
services/
├── ruleset/                         # NEW
│   ├── ruleset.go                   # create/update/delete, validation, audit
│   ├── evaluate.go, commits.go      # evaluator, new-commit listing, recording
│   ├── rule_*.go                    # one file per rule group
│   ├── bypass_actor.go              # including the Actions workflow conditions
│   ├── bypass_request.go            # request, decide, reserve, use
│   ├── guard.go                     # GuardRefChange, CheckCoverageChange
│   ├── check.go, check_runner.go    # external checks
│   ├── view.go                      # the only place that applies visibility
│   └── notifier.go, cleanup.go      # PR triggers, cron work
├── asymkey/commit_signer.go         # NEW VerifyCommitSigner
├── pull/                            # check.go pre-check, merge*.go head commit and signer record
├── release/release.go               # doer in createTag; guards
├── repository/                      # branch.go, transfer.go, delete.go; files/temp_repo.go signer record
├── org/org.go                       # delete rulesets with the organization
├── notify/, uinotification/, mailer/  # bypass requested / decided
├── convert/, forms/, cron/
routers/
├── private/hook_pre_receive.go, hook_post_receive.go
├── api/v1/org/ruleset.go, api/v1/repo/ruleset*.go   # NEW; repo/repo.go default-branch path; swagger
└── web/shared/ruleset/, web/org/, web/repo/         # NEW pages; repo/pull.go, issue_view.go merge box
cmd/hook.go                          # pass the new variable
templates/
├── shared/ruleset/, repo/ruleset/, org/ruleset/     # NEW
├── mail/repo/ruleset_bypass.tmpl                    # NEW
└── org/settings/navbar.tmpl, repo/settings/navbar.tmpl, repo and org menus, merge box, notifications
web_src/js/features/ruleset.ts       # NEW editor rows
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/ruleset_test.go, api_ruleset_test.go, tests/e2e/ruleset.test.ts   # NEW
```

**Structure Decision**: Gitea's existing layers. The only new packages are `modules/secretscan`, `models/ruleset`, `services/ruleset` and the shared web handlers, following how webhooks serve both organizations and repositories.

## Design Outline

**Evaluation of a batch** (`services/ruleset`):

1. Load enabled rulesets of the repository and its organization. If none covers a ref, return at once; this is the only cost for unaffected repositories.
2. For each ref and covering ruleset, run every rule, Active ones first. New commits, blobs and signatures are computed once per batch and shared.
3. For each Active ruleset with violations: a matching bypass actor skips it; otherwise subtract violations covered by the actor's approved requests. Anything left blocks.
4. If nothing blocks, reserve the single-use approvals. If a reservation fails, that ruleset blocks.
5. Record all rows, then answer. If blocked, also create requests from the push option and start missing external checks.
6. Post-receive marks rows applied, uses up approvals and triggers external checks.

**Rules that must not be lost in implementation**:

- Rulesets are independent: no early return after one passes, is bypassed or fails.
- Branch protection's early returns in `preReceiveBranch` (no rule, or only unprotected files) must not skip rulesets. The call therefore sits in `HookPreReceive` after the loop.
- Unknown errors inside an Active rule block; inside an Evaluate rule they are logged.
- Raw matches never leave `modules/secretscan`: not in errors, logs or `details`.
- Every read of evaluations or findings goes through `view.go`.
- The PR merge exception applies only after validating PR, base repository, base branch and merged head commit.

## Delivery Order

Each phase is usable and testable by itself and suits a separate PR.

| Phase | Content | Stories |
|---|---|---|
| 1. Foundation | settings, models, migration, matching, evaluator, recording, hook, ref and coverage guards | all |
| 2. Policy | ref and pull request rules, user/team/admin/deploy key bypass, management UI and API, merge pre-check and merge box, audit | US1 |
| 3. Push protection | `secretscan`, rule, blocked page | US2 |
| 4. Insights | repository and organization views and API, visibility, retention, metrics | US4 |
| 5. Exceptions | requests, decisions, notifications, email, push option | US3 |
| 6. Signatures | signer verification, strict mode, signer record | US5 |
| 7. Checks | named statuses, reserved prefix, external checks and runner | US6 |
| 8. Automation | Actions workflow bypass | US7 |

`view.go` and its FR-021 rules ship with phase 3, before findings are visible anywhere. Phases 5 to 8 do not depend on each other. Rules appear in the editor only once their phase is complete.

## Testing

- **Unit**: patterns with one sample per built-in type, masking and fingerprint; target matching; validation; coverage changes; approval coverage and reservation; workflow bypass conditions; signer conditions; redirect handling; visibility per viewer.
- **Integration**: one table-driven test over every row of the R1 inventory, so a new ref path has an obvious place to be added; merge styles; concurrent decisions and pushes; the leak search of quickstart scenario 7; external checks against a local test server.
- **E2E**: create and activate a ruleset; request and approve a bypass.
- **Performance**: quickstart measurement before the feature is announced.

## Risks

| Risk | Handling |
|---|---|
| A ref path is missed, now or later | R1 inventory test; guards live in services, not routers |
| Slow evaluation of very large pushes | blobs scanned once, deadline, rejection message; owners can add a bypass actor for bulk imports |
| Insights growth | retention, indexes, rows only for covered refs |
| False positives in built-in patterns | context-bound patterns, Evaluate mode, bypass requests |
| `SECRET_KEY` changed | stored check secrets must be re-entered; open push protection approvals stop matching |

## Complexity Tracking

No violations to justify.
