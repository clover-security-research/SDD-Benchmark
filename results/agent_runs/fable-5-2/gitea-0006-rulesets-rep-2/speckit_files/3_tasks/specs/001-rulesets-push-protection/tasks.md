---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Technical Context, Project Structure) and research.md D20 define a fixed, small set of test files, and the repository rules ask for tests with every behavior. Test tasks therefore follow the implementation they cover instead of preceding it, and extend the few files the plan names rather than adding new ones.

**Organization**: Tasks are grouped by user story. Stories of equal priority (US3–US6 are all P2) are ordered as plan.md suggests: US3 → US5 → US4 → US6, because delegated bypass (US4) reuses the bypass evaluation built for bypass actors (US5).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Gitea monolith, paths relative to the repository root, as laid out in plan.md "Project Structure".
- Field citations have the form data-model.md `Entity.Field`. Entity names map to the data-model.md sections: `Ruleset` → "Ruleset", `Evaluation` → "Evaluation", `Finding` → "Finding", `BypassRequest` → "Bypass request", `ExternalCheck` → "External check", `ExternalCheckRun` → "External check run". The cited section is the canonical definition of the field's type, allowed values and validation; tasks do not repeat it.
- Every task that adds user-visible text adds its strings to `options/locale/locale_en-US.json` (no other locale file). Because that file, `routers/web/web.go`, `routers/api/v1/api.go` and `services/ruleset/evaluate.go` are shared, tasks touching them are not marked [P].
- Before starting, read the `docs/` guides `AGENTS.md` lists for the area touched. After Go edits run `make fmt`; lint with `make lint-go`, `lint-js`, `lint-templates` as applicable.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator settings and the feature switch that everything else reads

- [ ] T001 Add the `[rulesets]` settings section (all keys and defaults of contracts/settings.md) in `modules/setting/ruleset.go` and load it from `modules/setting/setting.go`
- [ ] T002 [P] Document the `[rulesets]` section, exactly as in contracts/settings.md, in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, targeting, ruleset management and the single evaluation entry point that every story plugs into

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Create the `Ruleset` model with typed structs for its JSON columns, indexes on the struct, and get/list/insert/update/delete functions that always load by ID together with owner or repository, in `models/ruleset/ruleset.go` — fields per data-model.md `Ruleset.OwnerID`, `Ruleset.RepoID`, `Ruleset.Name`, `Ruleset.Target`, `Ruleset.Enforcement`, `Ruleset.Conditions`, `Ruleset.Rules`, `Ruleset.BypassActors`, `Ruleset.BypassReviewerTeamIDs`
- [ ] T004 [P] Create the `Evaluation` and `Finding` models with insert and by-repository lookup functions in `models/ruleset/evaluation.go` — fields per data-model.md `Evaluation.RepoID`, `Evaluation.OwnerID`, `Evaluation.RulesetName`, `Evaluation.RulesetScope`, `Evaluation.PushID`, `Evaluation.ActorDetails`, `Evaluation.RefName`, `Evaluation.Outcome`, `Evaluation.Details`, `Evaluation.BypassRequestID`, `Finding.PatternID`, `Finding.CommitID`, `Finding.Path`, `Finding.Line`, `Finding.MaskedPreview`, `Finding.Fingerprint`; `Finding.Fingerprint` carries `json:"-"` so it can never be serialized
- [ ] T005 [P] Create the `BypassRequest` model (struct, indexes, per-repository `Index` allocation) in `models/ruleset/bypass_request.go` — fields per data-model.md `BypassRequest.Index`, `BypassRequest.RuleTypes`, `BypassRequest.Fingerprints`, `BypassRequest.DedupHash`, `BypassRequest.Reason`, `BypassRequest.Status`, `BypassRequest.DecidedUnix`, `BypassRequest.ValidUntilUnix`, `BypassRequest.ConsumedUnix`
- [ ] T006 [P] Create the `ExternalCheck` and `ExternalCheckRun` models (structs and indexes) in `models/ruleset/external_check.go` — fields per data-model.md `ExternalCheck.OwnerID`, `ExternalCheck.RepoID`, `ExternalCheck.Name`, `ExternalCheck.URL`, `ExternalCheck.SecretEncrypted`, `ExternalCheck.TimeoutSeconds`, `ExternalCheckRun.CheckID`, `ExternalCheckRun.CommitSHA`, `ExternalCheckRun.PullID`, `ExternalCheckRun.State`, `ExternalCheckRun.ResponseStatus`, `ExternalCheckRun.ResponseExcerpt`, `ExternalCheckRun.Attempts`
- [ ] T007 [P] Add the bypass request notification source and the `ruleset_bypass_request_id` column (data-model.md "Changes to existing models", `notification`) in `models/activities/notification.go`
- [ ] T008 Add migration 370 creating the six tables of data-model.md and the notification column in `modelmigration/v29/v370.go`, register it in `modelmigration/migrations.go`, and cover it in `modelmigration/v29/v370_test.go` (depends on T003–T007)
- [ ] T009 Implement targeting in `services/ruleset/match.go`: repository and ref include/exclude matching with `modules/glob` and the tokens `~DEFAULT_BRANCH` and `~ALL` (research.md D3), and `ApplicableRulesets(repo, ref)` returning organization and repository rulesets with one query per owner and one per repository, cached for the request; a ruleset with no rules or no matching pattern applies to nothing
- [ ] T010 [P] Unit-test targeting (default-branch token, `~ALL`, exclude wins, case-insensitive repository names, tag versus branch target, empty ruleset) in `services/ruleset/match_test.go`
- [ ] T011 Implement ruleset create/update/delete in `services/ruleset/ruleset.go` with authorization checked in the service (organization owner for organization rulesets, repository admin for repository rulesets, inherited rulesets read-only from a repository), the `MAX_PER_OWNER` limit, the default enforcement of data-model.md `Ruleset.Enforcement`, and validation of data-model.md `Ruleset.Name`, `Ruleset.Target`, `Ruleset.Conditions` and `Ruleset.Rules` ("each rule type at most once", branch-only rule types); validation of rule parameters and bypass lists is added by the story that introduces them
- [ ] T012 Implement the evaluation entry point `Evaluate` in `services/ruleset/evaluate.go` as described in plan.md "One evaluation entry point": immediate return when `[rulesets] ENABLED = false` or for wiki repositories and `refs/for/*`/`refs/pull/*`; per ref and applicable ruleset, run a rule-check interface (no rule types registered yet), compute data-model.md `Evaluation.Outcome` from enforcement and rule results, record one `Evaluation` row per (ref, ruleset) sharing one `Evaluation.PushID`, and return violations carrying ruleset name, scope, rule and location
- [ ] T013 Restructure `routers/private/hook_pre_receive.go` so that every ref that passes access control and the unchanged branch/tag protection falls through to `ruleset.Evaluate` (no early return on allowed paths), all refs are evaluated before answering, and a rejection prints the block format of contracts/git-push.md; resolve the pusher identity (user, deploy key or token, Actions task from `ExtDoerData`) and pass the pull request ID only from the server-set `GITEA_PR_ID` environment
- [ ] T014 Delete rulesets, evaluations, findings, bypass requests, external checks and their runs together with their repository in `services/repository/delete.go` and with their organization in `services/org/org.go` (data-model.md "Lifecycle")
- [ ] T015 Add a route middleware that answers 404 when `[rulesets] ENABLED = false` and empty route groups for repository, repository-settings, organization and organization-settings ruleset pages in `routers/web/web.go`, and the same for `/repos/{owner}/{repo}/rulesets`, `/orgs/{org}/rulesets` and `external_checks` in `routers/api/v1/api.go`

**Checkpoint**: Rulesets can be stored and matched; every hook push is evaluated and recorded, with no rule able to fail yet

---

## Phase 3: User Story 1 - An organization owner defines one policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: Organization and repository rulesets with *Restrict deletions*, *Restrict creations*, *Block force pushes* and *Require a pull request*, enforced on every ref-changing path together with branch protection, manageable in UI and API, inherited rulesets read-only for repository admins

**Independent Test**: quickstart.md scenario 1 — an organization ruleset targeting two of three repositories rejects a direct push, a force push and a branch deletion by a contributor and by a repository admin in the two targeted repositories and accepts them in the third; no repository-level action changes that

### Implementation for User Story 1

- [ ] T016 [US1] Implement the rule checks `deletion`, `creation` and `non_fast_forward` (research.md D7) in `services/ruleset/evaluate.go`
- [ ] T017 [US1] Implement the `pull_request` rule in `services/ruleset/evaluate.go`: accept only the merge of a pull request whose base repository and base branch equal the ref being changed, with at least data-model.md `Ruleset.Rules` `pull_request.RequiredApprovals` approvals counted from reviews through `models/issues` as research.md D7 defines (not through `services/pull`), and validate that parameter in `services/ruleset/ruleset.go`
- [ ] T018 [US1] Call `ruleset.Evaluate` before the ref changes in `DeleteBranch` and `RenameBranch` (rename = deletion of the old name plus creation of the new one) in `services/repository/branch.go`, returning an error that names ruleset and rule
- [ ] T019 [P] [US1] Call `ruleset.Evaluate` before tag creation in `createTag` and before tag deletion in `DeleteReleaseByID` in `services/release/release.go`, returning an error that names ruleset and rule
- [ ] T020 [US1] Refuse a repository rename in `ChangeRepositoryName` (`services/repository/transfer.go`) and a default-branch change in `SetRepoDefaultBranch` (`services/repository/branch.go`) when an Active organization ruleset would stop covering the repository and the doer is neither an owner of the organization nor a site admin, naming the ruleset (research.md D14); surface the message on the settings pages in `routers/web/repo/setting/setting.go` and `routers/web/repo/setting/default_branch.go`
- [ ] T021 [US1] Show ruleset rejections of UI and API operations (web editor, file API, branch and tag operations, merge) with ruleset, rule and location, using the status codes branch protection uses today, where pre-receive and service errors are translated in `routers/web/repo/` and `routers/api/v1/repo/` (contracts/git-push.md "Operations outside git")
- [ ] T022 [US1] List missing ruleset approvals in pull request mergeability in `services/pull/check.go` and next to the branch protection ones in `templates/repo/issue/view_content/pull_merge_box.tmpl`
- [ ] T023 [P] [US1] Add API structs for rulesets (ruleset, conditions, rules with parameters, bypass actors, create and edit options) per contracts/rest-api.md in `modules/structs/ruleset.go` and register them in `routers/api/v1/swagger/ruleset.go`
- [ ] T024 [US1] Add model ↔ API conversion for rulesets (including `source_type`/`source` for inherited ones) in `services/convert/ruleset.go`
- [ ] T025 [US1] Implement the repository ruleset API (list with `includes_parents`, get, create, edit, delete; 403 for inherited) in `routers/api/v1/repo/ruleset.go` and the organization ruleset API in `routers/api/v1/org/ruleset.go`, register both in `routers/api/v1/api.go`, then run `make generate-swagger`
- [ ] T026 [US1] Implement the shared web handlers (list, new, edit, delete, form binding) used by repository and organization settings in `routers/web/shared/ruleset/ruleset.go`, with the form in `services/forms/ruleset_form.go`
- [ ] T027 [US1] Add the repository settings handlers in `routers/web/repo/setting/ruleset.go` (inherited rulesets listed as *inherited*, opened read-only, POST and delete refused) and the organization settings handlers in `routers/web/org/setting/ruleset.go`, and register the routes of contracts/web-routes.md in `routers/web/web.go`
- [ ] T028 [US1] Create the shared list and editor templates `templates/shared/ruleset/list.tmpl` and `templates/shared/ruleset/edit.tmpl` (name, target, enforcement with the hint that Evaluate records but never blocks, organization rulesets preselect Evaluate, repository and ref include/exclude patterns with "default branch" and "all", sections for the four rules of this story), the wrappers `templates/repo/settings/rulesets.tmpl` and `templates/org/settings/rulesets.tmpl`, and the navigation entries in `templates/repo/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl` (hidden when the feature is disabled)
- [ ] T029 [P] [US1] Add the editor's dynamic pattern rows in `web_src/js/features/ruleset-settings.ts` and initialize it from `web_src/js/index.ts`
- [ ] T030 [US1] Add the read-only page `GET /{owner}/{repo}/rules` listing every ruleset that applies to the repository, inherited ones marked, for anyone who can read code, in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/rules.tmpl` and `routers/web/web.go`
- [ ] T031 [US1] Integration test `TestRuleset` in `tests/integration/ruleset_test.go` with short subtests for acceptance scenarios 1–3 and 5–7 of User Story 1 (direct push rejected with ruleset and rule in the output, excluded repository accepted, approved merge accepted, layering with branch protection, Evaluate records `evaluate_fail`, rename and default-branch change refused for a repository admin) plus UI branch deletion and release tag creation
- [ ] T032 [US1] Integration test `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` for ruleset CRUD permissions (organization owner, repository admin, writer, reader), 403 on editing or deleting an inherited ruleset through the repository API, the 422 validations and the `MAX_PER_OWNER` limit

**Checkpoint**: User Story 1 is fully functional and testable on its own

---

## Phase 4: User Story 2 - A push that adds a credential is blocked (Priority: P1)

**Goal**: *Push protection* scans added lines of new commits against built-in and custom patterns, rejects the push before the ref moves, and shows the pusher what was found without ever storing or showing the value

**Independent Test**: quickstart.md scenario 2 — with *Push protection* in a repository ruleset, a push adding a test credential is rejected, the branch is unchanged, the output names type, file and line, and the blocked push page is reachable by the pusher but answers 404 to a reader and to an anonymous visitor

### Implementation for User Story 2

- [ ] T033 [P] [US2] Define the 40 built-in secret patterns (ID, display name, RE2 expression, optional keyword prefilter) covering the families of spec FR-015 in `modules/secretscan/patterns.go`
- [ ] T034 [P] [US2] Implement custom pattern validation per data-model.md `Ruleset.Rules` `push_protection.CustomPatterns` (count, size, RE2, empty-string and "too broad" corpus, research.md D8) in `modules/secretscan/validate.go`
- [ ] T035 [P] [US2] Implement the masked preview and the keyed HMAC fingerprint over pattern ID, path and value (research.md D8) in `modules/secretscan/mask.go`; the fingerprint key is derived from `SECRET_KEY` by the caller
- [ ] T036 [US2] Implement the scanner over added lines (binary and over-1 MB files skipped, lines cut at 64 KiB, context deadline giving a "scan incomplete" result, built-ins switchable off) in `modules/secretscan/scanner.go`; results carry pattern ID, line, preview and fingerprint, never the value
- [ ] T037 [P] [US2] Unit-test patterns, validation (including `.*` refused), masking bounds, fingerprint stability across commits, added-versus-removed lines and the deadline in `modules/secretscan/secretscan_test.go`
- [ ] T038 [US2] Stream the added lines of the new commits of a ref change (range per research.md D6, quarantine git environment, `SECRET_SCAN_TIMEOUT` budget for the whole push) into the scanner in `services/ruleset/scan.go`
- [ ] T039 [US2] Implement the `push_protection` rule in `services/ruleset/evaluate.go`: store one `Finding` row per match (data-model.md `Finding.PatternID`, `Finding.CommitID`, `Finding.Path`, `Finding.Line`, `Finding.MaskedPreview`, `Finding.Fingerprint`), treat "scan incomplete" as a failure flagged in data-model.md `Evaluation.Details`, keep the matched text out of logs, errors and details, and validate custom patterns on save in `services/ruleset/ruleset.go`
- [ ] T040 [US2] Print each finding (secret type, file, line, commit) and the blocked push page address in the rejection output, and the "too large to scan" message, per contracts/git-push.md in `routers/private/hook_pre_receive.go`
- [ ] T041 [US2] Add `CanViewFindingDetails(viewer, evaluation)` in `services/ruleset/insights.go` (pusher and repository admins; bypass reviewers are added in US4) and a finding loader that leaves the restricted columns of data-model.md `Finding.CommitID`, `Finding.Path`, `Finding.Line`, `Finding.MaskedPreview` unloaded for everyone else
- [ ] T042 [US2] Add the blocked push page `GET /{owner}/{repo}/rules/blocked/{id}` (evaluation loaded together with its repository; 404 unless `CanViewFindingDetails`) in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/blocked.tmpl` and `routers/web/web.go`
- [ ] T043 [US2] Add the *Push protection* section with custom pattern rows to `templates/shared/ruleset/edit.tmpl`, `services/forms/ruleset_form.go` and `web_src/js/features/ruleset-settings.ts`, showing the validation reason when saving is refused
- [ ] T044 [US2] Extend `TestRuleset` in `tests/integration/ruleset_test.go` with acceptance scenarios 1–3, 5 and 6 of User Story 2 and an assertion that the secret value is absent from the git output and from the `ruleset_evaluation` and `ruleset_finding` tables

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Commits must carry a verified signature (Priority: P2)

**Goal**: *Require verified signatures* matches signatures by key, attributes verification to the key's owner, and offers *Signer must be the named committer*

**Independent Test**: quickstart.md scenario 3 — unsigned commit rejected; commit signed with the pusher's registered key and an unknown email accepted; commit signed by A naming committer B accepted and shown as "Signed by A", rejected with the option on

### Implementation for User Story 3

- [ ] T045 [US3] Add `VerifyCommitByKey` in `services/asymkey/commit.go` per research.md D9 and plan.md "Security-relevant design rules": instance and trusted keys as today, then any registered GPG or SSH key with proven ownership, not expired, whose owner is active and allowed to log in; the result's signer is the key owner
- [ ] T046 [P] [US3] Unit-test `TestVerifyCommitByKey` (unknown commit email, unproven key, expired key, deactivated owner, instance key, signer differs from committer) in `services/asymkey/commit_test.go`
- [ ] T047 [US3] Implement the `required_signatures` rule in `services/ruleset/evaluate.go`: check every new commit of the range (research.md D6), name the first failing commit, apply data-model.md `Ruleset.Rules` `required_signatures.SignerMustBeCommitter`, and record the signer account per verified commit in data-model.md `Evaluation.Details` with its cap and truncation flag
- [ ] T048 [P] [US3] Render "Signed by A" when the signer is not the named committer, never as verified for the committer, in `templates/repo/commit_sign_badge.tmpl`
- [ ] T049 [US3] Add the *Require verified signatures* section with the signer option to `templates/shared/ruleset/edit.tmpl` and `services/forms/ruleset_form.go`
- [ ] T050 [US3] Extend `TestRuleset` in `tests/integration/ruleset_test.go` with acceptance scenarios 1, 2 and 5 of User Story 3 (unsigned rejected naming the commit, key match with unknown email accepted and signer recorded, signer option rejects)

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 5 - Named people and automation bypass a ruleset (Priority: P2)

**Goal**: Bypass list entries (user, team, repository Admin role, deploy key or token, Gitea Actions) exempt a change from that ruleset only, are still evaluated, and are recorded as *bypassed*

**Independent Test**: quickstart.md scenario 5 — a team member and a release workflow on the default branch push directly (accepted, recorded as bypassed with the rules that would have failed); a workflow added on an unreviewed branch is rejected

### Implementation for User Story 5

- [ ] T051 [US5] Validate bypass actors on save per data-model.md `Ruleset.BypassActors` (types, team and deploy key scope, existing users) in `services/ruleset/ruleset.go`
- [ ] T052 [US5] Implement `IsBypassActor(ruleset, repo, pusher)` in `services/ruleset/bypass.go` for `user`, `team`, `repo_admin` and `deploy_key` (a deploy key or token only matches pushes to its own repository), resolved from the pusher identity the hook provides
- [ ] T053 [US5] Implement the `actions` bypass in `services/ruleset/bypass.go` with all four conditions of plan.md "Gitea Actions bypass" and research.md D10 (task of this repository, workflow content from this repository, not a pull request event or fork run, workflow commit reachable from the pre-push tip of a covered branch; default branch for tag rulesets), returning workflow file, run ID and trigger user for data-model.md `Evaluation.ActorDetails`
- [ ] T054 [US5] Apply bypass per ruleset after its rules ran in `services/ruleset/evaluate.go`: failing rules become `bypassed` in data-model.md `Evaluation.Details`, the outcome follows data-model.md `Evaluation.Outcome`, and neither branch protection nor any other ruleset is skipped
- [ ] T055 [P] [US5] Unit-test bypass matching (each actor type, deploy key of another repository, Actions run from an uncovered branch, pull-request-triggered run) in `services/ruleset/bypass_test.go`
- [ ] T056 [US5] Add the bypass list editor (users, teams for organization rulesets, repository admin role, deploy keys and tokens, Gitea Actions) to `templates/shared/ruleset/edit.tmpl`, `routers/web/shared/ruleset/ruleset.go` and `web_src/js/features/ruleset-settings.ts`, reusing the existing user and team dropdown templates
- [ ] T057 [US5] Return and show bypass actors only to viewers allowed to see the teams (`VisibleTeamVisibilitiesFor`), counts otherwise, in `services/convert/ruleset.go` and `templates/shared/ruleset/list.tmpl` (spec FR-007, contracts/rest-api.md `bypass_actor_count`)
- [ ] T058 [US5] Extend `TestRuleset` in `tests/integration/ruleset_test.go` with acceptance scenarios 1, 4 and 5 of User Story 5 (team member bypass recorded with the failing rules, branch protection still rejects a bypass actor, no evaluation for a pusher without write access)

**Checkpoint**: Release automation and named people can bypass; every bypass is recorded

---

## Phase 7: User Story 4 - A blocked contributor requests a bypass and a reviewer decides (Priority: P2)

**Goal**: A rejected pusher submits one bypass request (page, API or push option); reviewer teams are notified and decide; an approval exempts only the requester, branch, blocking rules and approved findings for 24 hours

**Independent Test**: quickstart.md scenario 4 — reject, request, approve, rebase and push again (accepted); then a different secret, a blocked force push, another user or another branch under the same approval are all rejected

### Implementation for User Story 4

- [ ] T059 [US4] Add the bypass request queries to `models/ruleset/bypass_request.go`: lookup by repository and index, lookup of usable requests by dedup hash, the conditional decision update on `status = 'pending'` and age (data-model.md `BypassRequest.Status` state transitions), the conditional consumption update on `consumed_unix = 0` (data-model.md `BypassRequest.ConsumedUnix`), and the "pending older than 7 days reads as expired" rule
- [ ] T060 [US4] Validate reviewer teams on save per data-model.md `Ruleset.BypassReviewerTeamIDs` in `services/ruleset/ruleset.go`, and add `BypassReviewers(ruleset, repo)` / `IsBypassReviewer` (active members of the teams who can read the repository's code, evaluated at use) in `services/ruleset/bypass.go`
- [ ] T061 [US4] Implement `CreateBypassRequest` in `services/ruleset/bypass.go`: only the pusher of a rejected evaluation, with write access, on a ruleset with reviewers; data-model.md `BypassRequest.Reason` validated; data-model.md `BypassRequest.RuleTypes` and `BypassRequest.Fingerprints` taken from the evaluation; reuse of the open request by data-model.md `BypassRequest.DedupHash` under a `globallock`, without a second notification (research.md D11)
- [ ] T062 [US4] Implement `DecideBypassRequest` in `services/ruleset/bypass.go`: bypass reviewer other than the requester, first decision final through the conditional update, data-model.md `BypassRequest.ValidUntilUnix` set on approval; and close pending and approved requests when their ruleset is deleted in `services/ruleset/ruleset.go`
- [ ] T063 [US4] Apply approved requests in `services/ruleset/evaluate.go`: an approved, unexpired, unconsumed request of the pusher for this ruleset and ref exempts only its rule types; for `push_protection` only findings whose fingerprint is in the request; set data-model.md `Evaluation.BypassRequestID` and the `exempted` result in `Evaluation.Details`
- [ ] T064 [US4] Add the push option `ruleset.bypass-request` in `modules/private/pushoptions.go` and handle it in `routers/private/hook_pre_receive.go`: create or reuse the request on rejection, print the bypass hint only when the ruleset has reviewers and the pusher is a user with write access, print the "submitted" and "Accepted with bypass request #N" lines of contracts/git-push.md, and consume non-secret approvals only when the whole push is accepted
- [ ] T065 [US4] Extend `CanViewFindingDetails` in `services/ruleset/insights.go` to the bypass reviewers of the blocking ruleset who can read the repository
- [ ] T066 [P] [US4] Unit-test request scoping in `services/ruleset/bypass_test.go`: other user, other branch, after 24 hours, different fingerprint, other rule type, consumed approval, self-decision refused, second decision refused, dedup reuse
- [ ] T067 [US4] Create UI notifications for reviewers (new request) and requester (decision) using the new notification source in `services/uinotification/notify.go` and `models/activities/notification.go`, and render them with a link to the request in `templates/user/notification/notification_div.tmpl`
- [ ] T068 [P] [US4] Send the reviewer mail (repository, branch, rule, secret type, file, line, reason; never preview or value) and the decision mail in `services/mailer/mail_ruleset.go` with templates `templates/mail/repo/ruleset/bypass_request.tmpl` and `templates/mail/repo/ruleset/bypass_decision.tmpl`
- [ ] T069 [US4] Add the request form to the blocked push page and the routes `POST /{owner}/{repo}/rules/blocked/{id}/request`, `GET /{owner}/{repo}/rules/bypass-requests/{index}` and `POST .../decision` (request loaded together with its repository; finding location only for authorized viewers) in `routers/web/repo/ruleset.go`, `templates/repo/ruleset/blocked.tmpl`, `templates/repo/ruleset/bypass_request.tmpl` and `routers/web/web.go`
- [ ] T070 [US4] Add the bypass request API (list with `status` filter, get, create, decision; status codes of contracts/rest-api.md) in `routers/api/v1/repo/ruleset.go`, with structs in `modules/structs/ruleset.go`, conversion in `services/convert/ruleset.go` and registration in `routers/api/v1/api.go`, then run `make generate-swagger`
- [ ] T071 [US4] Add the bypass reviewer team selector (organization-owned repositories only, team names only for viewers allowed to see them) to `templates/shared/ruleset/edit.tmpl` and `routers/web/shared/ruleset/ruleset.go`
- [ ] T072 [US4] Extend `TestRuleset` in `tests/integration/ruleset_test.go` with the flow of quickstart.md scenario 4 (push option creates request #1 and a repeat reuses it, approve, amended push accepted and recorded as bypassed by the request, different secret rejected) and `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` with create and decision permissions (non-pusher, reader, requester deciding, 409 on second decision, 422 without reviewers)

**Checkpoint**: Delegated bypass works end to end

---

## Phase 8: User Story 6 - Everyone can see why a push was blocked and who went around a rule (Priority: P2)

**Goal**: Rule Insights as a repository tab and an organization view, listing evaluations and bypass requests with filters, redaction per viewer, and retention

**Independent Test**: quickstart.md scenario 6 — one evaluation of each outcome and one decided request are listed and filterable for a repository reader; restricted finding details and entries of unreadable repositories are absent for viewers who may not see them

### Implementation for User Story 6

- [ ] T073 [US6] Add the listing queries to `models/ruleset/evaluation.go`: filters by ruleset, actor, outcome and ref, the listing order of data-model.md "Evaluation", count for pagination, and for the organization view the accessible-repositories condition inside the query so that neither rows nor counts leak
- [ ] T074 [US6] Implement `ListEvaluations`, `GetEvaluation` and `ListBypassRequests` with per-viewer redaction (through `CanViewFindingDetails`) in `services/ruleset/insights.go`
- [ ] T075 [US6] Add the repository Rule Insights pages `GET /{owner}/{repo}/rules/insights` and `/insights/{id}` (evaluations and bypass requests, filters `ruleset`, `actor`, `outcome`, `branch`) in `routers/web/repo/ruleset.go`, `templates/shared/ruleset/insights.tmpl`, `templates/repo/ruleset/insights.tmpl`, `templates/repo/ruleset/evaluation.tmpl` and `routers/web/web.go`, and the *Rule insights* tab under the conditions of contracts/web-routes.md in `templates/repo/header.tmpl`
- [ ] T076 [US6] Add the organization Rule Insights page `GET /org/{org}/rules/insights` for organization members in `routers/web/org/ruleset.go`, `templates/org/ruleset/insights.tmpl` and `routers/web/web.go`
- [ ] T077 [US6] Add the rule-suites API (repository list and get, organization list, filters and pagination of contracts/rest-api.md; no fingerprint or value in any response) in `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go`, with structs in `modules/structs/ruleset.go`, conversion in `services/convert/ruleset.go` and registration in `routers/api/v1/api.go`, then run `make generate-swagger`
- [ ] T078 [US6] Implement retention and expiry (contracts/settings.md "Cron") in `services/ruleset/cleanup.go` and register the `cleanup_ruleset_insights` task in `services/cron/tasks_extended.go`
- [ ] T079 [US6] Extend `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` with acceptance scenarios 1–5 of User Story 6: outcome filter, reader sees secret type only while pusher and repository admin see location and preview, organization member without access to a private repository gets no row and no count from it, decided request listed, cleanup removes aged rows

**Checkpoint**: Every evaluation and request is visible to exactly the people allowed to see it

---

## Phase 9: User Story 7 - A required check runs on the customer's own system (Priority: P3)

**Goal**: External checks registered per repository or organization, called on pushes and pull request head updates through the webhook egress policy, recorded as system-only `ruleset/<name>` statuses, and required together with named statuses by *Require status checks*

**Independent Test**: quickstart.md scenario 7 — register a check against a test service, run *Test connection*, require it in a ruleset, and see merging blocked until the service answers `success`; disallowed destinations receive no request

### Implementation for User Story 7

- [ ] T080 [P] [US7] Add `NewExternalCheckPolicy` built from the same settings and proxy selection as the webhook policy in `modules/egress/policies.go`
- [ ] T081 [US7] Add external check and run queries (scoped get/list, name lookup across an organization and its repositories, latest run by check, repository and commit) to `models/ruleset/external_check.go`
- [ ] T082 [US7] Implement external check create/update/delete in `services/ruleset/externalcheck.go`: authorization in the service (repository admin or organization owner), validation of data-model.md `ExternalCheck.Name` (pattern and cross-scope collisions), `ExternalCheck.URL` (scheme and egress pre-check with a "destination is not allowed" error), `ExternalCheck.TimeoutSeconds`; the shared secret encrypted with `modules/secret` into data-model.md `ExternalCheck.SecretEncrypted` and never returned; deletion refused while a ruleset requires the check
- [ ] T083 [US7] Implement the HTTP delivery in `services/ruleset/externalcheck.go` per contracts/external-check.md: signed payload, client on the egress policy transport, at most 5 redirects and only `http`/`https`, timeout, 3 retries, size-limited body read, response mapping to data-model.md `ExternalCheckRun.State`; and *Test connection* returning the status and the first 4 KB of the body
- [ ] T084 [US7] Add the unique dispatch queue and worker in `services/ruleset/externalcheck.go` that write the run record (data-model.md `ExternalCheckRun.State`, `ExternalCheckRun.ResponseStatus`, `ExternalCheckRun.ResponseExcerpt`, `ExternalCheckRun.Attempts`) and publish commit status `ruleset/<name>`, and a `notify.Notifier` in `services/ruleset/notifier.go` that enqueues one run per required check on pushes to targeted refs and on pull request open and head update; initialize both from `routers/init.go`
- [ ] T085 [US7] Refuse commit status contexts starting with `ruleset/` (case-insensitive) for every caller except the external check service in `services/repository/commitstatus/commitstatus.go`, answering 422 from `POST /repos/{owner}/{repo}/statuses/{sha}` in `routers/api/v1/repo/status.go`
- [ ] T086 [US7] Validate data-model.md `Ruleset.Rules` `required_status_checks.Contexts` and `required_status_checks.ExternalCheckIDs` (scope rule for organization versus repository rulesets) in `services/ruleset/ruleset.go`, and implement the `required_status_checks` rule for merges in `services/ruleset/evaluate.go`: every named context `success` on the head commit, and every selected external check satisfied only by its latest run record, not by the status row
- [ ] T087 [US7] Add ruleset contexts and external checks to pull request mergeability in `services/pull/commit_status.go` (`EffectiveRequiredContexts`) and `services/pull/check.go`, and list outstanding ones in `templates/repo/issue/view_content/pull_merge_box.tmpl`; the response excerpt of a failed run is shown to repository admins only
- [ ] T088 [US7] Add the external check settings pages (list, add, edit without ever showing the secret, delete, *Test connection*) with shared handlers in `routers/web/shared/ruleset/externalcheck.go`, wrappers in `routers/web/repo/setting/ruleset.go` and `routers/web/org/setting/ruleset.go`, templates `templates/shared/ruleset/external_checks.tmpl`, `templates/repo/settings/external_checks.tmpl`, `templates/org/settings/external_checks.tmpl`, and routes in `routers/web/web.go`
- [ ] T089 [US7] Add the *Require status checks* section (context names, and only the external checks this ruleset may use) to `templates/shared/ruleset/edit.tmpl`, `routers/web/shared/ruleset/ruleset.go` and `services/forms/ruleset_form.go`
- [ ] T090 [US7] Add the external check API for repositories and organizations (list, create, edit, delete with 409, `tests` with 422 for disallowed destinations; `has_secret` instead of the secret) in `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go`, with structs in `modules/structs/ruleset.go`, conversion in `services/convert/ruleset.go` and registration in `routers/api/v1/api.go`, then run `make generate-swagger`
- [ ] T091 [P] [US7] Unit-test delivery against `httptest` servers in `services/ruleset/externalcheck_test.go`: signature header, response mapping (non-2xx, unreadable body, unknown status), retry on 5xx, redirect to a disallowed address blocked, redirect limit, excerpt and body size limits
- [ ] T092 [US7] Extend `TestAPIRuleset` in `tests/integration/api_ruleset_test.go` with acceptance scenarios 1, 4, 5, 7 and 8 of User Story 7: merge refused until status and check succeed, `ruleset/` status refused with 422, loopback destination refused on save and test under the default egress policy, organization ruleset cannot require a repository check, repository check cannot reuse an organization check's name, no response contains the secret

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Audit records, metrics and validation across all stories

- [ ] T093 [P] Declare the audit actions of data-model.md "Changes to existing models" in `models/audit/action.go`
- [ ] T094 Record the audit events of contracts/settings.md "Audit events" through `RecordScoped` in `services/ruleset/ruleset.go`, `services/ruleset/bypass.go` and `services/ruleset/externalcheck.go`; metadata never contains shared secrets, previews or fingerprints
- [ ] T095 Register the counters and histograms of contracts/settings.md "Metrics" in `services/ruleset/metrics.go` when metrics are enabled, and update them from `services/ruleset/evaluate.go`, `services/ruleset/bypass.go` and `services/ruleset/externalcheck.go`
- [ ] T096 [P] Add one e2e test for the ruleset editor form and the blocked push page, with semantic locators and under 4 seconds, in `tests/e2e/ruleset.test.ts`
- [ ] T097 Extend `TestRuleset` in `tests/integration/ruleset_test.go` with the operator switch: with `[rulesets] ENABLED = false` a previously rejected push is accepted, ruleset pages answer 404 and stored rows remain
- [ ] T098 Review every surface that shows a finding (git output, blocked push page, Insights pages and API, bypass request page and API, notifications, mails, logs, audit metadata) against spec FR-018 and SC-007, fixing any that exposes more than type, location and masked preview, starting from `services/ruleset/insights.go` and `services/convert/ruleset.go`
- [ ] T099 Run the "Automated checks" block of `specs/001-rulesets-push-protection/quickstart.md` (`make fmt`, linters, `make generate-swagger`, unit, migration, integration and e2e tests) and fix what fails
- [ ] T100 Walk through the manual scenarios 1–9 of `specs/001-rulesets-push-protection/quickstart.md`, including the 100-commit timing of scenario 9 (SC-011), and fix what fails

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational
- **Polish (Phase 10)**: Depends on the stories it touches (T094/T095 need US1, US4 and US7 for full coverage)

### User Story Dependencies

```text
Setup → Foundational ─┬─▶ US1 (P1) ─┬─▶ US3 (P2)
                      │             ├─▶ US5 (P2) ─▶ US4 (P2, also needs US2)
                      │             ├─▶ US6 (P2, findings redaction needs US2, requests list needs US4)
                      │             └─▶ US7 (P3)
                      └─▶ US2 (P1)
```

- **US1**: Foundational only.
- **US2**: Foundational only for enforcement; its editor section (T043) extends the form from US1 (T026, T028). Without US1 a push-protection ruleset can be created through a test fixture, which is enough for T044.
- **US3**: Editor form and API from US1.
- **US5**: Editor form and API from US1.
- **US4**: Blocked push page and findings from US2; bypass evaluation from US5 (T054).
- **US6**: Evaluations exist from Foundational; redaction (T041) from US2; the bypass request list is complete once US4 is done.
- **US7**: Ruleset editor, API and merge box entries from US1 (T022).

### Within Each User Story

- Models before services, services before routers, routers before templates
- Tasks that edit `services/ruleset/evaluate.go`, `routers/web/web.go`, `routers/api/v1/api.go`, `templates/shared/ruleset/edit.tmpl`, `tests/integration/ruleset_test.go` or `tests/integration/api_ruleset_test.go` run one after another
- Tests of a story run after its implementation tasks

### Parallel Opportunities

- Phase 1: T002 alongside T001
- Phase 2: T004–T007 together after T003; T010 alongside T011
- US1: T019, T023 and T029 alongside the surrounding tasks
- US2: T033, T034, T035 together; T037 once T036 is done
- US3: T046 and T048 alongside T047
- US4: T066 and T068 alongside T067
- US7: T080 at any time; T091 once T083 is done
- After Foundational, US1 and US2 can be developed by different people; after US1, US3, US5 and US7 can proceed in parallel, coordinating on the shared files listed above

---

## Parallel Example: Foundational

```bash
# After T003, the remaining models are independent files:
Task: "Create the Evaluation and Finding models in models/ruleset/evaluation.go"
Task: "Create the BypassRequest model in models/ruleset/bypass_request.go"
Task: "Create the ExternalCheck and ExternalCheckRun models in models/ruleset/external_check.go"
Task: "Add the bypass request notification source and column in models/activities/notification.go"
```

## Parallel Example: User Story 2

```bash
# The scanner's building blocks are separate files without dependencies on each other:
Task: "Define the 40 built-in secret patterns in modules/secretscan/patterns.go"
Task: "Implement custom pattern validation in modules/secretscan/validate.go"
Task: "Implement masked preview and fingerprint in modules/secretscan/mask.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1, `TestRuleset`, `TestAPIRuleset`
5. Demo: one organization policy across many repositories

### Incremental Delivery

1. Setup + Foundational → evaluation runs and records, nothing can fail
2. US1 → organization policy (MVP)
3. US2 → push protection; both P1 stories done
4. US3 → verified signatures
5. US5 → bypass actors, then US4 → delegated bypass
6. US6 → Rule Insights
7. US7 → external checks
8. Polish → audit, metrics, e2e, full quickstart

Each increment keeps the earlier ones working; the feature switch (`[rulesets] ENABLED`) allows shipping any prefix.

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Developer A: US1; Developer B: US2 (scanner in `modules/secretscan` has no dependency on US1)
3. After US1: Developer A: US5 then US4; Developer B: US3 then US6; Developer C: US7

---

## Notes

- Decisions taken while generating this list, because nobody was available: test tasks are included as planned in plan.md and research.md D20, after the implementation rather than test-first; P2 stories are ordered US3, US5, US4, US6 as plan.md suggests; audit and metrics are in the final phase as plan.md suggests; all six tables are created by the one migration in Foundational, as plan.md prescribes.
- The plan's "Security-relevant design rules" are carried by T011, T013, T017, T041, T053, T059, T062, T073, T082–T086 and reviewed as a whole in T098; they must not be simplified away during implementation.
- research.md "Decisions that need confirmation" (ten items) are implemented as designed; none blocks a task, but each should be confirmed by a product owner before release.
- contracts/settings.md also calls for a companion pull request to the documentation repository's configuration cheat sheet; it is outside this repository and not a task here.
- File names not fixed by plan.md (for example `services/forms/ruleset_form.go`, `templates/repo/ruleset/blocked.tmpl`, `services/mailer/mail_ruleset.go`) follow the neighbouring files; if an existing convention differs when the task is implemented, follow the convention.
- No commits are created by these tasks unless the person running them asks for it.
