---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md names the test files, quickstart.md lists them as acceptance checks and research.md R5 requires a guard test. Test tasks follow `docs/testing.md`: the fewest tests that cover the behaviour, unit tests where the logic is isolated. They sit at the end of each story and are not written first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root and follow the layers in plan.md: `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/`, `tests/`.

## Conventions used in the tasks

- **Field citations**: `data-model.md Entity.field` points at the canonical definition of a constrained field. Entity names map to the headings of data-model.md: `Ruleset` → "Ruleset", `Rule` → "Rule" (rows by `type`, parameters by name), `BypassActor` → "Bypass actor", `BypassReviewer` → "Bypass reviewer team", `Evaluation` → "Evaluation", `Finding` → "Finding", `BypassRequest` → "Bypass request", `ExternalCheck` → "External check", `ExternalCheckRun` → "External check run". Constraints are not repeated in the tasks; read them there.
- **R1–R15, N1–N9** refer to research.md. **FR-nnn** and **SC-nnn** refer to spec.md.
- Every task that edits `.go` files ends with `make fmt` and `make lint-go`; template, TypeScript and API tasks end with `make lint-templates`, `make lint-js` and `make generate-swagger` respectively (AGENTS.md).
- User-facing strings go to `options/locale/locale_en-US.json` only, in the task that introduces them.

## Decisions taken while generating the tasks

Nobody was available to answer questions. These need a look together with research.md's list.

| # | Decision |
|---|----------|
| T-D1 | data-model.md defines **eight** tables (it lists `ruleset_external_check_run` separately); plan.md and research.md R3 say seven. The tasks follow data-model.md and create eight. |
| T-D2 | Test tasks are included although the specification does not request them explicitly (see **Tests** above). |
| T-D3 | plan.md's delivery order builds User Stories 1, 3, 5 and 8 together. The tasks keep one phase per story in the specification's priority order instead; what those stories share (ruleset model, evaluator, recording of evaluations, hook call) is in Phase 2. |
| T-D4 | The ruleset service and form are built for organizations in User Story 1 and extended to repository-owned rulesets in User Story 8. The read-only inherited list in repository settings belongs to User Story 1 (its scenario 4). |
| T-D5 | The retention cron task is part of User Story 5 (FR-034); the request expiry cron task is part of User Story 4 (FR-024). Audit actions and metrics (plan.md delivery step 6) are in the final phase. |
| T-D6 | plan.md names no template directory for the organization Insights pages; the tasks use `templates/org/ruleset/`. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator settings and the empty packages everything else builds on

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`, and research.md's "Decisions needing review" table, before changing code (AGENTS.md gate in plan.md)
- [X] T002 Add the `[rulesets]` section with the six keys and defaults of contracts/configuration.md in `modules/setting/rulesets.go`, load it from `modules/setting/setting.go`, and document it in `custom/conf/app.example.ini`
- [X] T003 [P] Create the package `models/ruleset` with `models/ruleset/main_test.go` set up like `models/audit/main_test.go`
- [X] T004 [P] Create the package `services/ruleset` with `services/ruleset/main_test.go` set up like `services/audit/main_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Ruleset storage, applicability, the evaluator and its call from `pre-receive`. Every story adds rules, actors or pages to this.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add the migration creating the eight tables of data-model.md in `modelmigration/v29/v370.go` with `modelmigration/v29/v370_test.go`, and register it as 370 in `modelmigration/migrations.go`. Indexes and unique constraints per data-model.md `Ruleset.lower_name`, `BypassActor.actor_id` (unique with `ruleset_id`, `actor_type`), `BypassReviewer.team_id` (unique with `ruleset_id`), `Evaluation.repo_id`, `Evaluation.outcome`, `Finding.fingerprint`, `BypassRequest.status`, `ExternalCheck.lower_name`, `ExternalCheckRun.check_id`
- [X] T006 Define the `Ruleset` bean, the `Rule` JSON type and its type constants, and the insert, update, delete, get-by-ID, list-by-owner, list-by-repository and count functions in `models/ruleset/ruleset.go`, per data-model.md `Ruleset.owner_id`, `Ruleset.repo_id`, `Ruleset.name`, `Ruleset.lower_name`, `Ruleset.target`, `Ruleset.enforcement`, `Ruleset.ref_include`, `Ruleset.ref_exclude`, `Ruleset.repo_include`, `Ruleset.repo_exclude`, `Ruleset.rules` and `Rule.type`
- [X] T007 [P] Define the `Evaluation` bean with insert, get and list functions only (no update, no delete) in `models/ruleset/evaluation.go`, per data-model.md `Evaluation.ruleset_name`, `Evaluation.ruleset_source`, `Evaluation.enforcement`, `Evaluation.actor_credential`, `Evaluation.ref_name`, `Evaluation.pull_request_id`, `Evaluation.outcome` and `Evaluation.details`
- [X] T008 Implement `GetApplicableRulesets(ctx, repo, refName)` in `services/ruleset/ruleset.go` following the "A ruleset applies to a ref" paragraph of data-model.md (uses `Ruleset.target`, `Ruleset.enforcement`, `Ruleset.ref_include`, `Ruleset.ref_exclude`, `Ruleset.repo_include`, `Ruleset.repo_exclude` with `modules/glob`); organization rulesets are resolved by the repository's current owner (R12)
- [X] T009 Implement `EvaluateRefChange` in `services/ruleset/evaluate.go` following "Evaluation flow" in plan.md: skip when `[rulesets] ENABLED` is false or the repository is a wiki (N9), run each applicable ruleset's rules through a per-type check table that stories fill in, decide the outcome per data-model.md `Evaluation.outcome` (`pass`, `fail`, `evaluate-fail` here), treat an evaluation that cannot complete as a failure for `active` and a recorded error for `evaluate`, write one `Evaluation` per ruleset, and return an error carrying the message of contracts/git-push.md (first two lines, "Evaluation not completed" line, one block per rejecting ruleset)
- [X] T010 Call `EvaluateRefChange` from `HookPreReceive` in `routers/private/hook_pre_receive.go` for every branch and tag ref after the existing permission and branch-protection checks, passing the doer, the credential from `ExtDoerData`, `PullRequestID`, old and new commit and the quarantine environment; write failures at once and passes once no ref of the batch was rejected (R4)
- [X] T011 Add route groups for rulesets that answer 404 when `[rulesets] ENABLED` is false in `routers/web/web.go` (repository, repository settings, organization, organization settings, `/-/bypass-requests`) and `routers/api/v1/api.go` (`/repos/{owner}/{repo}`, `/orgs/{org}`, `/user`), with the token scopes of contracts/rest-api.md; later tasks add their routes inside these groups
- [X] T012 Add `TestGetApplicableRulesets` (repository include and exclude, `~ALL`, `~DEFAULT_BRANCH`, branch versus tag, disabled) in `services/ruleset/ruleset_test.go` and `TestEvaluateRefChangeOutcome` (pass, fail, evaluate-fail, evaluation error under both enforcements, feature off) in `services/ruleset/evaluate_test.go`

**Checkpoint**: A ruleset row inserted by hand is found for a push and an evaluation is recorded; no rule rejects anything yet

---

## Phase 3: User Story 1 - One policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates a ruleset that requires a pull request, blocks force pushes and restricts creations and deletions across targeted repositories, on every path a ref can change, and nobody inside a repository can switch it off.

**Independent Test**: quickstart.md scenario 1: create an organization ruleset targeting two of three repositories, then try a direct push, a force push and a branch deletion in each as a contributor and as a repository admin.

### Implementation for User Story 1

- [X] T013 [US1] Implement `CreateRuleset`, `UpdateRuleset` and `DeleteRuleset` for organization rulesets with validation in `services/ruleset/ruleset.go`, per the validation lists of data-model.md for `Ruleset.owner_id`, `Ruleset.repo_id`, `Ruleset.name`, `Ruleset.lower_name`, `Ruleset.enforcement` (default for new organization rulesets), `Ruleset.ref_include`, `Ruleset.target` (rule types allowed for tags), `Rule.type` (once per ruleset) and the `[rulesets] MAX_RULESETS` limit; return typed validation errors that name the field
- [X] T014 [US1] Add the `creation`, `deletion` and `non_fast_forward` checks with their detail lines from contracts/git-push.md in `services/ruleset/evaluate.go` (FR-009)
- [X] T015 [US1] Add the `pull_request` check in `services/ruleset/evaluate.go`, per data-model.md `Rule.pull_request.required_approving_review_count`: a merge is recognised by `PullRequestID` whose base repository and base branch are the ref being updated (R5), approvals are counted as `GetGrantedApprovalsCount` does (R11), and a branch created at a commit the repository already has is not rejected (N6)
- [X] T016 [US1] Call `EvaluateRefChange` before the ref is touched in `DeleteBranch` and `RenameBranch` (delete of the old name plus creation of the new one) in `services/repository/branch.go` (R5)
- [X] T017 [P] [US1] Call `EvaluateRefChange` before the ref is touched in `createTag` and `DeleteReleaseByID` in `services/release/release.go` (R5)
- [X] T018 [US1] Map the evaluator's rejection error to 403 with the ruleset message in the API handlers and to a flash error in the web handlers that call the functions of T016 and T017, next to their branch-protection handling, in `routers/api/v1/repo/branch.go`, `routers/api/v1/repo/tag.go`, `routers/api/v1/repo/release.go`, `routers/web/repo/branch.go` and `routers/web/repo/release.go` ("Changes to existing endpoints" in contracts/rest-api.md)
- [X] T019 [US1] Ask the evaluator in `CheckPullMergeable` in `services/pull/check.go` and on the merge path in `services/pull/merge.go`; branch protection's force merge and admin override do not apply to rulesets (R11); show the blocking ruleset and rule in `templates/repo/issue/view_content/pull_merge_box.tmpl`
- [X] T020 [P] [US1] Add the `Ruleset`, `CreateRulesetOption` and `EditRulesetOption` structs with `conditions` and `rules` as in contracts/rest-api.md in `modules/structs/repo_ruleset.go` and register them in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/repo.go`
- [X] T021 [US1] Add `ToRuleset(ctx, ruleset, canManage)` in `services/convert/ruleset.go`; for a caller who cannot manage it, omit `conditions.repository_name` (FR-035, later stories add their restricted fields to the same switch)
- [X] T022 [US1] Implement list, create, get, edit (`PATCH`, N4) and delete of organization rulesets for organization owners in `routers/api/v1/org/ruleset.go`, register them in `routers/api/v1/api.go`, answer 422 with the field at fault, and run `make generate-swagger`
- [X] T023 [P] [US1] Add `RulesetForm` with binding rules in `services/forms/ruleset_form.go`
- [X] T024 [US1] Implement the organization settings pages (list, new, edit, delete) in `routers/web/org/setting/ruleset.go` with `templates/org/settings/rulesets.tmpl` and `templates/org/settings/ruleset_edit.tmpl` following "Ruleset form" in contracts/web-routes.md (name, enforcement preselecting *Evaluate*, target, repository targeting, ref targeting with the default-branch help text, the four rules of this story), add the *Rulesets* entry to `templates/org/settings/navbar.tmpl` and the routes to `routers/web/web.go`
- [X] T025 [US1] Implement `GET /{owner}/{repo}/settings/rulesets` in `routers/web/repo/setting/ruleset.go` with `templates/repo/settings/rulesets.tmpl` listing inherited rulesets read-only with no edit, disable or delete control, add the *Rulesets* entry next to *Branches* in `templates/repo/settings/navbar.tmpl` and the route to `routers/web/web.go` (FR-006)
- [X] T026 [P] [US1] Add adding and removing of pattern rows in the ruleset form in `web_src/js/features/repo-settings-ruleset.ts` and initialise it from `web_src/js/features/repo-settings.ts` (R15)

### Tests for User Story 1

- [X] T027 [P] [US1] Add `TestRefWritersCallEvaluator` in `services/ruleset/coverage_test.go`: list the functions that write refs without a push and fail when one lacks the `EvaluateRefChange` call (R5, plan.md risk "Coverage of ref changes")
- [X] T028 [P] [US1] Add table tests for the four rule checks and for ruleset validation in `services/ruleset/evaluate_test.go` and `services/ruleset/ruleset_test.go`
- [X] T029 [US1] Add `TestRuleset` with subtests for acceptance scenarios 1–7 (direct push, qualifying merge, excluded repository, deletion by git, web and API, evaluate mode recorded, branch protection and ruleset both required) in `tests/integration/ruleset_test.go`
- [X] T030 [P] [US1] Add `TestAPIRuleset` covering organization ruleset create, edit, delete, validation 422, non-owner refused and the ruleset limit in `tests/integration/api_ruleset_test.go`
- [X] T031 [P] [US1] Add an e2e test that creates an organization ruleset through the form and sees it as inherited without controls in a repository's settings in `tests/e2e/ruleset.test.ts`

**Checkpoint**: quickstart.md scenario 1 passes

---

## Phase 4: User Story 2 - Credentials are blocked at push time (Priority: P1)

**Goal**: A push that adds a credential to a targeted ref is rejected before the ref moves; the output and the blocked push page say what was found and where, never the value.

**Independent Test**: quickstart.md scenario 2: with *Push protection* active, push commits containing a sample of each built-in secret type and one containing none.

### Implementation for User Story 2

- [X] T032 [P] [US2] Add the 40 built-in patterns (ID, display name, Go regular expression, sample) for the types of FR-013 in `modules/secretscan/patterns.go`; the package imports nothing from Gitea (R9)
- [X] T033 [US2] Implement the matcher over added lines, the masked preview and the HMAC-SHA256 fingerprint in `modules/secretscan/scan.go` per R9 and data-model.md `Finding.secret_type`, `Finding.preview` and `Finding.fingerprint`; the result type has no field for the value (FR-016)
- [X] T034 [P] [US2] Define the `Finding` bean with insert and list-by-evaluation functions in `models/ruleset/finding.go`, per data-model.md `Finding.evaluation_id`, `Finding.secret_type`, `Finding.path`, `Finding.line`, `Finding.commit_id`, `Finding.preview` and `Finding.fingerprint`
- [X] T035 [US2] Implement the scan of new commits in `services/ruleset/push_protection.go`: stream `git log -p -U0 --diff-merges=first-parent` over `old..new` or `new --not --all` in the quarantine environment, skip and count binary files and files over `1024 * 1024` bytes, stop at `[rulesets] PUSH_PROTECTION_SCAN_TIMEOUT`, honour `[rulesets] BUILTIN_SECRET_PATTERNS_ENABLED`, derive the fingerprint key from `SECRET_KEY` (R9)
- [X] T036 [US2] Add the `push_protection` check in `services/ruleset/evaluate.go`: store findings with their evaluation, put only counts and the skipped file count into data-model.md `Evaluation.details`, and print the rejection block of contracts/git-push.md with the blocked push link and without value or preview (FR-015)
- [X] T037 [US2] Validate custom patterns on save in `services/ruleset/ruleset.go`, per data-model.md `Rule.push_protection.custom_patterns` (FR-014); add `custom_patterns` to `modules/structs/repo_ruleset.go` and omit them for non-managers in `services/convert/ruleset.go`
- [X] T038 [US2] Add `CanViewFindings(ctx, doer, evaluation)` in `services/ruleset/insights.go`: the actor of the change, repository admins and organization owners (FR-017; reviewers are added in T061)
- [X] T039 [US2] Implement `GET /{owner}/{repo}/rulesets/blocked-pushes/{id}` in `routers/web/repo/ruleset.go` with `templates/repo/ruleset/blocked_push.tmpl` (ruleset, rule, type, file, line, commit, masked preview, what to do next), answer 404 to everyone `CanViewFindings` refuses, and add the route to `routers/web/web.go`
- [X] T040 [US2] Add the *Push protection* checkbox and custom pattern rows to `templates/org/settings/ruleset_edit.tmpl`, `services/forms/ruleset_form.go` and `web_src/js/features/repo-settings-ruleset.ts`

### Tests for User Story 2

- [X] T041 [P] [US2] Add `modules/secretscan/scan_test.go`: every built-in pattern matches its own sample (SC-003), masking never shows more than R9 allows, the fingerprint is stable across path, line and commit, and removed or unchanged lines do not match
- [X] T042 [US2] Add subtests to `TestRuleset` in `tests/integration/ruleset_test.go` for acceptance scenarios 1–6: rejected push leaves the branch unchanged and the output lacks the secret, blocked push page visibility, custom pattern, removal accepted, merge of an untargeted branch rejected, and no `ruleset_finding` column or log line contains the sample value (SC-005)

**Checkpoint**: quickstart.md scenario 2 passes

---

## Phase 5: User Story 3 - Bypass actors and release automation (Priority: P2)

**Goal**: Users, teams, repository admins, named deploy keys and Gitea Actions on a ruleset's bypass list skip that ruleset only, and each use is recorded.

**Independent Test**: quickstart.md scenario 3: add a user, a team, a deploy key and Gitea Actions to a bypass list and push as each of them and as someone not on the list.

### Implementation for User Story 3

- [X] T043 [P] [US3] Define the `BypassActor` bean with replace-for-ruleset, list and delete-by-actor functions in `models/ruleset/bypass_actor.go`, per data-model.md `BypassActor.ruleset_id`, `BypassActor.actor_type` and `BypassActor.actor_id`
- [X] T044 [US3] Validate and save the bypass list with the ruleset, and delete it with the ruleset, in `services/ruleset/ruleset.go`, per the validation list of data-model.md for `BypassActor.actor_type` and `BypassActor.actor_id` (FR-018, specification decision 10)
- [X] T045 [US3] Implement bypass matching in `services/ruleset/evaluate.go` per the table in R6 and, for Gitea Actions, N1 (`WorkflowRepoID`, `IsForkPullRequest`, `WorkflowCommitSHA` contained in the default branch or in the pushed branch as it was before the push); a failing ruleset with a matching entry gets data-model.md `Evaluation.outcome` `bypassed` with `Evaluation.bypass_actor_type`, `Evaluation.bypass_actor_id` and `Evaluation.actor_credential`, and the push prints the "Accepted with bypass" line of contracts/git-push.md; write permission and branch protection stay checked before (FR-019)
- [X] T046 [P] [US3] Delete bypass entries with their team in `services/org/team.go` (`DeleteTeam`), their user in `services/user/delete.go` and their deploy key in `services/asymkey/deploy_key.go` (`DeleteDeployKey`)
- [X] T047 [US3] Add `bypass_actors` to `modules/structs/repo_ruleset.go`, to `services/convert/ruleset.go` (omitted for non-managers, FR-035) and to create and edit in `routers/api/v1/org/ruleset.go`; run `make generate-swagger`
- [X] T048 [US3] Add the bypass list (users, teams, repository admins, a deploy key or token chosen by repository, Gitea Actions) to `templates/org/settings/ruleset_edit.tmpl`, `services/forms/ruleset_form.go`, `routers/web/org/setting/ruleset.go` and `web_src/js/features/repo-settings-ruleset.ts`

### Tests for User Story 3

- [X] T049 [P] [US3] Add a table test for bypass matching of every actor kind, including the three Actions cases (workflow on default branch, on the pushed branch, on a new side branch) and a recreated deploy key, in `services/ruleset/evaluate_test.go`
- [X] T050 [US3] Add subtests to `TestRuleset` in `tests/integration/ruleset_test.go` for acceptance scenarios 1, 4 and 5: team member bypass recorded with the entry, bypass of ruleset X does not cover ruleset Y or branch protection, bypass entry without write access is refused

**Checkpoint**: quickstart.md scenario 3 passes

---

## Phase 6: User Story 4 - Requesting and granting an exception (Priority: P2)

**Goal**: A blocked pusher asks the ruleset's reviewer teams for an exception; an approval lets that user push the same finding or rule violation to the same branch for 24 hours and nothing more.

**Independent Test**: quickstart.md scenario 4: trigger a blocked push, submit a request, decide it as a reviewer, and push again inside and outside the validity window.

**Depends on**: User Story 2 for push-protection findings and the blocked push page; requests for other rules need only User Story 1.

### Implementation for User Story 4

- [X] T051 [P] [US4] Define the `BypassReviewer` bean with replace-for-ruleset, list, is-member and delete-by-team functions in `models/ruleset/bypass_reviewer.go`, per data-model.md `BypassReviewer.ruleset_id` and `BypassReviewer.team_id`
- [X] T052 [P] [US4] Define the `BypassRequest` bean with insert, get, list, the pending lookup and the conditional decide and expire updates in `models/ruleset/bypass_request.go`, per data-model.md `BypassRequest.evaluation_id`, `BypassRequest.requester_id`, `BypassRequest.ref_name`, `BypassRequest.rule_type`, `BypassRequest.reason`, `BypassRequest.status`, `BypassRequest.decider_id`, `BypassRequest.decision_comment` and `BypassRequest.valid_until_unix`; no other update and no delete function (FR-034)
- [X] T053 [US4] Validate and save reviewer teams with the ruleset in `services/ruleset/ruleset.go` per data-model.md `BypassReviewer.team_id`, delete them in `DeleteTeam` in `services/org/team.go`, add `bypass_reviewers` to `modules/structs/repo_ruleset.go` and `services/convert/ruleset.go` (omitted for non-managers), and add the reviewers field to `templates/org/settings/ruleset_edit.tmpl` and `services/forms/ruleset_form.go`
- [X] T054 [US4] Implement `SubmitBypassRequest`, `DecideBypassRequest` and `CanViewBypassRequest` in `services/ruleset/bypass_request.go` following the "Rules" list of the Bypass request section in data-model.md (`BypassRequest.status` transitions, `BypassRequest.reason`, `BypassRequest.decision_comment`, `BypassRequest.valid_until_unix`), with the decision conditional on the evaluation ID the reviewer saw (N7), the requester refused as decider, and pending requests older than 7 days read as expired (R8)
- [X] T055 [US4] Apply approved requests in `services/ruleset/evaluate.go`: an approved, unexpired request of the same doer, ruleset, repository and ref removes the covered fingerprints (data-model.md `Finding.fingerprint`) or the covered `BypassRequest.rule_type` from the failures, what remains still fails, and a push that passes only because of it is recorded with `Evaluation.bypass_request_id` and prints `bypassed (request #N)` (FR-023)
- [X] T056 [US4] Parse the push option `ruleset.bypass-reason` in `modules/private/pushoptions.go` and, in `routers/private/hook_pre_receive.go`, create or update the request for a rejected push of a signed-in user when the ruleset has reviewers, adding the lines of "Push option" in contracts/git-push.md; rejections by a ruleset with reviewers also say how to request an exception
- [X] T057 [US4] Add a notification source for bypass requests in `models/activities/notification.go`, create notifications for the events of "Notifications and mail" in contracts/web-routes.md in `services/uinotification/notify.go`, and render the entry in `templates/user/notification/notification_div.tmpl` and `services/convert/notification.go` without loading repository content the reviewer may not read (plan.md risk "Reviewer access")
- [X] T058 [P] [US4] Send the four mails of "Notifications and mail" in contracts/web-routes.md from `services/mailer/mail_bypass_request.go` with `templates/mail/repo/bypass_request.tmpl` and `templates/mail/repo/bypass_request_decision.tmpl`; no value and no masked preview (FR-016)
- [X] T059 [US4] Register the cron task `expire_ruleset_bypass_requests` (hourly) in `services/cron/tasks_extended.go` that marks pending requests older than 7 days as expired and notifies the requester (FR-024)
- [X] T060 [US4] Implement `GET /-/bypass-requests`, `GET /-/bypass-requests/{id}` and `POST /-/bypass-requests/{id}/decide` in `routers/web/user/bypass_request.go` with `templates/user/bypass_request/list.tmpl` and `templates/user/bypass_request/view.tmpl`, access per request as in contracts/web-routes.md (N3), and add the routes to `routers/web/web.go`
- [X] T061 [US4] Add the request form and `POST /{owner}/{repo}/rulesets/blocked-pushes/{id}/bypass-request` to `routers/web/repo/ruleset.go` and `templates/repo/ruleset/blocked_push.tmpl` (form only when the ruleset has reviewers; message when nobody else can decide), and let reviewers of the ruleset pass `CanViewFindings` in `services/ruleset/insights.go`
- [X] T062 [US4] Add the `BypassRequest` structs to `modules/structs/repo_ruleset.go`, the conversion to `services/convert/ruleset.go`, `GET` and `POST /repos/{owner}/{repo}/bypass_requests` to `routers/api/v1/repo/ruleset.go`, and `GET /user/bypass_requests`, `GET /user/bypass_requests/{id}` and `POST /user/bypass_requests/{id}/decision` to `routers/api/v1/user/bypass_request.go` with the status codes of contracts/rest-api.md; register in `routers/api/v1/api.go` and run `make generate-swagger`

### Tests for User Story 4

- [X] T063 [P] [US4] Add unit tests in `services/ruleset/bypass_request_test.go`: one pending request per requester, ruleset and ref with resubmission updating in place, first decision final, decision refused after a resubmission, requester cannot decide, expiry after 7 days, validity 24 hours
- [X] T064 [US4] Add subtests to `TestRuleset` in `tests/integration/ruleset_test.go` for acceptance scenarios 1, 3, 4, 5 and 8: request by push option notifies reviewers without the value, amended commit with the same finding accepted and recorded with the request, a second secret or another rule still rejected, another user or branch or an expired window not covered, no request without reviewers

**Checkpoint**: quickstart.md scenario 4 passes

---

## Phase 7: User Story 5 - Rule Insights (Priority: P2)

**Goal**: Readers of a repository and members of an organization see every evaluation and bypass request, filtered, with finding details limited to the people involved, and nothing can be edited or deleted.

**Independent Test**: quickstart.md scenario 5: produce one evaluation of each outcome and check each appears with the right details for viewers of different access levels.

**Depends on**: evaluations exist from Phase 2. The bypass request lists need User Story 4 and finding redaction needs User Story 2; without them those parts show nothing.

### Implementation for User Story 5

- [X] T065 [US5] Implement the evaluation and bypass request queries for a repository and for an organization, with filters for ruleset, actor, outcome and ref, in `services/ruleset/insights.go`; the organization queries are limited by `repo_model.AccessibleRepositoryCondition(viewer, unit.TypeCode)` in the query so pages and counts never include other repositories, and findings are loaded only when `CanViewFindings` allows (R12, FR-032)
- [X] T066 [P] [US5] Add the `RuleSuite` and `RuleEvaluation` structs of contracts/rest-api.md to `modules/structs/repo_ruleset.go` and their conversion with `findings_redacted` to `services/convert/ruleset.go`
- [X] T067 [US5] Implement `GET /{owner}/{repo}/rulesets/insights`, `/insights/{id}` and `/bypass-requests` in `routers/web/repo/ruleset.go` with `templates/repo/ruleset/insights.tmpl`, `templates/repo/ruleset/insight_view.tmpl` and `templates/repo/ruleset/bypass_requests.tmpl`, with the Rule Insights and Bypass requests tabs and filters, and add the routes to `routers/web/web.go`
- [X] T068 [P] [US5] Implement `GET /org/{org}/rulesets/insights`, `/insights/{id}` and `/bypass-requests` for organization members in `routers/web/org/ruleset.go` with `templates/org/ruleset/insights.tmpl`, `templates/org/ruleset/insight_view.tmpl` and `templates/org/ruleset/bypass_requests.tmpl`, and add the routes to `routers/web/web.go`
- [X] T069 [US5] Implement the four rule-suite endpoints and `GET /orgs/{org}/bypass_requests` of contracts/rest-api.md in `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go` with the listed query parameters, pagination and `X-Total-Count`; register in `routers/api/v1/api.go` and run `make generate-swagger`
- [X] T070 [US5] Register the cron task `delete_old_ruleset_insights` (daily, following `delete_old_audit_events`) in `services/cron/tasks_extended.go` with its delete functions in `models/ruleset/evaluation.go`, `models/ruleset/finding.go` and `models/ruleset/bypass_request.go`, using `[rulesets] INSIGHTS_RETENTION_DAYS` with `0` keeping everything (FR-034)

### Tests for User Story 5

- [X] T071 [US5] Add subtests to `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` for acceptance scenarios 1, 3 and 5: each outcome listed with its fields and filters, findings redacted for an uninvolved reader, an organization member without access to a private repository gets none of its entries and a total that does not count them
- [X] T072 [P] [US5] Add a unit test for the retention task (old rows removed, rows of a deleted ruleset kept until then, `0` keeps everything) in `services/cron/tasks_extended_test.go`

**Checkpoint**: quickstart.md scenario 5 passes

---

## Phase 8: User Story 6 - Verified signatures (Priority: P3)

**Goal**: Every new commit on a targeted ref must be signed by a key registered to an active account on which the committer email is verified, or by the instance, and Insights shows who signed.

**Independent Test**: quickstart.md scenario 6: push commits that are unsigned, signed with a registered key under various committer emails, signed with an unregistered key, and created by the instance.

### Implementation for User Story 6

- [X] T073 [US6] Add `VerifyCommitSignerForRuleset` in `services/asymkey/commit.go`: find the registered key that made the signature (OpenPGP by issuer key ID, SSH by the embedded public key), require its account to be active and the committer email to be an activated or the noreply address of that account, accept the instance signing key and its trusted rotation keys, and return the signing account; `ParseCommitWithSignature` stays unchanged (R7, FR-012)
- [X] T074 [US6] Add the `required_signatures` check over `old..new` or `new --not --all` in `services/ruleset/evaluate.go`, with the three detail lines of contracts/git-push.md and the signing accounts in data-model.md `Evaluation.details`
- [X] T075 [US6] Add the *Require verified signatures* checkbox to `templates/org/settings/ruleset_edit.tmpl` and `services/forms/ruleset_form.go`, and show `signers` in `services/convert/ruleset.go` and `templates/repo/ruleset/insight_view.tmpl`

### Tests for User Story 6

- [X] T076 [P] [US6] Add `TestVerifyCommitSignerForRuleset` in `services/asymkey/commit_test.go`: unsigned, unregistered key, key email differs but committer email verified on the signer's account, noreply address, committer email of another account, inactive account, instance key
- [X] T077 [US6] Add a subtest to `TestRuleset` in `tests/integration/ruleset_test.go`: an unsigned push is rejected naming the commit, and a web edit is rejected with the explaining message when instance signing is off

**Checkpoint**: quickstart.md scenario 6 passes

---

## Phase 9: User Story 7 - External checks (Priority: P3)

**Goal**: Repository admins and organization owners register an external service as a check; rulesets can require it for merges; requests obey the webhook egress policy and nobody else can report its status.

**Independent Test**: quickstart.md scenario 7: register a check against a test service that returns success, failure, an error and a redirect, and observe the status and merge behaviour.

### Implementation for User Story 7

- [X] T078 [P] [US7] Define the `ExternalCheck` and `ExternalCheckRun` beans with their functions in `models/ruleset/external_check.go`, per data-model.md `ExternalCheck.owner_id`, `ExternalCheck.repo_id`, `ExternalCheck.name`, `ExternalCheck.lower_name`, `ExternalCheck.url`, `ExternalCheck.secret_encrypted`, `ExternalCheck.timeout_seconds`, `ExternalCheckRun.check_id`, `ExternalCheckRun.state`, `ExternalCheckRun.reason` and `ExternalCheckRun.response_excerpt`
- [X] T079 [US7] Implement create, list and delete of checks in `services/ruleset/external_check.go` with the validation of data-model.md for `ExternalCheck.name`, `ExternalCheck.url` and `ExternalCheck.timeout_seconds`; encrypt the secret with `secret.EncryptSecret`, call `CheckHostIPs` on save and report `policy.ErrDenied` as "destination not allowed" (R10, FR-027, FR-030)
- [X] T080 [US7] Implement delivery in `services/ruleset/external_check.go`: a unique queue `ruleset_external_check` fed by the notifier events for pull request open and synchronise and for pushes to refs whose rulesets require the check, a client built from `egress.NewWebhookPolicy().NewHTTPTransport()` with at most 5 redirects, the request and result table of contracts/external-check-protocol.md (3 retries, per-check timeout, at most `4 * 1024` bytes read), one `ExternalCheckRun` per result with a generic data-model.md `ExternalCheckRun.reason` and the first `1024` bytes in `ExternalCheckRun.response_excerpt`
- [X] T081 [US7] Refuse contexts starting with `ruleset/` (case-insensitive) in `CreateCommitStatus` in `services/repository/commitstatus/commitstatus.go` and add the internal function the delivery uses to write `ruleset/<name>`, or `ruleset/<name> (repository)` when the name collides with an organization check (N2, FR-026); the status API answers 422
- [X] T082 [US7] Add the `required_status_checks` check in `services/ruleset/evaluate.go` for merges only, per data-model.md `Rule.required_status_checks.required_status_checks` and `Rule.required_status_checks.required_external_checks`: contexts through `GetLatestPullCommitStatuses`, external checks by the latest run for check ID and head commit, a missing check or a `pending` run not satisfied (R10, R11); validate both parameters on save in `services/ruleset/ruleset.go`
- [X] T083 [US7] Implement *Test connection* in `services/ruleset/external_check.go`: a sample request with `sample: true` for the default branch head, returning status and the first `4 * 1024` bytes of the body as plain text, nothing sent when the policy refuses the destination (FR-028)
- [X] T084 [US7] Add the `ExternalCheck`, `CreateExternalCheckOption` and `ExternalCheckTestResult` structs to `modules/structs/repo_ruleset.go`, the external check endpoints of contracts/rest-api.md to `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go`, and `required_external_checks` carrying `name` only for non-managers in `services/convert/ruleset.go`; the secret is never returned; register in `routers/api/v1/api.go` and run `make generate-swagger`
- [X] T085 [US7] Implement the check settings pages (list, add, test, delete) in `routers/web/repo/setting/ruleset.go` and `routers/web/org/setting/ruleset.go` with `templates/repo/settings/ruleset_checks.tmpl` and `templates/org/settings/ruleset_checks.tmpl`, showing the response excerpt only there, add `ExternalCheckForm` to `services/forms/ruleset_form.go` and the routes to `routers/web/web.go`
- [X] T086 [US7] Add *Require status checks* with status contexts, the owner's external checks and the "gate merges only" note to `templates/org/settings/ruleset_edit.tmpl`, `services/forms/ruleset_form.go` and `web_src/js/features/repo-settings-ruleset.ts`
- [X] T087 [US7] Delete check runs older than the retention period in the `delete_old_ruleset_insights` task in `services/cron/tasks_extended.go` and with their check in `models/ruleset/external_check.go`

### Tests for User Story 7

- [X] T088 [P] [US7] Add unit tests against an `httptest` server in `services/ruleset/external_check_test.go`: signed request, success, failure, error status, unreadable body, timeout after retries, redirect to a denied address never contacted, test connection result
- [X] T089 [US7] Add subtests to `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` for acceptance scenarios 2, 4, 5 and 6: merge rejected until the check is successful, status `ruleset/...` refused with 422, a repository check with the organization check's name does not satisfy the organization requirement, the secret is absent from every answer

**Checkpoint**: quickstart.md scenario 7 passes

---

## Phase 10: User Story 8 - Repository rulesets and transparency (Priority: P3)

**Goal**: Repository admins add rulesets of their own on top of inherited ones, and anyone who can read the repository sees which rulesets apply, without the restricted fields.

**Independent Test**: create a repository ruleset as an admin; view the ruleset list as a reader and as an anonymous visitor of a public repository.

### Implementation for User Story 8

- [X] T090 [US8] Extend create, update and delete in `services/ruleset/ruleset.go` to repository-owned rulesets, per data-model.md `Ruleset.repo_id`, `Ruleset.repo_include` and `Ruleset.repo_exclude` (empty on repository rulesets), `BypassActor.actor_type` (`Team` only for organization-owned repositories, `DeployKey` of that repository), `BypassReviewer.team_id` (not offered for personal repositories) and `Rule.required_status_checks.required_external_checks` (checks of the same repository)
- [X] T091 [US8] Implement the repository ruleset endpoints and `GET /repos/{owner}/{repo}/rules/branches/{branch}` of contracts/rest-api.md in `routers/api/v1/repo/ruleset.go`: lists include inherited rulesets, `PATCH` and `DELETE` answer 404 for an inherited ruleset, readers get the redacted form from `ToRuleset`; register in `routers/api/v1/api.go` and run `make generate-swagger`
- [X] T092 [US8] Add new, edit and delete of repository rulesets to `routers/web/repo/setting/ruleset.go` with `templates/repo/settings/ruleset_edit.tmpl` (the organization form without repository targeting; no teams and no reviewers for personal repositories), list them with controls above the inherited ones in `templates/repo/settings/rulesets.tmpl`, answer 404 for inherited IDs, and add the routes to `routers/web/web.go`
- [X] T093 [US8] Implement `GET /{owner}/{repo}/rulesets` for anyone with code read access in `routers/web/repo/ruleset.go` with `templates/repo/ruleset/list.tmpl` showing name, origin, enforcement, targeted refs and rules and none of the restricted fields of FR-035, with the Rulesets tab, and add the route to `routers/web/web.go`

### Tests for User Story 8

- [X] T094 [US8] Add subtests to `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` for acceptance scenarios 1–3: a repository ruleset is enforced in addition to an inherited one, a reader and an anonymous visitor of a public repository get no `bypass_actors`, `bypass_reviewers`, `conditions.repository_name`, `custom_patterns` or check URLs, a non-admin is refused create, edit and delete, and an inherited ruleset cannot be edited through the repository endpoints

**Checkpoint**: All user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Operator-facing requirements and checks that span stories

- [X] T095 [P] Add the audit actions of contracts/configuration.md to `models/audit/action.go` and their `ScopedActions` to `services/audit/scoped.go`, and record them from `services/ruleset/ruleset.go`, `services/ruleset/bypass_request.go` and `services/ruleset/external_check.go`, with the `:update` metadata described there (FR-038)
- [X] T096 [P] Register the five metrics of contracts/configuration.md on the Prometheus default registry in `services/ruleset/metrics.go` and update them from `services/ruleset/evaluate.go`, `services/ruleset/bypass_request.go` and `services/ruleset/external_check.go`; custom patterns are labelled `custom` (FR-039, R14)
- [X] T097 Add a subtest to `TestRuleset` in `tests/integration/ruleset_test.go` for `[rulesets] ENABLED = false`: violating pushes are accepted, ruleset pages and endpoints answer 404, stored rulesets remain (FR-037, quickstart.md scenario 8)
- [X] T098 Run the "Automated checks" block of quickstart.md (`make fmt`, `make lint-go lint-js lint-templates`, `make generate-swagger`, `make swagger-validate`, `make test-migration`, the unit, integration and e2e tests) and fix what fails
- [ ] T099 Walk through manual scenarios 1–8 of quickstart.md on a local instance, including the search of log, database and mail for the sample key (SC-005) and a timed 50-commit push (SC-010)
- [ ] T100 Write the user and operator documentation (rulesets, push protection, bypass requests, external check protocol, `[rulesets]` settings, cron tasks, audit actions, metrics) as the companion PR to the documentation repository that `docs/development.md` requires; it lives outside this repository, so nothing is added under `docs/` here

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **User Stories (Phases 3–10)**: all depend on Foundational
- **Polish (Phase 11)**: T095 and T096 touch the services of User Stories 1, 4 and 7 and record only what exists; T097–T100 come after every story that is to ship

### User Story Dependencies

```text
Foundational ─┬─▶ US1 (P1) ─┬─▶ US3 (P2)
              │             ├─▶ US6 (P3)
              │             ├─▶ US7 (P3)
              │             └─▶ US8 (P3)
              ├─▶ US2 (P1) ───▶ US4 (P2)
              └─▶ US5 (P2)
```

- **US1**: none beyond Foundational. Provides the ruleset service, API, form and the non-push enforcement points the later stories extend.
- **US2**: needs a ruleset to exist. Its integration test and form task use US1's API and form; the scanner, the rule and the blocked push page do not.
- **US3**, **US6**, **US7**: extend US1's service, API and form with one more list or rule.
- **US4**: uses US2's findings and blocked push page; requests for non-secret rules need US1 only.
- **US5**: reads what Foundational records. The bypass request lists are empty without US4, and there is nothing to redact without US2.
- **US8**: extends US1's service, API and pages to repository owners; picks up bypass lists, reviewers and checks from US3, US4 and US7 when they are present.

### Within Each User Story

- Models before services, services before routers, routers before templates that need their data
- Tasks that edit `services/ruleset/evaluate.go`, `services/ruleset/ruleset.go`, `modules/structs/repo_ruleset.go`, `services/convert/ruleset.go`, `routers/web/web.go`, `routers/api/v1/api.go`, the ruleset form template or the two integration test files are sequential across stories, because every story adds to them
- Tests come after the implementation they cover

### Parallel Opportunities

- Setup: T003 and T004 next to T002
- Foundational: T007 next to T006
- Within a story, tasks marked [P] touch files nothing else in that story is changing
- After US1, the following can be built by different people if they agree on the order of edits to the shared files above: the scanner package of US2 (T032, T033, T041), the signer function of US6 (T073, T076), the external check model, service and tests of US7 (T078–T080, T083, T088)

---

## Parallel Example: User Story 1

```bash
# After T013–T015, different files:
Task: "T017 Call EvaluateRefChange in createTag and DeleteReleaseByID in services/release/release.go"
Task: "T020 Add the Ruleset structs in modules/structs/repo_ruleset.go"
Task: "T023 Add RulesetForm in services/forms/ruleset_form.go"
Task: "T026 Add row handling in web_src/js/features/repo-settings-ruleset.ts"

# Tests in different files:
Task: "T027 TestRefWritersCallEvaluator in services/ruleset/coverage_test.go"
Task: "T030 TestAPIRuleset in tests/integration/api_ruleset_test.go"
Task: "T031 e2e test in tests/e2e/ruleset.test.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T032 Built-in patterns in modules/secretscan/patterns.go"
Task: "T034 Finding bean in models/ruleset/finding.go"
```

## Parallel Example: User Story 4

```bash
Task: "T051 BypassReviewer bean in models/ruleset/bypass_reviewer.go"
Task: "T052 BypassRequest bean in models/ruleset/bypass_request.go"
# later
Task: "T058 Mails in services/mailer/mail_bypass_request.go"
```

## Parallel Example: User Story 7

```bash
Task: "T078 ExternalCheck beans in models/ruleset/external_check.go"
Task: "T088 Delivery tests in services/ruleset/external_check_test.go"   # once T080 and T083 exist
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart.md scenario 1, `TestRuleset`, `TestAPIRuleset`
5. Organization owners can already replace copied branch protection for pull requests, force pushes, creations and deletions. There is no bypass list yet, so rulesets on branches that release automation pushes to should stay in Evaluate until User Story 3.

### Incremental Delivery

1. Setup + Foundational
2. US1 → organization policy (MVP)
3. US2 → push protection
4. US3 → bypass list; Active rulesets become safe for repositories with release automation
5. US4 → bypass requests
6. US5 → Rule Insights pages and retention; evaluations recorded since step 2 become visible
7. US6, US7, US8 in any order
8. Polish: audit, metrics, feature switch test, quickstart, documentation

Insights rows grow from the first evaluation, and the retention task arrives with US5. Releasing before US5 means unbounded growth of `ruleset_evaluation` in the meantime.

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. One developer takes US1; a second builds `modules/secretscan` (T032, T033, T041), which depends on nothing
3. After US1: one developer on US2 then US4, one on US3 then US8, one on US7; US5 and US6 fit wherever someone is free
4. Agree on who edits `services/ruleset/evaluate.go` and the ruleset form at any time, or merge story by story

---

## Notes

- [P] tasks = different files, no dependencies on unfinished tasks
- The decisions under "Decisions needing review" in research.md (N1–N9), the ten decisions in spec.md and T-D1–T-D6 above are unconfirmed; N1 (Actions bypass) and T-D1 (table count) affect T045 and T005 directly
- Commit after each task or logical group with a Conventional Commits message
- Stop at any checkpoint to validate the story on its own

---

## Decisions taken during implementation

Nobody was available to answer questions. These were decided while implementing and need a look.

| # | Decision |
|---|----------|
| I-D1 | **T099 is not done.** The manual walkthrough on a local instance was not performed; its scenarios are exercised by `TestRuleset`, `TestAPIRuleset` and `TestRulesetWeb` instead. The timed 50-commit push (SC-010) and the search of mail for the sample key were not measured by hand. |
| I-D2 | **T100 is not done.** The documentation lives in another repository, which is not available here. |
| I-D3 | A rejection is sent through the hook's existing error channel, so the client prints it as `error: ...` lines; only the notices of an accepted push carry the `Gitea:` prefix. Changes that are not pushes (web, API) read "Change to ... rejected". |
| I-D4 | T019: the merge box is built in Go (`routers/web/repo/pull_merge_box.go`), so the blocking ruleset and rule are added there and `pull_merge_box.tmpl` is unchanged. Scheduling an auto merge is not refused by a ruleset; the scheduled merge is checked when it runs. |
| I-D5 | T072: the retention test needs a database, which `services/cron` tests do not set up. It is `TestDeleteOldInsights` in `services/ruleset/insights_test.go`. |
| I-D6 | T049, T089: bypass matching and "merge rejected until the check is successful" are tested at service level (`TestBypassActors`, `TestRequiredStatusChecks`); the API test covers the reserved status prefix and the absent secret. |
| I-D7 | Not in the tasks: rulesets, external checks, evaluations and requests of a deleted repository, and rulesets and checks of a deleted organization, are removed with it (`models/ruleset` `DeleteByRepoID`, `DeleteByOwnerID`). |
| I-D8 | External checks: a transport error other than a refusal by the request policy is recorded as `timeout`. The status is written by the Ghost user. *Test connection* of an organization check sends `"repository": null`. |
| I-D9 | A bypass reviewer without access to the repository gets 404 on the blocked push page and sees the same findings on `/-/bypass-requests/{id}`, which the notification and mail link to. |
| I-D10 | The ruleset form uses one text area per pattern list (custom patterns as `name=regex` lines) and one deploy key dropdown; there is no add and remove row script (T026, T040). |
| I-D11 | An evaluation that could not complete is listed by the API as `fail` without a failing rule; contracts/rest-api.md has no field for the error text. |
| I-D12 | Notifications of bypass requests use a new notification source and subject type `BypassRequest`; the `subject-type` filter of the notification API does not offer it. |
| I-D13 | T031: the e2e test creates the organization ruleset through the form; the inherited, read-only view in repository settings is checked by `TestRulesetWeb` instead. |
