---
description: "Implementation checklist for Deployment Environments & Approval Gates"
---

# Tasks for Deployment Environments & Approval Gates

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Tasks marked [P] can run alongside the listed peers after their prerequisites are complete. The story acceptance scenarios define the validation work.

## Phase 1 — Setup

- [X] T001 Read the repository implementation guides in `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md` and `docs/testing.md`. Prepare the disposable runner and checkpoint validation setup from `specs/001-deployment-environments/quickstart.md` using a local `custom/conf/app.ini`.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Register the default-off Actions ENVIRONMENTS setting in `modules/setting/actions.go` and `custom/conf/app.example.ini`.
- [X] T003 [P] Implement the 1.28 records, validation and indexes in `models/actions/environment.go`, `models/actions/deployment_attempt.go` and `models/secret/environment_value.go`. Apply the definitions in `data-model.md` for `Environment.stable ID`, `Environment.repository ID`, `Environment.normalized name`, `Environment.display name`, `Environment.optional URL`, `Environment.protection revision`, `Environment.timestamps`, `Protection.Environment ID`, `Protection.monotonic revision`, `Protection.typed exact/glob ref rules`, `Protection.wait minutes`, `Protection.configured user/team IDs`, `Protection.review quorum`, `Environment value.Environment ID`, `Environment value.kind`, `Environment value.normalized name`, `Environment value.encrypted secret or variable value`, `Environment value.update time`, and `Deployment attempt.Attempt ID`, `Deployment attempt.repository/run/run-attempt/job IDs`, `Deployment attempt.stable expanded job identity`, `Deployment attempt.resolved environment ID/name`, `Deployment attempt.candidate ref and SHA`, `Deployment attempt.initiator and retry requester`, `Deployment attempt.prior attempt ID`, `Deployment attempt.workflow source repositories/paths/SHAs`, `Deployment attempt.review baseline SHA`, `Deployment attempt.execution fingerprint`, `Deployment attempt.policy revision/snapshot`, `Deployment attempt.state/reason`, `Deployment attempt.gate arrival/deadline`, `Deployment attempt.claim/task ID`, `Deployment attempt.terminal timestamp/result`.
- [X] T004 [P] Build transaction-aware environment audit insertion, authenticated sequencing, a durable checkpoint outbox and signed retention boundaries in `models/audit/environment.go` and `services/audit/environment.go`. Apply `data-model.md` definitions for `Audit event and checkpoint.actor`, `Audit event and checkpoint.time`, `Audit event and checkpoint.repository`, `Audit event and checkpoint.target`, `Audit event and checkpoint.attempt`, `Audit event and checkpoint.commit`, `Audit event and checkpoint.gate outcome`, `Audit event and checkpoint.rule/evidence context`, `Audit event and checkpoint.sequence`, `Audit event and checkpoint.previous digest`, `Audit event and checkpoint.authenticated digest`, `Audit event and checkpoint.external checkpoint/outbox state`. Publish manifests and checkpoints idempotently to the independently controlled store and verify its availability before enabling environments in `services/actions/init.go`.
- [X] T005 Register additive 1.28 schema migrations for T003–T004 in `modelmigration/migrations.go`. Verify upgrade and fresh schema registration on the plan's four databases.

## Phase 3 — US1 Configure a deployment target (P1, 1.28 MVP)

**Goal** — Repository administrators manage targets and isolated values. Eligible jobs receive their target overlay at claim.

**Independent test** — Create two targets with different values and run a job for each plus an untargeted control. Verify precedence, write-only secrets, audited CRUD and explicit outcomes for fork, disabled and unknown references.

- [X] T006 [P] [US1] Parse static target names and preserve malformed declarations as explicit failures in `modules/actions/jobparser/environment.go`. Carry target data with normalized job definitions in `services/actions/job_emitter.go`, including reusable leaves and matrix jobs.
- [X] T007 [P] [US1] Implement repository-admin target and scoped value CRUD in `services/actions/environment.go`. Enforce revision checking and target identity, record settings changes transactionally, and invalidate unstarted attempts on deletion or protection changes.
- [X] T008 [US1] Implement attempt transitions for dependency and condition readiness, trust and resolution in `services/actions/deployment.go`. Wire initial queueing, fork workflow approval, deferred matrix expansion, concurrency and restart reconciliation through `services/actions/schedule_tasks.go`, `services/actions/approve.go`, `services/actions/matrix.go` and `services/actions/concurrency.go`. Persist request, hold, denial and lifecycle audit context and propagate job outcomes to run and dependency status.
- [X] T009 [US1] Serialize claim, cancellation, policy invalidation and task completion in `services/actions/task.go` and `services/actions/cancel.go`. Bind one exact attempt to the reservation, confirm audit checkpoint before delivery, recover interrupted reservations idempotently and merge scoped values after reusable caller secret scoping in `services/actions/variables.go` and `services/actions/task.go`. Preserve existing runner RPC and token permissions.
- [X] T010 [P] [US1] Add Settings → Environments CRUD and scoped value forms in `routers/web/repo/setting/environments.go`, `routers/web/web.go`, `templates/repo/settings/environments.tmpl` and `options/locale/locale_en-US.json`. Reuse Actions settings navigation conventions.
- [X] T011 [P] [US1] Expose 1.28 repository environment and value resources from `contracts/interfaces.md` in `routers/api/v1/repo/environments.go`, `routers/api/v1/api.go` and `modules/structs/environment.go`, including pagination, revision conflicts, permission checks and secret metadata responses.

## Phase 4 — US2 Review a deployment (P1, 1.28)

**Goal** — Eligible reviewers decide on exact deployment evidence through the run page or API and approve explicit batches with per-item outcomes.

**Independent test** — Submit two production jobs requiring two reviewers. Check pinned evidence, self-review denial, one vote per person, per-job release, rejection, and membership or protection changes before claim.

- [X] T012 [P] [US2] Add decision persistence and migration in `models/actions/deployment_decision.go` and `modelmigration/migrations.go`. Apply the 1.28 definitions from `data-model.md` for `Decision.Attempt ID`, `Decision.evidence fingerprint`, `Decision.actor`, `Decision.gate`, `Decision.outcome`, `Decision.timestamp`, `Decision.source decision IDs for reused approval`.
- [X] T013 [P] [US2] Assemble pinned workflow sources, comparison against the latest successful target deployment in that repository and candidate changes without a baseline in `services/actions/deployment_evidence.go`. Persist the author exclusion set and canonical versioned execution fingerprint covering expanded job, workflow sources, matrix and resolved inputs, ref and commit. Use keyed digests for secret-bearing inputs and hold when evidence or identity attribution is unavailable.
- [X] T014 [US2] Implement actionable review holds, eligible reviewer notifications, quorum, rejection, evidence and policy checks, and current eligibility at decision and claim in `services/actions/deployment_review.go` and `services/actions/task.go`. Serialize decisions with release, preserve earlier votes and audit which votes counted. Keep unreachable quorum cancellable with an explanation.
- [X] T015 [P] [US2] Add pinned evidence, awaiting approval status and individual review on the run page and explicit batch review from environment settings in `routers/web/repo/actions/deployments.go`, `routers/web/repo/setting/environments.go`, `routers/web/web.go`, `templates/repo/actions/deployment.tmpl`, `templates/repo/settings/environments.tmpl` and `options/locale/locale_en-US.json`. Use CSRF-protected submissions and show each batch outcome.
- [X] T016 [P] [US2] Expose pending listing and individual review per `contracts/interfaces.md` in `routers/api/v1/repo/deployments.go`, `routers/api/v1/api.go` and `modules/structs/deployment.go`, reusing the review service for user-authenticated integrations with matching permissions and stale-decision handling.

## Phase 5 — US3 Enforce timing and ref policies (P2, 1.28)

**Goal** — Match typed deployment refs, enforce persisted waits and reuse review only on eligible unchanged retries.

**Independent test** — Compare an allowed tag and disallowed branch with the same short name, verify a wait alongside review across restart, then retry a failed job with and without still-valid review.

- [X] T017 [P] [US3] Implement typed exact/glob matching and persisted timer evaluation in `services/actions/deployment_policy.go`. Integrate with `services/actions/deployment.go` and `services/actions/schedule_tasks.go` to deny before notification, reconcile indexed deadlines after restart and require ref, wait and review at claim.
- [X] T018 [P] [US3] Add branch/tag and wait inputs to `templates/repo/settings/environments.tmpl` and display outstanding gates and deadline in `templates/repo/actions/deployment.tmpl` with labels in `options/locale/locale_en-US.json`. Use the policy representation already exposed by the repository environment API.
- [X] T019 [US3] Wire authorized retry from `routers/web/repo/actions/view.go` through `services/actions/rerun.go` and `services/actions/deployment_review.go` after T017. Create a fresh attempt, re-evaluate nonhuman gates, and carry approval provenance only from an executed failure with matching reviewed identity, fingerprint and revision and a currently eligible quorum accounting for the retry requester. Skip reused historical task results.

## Phase 6 — US4 Reconstruct a release (P2, 1.28)

**Goal** — Authorized auditors reconstruct decisions and detect unauthorized alteration or removal of retained records.

**Independent test** — Approve, reject and retry separate jobs, filter and export their evidence, then modify, remove and truncate records in a disposable copy. Verify each alteration is detected and authorized expiry still verifies.

- [X] T020 [P] [US4] Add scoped `actions:environment` search and export with historical reviewer and rule context in `services/audit/scoped.go`, `services/audit/export.go` and `routers/web/repo/setting/audit.go`. Preserve audit permissions and pagination.
- [X] T021 [P] [US4] Implement retained interval verification against independent manifests, trusted starting checkpoint and independently retained head in `services/audit/environment_verify.go`. Wire authorized pruning to publish the signed expiry boundary first in `services/audit/environment.go`.
- [X] T022 [US4] Expose verification to authorized auditors via `routers/web/repo/setting/audit.go`, `templates/repo/settings/audit_logs.tmpl` and `options/locale/locale_en-US.json` after T020–T021. Show evidence needed to trace a request to current hold or terminal result and derive hold duration.

## Phase 7 — US5 Coordinate approvals across systems (P3, 1.29)

**Goal** — Share authoritative targets, dispatch authenticated external gates, support recorded emergency overrides and expose attempt history.

**Independent test** — Resolve an inheritance collision and exercise external approval, rejection, unavailable delivery, stale or repeated decisions and eligible emergency release on separate attempts. Verify history and provenance.

- [X] T023 [US5] Add the 1.29 schema in `models/actions/environment_inheritance.go`, `models/actions/deployment_decision.go` and `modelmigration/migrations.go`. Apply `data-model.md` definitions for Environment.organization ID, Protection.external gate ID, `Decision.integration ID`, `Decision.skipped gates`, `Decision.reason for override`, and `Inheritance and external gate.explicit organization activation`, `Inheritance and external gate.repository applicability`, `Inheritance and external gate.shared environment ID`, `Inheritance and external gate.gate integration principal`, `Inheritance and external gate.destination`, `Inheritance and external gate.per-attempt delivery ID`, `Inheritance and external gate.decision credential digest`.
- [X] T024 [P] [US5] Implement serialized shared-name reservation and collision detection across activation, applicability changes and repository CRUD in `services/actions/environment_inheritance.go` and `services/actions/environment.go`. Resolve inherited jobs against the authoritative shared revision.
- [X] T025 [P] [US5] Implement gated outbound delivery in `services/webhook/deployment.go` and attempt-bound authenticated decisions in `services/actions/deployment_external.go`. Apply outbound policy, omit credentials from deployment context, audit request and result, and atomically consume the decision credential only for the configured principal and current pending gate. Re-evaluate delivery and decision on retry.
- [X] T026 [P] [US5] Implement emergency override in `services/actions/deployment_override.go` with an instance-admin principal, nonblank reason and durable evidence of skipped gates before release. Preserve trust, secret eligibility, ref and terminal checks at claim.
- [X] T027 [P] [US5] Implement paginated authorized deployment history and provenance projection in `services/actions/deployment_history.go`.
- [X] T028 [P] [US5] Add organization settings for shared target management, applicability and collision feedback in `routers/web/org/environments.go`, `templates/org/settings/environments.tmpl` and `routers/web/web.go` after T024.
- [X] T029 [P] [US5] Expose history, override and external-decision endpoints in `routers/api/v1/repo/deployments.go`, `routers/api/v1/api.go` and `modules/structs/deployment.go` after T025–T027.
- [X] T030 [US5] Integrate inherited resolution, external holds and override behavior with readiness, claim and retries in `services/actions/deployment.go`, `services/actions/task.go` and `services/actions/rerun.go` after T024–T027. Use shared state transitions and keep 1.29 routes out of 1.28.

## Phase 8 — Polish and cross-cutting validation

- [X] T031 [P] Document target syntax, setup, review and audit operation in `docs/usage/actions/deployment-environments.md`. Identify the 1.28 and 1.29 rollout boundaries.
- [X] T032 Regenerate and validate `templates/swagger/v1-swagger.generated.json` with `make generate-swagger` and `make swagger-validate` for each release's API scope.
- [X] T033 Run formatting and applicable Go, template and frontend lint targets from `Makefile`, run the relevant suites and execute `specs/001-deployment-environments/quickstart.md` for the applicable release. Verify claim concurrency and migrations on supported databases and evaluate the pilot criteria in `specs/001-deployment-environments/spec.md`.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → 1.28 validation. US4 can start its audit query and verification work once the foundation audit path exists. Its end-to-end checkpoint uses US1–US3 events. US5 builds on the validated 1.28 lifecycle, then repeats release validation with the 1.29 interfaces.

Foundation tasks T002–T004 can proceed together before T005. Keep changes to shared routing, task lifecycle and locale files ordered across phases. Within each story, finish persistence and service prerequisites before wiring dependent surfaces.

## Parallel execution examples

| Story | Tasks that can proceed together |
|---|---|
| US1 | T006 and T007 after foundation. T010 and T011 after T007. |
| US2 | T012 and T013 after US1. T015 and T016 after T014. |
| US3 | T017 and T018 after US2. T019 follows T017. |
| US4 | T020 and T021 after audit foundation. T022 follows both. |
| US5 | T024–T027 after T023. T028 and T029 can proceed together once their service prerequisites are ready. |

## Implementation strategy

Complete the foundation and US1 to demonstrate repository targets and isolated job values. Add US2–US4 and execute 1.28 validation before release. Deliver US5 and repeat validation for 1.29.

## Validation results

- The disposable SQLite instance used a separate checkpoint directory and a registered Gitea Runner. Staging, production and the untargeted control completed with the expected value isolation. Production denied the initiator's review, retained both eligible votes across a restart and reached the runner 63 seconds after gate arrival.
- The integration test covered the production runner RPC, reviewer access removal before claim and unchanged retry with counted approval provenance. The migration and claim tests ran on SQLite, PostgreSQL, MySQL and SQL Server. The database tests used local storage and a local issue index to isolate the database behavior.
- The 1.29 checks covered a shared name collision, authenticated HTTPS gate delivery, attempt-bound approval and rejection, conflicting redelivery, an unavailable destination and a recorded emergency release. Audit tests detected modification, middle deletion and suffix deletion, and verified signed expiry.
- The first local sample traced all four successful releases from request through result. It recorded gate duration and decision provenance for each release. The timed query demonstrated reconstruction from the local data. The administrator adoption rate and auditor walkthrough time still require a human pilot sample.
