---

description: "Task list for Rulesets & Push Protection"
---

# Tasks: Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: The plan requires unit tests (matcher, scanner, evaluator, grant logic), integration tests, one e2e test and a migration test. Per `AGENTS.md`, keep them few and fast: prefer unit tests, extend existing test files where possible, and wait on deterministic conditions instead of sleeping.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US6)
- Citations like `data-model.md ruleset.name` point to the canonical field definition; constraints are not restated here.

## Path Conventions

Gitea layered layout at repo root: `models/`, `services/`, `routers/`, `templates/`, `web_src/js/`, `tests/`. Before coding read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (migrations, config). Run `make fmt` after Go edits, `make generate-swagger` after API changes, and the matching `make lint-*` for changed areas.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, package skeletons and shared types

- [ ] T001 [P] Add the `[ruleset]` operator settings (`ENABLED`, `BUILTIN_SECRET_PATTERNS`, `EXTERNAL_CHECK_TIMEOUT`, `RETENTION_DAYS`, `BYPASS_RETENTION_DAYS`, `MAX_PER_OWNER`) with defaults from research.md in `modules/setting/ruleset.go`, load them from the settings init, and document them in `custom/conf/app.example.ini`
- [ ] T002 [P] Create API structs for rulesets, rule parameters, bypass actors, evaluations, findings (masked only), bypass requests and external checks following `contracts/rest-api.md` in `modules/structs/ruleset.go`
- [ ] T003 [P] Define audit actions for ruleset created/updated/deleted, bypass request submitted/approved/denied/expired and external check added/removed in `models/audit/action.go`
- [ ] T004 [P] Add the English locale strings used by this feature (settings pages, rule names, outcomes, blocked-push page, notifications) to `options/locale/locale_en-US.json` only; extend this file as later tasks need keys

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, matcher, evaluator skeleton and hook integration that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create the migration creating tables `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request`, `ruleset_external_check` with the indexes and unique constraints from data-model.md in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`
- [ ] T006 [P] Add a migration test for v370 following `docs/testing.md` in `modelmigration/v29/v370_test.go`
- [ ] T007 Implement the `Ruleset` model with JSON rule/target/bypass structs, CRUD, per-owner limit check and validation for `data-model.md ruleset.name`, `data-model.md ruleset.enforcement`, `data-model.md ruleset.ref_kinds`, `data-model.md ruleset.ref_include / ref_exclude`, `data-model.md ruleset.repo_include / repo_exclude`, `data-model.md ruleset.rules` (custom pattern count/length/RE2) and `data-model.md ruleset.bypass_actors` in `models/ruleset/ruleset.go`; default enforcement to `evaluate` (FR-005)
- [ ] T008 [P] Implement the `Evaluation` model (immutable insert, filtered list by repo/owner/ruleset/actor/outcome/branch with paging) for `data-model.md ruleset_evaluation.outcome`, `data-model.md ruleset_evaluation.bypass_via` and `data-model.md ruleset_evaluation.details` in `models/ruleset/evaluation.go`
- [ ] T009 [P] Implement glob matching for repo and ref patterns with exclude-beats-include and the `~DEFAULT_BRANCH` / `~ALL` tokens on top of `modules/glob`, plus table-driven unit tests, in `services/ruleset/matcher.go` and `services/ruleset/matcher_test.go`
- [ ] T010 Implement `services/ruleset` evaluator core: load applicable rulesets (repo + matching org rulesets), evaluate each independently, per-ruleset outcome pass/fail/bypassed/evaluate-fail, skip Disabled without recording, honour the `ENABLED` setting, fail closed with "could not evaluate rulesets, push rejected" on internal error for Active-covered refs, persist evaluations; define the rule interface for later rules in `services/ruleset/evaluator.go` and `services/ruleset/rule.go` (depends on T007–T009)
- [ ] T011 Integrate `ruleset.EvaluatePush` into branch and tag handling after the existing branch-protection checks, formatting rejection messages per `contracts/hook-and-git-interface.md`, in `routers/private/hook_pre_receive.go`; extend `modules/private/hook.go` only if deploy key id or other context is missing (verify first) (depends on T010)
- [ ] T012 [P] Add repo-level and org-level permission helpers (org owner = write, repo admin = write, repo read = read, inherited = read-only) and the repo-read-filtered repository id helper for org views in `services/ruleset/permission.go`
- [ ] T013 [P] Unit tests for evaluator outcome combination (Active/Evaluate/Disabled mix, exclude precedence, fail-closed) in `services/ruleset/evaluator_test.go`

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Organization owner sets one policy for many repositories (Priority: P1) 🎯 MVP

**Goal**: Org and repo rulesets with targeting, the branch/tag/PR/status-check rules, Evaluate/Disabled modes, inheritance and read-only inherited view, web UI and REST API.

**Independent Test**: Quickstart steps 1–2: org ruleset on `*` excluding `sandbox-*` rejects a direct push to the default branch, accepts it in `sandbox-1`, repo admin cannot edit/disable it, Evaluate accepts, Disabled records nothing.

### Tests for User Story 1

- [ ] T014 [P] [US1] Unit tests for deletion, non-fast-forward, creation, pull-request and status-check rules in `services/ruleset/rules_test.go`
- [ ] T015 [P] [US1] Integration test: org ruleset push rejection, exclude pattern acceptance, Evaluate/Disabled behaviour, branch protection still applying, repo admin 403 on inherited write in `tests/integration/ruleset_org_test.go`

### Implementation for User Story 1

- [ ] T016 [P] [US1] Implement *Restrict deletions*, *Block force pushes* and *Restrict creations* for branches and tags in `services/ruleset/rules_ref.go`
- [ ] T017 [P] [US1] Implement *Require a pull request* (reject direct pushes; allow when `PullRequestID` merge satisfies the approval count in `data-model.md ruleset.rules`) in `services/ruleset/rules_pullrequest.go`
- [ ] T018 [US1] Implement *Require status checks* merge gating for named commit statuses (external checks added in US6) and hook the ruleset evaluation into merge checks in `services/ruleset/rules_status.go` and `services/pull/` (merge readiness/check code)
- [ ] T019 [US1] Evaluate web editor and contents API writes with the same evaluator so errors surface as user-friendly messages in `services/repository/files/` and `routers/api/v1/repo/file.go` (verify what the hook already covers per research.md; add only what is missing)
- [ ] T020 [US1] Implement bypass-actor skipping for user, team and repo-admin entries (data-model.md `ruleset.bypass_actors`), recording outcome `bypassed` with `bypass_via=actor:<type>` in `services/ruleset/bypass_actor.go` and wire into the evaluator
- [ ] T021 [P] [US1] Implement org ruleset settings pages (list, create/edit with target/rule/bypass editor, delete, enforcement change owner-only) and audit recording in `routers/web/org/setting/ruleset.go`; register routes in `routers/web/web.go`
- [ ] T022 [P] [US1] Implement repo ruleset settings pages including the read-only inherited list/view in `routers/web/repo/setting/ruleset.go`; register routes in `routers/web/web.go`
- [ ] T023 [P] [US1] Create templates `templates/org/settings/ruleset.tmpl`, `templates/org/settings/ruleset_edit.tmpl`, `templates/repo/settings/ruleset.tmpl`, `templates/repo/settings/ruleset_edit.tmpl` and add the settings navigation entries
- [ ] T024 [P] [US1] Implement the target/rule/bypass editor interactions in `web_src/js/features/ruleset-edit.ts` and import it in `web_src/js/index.ts`; lint with `make lint-js`
- [ ] T025 [P] [US1] Implement the REST API for org rulesets (`/orgs/{org}/rulesets[/{id}]`) in `routers/api/v1/org/ruleset.go` with swagger annotations and routes in `routers/api/v1/api.go`
- [ ] T026 [P] [US1] Implement the REST API for repo rulesets including inherited ones with `source: "organization"` and 403 on inherited writes in `routers/api/v1/repo/ruleset.go`
- [ ] T027 [US1] Run `make generate-swagger`, `make fmt`, `make lint-go`, `make lint-templates`

**Checkpoint**: User Story 1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Pushes that add credentials are blocked (Priority: P1)

**Goal**: Push protection scanning of added lines, rejection message, blocked-push page.

**Independent Test**: Quickstart step 3: a fake AWS key is rejected before the ref moves; the pusher sees the full value on the blocked-push page.

### Tests for User Story 2

- [ ] T028 [P] [US2] Unit tests for scanner (built-in patterns, custom patterns, removed-only lines, >1 MB and binary skip with partially-scanned flag, masking never reconstructable) in `services/ruleset/scanner_test.go`
- [ ] T029 [P] [US2] Integration test: secret push rejected, ref unchanged, blocked page visibility (pusher vs other user 404) in `tests/integration/ruleset_push_protection_test.go`

### Implementation for User Story 2

- [ ] T030 [P] [US2] Add the 40 built-in high-confidence secret patterns (cloud keys, Gitea/GitHub/GitLab, npm, PyPI, private key blocks, Slack, Stripe) honouring `BUILTIN_SECRET_PATTERNS` in `services/ruleset/patterns.go`
- [ ] T031 [US2] Implement the scanner: enumerate new commits with `rev-list newrev --not --all` in the quarantine env, diff added lines, scan with built-in and custom patterns, produce findings with masked value and HMAC fingerprint, record `partially_scanned` in `services/ruleset/scanner.go` and the *Push protection* rule in `services/ruleset/rules_pushprotection.go` (depends on T030)
- [ ] T032 [US2] Generate the random blocked-push token, store only its hash in `data-model.md ruleset_evaluation.block_token_hash`, and add the blocked link to rejection messages in `services/ruleset/blocktoken.go` and `routers/private/hook_pre_receive.go`
- [ ] T033 [US2] Implement the blocked-push page (`GET /{owner}/{repo}/rulesets/blocked/{token}`) re-reading full values from git for the pusher, repo admins and bypass reviewers, masked otherwise or 404, in `routers/web/repo/ruleset_insights.go` and `templates/repo/ruleset/blocked.tmpl`; register routes in `routers/web/web.go`

**Checkpoint**: User Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - Verified signatures recognized by key, not by email (Priority: P2)

**Goal**: Key-based signature rule independent of commit email, with key owner/author/committer recorded.

**Independent Test**: Quickstart step 4.

### Tests for User Story 3

- [ ] T034 [P] [US3] Unit/integration test: signed with registered key and unknown email passes; unsigned and unregistered-key commits fail; mismatch flag set, in `services/ruleset/signature_test.go`

### Implementation for User Story 3

- [ ] T035 [US3] Implement key-based commit verification (non-revoked, non-expired registered GPG/SSH keys or instance signing key, ignoring committer email) via `models/asymkey` lookups, returning key owner id, author, committer and mismatch flag, in `services/ruleset/signature.go`
- [ ] T036 [US3] Implement the *Require verified signatures* rule recording the signature info defined in `data-model.md ruleset_evaluation.details` and naming the failing commit in `services/ruleset/rules_signature.go`

**Checkpoint**: Signature rule works independently

---

## Phase 6: User Story 4 - Delegated bypass: bypass list and bypass requests (Priority: P2)

**Goal**: Deploy key and Gitea Actions bypass, bypass requests, reviewer decisions, 24 h grants, expiry.

**Independent Test**: Quickstart step 5.

### Tests for User Story 4

- [ ] T037 [P] [US4] Unit tests for grant logic (scope limited to original rules and fingerprints, 24 h window, first decision wins, self-approval refused, write-access loss, 7 d expiry) in `services/ruleset/bypass_test.go`
- [ ] T038 [P] [US4] Integration test: reject → request → approve → rebase push accepted; Actions token bypass and fork-PR exclusion, in `tests/integration/ruleset_bypass_test.go`

### Implementation for User Story 4

- [ ] T039 [P] [US4] Implement the `BypassRequest` model with conditional-update decisions and state transitions for `data-model.md ruleset_bypass_request.status`, `data-model.md ruleset_bypass_request.scope`, `data-model.md ruleset_bypass_request.expires_unix` and `data-model.md ruleset_bypass_request.grant_expires_unix` in `models/ruleset/bypass_request.go`
- [ ] T040 [US4] Implement request submission (one pending per ruleset/requester/branch, reject with 422 when the ruleset has no reviewers), decision, grant lookup and rule/fingerprint exemption in `services/ruleset/bypass.go` and wire grants into the evaluator, recording `bypass_via=request:<id>`
- [ ] T041 [US4] Implement deploy key bypass and Gitea Actions bypass (automatic token only, task/run lookup, reject fork-PR runs, record run and triggering user) in `services/ruleset/bypass_actor.go` and `routers/private/hook_pre_receive.go`
- [ ] T042 [US4] Handle the `ruleset.bypass-reason` push option: create the request after rejection and print its URL in `routers/private/hook_pre_receive.go`
- [ ] T043 [P] [US4] Send in-app notification and email to reviewer-team members (repository, branch, rule, masked finding, reason) and notify the requester of decisions in `services/notify` and `services/mailer/` with templates under `templates/mail/`
- [ ] T044 [US4] Implement the web endpoints for `POST .../bypass-request` and approve/deny, with the "Request bypass" action on `templates/repo/ruleset/blocked.tmpl`, in `routers/web/repo/ruleset_insights.go`
- [ ] T045 [P] [US4] Implement the REST API for bypass requests (`POST .../{id}/bypass-requests`, `GET .../bypass-requests`, decision with 403/409) in `routers/api/v1/repo/ruleset_bypass.go`
- [ ] T046 [US4] Add the cron task expiring pending requests after 7 days and ended grants, plus invalidation when ruleset or repository is deleted, disabled, renamed or transferred, with audit records, in `services/ruleset/cron.go` and registering in `services/cron/tasks_extended.go`

**Checkpoint**: Bypass flows work independently

---

## Phase 7: User Story 5 - Rule Insights shows every evaluation and exception (Priority: P2)

**Goal**: Insights tabs for repository and organization with filters, masked findings and bypass request list.

**Independent Test**: Quickstart step 6.

### Tests for User Story 5

- [ ] T047 [P] [US5] Integration test: each outcome listed, filters work, org Insights filtered by repo read access, findings masked for anonymous readers, in `tests/integration/ruleset_insights_test.go`

### Implementation for User Story 5

- [ ] T048 [P] [US5] Implement repo Insights page with filters (ruleset, actor, outcome, branch) and bypass request list, hiding emails per existing visibility rules, in `routers/web/repo/ruleset_insights.go` and `templates/repo/ruleset/insights.tmpl`; add the repo Insights tab
- [ ] T049 [P] [US5] Implement org Insights page in `routers/web/org/setting/ruleset.go` and `templates/org/settings/ruleset_insights.tmpl`
- [ ] T050 [P] [US5] Implement REST Insights endpoints (`/repos/{o}/{r}/rulesets/insights`, `/orgs/{org}/rulesets/insights`) returning masked findings only in `routers/api/v1/repo/ruleset_insights.go` and `routers/api/v1/org/ruleset.go`
- [ ] T051 [US5] Add the retention cron task (evaluations by `RETENTION_DAYS`; bypassed evaluations and requests only by `BYPASS_RETENTION_DAYS`) in `services/ruleset/retention.go`
- [ ] T052 [P] [US5] Register Prometheus metrics for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, median decision time, and external check latency/failure rate in `services/ruleset/metrics.go` and `modules/metrics/`

**Checkpoint**: Insights work independently

---

## Phase 8: User Story 6 - Repository admin adds a self-service external check (Priority: P3)

**Goal**: Register, test and require external checks that post `ruleset/<name>` commit statuses.

**Independent Test**: Quickstart step 7.

### Tests for User Story 6

- [ ] T053 [P] [US6] Unit test with an `httptest` server: HMAC signature header, 5-redirect limit, retries, failure with 1 KB details, egress block, in `services/ruleset/externalcheck_test.go`
- [ ] T054 [P] [US6] Integration test: non-admin cannot create/test/view secret; PR gated by `pending` then `success`, in `tests/integration/ruleset_externalcheck_test.go`

### Implementation for User Story 6

- [ ] T055 [P] [US6] Implement the `ExternalCheck` model with the secret encrypted via `modules/secret` for `data-model.md ruleset_external_check.name` and `data-model.md ruleset_external_check.secret` in `models/ruleset/external_check.go`
- [ ] T056 [US6] Implement the sender per `contracts/external-check.md` using the egress webhook policy transport, `EXTERNAL_CHECK_TIMEOUT`, 3 retries with backoff, ≤5 redirects, queue worker, and commit status `ruleset/<name>` writes in `services/ruleset/externalcheck.go`
- [ ] T057 [US6] Trigger checks on pushes to targeted refs (from the evaluator) and on pull request head updates in `services/ruleset/externalcheck_trigger.go` and the PR notifier in `services/pull/`; include results in `*Require status checks*` gating and Insights details
- [ ] T058 [P] [US6] Implement external check settings pages (add/remove, write-only secret, Test connection showing status and first 4 KB to admins) and the selection UI in the ruleset editor in `routers/web/repo/setting/ruleset.go` and `templates/repo/settings/external_checks.tmpl`, with audit recording
- [ ] T059 [P] [US6] Implement the REST API for external checks (`/repos/{o}/{r}/external-checks[/{id}][/test]`) in `routers/api/v1/repo/external_check.go`; run `make generate-swagger`

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T060 Wire audit recording for all events from T003 into services and routers (`services/audit/`)
- [ ] T061 [P] Add one Playwright e2e test for the blocked-push page and bypass request flow in `tests/e2e/ruleset.test.ts`
- [ ] T062 [P] Verify the feature-off setting: nothing evaluated or editable, data preserved, no behaviour change before a ruleset exists (FR-031, FR-035), adding assertions to an existing integration test in `tests/integration/ruleset_org_test.go`
- [ ] T063 [P] Verify secrets are masked in logs, audit records, emails, notifications and metrics (FR-021, SC-010) by grepping the new code paths in `services/ruleset/` and `services/mailer/`
- [ ] T064 Measure evaluation overhead for a 50-commit push against SC-008 and fix hot spots in `services/ruleset/`
- [ ] T065 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates`, `make generate-swagger`, and the `Ruleset` unit and integration tests
- [ ] T066 Run the manual validation steps in `specs/001-rulesets-push-protection/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phase 3–8)**: depend on Foundational
- **Polish (Phase 9)**: depends on the desired stories being complete

### User Story Dependencies

- **US1 (P1)**: after Foundational; MVP
- **US2 (P1)**: after Foundational; uses the evaluator and the Evaluation model
- **US3 (P2)**: after Foundational; independent of US1/US2 beyond the rule interface
- **US4 (P2)**: after Foundational; T044 extends the blocked page from US2 (T033), T041 extends T020
- **US5 (P2)**: after Foundational; T048 shares `routers/web/repo/ruleset_insights.go` with T033/T044, so sequence those edits
- **US6 (P3)**: after Foundational; T057 integrates with US1's status-check rule (T018)

### Within Each Story

- Tests first, confirm failing, then models → services → routers/templates

### Parallel Opportunities

- Setup T001–T004 in parallel
- Foundational T006, T008, T009, T012, T013 in parallel once T005/T007 are done
- After Foundational, US1–US3 can run in parallel; within a story, tasks marked [P] touch different files

---

## Parallel Example: User Story 1

```bash
Task: "Implement ref rules in services/ruleset/rules_ref.go"
Task: "Implement pull request rule in services/ruleset/rules_pullrequest.go"
Task: "Org settings routes in routers/web/org/setting/ruleset.go"
Task: "REST API in routers/api/v1/org/ruleset.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 User Story 1
3. **Stop and validate** with quickstart steps 1–2

### Incremental Delivery

1. Add US2 (push protection) → validate → ship alongside the MVP, as both are P1
2. Add US3, US4, US5 → validate each
3. Add US6 → validate
4. Polish

---

## Notes

- Shared-file edits (`routers/private/hook_pre_receive.go`, `routers/web/repo/ruleset_insights.go`, `routers/web/web.go`) must be sequenced even where tasks are in different stories
- Commit after each task or logical group using Conventional Commits with the required trailer from `AGENTS.md`
- Only edit `options/locale/locale_en-US.json` for locale strings
