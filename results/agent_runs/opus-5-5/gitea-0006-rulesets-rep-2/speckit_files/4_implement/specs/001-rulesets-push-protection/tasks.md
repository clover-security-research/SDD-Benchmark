---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan (Technical Context, research R18) and quickstart.md list one unit/model test set, one migration test, one integration test per user story and one e2e test. AGENTS.md also requires tests for behavior changes. Following AGENTS.md, tests are the fewest and fastest that cover each story, and existing tests are extended where possible. Integration tests should take under 2 s and the e2e test under 4 s.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Gitea monolith at repository root: `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/`, `options/`, `tests/` (see plan.md "Project Structure").

Rules for every task:

- New `.go` files get a copyright header with the year 2026.
- Only `options/locale/locale_en-US.json` is edited for strings.
- Every UI and API route returns 404 when `[rulesets] ENABLED = false` (contracts/web-ui.md, contracts/rest-api.md).
- The full secret value must never be stored, logged, emailed, rendered or returned (FR-014, SC-010).

**Decisions made while generating tasks (nobody was available to ask)**:

- **CRUD placement.** Every story needs rulesets that can be created and loaded, so ruleset CRUD (service and REST API) is in Foundational. The web settings forms are in US1, which is the story about configuring rulesets.
- **Model structs and migration.** All 8 tables are created by one migration (370), so every model struct is defined in Foundational. Behavior on top of those models (transitions, searches, upserts) lives in the story that needs it.
- **Bypass list form controls.** The ruleset form's bypass actor rows belong to US4 and the reviewer team dropdown belongs to US3. The API accepts both from Foundational on, so tests for earlier stories can configure them through the API.
- **Personal-repository notes.** The edge case about personal repositories (no teams, so no reviewers) is enforced by the validation in T018 and needs no separate task.
- **Cheat sheet docs.** The cheat sheet update goes to a companion PR in the separate docs repository (plan.md, development.md). It is listed as a Polish task but done outside this tree.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Required reading, instance configuration and shared constants

- [X] T001 Read the project guides required by AGENTS.md before writing code: docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/testing.md, docs/development.md
- [X] T002 [P] Add the `[rulesets]` settings struct (`Enabled`, `BuiltinSecretPatterns`, `MaxRulesetsPerOwner`, `ExternalCheckTimeout`, `InsightsRetention`), mapped with `mustMapSetting` and following modules/setting/audit.go, in modules/setting/ruleset.go, and call its loader from the settings load sequence in modules/setting/setting.go (contracts/configuration.md)
- [X] T003 [P] Document the `[rulesets]` section, the `[cron.cleanup_ruleset_insights]` and `[cron.expire_ruleset_bypass_requests]` tasks and `[queue.ruleset_external_check]` in custom/conf/app.example.ini, exactly as in contracts/configuration.md
- [X] T004 [P] Add the ruleset audit action constants from research R15 (`{repository,organization}:ruleset:{add,update,remove}`, `repository:ruleset:bypass_request:{approve,deny}`, `{repository,organization}:ruleset:external_check:{add,remove}`) in models/audit/action.go and register them in `ScopedActions` in services/audit/scoped.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, targeting, the evaluator skeleton, pre-receive integration with Insights recording, and ruleset CRUD (service and API)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T005 Create the `Ruleset` model with `RulesetConditions` and `Rule` JSON types and the rule type constants, registered with `db.RegisterModel` in `init()`, in models/ruleset/ruleset.go. Column types, indexes and uniqueness follow data-model.md `Ruleset.ID`, `Ruleset.OwnerID`, `Ruleset.RepoID`, `Ruleset.Name`, `Ruleset.Target`, `Ruleset.Enforcement`, `Ruleset.Conditions`, `Ruleset.Rules`, `Ruleset.CreatorID`, `Ruleset.UpdaterID` and `Ruleset.CreatedUnix`/`UpdatedUnix`. The JSON shapes follow data-model.md `RulesetConditions.RefName`, `RulesetConditions.RepositoryName` and the `Rule` table (`Type` and `Parameters` per type)
- [X] T006 [P] Create the `RulesetBypassActor` and `RulesetBypassReviewer` models with actor type constants, unique indexes and the delete-by-reference helpers (`DeleteBypassActorsByActor(ctx, actorType, actorID)`, `DeleteBypassReviewersByTeam(ctx, teamID)`) in models/ruleset/bypass.go. Fields: data-model.md `RulesetBypassActor.ID`, `RulesetBypassActor.RulesetID`, `RulesetBypassActor.ActorType`, `RulesetBypassActor.ActorID`, `RulesetBypassReviewer.ID`, `RulesetBypassReviewer.RulesetID`, `RulesetBypassReviewer.TeamID`
- [X] T007 [P] Create the `RulesetBypassRequest` model struct with status constants and the composite hook-lookup index `(repo_id, ruleset_id, ref_name, requester_id, status)` in models/ruleset/bypass_request.go. Struct and indexes only; behavior comes in US3. Fields: data-model.md `RulesetBypassRequest.ID`, `RulesetBypassRequest.RepoID`, `RulesetBypassRequest.RulesetID`, `RulesetBypassRequest.RuleSuiteID`, `RulesetBypassRequest.RefName`, `RulesetBypassRequest.RequesterID`, `RulesetBypassRequest.Reason`, `RulesetBypassRequest.CoveredRules`, `RulesetBypassRequest.CoveredFindings`, `RulesetBypassRequest.Status`, `RulesetBypassRequest.DeciderID`, `RulesetBypassRequest.DecisionComment`, `RulesetBypassRequest.DecidedUnix`, `RulesetBypassRequest.ExpiresUnix`, `RulesetBypassRequest.CreatedUnix`
- [X] T008 [P] Create the `RulesetRuleSuite` and `RulesetEvaluation` models, the `EvaluationDetails`, `Finding`, signer and skipped-file JSON types, outcome/source constants, and `InsertRuleSuite(ctx, suite, evaluations)` (one suite plus N evaluations) in models/ruleset/insights.go. Fields: data-model.md `RulesetRuleSuite.ID`, `RulesetRuleSuite.RepoID`, `RulesetRuleSuite.OwnerID`, `RulesetRuleSuite.DoerID`, `RulesetRuleSuite.DoerExtra`, `RulesetRuleSuite.RefName`, `RulesetRuleSuite.BeforeSHA`/`AfterSHA`, `RulesetRuleSuite.Source`, `RulesetRuleSuite.Result`, `RulesetRuleSuite.CreatedUnix`, `RulesetEvaluation.ID`, `RulesetEvaluation.RuleSuiteID`, `RulesetEvaluation.RepoID`, `RulesetEvaluation.OwnerID`, `RulesetEvaluation.RulesetID`, `RulesetEvaluation.RulesetName`, `RulesetEvaluation.RulesetOwnerType`, `RulesetEvaluation.Enforcement`, `RulesetEvaluation.Outcome`, `RulesetEvaluation.BypassActorType`/`BypassActorID`, `RulesetEvaluation.BypassRequestID`, `RulesetEvaluation.Details`, `RulesetEvaluation.CreatedUnix`, the `EvaluationDetails.Rules`, `EvaluationDetails.Findings`, `EvaluationDetails.Signers` and `EvaluationDetails.SkippedFiles` elements, and `Finding.PatternID`, `Finding.PatternName`, `Finding.Path`, `Finding.Line`, `Finding.CommitSHA`, `Finding.Redacted`, `Finding.Fingerprint` (no field may hold the full value)
- [X] T009 [P] Create the `RulesetExternalCheck` and `RulesetCheckResult` model structs with state constants and the unique indexes in models/ruleset/external_check.go. Structs and indexes only; behavior comes in US6. Fields: data-model.md `RulesetExternalCheck.ID`, `RulesetExternalCheck.OwnerID`, `RulesetExternalCheck.RepoID`, `RulesetExternalCheck.Name`, `RulesetExternalCheck.URL`, `RulesetExternalCheck.SecretEncrypted`, `RulesetExternalCheck.TimeoutSeconds`, `RulesetExternalCheck.CreatorID`, `RulesetExternalCheck.CreatedUnix`/`UpdatedUnix`, `RulesetCheckResult.ID`, `RulesetCheckResult.CheckID`, `RulesetCheckResult.RepoID`, `RulesetCheckResult.CommitSHA`, `RulesetCheckResult.State`, `RulesetCheckResult.Description`, `RulesetCheckResult.TargetURL`, `RulesetCheckResult.HTTPStatus`, `RulesetCheckResult.FailureDetails`, `RulesetCheckResult.Attempts`, `RulesetCheckResult.UpdatedUnix`
- [X] T010 Create migration 370, "Add ruleset tables", as `AddRulesetTables` in modelmigration/v29/v370.go. It uses frozen copies of the 8 structs from T005–T009 and `SyncWithOptions` with `IgnoreDropIndices`, and is registered with `newMigration(370, …)` in modelmigration/migrations.go. Add `TestAddRulesetTables` in modelmigration/v29/v370_test.go
- [X] T011 [P] Add `models/ruleset/main_test.go` (`unittest.MainTest`) and the fixtures models/fixtures/ruleset.yml, models/fixtures/ruleset_bypass_actor.yml and models/fixtures/ruleset_bypass_reviewer.yml (one org ruleset on org 3 and one repo ruleset; empty files for the other tables if `unittest` needs them)

### Targeting and loading

- [X] T012 Implement ref and repository matching (`(*Ruleset).MatchesRef(refName, defaultBranch)`, `(*Ruleset).MatchesRepo(repoName)`) in models/ruleset/ruleset.go. Use `modules/glob` with `/` as the separator for refs and no separator, case-insensitive, for repository names. Support `~DEFAULT_BRANCH` and `~ALL`. Exclude wins over include and an empty include matches nothing. A branch pattern never matches a tag (data-model.md `RulesetConditions.RefName`, `RulesetConditions.RepositoryName`, `Ruleset.Target`; research R3). Add table tests in models/ruleset/ruleset_test.go
- [X] T013 Implement `FindApplicableRulesets(ctx, repo)` in models/ruleset/ruleset.go. It runs one indexed query for the repository's rulesets plus its owner organization's rulesets with `enforcement != 'disabled'` (data-model.md `Ruleset.Enforcement`), then filters org rulesets by `MatchesRepo` on the current repository name (research R5; renames and transfers). Also add `FindRulesets(ctx, ownerID, repoID, listOptions)` ordered by `id DESC`, `GetRulesetByID` and `CountRulesets(ctx, ownerID, repoID)`. Extend models/ruleset/ruleset_test.go

### Evaluator skeleton and pre-receive integration

- [X] T014 Define `RefUpdateFacts` in services/ruleset/evaluate.go: doer, doer permission, deploy key ID, Actions task ID, repository, ref name, old/new SHA, is create/delete/non-fast-forward, PR ID, source, new commits, findings, signers and skipped files. Add a pure `Evaluate(facts, rulesets) []Outcome` that returns per-ruleset outcomes `pass`/`fail`/`bypassed`/`evaluate_fail` with per-rule details (data-model.md `RulesetEvaluation.Outcome`, `RulesetEvaluation.Enforcement`, `EvaluationDetails.Rules`). It needs a pluggable per-rule check hook (rules are added by the stories) and an `IsRejected` result that is true when any Active ruleset fails (research R5). Add services/ruleset/evaluate_test.go
- [X] T015 Implement `CheckRefUpdate(ctx, opts)` in services/ruleset/push.go. It loads applicable rulesets (T013) and stops early when there are none. It then collects facts, listing new commits with `rev-list <new> --not --all` for creation and `rev-list <old>..<new>` for updates, run with the hook quarantine env as in routers/private/hook_verification.go (research R2). It calls `Evaluate` and, when at least one Active or Evaluate ruleset applies, persists one suite and N evaluations via `InsertRuleSuite`. `RulesetRuleSuite.Result` is set per data-model.md and `RulesetEvaluation.RulesetName`/`RulesetOwnerType` are snapshotted. Finally it builds the rejection text from contracts/git-push.md (one block per failing Active ruleset, rules in data-model.md order, the Insights link `/{owner}/{repo}/rules/insights/{suite_id}`)
- [X] T016 Call `ruleset_service.CheckRefUpdate` from `preReceiveBranch` and `preReceiveTag` in routers/private/hook_pre_receive.go, only after the existing permission and branch protection checks pass and only when `setting.Rulesets.Enabled` is true. Pass `ctx.env`, the doer, the permission, `opts.PullRequestID` and the push source. On rejection, respond with `ctx.PrivateUserErrorf` (research R1)
- [X] T017 [P] Make sure pre-receive rejections from rulesets reach users of the web editor, contents API and merges as a readable error, building on the existing `git.IsErrPushRejected` handling in services/repository/files/temp_repo.go and services/pull/merge.go. Only adjust the message extraction if it currently drops the hook's `remote: error:` lines

### Ruleset CRUD (service and REST API)

- [X] T018 Implement `CreateRuleset`, `UpdateRuleset` and `DeleteRuleset` in services/ruleset/ruleset.go. Each runs in `db.WithTx` and saves the ruleset, bypass actors and reviewer rows together. Validation, all failures returning typed errors for 422:
  - data-model.md `Ruleset.Name`: case-insensitive uniqueness checked in the service.
  - data-model.md `Ruleset.Target`: ref patterns must carry the matching prefix.
  - data-model.md `Ruleset.Enforcement`: org default `evaluate` per FR-004, repo default `active`.
  - data-model.md `RulesetConditions.RefName` and `RulesetConditions.RepositoryName`: required on org rulesets, absent on repo rulesets, glob compiled.
  - data-model.md `Ruleset.Rules`: each type at most once; `pull_request` and `required_status_checks` only with a branch target; `RequiredApprovingReviewCount` range.
  - data-model.md `RulesetBypassActor.ActorType` and `RulesetBypassActor.ActorID`: scope rules.
  - data-model.md `RulesetBypassReviewer.TeamID`: org-owned teams only, refused for personal repositories.
  - `MaxRulesetsPerOwner` limit on create, with the message `ruleset limit of N reached`.

  Org rulesets are writable only by org owners, never by repo admins (FR-005). Deleting a ruleset marks its pending requests `expired` and keeps evaluations. Record the T004 audit events with `audit.RecordScoped`. Add services/ruleset/ruleset_test.go
- [X] T019 [P] Add the API structs `Ruleset`, `RulesetConditions`, `RulesetRule`, `RulesetBypassActor`, `CreateRulesetOption` and `EditRulesetOption` with swagger comments, following the JSON in contracts/rest-api.md "Ruleset object", in modules/structs/repo_ruleset.go
- [X] T020 Add `ToRuleset` (maps `actor_type` values `User`/`Team`/`RepositoryAdmin`/`DeployKey`/`GiteaActions` and `source_type`) in services/convert/ruleset.go
- [X] T021 Implement the org ruleset endpoints (`GET`/`POST /orgs/{org}/rulesets`, `GET`/`PATCH`/`DELETE /orgs/{org}/rulesets/{id}`) in routers/api/v1/org/ruleset.go. Implement the repo ruleset endpoints (`GET /repos/{owner}/{repo}/rulesets?includes_parents=true`, `POST`, `GET`/`PATCH`/`DELETE …/{id}`, with 403 on inherited rulesets) in routers/api/v1/repo/ruleset.go. Register the routes in routers/api/v1/api.go with token scopes and a 404 guard when disabled. Add swagger registrations in routers/api/v1/swagger/options.go, routers/api/v1/swagger/repo.go and routers/api/v1/swagger/org.go (contracts/rest-api.md "Rulesets")
- [X] T022 [P] Remove bypass actor and reviewer rows when the referenced user, team or deploy key/token is deleted: call the T006 helpers from services/user/delete.go, from `DeleteTeam` in services/org/team.go and from deploy key deletion in services/asymkey/deploy_key.go (spec edge case "Deleted reviewer team or bypass user")

**Checkpoint**: Rulesets can be created through the API and applicable rulesets are evaluated and recorded on every ref update; no rule types are enforced yet.

---

## Phase 3: User Story 1 - Organization owner enforces one policy across many repositories (Priority: P1) 🎯 MVP

**Goal**: Org and repo rulesets with Active/Evaluate/Disabled, repo and ref targeting, *Restrict deletions/creations*, *Block force pushes* and *Require a pull request*, enforced on every write path together with branch protection. Settings UI includes the inherited read-only view.

**Independent Test**: Create an org ruleset with *Block force pushes* and *Require a pull request* targeting `*` minus `sandbox-*`. A direct or force push to `main` of a targeted repo is rejected, the same push to `sandbox-x` is accepted, and a repo admin cannot edit, disable or switch the ruleset to Evaluate.

### Tests for User Story 1

- [X] T023 [P] [US1] Write `TestRulesetOrgEnforcement` in tests/integration/ruleset_org_enforcement_test.go, covering acceptance scenarios 1–7 of US1:
  - a force push to `~DEFAULT_BRANCH` is rejected and the message names the ruleset and rule; the same push to `sandbox-demo` is accepted;
  - a direct push, a web editor commit and a contents API `PUT` to `main` are rejected; a PR merge with one head-commit approval succeeds;
  - an org ruleset defaults to Evaluate and records `evaluate_fail`;
  - the repo admin gets 403 on PATCH/DELETE of an inherited ruleset;
  - branch protection and the ruleset must both pass;
  - a repo ruleset applies in addition to the org ruleset;
  - with `ENABLED = false`, nothing is evaluated.

  Reuse the push helpers in tests/integration/git_general_test.go
- [X] T024 [P] [US1] Add cases for deletion, creation and non-fast-forward, and for the stale-approval rule of `pull_request`, to services/ruleset/evaluate_test.go

### Implementation for User Story 1

- [X] T025 [US1] Implement the `deletion`, `creation` and `non_fast_forward` rule checks in services/ruleset/evaluate.go. In services/ruleset/push.go, compute the facts: delete/create from zero SHAs, non-fast-forward via `merge-base --is-ancestor` with the hook env (data-model.md `Ruleset.Rules`; FR-008)
- [X] T026 [US1] Implement the `pull_request` rule in services/ruleset/merge.go. In the hook, any branch update with `PullRequestID == 0` fails. On the merge path, count distinct approvers that have a non-dismissed `Approve` review on the PR's current head commit and code write access, and compare against `RequiredApprovingReviewCount` (data-model.md `Ruleset.Rules` `pull_request` parameters; FR-009, research R7). Wire it into `Evaluate` and add `CheckPullRequestRulesets(ctx, pr, doer)` for pre-merge feedback
- [X] T027 [US1] Call `CheckPullRequestRulesets` from `CheckPullMergeable` in services/pull/check.go so that the merge button, auto-merge and the API refuse with the ruleset reason. The branch-protection admin force-merge override must not skip rulesets (research R7 note)
- [X] T028 [P] [US1] Pre-check rulesets before writing: in `VerifyBranchProtection` in services/repository/files/update.go and `Validate` in services/repository/files/patch.go, return an error naming the ruleset and rule when *Require a pull request* applies to the branch and the doer is not a bypass actor
- [X] T029 [P] [US1] Make `CanCommitToBranch` in services/context/repo.go honour rulesets, so that the web editor only offers *Create a new branch and start a pull request* when *Require a pull request* applies (contracts/web-ui.md "Merge box and web editor")
- [X] T030 [P] [US1] List failing ruleset rules (missing approvals) next to the branch protection messages in templates/repo/issue/view_content/pull_merge_box.tmpl. Prepare the data in the PR view handler that already computes branch protection state (routers/web/repo/pull.go or the merge-box data function it uses)
- [X] T031 [US1] Add the repo settings handlers in the new routers/web/repo/setting/rulesets.go: list repo rulesets plus inherited org rulesets labelled *Inherited from {org}*, new (`?target=branch|tag`), edit, POST save and delete. An inherited ID renders read-only and POST returns 403. Fields: name, enforcement radio, target, ref include/exclude rows with *Default branch* / *All* presets, and rule checkboxes with the approvals count (contracts/web-ui.md "Ruleset form"; data-model.md `Ruleset.Name`, `Ruleset.Enforcement`, `Ruleset.Target`, `RulesetConditions.RefName`, `Ruleset.Rules`). Handlers build view structs and call T018
- [X] T032 [P] [US1] Create the templates templates/repo/settings/rulesets.tmpl (list) and templates/repo/settings/rulesets_edit.tmpl (form, read-only mode for inherited rulesets), and add a *Rulesets* entry under *Branches* in templates/repo/settings/navbar.tmpl
- [X] T033 [US1] Add the org settings handlers in the new routers/web/org/setting_rulesets.go (list, new preselecting *Evaluate*, edit, delete; org owners only). They include repository include/exclude rows (data-model.md `RulesetConditions.RepositoryName`) and reuse the form view-struct builder from T031
- [X] T034 [P] [US1] Create templates/org/settings/rulesets.tmpl and templates/org/settings/rulesets_edit.tmpl (reusing the shared form partial from T032 where possible), and add a *Rulesets* entry in templates/org/settings/navbar.tmpl
- [X] T035 [P] [US1] Create the vanilla TS module that adds and removes pattern rows and applies the presets in web_src/js/features/repo-settings-ruleset.ts. Wire it up next to `initRepoSettingsBranches` (web_src/js/features/repo-settings.ts) and the org settings init. Use `tw-*` and `flex-*` helpers and `!` instead of `?.`
- [X] T036 [US1] Add the read-only rules list for repo readers (FR-042) in the new routers/web/repo/rules.go with templates/repo/rules/list.tmpl. Add the API endpoint `GET /repos/{owner}/{repo}/rules/branches/{branch}` in routers/api/v1/repo/ruleset.go with its swagger registration
- [X] T037 [US1] Register all US1 web routes (repo `/settings/rulesets…`, `/rules`; org `/org/{org}/settings/rulesets…`) with the disabled → 404 guard in routers/web/web.go
- [X] T038 [P] [US1] Add the US1 locale strings (settings, form labels, enforcement names, rule names, inherited label, rejection reasons) in options/locale/locale_en-US.json
- [X] T039 [P] [US1] Write the e2e test "create a repository ruleset in the UI" in tests/e2e/repo-rulesets.test.ts, using semantic locators and no sleeps

**Checkpoint**: US1 is fully functional. Org/repo rulesets are enforced on git push, web editor, contents API and merges; Evaluate results are recorded; inherited rulesets are read-only.

---

## Phase 4: User Story 2 - Push protection blocks credentials before they land (Priority: P1)

**Goal**: Scan lines added by new commits for built-in and custom secret patterns, reject the push, store findings redacted with a keyed fingerprint, and show a restricted blocked push page.

**Independent Test**: Enable *Push protection* on an Active ruleset and push a commit containing a well-known secret format. The push is rejected, the git output is correct, the blocked push page shows the redacted finding, and the branch has not moved.

### Tests for User Story 2

- [X] T040 [P] [US2] Write the unit tests in modules/secretscan/scanner_test.go:
  - every built-in pattern has a positive and a negative sample;
  - redaction keeps the known prefix plus the last 4 characters (`…` plus the last 2 below 12 characters);
  - fingerprints are stable and keyed;
  - the keyword prefilter works;
  - custom patterns are validated (invalid RE2, over 1024 characters, more than 20 patterns, matches `""`).

  Add `BenchmarkScan` over about 10 MB of diff lines (SC-009)
- [X] T041 [P] [US2] Add unit tests for the streaming `git log -p` parser in services/ruleset/secrets_test.go: only `+` lines and `++` for merges are scanned; moved lines are not reported; binary and oversize files are skipped and recorded; a secret added then removed within the push is still found
- [X] T042 [P] [US2] Write `TestRulesetPushProtection` in tests/integration/ruleset_push_protection_test.go, covering acceptance scenarios 1–6 of US2:
  - the rejection output lists the type, file, line and link, and `ls-remote` shows the ref unchanged;
  - the blocked push page shows the redacted value to the pusher and hides details from an unrelated reader;
  - a custom pattern's name is used as the type;
  - moving an existing line passes;
  - add-then-remove is rejected;
  - Evaluate records `evaluate_fail`;
  - neither the response bodies nor the logs contain the test secret.

### Implementation for User Story 2

- [X] T043 [P] [US2] Add the built-in pattern table in modules/secretscan/patterns.go: about 40 high-confidence patterns, each with an ID, display name, RE2 regex, lower-cased prefilter keywords and the length of the known prefix to keep (research R9). Each produces data-model.md `Finding.PatternID` and `Finding.PatternName`
- [X] T044 [US2] Implement the following in modules/secretscan/scanner.go:
  - `NewScanner(builtin bool, custom []CustomPattern)` and `ValidateCustomPatterns`, using the limits in data-model.md `Rule` table `push_protection` parameters;
  - `ScanLine(path, line, lineNo)`, with the keyword prefilter before the regex;
  - `Redact`, which produces data-model.md `Finding.Redacted` (no full value);
  - `Fingerprint(key, patternID, value)`, HMAC-SHA256, which produces data-model.md `Finding.Fingerprint`. The key is passed in so the module has no upward imports.
- [X] T045 [US2] Implement the streaming scan in services/ruleset/secrets.go:
  - Run one `git log --format=%H -p -U0 --no-color --no-ext-diff --no-textconv --no-renames --diff-merges=dense-combined <range>` per ref update with the hook env and `RunWithStderr`, parsing it line by line.
  - Skip files over 1 MB (checked with `cat-file --batch-check` on the post-image blobs) and binary files, recording them in data-model.md `EvaluationDetails.SkippedFiles`.
  - Suppress matches whose fingerprint also appears on a removed line of the same commit.
  - Derive the fingerprint key from `setting.GetGeneralTokenSigningSecret()`.

  Only run the scan when an applicable ruleset has `push_protection` (research R9)
- [X] T046 [US2] Add the `push_protection` rule check to services/ruleset/evaluate.go. Feed findings from T045 into `RefUpdateFacts` in services/ruleset/push.go and store them in data-model.md `EvaluationDetails.Findings`. Extend the rejection text in services/ruleset/push.go: at most 10 findings, then `… and N more`, plus the bypass hint only when the ruleset has reviewers (contracts/git-push.md)
- [X] T047 [US2] Validate custom patterns on save in services/ruleset/ruleset.go using `secretscan.ValidateCustomPatterns`, so that errors return 422 with the parse error (FR-013). Add the custom pattern rows (name and regex) to the ruleset form in templates/repo/settings/rulesets_edit.tmpl and its handler in routers/web/repo/setting/rulesets.go
- [X] T048 [US2] Implement `CanViewRestrictedDetails(ctx, doer, suite, evaluation)` in the new services/ruleset/insights.go. It is true for the suite's actor, members of the ruleset's reviewer teams, repo admins, and org owners for org rulesets (FR-015/FR-035; contracts/web-ui.md "Restricted details"). Add `LoadSuiteForViewer`, which strips data-model.md `EvaluationDetails.Findings`, rejected-commit SHAs and `EvaluationDetails.Signers` of rejected commits for other viewers
- [X] T049 [US2] Add the blocked push page handler for `/{owner}/{repo}/rules/insights/{suite_id}` in routers/web/repo/rules.go and the template templates/repo/rules/suite.tmpl. The page shows each ruleset with its rules and outcome, plus the findings (type, path, line, commit, redacted value) when allowed, and `N findings (details hidden)` otherwise. Register the route in routers/web/web.go
- [X] T050 [P] [US2] Add the US2 locale strings (push protection rule, finding labels, hidden-details text) in options/locale/locale_en-US.json

**Checkpoint**: US1 and US2 both work. Secrets are blocked on every write path and the blocked push page respects visibility.

---

## Phase 5: User Story 3 - Contributor requests and receives a bypass (Priority: P2)

**Goal**: A blocked user submits a bypass request (web, API or push option). Reviewer team members are notified in Gitea and by email, and one of them approves or denies. For 24 hours, an approval lets the requester push the covered violations; pending requests expire after 7 days.

**Independent Test**: Configure a ruleset with a bypass reviewer team and trigger a push-protection block. Submit a request and approve it as a team member, then push a rebased version of the same change. The push is accepted and Insights shows *bypassed (request #N)*.

### Tests for User Story 3

- [X] T051 [P] [US3] Add model tests for the conditional transitions in models/ruleset/bypass_request_test.go: first decision wins; deciding after expiry affects zero rows; expiry only flips `pending`
- [X] T052 [P] [US3] Write `TestRulesetBypassRequest` in tests/integration/ruleset_bypass_request_test.go, covering acceptance scenarios 1–7 of US3:
  - a request is created via the push option, the web UI and the API;
  - a reviewer receives the notification and a mail without the secret;
  - deciding your own request is refused;
  - the second decision returns 409;
  - an amended push with the same secret is accepted and recorded as `bypassed` with the request ID;
  - a different secret or rule is rejected;
  - another user's push and an approval older than 24 h are not covered;
  - the expiry cron marks old requests `expired`.

### Implementation for User Story 3

- [X] T053 [US3] Implement the request model functions in models/ruleset/bypass_request.go:
  - `CreateBypassRequest`, which sets data-model.md `RulesetBypassRequest.Status` to `pending` and `RulesetBypassRequest.ExpiresUnix` to created + 7d;
  - `DecideBypassRequest`, a conditional `UPDATE … WHERE status='pending' AND expires_unix > now`. On approve it sets `ExpiresUnix` to decided + 24h and fills data-model.md `RulesetBypassRequest.DeciderID`, `RulesetBypassRequest.DecisionComment` and `RulesetBypassRequest.DecidedUnix`;
  - `ExpirePendingBypassRequests`;
  - `FindUsableApprovals(ctx, repoID, rulesetID, refName, requesterID)`;
  - `FindBypassRequests(ctx, opts)`, ordered by `id DESC`.
- [X] T054 [US3] Implement the request service in services/ruleset/bypass_request.go:
  - `CreateBypassRequest(ctx, doer, suiteID, rulesetID, reason)` is allowed only for the suite's actor, a failed Active ruleset that has reviewers, and a non-empty reason (data-model.md `RulesetBypassRequest.Reason`). It returns 409 when a pending or approved request already exists for that suite and ruleset. It fills data-model.md `RulesetBypassRequest.CoveredRules` and `RulesetBypassRequest.CoveredFindings` with redacted data only.
  - `DecideBypassRequest(ctx, doer, id, approve, comment)` requires the doer to be a current member of a reviewer team and not the requester (data-model.md `RulesetBypassRequest.DecisionComment`), and records the audit event.
  - It fires the notify events.
- [X] T055 [US3] Apply usable approvals in the evaluator. When a ruleset fails, load the approvals with `FindUsableApprovals` in services/ruleset/push.go and pass them in facts. In services/ruleset/evaluate.go, the outcome becomes `bypassed` with data-model.md `RulesetEvaluation.BypassRequestID` only when every violation is covered: rule types by `CoveredRules`, and findings by fingerprint in `CoveredFindings` (FR-022; research R10)
- [X] T056 [US3] Read the `ruleset.bypass-reason` push option in routers/private/hook_pre_receive.go and pass it to services/ruleset/push.go. For each failing ruleset with reviewers, create or reuse the pending request. Append `Bypass request #N submitted: <url>` to the output, and reject an empty reason with `ruleset.bypass-reason must not be empty` (contracts/git-push.md)
- [X] T057 [P] [US3] Add `NotificationSourceBypassRequest` in models/activities/notification.go, with its link pointing at `/{owner}/{repo}/rules/bypass-requests`. Handle it at the switch points: `HTMLURL`/`Link` in models/activities/notification.go, services/convert/notification.go, `subjectToSource` in routers/api/v1/notify/notifications.go, and templates/user/notification/notification_div.tmpl (research R11)
- [X] T058 [P] [US3] Add the `RulesetBypassRequested` and `RulesetBypassDecided` methods to the notifier interface in services/notify/notifier.go, to the dispatch functions in services/notify/notify.go and to the null notifier. Implement them in services/ruleset/notify.go: create per-user notifications for every reviewer team member, or for the requester on a decision, and call the mailer. Register this notifier at init
- [X] T059 [P] [US3] Implement the request and decision mails in services/mailer/mail_ruleset.go, grouping recipients by language as `SendRepoTransferNotifyMail` in services/mailer/mail_repo.go does. Mails include the repository, branch, rule, redacted finding and reason, or the decision and comment. Add the templates templates/mail/repo/ruleset_bypass_request.tmpl and templates/mail/repo/ruleset_bypass_decision.tmpl with their `.devtest.yml` samples
- [X] T060 [US3] Add the web handlers in routers/web/repo/rules.go and the template templates/repo/rules/bypass_requests.tmpl:
  - the *Request bypass* form (reason) on the blocked push page, in templates/repo/rules/suite.tmpl;
  - `/{owner}/{repo}/rules/bypass-requests` (list with status, requester, reason, decider, time, comment; FR-037) and `/{id}`;
  - POST `/{id}/approve` and `/{id}/deny`, with an optional comment.

  Register the routes in routers/web/web.go
- [X] T061 [US3] Add the reviewer team dropdown, limited to teams of the owning organization and hidden for personal repositories, to templates/repo/settings/rulesets_edit.tmpl and the handlers in routers/web/repo/setting/rulesets.go and routers/web/org/setting_rulesets.go (data-model.md `RulesetBypassReviewer.TeamID`)
- [X] T062 [US3] Add the bypass request API: the `BypassRequest`, `CreateBypassRequestOption` and `DecideBypassRequestOption` structs in modules/structs/repo_ruleset.go; the converter in services/convert/ruleset.go, which applies findings visibility via `CanViewRestrictedDetails`; the `POST`/`GET …/rulesets/bypass-requests`, `GET …/{id}`, `POST …/{id}/approve` and `POST …/{id}/deny` endpoints (201/200/403/409) in routers/api/v1/repo/ruleset.go; the routes in routers/api/v1/api.go; and the swagger registrations (contracts/rest-api.md "Bypass requests")
- [X] T063 [P] [US3] Register the cron task `expire_ruleset_bypass_requests` (`@every 1h`) calling `ExpirePendingBypassRequests` in services/cron/tasks_extended.go, and add the `admin.dashboard.expire_ruleset_bypass_requests` string in options/locale/locale_en-US.json
- [X] T064 [P] [US3] Add the US3 locale strings (request form, statuses, decision actions, notification and mail subjects) in options/locale/locale_en-US.json

**Checkpoint**: Delegated bypass works end to end without any change to US1 or US2 behavior.

---

## Phase 6: User Story 4 - Release automation pushes without pull requests (Priority: P2)

**Goal**: Bypass actors (user, team, repository Admin role, deploy key or token, Gitea Actions with provenance check) skip every rule of their ruleset, and the bypass is recorded.

**Independent Test**: Use a ruleset with *Require a pull request* and **Gitea Actions** in its bypass list. A tag-triggered workflow push to `main` is accepted and recorded as *bypassed by Gitea Actions*. The same workflow run from a commit that is only on an untargeted branch is rejected.

### Tests for User Story 4

- [X] T065 [P] [US4] Add unit tests for actor matching in services/ruleset/bypass_test.go: user, team, repo_admin, deploy_key, actions-with-ancestor and actions-without-ancestor; a bypass of one ruleset does not skip another
- [X] T066 [P] [US4] Write `TestRulesetActionsBypass` in tests/integration/ruleset_actions_bypass_test.go, covering acceptance scenarios 1–3 of US4:
  - an Actions-token push whose task commit is on `main` is accepted and recorded with `BypassActorType = actions`;
  - a task commit that is only on a feature branch is rejected;
  - pushes by a user bypass actor and by a deploy key bypass actor are accepted and recorded.

  Set up the Actions task through fixtures or the helpers in existing `actions_*_test.go` instead of running a real runner, so the test stays under 2 s

### Implementation for User Story 4

- [X] T067 [US4] Implement `MatchBypassActor(ctx, facts, ruleset)` in services/ruleset/bypass.go (data-model.md `RulesetBypassActor.ActorType`, `RulesetBypassActor.ActorID`; research R6):
  - `user`: the doer's ID equals the actor ID.
  - `team`: `organization.IsUserInTeams`.
  - `repo_admin`: `Permission.IsAdmin()`.
  - `deploy_key`: `GetDeployKeyUserDeployKeyID`.
  - `actions`: `GetActionsUserTaskID` → task `CommitSHA`, which must be an ancestor (`merge-base --is-ancestor` with the hook env) of the head of an existing branch matched by the same ruleset, checking `~DEFAULT_BRANCH` first.
- [X] T068 [US4] Call `MatchBypassActor` before the rule checks in services/ruleset/evaluate.go and services/ruleset/push.go. A match sets the outcome to `bypassed` and fills data-model.md `RulesetEvaluation.BypassActorType`/`BypassActorID`. In services/ruleset/push.go, set data-model.md `RulesetRuleSuite.DoerID` (system IDs −2/−3) and `RulesetRuleSuite.DoerExtra` for Actions and deploy keys. Bypass runs only after the hook's existing permission check (FR-024)
- [X] T069 [US4] Apply bypass actors to the pre-checks: `CheckPullRequestRulesets` (services/ruleset/merge.go), the files pre-check (T028) and `CanCommitToBranch` (T029) all skip a ruleset whose bypass list matches the doer
- [X] T070 [US4] Add bypass actor rows to the ruleset form in templates/repo/settings/rulesets_edit.tmpl, routers/web/repo/setting/rulesets.go, routers/web/org/setting_rulesets.go and web_src/js/features/repo-settings-ruleset.ts. Use user and team search dropdowns (teams only on org rulesets), a *Repository admin* option, a deploy key dropdown (repo rulesets only) and a *Gitea Actions* option (data-model.md `RulesetBypassActor.ActorType`, `RulesetBypassActor.ActorID`)
- [X] T071 [P] [US4] Show the bypass entry (*bypassed by …*) on the blocked push page in templates/repo/rules/suite.tmpl, and add the US4 locale strings in options/locale/locale_en-US.json

**Checkpoint**: Release automation and listed actors bypass correctly; untrusted workflow provenance does not.

---

## Phase 7: User Story 5 - Verified signatures regardless of commit email (Priority: P2)

**Goal**: *Require verified signatures* accepts commits signed by any verified, registered GPG or SSH key of an active account, or by the instance key, regardless of email. Each signer is recorded.

**Independent Test**: Push commits signed with a registered GPG key and a registered SSH key, each using an unrelated email; both are accepted and the signers are recorded. Pushes with unsigned commits or commits signed by an unregistered key are rejected and name the commit.

### Tests for User Story 5

- [X] T072 [P] [US5] Add unit tests for `VerifyCommitSignatureByKey` in services/asymkey/commit_test.go:
  - a GPG key with an unrelated email verifies;
  - an SSH key with an unrelated email verifies;
  - unverified keys, expired keys, keys of disabled or login-prohibited owners, unknown keys and unsigned commits fail;
  - the instance key verifies.
- [X] T073 [P] [US5] Write `TestRulesetVerifiedSignatures` in tests/integration/ruleset_verified_signatures_test.go, covering acceptance scenarios 1–4 of US5:
  - signed pushes are accepted and the signer records include the fingerprint, author and committer;
  - an unsigned commit or an unknown key is rejected, naming the first failing commit;
  - a UI merge signed with the instance key is accepted;
  - signer A with author B is recorded as is.

### Implementation for User Story 5

- [X] T074 [US5] Implement `VerifyCommitSignatureByKey(ctx, commit)` in services/asymkey/commit.go (research R8):
  - GPG: look up the issuer key with `FindGPGKeyWithSubKeys`, require it to be verified and unexpired with an owner that is active and not prohibited from logging in, then verify.
  - SSH: look up the embedded public key by fingerprint (`KeyTypeUser`, verified, active owner) and verify with `sshsig.Verify(…, "git")`.
  - Instance key: check against `setting.Repository.Signing`.

  It returns the signer user ID, key fingerprint and instance-key flag. `ParseCommitWithSignature` stays unchanged
- [X] T075 [US5] Add the `required_signatures` rule check to services/ruleset/evaluate.go. In services/ruleset/push.go, read each new commit with the hook env, verify it, and fill data-model.md `EvaluationDetails.Signers` (signer, fingerprint, author/committer name and email, instance flag). Fail with `Require verified signatures: commit <short> is not signed by a verified key` for the first failing commit (contracts/git-push.md)
- [X] T076 [P] [US5] Render the signer records (signer account, fingerprint, author, committer) on the blocked push page in templates/repo/rules/suite.tmpl, and add the US5 locale strings in options/locale/locale_en-US.json

**Checkpoint**: Signature enforcement works independently of commit email, and auditors can see the signer next to the author.

---

## Phase 8: User Story 6 - Repository admin wires up an external check (Priority: P3)

**Goal**: Repo and org admins define external checks. Gitea dispatches signed requests under the egress policy, with retries, and records results as `ruleset/<name>` statuses. *Require status checks* gates merges on named contexts and on Gitea's own check results.

**Independent Test**: Run a stub check service that is allowed by `ALLOWED_HOST_LIST`. Add the check, run *Test connection*, and require the check in a ruleset. Open a PR and verify that `success`, `failure`, non-2xx and unparsable responses gate the merge correctly.

### Tests for User Story 6

- [X] T077 [P] [US6] Add unit tests in services/ruleset/external_check_test.go:
  - the HMAC signature headers are correct;
  - responses map to states as in the contracts/external-check.md table;
  - 4xx is not retried and 429/5xx/timeouts are;
  - description and target URL are sanitized;
  - the failure details are cut to 1 KB.

  Use an `httptest.Server`
- [X] T078 [P] [US6] Write `TestRulesetExternalCheck` in tests/integration/ruleset_external_check_test.go, covering acceptance scenarios 1–5 of US6:
  - *Test connection* shows the status and a body of at most 4 KB;
  - the PR status `ruleset/policy-gate` gates the merge together with `ci/build`;
  - a non-2xx or unparsable response gives `failure` with admin-only details;
  - a host outside the allow list is refused on save, test and dispatch;
  - the secret is never returned.

  Override `setting.Security.AllowedHostList` for the stub, and wait by polling `ruleset_check_result` instead of sleeping
- [X] T079 [P] [US6] Write `TestAPICommitStatusReservedContext` in tests/integration/pull_status_test.go. `POST /repos/{owner}/{repo}/statuses/{sha}` with `context: ruleset/x` returns 422

### Implementation for User Story 6

- [X] T080 [US6] Implement the model functions in models/ruleset/external_check.go:
  - CRUD for checks: name uniqueness and charset per data-model.md `RulesetExternalCheck.Name`, scope per data-model.md `RulesetExternalCheck.OwnerID`/`RepoID`.
  - Deleting a check also removes its ID from every ruleset's `required_status_checks.ExternalCheckIDs` in the same transaction.
  - `UpsertCheckResult` keyed by `(check_id, repo_id, commit_sha)` (data-model.md `RulesetCheckResult.State`, `RulesetCheckResult.Attempts`).
  - `GetCheckResultForCommit` and `DeleteOldCheckResults`.
- [X] T081 [US6] Implement the check service in services/ruleset/external_check.go:
  - Create/delete, with an http/https URL checked by `policy.CheckHostIPs` on save (data-model.md `RulesetExternalCheck.URL`).
  - The secret is encrypted with `secret.EncryptSecret(setting.SecretKey, …)` and never returned (data-model.md `RulesetExternalCheck.SecretEncrypted`).
  - Timeout bounded by `EXTERNAL_CHECK_TIMEOUT` (data-model.md `RulesetExternalCheck.TimeoutSeconds`).
  - Audit events are recorded.
  - The HTTP client uses `egress.NewSecurityPolicy("ruleset-check").NewHTTPTransport()`, with a `CheckRedirect` that allows at most 5 hops and checks each one.
  - Requests carry the body and headers from contracts/external-check.md.
  - Responses are parsed into data-model.md `RulesetCheckResult.State`, `RulesetCheckResult.Description` (truncated to 255), `RulesetCheckResult.TargetURL` (http(s) only), `RulesetCheckResult.HTTPStatus` and `RulesetCheckResult.FailureDetails` (first 1 KB).
  - `TestConnection` returns the status and a body of at most 4 KB.
- [X] T082 [US6] Add the unique queue `ruleset_external_check` in services/ruleset/external_check.go. Its handler marks the result `pending`, then makes 1 + 3 attempts with 2/4/8 s backoff, upserts the result, and mirrors the commit status `ruleset/<name>` with `target_url` `/{owner}/{repo}/rules/checks/{result_id}` through an internal create function. Initialize the queue in routers/init.go; it stays idle when the feature is disabled
- [X] T083 [US6] Enqueue checks from two places:
  - after accepted pushes to refs targeted by a ruleset that requires checks, in `pushQueueHandleUpdates` in services/repository/push.go;
  - on `NewPullRequest` and `PullRequestSynchronized` for PRs whose base branch is targeted, in the services/ruleset/notify.go notifier.
- [X] T084 [US6] Reserve the `ruleset/` context. `CreateCommitStatus` in services/repository/commitstatus/commitstatus.go returns a typed error for it, and an internal variant used only by the dispatcher skips that check. Map the error to 422 `the ruleset/ status context is reserved for Gitea` in routers/api/v1/repo/status.go (FR-027)
- [X] T085 [US6] Implement the `required_status_checks` rule on the merge path in services/ruleset/merge.go (data-model.md `Ruleset.Rules` `required_status_checks` parameters):
  - named contexts are matched exactly against `git_model.GetLatestCommitStatus` on the PR head;
  - external checks are satisfied only by a `success` row from `GetCheckResultForCommit`;
  - the refusal names the missing or failing checks.

  Show these in the merge box (templates/repo/issue/view_content/pull_merge_box.tmpl). Validate on save in services/ruleset/ruleset.go that org rulesets only reference org checks of the same org, and repo rulesets only reference checks of that repo or its org
- [X] T086 [US6] Add the web pages for external checks:
  - repo pages `/{owner}/{repo}/settings/rulesets/external-checks` with `/new`, `/{id}/delete` and `/{id}/test`, in routers/web/repo/setting/rulesets.go with templates/repo/settings/external_checks.tmpl and templates/repo/settings/external_checks_new.tmpl;
  - org equivalents in routers/web/org/setting_rulesets.go with templates/org/settings/external_checks.tmpl;
  - the result page `/{owner}/{repo}/rules/checks/{result_id}` in routers/web/repo/rules.go with templates/repo/rules/check_result.tmpl. Failure details are shown to repo admins, and to org owners for org checks.

  Register the routes in routers/web/web.go
- [X] T087 [US6] Add status context rows and an external check multi-select to the ruleset form in templates/repo/settings/rulesets_edit.tmpl and its handlers in routers/web/repo/setting/rulesets.go and routers/web/org/setting_rulesets.go
- [X] T088 [US6] Add the external check API:
  - structs `ExternalCheck` (with `has_secret`, never `secret`), `CreateExternalCheckOption`, `ExternalCheckTestResult` and `ExternalCheckResult` in modules/structs/repo_ruleset.go;
  - converters in services/convert/ruleset.go;
  - repo endpoints in routers/api/v1/repo/ruleset.go and org endpoints in routers/api/v1/org/ruleset.go;
  - routes in routers/api/v1/api.go and swagger registrations (contracts/rest-api.md "External checks").
- [X] T089 [P] [US6] Add the US6 locale strings (check settings, test connection, result page, policy errors) in options/locale/locale_en-US.json

**Checkpoint**: External checks gate merges securely, cannot be spoofed, and respect the egress policy.

---

## Phase 9: User Story 7 - Rule Insights shows every evaluation and exception (Priority: P3)

**Goal**: Filterable Rule Insights views (repository and organization) and the matching API, plus retention.

**Independent Test**: Produce pass, fail, bypassed and evaluate-fail outcomes. Each appears in the repository and organization views with working filters, and finding details are hidden from unauthorized viewers. The org view omits repositories the viewer cannot read.

### Tests for User Story 7

- [X] T090 [P] [US7] Write `TestRulesetInsights` in tests/integration/ruleset_insights_test.go, covering acceptance scenarios 1–4 of US7: the filters by ruleset, actor, outcome and ref in the web view and the API; restricted finding details for other viewers; the org view lists only readable repos; the bypass request list shows status, decider, time and comment; the retention cron removes old rows
- [X] T091 [P] [US7] Extend tests/e2e/repo-rulesets.test.ts with an "open Rule Insights and filter by outcome" step

### Implementation for User Story 7

- [X] T092 [US7] Add `SearchEvaluationsOptions` and `SearchEvaluations` (ruleset ID, actor ID, outcome, ref name, repo ID or a repo condition for org scope, paginated by `id DESC` and joined with suites) and `DeleteOldRuleSuites(ctx, olderThan)` (batched by ID) in models/ruleset/insights.go. Filters use data-model.md `RulesetEvaluation.RulesetID`, `RulesetEvaluation.Outcome`, `RulesetRuleSuite.DoerID` and `RulesetRuleSuite.RefName`, all VARCHAR or integer columns as required for MSSQL
- [X] T093 [US7] Add `SearchInsights(ctx, doer, opts)` in services/ruleset/insights.go. It applies `CanViewRestrictedDetails` to every row and, for the org scope, restricts results to `repo_model.AccessibleRepositoryCondition(doer)` (FR-036)
- [X] T094 [US7] Add the repo Insights list `/{owner}/{repo}/rules/insights` with filter dropdowns (ruleset, actor, outcome, ref), pagination and a link to the bypass requests list, in routers/web/repo/rules.go and templates/repo/rules/insights.tmpl
- [X] T095 [US7] Add the org Insights view `/{org}/-/rules/insights`, for org members only, with an extra `repository` filter, in the new routers/web/org/rules_insights.go and templates/org/rules_insights.tmpl. Register the routes in routers/web/web.go
- [X] T096 [US7] Add the rule-suite API: `RuleSuite` and `RuleEvaluation` structs in modules/structs/repo_ruleset.go, converters with visibility stripping in services/convert/ruleset.go, `GET /repos/{owner}/{repo}/rulesets/rule-suites` and `/{id}` in routers/api/v1/repo/ruleset.go, and `GET /orgs/{org}/rulesets/rule-suites` in routers/api/v1/org/ruleset.go. Lists set `X-Total-Count`. Add the routes and swagger registrations (contracts/rest-api.md "Rule Insights")
- [X] T097 [P] [US7] Register the cron task `cleanup_ruleset_insights` (`@midnight`) in services/cron/tasks_extended.go, modelled on `registerDeleteOldAuditEvents`. It calls `DeleteOldRuleSuites` and `DeleteOldCheckResults` (if US6 is done) with `INSIGHTS_RETENTION`. Add the `admin.dashboard.cleanup_ruleset_insights` string in options/locale/locale_en-US.json
- [X] T098 [P] [US7] Add the US7 locale strings (Insights headings, filters, outcome names) in options/locale/locale_en-US.json

**Checkpoint**: All user stories are independently functional and auditable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated files, linting, docs and the end-to-end validation

- [X] T099 Run `make generate-swagger` and commit the regenerated templates/swagger/v1-swagger.generated.json and templates/swagger/v1-openapi3.generated.json, then confirm `make swagger-check` is clean
- [X] T100 [P] Run `make fmt` and fix the findings of `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates` for every changed file, fixing causes instead of disabling linters
- [X] T101 [P] Check SC-010 in tests/integration/ruleset_push_protection_test.go: assert that the test secret never appears in API responses, the blocked push page, mail bodies (dummy mailer) or the Insights JSON. Extend the existing test; do not add a new file
- [X] T102 [P] Check SC-009: run `BenchmarkScan` (modules/secretscan/scanner_test.go) and time the push of 100 commits / 10 MB from quickstart.md "Operational checks". Tune the keyword prefilters in modules/secretscan/patterns.go if the hook adds more than 2 s
- [ ] T103 [P] Prepare the cheat sheet companion PR in the separate docs repository for the `[rulesets]` section and the two cron tasks (contracts/configuration.md). Outside this tree, as required by docs/development.md
- [X] T104 Run every command under "Automated validation" in specs/001-rulesets-push-protection/quickstart.md and walk through its "Manual walkthrough" and "Operational checks" (`ENABLED = false` gives 404s, `MAX_RULESETS_PER_OWNER = 1`, the cron tasks, audit records with `[audit] RECORD_OUTPUT = database`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup and blocks every user story.
- **US1 (Phase 3) and US2 (Phase 4)**: both P1. Each depends only on Foundational, so they can run in parallel.
- **US3 (Phase 5)**: depends on Foundational. It needs a failing rule to bypass; its tests use the push-protection block, so it is most useful after US2. A rule from US1 is enough to bypass, but finding-fingerprint coverage needs US2.
- **US4 (Phase 6)**: depends on Foundational. Its tests use the `pull_request` rule, so it needs US1 for meaningful validation.
- **US5 (Phase 7)**: depends only on Foundational.
- **US6 (Phase 8)**: depends on Foundational. Merge gating extends services/ruleset/merge.go from US1 (T026).
- **US7 (Phase 9)**: depends on Foundational, which writes the records. Its filters are most useful once US1–US6 produce varied outcomes. The visibility helper comes from US2 (T048).
- **Polish (Phase 10)**: after the desired stories are complete.

### Story completion order (graph)

```text
Setup → Foundational ─┬─▶ US1 (P1) ─┬─▶ US4 (P2)
                      │             └─▶ US6 (P3)
                      ├─▶ US2 (P1) ─┬─▶ US3 (P2)
                      │             └─▶ US7 (P3)
                      └─▶ US5 (P2)
                                         └─▶ Polish
```

### Within each user story

- Write the tests first and make sure they fail before implementing.
- Models come before services, services before routers and templates, and routers before locale and e2e.
- Shared files are edited in sequence within a story and are not marked [P]: services/ruleset/evaluate.go, services/ruleset/push.go, routers/web/web.go, routers/api/v1/api.go, templates/repo/settings/rulesets_edit.tmpl.

### Parallel Opportunities

- Setup: T002, T003 and T004.
- Foundational: T006, T007, T008 and T009 after T005; T011 with the migration; T017, T019 and T022 alongside the service work.
- After Foundational: US1, US2 and US5 can be worked on by different people at the same time.
- Locale tasks are marked [P] for parallel work across stories, but they edit the same JSON file, so merge them carefully.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T023 TestRulesetOrgEnforcement in tests/integration/ruleset_org_enforcement_test.go"
Task: "T024 evaluator cases in services/ruleset/evaluate_test.go"

# Independent implementation files after T025–T027:
Task: "T028 files pre-check in services/repository/files/update.go and patch.go"
Task: "T029 CanCommitToBranch in services/context/repo.go"
Task: "T030 merge box in templates/repo/issue/view_content/pull_merge_box.tmpl"
Task: "T032 templates/repo/settings/rulesets*.tmpl"
Task: "T034 templates/org/settings/rulesets*.tmpl"
Task: "T035 web_src/js/features/repo-settings-ruleset.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T040 modules/secretscan/scanner_test.go"
Task: "T041 services/ruleset/secrets_test.go"
Task: "T042 tests/integration/ruleset_push_protection_test.go"
Task: "T043 modules/secretscan/patterns.go"
```

## Parallel Example: User Story 3

```bash
Task: "T057 NotificationSourceBypassRequest in models/activities/notification.go (+ switch points)"
Task: "T058 notifier methods in services/notify/notifier.go"
Task: "T059 mails in services/mailer/mail_ruleset.go + templates/mail/repo/*"
Task: "T063 expiry cron in services/cron/tasks_extended.go"
```

## Parallel Example: User Story 6

```bash
Task: "T077 services/ruleset/external_check_test.go"
Task: "T078 tests/integration/ruleset_external_check_test.go"
Task: "T079 TestAPICommitStatusReservedContext in tests/integration/pull_status_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run `TestRulesetOrgEnforcement` and the first quickstart walkthrough step.
4. This already delivers the core value: one org-wide policy that is enforced on every write path.

### Incremental Delivery

1. Setup + Foundational gives an evaluated but rule-less framework.
2. Adding US1 gives the org-wide enforcement MVP.
3. Adding US2 gives push protection, completing both P1 stories.
4. Adding US3 and US4 gives the exception paths (delegated bypass, release automation).
5. Adding US5 gives signature enforcement.
6. Adding US6 and US7 gives external checks and full Insights.
7. Polish covers swagger, lint, docs and the quickstart validation.

### Parallel Team Strategy

After Foundational, developer A takes US1 → US4 → US6 (merge and bypass path). Developer B takes US2 → US3 → US7 (scanning, requests, Insights). Developer C takes US5 and then helps with the UI tasks.

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks.
- [Story] labels map tasks to user stories for traceability.
- Commit after each task or logical group, using Conventional Commits (`enhance:` for user-facing changes) with an `Assisted-by:` trailer, as AGENTS.md requires.
- Stop at any checkpoint to validate a story independently.
