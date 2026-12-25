# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: The spec does not request TDD. The plan lists test files and quickstart.md lists automated checks, so test tasks are included, kept to the behavior they cover, and placed in the story phase they verify.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. The priorities come from spec.md: US1, US2, US3 are P1; US4, US5, US6 are P2; US7 is P3.

Paths are relative to the repository root. Constrained fields cite `data-model.md` by its exact `Entity.field`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)

## Path Conventions

Gitea single repository layout: `models/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/`, `modelmigration/`, `tests/`, following `plan.md` Source Code.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator settings that later phases read

- [ ] T001 Create the `[rulesets]` settings in modules/setting/rulesets.go (new) with defaults: built-in secret patterns on, external check timeout 10 s, Insights retention 180 days, maximum rulesets per owner 75 (FR-035, FR-040), and register it in the existing settings loader under modules/setting/
- [ ] T002 [P] Document the `[rulesets]` options with their defaults in custom/conf/app.example.ini

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, target matching, the evaluator core and Insights recording. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Create modelmigration/v30/v370.go (new) creating the tables `ruleset`, `ruleset_rule`, `ruleset_target`, `ruleset_bypass_actor`, `ruleset_evaluation`, `ruleset_finding`, `ruleset_bypass_request`, `external_check` (research R12), and register `newMigration(370, ...)` in modelmigration/migrations.go
- [ ] T004 Add migration test TestMigrateV30 in modelmigration/v30/v370_test.go (new), following docs/testing.md
- [ ] T005 [P] Create models/git/ruleset.go (new) with Ruleset, RulesetTarget, RulesetRule and RulesetBypassActor. Constrained fields to implement: `data-model.md` `Ruleset.name`, `Ruleset.mode`, `Ruleset.owner_id`, `Ruleset.repo_id`, `Ruleset target.kind`, `Ruleset target.pattern`, `Ruleset target.exclude`, `Rule.type`, `Rule.params`, `Bypass actor.actor_type`, `Bypass actor.actor_id`
- [ ] T006 [P] Create models/git/ruleset_evaluation.go (new) with RulesetEvaluation and RulesetFinding. Constrained fields: `data-model.md` `Ruleset evaluation (Rule Insights entry).outcome`, `Ruleset evaluation (Rule Insights entry).skipped_files`, `Ruleset evaluation (Rule Insights entry).bypass_request_id`, `Ruleset evaluation (Rule Insights entry).created_unix`, `Ruleset finding.secret_type`, `Ruleset finding.masked_value`, `Ruleset finding.full_value_encrypted`
- [ ] T007 [P] Create models/git/ruleset_bypass_request.go (new) with BypassRequest. Constrained fields: `data-model.md` `Bypass request.status`, `Bypass request.reason`, `Bypass request.branch`, `Bypass request.requester_id`, `Bypass request.decided_by`, `Bypass request.decided_unix`, `Bypass request.approved_until`, `Bypass request.expires_unix`, `Bypass request.evaluation_id`
- [ ] T008 [P] Create models/repo/external_check.go (new) with ExternalCheck. Constrained fields: `data-model.md` `External check.name`, `External check.url`, `External check.timeout_seconds`, `External check.secret_encrypted`
- [ ] T009 [P] Create services/rulesets/targets.go (new): glob matching for repository and ref targets, the `default-branch` and `all-refs` shortcuts, and exclusions applied after inclusions. Constrained fields: `data-model.md` `Ruleset target.kind`, `Ruleset target.pattern`, `Ruleset target.exclude` (research R3 for matching)
- [ ] T010 [P] Add TestRulesetTargets in services/rulesets/targets_test.go (new) covering shortcuts, excludes and repository-name globs
- [ ] T011 Create services/rulesets/evaluate.go (new): find applicable rulesets (organization rulesets matched by owner and repository targets, plus the repository's own), ignore Disabled, record Evaluate without blocking, enforce Active. Compute the outcome per research R2. Constrained fields: `data-model.md` `Ruleset.mode`, `Ruleset evaluation (Rule Insights entry).outcome`
- [ ] T012 Add TestRulesetOutcomeMatrix in services/rulesets/evaluate_test.go (new): several Active rulesets (a bypass on one does not skip the others), Evaluate mode gives `evaluate_fail`, Disabled is ignored
- [ ] T013 Create services/rulesets/insights.go (new): write one evaluation row per applicable ruleset synchronously in the push, with the `ruleset_name` snapshot, per-rule results and `skipped_files`. Constrained fields: `data-model.md` `Ruleset evaluation (Rule Insights entry).ruleset_name`, `Ruleset evaluation (Rule Insights entry).rule_results`
- [ ] T014 Wire the evaluator into routers/private/hook_pre_receive.go before branch protection. A ref no ruleset targets adds no work (FR-042). An Active failure rejects with the message in contracts/push-and-external-check.md §1, and Evaluate mode writes no rejection text
- [ ] T015 Verify in services/pull/merge.go that the merge push passes the merging user as the hook actor through `repo_module.FullPushingEnvironment`, so bypass lists match the right identity (research R1 caveat). Fix it if it does not

**Checkpoint**: Foundation ready. The evaluator runs in pre-receive and records evaluations. User story work can begin.

---

## Phase 3: User Story 1 - Organization owner applies one ruleset to many repositories (Priority: P1) 🎯 MVP

**Goal**: Organization and repository rulesets can be created and managed. Organization rulesets apply to matching repositories as inherited, default to Evaluate, and the basic ref rules are enforced on push.

**Independent Test**: Create an organization with three matching repositories and one excluded repository. Create a ruleset targeting the matching ones. Confirm it is inherited in the three and absent from the excluded one. Switch it to Active and confirm a non-compliant push to a matching default branch is rejected.

### Tests for User Story 1

- [ ] T016 [US1] Add TestAPIRulesets in tests/integration/api_rulesets_test.go (new): create, list, get, update and delete for organization and repository rulesets; `inherited: true` entries; organization default mode is `evaluate`; repository admin cannot change an inherited ruleset; owner limit refused

### Implementation for User Story 1

- [ ] T017 [P] [US1] Create services/rulesets/manage.go (new): create, update and delete for organization and repository rulesets. Validation: name unique per scope (`data-model.md` `Ruleset.name`), scope exclusivity (`Ruleset.owner_id`, `Ruleset.repo_id`), organization default mode `evaluate` (`Ruleset.mode`), repository targets only on organization rulesets and at least one ref target (`Ruleset target.kind`), refuse at the owner limit from T001 (FR-041), refuse repository-admin changes that weaken or disable inherited rulesets, and repository rulesets only add rules (FR-007)
- [ ] T018 [P] [US1] Create services/rulesets/rules_refs.go (new): evaluate `restrict_deletion`, `block_force_push`, and `restrict_creation` (only bypass actors may create matching refs) on every ref update. Constrained field: `data-model.md` `Rule.type`
- [ ] T019 [US1] Create routers/api/v1/org/rulesets.go (new): `/orgs/{org}/rulesets` list and create, and get, update and delete by id, with the permissions in contracts/rest-api.md. Register the routes in routers/api/v1/api.go
- [ ] T020 [US1] Create routers/api/v1/repo/rulesets.go (new): `/repos/{owner}/{repo}/rulesets` list (with inherited organization rulesets marked `inherited: true`), create (organization rulesets refused), get, update and delete. Register the routes in routers/api/v1/api.go
- [ ] T021 [US1] Create routers/web/org/rulesets.go (new) and templates/org/settings/rulesets/list.tmpl and templates/org/settings/rulesets/edit.tmpl (new): organization owners create, edit and delete rulesets, with the mode shown and Evaluate as default
- [ ] T022 [US1] Create routers/web/repo/setting/rulesets.go (new) and templates/repo/settings/rulesets/list.tmpl (new): repository admins see own and inherited rulesets, inherited ones read-only with an inherited marker. Register the routes in routers/web/web.go
- [ ] T023 [P] [US1] Create web_src/js/components/RuleEditor.vue (new), the rule and target editor used by both edit pages. Follow docs/guidelines-frontend.md
- [ ] T024 [US1] Add TestRulesetsPushRefRules in tests/integration/rulesets_push_test.go (new): Active organization ruleset rejects a force push to a matching default branch, a non-matching repository accepts the same push, and Evaluate mode records without rejecting

**Checkpoint**: User Story 1 works independently. Organization rulesets apply to matching repositories and basic ref rules are enforced.

---

## Phase 4: User Story 2 - Credentials are blocked at push time (Priority: P1)

**Goal**: Pushes that add a built-in or custom secret pattern to a targeted branch are rejected before the ref moves, with a blocked push page showing the finding.

**Independent Test**: Enable push protection on a targeted branch. Push a commit that adds a test AWS secret key. Confirm the push is rejected, the ref is unchanged, and the rejection names the ruleset, rule, file, line and the blocked push page link.

### Implementation for User Story 2

- [ ] T025 [P] [US2] Create modules/secretscan/patterns.go (new): about 40 curated patterns covering the FR-013 categories (cloud provider access keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, Slack and Stripe keys), switched on or off by the `[rulesets]` setting from T001 (research R4)
- [ ] T026 [P] [US2] Create modules/secretscan/scan.go (new): scan added lines of a diff, skip binary files and files over 1 MB and count the skips. Mask matched values as defined in `Ruleset finding.masked_value`. Constrained fields: `data-model.md` `Ruleset finding.masked_value`, `Ruleset evaluation (Rule Insights entry).skipped_files`
- [ ] T027 [US2] Add TestSecretScan in modules/secretscan/scan_test.go (new): a matching secret is found, non-matching text is accepted, masking is correct, binary and oversize files are skipped and counted
- [ ] T028 [US2] Create services/rulesets/push_protection.go (new): list new commits with `git rev-list <old>..<new>`, or `<new> --not --all` for a new ref, scan each commit's added lines only when a targeted ruleset has push protection active for the ref, and write findings with type, file, line and commit. Encrypt the full value with modules/secret. Constrained field: `data-model.md` `Ruleset finding.full_value_encrypted`
- [ ] T029 [US2] Extend services/rulesets/manage.go: refuse save when a push protection custom pattern does not compile. Constrained field: `data-model.md` `Rule.params`
- [ ] T030 [US2] Extend the rejection in routers/private/hook_pre_receive.go with the ruleset name, rule, file, line, commit, masked value and the absolute blocked push link, per contracts/push-and-external-check.md §1. The bypass hint is not shown yet (see T045)
- [ ] T031 [US2] Create routers/web/repo/rules_insights.go (new) with the blocked push page `/{owner}/{repo}/rules/blocked/{id}`: full value and secret type only to the pusher, masked for everyone else including anonymous visitors. Register the route in routers/web/web.go
- [ ] T032 [US2] Create templates/repo/rules/blocked_push.tmpl (new) for the blocked push page (FR-037, FR-015)
- [ ] T033 [US2] Add TestRulesetsPushSecrets in tests/integration/rulesets_push_test.go: AWS key push rejected with the ref unchanged and the message complete; benign push accepted; secret on a non-targeted branch accepted; add then remove in one push rejected; full value visible only to the pusher

**Checkpoint**: User Story 2 works independently. Secrets are blocked before the ref moves and the blocked push page is available.

---

## Phase 5: User Story 3 - Signed commits are recognized regardless of git email (Priority: P1)

**Goal**: Require verified signatures recognizes commits by their registered signing key, not by their author or committer email.

**Independent Test**: Register a signing key on an account. Push a commit signed with it whose author email is not on the account to a branch with the signature rule active. Confirm acceptance and that Rule Insights records the commit as verified with author and committer.

### Tests for User Story 3

- [ ] T034 [P] [US3] Add TestVerifyByKey in services/asymkey/commit_by_key_test.go (new): email mismatch is accepted, unregistered key is rejected, removed key is rejected, instance signing key is accepted

### Implementation for User Story 3

- [ ] T035 [US3] Create services/asymkey/commit_by_key.go (new): key-first verifier for GPG (key ID or fingerprint) and SSH (fingerprint) that finds the key among keys registered on the instance, verifies the signature and returns the key owner. Commit author and committer emails are not used. Do not change the display path in services/asymkey/commit.go (research R5)
- [ ] T036 [US3] Create services/rulesets/signatures.go (new) for `require_verified_signatures`: each new commit must carry a signature from a registered key or the instance key, an unsigned commit is rejected and named, and the verified commit with its author and committer is recorded in per-rule results. Constrained field: `data-model.md` `Rule.type`
- [ ] T037 [US3] Extend TestRulesetsPushSignatures in tests/integration/rulesets_push_test.go: registered key with a different email accepted, unsigned rejected and named, unregistered key rejected, web editor commit signed by the instance key accepted

**Checkpoint**: User Story 3 works independently. Signed commits are recognized by key.

---

## Phase 6: User Story 4 - Contributor requests a one-off bypass that a reviewer team decides (Priority: P2)

**Goal**: Bypass actors skip a ruleset. A rejected pusher can request a bypass with a reason. Reviewers approve or deny. Approval grants 24 hours on that branch and ruleset.

**Independent Test**: With a ruleset naming a reviewer team, push a fixture containing a secret and get rejected. Submit a bypass request with a reason. Approve it. Rebase and push again. Confirm acceptance and that Rule Insights records `bypassed` with the request number.

### Tests for User Story 4

- [ ] T038 [P] [US4] Add TestRulesetBypassWindow in services/rulesets/bypass_test.go (new): the 24-hour approval window, the 7-day pending expiry, and a branch other than the approved one is not exempt
- [ ] T039 [US4] Add TestAPIRulesetsBypassRequests in tests/integration/api_rulesets_test.go: requester approving their own request gets 403, a second decision gets 409 with the existing decision, a denied request keeps rejecting
- [ ] T040 [US4] Extend TestRulesetsPushBypassRequest in tests/integration/rulesets_push_test.go: request with reason, reviewer notified, approval, rebased push accepted and recorded `bypassed` with request number, other branch rejected

### Implementation for User Story 4

- [ ] T041 [P] [US4] Create services/rulesets/bypass.go (new): match user, team (organization rulesets only), repository Admin role, deploy key and deploy token bypass actors. A match skips every rule of that ruleset and records `bypassed` (FR-016, FR-017). Refuse team actors on repository rulesets in services/rulesets/manage.go. Constrained fields: `data-model.md` `Bypass actor.actor_type`, `Bypass actor.actor_id`
- [ ] T042 [US4] Create services/rulesets/bypass_request.go (new): create a request only for the pusher of the blocked evaluation, with a required reason, status `pending` and a 7-day expiry. Approve or deny only by a reviewer team member who is not the requester, with the first decision final. An approval sets `approved_until` to decision time plus 24 hours, is tied to requester, repository, ruleset and branch and not to commits (FR-021 to FR-024). Constrained fields: `data-model.md` `Bypass request.status`, `Bypass request.decided_by`, `Bypass request.approved_until`, `Bypass reviewer team`
- [ ] T043 [US4] Extend services/rulesets/evaluate.go: a live approved request for the requester, repository, ruleset and branch passes the ruleset and records `bypassed` with `bypass_request_id`. Constrained fields: `data-model.md` `Ruleset evaluation (Rule Insights entry).bypass_request_id`, `Bypass request.approved_until`
- [ ] T044 [US4] Create services/cron/tasks_rulesets.go (new): a cron task moving pending requests past `expires_unix` to `expired` (FR-023). Constrained field: `data-model.md` `Bypass request.expires_unix`. Also close pending requests when their ruleset is deleted or the repository leaves its targets (the `closed` state)
- [ ] T045 [US4] Create services/rulesets/notify.go (new): on request submission notify every reviewer team member in the app (services/notify) and by email (services/mailer) with repository, branch, blocking rule, finding and reason (FR-020). Create the email template templates/mail/rulesets/request.tmpl (new). Show the bypass hint on the rejection only when a reviewer team is set (contracts §1)
- [ ] T046 [US4] Extend routers/private/hook_pre_receive.go: read the `ruleset-bypass=<reason>` push option from GitPushOptions and file a request for the blocking ruleset and ref. The push is still rejected (contracts §2)
- [ ] T047 [US4] Extend routers/api/v1/repo/rulesets.go with `/repos/{owner}/{repo}/rules/bypass_requests` POST and GET, and `{id}/approve` and `{id}/deny` POST, with 403 and 409 errors per contracts/rest-api.md
- [ ] T048 [US4] Extend routers/web/repo/rules_insights.go and templates/repo/rules/blocked_push.tmpl with the bypass request form (pusher only, never anonymous), the request status and decision, and approve or deny for reviewers (FR-037)

**Checkpoint**: User Story 4 works independently. Bypass requests are decided and the approval window applies.

---

## Phase 7: User Story 5 - Release automation keeps working without pull requests (Priority: P2)

**Goal**: A workflow pushing with the automatic token passes when Gitea Actions is in the bypass list. Require pull request blocks direct pushes but allows merges.

**Independent Test**: Configure a ruleset requiring pull requests on the default branch, with Gitea Actions in the bypass list. Run a workflow that pushes to the default branch with the automatic token. Confirm success and that the entry shows bypassed by Gitea Actions. Remove Gitea Actions and confirm rejection.

### Tests for User Story 5

- [ ] T049 [US5] Add TestRulesetsPushReleaseAutomation in tests/integration/rulesets_push_test.go: workflow push accepted with Gitea Actions listed and rejected without it, a maintainer not on the list is rules-bound, and a maintainer version tag push is accepted when the tag rules allow it

### Implementation for User Story 5

- [ ] T050 [P] [US5] Extend services/rulesets/bypass.go: a `gitea_actions` bypass actor matches only when the pusher is `user_model.ActionsUserID` (FR-018), and the bypass is recorded with the Gitea Actions label in per-rule results. Constrained field: `data-model.md` `Bypass actor.actor_type`
- [ ] T051 [P] [US5] Create services/rulesets/rules_pull_request.go (new): `require_pull_request` rejects direct pushes to matching branches and allows a change only through a merged pull request with the configured approvals (FR-010). Constrained field: `data-model.md` `Rule.params`
- [ ] T052 [US5] Extend services/pull/merge.go so merge pushes are identified to the hook and allowed by the pull request rule (depends on T015)

**Checkpoint**: User Story 5 works independently. Release automation is bypassed through Gitea Actions only.

---

## Phase 8: User Story 6 - Repository admin wires an external check into required status checks (Priority: P2)

**Goal**: Repository admins add external checks with a URL and a secret. Gitea calls them on push and PR updates and records `ruleset/<name>` statuses. Required status checks gate merge.

**Independent Test**: Start a test service on a private address that returns `success`. Add it as an external check, run Test connection and require it in a ruleset. Open a PR and confirm the check is recorded and blocks merge until success. Make the service return HTTP 500 and confirm `failure` with the first 1 KB of the response.

### Tests for User Story 6

- [ ] T053 [P] [US6] Add TestRulesetExternalCheckResult in services/rulesets/external_check_job_test.go (new): 2xx with body `success` is success, other 2xx bodies and non-2xx are failure, unreadable bodies are failure, more than 5 redirects is failure
- [ ] T054 [US6] Add TestRulesetsExternalCheck in tests/integration/rulesets_external_check_test.go (new): a local test service returning `success` gives a status and allows merge, a 500 gives `failure` with 1 KB of details, an unreachable service is retried 3 times then failed, and Test connection writes no status

### Implementation for User Story 6

- [ ] T055 [P] [US6] Add NewRulesetCheckPolicy() in modules/egress/policies.go: no `WithLocalNeedsIPAllow()` so private and internal addresses are reachable, the standard proxy is kept, up to 5 redirects are followed (FR-028, research R9)
- [ ] T056 [P] [US6] Move the HMAC-SHA256 signing helper out of services/webhook/deliver.go into a new shared package modules/signing/hmac.go (research R8). Webhook delivery keeps its behavior
- [ ] T057 [US6] Create services/rulesets/external_check.go (new): add, list and remove external checks per repository. Name is unique per repository and a valid status context segment, URL is HTTP or HTTPS, timeout defaults to the `[rulesets]` setting, and the secret is encrypted with modules/secret and never returned (FR-025). Constrained fields: `data-model.md` `External check.name`, `External check.url`, `External check.timeout_seconds`, `External check.secret_encrypted`
- [ ] T058 [US6] Create services/rulesets/external_check_job.go (new): queue job that POSTs the request in contracts/push-and-external-check.md §3, signed with the shared helper from T056. It retries connection errors and 5xx up to 3 times with increasing delays, maps the response per contracts §4, and writes commit status `ruleset/<name>` through services/repository/commitstatus. Test connection makes one call, returns the status and first 4 KB of the body, and writes no status (FR-031)
- [ ] T059 [US6] Extend routers/private/hook_post_receive.go to queue external checks after an accepted push to a targeted ref, and queue them on pull request head updates (services/pull/)
- [ ] T060 [US6] Create services/rulesets/rules_status.go (new) for `require_status_checks`: each named commit status and each `ruleset/<name>` external check must be `success` on the head commit before merge (FR-011). Organization rulesets may require any external check in their target repositories. Constrained field: `data-model.md` `Rule.params`
- [ ] T061 [US6] Extend services/pull/merge.go to call the required status check rule on merge preview (depends on T052)
- [ ] T062 [US6] Create routers/api/v1/repo/external_checks.go (new): `/repos/{owner}/{repo}/external_checks` list (secret never returned), create, delete by `{name}`, and `{name}/test` POST, per contracts/rest-api.md. Register the routes in routers/api/v1/api.go
- [ ] T063 [US6] Extend routers/web/repo/setting/rulesets.go and create templates/repo/settings/rulesets/external_checks.tmpl (new) with the external check list, the add form and a Test connection action

**Checkpoint**: User Story 6 works independently. External checks run and gate merge.

---

## Phase 9: User Story 7 - Team reviews every evaluation in Rule Insights (Priority: P3)

**Goal**: Rule Insights for each repository and the organization, filterable by ruleset, actor, outcome and branch, with the 180-day retention.

**Independent Test**: Produce one pass, one fail, one bypassed and one evaluate-fail evaluation in a repository. Open Rule Insights and confirm all four appear. Filter by outcome. Open the organization view and confirm the same records with the repository name.

### Tests for User Story 7

- [ ] T064 [US7] Add TestAPIRulesetInsights in tests/integration/api_rulesets_test.go: four outcomes appear, the outcome filter keeps only matches, the organization view adds `repo`, anonymous read works on a public repository, and entries older than retention are hidden

### Implementation for User Story 7

- [ ] T065 [US7] Create services/rulesets/insights_query.go (new): list and filter by ruleset, actor, outcome and branch, with pagination, retention filtering on `created_unix`, organization-wide listing across the owner's repositories, and bypass requests with status and decision (FR-033 to FR-035). Constrained fields: `data-model.md` `Ruleset evaluation (Rule Insights entry).outcome`, `Ruleset evaluation (Rule Insights entry).created_unix`
- [ ] T066 [US7] Extend routers/api/v1/repo/rulesets.go with `/repos/{owner}/{repo}/rules/insights` list and `{id}` get, readable anonymously on public repositories, with findings masked (FR-034)
- [ ] T067 [US7] Extend routers/api/v1/org/rulesets.go with `/orgs/{org}/rules/insights` for organization members, with the same filters and the `repo` field
- [ ] T068 [US7] Extend routers/web/repo/rules_insights.go and create templates/repo/rules/insights.tmpl (new): the repository Rule Insights page with filters, the skipped-files note, the bypassed by Gitea Actions label and masked values
- [ ] T069 [US7] Extend routers/web/org/rulesets.go and create templates/org/settings/rulesets/insights.tmpl (new): the organization-wide view with a repository column and filters
- [ ] T070 [US7] Extend services/cron/tasks_rulesets.go with a task that deletes Rule Insights entries older than the retention setting (FR-035). Constrained field: `data-model.md` `Ruleset evaluation (Rule Insights entry).created_unix`

**Checkpoint**: User Story 7 works independently. Insights are visible per repository and organization, with filters and retention.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Audit, API parity, Swagger, performance, e2e and documentation across stories

- [ ] T071 [P] Add ruleset, bypass decision and external check event types in services/audit/event.go and emit them from services/rulesets/manage.go, services/rulesets/bypass_request.go and services/rulesets/external_check.go when audit is enabled. Never write secret values to the audit log (FR-039)
- [ ] T072 Compare the web actions in routers/web/repo/setting/rulesets.go, routers/web/repo/rules_insights.go and routers/web/org/rulesets.go with the API routes in routers/api/v1/repo/rulesets.go, routers/api/v1/org/rulesets.go and routers/api/v1/repo/external_checks.go, and add any missing route (FR-038)
- [ ] T073 Run `make generate-swagger` after the routes in routers/api/v1/api.go change and commit the generated output
- [ ] T074 [P] Add BenchmarkSecretScan in modules/secretscan/scan_test.go checking a 1,000-commit push scan under 10 s (plan performance goals)
- [ ] T075 [P] Add new UI strings to options/locale/locale_en-US.json only, and add the Gitea Actions bypass warning to the bypass list help in templates/org/settings/rulesets/edit.tmpl and templates/repo/settings/rulesets/list.tmpl (spec Assumptions)
- [ ] T076 [P] Create tests/e2e/rulesets.test.ts (new): one UI flow (create an organization ruleset, see it inherited, see it in Insights). Keep under 4 s with semantic locators
- [ ] T077 Walk through quickstart.md scenarios 1 to 8 on a local build and fix any gap found
- [ ] T078 Run `make fmt`, then `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-md` on the changed files. Confirm new .go files carry the current year in their copyright header. Run `make tidy` only if go.mod changed (no new Go dependency is planned)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup, BLOCKS all user stories
- **User Stories (Phase 3 to 9)**: Depend on Foundational. US1 is the MVP. US2 and US3 are also P1 and should land before release
- **Polish (Phase N)**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories
- **US2 (P1)**: Starts after Foundational. Uses the rule plumbing from US1 (T014, T017)
- **US3 (P1)**: Starts after Foundational. Independent of US1 and US2 except the shared pre-receive wiring
- **US4 (P2)**: Needs the findings and blocked push page from US2
- **US5 (P2)**: Needs the bypass actor work in US4 (T041) and the merge work from T015
- **US6 (P2)**: Needs the rulesets from US1. Its required-check rule reuses the merge path from US5 (T052)
- **US7 (P3)**: Needs the evaluations written by Foundational and the findings from US2

### Within Each User Story

- Tests are written with the story and should fail before implementation
- Models before services, services before routers, routers before templates
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002 runs alongside T001 (it documents the keys T001 defines)
- Foundational: T005 to T009 touch different files and can run together
- US1: T017, T018 and T023 run in parallel
- US2: T025 and T026 run in parallel
- US6: T055 and T056 run in parallel with T053
- Polish: T071, T074, T075 and T076 run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch independent US1 implementation together:
Task: "Create services/rulesets/manage.go (T017)"
Task: "Create services/rulesets/rules_refs.go (T018)"
Task: "Create web_src/js/components/RuleEditor.vue (T023)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test User Story 1 independently
5. Continue with US2 and US3 before any release, since they are P1

### Incremental Delivery

1. Setup + Foundational: evaluator runs and records evaluations
2. US1: organization rulesets and basic ref rules (MVP)
3. US2 and US3: push protection and signed commits (P1 complete)
4. US4 and US5: bypass and release automation (P2)
5. US6: external checks and required status checks (P2)
6. US7 and Polish: Insights views, audit, parity, Swagger, e2e

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Each story has an independent test in its phase header
- Verify tests fail before implementing
- Commit after each task or logical group

## Planning Decisions Recorded During Task Generation

- **Tests included**: the plan names test files and quickstart.md lists automated checks, so tests are kept small and sit in the story they verify.
- **Insights recording in Foundational**: the plan's phase 2 needs evaluations written for every P1 story. Insights views and retention stay in US7 (P3).
- **`require_status_checks` in US6**: the plan groups it with external checks and merge gating, so it lands with those.
- **HMAC helper location**: `modules/signing/hmac.go` (new). The research only says "a shared location".
- **Expiry and retention cron**: both in `services/cron/tasks_rulesets.go` (new), following the existing `services/cron/tasks_*.go` pattern.
- **Cheat sheet**: `docs/development.md` points to the external docs site, so only `custom/conf/app.example.ini` changes in this repository.
- **Migration file**: `modelmigration/v30/v370.go`, registered as migration 370.
- **Open items not turned into tasks**: the security review of the `EGRESS_MODE` default (plan Open Items) and whether a key registered to one account may sign another user's commits (plan Open Items) need a human decision before release.
