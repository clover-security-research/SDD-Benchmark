---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api, git-push, external-check, web-ui), quickstart.md

**Tests**: Included. The plan's Testing section and research R15 define the test set, and `AGENTS.md`
requires tests for behaviour changes. Follow `docs/testing.md`: fewest, fastest tests, extending
existing ones where possible; integration tests < 2 s each, e2e < 4 s. Write each story's tests first and
confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Conventions for every task** (from `AGENTS.md` / `docs/guidelines-backend.md`): read the `docs/`
guides for the area first; 2026 copyright header on new `.go` files; error prefixes name the enclosing
function; sizes as `1 * 1024 * 1024`; locale strings only in `options/locale/locale_en-US.json`; run
`make fmt` after Go edits and the matching `make lint-*` target; dependency direction
`cmd → routers → services → models → modules` (`services/ruleset` never imports `services/pull`).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Field citations like `data-model.md` `Ruleset.Name` point at the canonical constraint definitions

## Path Conventions

Gitea monolith at repository root: `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`,
`templates/`, `web_src/js/`, `options/locale/`, `tests/integration/`, `tests/e2e/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, constants and identifiers every later phase references

- [X] T001 Create `[rulesets]` settings struct `setting.Rulesets` with `ENABLED`, `BUILTIN_SECRET_PATTERNS`, `EXTERNAL_CHECK_TIMEOUT`, `MAX_RULESETS_PER_OWNER`, `EVALUATION_TIMEOUT` and their defaults per `data-model.md` Settings — `setting.Rulesets` table (research R12) in modules/setting/rulesets.go, and load it with `MapTo` from `LoadSettings()` in modules/setting/setting.go
- [X] T002 [P] Document the `[rulesets]` section and `[cron.delete_old_ruleset_evaluations]` (`ENABLED`, `RUN_AT_START`, `SCHEDULE`, `OLDER_THAN`) per `data-model.md` Settings in custom/conf/app.example.ini
- [X] T003 [P] Add the `ruleset.bypass-reason` push option key constant in modules/private/pushoptions.go
- [X] T004 [P] Add system user `RulesetCheckUserID = -6` ("gitea-rulesets") with constructor and ID-lookup support, following `ActionsUserID`, in models/user/user_system.go (research R9)
- [X] T005 [P] Define audit action IDs `repository:ruleset:add|update|remove`, `organization:ruleset:add|update|remove`, `repository:ruleset:bypass_request:approve|deny`, `repository:ruleset:external_check:add|update|remove`, `organization:ruleset:external_check:add|update|remove` in models/audit/action.go and add matching `ScopedActions` presets in services/audit/scoped.go (research R13)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, ruleset management (service, API, settings UI) and the evaluator framework in the
pre-receive hook. All user stories plug rule logic, pages or endpoints into these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T006 Create the `Ruleset` model in models/ruleset/ruleset.go: struct, `db.RegisterModel`, enforcement constants for `data-model.md` `Ruleset.Enforcement`, JSON types `RulesetConditions`/`RefConditions`/`RepoNameConditions` for `data-model.md` `Ruleset.Conditions`, `Rule`/`RuleType`/`RuleParameters`/`SecretPattern` for `data-model.md` `Ruleset.Rules`, `BypassActor`/`BypassActorType` for `data-model.md` `Ruleset.BypassActors`, `data-model.md` `Ruleset.ReviewerTeamIDs`, the `UNIQUE(owner_repo_name)` index from `data-model.md` `Ruleset.Name`, `data-model.md` `Ruleset.OwnerID` / `Ruleset.RepoID` (0 = org ruleset); queries: get by ID, list org rulesets (`owner_id`, `repo_id = 0`), list repo rulesets (`repo_id`), count per owner scope, load all candidates for a repo in ≤ 2 indexed queries (research R10)
- [X] T007 Implement `Ruleset.Matches(repo, refName)` per `data-model.md` "Matching" (case-insensitive repo name include/exclude for org rulesets, `~ALL`, `~DEFAULT_BRANCH` resolved at call time, `modules/glob` with separator `/`) and `AppliesToRefType` (skip `pull_request` and `required_status_checks` for `refs/tags/*`) in models/ruleset/conditions.go
- [X] T008 [P] Create the `Evaluation` model in models/ruleset/evaluation.go: struct and indexes for `data-model.md` `Evaluation.PushUUID`, `Evaluation.OwnerID`, `Evaluation.RepoID`, `Evaluation.RulesetID`, `Evaluation.RulesetName`, `Evaluation.RulesetSource`, `Evaluation.Enforcement`, `Evaluation.DoerID`, `Evaluation.DoerName`, `Evaluation.RefName`, `Evaluation.OldCommitID`/`NewCommitID`, `Evaluation.PullRequestID`, `Evaluation.Outcome`, `Evaluation.BypassActorType`, `Evaluation.BypassRequestID`, `Evaluation.CreatedUnix`; JSON `EvaluationDetails`/`RuleResult`/`CommitResult`/`CheckResult`/`SecretFinding` for `data-model.md` `Evaluation.Details`; batch insert in one `db.WithTx`; `FindEvaluationsOptions` (repo/owner, ruleset ID, doer, outcome, ref, push UUID, repo-ID allow list, paging ordered by `created_unix DESC, id DESC`); `GetEvaluationsByPushUUID`; `DeleteEvaluationsOlderThan`
- [X] T009 [P] Create the `BypassRequest` model in models/ruleset/bypass_request.go: struct and indexes for `data-model.md` `BypassRequest.OwnerID`, `BypassRequest.RepoID`, `BypassRequest.RulesetID`, `BypassRequest.RequesterID`, `BypassRequest.RefName`, `BypassRequest.EvaluationID`, `BypassRequest.PushUUID`, `BypassRequest.CoveredRules`, `BypassRequest.Fingerprints`, `BypassRequest.Reason`, `BypassRequest.Status`, `BypassRequest.DeciderID`, `BypassRequest.DecisionComment`, `BypassRequest.DecidedUnix`, `BypassRequest.ExpiresUnix`; computed `IsExpired()`/display status (expired is never stored); `GetOrCreatePendingRequest` (one pending per requester+ruleset+push UUID per `data-model.md` "BypassRequest"); `DecideRequest` as the conditional `UPDATE … WHERE id = ? AND status = 1 AND expires_unix >= now` returning "already decided or expired" on 0 rows; `FindApprovedUnexpired(requester, repo, ruleset, ref)`; `FindBypassRequestsOptions` (status incl. computed expired, ruleset, requester, ref, repo allow list, paging)
- [X] T010 [P] Create the `ExternalCheck` model in models/ruleset/external_check.go: struct for `data-model.md` `ExternalCheck.OwnerID`, `ExternalCheck.RepoID`, `ExternalCheck.Name` (incl. its uniqueness and cross org/repo name rule), `ExternalCheck.URL`, `ExternalCheck.SecretEncrypted` (tagged so it is never serialized), `ExternalCheck.TimeoutSeconds`, `ExternalCheck.CreatorID`; CRUD, list for repo (own + owner-org checks), list for org, get by `(owner, repo, name)`, and `StatusContext()` returning `ruleset/<Name>`
- [X] T011 [P] Add `NotificationSourceRulesetBypassRequest` (next value after `NotificationSourceRepository`) and column `data-model.md` `Notification.RulesetBypassRequestID` to models/activities/notification.go
- [X] T012 Write migration `AddRulesetTables` creating `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request`, `ruleset_external_check` (frozen struct copies of T006/T008–T010 with all indexes) and adding `notification.ruleset_bypass_request_id` in modelmigration/v29/v370.go, and register `newMigration(370, "Add rulesets tables", v29.AddRulesetTables)` in modelmigration/migrations.go
- [X] T013 [P] Write migration test `TestAddRulesetTables` asserting the tables, indexes and notification column exist in modelmigration/v29/v370_test.go
- [X] T014 [P] Delete ruleset rows (`Ruleset`, `Evaluation`, `BypassRequest`, `ExternalCheck` by `repo_id`) with the repository in services/repository/delete.go, and org-level rows (`owner_id`, `repo_id = 0`) with the organization in services/org/org.go
- [X] T015 [P] Add fixtures models/fixtures/ruleset.yml, models/fixtures/ruleset_evaluation.yml, models/fixtures/ruleset_bypass_request.yml, models/fixtures/ruleset_external_check.yml (an org ruleset on org 3, a repo ruleset on repo 1, one pending and one approved request, one org and one repo check) and models/ruleset/main_test.go
- [X] T016 Write unit tests for `Matches` (repo include/exclude, `~ALL`, `~DEFAULT_BRANCH`, tag skip) and bypass request transitions (first decision wins, decide after expiry fails, computed expired status, approved expiry = decision + 24 h) in models/ruleset/ruleset_test.go

### Ruleset management service, API and settings UI

- [X] T017 Implement `services/ruleset` CRUD in services/ruleset/crud.go: `CreateRuleset`, `UpdateRuleset`, `DeleteRuleset` with every validation rule in `data-model.md` "Validation" for `Ruleset.Name`, `Ruleset.Conditions`, `Ruleset.Rules` (including custom patterns ≤ 20, ≤ 512 chars, compile, not matching `""`), `Ruleset.BypassActors`, `Ruleset.ReviewerTeamIDs`; the per-owner limit from `setting.Rulesets.MaxRulesetsPerOwner` ("ruleset limit reached"); enforcement defaults (org → `evaluate`, FR-004; repo → `active`); `CanManage(doer, ruleset, repo)` that refuses repo-scope changes to org rulesets (FR-005); audit events from T005 in the same `db.WithTx`. Validation of `ruleset/<name>` status-check contexts against external checks is added in US6 (T080)
- [X] T018 [P] Add API structs `Ruleset`, `RulesetConditions`, `RulesetRule`, `RulesetBypassActor`, `CreateRulesetOption`, `EditRulesetOption`, `RulesetEvaluation`, `RulesetRuleEvaluation`, `RulesetFinding`, `RulesetBypassRequest`, `CreateBypassRequestOption`, `BypassRequestDecisionOption`, `RulesetExternalCheck`, `CreateRulesetExternalCheckOption`, `EditRulesetExternalCheckOption`, `RulesetExternalCheckTestResult` exactly as in contracts/rest-api.md in modules/structs/repo_ruleset.go
- [X] T019 Implement `ToRuleset` (incl. `source_type`, `source`, actor and reviewer-team names, inherited flag, GitHub-style `required_status_checks: [{context}]`) in services/convert/ruleset.go
- [X] T020 Implement repo ruleset endpoints `GET/POST /repos/{owner}/{repo}/rulesets` (`includes_parents`, default true) and `GET/PATCH/DELETE /repos/{owner}/{repo}/rulesets/{id}` (inherited → 403 on write, other repo's ID → 404, 422 on validation/limit) with swagger comments in routers/api/v1/repo/ruleset.go
- [X] T021 [P] Implement org ruleset endpoints `GET/POST /orgs/{org}/rulesets` and `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` with swagger comments in routers/api/v1/org/ruleset.go
- [X] T022 Register the ruleset API routes behind a `[rulesets] ENABLED` guard (404 when disabled) with the permissions table from contracts/rest-api.md in routers/api/v1/api.go, and register option/response types in routers/api/v1/swagger/options.go, routers/api/v1/swagger/repo.go, routers/api/v1/swagger/org.go
- [X] T023 [P] Add web form `RulesetForm` (name, enforcement, repo/ref include+exclude rows, rule checkboxes with parameters, bypass actor rows, reviewer team IDs) mapping to `data-model.md` `Ruleset.Conditions`, `Ruleset.Rules`, `Ruleset.BypassActors`, `Ruleset.ReviewerTeamIDs` in services/forms/ruleset_form.go
- [X] T024 Create the shared editor and list templates per contracts/web-ui.md "Editor sections" (Fomantic form styles, `tw-*`/`flex-*` helpers, read-only mode for inherited rulesets with "Inherited from <org>") in templates/shared/ruleset/edit.tmpl and templates/shared/ruleset/list.tmpl
- [X] T025 Implement repo settings handlers (list incl. inherited read-only, new, edit, delete; inherited ID → read-only view) in routers/web/repo/setting/ruleset.go, page wrapper templates/repo/settings/rulesets.tmpl, and a "Rulesets" entry (code unit enabled, feature enabled) in templates/repo/settings/navbar.tmpl
- [X] T026 [P] Implement org settings handlers (list, new, edit, delete) in routers/web/org/setting/ruleset.go, page wrapper templates/org/settings/rulesets.tmpl, and a "Rulesets" entry in templates/org/settings/navbar.tmpl
- [X] T027 Register `/{owner}/{repo}/settings/rules…` and `/org/{org}/settings/rules…` routes behind a new `rulesetsEnabled` middleware (404 when disabled) in routers/web/web.go
- [X] T028 [P] Implement editor row add/remove for pattern, actor and custom-pattern rows (vanilla TS, `fetch-action` for submit) in web_src/js/features/repo-settings-ruleset.ts and register it in web_src/js/index.ts
- [X] T029 [P] Add `repo.settings.rulesets.*` and `org.settings.rulesets.*` strings used by T024–T028 in options/locale/locale_en-US.json

### Evaluator framework

- [X] T030 Implement `PushContext` and `Result` (see `data-model.md` "Non-persisted types") plus `Evaluate(ctx, pushCtx, refUpdates)` in services/ruleset/evaluate.go: returns immediately when `setting.Rulesets.Enabled` is false; loads candidate rulesets once per hook call (research R10) and evaluates each matching non-disabled ruleset per ref under a `context.WithTimeout(setting.Rulesets.EvaluationTimeout)`; a pluggable per-rule-type checker registry (filled by user stories); outcome derivation for `data-model.md` `Evaluation.Outcome` exactly as `data-model.md` Evaluation "Rules" (bypass-actor and approved-request hooks are no-op stubs until US4/US3); generates one `data-model.md` `Evaluation.PushUUID` per hook call; records all evaluations in one transaction (T008); sets `Blocked` only from Active rulesets
- [X] T031 [P] Implement new-commit listing `git rev-list <new…> --not --all` with the quarantine env, shared by push protection and signatures, in services/ruleset/commits.go (research R3)
- [X] T032 [P] Implement git rejection message formatting per contracts/git-push.md "Rejection message" (one block per failing Active ruleset, blocked-push link `/{owner}/{repo}/rules/blocked/{push_uuid}`, bypass hint lines only when a failing ruleset has reviewer teams, time-budget message, nothing for Evaluate) in services/ruleset/message.go
- [X] T033 Call `ruleset_service.Evaluate` in `HookPreReceive` after the existing per-ref branch/tag protection checks succeed, building `PushContext` from `preReceiveContext` (doer, permission, git env, push options, PR ID), and fail the hook with the formatted message when `Blocked` in routers/private/hook_pre_receive.go (research R2)
- [X] T034 Implement `CheckRefChange(ctx, repo, doer, refName, oldID, newID)` for hook-less paths (runs the same evaluator without new commits and records evaluations) in services/ruleset/evaluate.go
- [X] T035 Write integration test `TestRulesetFeatureDisabled` (`[rulesets] ENABLED = false` → API and settings routes 404, push not evaluated) and `TestRulesetAPICRUD` (create/list/get/patch/delete, limit, org default `evaluate`, inherited `PATCH` → 403) in tests/integration/ruleset_api_test.go

**Checkpoint**: Rulesets can be managed via UI/API and are evaluated on every push with an empty rule registry. User stories can now be implemented in parallel.

---

## Phase 3: User Story 1 - Organization owner enforces one policy across many repositories (Priority: P1) 🎯 MVP

**Goal**: Deletion, creation, force-push, pull-request and status-check rules from org and repo rulesets are enforced on every ref update path, stacked on branch protection; inherited rulesets are read-only for repo admins.

**Independent Test**: Org ruleset targeting `*` excluding `sandbox-*` and the default branch with *Block force pushes* and *Require a pull request*; force push and direct push to `main` in a targeted repo rejected, same push to `sandbox-x` accepted, repo admin cannot change the inherited ruleset (quickstart §1).

### Tests for User Story 1

- [X] T036 [P] [US1] Unit tests for `deletion`, `creation`, `non_fast_forward`, `pull_request` (approvals vs N, base mismatch, no PR ID) and `required_status_checks` (missing/failure/glob contexts, tag refs skipped) checkers using fixtures in services/ruleset/rules_test.go
- [X] T037 [P] [US1] Integration test `TestRulesetPushRules` covering spec US1 scenarios 1, 3, 6, 8 (direct push rejected with ruleset+rule named, sandbox excluded, Evaluate records `evaluate_fail` without blocking, *Restrict creations* on `release/*`) plus branch delete via API rejected by *Restrict deletions* in tests/integration/ruleset_push_test.go
- [X] T038 [P] [US1] Integration test `TestRulesetPullRequestMerge` covering spec US1 scenarios 2, 5, 7 (merge with 1 approval accepted, branch protection 2 approvals still blocks, failing/missing `ci/build` blocks merge with "Blocked by ruleset" reason) in tests/integration/ruleset_pull_test.go
- [X] T039 [P] [US1] E2E test: org owner creates an org ruleset in settings; repo admin sees it as inherited without edit/delete/enforcement controls (spec US1 scenario 4) in tests/e2e/ruleset.test.ts

### Implementation for User Story 1

- [X] T040 [US1] Implement `deletion`, `creation`, `non_fast_forward` checkers (zero-ID checks; `git merge-base --is-ancestor` in the quarantine env) per contracts/git-push.md "Per-rule semantics" and register them in services/ruleset/rules.go
- [X] T041 [US1] Implement the `pull_request` checker (needs `GITEA_PR_ID`, PR base = ref, approvals counted from `models/issues` reviews: non-dismissed, non-stale, by users with code write on the base repo, excluding the poster) and the `required_status_checks` checker (latest commit statuses from `models/git` on PR head for merges or new head for direct pushes, glob contexts, all `success`) using `data-model.md` `Ruleset.Rules` parameters, filling `CheckResult` per `data-model.md` `Evaluation.Details`, in services/ruleset/rules.go
- [X] T042 [US1] Add `CheckPullMergeable(ctx, pr, doer)` (no evaluation recording) to services/ruleset/evaluate.go and call it from `CheckPullBranchProtections` in services/pull/check.go so the merge box reports "Blocked by ruleset <name>: <rule>" (research R2, contracts/web-ui.md "Pull request merge box")
- [X] T043 [US1] Call `ruleset_service.CheckRefChange` from branch delete (`deleteBranchInternal` / `CanDeleteBranchWithPermission`) and `RenameBranch` (delete old + create new) in services/repository/branch.go
- [X] T044 [P] [US1] Call `ruleset_service.CheckRefChange` from release tag create (`createTag`) and delete (`DeleteReleaseByID`) in services/release/release.go
- [X] T045 [US1] Surface ruleset rejection text (via `git.ErrPushRejected`) and the merge-box reason in the existing web editor/merge error paths, adding `repo.rules.*` merge-box strings in options/locale/locale_en-US.json and templates/repo/issue/view_content/pull_merge_box.tmpl (only if the existing branch-protection reason list does not already render it)

**Checkpoint**: US1 fully functional — this is the MVP.

---

## Phase 4: User Story 2 - Push protection blocks credentials before they land (Priority: P1)

**Goal**: Lines added by new commits are scanned for built-in and custom secret patterns; matches reject the push with redacted details and a blocked push page.

**Independent Test**: Push protection on `main`; push an AWS secret access key at `deploy/env.sh:12`; push rejected, git output details correct, blocked push page shows the redacted finding, `main` unchanged (quickstart §2).

### Tests for User Story 2

- [X] T046 [P] [US2] Add a positive and a negative sample per built-in pattern in modules/secretscan/testdata/ and a corpus test asserting every built-in pattern has both, matches the positive and not the negative (SC-002) in modules/secretscan/patterns_test.go
- [X] T047 [P] [US2] Unit tests for redaction (≤ 4-char prefix + last 4, ≤ 8 visible, ≤ half the value, short values last 2), keyed fingerprint stability, keyword pre-filter, 4 KB line cap and custom patterns in modules/secretscan/scanner_test.go
- [X] T048 [P] [US2] Unit tests for the `git log -p -U0 --raw --cc` parser (added-line numbers from hunk headers, deleted lines ignored, binary entries skipped, merge `--cc` lines, oversized blob skipping) with captured output samples in modules/secretscan/diff_test.go
- [X] T049 [P] [US2] Integration test `TestRulesetPushProtection` covering spec US2 scenarios 1–7 (rejection output fields, ref unchanged, blocked page for pusher and 404 for anonymous, add-then-remove still rejected, custom pattern type name, removed/pre-existing not reported, binary and > 1 MB skipped, Evaluate mode records `evaluate_fail`) and asserting the full secret never appears in output, DB rows or API responses (SC-008) in tests/integration/ruleset_push_protection_test.go

### Implementation for User Story 2

- [X] T050 [P] [US2] Implement `Pattern` (ID, Name, Keywords, Regexp, SecretGroup, MinEntropy, redaction prefix) and the curated ~40 built-in patterns listed in research R4 (no generic `password=`) in modules/secretscan/patterns.go
- [X] T051 [P] [US2] Implement redaction and the keyed fingerprint `hex(HMAC-SHA256(sha256("ruleset-secret-fingerprint" + key), value))` per research R4 in modules/secretscan/redact.go
- [X] T052 [US2] Implement `Scanner` (built-in patterns gated by a flag, custom `data-model.md` `Ruleset.Rules` `SecretPattern`s, keyword pre-filter, 4 KB line cap) producing `Finding{PatternID, PatternName, Path, Line, CommitID, Redacted, Fingerprint}` matching `data-model.md` `Evaluation.Details` `SecretFinding` in modules/secretscan/scanner.go
- [X] T053 [US2] Implement the streaming parser for `git log -p -U0 --no-color --no-ext-diff --no-renames --raw --no-abbrev --cc --format=%H` output yielding added lines with path, new-file line and commit, skipping binary files and blobs larger than 1 MB (`1 * 1024 * 1024`) given a size lookup in modules/secretscan/diff.go
- [X] T054 [US2] Run one streamed `git log -p …  <new…> --not --all` plus one `cat-file --batch-check` process (both with the quarantine env, under the evaluation context) feeding the parser and scanner in services/ruleset/commits.go (research R3)
- [X] T055 [US2] Implement and register the `push_protection` checker (scan once per hook call and share findings across rulesets, apply each ruleset's custom patterns, honour `setting.Rulesets.BuiltinSecretPatterns`, timeout → "push too large to evaluate within 30s, split it into smaller pushes") in services/ruleset/rules.go, and add the findings lines to services/ruleset/message.go
- [X] T056 [US2] Implement the blocked push page `GET /{owner}/{repo}/rules/blocked/{push_uuid}` (visible to the pusher, repo admins and reviewers of a failing ruleset, else 404; shows failing rules per ruleset and findings with type, file, line, commit, redacted value; never the fingerprint) in routers/web/repo/ruleset.go and templates/repo/rules/blocked.tmpl, register the route in routers/web/web.go, and add `repo.rules.blocked.*` strings in options/locale/locale_en-US.json

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 4 - Bypass actors and release automation keep working (Priority: P2)

**Goal**: Users, teams, the repo Admin role, deploy keys/tokens and trusted Gitea Actions runs bypass a ruleset, recorded as *bypassed*.

**Independent Test**: Gitea Actions on the bypass list of a ruleset requiring PRs on `main`; a tag-triggered release workflow whose commit is on `main` pushes a version bump to `main` → accepted and recorded *bypassed by Gitea Actions* (quickstart §4).

> Implemented before US3 (same priority P2) as the plan orders it; US3 does not depend on it.

### Tests for User Story 4

- [X] T057 [P] [US4] Integration test `TestRulesetBypassActors` covering spec US4 scenarios 1, 4, 5 (team member force push bypassed with actor recorded, own-repo deploy key bypasses and another repo's key does not, repo Admin role bypasses and writer does not) and "bypassing one ruleset does not bypass another" in tests/integration/ruleset_bypass_test.go
- [X] T058 [P] [US4] Integration test `TestRulesetActionsBypass` covering spec US4 scenarios 2, 3 (run on a targeted branch's commit accepted; run from a feature branch, a pull request and a fork PR evaluated normally) by creating `ActionRun`/task fixtures and pushing with the task token in tests/integration/ruleset_actions_test.go

### Implementation for User Story 4

- [X] T059 [US4] Implement bypass actor matching for `data-model.md` `Ruleset.BypassActors` (`User`, `Team` via `organization.IsUserInTeams` ignoring deleted teams, `RepositoryRole` admin via `Permission.IsAdmin()`, `DeployKey` via `GetDeployKeyUserDeployKeyID` + key `RepoID == repo.ID`) in services/ruleset/bypass.go (research R6)
- [X] T060 [US4] Implement the `GiteaActions` matcher (doer `ActionsUserID`, task → job → run; reject pull-request events and fork PRs; `run.RepoID == repo.ID`; `run.CommitSHA` ancestor of a branch matched by the same ruleset, checking `run.Ref` first, capped at 50 branches) in services/ruleset/bypass.go
- [X] T061 [US4] Wire bypass into the evaluator: rules still run for Insights except push-protection scanning is skipped for bypass actors; outcome `bypassed` with `data-model.md` `Evaluation.BypassActorType` and `Evaluation.DoerName` ("Gitea Actions", deploy key name) in services/ruleset/evaluate.go
- [X] T062 [US4] Add `current_user_can_bypass` (`always`/`never`) and resolved `actor_name`s to `ToRuleset` in services/convert/ruleset.go

**Checkpoint**: Release automation keeps working under Active rulesets.

---

## Phase 6: User Story 3 - Contributor requests a bypass and a reviewer team decides (Priority: P2)

**Goal**: Blocked pushers request a bypass (page, API, push option); reviewer teams are notified and decide; approvals apply for 24 h to the same rules and secret fingerprints.

**Independent Test**: Reviewer team `appsec`; trigger a push-protection block, submit a request, approve as an `appsec` member, rebase, push again → accepted and recorded *bypassed (request #N)* (quickstart §3).

### Tests for User Story 3

- [X] T063 [P] [US3] Unit tests for approval application (all failing rule types covered, push-protection fingerprints subset, different secret not covered, other requester/branch/expired not applied) in services/ruleset/bypass_request_test.go
- [X] T064 [P] [US3] Integration test `TestRulesetBypassRequest` covering spec US3 scenarios 1–9 (create pending via page/API/push option with output "Bypass request #N created", notification + email to reviewers, self-approval refused, approve then second decision 409, amended re-push accepted with `bypass_request_id`, new secret rejected, other user/branch/after 24 h not applied, pending after 7 days cannot be approved, ruleset without reviewers → no option and API 422) in tests/integration/ruleset_bypass_request_test.go

### Implementation for User Story 3

- [X] T065 [US3] Implement `CreateBypassRequest` (requester must be the rejected real pusher `doer.ID > 0`, evaluation failed, ruleset has ≥ 1 existing reviewer team, `data-model.md` `BypassRequest.Reason` length rule, `BypassRequest.CoveredRules` from failing rules, `BypassRequest.Fingerprints` from findings, `BypassRequest.ExpiresUnix` = created + 7 days, returns existing pending one), `DecideBypassRequest` (eligible reviewer = member of an existing reviewer team and not requester; approved `BypassRequest.ExpiresUnix` = decided + 24 h; audit approve/deny) and `CanDecide` in services/ruleset/bypass_request.go (research R7)
- [X] T066 [US3] Apply approved requests in the evaluator (lookup by requester, repo, ruleset, ref; covered when every failing rule type is in `CoveredRules` and every finding fingerprint is in `Fingerprints`) setting outcome `bypassed` + `data-model.md` `Evaluation.BypassRequestID` in services/ruleset/evaluate.go
- [X] T067 [US3] Read the `ruleset.bypass-reason` push option in the pre-receive path, create a request per rejecting Active ruleset with reviewer teams, and print the "Bypass request #N created …; reviewers were notified." lines per contracts/git-push.md in routers/private/hook_pre_receive.go and services/ruleset/message.go
- [X] T068 [P] [US3] Add notifier methods `RulesetBypassRequested` and `RulesetBypassDecided` to services/notify/notifier.go, services/notify/null.go and services/notify/notify.go, and call them from services/ruleset/bypass_request.go
- [X] T069 [US3] Implement in-app notifications (reviewer team members minus requester on create, requester on decision, `RepoID` set, `data-model.md` `Notification.RulesetBypassRequestID`) in services/uinotification/notify.go, link/HTML URL loading for the new source in models/activities/notification.go, subject type `RulesetBypassRequest` in services/convert/notification.go, and rendering in templates/user/notification/notification_div.tmpl
- [X] T070 [P] [US3] Implement request and decision emails (per-language rendering, `IsMailable`, `setting.MailService == nil` guard, redacted findings only) in services/mailer/mail_ruleset.go with templates templates/mail/repo/ruleset_bypass_request.tmpl, templates/mail/repo/ruleset_bypass_decision.tmpl and their `.devtest.yml` previews
- [X] T071 [US3] Add the request form/link per failing ruleset with reviewers to templates/repo/rules/blocked.tmpl, implement `POST /{owner}/{repo}/rules/blocked/{push_uuid}/request`, `GET /{owner}/{repo}/rules/requests/{id}` (status, reason, rules, findings per FR-034, Approve/Deny for eligible reviewers) and `POST …/requests/{id}/decision` (flash "Approved — push again within 24 hours") in routers/web/repo/ruleset.go and templates/repo/rules/request.tmpl, register routes in routers/web/web.go, and add `repo.rules.request.*` strings in options/locale/locale_en-US.json
- [X] T072 [US3] Implement `ToBypassRequest` (computed `expired` status) in services/convert/ruleset.go and endpoints `GET/POST /repos/{owner}/{repo}/bypass-requests`, `GET /repos/{owner}/{repo}/bypass-requests/{id}`, `POST /repos/{owner}/{repo}/bypass-requests/{id}/decision` (403/409/422 per contracts/rest-api.md) in routers/api/v1/repo/ruleset_bypass_request.go
- [X] T073 [P] [US3] Implement `GET /orgs/{org}/bypass-requests` (readable repos only) in routers/api/v1/org/ruleset_bypass_request.go, and register all bypass-request routes in routers/api/v1/api.go and swagger types in routers/api/v1/swagger/repo.go and routers/api/v1/swagger/org.go

**Checkpoint**: Delegated exceptions work end to end without admin intervention.

---

## Phase 7: User Story 5 - Verified signatures without email false blocks (Priority: P2)

**Goal**: *Require verified signatures* accepts commits signed by a key of the committer's own account (any verified or no-reply email) or the instance key, and records signer/author/committer per commit.

**Independent Test**: Register an SSH signing key for a user committing with the no-reply address; signed push accepted with Insights record; commit signed by another user's key with the first user as committer rejected (quickstart §5).

### Tests for User Story 5

- [X] T074 [P] [US5] Integration test `TestRulesetRequiredSignatures` covering spec US5 scenarios 1–6 (secondary verified email with GPG key, no-reply with SSH key, Mallory's key → "signature does not belong to the committer", unknown email → "add and verify" guidance, unsigned commit named, instance-signed merge accepted) and the per-commit Insights record, reusing helpers from tests/integration/gpg_ssh_git_test.go, in tests/integration/ruleset_signature_test.go

### Implementation for User Story 5

- [X] T075 [US5] Add an exported helper returning the commit verification plus an `IsInstanceKey` flag, without changing existing callers, in services/asymkey/commit.go (research R5)
- [X] T076 [US5] Implement and register the `required_signatures` checker over the new commits (T031) with failure reasons in research R5 order, filling `CommitResult` (author/committer name+email, `SignerID`, `SignerName` or "instance key", `Passed`, `Reason`) in `data-model.md` `Evaluation.Details`, in services/ruleset/signature.go, and its message lines in services/ruleset/message.go

**Checkpoint**: Signature rule enforced without email-mismatch false blocks.

---

## Phase 8: User Story 6 - Admins add external checks as required status checks (Priority: P3)

**Goal**: Repo and org external checks are called with signed requests on pushes and PR head updates; results become `ruleset/<name>` statuses that *Require status checks* can require.

**Independent Test**: External check on an allowed host; open a PR; `ruleset/policy-gate` status appears with the service's result and blocks merge on failure when required (quickstart §6).

### Tests for User Story 6

- [X] T077 [P] [US6] Unit tests with `httptest` for the check client: HMAC signature headers, response mapping (2xx valid, non-2xx, invalid JSON, unknown state → `failure` with first 1 KB), retry count, redirect cap of 5 with a disallowed hop refused, Test connection 4 KB body cap, in services/ruleset/external_check_test.go
- [X] T078 [P] [US6] Integration test `TestRulesetExternalCheck` covering spec US6 scenarios 1–6 (allow-listed loopback stub sets `ruleset/policy-gate` on PR head and blocks merge on failure, disallowed host refused on save/test, writer posting `ruleset/` context → 422, repo admin cannot edit/delete org check, secret never returned, delete of a referenced check → 409) in tests/integration/ruleset_external_check_test.go

### Implementation for User Story 6

- [X] T079 [P] [US6] Add `NewRulesetCheckPolicy()` identical to `NewWebhookPolicy()` in modules/egress/policies.go
- [X] T080 [US6] Extend ruleset validation so `ruleset/<name>` status-check contexts must name an existing org check (org rulesets) or repo/owner-org check (repo rulesets) per `data-model.md` "Validation" in services/ruleset/crud.go
- [X] T081 [US6] Implement external check CRUD service: validation of `data-model.md` `ExternalCheck.Name`, `ExternalCheck.URL` (http/https, `policy.CheckHost` → "host not allowed by instance configuration"), `ExternalCheck.TimeoutSeconds`; encrypt into `ExternalCheck.SecretEncrypted` with `secret.EncryptSecret(setting.SecretKey, …)` and keep it when an edit omits the secret; refuse delete when referenced (list rulesets); repo-scope cannot modify org checks; audit add/update/remove in services/ruleset/external_check.go
- [X] T082 [US6] Implement the check client per contracts/external-check.md (JSON body, `X-Gitea-Event`, `X-Gitea-Delivery`, `X-Gitea-Signature`, `X-Hub-Signature-256`, egress policy transport, `CheckRedirect` cap 5 with per-hop `CheckHost`, timeout from check or `setting.Rulesets.ExternalCheckTimeout`, response mapping) and `TestExternalCheck` (sample payload for default branch, `status_code`, body ≤ 4096 bytes) in services/ruleset/external_check.go
- [X] T083 [US6] Implement the `ruleset_external_check` unique queue and worker (post `pending` "Waiting for external check", call with 3 retries at 2 s/4 s/8 s backoff, write final status with creator `RulesetCheckUserID` via `commitstatus.CreateCommitStatus`) in services/ruleset/external_check.go, and start the queue in routers/init.go
- [X] T084 [US6] Implement `rulesetNotifier` (embedding `NullNotifier`) handling `PushCommits`, `NewPullRequest`, `PullRequestSynchronized` → find non-disabled rulesets targeting the ref (PR: base branch) requiring `ruleset/<name>` and enqueue `{checkID, repoID, sha, ref, prID}` in services/ruleset/notifier.go, registered at service init
- [X] T085 [P] [US6] Refuse `ruleset/` context prefix unless the creator is `RulesetCheckUserID` in services/repository/commitstatus/commitstatus.go, and map that error to 422 `context prefix "ruleset/" is reserved` in routers/api/v1/repo/status.go
- [X] T086 [US6] Implement external check settings pages (list incl. org checks read-only, new, edit, delete, test connection showing status and first 4 KB; write-only secret field) for repo in routers/web/repo/setting/ruleset.go and org in routers/web/org/setting/ruleset.go with templates/shared/ruleset/checks.tmpl, templates/repo/settings/ruleset_checks.tmpl, templates/org/settings/ruleset_checks.tmpl, routes in routers/web/web.go, external-check suggestions for status-check contexts in templates/shared/ruleset/edit.tmpl, and `*.rulesets.checks.*` strings in options/locale/locale_en-US.json
- [X] T087 [P] [US6] Add the Test connection button handler (`fetch-action`, render status and body) in web_src/js/features/repo-settings-ruleset.ts
- [X] T088 [US6] Implement `ToRulesetExternalCheck` (`has_secret`, `status_context`, never the secret) in services/convert/ruleset.go and endpoints `GET/POST /repos/{owner}/{repo}/rulesets/external-checks`, `GET/PATCH/DELETE …/{id}`, `POST …/{id}/test` in routers/api/v1/repo/ruleset_external_check.go
- [X] T089 [P] [US6] Implement the org external check endpoints in routers/api/v1/org/ruleset_external_check.go, and register all external-check routes in routers/api/v1/api.go (before `/rulesets/{id}` so `external-checks` is not parsed as an ID) and swagger types in routers/api/v1/swagger/repo.go and routers/api/v1/swagger/org.go

**Checkpoint**: External services gate merges through required `ruleset/<name>` statuses.

---

## Phase 9: User Story 7 - Rule Insights shows every evaluation and exception (Priority: P3)

**Goal**: Repo and org Rule Insights pages and API list evaluations and bypass requests with filters, visibility rules and retention.

**Independent Test**: Passing, failing, bypass-actor and request-approved pushes all appear with correct outcomes; filtering by *bypassed* shows two (quickstart §7).

### Tests for User Story 7

- [X] T090 [P] [US7] Unit tests for detail stripping (anonymous/reader sees outcome, ruleset, rule only; writer, pusher and reviewer see path, line, type, redacted value; fingerprint never present) in services/ruleset/insights_test.go
- [X] T091 [P] [US7] Integration test `TestRulesetInsights` covering spec US7 scenarios 1–4 (four outcomes listed and `result=bypass` filter returns two, anonymous on public repo sees no finding location, org member without private repo access does not see its rows, cron `delete_old_ruleset_evaluations` removes old rows) via web pages and API in tests/integration/ruleset_insights_test.go

### Implementation for User Story 7

- [X] T092 [US7] Implement Insights queries and visibility in services/ruleset/insights.go: filter parsing (ruleset, actor login, outcome, ref, push UUID, repo), org view limited to repos the viewer can read, and stripping of `data-model.md` `Evaluation.Details` `Findings[].Path/Line/Redacted` and `Commits[]` emails unless the viewer has code write, is `Evaluation.DoerID`, or reviews `Evaluation.RulesetID`; `Fingerprint` is always stripped
- [X] T093 [US7] Implement `ToRulesetEvaluation` (result names `pass|fail|bypass|evaluate_fail`) in services/convert/ruleset.go and endpoints `GET /repos/{owner}/{repo}/rulesets/evaluations`, `GET …/evaluations/{id}` in routers/api/v1/repo/ruleset_evaluation.go
- [X] T094 [P] [US7] Implement `GET /orgs/{org}/rulesets/evaluations` (members only, extra `repo` filter) in routers/api/v1/org/ruleset_evaluation.go, and register evaluation routes in routers/api/v1/api.go and swagger types in routers/api/v1/swagger/repo.go and routers/api/v1/swagger/org.go
- [X] T095 [US7] Implement the repo Insights page `GET /{owner}/{repo}/activity/rules` (evaluation table with expandable per-rule details, filters, "Bypass requests" tab `?type=requests` with status filter) in routers/web/repo/ruleset.go with templates/repo/rules/insights.tmpl, templates/shared/ruleset/insights_table.tmpl, templates/shared/ruleset/evaluation_details.tmpl, and a "Rule Insights" entry (code read) in templates/repo/navbar.tmpl
- [X] T096 [P] [US7] Implement the org Insights page `GET /{org}/-/rules` (org members, readable repos only, `repo` filter) in routers/web/org/ruleset.go with templates/org/rules/insights.tmpl
- [X] T097 [US7] Register the Insights routes behind `rulesetsEnabled` in routers/web/web.go and add `repo.rules.insights.*` strings in options/locale/locale_en-US.json
- [X] T098 [P] [US7] Register cron task `delete_old_ruleset_evaluations` (`OlderThanConfig`, `@every 24h`, `OLDER_THAN = 4320h`) calling `DeleteEvaluationsOlderThan` in services/cron/tasks_extended.go, and add `admin.dashboard.delete_old_ruleset_evaluations` in options/locale/locale_en-US.json

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, linting and end-to-end validation

- [X] T099 Run `make generate-swagger` and commit templates/swagger/v1-swagger.generated.json; verify with `make swagger-check`
- [X] T100 [P] Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates` and fix findings at their cause
- [X] T101 [P] Run `go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/`, `go test -run '^TestAddRulesetTables$' ./modelmigration/v29/`, `make test-integration#TestRuleset`, `GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e` and `make test-migration`; confirm each integration test < 2 s and the e2e test < 4 s
- [X] T102 Measure SC-007: push 50 commits / 5 MB under push protection + signatures and confirm the hook adds < 2 s versus no rulesets, per specs/001-rulesets-push-protection/quickstart.md "Performance check"
- [X] T103 Walk through specs/001-rulesets-push-protection/quickstart.md manual scenarios 1–8, including the SC-008 search for the full test secret in DB, API, `[mailer] PROTOCOL = dummy` mail log and git output

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–9)**: each depends only on Foundational
- **Polish (Phase 10)**: depends on all desired stories

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies (MVP)
- **US2 (P1)**: after Foundational; independent of US1 (uses T031 commit listing and the T030 registry)
- **US4 (P2)**: after Foundational; independent
- **US3 (P2)**: after Foundational; its tests use push protection or any US1 rule to produce a block, so run it after US1 or US2 is present (either suffices). Its blocked-page form extends T056 (US2) — if US2 is not done yet, create templates/repo/rules/blocked.tmpl with the failing-rules section only
- **US5 (P2)**: after Foundational; independent
- **US6 (P3)**: after Foundational; merge blocking by required `ruleset/<name>` uses the US1 `required_status_checks` checker (T041)
- **US7 (P3)**: after Foundational; its full scenario uses bypass outcomes from US4 and US3, but pages/API work with any recorded evaluation

### Within Each User Story

- Tests first, confirm they fail
- `modules/` → `models/` → `services/` → `routers/`/templates
- Shared files touched by several stories (services/ruleset/rules.go, evaluate.go, message.go, convert/ruleset.go, routers/web/web.go, routers/api/v1/api.go, locale JSON) must be edited sequentially across stories

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001
- Foundational: T008–T011 in parallel after T006; T013–T015 in parallel after T012; T018, T023, T029 in parallel with T017; T021, T026, T028 in parallel with their repo counterparts; T031, T032 in parallel with T030
- After Foundational, US1, US2, US4 and US5 can proceed in parallel by different developers
- Within stories, all tasks marked [P] (separate files)

---

## Parallel Example: User Story 2

```bash
# Tests together:
Task: "Corpus test in modules/secretscan/patterns_test.go"
Task: "Redaction/fingerprint/scanner tests in modules/secretscan/scanner_test.go"
Task: "Diff parser tests in modules/secretscan/diff_test.go"
Task: "Integration test TestRulesetPushProtection in tests/integration/ruleset_push_protection_test.go"

# Independent module files together:
Task: "Built-in patterns in modules/secretscan/patterns.go"
Task: "Redaction and fingerprint in modules/secretscan/redact.go"
```

## Parallel Example: User Story 1

```bash
Task: "Rule checker unit tests in services/ruleset/rules_test.go"
Task: "TestRulesetPushRules in tests/integration/ruleset_push_test.go"
Task: "TestRulesetPullRequestMerge in tests/integration/ruleset_pull_test.go"
Task: "E2E test in tests/e2e/ruleset.test.ts"
# then
Task: "Hook-less release tag checks in services/release/release.go"   # parallel with branch.go work
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup
2. Phase 2 Foundational (management + evaluator framework)
3. Phase 3 US1
4. **STOP and VALIDATE**: quickstart §1 and T037–T039
5. Demo org-wide enforcement

### Incremental Delivery

1. Setup + Foundational → rulesets manageable, evaluated with no rules
2. US1 → MVP (org floor enforced)
3. US2 → push protection (second P1, highest incident value)
4. US4 → release automation safe under Active rulesets
5. US3 → delegated bypass requests
6. US5 → signature rule
7. US6 → external checks
8. US7 → Rule Insights UI/API
9. Polish → swagger, lint, performance, quickstart

### Parallel Team Strategy

After Foundational: Dev A US1 → US6; Dev B US2 → US3; Dev C US4 → US5 → US7. Coordinate edits to the shared files listed above.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Every evaluation, request and decision must be visible in Insights immediately (synchronous inserts, SC-004)
- Never store, log, email or return full secret values or external check secrets (FR-014, FR-031, SC-008)
- Commit after each task or logical group using Conventional Commits with an `Assisted-by` trailer

### Implementation decisions and verification log

Decisions made during `/speckit-implement` without a human available:

- Fixture files `models/fixtures/ruleset*.yml` are empty; tests create rulesets in code so each test states its own setup.
- Organization and repository ruleset settings share one set of handlers in `routers/web/repo/setting/ruleset.go` (scope chosen by `PageIsOrgSettings`) instead of a separate `routers/web/org/setting/ruleset.go`.
- External check statuses are posted by the system user `gitea:rulesets`; only this user may create `ruleset/*` commit status contexts (others get 422).
- The merge-time ruleset check runs inside `CheckPullMergeable`, shared by web UI and API merges; scheduled auto-merges are enforced by the pre-receive hook when they push.
- Swagger annotations list only success and `default` error responses because this tree defines no `notFound`/`forbidden`/`conflict` response types; status codes follow contracts/rest-api.md.
- Required lint fixes: Go type `ruleset.RulesetConditions` renamed to `ruleset.Conditions` (API struct name unchanged); two "nothing to evaluate" returns use `//nolint:nilnil` with a reason, matching existing code.

Deviations in test coverage:

- T058: deploy key and Gitea Actions bypass are covered by the unit test `TestBypassDeployKeyAndActions` (services/ruleset/bypass_test.go) instead of an integration test `TestRulesetActionsBypass`; running a real workflow is out of reach of the integration harness.
- T074: `TestRulesetRequiredSignatures` covers SSH-signed commits by the committer, unsigned, another user's committer email and unknown email. GPG on a secondary email and UI merges signed with the instance key are not covered by an integration test.
- Reviewer-only visibility of the bypass request page is not covered by a dedicated test.

Verification (T100–T103):

- `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates`, `make lint-json`, `make lint-yaml`, `make lint-swagger`, `make swagger-validate`: clean; `make generate-swagger` produces no diff.
- Unit tests (secretscan, models/ruleset, services/ruleset, convert, forms, egress), `TestAddRulesetTables` and `make test-migration`: pass.
- `TestRuleset*` integration tests (10): pass. Under 2 s: FeatureDisabled, APICRUD, ExternalCheck, Insights, BypassActors, RequiredSignatures. 3–4 s: PushRules, PushProtection, PullRequestMerge, BypassRequest; each bundles several git push subtests of at most about 1 s each.
- E2E `tests/e2e/ruleset.test.ts`: passes in chromium (1.4 s), webkit (3.3 s) and firefox (3.6 s).
- SC-007: 50 SSH-signed commits / 5 MB of text pushed to branches alternating with and without a ruleset holding push protection and required signatures. Without: 0.94 s, 0.96 s, 1.24 s. With: 1.22 s, 1.36 s, 1.32 s. Hook overhead 0.08–0.40 s (< 2 s). An earlier non-interleaved run showed about 2 s because the slower pushes all came later as the repository grew.
- T103: the quickstart scenarios were exercised through the automated tests above instead of a manual browser session. SC-008 was checked with a temporary integration test (not kept): after a rejected push with a bypass request, the full test secret was absent from all 121 database tables, the evaluation and bypass request API responses, the blocked-push and Insights pages, the bypass request email and the git output. Not exercised: quickstart 1.5 (combined with branch protection requiring 2 approvals), 4.3 (real Actions workflow), 5.2 UI merge with instance signing, 7.3 manual cron run from the admin dashboard.
