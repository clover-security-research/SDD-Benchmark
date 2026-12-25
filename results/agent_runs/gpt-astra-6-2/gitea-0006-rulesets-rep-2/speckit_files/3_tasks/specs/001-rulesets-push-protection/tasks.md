---
description: "Implementation tasks for Gitea Rulesets & Push Protection"
---

# Tasks: Gitea Rulesets & Push Protection

**Inputs** · [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [acceptance scenarios](quickstart.md). Paths below are repository-relative. New implementation files are proposed locations.


## Phase 1 · Setup

Prepare the existing Gitea build and test environment.

- [ ] T001 Check toolchain versions, list targets with make help and establish the no-policy push and merge baseline using `specs/001-rulesets-push-protection/quickstart.md` and `docs/testing.md`.

## Phase 2 · Foundation

Establish shared policy storage, permission context and evidence before integrating write paths. Introduce later stories’ tables with their own versioned migrations and register each in modelmigration/migrations.go.

- [ ] T002 [P] Load operator controls and defaults from FR-021 in `modules/setting/ruleset.go` and `custom/conf/app.example.ini`.
- [ ] T003 [P] Define the policy owner and quota transaction in `models/ruleset/ruleset.go`. Follow [data-model.md](data-model.md) for `Ruleset.ID`, `Ruleset.owner kind`, `Ruleset.owner ID`, `Ruleset.name`, `Ruleset.current revision`, `Ruleset.created/updated time`.
- [ ] T004 Implement atomic revision publication and deletion in `models/ruleset/revision.go`. Follow [data-model.md](data-model.md) for `Policy revision.ruleset ID`, `Policy revision.version`, `Policy revision.name`, `Policy revision.enforcement`, `Policy revision.branch or tag target`, `Policy revision.repository and ref include/exclude lists`, `Policy revision.typed rules`, `Policy revision.bypass entries`, `Policy revision.reviewer team IDs`.
- [ ] T005 Validate and serialize versioned rule configuration in `models/ruleset/rule.go`. Follow [data-model.md](data-model.md) for `Rule.rule ID`, `Rule.kind`, `Rule.creation/deletion/force flags`, `Rule.PR minimum approvals`, `Rule.named required statuses or external checks`, `Rule.required signatures`, `Rule.enabled built-in IDs`, `Rule.named custom regexes`.
- [ ] T006 Validate policy selectors, credential scope and reviewer membership in `services/ruleset/selectors.go`. Resolve the live repository and full ref with modules/glob. Follow [data-model.md](data-model.md) for `Selectors and identities.include sets`, `Selectors and identities.excludes`, `Selectors and identities.repository filters`, `Selectors and identities.~DEFAULT_BRANCH`, `Selectors and identities.bypass types`, `Selectors and identities.user ID`, `Selectors and identities.organization team ID`, `Selectors and identities.repo-scoped deploy credential ID`, `Selectors and identities.Admin role`, `Selectors and identities.repository Actions identity`, `Selectors and identities.reviewer teams`.
- [ ] T007 Persist correlated write intent and confirmed application in `models/ruleset/receive.go`. Follow [data-model.md](data-model.md) for `Receive attempt and ref update.server correlation ID`, `Receive attempt and ref update.repo`, `Receive attempt and ref update.actor kind/ID`, `Receive attempt and ref update.credential authority`, `Receive attempt and ref update.time`, `Receive attempt and ref update.full ref`, `Receive attempt and ref update.old/new OIDs`, `Receive attempt and ref update.PR/head`, `Receive attempt and ref update.applied state`.
- [ ] T008 Persist one immutable decision per policy/update and index filtered reads in `models/ruleset/evaluation.go`. Follow [data-model.md](data-model.md) for `Evaluation.update ID`, `Evaluation.ruleset/revision and name snapshot`, `Evaluation.mode`, `Evaluation.rule IDs/results`, `Evaluation.outcome`, `Evaluation.failing checks/commits`, `Evaluation.verified signer key/identity`, `Evaluation.recorded author and committer`, `Evaluation.bypass kind`, `Evaluation.grant/request ID`.
- [ ] T009 Register foundation models in `models/init.go` and append an additive, empty-schema migration in `modelmigration/migrations.go`. Verify portable indexes, UTC times, repository object formats and upgrade behavior across supported databases.
- [ ] T010 Define the shared evaluator in `services/ruleset/evaluate.go`: use trusted actor, operation and PR facts, skip globally disabled or unmatched policies before opening Git objects, aggregate all matching decisions and fail closed on Active evaluation or evidence errors.

## Phase 3 · US1 · Set one policy across repositories (P1, MVP)

**Independent check** · Target two production repos and exclude a sandbox. Compare Evaluate and Active pushes, inherited settings and a merge requiring two legacy approvals alongside one ruleset approval.

- [ ] T011 [P] [US1] Cover scoped policy CRUD, nested validation, quota and inherited read-only origin through REST in `tests/integration/api_rulesets_test.go` against contracts/interfaces.md.
- [ ] T012 [P] [US1] Exercise SSH/HTTP, web edits, contents writes, branch/tag mutations, multi-batch denial and each PR merge strategy in `tests/integration/ruleset_write_test.go`. Compare actual ref OIDs and decision counts, including legacy protection and no-policy cases.
- [ ] T013 [US1] Implement per-ruleset create/delete/force, direct-write PR restriction, current-head approvals and named status requirements plus user/team/Admin/deploy credential bypass in `services/ruleset/ref_rules.go`. Recheck normal write permission and preserve every other policy and legacy gate.
- [ ] T014 [US1] Walk newly introduced commits once using quarantine objects in `modules/git/ruleset_commits.go`. Handle force updates, repository-reachable history on creation, deletion and annotated/non-commit tags. Verify GPG/SSH signatures by registered or instance key in `services/asymkey/ruleset.go`; record signer separately from author/committer.
- [ ] T015 [US1] Carry authenticated context across hook batches in `cmd/hook.go` and `modules/private/hook.go`; evaluate before legacy early returns in `routers/private/hook_pre_receive.go`, persist every decision before rejection and confirm changed refs in `routers/private/hook_post_receive.go`.
- [ ] T016 [US1] Gate direct branch and release-tag writes in `services/repository/branch.go` and `services/release/release.go`. Check both rename endpoints and correlate internal pushes with hook evidence.
- [ ] T017 [US1] Integrate eligibility and final-write checks in `services/pull/check.go` and `services/pull/merge.go`, including admin/automatic merges, trusted base and expected head, existing stale-review logic and latest statuses.
- [ ] T018 [US1] Implement scope-checked org/repo policy CRUD, inherited listing, token scopes and contract responses in `routers/api/v1/org/ruleset.go`, `routers/api/v1/repo/ruleset.go` and `modules/structs/ruleset.go`. Wire routes in `routers/api/v1/api.go` and register Swagger types.
- [ ] T019 [US1] Expose equivalent policy forms, source links and effective modes in `routers/web/web.go`, `templates/org/settings/rulesets.tmpl` and `templates/repo/settings/rulesets.tmpl`; localize labels in `options/locale/locale_en-US.json`. Default new policies to Evaluate.

## Phase 4 · US2 · Locate and remove a pushed credential (P1)

**Independent check** · Introduce a disposable marker in an intermediate commit and remove it at the tip. Confirm rejection, locate the masked finding from Git, then remove it from all new history and retry.

- [ ] T020 [P] [US2] Cover intermediate, root and merge additions, exact/over-limit text, binary files, custom expressions and all 40 catalog entries with synthetic fixtures in `services/ruleset/scan_test.go`.
- [ ] T021 [P] [US2] Check blocked REST/web evidence permissions, Git location and URL, unchanged ref, masking and clean retry in `tests/integration/ruleset_blocked_test.go`.
- [ ] T022 [US2] Implement the versioned 40-pattern catalog across all FR-008 families, instance toggles and ruleset selection in `services/ruleset/patterns.go`. Use the research.md release-review procedure for beta frequency ranking.
- [ ] T023 [US2] Stream untruncated added lines in `services/ruleset/scan.go` using the shared walk, first-parent merge diffs and postimage size/type. Share matches across policies and implement a reusable free-text sanitizer for evidence, reasons and diagnostics.
- [ ] T024 [US2] Store sanitized findings and register their migration in `models/ruleset/finding.go` and `modelmigration/migrations.go`. Follow [data-model.md](data-model.md) for `Finding.evaluation and rule ID`, `Finding.type`, `Finding.commit`, `Finding.path`, `Finding.1-based new-side line`, `Finding.opaque masked identifier`.
- [ ] T025 [US2] Add the scan rule to `services/ruleset/evaluate.go`. Return actionable Active rejection text and absolute blocked URL through `routers/private/hook_pre_receive.go`; keep Evaluate-only violations in Insights.
- [ ] T026 [US2] Serve scoped blocked evidence at the contracted REST and web paths via `routers/api/v1/repo/ruleset.go`, `routers/web/web.go` and `templates/repo/rulesets/blocked.tmpl`. Render only sanitized evidence.

## Phase 5 · US3 · Review an exception that survives a rebase (P2)

**Independent check** · Submit a rejected push for review, race two decisions, then rebase and retry twice. Verify grant use only for the original scope before expiry and confirm delivery in inbox and email.

- [ ] T027 [P] [US3] Exercise blocked/request/decision REST contracts, race and idempotency, permission revocation and exact seven-day/24-hour boundaries with controlled time in `tests/integration/api_ruleset_request_test.go`.
- [ ] T028 [P] [US3] Exercise multi-policy Git push options, rebase, scope, unchanged rejected ref and recipient/channel delivery in `tests/integration/ruleset_review_test.go`.
- [ ] T029 [US3] Implement idempotent submission, conditional first decision and scope/status/expiry indexes in `models/ruleset/request.go`; register the request and notification migrations in `modelmigration/migrations.go`. Follow [data-model.md](data-model.md) for `Bypass request and grant.request ID`, `Bypass request and grant.rejecting evaluation`, `Bypass request and grant.ruleset/repo/full branch`, `Bypass request and grant.authenticated requester ID`, `Bypass request and grant.reason`, `Bypass request and grant.created/deadline`, `Bypass request and grant.state`, `Bypass request and grant.reviewer/comment`, `Bypass request and grant.decision time`, `Bypass request and grant.approval expiry`.
- [ ] T030 [US3] Authorize submission against rejecting contributor and configured teams, mask free text, recheck current reviewer membership and check scoped time windows on every bypass in `services/ruleset/review.go` and `services/ruleset/evaluate.go`. Link each use to its decision.
- [ ] T031 [US3] Implement post-commit inbox and mail dispatch in `services/notify/ruleset.go`, `services/uinotification/ruleset.go` and `services/mailer/ruleset.go`. Commit intents with submission/decision; include masked summary, reason and authorized link. Follow [data-model.md](data-model.md) for `Notification intent and resolution.durable event/recipient/channel key`.
- [ ] T032 [US3] Add submission, filtered list/detail and decision endpoints in `routers/api/v1/repo/ruleset.go`; wire web actions in `routers/web/web.go` and `templates/repo/rulesets/request.tmpl`, including preapproval scope/duration, expiry and linked history. Link submission from `templates/repo/rulesets/blocked.tmpl`.
- [ ] T033 [US3] Consume ruleset.bypass-reason after recording each eligible rejection in `routers/private/hook_pre_receive.go`. Return individual request links while preserving denial.

## Phase 6 · US4 · Run the release workflow (P2)

**Independent check** · Push a version commit and release tag with a writable repository automatic token. Inspect Actions bypass on each, then add a matching non-exempt Active policy and verify rejection.

- [ ] T034 [P] [US4] Exercise branch/tag release, other-policy denial, read-only and wrong-repository credentials, and untrusted identity declarations in `tests/integration/ruleset_actions_test.go`.
- [ ] T035 [US4] Resolve automatic task-token identity and current repository write permission from authenticated context in `services/ruleset/actions.go`; integrate the listing-specific bypass and Gitea Actions evidence in `services/ruleset/ref_rules.go`.

## Phase 7 · US5 · Require an external policy decision (P2)

**Independent check** · Register, test and bind a check. Hold a result across a PR head change. Verify only current trusted success allows merge and invalid responses surface safely in checks and evaluation evidence.

- [ ] T036 [P] [US5] Test admin CRUD/test, owner binding, stale revisions, fork heads and late or spoofed statuses in `tests/integration/api_ruleset_check_test.go`.
- [ ] T037 [P] [US5] Test signed bytes, outbound policy/proxy, redirects, timeout, bounded previews, response states and retry schedule against contracts/interfaces.md in `services/ruleset/delivery_test.go`.
- [ ] T038 [US5] Implement registration, encrypted credentials and owner-approved revision bindings in `models/ruleset/check.go`; invalidate trust on removal/replacement or secret/URL changes. Follow [data-model.md](data-model.md) for `Check registration and trusted binding.repo ID`, `Check registration and trusted binding.normalized name`, `Check registration and trusted binding.URL`, `Check registration and trusted binding.encrypted secret`, `Check registration and trusted binding.revision`, `Check registration and trusted binding.creator`, `Check registration and trusted binding.timestamps`, `Check registration and trusted binding.policy`, `Check registration and trusted binding.repo`, `Check registration and trusted binding.registration ID`.
- [ ] T039 [US5] Persist idempotent events and recoverable leased work in `models/ruleset/delivery.go`; register check/binding/delivery migrations in `modelmigration/migrations.go`. Follow [data-model.md](data-model.md) for `Check delivery.registration revision`, `Check delivery.event ID`, `Check delivery.repo`, `Check delivery.ref`, `Check delivery.before/after`, `Check delivery.optional PR and head repo/SHA`, `Check delivery.pusher`, `Check delivery.state`, `Check delivery.attempt count`, `Check delivery.next attempt`, `Check delivery.lease`, `Check delivery.latency`, `Check delivery.safe diagnostic`, `Check delivery.published status ID`, `Check delivery.event/registration key`.
- [ ] T040 [US5] Implement shared real/sample HMAC-SHA256 POST and response parsing in `services/ruleset/delivery.go`. Enforce webhook egress restrictions at registration, connection and every redirect, preserve signed POST, sanitize bounded previews and validate details links per contract.
- [ ] T041 [US5] Queue selected push and PR head events, publish pending immediately and run leased deliveries off the write path in `services/ruleset/check_worker.go` and `services/pull/commit_status.go`. Persist terminal results, retry transient errors at 1/4/16 seconds and poll current pending verdicts with bounded backoff.
- [ ] T042 [US5] Publish ruleset/<name> and wake mergeability after persistence. Resolve trusted registration, current delivery and exact head again at merge in `services/ruleset/ref_rules.go`; expose safe result evidence in `templates/repo/issue/view_content/pull_merge_status_checks.tmpl` and evaluation records.
- [ ] T043 [US5] Wire scoped check CRUD/test and owner binding contracts into `routers/api/v1/repo/ruleset.go` and `routers/api/v1/org/ruleset.go`. Provide equivalent settings controls in `templates/repo/settings/rulesets.tmpl` and `templates/org/settings/rulesets.tmpl`, with write-only secrets.

## Phase 8 · US6 · Explain a policy decision (P2)

**Independent check** · Filter failed and bypassed attempts in both Insights views. Follow the retry to its decision. Compare rows and totals as a restricted organization member and as an anonymous public-repository reader.

- [ ] T044 [P] [US6] Test both Insights REST contracts, filters, pagination, anonymous read and private-repo totals in `tests/integration/api_ruleset_insights_test.go`.
- [ ] T045 [P] [US6] Verify historical authority snapshots and bounded pruning with pending requests and still-valid grants in `models/ruleset/retention_test.go`.
- [ ] T046 [US6] Query evidence with code visibility applied before filtering totals and pagination in `models/ruleset/insights.go`. Include per-rule outcomes, failed checks/commits, signer versus declared identities and bypass authority.
- [ ] T047 [US6] Implement Insights REST and web routes in `routers/api/v1/repo/ruleset.go`, `routers/api/v1/org/ruleset.go` and `routers/web/web.go`; render filters, masked detail and decision links in `templates/repo/rulesets/insights.tmpl` and `templates/org/rulesets/insights.tmpl`.
- [ ] T048 [US6] Schedule bounded retention and request expiry in `services/cron/ruleset.go`, preserving decision context for retained evidence, open requests and grants.

## Phase 9 · Polish and cross-cutting validation

Finish operator reporting and validate the integrated release.

- [ ] T049 [P] Implement conditional audit events for policy mutations, decisions and check registration/removal in `services/audit/ruleset.go`; wire each corresponding service mutation after commit.
- [ ] T050 Instrument FR-022 counts, median decision time, latency and failure rate with bounded labels in `modules/metrics/ruleset.go`. Report SC-001 adoption and SC-002 correction using confirmed retries, deduplicating repeated blocks transactionally in `models/ruleset/resolution.go` and registering its migration. Follow [data-model.md](data-model.md) for `Notification intent and resolution.open incident key (repo, actor, full branch, policy)`, `Notification intent and resolution.first confirmed successful update`, `Notification intent and resolution.corrected/bypassed classification`.
- [ ] T051 Document manual API rollout and operator options alongside `custom/conf/app.example.ini` and in the documentation project’s configuration cheat sheet; confirm the 40-pattern selection against available beta frequency data before release.
- [ ] T052 Register remaining DTOs in `routers/api/v1/swagger/ruleset.go`, run make generate-swagger and swagger-validate, check generated `templates/swagger/v1-swagger.generated.json`, run make fmt and applicable Go, JS, CSS and template linters.
- [ ] T053 Exercise contributor remediation and reviewer tracing in `tests/e2e/rulesets.test.ts`. Run the migration matrix, focused regressions and staging journeys in `specs/001-rulesets-push-protection/quickstart.md`; record confirmed ref OIDs and sanitized evidence for SC-003–005.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US4 and US5 build on US1. US3 follows US2 for rejected-push evidence and masking. US5 transport tests and registration can start after US1; delivery uses the shared sanitizer from US2. US6 can implement queries against seeded evaluations after the foundation; its full acceptance run uses US2, US3 and US5 evidence. Finish polish after the integrated stories. Serialize edits to shared routes, evaluator and migration registry.

| Story | Parallel example |
| --- | --- |
| US1 | Write the API contract cases alongside write-path integration cases. |
| US2 | Develop scanner fixtures alongside the blocked-page contract cases. |
| US3 | Develop decision-race cases alongside Git submission and delivery cases. |
| US4 | Prepare the release integration cases while US2 scanner fixtures are written after US1. |
| US5 | Develop transport cases alongside registration and merge contract cases. |
| US6 | Develop visibility contract cases alongside retention cases. |

## Implementation strategy

Deliver US1 through all write paths as the MVP, using its independent check before enabling an Active organization policy. Add US2 for the contributor remediation increment, then review, release automation and external verdicts. Run each story’s independent check before combining its evidence in Insights. Write listed acceptance tests before their implementation and verify the expected failure. Use seeded records to exercise reader views independently.
