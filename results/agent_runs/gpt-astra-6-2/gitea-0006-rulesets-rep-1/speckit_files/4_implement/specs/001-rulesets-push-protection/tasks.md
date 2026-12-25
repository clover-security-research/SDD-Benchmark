---
description: "Implementation tasks for Rulesets and Push Protection"
---

# Tasks: Rulesets and Push Protection

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [acceptance scenarios](quickstart.md). Paths below are repository-relative. Each [P] pair in the execution guide can run together after its prerequisites. Write the specified acceptance tests first and observe the missing behavior before implementing it.

## Phase 1: Setup

- [X] T001 Run `make help`, check the prerequisites in `docs/build-setup.md` and `docs/testing.md`, then trace every supported ref writer from `cmd/hook.go`, `services/pull/merge.go`, `services/repository/files/temp_repo.go` and `services/release/release.go` to its final publication point. Use that inventory for T012.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Load the global switch, detector defaults, timeout, retention and per-owner limit with FR-020 defaults in `modules/setting/ruleset.go` and `custom/conf/app.example.ini`. Apply the switch to enforcement, mutations and background work at their entry points.
- [X] T003 [P] Define and register policy and evaluation XORM records and indexes in `models/ruleset/ruleset.go` and `models/ruleset/evaluation.go`. Preserve policy snapshots and idempotent per-attempt/ref/policy evidence. Fields from [data-model.md](data-model.md): `Ruleset.ID`, `Ruleset.scope kind and organization or repository ID`, `Ruleset.name`, `Ruleset.mode`, `Ruleset.revision`, `Ruleset.repository include/exclude lists`, `Ruleset.branch or tag target and ref include/exclude lists`, `Ruleset.typed rule parameters`, `Ruleset.bypass principals`, `Ruleset.reviewer team IDs`, `Ruleset.creation/update times`. Fields from [data-model.md](data-model.md): `Evaluation.ID`, `Evaluation.attempt ID`, `Evaluation.time`, `Evaluation.repository ID`, `Evaluation.ruleset ID/revision and display name`, `Evaluation.operation`, `Evaluation.full ref`, `Evaluation.old/new object IDs`, `Evaluation.authenticated principal`, `Evaluation.outcome`, `Evaluation.exception authority and optional request ID`. Fields from [data-model.md](data-model.md): `Rule evidence.Evaluation ID`, `Rule evidence.rule kind`, `Rule evidence.pass/fail and reason`, `Rule evidence.offending object ID(s)`, `Rule evidence.approved and required review counts`, `Rule evidence.check requirements/results`, `Rule evidence.signer/key reference`, `Rule evidence.declared author and committer`, `Rule evidence.or finding IDs as appropriate`.
- [X] T004 Define and register the related tables and access paths in `models/ruleset/finding.go`, `models/ruleset/request.go`, `models/ruleset/incident.go` and `models/ruleset/external.go`. Keep protected material separate from shared projections and enforce the model's uniqueness constraints. Fields from [data-model.md](data-model.md): `Secret finding.Evaluation ID`, `Secret finding.pattern ID/type`, `Secret finding.commit`, `Secret finding.file path`, `Secret finding.one-based line`, `Secret finding.masked display and separate encrypted matched text`. Fields from [data-model.md](data-model.md): `Bypass request.ID`, `Bypass request.rejected evaluation and blocking ruleset`, `Bypass request.repository`, `Bypass request.full branch ref`, `Bypass request.requester`, `Bypass request.reason`, `Bypass request.submission time`, `Bypass request.assigned reviewer team IDs`, `Bypass request.state`, `Bypass request.reviewer`, `Bypass request.comment`, `Bypass request.decision time`, `Bypass request.request and grant deadlines`. Fields from [data-model.md](data-model.md): `Blocked incident.ID`, `Blocked incident.repository`, `Blocked incident.actor`, `Blocked incident.full ref`, `Blocked incident.first and latest blocked attempts`, `Blocked incident.opening time`, `Blocked incident.optional closing successful update and resolution type`. Fields from [data-model.md](data-model.md): `External check.ID`, `External check.repository ID`, `External check.name`, `External check.destination`, `External check.encrypted shared secret`, `External check.creation time`. Fields from [data-model.md](data-model.md): `External requirement binding.Ruleset ID`, `External requirement binding.requirement key`, `External requirement binding.repository ID`, `External requirement binding.approved external check ID`. Fields from [data-model.md](data-model.md): `Check delivery and result.Delivery ID`, `Check delivery and result.repository`, `Check delivery and result.check ID`, `Check delivery and result.ref`, `Check delivery and result.before/after object IDs`, `Check delivery and result.PR ID when present`, `Check delivery and result.event identity`, `Check delivery and result.pusher`, `Check delivery and result.attempts`, `Check delivery and result.due time`, `Check delivery and result.state`, `Check delivery and result.safe description/link`, `Check delivery and result.response status`, `Check delivery and result.diagnostic`, `Check delivery and result.timing`.
- [X] T005 Register the next versioned migration in `modelmigration/migrations.go` for T003–T004. Verify fresh installation and upgrade with `modelmigration/migrations_test.go` across the supported databases, with empty policy tables and existing branch protections intact.
- [X] T006 Carry a server-issued attempt ID, authenticated credential, repository, quarantine environment and trusted merge context across hook batches in `cmd/hook.go`, `modules/private/hook.go` and internal push environment construction in `services/pull/merge.go`. Preserve the reviewed source head separately from the proposed target OID.

## Phase 3: US1 — Set a common release policy (P1, MVP)

**Goal and independent test** — Stage a policy across two production repositories, exclude the sandbox, observe a permitted Evaluate violation in Insights, then activate once. Confirm every supported write path respects the inherited floor and stricter local requirements.

- [X] T007 [P] [US1] Exercise scoped CRUD, inherited reads, personal repositories, owner limits and atomic validation through the API in `tests/integration/ruleset_management_test.go`, following the management contract.
- [X] T008 [P] [US1] Exercise the common-policy scenario, HTTP/SSH multi-ref batches, direct writers, create/delete/force, current-head approvals/checks and signature outcomes in `tests/integration/ruleset_enforcement_test.go`. Assert stored outcomes and actual remote refs, including Disabled and Evaluate modes.
- [X] T009 [US1] Implement transactional CRUD, owner limit and revision changes in `models/ruleset/ruleset.go`. In `services/ruleset/policy.go` validate the whole definition and referenced scope IDs, start org policies in Evaluate, and resolve current ownership, repo globs, typed ref selectors, exclusions and dynamic default branch per the data model.
- [X] T010 [US1] Implement the management and inspection contract at both scopes in `modules/structs/ruleset.go`, `routers/api/v1/api.go`, `routers/api/v1/org/ruleset.go` and `routers/api/v1/repo/ruleset.go`. Enforce token scopes, code-read and owner/admin permissions, numeric IDs, inherited read-only access and specified response codes.
- [X] T011 [US1] Implement shared per-ref evaluation in `services/ruleset/evaluate.go` and incoming-history traversal in `services/ruleset/history.go`. Check creation/deletion/non-fast-forward, trusted PR merge and qualifying approvals, typed Actions/status success on the reviewed head and registered GPG, signing-enabled SSH or instance signatures on every incoming commit independently of commit email. Use research traversal rules, snapshot signer and declared identities, fail closed on incomplete Active evaluation and leave unbound external requirements unsatisfied.
- [X] T012 [US1] Integrate T011 before shortcuts in `routers/private/hook_pre_receive.go`, direct writers identified in T001, and readiness/final writes in `services/pull/merge.go`. After authorization, evaluate every applicable non-disabled policy on every ref, persist one decision each, then combine Active and legacy protections before publication. Revalidate PR target/source at write, keep previews side-effect free and report Evaluate violations only in Insights.
- [X] T013 [US1] Wire owner/admin CRUD forms, inherited labels and reader policy lists through `routers/web/web.go`, `templates/org/settings/rulesets.tmpl` and `templates/repo/settings/rulesets.tmpl`. Localize controls in `options/locale/locale_en-US.json`. Expose basic reader-safe repository evaluation history at the contracted Insights URL in `templates/repo/ruleset/insights.tmpl` for staged rollout.

## Phase 4: US2 — Keep credentials out of a branch (P1)

**Goal and independent test** — Reject a two-commit push whose tip removes a fixture credential. Check the unchanged ref and restricted path, commit and line details, then verify a cleaned retry succeeds.

- [X] T014 [P] [US2] Cover synthetic positives and negatives for all detectors, root/merge commits, new and existing refs, annotated tags, binary and inclusive 1 MiB limits in `services/ruleset/scan_test.go`.
- [X] T015 [P] [US2] Test an intermediate finding via real receive-pack in `tests/integration/ruleset_blocked_test.go`, including restricted page/API authorization after quarantine cleanup, masked shared output and successful compliant retry.
- [X] T016 [US2] Implement the versioned 40-pattern catalog covering FR-008 families in `services/ruleset/patterns.go` and combine enabled detectors with validated per-policy Go expressions. Stream added lines against first parent or empty tree using T011 in `services/ruleset/scan.go`, skip ineligible post-images, detect added private-key headers and share reads within a receive.
- [X] T017 [US2] Persist masked evidence and encrypted rejected matches before returning from `services/ruleset/evaluate.go`. In `routers/private/hook_pre_receive.go` return safe rule, ruleset, ref, path, line and blocked link. Track one open incident across retries and reconcile only published outcomes via `routers/private/hook_post_receive.go` and direct-writer success paths.
- [X] T018 [US2] Implement contracted blocked-detail API and page in `routers/api/v1/repo/ruleset.go`, `routers/web/repo/ruleset.go` and `templates/repo/ruleset/blocked.tmpl`. Check repository access and requester/current reviewer before decrypting. Centralize known-match redaction for shared text, logs and evidence in `services/ruleset/redact.go`.

## Phase 5: US3 — Review a fixture exception (P2)

**Goal and independent test** — Request review from a rejected push, race two reviewers, then retry a rebased commit. Verify one decision and notification, a reusable scoped approval, and rejection outside its scope or lifetime.

- [X] T019 [P] [US3] Test reason submission by page/API/push option, concurrent decisions, notifications and rebased retries in `tests/integration/ruleset_bypass_test.go`. Check conflicts, visibility, redaction and unchanged ref on submission.
- [X] T020 [P] [US3] Cover pending and grant boundaries with a controlled clock, repeat use and requester/repo/ref/ruleset mismatches in `services/ruleset/request_test.go`.
- [X] T021 [US3] Implement idempotent eligible request creation, conditional first decision and grant lookup in `services/ruleset/request.go` and `models/ruleset/request.go`. Derive scope from rejection, check team eligibility, enforce both deadlines on reads/writes and record request ID per authorized use in `services/ruleset/evaluate.go`. Preserve all other policy and permission checks.
- [X] T022 [US3] Wire the reason option via `modules/private/pushoptions.go` and `routers/private/hook_pre_receive.go` for each eligible rejected branch. Add submission and decision routes in `routers/api/v1/repo/ruleset.go` and `routers/web/repo/ruleset.go`, including reason form and reviewer UI showing grant scope, deadline and optional comment in `templates/repo/ruleset/blocked.tmpl`.
- [X] T023 [US3] Send deduplicated post-commit in-product and email notices from `services/notify/ruleset.go` and `services/mailer/ruleset.go` to eligible team members and the requester, with masked summary, reason, review link, decision and applicable expiry.

## Phase 6: US4 — Publish a release (P2)

**Goal and independent test** — Release with the workflow's write-authorized automatic token. Verify branch and tag evaluations identify Gitea Actions, while ordinary credentials with the same author and another blocking policy still reject the update.

- [X] T024 [P] [US4] Exercise release updates, unchanged legacy protections and the same-author negative control in `tests/integration/ruleset_release_test.go`.
- [X] T025 [P] [US4] Exercise typed actor matching, scoped deploy credentials, current team membership, repository admin role and write authority in `services/ruleset/actor_test.go`.
- [X] T026 [US4] Resolve listed user, org team, admin role, deploy key/token and Actions automatic token using current authority and authenticated identity in `services/ruleset/actor.go`. Integrate before grant/rule evaluation in `services/ruleset/evaluate.go` for pushes and merges. Snapshot bypass authority and render “bypassed by Gitea Actions” in `templates/repo/ruleset/insights.tmpl`.

## Phase 7: US5 — Require a policy service before merge (P2)

**Goal and independent test** — Test a signed sample, dispatch two PR heads and deliver results out of order. Confirm only success from the bound service for the current head permits merge and an ordinary same-name status cannot satisfy it.

- [X] T027 [P] [US5] Test registration, owner binding, replacement, signed test, fork PR targeting, pending redelivery, stale results and final merge gating via the contracted API in `tests/integration/ruleset_external_test.go`.
- [X] T028 [P] [US5] Use a controlled receiver in `services/ruleset/delivery_test.go` for exact signed bytes, redirects, proxy/egress, timeout, transient retries, invalid results and both diagnostic bounds.
- [X] T029 [US5] Implement scoped registration/removal, write-only encrypted secrets and authorized per-repository requirement bindings in `services/ruleset/external.go`. Add admin list/add/remove/test/redelivery routes and settings controls in `routers/api/v1/repo/ruleset.go` and `templates/repo/settings/rulesets.tmpl`. Expose owner binding selection in `templates/org/settings/rulesets.tmpl`.
- [X] T030 [US5] Schedule durable pending records before enqueue on accepted targeted new heads and applicable PR head changes in `routers/private/hook_post_receive.go`, direct publication paths and `services/pull/commit_status.go`. Select by destination policy and source head, deduplicate events and scope admin redelivery to an existing pending current-head delivery.
- [X] T031 [US5] Implement test and worker transport in `services/ruleset/delivery.go` per contracts/interfaces.md, including HMAC of exact payload, stable delivery ID, permitted signed redirects, timeout/backoff classification and safe bounded diagnostics. Isolate sample results, serialize superseding deliveries, persist worker-only authoritative results and project native statuses.
- [X] T032 [US5] Require success for the bound service, repo, context and current source head in `services/ruleset/evaluate.go` and recheck at merge. Display pending/failure, safe description, details link, diagnostics and authorized redelivery in the PR checks panel via `services/pull/commit_status.go` and `templates/repo/ruleset/check.tmpl`. Include safe service evidence in Insights.

## Phase 8: US6 — Trace an exception (P2)

**Goal and independent test** — Filter a bypassed release and a failed push at both scopes. Verify the bypass links to its authority, failures retain rule evidence and inaccessible repositories contribute neither rows nor counts.

- [X] T033 [P] [US6] Test all four filters, pagination, public/private visibility, linked decisions, masked summaries and historical snapshots at both web/API scopes in `tests/integration/ruleset_insights_test.go`.
- [X] T034 [P] [US6] Exercise the filtered release, failed update and review drill-down in `tests/e2e/ruleset-insights.test.ts` using semantic locators.
- [X] T035 [US6] Implement evaluation and request queries in `models/ruleset/insights.go`, applying membership/code-read before counts and pagination, newest time/ID ordering, and actor, ruleset, branch and outcome filters. Project masked reasons, comments, status, deadlines, per-rule evidence and linked evaluations.
- [X] T036 [US6] Wire both Insights and request-list contracts through `routers/api/v1/repo/ruleset.go`, `routers/api/v1/org/ruleset.go` and `routers/web/web.go`. Extend `templates/repo/ruleset/insights.tmpl` and add `templates/org/ruleset/insights.tmpl` with filters, authority, request history and eligible reviewer actions.

## Phase 9: Polish and cross-cutting concerns

- [X] T037 Implement batched history retention in `services/cron/tasks_extended.go` with clock-controlled tests in `services/cron/tasks_extended_test.go`. Preserve live requests/grants and minimal parents, and clean restricted material on repository deletion.
- [X] T038 Instrument FR-021 bounded-label metrics in `modules/metrics/ruleset.go` and configured mutation/decision auditing in `services/audit/ruleset.go`. Calculate median from decision times and terminal failures over completed service deliveries. Implement the SC-001/002 local 90-day measures using eligible organizations and distinct incidents, including unresolved and distinguishing bypassed from compliant published retries.
- [X] T039 Document operator settings, inherited/local coexistence, API management, restricted findings, branch grants and policy service setup in `custom/conf/app.example.ini` and `docs/rulesets.md`. Localize remaining UI text in `options/locale/locale_en-US.json`.
- [X] T040 Run `make fmt`, applicable Go/template/JS/CSS lint, `make generate-swagger` and Swagger validation using `Makefile`. Run the regression suites and multi-database migration checks listed in `specs/001-rulesets-push-protection/quickstart.md`.
- [ ] T041 Execute `specs/001-rulesets-push-protection/quickstart.md` in staging with Ostara and Lumen per the plan milestones. Check beta detector IDs and fixtures against the beta inventory, protocol interoperability and all write paths. Measure many-commit push latency and memory with overlapping policies, then verify SC-003–005 before release.

Staging verification is pending. The local checkout has no partner staging endpoint, credentials, or beta detector inventory. The catalog is covered by synthetic fixtures. A local one-iteration benchmark scanned 99 incoming commits with two overlapping policies in 1.64 seconds and allocated 9,092,576 bytes on linux/amd64. These figures measure scanner execution and cumulative Go allocations. Partner interoperability, peak receive-process memory and rollout outcomes require external verification.

## Dependencies and execution order

Setup → foundation → US1. US2, US4 and US5 build on US1. US3 also requires US2's rejected evaluation and blocked detail. US6 can exercise visibility with seeded records after the foundation and US1, then validate the linked live flows after US3–US5. Finish with Phase 9. Serialize changes to shared evaluator, router and template files when overlapping story work.

## Parallel execution examples

| Story | Independent work after its prerequisites |
| --- | --- |
| US1 | T007 management contracts alongside T008 ref enforcement |
| US2 | T014 detector fixtures alongside T015 receive and access checks |
| US3 | T019 review integration alongside T020 clock and scope cases |
| US4 | T024 release integration alongside T025 principal matching |
| US5 | T027 service lifecycle alongside T028 transport behavior |
| US6 | T033 HTTP visibility alongside T034 browser interactions |

## Implementation strategy

Deliver Phases 1–3 as the common-policy MVP and validate the staged-to-active transition before adding credential scanning. Deliver US2 next to complete both P1 stories. Add scoped exceptions, automated releases and external checks incrementally, verifying each independent scenario. Finish the filtered cross-repository views and run the release acceptance suite against the combined feature.
