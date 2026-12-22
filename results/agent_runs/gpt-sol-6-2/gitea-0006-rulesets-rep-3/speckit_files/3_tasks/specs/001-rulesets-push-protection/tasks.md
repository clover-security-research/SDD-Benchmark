---
description: "Implementation tasks for Gitea Rulesets & Push Protection"
---

# Tasks for Gitea Rulesets & Push Protection

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [policy interfaces](contracts/policy-surfaces.md), [external check interfaces](contracts/external-checks.md), and [quickstart](quickstart.md).

**Format** — `- [ ] Tnnn [P?] [USn?] Description with file paths`. Parallel markers designate independent work on separate files once the listed prerequisites are met.

## Phase 1 — Setup

- [ ] T001 Run `make help` and review the applicable guides in `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/guidelines-refactoring.md`, `docs/testing.md` and `docs/development.md`. Prepare the disposable Git, database, SMTP and HTTP fixtures described in `specs/001-rulesets-push-protection/quickstart.md`.
- [ ] T002 Inventory ref mutation entry points starting with `routers/private/hook_pre_receive.go`, `services/repository/files/temp_repo.go`, `services/repository/branch.go`, `services/pull/merge.go` and `services/release/release.go`. Trace which use receive-pack and which need direct integration, using the prior art and baseline in `specs/001-rulesets-push-protection/research.md`.

## Phase 2 — Foundation

- [ ] T003 [P] Wire the instance switch, detector availability, check timeout, retention and scope cap with FR-018 defaults in `modules/setting/ruleset.go` and `custom/conf/app.example.ini`.
- [ ] T004 [P] Implement the scoped policy schema and indexes in `models/ruleset/ruleset.go`, using `data-model.md` for `Ruleset.ID`, `Ruleset.scope kind`, `Ruleset.owner ID`, `Ruleset.name`, `Ruleset.mode`, `Ruleset.ref type`, `Ruleset.repository selection`, `Ruleset.ref selectors`, `Ruleset.typed rule parameters`, `Ruleset.bypass actor references`, `Ruleset.reviewer team IDs`, `Ruleset.revision` and `Ruleset.timestamps`.
- [ ] T005 [P] Implement atomic attempt evaluation writes and indexed snapshots in `models/ruleset/evaluation.go`, binding each of `Evaluation.ID`, `Evaluation.attempt ID`, `Evaluation.repository ID`, `Evaluation.organization ID`, `Evaluation.ruleset ID`, `Evaluation.name/revision snapshot`, `Evaluation.authenticated actor type`, `Evaluation.authenticated actor ID`, `Evaluation.operation`, `Evaluation.full ref`, `Evaluation.old and new object IDs`, `Evaluation.mode`, `Evaluation.outcome`, `Evaluation.time`, `Evaluation.redacted rule details` and `Evaluation.bypass reference` to its definition in `data-model.md`.
- [ ] T006 Register additive ruleset and evaluation schema setup for fresh and upgraded databases in `models/ruleset/ruleset.go`, `models/ruleset/evaluation.go` and `modelmigration/migrations.go`.

## Phase 3 — US1 · Set policy across repositories (P1, MVP)

**Goal** — Apply centrally owned policy to matching repositories and refs across write paths.

**Independent test** — Apply one org policy to production repositories while excluding a sandbox. Verify inherited ownership, Evaluate and Disabled behavior, and Active enforcement alongside legacy protections for pushes, web edits, content API writes and merges.

- [ ] T007 [P] [US1] Add policy API contract coverage for scoped CRUD, pagination, inherited read-only policy and authorization in `tests/integration/api_rulesets_test.go`.
- [ ] T008 [P] [US1] Add real-Git and internal-write coverage for overlapping modes, legacy denials, ref restrictions, default-branch changes and the 340-repository acceptance fixture in `tests/integration/ruleset_policy_test.go`.
- [ ] T009 [US1] Implement scope-authorized CRUD and serialize rule-cap checks with creates in `services/ruleset/policy.go`. Validate scoped identities, modes and rule parameters using `data-model.md` definitions for `Ruleset.scope kind`, `Ruleset.owner ID`, `Ruleset.mode`, `Ruleset.typed rule parameters`, `Ruleset.bypass actor references` and `Ruleset.reviewer team IDs`. Default both scopes to Evaluate and audit policy changes.
- [ ] T010 [P] [US1] Implement live repository and ref matching per research in `services/ruleset/match.go`. Apply `data-model.md` definitions for `Ruleset.repository selection`, `Ruleset.ref type` and `Ruleset.ref selectors`.
- [ ] T011 [US1] Implement the shared pre-write evaluator and transactional outcomes in `services/ruleset/evaluate.go`. Evaluate every matching Active and Evaluate policy for authorized attempts, apply ref creation, deletion, non-fast-forward and tag replacement rules, and preserve independent legacy decisions. Resolve configured user, team and repository Admin bypasses per policy.
- [ ] T012 [US1] Integrate quarantine-aware evaluation into `routers/private/hook_pre_receive.go`. Preserve receive transaction semantics and capture applicable outcomes on authorized legacy rejections.
- [ ] T013 [US1] Wire staged candidates and direct ref mutations, including both sides of branch rename, in `services/repository/branch.go`, `services/release/release.go`, `services/repository/files/temp_repo.go` and `services/pull/merge.go`. Use the T002 inventory, avoid duplicate evaluations through receive-pack and retain ref compare-and-swap.
- [ ] T014 [P] [US1] Implement the policy API contract in `modules/structs/ruleset.go`, `routers/api/v1/repo/ruleset.go`, `routers/api/v1/org/ruleset.go` and `routers/api/v1/api.go`.
- [ ] T015 [P] [US1] Implement settings CRUD and reader-visible inherited policies in `routers/web/repo/ruleset.go`, `routers/web/org/ruleset.go`, `routers/web/web.go`, `templates/repo/ruleset/list.tmpl`, `templates/org/settings/rulesets.tmpl`, `web_src/js/components/RulesetEditor.vue` and `options/locale/locale_en-US.json`. Enforce permissions and CSRF on writes.

## Phase 4 — US2 · Stop credentials before a ref moves (P1)

**Goal** — Block synthetic credential matches before publication and give eligible users the finding location and restricted reveal.

**Independent test** — Add a synthetic match in an intermediate commit, remove it at the tip, verify rejection and safe disclosure, then push clean history and verify success.

- [ ] T016 [P] [US2] Add inert detector, custom expression, binary and oversized blob cases in `services/ruleset/scan_test.go`.
- [ ] T017 [P] [US2] Cover real-Git traversal, rejected refs, clean retries and reader versus requester/reviewer disclosure in `tests/integration/ruleset_push_protection_test.go`.
- [ ] T018 [P] [US2] Implement shared reachability and bounded added-text traversal in `modules/git/ruleset_diff.go` following research for creation, forced updates, annotated tags, first parents, root commits and deletions. Cache traversal and blobs within the operation.
- [ ] T019 [P] [US2] Implement findings and separately encrypted restricted values in `models/ruleset/finding.go` and register additive schema setup in `modelmigration/migrations.go`. Use `data-model.md` definitions for `Finding.ID`, `Finding.Evaluation ID`, `Finding.detector ID`, `Finding.detector type`, `Finding.path`, `Finding.commit ID`, `Finding.added-line number` and `Finding.encrypted matched values`.
- [ ] T020 [US2] Wire bounded scanning, 40 built-in detectors and compiled custom expressions in `services/ruleset/scan.go`, `services/ruleset/policy.go` and `services/ruleset/evaluate.go`. Persist redacted findings and eligible restricted values with the attempt. Use the activation constraint on `Ruleset.typed rule parameters` in `data-model.md`.
- [ ] T021 [P] [US2] Render structured rejection locations and blocked-push links through `routers/private/hook_pre_receive.go` and `cmd/hook.go`.
- [ ] T022 [P] [US2] Implement the metadata page and separate no-store authorized reveal with current repository and reviewer checks in `services/ruleset/disclosure.go`, `routers/web/repo/ruleset.go`, `routers/web/web.go`, `templates/repo/ruleset/blocked.tmpl` and `options/locale/locale_en-US.json`.

## Phase 5 — US3 · Review and use a delegated exception (P2)

**Goal** — Give the requester a time-limited exception decided once by an eligible reviewer.

**Independent test** — Request review through web, API and push option on separate failures, race reviewers, then verify rebased retries within scope and normal enforcement after expiry or scope changes.

- [ ] T023 [P] [US3] Cover policy contract submission, list/detail and decision routes, including duplicate submission, unauthorized access and conflict responses, in `tests/integration/api_ruleset_bypass_test.go`.
- [ ] T024 [P] [US3] Cover push-option submission, notifications, concurrent review, scope and expiry with a controlled clock in `tests/integration/ruleset_bypass_test.go`.
- [ ] T025 [US3] Add indexed bypass persistence, conditional decisions, idempotent submission and grant lookup in `models/ruleset/bypass.go` and `modelmigration/migrations.go`. Implement `Bypass request.ID`, `Bypass request.triggering evaluation ID`, `Bypass request.requester ID`, `Bypass request.repository ID`, `Bypass request.ruleset ID`, `Bypass request.exact branch`, `Bypass request.reason`, `Bypass request.status`, `Bypass request.reviewer`, `Bypass request.decision comment`, `Bypass request.submission and decision times`, `Bypass request.pending deadline` and `Bypass request.approval deadline` as specified in `data-model.md`.
- [ ] T026 [US3] Authorize submission and decisions, sanitize text, enqueue reviewer mail and notifications and requester decision notifications after commit, and audit decisions in `services/ruleset/bypass.go`. Resolve live approvals for exact branch pushes in `services/ruleset/evaluate.go` and persist request references.
- [ ] T027 [P] [US3] Implement bypass API requests and reader-visible redacted decision history in `routers/api/v1/repo/ruleset_bypass.go`, `routers/api/v1/api.go` and `modules/structs/ruleset_bypass.go`.
- [ ] T028 [P] [US3] Advertise and process the authenticated bypass reason push option, returning eligible submitted request IDs on rejected pushes, in `cmd/hook.go` and `routers/private/hook_pre_receive.go`.
- [ ] T029 [P] [US3] Add requester and reviewer controls and reader-visible history in `routers/web/repo/ruleset_bypass.go`, `routers/web/web.go`, `templates/repo/ruleset/blocked.tmpl`, `templates/repo/ruleset/bypass.tmpl` and `options/locale/locale_en-US.json`.

## Phase 6 — US4 · Enforce review, checks and signatures (P2)

**Goal** — Gate branch changes on PR evidence, current statuses and verified signatures while allowing configured release actors to bypass individual rulesets.

**Independent test** — Exercise missing approvals, stale statuses, invalid and valid signatures with differing emails, and an automatic-token branch or tag update subject to other policies.

- [ ] T030 [P] [US4] Add merge, ordinary status, signing and authenticated automation cases in `tests/integration/ruleset_merge_test.go`.
- [ ] T031 [P] [US4] Implement key-based signature verification for introduced commits in `services/asymkey/commit.go` and `services/ruleset/signature.go`; distinguish author, committer and verified user or instance signer.
- [ ] T032 [P] [US4] Propagate trusted deploy key/token and automatic Actions token identity through `cmd/hook.go` and `routers/private/hook_pre_receive.go`, resolving the workflow repository and identifier in `services/ruleset/actor.go`.
- [ ] T033 [US4] Apply branch-only PR and typed status rules, eligible approval counts and ordinary current-head status requirements in `services/ruleset/merge.go` and `services/pull/merge.go`. Keep widget probes read-only and recheck candidate head and base at mutation. Require authoritative evidence for external requirements, supplied in US5.
- [ ] T034 [US4] Wire signature evaluation and configured credential/Actions bypass into `services/ruleset/evaluate.go`, and expose the branch, signature and actor controls in `web_src/js/components/RulesetEditor.vue` and `options/locale/locale_en-US.json`.

## Phase 7 — US5 · Connect an external policy check (P2)

**Goal** — Configure and test trusted external checks and enforce their current-head evidence.

**Independent test** — Test a permitted connection without a status write, advance a PR head, verify response and retry handling, and reject stale, replaced, unapproved or disallowed checks.

- [ ] T035 [P] [US5] Cover check management, test and organization approval endpoints in `tests/integration/api_ruleset_external_checks_test.go`.
- [ ] T036 [P] [US5] Exercise signed delivery, timeout/retry, redaction, outbound policy, head changes, revision invalidation and current-head result ordering in `tests/integration/ruleset_external_checks_test.go`.
- [ ] T037 [US5] Add configuration and approval persistence with additive migration in `models/ruleset/external_check.go` and `modelmigration/migrations.go`. Apply `data-model.md` to `External check.ID`, `External check.repository ID`, `External check.normalized unique name`, `External check.endpoint`, `External check.encrypted secret`, `External check.revision`, `External check.timestamps`, `External check.removal state`, `Organization check approval.Organization ID`, `Organization check approval.repository ID`, `Organization check approval.external check ID`, `Organization check approval.revision`, `Organization check approval.approving owner` and `Organization check approval.approval time`.
- [ ] T038 [US5] Implement authoritative run storage and generation-guarded transitions in `models/ruleset/external_run.go` and `modelmigration/migrations.go`. Apply `data-model.md` to `External check run.Check ID and revision`, `External check run.repository`, `External check run.ref`, `External check run.old/new objects`, `External check run.PR ID`, `External check run.authenticated pusher`, `External check run.dispatch generation`, `External check run.attempt count`, `External check run.state`, `External check run.timestamps`, `External check run.sanitized description/details` and `External check run.commit-status link`.
- [ ] T039 [P] [US5] Implement signed HTTP delivery and connection tests per `specs/001-rulesets-push-protection/contracts/external-checks.md` in `services/ruleset/external_delivery.go`. Reuse `modules/egress` policy on every connection and redirect and sanitize bounded diagnostics and details links.
- [ ] T040 [US5] Implement shared check administration, revision invalidation, organization approval, audit events and status-free connection tests in `services/ruleset/external_check.go` after T037 and T039.
- [ ] T041 [P] [US5] Implement the external check administration and approval API in `modules/structs/external_check.go`, `routers/api/v1/repo/external_check.go`, `routers/api/v1/org/external_check.go` and `routers/api/v1/api.go`.
- [ ] T042 [P] [US5] Add check configuration, test diagnostics, organization approval and typed requirement controls in `routers/web/repo/external_check.go`, `routers/web/org/external_check.go`, `routers/web/web.go`, `templates/repo/settings/external_checks.tmpl`, `templates/org/settings/external_check_approvals.tmpl`, `web_src/js/components/RulesetEditor.vue` and `options/locale/locale_en-US.json`.
- [ ] T043 [P] [US5] Queue matching accepted pushes and PR head changes from `routers/private/hook_post_receive.go` and `services/pull/commit_status.go`. Process durable retries in `services/ruleset/external_queue.go` after T038–T040, retaining original ref IDs and base-repository context. Project current results through `services/repository/commitstatus/commitstatus.go`.
- [ ] T044 [US5] Require authoritative exact-head, exact-revision and current-generation results with applicable organization approval in `services/ruleset/merge.go`. Display sanitized details in `templates/repo/issue/view_content/pull_merge_status_checks.tmpl` and supply them to the Insights projection.

## Phase 8 — US6 · Review rule activity (P2)

**Goal** — Give readers a filterable record of visible rule activity and give operators retention and aggregate monitoring.

**Independent test** — Generate all outcomes and compare web/API filters, pagination and decision links. Verify private and expired entries are absent from counts and results.

- [ ] T045 [P] [US6] Cover repository and organization Insights API contract, visibility before pagination, filters and retention in `tests/integration/api_rule_insights_test.go`.
- [ ] T046 [P] [US6] Cover reader filters, inherited policy and redacted decision links in `tests/e2e/rule-insights.test.ts`.
- [ ] T047 [US6] Implement indexed visibility- and retention-filtered queries and safe projections in `models/ruleset/evaluation.go` and `services/ruleset/insights.go`, including findings, signer attribution, bypass history and sanitized check detail.
- [ ] T048 [P] [US6] Wire list and detail routes in `routers/api/v1/repo/rule_insights.go`, `routers/api/v1/org/rule_insights.go`, `routers/api/v1/api.go` and `modules/structs/rule_insights.go` after T047.
- [ ] T049 [P] [US6] Wire matching reader pages and navigation in `routers/web/repo/rule_insights.go`, `routers/web/org/rule_insights.go`, `routers/web/web.go`, `templates/repo/ruleset/insights.tmpl`, `templates/org/rule_insights.tmpl` and `options/locale/locale_en-US.json` after T047.
- [ ] T050 [P] [US6] Add bounded cleanup and repository deletion integration in `services/cron/tasks_extended.go` and `services/ruleset/retention.go`, retaining the minimum snapshots needed by pending requests and valid approvals.
- [ ] T051 [P] [US6] Instrument outcome, detector type, bypass status, decision duration, check latency and failure aggregates in `services/ruleset/metrics.go` and wire recording at workflow completion without raw values or high-cardinality identifiers.

## Phase 9 — Polish and cross-cutting verification

- [ ] T052 [P] Document operator configuration, policy setup, rollout, check approvals and credential response in `docs/rulesets.md` and `custom/conf/app.example.ini`.
- [ ] T053 [P] Verify fresh and upgraded schemas on supported databases, including no-policy and disabled-feature compatibility, in `modelmigration/migrations_test.go` and `tests/integration/ruleset_compatibility_test.go`.
- [ ] T054 Run formatting, changed-area lint, Swagger generation and validation, backend, integration, migration and e2e checks from `Makefile` and `specs/001-rulesets-push-protection/quickstart.md`. Run the representative timed exercise for SC-005 and document SC-006 as post-GA aggregate verification in the release validation record described by the quickstart.

## Dependencies and execution order

Setup → Foundation → US1 → US2. US3 uses US2's blocked-push disclosure surface and US1's evaluator. US4 uses US1's evaluator and US2's commit traversal. US5 uses US4's merge gate. US6 integrates the persisted outcomes from US1–US5. Complete polish after the story work. Within each phase, start with listed tests, then implement data and services before dependent adapters. Serialize work on shared route tables, migrations, evaluator and locale files across stories.

| Story | Example of parallel work |
| --- | --- |
| US1 | T007 API contract coverage and T008 Git/internal-write coverage |
| US2 | T016 scanner coverage, T017 Git/disclosure coverage, and then T018 traversal with T019 persistence |
| US3 | T023 API contract coverage and T024 workflow coverage, then T027 API with T028 Git after T026 |
| US4 | After T030, T031 signature verification and T032 credential identity |
| US5 | T035 administration coverage and T036 delivery coverage, then T039 transport with storage work |
| US6 | T045 API coverage and T046 browser coverage, then T048 API with T049 web after T047 |

## Implementation strategy

Deliver setup, foundation and US1 as the first independently verifiable increment. Add US2 for the full P1 scope. Deliver delegated review and merge controls when their prerequisites are ready, then connect external checks and complete reader-facing Insights. Validate each story at its checkpoint and run the full quickstart before release.
