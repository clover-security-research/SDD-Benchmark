---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan's testing approach (research R18) and the repository rules (`AGENTS.md`, `docs/testing.md`) require tests. Keep them to the fewest and fastest that cover the behavior: unit tests where logic is isolated, one integration test per story path (< 2s each), one e2e test (< 4s).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Gitea monolith at repository root: `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/js/`, `options/locale/`, `tests/`
- Dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`)
- Before coding, read the `docs` guides for each touched area (`AGENTS.md`): `guidelines-backend.md`, `guidelines-frontend.md`, `testing.md`, `development.md`
- New `.go` files get a copyright header with the year 2026. Error prefixes name their own function. Sizes are written as multiplications (`1024 * 1024`)
- Run `make fmt` after Go edits. Lint what changed (`make lint-go`, `lint-js`, `lint-templates`)
- User-facing strings go only in `options/locale/locale_en-US.json`

## Decisions made during task generation

Nobody was available for questions, so these were decided here:

- **Story phase order**: P1 stories first (US1, US2). P2 stories follow the plan's delivery order (US5, US3, US4, US6), because US3's approved-request filtering extends US5's bypass matching. P3 (US7) is last.
- **Migration 370 is foundational**: it creates all four tables and the notification column at once, as the plan requires a single migration. Each story adds the model code for its own table.
- **Rule types are added per story**: the JSON shapes and API structs for every rule type are defined in the Foundational phase. Each rule's evaluator, editor section and API validation are added in the story that needs it, so an unimplemented rule type is never selectable.
- **Blocked push page (evaluation detail) belongs to US2**: it is the destination of the rejection link (FR-018). The Insights list and filters belong to US6.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, operator configuration and system identities used by every story

- [X] T001 Create `[ruleset]` settings (`ENABLED`, `BUILTIN_SECRET_PATTERNS`, `EXTERNAL_CHECK_TIMEOUT`, `MAX_RULESETS_PER_OWNER`, defaults per research R15) in modules/setting/ruleset.go, and load them from `loadCommonSettingsFrom` in modules/setting/setting.go
- [X] T002 [P] Document `[ruleset]` and `[cron.cleanup_ruleset_insights]` exactly as in contracts/configuration.md in custom/conf/app.example.ini
- [X] T003 [P] Add system user `RulesetUserID = -6` named `gitea-rulesets` with `NewRulesetUser()`, and extend the system-user lookups that list `ActionsUserID`, in models/user/user_system.go (data-model.md "System user")
- [X] T004 [P] Add the push option key `ruleset.bypass-reason` in modules/private/pushoptions.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, ruleset model and matching, engine skeleton in the pre-receive hook, Insights recording, feature toggle

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add migration `newMigration(370, "Add ruleset tables", v29.AddRulesetTables)` in modelmigration/migrations.go, and implement it in modelmigration/v29/v370.go. It creates the tables with every column and index of data-model.md: `Ruleset.*`, `RulesetEvaluation.*`, `RulesetBypassRequest.*`, `RepoExternalCheck.*`. It also adds column `Notification.RulesetBypassRequestID`. Index declarations must match the models exactly
- [X] T006 [P] Write the migration test in modelmigration/v29/v370_test.go, following modelmigration/v29/v369_test.go
- [X] T007 Create package `models/ruleset` with `Ruleset` in models/ruleset/ruleset.go. Include the fields and indexes per data-model.md `Ruleset.OwnerID`, `Ruleset.RepoID`, `Ruleset.Name`, `Ruleset.LowerName`, `Ruleset.Enforcement`, `Ruleset.Conditions`, `Ruleset.Rules`, `Ruleset.BypassActors`, `Ruleset.ReviewerTeamIDs`, `Ruleset.CreatorID`. Add the JSON types `RulesetConditions`, `PatternCondition.Include`/`PatternCondition.Exclude`, `RulesetRule.Type`/`RulesetRule.Parameters`, `BypassActor.Kind`/`BypassActor.ID` and the `RuleType`/enforcement constants. Register the model with `db.RegisterModel` in `init()`
- [X] T008 Implement ref and repository matching in models/ruleset/ruleset.go: `~DEFAULT_BRANCH`, `~ALL`, exclude wins, case-sensitive ref globs, lower-cased repository globs, nil `RulesetConditions.RepositoryName` means all repositories, compiled globs cached on the struct (data-model.md `RulesetConditions.RefName`, `RulesetConditions.RepositoryName`; research R3). Only `refs/heads/*` and `refs/tags/*` can match
- [X] T009 Implement CRUD and validation in models/ruleset/ruleset.go: `CreateRuleset`, `UpdateRuleset`, `DeleteRuleset`, `GetRulesetByID`, `FindRulesetsByOwner`, `FindRulesetsForRepo` (org rulesets targeting the repo plus repo rulesets, excluding Disabled where requested). Enforce the rules in data-model.md "Ruleset validation" for `Ruleset.Name`, `Ruleset.Conditions`, `Ruleset.Rules` (one per type), `Ruleset.BypassActors`, and the owner limit `ErrRulesetLimitReached{Limit}` checked inside `db.WithTx`. Default `Ruleset.Enforcement` to Evaluate when unset (FR-007)
- [X] T010 Create `RulesetEvaluation` and `EvaluationDetails`/`RuleResult`/`Finding`/`CommitSignatureRec` in models/ruleset/evaluation.go. Fields and indexes follow data-model.md `RulesetEvaluation.RepoID`, `OwnerID`, `RulesetID`, `RulesetName`, `RulesetOwnerScope`, `DoerID`, `DoerName`, `RefName`, `OldCommitID`, `NewCommitID`, `Source`, `PullRequestID`, `Outcome`, `BypassActor`, `BypassRequestID`, `Details`, `CreatedUnix`. Add a batch insert, `GetEvaluationByID`, and `SearchEvaluations` with options (repo or owner, ruleset, actor, outcome, ref) ordered by `created_unix DESC, id DESC`. `Finding.Fingerprint` must carry `json:"fingerprint"` for storage, but conversions never expose it
- [X] T011 [P] Add fixtures models/fixtures/ruleset.yml and models/fixtures/ruleset_evaluation.yml (empty or minimal), plus models/ruleset/main_test.go using `unittest.MainTest`
- [X] T012 [P] Unit tests for condition matching (`~DEFAULT_BRANCH` after a default-branch change, `~ALL`, exclude wins, repository name case, tag versus branch patterns) and for validation (limit, duplicate rule type, `repository_name` on a repo ruleset) in models/ruleset/ruleset_test.go
- [X] T013 Create the engine skeleton in services/ruleset/applicable.go: load all non-Disabled rulesets for a repository once per hook call (cached in a per-call struct) and select those matching a ref
- [X] T014 Create the evaluation core in services/ruleset/evaluate.go: `EvaluateRefUpdate(ctx, opts)` with repo, ref, old/new commit, doer, push source, PR ID and quarantine env. It runs the registered per-rule evaluators (interface in services/ruleset/rules.go), skips rules that do not apply to the ref kind, computes `RulesetEvaluation.Outcome` per data-model.md "Outcome rules" (pass / fail for Active / evaluate-fail for Evaluate), and returns blocking failures
- [X] T015 [P] Implement the rejection text builder in services/ruleset/message.go per contracts/git-push.md "Rejection output": one block per failing Active ruleset, org rulesets first, evaluation link, collapse after 10 findings, and the "no bypass can be requested" line
- [X] T016 Implement synchronous Insights recording in services/ruleset/insights.go: snapshot `RulesetEvaluation.RulesetName`, `RulesetEvaluation.DoerName`, `RulesetEvaluation.OwnerID` and batch-insert one row per (ref update, ruleset). Disabled rulesets write nothing
- [X] T017 Call the engine from the pre-receive hook in routers/private/hook_pre_receive.go, per ref after the existing branch and tag protection checks (research R2). Skip when `setting.Ruleset.Enabled` is false. Return the message.go text through `ctx.PrivateUserErrorf`
- [X] T018 [P] Add the `rulesetsEnabled` middleware (404 when disabled) in routers/web/web.go and the equivalent API guard in routers/api/v1/api.go, with no routes yet
- [X] T019 [P] Define all API structs from contracts/rest-api.md "Schemas" (`Ruleset`, `CreateRulesetOption`, `EditRulesetOption`, `RuleSuite`, `BypassRequest`, `CreateBypassRequestOption`, `ReviewBypassRequestOption`, `ExternalCheck`, `CreateExternalCheckOption`, `ExternalCheckTestResult`) with swagger comments in modules/structs/repo_ruleset.go
- [X] T020 Implement model → API conversion for `Ruleset` (including `inherited`, `source_type`, `source`) and `RuleSuite` (findings masked, without `Finding.Fingerprint` per data-model.md) in services/convert/ruleset.go
- [X] T021 [P] Add the shared ruleset editor template skeleton (name, enforcement radio with Evaluate preselected for new org rulesets, ref include/exclude textareas with `~DEFAULT_BRANCH`/`~ALL` quick-add, rule checkbox area) in templates/shared/ruleset/editor.tmpl, plus the base locale keys `repo.settings.rulesets.*` / `org.settings.rulesets.*` in options/locale/locale_en-US.json
- [X] T022 [P] Create web_src/js/features/ruleset-editor.ts (show and hide rule parameter blocks, quick-add buttons) and wire it from web_src/js/index.ts

**Checkpoint**: Foundation ready. Pushes run through the engine (no rule evaluators yet, so everything passes) and records are written.

---

## Phase 3: User Story 1 - Organization owner enforces one branch policy across many repositories (Priority: P1) 🎯 MVP

**Goal**: Org and repo rulesets with targeting and the deletion, force-push, creation, pull request and required status check rules, enforced on push, merge and web/API ref operations, shown as inherited and read-only in repositories

**Independent Test**: Create an org ruleset targeting all repos except `sandbox-*`, on `~DEFAULT_BRANCH` and `refs/heads/release/*`, with pull request (1 approval), non-fast-forward and deletion rules. Push directly, force-push and delete as a contributor and as a repository admin in included and excluded repositories (quickstart.md §1).

### Tests for User Story 1

- [X] T023 [P] [US1] Unit tests for the deletion, non_fast_forward, creation, pull_request (stale approval, author approval, reviewer without write access, latest review per reviewer) and required_status_checks evaluators on fixtures in services/ruleset/rules_test.go
- [X] T024 [P] [US1] Integration test `TestRuleset` subtests in tests/integration/ruleset_test.go: direct push to included repo rejected with the ruleset and rule name, excluded repo accepted, force push rejected, branch delete via API rejected, Evaluate records `evaluate-fail` without blocking, merge with one fresh approval succeeds, ruleset plus permissive branch protection still rejects (US1 scenarios 1–4, 6–7)
- [X] T025 [P] [US1] Integration test `TestAPIRuleset` in tests/integration/api_ruleset_test.go: org and repo CRUD, default enforcement `evaluate`, PATCH and DELETE of an inherited org ruleset via the repo endpoint return 403, limit 422, `rules/branches/{branch}` lists active rules, 404 when `[ruleset] ENABLED = false`

### Implementation for User Story 1

- [X] T026 [US1] Implement the `deletion`, `non_fast_forward` and `creation` evaluators in services/ruleset/rules.go (FR-011)
- [X] T027 [US1] Implement the `pull_request` evaluator in services/ruleset/rules.go per research R8. Reject hook updates unless `opts.PullRequestID != 0` with that base ref. At merge, count approvals with `review.CommitID == head`, not dismissed, not by the poster, reviewer with current code write access, latest review per reviewer. Validate `RulesetRule.Parameters` `required_approving_review_count` 0–10 (data-model.md `RulesetRule.Parameters`). Skip for tags
- [X] T028 [US1] Implement the `required_status_checks` evaluator for direct pushes in services/ruleset/rules.go, using `git_model.GetLatestCommitStatus` on the new commit and requiring every context in `RulesetRule.Parameters.required_status_checks` (data-model.md) to be `success` (research R9)
- [X] T029 [US1] Add `CheckPullRequest(ctx, pr, doer)` in services/ruleset/evaluate.go and call it from `CheckPullBranchProtections` in services/pull/merge.go and `CheckPullMergeable` in services/pull/check.go, so unmet ruleset rules block the merge (API 405 with the message)
- [X] T030 [US1] Add ruleset-required contexts (glob-quoted) to `EffectiveRequiredContexts` in services/pull/commit_status.go
- [X] T031 [US1] Add `EvaluateRefOperation` in services/ruleset/evaluate.go (source `3` per data-model.md `RulesetEvaluation.Source`). Call it from `DeleteBranch`/`CanDeleteBranch` and `RenameBranch` (old ref as deletion, new ref as creation) in services/repository/branch.go, and from `createTag` and `DeleteReleaseByID` in services/release/release.go. Return a typed error that web handlers flash and API handlers map to 403 (contracts/git-push.md "Paths outside git push")
- [X] T032 [US1] Show unmet ruleset rules under the existing protection checks in templates/repo/issue/view_content/pull_merge_box.tmpl, with the data prepared in the PR view handler in routers/web/repo/issue_view.go (or wherever the merge box context is set)
- [X] T033 [US1] Add the editor sections for the deletion, force-push, creation, pull request (approval count) and status contexts (one per line) rules, and the org-only target repositories section, in templates/shared/ruleset/editor.tmpl
- [X] T034 [US1] Implement the org ruleset settings handlers (list, new, edit, delete with confirm) in routers/web/org/setting_rulesets.go with templates templates/org/settings/rulesets.tmpl and templates/org/settings/rulesets_edit.tmpl. Add the navbar entry in templates/org/settings/navbar.tmpl. Validation errors re-render the form via `ctx.RenderWithErrDeprecated`
- [X] T035 [US1] Implement the repo ruleset settings handlers in routers/web/repo/setting/rulesets.go with templates templates/repo/settings/rulesets.tmpl and templates/repo/settings/rulesets_edit.tmpl. Inherited org rulesets are listed with an **Inherited** badge and no edit controls, and editing an inherited ID returns 404 (FR-008). Add the navbar entry next to Branches in templates/repo/settings/navbar.tmpl
- [X] T036 [US1] Implement the read-only views `GET /{owner}/{repo}/rules` and `/rules/{id}` (Code read, FR-009) in routers/web/repo/rules.go with templates templates/repo/rules/list.tmpl and templates/repo/rules/view.tmpl
- [X] T037 [US1] Register all US1 web routes behind `rulesetsEnabled` and the right permission middleware in routers/web/web.go (contracts/web-ui.md)
- [X] T038 [P] [US1] Implement the org ruleset API (`GET/POST /orgs/{org}/rulesets`, `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}`) in routers/api/v1/org/ruleset.go
- [X] T039 [P] [US1] Implement the repo ruleset API (`GET/POST /repos/{o}/{r}/rulesets` with `includes_parents`, `GET/PATCH/DELETE …/{id}` with 403 for org rulesets, `GET …/rules/branches/{branch}`) in routers/api/v1/repo/ruleset.go
- [X] T040 [US1] Register the API routes with token scopes in routers/api/v1/api.go, add swagger parameter and response registrations in routers/api/v1/swagger/, and run `make generate-swagger`
- [X] T041 [US1] Add the deletion cascades: repo rulesets with the repository in services/repository/delete.go, owned rulesets with the org and user deletion lists in services/org/ and services/user/, and the `Ruleset.OwnerID` update of repo rulesets during transfer (data-model.md "Deletion cascades", `Ruleset.OwnerID`)
- [X] T042 [US1] Add all US1 locale keys (rule names, inherited badge, rejection texts, merge box texts, validation errors naming the limit) to options/locale/locale_en-US.json

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Push protection blocks credentials before they land (Priority: P1)

**Goal**: Scan added lines of new commits for built-in and custom secret patterns, reject the push, and show a blocked push page with masked findings only

**Independent Test**: Enable push protection on a ruleset. Push commits adding each built-in secret type and a custom pattern, a secret added and then removed in one push, and secrets in a binary file and a file over 1 MB. Check the rejection, the git output and the blocked push page (quickstart.md §2).

### Tests for User Story 2

- [X] T043 [P] [US2] Unit tests for every built-in pattern (positive and negative cases built by string concatenation so the repo does not trip scanners), masking, fingerprint stability, custom pattern validation, and the 64 * 1024 line cap in modules/secretscan/patterns_test.go, modules/secretscan/scanner_test.go and modules/secretscan/mask_test.go
- [X] T044 [P] [US2] Integration subtests in tests/integration/ruleset_test.go: AWS secret in `deploy/env.sh` rejected with file and line and link in the output, added-then-removed still rejected, binary and > 1 MB file not rejected, custom pattern rejected under its name, Evaluate records `evaluate-fail`, and the blocked push page and rule suite API never contain the full value (US2 scenarios 1–6, SC-009)

### Implementation for User Story 2

- [X] T045 [P] [US2] Create modules/secretscan/patterns.go with about 40 built-in patterns (ID, display name, keyword prefilter, RE2 regexp) in the categories of research R5, including context-only matching for Gitea 40-hex tokens. Honor `setting.Ruleset.BuiltinSecretPatterns` through a parameter, not a direct import, to keep the module pure
- [X] T046 [P] [US2] Create modules/secretscan/mask.go: masked preview (≤ 4 leading characters + "…") and length per data-model.md `Finding.Preview`/`Finding.Length`, and `Fingerprint(key, patternID, value)` as HMAC-SHA256 per data-model.md `Finding.Fingerprint` (research R6)
- [X] T047 [US2] Create modules/secretscan/scanner.go: compile custom patterns (limits per data-model.md "Ruleset validation" custom secret patterns, `ErrInvalidSecretPattern{Pattern, Err}`) and a line scanner that returns findings with the raw value kept only in memory
- [X] T048 [US2] Implement services/ruleset/pushprotection.go per research R5: stream `git log -p -U0 … <new> --not --all` with the quarantine env and `RunWithStderr`, scan only `+` lines, skip `Binary files … differ`, skip blobs over `1024 * 1024` bytes via `CatFileBatch` `QueryInfo` on `--raw` blob IDs, use combined diffs for merges, and derive the HMAC key from `setting.SecretKey` through `modules/secret`
- [X] T049 [US2] Add the shared new-commit cap (10 000, a constant with a short comment) and the "Too many commits to evaluate" rule result in services/ruleset/evaluate.go
- [X] T050 [US2] Register the `push_protection` evaluator in services/ruleset/rules.go. Store `Finding` entries (data-model.md `Finding.PatternID`, `Finding.TypeName`, `Finding.Path`, `Finding.Line`, `Finding.CommitID`, `Finding.Preview`, `Finding.Length`, `Finding.Fingerprint`) in `RuleResult.Findings`, and extend services/ruleset/message.go with `file:line (commit)` lines
- [X] T051 [US2] Validate custom patterns on save through `secretscan` in models/ruleset/ruleset.go or services/ruleset (`RulesetRule.Parameters.custom_patterns` per data-model.md), mapping the error to API 422 "custom pattern {name}: {regexp error}" in routers/api/v1/org/ruleset.go and routers/api/v1/repo/ruleset.go
- [X] T052 [US2] Add the push protection checkbox and custom patterns textarea (`name=pattern` per line) to templates/shared/ruleset/editor.tmpl and its form parsing in routers/web/org/setting_rulesets.go and routers/web/repo/setting/rulesets.go
- [X] T053 [US2] Implement the evaluation detail (blocked push page) `GET /{owner}/{repo}/rules/insights/{id}` (Code read) in routers/web/repo/rules.go with templates/repo/rules/evaluation.tmpl and the shared rule results partial templates/shared/ruleset/evaluation_details.tmpl, showing type, file, line, commit and masked preview only
- [X] T054 [P] [US2] Implement `GET /repos/{o}/{r}/rulesets/rule-suites/{id}` in routers/api/v1/repo/ruleset.go and register it in routers/api/v1/api.go
- [X] T055 [US2] Add the US2 locale keys (secret type labels for the evaluation page, push protection editor texts) to options/locale/locale_en-US.json

**Checkpoint**: User Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 5 - Release automation and named actors bypass rules (Priority: P2)

**Goal**: Typed bypass list (user, team, repository admin role, deploy key/token, Gitea Actions scoped to targeted trigger refs) that skips one ruleset and is recorded as *bypassed*

**Independent Test**: Configure bypass entries of each actor type and push as matching and non-matching actors, including a tag-triggered and a branch-triggered Actions task. Check acceptance and the Insights record (quickstart.md §5).

### Tests for User Story 5

- [X] T056 [P] [US5] Unit tests for actor matching of each kind, including dangling IDs, an Actions run on an untargeted ref, and an Actions run from a fork PR, in services/ruleset/bypass_test.go
- [X] T057 [P] [US5] Integration subtests in tests/integration/ruleset_test.go: team member force-push accepted and recorded `bypassed`, deploy key push accepted, Actions task fixture triggered by tag `v2.4.0` accepted and one triggered by an untargeted branch rejected, repository admin merge without approvals allowed (US5 scenarios 1–5)

### Implementation for User Story 5

- [X] T058 [US5] Implement actor matching in services/ruleset/bypass.go per research R10 for each data-model.md `BypassActor.Kind` (`user`, `team`, `repository_role` admin, `deploy_key` via `GetDeployKeyUserDeployKeyID`, `gitea_actions` via task → job → run with same repo, `!IsForkPullRequest`, and `run.Ref` matching this ruleset's ref conditions). Ignore dangling IDs
- [X] T059 [US5] Apply bypass in services/ruleset/evaluate.go for both the hook and `CheckPullRequest`: a matching actor skips all rules of that ruleset only, sets `RulesetEvaluation.Outcome` to bypassed and `RulesetEvaluation.BypassActor` (data-model.md), and still records signature attribution when that rule exists
- [X] T060 [US5] Validate `Ruleset.BypassActors` on save (data-model.md "Ruleset validation": `team` only for org-owned, `deploy_key` only for repo rulesets and owned by that repo) in models/ruleset/ruleset.go
- [X] T061 [US5] Add the bypass list section (user and team search dropdowns, Repository admin role, deploy keys of the repo, Gitea Actions) to templates/shared/ruleset/editor.tmpl with form parsing in routers/web/org/setting_rulesets.go and routers/web/repo/setting/rulesets.go. Show dangling entries as "deleted"
- [X] T062 [US5] Convert `bypass_actors` in both directions (including `name` in `RuleSuite.bypass_actor`) in services/convert/ruleset.go, and render *bypassed by …* in templates/shared/ruleset/evaluation_details.tmpl
- [X] T063 [US5] Add the US5 locale keys to options/locale/locale_en-US.json

**Checkpoint**: Release automation and named actors can bypass.

---

## Phase 6: User Story 3 - Contributor requests and receives a bypass (Priority: P2)

**Goal**: Bypass requests from the blocked push page, the API or the push option, with reviewer notifications and mail, a first-decision-wins approve or deny, a 24-hour scoped push window and 7-day expiry

**Independent Test**: Trigger a block, submit a request, approve it as a reviewer team member, rebase and push again. Check acceptance, notification, email and Insights. Repeat with deny, self-approval, a different secret, another pusher and expiry (quickstart.md §3).

### Tests for User Story 3

- [X] T064 [P] [US3] Unit tests in services/ruleset/bypass_request_test.go: create only by the evaluation actor and only for `fail`, duplicate pending returns the existing request, concurrent decisions (one wins), self-decision refused, expiry after 7 days and the 24h window with `timeutil.MockSet`, approved-request filtering by rule type and by fingerprint (a different secret still fails), another pusher not covered
- [X] T065 [P] [US3] Integration subtests in tests/integration/ruleset_test.go: push with `-o ruleset.bypass-reason=…` creates a request and prints its URL, reviewer gets a notification and mail, approve via API then amend and re-push accepted as *bypassed (request #N)*, second review 409, self-approval 403 (US3 scenarios 1–5, 8–9)

### Implementation for User Story 3

- [X] T066 [US3] Create `RulesetBypassRequest` in models/ruleset/bypass_request.go with the fields and indexes of data-model.md `RulesetBypassRequest.RepoID`, `OwnerID`, `RulesetID`, `EvaluationID`, `RequesterID`, `RefName`, `Reason`, `Status`, `DeciderID`, `DecisionComment`, `ApprovedRules`, `ApprovedFingerprints`, `CreatedUnix`, `DecidedUnix`. Add the conditional-UPDATE decision (`ErrBypassRequestNotPending`, `ErrBypassRequestSelfDecision`), status derived on read for expiry, `GetPendingRequest`, `FindValidApprovedRequest` (requester, ruleset, ref, `DecidedUnix` + 24h) and search options, per data-model.md "State transitions"
- [X] T067 [US3] Add `NotificationSourceRulesetBypassRequest = 5` and the column `Notification.RulesetBypassRequestID` (data-model.md "Notification") with `HTMLURL`/`Link` handling in models/activities/notification.go, the API subject type `RulesetBypassRequest` in services/convert/notification.go, and rendering in the notification list template under templates/user/notification/
- [X] T068 [US3] Implement services/ruleset/bypass_request.go: `CreateBypassRequest` under `globallock` key `ruleset_bypass:<ruleset>:<user>:<ref>` (returns the existing pending one without notifying), with the reviewer resolution of research R11 (reviewer teams plus org owners; repo admins for repo rulesets and personal repos). Fill `RulesetBypassRequest.ApprovedRules` and `ApprovedFingerprints` from the evaluation and enforce `RulesetBypassRequest.Reason` limits (data-model.md). Add `DecideBypassRequest` and reviewer authorization. Pending requests of a deleted ruleset become denied with comment "ruleset deleted"
- [X] T069 [US3] Filter failures in services/ruleset/bypass.go with the newest valid approved request: drop rule types in `ApprovedRules`, and for `push_protection` drop only findings whose fingerprint is in `ApprovedFingerprints`. Set `RulesetEvaluation.BypassRequestID` (data-model.md) and outcome bypassed when every failure is covered
- [X] T070 [P] [US3] Create mails in services/mailer/mail_ruleset.go with templates templates/mail/repo/ruleset_bypass_request.tmpl and templates/mail/repo/ruleset_bypass_decision.tmpl plus their `.devtest.yml` samples, following services/mailer/mail_repo.go. Content: repository, branch, blocking rule, masked findings and reason. The decision mail states the 24-hour window
- [X] T071 [US3] Send in-app notifications and mails to reviewers on creation and to the requester on decision from services/ruleset/bypass_request.go
- [X] T072 [US3] Handle the `ruleset.bypass-reason` push option in routers/private/hook_pre_receive.go: on rejection, create or reuse a request per failing ruleset with reviewers after recording the evaluation, truncate to 1000 characters, ignore empty values, and append the "Bypass request #N submitted" line (contracts/git-push.md)
- [X] T073 [US3] Add the **Request bypass** form to templates/repo/rules/evaluation.tmpl (shown when the viewer is the evaluation actor, the outcome is fail and the ruleset has reviewers). Add `POST /{owner}/{repo}/rules/insights/{id}/bypass`, `GET /{owner}/{repo}/rules/bypass-requests/{id}` and `POST …/{id}/review` in routers/web/repo/rules.go with templates/repo/rules/bypass_request.tmpl (Approve and Deny with comment, "Approved — push again within 24 hours", expired state). Register the routes in routers/web/web.go
- [X] T074 [US3] Implement the bypass request API in routers/api/v1/repo/bypass_request.go (`GET` list and item, `POST` create with 201 or 200 for existing pending and 422, `POST …/{id}/review` with 409 and 403) with conversion in services/convert/ruleset.go (`push_window_ends_at`). Register in routers/api/v1/api.go and swagger
- [X] T075 [US3] Add bypass reviewer teams to templates/shared/ruleset/editor.tmpl (org-owned repos), with the text "Repository admins review bypass requests" for personal repos. Parse `Ruleset.ReviewerTeamIDs` (data-model.md) in both settings handlers
- [X] T076 [US3] Delete bypass requests with the repository in services/repository/delete.go
- [X] T077 [US3] Add the US3 locale keys (`repo.rule_insights.bypass_*`, `mail.ruleset.*`, notification texts) to options/locale/locale_en-US.json

**Checkpoint**: Delegated bypass works end to end.

---

## Phase 7: User Story 4 - Verified signatures recognized by key, not by git email (Priority: P2)

**Goal**: The `required_signatures` rule accepts verified keys of the pusher, of the author or committer email owners, or the instance key, and records the signer per commit

**Independent Test**: Push signed commits with an unregistered personal email, an unsigned commit, an unknown key, an unverified key and an unrelated account's key, plus a merge signed by the instance key. Check acceptance and Insights attribution (quickstart.md §4).

### Tests for User Story 4

- [X] T078 [P] [US4] Unit test `TestVerifyCommitSignatureForUsers` with fixture GPG and SSH keys (candidate key, unverified key, non-candidate key, instance key) in services/asymkey/commit_test.go
- [X] T079 [P] [US4] Integration subtests in tests/integration/ruleset_test.go: commit signed with the pusher's verified SSH key and an unregistered email accepted with signer recorded, commit naming another author signed by the pusher accepted and attributed to the pusher, unsigned commit rejected and named (US4 scenarios 1, 2, 4)

### Implementation for User Story 4

- [X] T080 [US4] Add `VerifyCommitSignatureForUsers(ctx, commit, candidates)` returning a `CommitSignatureAttribution` in services/asymkey/commit.go per research R7: verify against candidates' `Verified` keys without email gates, fall back to the instance or trusted keys reported as instance key, and look up the unrelated signer only on failure. `ParseCommitWithSignature` stays unchanged
- [X] T081 [US4] Implement services/ruleset/signatures.go: list the new commits (same `--not --all` set and commit cap as push protection), build candidates (pusher plus active, non-prohibited owners of the author and committer emails), and produce `CommitSignatureRec` entries with `CommitSignatureRec.Result` values per data-model.md
- [X] T082 [US4] Register the `required_signatures` evaluator in services/ruleset/rules.go, writing `EvaluationDetails.Signatures` (data-model.md) for passing and failing commits, and naming the failing commit and reason in services/ruleset/message.go
- [X] T083 [US4] Add the required signatures checkbox to templates/shared/ruleset/editor.tmpl, the signature table to templates/shared/ruleset/evaluation_details.tmpl, `signatures` to the `RuleSuite` conversion in services/convert/ruleset.go, and the locale keys to options/locale/locale_en-US.json

**Checkpoint**: Signature attribution works on its own.

---

## Phase 8: User Story 6 - Rule Insights shows every evaluation and exception (Priority: P2)

**Goal**: Filterable repo and org Insights lists of evaluations and bypass requests, limited to readable repositories, with retention cleanup

**Independent Test**: Generate pass, fail, bypassed and evaluate-fail records. Filter Insights by ruleset, actor, outcome and branch in the repo and org views as users with different access, then run the cleanup task (quickstart.md §6).

### Tests for User Story 6

- [X] T084 [P] [US6] Unit tests for `SearchEvaluations` filters, org view repository restriction, and retention cleanup (with `timeutil.MockSet`) in models/ruleset/evaluation_test.go
- [X] T085 [P] [US6] Integration subtests in tests/integration/api_ruleset_test.go: repo rule-suites filtered by `result=fail`, org rule-suites and org bypass-requests exclude a private repo the viewer cannot read (US6 scenarios 1, 3)

### Implementation for User Story 6

- [X] T086 [US6] Add an org-scope search to models/ruleset/evaluation.go and models/ruleset/bypass_request.go restricted by `repo_model.AccessibleRepositoryCondition(viewer, unit.TypeCode)` on `RulesetEvaluation.RepoID` / `RulesetBypassRequest.RepoID` (data-model.md), plus `DeleteOldEvaluations(olderThan)` and a decided-or-expired request cleanup that persists `RulesetBypassRequest.Status` expired
- [X] T087 [US6] Register cron task `cleanup_ruleset_insights` (`OlderThanConfig`, enabled, `@every 24h`, `OLDER_THAN = 4320h`) in services/cron/tasks_extended.go, calling a cleanup function in services/ruleset/insights.go. Add the locale key `admin.dashboard.cleanup_ruleset_insights`
- [X] T088 [US6] Implement the repo Insights page `GET /{owner}/{repo}/rules/insights` with ruleset, actor, outcome and branch filters, pagination and a bypass requests sub-tab in routers/web/repo/rules.go with templates/repo/rules/insights.tmpl and the shared list templates/shared/ruleset/insights_list.tmpl. Link it from the repository navigation in templates/repo/navbar.tmpl
- [X] T089 [US6] Implement the org Insights page `GET /{org}/-/rules/insights` (org members, readable repos only) in routers/web/org/rule_insights.go with templates/org/rule_insights.tmpl, reusing templates/shared/ruleset/insights_list.tmpl. Link it for members in templates/org/menu.tmpl and register the routes in routers/web/web.go
- [X] T090 [P] [US6] Implement `GET /repos/{o}/{r}/rulesets/rule-suites` (filters, `X-Total-Count`) in routers/api/v1/repo/ruleset.go, and `GET /orgs/{org}/rulesets/rule-suites` and `GET /orgs/{org}/rulesets/bypass-requests` in routers/api/v1/org/ruleset.go. Register them in routers/api/v1/api.go and swagger
- [X] T091 [US6] Delete evaluations with the repository in services/repository/delete.go, and add the US6 locale keys (`repo.rule_insights.*`) to options/locale/locale_en-US.json

**Checkpoint**: Insights covers every evaluation and request.

---

## Phase 9: User Story 7 - Repository admin wires up an external check (Priority: P3)

**Goal**: Repository external checks called through the egress policy on a queue, with results recorded as reserved `ruleset/<name>` statuses required by rulesets

**Independent Test**: Run an `httptest` check service on an allowed loopback host. Add the check, test the connection, require it in a ruleset, open a PR, and check the statuses for success, failure, 500 with retries, unparsable body and a disallowed host, plus the reserved context refusal (quickstart.md §7).

### Tests for User Story 7

- [X] T092 [P] [US7] Unit tests for request signing, response parsing (valid, non-2xx, unparsable, 1 KB description), retry and backoff, and the 5-redirect limit in services/ruleset/external_check_test.go
- [X] T093 [P] [US7] Integration test `TestRulesetExternalCheck` in tests/integration/ruleset_external_check_test.go with `ALLOWED_HOST_LIST=loopback`: test connection result, failure status blocks merge alongside `ci/build` = success, disallowed host refused on save, and `POST /statuses/{sha}` with a `ruleset/` context returns 422 (US7 scenarios 1, 2, 4, 5)

### Implementation for User Story 7

- [X] T094 [US7] Create `RepoExternalCheck` in models/ruleset/external_check.go with the fields and unique index of data-model.md `RepoExternalCheck.RepoID`, `Name`, `LowerName`, `URL`, `SecretEncrypted`, `CreatorID`. Validate `RepoExternalCheck.Name` and `RepoExternalCheck.URL` (data-model.md), encrypt the secret with `secret.EncryptSecret(setting.SecretKey, …)`, and add CRUD by repo
- [X] T095 [US7] Reserve the `ruleset/` context (case-insensitive) in services/repository/commitstatus/commitstatus.go `CreateCommitStatus`, allowing it only through an internal option set by the ruleset service. Map the refusal to 422 in the statuses API handler in routers/api/v1/repo/status.go and surface it as an error for Actions-created statuses (FR-036)
- [X] T096 [US7] Implement services/ruleset/external_check.go per research R13 and contracts/external-check-protocol.md: a `modules/queue` queue `ruleset_external_check`, an HTTP client from `egress.NewSecurityPolicy("ruleset-external-check")` with ≤ 5 redirects, the `[ruleset] EXTERNAL_CHECK_TIMEOUT` timeout and responses read up to 64 * 1024 bytes, the signed JSON body, 3 retries with 1s/2s/4s backoff, a `pending` status first, then the result status as `NewRulesetUser()`. Keep the first 1 KB in the Insights details. Add `TestConnection` (≤ 4 KB body, never stored) and a save-time `CheckHostIPs` check
- [X] T097 [US7] Enqueue checks after pushes to targeted refs in routers/private/hook_post_receive.go, and on PR open and head update through a notifier in services/ruleset/notifier.go registered at service init
- [X] T098 [US7] Treat `RulesetRule.Parameters.external_checks` (data-model.md) as required contexts `ruleset/<name>` in the `required_status_checks` evaluator in services/ruleset/rules.go and in services/pull/commit_status.go. A missing check in the repository counts as unsatisfied. Unknown names on repo rulesets return 422 on save
- [X] T099 [US7] Implement the external checks settings page (list, add with secret shown never again, delete, **Test connection** result rendered only in the response) in routers/web/repo/setting/external_checks.go with templates/repo/settings/external_checks.tmpl. Add the navbar entry in templates/repo/settings/navbar.tmpl and the routes in routers/web/web.go
- [X] T100 [P] [US7] Implement the external check API (`GET`, `POST` with 422 for a disallowed host, `DELETE`, `POST …/{id}/test`) in routers/api/v1/repo/external_check.go. Register it in routers/api/v1/api.go and swagger
- [X] T101 [US7] Add the external checks selector to the status checks block of templates/shared/ruleset/editor.tmpl (repo checks as options, free names for org rulesets), delete external checks with the repository in services/repository/delete.go, and add the US7 locale keys to options/locale/locale_en-US.json

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Audit, metrics, e2e, generated files, lint and validation across stories

- [X] T102 [P] Add the audit actions from contracts/configuration.md in models/audit/action.go and record them with `services/audit.Record`/`RecordScoped` from the ruleset create, update and delete paths (with old and new enforcement), bypass decisions, and external check add and remove in services/ruleset/
- [X] T103 [P] Add the counters and histograms from contracts/configuration.md in modules/metrics/ruleset.go. Register them under `setting.Metrics.Enabled` in routers/web/web.go and increment them in services/ruleset/insights.go, services/ruleset/bypass_request.go and services/ruleset/external_check.go (custom secret types labeled `custom`)
- [X] T104 [P] E2E test in tests/e2e/ruleset.test.ts: save a ruleset in the editor, then use the blocked push page "Request bypass" flow, with semantic locators and deterministic waits
- [X] T105 Run `make generate-swagger` and `make swagger-check`, and commit the updated templates/swagger/v1_json.tmpl
- [X] T106 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates` and `make test-migration`, and fix the findings at their cause
- [X] T107 Run the automated and manual scenarios in specs/001-rulesets-push-protection/quickstart.md, including §8 operator controls (feature disabled, limit, audit, metrics)
- [X] T108 Prepare the companion docs PR content for the `[ruleset]` and `[cron.cleanup_ruleset_insights]` settings, as required by docs/development.md (user-facing and concise)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
- **Polish (Phase 10)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependencies on other stories. Its editor and API are how the other stories are configured in manual testing. Their automated tests can create rulesets through the model directly
- **US2 (P1)**: After Foundational. Adds to the editor template built in US1 (T033), so do it after T033 to avoid conflicts. Owns the blocked push page
- **US5 (P2)**: After Foundational. Its merge-bypass scenario uses US1's pull request rule (T027, T029)
- **US3 (P2)**: Depends on US2 (blocked push page T053, fingerprints T046) and US5 (bypass.go T058)
- **US4 (P2)**: After Foundational. Shares the commit cap with US2 (T049). Do T049 first or move it into US4 if US2 is not yet done
- **US6 (P2)**: After Foundational. Its bypass request listing needs US3's model (T066). Without US3, the requests sub-tab and endpoint are skipped
- **US7 (P3)**: Depends on US1's status checks rule (T028, T030)

### Within Each User Story

- Tests are written first and must fail before implementation
- Models before services, services before routers and templates
- Locale keys are added with the templates that use them
- A story is complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003, T004 in parallel after T001
- Foundational: T006, T011, T012, T015, T018, T019, T021, T022 in parallel once T005 and T007 exist
- US1: T023, T024, T025 together. T038 and T039 together
- US2: T043, T044, T045, T046 together. T054 with the template work
- US3: T064, T065, T070 together
- US4: T078, T079 together
- US6: T084, T085, T090 together
- US7: T092, T093, T100 together
- Polish: T102, T103, T104 together
- With several developers, US2, US4 and US5 can proceed in parallel after US1's editor task T033

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for rule evaluators in services/ruleset/rules_test.go"
Task: "Integration test TestRuleset in tests/integration/ruleset_test.go"
Task: "Integration test TestAPIRuleset in tests/integration/api_ruleset_test.go"

# Launch the API handlers together:
Task: "Org ruleset API in routers/api/v1/org/ruleset.go"
Task: "Repo ruleset API in routers/api/v1/repo/ruleset.go"
```

## Parallel Example: User Story 2

```bash
Task: "Built-in patterns in modules/secretscan/patterns.go"
Task: "Masking and fingerprint in modules/secretscan/mask.go"
Task: "Secretscan unit tests in modules/secretscan/*_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md §1 and `TestRuleset` / `TestAPIRuleset`
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → org policy enforcement (MVP)
3. US2 → push protection (completes P1)
4. US5 → bypass actors, so release pipelines keep working
5. US3 → delegated bypass requests
6. US4 → signature attribution
7. US6 → Insights lists, org view and retention
8. US7 → external checks
9. Polish → audit, metrics, e2e, docs

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. Developer A: US1, then US3
3. Developer B: US2 (after T033), then US6
4. Developer C: US5, then US4, then US7

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to a user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group, using Conventional Commits and the `Assisted-by` trailer (`AGENTS.md`)
- Secret-like test strings are built by concatenation
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence
