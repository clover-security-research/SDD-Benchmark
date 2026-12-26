# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Organization and repository rulesets decide how branches and tags may change. One evaluation engine in `services/ruleset` checks every ref change, records the result for Rule Insights and rejects changes that break an Active ruleset. The pre-receive hook calls it for everything that pushes. Branch deletion, branch rename and release tag operations do not run the hook today, so they call it directly.

Built on top are secret scanning of new commits, signer verification by key, bypass requests with 24-hour approvals, and external checks sent through the existing outbound request policy. Existing branch and tag protection stays unchanged and still applies.

## Technical Context

**Language/Version**: Go 1.27, TypeScript, Go HTML templates

**Primary Dependencies**: chi, XORM, `modules/egress`, `modules/glob`, `modules/queue`, `42wim/sshsig`, ProtonMail `go-crypto`, Prometheus client. All are already used, no new ones are needed

**Storage**: SQLite, PostgreSQL, MySQL, MSSQL. Eight new tables and one new `notification` column

**Testing**: `go test`, integration tests in `tests/integration`, Playwright in `tests/e2e`, migration tests

**Target Platform**: Gitea server with git 2.34 or later

**Project Type**: Web application, server-rendered monolith

**Performance Goals**: At most 1 second extra for 95% of typical pushes with five rulesets (SC-007). One indexed query for uncovered refs

**Constraints**: No secret value outside process memory (FR-023). Active rulesets reject when they cannot be evaluated. Evaluation is limited to 60 seconds per operation

**Scale/Scope**: 340 or more repositories per organization, 75 rulesets per owner, about 35 API endpoints and 10 pages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` and `docs/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Check prior art in GitHub and GitLab | Pass | Pass, see [research](./research.md#prior-art) |
| Dependencies only go `routers → services → models → modules` | Pass | Pass. `services/ruleset` must not import `services/pull`, `services/repository` or `services/release`, which import it |
| Follow GitHub's API where possible, lists paginated | Pass | Pass. Differences are explained in the [contract](./contracts/rest-api.md) |
| Migrations only when needed | Pass | Pass, new data needs new tables |
| No code for theoretical edge cases | Pass | Pass, see Complexity Tracking |
| New config options in `app.example.ini` and the docs repository | Pass | Pass, companion change needed |
| Few and fast tests, unit tests preferred | Pass | Pass, see Test strategy |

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
│   ├── git-push.md
│   ├── external-check.md
│   ├── web-ui.md
│   └── configuration.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/
├── secretscan/                      # NEW patterns, diff parser, masking, identifiers
├── setting/ruleset.go               # NEW [ruleset]
├── metrics/ruleset.go               # NEW
├── structs/ruleset.go, external_check.go             # NEW API types
├── private/hook.go, pushoptions.go  # PR head commit, ruleset.bypass-reason
└── repository/env.go                # GITEA_PR_HEAD_SHA
models/
├── ruleset/                         # NEW ruleset, evaluation, bypass request
├── externalcheck/                   # NEW check, run
├── asymkey/instance_signed_commit.go                 # NEW
├── activities/notification.go       # New source
└── audit/action.go                  # New actions
modelmigration/v29/v370.go           # NEW
services/
├── ruleset/                         # NEW
│   ├── ruleset.go                   #   create, update, delete, validation, audit
│   ├── check.go                     #   CheckRefUpdates, outcome, recording
│   ├── rules.go, commits.go         #   rule evaluation, commit range
│   ├── bypass.go, request.go        #   actors, requests and approvals
│   ├── coverage.go                  #   FR-008
│   ├── message.go, insights.go      #   rejection text, queries and visibility
│   └── preview.go                   #   merge box and auto-merge
├── externalcheck/                   # NEW client, queue, notifier
├── asymkey/signer.go                # NEW VerifyCommitSigner
├── release/release.go               # Tag guards, explicit doer
├── repository/branch.go, transfer.go, delete.go
├── repository/files/temp_repo.go    # Record instance-signed commits
├── repository/commitstatus/commitstatus.go           # Reserved prefix
├── pull/merge.go                    # PR head env, instance-signed commits
├── automerge/automerge.go           # Preview before merging
├── mailer/, uinotification/, convert/, cron/
├── org/, user/                      # Clean up actors
└── forms/
routers/
├── private/hook_pre_receive.go      # Calls the engine after the ref loop
├── api/v1/{org,repo}/ruleset*.go, external_check.go  # NEW
├── api/v1/repo/repo.go              # Coverage check for name and default branch
├── web/{org,repo}/                  # NEW settings, insights, requests, blocked push
└── web/web.go, api/v1/api.go
cmd/hook.go                          # Passes GITEA_PR_HEAD_SHA
templates/{org,repo}/…, templates/mail/repo/ruleset_*.tmpl
web_src/js/features/ruleset.ts       # NEW editor behavior
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/ruleset_*_test.go, tests/e2e/ruleset.test.ts
```

**Structure Decision**: Follow the existing layers. Pure logic is in `modules/secretscan`, data in `models/ruleset` and `models/externalcheck`, and decisions in `services/ruleset`, which handlers and other services call.

## Design

### Evaluation flow

1. Load the enabled rulesets of the repository and its organization, apply per-repository Evaluate, and keep those covering an updated ref. If none remain, stop.
2. For each ruleset, find the new commits ([R4](./research.md#r4-which-commits-are-evaluated)). Scan and verify each commit once and share the result.
3. Evaluate **all** rules, also for bypass actors, since Insights must show what would have failed.
4. Decide per ruleset: pass, bypass actor, approved requests, or fail ([outcomes](./data-model.md#evaluation-ruleset_evaluation)).
5. Record all rows in one transaction and update metrics. If recording fails, treat Active rulesets as not evaluated.
6. If any row is blocked, create requests from the push option if given, and return one message for all failures.

`git push` sends refs in batches of 500, and each batch is one operation with its own blocked push link.

### Security points

These are easy to miss, and each needs a test:

| Risk | Handling |
|---|---|
| "Update branch" carries a PR ID and looks like a merge | [R2](./research.md#r2-recognizing-a-real-pull-request-merge) |
| Squash merge checks an outdated PR head | [R2](./research.md#r2-recognizing-a-real-pull-request-merge) |
| `.gitattributes` hides a file from the scan | [R5](./research.md#r5-secret-scanning) |
| Approving one private key approves all | [R6](./research.md#r6-masking-and-recognizing-the-same-secret) |
| The bypass reason contains the secret | [R6](./research.md#r6-masking-and-recognizing-the-same-secret) |
| API changes the default branch without the shared function | [R14](./research.md#r14-preventing-loss-of-coverage) |
| Old or forged `ruleset/…` statuses satisfy a check | [R8](./research.md#r8-approvals-and-required-checks), [R12](./research.md#r12-reserved-status-names) |
| Signature headers follow a redirect to another host | [R11](./research.md#r11-outbound-requests-for-external-checks) |
| The author of an instance-signed commit is chosen by the caller | [R7](./research.md#r7-signature-rule) |
| Organization Insights leaks private repositories in counts or filters | [R13](./research.md#r13-storage-and-visibility) |

### Delivery order

Each step can be reviewed and tested alone.

1. **Foundation**: settings, tables, ruleset management, matching, engine and recording, hook call. Rules: `creation`, `deletion`, `non_fast_forward`.
2. **Story 1**: direct ref operations, `pull_request`, `required_status_checks` for commit statuses, coverage checks, per-repository Evaluate, settings pages, API, audit, bypass list without Actions.
3. **Story 2**: `modules/secretscan`, `push_protection`, blocked push page.
4. **Story 6**: Insights pages and API, retention, metrics. Moved before the other P2 stories because they are verified through it.
5. **Story 3**: bypass requests, notifications, email, push option.
6. **Story 4**: signer verification and instance-signed commits.
7. **Story 5**: Gitea Actions bypass.
8. **Story 7**: external checks, reserved status names, merge box details.

### Test strategy

- **Unit**: patterns and masking with one positive and one near-miss sample per type, diff parsing including merges and attributes, matching, outcome table, approval coverage, signer cases, message text, redirects and response parsing.
- **Integration**: one table-driven test per story over the acceptance scenarios, plus every way to change a ref (FR-006), attempts by a repository admin to weaken a ruleset (SC-002), and a search of all new tables, mails and logs for the test secret (SC-003).
- **E2E**: create a ruleset in the editor, and request and approve a bypass.
- Sample secrets are assembled at runtime, so that other scanners do not flag the repository.

## Complexity Tracking

| Choice | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `instance_signed_commit` table | FR-017 needs the user on whose behalf the instance signed | The commit's author can be chosen freely through the file API |
| Separate signer verification next to `ParseCommitWithSignature` | FR-015 and FR-016 differ in key lookup, proof and expiry | Changing the shared function would change commit badges and branch protection |
| `external_check_run` in addition to commit statuses | Retries, polling and trustworthy results | A status has no check identity, retry state or restricted excerpt |

## Decisions for Product Review

1. Site administrators can manage organization rulesets like owners, but do not bypass them ([R15](./research.md#r15-site-administrators)).
2. A `skipped` status does not satisfy a required check, unlike in branch protection ([R8](./research.md#r8-approvals-and-required-checks)).
3. Creating, forking or importing a repository is not checked ([R1](./research.md#r1-one-evaluation-engine-two-entry-points)).
4. With *Signer must be the named author*, rebase merges containing other people's commits are rejected ([R7](./research.md#r7-signature-rule)).
5. The PRD targets 1.27, but this code base is already at v29 ([R17](./research.md#r17-target-release)).
