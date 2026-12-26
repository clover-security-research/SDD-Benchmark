---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing, Risks) and quickstart.md (Automated tests) name the unit, integration, migration and e2e tests this feature must add. Per `AGENTS.md` they are the fewest and fastest that cover the behaviour: one test file per story and layer, unit tests where logic is isolated.

**Organization**: Tasks are grouped by user story. Stories of equal priority follow the delivery order of plan.md (US3 → US6 → US4 → US5, then US8 → US7 → US9).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Go monolith, paths relative to the repository root: `models/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/js/`, `options/locale/`, `tests/integration/`, `tests/e2e/`
- New packages: `models/ruleset/`, `modules/secretscan/`, `services/ruleset/`, `routers/web/shared/ruleset/`
- Field constraints are defined once in [data-model.md](data-model.md); tasks cite them as `entity.field` and do not repeat them
- `R1`–`R16` refer to sections of [research.md](research.md); "design note N" to plan.md
- Every task that edits `.go` files ends with `make fmt`; every user-facing string goes to `options/locale/locale_en-US.json` only

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and conventions every later task relies on

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` and run `make help`, as `AGENTS.md` requires before touching Go, templates, TS, tests, config options and migrations
- [X] T002 Create the `[rulesets]` settings struct with the five keys and defaults of data-model.md "Settings" and R13 in `modules/setting/ruleset.go`, and load it from `loadCommonSettingsFrom` in `modules/setting/setting.go`
- [X] T003 [P] Document the `[rulesets]` section and its five keys in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the ruleset and evaluation models, the evaluation engine and its call sites. Every story plugs rules, pages or records into these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Write migration 370 in `modelmigration/v29/v370.go` creating every table of data-model.md (`ruleset`, `ruleset_bypass_actor`, `ruleset_bypass_reviewer`, `ruleset_evaluation`, `ruleset_finding`, `ruleset_bypass_request`, `ruleset_external_check`, `ruleset_check_run`) with the column types, lengths, indexes and unique constraints given there for each field, plus the column data-model.md `notification.bypass_request_id`; register it in `modelmigration/migrations.go`
- [X] T005 Add the migration test `modelmigration/v29/v370_test.go` asserting the tables, the unique indexes (data-model.md `ruleset.lower_name`, `ruleset_bypass_actor.ruleset_id`, `ruleset_bypass_reviewer.ruleset_id`, `ruleset_external_check.name`) and the new notification column exist; verify with `make test-migration`
- [X] T006 [P] Declare the `Ruleset` model, its rule and parameter types and enum constants in `models/ruleset/ruleset.go` per data-model.md `ruleset.id`, `ruleset.owner_id`, `ruleset.repo_id`, `ruleset.name`, `ruleset.lower_name`, `ruleset.target`, `ruleset.enforcement`, `ruleset.repo_include`, `ruleset.repo_exclude`, `ruleset.ref_include`, `ruleset.ref_exclude`, `ruleset.rules`, `ruleset.creator_id`, `ruleset.created_unix`, `ruleset.updated_unix`, with get, list-by-owner, list-by-repo, insert, update and delete functions (list queries ordered by `id`)
- [X] T007 [P] Declare the insert-only `Evaluation` model in `models/ruleset/evaluation.go` per data-model.md `ruleset_evaluation.id`, `ruleset_evaluation.repo_id`, `ruleset_evaluation.ruleset_id`, `ruleset_evaluation.ruleset_name`, `ruleset_evaluation.ruleset_source`, `ruleset_evaluation.enforcement`, `ruleset_evaluation.actor_id`, `ruleset_evaluation.actor_detail`, `ruleset_evaluation.ref_name`, `ruleset_evaluation.old_commit_id`, `ruleset_evaluation.new_commit_id`, `ruleset_evaluation.pull_request_id`, `ruleset_evaluation.outcome`, `ruleset_evaluation.bypass_actor_type`, `ruleset_evaluation.bypass_actor_id`, `ruleset_evaluation.bypass_request_id`, `ruleset_evaluation.request_id`, `ruleset_evaluation.rule_results`, `ruleset_evaluation.created_unix`; expose batch insert and get-by-id only, no update or delete
- [X] T008 [P] Implement the target matcher in `models/ruleset/matcher.go` per R11: `~DEFAULT_BRANCH` and `~ALL` before globbing, `modules/glob`, exclude over include, refs case-sensitive, repository names case-insensitive, over data-model.md `ruleset.ref_include`, `ruleset.ref_exclude`, `ruleset.repo_include`, `ruleset.repo_exclude`
- [X] T009 Implement `Ruleset.Validate` in `models/ruleset/ruleset.go` for the rules of data-model.md "ruleset → Validation" that concern `ruleset.owner_id`, `ruleset.repo_id`, `ruleset.name`, `ruleset.lower_name`, `ruleset.target`, `ruleset.enforcement`, `ruleset.repo_include`, `ruleset.repo_exclude`, `ruleset.ref_include`, `ruleset.ref_exclude` and the one-rule-per-type and tag-target limits of `ruleset.rules`; rule-parameter checks are added by the story that adds the rule (depends on T006, T008)
- [X] T010 Add `models/ruleset/main_test.go` and `models/ruleset/ruleset_test.go` with `TestRulesetMatcher` and `TestRulesetValidate` covering the matcher cases and validation limits listed for `models/ruleset` in quickstart.md
- [X] T011 [P] Implement the viewer-level helper of R12 (read, party, repository admin, manager) for a ruleset and an evaluation in `services/ruleset/permission.go`; site administrators count as managers
- [X] T012 [P] Implement the new-commit listing of R2 (`rev-list <new> --not --all` for created refs, two-dot range otherwise, run with the quarantine environment) in `services/ruleset/commits.go`
- [X] T013 Implement loading of applicable rulesets per design note 3 (repository rulesets by `repo_id`, organization rulesets by the repository's current owner filtered through the matcher, `disabled` skipped, loaded once per batch) in `services/ruleset/applicable.go` (depends on T006, T008)
- [X] T014 Implement the engine in `services/ruleset/evaluate.go` per design notes 1, 4, 5, 6 and 13 and R14: one exported function taking repository, doer, ref, old and new commit, optional pull request id and git environment; a rule interface with a registry; outcome per ruleset stored as data-model.md `ruleset_evaluation.outcome` with `ruleset_evaluation.rule_results`; all records of a batch inserted before returning; 60 s deadline and any error yield `evaluation_incomplete` (reject for Active, record only for Evaluate); immediate return when `[rulesets] ENABLED` is false or no ruleset applies; a typed rejection error carrying ruleset, rule and evaluation id (depends on T007, T012, T013)
- [X] T015 [P] Implement the rejection text builder in `services/ruleset/message.go` per contracts/git-push.md: one block per blocking ruleset, the per-rule line table, at most 10 entries per rule then a count, nothing printed for Evaluate mode
- [X] T016 Call the engine from `preReceiveBranch` and `preReceiveTag` in `routers/private/hook_pre_receive.go` after the existing permission, branch protection and protected tag checks, passing `ctx.env` and `PullRequestID`, and write the T015 text on rejection (R1 entry point 1)
- [X] T017 [P] Call the engine from `DeleteBranch` and `RenameBranch` (deletion of the old name plus creation of the new one) in `services/repository/branch.go` next to the existing `CanDeleteBranch` checks (R1 entry point 2)
- [X] T018 [P] Call the engine from `createTag` and `DeleteReleaseByID` in `services/release/release.go` next to the existing tag permission checks (R1 entry point 2)
- [X] T019 Map the engine's rejection error to `403` naming ruleset and rule in `routers/api/v1/repo/branch.go`, `routers/api/v1/repo/tag.go`, `routers/api/v1/repo/release.go`, `routers/api/v1/repo/file.go` and `routers/api/v1/repo/pull.go`, and to a flash error in `routers/web/repo/branch.go` and `routers/web/repo/release.go`, the same way each reports branch protection today (contracts/rest-api.md "Changed existing endpoint")
- [X] T020 Add the `rulesetsEnabled` middleware (404 when `[rulesets] ENABLED` is false) and the empty route groups of contracts/web-ui.md and contracts/rest-api.md in `routers/web/web.go` and `routers/api/v1/api.go`
- [X] T021 [P] Delete all rows of the `models/ruleset` tables carrying the repository's `repo_id` in `DeleteRepositoryDirectly` in `services/repository/delete.go` (data-model.md "Retention and deletion")
- [X] T022 Add `services/ruleset/main_test.go` and `services/ruleset/evaluate_test.go` with `TestEvaluateEngine`: no rulesets changes nothing (FR-054), a rule error rejects for Active and not for Evaluate, Disabled is not evaluated, the feature switch short-circuits, one record per applicable ruleset

**Checkpoint**: The engine runs on every ref change and records evaluations; no rule exists yet, so behaviour is unchanged

---

## Phase 3: User Story 1 - One policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates a ruleset (deletion, force push, creation, pull request rules) that is enforced in every targeted repository, shown there as inherited and read-only, and applied together with branch protection.

**Independent Test**: Create an organization ruleset targeting two of three repositories, attempt a force push and a direct push to the default branch in each, and confirm only the two targeted repositories reject them and list the ruleset as inherited and read-only.

### Tests for User Story 1

> Write these first and see them fail before the implementation tasks

- [X] T023 [P] [US1] Add `TestEvaluateRefRules` and `TestEvaluatePullRequestRule` (pass and fail of deletion, non-fast-forward incl. tag re-pointing, creation, pull request with and without enough approvals) in `services/ruleset/rules_test.go`
- [X] T024 [P] [US1] Add `TestRulesetOrg` in `tests/integration/ruleset_org_test.go` covering acceptance scenarios 1–7 of US1: every ref-changing path of R1 is evaluated (push over HTTP and SSH, web editor, file API, merge, branch and tag create and delete through UI and API), Evaluate records `evaluate_fail` without blocking, ruleset and branch protection both apply, organization ruleset API needs org ownership, a repository admin gets the inherited ruleset read-only without repository patterns
- [X] T025 [P] [US1] Add the e2e test "create an organization ruleset from the form" (enforcement preselected as Evaluate, ruleset listed as inherited in a targeted repository) in `tests/e2e/ruleset.test.ts`

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement the `deletion`, `non_fast_forward` and `creation` rules of data-model.md `ruleset.rules` in `services/ruleset/rules_ref.go` and register them with the engine (FR-012)
- [X] T027 [P] [US1] Implement the `pull_request` rule per R9 (no `PullRequestID` fails; otherwise the pull request must target this repository and branch and reach data-model.md `ruleset.rules` `pull_request.required_approving_review_count` using the approval query branch protection uses) in `services/ruleset/rules_pull_request.go`, register it, and validate that parameter in `Ruleset.Validate` in `models/ruleset/ruleset.go`
- [X] T028 [US1] Implement create, update and delete of organization rulesets in `services/ruleset/ruleset.go`: owner must be an organization, `Ruleset.Validate`, default per data-model.md `ruleset.enforcement` for organization rulesets, unique data-model.md `ruleset.lower_name` reported as a field error
- [X] T029 [P] [US1] Add the API structs `Ruleset`, `RulesetConditions`, `RulesetRule`, `CreateRulesetOption`, `EditRulesetOption` and `RuleDetail` in `modules/structs/ruleset.go` per contracts/rest-api.md "Ruleset"
- [X] T030 [US1] Implement model → API conversion taking the viewer level of T011 in `services/convert/ruleset.go`, applying the "Field visibility in responses" table of contracts/rest-api.md (depends on T029)
- [X] T031 [US1] Implement `GET/POST /orgs/{org}/rulesets` and `GET/PATCH/DELETE /orgs/{org}/rulesets/{ruleset_id}` in `routers/api/v1/org/ruleset.go` with swagger comments, `reqOrgOwnership()` routes in `routers/api/v1/api.go`, options and responses registered in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/ruleset.go`
- [X] T032 [US1] Implement `GET /repos/{owner}/{repo}/rulesets` (`includes_parents`), `GET /repos/{owner}/{repo}/rulesets/{ruleset_id}` and `GET /repos/{owner}/{repo}/rules/branches/{branch}` in `routers/api/v1/repo/ruleset.go` with routes in `routers/api/v1/api.go`
- [X] T033 [P] [US1] Add the ruleset web form (name, target, enforcement, repository and ref pattern lists, the four rules of this story) in `services/forms/ruleset_form.go`
- [X] T034 [US1] Implement the shared list, new, edit and delete handlers, parameterised by owner scope and returning field errors from T028, in `routers/web/shared/ruleset/ruleset.go`
- [X] T035 [US1] Add the organization settings handlers in `routers/web/org/setting/ruleset.go` and the `/org/{org}/settings/rulesets` routes of contracts/web-ui.md in `routers/web/web.go`
- [X] T036 [P] [US1] Create `templates/shared/ruleset/list.tmpl` and `templates/shared/ruleset/form.tmpl` (Evaluate preselected for a new organization ruleset; pull request rule disabled for tag targets; read-only mode without save, delete or enforcement controls), the wrapper `templates/org/settings/rulesets.tmpl` and the entry in `templates/org/settings/navbar.tmpl`
- [X] T037 [P] [US1] Create `web_src/js/features/repo-settings-rulesets.ts` with add and remove of pattern rows and call its init function from `web_src/js/index.ts`
- [X] T038 [US1] Implement the repository settings list and read-only inherited view (link to the organization page for organization owners) in `routers/web/repo/setting/ruleset.go` with `templates/repo/settings/rulesets.tmpl`, the entry in `templates/repo/settings/navbar.tmpl` and the `/{owner}/{repo}/settings/rulesets` GET routes in `routers/web/web.go` (FR-011)
- [X] T039 [US1] Implement the public view `/{owner}/{repo}/rulesets` (name, source, enforcement, ref targets, rules only) in `routers/web/repo/ruleset.go` with `templates/repo/rulesets/list.tmpl` and its route in `routers/web/web.go` (FR-050)
- [X] T040 [US1] Ask the engine for Active pull-request-rule failures in `CheckPullMergeable` in `services/pull/check.go` and list ruleset and rule in `routers/web/repo/pull_merge_box.go` and `templates/repo/issue/view_content/pull_merge_box.tmpl` (R9; Evaluate results not shown)
- [X] T041 [P] [US1] Delete the organization's rulesets in `DeleteOrganization` in `services/org/org.go`
- [X] T042 [US1] Add the strings used by T033–T040 and the rejection lines of T015 under a `rulesets` group in `options/locale/locale_en-US.json`

**Checkpoint**: Organization rulesets with the four basic rules are enforced on every path and visible as inherited

---

## Phase 4: User Story 2 - Pushes that add credentials are blocked (Priority: P1)

**Goal**: A push or merge that adds a line matching a built-in or custom secret pattern is rejected with type, file, line and masked preview, and has a restricted blocked push page. The value itself is kept nowhere.

**Independent Test**: With a ruleset containing only Push protection, push a commit that adds a string matching a built-in pattern; the push is rejected, the branch is unchanged, and the full value appears nowhere in the product.

### Tests for User Story 2

- [X] T043 [P] [US2] Add `TestScan*` in `modules/secretscan/scanner_test.go` for the `modules/secretscan` row of quickstart.md: sample and near miss per built-in category, preview and fingerprint rules, binary and over-1-MB files skipped, a backtracking-pathological custom pattern finishes in linear time
- [X] T044 [P] [US2] Add `TestRulesetPushProtection` in `tests/integration/ruleset_push_protection_test.go` covering acceptance scenarios 1–7 of US2, blocked push page access per viewer, and a search of the database, the log file and every response for the test secret (plan.md Risks)

### Implementation for User Story 2

- [X] T045 [P] [US2] Add the 40 built-in patterns (stable id, display name, literal prefix, regular expression) covering every category of FR-019 in `modules/secretscan/patterns.go`
- [X] T046 [P] [US2] Implement masking and the keyed fingerprint in `modules/secretscan/mask.go` per R4, producing the values of data-model.md `ruleset_finding.masked_preview` and `ruleset_finding.fingerprint`; the HMAC key is an argument, not read from settings
- [X] T047 [US2] Implement the scanner in `modules/secretscan/scanner.go` per R3 and R4: streamed per-commit diff parser, `+` lines only, binary and over-`1024 * 1024`-byte files skipped, lines matched on their first `16 * 1024` bytes, prefix pre-filter, standard `regexp` only (never `regexp2`), result type `Finding` without a field for the matched text (depends on T045, T046)
- [X] T048 [P] [US2] Declare the `Finding` model in `models/ruleset/finding.go` per data-model.md `ruleset_finding.id`, `ruleset_finding.evaluation_id`, `ruleset_finding.repo_id`, `ruleset_finding.pattern_id`, `ruleset_finding.secret_type`, `ruleset_finding.path`, `ruleset_finding.line`, `ruleset_finding.commit_id`, `ruleset_finding.masked_preview`, `ruleset_finding.fingerprint`, with batch insert capped as data-model.md states for the table and list-by-evaluation
- [X] T049 [US2] Validate data-model.md `ruleset.rules` `push_protection.custom_patterns` (count, `regex` compile, length and empty-match rules of the "Validation" list) in `Ruleset.Validate` in `models/ruleset/ruleset.go`
- [X] T050 [US2] Implement the `push_protection` rule in `services/ruleset/rules_push_protection.go`: one diff pass per ref update shared by all applicable rulesets (design note 4), built-in patterns only when `[rulesets] BUILTIN_SECRET_PATTERNS_ENABLED`, fingerprint key derived from `setting.GetGeneralTokenSigningSecret()` with a fixed context string, findings stored with their evaluation in `services/ruleset/evaluate.go`, no diff line ever formatted into an error or log (depends on T047, T048)
- [X] T051 [US2] Add the push-protection finding lines, the remediation line and the `Details:` link to the blocked push page in `services/ruleset/message.go` per contracts/git-push.md
- [X] T052 [US2] Add the party check for an evaluation's findings (pusher or repository admin; reviewers join in US4) to `services/ruleset/permission.go` and make `services/convert/ruleset.go` return custom patterns as name only to non-managers (FR-023, FR-051)
- [X] T053 [US2] Add the Push protection rule and custom pattern rows to `services/forms/ruleset_form.go`, `templates/shared/ruleset/form.tmpl` (invalid row marked on re-render) and `web_src/js/features/repo-settings-rulesets.ts`, and the `push_protection` parameters to `modules/structs/ruleset.go`
- [X] T054 [US2] Implement the blocked push page `/{owner}/{repo}/rulesets/blocked/{evaluation_id}` (404 for non-parties; ruleset, rule, time, ref, findings table, removal and rotation guidance) in `routers/web/repo/ruleset.go` with `templates/repo/rulesets/blocked_push.tmpl` and its route in `routers/web/web.go`
- [X] T055 [US2] Add the strings of T051–T054 and the 40 secret type names to `options/locale/locale_en-US.json`

**Checkpoint**: US1 and US2 work independently; this is the P1 scope

---

## Phase 5: User Story 3 - Bypass actors and release automation (Priority: P2)

**Goal**: Users, teams, repository admins, deploy keys and tokens, and Gitea Actions on a ruleset's bypass list can make changes that violate it; each such change is recorded as bypassed.

**Independent Test**: Add a user to a bypass list, push a violating change as that user and as another user; the first is accepted and recorded as bypassed, the second rejected.

### Tests for User Story 3

- [X] T056 [P] [US3] Add `TestEvaluateBypass` in `services/ruleset/bypass_test.go`: each actor type matches and does not match, bypass of ruleset A does not cover ruleset B, a compliant push by a bypass actor is `pass`, Actions bypass on and off a targeted ref and for fork pull requests
- [X] T057 [P] [US3] Add `TestRulesetBypassActors` in `tests/integration/ruleset_bypass_test.go` covering acceptance scenarios 1, 2 and 5 of US3, visibility of `bypass_actors` per viewer, and removal of entries when their user, team or deploy key is deleted

### Implementation for User Story 3

- [X] T058 [P] [US3] Declare the `BypassActor` model in `models/ruleset/bypass_actor.go` per data-model.md `ruleset_bypass_actor.id`, `ruleset_bypass_actor.ruleset_id`, `ruleset_bypass_actor.actor_type`, `ruleset_bypass_actor.actor_id`, with the checks of its "Validation" paragraph, replace-all-for-ruleset, and delete-by-actor
- [X] T059 [US3] Implement matching of user, team, repository role and deploy key or token entries (from `ExtDoerData`) in `services/ruleset/bypass.go` per R6
- [X] T060 [P] [US3] Implement the Gitea Actions entry conditions of R6 and design note 9 (task's run in this repository, not a fork pull request, `CommitSHA` and same-repository `WorkflowCommitSHA` contained in a ref the ruleset targets as refs are before the push) in `services/ruleset/bypass_actions.go`
- [X] T061 [US3] Apply bypass in `services/ruleset/evaluate.go`: bypass actors are still evaluated; a failed or incomplete ruleset becomes `bypassed` with data-model.md `ruleset_evaluation.bypass_actor_type`, `ruleset_evaluation.bypass_actor_id` and, for Actions and deploy keys, `ruleset_evaluation.actor_detail` (depends on T059, T060)
- [X] T062 [US3] Save and load bypass actors with the ruleset in `services/ruleset/ruleset.go`, delete them with it, and add `bypass_actors` to `modules/structs/ruleset.go` and `services/convert/ruleset.go` with the visibility of contracts/rest-api.md
- [X] T063 [US3] Add the bypass list to `services/forms/ruleset_form.go` and `templates/shared/ruleset/form.tmpl` (users, organization teams, Repository admins, Gitea Actions with the note required by contracts/web-ui.md and the R6 known limit), shown read-only to repository admins on inherited rulesets
- [X] T064 [P] [US3] Delete bypass entries in `DeleteUser` in `services/user/user.go`, `DeleteTeam` in `services/org/team.go` and `DeleteDeployKey` in `services/asymkey/deploy_key.go`
- [X] T065 [US3] Add the strings of T063 to `options/locale/locale_en-US.json`

**Checkpoint**: Bypass lists work for every actor type and are recorded

---

## Phase 6: User Story 6 - See what was blocked and who went around a rule (Priority: P2)

**Goal**: Rule Insights per repository and per organization, filterable, in web UI and API, with finding details limited to parties.

**Independent Test**: Produce one passing, one failing, one bypassed and one evaluate-fail push; all four appear in Rule Insights with correct details and can be filtered.

### Tests for User Story 6

- [X] T066 [P] [US6] Add `TestRulesetInsights` in `tests/integration/ruleset_insights_test.go` covering acceptance scenarios 1, 2, 3 and 5 of US6 in web and API: filters, findings reduced to secret type for non-parties, organization Insights limited to readable repositories and to members, records kept with the name after the ruleset is deleted, no edit or delete route
- [X] T067 [P] [US6] Add the e2e test "Insights filters" in `tests/e2e/ruleset.test.ts`

### Implementation for User Story 6

- [X] T068 [US6] Add `FindEvaluations` with filters (ruleset, actor, outcome, ref, repository) and paging ordered by `created_unix` then `id` in `models/ruleset/evaluation.go`, with an organization variant restricted by the existing accessible-repository condition (R12)
- [X] T069 [US6] Implement Insights loading in `services/ruleset/insights.go`: evaluations with their findings, each reduced to the viewer's level from T011 and T052 before leaving the service (design note 12)
- [X] T070 [P] [US6] Add `RuleSuite`, `RuleEvaluation`, `RuleSuiteFinding` and `RuleSuiteBypass` to `modules/structs/ruleset.go` per contracts/rest-api.md "Rule Insights", and their conversion (outcome `bypassed` ↔ `bypass`) to `services/convert/ruleset.go`
- [X] T071 [US6] Implement `GET /repos/{owner}/{repo}/rulesets/rule-suites`, `GET .../rule-suites/{rule_suite_id}` in `routers/api/v1/repo/ruleset.go` and `GET /orgs/{org}/rulesets/rule-suites` (member access) in `routers/api/v1/org/ruleset.go`, with query parameters of contracts/rest-api.md, `X-Total-Count` and routes in `routers/api/v1/api.go`
- [X] T072 [US6] Implement `/{owner}/{repo}/rulesets/insights` and `/{owner}/{repo}/rulesets/insights/{evaluation_id}` in `routers/web/repo/ruleset.go` with `templates/repo/rulesets/insights.tmpl`, `templates/repo/rulesets/evaluation.tmpl`, the shared rows `templates/shared/ruleset/insights_rows.tmpl` (columns and outcome badges of contracts/web-ui.md; blocked push link only for a party), the tab in `templates/repo/header.tmpl` and routes in `routers/web/web.go`
- [X] T073 [US6] Implement `/org/{org}/rulesets/insights` in `routers/web/org/ruleset.go` with `templates/org/rulesets/insights.tmpl`, the entry in `templates/org/menu.tmpl` and its route in `routers/web/web.go`
- [X] T074 [US6] Add the strings of T072–T073 to `options/locale/locale_en-US.json`

**Checkpoint**: Evaluate mode and bypasses can be inspected

---

## Phase 7: User Story 4 - Requesting and granting an exception (Priority: P2)

**Goal**: The pusher of a blocked change requests a bypass (page, API or push option); reviewer teams are notified and decide; an approval gives the requester a 24-hour exception limited to the failed rules and the same secret values.

**Independent Test**: Trigger a blocked push, submit a request, approve it as a reviewer, push the same content again after a rebase and confirm acceptance; then push a different violation and confirm it is still rejected.

**Depends on**: US1 or US2 (a rule that can block), US6 for the request list in Insights (T096)

### Tests for User Story 4

- [X] T075 [P] [US4] Add `TestRulesetBypassRequestDecide` (two concurrent decisions, first wins; expiry transition) in `models/ruleset/bypass_request_test.go`
- [X] T076 [P] [US4] Add `TestEvaluateException` in `services/ruleset/exception_test.go`: same fingerprint passes, extra fingerprint or other rule fails, other user, other branch, after 24 h, ruleset disabled or reviewers removed
- [X] T077 [P] [US4] Add `TestRulesetBypassRequest` in `tests/integration/ruleset_bypass_request_test.go` covering acceptance scenarios 1–9 of US4 through web and API incl. the push option, self-approval refused (403), decided request answers 409, notification and mail content without value or preview, reviewer without read access cannot view or decide
- [X] T078 [P] [US4] Add the e2e test "blocked push page with Request bypass, approve as reviewer" in `tests/e2e/ruleset.test.ts`

### Implementation for User Story 4

- [X] T079 [P] [US4] Declare the `BypassReviewer` model in `models/ruleset/bypass_reviewer.go` per data-model.md `ruleset_bypass_reviewer.id`, `ruleset_bypass_reviewer.ruleset_id`, `ruleset_bypass_reviewer.team_id`, with replace-all-for-ruleset, delete-by-team and a query for reviewer-team members who can read a repository
- [X] T080 [P] [US4] Declare the `BypassRequest` model in `models/ruleset/bypass_request.go` per data-model.md `ruleset_bypass_request.id`, `ruleset_bypass_request.repo_id`, `ruleset_bypass_request.ruleset_id`, `ruleset_bypass_request.ruleset_name`, `ruleset_bypass_request.requester_id`, `ruleset_bypass_request.ref_name`, `ruleset_bypass_request.reason`, `ruleset_bypass_request.status`, `ruleset_bypass_request.decider_id`, `ruleset_bypass_request.decision_comment`, `ruleset_bypass_request.decided_unix`, `ruleset_bypass_request.valid_until_unix`, `ruleset_bypass_request.approved_rule_types`, `ruleset_bypass_request.approved_fingerprints`, `ruleset_bypass_request.created_unix`; every transition out of `pending` is one conditional update as its "State transitions" section requires; add find-pending, find-valid-approved and list-with-filters queries
- [X] T081 [US4] Add the attach function writing data-model.md `ruleset_evaluation.request_id` (the only post-insert write) and list-by-request in `models/ruleset/evaluation.go`
- [X] T082 [US4] Save and load reviewer teams with the ruleset in `services/ruleset/ruleset.go` (team must belong to the owning organization), and in the same transaction close pending requests and clear data-model.md `ruleset_bypass_request.valid_until_unix` on approved ones when the ruleset is deleted, disabled or loses its last reviewer (R7)
- [X] T083 [US4] Add `bypass_reviewers` to `modules/structs/ruleset.go`, `services/convert/ruleset.go`, `services/forms/ruleset_form.go` and `templates/shared/ruleset/form.tmpl`, with the warning of contracts/web-ui.md when no member of a chosen team can read a targeted repository
- [X] T084 [US4] Extend the party check in `services/ruleset/permission.go` with reviewers of the evaluation's ruleset who can read the repository, and add `CanDecide` (reviewer-team member, can read the repository, not the requester)
- [X] T085 [US4] Implement request creation in `services/ruleset/request.go` per R7 and the "Create" rule of data-model.md `ruleset_bypass_request`: only from a `fail` evaluation of an Active ruleset with reviewers by its pusher; reuse of the pending request for the same requester, ruleset, repository and ref without a second notification; data-model.md `ruleset_bypass_request.reason` enforced
- [X] T086 [US4] Implement approve and deny in `services/ruleset/request.go`: `CanDecide` checked in the service, data-model.md `ruleset_bypass_request.decision_comment` enforced, scope frozen at approval into `ruleset_bypass_request.approved_rule_types` and `ruleset_bypass_request.approved_fingerprints` from all attached evaluations, `ruleset_bypass_request.valid_until_unix` set, a lost conditional update reported as conflict
- [X] T087 [US4] Implement exception matching in `services/ruleset/exception.go` per the "approved request applies" rule of data-model.md `ruleset_bypass_request` and apply it in `services/ruleset/evaluate.go`: covered failures become `bypassed` with data-model.md `ruleset_evaluation.bypass_request_id`, uncovered ones are rejected for those violations only
- [X] T088 [US4] Add the `ruleset.bypass-reason` key to `modules/private/pushoptions.go`, create or extend the request in `routers/private/hook_pre_receive.go` right after the failed evaluations are stored, and print the `Bypass requested:` link from `services/ruleset/message.go` (contracts/git-push.md "Push option")
- [X] T089 [P] [US4] Add `NotificationSourceRulesetBypassRequest` and the field for data-model.md `notification.bypass_request_id` to `models/activities/notification.go`, render it in `services/convert/notification.go` and `templates/user/notification/notification_div.tmpl`
- [X] T090 [US4] Add the notifier events for a new request and a decision to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, fire them from `services/ruleset/request.go`, and create UI notifications for reviewers who can read the repository and for the requester in `services/uinotification/notify.go`
- [X] T091 [P] [US4] Send the new-request and decision mails from `services/mailer/mail_ruleset.go` (registered in `services/mailer/notify.go`) with `templates/mail/repo/ruleset_bypass_request.tmpl` and `templates/mail/repo/ruleset_bypass_request.devtest.yml`, content limited to contracts/web-ui.md "Notifications and e-mail"
- [X] T092 [US4] Implement the request page, create and review actions (`/{owner}/{repo}/rulesets/bypass-requests…` of contracts/web-ui.md) in `routers/web/repo/ruleset.go` with `templates/repo/rulesets/bypass_request.tmpl`, forms in `services/forms/ruleset_form.go` and routes in `routers/web/web.go`
- [X] T093 [US4] Add **Request bypass** with a reason field, or the existing pending request, to `templates/repo/rulesets/blocked_push.tmpl` and its handler in `routers/web/repo/ruleset.go`
- [X] T094 [P] [US4] Add `BypassRequest`, `CreateBypassRequestOption` and `ReviewBypassRequestOption` to `modules/structs/ruleset.go` and their conversion to `services/convert/ruleset.go`
- [X] T095 [US4] Implement the four bypass-request endpoints of contracts/rest-api.md (status codes 200 for reuse, 403, 409, 422 as specified) in `routers/api/v1/repo/ruleset.go` with routes in `routers/api/v1/api.go`
- [X] T096 [US4] List bypass requests in Rule Insights (FR-048) and show the `bypassed (request #N)` badge in `services/ruleset/insights.go`, `templates/repo/rulesets/insights.tmpl` and `templates/shared/ruleset/insights_rows.tmpl`
- [X] T097 [P] [US4] Register the cron task `expire_ruleset_bypass_requests` (pending requests past the limit of data-model.md `ruleset_bypass_request.created_unix` become `expired`) in `services/cron/tasks_extended.go` and document `[cron.expire_ruleset_bypass_requests]` in `custom/conf/app.example.ini`
- [X] T098 [US4] Delete reviewer rows in `DeleteTeam` in `services/org/team.go` and close the pending requests of rulesets left without reviewers
- [X] T099 [US4] Add the strings of T083–T097, incl. cron task name and notification texts, to `options/locale/locale_en-US.json`

**Checkpoint**: Delegated bypass works end to end and is recorded

---

## Phase 8: User Story 5 - Signed, attributable commits (Priority: P2)

**Goal**: Require verified signatures accepts a commit signed with a registered key when the committer address is any verified or noreply address of the signing account, rejects everything else with a precise message, and records who signed.

**Independent Test**: With only Require verified signatures active, push commits that are unsigned, signed with an unknown key, signed with a registered key using the noreply address, and signed with a registered key naming another user as committer; only the third is accepted.

### Tests for User Story 5

- [X] T100 [P] [US5] Add `TestEvaluateSignatures` in `services/ruleset/rules_signatures_test.go` with the signature matrix of quickstart.md (unsigned, unknown key, own verified address not on the key, noreply, other account's address, unknown address, inactive signer, instance key)
- [X] T101 [P] [US5] Add `TestRulesetSignatures` in `tests/integration/ruleset_signature_test.go`: rejection text names commit and cause, the accepted commit's signer and key appear in the rule suite API, a merge is refused with "instance signing is not configured" when the instance cannot sign

### Implementation for User Story 5

- [X] T102 [US5] Implement the `required_signatures` rule in `services/ruleset/rules_signatures.go` with the four steps of R5 (explicit committer-address-belongs-to-signing-account check, reasons `unsigned`, `unknown_key`, `committer_mismatch`), computed once per commit and shared by all rulesets in `services/ruleset/evaluate.go`, and register it
- [X] T103 [US5] Record signer user id, key type and key id per accepted commit in data-model.md `ruleset_evaluation.rule_results` (commit cap as stated for that field) in `services/ruleset/rules_signatures.go`, and add the three signature lines of contracts/git-push.md to `services/ruleset/message.go`
- [X] T104 [US5] Report "instance signing is not configured" before attempting the operation when an Active ruleset requires signatures on the target branch: in `checkSigningRequirements` in `services/pull/check.go` and next to the existing `RequireSignedCommits` pre-checks in `services/repository/files/update.go` and `services/repository/files/patch.go` (R5 "Server-created commits")
- [X] T105 [US5] Add the rule to `services/forms/ruleset_form.go` and `templates/shared/ruleset/form.tmpl`, the `signatures` array to `modules/structs/ruleset.go` and `services/convert/ruleset.go`, and signer and key to `templates/repo/rulesets/evaluation.tmpl`
- [X] T106 [US5] Add the strings of T103–T105 to `options/locale/locale_en-US.json`

**Checkpoint**: All P2 stories are complete

---

## Phase 9: User Story 8 - Repository admins add their own rules (Priority: P3)

**Goal**: Repository admins (owners of personal repositories) create, edit and delete repository rulesets that apply together with inherited ones.

**Independent Test**: In a repository with an inherited ruleset, add a repository ruleset with a different rule and confirm a push must satisfy both.

### Tests for User Story 8

- [X] T107 [P] [US8] Add `TestRulesetRepo` in `tests/integration/ruleset_repo_test.go` covering acceptance scenarios 1–3 of US8: both rulesets apply, write-without-admin refused in web and API, `PATCH` and `DELETE` of an inherited ruleset through repository endpoints answer 404, personal repository offers no reviewers, deploy key bypass entry accepted only for its own repository

### Implementation for User Story 8

- [X] T108 [US8] Extend create, update and delete in `services/ruleset/ruleset.go` to repository rulesets: default per data-model.md `ruleset.enforcement` for repository rulesets, data-model.md `ruleset.repo_include` and `ruleset.repo_exclude` refused, team actors and reviewers only for organization-owned repositories, deploy key entries per data-model.md `ruleset_bypass_actor.actor_type`
- [X] T109 [US8] Implement `POST /repos/{owner}/{repo}/rulesets` and `PATCH/DELETE /repos/{owner}/{repo}/rulesets/{ruleset_id}` behind `reqAdmin()` in `routers/api/v1/repo/ruleset.go` with routes in `routers/api/v1/api.go` (404 for inherited rulesets)
- [X] T110 [US8] Add create, edit and delete handlers and routes for repository rulesets in `routers/web/repo/setting/ruleset.go` and `routers/web/web.go`, reusing `routers/web/shared/ruleset/ruleset.go`
- [X] T111 [US8] Adapt `templates/shared/ruleset/form.tmpl` and `templates/repo/settings/rulesets.tmpl` for repository scope: no repository patterns, deploy keys and tokens in the bypass list, reviewers hidden for personal repositories, **New ruleset** button, repository rulesets listed beside inherited ones
- [X] T112 [US8] Add the strings of T111 to `options/locale/locale_en-US.json`

**Checkpoint**: Repository rulesets add rules on top of organization rulesets

---

## Phase 10: User Story 7 - Required checks from an external service (Priority: P3)

**Goal**: Admins register external checks; the service is asked on pushes and pull request head updates; its verdict is the status `ruleset/<name>` and gates merges under Require status checks.

**Independent Test**: Register a check pointing at a test service, open a pull request, and confirm the status appears and merging is blocked until the service answers `success`.

**Depends on**: US1 (rulesets and merge box); US8 for requiring a check from a repository ruleset

### Tests for User Story 7

- [X] T113 [P] [US7] Add `TestExternalCheckClient` in `services/ruleset/check_client_test.go` against `httptest` servers: signature header, state parsing, non-2xx and invalid body are `failure`, body limits, description and link sanitising, redirect to a disallowed host and more than 5 hops refused
- [X] T114 [P] [US7] Add `TestRulesetExternalCheck` in `tests/integration/ruleset_external_check_test.go` covering acceptance scenarios 1–7 of US7: merge blocked until `success`, `ruleset/` context refused with 422 through the status API and for a workflow-named context, disallowed destination refused on save and test, excerpt and URL visible to managers only, repository check cannot take an organization check's name, organization ruleset accepts organization checks only

### Implementation for User Story 7

- [X] T115 [P] [US7] Declare the `ExternalCheck` model in `models/ruleset/external_check.go` per data-model.md `ruleset_external_check.id`, `ruleset_external_check.owner_id`, `ruleset_external_check.repo_id`, `ruleset_external_check.name`, `ruleset_external_check.url`, `ruleset_external_check.secret_encrypted`, `ruleset_external_check.timeout_seconds`, `ruleset_external_check.created_unix`, `ruleset_external_check.updated_unix`, with the name-conflict and referenced-by-ruleset queries its "Validation" paragraph needs
- [X] T116 [P] [US7] Declare the `CheckRun` model in `models/ruleset/check_run.go` per data-model.md `ruleset_check_run.id`, `ruleset_check_run.check_id`, `ruleset_check_run.repo_id`, `ruleset_check_run.commit_sha`, `ruleset_check_run.ref_name`, `ruleset_check_run.pull_request_id`, `ruleset_check_run.state`, `ruleset_check_run.description`, `ruleset_check_run.target_url`, `ruleset_check_run.response_status`, `ruleset_check_run.response_excerpt`, `ruleset_check_run.attempts`, `ruleset_check_run.duration_ms`, `ruleset_check_run.created_unix`, `ruleset_check_run.updated_unix`, with a newest-run-per-check-and-commit query
- [X] T117 [P] [US7] Add the reserved-context helper (trimmed, lower-cased prefix `ruleset/`) to `models/git/commit_status.go`, refuse such contexts in `CreateCommitStatus` in `services/repository/commitstatus/commitstatus.go` except through an unexported path used by the engine's mirror, and answer 422 in `routers/api/v1/repo/status.go` (R8, FR-040)
- [X] T118 [US7] Implement the HTTP client in `services/ruleset/check_client.go` per R8 and contracts/external-check-webhook.md: `egress.NewSecurityPolicy("ruleset-check").NewHTTPTransport()`, per-check timeout from data-model.md `ruleset_external_check.timeout_seconds` or `[rulesets] EXTERNAL_CHECK_TIMEOUT`, `CheckRedirect` limited to 5 http(s) hops each passed through `policy.CheckHost`, HMAC-SHA256 `X-Gitea-Signature`, body read through `io.LimitReader`
- [X] T119 [US7] Implement check create, update, delete and **Test connection** in `services/ruleset/external_check.go`: validation of data-model.md `ruleset_external_check.name` and `ruleset_external_check.url` incl. the outbound-policy and name-conflict rules of its "Validation" paragraph, secret stored through `modules/secret` into `ruleset_external_check.secret_encrypted` and kept when left blank, delete refused while referenced, test response limited to `4 * 1024` bytes and not stored (depends on T115, T118)
- [X] T120 [US7] Implement asynchronous dispatch in `services/ruleset/check_queue.go` per R8: a `modules/queue` queue initialised from `routers/init.go`, a notifier in `services/ruleset/notifier.go` enqueuing on pushes to refs targeted by a ruleset requiring the check and on pull request head updates, 3 retries, result stored per data-model.md `ruleset_check_run.state`, `ruleset_check_run.description`, `ruleset_check_run.target_url`, `ruleset_check_run.response_excerpt`, mirrored as commit status `ruleset/<name>`, plus a re-run function (depends on T116, T117, T118)
- [X] T121 [US7] Implement the `required_status_checks` rule in `services/ruleset/rules_status_checks.go` per R9 and design note 11 (merges only, pull request head commit, named contexts through the existing latest-status query, external checks read from `ruleset_check_run`), register it, and validate data-model.md `ruleset.rules` `required_status_checks.contexts` and `required_status_checks.external_checks` (reserved prefix, owner scope) in `models/ruleset/ruleset.go` and `services/ruleset/ruleset.go`
- [X] T122 [US7] Report missing, pending and failed required checks of Active rulesets in `CheckPullMergeable` in `services/pull/check.go` and `templates/repo/issue/view_content/pull_merge_box.tmpl`, and show status code, generic reason and, for those who can manage the check, the excerpt for failed `ruleset/<name>` statuses in `templates/repo/issue/view_content/pull_merge_status_checks.tmpl` with data prepared in `routers/web/repo/pull_merge_box.go`
- [X] T123 [P] [US7] Add `ExternalCheck`, `CreateExternalCheckOption`, `EditExternalCheckOption`, `ExternalCheckTestResult` and the `required_status_checks` parameters to `modules/structs/ruleset.go`; convert in `services/convert/ruleset.go` (URL and excerpt for managers only, check names resolved to and from ids within the ruleset's owner scope)
- [X] T124 [US7] Implement the six external-check endpoints of contracts/rest-api.md for repositories in `routers/api/v1/repo/ruleset.go` and for organizations in `routers/api/v1/org/ruleset.go` (409 on delete while required, 422 "destination is not allowed") with routes in `routers/api/v1/api.go`
- [X] T125 [US7] Implement the external check pages (list with last result, add, edit, delete, test, re-run) in `routers/web/shared/ruleset/checks.go`, wired from `routers/web/org/setting/ruleset.go` and `routers/web/repo/setting/ruleset.go`, with `templates/shared/ruleset/checks.tmpl`, the form in `services/forms/ruleset_form.go` (write-only secret with "leave blank to keep") and routes in `routers/web/web.go`
- [X] T126 [US7] Add the Require status checks section (context rows, selectable checks of the allowed owner scope, disabled for tag targets) to `templates/shared/ruleset/form.tmpl` and `services/forms/ruleset_form.go`, and **Test connection** through the `POST` wrapper of `web_src/js/modules/fetch.ts` to `web_src/js/features/repo-settings-rulesets.ts` (response rendered as preformatted plain text)
- [X] T127 [US7] Delete the organization's checks in `DeleteOrganization` in `services/org/org.go` and add the strings of T119–T126 to `options/locale/locale_en-US.json`

**Checkpoint**: All rules of the feature exist

---

## Phase 11: User Story 9 - Operate and limit the feature (Priority: P3)

**Goal**: Operators can switch the feature off, limit rulesets per owner, set retention, and observe and audit the feature.

**Independent Test**: Set the ruleset limit to 1, create one ruleset and confirm the second is refused; disable the feature and confirm pushes are no longer evaluated.

### Tests for User Story 9

- [X] T128 [P] [US9] Add `TestRulesetAdmin` in `tests/integration/ruleset_admin_test.go` covering acceptance scenarios 1, 3 and 4 of US9: with the feature disabled a violating push succeeds and ruleset pages and API answer 404, the limit is refused with 422 stating it, the retention task removes old evaluations but keeps those attached to a pending or valid request, audit events are recorded for the actions of FR-055

### Implementation for User Story 9

- [X] T129 [US9] Enforce `[rulesets] MAX_PER_OWNER` per organization and per repository separately (data-model.md "ruleset → Validation", R13) in `services/ruleset/ruleset.go`, shown as a form error and API 422
- [X] T130 [US9] Complete the feature switch: hide the navigation entries of `templates/org/settings/navbar.tmpl`, `templates/repo/settings/navbar.tmpl`, `templates/repo/header.tmpl` and `templates/org/menu.tmpl`, and do not start the check queue in `routers/init.go` or register the two cron tasks in `services/cron/tasks_extended.go` when `[rulesets] ENABLED` is false
- [X] T131 [P] [US9] Register the cron task `delete_old_ruleset_evaluations` per data-model.md "Retention and deletion" (`INSIGHTS_RETENTION_DAYS`, 0 keeps forever) in `services/cron/tasks_extended.go` with delete functions in `models/ruleset/evaluation.go`, and document `[cron.delete_old_ruleset_evaluations]` in `custom/conf/app.example.ini`
- [X] T132 [P] [US9] Declare the audit actions of R13 in `models/audit/action.go` and record them from `services/ruleset/ruleset.go`, `services/ruleset/request.go` and `services/ruleset/external_check.go`, scoped to the organization or repository, update metadata naming which of enforcement, bypass list and reviewers changed, no secret-derived data
- [X] T133 [P] [US9] Add the gauges of R13 (evaluations by outcome, findings by secret type, requests by status, decision time sum and count, check run duration sum and count, failed check runs) to `modules/metrics/collector.go` with grouped-count queries in `models/ruleset/evaluation.go`
- [X] T134 [US9] Add the strings of T129–T132 (limit message, cron task name, audit action names) to `options/locale/locale_en-US.json`

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Generated files, checks and end-to-end validation

- [X] T135 Run `make generate-swagger` and `make swagger-validate` and keep the regenerated `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json`
- [X] T136 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates` and fix the causes of any finding
- [X] T137 [P] Run `make test-migration`, the unit tests of `modules/secretscan`, `models/ruleset` and `services/ruleset`, `make test-integration#TestRuleset` and `GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e`; bring every integration test under 2 s and every e2e test under 4 s
- [X] T138 Run the manual walkthrough steps 1–9 of `specs/001-rulesets-push-protection/quickstart.md` on a fresh SQLite instance
- [X] T139 Run the performance check of `specs/001-rulesets-push-protection/quickstart.md` (SC-010) and, if the median push is more than 2 s slower, profile `services/ruleset/evaluate.go` and `modules/secretscan/scanner.go`
- [X] T140 [P] Review every log and error statement in `services/ruleset/`, `modules/secretscan/` and `routers/private/hook_pre_receive.go` for formatted diff lines, check URLs with credentials or response bodies (FR-021, FR-044)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User stories (Phases 3–11)**: all depend on Foundational; see below for story-to-story dependencies
- **Polish (Phase 12)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Foundational ─┬─▶ US1 (P1) ─┬─▶ US3 (P2)
              │             ├─▶ US6 (P2) ──▶ US4 request list (T096)
              │             ├─▶ US5 (P2)
              │             ├─▶ US8 (P3) ──▶ US7 from repository rulesets
              │             ├─▶ US7 (P3)
              │             └─▶ US9 (P3)
              └─▶ US2 (P1)  ──▶ US4 (P2)  (also works on top of US1 alone)
```

- **US1 (P1)**: only Foundational. Provides ruleset CRUD, form, API structs and converter that later stories extend.
- **US2 (P1)**: engine from Foundational; uses US1's form and API to configure the rule (T049, T053). Its scanner (T043, T045–T047) has no dependency at all.
- **US3 (P2)**: US1.
- **US6 (P2)**: US1; shows findings when US2 is present.
- **US4 (P2)**: US1 or US2 for a blocking rule; US2 for fingerprint scope; US6 for T096.
- **US5 (P2)**: US1; US6 for showing the signer in the web UI (T105), the API shows it without.
- **US8 (P3)**: US1; US3 and US4 for the bypass and reviewer parts of T108 and T111.
- **US7 (P3)**: US1; US8 to require checks from repository rulesets.
- **US9 (P3)**: US1; T131 and T132 cover requests and checks only when US4 and US7 exist.

### Within Each User Story

- Tests are written first and fail before implementation
- Models → services and rules → engine integration → API → web handlers → templates and scripts → locale
- Tasks touching `services/ruleset/evaluate.go`, `services/ruleset/ruleset.go`, `models/ruleset/ruleset.go`, `modules/structs/ruleset.go`, `services/convert/ruleset.go`, `templates/shared/ruleset/form.tmpl`, `routers/web/web.go`, `routers/api/v1/api.go` and `options/locale/locale_en-US.json` are sequential across stories

### Parallel Opportunities

- Phase 2: T006, T007, T008 together; then T011, T012 and T015 beside T013–T014; T017, T018, T021 after T014
- Each story's test tasks run in parallel with each other
- US2's scanner (T043, T045–T047) can be built in parallel with all of US1
- After US1: US3, US6 and US5 can proceed in parallel if their shared files (list above) are coordinated
- US7's models, reserved namespace and client (T115–T118) are independent of every other story

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "TestEvaluateRefRules and TestEvaluatePullRequestRule in services/ruleset/rules_test.go"
Task: "TestRulesetOrg in tests/integration/ruleset_org_test.go"
Task: "e2e create an organization ruleset in tests/e2e/ruleset.test.ts"

# Then the independent files:
Task: "deletion / non_fast_forward / creation rules in services/ruleset/rules_ref.go"
Task: "pull_request rule in services/ruleset/rules_pull_request.go"
Task: "API structs in modules/structs/ruleset.go"
Task: "Web form in services/forms/ruleset_form.go"
Task: "Templates in templates/shared/ruleset/ and templates/org/settings/"
Task: "Form script in web_src/js/features/repo-settings-rulesets.ts"
```

## Parallel Example: User Story 2

```bash
Task: "TestScan* in modules/secretscan/scanner_test.go"
Task: "TestRulesetPushProtection in tests/integration/ruleset_push_protection_test.go"
Task: "Built-in patterns in modules/secretscan/patterns.go"
Task: "Mask and fingerprint in modules/secretscan/mask.go"
Task: "Finding model in models/ruleset/finding.go"
```

## Parallel Example: User Story 7

```bash
Task: "ExternalCheck model in models/ruleset/external_check.go"
Task: "CheckRun model in models/ruleset/check_run.go"
Task: "Reserved ruleset/ context in models/git/commit_status.go, commitstatus.go, status.go"
Task: "API structs in modules/structs/ruleset.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart.md steps 1–3; `TestRulesetOrg`
5. Demo: organization-wide force-push, deletion and pull-request policy with Evaluate mode (results visible through the API until US6)

### Incremental Delivery

1. Setup + Foundational → engine in place, no behaviour change
2. US1 → MVP
3. US2 → push protection; P1 scope complete (quickstart.md step 4)
4. US3 → bypass list; rulesets can go Active without breaking release automation (step 6)
5. US6 → Rule Insights
6. US4 → bypass requests (step 5)
7. US5 → signatures (step 7)
8. US8 → repository rulesets
9. US7 → external checks (step 8)
10. US9 → limits, retention, audit, metrics (step 9)
11. Polish

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. Then: developer A on US1; developer B on the US2 scanner, joining the engine when US1's form exists
3. After US1: A on US3 then US4; B on US6 then US5; a third developer on US7's models, client and reserved namespace, then US8 and the rest of US7
4. US9 and Polish last

---

## Notes

- [P] tasks = different files, no dependency on an unfinished task
- Commit after each task or logical group with a Conventional Commits message (`AGENTS.md`)
- Decisions taken while generating this list, nobody being available to confirm them:
  1. **Tests are included**, because plan.md and quickstart.md name them; kept to one file per story and layer.
  2. **Story order within a priority** follows plan.md "Delivery order", not story number.
  3. **Table count**: plan.md says "six new tables"; data-model.md defines eight. T004 follows data-model.md, the canonical source for entities.
  4. **One migration for all tables** (plan.md), so the schema of later stories exists from Phase 2 while their Go models are added per story.
  5. **File names inside existing directories** were left to this step by plan.md; the ones chosen here were checked against the checkout (`routers/web/org/ruleset.go`, `routers/web/shared/ruleset/checks.go`, `services/mailer/mail_ruleset.go`, `routers/api/v1/swagger/ruleset.go`, `templates/org/rulesets/insights.tmpl` and the files of `services/ruleset/` are new).
  6. **Ruleset limit and audit events** are implemented in US9 as plan.md orders them, not in US1.
- Still open from earlier steps and not turned into tasks: the thirteen spec decisions and the eight items under research.md "Open items for sign-off" need PM and eng lead confirmation; `docs/development.md` asks for a documentation-repository PR for the new config options, which lies outside this repository.
- Decisions taken while implementing this list, nobody being available to confirm them:
  1. **Git output and API messages stay English** (`services/ruleset/message.go`), like the branch protection messages printed by the hook today; the web UI, mails and notifications use `options/locale/locale_en-US.json`.
  2. **Integration tests are grouped by interface instead of by story**: `tests/integration/ruleset_push_test.go` (git push, push option, exception, force push, Evaluate mode, file API, feature switch), `api_ruleset_test.go` (REST contract) and `ruleset_web_test.go` (pages and visibility). The engine matrix of T024, T044, T057, T066, T077, T101, T107, T114 and T128 (rules, bypass actors incl. Actions and deploy keys, exception scope, signature matrix, external check runs, limit, retention, audit) is covered by unit tests in `services/ruleset/` and `models/ruleset/`, which are faster than one integration file per story (`AGENTS.md`: fewest, fastest tests).
  3. **One e2e test** (`tests/e2e/ruleset.test.ts`) creates an organization ruleset and filters Rule Insights; the blocked-push, request and approve flow of T078 is asserted in `ruleset_web_test.go` and `ruleset_push_test.go` instead, to stay within the e2e time budget.
  4. **Audit action names** (T134) have no per-action locale strings in this code base; the actions are shown by their identifier (`organization:ruleset:create`, ...) like every other audit action.
  5. **Secret type names** are localized by pattern id (`rulesets.secret_type.*`) in pages and mails; records and git output keep the English name, custom patterns keep the name their author gave them.
  6. **API struct names** for bypass requests and external checks carry a `Ruleset` prefix (`RulesetBypassRequest`, `RulesetExternalCheck`, ...) to stay unambiguous in the shared `modules/structs` package; rule suite lists omit `rule_evaluations`, the single rule suite endpoint returns them.
  7. **Merge pre-check**: `CheckPullMergeable` and the merge box evaluate the approval and required-check rules of Active rulesets without recording them; the merge itself is evaluated and recorded by the pre-receive hook. Scheduling an auto merge is not blocked by them, as with branch protection.
  8. **Bypass actors and reviewers in the form** are a user-name list and checkboxes for teams and deploy keys, without search pickers.
  9. **T138 manual walkthrough** was not clicked through by a person; its steps are asserted by the automated tests above. **T139**: evaluating a 50-commit, 1 MB push against 5 rulesets with push protection and signatures took about 0.2 s in `services/ruleset`.
  10. `TestGitGeneral` LFS subtests fail in this environment because `git-lfs` is not installed; they do not touch rulesets.
