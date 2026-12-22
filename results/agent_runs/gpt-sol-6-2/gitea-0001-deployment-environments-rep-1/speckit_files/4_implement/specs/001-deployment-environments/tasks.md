---
description: "Implementation tasks for Deployment Environments & Approval Gates"
---

# Tasks — Deployment Environments & Approval Gates

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Scope** — Repository-scoped Actions deployment environments for the 1.28 opt-in release.

**Format** — `- [ ] Tnnn [P] [USn] Description with file paths`. Include the story label only in story phases. Tasks marked `[P]` can run alongside the tasks identified in the parallel examples once their prerequisites are complete. Field names in data-model citations follow the prose labels in the canonical table.

## Phase 1 — Setup

- [X] T001 Run `make help` using `Makefile`, review `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md`, and `docs/testing.md`, and prepare the disposable server, runner, identities, and audit archive described in `specs/001-deployment-environments/quickstart.md`. Use the GitHub and GitLab findings already recorded in `specs/001-deployment-environments/research.md`.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Add the default-off `ENABLE_DEPLOYMENT_ENVIRONMENTS` setting and audit key/archive configuration in `modules/setting/actions.go` and `custom/conf/app.example.ini`. Validate audit prerequisites for an enabled instance, keeping the dedicated integrity key outside the database.
- [X] T003 [P] Define and register environment, value, and policy storage in `models/actions/environment.go` and `models/actions/environment_value.go`; implement scoped value reads and writes with existing key validation and secret encryption from `models/secret/secret.go`. Use [data-model.md](data-model.md) for `Environment.Stable ID`, `Environment.repository ID`, `Environment.display name`, `Environment.canonical name`, `Environment.optional URL`, `Environment.policy revision`, `Environment.timestamps`, `Environment value.Environment ID`, `Environment value.normalized key`, `Environment value.kind`, `Environment value.encrypted secret or variable value`, `Protection policy.Environment ID and monotonic revision`, `Protection policy.assigned user/team IDs`, `Protection policy.quorum`, `Protection policy.wait duration`, `Protection policy.ref policy mode`, `Protection policy.branch patterns`, and `Protection policy.tag patterns`.
- [X] T004 [P] Define and register attempt and decision storage in `models/actions/deployment_attempt.go` and `models/actions/deployment_decision.go`. Implement idempotent binding, indexed deadlines and history, conditional transitions, revision checks, deduplicated effective votes, and durable hold intervals. Use [data-model.md](data-model.md) for `Deployment attempt.ID`, `Deployment attempt.repo/env IDs where known`, `Deployment attempt.target name snapshot`, `Deployment attempt.run/run-attempt/concrete job IDs`, `Deployment attempt.stable retry job identity`, `Deployment attempt.ref`, `Deployment attempt.commit SHA`, `Deployment attempt.workflow repo/path/revision and resolved caller chain`, `Deployment attempt.initiator`, `Deployment attempt.retry requester`, `Deployment attempt.policy revision`, `Deployment attempt.baseline SHA`, `Deployment attempt.gate class`, `Deployment attempt.status`, `Deployment attempt.reason`, `Deployment attempt.predecessor ID`, `Deployment attempt.evaluation/deadline/release/start/end times`, `Gate decision.Attempt ID`, `Gate decision.evaluation revision`, `Gate decision.gate`, `Gate decision.result`, `Gate decision.actor type/ID`, `Gate decision.time`, `Gate decision.reason`, and `Gate decision.optional originating decision for inherited votes`.
- [X] T005 [P] Add the `actions:environment` family and registered event/checkpoint storage in `models/audit/action.go` and `models/audit/environment_event.go`, and protect environment records from ordinary pruning in `models/audit/audit_event.go`. Use [data-model.md](data-model.md) for `Environment audit event.Repository scope`, `Environment audit event.sequence`, `Environment audit event.prior digest`, `Environment audit event.digest/key version`, `Environment audit event.actor and origin`, `Environment audit event.UTC timestamp`, and `Environment audit event.typed action and allowlisted metadata`.
- [X] T006 Register an additive migration in `modelmigration/migrations.go` and `modelmigration/v29/v370.go` after T003–T005. Match production model indexes and defaults, verify legacy org/repository values stay isolated, and add upgrade coverage in `modelmigration/v29/v370_test.go` as specified by the plan.
- [X] T007 Implement mandatory transactional event append and checkpoint enqueue in `services/audit/environment.go` after T002, T005, and T006. Authenticate the versioned canonical encoding with the dedicated key, serialize per-repository sequence updates, and enforce metadata allowlists. Implement ordered, retryable checkpoint publication and backlog reporting in `services/cron/tasks_actions.go`. Use [data-model.md](data-model.md) for transactional and checkpoint invariants on `Environment audit event.sequence`, `Environment audit event.prior digest`, `Environment audit event.digest/key version`, and `Environment audit event.typed action and allowlisted metadata`.

## Phase 3 — US1 — Isolate deployment credentials (P1, MVP)

**Goal** — Administrators manage targets and eligible jobs receive the target's values at dispatch.

**Independent test** — Create staging and production with conflicting repo/org defaults. Verify each targeted job receives its own overlay, an untargeted sibling receives only ordinary values, and disabled, missing, and fork targets present a scoped denial without exposing environment values. Delete an environment and check that historical attempts survive.

- [X] T008 [P] [US1] Add acceptance coverage for the workflow and Settings contracts in `tests/integration/actions_environment_test.go` before implementing US1. Exercise admin authorization, case-insensitive CRUD, write-only secrets, legacy value precedence, sibling and fork isolation, and failure to disclose values if start recording fails.
- [X] T009 [P] [US1] Parse literal scalar and mapping-name targets and report invalid declarations in `modules/actions/jobparser/model.go` and `modules/actions/jobparser/validate.go`.
- [X] T010 [P] [US1] Implement repository-scoped admin CRUD, revisioning, value replacement and removal, and transactional config audit in `services/actions/environment.go`. Preserve historical snapshots, terminate undispatched attempts on deletion, and expose secret keys only. Use [data-model.md](data-model.md) for deletion invariants on `Environment.Stable ID` and `Deployment attempt.target name snapshot`.
- [X] T011 [US1] Wire Settings → Environments with server-side admin checks, CSRF-protected forms and feedback in `routers/web/repo/setting/actions_environment.go`, `routers/web/web.go`, `templates/repo/settings/actions_environment.tmpl`, `templates/repo/settings/actions.tmpl`, and `options/locale/locale_en-US.json` after T010.
- [X] T012 [US1] Bind each concrete matrix or reusable-workflow job to an attempt in `services/actions/job_emitter.go` and `services/actions/deployment.go` after T009. Apply existing trust and prerequisite checks, persist request and denial reasons, and enforce attempt eligibility before ordinary queue selection in `services/actions/schedule_tasks.go`, preserving unrelated scheduling, concurrency and max-parallel behavior.
- [X] T013 [US1] Authorize the provisional claim and final payload against the same attempt, policy revision, current trust and gate eligibility in `services/actions/task.go` and `routers/api/actions/runner/runner.go` after T012. Serialize with edits and cancellation, record the durable start before returning the payload, and release failed undispatched claims via `services/actions/cleanup.go`. Overlay environment secrets and variables by kind only at handoff, preserving existing masking. Use [data-model.md](data-model.md) for `Deployment attempt.policy revision`, `Deployment attempt.status`, and `Deployment attempt.evaluation/deadline/release/start/end times`.
- [X] T014 [US1] Expose target status and denial reason in `routers/web/repo/actions/view.go`, `web_src/js/components/ActionRunJobView.vue`, `web_src/js/components/ActionStatusIcon.vue`, and `options/locale/locale_en-US.json` after T011–T013. Record outcomes via the runner update and cancellation entry points in `routers/api/actions/runner/runner.go` and `services/actions/cancel.go`, keeping terminal attempts closed to late decisions.

## Phase 4 — US2 — Review a production deployment (P1)

**Goal** — Eligible reviewers can inspect, approve, reject, and batch-approve deployment attempts.

**Independent test** — Require two votes. Verify the initiator contributes zero, an overlapping reviewer contributes one, and a second eligible voter releases the job. Reject another attempt and confirm it never receives a payload. Batch an eligible attempt with a closed one and check both results. Compare first-deployment context with a later deployment diff.

- [X] T015 [P] [US2] Add decision-contract acceptance coverage in `tests/integration/actions_environment_review_test.go` for quorum, lost eligibility, policy revisions, duplicate and stale submissions, late decisions, mixed batch results, and route scope.
- [X] T016 [P] [US2] Add the review flow from the run page with semantic locators in `tests/e2e/actions_environment_review.test.ts`. Verify that an eligible reviewer locates the commit and comparison and submits a decision, as called for by the plan and quickstart.
- [X] T017 [US2] Implement review policy writes, quorum and transactional decisions in `services/actions/deployment_review.go`, `services/actions/deployment.go`, and `services/actions/environment.go`. Resolve current named users/team members with repository write access, exclude the requester from approval, deduplicate voters, close on rejection, reevaluate on rule edits, and recount at release and dispatch. Wake existing scheduling when gates pass. Use [data-model.md](data-model.md) for `Protection policy.assigned user/team IDs`, `Protection policy.quorum`, `Gate decision.evaluation revision`, and `Gate decision.actor type/ID`.
- [X] T018 [US2] Pin the last successful baseline and resolved workflow revision in `services/actions/deployment_context.go`, distinguish first deployment from a missing historical Git object, and notify distinct eligible reviewers after commit in `services/actions/notify.go` after T017. Use [data-model.md](data-model.md) for `Deployment attempt.baseline SHA` and `Deployment attempt.workflow repo/path/revision and resolved caller chain`.
- [X] T019 [US2] Expose the review context and individual decisions in `routers/web/repo/actions/view.go`, `routers/web/repo/actions/environment.go`, `web_src/js/components/ActionRunView.ts`, and `web_src/js/components/ActionRunJobView.vue` after T018. Show outstanding gates, remaining quorum, and conflict refresh behavior.
- [X] T020 [US2] Implement pending lists and per-attempt batch results using the same decision service in `routers/web/repo/setting/actions_environment.go` and `templates/repo/settings/actions_environment.tmpl` after T017. Add both mutation routes in `routers/web/web.go` and strings in `options/locale/locale_en-US.json` after T019. Bind each submission's attempt ID and evaluation revision to the repository and route context, apply session and CSRF protection, and return generic unavailable results for out-of-scope IDs.

## Phase 5 — US4 — Reconstruct a deployment (P1)

**Goal** — Authorized auditors can reconstruct a deployment and verify the integrity of exported evidence. Operators can measure waiting time and outcomes.

**Independent test** — Reconstruct an approved and a rejected deployment from the audit log. Verify actor and item metadata for credential replacement and removal. Verify an export against an independent checkpoint and detect changed, missing or truncated covered events. Verify totals and wait times against attempt history. US3 extends the same check to retries.

- [X] T021 [P] [US4] Add audit, export and history acceptance coverage in `tests/integration/actions_environment_audit_test.go`, including unauthorized filters, value exclusion, protected retention, checkpoint coverage, and tampering.
- [X] T022 [P] [US4] Implement trusted checkpoint verification and export in `services/audit/environment_verify.go` and `services/audit/export.go`. Verify digest, sequence continuity and trusted prefix coverage, distinguishing an unanchored suffix. Use [data-model.md](data-model.md) for `Environment audit event.sequence`, `Environment audit event.prior digest`, and `Environment audit event.digest/key version`.
- [X] T023 [US4] Implement repository audit filters and verified evidence export with existing audit authorization in `routers/web/repo/setting/audit.go`, `routers/web/shared/audit/audit.go`, and `templates/repo/settings/audit_logs.tmpl` after T022. Filter by environment, attempt and commit, and show attributed configuration and lifecycle records including deleted targets.
- [X] T024 [US4] Add indexed per-environment counts by gate class and outcome, and persisted wait duration through gate satisfaction or terminal settlement, excluding ordinary queue time, in `models/actions/deployment_attempt.go`, `routers/web/repo/setting/actions_environment.go`, and `templates/repo/settings/actions_environment.tmpl`. Use [data-model.md](data-model.md) for `Deployment attempt.gate class` and `Deployment attempt.evaluation/deadline/release/start/end times`.

## Phase 6 — US3 — Enforce release timing and source policy (P2)

**Goal** — Ref restrictions, wait timers, and same-scope failed-job retries compose with review and produce auditable decisions.

**Independent test** — Allow one branch or tag and deny another before notifications. Verify release only after both timer and review pass in either order and across a restart. Retry a failed deployment with unchanged scope and then with changed policy or ineligible reviewers, and inspect the provenance.

- [X] T025 [P] [US3] Add policy and retry acceptance coverage with controllable time in `tests/integration/actions_environment_policy_test.go` and `services/actions/rerun_test.go`, covering both gate orders, restart, rule edits, retry requester exclusion and retry evidence.
- [X] T026 [P] [US3] Implement typed branch/tag policy validation and case-sensitive exact or slash-aware glob matching in `services/actions/deployment_ref.go`. Use the actual persisted ref, denying unsupported ref types in restricted mode. Use [data-model.md](data-model.md) for `Protection policy.ref policy mode`, `Protection policy.branch patterns`, `Protection policy.tag patterns`, and `Deployment attempt.ref`.
- [X] T027 [US3] Integrate ref denial before reviewer notification, concurrent timer/review evaluation, durable deadline recovery, bounded reconciliation, revision resets and scheduler wake-up in `services/actions/deployment.go`, `services/actions/deployment_review.go`, and `services/cron/tasks_actions.go` after T026. Record system gate results and persist wait time. Use [data-model.md](data-model.md) for `Protection policy.wait duration`, `Deployment attempt.evaluation/deadline/release/start/end times`, `Gate decision.gate`, and `Gate decision.result`.
- [X] T028 [US3] Add separate branch and tag controls, wait duration, and visible reasons and deadlines in `services/actions/environment.go`, `routers/web/repo/setting/actions_environment.go`, `templates/repo/settings/actions_environment.tmpl`, `web_src/js/components/ActionRunJobView.vue`, and `options/locale/locale_en-US.json` after T027.
- [X] T029 [US3] Integrate authorized failed-job retries in `services/actions/rerun.go` and `services/actions/deployment_retry.go` after T027. Create a new attempt, recheck trust and ref policy, compare the full retry scope, and carry forward only eligible independent approvals and an elapsed wait under matching scope. Record inheritance, requester and transition evidence through the existing audit path. Use [data-model.md](data-model.md) for `Deployment attempt.stable retry job identity`, `Deployment attempt.retry requester`, `Deployment attempt.predecessor ID`, and `Gate decision.optional originating decision for inherited votes`.

## Phase 7 — Polish and cross-cutting validation

- [X] T030 Document operator enablement, trusted checkpoint verification, retention and backlog interpretation, and repository workflows in `docs/development.md` and `custom/conf/app.example.ini`, including the required independent archive.
- [ ] T031 Run formatting and affected Go, JS, and template lints plus focused migration, backend, integration and e2e checks using `Makefile`. Exercise `specs/001-deployment-environments/quickstart.md` and record pilot evidence against SC-001–005, including per-attempt hold times, complete protected-start records and the first-attempt reviewer completion rate. Capture UI before/after screenshots per repository PR guidance.

## Dependencies and execution order

- T001 → Foundation (T002–T007) → US1. US1 is the first independently demonstrable increment.
- US1 → US2 for persisted job attempts, dispatch checks and settings routes. US2 → US4 for end-to-end reconstruction of review decisions. US2 → US3 for composing approval with timer and ref gates.
- The US3 policy/retry implementation and US4 evidence export can proceed together after US2 when the shared settings/history files are coordinated. T028 follows T024 to avoid overlapping edits. T031 includes a US4 regression check using US3 retries.
- Write story acceptance coverage before the corresponding behavior and run it at the story checkpoint.

## Parallel examples

- **Foundation** — T002–T005 can start together. T006 waits for the storage definitions.
- **US1** — T008, T009 and T010 touch separate files and can start together.
- **US2** — T015 and T016 cover server and browser contracts in separate suites.
- **US4** — T021 and T022 can start together. After those, T023 and T024 can proceed together.
- **US3** — T025 and T026 can start together. After T027, T028 and T029 can proceed together.

## Implementation strategy

Validate US1 as the MVP with the default-off setting, settings CRUD, scoped dispatch and foundational audit recording. Add US2 for human review, US4 for audit verification and measurement, and US3 for ref policy, wait timers and safe retries. Complete the full quickstart and pilot checks before the 1.28 opt-in rollout.

## Implementation validation

- The build, formatting, Go lint, JavaScript and TypeScript lint, template lint, and focused Go tests passed.
- The disposable SQLite instance used test identities, a registered mock runner speaking the runner RPC, and a separate checkpoint directory. The integration checks covered repository authorization, write-only credentials, runner payload isolation, approval and rejection, stale and duplicate submissions, an audit-start failure, and checkpoint tampering and truncation.
- The two timer orderings each persisted at least 40 seconds of simulated gate waiting. The protected runner scenario recorded gate evaluation before its single successful handoff. These checks provide automated evidence for SC-001, SC-002, SC-003, and SC-005.
- Chromium located the deployment commit and first-deployment context and submitted an approval. The dark-theme comparison shows an ordinary job on the left and the held deployment on the right, both captured at 4× device scale. [Review comparison](review-comparison.png)
- T031 remains open for the human pilot. No pilot reviewers were available to measure SC-004 or log per-attempt hold times from a human pilot.
