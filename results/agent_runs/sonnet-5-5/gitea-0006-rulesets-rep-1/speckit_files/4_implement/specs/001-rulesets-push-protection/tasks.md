---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not explicitly requested by the spec, but plan.md and quickstart.md commit to a minimal test set and AGENTS.md requires tests for new behavior. Tests are therefore kept few and fast: unit tests where logic is isolated, one integration test file per story, one e2e file for the main UI flows.

**Organization**: Tasks are grouped by user story. Before writing code read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (migrations, config).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7); none for Setup, Foundational and Polish
- Field citations of the form `data-model.md Entity.field` point to the canonical constraint; do not restate it in code comments

## Path Conventions

Gitea layering `modules → models → services → routers`. Paths are repository-root relative, per plan.md "Source Code".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, DTOs and scaffolding that every story uses

- [X] T001 [P] Add `[ruleset]` settings (`ENABLED`, `BUILTIN_SECRET_PATTERNS`, `EXTERNAL_CHECK_TIMEOUT` default 10s, `INSIGHTS_RETENTION` default 180 days, `MAX_PER_OWNER` default 75) in `modules/setting/ruleset.go`, load it from the settings init, and document the keys in `custom/conf/app.example.ini` (FR-006, FR-022, FR-026, FR-029)
- [X] T002 [P] Add API structs for rulesets, rules, targets, bypass actors/reviewers, insights items, bypass requests, decisions and external checks (secret write-only) in `modules/structs/ruleset.go` per `contracts/rest-api.md`; Insights structs carry only masked matches (FR-025)
- [X] T003 [P] Add the English locale strings (settings pages, rejection/blocked-push/bypass pages, notification and mail texts, validation errors) to `options/locale/locale_en-US.json` only; extend as later tasks need more keys
- [X] T004 [P] Add the audit actions for ruleset create/update/delete, bypass request approve/deny and external check add/remove in `models/audit/action.go` (FR-031)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, targeting and the evaluation skeleton wired into pre-receive. No story can start before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create `models/ruleset/ruleset.go` with `Ruleset` and the `Rule` JSON types per data-model.md, registering tables with `db.RegisterModel`; validation cites `data-model.md Ruleset.name`, `data-model.md Ruleset.enforcement`, `data-model.md Ruleset.rules` and the Rule parameter limits (`approvals`, `custom_patterns` count/length) as the canonical constraints; add the per-owner count check against `setting.Ruleset.MaxPerOwner` (FR-001, FR-006)
- [X] T006 [P] Create `models/ruleset/target.go` with `RulesetTarget` (`data-model.md RulesetTarget.kind`, `RulesetTarget.pattern`, include/exclude, ref type branch/tag) and the glob matcher using `modules/glob` with `~DEFAULT_BRANCH`/`~ALL` sentinels, exclude beating include (FR-002; research R4)
- [X] T007 [P] Create `models/ruleset/bypass.go` with `RulesetBypassActor` (`data-model.md RulesetBypassActor.kind`, `RulesetBypassActor.ref_id`; team only for org rulesets) and `RulesetBypassReviewer` (`data-model.md RulesetBypassReviewer.team_id`, `RulesetBypassReviewer.user_id`, unique tuple) (FR-013, FR-014)
- [X] T008 [P] Create `models/ruleset/evaluation.go` with `Evaluation` (`data-model.md Evaluation.outcome`, `Evaluation.details`, `Evaluation.created_unix` indexed) and the `Finding` struct (`data-model.md Finding.masked_match`) (FR-023)
- [X] T009 [P] Create `models/ruleset/bypass_request.go` with `BypassRequest` (`data-model.md BypassRequest.status`, `BypassRequest.reason`, `BypassRequest.valid_until_unix`) (FR-014–FR-017)
- [X] T010 [P] Create `models/ruleset/blocked_push.go` with `ruleset_blocked_push` (`data-model.md Finding` blocked-push record: `pusher_id`, `evaluation_id`, raw findings, `expires_unix`) (FR-025)
- [X] T011 [P] Create `models/ruleset/external_check.go` with `ExternalCheck` (`data-model.md ExternalCheck.name` unique per repo, `ExternalCheck.url`, `ExternalCheck.secret_encrypted`) (FR-018)
- [X] T012 Add model queries in `models/ruleset/` (list rulesets for a repo incl. owner's org rulesets in one query per owner, load children, create/update/delete with child cleanup and closing pending requests, list evaluations/requests with filters and pagination) (depends on T005–T011)
- [X] T013 Add migration `modelmigration/v1_27/v343.go` syncing all new `models/ruleset` structs and register it in the migration list, plus `modelmigration/v1_27/v343_test.go` following `docs/testing.md` migration tests (depends on T005–T011)
- [X] T014 [P] Add unit tests for the target matcher and ruleset validation in `models/ruleset/ruleset_test.go` (depends on T005, T006)
- [X] T015 Extend `HookOptions` in `modules/private/hook.go` with actor kind (`user`/`deploy_key`/`actions`) and the push-option bypass reason; first verify what `routers/private/serv.go` and `UserExtDoerData` already carry and add only what is missing (research R2; FR-013)
- [X] T016 Create the `services/ruleset` evaluator skeleton in `services/ruleset/evaluate.go`: `Evaluate(ctx, EvalInput) (*Result, error)` that loads applicable rulesets, matches targets at push time, computes the shared new-commit list once (`rev-list <new> --not --all` for new refs, `old..new` for updates, mirroring `routers/private/hook_verification.go`), runs rule implementations, honors Active/Evaluate/Disabled, fails closed for Active and ignores errors for Evaluate-only (research R1, R5, R11; FR-003, FR-005)
- [X] T017 Add the rule interface and a result/detail model (rule name, status, failing commit/check/findings) in `services/ruleset/rule.go`, and the bypass resolver for actors (user, team, repo admin role, deploy key, actions) in `services/ruleset/bypass.go` (depends on T012, T015)
- [X] T018 Wire the evaluator into `routers/private/hook_pre_receive.go` before the branch-protection early return for unprotected refs, covering branches, tags, creations, deletions and PR-merge updates, and print rejections per `contracts/git-hook-output.md`; skip everything when `[ruleset] ENABLED=false` (research R1; FR-003, FR-012) (depends on T016, T017)
- [X] T019 Add Insights recording in `services/ruleset/insights.go` (write after the decision; mandatory for Active — failure rejects, best-effort otherwise; masked findings only) (research R11; FR-023, FR-025) (depends on T012, T016)
- [X] T020 [P] Add Prometheus counters for evaluations by outcome in `modules/metrics/` and a `services/ruleset/metrics.go` helper; the other counters are added by their stories (FR-030)

**Checkpoint**: Foundation ready — rulesets can be stored, matched and evaluated with no rules implemented yet.

---

## Phase 3: User Story 1 - Organization owner defines one policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: Org and repo rulesets with targeting, deletion/creation/force-push and require-PR rules, enforced alongside branch protection, inherited read-only in repositories.

**Independent Test**: Org ruleset on `*` except `sandbox-*` with block force push + require PR: direct and force pushes to `main` rejected in a targeted repo, accepted in `sandbox-*`; repo admin cannot edit/disable the inherited ruleset.

### Tests for User Story 1

- [X] T021 [P] [US1] Unit tests for restrict-deletions, restrict-creations, block-force-push and require-PR rule logic in `services/ruleset/rules_test.go`
- [X] T022 [P] [US1] Integration test covering acceptance scenarios 1–7 (reject, excluded repo, branch protection + ruleset both required, Evaluate records only, Disabled no effect, read-only inheritance, default Evaluate) in `tests/integration/ruleset_basic_test.go`

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement *Restrict deletions*, *Block force pushes* (merge-base/ancestor check) and *Restrict creations* in `services/ruleset/rules.go` (FR-007)
- [X] T024 [P] [US1] Implement *Require a pull request* (direct pushes rejected; satisfied only via a merged PR with `approvals` from `data-model.md Rule.require_pull_request.approvals`) in `services/ruleset/rule_pullrequest.go`, and mark merges as ruleset-satisfied through `HookOptions.PullRequestID` handling in `routers/private/hook_pre_receive.go` (FR-008)
- [X] T025 [US1] Ensure web-editor commits, contents-API commits and PR merges pass through the evaluator with correct actor/context in `services/repository/files/` and `services/pull/merge.go` (verify they go through pre-receive; add only what is missing) (SC-002)
- [X] T026 [P] [US1] Implement org ruleset REST endpoints (list/create/get/patch/delete; default enforcement Evaluate per `data-model.md Ruleset.enforcement`) in `routers/api/v1/org/ruleset.go`, register routes in `routers/api/v1/api.go`, and add swagger annotations (FR-001, FR-005, FR-028)
- [X] T027 [P] [US1] Implement repo ruleset REST endpoints (list with `inherited` flag, create/patch/delete; inherited refused with 403; repo rulesets cannot reference teams or exceed the owner limit) in `routers/api/v1/repo/ruleset.go` and register routes (FR-004, FR-028)
- [X] T028 [US1] Run `make generate-swagger` and commit the updated swagger spec (depends on T026, T027)
- [X] T029 [P] [US1] Add org settings pages (list, create/edit form for targets, rules, enforcement, delete) in `routers/web/org/setting/ruleset.go`, `templates/org/settings/ruleset.tmpl`, `templates/org/settings/ruleset_edit.tmpl`, and `web_src/js/features/ruleset-form.ts` for dynamic target/rule rows; register routes and the settings nav entry (FR-001, FR-002)
- [X] T030 [P] [US1] Add repo settings pages with inherited rulesets rendered read-only and repo rulesets editable in `routers/web/repo/setting/ruleset.go`, `templates/repo/settings/ruleset.tmpl`, `templates/repo/settings/ruleset_edit.tmpl`; hide all entry points when the feature is disabled (FR-004, FR-027, FR-029)
- [X] T031 [US1] Record audit events for ruleset create/update/delete in the web and API handlers via `audit.Record` using the T004 actions (FR-031)
- [ ] T032 [US1] Add Playwright e2e covering create org ruleset, default Evaluate, switch to Active, and read-only view as repo admin in `tests/e2e/ruleset.test.ts` (spec written; not run, no Playwright browsers available)

**Checkpoint**: US1 complete — rulesets are manageable and enforced; this is the MVP.

---

## Phase 4: User Story 2 - Pushes containing credentials are blocked (Priority: P1)

**Goal**: Push protection scanning of added lines with a blocked-push page.

**Independent Test**: Push `AWS_SECRET_ACCESS_KEY=<test value>` in `deploy/env.sh` on a targeted branch; verify rejection output and blocked-push page.

### Tests for User Story 2

- [X] T033 [P] [US2] Unit tests for each built-in pattern (positive/negative), masking, 1 MB/binary skipping and added-lines-only in `modules/secretscan/scanner_test.go`
- [X] T034 [P] [US2] Integration test for acceptance scenarios 1–6 (blocked output with link, page contents for pusher, old history/removed lines accepted, binary/large skipped, custom pattern, only new commits scanned on new branch) in `tests/integration/ruleset_pushprotection_test.go`

### Implementation for User Story 2

- [X] T035 [P] [US2] Create `modules/secretscan/patterns.go` with the ~40 most common built-in patterns (cloud keys, Gitea/GitHub/GitLab tokens, npm/PyPI, private key blocks, Slack/Stripe) compiled once, each with a type id (FR-011; research R9)
- [X] T036 [P] [US2] Create `modules/secretscan/scanner.go` scanning added lines only of text files ≤1 MB with masking of matches and custom pattern support (RE2) (FR-011, FR-025)
- [X] T037 [US2] Validate custom patterns at ruleset save (count/length/RE2 per the `data-model.md Rule.push_protection.custom_patterns` constraint) in `models/ruleset/ruleset.go` and surface errors in API and web handlers (depends on T036)
- [X] T038 [US2] Implement the *Push protection* rule in `services/ruleset/rule_pushprotection.go`: produce the added-lines diff for the shared new-commit list, run the scanner, honor `[ruleset] BUILTIN_SECRET_PATTERNS`, store masked findings in the Evaluation and raw values in `ruleset_blocked_push` with a 24 h TTL (FR-011, FR-025) (depends on T035, T036, T019)
- [X] T039 [US2] Print ruleset, rule, file, line and blocked-push link in the rejection output in `routers/private/hook_pre_receive.go` per `contracts/git-hook-output.md` (FR-012)
- [X] T040 [P] [US2] Add the blocked-push page (unmasked values only for the pusher `pusher_id`, 403/404 for others) in `routers/web/repo/ruleset_blocked.go`, `templates/repo/ruleset/blocked.tmpl`, with rotation guidance text (FR-025)
- [X] T041 [P] [US2] Add the push-protection secret-type metric (blocks by secret type) in `services/ruleset/metrics.go` (FR-030)

**Checkpoint**: US1 + US2 work independently; both P1 stories are shippable.

---

## Phase 5: User Story 3 - Contributor requests and receives a one-off bypass (Priority: P2)

**Goal**: Bypass requests with reviewer notification, first-decision-wins approval and a 24 h window.

**Independent Test**: Trigger a block, request, approve as reviewer, rebase and push within 24 h (accepted, recorded as bypassed by request), reject after expiry.

### Tests for User Story 3

- [X] T042 [P] [US3] Unit tests for request state transitions (conditional update, first wins, self-decision refused, 7-day expiry, 24 h window per branch/ruleset/requester) in `services/ruleset/bypass_request_test.go`
- [X] T043 [P] [US3] Integration test for acceptance scenarios 1–10 including push option `ruleset.bypass-reason` in `tests/integration/ruleset_bypass_request_test.go`

### Implementation for User Story 3

- [X] T044 [US3] Implement request service in `services/ruleset/bypass_request.go`: create (only the rejected pusher, only when reviewers exist; finding summary masked), decide by `UPDATE … WHERE id=? AND status='pending'` with affected-rows check, refuse requester-as-reviewer, lazy expiry plus close-on-ruleset-delete/retarget (research R10; FR-014–FR-017)
- [X] T045 [US3] Extend the bypass resolver so an approved, unexpired request skips that ruleset for that requester and branch, records the request id on the Evaluation, and prints the bypass line per `contracts/git-hook-output.md` in `services/ruleset/bypass.go` and `routers/private/hook_pre_receive.go` (FR-016)
- [X] T046 [US3] Handle the `ruleset.bypass-reason` push option in `routers/private/hook_pre_receive.go`/`hook_post_receive.go`: create the request on rejection and print its URL; ignore if no reviewers or no rejection (FR-014)
- [X] T047 [P] [US3] Notify reviewers in-app via `services/notify` and by email via `services/mailer` (repository, branch, blocking rule, finding, reason; in-app only without email) in `services/ruleset/notification.go` and a mail template `templates/mail/ruleset/bypass_request.tmpl`; notify the requester on decision (FR-015)
- [X] T048 [P] [US3] Add bypass request web pages (new from blocked push, view, approve/deny with comment) in `routers/web/repo/ruleset_bypass.go`, `templates/repo/ruleset/bypass_new.tmpl`, `templates/repo/ruleset/bypass_view.tmpl`, readable by anyone with repo read access (FR-014, FR-015, FR-027)
- [X] T049 [P] [US3] Add bypass request REST endpoints (list with filters, create, decision with 409/403 semantics) in `routers/api/v1/repo/ruleset_bypass.go`, register routes, and re-run `make generate-swagger` (FR-028)
- [X] T050 [P] [US3] Add bypass-reviewer selection to the org and repo ruleset forms/handlers (teams for org, repo admins/owner for repo) in `routers/web/org/setting/ruleset.go`, `routers/web/repo/setting/ruleset.go` and templates (FR-001)
- [X] T051 [US3] Add the bypass-request status counter and median time-to-decision metric in `services/ruleset/metrics.go`, and audit approve/deny via `audit.Record` (FR-030, FR-031)
- [X] T052 [US3] Add the cron task expiring pending requests after 7 days in `services/ruleset/cron.go` and register it in `services/cron/tasks_basic.go` (FR-017)

**Checkpoint**: US3 works on top of US1/US2.

---

## Phase 6: User Story 4 - Verified signatures regardless of git email (Priority: P2)

**Goal**: Signature rule matching by registered key, not commit email.

**Independent Test**: Commits signed with a registered key but a different email are accepted; unsigned or unregistered-key commits rejected naming the commit.

### Tests for User Story 4

- [X] T053 [P] [US4] Integration test for acceptance scenarios 1–4 (GPG and SSH signed with mismatched email accepted, unsigned rejected, removed/unregistered key fails, Insights lists key owner/author/committer) in `tests/integration/ruleset_signatures_test.go`

### Implementation for User Story 4

- [X] T054 [US4] Implement *Require verified signatures* in `services/ruleset/rule_signatures.go` using lower-level `models/asymkey` primitives (GPG and SSH) accepting any registered key or the instance signing key without the email match, and recording signing-key owner, author and committer in the Evaluation details; leave `RequireSignedCommits` behavior unchanged (research R6; FR-010, FR-023)
- [X] T055 [US4] Add the rule's option to the ruleset forms and API validation (`require_verified_signatures`) in `routers/web/org/setting/ruleset.go`, `routers/web/repo/setting/ruleset.go`, templates and `routers/api/v1/*/ruleset.go` (FR-010)

**Checkpoint**: US4 independently verifiable.

---

## Phase 7: User Story 5 - Release automation keeps working (Priority: P2)

**Goal**: Bypass actors (users, teams, Admin role, deploy key, Gitea Actions) skip a ruleset and are recorded.

**Independent Test**: Require-PR ruleset with Gitea Actions on the bypass list: workflow push to `main` accepted and shown as bypassed; removing it causes rejection.

### Tests for User Story 5

- [X] T056 [P] [US5] Integration test for acceptance scenarios 1–4 (Actions token, listed user pushing and merging a PR, unlisted admin not bypassed, team on org ruleset only) in `tests/integration/ruleset_bypass_actor_test.go`

### Implementation for User Story 5

- [X] T057 [US5] Complete the actor resolver in `services/ruleset/bypass.go` for user, team membership (live, so removal is immediate), `repo_admin_role` only when listed, deploy key and Actions, evaluated per ruleset (only the bypassed ruleset's rules are skipped), and record `bypassed` Evaluations with the actor reason (FR-013)
- [X] T058 [US5] Ensure PR merges by bypass users are evaluated with the merging user as actor in `services/pull/merge.go` and `routers/private/hook_pre_receive.go` (FR-013)
- [X] T059 [P] [US5] Add bypass actor selection (users, teams on org only, Admin role, deploy keys/tokens, Gitea Actions) to the ruleset forms, handlers and API validation (`data-model.md RulesetBypassActor.kind`) in `routers/web/org/setting/ruleset.go`, `routers/web/repo/setting/ruleset.go`, `routers/api/v1/*/ruleset.go` and templates (FR-001, FR-013)

**Checkpoint**: US5 independently verifiable.

---

## Phase 8: User Story 6 - Repository admin adds external checks (Priority: P3)

**Goal**: Signed, asynchronous external checks recorded as `ruleset/<name>` commit statuses and usable as required status checks.

**Independent Test**: Register a check against a local test service, Test connection, push, verify the commit status, signature header and failure details.

### Tests for User Story 6

- [X] T060 [P] [US6] Unit tests for dispatch with `httptest` (HMAC header, state mapping, non-2xx/unparseable → failure with 1 KB body, 3 retries with backoff, 5 redirects limit) in `services/ruleset/externalcheck_test.go`
- [X] T061 [P] [US6] Integration test for acceptance scenarios 1–2 (Test connection, merge gated on success/pending/failure) in `tests/integration/ruleset_externalcheck_test.go`

### Implementation for User Story 6

- [X] T062 [US6] Add `egress.NewRulesetCheckPolicy()` in `modules/egress/` modeled on `NewWebhookPolicy()` (proxy, `EGRESS_MODE` honored, internal addresses allowed by default); first confirm the policy API supports this (research R7; FR-022)
- [X] T063 [US6] Implement the dispatcher in `services/ruleset/externalcheck.go`: signed POST per `contracts/external-check.md` (secret decrypted via `modules/secret`), timeout from settings, redirects, retries, bounded response capture, writing commit status `ruleset/<name>` and failure detail into Insights; run from a `queue` worker (research R7, R8; FR-019, FR-021)
- [X] T064 [US6] Trigger dispatch from `routers/private/hook_post_receive.go` for pushes to targeted refs and from the PR head-update path in `services/pull/`, never from pre-receive (FR-019)
- [X] T065 [US6] Implement *Require status checks* in `services/ruleset/rule_statuschecks.go` (named commit statuses and external checks must be `success`; unreachable service means not success) and gate PR merge in `services/pull/commit_status.go` (FR-009)
- [X] T066 [P] [US6] Add external check REST endpoints (list/create/delete, write-only secret, `POST …/external-checks/test` returning status and first 4 KB) in `routers/api/v1/repo/external_check.go`, register routes and re-run `make generate-swagger` (FR-018, FR-020, FR-028)
- [X] T067 [P] [US6] Add external check settings page with Test connection in `routers/web/repo/setting/external_check.go`, `templates/repo/settings/external_checks.tmpl`, and `web_src/js/features/ruleset-externalcheck.ts`; add required-check selection (contexts and external checks) to ruleset forms, offered to org owners too (FR-018, FR-020)
- [X] T068 [US6] Audit external check add/remove and add check latency/failure-rate metrics in `services/ruleset/metrics.go` (FR-030, FR-031)

**Checkpoint**: US6 independently verifiable.

---

## Phase 9: User Story 7 - Rule Insights shows every evaluation and exception (Priority: P3)

**Goal**: Filterable Insights for repositories and organizations, with retention.

**Independent Test**: Produce pass, fail, bypassed and evaluate-fail evaluations; verify details, filters, visibility and masking in repo and org views.

### Tests for User Story 7

- [X] T069 [P] [US7] Integration test for acceptance scenarios 1–5 (filters, masked findings, anonymous public view, org view limited to readable repos, retention purge) in `tests/integration/ruleset_insights_test.go`

### Implementation for User Story 7

- [X] T070 [P] [US7] Add Insights REST endpoints (repo and org, filters `ruleset`, `actor`, `outcome`, `branch`, `since`, `before`, pagination, readable repos only) in `routers/api/v1/repo/ruleset_insights.go` and `routers/api/v1/org/ruleset_insights.go`, register routes and re-run `make generate-swagger` (FR-024, FR-027, FR-028)
- [X] T071 [P] [US7] Add the repository Insights tab (evaluations with per-rule details, bypass requests with status/decision) in `routers/web/repo/ruleset_insights.go`, `templates/repo/ruleset/insights.tmpl` and the repo header nav (FR-024, FR-027)
- [X] T072 [P] [US7] Add the organization Insights view in `routers/web/org/ruleset_insights.go`, `templates/org/ruleset_insights.tmpl` (FR-024, FR-027)
- [X] T073 [US7] Implement the retention cleanup of evaluations and decided requests (plus purge of expired blocked-push records) in `services/ruleset/cron.go` using `[ruleset] INSIGHTS_RETENTION`, registered in `services/cron/tasks_basic.go` (FR-026)

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Gates and hardening across stories

- [X] T074 Hook cleanup of ruleset rows into the existing repo/org/team/user deletion paths in `services/repository/`, `services/org/`, `services/user/` (data-model.md Relationships)
- [ ] T075 [P] Verify performance goal SC-010 with a ≤100-commit push in an integration timing check in `tests/integration/ruleset_basic_test.go`; fix any extra `git` passes found
- [X] T076 [P] Verify `[ruleset] ENABLED=false` hides UI/API entry points and skips evaluation (add a case to `tests/integration/ruleset_basic_test.go`) (FR-029)
- [X] T077 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates`, `make generate-swagger` and fix all findings at the cause
- [ ] T078 Run the quickstart.md manual scenarios and automated commands, and fix gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **User Stories (Phase 3–9)**: all depend on Foundational
- **Polish (Phase 10)**: after the desired stories

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies
- **US2 (P1)**: after Foundational; independent of US1 rules, though its forms reuse the US1 ruleset pages (T037 touches the same handlers; do after T029/T030 or in the same change)
- **US3 (P2)**: needs a rejection to act on, so uses US1 and/or US2 (T044–T045 need T038/T039 for push-protection findings; works with US1 rules alone)
- **US4 (P2)**: after Foundational; form task T055 follows T029/T030
- **US5 (P2)**: after Foundational; form task T059 follows T029/T030; T057 builds on T017/T045
- **US6 (P3)**: after Foundational; T065 follows T024's rule pattern
- **US7 (P3)**: after Foundational (Insights data exist from T019); richest after other stories

### Within Each Story

- Tests alongside or before implementation; models → services → endpoints/pages; `make generate-swagger` after API changes

### Parallel Opportunities

- Setup T001–T004 all parallel
- Foundational models T006–T011 parallel after T005; T014 and T020 parallel
- After Foundational, stories can proceed in parallel; shared files (`hook_pre_receive.go`, `bypass.go`, ruleset form handlers, `metrics.go`) need sequencing between stories
- Within stories, tasks marked [P] touch different files

---

## Parallel Example: User Story 2

```bash
Task: "Create modules/secretscan/patterns.go built-in patterns"           # T035
Task: "Create modules/secretscan/scanner.go added-line scanner"           # T036
Task: "Add blocked-push page in routers/web/repo/ruleset_blocked.go"      # T040
Task: "Add push-protection metric in services/ruleset/metrics.go"         # T041
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1) → stop and validate with the independent test and `make lint-go` / unit / integration tests
3. Add US2 (second P1) before the first release candidate since it is the top support-ticket driver

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 → US3 / US4 / US5 (P2, any order) → US6 → US7 → Polish
2. Each story adds value without breaking previous ones; keep each story's integration test green before moving on

### Parallel Team Strategy

After Foundational: one developer on US1, one on US2 (scanner module is isolated), one on US4/US5; coordinate edits to the shared files listed above.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Follow AGENTS.md: concise comments, `tw-*` utilities, `locale_en-US.json` only, Conventional Commits, `Assisted-by` trailer
- Out of scope (spec Assumptions): CSV export, branch-protection conversion, Evaluate results on PRs, history scanning
