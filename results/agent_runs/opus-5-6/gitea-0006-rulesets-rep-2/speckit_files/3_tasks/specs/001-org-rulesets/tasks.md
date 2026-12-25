---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-org-rulesets/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The spec's success criteria (SC-002 to SC-007) are stated as test results, and plan.md defines a test strategy. Write each story's tests first where practical; follow `AGENTS.md`: fewest and fastest tests, unit before integration.

**Organization**: Tasks are grouped by user story so each can be delivered and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighboring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `FR-`, `SC-` and `D` numbers refer to spec.md; `R` numbers to research.md
- `data-model.md table.field` cites the canonical definition of a field. Apply its type, length, index, uniqueness, enum and validation as written there. `config` parameters are cited as `ruleset.config.<name>`

## Rules for every task

- Read the `docs/` guides `AGENTS.md` names for the area. Put the current year in copyright headers of new `.go` files, and edit only `options/locale/locale_en-US.json` for strings.
- `services/ruleset` must not import `services/pull`, `services/repository`, `services/release` or `services/context` (R2). `services/asymkey`, `services/audit`, `services/notify` and `services/repository/commitstatus` must not import `services/ruleset`, because it imports them.
- Never put a raw secret, a `fingerprint` or a violation `key` into an error, log line, template or API type.
- Build every page or API response that shows an evaluation, finding, request, check or ruleset through `services/ruleset/view.go` (R11).

---

## Phase 1: Setup

**Purpose**: Configuration and the database schema

- [ ] T001 [P] Add the `[ruleset]` section in `modules/setting/ruleset.go`, load it from `modules/setting/setting.go`, and document it in `custom/conf/app.example.ini` with the names, defaults and comments in contracts/git-and-web.md "Settings" (FR-058)
- [ ] T002 [P] Create `modelmigration/v29/v370.go` and register it as migration 370 in `modelmigration/migrations.go`. Declare local structs for all seven tables in data-model.md (`ruleset`, `ruleset_bypass_actor`, `ruleset_repo_exception`, `ruleset_evaluation`, `ruleset_bypass_request`, `ruleset_check`, `ruleset_check_result`) with every type, index and unique constraint it lists, and add the column defined by data-model.md `notification.ruleset_bypass_request_id`. The model tasks below must match these structs exactly
- [ ] T003 [P] Define the API types in `modules/structs/ruleset.go`: `Ruleset`, its create and edit options, `Evaluation`, `BypassRequest`, `Check`, `CheckTestResult` and their options, exactly as in contracts/rest-api.md "Types". Edit options use pointers so omitted fields stay unchanged

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Ruleset storage, targeting, the evaluator and evaluation records

**⚠️ CRITICAL**: No user story can start until this phase is complete

- [ ] T004 Create `models/ruleset/ruleset.go` with the `Ruleset` model, the typed `config` struct (all rule types and parameters, although rules arrive in later stories), and queries by owner, by repository, and all non-disabled rulesets for a repository including its organization's. Implement the fields per data-model.md `ruleset.owner_id`, data-model.md `ruleset.repo_id`, data-model.md `ruleset.name`, data-model.md `ruleset.enforcement`, data-model.md `ruleset.target`, data-model.md `ruleset.config`, data-model.md `ruleset.created_unix` and data-model.md `ruleset.updated_unix`
- [ ] T005 [P] Create `models/ruleset/bypass_actor.go` with queries by ruleset and a replace-all update, per data-model.md `ruleset_bypass_actor.ruleset_id`, data-model.md `ruleset_bypass_actor.actor_type` and data-model.md `ruleset_bypass_actor.actor_id`
- [ ] T006 [P] Create `models/ruleset/repo_exception.go` with set, remove, list by ruleset and lookup by repository, per data-model.md `ruleset_repo_exception.ruleset_id`, data-model.md `ruleset_repo_exception.repo_id`, data-model.md `ruleset_repo_exception.doer_id` and data-model.md `ruleset_repo_exception.created_unix`
- [ ] T007 [P] Create `models/ruleset/evaluation.go` with insert, get by ID, list by `push_uid` and paginated list by repository. Define the typed `details` struct with the caps in data-model.md `ruleset_evaluation.details`. Implement the columns per data-model.md `ruleset_evaluation.push_uid`, data-model.md `ruleset_evaluation.repo_id`, data-model.md `ruleset_evaluation.owner_id`, data-model.md `ruleset_evaluation.ruleset_id`, data-model.md `ruleset_evaluation.ruleset_name`, data-model.md `ruleset_evaluation.actor_id`, data-model.md `ruleset_evaluation.actor_deploy_key_id`, data-model.md `ruleset_evaluation.action_run_id`, data-model.md `ruleset_evaluation.ref_name`, data-model.md `ruleset_evaluation.old_commit_id`, data-model.md `ruleset_evaluation.new_commit_id`, data-model.md `ruleset_evaluation.pull_id`, data-model.md `ruleset_evaluation.outcome`, data-model.md `ruleset_evaluation.bypass_actor_type`, data-model.md `ruleset_evaluation.bypass_actor_id` and data-model.md `ruleset_evaluation.created_unix`
- [ ] T008 Implement repository and ref matching in `models/ruleset/target.go`: exclude wins over include, `~DEFAULT_BRANCH`, `~ALL`, `/`-separated globs, case-sensitive refs, lower-cased repository names (FR-003, R6). Take the default branch name as a parameter so callers can handle empty repositories. Per data-model.md `ruleset.config.repo_include`, data-model.md `ruleset.config.repo_exclude`, data-model.md `ruleset.config.ref_include` and data-model.md `ruleset.config.ref_exclude`. Cover precedence and special names with one table-driven test in `models/ruleset/target_test.go`
- [ ] T009 Create `services/ruleset/rule.go` with the update and batch input types (repository, doer, ref updates, Git environment, pull request, merged head commit), the violation type, and a registry in which each rule type supplies parameter validation and evaluation. An unregistered rule type is refused when saving and is an evaluation error otherwise, so stories can add rules without editing a shared switch
- [ ] T010 Implement `services/ruleset/commits.go`: new-commit ranges for existing and new refs per FR-020 and R6 (never `--not --all`), tag peeling, ancestor checks, and memoization within one push, all using the caller's Git environment
- [ ] T011 Implement `services/ruleset/bypass.go` with a matcher per actor type, starting with user (individual users only), team and repository admin through `access_model.IsUserRealRepoAdmin` (FR-024, R7). Site administrators and organization owners match only through an entry; organization owners do match a `repository_admin` entry. A match skips that ruleset only (FR-025)
- [ ] T012 Implement `Evaluate` and `DryRun` in `services/ruleset/evaluate.go` following plan.md "Evaluating an update". Requirements: return at once when disabled or nothing applies; collect all violations; treat an exception as Evaluate; save every evaluation of the batch in one transaction with a shared `push_uid` (FR-045); on error or failed save, reject for Active and log for Evaluate (FR-005, FR-010); apply the five-minute limit from R4; `DryRun` records nothing. Skip wikis, pull mirrors and refs other than branches and tags. Leave one step where US3 subtracts approved violations
- [ ] T013 [P] Define the ruleset, exception, check and bypass audit actions listed in contracts/git-and-web.md "Audit actions" in `models/audit/action.go`
- [ ] T014 Implement create, update, delete, exception set and remove, and all validation from data-model.md "Validation" in `services/ruleset/ruleset.go`. Enforce name uniqueness per data-model.md `ruleset.name`, the default per data-model.md `ruleset.enforcement`, actor scope per data-model.md `ruleset_bypass_actor.actor_type`, and reviewer teams per data-model.md `ruleset.config.reviewer_team_ids`. Count and insert under `globallock` in one transaction for `MAX_RULESETS_PER_OWNER` (FR-009, R13). Record audit events through `services/audit` (FR-053). Return typed errors naming the invalid field
- [ ] T015 [P] Test validation, defaults, the limit and duplicate names in `services/ruleset/ruleset_test.go`, with the package's `TestMain` in `services/ruleset/main_test.go`
- [ ] T016 [P] Test in `services/ruleset/evaluate_test.go` with a fake registered rule: Active, Evaluate, exception, bypass of one ruleset but not another, several refs with one rejected, and fail-closed on a rule error

**Checkpoint**: Rulesets can be stored and evaluated in code; nothing calls the evaluator yet

---

## Phase 3: User Story 1 - One organization policy for every repository (Priority: P1) 🎯 MVP

**Goal**: An organization owner sets one policy for many repositories, tries it in Evaluate and then enforces it on every way a ref can move. Repository admins cannot weaken it.

**Independent Test**: Create an organization ruleset with *Block force pushes*, *Restrict deletions* and *Require a pull request*. Confirm it is enforced in included repositories, ignored in excluded ones, and cannot be changed by a repository admin (quickstart scenario 1).

### Tests for User Story 1

- [ ] T017 [P] [US1] Write a table-driven test in `tests/integration/ruleset_ref_update_test.go` that tries each route in the R3 table against a blocking ruleset: HTTP, SSH, web editor, file API, merge, forced merge, automatic merge, update by merge and by rebase, fork sync, branch create, rename and delete, tag and release create and delete. Assert that the ref does not move and the ruleset and rule are named. Add cases for a multi-ref push and for branch protection combined with a ruleset (FR-004, FR-008)
- [ ] T018 [P] [US1] Write `tests/integration/ruleset_policy_test.go`: API create, read, update and delete by role, the Evaluate default, inherited rulesets returning 403 to repository admins, include and exclude, exceptions, and refused rename and default-branch change by web and API (FR-001, FR-006, FR-007)

### Rules

- [ ] T019 [P] [US1] Implement `deletion`, `non_fast_forward` and `creation` in `services/ruleset/rule_deletion.go`, `services/ruleset/rule_non_fast_forward.go` and `services/ruleset/rule_creation.go`, including tag peeling and the first-push exemption for creation (FR-011, R6)
- [ ] T020 [P] [US1] Implement `pull_request` in `services/ruleset/rule_pull_request.go`. Accept a push as a merge only under the three conditions in R3 (matching base, open and unmerged, stored `MergedCommitID` equals the new commit). Count approvals per FR-012 and R6. Allow creation that adds no commits, and exempt the first push. Validate per data-model.md `ruleset.config.rules.pull_request.required_approving_review_count`
- [ ] T021 [US1] Unit test these rules in `services/ruleset/rule_ref_test.go` and `services/ruleset/rule_pull_request_test.go`, including a `GITEA_PR_ID` that belongs to a head update, and dismissed, author, read-only and Actions-user approvals

### Enforcement

- [ ] T022 [US1] Add `GITEA_PR_HEAD_COMMIT_ID` in `modules/repository/env.go`, set it for merges in `services/pull/merge.go`, and pass it through `cmd/hook.go` to a new field in `HookOptions` in `modules/private/hook.go` (R3)
- [ ] T023 [US1] Call `Evaluate` for the whole batch in `HookPreReceive` in `routers/private/hook_pre_receive.go`, after every existing check has passed and using the quarantine environment. Skip wiki pushes. Format the rejection as in contracts/git-and-web.md "Git output" with a formatter in `services/ruleset/message.go` that web and API callers also use
- [ ] T024 [US1] In `services/repository/branch.go`, evaluate deletion of the old name plus creation of the new name in `RenameBranch`, and deletion in `DeleteBranch`, before the database transaction. Return the ruleset error as 403 in `routers/api/v1/repo/branch.go` and as a flash message in `routers/web/repo/branch.go`; check that deletion after merge reports it too
- [ ] T025 [P] [US1] In `services/release/release.go`, evaluate tag creation in `createTag` and tag deletion in `DeleteReleaseByID`. Return the ruleset error as 403 in `routers/api/v1/repo/release.go`, `routers/api/v1/repo/release_tags.go` and `routers/api/v1/repo/tag.go`, and as a message in `routers/web/repo/release.go`
- [ ] T026 [US1] Implement the coverage guard in `services/ruleset/policy_change.go` per R10: compare coverage before and after, consider only Active organization rulesets, ignore exceptions, and allow organization owners and site administrators
- [ ] T027 [US1] Call the guard from `ChangeRepositoryName` in `services/repository/transfer.go`, and from `SetRepoDefaultBranch` (add a doer parameter and update `routers/web/repo/setting/default_branch.go`) and default-branch rename in `services/repository/branch.go`. In `routers/api/v1/repo/repo.go`, check the rename and default-branch change together before applying either
- [ ] T028 [US1] Add the ruleset dry run to `CheckPullMergeable` in `services/pull/check.go` as a separate step that `forceMerge` cannot skip. Skip it for `MergeCheckTypeManually` and `MergeCheckTypeAuto`. Wrap failures in `ErrNotReadyToMerge` so automatic merges stay scheduled, and show the ruleset reason from `routers/web/repo/pull.go` and `routers/api/v1/repo/pull.go`
- [ ] T029 [US1] Show unmet Active requirements by ruleset in the merge box, never Evaluate results (FR-051), in `routers/web/repo/pull_merge_box.go`, `routers/web/repo/pull_merge_form.go`, `routers/web/repo/issue_view.go` and `templates/repo/issue/view_content/pull_merge_box.tmpl`
- [ ] T030 [US1] Offer a new branch when a direct commit would be blocked, in `PrepareCommitFormOptions` in `services/context/repo.go`, and report ruleset rejections clearly from `services/repository/files/update.go` and `services/repository/files/patch.go`

### API and pages

- [ ] T031 [US1] Create `services/ruleset/view.go`, which converts rulesets and evaluations to API types for a given viewer. Apply the FR-046 limits: bypass lists and repository patterns for admins and owners only, and finding details per FR-022. Include `effective_enforcement`. Test each viewer class in `services/ruleset/view_test.go`
- [ ] T032 [US1] Implement the ruleset endpoints and an unfiltered `GET …/rulesets/insights` for repositories in `routers/api/v1/org/ruleset.go` and `routers/api/v1/repo/ruleset.go`, per contracts/rest-api.md (FR-056). Register them in `routers/api/v1/api.go` with fixed paths before `{id}`, token scopes, and 404 when disabled. Add swagger types in `routers/api/v1/swagger/repo.go` and `routers/api/v1/swagger/options.go`, then run `make generate-swagger`
- [ ] T033 [US1] Build the settings pages: handlers in `routers/web/shared/ruleset/ruleset.go`; templates `templates/shared/ruleset/list.tmpl`, `templates/shared/ruleset/edit.tmpl`, `templates/org/settings/rulesets.tmpl` and `templates/repo/settings/rulesets.tmpl`; links in `templates/org/settings/navbar.tmpl` and `templates/repo/settings/navbar.tmpl`; routes in `routers/web/web.go`. Include targets, this story's rules, bypass actors, reviewer teams, exceptions, and the warnings in contracts/git-and-web.md "Pages". Show inherited rulesets read-only with *Evaluate (set by organization)*. Give each rule its own sub-template under `templates/shared/ruleset/rules/` so later stories add files
- [ ] T034 [US1] Add rule toggles and add/remove rows in `web_src/js/features/ruleset.ts`, register it in `web_src/js/index.ts`, and test the form logic in `web_src/js/features/ruleset.test.ts`
- [ ] T035 [US1] Add the basic Insights page (applicable rulesets and a paginated evaluation list) in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/insights.tmpl` and `templates/shared/ruleset/insights_table.tmpl`, with its route in `routers/web/web.go`. Owners need it to watch Evaluate results before US7 adds filters
- [ ] T036 [US1] Add clean-up queries in `models/ruleset/cleanup.go` for the "Deletion and transfer" table in data-model.md (actors, exceptions, evaluations, organization rulesets, reviewer team IDs). Call them from `services/repository/delete.go`, `services/repository/transfer.go`, `services/org/org.go`, `services/org/team.go`, `services/user/delete.go` and `services/asymkey/deploy_key.go`. They live in the model layer because `services/asymkey` cannot import `services/ruleset`. Test them in `models/ruleset/cleanup_test.go`, with the package's `TestMain` in `models/ruleset/main_test.go`

**Checkpoint**: Organization policy works end to end. This can be demonstrated alone, but plan.md considers a release useful only together with US2

---

## Phase 4: User Story 2 - Credentials are blocked at push time (Priority: P1)

**Goal**: A push that adds a credential is rejected before the ref moves. The contributor learns where it is, and its value is copied nowhere.

**Independent Test**: With *Push protection* Active, push a sample AWS key. Confirm rejection, a useful message, and that the full value appears in no page, API response, email, log or record (quickstart scenario 2).

### Tests for User Story 2

- [ ] T037 [P] [US2] Write `modules/secretscan/secretscan_test.go` and reference sets in `modules/secretscan/testdata/`: samples for every built-in pattern (100% found) and ordinary source changes (under 1% false detections) (SC-003), plus masking, fingerprint and redaction. Assemble samples at run time where a literal would trigger secret scanners
- [ ] T038 [P] [US2] Write `tests/integration/ruleset_push_protection_test.go` for the six acceptance scenarios, `*.sh -diff binary` in `.gitattributes`, a secret in a merge resolution, and page access by pusher, admin, owner, unrelated reader and anonymous visitor (FR-023)
- [ ] T039 [P] [US2] Write the leak test in `tests/integration/ruleset_leak_test.go`: push distinctive secrets through blocked, bypassed and Evaluate paths, then search all ruleset tables, API responses, pages and captured logs for the full value (SC-004)

### Implementation for User Story 2

- [ ] T040 [US2] Create `modules/secretscan/` with no database or Git access: 40 built-in patterns covering the FR-017 families in `patterns.go`, keyword prefilter and matching in `scan.go`, and masking, HMAC fingerprint and redaction in `mask.go`, per FR-021 and R4. Mask at most the last 4 characters, and nothing for values under 20 characters or private keys. Hash the whole private key block
- [ ] T041 [P] [US2] Let the `cat-file` batch reader accept environment variables, in `modules/git/catfile_batch.go`, `modules/git/catfile_batch_command.go`, `modules/git/catfile_batch_legacy.go` and `modules/git/catfile_batch_reader.go`, so quarantined objects are readable (R4). Extend `modules/git/catfile_batch_test.go`
- [ ] T042 [US2] Add new-blob enumeration (`diff-tree --raw -c -z` as given in R4) and added-line detection against all parents to `services/ruleset/commits.go`. Skip pure renames, blobs over 1 MB and binary content, and report the last two as not scanned (FR-019). Test merges, renames and binary detection in `services/ruleset/commits_test.go`
- [ ] T043 [US2] Implement `push_protection` in `services/ruleset/rule_push_protection.go`: combine built-in patterns (when `DEFAULT_SECRET_PATTERNS` is on) with custom ones, store capped findings per data-model.md `ruleset_evaluation.details`, and redact stored paths. Validate data-model.md `ruleset.config.rules.push_protection.custom_patterns`, narrowed by R4: at most 100 per ruleset, 500 characters each, must compile and not match the empty string (FR-018)
- [ ] T044 [US2] Extend `services/ruleset/message.go` with findings (10 printed, then a count) and one link to the first blocking evaluation, per contracts/git-and-web.md "Git output"
- [ ] T045 [US2] Add `/{owner}/{repo}/rulesets/blocked/{id}` in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/blocked.tmpl` and `routers/web/web.go`. Show every evaluation with the same `push_uid`, rotation advice, and no link to rejected commits. Everyone outside FR-022 gets the standard not-found response, including for IDs that exist
- [ ] T046 [US2] Add the *Push protection* form section with custom pattern rows in `templates/shared/ruleset/rules/push_protection.tmpl` and `web_src/js/features/ruleset.ts`, and show permitted finding details in `templates/shared/ruleset/insights_table.tmpl`

**Checkpoint**: Both P1 stories work. This is the smallest useful release

---

## Phase 5: User Story 3 - Ask for and grant a one-off exception (Priority: P2)

**Goal**: A blocked contributor asks for an exception, a reviewer decides, and the approval covers only what was approved.

**Independent Test**: Block a push with a test-fixture secret, request a bypass, approve it as another user, rebase and push successfully, then confirm that a different secret is still blocked (quickstart scenario 3).

**Depends on**: US1 and US2

### Tests for User Story 3

- [ ] T047 [P] [US3] Unit test approval matching in `services/ruleset/bypass_request_test.go`: keys per rule, rebased secret, different file, extra violation, one-time use, 24-hour and 7-day expiry, duplicate requests, self-approval, and refused Actions and deploy key doers
- [ ] T048 [P] [US3] Write `tests/integration/ruleset_bypass_request_test.go`: creation by page, API and push option, the eight acceptance scenarios, concurrent decisions, two concurrent pushes using one single-use approval, and a captured email with no secret

### Implementation for User Story 3

- [ ] T049 [US3] Create `models/ruleset/bypass_request.go` with conditional updates for deciding and consuming (R8). Implement data-model.md `ruleset_bypass_request.repo_id`, data-model.md `ruleset_bypass_request.ruleset_id`, data-model.md `ruleset_bypass_request.evaluation_id`, data-model.md `ruleset_bypass_request.requester_id`, data-model.md `ruleset_bypass_request.ref_name`, data-model.md `ruleset_bypass_request.reason`, data-model.md `ruleset_bypass_request.violations`, data-model.md `ruleset_bypass_request.dedup_hash`, data-model.md `ruleset_bypass_request.status`, data-model.md `ruleset_bypass_request.has_reusable`, data-model.md `ruleset_bypass_request.has_one_time`, data-model.md `ruleset_bypass_request.one_time_used`, data-model.md `ruleset_bypass_request.decider_id`, data-model.md `ruleset_bypass_request.decided_unix`, data-model.md `ruleset_bypass_request.decision_comment` and data-model.md `ruleset_bypass_request.expires_unix`. Extend `models/ruleset/cleanup.go` for deleted rulesets, repositories and users
- [ ] T050 [US3] Implement create, decide, match and expire in `services/ruleset/bypass_request.go`. Create under `globallock` with the deduplication hash; redact reason and comment with built-in and the ruleset's custom patterns; restrict requesters and deciders per FR-028 and FR-030; record the approve and deny audit events
- [ ] T051 [US3] In `services/ruleset/evaluate.go`, subtract violations covered by valid approvals, and consume one-time approvals in the same transaction as the records, only if the whole batch passes. Losing the race rejects the update. Record `request_ids` and the *bypassed* outcome (FR-031, FR-032). `DryRun` honors approvals without consuming them
- [ ] T052 [US3] Add `ruleset.bypass-reason` to `modules/private/pushoptions.go`, create requests from it in `routers/private/hook_pre_receive.go`, and print the request number or the no-reviewers message through `services/ruleset/message.go`
- [ ] T053 [US3] Add request-created and request-decided methods to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`. Add the source `NotificationSourceRulesetBypass` and data-model.md `notification.ruleset_bypass_request_id` to `models/activities/notification.go`; handle them in `services/uinotification/notify.go`, `services/convert/notification.go` and `templates/user/notification/notification_div.tmpl`. Notify only reviewers who can read the repository, and the requester on decision (FR-033, FR-034)
- [ ] T054 [US3] Send mail for both events in `services/mailer/mail_ruleset.go` and `services/mailer/notify.go`, with `templates/mail/repo/ruleset_bypass.tmpl` and `templates/mail/repo/ruleset_bypass.devtest.yml`. Include repository, ref, rule, redacted reason and masked finding only
- [ ] T055 [US3] Implement the `bypass-requests` endpoints in `routers/api/v1/repo/ruleset.go` and `routers/api/v1/api.go`, with the 200, 201 and 409 cases in contracts/rest-api.md. Extend `services/ruleset/view.go` with redacted requests and `scope`, then run `make generate-swagger`
- [ ] T056 [US3] Add the request form per ruleset and the decision form to `templates/repo/ruleset/blocked.tmpl` and `routers/web/repo/ruleset.go`, open to eligible reviewers. State whether approval is reusable for 24 hours, valid for one update, or both. Hide the form when the ruleset has no reviewers
- [ ] T057 [US3] Register the every-minute task `update_ruleset_requests_and_checks` in `services/cron/tasks_extended.go`, with its settings in `custom/conf/app.example.ini` and its admin dashboard strings. It updates expired request statuses; US6 adds pending checks

**Checkpoint**: Blocks can be resolved without weakening the ruleset

---

## Phase 6: User Story 4 - Signed commits recognized whatever the git email (Priority: P2)

**Goal**: A registered key is enough even if the commit email is unknown, and nobody can sign as a colleague.

**Independent Test**: Push commits signed with a registered key using a recognized, an unrecognized and another account's email. Compare results and Insights records (quickstart scenario 4).

**Depends on**: US1

### Tests for User Story 4

- [ ] T058 [P] [US4] Unit test signer lookup in `services/asymkey/signer_test.go` for SSH and GPG: verified, unverified, unknown, expired, subkey, deploy and principal keys, inactive owner, and instance and trusted keys
- [ ] T059 [P] [US4] Write `tests/integration/ruleset_signature_test.go` for the quickstart scenario 4 table and for merge methods without an instance signing key, with fast-forward still allowed

### Implementation for User Story 4

- [ ] T060 [P] [US4] Refuse upload of a GPG key whose primary key carries a revocation in `models/asymkey/gpg_key_add.go`, and test it in `models/asymkey/gpg_key_test.go` (R5)
- [ ] T061 [US4] Implement signer-first verification in `services/asymkey/signer.go` with lookup helpers in `models/asymkey/`, per the rules in R5. Leave `ParseCommitWithSignature` unchanged because it drives the commit badge
- [ ] T062 [US4] Implement `required_signatures` in `services/ruleset/rule_required_signatures.go` (FR-014 to FR-016): email rules, the option in data-model.md `ruleset.config.rules.required_signatures.require_signer_identity`, evidence capped per data-model.md `ruleset_evaluation.details`, and the acting user for Gitea-signed commits. Messages follow contracts/git-and-web.md: never name the other account, and link to key verification for unverified keys. Test email cases in `services/ruleset/rule_required_signatures_test.go`
- [ ] T063 [US4] Block merge methods that would create an unsigned commit in the dry run (`services/pull/check.go`), using `SignMerge` per method, and show each reason beforehand in `routers/web/repo/pull_merge_form.go` and `routers/web/repo/issue_view.go`
- [ ] T064 [US4] Add the form section in `templates/shared/ruleset/rules/required_signatures.tmpl`. Show the signer and key as verified and the author and committer as claimed in `templates/shared/ruleset/insights_table.tmpl` (FR-049)

**Checkpoint**: Signature enforcement no longer depends on commit emails

---

## Phase 7: User Story 5 - Release automation keeps working safely (Priority: P2)

**Goal**: Trusted release workflows and named deploy keys can bypass a ruleset; workflows from unmerged branches cannot.

**Independent Test**: Run a release workflow from a tag on `main` and confirm its push is accepted. Push a modified workflow on an unmerged branch and confirm its push to `main` is blocked (quickstart scenario 5).

**Depends on**: US1

### Tests for User Story 5

- [ ] T065 [P] [US5] Unit test the trust conditions in `services/ruleset/bypass_actions_test.go`: other repository, `pull_request*` events, a pull request in the `workflow_run` chain, unmerged commit, unmerged workflow, older runs without workflow data, required scoped workflows, tag-only rulesets
- [ ] T066 [P] [US5] Write `tests/integration/ruleset_actions_test.go`: a push with an automatic token from a trusted and an untrusted run, and a push with a listed and an unlisted deploy key

### Implementation for User Story 5

- [ ] T067 [US5] Implement the `gitea_actions` matcher in `services/ruleset/bypass_actions.go` per FR-026 and every condition in R7, and register it in `services/ruleset/bypass.go`. Anything unreadable does not match
- [ ] T068 [US5] Add the `deploy_key` matcher in `services/ruleset/bypass.go` using the key ID from the doer's data. It covers deploy tokens too. Accept it only in repository rulesets for a key of that repository, per data-model.md `ruleset_bypass_actor.actor_id`
- [ ] T069 [US5] Record workflow, run and triggering user, or the deploy key, in the evaluation in `services/ruleset/evaluate.go` (FR-027). Return them in `bypass` from `services/ruleset/view.go` and show them in `templates/shared/ruleset/insights_table.tmpl`
- [ ] T070 [US5] Offer **Gitea Actions** and, for repository rulesets, deploy keys in the bypass section of `templates/shared/ruleset/edit.tmpl` and `routers/web/shared/ruleset/ruleset.go`

**Checkpoint**: *Require a pull request* can be adopted without breaking releases

---

## Phase 8: User Story 6 - Required status checks and external checks (Priority: P2)

**Goal**: Merging and pushing can require commit statuses and the answer of a policy service, which nobody can forge or substitute.

**Independent Test**: Register a check pointing at a test service, require it, open a pull request, and confirm that merging is allowed only after the service returns success for the head commit (quickstart scenario 6).

**Depends on**: US1. The every-minute cron task comes from T057; if US3 is not done, register it here

### Tests for User Story 6

- [ ] T071 [P] [US6] Unit test the runner in `services/ruleset/check_test.go` with a local HTTP server: signature, payload, redirects to the same and another host, more than 5 redirects, retries, timeout, unreadable and oversized bodies, `pending` until the deadline, a late answer from an older run, and a refused address
- [ ] T072 [P] [US6] Write `tests/integration/ruleset_check_test.go`: the seven acceptance scenarios, forged `ruleset/` statuses with case and space variants, name conflicts in both directions, refused removal, response text visibility by role, and a push to the head during a merge

### Implementation for User Story 6

- [ ] T073 [US6] Create `models/ruleset/check.go` per data-model.md `ruleset_check.owner_id`, data-model.md `ruleset_check.repo_id`, data-model.md `ruleset_check.lower_name`, data-model.md `ruleset_check.name`, data-model.md `ruleset_check.url`, data-model.md `ruleset_check.secret_encrypted` and data-model.md `ruleset_check.created_unix`. Extend `models/ruleset/cleanup.go` for deleted repositories and organizations, and rename conflicting checks on transfer in `services/repository/transfer.go` (R9)
- [ ] T074 [P] [US6] Create `models/ruleset/check_result.go` with run-scoped conditional updates and a query for due rows, per data-model.md `ruleset_check_result.check_id`, data-model.md `ruleset_check_result.repo_id`, data-model.md `ruleset_check_result.commit_sha`, data-model.md `ruleset_check_result.run_uid`, data-model.md `ruleset_check_result.state`, data-model.md `ruleset_check_result.description`, data-model.md `ruleset_check_result.target_url`, data-model.md `ruleset_check_result.response_status`, data-model.md `ruleset_check_result.response_excerpt`, data-model.md `ruleset_check_result.ref_name`, data-model.md `ruleset_check_result.before_sha`, data-model.md `ruleset_check_result.pull_id`, data-model.md `ruleset_check_result.pusher_id`, data-model.md `ruleset_check_result.next_attempt_unix`, data-model.md `ruleset_check_result.deadline_unix` and data-model.md `ruleset_check_result.updated_unix`
- [ ] T075 [P] [US6] Reserve `ruleset/` in `services/repository/commitstatus/commitstatus.go`, after trimming and ignoring case, with a separate entry point for the check runner. Return 422 from `routers/api/v1/repo/status.go`; log and skip in `services/actions/commit_status.go`. Add the system user that authors check statuses in `models/user/user_system.go` and `models/user/user.go` (FR-038)
- [ ] T076 [US6] Move `GetLatestPullCommitStatuses` from `services/pull/commit_status.go` to `services/repository/commitstatus/commitstatus.go` and update its callers, so `services/ruleset` can use it (R2)
- [ ] T077 [US6] Implement add, list, remove and test in `services/ruleset/check.go` (FR-035, FR-036, FR-042): validate name and URL, encrypt the secret, refuse conflicting names in both directions under a lock on the owner, refuse removal while a ruleset lists the check (FR-044), refuse disallowed addresses with the setting to change (FR-039), and record audit events
- [ ] T078 [US6] Implement the runner and the unique queue `ruleset_check` in `services/ruleset/check_runner.go` per contracts/external-check.md, R9, FR-040, FR-041, FR-043 and FR-057. Use `egress.NewWebhookPolicy()`, sign the raw body, and store the result before publishing `ruleset/<name>`, so an automatic merge started by the status sees it. Start the queue from `routers/init.go` and queue due rows from the cron task in `services/cron/tasks_extended.go`
- [ ] T079 [US6] Start checks from `services/ruleset/notifier.go` on pushes and ref creation for targeted refs, and when a pull request is opened, reopened, synchronized or retargeted (FR-037). Register the notifier in `routers/init.go`. Store results in the base repository for fork pull requests
- [ ] T080 [US6] Implement `required_status_checks` in `services/ruleset/rule_status_checks.go`: judge external checks on the stored result, never the status. Use the merged head commit for merges and the pushed commit for direct pushes, and exempt the first push (FR-013). Validate data-model.md `ruleset.config.rules.required_status_checks.contexts` and data-model.md `ruleset.config.rules.required_status_checks.check_ids`. Test in `services/ruleset/rule_status_checks_test.go`
- [ ] T081 [US6] Implement the `checks` endpoints for organizations and repositories in `routers/api/v1/org/ruleset.go`, `routers/api/v1/repo/ruleset.go` and `routers/api/v1/api.go`. Never return the secret. Run `make generate-swagger`
- [ ] T082 [US6] Add check management with *Test connection* in `templates/shared/ruleset/checks.tmpl` and `routers/web/shared/ruleset/check.go`, and the rule section in `templates/shared/ruleset/rules/required_status_checks.tmpl`
- [ ] T083 [US6] Show failed, missing and pending checks in `templates/repo/issue/view_content/pull_merge_box.tmpl` and `routers/web/repo/pull_merge_box.go`: response status for readers, the 1 KB excerpt as plain text for managers only (FR-043). Add the re-run route for users with write access in `routers/web/repo/ruleset.go` and `routers/web/web.go`

**Checkpoint**: Required checks cannot be satisfied by anyone except the configured service

---

## Phase 9: User Story 7 - See every evaluation and exception (Priority: P3)

**Goal**: Contributors, owners and auditors can find what was blocked or bypassed, by whom and why, without seeing what they may not.

**Independent Test**: Produce one passing, failing, bypassed and evaluate-fail evaluation. Check that each appears with the correct details for an admin, a contributor, a reader and an outsider (quickstart scenario 7).

**Depends on**: US1. Request details need US3

### Tests for User Story 7

- [ ] T084 [P] [US7] Write `tests/integration/ruleset_insights_test.go`: each filter by page and API, the four viewer classes, anonymous access to a public repository, and an organization member who must find no trace of an unreadable repository in rows, totals or filter choices (FR-046 to FR-048)

### Implementation for User Story 7

- [ ] T085 [US7] Add filters for ruleset, actor, outcome and branch to `models/ruleset/evaluation.go`. In `services/ruleset/insights.go`, build repository and organization queries, with organization rows, totals and filter choices all from one query joined with `AccessibleRepositoryCondition` for the code unit
- [ ] T086 [US7] Add the filters to the repository endpoint and implement `GET /orgs/{org}/rulesets/insights` for members in `routers/api/v1/repo/ruleset.go`, `routers/api/v1/org/ruleset.go` and `routers/api/v1/api.go`, then run `make generate-swagger`
- [ ] T087 [US7] Add filters to `templates/repo/ruleset/insights.tmpl`, and create the organization page in `routers/web/org/ruleset.go`, `templates/org/ruleset/insights.tmpl` and `routers/web/web.go`, with a link in `templates/org/menu.tmpl`
- [ ] T088 [US7] List bypass requests with status, reason, decision, decider and every push that used them in `templates/shared/ruleset/requests_table.tmpl` and `routers/web/repo/ruleset.go` (FR-048)
- [ ] T089 [P] [US7] Add retention in `services/ruleset/cleanup.go` and register `delete_old_ruleset_evaluations` in `services/cron/tasks_extended.go` with its settings in `custom/conf/app.example.ini` and its strings, following `delete_old_audit_events`; 0 keeps rows forever (FR-050)

**Checkpoint**: All stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T090 [P] Add the metrics listed in contracts/git-and-web.md "Metrics" in `services/ruleset/metrics.go` and register them in `routers/web/web.go` beside the existing collector when metrics are enabled. Labels must not contain secret, repository or user values (FR-054)
- [ ] T091 [P] Complete the evasion suite in `tests/integration/ruleset_evasion_test.go`: one case per route in SC-002, plus R3, R5, R7 and R9 routes that the story tests do not already cover
- [ ] T092 Extend `tests/integration/ruleset_leak_test.go` with bypass reasons, captured mail and Insights pages (SC-004)
- [ ] T093 [P] Add a benchmark of a 100-commit push with all rules and patterns in `services/ruleset/evaluate_bench_test.go`, and fix anything that breaks the 2-second budget (SC-007)
- [ ] T094 [P] Add one Playwright flow in `tests/e2e/ruleset.test.ts`: create an organization ruleset with several rules, reopen it, and see it read-only in a repository
- [ ] T095 Add a case to `tests/integration/ruleset_policy_test.go` for `ENABLED = false`: no enforcement, 404 on pages and APIs, no check calls, and data kept (FR-052)
- [ ] T096 [P] Comment the helpers that skip hooks in `modules/git/branch.go` and tag creation and deletion in `services/release/release.go`, saying in one short line that callers must evaluate rulesets
- [ ] T097 Run `make fmt`, `make generate-swagger`, `make swagger-validate`, `make lint-go lint-js lint-css lint-templates` and `make test-migration`, and fix what they report in the files changed by this feature
- [ ] T098 Run every automated check and manual scenario in `specs/001-org-rulesets/quickstart.md`. Run the integration tests on PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`, and report anything that could not be run

---

## Dependencies & Execution Order

```text
Setup ──▶ Foundational ──▶ US1 ─┬─▶ US2 ──▶ US3
                                ├─▶ US4
                                ├─▶ US5
                                ├─▶ US6
                                └─▶ US7 (request details need US3)
All stories ──▶ Polish
```

- **Setup**: T001, T002 and T003 are independent.
- **Foundational**: T004 → T005, T006, T007 → T008 → T009 → T010, T011 → T012. T014 needs T009 and T013.
- **US1** blocks every other story, because it connects the evaluator to real updates and adds the forms and API the others extend.
- **Within US1**: rules and T022 → T023 → the other enforcement tasks. T026 → T027. T031 → T032, T035. T033 → T034.
- **Within US2**: T040, T041 → T042 → T043 → output and pages.
- **Within US3**: T049 → T050 → T051 → T052, T053 → T054, T055 → T056.
- **Within US4**: T061 → T062 → T063, T064.
- **Within US6**: T073, T074, T075, T076 → T077 → T078 → T079, T080 → API and pages.
- **Polish**: T090 touches counters in every story; T097 and T098 come last.

US2, US4, US5 and US6 can proceed in parallel after US1. They still share `services/ruleset/evaluate.go`, `services/ruleset/view.go`, `templates/shared/ruleset/insights_table.tmpl`, `routers/web/web.go`, `routers/api/v1/api.go`, the generated swagger file and the locale file, so merge those edits one story at a time.

## Parallel Examples

```text
Foundational: T005, T006, T007 and T013, once T004 exists
US1: T017 + T018; then T019 + T020
US2: T037 + T038 + T039; then T040 + T041
US3: T047 + T048
US4: T058 + T059 + T060
US5: T065 + T066
US6: T071 + T072; then T073 + T074 + T075
US7: T084 + T089
Polish: T090 + T091 + T093 + T094 + T096
```

## Implementation Strategy

1. **MVP**: Setup, Foundational and US1. Stop and run quickstart scenario 1.
2. **First useful release**: add US2, also P1, and run quickstart scenario 2.
3. **Add the P2 stories** in any order or in parallel: US3 makes blocking practical, US4 removes false signature blocks, US5 unblocks releases, US6 adds policy services.
4. **Add US7**, then finish Polish.

## Notes

Decisions made while generating these tasks, since nobody was available to confirm them:

- Basic Insights (list and repository API, no filters) moved from US7 to US1, because US1 asks owners to watch Evaluate results before enforcing.
- Migration 370 creates all tables at once, while the models for requests and checks arrive with US3 and US6. If other migrations land on `main` first, take the next free number.
- Clean-up queries are in `models/ruleset/cleanup.go`, not `services/ruleset/cleanup.go` as in plan.md, to avoid an import cycle through `services/asymkey`. The service file keeps retention only.
- Small files were added to the plan's layout to keep stories apart: `rule.go`, `message.go`, `view.go`, `bypass_actions.go` and `check_runner.go`.
- Changes to `custom/conf/app.example.ini` need a companion pull request in the documentation repository. That is a separate change outside this checkout.
- D1 to D11 in spec.md and "Decisions for the Product Owner" in plan.md still need confirmation; these tasks implement them as written.
