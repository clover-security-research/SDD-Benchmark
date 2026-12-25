# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md names the test files for each area and quickstart.md lists the automated checks.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Governing conventions**: `AGENTS.md` and the guides in `docs/` (`guidelines-backend.md`, `guidelines-frontend.md`, `testing.md`, `development.md`) apply to every task. Constrained field citations use the form `data-model.md`, `Entity.field`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions

## Path Conventions

Single Gitea application (plan.md, Structure Decision). Paths are relative to the repository root. Files marked `(new)` in plan.md are created; the others already exist and are extended.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration switches that every later phase reads

- [X] T001 Add the `[ruleset]` settings section in modules/setting/ruleset.go with ENABLED (true), MAX_PER_OWNER (75), EVALUATION_RETENTION_DAYS (180), BUILTIN_SECRET_PATTERNS (true), EXTERNAL_CHECKS_ENABLED (true) and EXTERNAL_CHECK_TIMEOUT (10s), loaded the way modules/setting/webhook.go loads its section
- [X] T002 [P] Document the `[ruleset]` options and their defaults in custom/conf/app.example.ini

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the evaluation engine and its hook wiring. MUST be complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create modelmigration/v29/v370.go creating tables `ruleset`, `ruleset_repo_override`, `ruleset_bypass_request`, `ruleset_evaluation` and `external_check` with the columns, indexes and unique keys listed in data-model.md, including `Ruleset.name` varchar(100) unique per (owner_id, repo_id), `Ruleset.enforcement` varchar(16), `Bypass Request.branch_name` varchar(255), `Bypass Request.status` varchar(16), `Rule Evaluation.ruleset_name` varchar(100), `Rule Evaluation.actor_name` varchar(255), `Rule Evaluation.ref_name` varchar(255), `Rule Evaluation.old_commit` and `Rule Evaluation.new_commit` varchar(64), `Rule Evaluation.operation` varchar(16), `Rule Evaluation.outcome` varchar(16), `External Check.name` varchar(64) unique per repository, `External Check.url` varchar(2048); register it in modelmigration/migrations.go
- [X] T004 Add the migration test in modelmigration/v29/v370_test.go using modelmigration/migrationtest, covering the new tables and the unique keys `Repository Override.ruleset_id` with `Repository Override.repo_id` and `External Check.name` per repository
- [X] T005 Create models/ruleset/ruleset.go with the Ruleset model and enforcement constants `active`, `evaluate` and `disabled`. Validate on save: `Ruleset.name` non-empty and unique per scope; `Ruleset.enforcement` one of the three values, with new rulesets defaulting to `evaluate` (FR-008); `Ruleset.targets` repository patterns only on organization rulesets; `Ruleset.rules` typed rule structs with `required_approvals` defaulting to 1 and at least 1; `Ruleset.bypass` entries; `Ruleset.bypass_reviewer_team_id`; `Ruleset.owner_id` and `Ruleset.repo_id` scope. A repository ruleset stores only its own rules, so it cannot remove an inherited one (FR-004). Check the count against MAX_PER_OWNER inside the insert transaction (`Ruleset.owner_id`, 422 at the limit)
- [X] T006 [P] Create models/ruleset/override.go with get, set and delete for the Repository Override (`ruleset_repo_override`): `Repository Override.ruleset_id` and `Repository Override.repo_id` unique together, `Repository Override.set_by_id` recorded (FR-005)
- [X] T007 [P] Create models/ruleset/ruleset_list.go: list the rulesets for a repository (its own, plus its owner's organization rulesets through `Ruleset.owner_id` and `Ruleset.repo_id`) and list rulesets by owner, joining Repository Override where present
- [X] T008 [P] Create models/ruleset/evaluation.go with the Rule Evaluation model (`ruleset_evaluation`): outcome constants `pass`, `fail`, `bypassed` and `evaluate-fail` (`Rule Evaluation.outcome`), operation constants `push` and `merge` (`Rule Evaluation.operation`), the copied `Rule Evaluation.ruleset_name`, `Rule Evaluation.actor_name`, `Rule Evaluation.ref_name`, `Rule Evaluation.old_commit` and `Rule Evaluation.new_commit`, the JSON `Rule Evaluation.details`, and an insert helper
- [X] T009 [P] Create services/ruleset/targets.go matching ref patterns (`default`, `all`, branch and tag globs, with include and exclude lists) and repository patterns (include and exclude globs such as `*` and `sandbox-*`), per data-model.md `Ruleset.targets`
- [X] T010 Create services/ruleset/evaluate.go with `Evaluate` for one push or merge (ref, old and new commit, operation, actor). Define the rule interface that the rules_*.go files implement. If no ruleset applies, return before any git command (FR-042). Skip disabled rulesets. Run the rules of each active and evaluate ruleset. An Evaluate-mode ruleset or a Repository Override produces `evaluate-fail` and never blocks (FR-007). Record one Rule Evaluation per ruleset. Reject with the first failing active ruleset, but evaluate and record every ruleset (contracts/git-push.md, Ordering). Depends on T005 to T009
- [X] T011 Wire `Evaluate` into routers/private/hook_pre_receive.go (`preReceiveBranch` and `preReceiveTag`, after the existing checks) and routers/private/hook_proc_receive.go (`preReceiveFor`), returning rejections through the existing hook error path. Depends on T010
- [X] T012 Add a middleware in routers/web/web.go and routers/api/v1/api.go that returns 404 when `[ruleset]` ENABLED is false (FR-042). Mount the ruleset route groups added in later phases behind it
- [X] T013 [P] Add services/ruleset/evaluate_test.go covering: with no applicable ruleset nothing is queried or recorded (FR-042); Disabled rulesets are not recorded; Evaluate-mode and Repository Override results never reject
- [X] T014 [P] Add models/ruleset/ruleset_test.go covering the validation in T005: name uniqueness, enforcement values, the repository-target restriction and the MAX_PER_OWNER limit

**Checkpoint**: Foundation ready. Rulesets can be stored and evaluated, and evaluations are recorded. User story work can begin.

---

## Phase 3: User Story 1 - Define one branch policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner applies one ruleset to many repositories and refs. Repository admins add their own rules on top, and cannot relax inherited ones.

**Independent Test**: Create an organization ruleset in Active mode that targets several repositories and a branch pattern, with block force pushes. A force push to a matching branch of a targeted repository is rejected, a force push to an excluded repository or a non-matching branch is accepted, and the ruleset is listed as inherited in the targeted repository.

### Tests for User Story 1

> Write these tests first, and confirm they fail before the implementation below.

- [X] T015 [P] [US1] Add TestRulesetPushForce to tests/integration/ruleset_push_test.go: a force push to the default branch of a targeted repository is rejected and the output names the ruleset and rule; a push to the excluded repository `sandbox-tools` is accepted; a push to a non-matching branch is accepted; an Evaluate-mode ruleset does not reject (spec US1 scenarios 1, 2, 5)
- [X] T016 [P] [US1] Add TestAPIRuleset to tests/integration/api_ruleset_test.go: an organization ruleset created without an enforcement defaults to evaluate; the repository list shows it with source organization; PATCH and DELETE are refused to repository admins; creation is refused with 422 at the MAX_PER_OWNER limit (FR-001, FR-008, FR-009, FR-037)

### Implementation for User Story 1

- [X] T017 [P] [US1] Implement Restrict deletions and Block force pushes in services/ruleset/rules_refs.go (FR-010). A force push is a new commit that does not descend from the old commit
- [X] T018 [P] [US1] Implement Require a pull request (direct pushes to matching branches are rejected; a merge needs `Ruleset.rules` `required_approvals` approvals) and Require status checks (each named context must be `success` on the head commit) in services/ruleset/rules_pull.go (FR-011, FR-012)
- [X] T019 [US1] Extend `CheckPullMergeable` in services/pull/check.go to evaluate merge-time rules through services/ruleset with operation `merge`. Before wiring, confirm in services/pull/merge.go how Gitea's own merge push reaches the pre-receive hook, so that Require a pull request does not reject the merge itself. Depends on T010 and T018
- [X] T020 [P] [US1] Add the ruleset created, updated and deleted actions to models/audit/action.go (FR-041)
- [X] T021 [US1] Create services/ruleset/ruleset.go with create, update and delete for organization rulesets (by owners) and repository rulesets (by admins), with validation from models/ruleset. Repository rulesets may only add rules (FR-004). Set and clear the Repository Override (`Repository Override`) for an inherited Active ruleset (FR-005, owners only). Record audit events through services/audit/event.go. Depends on T005, T006, T020
- [X] T022 [P] [US1] Add the ruleset request and response structs in modules/structs/ruleset.go, following the Ruleset object in contracts/rest-api.md
- [X] T023 [US1] Implement the organization endpoints in routers/api/v1/org/rulesets.go: list with an enforcement filter, create, get, patch, delete, and the override PUT and DELETE on `/orgs/{org}/rulesets/{id}/overrides/{repo}`. Owners only (FR-037). Depends on T021, T022
- [X] T024 [US1] Implement the repository endpoints in routers/api/v1/repo/rulesets.go: list with inherited organization rulesets and `includes_parents`, create, get, patch, delete. Admins write and readers read (FR-037, FR-038). Depends on T021, T022
- [X] T025 [US1] Register the ruleset routes in routers/api/v1/api.go behind the T012 gate, register the structs in routers/api/v1/swagger/options.go, and run `make generate-swagger`. Depends on T023, T024
- [X] T026 [P] [US1] Implement the organization ruleset pages in routers/web/org/setting/rulesets.go: list, create, edit and delete, owners only. Create defaults to Evaluate (FR-008)
- [X] T027 [P] [US1] Create the organization ruleset templates in templates/org/settings/rulesets/ and the form partials shared with the repository pages in templates/shared/rulesets/ (targets, rules, enforcement, bypass list)
- [X] T028 [P] [US1] Implement the repository ruleset pages in routers/web/repo/setting/rulesets.go. Admins edit repository rulesets. Inherited organization rulesets are listed read-only, with a repository override shown as "Evaluate (set by organization owner)" (FR-005)
- [X] T029 [P] [US1] Create the repository ruleset templates in templates/repo/settings/rulesets/: own rulesets, edit form and the inherited section
- [X] T030 [P] [US1] Add the rule form interactions (rule toggles and parameter fields) in web_src/js/features/repo-rulesets.ts and register the module the way the other files in web_src/js/features/ are registered
- [X] T031 [US1] Register the ruleset web routes in routers/web/web.go behind the T012 gate. Depends on T026 and T028
- [X] T032 [P] [US1] Add the form, list and error strings for rulesets to options/locale/locale_en-US.json, and only that locale file
- [X] T033 [US1] Add tests/e2e/ruleset.test.ts: an owner creates an organization ruleset through the organization settings UI and sees it listed. Use semantic locators. Depends on T026, T027 and T031

**Checkpoint**: User Story 1 is fully functional and testable on its own. Quickstart scenario 1 passes.

---

## Phase 4: User Story 2 - Block credentials before they reach the repository (Priority: P1)

**Goal**: A push that adds a recognized secret is rejected before the branch moves. The rejection names the ruleset, rule, file, line and a blocked-push page that shows only a masked value.

**Independent Test**: With a push protection rule on `main`, push a commit that adds an AWS-style secret access key. The push is rejected, the ref does not change, and the output contains the ruleset, rule, file, line and link. The blocked-push page shows the credential type, file, line and commit with a masked value. A push with the secret removed is accepted.

### Tests for User Story 2

- [X] T034 [P] [US2] Add modules/secretscan/scan_test.go (TestScan): each built-in category is detected; ordinary text is not matched; binary input and input over 1 MB are skipped; a custom pattern match carries its type name
- [X] T035 [P] [US2] Add modules/secretscan/mask_test.go (TestMask): the masked form is the first 4 characters followed by asterisks, with a capped length, and never the full value
- [X] T036 [US2] Extend tests/integration/ruleset_push_test.go with TestRulesetPushSecret: a secret push is rejected and the ref is unchanged; the output contains the ruleset, rule, file, line and blocked-push link; a clean commit is accepted; a custom pattern is rejected with its type (spec US2 scenarios 1, 3, 4, 5)

### Implementation for User Story 2

- [X] T037 [P] [US2] Create modules/secretscan/patterns.go with built-in patterns for cloud provider keys (AWS access key ID and secret access key), Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys, each with a credential type name. Use RE2 only (research.md, Decisions 9 and 10)
- [X] T038 [P] [US2] Create modules/secretscan/mask.go, the single masked rendering that every surface uses (research.md, Decision 8)
- [X] T039 [US2] Create modules/secretscan/scan.go to scan added lines. Skip binary input and input over 1 MB (FR-015). Return file, line, credential type and the masked match, and discard the full match. Depends on T037 and T038
- [X] T040 [US2] Validate in models/ruleset/ruleset.go that every `Ruleset.rules` custom pattern compiles as RE2 (data-model.md Validation rules). Depends on T005
- [X] T041 [US2] Create services/ruleset/rules_secret.go. For each new commit in the push range, take the added lines against the first parent, or the empty tree for a root commit. Use the new-commit range logic of `verifyCommits` in routers/private/hook_verification.go without changing that function. Pass the lines to modules/secretscan with the built-in patterns unless `[ruleset]` BUILTIN_SECRET_PATTERNS is false (FR-016), plus the ruleset's custom patterns. Store the masked findings in the Rule Evaluation details. Depends on T039 and T010
- [X] T042 [US2] Format the push protection rejection lines in services/ruleset/evaluate.go per contracts/git-push.md: ruleset name, rule, file, line, short commit SHA, credential type, masked match and the blocked-push link. Depends on T041
- [X] T043 [US2] Create routers/web/repo/blocked_push.go: the blocked-push page at `/rules/blocked-pushes/<id>` shows credential type, file, line and commit with the masked value only. Repository readers, including anonymous readers of public repositories, can open it (FR-035, FR-038). Register the route in routers/web/web.go
- [X] T044 [US2] Create templates/repo/blocked_push.tmpl for the blocked-push page. Depends on T043
- [X] T045 [P] [US2] Add help text to the push protection form in templates/shared/rulesets/ stating that files over 1 MB and binary files are not scanned (spec edge cases)
- [X] T046 [P] [US2] Add the push protection and blocked-push strings to options/locale/locale_en-US.json

**Checkpoint**: User Stories 1 and 2 both work independently. Quickstart scenario 2 passes.

---

## Phase 5: User Story 3 - Let automation and named maintainers push through rules (Priority: P1)

**Goal**: Bypass entries let release automation and named identities skip one ruleset's rules. The bypass is recorded.

**Independent Test**: With a ruleset that requires pull requests on `main` and a Gitea Actions bypass entry, a workflow pushes a version bump to `main` with its automatic token. It is accepted and recorded as bypassed by `gitea-actions`. The same commit pushed by a contributor not on the list is rejected.

### Tests for User Story 3

- [X] T047 [P] [US3] Add services/ruleset/bypass_test.go covering the matching of user, team (membership checked at push time), repo admin, deploy key and deploy token entries, and Gitea Actions matching only when the task's repository is the target repository (FR-017, spec US3 scenario 4)
- [X] T048 [US3] Extend tests/integration/ruleset_push_test.go with TestRulesetPushActionsBypass: a workflow push to `main` with the automatic token is accepted and recorded as bypassed by `gitea-actions`; a contributor not on the list is rejected; a fork pull request workflow is not bypassed (spec US3 scenarios 1 and 4)

### Implementation for User Story 3

- [X] T049 [US3] Reject team bypass entries on repository rulesets in models/ruleset/ruleset.go, per data-model.md `Ruleset.bypass` (FR-017)
- [X] T050 [US3] Create services/ruleset/bypass.go to match a ruleset's bypass entries against the pusher. Users, deploy keys and deploy tokens resolve through models/user/user_extdata.go and `GetDoerPermissionUser`. Teams match only on organization rulesets, by membership at push time. Gitea Actions matches `ActionsUserID` when the task's repository equals the target repository, via `GetActionsUserTaskID` in models/user/user_system.go. Before writing it, confirm how the task record gives its repository ID (research.md, open items). Depends on T049
- [X] T051 [US3] Extend services/ruleset/evaluate.go so that a matching bypass skips every rule of that ruleset only and records `bypassed`. Other rulesets still apply (FR-018). Depends on T050
- [X] T052 [US3] Implement Restrict creations in services/ruleset/rules_refs.go: creating a matching ref is allowed only for bypass actors (FR-010). Depends on T017 and T050

**Checkpoint**: User Stories 1, 2 and 3 work independently. Quickstart scenario 3 passes.

---

## Phase 6: User Story 4 - Accept signed commits regardless of git email configuration (Priority: P2)

**Goal**: A signature rule accepts commits signed with a key registered on the instance, whatever the commit's author email. Unsigned commits and commits signed with unknown keys are rejected with a reason.

**Independent Test**: With a require verified signatures rule on `release/*`, a commit signed with a registered key and a different author email is accepted. An unsigned commit and a commit signed with an unregistered key are rejected, each with its reason.

### Tests for User Story 4

- [X] T053 [P] [US4] Add TestParseCommitWithSignatureByKey in services/asymkey/commit_test.go: a commit whose signing key is registered verifies when the author email differs; an unknown key and an unsigned commit fail with different reasons (FR-013, SC-003)
- [X] T054 [US4] Extend tests/integration/ruleset_push_test.go with TestRulesetPushSignature: a push signed with a registered key and a different email is accepted; an unsigned push and an unknown-key push are rejected, and the output names the commit and reason (spec US4 scenarios 1 to 3)

### Implementation for User Story 4

- [X] T055 [US4] Add a key-based verification entry point in services/asymkey/commit.go that matches the signing key only and ignores the author and committer email (FR-013, research.md Decision 5). Leave `ParseCommitWithSignature` unchanged
- [X] T056 [US4] Create services/ruleset/rules_signature.go. Require each new commit to verify against a user key registered on the instance or the instance signing key. Reasons are `no signature`, `unknown signing key` and `signature does not verify`. Record the author, committer and verifying key of each commit in the Rule Evaluation details for Rule Insights. Depends on T055 and T010
- [X] T057 [US4] Format the signature failure lines in services/ruleset/evaluate.go per contracts/git-push.md: the short commit SHA and the reason. Depends on T056

**Checkpoint**: User Stories 1 to 4 work independently. Quickstart scenario 4 passes.

---

## Phase 7: User Story 5 - Request and grant a one-off bypass (Priority: P2)

**Goal**: A rejected contributor asks for a time-limited exception with a reason. Reviewers approve or deny it. An approved request lets the contributor push that branch for 24 hours, even after a rebase.

**Independent Test**: A push blocked by a fixture secret, on a ruleset with reviewers, files a request through the push option. Reviewers are notified. A reviewer approves it. The contributor rebases and pushes the branch, and it is accepted and recorded with the request number. A push to another branch is still blocked.

### Tests for User Story 5

- [X] T058 [P] [US5] Add models/ruleset/bypass_request_test.go covering: the first decision is final; the requester cannot decide their own request; a pending request expires after 7 days; an approval lasts 24 hours and applies to the ruleset and branch, not to commits (FR-021, FR-022, FR-023)
- [X] T059 [US5] Extend tests/integration/ruleset_push_test.go with TestRulesetBypassRequest: the `ruleset-bypass-request` push option files a request; reviewers are notified; an approval is recorded; a rebased push is accepted and recorded as bypassed (request #N); a push to another branch is rejected; a second decision is refused (spec US5 scenarios 1 to 5)

### Implementation for User Story 5

- [X] T060 [P] [US5] Create models/ruleset/bypass_request.go with the Bypass Request model. Status values are `pending`, `approved`, `denied`, `expired` and `closed` (`Bypass Request.status`). `Bypass Request.decider_id` is 0 until decided. `Bypass Request.expires_unix` is created plus 7 days while pending and decided plus 24 hours when approved. `Bypass Request.reason` is non-empty and up to 500 characters. Also `Bypass Request.branch_name`, `Bypass Request.requester_id`, `Bypass Request.rule_type` and `Bypass Request.finding_json`
- [X] T061 [US5] Create services/ruleset/bypass_request.go to submit, approve, deny, expire and close requests. Only the rejected pusher can submit (FR-040). Reviewers are the members of `Ruleset.bypass_reviewer_team_id`, or the repository admins for a user-owned repository, checked at decision time. The requester cannot decide (FR-021). The first decision is final, and a later one is refused. Add the bypass approved and denied actions to models/audit/action.go and record them through services/audit. Depends on T060 and T020
- [X] T062 [P] [US5] Create templates/mail/repo/bypass_request.tmpl, the reviewer email with repository, branch, rule, masked finding and reason (FR-020)
- [X] T063 [US5] Extend services/mailer/mailer.go with the bypass request mail, and create services/ruleset/notify.go that sends an in-product notification and an email to every reviewer. Depends on T061 and T062
- [X] T064 [US5] Extend modules/private/pushoptions.go to read the `ruleset-bypass-request` option (non-empty reason, up to 500 characters). In routers/private/hook_pre_receive.go and routers/private/hook_proc_receive.go, file the request when the push was rejected by a ruleset with reviewers and the pusher is the requester. Confirm the push option handling in hook_proc_receive.go first (research.md, open items). Depends on T061
- [X] T065 [US5] Extend services/ruleset/evaluate.go: an approved, unexpired request for the same requester, ruleset, repository and branch skips that ruleset and records `bypassed` with `bypass_request_id`. Matching is per ruleset and branch, not per commit (FR-022). Depends on T061 and T051
- [X] T066 [US5] Close pending and approved requests when their ruleset is deleted or disabled, in services/ruleset/ruleset.go (spec edge cases). Depends on T061 and T021
- [X] T067 [US5] Create services/ruleset/cron.go to expire pending requests after 7 days and approved requests after 24 hours, and register the task in services/cron/tasks.go. Depends on T061
- [X] T068 [US5] Extend routers/web/repo/blocked_push.go and templates/repo/blocked_push.tmpl with the request form for the rejected pusher and the approve and deny controls for reviewers. Show "Approved — push again within 24 hours" to the requester. Depends on T043 and T061
- [X] T069 [US5] Add the bypass request endpoints to routers/api/v1/repo/rulesets.go: list with status, ruleset and branch filters; create, which is limited to the pusher; get; approve; and deny. A second decision returns 409. Depends on T024 and T061
- [X] T070 [P] [US5] Add the bypass request strings to options/locale/locale_en-US.json

**Checkpoint**: User Stories 1 to 5 work independently. Quickstart scenario 5 passes.

---

## Phase 8: User Story 6 - See every evaluation and exception in Rule Insights (Priority: P2)

**Goal**: Readers see every evaluation, its outcome and its per-rule details. Organization members see the same records across repositories.

**Independent Test**: Generate a pass, a failure, a bypass, an Evaluate-mode failure and an approved request in one repository. Open its Rule Insights and filter by ruleset, actor, outcome and branch. Each event appears with its time, actor, ref, commits, outcome and per-rule details, and the findings are masked.

### Tests for User Story 6

- [X] T071 [P] [US6] Add models/ruleset/evaluation_test.go covering the filters by ruleset, actor, outcome and branch, and the retention purge that removes rows older than EVALUATION_RETENTION_DAYS (FR-033)
- [X] T072 [US6] Extend tests/integration/api_ruleset_test.go with TestAPIRulesetEvaluations: pass, fail, bypassed, evaluate-fail and approved-request rows are listed, and their findings are masked (FR-030, FR-036)

### Implementation for User Story 6

- [X] T073 [US6] Extend models/ruleset/evaluation.go with list queries filtered by ruleset, actor, outcome, branch, `since` and `until`, for one repository and across an owner (FR-031). Scan within the `created_unix` range
- [X] T074 [US6] Extend services/ruleset/cron.go with the purge of evaluations older than EVALUATION_RETENTION_DAYS, and register it in services/cron/tasks.go. Depends on T067
- [X] T075 [P] [US6] Create routers/web/repo/rule_insights.go and templates/repo/rule_insights/. The page shows time, actor, ref, old and new commit, outcome and per-rule details with filters, and lists bypass requests with status and decision. Anyone with read access, including anonymous readers, can open it (FR-032, FR-038)
- [X] T076 [P] [US6] Create routers/web/org/rule_insights.go and templates/org/rule_insights.tmpl: the organization view across repositories, filterable by ruleset, actor, outcome, branch and repository. Organization members only (FR-039)
- [X] T077 [US6] Register the Rule Insights routes in routers/web/web.go. Depends on T075 and T076
- [X] T078 [US6] Add the evaluation structs in modules/structs/ruleset.go and the GET evaluations endpoints in routers/api/v1/repo/rulesets.go and routers/api/v1/org/rulesets.go. Register them in routers/api/v1/swagger/options.go and run `make generate-swagger`. Depends on T073
- [X] T079 [P] [US6] Add the Rule Insights strings to options/locale/locale_en-US.json

**Checkpoint**: User Stories 1 to 6 work independently. Quickstart scenario 6 passes.

---

## Phase 9: User Story 7 - Require an external check on pushes and pull requests (Priority: P3)

**Goal**: A repository admin adds an external check, an HTTP service that runs on pushes and pull request updates. Its result is a commit status `ruleset/<name>` that rulesets can require.

**Independent Test**: Add a check that points to an internal test service and use Test connection to see the status and body. Require `ruleset/<name>` in a ruleset and open a pull request. The check runs on the head commit. A non-2xx response makes the status a failure, with the first 1 KB shown.

### Tests for User Story 7

- [X] T080 [P] [US7] Add services/ruleset/external_check_test.go with httptest servers covering: the HMAC-SHA256 signature over `<timestamp>.<body>`; a 2xx response with a parseable body is success; a non-2xx or unparseable response is failure with the first 1 KB; up to 5 redirects are followed; a timeout is retried 3 times and then recorded as failure (FR-025 to FR-029)
- [X] T081 [US7] Extend tests/integration/api_ruleset_test.go with TestAPIRulesetExternalCheck: a check is added; Test connection returns the status and the first 4 KB of the body; the secret is never returned by list or get (FR-024, FR-026)

### Implementation for User Story 7

- [X] T082 [US7] Create models/ruleset/external_check.go with the External Check model. `External Check.name` uses letters, digits, `-` and `_`, up to 64 characters, unique per repository. `External Check.url` is HTTP or HTTPS, up to 2048 characters. `External Check.secret` is encrypted with modules/secret `EncryptSecret` and never returned after save (FR-024). Also the creator and timestamps
- [X] T083 [US7] Create services/ruleset/external_check.go with a dedicated HTTP client (10 s timeout, 5 redirects, 3 retries with backoff on timeout; not the webhook client), HMAC signing headers per contracts/external-check.md, the response handling table, the 4 KB Test connection body and the 1 KB failure detail. Publish the result as commit status `ruleset/<name>` with a target URL to the Rule Insights entry. Honor EXTERNAL_CHECKS_ENABLED. Depends on T082
- [X] T084 [US7] Create services/ruleset/init.go to register the external check queue, following services/actions/init.go. Use `queue.CreateSimpleQueue` (research.md, open items). Depends on T083
- [X] T085 [US7] Enqueue external checks for pushed targeted refs in routers/private/hook_post_receive.go. Depends on T084
- [X] T086 [US7] Enqueue external checks on pull request head updates in `UpdatePullsRefs` in services/pull/pull.go. Depends on T084
- [X] T087 [US7] Record external check added and removed events in services/ruleset/external_check.go and add the actions to models/audit/action.go (FR-041). Depends on T083
- [X] T088 [US7] Implement external check CRUD and Test connection in routers/web/repo/setting/external_checks.go, and register the route in routers/web/web.go. Depends on T082 and T083
- [X] T089 [P] [US7] Create the external check templates in templates/repo/settings/rulesets/ and the Test connection control in web_src/js/features/repo-rulesets.ts
- [X] T090 [US7] Add the external check endpoints to routers/api/v1/repo/rulesets.go (list without secret, create, delete, and test), with the structs in modules/structs/ruleset.go. Run `make generate-swagger`. Depends on T083
- [X] T091 [P] [US7] Add the external check strings to options/locale/locale_en-US.json
- [X] T092 [US7] Verify in services/ruleset/rules_pull.go that a required `ruleset/<name>` status that is missing or not `success` blocks the merge, including when the check is unreachable (spec edge cases). Add a test case to services/ruleset/rules_pull_test.go. Depends on T018

**Checkpoint**: All seven user stories work independently. Quickstart scenario 7 passes.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Lint, generated code, documentation and validation across the feature

- [X] T093 Run `make fmt` on the changed Go files, then `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates` for the changed files, fixing causes rather than disabling rules
- [X] T094 Run `make generate-swagger` after the last API change and confirm the generated output is current
- [X] T095 [P] Add the copyright header with the current year (2026) to every new .go file in models/ruleset, services/ruleset, modules/secretscan, modules/structs/ruleset.go, modules/setting/ruleset.go and routers/web/repo/ or routers/web/org/ files that are new
- [X] T096 [P] Note in the EXTERNAL_CHECKS_ENABLED comment in custom/conf/app.example.ini that check URLs can reach internal addresses (plan.md, Risks)
- [X] T097 Run the automated checks listed in quickstart.md, and confirm that with no ruleset the hook output and push behavior are unchanged (FR-042)
- [X] T098 Walk through quickstart.md scenarios 1 to 7 on a development build and record any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3 to 9)**: All depend on Foundational
  - US1 is the MVP and should land first
  - US2 and US3 are P1 and can follow US1 or run in parallel with it after Foundational
  - US4, US5 and US6 are P2, and US7 is P3
- **Polish (Phase 10)**: Depends on the stories that ship

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent of other stories
- **US2 (P1)**: Starts after Foundational. Independent of other stories
- **US3 (P1)**: Starts after Foundational. Independent. Its T052 extends `rules_refs.go` from T017
- **US4 (P2)**: Starts after Foundational. Independent
- **US5 (P2)**: Uses the blocked-push page from US2 (T043) and bypass entries from US3 (T050, T051)
- **US6 (P2)**: Starts after Foundational. Shows findings from US2 and bypasses from US3 and US5 once those exist
- **US7 (P3)**: Starts after Foundational. Its T092 uses the merge gate from US1 (T018)

### Within Each User Story

- Tests are written first and fail before the implementation
- Models before services, services before endpoints, endpoints before integration
- Each story is complete before the next priority starts

### Shared-File Notes

- `services/ruleset/evaluate.go` is extended by US2 (T042), US3 (T051), US4 (T057) and US5 (T065). Those tasks run in order
- `routers/web/web.go` and `routers/api/v1/api.go` are edited by several stories. Register routes in the order the stories are completed
- `options/locale/locale_en-US.json` is edited in each story (the only locale file touched)

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: T015 TestRulesetPushForce in tests/integration/ruleset_push_test.go
Task: T016 TestAPIRuleset in tests/integration/api_ruleset_test.go

# Rules and pages for US1 in different files:
Task: T017 Restrict deletions and Block force pushes in services/ruleset/rules_refs.go
Task: T018 Require a pull request and status checks in services/ruleset/rules_pull.go
Task: T026 Organization ruleset pages in routers/web/org/setting/rulesets.go
Task: T028 Repository ruleset pages in routers/web/repo/setting/rulesets.go
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart scenario 1 and TestRulesetPushForce
5. Continue with US2 and US3 (P1), then P2 and P3

### Incremental Delivery

1. Setup and Foundational: rulesets stored and evaluated, inert by default
2. US1: organization policy and inheritance (MVP)
3. US2 and US3: push protection and bypass for automation
4. US4 to US6: signatures, bypass requests and Rule Insights
5. US7: external checks
6. Polish: lint, generated code, quickstart validation

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- Each story is independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate that story on its own
- Out of scope, as the plan records: aligning the existing branch-protection signature check in services/asymkey/commit.go with key-based matching (plan.md, Risks)
