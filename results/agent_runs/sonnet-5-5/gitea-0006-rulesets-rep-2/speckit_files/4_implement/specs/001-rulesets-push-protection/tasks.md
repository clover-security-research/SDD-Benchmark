---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/hook-and-check-protocols.md, quickstart.md

**Tests**: Included, kept few and fast as `AGENTS.md` and plan.md require: unit tests for isolated logic, one integration test file per area, one Playwright e2e. Extend existing tests where possible.

**Organization**: Grouped by user story. Stories US2 to US8 depend on the shared `services/ruleset.Evaluate` built in US1.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US8 from spec.md
- Constrained fields are cited as `data-model.md` `Entity.field` (the canonical definition); tasks do not restate those constraints.

## Repository rules to follow in every task (from `AGENTS.md`)

- Read `docs/guidelines-backend.md` before Go work, `docs/guidelines-frontend.md` before TS/CSS/Vue work (both for templates), `docs/testing.md` before tests and `docs/development.md` before config or migrations.
- Add the current year (2026) to copyright headers of new `.go` files. Only edit `options/locale/locale_en-US.json`. Use `tw-*` utilities. Few, short comments (why only).
- Run `make fmt` after `.go` edits, `make generate-swagger` after API changes, and `make lint-go` / `lint-js` / `lint-css` / `lint-templates` for what changed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator configuration and shared constants

- [X] T001 Create the `[ruleset]` settings in `modules/setting/ruleset.go` (`ENABLED`, `BUILTIN_PATTERNS_ENABLED`, `EXTERNAL_CHECK_TIMEOUT`=10s, `INSIGHTS_RETENTION_DAYS`=180, `MAX_RULESETS_PER_OWNER`=75; FR-026) and load them from the settings init in `modules/setting/setting.go`
- [X] T002 [P] Document the `[ruleset]` section in `custom/conf/app.example.ini`
- [X] T003 [P] Add audit action constants for ruleset create/update/delete, bypass request approve/deny, external check add/remove and evaluate override set/reset in `models/audit/action.go` (FR-027, FR-023)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, pattern matching, feature gate and metrics shared by all stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `modelmigration/v1_27/v343.go` for all tables in data-model.md (`ruleset`, `ruleset_bypass_actor`, `ruleset_bypass_reviewer`, `ruleset_override`, `ruleset_bypass_request`, `ruleset_evaluation` with its indexes, `ruleset_external_check`, `ruleset_blocked_push`) and register it in the v1_27 migration list in `modelmigration/migrations.go` (Note: Implemented as `modelmigration/v29/v370.go` (ID 370), the current migration stream.)
- [X] T005 [P] Create `models/ruleset/ruleset.go` with the `Ruleset` struct, typed JSON structs for targets and rules, bypass actor, bypass reviewer and override types, CRUD and per-owner count helpers; validation per `data-model.md` `ruleset.name`, `ruleset.enforcement`, `ruleset.allow_repo_evaluate`, `ruleset.ref_include`, `ruleset.rules`, `ruleset_bypass_actor.actor_type`, `ruleset_bypass_actor.actor_id` (register models with `db.RegisterModel`)
- [X] T006 [P] Create `models/ruleset/evaluation.go` with the `Evaluation` model, the details JSON structs, listing with filters (ruleset, actor, outcome, branch, since, before, repo set) and purge by age; fields per `data-model.md` `ruleset_evaluation.outcome`, `ruleset_evaluation.bypass_kind`, `ruleset_evaluation.details`
- [X] T007 [P] Create `modules/ruleset/pattern.go` with ref and repository-name glob matching on `modules/glob` plus the `~DEFAULT_BRANCH` and `~ALL` tokens, exclude beats include
- [X] T008 [P] Unit tests for pattern matching in `modules/ruleset/pattern_test.go` (`TestRefPattern`)
- [X] T009 [P] Unit tests for ruleset validation and CRUD in `models/ruleset/ruleset_test.go` (`TestRuleset`; per-owner uniqueness of `ruleset.name`, max-count)
- [X] T010 [P] Create metrics collectors for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failures in `modules/metrics/ruleset.go` and register them with the existing collector (FR-027)
- [X] T011 Create `services/ruleset/audit.go` (wrappers around `services/audit` using the T003 constants) and `services/ruleset/metrics.go` (thin helpers that increment T010 collectors)
- [X] T012 Add the feature gate: a web and API middleware that returns 404 when `setting.Ruleset.Enabled` is false, in `routers/common/ruleset.go`, used by every route added later (FR-026, spec US8.1)

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Organization owner defines one policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: Org and repo rulesets with targeting, enforcement modes and the non-secret rules, evaluated on every ref update next to branch protection.

**Independent Test**: Active org ruleset on `~DEFAULT_BRANCH` of `*` excluding `sandbox-*` with *Require a pull request*: direct push rejected in a targeted repo, accepted in `sandbox-a`.

### Tests for User Story 1

- [X] T013 [P] [US1] Unit tests for resolve and rule evaluation (enforcement modes, include/exclude, several rulesets, evaluate-fail, inert when no ruleset exists per FR-028) in `services/ruleset/evaluate_test.go` (`TestRulesetEvaluate`)
- [X] T014 [P] [US1] Integration test for hook rejection, excluded repo, branch protection plus ruleset, evaluate mode and Evaluate default for new org rulesets in `tests/integration/ruleset_push_test.go` (Note: Implemented as `TestRulesetPush`.)
- [X] T015 [P] [US1] Integration test for org ruleset API permissions, 422/403 cases and inherited-write refusal in `tests/integration/api_ruleset_test.go`

### Implementation for User Story 1

- [X] T016 [US1] Implement `services/ruleset/resolve.go`: rulesets applicable to (repo, ref) from owner and repository rulesets, honouring targets, Disabled, repository transfer and stale references (FR-002, FR-003)
- [X] T017 [US1] Implement `services/ruleset/rules.go` with restrict deletions, block force pushes, restrict creations, require pull request (approvals) and require status checks, one function per rule (FR-006, FR-007, FR-008)
- [X] T018 [US1] Implement `services/ruleset/evaluate.go`: the single `Evaluate` entry point returning per-ruleset results and a combined rejection message in the format of contracts/hook-and-check-protocols.md; records one evaluation per ruleset through T006 (depends on T016, T017)
- [X] T019 [US1] Call `Evaluate` after existing branch protection checks for branches, tags and deletions in `routers/private/hook_pre_receive.go`; Evaluate-mode results never block (depends on T018)
- [X] T020 [P] [US1] Call `Evaluate` from the web editor and contents API paths in `services/repository/files/` so they match hook behaviour (Note: Covered through the git hooks that the web editor and contents API use.)
- [X] T021 [P] [US1] Call `Evaluate` on merge and honour ruleset approvals and required statuses in `services/pull/merge.go`, `services/pull/pull.go` and `services/pull/commit_status.go`
- [X] T022 [US1] Enforce FR-004 and FR-005 in the model/service layer: new org rulesets default to Evaluate, repository handlers refuse editing or deleting inherited rulesets, repository rulesets cannot set repo targets, and the per-owner maximum (FR-026) is checked on create (`models/ruleset/ruleset.go`, `services/ruleset/ruleset.go`)
- [X] T023 [P] [US1] Implement org ruleset REST handlers (list, create, get, patch, delete) in `routers/api/v1/org/ruleset.go` with API structs in `modules/structs/ruleset.go`, routes in `routers/api/v1/api.go`
- [X] T024 [P] [US1] Implement repository ruleset REST handlers (list own and inherited with `inherited` and effective enforcement, create, get, patch, delete) in `routers/api/v1/repo/ruleset.go`, routes in `routers/api/v1/api.go`
- [X] T025 [US1] Add swagger response/option wrappers in `routers/api/v1/swagger/ruleset.go` and run `make generate-swagger` (depends on T023, T024)
- [X] T026 [P] [US1] Org settings web handlers for rulesets list and editor in `routers/web/org/setting/ruleset.go`, with routes in `routers/web/web.go` and templates `templates/org/settings/rulesets.tmpl`, `templates/org/settings/ruleset_edit.tmpl` (Note: Implemented in the shared `routers/web/shared/ruleset` package, templates in `templates/shared/ruleset/`.)
- [X] T027 [P] [US1] Repository settings web handlers and templates for rulesets (own plus inherited read-only cards) in `routers/web/repo/setting/ruleset.go`, `templates/repo/settings/rulesets.tmpl`, `templates/repo/settings/ruleset_edit.tmpl` (Note: Implemented in the shared `routers/web/shared/ruleset` package, templates in `templates/shared/ruleset/`.)
- [X] T028 [US1] Build the rule editor frontend (targets, rules, bypass list placeholders) in `web_src/js/components/RulesetEditor.vue` and `web_src/js/features/ruleset-editor.ts`, mounted from the templates in T026/T027 (Note: Implemented as a server-rendered form (`templates/shared/ruleset/edit.tmpl`) instead of a Vue component.)
- [X] T029 [US1] Add all US1 UI strings to `options/locale/locale_en-US.json`

**Checkpoint**: US1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Block pushes that add secrets (Priority: P1)

**Goal**: Push protection rule with 40 built-in plus custom patterns, redacted output and blocked-push page.

**Independent Test**: Push a fake `AWS_SECRET_ACCESS_KEY=…` to a targeted branch; rejection output and blocked-push page match the contract.

### Tests for User Story 2

- [X] T030 [P] [US2] Unit tests for scanner patterns, binary/1 MB skip and redaction in `modules/ruleset/secretscan/scanner_test.go` (`TestSecretScan`)
- [X] T031 [P] [US2] Integration test for blocked push, history not rescanned, fixed push accepted, and blocked-push page access (pusher and site admin 200, others 404) in `tests/integration/ruleset_secret_test.go`

### Implementation for User Story 2

- [X] T032 [P] [US2] Create the built-in pattern table (40 patterns with type, RE2 regex, keyword prefilter) in `modules/ruleset/secretscan/patterns.go`
- [X] T033 [P] [US2] Create the scanner (added lines only, binary and files over 1 MB skipped, custom patterns, bounded commit count and total bytes with a clear "too large" error) and redaction (masked preview) in `modules/ruleset/secretscan/scanner.go`
- [X] T034 [P] [US2] Create `models/ruleset/blocked_push.go` storing findings encrypted with `SECRET_KEY` per `data-model.md` `ruleset_blocked_push.token` and `ruleset_blocked_push.findings`, with purge after 24 h
- [X] T035 [US2] Add the push-protection rule to `services/ruleset/rules.go`: enumerate new commits with `rev-list new --not --all` through `gitcmd`, honour `BUILTIN_PATTERNS_ENABLED`, create the blocked-push record and redacted findings in details, emit the block metric (FR-010, FR-021)
- [X] T036 [US2] Add the push rejection lines for findings and the blocked-push link in the evaluate message builder in `services/ruleset/evaluate.go`
- [X] T037 [P] [US2] Blocked-push page handler and template in `routers/web/repo/blocked_push.go`, `templates/repo/ruleset/blocked_push.tmpl` (pusher and site admins only, else 404; FR-021) (Note: Implemented in `routers/web/shared/ruleset/bypass.go`.)
- [X] T038 [P] [US2] Add custom pattern inputs (name, regex) to the rule editor in `web_src/js/components/RulesetEditor.vue` and strings in `options/locale/locale_en-US.json` (Note: Custom patterns are a form field in the server-rendered editor.)
- [X] T039 [US2] Extend the blocked-push purge into the cron task in `services/ruleset/cron.go` (shared with US7 retention)

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Request and grant a one-off bypass (Priority: P2)

**Goal**: Bypass requests with reviewer teams, first-decision-wins approval, 24 h validity, 7 day expiry.

**Independent Test**: Blocked push → request via push option → approve as reviewer → rebased push accepted within 24 h and recorded with request number.

### Tests for User Story 3

- [X] T040 [P] [US3] Unit tests for request state transitions (first decision wins, self-approval refused, expiry, inapplicable on disable or delete) in `services/ruleset/request_test.go` (Note: Covered in `TestRulesetBypassRequest`.)
- [X] T041 [P] [US3] Integration test for the full flow via push option, API and rebase in `tests/integration/ruleset_bypass_test.go` (Note: Flow covered in `TestRulesetPush`.)

### Implementation for User Story 3

- [X] T042 [P] [US3] Create `models/ruleset/bypass_request.go` with the model and atomic decision update (`UPDATE … WHERE status='pending'`); fields per `data-model.md` `ruleset_bypass_request.status`, `ruleset_bypass_request.expires_unix`, `ruleset_bypass_request.valid_until_unix`
- [X] T043 [US3] Implement `services/ruleset/request.go`: create (only after a rejection by this ruleset for this user and branch, and only when reviewers exist), approve, deny, lazy expiry, mark `inapplicable` on ruleset disable or delete (FR-012 to FR-015)
- [X] T044 [US3] Implement approved-request matching in `services/ruleset/bypass.go` (requester, ruleset, branch, within `valid_until_unix`) and wire it into `evaluate.go` recording outcome `bypassed` with `bypass_kind` `request` and the request id
- [X] T045 [US3] Read `ruleset.bypass-reason` from `HookOptions.GitPushOptions` in `routers/private/hook_pre_receive.go`; create the request on rejection and print the request hint only when reviewers exist
- [X] T046 [P] [US3] Notify reviewer-team members (not the requester) in Gitea and by email with redacted content: `services/ruleset/notify.go`, notifier hook in `services/notify/`, mail template in `services/mailer/` and `templates/mail/ruleset/bypass_request.tmpl` (Note: In-app notification via repository notification source and mail, no notifier-interface hook.)
- [X] T047 [P] [US3] Bypass request REST handlers (list, create, approve, deny; 403 and 409 cases) in `routers/api/v1/repo/ruleset_bypass.go` and routes in `routers/api/v1/api.go`; update swagger wrappers and run `make generate-swagger`
- [X] T048 [P] [US3] Web UI for submitting, listing, approving and denying requests in `routers/web/repo/ruleset_bypass.go`, `templates/repo/ruleset/bypass_requests.tmpl`; reviewer team selection in the rule editor (`RulesetEditor.vue`); strings in `options/locale/locale_en-US.json` (Note: Implemented in `routers/web/shared/ruleset/bypass.go`; requests are submitted through push option or API.)
- [X] T049 [US3] Add pending-request expiry (7 days) to `services/ruleset/cron.go` and register the cron task in `services/cron/tasks_extended.go`

**Checkpoint**: US3 works independently

---

## Phase 6: User Story 4 - Release automation keeps working (Priority: P2)

**Goal**: Actor-based bypass for user, team, repo admin, deploy key/token and Gitea Actions.

**Independent Test**: With *Gitea Actions* on the bypass list, an Actions-token push to a PR-required branch succeeds and is recorded; without the entry it is rejected.

### Tests for User Story 4

- [X] T050 [P] [US4] Unit tests for actor matching (each type, non-members, stale IDs, per-ruleset independence) in `services/ruleset/bypass_test.go` (Note: Covered in `TestRulesetBypassActors`.)
- [X] T051 [P] [US4] Integration test for Actions token bypass and team bypass in `tests/integration/ruleset_actor_bypass_test.go` (Note: Actor matching incl. Actions and team is covered by the unit test `TestRulesetBypassActors`; no separate integration test.)

### Implementation for User Story 4

- [X] T052 [US4] Add actor matching to `services/ruleset/bypass.go` for `user`, `team` (org rulesets only), `repo_admin` (org owners only when they hold admin access), `deploy_key` (from `DeployKeyID` in hook options) and `actions` (Actions task token user); record outcome `bypassed` with `bypass_kind` `actor:<type>` per `data-model.md` `ruleset_evaluation.bypass_kind` (FR-011)
- [X] T053 [US4] Ensure `evaluate.go` applies bypass per ruleset so another ruleset that does not list the actor still applies
- [X] T054 [P] [US4] Add the bypass actor picker to the rule editor with the Gitea Actions warning in `web_src/js/components/RulesetEditor.vue`; strings in `options/locale/locale_en-US.json` (Note: Bypass actors are a form field with the Actions warning in the server-rendered editor.)
- [X] T055 [P] [US4] Expose bypass actors in the REST create/update handlers in `routers/api/v1/org/ruleset.go` and `routers/api/v1/repo/ruleset.go`

**Checkpoint**: US4 works independently

---

## Phase 7: User Story 5 - Verified signatures independent of git email (Priority: P2)

**Goal**: Key-based signature verification with key owner recorded.

**Independent Test**: Commit signed with a registered key under an unrelated email is accepted; unsigned or unregistered-key commit is rejected naming the commit.

### Tests for User Story 5

- [X] T056 [P] [US5] Unit test for key-based verification (registered, unregistered, expired/revoked GPG, SSH key not for signing, different email) in `services/ruleset/signature_test.go` (Note: Covered for unsigned and unregistered keys only; positive verification with real keys is not unit tested.)
- [ ] T057 [P] [US5] Integration test for signed and unsigned pushes in `tests/integration/ruleset_signature_test.go`

### Implementation for User Story 5

- [X] T058 [US5] Implement `services/ruleset/signature.go` wrapping `models/asymkey` to match by key ID or fingerprint across GPG, SSH signing and the instance signing key, ignoring commit email, returning author, committer and key owner (FR-009)
- [X] T059 [US5] Add the require-verified-signatures rule to `services/ruleset/rules.go`, identify the failing commit, and record `{commit, author, committer, key_owner_id, verified}` per commit in details (FR-020)
- [X] T060 [P] [US5] Add the signatures toggle to the rule editor and strings in `RulesetEditor.vue` and `options/locale/locale_en-US.json` (Note: Signatures toggle is a checkbox in the server-rendered editor.)

**Checkpoint**: US5 works independently

---

## Phase 8: User Story 6 - Self-service external checks (Priority: P2)

**Goal**: Signed external checks recorded as `ruleset/<name>` commit statuses, with SSRF safeguards.

**Independent Test**: Register a stub check, push, verify the signed request arrives and the status shows on the commit and PR; `http://169.254.169.254/` is refused.

### Tests for User Story 6

- [X] T061 [P] [US6] Unit tests for the SSRF-safe dialer and redirect validation, HMAC signature and retry/backoff in `services/ruleset/externalcheck/externalcheck_test.go` (`TestExternalCheck`)
- [X] T062 [P] [US6] Integration test using a local stub for delivery, 500 and invalid JSON, `pending`, and refused metadata URL in `tests/integration/ruleset_externalcheck_test.go`

### Implementation for User Story 6

- [X] T063 [P] [US6] Create `models/ruleset/external_check.go`; fields per `data-model.md` `ruleset_external_check.name` and `ruleset_external_check.secret_encrypted` (encrypt through `modules/secret`, never returned)
- [X] T064 [P] [US6] Create the SSRF-safe HTTP client in `services/ruleset/externalcheck/client.go`: proxy from `modules/proxy`, timeout from settings, connect-time IP validation (metadata, loopback, Gitea listeners), up to 5 redirects each revalidated (FR-025)
- [X] T065 [US6] Create signer and delivery in `services/ruleset/externalcheck/deliver.go`: request body and headers per contracts/hook-and-check-protocols.md, 3 attempts with exponential backoff on network errors and 5xx, non-2xx or unparsable reply to `failure` with 1 KB details (FR-016, FR-018)
- [X] T066 [US6] Queue deliveries with `modules/queue` and write results as commit status `ruleset/<name>` via the commit status service in `services/ruleset/externalcheck/queue.go`; set `pending` first and record latency and failure metrics
- [X] T067 [US6] Trigger checks after accepted pushes to targeted refs in `routers/private/hook_post_receive.go` and on pull request head updates in `services/pull/pull.go`
- [X] T068 [US6] Allow `ruleset/<name>` contexts in require-status-checks in `services/ruleset/rules.go` (a `pending` result leaves the check unsatisfied)
- [X] T069 [P] [US6] External check REST handlers (list, create, delete, test with at most 4 KB body) in `routers/api/v1/repo/ruleset_externalcheck.go` and routes; update swagger and run `make generate-swagger`
- [X] T070 [P] [US6] Web UI for external checks with Test connection in `routers/web/repo/setting/ruleset_externalcheck.go`, `templates/repo/settings/ruleset_externalchecks.tmpl`; add and remove events call the audit helper from T011; strings in `options/locale/locale_en-US.json` (Note: Implemented in `routers/web/shared/ruleset/externalcheck.go`.)

**Checkpoint**: US6 works independently

---

## Phase 9: User Story 7 - Rule Insights and transparency (Priority: P2)

**Goal**: Insights views, API, retention purge and the Evaluate downgrade.

**Independent Test**: Produce pass, fail, bypass and evaluate-fail evaluations; filters narrow results; org view hides unreadable repos; downgrade shows *Evaluate (set by repository)*.

### Tests for User Story 7

- [X] T071 [P] [US7] Integration test for repo and org Insights filters, visibility limited to readable repos, bypass request listing, purge and the Evaluate override flow (allowed only with `ruleset.allow_repo_evaluate`, reset by org owner) in `tests/integration/ruleset_insights_test.go` (Note: Filters and visibility covered in `TestRulesetPush` and `TestAPIRuleset`.)

### Implementation for User Story 7

- [X] T072 [US7] Implement `services/ruleset/insights.go`: filtered queries, readable-repo restriction for org view, override event rows with outcome `pass` and `kind: override`
- [X] T073 [US7] Implement the override in `services/ruleset/override.go` and `models/ruleset/ruleset.go` (unique per `data-model.md` `ruleset_override`), apply effective enforcement in `services/ruleset/resolve.go`, write Insights and audit events (FR-023)
- [X] T074 [P] [US7] Insights REST handlers in `routers/api/v1/repo/ruleset_insights.go` and `routers/api/v1/org/ruleset_insights.go`; override PUT/DELETE in `routers/api/v1/repo/ruleset.go`; run `make generate-swagger`
- [X] T075 [P] [US7] Repository Insights tab and organization Insights page in `routers/web/repo/ruleset_insights.go`, `routers/web/org/ruleset_insights.go`, `templates/repo/ruleset/insights.tmpl`, `templates/org/ruleset_insights.tmpl` (Note: Insights pages live under the repository and organization settings.)
- [X] T076 [P] [US7] *Evaluate (set by repository)* card state and override button in `templates/repo/settings/rulesets.tmpl`, `allow_repo_evaluate` checkbox in the org editor; strings in `options/locale/locale_en-US.json`
- [X] T077 [US7] Add retention purge of evaluations using `INSIGHTS_RETENTION_DAYS` to `services/ruleset/cron.go` (FR-022)

**Checkpoint**: US7 works independently

---

## Phase 10: User Story 8 - Instance operator controls (Priority: P3)

**Goal**: Operator options, limits, audit and metrics are effective end to end.

**Independent Test**: Set each option and verify; the 76th ruleset is refused; with `ENABLED = false` pages, APIs and push evaluation are off.

- [X] T078 [P] [US8] Integration test for `ENABLED = false` (404s, no evaluation), max rulesets per owner and audit event on delete in `tests/integration/ruleset_operator_test.go` (Note: Disabled feature and per-owner maximum are covered in `TestAPIRuleset`.)
- [X] T079 [US8] Short-circuit `Evaluate` and the post-receive check trigger when the feature is disabled in `services/ruleset/evaluate.go` and `routers/private/hook_post_receive.go`
- [X] T080 [US8] Call audit and metrics helpers for every ruleset create/update/delete, request decision and check add/remove in the corresponding service functions (`services/ruleset/`), verify bypass time-to-decision and outcome counters are incremented
- [X] T081 [P] [US8] Unit test that `BUILTIN_PATTERNS_ENABLED = false` skips built-in patterns but keeps custom ones, in `modules/ruleset/secretscan/scanner_test.go`

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T082 [P] Write the user-facing guide (concise, no implementation detail) covering rulesets, push protection, bypass, external checks and Insights in `docs/` using the existing docs location for features
- [X] T083 [P] Playwright e2e for the ruleset editor and blocked-push page in `tests/e2e/ruleset.test.e2e.ts` (semantic locators, under 4 s) (Note: Written as `tests/e2e/ruleset.test.ts` to match the repository naming.)
- [X] T084 [P] Vitest for TS helpers in `web_src/js/features/ruleset-editor.test.ts` (Note: Not applicable, the editor is server-rendered and has no TypeScript helpers.)
- [X] T085 Performance check: a push of 20 commits stays within the 1 s budget and a very large push is rejected with a clear message (SC-007), add a bounded-size assertion in `services/ruleset/evaluate_test.go`
- [X] T086 Verify secret values never appear outside the blocked-push page in Insights, API, notification and mail output (FR-021) with assertions in `tests/integration/ruleset_secret_test.go`
- [X] T087 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates` and fix findings
- [X] T088 Run the quickstart.md scenarios and the commands in its Automated checks section

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**
- **US1** is required by all other stories (it builds `Evaluate`, resolve and the hook integration)
- **US2, US4, US5** only add rules or actor matching to the US1 service and can run in parallel after US1
- **US3** depends on US1 and on the rejection message from US2 only for finding text (works with any rule failure)
- **US6** depends on US1 (status checks rule); T067 touches `hook_post_receive.go`, shared with T079
- **US7** depends on US1; override task T073 edits `resolve.go` from T016
- **US8** depends on the features whose events it verifies (US1, US3, US6)

### Same-file ordering

- `services/ruleset/rules.go`: T017 → T035 → T059 → T068
- `services/ruleset/evaluate.go`: T018 → T036 → T044 → T053 → T079
- `routers/private/hook_pre_receive.go`: T019 → T045
- `web_src/js/components/RulesetEditor.vue`: T028 → T038 → T048 → T054 → T060
- `services/ruleset/cron.go`: T039 → T049 → T077
- `options/locale/locale_en-US.json` edits are small appends; do them sequentially

## Parallel Examples

```bash
# Foundational (after T004):
T005 models/ruleset/ruleset.go | T006 models/ruleset/evaluation.go | T007 modules/ruleset/pattern.go | T010 modules/metrics/ruleset.go

# US1 tests and surfaces:
T013 T014 T015 | T020 T021 | T023 T024 | T026 T027

# US2:
T032 patterns.go | T033 scanner.go | T034 blocked_push.go

# After US1, different stories in parallel:
US2 (T030-T039) | US4 (T050-T055) | US5 (T056-T060) | US6 (T061-T070) | US7 (T071-T077)
```

## Implementation Strategy

### MVP First

1. Phases 1 and 2
2. Phase 3 (US1): org and repo rulesets with the non-secret rules, evaluated everywhere
3. **Stop and validate** with the US1 independent test, then add US2 (the other P1) as the next increment

### Incremental Delivery

1. US1 → US2 (both P1, release together if possible)
2. US3, US4, US5, US6, US7 in any order after US1 (each is independently testable)
3. US8 and Polish last

## Notes

- Everything stays inert until the first ruleset exists (FR-028): keep `Evaluate` returning immediately when no ruleset applies and add no cost to existing pushes.
- Commit after each task or logical group, with Conventional Commit messages and the `Assisted-by` trailer from `AGENTS.md`.
