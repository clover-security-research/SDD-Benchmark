---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R17), [data-model.md](./data-model.md), [contracts/](./contracts), [quickstart.md](./quickstart.md)

**Tests**: Included, because the plan's test strategy asks for them and `AGENTS.md` requires few and fast tests. Unit tests belong to the task that adds the code. Integration and e2e tests are separate tasks.

**Organization**: Tasks are grouped by user story. Stories follow the priorities in spec.md. Among the P2 stories, Story 6 comes first, because the others are verified through Insights (plan.md, Delivery order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root

## Rules for every task

- `services/ruleset` must not import `services/pull`, `services/repository` or `services/release`. These import it. `services/ruleset` itself imports `services/asymkey`, so cleanup code that `services/asymkey` and other services call lives in `models/ruleset` and `models/externalcheck`.
- Validation accepts only rule types, parameters and actor types that are already implemented. A type is enabled by the task that adds its evaluation, so no ruleset can contain a rule that is silently ignored.
- `data-model.md` is the source for field constraints. Tasks cite the fields and do not repeat the constraints.
- New texts go only into `options/locale/locale_en-US.json`. Two UI tasks both edit this file, so they are not marked [P] against each other.
- After changes run `make fmt` and the matching linter, and after API changes `make generate-swagger`.

---

## Phase 1: Setup

**Purpose**: Working baseline and configuration

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`, then confirm that `make build` passes before any change
- [X] T002 [P] Add the `[ruleset]` settings with defaults in `modules/setting/ruleset.go`, load them in `modules/setting/setting.go`, and document them in `custom/conf/app.example.ini` as given in `contracts/configuration.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, matching, the evaluation engine and the hook call, with the rules `creation`, `deletion` and `non_fast_forward`

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add migration 370 in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`. It creates all eight tables of `data-model.md` and adds the column `notification.ruleset_bypass_request_id` (see "Changes to existing tables" there). Check with `make test-migration`
- [X] T004 [P] Create the ruleset model and queries in `models/ruleset/ruleset.go`, with `models/ruleset/main_test.go`. Fields and constraints per `data-model.md`: `Ruleset.owner_id`, `Ruleset.repo_id`, `Ruleset.name`, `Ruleset.target`, `Ruleset.enforcement`, `Ruleset.config`, `RulesetConfig.repository_name`, `RulesetConfig.ref_name`, `RulesetConfig.rules`, `RulesetConfig.bypass_actors`, `RulesetConfig.bypass_reviewer_team_ids`. Loading the enabled rulesets of a repository and its organization must take one indexed query
- [X] T005 [P] Create the per-repository Evaluate model in `models/ruleset/repo_evaluate.go`, per `data-model.md`: `RulesetRepoEvaluate.ruleset_id`, `RulesetRepoEvaluate.repo_id`
- [X] T006 [P] Create the evaluation model in `models/ruleset/evaluation.go`, inserting all rows of one operation in one transaction. Fields per `data-model.md`: `Evaluation.push_id`, `Evaluation.repo_id`, `Evaluation.ruleset_id`, `Evaluation.ruleset_name`, `Evaluation.ruleset_owner_id`, `Evaluation.actor_id`, `Evaluation.actor_detail`, `Evaluation.operation`, `Evaluation.pull_id`, `Evaluation.ref_name`, `Evaluation.old_commit_id`, `Evaluation.new_commit_id`, `Evaluation.enforcement`, `Evaluation.outcome`, `Evaluation.blocked`, `Evaluation.bypass_basis`, `Evaluation.results`, `Evaluation.error`, `Evaluation.created_unix`
- [X] T007 Implement target matching and effective enforcement in `models/ruleset/match.go`, with a table test in `models/ruleset/match_test.go`: `~ALL`, `~DEFAULT_BRANCH`, globs, exclusion wins, case rules, and the per-repository Evaluate setting lowering only `active` (depends on T004, T005)
- [X] T008 Implement create, update, delete and validation in `services/ruleset/ruleset.go`, with tests in `services/ruleset/ruleset_test.go` (and `main_test.go`). Apply the "Validation" list of `data-model.md`, the default enforcement per owner type, and `MAX_PER_OWNER` and name uniqueness under `globallock`. Deleting a ruleset removes its Evaluate rows and keeps its evaluations (depends on T002, T007)
- [X] T009 [P] Implement the new-commit range of R4 in `services/ruleset/commits.go`: `git rev-list` with exclusions from other refs covered by the same ruleset, refs on stdin, quarantine environment, and `refs/pull/N/head` as extra positive revision for merges. Test in `services/ruleset/commits_test.go` that commits staged on an uncovered ref are still returned
- [X] T010 Implement the rule interface and the rules `creation`, `deletion` and `non_fast_forward` in `services/ruleset/rules.go`. Moving a tag to a commit that does not descend from the old one is a force push (depends on T009)
- [X] T011 [P] Implement the rejection text of `contracts/git-push.md` in `services/ruleset/message.go`, with a test in `services/ruleset/message_test.go`: several rulesets and refs, finding limit, control characters removed, and the generic text for a ruleset that could not be evaluated. Leave out the link and bypass sentence until T042 and T056. The text must stay readable without indentation, since `ErrPushRejected.GenerateMessage` in `modules/git/error.go` trims lines
- [X] T012 Implement `CheckRefUpdates` and `ErrRejected` (unwraps to `util.ErrPermissionDenied`) in `services/ruleset/check.go`, following "Evaluation flow" in plan.md: feature switch, 60 second limit, all rules evaluated, outcome table of `data-model.md`, and recording. An evaluation or recording error rejects for Active and is only recorded for Evaluate; its cause goes only to the server log. Test the outcome table and both error cases in `services/ruleset/check_test.go` (depends on T006, T008, T010, T011)
- [X] T013 Call `CheckRefUpdates` once after the per-ref loop of `HookPreReceive` in `routers/private/hook_pre_receive.go`, with the quarantine environment and all branch and tag updates. Skip wikis and `refs/for/`. Existing branch and tag protection still runs first (depends on T012)

**Checkpoint**: A ruleset created through the service blocks a `git push`, and an evaluation row is stored

---

## Phase 3: User Story 1 - One organization policy for every repository (Priority: P1) 🎯 MVP

**Goal**: Owners manage organization rulesets that apply to many repositories and that repository admins see but cannot weaken

**Independent Test**: Create an organization ruleset with *Block force pushes* and *Require a pull request* over several repositories, then attempt compliant and non-compliant changes as contributor and repository admin

### Tests for User Story 1

- [X] T014 [P] [US1] Write the table-driven test over acceptance scenarios 1 to 6 in `tests/integration/ruleset_org_test.go`. Include every attempt of a repository admin to weaken the ruleset in the web UI and API (SC-002): edit, delete, switch to Evaluate, rename the repository, and change or rename the default branch, also with `PATCH /repos/{owner}/{repo}`
- [X] T015 [P] [US1] Write the test for every way to change a ref (FR-006, scenario 7) in `tests/integration/ruleset_ref_updates_test.go`: git over HTTP and SSH, web editor, file API, branch API, merge and auto-merge, "Update branch", merge-upstream, branch deletion and rename, tag creation and deletion, publishing a draft release. Assert that the ref did not move and that an evaluation was recorded

### Implementation for User Story 1

- [X] T016 [US1] Pass the merged pull request head to the hook (R2): add `GITEA_PR_HEAD_SHA` in `modules/repository/env.go`, set it in `doMergeAndPush` in `services/pull/merge.go`, read it in `cmd/hook.go` into a new field of `HookOptions` in `modules/private/hook.go`, and set it empty in `cmd/serv.go` as is done for the PR ID. In `routers/private/hook_pre_receive.go`, treat a push as a merge only if the PR's base repository and branch equal the pushed ones, and reject if the head differs from `refs/pull/N/head`
- [X] T017 [US1] Add the `pull_request` rule in `services/ruleset/rules.go` using `issues_model.HasEnoughApprovals` as described in R8, including the empty repository and no-new-commits cases. Constraints: "Rule types" and "Validation" for `RulesetConfig.rules` in `data-model.md` (depends on T016)
- [X] T018 [US1] Add the `required_status_checks` rule for commit statuses in `services/ruleset/rules.go`: exact context, `success` only, on the PR head or the pushed head commit (R8). `external_check_ids` stays refused until T082 (depends on T017)
- [X] T019 [P] [US1] Implement bypass actors except Gitea Actions in `services/ruleset/bypass.go`, called from `services/ruleset/check.go`, with tests in `services/ruleset/bypass_test.go`: `user`, `team`, `repository_admin` and `deploy_key` per "Bypass actor types" in `data-model.md`. Being admin, owner or site administrator grants nothing unless listed. All rules are still evaluated and the basis is recorded
- [X] T020 [US1] Call `CheckRefUpdates` in `DeleteBranch` and `RenameBranch` in `services/repository/branch.go`, before the transaction and as delete plus create for a rename (R1). Show the rejection text in `routers/web/repo/branch.go`, `routers/web/repo/setting/protected_branch.go` and `routers/api/v1/repo/branch.go` (403), and handle a rejected `DeleteBranchAfterMerge` in its callers without failing the finished merge
- [X] T021 [US1] Guard tag creation and deletion in `services/release/release.go`: give `CreateRelease` and `createTag` an explicit doer, so that an Actions or deploy key identity is kept, and check before `CreateTag`/`CreateAnnotatedTag` and before `git tag -d`. `CreateNewTag` and `UpdateRelease` also reach `createTag`. Update all callers and show the rejection in `routers/web/repo/release.go`, `routers/web/repo/branch.go`, `routers/api/v1/repo/release.go` and `routers/api/v1/repo/tag.go` (403)
- [X] T022 [US1] Implement `CheckCoverageChange` in `services/ruleset/coverage.go` with a test in `services/ruleset/coverage_test.go` (FR-008, R14). Call it before any change in `ChangeRepositoryName` (`services/repository/transfer.go`), in `SetRepoDefaultBranch` with a new doer argument and in `RenameBranch` for the default branch (`services/repository/branch.go`), and once for name and default branch together in `updateBasicProperties` in `routers/api/v1/repo/repo.go`. Return 403 in the API and an explanation in `routers/web/repo/setting/setting.go` and `default_branch.go` (depends on T020)
- [X] T023 [US1] Implement the read-only `PreviewMerge` in `services/ruleset/preview.go` (R3). Use it without bypasses in `services/automerge/automerge.go` to keep waiting, and list unmet approvals and checks with the ruleset name in `routers/web/repo/pull_merge_box.go` and `templates/repo/issue/view_content/pull_merge_box.tmpl`. Do not disable the merge button and do not change `CheckPullMergeable` (depends on T018)
- [X] T024 [US1] Add the per-repository Evaluate setting for owners in `services/ruleset/ruleset.go` (FR-009): set, remove and list, only for repositories of the organization
- [X] T025 [US1] Add cleanup functions in `models/ruleset/cleanup.go` for the "Lifecycle hooks" of `data-model.md` and call them in `services/repository/delete.go`, `services/repository/transfer.go`, `services/org/org.go`, `services/org/team.go`, `services/user/delete.go` and `services/asymkey/deploy_key.go`. Test transfer and team deletion in `models/ruleset/cleanup_test.go`
- [X] T026 [US1] Add the ruleset audit events of `contracts/configuration.md` in `models/audit/action.go` and `services/audit/scoped.go`, and record them in `services/ruleset/ruleset.go`, naming the changed parts and never the patterns (depends on T024)
- [X] T027 [P] [US1] Add the ruleset API types in `modules/structs/ruleset.go` and the conversion in `services/convert/ruleset.go`, omitting the restricted fields for viewers who are neither repository admin nor owner (FR-052). Test the omission in `services/convert/ruleset_test.go`
- [X] T028 [US1] Implement the "Rulesets" endpoints of `contracts/rest-api.md` in `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go`. Register routes, scopes and the 404 while the feature is off in `routers/api/v1/api.go`, and the types in `routers/api/v1/swagger/repo.go` and `options.go`. Run `make generate-swagger` (depends on T024, T027)
- [X] T029 [US1] Build the shared ruleset list and editor in `templates/shared/ruleset/list.tmpl` and `templates/shared/ruleset/edit.tmpl`, the form in `services/forms/ruleset.go`, and showing rule options in `web_src/js/features/ruleset.ts`, loaded from `web_src/js/index.ts`. Include the note for the Admin role in organization rulesets (FR-029), the warning when no reviewer team remains, and the help text that `skipped` does not count as success
- [X] T030 [US1] Add the organization pages in `routers/web/org/setting/ruleset.go` and `templates/org/settings/rulesets.tmpl`, with per-repository Evaluate, routes in `routers/web/web.go`, and the entry in `templates/org/settings/navbar.tmpl`. Hide them while the feature is off (depends on T024, T029)
- [X] T031 [US1] Add the repository pages in `routers/web/repo/setting/ruleset.go` and `templates/repo/settings/rulesets.tmpl`, with inherited rulesets read-only and *Evaluate (set by organization owner)*, routes in `routers/web/web.go`, and the entry in `templates/repo/settings/navbar.tmpl` (depends on T030)
- [X] T032 [US1] Add the "Applicable rules" page for readers in `routers/web/repo/ruleset.go` and `templates/repo/ruleset/list.tmpl`, linked from `templates/repo/branch/list.tmpl`, without the restricted fields (depends on T031)
- [X] T033 [US1] Add the e2e test for creating an organization ruleset in the editor in `tests/e2e/ruleset.test.ts` (depends on T030)

**Checkpoint**: T014, T015 and T033 pass. Quickstart scenarios 3, 12, 13 and 14 work with the rules available so far

---

## Phase 4: User Story 2 - Credentials are blocked at push time (Priority: P1)

**Goal**: Pushes that add a recognized secret are rejected, and the contributor sees what to remove without the value being copied anywhere

**Independent Test**: Enable *Push protection*, push commits with and without secrets, and inspect git output, the blocked push page and stored data

### Tests for User Story 2

- [X] T034 [P] [US2] Write the table-driven test over all acceptance scenarios in `tests/integration/ruleset_push_protection_test.go`, plus `.gitattributes` with `-diff`, a squash merge, a secret added while resolving a conflict, and files over 1 MB listed as not scanned. Assemble sample secrets at runtime. At the end, search the ruleset tables and captured logs for the full values (SC-003)

### Implementation for User Story 2

- [X] T035 [P] [US2] Add the 40 built-in patterns with keyword pre-filter, context word and entropy check in `modules/secretscan/patterns.go`, covering every type of FR-020, with one positive and one near-miss sample per type in `modules/secretscan/patterns_test.go` (R5)
- [X] T036 [P] [US2] Implement masking and the keyed identifier in `modules/secretscan/finding.go` with tests in `modules/secretscan/finding_test.go` (R6). The exported finding type has no field for the value. Fields per "Finding" in `data-model.md`: `Finding.secret_type`, `Finding.pattern_name`, `Finding.file`, `Finding.line`, `Finding.commit`, `Finding.preview`, `Finding.identifier`. Two different private keys must get different identifiers
- [X] T037 [P] [US2] Implement the streaming parser for combined diffs in `modules/secretscan/diff.go` with tests in `modules/secretscan/diff_test.go`: root and merge commits, quoted and unusual file names, binary and oversized files
- [X] T038 [US2] Implement the scanner around the `git diff-tree` command of R5 in `modules/secretscan/scan.go` with tests in `modules/secretscan/scan_test.go`. It takes a context, stops after 1,000 findings, and masks matches in file paths. Verify with git 2.34 that a bare repository does not read attributes from its tree. If it does, find a way that works there before continuing, and record the result in R5 of `specs/001-rulesets-push-protection/research.md` (depends on T035, T036, T037)
- [X] T039 [US2] Add the `push_protection` rule in `services/ruleset/rules.go`, scanning each commit once per operation for all rulesets, and respecting `BUILTIN_SECRET_PATTERNS`. Validate `custom_patterns` in `services/ruleset/ruleset.go` per "Validation" in `data-model.md` for `RulesetConfig.rules` (depends on T038)
- [X] T040 [US2] Implement the visibility of a blocked push (FR-025) in `services/ruleset/insights.go` with a test in `services/ruleset/insights_test.go`. Reviewers who can read the repository see only their rulesets
- [X] T041 [US2] Add the blocked push page in `routers/web/repo/ruleset.go` and `templates/repo/ruleset/blocked.tmpl` at the path in `contracts/web-ui.md`. Everyone else, also signed out, gets 404 without a login redirect. Do not link to commits that are not in the repository (depends on T040)
- [X] T042 [US2] Add the link to the blocked push page and the advice to remove and rotate the secret in `services/ruleset/message.go`. The link must appear in git output, merge errors, the web editor and API errors (depends on T041)
- [X] T043 [US2] Add `GET /repos/{owner}/{repo}/rulesets/blocked-pushes/{push_id}` in `routers/api/v1/repo/ruleset.go`, with the evaluation and finding types in `modules/structs/ruleset.go` and `services/convert/ruleset.go`, without the identifier. Run `make generate-swagger` (depends on T040)
- [X] T044 [US2] Add the push protection options and custom pattern rows to `templates/shared/ruleset/edit.tmpl` and `web_src/js/features/ruleset.ts` (depends on T039)

**Checkpoint**: T034 passes. Quickstart scenarios 1, 2 and 4 to 7 work

---

## Phase 5: User Story 6 - Everyone can see why a change was blocked (Priority: P2)

**Goal**: Contributors, reviewers and auditors see every evaluation and bypass, without credentials or repositories they cannot read

**Independent Test**: Generate evaluations with every outcome in public and private repositories, then compare the views of an anonymous visitor, a member, a repository admin and an owner

### Tests for User Story 6

- [X] T045 [P] [US6] Write the test over all acceptance scenarios in `tests/integration/ruleset_insights_test.go`, for web and API. Check that a private repository does not appear in lists, totals or filter values, that a team the viewer may not see has no name, and that entries survive deletion of the ruleset. Scenario 4 covers bypass list entries here, and requests in T053

### Implementation for User Story 6

- [X] T046 [US6] Add the filtered evaluation queries, counts and filter values in `models/ruleset/evaluation_list.go`. The organization variants join `repository` and apply `AccessibleRepositoryCondition` to all three (R13)
- [X] T047 [US6] Add the view rules for Insights entries, including hidden team names, in `services/ruleset/insights.go` (depends on T046)
- [X] T048 [US6] Add the repository Insights list and entry pages in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/insights.tmpl` and `templates/repo/ruleset/evaluation.tmpl`, with the shared list in `templates/shared/ruleset/evaluation_list.tmpl` and a link from `templates/repo/ruleset/list.tmpl` (depends on T047)
- [X] T049 [US6] Add the organization Insights page in `routers/web/org/ruleset.go` and `templates/org/ruleset/insights.tmpl`, for members, linked from `templates/org/menu.tmpl` (depends on T048)
- [X] T050 [P] [US6] Add the "Insights" list and single entry endpoints of `contracts/rest-api.md` in `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go`. Run `make generate-swagger` (depends on T047)
- [X] T051 [US6] Add retention in `models/ruleset/evaluation_cleanup.go`, with a test in `models/ruleset/evaluation_cleanup_test.go`, and the cron task `cleanup_ruleset_evaluations` in `services/cron/tasks_basic.go`, `options/locale/locale_en-US.json` (`admin.dashboard.*`) and `custom/conf/app.example.ini`. Keep entries that are bypassed or belong to a request, delete `EvaluationCommit` rows with their evaluation, and treat 0 as forever ("Retention" in `data-model.md`)
- [X] T052 [US6] Add the evaluation and block counters in `modules/metrics/ruleset.go`, register them in `routers/web/web.go`, and update them in `services/ruleset/check.go`. Custom patterns use the label `custom` (R16)

**Checkpoint**: T045 passes, and every outcome can be found in Insights

---

## Phase 6: User Story 3 - A blocked contributor gets a one-off exception (Priority: P2)

**Goal**: A blocked contributor requests a bypass, a reviewer decides, and an approval covers only the listed rules and secrets for 24 hours

**Independent Test**: Trigger a block, submit a request through each channel, decide it as reviewer, then push rebased content and a different secret

### Tests for User Story 3

- [X] T053 [P] [US3] Write the test over all acceptance scenarios in `tests/integration/ruleset_bypass_request_test.go`, plus duplicate submission, a reason containing a secret (refused and not stored), a second decision (409), a non-reviewer (403), and a reviewer without read access (404, not notified). Search tables, mails and logs for the full secret

### Implementation for User Story 3

- [X] T054 [US3] Create the request model in `models/ruleset/bypass_request.go` with tests in `models/ruleset/bypass_request_test.go`: conditional decision update and expiry computed when read (R10). Fields per `data-model.md`: `BypassRequest.evaluation_id`, `BypassRequest.ruleset_id`, `BypassRequest.ruleset_name`, `BypassRequest.repo_id`, `BypassRequest.requester_id`, `BypassRequest.ref_name`, `BypassRequest.reason`, `BypassRequest.rules`, `BypassRequest.findings`, `BypassRequest.status`, `BypassRequest.reviewer_id`, `BypassRequest.review_comment`, `BypassRequest.decided_unix`. Extend `models/ruleset/cleanup.go` for repository deletion and transfer
- [X] T055 [US3] Implement submit, approve, deny and approval coverage in `services/ruleset/request.go` and use the coverage in `services/ruleset/check.go`, with tests in `services/ruleset/request_test.go`: own request, lost membership, expired approval, another secret or rule, several approvals together covering a push, and a repository that left the organization. Submitting uses `globallock` and returns an existing pending request (depends on T054)
- [X] T056 [US3] Add `ruleset.bypass-reason` in `modules/private/pushoptions.go`, create requests from it in `services/ruleset/check.go`, and add the bypass sentence and all outputs of "Push option" in `contracts/git-push.md` to `services/ruleset/message.go` (depends on T055)
- [X] T057 [US3] Add notifier methods for new and decided requests in `services/notify/notifier.go`, `notify.go` and `null.go`, and call them from `services/ruleset/request.go`. Recipients are current reviewers who can read the repository, except the requester, and the requester for decisions (depends on T055)
- [X] T058 [US3] Add `NotificationSourceBypassRequest` with its request ID to `models/activities/notification.go`, create notifications in `services/uinotification/notify.go`, and handle the source in `services/convert/notification.go`, `routers/api/v1/notify/notifications.go` and `templates/user/notification/notification_div.tmpl` (depends on T057)
- [X] T059 [US3] Send the emails in `services/mailer/mail_ruleset.go` and `services/mailer/notify.go`, with `templates/mail/repo/ruleset_bypass_request.tmpl` and `ruleset_bypass_decision.tmpl`. Use masked previews only. An approval states the 24 hours and what it covers (FR-036) (depends on T057)
- [X] T060 [US3] Add the request list, request page with decision form, and submit form in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/bypass_requests.tmpl`, `bypass_request.tmpl` and `blocked.tmpl`, with links from Insights and the texts of `contracts/web-ui.md` (depends on T055)
- [X] T061 [P] [US3] Add the bypass request endpoints of `contracts/rest-api.md` in `routers/api/v1/repo/ruleset_bypass.go` and `routers/api/v1/org/ruleset.go`, with types in `modules/structs/ruleset.go`. Organization lists apply the repository access condition. Run `make generate-swagger` (depends on T055)
- [X] T062 [US3] Record the approve and deny audit events in `models/audit/action.go` and `services/ruleset/request.go`, and add the request counter and decision time histogram in `modules/metrics/ruleset.go` (depends on T055)
- [X] T063 [US3] Mark undecided requests expired after 7 days in the task `cleanup_ruleset_evaluations` in `services/cron/tasks_basic.go`. Correctness must not depend on this task (depends on T054)
- [X] T064 [US3] Add the e2e test for requesting and approving a bypass in `tests/e2e/ruleset.test.ts` (depends on T060)

**Checkpoint**: T053 and T064 pass. Quickstart scenarios 8 to 11 work

---

## Phase 7: User Story 4 - Signed commits are recognized and attributable (Priority: P2)

**Goal**: Signed commits are accepted by key, impersonation is rejected, and signers are recorded

**Independent Test**: Push commits signed with registered, unregistered, unproven and other users' keys using various committer emails, and compare outcome and recorded signer

### Tests for User Story 4

- [X] T065 [P] [US4] Write the test over all acceptance scenarios in `tests/integration/ruleset_signature_test.go`, plus a web editor commit whose author was chosen by the caller while *Signer must be the named author* is on

### Implementation for User Story 4

- [X] T066 [P] [US4] Create the model in `models/asymkey/instance_signed_commit.go`, per `data-model.md`: `InstanceSignedCommit.commit_id`, `InstanceSignedCommit.doer_id`, `InstanceSignedCommit.poster_id`
- [X] T067 [P] [US4] Create the signer model in `models/ruleset/evaluation_commit.go`, per `data-model.md`: `EvaluationCommit.evaluation_id`, `EvaluationCommit.commit_id`, `EvaluationCommit.signer_id`, `EvaluationCommit.key_fingerprint`, `EvaluationCommit.author_name`, `EvaluationCommit.author_email`, `EvaluationCommit.committer_name`, `EvaluationCommit.committer_email`, `EvaluationCommit.signer_is_author`, `EvaluationCommit.reason`. Extend `models/ruleset/cleanup.go` and `evaluation_cleanup.go`
- [X] T068 [US4] Implement `VerifyCommitSigner` in `services/asymkey/signer.go` as in R7, without changing `ParseCommitWithSignature`. Test every reason listed under `EvaluationCommit.reason` in `data-model.md` for GPG and SSH in `services/asymkey/signer_test.go`, including deploy keys never matching and an unknown committer email being accepted (depends on T066)
- [X] T069 [US4] Record instance-signed commits in `CommitTree` in `services/repository/files/temp_repo.go`, and in `doMergeAndPush` in `services/pull/merge.go` for every commit the merge creates. The rows must be visible to the hook, so they are committed before the push (depends on T066)
- [X] T070 [US4] Add the `required_signatures` rule in `services/ruleset/rules.go`, with `require_signer_is_author`, checking the pull request's own commits for every merge method and saving the signers with the evaluation. The failure names the first failing commit and the reason, or that instance signing must be configured for merges (depends on T067, T068, T069)
- [X] T071 [US4] Show signers in `templates/repo/ruleset/evaluation.tmpl`, flagging those who are not the author, and add the `commits` endpoint in `routers/api/v1/repo/ruleset.go`. Run `make generate-swagger` (depends on T070)
- [X] T072 [US4] Add the rule, its option and the note about missing instance signing to `templates/shared/ruleset/edit.tmpl` (depends on T070)

**Checkpoint**: T065 passes, and the "Signatures" part of the quickstart works

---

## Phase 8: User Story 5 - Release automation keeps working (Priority: P2)

**Goal**: Merged workflows can bypass with the automatic token, and unmerged or fork workflows cannot

**Independent Test**: Push to a covered branch from a merged workflow and from one changed on an unmerged branch

### Tests for User Story 5

- [X] T073 [P] [US5] Write the test over all acceptance scenarios in `tests/integration/ruleset_actions_bypass_test.go`, using the mock runner of the existing Actions tests

### Implementation for User Story 5

- [X] T074 [US5] Add the `gitea_actions` actor in `services/ruleset/bypass.go` as in R9, with a table test in `services/ruleset/bypass_test.go`: tag on `main`, unmerged branch, fork, empty workflow commit, scoped workflow of another repository, tag ruleset, and a push that would qualify itself. Save task, run and workflow in the actor detail
- [X] T075 [US5] Show *bypassed by Gitea Actions* with workflow and run in `templates/repo/ruleset/evaluation.tmpl` and `templates/shared/ruleset/evaluation_list.tmpl`, and add the actor with its note (FR-029) to `templates/shared/ruleset/edit.tmpl` (depends on T074)

**Checkpoint**: T073 passes, and the "Actions" part of the quickstart works

---

## Phase 9: User Story 7 - An external system is a required check (Priority: P3)

**Goal**: An admin registers, tests and requires an external check, and Gitea uses its answer as a check result

**Independent Test**: Register a check that points to a test service returning each kind of response, and observe merges, statuses and error details for different viewers

### Tests for User Story 7

- [X] T076 [P] [US7] Write the test over all acceptance scenarios in `tests/integration/ruleset_external_check_test.go`, plus the check URL, secret and excerpt being hidden from readers, the rate limit of the test, a re-run, and deletion of a required check (409)

### Implementation for User Story 7

- [X] T077 [P] [US7] Create the check model in `models/externalcheck/check.go` with `main_test.go`, per `data-model.md`: `ExternalCheck.owner_id`, `ExternalCheck.repo_id`, `ExternalCheck.name`, `ExternalCheck.url`, `ExternalCheck.secret_encrypted`
- [X] T078 [P] [US7] Create the run model in `models/externalcheck/run.go`, per `data-model.md`: `ExternalCheckRun.check_id`, `ExternalCheckRun.repo_id`, `ExternalCheckRun.commit_id`, `ExternalCheckRun.ref_name`, `ExternalCheckRun.before_commit_id`, `ExternalCheckRun.pull_id`, `ExternalCheckRun.pusher_id`, `ExternalCheckRun.state`, `ExternalCheckRun.description`, `ExternalCheckRun.target_url`, `ExternalCheckRun.failure_reason`, `ExternalCheckRun.response_status`, `ExternalCheckRun.response_excerpt`, `ExternalCheckRun.attempts`, `ExternalCheckRun.started_unix`, `ExternalCheckRun.next_unix`. Add cleanup for deleted checks, repositories and organizations, called in `services/repository/delete.go` and `services/org/org.go`
- [X] T079 [P] [US7] Implement the client of `contracts/external-check.md` in `services/externalcheck/client.go` on `egress.NewWebhookPolicy()` (R11), with tests in `services/externalcheck/client_test.go`: signature, redirect to another host without signature headers, more than 5 redirects, denied first address and denied hop, response parsing, limits, and one text for denied and unresolvable addresses
- [X] T080 [P] [US7] Reject contexts starting with `ruleset/` in `CreateCommitStatus` in `services/repository/commitstatus/commitstatus.go`, and add a separate function for external checks that still sends the status notification, so auto-merge reacts. Return 422 in `routers/api/v1/repo/status.go`, and log and skip in `services/actions/commit_status.go` (R12)
- [X] T081 [US7] Implement create, update, delete and test of checks in `services/externalcheck/check.go`, with audit events in `models/audit/action.go` and `services/audit/scoped.go`. Changes to a URL or name must pass the same validation. Refuse deletion while a ruleset requires the check (depends on T077, T079)
- [X] T082 [US7] Implement the run state machine of `data-model.md` in `services/externalcheck/run.go` with a unique queue, started from `routers/init.go`, tests in `services/externalcheck/run_test.go` for each transition, and the cron task `update_external_checks` in `services/cron/tasks_basic.go`, `options/locale/locale_en-US.json` and `custom/conf/app.example.ini`. Then evaluate `external_check_ids` from the run by check ID, commit and target ref in `services/ruleset/rules.go`, and validate their owner in `services/ruleset/ruleset.go` (depends on T078, T080, T081)
- [X] T083 [US7] Queue runs from the events in "When it is sent" of `contracts/external-check.md` in `services/externalcheck/notifier.go`: `PushCommits`, `CreateRef`, `NewPullRequest`, `IssueChangeStatus`, `PullRequestSynchronized` and `PullRequestChangeTargetBranch` (depends on T082)
- [X] T084 [US7] Add the "External checks" endpoints of `contracts/rest-api.md` in `routers/api/v1/repo/external_check.go` and `routers/api/v1/org/external_check.go`, with types in `modules/structs/external_check.go`, conversion in `services/convert/external_check.go`, routes and rate limit. Run `make generate-swagger` (depends on T082)
- [X] T085 [US7] Add the check pages in `routers/web/repo/setting/external_check.go`, `routers/web/org/setting/external_check.go` and `templates/shared/ruleset/external_checks.tmpl`, with routes in `routers/web/web.go`, both settings navbars, and the test dialog with the operator note (FR-045). The web test shares the API's rate limit (depends on T082)
- [X] T086 [US7] Offer the owner's checks in `templates/shared/ruleset/edit.tmpl`. Show failed checks in the merge box in `routers/web/repo/pull_merge_box.go` and `templates/repo/issue/view_content/pull_merge_box.tmpl`: reason and response status for readers, the excerpt as inert text for check managers, and a re-run button for writers (depends on T082)
- [X] T087 [US7] Add the check latency histogram and failure counter in `modules/metrics/ruleset.go` and update them in `services/externalcheck/run.go` (depends on T082)

**Checkpoint**: T076 passes, and the "External checks" part of the quickstart works

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T088 Compare every page of `contracts/web-ui.md` with an endpoint in `contracts/rest-api.md` for permissions and masking (FR-055), and check that all pages, links and endpoints disappear and nothing is enforced while `[ruleset] ENABLED` is false. Add the switched-off case to `tests/integration/ruleset_org_test.go`
- [X] T089 Measure the performance scenario of `specs/001-rulesets-push-protection/quickstart.md` (SC-007) and confirm that a push to an uncovered ref adds only one query. Fix what is too slow in `services/ruleset/` or `modules/secretscan/`
- [X] T090 Run all scenarios and the "No leaked values" check of `specs/001-rulesets-push-protection/quickstart.md`
- [X] T091 Run `make fmt`, `make lint-go lint-js lint-css lint-templates`, `make swagger-check`, `make test-migration` and the commands under "Automated checks" in `specs/001-rulesets-push-protection/quickstart.md`, and fix the causes of failures

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 → US2 → US6 → US3, US4, US5, US7 → Polish
```

### User Story Dependencies

- **US1 (P1)**: Needs only the foundation. Everything else needs its editor, API and pull request head handling
- **US2 (P1)**: Needs US1
- **US6 (P2)**: Needs US1, and the evaluation types and visibility code of US2 (T040, T043)
- **US3 (P2)**: Needs US2 (blocked push page, findings) and US6 (Insights links)
- **US4 (P2)**: T066 to T070 and T072 need US1. T071 needs US6
- **US5 (P2)**: T074 needs US1. T075 needs US6
- **US7 (P3)**: Needs US1. Its metrics (T087) extend T052 of US6

### Within Each User Story

- Write the integration test first and see it fail. It must pass at the checkpoint
- Models before services, services before API and pages
- Tasks that edit `services/ruleset/rules.go`, `services/ruleset/check.go`, `services/ruleset/message.go`, `templates/shared/ruleset/edit.tmpl`, `routers/web/web.go` or the locale file run one after another

### Parallel Opportunities

- Foundation: T004, T005 and T006 together after T003, then T009 and T011
- US1: T014, T015, T019 and T027 together
- US2: T034 to T037 together
- US6: T050 next to T048
- US3: T061 next to T057 to T060
- US4: T065 to T067 together
- US7: T076 to T080 together
- After US6, the stories US3, US4, US5 and US7 can be developed in parallel on separate branches. Expect small merge conflicts in the shared files above

---

## Parallel Examples

```text
US1: T014 ruleset_org_test.go | T015 ruleset_ref_updates_test.go | T019 bypass.go | T027 API types and conversion
US2: T034 integration test | T035 patterns.go | T036 finding.go | T037 diff.go
US6: T045 integration test | T046 queries, then T048 pages | T050 API
US3: T053 integration test | T054 request model, then T060 pages | T061 API
US4: T065 integration test | T066 instance_signed_commit.go | T067 evaluation_commit.go
US5: T073 integration test | T074 bypass.go
US7: T076 integration test | T077 check.go | T078 run.go | T079 client.go | T080 commitstatus.go
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup, Foundational and User Story 1
2. **Stop and validate**: T014, T015 and T033, then the quickstart scenarios named at the checkpoint
3. This already gives organizations one enforced policy for all repositories

### Incremental Delivery

Each phase can be one pull request or a few, and leaves the instance working. Since a rule type is accepted only once it is evaluated, an unfinished story never leaves a rule that looks active but does nothing. US2 completes the P1 scope and should follow the MVP directly.

---

## Notes

- **Migration**: 370 is the next free number today. If another migration takes it first, renumber the file and its registration.
- **Release**: all tables come from one migration, so a release must not be cut from between T003 and the last model task (T078) without checking that the tables still match their models.
- **Outside this repository**: the documentation repository needs a companion change for the `[ruleset]` options and cron tasks. It should also explain that ordinary commit statuses can be posted by anyone with write access, and how to create rulesets from branch protection through the API (spec.md, Assumptions).
- **For product sign-off**: "Deviations from the PRD" in spec.md and "Decisions for Product Review" in plan.md. T001 to T013 do not depend on them.
