# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's testing strategy (plan.md Technical Context, research.md R14, quickstart.md automated checks) requires unit, integration, migration and one e2e test. Each story phase lists its tests before its implementation. Keep each test to the behaviour named in its task.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions
- Constrained fields cite `data-model.md` and the exact `Entity.field` they implement

## Path Conventions

Single Gitea codebase, backend-led (plan.md Structure Decision). Paths are relative to the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Read the repository guides and confirm the migration number before any code change

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` before starting any task in later phases (AGENTS.md)
- [X] T002 [P] Confirm `modelmigration/migrations.go` lists `v369` as the last migration so that `modelmigration/v29/v370.go` is the next free number (research.md R14)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, settings, the evaluation pipeline and the pre-receive wiring that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Add the `[ruleset]` settings section with `ENABLED` (true), `MAX_PER_OWNER` (75), `INSIGHTS_RETENTION_DAYS` (180) and `BUILTIN_SECRET_PATTERNS` (true) in `modules/setting/ruleset.go`, and load it from `modules/setting/setting.go` (FR-013, FR-038, FR-043, FR-044)
- [X] T004 [P] Add API request and response structs in `modules/structs/ruleset.go`: ruleset, rule, bypass entry, create and edit options, evaluation, bypass request, external check, create and edit check options, and test result, shaped per `contracts/rest-api.md`
- [X] T005 [P] Create `models/ruleset/ruleset.go`: XORM struct, enforcement constants, and get, list, insert, update and delete queries. Validation requires exactly one owner and a name that is unique per owner. Constraints: `data-model.md` `ruleset.name`, `ruleset.org_id`, `ruleset.repo_id`, `ruleset.enforcement` (default `evaluate`), `ruleset.repo_include`, `ruleset.repo_exclude` (organization rulesets only)
- [X] T006 [P] Create `models/ruleset/evaluation.go`: evaluation struct, outcome constants `pass`, `fail`, `bypassed`, `evaluate_fail`, write-once insert and list queries. Constraints: `data-model.md` `ruleset_evaluation.outcome`, `ruleset_evaluation.details`, `ruleset_evaluation.created_unix`
- [X] T007 [P] Create `models/ruleset/bypass_request.go`: request struct, status constants `pending`, `approved`, `denied`, `expired`, and a conditional decide query `UPDATE ... WHERE id = ? AND status = 'pending'` that returns the affected row count (research.md R10). Constraints: `data-model.md` `ruleset_bypass_request.status`, `ruleset_bypass_request.reason`, `ruleset_bypass_request.expires_unix`
- [X] T008 [P] Create `models/ruleset/external_check.go`: check struct, queries, and uniqueness on (`repo_id`, `name`). Constraints: `data-model.md` `external_check.name`, `external_check.url`, `external_check.timeout_seconds` (default 10), `external_check.secret_encrypted` (required on create, optional on edit)
- [X] T009 Create `modelmigration/v29/v370.go` that creates the tables `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request` and `external_check` with the indexes in `data-model.md` Migration, and register it in `modelmigration/migrations.go`. Depends on T005 to T008
- [X] T010 [P] Create `modelmigration/v29/v370_test.go` modelled on `modelmigration/v29/v369_test.go`, per `docs/testing.md`. Depends on T009
- [X] T011 [P] Add ruleset audit action constants in `models/audit/action.go` and event definitions in `services/audit/event.go` for ruleset create, edit and delete, bypass decisions, and external check add, edit and remove (FR-045)
- [X] T012 Create `services/ruleset/evaluate.go`: the entry point that evaluates one updated ref (repository, pusher, ref, old commit, new commit). It collects repository rulesets and inherited organization rulesets, skips `disabled`, and applies each one: `active` blocks on failure, `evaluate` records `evaluate_fail` and does not block (FR-005). It returns one verdict per ref. Constraints: `data-model.md` `ruleset.enforcement`, `ruleset_evaluation.outcome`. Depends on T005, T006
- [X] T013 [P] Create `services/ruleset/target.go`: match repository include and exclude patterns (organization rulesets), and branch and tag include and exclude patterns, with the default branch included by pattern (FR-003). Constraints: `data-model.md` `ruleset.repo_include`, `ruleset.repo_exclude`, `ruleset.ref_include`, `ruleset.ref_exclude`
- [X] T014 [P] Create `services/ruleset/target_test.go`: unit tests for include and exclude, default-branch matching by pattern, and branch versus tag refs. Depends on T013
- [X] T015 Wire `services/ruleset` into `routers/private/hook_pre_receive.go`: evaluate each updated ref before the branch and tag handlers run, reject only the refs that fail, skip everything when `[ruleset] ENABLED` is false, and write evaluation rows in a short transaction that is separate from the rejection path (research.md R1, R2). Print a basic rejection block for each failing ref. Depends on T003, T012, T006

**Checkpoint**: Foundation ready. Models, migration, evaluation pipeline and pre-receive wiring are in place. User story work can now proceed.

---

## Phase 3: User Story 1 - Organization owner sets one policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates an organization ruleset in Evaluate mode, targets many repositories, and switches it to Active. Repository admins cannot weaken it. Repository rulesets stack on top of it.

**Independent Test**: Create an organization ruleset that targets two repositories and a branch pattern. Confirm both repositories list it as inherited and a non-matching repository does not. Switch it to Active, confirm a direct push to a matching branch is rejected, and confirm a repository admin cannot disable or downgrade it.

### Tests for User Story 1 ⚠️

- [X] T016 [P] [US1] Unit tests in `services/ruleset/evaluate_test.go`: Evaluate mode records `evaluate_fail` without blocking, Active blocks, Disabled is skipped, and a repository ruleset must pass alongside the inherited organization ruleset (FR-005, FR-007, US1 scenario 4)
- [X] T017 [P] [US1] Integration test in `tests/integration/ruleset_org_test.go`: create an organization ruleset via the API (Evaluate, push accepted and recorded), switch it to Active (push rejected naming the ruleset), and confirm a repository admin's PATCH that disables or downgrades it returns 403. Finish under 2 seconds
- [ ] T018 [P] [US1] E2E test in `tests/e2e/ruleset.test.e2e.ts`: create a repository ruleset from the settings page using semantic locators. Finish under 4 seconds
- [ ] T019 [P] [US1] Vitest unit tests in `web_src/js/features/ruleset/rule-editor.test.ts` for adding a rule and setting its approval count

### Implementation for User Story 1

- [X] T020 [US1] Create `services/ruleset/ruleset.go`: create, edit and delete for organization and repository rulesets. Limit each owner to `[ruleset] MAX_PER_OWNER` rulesets and refuse with a message that names the limit (FR-043). Record audit events (FR-045). Constraints: `data-model.md` `ruleset.name`, `ruleset` Validation (owner limit)
- [X] T021 [US1] Create `services/ruleset/rules.go`: validate rule types `restrict_deletion`, `block_force_push`, `restrict_creation`, `require_pull_request` (approvals int), `required_status_checks` (contexts), `require_signed_commits`, `push_protection` (custom_patterns). Reject unknown types. Constraints: `data-model.md` `ruleset.rules` (rule types and params)
- [X] T022 [US1] In `services/ruleset/ruleset.go`, refuse repository-admin changes that disable, lower to Evaluate, or remove the effect of an inherited Active organization ruleset. Repository rulesets may only add rules (FR-007, SC-009). Constraints: `data-model.md` `ruleset.enforcement`, `ruleset.bypass`
- [X] T023 [P] [US1] Create `routers/api/v1/org/ruleset.go`: list (members), create (201, owners), get, patch (200), delete (204, owners), per `contracts/rest-api.md`
- [X] T024 [US1] Create `routers/api/v1/repo/ruleset.go`: list including inherited organization rulesets marked as inherited (anonymous on public repositories), create (201, admins), get, patch (200, 403 for weakening per T022), delete (204). Per `contracts/rest-api.md`
- [X] T025 [US1] Register the organization and repository ruleset routes in `routers/api/v1/api.go`, add response registrations in `routers/api/v1/swagger/ruleset.go` and request bodies in `routers/api/v1/swagger/options.go`, then run `make generate-swagger`. Depends on T023, T024
- [X] T026 [US1] Create organization settings pages: `routers/web/org/ruleset.go` (list, create, edit, delete) and `templates/org/settings/rulesets/list.tmpl` and `edit.tmpl`. Use `tw-*` utilities and follow `docs/guidelines-frontend.md`
- [X] T027 [US1] Create repository settings pages: `routers/web/repo/setting/ruleset.go` (list with inherited rulesets read-only, create, edit, delete) and `templates/repo/settings/rulesets/list.tmpl` and `edit.tmpl`. Register routes in `routers/web/web.go`
- [X] T028 [US1] Create `web_src/js/features/ruleset/rule-editor.ts` for adding and removing rules and the approval count field. Register it in `web_src/js/index.ts`
- [X] T029 [US1] Add UI and error strings for rulesets to `options/locale/locale_en-US.json` only (AGENTS.md)

**Checkpoint**: User Story 1 is fully functional. An org owner can define, inherit, evaluate and activate a ruleset, and repository admins cannot weaken it.

### Parallel Example: User Story 1

```bash
# Tests in parallel:
Task: "Unit tests in services/ruleset/evaluate_test.go"
Task: "Integration test in tests/integration/ruleset_org_test.go"
Task: "Vitest unit tests in web_src/js/features/ruleset/rule-editor.test.ts"

# Routers in parallel (different files):
Task: "Create routers/api/v1/org/ruleset.go"
Task: "Create routers/api/v1/repo/ruleset.go"
```

---

## Phase 4: User Story 2 - Credentials are blocked at push time (Priority: P1)

**Goal**: A push that adds a built-in or custom secret pattern to a targeted branch is rejected before the ref moves. The output names the ruleset, rule, file and line, and links to a blocked push page that shows the masked value.

**Independent Test**: Enable push protection on a targeted branch. Push a commit that adds a known test credential. Confirm the push is rejected, the branch head is unchanged, and the blocked page lists the finding with file, line, type and commit. Push a commit that removes the secret and confirm it is accepted.

### Tests for User Story 2 ⚠️

- [X] T030 [P] [US2] Unit tests in `modules/secretscan/scan_test.go`: each built-in category matches, only added lines are scanned, binary and over-1 MB inputs are skipped, custom patterns report their name as the type, and `BUILTIN_SECRET_PATTERNS = false` turns off built-in patterns only (FR-013, FR-014)
- [X] T031 [P] [US2] Integration test in `tests/integration/ruleset_push_protection_test.go`: a push that adds a test credential is rejected, the branch head does not move, the output contains ruleset, rule, file, line and details URL, and a removal push is accepted. Finish under 2 seconds

### Implementation for User Story 2

- [X] T032 [P] [US2] Create `modules/secretscan/patterns.go`: the 40 built-in patterns that cover every category in FR-013 (cloud keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, Slack and Stripe keys). Pure data, no I/O
- [X] T033 [US2] Create `modules/secretscan/scan.go`: scan added lines of a file and return findings with type, line and full match, plus a masked form that shows only a short prefix (FR-033). Compile custom patterns with `modules/regexplru`
- [X] T034 [US2] Create `services/ruleset/diff.go`: for each new commit, list commits with `git rev-list <new> --not --all`, then read the diff with `git diff-tree --root -p --no-renames --no-ext-diff -U0` through `modules/git/gitcmd` using `RunWithStderr` (research.md R4). Skip binary diffs. Skip text blobs above 1 MB, sized with `git cat-file -s` (FR-014)
- [X] T035 [US2] Create `services/ruleset/rule_push_protection.go`: evaluate the `push_protection` rule over each new commit. Store findings (file, line, commit, type, masked, encrypted match) in the evaluation details, with the match encrypted by `modules/secret` (research.md R5). Constraints: `data-model.md` `ruleset_evaluation.details` (Findings), `ruleset.rules` (`push_protection` custom_patterns)
- [X] T036 [US2] In `services/ruleset/rules.go`, compile each custom pattern with `modules/regexplru` when the ruleset is saved, and refuse patterns that do not compile. Constraints: `data-model.md` `ruleset.rules` (custom_patterns regex must compile)
- [X] T037 [US2] Extend the rejection output in `routers/private/hook_pre_receive.go` per `contracts/push-output.md`: ruleset, rule, ref, commit, file, line, type and details link for push protection, and rule-specific lines for other rules. Never print the matched value
- [X] T038 [US2] Create the blocked push page at `/{owner}/{repo}/rulesets/blocked/{id}` in `routers/web/repo/ruleset.go` with `templates/repo/rulesets/blocked.tmpl`. Show the masked value to everyone. Decrypt only for users with read access to the repository (FR-033, R5). Register the route in `routers/web/web.go`. Constraints: `data-model.md` `ruleset_evaluation.details`

**Checkpoint**: User Story 2 is fully functional. Secrets are blocked at push time, and the contributor can identify the credential from the output and the blocked page.

---

## Phase 5: User Story 3 - Signed commits are recognized regardless of git email (Priority: P1)

**Goal**: A require-signed-commits rule accepts commits that verify against a key registered on the instance or against the instance signing key, regardless of the commit's email. Unsigned commits and commits signed by unknown keys are rejected and named.

**Independent Test**: Register a signing key to an account. Push a commit signed with that key but with a different author email to a branch that requires signatures. It is accepted. Push an unsigned commit and a commit signed by an unknown key. Both are rejected and named.

### Tests for User Story 3 ⚠️

- [X] T039 [P] [US3] Unit tests in `services/asymkey/commit_test.go` (create the file if absent): the key-only path accepts a mismatched email, accepts the instance signing key, rejects an unknown key, and leaves `ParseCommitWithSignature` results unchanged (FR-011, research.md R3)
- [X] T040 [P] [US3] Integration test in `tests/integration/ruleset_signature_test.go`: push a commit signed with a registered key and a mismatched email (accepted), an unsigned commit (rejected, naming it), and a commit signed by an unknown key (rejected, naming it). Finish under 2 seconds

### Implementation for User Story 3

- [X] T041 [US3] In `services/asymkey/commit.go`, add a key-only verification entry alongside `ParseCommitWithSignature`. Thread a flag through `HashAndVerifyForKeyID` (line 227) so that `checkKeyEmails` (line 198) is skipped for this path. Confirm how the instance-key branch matches the email and make it key-only too. Keep the commit-view path unchanged (research.md R3)
- [X] T042 [US3] Create `services/ruleset/rule_signed_commits.go`: the `require_signed_commits` rule checks each new commit with the key-only path. Record the failing commit in details, and record each verified commit with author and committer (US3 scenario 4). Constraints: `data-model.md` `ruleset.rules` (`require_signed_commits`, no params)

**Checkpoint**: User Story 3 is fully functional. Signature acceptance is by key and does not depend on the commit email.

---

## Phase 6: User Story 4 - Contributor requests a bypass and a reviewer decides (Priority: P2)

**Goal**: A contributor whose push was blocked can request a bypass with a reason, from the blocked page, the API, or a push option. Reviewers approve or deny, the first decision stands, and an approval allows a 24-hour push to that branch. Pending requests expire after 7 days.

**Independent Test**: Trigger a secret block on a ruleset with a reviewer team. Submit a bypass request with a reason. Approve it as a reviewer. Rebase and push to the same branch within 24 hours. The push is accepted and recorded as bypassed with the request number.

### Tests for User Story 4 ⚠️

- [X] T043 [P] [US4] Unit tests in `services/ruleset/bypass_test.go`: the first decision wins (a second decide affects zero rows), a pending request expires after 7 days, an approval grants 24 hours for the requester and branch regardless of commit hashes, and only the pusher of the rejected evaluation can request (FR-017, FR-019, FR-020, FR-041)
- [X] T044 [P] [US4] Integration test in `tests/integration/ruleset_bypass_test.go`: request, approve, rebased push accepted and recorded bypassed with the request number, second decision refused with 409, non-reviewer refused with 403. Use a time seam for the 24-hour and 7-day checks. Finish under 2 seconds

### Implementation for User Story 4

- [X] T045 [US4] Create `services/ruleset/bypass.go`: create a request (requester is the pusher of the rejected evaluation, reason required, status pending, expires 7 days after creation). Approve and deny are checked against `ruleset.reviewer_team_ids` (FR-042) and use the conditional update from T007. Approval sets a 24-hour expiry. Record audit events (FR-045). Constraints: `data-model.md` `ruleset_bypass_request.requester_id`, `ruleset_bypass_request.evaluation_id`, `ruleset_bypass_request.reason`, `ruleset_bypass_request.status`, `ruleset_bypass_request.decider_id`, `ruleset_bypass_request.decided_unix`, `ruleset_bypass_request.expires_unix`, `ruleset.reviewer_team_ids`
- [X] T046 [US4] In `services/ruleset/bypass.go`, add an expiry sweep that marks pending requests older than 7 days as `expired`. Constraints: `data-model.md` `ruleset_bypass_request.status`, `ruleset_bypass_request.expires_unix`
- [X] T047 [US4] In `services/ruleset/evaluate.go` and `routers/private/hook_pre_receive.go`, honour an approved, unexpired grant for the requester and the ref. Skip every rule and record the evaluation as `bypassed` with `bypass_request_id` (FR-019, FR-021). Also read the `ruleset-bypass-reason` push option from `opts.GitPushOptions`, create a request for the rejected ref, and print its URL (contracts/push-output.md). Constraints: `data-model.md` `ruleset_evaluation.outcome`, `ruleset_evaluation.bypass_request_id`
- [X] T048 [P] [US4] Create `routers/api/v1/repo/ruleset_bypass.go`: list with filters `status`, `ruleset`, `requester` (read access); create (201, pusher only); get (decrypted match for readers); approve and deny (200, 409 if not pending, 403 for non-reviewers). Register routes in `routers/api/v1/api.go`. Per `contracts/rest-api.md`
- [X] T049 [P] [US4] Create `services/mailer/mail_ruleset.go` and templates `templates/mail/ruleset/request.tmpl` and `templates/mail/ruleset/decided.tmpl`. Send to reviewer team members when a request is created and to the requester on decision, and add in-product notifications through `services/notify` (FR-018)
- [X] T050 [US4] Add the bypass request form (reason required) to `templates/repo/rulesets/blocked.tmpl` and a bypass view with approve and deny actions in `templates/repo/rulesets/bypass.tmpl`. Add the handlers in `routers/web/repo/ruleset.go` (FR-017, FR-035)

**Checkpoint**: User Story 4 is fully functional. Exceptions are requested, decided and recorded.

### Parallel Example: User Story 4

```bash
Task: "Unit tests in services/ruleset/bypass_test.go"
Task: "Create routers/api/v1/repo/ruleset_bypass.go"
Task: "Create services/mailer/mail_ruleset.go and templates/mail/ruleset/"
```

---

## Phase 7: User Story 5 - Release automation keeps working (Priority: P2)

**Goal**: Gitea Actions, deploy keys, deploy tokens, repository admins, users and organization teams can be named in a bypass list. Bypass actors skip every rule and are recorded as bypassed. Everyone else is evaluated normally.

**Independent Test**: Add Gitea Actions to a default-branch ruleset's bypass list. Run a workflow that pushes with the automatic token and confirm it is accepted and recorded as bypassed by Gitea Actions. Push the same change as a regular user and confirm it is evaluated and blocked.

### Tests for User Story 5 ⚠️

- [X] T051 [P] [US5] Unit tests in `services/ruleset/actor_test.go`: the pusher maps to the actions identity (`ActionsUserID`), the deploy key identity (`DeployKeyUserID`), a deploy token, the admin role, a user, or a team member. Team entries are accepted only for organization rulesets. Entry kinds and IDs follow `data-model.md` (FR-015)
- [ ] T052 [P] [US5] Integration test in `tests/integration/ruleset_actions_test.go`: an Actions automatic-token push to the default branch is accepted and recorded as bypassed by Gitea Actions. The same push by a regular user is blocked. A non-admin push is evaluated while an admin push is bypassed. Finish under 2 seconds

### Implementation for User Story 5

- [X] T053 [US5] Create `services/ruleset/actor.go`: resolve the pusher to a bypass principal using `user_model.ActionsUserID`, `user_model.DeployKeyUserID`, the deploy token, the repository permission already on the hook context (admin), and organization team membership. Constraints: `data-model.md` `ruleset.bypass` (`kind`, `id`)
- [X] T054 [US5] In `services/ruleset/ruleset.go`, validate bypass entries on save: kind must be one of the allowed values, `team` only for organization rulesets, `id` required for user, team, deploy key and deploy token, and empty for admin and actions. Constraints: `data-model.md` `ruleset.bypass` (`kind`, `id`)
- [X] T055 [US5] In `services/ruleset/evaluate.go`, a bypass actor skips every rule of that ruleset and records `bypassed` with the principal (FR-016). Constraints: `data-model.md` `ruleset_evaluation.outcome`, `ruleset.bypass`

**Checkpoint**: User Story 5 is fully functional. Release pipelines can push and every bypass is visible.

---

## Phase 8: User Story 6 - Repository admin adds an external check (Priority: P2)

**Goal**: A repository admin adds an external check (name, URL, shared secret), tests it, and requires it in a ruleset. The check runs on targeted pushes and pull request head updates and records a commit status `ruleset/<name>`. A failing or pending check blocks merge.

**Independent Test**: Add a check that points to a test service on a private address with a shared secret. Run Test connection and see the status and body excerpt. Require the check in a ruleset, open a pull request, and confirm the check runs on open and on each new head commit. A non-2xx response leaves the pull request blocked with the excerpt shown.

### Tests for User Story 6 ⚠️

- [X] T056 [P] [US6] Extend `modules/egress/policy/policy_test.go`: the ruleset check policy allows restricted targets (private and loopback) without instance configuration and keeps the blocked-host list (FR-027, research.md R6)
- [X] T057 [P] [US6] Unit tests in `services/ruleset/check_test.go`: response mapping (2xx with valid state, `pending`, non-2xx gives failure with a 1 KB excerpt, unparseable body or invalid state gives failure, unreachable gives failure with the reason), and the `X-Gitea-Ruleset-Signature` HMAC-SHA256 over the raw body (FR-025, FR-026)
- [X] T058 [P] [US6] Integration test in `tests/integration/ruleset_external_check_test.go` with a local test server: Test connection shows the status and 4 KB excerpt, a non-2xx response is recorded as failure, redirects are followed up to 5 times, and retries use a delay seam. Finish under 2 seconds

### Implementation for User Story 6

- [X] T059 [P] [US6] Add `NewRulesetCheckPolicy` to `modules/egress/policy/policy.go`. It keeps the proxy selection and blocked-host list of the other policies and allows restricted targets without configuration (research.md R6, flagged as open point 1 in plan.md)
- [X] T060 [US6] Create `services/ruleset/external_check.go`: create, edit, delete and list. Validate `url` as http or https with a host, and `name` as a valid commit status context. Require the secret on create and keep the stored secret when it is empty on edit. Encrypt the secret with `modules/secret` and never return it. Record audit events (FR-045). Constraints: `data-model.md` `external_check.url`, `external_check.name`, `external_check.secret_encrypted`, `external_check.timeout_seconds`
- [X] T061 [US6] Create `services/ruleset/check_client.go`: build the JSON request from `contracts/external-check.md`, sign it with HMAC-SHA256 in `X-Gitea-Ruleset-Signature`, and send it through the policy from T059. Use `external_check.timeout_seconds` (default 10). Follow up to 5 redirects. Retry up to 3 times with increasing delays on timeout or connection error (FR-028, FR-029). Map the response per the table in the contract. Constraints: `data-model.md` `external_check.timeout_seconds`
- [X] T062 [US6] Create `services/ruleset/check_status.go`: record each result with `git_model.NewCommitStatus` under context `ruleset/<name>`, with the state, description or failure excerpt (first 1 KB), and a target URL only when it is a valid http or https URL (FR-024, FR-031). Constraints: `data-model.md` `external_check.name`
- [X] T063 [US6] Run the check on targeted ref pushes (from `services/ruleset/evaluate.go`) and on pull request head updates in `services/pull` (the path that handles head commit changes)
- [X] T064 [US6] Create `services/ruleset/rule_required_checks.go`: the `required_status_checks` rule requires each listed context to be `success` on the head commit. Include ruleset contexts in the merge gate in `services/pull`, where branch protection required contexts are read (research.md R8, which is marked as verification pending). Constraints: `data-model.md` `ruleset.rules` (`required_status_checks` contexts)
- [X] T065 [US6] Create `routers/api/v1/repo/ruleset_external_check.go`: list (admins, no secret), create (201, no secret in response), patch (200, empty secret keeps stored), delete (204), and test (200 with `status_code`, `body_excerpt` of 4 KB, `duration_ms`, within 15 seconds). Register routes in `routers/api/v1/api.go`. Per `contracts/rest-api.md`
- [X] T066 [US6] Add the external checks settings page in `routers/web/repo/setting/ruleset.go` with `templates/repo/settings/rulesets/external_checks.tmpl`, including a Test connection button that shows the result

**Checkpoint**: User Story 6 is fully functional. Checks run, record commit statuses, and gate merge.

---

## Phase 9: User Story 7 - Every evaluation is visible in Rule Insights (Priority: P2)

**Goal**: Anyone with read access sees each evaluation in the repository Rule Insights. Organization members see an organization-wide view. Both can be filtered by ruleset, actor, outcome and branch. Bypass requests appear with their status. Entries older than the retention period are removed.

**Independent Test**: Produce one pass, one fail, one bypassed and one evaluate-fail evaluation in one repository. Open the repository view and the organization view, apply each filter, and confirm the four entries. Open the repository view anonymously on a public repository and confirm it is read-only.

### Tests for User Story 7 ⚠️

- [ ] T067 [P] [US7] Integration test in `tests/integration/ruleset_insights_test.go`: the four outcomes appear, each filter narrows the list, bypass requests show their status, and an anonymous visitor of a public repository can view but not change. Finish under 2 seconds
- [X] T068 [P] [US7] Unit tests in `services/ruleset/retention_test.go`: rows older than `INSIGHTS_RETENTION_DAYS` are removed for evaluations and bypass requests, and newer rows are kept (FR-038)
- [ ] T069 [P] [US7] Vitest unit tests in `web_src/js/features/ruleset/insights-filters.test.ts` for the filter form state and URL query

### Implementation for User Story 7

- [X] T070 [US7] Create `services/ruleset/insights.go`: list evaluations with filters ruleset, actor, outcome and branch, and list bypass requests with status and decision (FR-036, FR-037). Provide both the repository list and the organization-wide list across the organization's repositories (FR-040). Constraints: `data-model.md` `ruleset_evaluation.outcome`, `ruleset_evaluation.created_unix`
- [X] T071 [US7] Add insights endpoints in `routers/api/v1/repo/ruleset.go` (list and get by ID) and `routers/api/v1/org/ruleset.go` (list), per `contracts/rest-api.md`
- [X] T072 [US7] Create the Rule Insights pages: repository view in `routers/web/repo/ruleset.go` with `templates/repo/rulesets/insights.tmpl`, and organization view in `routers/web/org/ruleset.go` with `templates/org/rulesets/insights.tmpl`. Both are read-only for anonymous visitors (FR-039)
- [X] T073 [P] [US7] Create `web_src/js/features/ruleset/insights-filters.ts` for the filter form, and register it in `web_src/js/index.ts`
- [X] T074 [US7] Create `services/ruleset/retention.go` that deletes `ruleset_evaluation` and `ruleset_bypass_request` rows older than `[ruleset] INSIGHTS_RETENTION_DAYS`, and register it in `services/cron/tasks.go`. Constraints: `data-model.md` `ruleset_evaluation.created_unix`, `ruleset_bypass_request.created_unix`

**Checkpoint**: User Story 7 is fully functional. All evaluations and exceptions are visible and expire on schedule.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, operator switch, documentation, quality gates and validation across all stories

- [X] T075 [P] Add counters and histograms in `modules/metrics`: evaluations by outcome, push protection blocks by secret type, bypass requests by status, time to decision, and check latency and failures (FR-046). Record them from `services/ruleset`
- [X] T076 Return 404 from every ruleset endpoint and skip evaluation in all paths when `[ruleset] ENABLED` is false (FR-044). Cover `routers/api/v1/repo/ruleset*.go`, `routers/api/v1/org/ruleset.go`, and the `routers/web` ruleset handlers
- [X] T077 [P] Write concise user-facing docs under `docs/`, placed next to the existing branch protection page and configuration reference. Cover rulesets, push protection, bypass requests, external checks and the `[ruleset]` keys. Skip implementation details
- [X] T078 Security review: confirm the matched value never appears in git output or logs, the external check secret is never returned, anonymous visitors never see the decrypted value, and custom regexes run through `modules/regexplru`
- [X] T079 Run `make fmt`, `make generate-swagger`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates` and `make test-migration`, then fix every issue in the changed files
- [ ] T080 Search existing upstream Gitea issues and pull requests on rulesets and push protection, record the result in `specs/001-rulesets-push-protection/research.md` R13, and resolve any overlap before merge (AGENTS.md prior-art rule, plan.md open point 5)
- [ ] T081 Run the scenarios in `specs/001-rulesets-push-protection/quickstart.md` and confirm each one behaves as described

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 to 9)**: All depend on Foundational. US1, US2 and US3 are P1 and can proceed in parallel once Phase 2 is complete. US4 to US7 are P2
- **Polish (Phase 10)**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories
- **US2 (P1)**: Starts after Phase 2. Uses the rule pipeline from T012 and T015
- **US3 (P1)**: Starts after Phase 2. Independent of US2 (it has its own rule and signature path)
- **US4 (P2)**: Depends on US2 producing blocks (its requests come from rejected pushes). Uses the evaluation pipeline
- **US5 (P2)**: Depends on US1 (rulesets with bypass lists) and the evaluation pipeline
- **US6 (P2)**: Depends on US1 (rulesets to require checks in). Required-checks gate in T064 uses the commit status path
- **US7 (P2)**: Reads data written by US1 to US6. Can start its read side in parallel with them

### Within Each User Story

- Tests are written first and must FAIL before implementation (plan.md, testing rules)
- Models before services, services before routers, routers before web pages
- Core implementation before integration
- Story complete before moving to the next priority

### Parallel Opportunities

- Phase 2: T003 to T008 are independent files. T010 and T011 run alongside T009
- US1 to US3 can run in parallel after Phase 2 with different owners
- Tests marked [P] within a story can run in parallel
- Router files (`routers/api/v1/org`, `routers/api/v1/repo`) can be built in parallel

---

## Parallel Example: Phase 2

```bash
Task: "Add [ruleset] settings in modules/setting/ruleset.go"
Task: "Add API structs in modules/structs/ruleset.go"
Task: "Create models/ruleset/ruleset.go"
Task: "Create models/ruleset/evaluation.go"
Task: "Create models/ruleset/bypass_request.go"
Task: "Create models/ruleset/external_check.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Demo the Evaluate-to-Active flow and the admin floor

The P1 set (US1, US2, US3) is the first release-worthy increment. US1 is the MVP. US2 and US3 are needed before the feature protects anything from leaks or bad signatures.

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: org policy with the admin floor (MVP)
3. US2: push protection, the primary security outcome
4. US3: signature acceptance by key
5. US4 to US7: bypass, release automation, external checks, insights
6. Polish: metrics, switch, docs, quality gates

### Parallel Team Strategy

1. Team completes Setup and Foundational together
2. Once Foundational is done:
   - Developer A: US1, then US5
   - Developer B: US2, then US4
   - Developer C: US3, then US6
3. US7 starts once the evaluation and bypass data exists

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps each task to a user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Keep integration tests under 2 seconds and e2e tests under 4 seconds. Use a time seam for 24-hour and 7-day checks, and a delay seam for retries
- Use semantic locators in e2e tests and wait on deterministic conditions rather than `sleep`
- Decisions recorded for this task list:
  - Test tasks are included because plan.md, research.md R14 and quickstart.md name them. The spec itself does not request TDD.
  - The `ruleset/<name>` status and external checks follow research.md R7 and R8. The egress policy follows research.md R6. Plan open points 1 to 5 are not resolved here. Implementation proceeds on the plan's stated choices, and the product owner should confirm them before merge.
  - Rule and entity validation lives in `services/ruleset`, not `modules`, because it needs the database. Pure patterns and scanning live in `modules/secretscan`.
  - The docs location in T077 and the test file location in T039 were not checked against the existing tree and should be confirmed when the task runs.
- Implementation decisions taken without a human (no one was available to answer):
  - Git's pre-receive hook cannot reject single refs. A push with any blocked ref is rejected as a whole, and the output lists every blocked ref. This departs from "reject only the refs that fail" (T015).
  - Migration 370 uses local struct copies with JSON columns; the `[ruleset]` section is documented in `custom/conf/app.example.ini`.
  - Audit actions are defined in `models/audit/action.go`, the package that holds every audit definition (T011).
  - The user documentation is `docs/rulesets.md`. The upstream docs site is a separate repository (`docs/development.md`), so the branch protection page and config reference named in T077 are not in this tree.
  - Signature verification reads commits through `git cat-file` with the push environment, because the new objects live in the quarantine directory (T042).
  - External checks run in the background after a push or pull request update, so the push does not wait for the HTTP calls (T062, T063).
  - Blocked-page and API matched values are decrypted only for users with repository read access; anonymous visitors see the masked value (plan open point 3).
  - Open for the product owner: the egress relaxation for private addresses (plan open point 1) and the push option name (plan open point 4) are implemented as planned.
- Not completed in this run (left unchecked):
  - T018, T019, T069: the Vitest and Playwright tests are written, but Chromium cannot start here because system libraries (libnspr4) are missing and there is no root access to install them.
  - T052: the admin bypass path is tested. The Gitea Actions and deploy-key identities are not tested.
  - T067: the anonymous read-only view is not tested.
  - T080: `gh` is not installed, so the upstream prior-art search was not run. It must run before merge.
  - T081: the quickstart scenarios are covered by the integration tests, but were not walked through manually.
