---
description: "Implementation tasks for Gitea Rulesets and Push Protection"
---

# Tasks for Gitea Rulesets and Push Protection

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces.md](contracts/interfaces.md), and [quickstart.md](quickstart.md). Paths in the checklist are relative to the repository root. Proposed new files use the repository structure in the plan.

`[P]` marks work that can proceed alongside the peer tasks listed in the parallel examples once their prerequisites are complete. `[USn]` identifies a specification story. Each story has an independent acceptance scenario. The specification describes acceptance exercises, so the checklist schedules those exercises without assuming a test-first mandate.

## Phase 1 — Setup

- [X] T001 Run `make help`, read the applicable repository guides in `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`, and use the GitHub and GitLab precedents in `specs/001-rulesets-push-protection/research.md` to confirm the integration boundaries.
- [X] T002 Trace ref writers and trusted identities from `cmd/hook.go`, `routers/private/hook_pre_receive.go` and `routers/private/serv.go` through `services/repository/files/temp_repo.go`, `services/repository/branch.go`, `services/release/release.go` and `services/pull/merge.go`; identify the final publication and merge recheck points before wiring enforcement.

## Phase 2 — Foundation

- [X] T003 [P] Load and validate feature availability, built-in availability, timeout, retention and owner cap with FR-020 defaults in `modules/setting/ruleset.go`.
- [X] T004 [P] Define the XORM policy and evidence models in `models/ruleset/ruleset.go` and `models/ruleset/evaluation.go`, including canonical `Ruleset.ID`, `Ruleset.owner kind and ID`, `Ruleset.enforcement mode`, `Evaluation.operation identifier`, `Evaluation.repository`, `Evaluation.owner`, `Evaluation.policy ID and name snapshot`, `Evaluation.actor kind and ID`, `Evaluation.full ref`, `Evaluation.previous and proposed object IDs`, `Evaluation.outcome`, `Evaluation.typed rule evidence`, `Evaluation.granting actor or request ID` and `Evaluation.timestamp` in `data-model.md`. Enforce evaluation identity, snapshot history and query indexes at persistence time.
- [X] T005 Register the core models and empty upgrade schema in `models/init.go` and `modelmigration/migrations.go` after T004.
- [X] T006 Implement transactional CRUD and owner-count enforcement in `services/ruleset/policy.go` after T003–T005. Apply the canonical definitions in `data-model.md` for `Ruleset.name`, `Ruleset.enforcement mode`, `Ruleset.ref type`, `Ruleset.ref includes/excludes`, `Ruleset.organization repository includes/excludes`, `Ruleset.typed rules` (including approval thresholds, named checks and regex bounds), `Ruleset.bypass actor references` and `Ruleset.reviewer team IDs`. Default both scopes to Evaluate and preserve historical policy references on deletion.
- [X] T007 [P] Resolve live local and inherited rulesets with exclusion precedence, slash-aware globs, current default branch and distinct branch/tag namespaces in `services/ruleset/target.go` after T006.
- [X] T008 [P] Centralize owner/admin management, repository read authorization and safe inherited policy projections in `services/ruleset/access.go` after T006.

## Phase 3 — US1 · Set a policy across repositories (P1)

**Goal** — Manage layered policies and enforce ref, approval, signature and ordinary required-status rules across update surfaces.

**Independent test** — Apply an organization rule to two included repositories and exclude a sandbox. Repeat equivalent violating updates in Evaluate and Active, then exercise local and legacy restrictions, direct updates and approved merges with recognized signatures.

- [X] T009 [P] [US1] Add organization and repository settings CRUD and inherited owner display in `routers/web/org/rulesets.go`, `routers/web/repo/setting/rulesets.go`, `templates/org/settings/rulesets.tmpl` and `templates/repo/settings/rulesets.tmpl` using T006–T008.
- [X] T010 [P] [US1] Implement both scopes of the ruleset management contract with typed parameters, partial updates, pagination and shared visibility in `modules/structs/ruleset.go`, `routers/api/v1/org/rulesets.go` and `routers/api/v1/repo/rulesets.go`.
- [X] T011 [P] [US1] Extend key verification in `services/asymkey/commit.go` to resolve valid registered or instance GPG/SSH signers independently of commit email.
- [X] T012 [P] [US1] Add bounded, quarantine-aware introduced-commit traversal in `modules/git/ruleset.go` for creation, update, deletion, and peeled tags.
- [X] T013 [US1] Build the cumulative decision and evidence pipeline in `services/ruleset/evaluate.go` after T011–T012. Handle create, delete and force independently, require trusted PR context and minimum approvals, check ordinary named statuses on the current PR head, and record signer identity and failing commits through T004. Preserve existing protection outcomes and independent decisions for each matching policy.
- [X] T014 [US1] Wire the pre-receive batch verdict across hook chunks in `cmd/hook.go` and `routers/private/hook_pre_receive.go` after T013. Evaluate all matching ref/policy pairs under one trusted operation ID before rejecting the entire push and identify the blocking ruleset and rule.
- [X] T015 [US1] Wire final-object evaluation for web edits, contents writes, merges and direct ref operations in `services/repository/files/temp_repo.go`, `services/pull/merge.go`, `services/repository/branch.go` and `services/release/release.go` after T014. Bind the reviewed head to the merge context, recheck at the merge race boundary, and evaluate rename as paired deletion and creation before publishing.
- [X] T016 [US1] Register settings and CRUD routes, navigation and strings for T009–T010 in `routers/web/web.go`, `routers/api/v1/api.go` and `options/locale/locale_en-US.json`; expose basic evaluation outcome to policy managers for the Evaluate checkpoint.

## Phase 4 — US2 · Stop a credential before it lands (P1)

**Goal** — Block eligible findings before publication and give readers appropriately redacted finding details.

**Independent test** — Push synthetic matching content in a commit and remove it in the next commit of the same push. Confirm rejection before any ref moves, anonymous redaction, authenticated pusher reveal and acceptance of corrected history.

- [X] T017 [P] [US2] Implement configurable built-in pattern matching across the 40-pattern launch set and bounded custom pattern compilation in `services/ruleset/patterns.go`, using `Ruleset.typed rules` in `data-model.md`.
- [X] T018 [P] [US2] Enumerate eligible added text lines for every introduced commit in `modules/git/ruleset_diff.go`; apply the destination blob size limit, skip binaries, and handle root and merge commits as specified in research.
- [X] T019 [P] [US2] Persist linked findings, redacted evidence and separately loaded encrypted match bytes in `models/ruleset/finding.go`. Apply `data-model.md` definitions for `Finding.evaluation ID`, `Finding.pattern ID/type`, `Finding.commit ID`, `Finding.path`, `Finding.new-side line`, `Finding.redacted display fields` and `Finding.encrypted matched bytes`.
- [X] T020 [US2] Register finding storage in `models/init.go` and `modelmigration/migrations.go` after T019.
- [X] T021 [US2] Integrate scanner results with the evaluator after T017–T020 in `services/ruleset/evaluate.go` and `services/ruleset/scan.go`, reusing scan results within the operation. Render safe finding locations and blocked-push URLs in `routers/private/hook_pre_receive.go`.
- [X] T022 [US2] Implement shared redacted block details and fresh authorization for private, non-cacheable reveal in `services/ruleset/finding.go`, `routers/web/repo/blocked_push.go`, `templates/repo/blocked_push.tmpl` and `routers/api/v1/repo/blocked_push.go`; wire the contract routes in `routers/web/web.go` and `routers/api/v1/api.go`.

## Phase 5 — US3 · Review a temporary exception (P2)

**Goal** — Let the original contributor request a scoped exception and let an authorized reviewer make the first effective decision.

**Independent test** — Request a bypass, race approve and deny, approve a fresh request if needed, and retry with rewritten commits. Verify requester, repository, ruleset and branch isolation and both expiry cutoffs.

- [X] T023 [US3] Store requests and conditional decisions in `models/ruleset/bypass.go`; register the schema in `models/init.go` and `modelmigration/migrations.go`. Apply `data-model.md` definitions for `Bypass request.blocking evaluation ID`, `Bypass request.requester`, `Bypass request.repository`, `Bypass request.ruleset`, `Bypass request.branch`, `Bypass request.reason`, `Bypass request.creation and expiry`, `Bypass request.state`, `Bypass request.reviewer`, `Bypass request.decision time` and `Bypass request.comment`.
- [X] T024 [US3] Enforce rejection provenance, current reviewer access, idempotent submissions, expiry and live policy grants in `services/ruleset/bypass.go`; consume grants during branch-push evaluation and link the granting request in `services/ruleset/evaluate.go`.
- [X] T025 [P] [US3] Send redacted reviewer summaries and requester decisions after persisted transitions in `services/notify/notify.go`, `services/mailer/ruleset.go`, `models/activities/notification.go` and `templates/mail/ruleset_bypass.tmpl` after T024.
- [X] T026 [P] [US3] Implement bypass list, detail, submission and decision contracts in `routers/api/v1/repo/bypass_requests.go` and `routers/api/v1/api.go` after T024.
- [X] T027 [P] [US3] Add blocked-page request and review forms with permission-filtered status and decision views in `routers/web/repo/bypass_requests.go`, `routers/web/web.go`, `templates/repo/blocked_push.tmpl` and `templates/repo/bypass_requests.tmpl` after T024.
- [X] T028 [P] [US3] Negotiate and carry the bypass-reason push option in `cmd/hook.go` and `routers/private/hook_pre_receive.go` after T024. Submit requests only for eligible blocked branch evaluations and keep reasons out of Git rejection output.

## Phase 6 — US4 · Keep releases running (P2)

**Goal** — Recognize configured permanent bypass actors, including the automatic Actions token, for pushes and merges.

**Independent test** — Push a release branch update and tag with the automatic Actions token and repeat with a personal token from the same workflow. Verify attribution and cumulative protection.

- [X] T029 [P] [US4] Preserve authenticated user, automatic Actions and repository-scoped deploy identities in `routers/private/serv.go` and `services/ruleset/actor.go`, resolving configured users, teams and repository Admins from trusted membership and permission data.
- [X] T030 [P] [US4] Expose permitted actor types in settings and API payloads in `templates/repo/settings/rulesets.tmpl`, `templates/org/settings/rulesets.tmpl` and `modules/structs/ruleset.go`; use `Ruleset.bypass actor references` in `data-model.md` and T006 validation.
- [X] T031 [US4] After T029–T030, apply permanent actor grants to the granting policy during pushes and merges in `services/ruleset/evaluate.go`, record the grant and preserve ordinary authorization and other protections.

## Phase 7 — US5 · Require an external policy check (P2)

**Goal** — Register and test local check services and gate merges on authoritative success for the live registration and current PR head generation.

**Independent test** — Register and test a local fixture, update a targeted PR, then attempt merges with missing, pending, failed, stale and successful results. Verify spoofed ordinary statuses and sample tests cannot authorize merges.

- [X] T032 [US5] Implement registration and run storage in `models/ruleset/external_check.go` and `models/ruleset/external_run.go`; register schema in `models/init.go` and `modelmigration/migrations.go`. Apply `data-model.md` definitions for `External check.ID`, `External check.repository ID`, `External check.name`, `External check.destination`, `External check.encrypted shared secret`, `External run.registration and repository IDs`, `External run.ref`, `External run.previous/current object IDs`, `External run.PR ID and generation`, `External run.source actor`, `External run.delivery count`, `External run.next attempt`, `External run.state`, `External run.safe description/link` and `External run.restricted diagnostics`; deactivate runs on removal and guard superseded writes.
- [X] T033 [US5] Implement signed JSON POST, typed replies, bounded safe response handling and proxy-aware outbound policy on each approved same-origin redirect in `services/ruleset/delivery.go`, using `modules/egress` and the signing convention in `services/webhook/deliver.go`. Support sample and live limits from the external service contract.
- [X] T034 [US5] Implement admin registration, removal, listing and sample tests in `services/ruleset/external_check.go` after T032–T033, with no live run on connection testing.
- [X] T035 [P] [US5] Persist and enqueue idempotent runs on accepted ref and PR open/head events in `services/notify/notify.go` and `services/ruleset/external_queue.go` after T034; recover undispatched rows, schedule bounded pending/transient retries and keep delivery off mutation paths.
- [X] T036 [P] [US5] Resolve required names per target repository and gate merges on live authoritative runs in `services/ruleset/external_gate.go` and `services/pull/merge.go` after T034; integrate with the evaluator in `services/ruleset/evaluate.go` using the same T032 run contract and the existing merge race recheck.
- [X] T037 [P] [US5] Wire external management and test routes and forms in `routers/api/v1/repo/external_checks.go`, `routers/web/repo/setting/external_checks.go`, `templates/repo/settings/external_checks.tmpl`, `routers/api/v1/api.go` and `routers/web/web.go` after T034; return bounded test output and keep shared secrets write-only.
- [X] T038 [US5] After T035–T036, project safe current-run status under the reserved namespace and permission-filtered failure details in `services/ruleset/external_status.go`, `routers/web/repo/ruleset_checks.go` and `templates/repo/ruleset_checks.tmpl`, mounting the result in the PR checks panel.

## Phase 8 — US6 · Inspect enforcement and exceptions (P2)

**Goal** — Show traceable, permission-filtered policy outcomes and retain audit events under the configured audit policy.

**Independent test** — Generate pass, fail, bypass and evaluate-fail outcomes, decide a request, and filter both scopes by each supported dimension. Verify unreadable repositories are absent from totals and expired Insights disappear while audit events remain.

- [X] T039 [US6] Implement filtered repository and organization evaluation queries and safe evidence projection in `models/ruleset/evaluation.go` and `services/ruleset/insights.go`. Apply repository permissions before pagination totals and link authorized request decisions, signer evidence, redacted findings and safe check details.
- [X] T040 [P] [US6] Implement the Insights list and detail API contract in `routers/api/v1/repo/rule_insights.go`, `routers/api/v1/org/rule_insights.go` and `routers/api/v1/api.go` after T039.
- [X] T041 [P] [US6] Implement repository and organization read views and filters in `routers/web/repo/rule_insights.go`, `routers/web/org/rule_insights.go`, `templates/repo/rule_insights.tmpl`, `templates/org/rule_insights.tmpl` and `routers/web/web.go` after T039.
- [X] T042 [P] [US6] Register Insights retention, finding purge and bypass expiry in `services/cron/ruleset.go` and `models/ruleset/cleanup.go` after T032; wire repository and organization deletion through existing lifecycle paths and preserve audit retention.
- [X] T043 [P] [US6] Emit credential-free audit events for persisted policy changes, bypass decisions and external-check additions/removals in `services/ruleset/audit.go` via `services/audit/scoped.go` after T024 and T034. Connect emissions at the mutation boundaries after other edits to those boundaries are complete.

## Phase 9 — Polish and cross-cutting validation

- [X] T044 [P] Add bounded metrics for evaluation results, secret block types, request states and decision duration, check latency and failure, and first corrected or bypassed retry within the SC-006 window in `modules/metrics/ruleset.go` and `services/ruleset/metrics.go`.
- [X] T045 [P] Document instance defaults, the outbound policy and user-facing ruleset and bypass behavior in `custom/conf/app.example.ini` and `docs/rulesets.md`; complete UI strings in `options/locale/locale_en-US.json`.
- [X] T046 Run formatting and applicable lint targets via `Makefile`; regenerate and validate `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json` from the API contract changes.
- [X] T047 Execute `specs/001-rulesets-push-protection/quickstart.md` with synthetic fixtures. Check HTTP/SSH and server-side paths, equivalent enforcement across 340 repositories, compatibility on upgrade and the database matrix, and clean versus blocked receive latency. Run the applicable backend, integration and Playwright checks using `Makefile`.
- [ ] T048 Record acceptance outcomes and prepare the design-partner diagnosis, 90-day adoption and seven-day resolution measurements from SC-004–006 in `specs/001-rulesets-push-protection/quickstart.md`. Collect rollout measurements at the specified milestones.

## Dependencies and parallel examples

Setup → Foundation → US1 → US2 → US3 is the primary delivery sequence. US3 uses the blocked-push surface from US2, and its grant logic can be exercised against a non-secret rejection. US4 and US5 use the US1 decision pipeline. Complete shared evaluator, merge, route and hook edits in task order where branches of work meet. US6 uses the evidence and links produced by the previous stories. Polish follows the stories.

| Work | Example of concurrent tasks |
| --- | --- |
| Foundation | T003 and T004, then T007 and T008 after T006 |
| US1 | T009, T010, T011 and T012 after Foundation |
| US2 | T017, T018 and T019 after US1 |
| US3 | T025 through T028 after T024 |
| US4 | T029 and T030 after US1 and after any US2 or US3 writes to their files |
| US5 | T035, T036 and T037 after T034 and after prior story writes to shared files |
| US6 | T040 and T041 after T039, with T042 or T043 when their prerequisites are ready |
| Polish | T044 and T045, followed by generated artifacts and acceptance |

## Implementation strategy

1. Finish Setup, Foundation and US1 for the policy-management MVP. Validate inherited targeting and policy composition before adding push protection and external checks.
2. Add secret rejection and recovery, delegated review, authenticated actor grants and external checks. Run each story's acceptance scenario as its increment lands.
3. Deliver the complete read and retention surfaces and verify the combined behavior with the quickstart. Track the rollout measures on their specified schedule.
