---

description: "Task list for Organization Rulesets & Push Protection"
---

# Tasks: Organization Rulesets & Push Protection

**Input**: Design documents from `/specs/001-org-rulesets/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (cited as R*n*), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because plan.md (Testing) defines them and `AGENTS.md` expects them. Integration and e2e tests are separate tasks. Unit tests belong to the task that introduces the logic and are named there.

**Organization**: One phase per user story, in priority order. Among the P2 stories the order is US4, US3, US5, as in the plan's Delivery Order: bypass requests are listed in Insights, so Insights comes first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighboring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to
- `data-model.md` → `table.field` cites the canonical definition of a field. Follow it there; constraints are not repeated here.

## Conventions for every task

- Read the `docs/` guide of each area touched before starting, as `AGENTS.md` requires.
- `services/ruleset` must not import `services/pull`, `services/release` or `services/repository`. `services/convert` must not import `services/ruleset`, because the check runner (T072) needs `services/convert`. Types that both need live in `models/ruleset`.
- UI strings go only into `options/locale/locale_en-US.json`. Tasks that edit this file are not marked [P] against each other.
- Everything is inert when `[ruleset] ENABLED = false`: no evaluation, routes return 404, `ruleset/` statuses are not reserved.
- A rule type is accepted by the API and shown in the editor only once its story is complete (registry in T023).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and hook plumbing

- [X] T001 [P] Add the `[ruleset]` settings with the names and defaults of `contracts/configuration.md` in `modules/setting/ruleset.go`, load them from `modules/setting/setting.go`, document them in `custom/conf/app.example.ini`, and unit-test defaults and the `0` = keep forever retention in `modules/setting/ruleset_test.go`
- [X] T002 [P] Add `EnvPRHeadCommitID` (`GITEA_PR_HEAD_COMMIT_ID`) to `modules/repository/env.go` and a `PullRequestHeadCommitID` field to `HookOptions` in `modules/private/hook.go`, and fill it for the pre- and post-receive hooks in `cmd/hook.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, target matching, the evaluator, and every place that calls it

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T003 Write migration 370 `AddRulesetTables` in `modelmigration/v29/v370.go` with migration-local structs for all six tables and the `notification` column, including the indexes and unique keys of `data-model.md` (sections `ruleset` through `ruleset_signed_commit`, "Changes to existing tables" and "Migration"). Register it in `modelmigration/migrations.go` and test it in `modelmigration/v29/v370_test.go`
- [X] T004 [P] Create the ruleset model with typed enums, JSON config types, `db.RegisterModel`, and find/list/count/delete queries in `models/ruleset/ruleset.go`, plus `models/ruleset/main_test.go`. Columns: `data-model.md` → `ruleset.owner_id`, `ruleset.repo_id`, `ruleset.name`, `ruleset.target`, `ruleset.enforcement`, `ruleset.config`, `ruleset.created_unix`, `ruleset.updated_unix`
- [X] T005 [P] Create the evaluation model, its typed `details` and `bypass` structures (rule result, finding, signature, unscanned file), the viewer-safe `EvaluationView` type, batch insert, mark-applied and filtered list queries in `models/ruleset/evaluation.go`. Columns: `data-model.md` → `ruleset_evaluation.push_id`, `ruleset_evaluation.repo_id`, `ruleset_evaluation.ruleset_id`, `ruleset_evaluation.ruleset_name`, `ruleset_evaluation.ruleset_owner_id`, `ruleset_evaluation.enforcement`, `ruleset_evaluation.actor_id`, `ruleset_evaluation.actor_name`, `ruleset_evaluation.actions_run_id`, `ruleset_evaluation.deploy_key_id`, `ruleset_evaluation.ref`, `ruleset_evaluation.old_commit_id`, `ruleset_evaluation.new_commit_id`, `ruleset_evaluation.pull_request_id`, `ruleset_evaluation.outcome`, `ruleset_evaluation.bypass`, `ruleset_evaluation.details`, `ruleset_evaluation.applied`, `ruleset_evaluation.incomplete`, `ruleset_evaluation.created_unix`
- [X] T006 Implement target matching per R4 (repository and ref include/exclude, `~ALL`, `~DEFAULT_BRANCH`, prefix stripping, case rules, organization plus repository rulesets of a repository) in `models/ruleset/matching.go`, with table-driven tests in `models/ruleset/matching_test.go`. Input: `data-model.md` → `ruleset.config` (`Conditions`), `ruleset.target` (depends on T004)

### Evaluator

- [X] T007 Implement the listing of commits new to a ref per R2 in `services/ruleset/commits.go`: refs from `git for-each-ref`, the quarantine environment, results shared per batch. Test it in `services/ruleset/commits_test.go`, including a commit parked on an uncovered branch and creation from the default branch (depends on T006)
- [X] T008 Implement the batch evaluator in `services/ruleset/evaluate.go` following plan.md "Evaluation of a batch" steps 1 to 3: a rule interface that later `rule_*.go` files implement, a hook for bypass-actor matching, Active before Evaluate, no early return between rulesets, 30 s deadline, unknown errors block only in Active rulesets. Treat all pushed branches as `~DEFAULT_BRANCH` for the empty-repository case in R1, and skip wikis and internal refs (depends on T005, T007)
- [X] T009 Add recording to `services/ruleset/evaluate.go` per R8: one transaction per batch, random `push_id`, refusal of Active and bypassed changes when rows cannot be written, log-and-continue for Evaluate, `incomplete` for a bypass actor after a timeout, and a function that marks rows applied. Test outcomes, independence of rulesets, timeout and write failure with fake rules in `services/ruleset/evaluate_test.go`. Outcome values: `data-model.md` → `ruleset_evaluation.outcome` (depends on T008)
- [X] T010 Add `ErrBlockedByRuleset` (carrying the result, unwrapping to `util.ErrPermissionDenied`) and the rejection text of `contracts/git-and-web.md` "Rejected push" in `services/ruleset/message.go`, with tests in `services/ruleset/message_test.go`. Leave out the "Details" line until T041 adds the page (depends on T008)

### Enforcement points

- [X] T011 Call the evaluator once per batch in `HookPreReceive`, after the per-ref loop, in `routers/private/hook_pre_receive.go`. `preReceiveBranch` returns early in several places, so the call must not be inside it. Return the text from T010 on rejection (depends on T009, T010)
- [X] T012 Mark the evaluations of landed refs as applied in `routers/private/hook_post_receive.go`, matching by repository, ref, old and new commit and actor. This must also run on the path that returns early for an initially empty repository (depends on T009)
- [X] T013 Implement `GuardRefChange` in `services/ruleset/guard.go`: evaluate and record one or more ref changes for an explicit doer outside any transaction, and return a function the caller invokes after success to mark the rows applied (depends on T009, T010)
- [X] T014 Guard `RenameBranch` (delete old name plus create new name, one batch) and `DeleteBranch` in `services/repository/branch.go`, before their database transactions. Map `ErrBlockedByRuleset` to a 403 or flash message in `routers/api/v1/repo/branch.go`, `routers/web/repo/branch.go` and `routers/web/repo/setting/protected_branch.go` (depends on T013)
- [X] T015 Give `createTag` and `CreateRelease` an explicit `doer` in `services/release/release.go` and guard tag creation (`CreateRelease`, `UpdateRelease`, `CreateNewTag`) and `DeleteReleaseByID` with `delTag`. The doer must be the acting user, not `rel.PublisherID` (R1). Update callers and error mapping in `routers/api/v1/repo/release.go`, `routers/api/v1/repo/release_tags.go`, `routers/api/v1/repo/tag.go`, `routers/web/repo/release.go` and `routers/web/repo/branch.go` (depends on T013)
- [X] T016 Implement `CheckCoverageChange` per R5 in `services/ruleset/guard.go`: repository rename, default-branch change in either direction, covered-branch rename and transfer out, each requiring an organization owner or site administrator. Test each case in `services/ruleset/guard_test.go` (depends on T006, T013)
- [X] T017 Call `CheckCoverageChange` from `ChangeRepositoryName` and `StartRepositoryTransfer` in `services/repository/transfer.go`, and from `RenameBranch` and `SetRepoDefaultBranch` (which gains a `doer`) in `services/repository/branch.go`. Make the edit handler in `routers/api/v1/repo/repo.go` use `SetRepoDefaultBranch` for non-empty repositories without recording the audit event twice. Show the refusal in `routers/web/repo/setting/default_branch.go`, `routers/web/repo/setting/setting.go` and `routers/api/v1/repo/transfer.go` (depends on T014, T016)

**Checkpoint**: All ref paths reach the evaluator. Without rulesets nothing changes (FR-049): `make test-integration#TestGit` and the branch, tag and release tests still pass

---

## Phase 3: User Story 1 - Define one policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: Owners create organization rulesets and repository admins create repository rulesets with ref and pull request rules. Active ones are enforced on every path, and nobody inside a repository can weaken an organization ruleset.

**Independent Test**: Quickstart scenarios 1 to 5. Until US4 ships, check the `evaluate-fail` result of scenario 1 in the `ruleset_evaluation` table.

### Tests for User Story 1 ⚠️

> Write these first and see them fail

- [X] T018 [P] [US1] Write `TestRulesetRefPaths` in `tests/integration/ruleset_test.go`: table-driven, one case per row of the R1 inventory (push over HTTP and SSH, contents API, web editor, merge, PR branch update, branch create/restore, fork sync, rename, delete, and tag create/delete by API, release and publishing another user's draft). Add merge cases for approval states and forced merge (scenario 3), and layering of organization ruleset, repository ruleset and branch protection (US1 acceptance 8)
- [X] T019 [P] [US1] Write `TestAPIRulesetCRUD` in `tests/integration/api_ruleset_test.go`: permissions, default enforcement, validation errors, inherited rulesets returning 403 on change, fields hidden from outsiders, the limit, and coverage-change refusals for a repository admin (scenario 4), all against `contracts/rest-api.md` "Rulesets" and "Changes to existing endpoints"

### Implementation for User Story 1

- [X] T020 [P] [US1] Implement the creation, deletion and non-fast-forward rules in `services/ruleset/rule_ref.go`, with force-push detection using the quarantine environment, and unit tests in `services/ruleset/rule_ref_test.go`. Options: `data-model.md` → `ruleset.config` (`Rules`)
- [X] T021 [P] [US1] Implement the pull request rule in `services/ruleset/rule_pull_request.go` per R1 and R3: reject every change, including creation and deletion, except a validated merge of an unmerged pull request with matching base repository and branch, and count approvals at the merged head commit. Test it in `services/ruleset/rule_pull_request_test.go` with stale, dismissed, author's own, system-user and revoked-access reviews. Options: `data-model.md` → `ruleset.config` (`Rules.PullRequest`)
- [X] T022 [P] [US1] Implement bypass matching for users, teams, repository Admin and deploy keys/tokens per R6 in `services/ruleset/bypass_actor.go`, connect it to the evaluator's hook, and record the matched entry. Test in `services/ruleset/bypass_actor_test.go` that site administrators do not match Admin. Fields: `data-model.md` → `ruleset.config` (`BypassActors`), `ruleset_evaluation.bypass`
- [X] T023 [US1] Implement create, update and delete with all validation from `data-model.md` "Validation", the per-owner limit under `globallock`, and a registry of available rule and bypass-actor types in `services/ruleset/ruleset.go`, tested in `services/ruleset/ruleset_test.go`. Fields: `data-model.md` → `ruleset.owner_id`, `ruleset.repo_id`, `ruleset.name`, `ruleset.target`, `ruleset.enforcement`, `ruleset.config` (`Conditions`, `Rules`, `BypassActors`, `ReviewerTeamIDs`) (depends on T020, T021, T022)
- [X] T024 [US1] Add the `ruleset:add`, `ruleset:update` and `ruleset:remove` audit actions of `contracts/configuration.md` in `models/audit/action.go` and `services/audit/scoped.go`, and record them from `services/ruleset/ruleset.go` (depends on T023)
- [X] T025 [US1] Apply the `data-model.md` "Lifecycle" rules: delete rulesets with their organization in `services/org/org.go`, delete rulesets and evaluations with their repository in `services/repository/delete.go`, and remove old-organization team entries from repository rulesets in `services/repository/transfer.go` (depends on T023)
- [X] T026 [P] [US1] Pass the exact merged head commit through `EnvPRHeadCommitID` in `doMergeAndPush` in `services/pull/merge.go`
- [X] T027 [US1] Add the merge pre-check per R3 to `CheckPullMergeable` in `services/pull/check.go`: run after the `db.WithTx` block returns, not skipped by `forceMerge`, skipped when marking as manually merged or scheduling an auto-merge, returning `ErrBlockedByRuleset`. Add the cached, unrecorded dry run for the pull request page to `services/ruleset/evaluate.go` (depends on T021, T022)
- [X] T028 [US1] Handle `ErrBlockedByRuleset` in the merge handlers of `routers/web/repo/pull.go` and `routers/api/v1/repo/pull.go`, recording the result once. In `services/automerge/automerge.go` keep the merge scheduled and record nothing on retries (depends on T027)
- [X] T029 [US1] List unmet Active rules in the merge box and offer no force merge past them (FR-046) in `routers/web/repo/pull_merge_box.go`, `routers/web/repo/issue_view.go`, `templates/repo/issue/view_content/pull_merge_box.tmpl` and `options/locale/locale_en-US.json` (depends on T027)
- [X] T030 [P] [US1] Define the ruleset API types of `contracts/rest-api.md` "Rulesets" in `modules/structs/ruleset.go`, with optional update fields, and convert models to and from them in `services/convert/ruleset.go`, tested in `services/convert/ruleset_test.go`. The caller says whether repository patterns and the bypass list may be included (FR-043)
- [X] T031 [US1] Implement the ruleset endpoints in `routers/api/v1/org/ruleset.go` and `routers/api/v1/repo/ruleset.go`, and register them in `routers/api/v1/api.go` with the access and scopes of `contracts/rest-api.md`. Add swagger definitions in `routers/api/v1/swagger/repo.go` and `routers/api/v1/swagger/options.go`, then run `make generate-swagger` (depends on T023, T030)
- [X] T032 [US1] Implement the list, new, edit and delete handlers shared by organizations and repositories in `routers/web/shared/ruleset/ruleset.go`, thin wrappers in `routers/web/org/setting/ruleset.go` and `routers/web/repo/setting/ruleset.go`, the form in `services/forms/ruleset_form.go`, and routes in `routers/web/web.go`. Inherited rulesets are read-only (FR-008) (depends on T023)
- [X] T033 [US1] Build the list and editor in `templates/shared/ruleset/list.tmpl` and `templates/shared/ruleset/edit.tmpl`, with page wrappers in `templates/org/settings/rulesets.tmpl` and `templates/repo/settings/rulesets.tmpl`, row handling in `web_src/js/features/ruleset.ts` (registered like its neighbors), and entries in `templates/org/settings/navbar.tmpl`, `templates/repo/settings/navbar.tmpl` and `options/locale/locale_en-US.json`. Preselect Evaluate for organizations and Active for repositories, and show deleted actors and missing reviewer teams (R16) (depends on T032)
- [X] T034 [US1] Add the read-only pages `/{owner}/{repo}/rulesets` and `/{id}` for code readers in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/view.tmpl` and `routers/web/web.go`, hiding repository patterns and bypass lists as FR-043 requires (depends on T032, T033)
- [X] T035 [US1] Write the e2e test "create and activate an organization ruleset" in `tests/e2e/ruleset.test.ts` (depends on T033)

**Checkpoint**: T018, T019 and T035 pass. The MVP can be used and demonstrated

---

## Phase 4: User Story 2 - Stop credentials at push time (Priority: P1)

**Goal**: Pushes that add credentials are refused before the ref moves. The contributor sees type, file, line, commit and a masked preview on a restricted page, and the value is kept nowhere.

**Independent Test**: Quickstart scenarios 6 to 9.

### Tests for User Story 2 ⚠️

- [X] T036 [P] [US2] Write `TestRulesetPushProtection` in `tests/integration/ruleset_push_protection_test.go`: add-then-remove, a `.gitattributes` with `-diff`, parked commits, a targeted tag, merge commits, a custom pattern, 404 on the blocked page for outsiders, and the leak search of scenario 7 over database, logs, mails and API responses

### Implementation for User Story 2

- [X] T037 [P] [US2] Create the 40 built-in patterns (every category in FR-017, context-bound, full private key blocks) in `modules/secretscan/patterns.go`, with one matching and one near-miss sample per type in `modules/secretscan/patterns_test.go`. Assemble samples at run time so that the test file contains no complete credential
- [X] T038 [US2] Implement scanning, custom-pattern validation, masking and the keyed fingerprint per R10 in `modules/secretscan/scan.go`, tested in `modules/secretscan/scan_test.go`. The raw match must never leave the package, including through errors. Custom pattern limits: `data-model.md` → `ruleset.config` (`Rules.PushProtection.CustomPatterns`); output: the Finding definition of `data-model.md` → `ruleset_evaluation.details` (depends on T037)
- [X] T039 [US2] Implement the push protection rule in `services/ruleset/rule_push_protection.go` following the four steps of R10, with each blob scanned once per batch, unscanned files recorded, and paths and refs that match a pattern redacted. Validate custom patterns and register the rule type in `services/ruleset/ruleset.go`, and honor `DEFAULT_SECRET_PATTERNS`. Test in `services/ruleset/rule_push_protection_test.go` (depends on T038)
- [X] T040 [US2] Implement the only reader of evaluation details in `services/ruleset/view.go`, producing `EvaluationView` for a viewer per the "Visibility" table of `data-model.md`. Test every viewer class and that fingerprints never appear in `services/ruleset/view_test.go`. Source: `data-model.md` → `ruleset_evaluation.details`, `ruleset_evaluation.bypass`
- [X] T041 [US2] Add the blocked push page `/{owner}/{repo}/rulesets/blocked/{push_id}` in `routers/web/repo/ruleset_blocked.go`, `templates/repo/ruleset/blocked.tmpl`, `routers/web/web.go` and `options/locale/locale_en-US.json`, restricted to the audience of FR-021. Add the finding lines (at most 10) and the "Details" link in `services/ruleset/message.go`, and the link after a refused merge in `routers/web/repo/pull.go` (depends on T039, T040)
- [X] T042 [US2] Add push protection with custom pattern rows to `templates/shared/ruleset/edit.tmpl`, `web_src/js/features/ruleset.ts`, `services/forms/ruleset_form.go`, `routers/web/shared/ruleset/ruleset.go` and `options/locale/locale_en-US.json`, and the `push_protection` rule to `modules/structs/ruleset.go` and `services/convert/ruleset.go`. Run `make generate-swagger` (depends on T039)

**Checkpoint**: T036 passes. Both P1 stories work

---

## Phase 5: User Story 4 - See every evaluation and exception (Priority: P2)

**Goal**: Readers see each evaluation of a repository, and organization members see those of all repositories they can read, with filters.

**Independent Test**: Produce one evaluation of each outcome and compare filtering, content and visibility per viewer class. Quickstart scenarios 1 and 8.

### Tests for User Story 4 ⚠️

- [X] T043 [P] [US4] Write `TestRulesetInsights` in `tests/integration/ruleset_insights_test.go`: each outcome, every filter, web and API visibility for anonymous, reader, writer and organization member, organization results limited to readable repositories, and rows that outlive their ruleset

### Implementation for User Story 4

- [X] T044 [US4] Add the repository Insights list and detail pages in `routers/web/repo/ruleset_insights.go`, `templates/shared/ruleset/insights.tmpl`, `templates/repo/ruleset/insights.tmpl`, `templates/repo/ruleset/insight.tmpl` and `routers/web/web.go`, linked from `templates/repo/navbar.tmpl`, with strings in `options/locale/locale_en-US.json`. Show matched bypass entries, "not applied", incomplete and not-scanned states, and read only through `services/ruleset/view.go`
- [X] T045 [US4] Add the organization Insights page for members in `routers/web/org/ruleset_insights.go`, `templates/org/ruleset/insights.tmpl` and `routers/web/web.go`, linked from `templates/org/menu.tmpl`. Filter by readable repositories in the query in `models/ruleset/evaluation.go`, so that pagination and totals reveal nothing else (depends on T044)
- [X] T046 [P] [US4] Add the `rule-suites` endpoints of `contracts/rest-api.md` "Rule Insights" in `routers/api/v1/repo/ruleset_insights.go` and `routers/api/v1/org/ruleset_insights.go`, with types in `modules/structs/ruleset.go`, conversion in `services/convert/ruleset.go` and swagger definitions. Register them in `routers/api/v1/api.go` before `/rulesets/{id}`, then run `make generate-swagger`
- [X] T047 [US4] Implement retention in `services/ruleset/cleanup.go` with a test in `services/ruleset/cleanup_test.go`, register the daily task `cleanup_rulesets` in `services/cron/tasks_basic.go`, and add it to `custom/conf/app.example.ini` and `options/locale/locale_en-US.json`. Retention: `data-model.md` → `ruleset_evaluation.created_unix`
- [X] T048 [US4] Add the evaluation and push protection counters of `contracts/configuration.md` "Metrics" in `modules/metrics/ruleset.go`, register them next to the existing collector in `routers/web/web.go`, and count in `services/ruleset/evaluate.go`

**Checkpoint**: T043 passes. Owners can move from Evaluate to Active based on evidence

---

## Phase 6: User Story 3 - Ask for and grant a one-off exception (Priority: P2)

**Goal**: A blocked contributor asks, a reviewer other than the requester decides, and the approval admits exactly what was reviewed for 24 hours, even after a rebase.

**Independent Test**: Quickstart scenarios 10 and 11.

### Tests for User Story 3 ⚠️

- [X] T049 [P] [US3] Write `TestRulesetBypassRequest` in `tests/integration/ruleset_bypass_test.go`: creation by page, API and push option, rebase after approval, an added credential, single use across a refused batch, self-approval, concurrent decisions, concurrent pushes, expiry, lost write access, a ruleset tightened after approval, and mail content without preview

### Implementation for User Story 3

- [X] T050 [P] [US3] Create the bypass request model in `models/ruleset/bypass_request.go`, with conditional updates for decide, reserve, release and use per R9 and expiry computed on read, tested in `models/ruleset/bypass_request_test.go`. Columns: `data-model.md` → `ruleset_bypass_request.evaluation_id`, `ruleset_bypass_request.ruleset_id`, `ruleset_bypass_request.repo_id`, `ruleset_bypass_request.ref`, `ruleset_bypass_request.requester_id`, `ruleset_bypass_request.reason`, `ruleset_bypass_request.items`, `ruleset_bypass_request.status`, `ruleset_bypass_request.decider_id`, `ruleset_bypass_request.decided_unix`, `ruleset_bypass_request.comment`, `ruleset_bypass_request.reserved_push_id`, `ruleset_bypass_request.reserved_commit_id`, `ruleset_bypass_request.reserved_unix`, `ruleset_bypass_request.used_unix`, `ruleset_bypass_request.created_unix`
- [X] T051 [US3] Implement request creation and decision in `services/ruleset/bypass_request.go`: all creation conditions of `data-model.md` "`ruleset_bypass_request`" under `globallock`, the decider checks of R9 at decision time, and refusal of reasons or comments containing a credential. Test it in `services/ruleset/bypass_request_test.go`. Fields: `data-model.md` → `ruleset_bypass_request.reason`, `ruleset_bypass_request.items`, `ruleset_bypass_request.status` (depends on T050)
- [X] T052 [US3] Subtract approved items and reserve single-use approvals in `services/ruleset/evaluate.go` (plan.md evaluation steps 3 and 4), recording the approval ID in `data-model.md` → `ruleset_evaluation.bypass`. Mark approvals used in `routers/private/hook_post_receive.go` and in the success function of `services/ruleset/guard.go`, and resolve reservations older than 10 minutes by looking at the ref. Extend `services/ruleset/evaluate_test.go` with coverage and reservation cases (depends on T051)
- [X] T053 [US3] Add the `ruleset.bypass-reason` push option in `modules/private/pushoptions.go` and create requests after a rejection in `routers/private/hook_pre_receive.go`, printing links or the reason per `contracts/git-and-web.md` "Push option" (depends on T051)
- [X] T054 [US3] Close pending and approved requests when their ruleset is deleted in `services/ruleset/ruleset.go` and when the repository leaves the organization in `services/repository/transfer.go`, delete them with the repository in `services/repository/delete.go`, and store expired states and keep evaluations of open requests in `services/ruleset/cleanup.go`. Status values: `data-model.md` → `ruleset_bypass_request.status` (depends on T050)
- [X] T055 [US3] Add "bypass requested" and "bypass decided" to `services/notify/notifier.go`, `services/notify/null.go` and `services/notify/notify.go`, and call them from `services/ruleset/bypass_request.go`. Recipients follow R14 (depends on T051)
- [X] T056 [US3] Add the notification source and link in `models/activities/notification.go` and `models/activities/notification_list.go`, create notifications in `services/uinotification/notify.go`, and show them in `templates/user/notification/notification_div.tmpl`, `services/convert/notification.go` and `routers/api/v1/notify/notifications.go`. Column and source: `data-model.md` → `notification.ruleset_bypass_request_id` (depends on T055)
- [X] T057 [P] [US3] Send both emails from `services/mailer/mail_ruleset.go` and `services/mailer/notify.go` with `templates/mail/repo/ruleset_bypass.tmpl` and its `ruleset_bypass.devtest.yml`. Include repository, branch, rule, location, reason and link, never the preview, and add strings to `options/locale/locale_en-US.json` (depends on T055)
- [X] T058 [US3] Add the bypass request endpoints of `contracts/rest-api.md` "Bypass requests" in `routers/api/v1/repo/ruleset_bypass.go` and `routers/api/v1/org/ruleset_bypass.go`, with types in `modules/structs/ruleset.go`, conversion in `services/convert/ruleset.go`, routes before `/rulesets/{id}` in `routers/api/v1/api.go` and swagger definitions. Run `make generate-swagger` (depends on T051)
- [X] T059 [US3] Add the request form to `templates/repo/ruleset/blocked.tmpl`, the request page with approve and deny in `routers/web/repo/ruleset_bypass.go` and `templates/repo/ruleset/bypass_request.tmpl`, request lists to both Insights views in `templates/shared/ruleset/insights.tmpl`, routes in `routers/web/web.go` and strings in `options/locale/locale_en-US.json`. Findings go through `services/ruleset/view.go` (depends on T051, T044, T045)
- [X] T060 [US3] Add the bypass approve/deny audit actions in `models/audit/action.go` and the request counter and decision histogram in `modules/metrics/ruleset.go`, and record both from `services/ruleset/bypass_request.go` (depends on T051, T048)
- [X] T061 [US3] Add the e2e test "request and approve a bypass" to `tests/e2e/ruleset.test.ts` (depends on T059)

**Checkpoint**: T049 and T061 pass

---

## Phase 7: User Story 5 - Require verified signatures without email false blocks (Priority: P2)

**Goal**: Commits signed by a registered key of someone with a stake in the repository pass whatever their unknown email. Impersonation is refused, and the signer is recorded.

**Independent Test**: Quickstart scenario 12.

### Tests for User Story 5 ⚠️

- [X] T062 [P] [US5] Write `TestRulesetSignatures` in `tests/integration/ruleset_signature_test.go`: scenario 12, a fork author's own signed commits merged by pull request, instance-signed web edits and merges with the strict option on and off, and "signed by A, author B" in Insights

### Implementation for User Story 5

- [X] T063 [P] [US5] Implement `VerifyCommitSigner` per R11 in `services/asymkey/commit_signer.go`, starting from the key and returning a distinct reason per failed FR-014 condition. Leave existing verification unchanged. Test SSH, GPG and instance keys and every reason in `services/asymkey/commit_signer_test.go`
- [X] T064 [P] [US5] Create the signer record model in `models/ruleset/signed_commit.go`. Columns: `data-model.md` → `ruleset_signed_commit.repo_id`, `ruleset_signed_commit.commit_id`, `ruleset_signed_commit.user_id`, `ruleset_signed_commit.created_unix`
- [X] T065 [US5] Record the acting account for every instance-signed commit before it is pushed, in `CommitTree` in `services/repository/files/temp_repo.go` and for merge, squash and every rebased commit in `services/pull/merge.go`, and delete the rows with the repository in `services/repository/delete.go` (depends on T064)
- [X] T066 [US5] Implement the signature rule with the strict option in `services/ruleset/rule_signatures.go`, allowing the author of the pull request being merged as signer, and register it in `services/ruleset/ruleset.go`. Test it in `services/ruleset/rule_signatures_test.go`. Option: `data-model.md` → `ruleset.config` (`Rules.Signatures`); output: the Signature definition of `data-model.md` → `ruleset_evaluation.details` (depends on T063, T065)
- [X] T067 [US5] Expose the rule and its results: editor in `templates/shared/ruleset/edit.tmpl` and `services/forms/ruleset_form.go`, API in `modules/structs/ruleset.go` and `services/convert/ruleset.go`, failed condition in `services/ruleset/message.go`, and signer next to the unverified author and committer in `templates/repo/ruleset/insight.tmpl`, with strings in `options/locale/locale_en-US.json`. State in the editor that strict mode refuses squash and rebase of others' pull requests. Run `make generate-swagger` (depends on T066)

**Checkpoint**: T062 passes

---

## Phase 8: User Story 6 - Require status and external checks (Priority: P3)

**Goal**: Rulesets require named commit statuses and external checks that cannot be forged or used to reach denied addresses.

**Independent Test**: Quickstart scenarios 14 and 15 with a local check service.

### Tests for User Story 6 ⚠️

- [X] T068 [P] [US6] Write `TestRulesetExternalChecks` in `tests/integration/ruleset_check_test.go` against an `httptest` server: scenarios 14 and 15, signature and payload per `contracts/external-check.md`, same-named repository and organization checks, excerpt visibility, re-run, secret never returned, and test-connection rate limit

### Implementation for User Story 6

- [X] T069 [P] [US6] Create the check and check run models in `models/ruleset/check.go`, with lease, schedule and re-run queries tested in `models/ruleset/check_test.go`. Columns: `data-model.md` → `ruleset_check.owner_id`, `ruleset_check.repo_id`, `ruleset_check.name`, `ruleset_check.lower_name`, `ruleset_check.url`, `ruleset_check.secret_encrypted`, `ruleset_check.timeout_seconds`, `ruleset_check.created_unix`, `ruleset_check.updated_unix`, `ruleset_check_run.check_id`, `ruleset_check_run.repo_id`, `ruleset_check_run.commit_id`, `ruleset_check_run.target_ref`, `ruleset_check_run.payload`, `ruleset_check_run.state`, `ruleset_check_run.description`, `ruleset_check_run.target_url`, `ruleset_check_run.failure_reason`, `ruleset_check_run.response_excerpt`, `ruleset_check_run.attempts`, `ruleset_check_run.next_attempt_unix`, `ruleset_check_run.lease_until_unix`, `ruleset_check_run.started_unix`, `ruleset_check_run.finished_unix`
- [X] T070 [P] [US6] Add the reserved prefix constant in `modules/commitstatus/commit_status.go`, and refuse such contexts in `NewCommitStatus` in `models/git/commit_status.go` unless an internal option is set (R12). Pass that option through a separate function in `services/repository/commitstatus/commitstatus.go`, return 422 in `routers/api/v1/repo/status.go`, and let a run whose status is refused continue in `services/actions/commit_status.go`
- [X] T071 [US6] Implement check management in `services/ruleset/check.go`: validation including `CheckHostIPs`, encrypted secrets, 409 when in use, and **Test connection** limited to 6 per minute and 4 KB, tested in `services/ruleset/check_test.go`. Delete checks and runs with their owner in `services/org/org.go` and `services/repository/delete.go`. Fields: `data-model.md` → `ruleset_check.name`, `ruleset_check.url`, `ruleset_check.secret_encrypted`, `ruleset_check.timeout_seconds` (depends on T069)
- [X] T072 [US6] Implement delivery in `services/ruleset/check_runner.go` per R13 and `contracts/external-check.md`: the `ruleset_check` queue, leases, webhook egress policy, manual redirects, retries, polling, and startup in `routers/init.go`. Save the run before publishing `ruleset/<name>`, because the status can trigger an auto-merge. Test redirects, denied addresses, retries and body limits in `services/ruleset/check_runner_test.go`. Limits: `data-model.md` → `ruleset_check_run.state`, `ruleset_check_run.description`, `ruleset_check_run.target_url`, `ruleset_check_run.failure_reason`, `ruleset_check_run.response_excerpt` (depends on T070, T071)
- [X] T073 [US6] Trigger runs for opened, synchronized and retargeted pull requests in `services/ruleset/notifier.go`, for accepted pushes in `routers/private/hook_post_receive.go`, after guarded ref changes in `services/ruleset/guard.go`, and for missing runs after a rejected push or on a pull request page per R13 (depends on T072)
- [X] T074 [US6] Implement the status check rule per R12 in `services/ruleset/rule_status_checks.go`, reading external results only from the run of the exact check, commit and target ref, and register it in `services/ruleset/ruleset.go`. Test it in `services/ruleset/rule_status_checks_test.go`. Options: `data-model.md` → `ruleset.config` (`Rules.StatusChecks`) (depends on T069)
- [X] T075 [US6] Add the endpoints of `contracts/rest-api.md` "External checks" in `routers/api/v1/org/ruleset_check.go` and `routers/api/v1/repo/ruleset_check.go`, the `required_status_checks` rule and check types in `modules/structs/ruleset.go` and `services/convert/ruleset.go`, routes in `routers/api/v1/api.go` and swagger definitions. Run `make generate-swagger` (depends on T071, T072, T074)
- [X] T076 [US6] Add the check management pages in `routers/web/shared/ruleset/check.go`, `templates/shared/ruleset/checks.tmpl`, `routers/web/web.go` and both settings navbars, the rule in `templates/shared/ruleset/edit.tmpl`, `services/forms/ruleset_form.go` and `web_src/js/features/ruleset.ts`, and the generic reason, managers-only excerpt and re-run button in `templates/repo/issue/view_content/pull_merge_box.tmpl` and `templates/repo/ruleset/insight.tmpl`, with strings in `options/locale/locale_en-US.json` (depends on T071, T072, T074)
- [X] T077 [US6] Add the check audit actions in `models/audit/action.go` and `services/audit/scoped.go`, recorded in `services/ruleset/check.go`, and the check histogram in `modules/metrics/ruleset.go`, observed in `services/ruleset/check_runner.go` (depends on T072)

**Checkpoint**: T068 passes

---

## Phase 9: User Story 7 - Keep release automation running (Priority: P3)

**Goal**: A named workflow running reviewed code can push past a ruleset, and no contributor can borrow that exception.

**Independent Test**: Quickstart scenario 13.

### Tests for User Story 7 ⚠️

- [X] T078 [P] [US7] Write `TestRulesetActionsBypass` in `tests/integration/ruleset_actions_test.go`: scenario 13, plus a `workflow_run` originating from a pull request, a scoped workflow and a workflow of another repository

### Implementation for User Story 7

- [X] T079 [US7] Implement workflow matching with every R7 condition in `services/ruleset/bypass_workflow.go`, call it from `services/ruleset/bypass_actor.go`, and register the actor type in `services/ruleset/ruleset.go`. Test each condition alone and the qualifying-branch rules for both ruleset kinds in `services/ruleset/bypass_workflow_test.go`. Fields: `data-model.md` → `ruleset.config` (`BypassActors.Workflows`), `ruleset_evaluation.actions_run_id`
- [X] T080 [US7] Add workflow entries to `templates/shared/ruleset/edit.tmpl`, `web_src/js/features/ruleset.ts`, `services/forms/ruleset_form.go`, `modules/structs/ruleset.go` and `services/convert/ruleset.go`, warn when no branch qualifies or the qualifying rule needs 0 approvals, and show "bypassed by Gitea Actions (file)" with a link to the run in `templates/shared/ruleset/insights.tmpl` and `templates/repo/ruleset/insight.tmpl`, with strings in `options/locale/locale_en-US.json`. Run `make generate-swagger` (depends on T079)

**Checkpoint**: T078 passes. All stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T081 Try to land a violating change against an Active organization ruleset as repository admin and as contributor through every row of the R1 inventory and every call site of R5 (SC-002), and add any uncovered path to `tests/integration/ruleset_test.go`
- [X] T082 Repeat the leak search with all stories enabled (requests, notifications, mails, audit events, metrics, check payloads) and extend `tests/integration/ruleset_push_protection_test.go` where a surface is missing (SC-003, FR-019)
- [X] T083 Measure SC-007 as described in `specs/001-org-rulesets/quickstart.md` "Performance" and optimize `services/ruleset/commits.go` and `services/ruleset/rule_push_protection.go` if the limit is exceeded
- [X] T084 Run `make test-migration`, and run the ruleset integration tests on PostgreSQL, MySQL and MSSQL, checking the index lengths and conditional updates of `models/ruleset/`
- [X] T085 Walk through all 16 scenarios of `specs/001-org-rulesets/quickstart.md`, including scenario 16 (upgrade without rulesets), and fix deviations
- [X] T086 Run `make fmt lint-go lint-js lint-css lint-templates generate-swagger swagger-validate` and fix the cause of every finding in the files changed by this feature, including the generated `templates/swagger/v1-swagger.generated.json`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─> Foundational ─> US1 ─> US2 ─> US4 ─> US3 ─┐
                                        ├────> US5 ─┼─> Polish
                                        ├────> US6 ─┤
                                        └────> US7 ─┘
```

- **Setup and Foundational** block everything.
- **US1** needs only the foundation.
- **US2** needs US1 to create rulesets (T023, T031 to T033). T037, then T038, need nothing else and can start at any time.
- **US4** needs `services/ruleset/view.go` from US2 (T040).
- **US3** needs findings and the blocked page (US2) and the Insights views (US4).
- **US5, US6 and US7** need US1 and show their results in US4's views. Without US4 their enforcement still works. They do not depend on US3 or on each other.

### Within a story

Integration tests first, then models, services, API and web. A story is finished when its checkpoint passes.

### Requirement coverage

| Phase | Requirements |
|---|---|
| Setup, Foundational | FR-003 to FR-005, FR-007, FR-009, FR-010, FR-041, FR-048, FR-049 |
| US1 | FR-001, FR-002, FR-006, FR-008, FR-011, FR-012, FR-023, FR-024, FR-043, FR-046, FR-047, FR-050 |
| US2 | FR-017 to FR-022 |
| US4 | FR-042, FR-044, FR-045, FR-051 |
| US3 | FR-026 to FR-030, FR-042 (requests), FR-047, FR-050, FR-051 |
| US5 | FR-014 to FR-016, FR-041 (signatures) |
| US6 | FR-013, FR-031 to FR-040, FR-047, FR-050, FR-051 |
| US7 | FR-023 (workflows), FR-025 |

---

## Parallel Examples

```bash
# Setup:       T001, T002
# Foundation:  T004, T005                    after T003
# US1:         T018, T019                    tests
#              T020, T021, T022, T026, T030  rules, bypass actors, merge commit, API types
# US2:         T036, T037                    test, patterns
# US4:         T043; T046                     alongside T044
# US3:         T049, T050                    then T057 alongside T056
# US5:         T062, T063, T064
# US6:         T068, T069, T070
# US7:         T078                          alongside T079
# Stories:     US3, US5, US6, US7            after US4
```

US3, US5, US6 and US7 all edit the editor template, `ruleset.ts`, the API types and the locale file. Separate developers should expect small merge conflicts there and regenerate swagger after merging.

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational (T001 to T017).
2. Complete US1 (T018 to T035).
3. **Stop and validate**: quickstart scenarios 1 to 5 and 16.

US1 alone is a usable MVP. US2 is also P1, so the first public release should contain both.

### Incremental delivery

Each phase suits a separate pull request and leaves the product working: foundation → US1 → US2 → US4 → US3 → US5 → US6 → US7. If a release is cut in between, unfinished rule types are not offered, because they are not yet in the registry.

---

## Notes

- Commit after each task or logical group, following the commit and trailer rules in `AGENTS.md`.
- `app.example.ini` changes (T001, T047) need a companion pull request in the separate documentation repository. User documentation, including how to recreate branch protection as rulesets through the API, belongs there too. Neither is a task here.
- UI pull requests need before/after screenshots.
- The deviations from the PRD in spec.md and the interpretations at the end of research.md are still unconfirmed by the product owner. The tasks implement them as written.
- US2 to US7 extend files created in US1 (editor, API types, registry). Do not create parallel versions.
