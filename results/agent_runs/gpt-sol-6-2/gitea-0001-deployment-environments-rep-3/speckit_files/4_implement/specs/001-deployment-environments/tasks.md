# Tasks — Deployment Environments & Approval Gates

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths are relative to the repository root. **[P]** identifies tasks that can run alongside the companion work listed below once their prerequisites are complete. **[USn]** identifies the acceptance story. Paths for new files are proposed implementation locations.

## Phase 1 — Setup

- [X] T001 [P] Add the default-off Actions opt-in from the interface contract in `modules/setting/actions.go` and `custom/conf/app.example.ini`.
- [X] T002 [P] Preserve literal environment targets in executable job definitions and reject unsupported declarations even when the feature is disabled in `modules/actions/jobparser/model.go`, `modules/actions/jobparser/validate.go` and `modules/actions/jobparser/workflow_call.go`.

## Phase 2 — Foundation

- [X] T003 [P] Define and register repository environments and policy storage in `models/actions/environment.go`. Apply the canonical rules in `data-model.md` for `Environment.ID`, `Environment.repository owner`, `Environment.display name`, `Environment.normalized key`, `Environment.URL`, `Environment.policy revision`, `Environment.values revision`, `Environment.timestamps`, `Environment.deletion marker`, `Protection policy.Environment ID`, `Protection policy.revision`, `Protection policy.wait duration`, `Protection policy.review threshold`, `Protection policy.typed exact/glob ref patterns` and `Protection policy.reviewer user/team IDs`.
- [X] T004 [P] Define and register deployment and decision storage and indexes in `models/actions/deployment.go`. Apply `data-model.md` to `Deployment.ID`, `Deployment.repo/run/run-attempt/job IDs`, `Deployment.concrete job execution`, `Deployment.environment ID`, `Deployment.target-name snapshot`, `Deployment.original and retry actor IDs`, `Deployment.full ref`, `Deployment.commit`, `Deployment.workflow source repo/path/revision/digest`, `Deployment.reviewed-input digest and version`, `Deployment.policy and values revisions`, `Deployment.prior failed deployment ID`, `Deployment.review baseline commit`, `Deployment.hold/deadline/start/end timestamps`, `Deployment.status`, `Deployment.reason code`, `Gate decision.Deployment ID`, `Gate decision.gate kind`, `Gate decision.policy revision`, `Gate decision.decision`, `Gate decision.actor`, `Gate decision.time` and `Gate decision.source decision ID`.
- [X] T005 [P] Define, register and implement transactional scoped values in `models/actions/environment_value.go` using existing Actions validation and encryption. Apply `data-model.md` to `Scoped secret / variable.Environment ID`, `Scoped secret / variable.canonical Actions key`, `Scoped secret / variable.value type`, `Scoped secret / variable.ciphertext` and `Scoped secret / variable.text`. Atomically update the owning values revision and expose metadata for secrets.
- [X] T006 [P] Add mandatory transactional audit append in `models/audit/environment_event.go` and `services/audit/environment_event.go`, including the versioned per-instance HMAC chain and protection from general retention. Apply `data-model.md` to `Audit event.actor`, `Audit event.timestamp`, `Audit event.origin`, `Audit event.repository scope`, `Audit event.environment identity`, `Audit event.event type`, `Audit event.deployment`, `Audit event.job`, `Audit event.commit`, `Audit event.sequence`, `Audit event.previous digest`, `Audit event.key version` and `Audit event.HMAC`. Keep signing material outside the audit database and require audit persistence even with general auditing disabled.
- [X] T007 Add the next additive 1.28 schema migration in `modelmigration/migrations.go` and its versioned migration directory, selecting the next migration number from the registry. Use `modelmigration/migrations_test.go` to verify new installs and upgrades across supported databases.

## Phase 3 — US1 Isolate deployment credentials (P1, 1.28)

**Goal** — Administer repository environments and deliver scoped values to eligible jobs.

**Independent test** — Configure staging and production with distinct dummy values. Confirm scoped and untargeted payloads, write-only secret management, and visible failures for disabled, missing and untrusted targets.

- [X] T008 [P] [US1] Add workflow contract cases to `modules/actions/jobparser/roundtrip_test.go` and runner integration cases in `tests/integration/actions_environments_test.go` for scope, held and untargeted payloads, untrusted forks even after fork approval, missing and disabled targets, distinct matrix attempts and concurrent claim. Use protected-hold cases when the review and timing phases are available.
- [X] T009 [P] [US1] Add repository admin environment, rule and value management in `services/actions/environment.go`. Validate identities and ref policies on save, preserve IDs on rename, remove live values and end pending attempts on deletion, and append redacted configuration events transactionally.
- [X] T010 [P] [US1] Persist a deployment with provenance and a target snapshot wherever targeted concrete jobs are materialized, including initial, deferred matrix and reusable jobs, in `services/actions/notifier_helper.go` and `services/actions/workflow.go`. Use `data-model.md` for `Deployment.concrete job execution` and `Deployment.target-name snapshot`.
- [X] T011 [US1] Connect ordinary readiness, target resolution and trusted provenance to deployment status in `services/actions/schedule_tasks.go` and `services/actions/deployment.go`. Fail disabled, unknown and untrusted targets visibly and propagate terminal outcomes through existing dependency and run handling. Record request and eligibility outcomes.
- [X] T012 [US1] Enforce release in `models/actions/task.go` and `services/actions/task.go`. Serialize assignment and the authorized value snapshot with target and policy mutation, apply target values over lower scopes for the eligible leaf, preserve reserved credentials and recover failed payload assembly. Persist and audit successful assignment and reconcile completion, timeout and cancellation idempotently against the exact task and attempt. Expose a readiness/claim gate check for subsequent phases and withhold release whenever a configured gate has yet to pass.
- [X] T013 [US1] Wire administrator-protected, CSRF-checked settings in `routers/web/web.go` and `routers/web/repo/setting/environments.go` with `templates/repo/settings/environments.tmpl`, `templates/repo/settings/navbar.tmpl` and `options/locale/locale_en-US.json`. Expose target and status in `routers/web/repo/actions/view.go` and `templates/repo/actions/view.tmpl`.

## Phase 4 — US2 Review a specific deployment (P1, 1.28)

**Goal** — Review the exact change and record independent individual and batch decisions.

**Independent test** — Configure two approvals with overlapping user/team entries and exercise duplicate, initiator, ineligible, stale, rejection and mixed batch decisions. Verify workflow and commit evidence, comparison or fallback, and reviewer notification.

- [X] T014 [P] [US2] Cover distinct current reviewers and stale decisions in `services/actions/deployment_review_test.go` and individual/batch web contracts and the focused settings/run journey in `tests/e2e/actions-environments.test.ts`. Check per-selection outcomes and verify an eligible rejection prevents runner assignment.
- [X] T015 [US2] Implement the versioned canonical reviewed-input digest in `services/actions/deployment_digest.go` using `data-model.md` for `Deployment.reviewed-input digest and version`, `Deployment.workflow source repo/path/revision/digest` and `Deployment.policy and values revisions`. Resolve effective job, invocation and dependency inputs and use keyed digests for secret-bearing values where revisions are unavailable. Recompute before claim and invalidate review when inputs change.
- [X] T016 [US2] Implement transactional review entry and decisions in `services/actions/deployment_review.go` and connect readiness and claim reevaluation in `services/actions/deployment.go` and `models/actions/task.go`. Snapshot the last successful target commit, count currently eligible distinct humans, exclude both initiators, retain historical votes and audit decisions and terminal rejection. Enforce displayed revisions, idempotence and per-item batch authorization.
- [X] T017 [P] [US2] Notify currently eligible reviewers at initial review or policy revision using `services/actions/deployment_notify.go` and the existing notification stack. Link to the precise deployment and avoid duplicate delivery during scheduler reevaluation. Depends on T016.
- [X] T018 [P] [US2] Add exact-change evidence, quorum and approve/reject controls to `routers/web/repo/actions/deployment_review.go`, `templates/repo/actions/deployment_review.tmpl` and the run view. Handle first deployment and unavailable Git history, enforce existing read access and protect mutations with CSRF. Depends on T016.
- [X] T019 [P] [US2] Add selectable pending deployments and batch approval with per-deployment results in `routers/web/repo/setting/environment_reviews.go`, `templates/repo/settings/environment_reviews.tmpl` and `web_src/js/components/EnvironmentReviews.vue`. Avoid disclosing inaccessible deployments. Depends on T016.
- [X] T020 [US2] Register the individual and batch routes in `routers/web/web.go`, connect the pending review controls from `templates/repo/settings/environments.tmpl` and localize both review surfaces in `options/locale/locale_en-US.json`. Depends on T017–T019.

## Phase 5 — US3 Enforce release policies and retry safely (P1, 1.28)

**Goal** — Enforce typed ref and timer protections and reuse only still-valid approval evidence on retry.

**Independent test** — Compare an allowed branch with a same-commit denied tag. Approve before the deadline, restart during the hold and verify dispatch waits. Retry the same failed job with unchanged inputs, then change rules, values or reviewer eligibility and verify fresh review.

- [X] T021 [P] [US3] Add deterministic typed-ref, hold, reconciliation and digest/retry regression coverage in `services/actions/deployment_policy_test.go` and `services/actions/deployment_digest_test.go`. Verify timer edits, cancellation, target recreation and revoked eligibility with stale votes retained.
- [X] T022 [P] [US3] Implement typed exact/glob matching, persisted deadlines from original hold entry and bounded reconciliation logic in `services/actions/deployment_policy.go`. Apply `data-model.md` for `Protection policy.typed exact/glob ref patterns`, `Protection policy.wait duration` and `Deployment.hold/deadline/start/end timestamps`. Evaluate timer and quorum concurrently and persist gate evidence.
- [X] T023 [P] [US3] Implement reuse eligibility and linked decisions in `services/actions/deployment_retry.go` using `data-model.md` for `Deployment.prior failed deployment ID` and `Gate decision.source decision ID`. Require the same concrete job identity, environment, ref, commit, reviewed inputs and protection revision, currently eligible quorum and both initiator exclusions. Carry a completed unchanged wait when eligible and audit inherited approvals.
- [X] T024 [US3] Integrate policy saves, bounded scheduler reconciliation and claim reevaluation in `services/actions/environment.go`, `services/actions/schedule_tasks.go`, `services/actions/deployment.go` and `models/actions/task.go`. Invalidate votes on rule revision, recalculate edited timers and reconcile cancellation, deadline expiry and eligibility changes. Expose the deadline in `templates/repo/actions/deployment_review.tmpl`. Depends on T022.
- [X] T025 [US3] Connect reuse to the existing authorized retry entry points in `routers/web/repo/actions/view.go` and `services/actions/deployment_retry.go`. Create fresh deployments only for reexecuted executable jobs, recheck trust and ref, and display new outcome and reuse details in the run view. Depends on T023 and T024.

## Phase 6 — US4 Reconstruct a deployment (P1, 1.28)

**Goal** — Reconstruct outcomes from authorized audit history and detect alteration of anchored evidence.

**Independent test** — Trace environment configuration, secret replacement, approval and rejection using the audit filter. Verify the stream against a trusted checkpoint and detect edited, deleted and truncated anchored events.

- [X] T026 [P] [US4] Exercise the audit filter and export contract, authorized reconstruction and redaction in `services/audit/export_test.go`. Cover modification, deletion and truncation against a trusted checkpoint in `models/audit/environment_event_test.go`.
- [X] T027 [P] [US4] Register and expose the `actions:environment` category through `models/audit/action.go`, `routers/web/shared/audit/audit.go` and `options/locale/locale_en-US.json`. Preserve existing audit permissions and include correlated configuration, gate and distinct terminal outcomes. Run after T020 for the locale file.
- [X] T028 [P] [US4] Implement verified export and checkpoint comparison in `services/audit/export.go` and `cmd/doctor_audit.go`, registered through `cmd/doctor.go`. Report chain violations and an unanchored suffix and support protected external checkpoint storage per `research.md`.
- [X] T029 [US4] Verify event coverage against FR-008 in `services/actions/environment.go`, `services/actions/deployment.go`, `services/actions/deployment_review.go`, `services/actions/deployment_policy.go` and `services/actions/deployment_retry.go`. Fill any missing transactional events and verify success, rejection, failure and cancellation correlate to the exact attempt. Depends on T025, T027 and T028.

## Phase 7 — US5 Integrate change management and incident response (P2, 1.29)

**Goal** — Extend the core gate engine with shared environments, external decisions, emergency release and scoped REST operations.

**Independent test** — Hold two jobs in one run and release only the job with a valid matching decision. Exercise failed delivery, replay, authorized emergency release and shared grant/revocation, then verify API history and audit evidence.

- [X] T030 [P] [US5] Cover repository REST contracts in `tests/integration/api_actions_environments_test.go`, including permission parity, stale decisions, pagination, secret metadata and history fields.
- [X] T031 [P] [US5] Cover per-deployment callback authentication, mismatch, expiry, replay and rejected destinations, emergency authorization and shared grant/revocation in `tests/integration/actions_environment_extensions_test.go`.
- [X] T032 [US5] Register 1.29 schema and migration changes in `models/actions/environment.go`, `models/actions/environment_external_gate.go` and `modelmigration/migrations.go`. Implement `Environment.organization owner`, `Environment.explicit repository grants` and `Protection policy.external gate configuration` per `data-model.md`. Verify the upgrade from 1.28 with the migration harness.
- [X] T033 [P] [US5] Implement organization-owned target management and authorized grant/revocation in `services/actions/environment_sharing.go`, `routers/web/org/setting/environments.go` and `templates/org/settings/environments.tmpl`. Prevent local/shared collisions, enforce shared rules and recheck grants on review and claim. Depends on T032.
- [X] T034 [P] [US5] Implement external gate delivery and decision handling in `services/actions/deployment_external_gate.go` and `routers/api/v1/actions/environment_callback.go`. Enforce instance outbound destination and redirect policy, authenticate and atomically consume the expiring request identity for the pending deployment, gate and policy revision, and audit redacted requests and results. Hold or fail visibly on delivery errors. Depends on T032.
- [X] T035 [P] [US5] Implement instance-admin emergency release in `services/actions/deployment_emergency.go` and `routers/web/admin/deployment_emergency.go`. Require an incident reason, preserve target, trust, ref and terminal checks, record the bypassed gates and release through normal runner assignment. Depends on T032.
- [X] T036 [P] [US5] Implement the collection, target, scoped value, deployment-history and decision REST contracts in `routers/api/v1/repo/environments.go` and `modules/structs/action_environment.go`. Reuse existing auth middleware and the shared services for authorization and auditing. Depends on T032.
- [X] T037 [US5] Wire the extension gates and grant checks into `services/actions/deployment.go` and `models/actions/task.go`, register web and API routes in `routers/web/web.go` and `routers/api/v1/api.go`, and verify FR-008 external and emergency coverage. Run `make generate-swagger`. Depends on T033–T036.

## Phase 8 — Polish and release validation

- [X] T038 Document configuration and reviewer workflows, and the trusted checkpoint export schedule and integrity verification, in `docs/deployment-environments.md` and `custom/conf/app.example.ini`. Stage extension documentation for 1.29.
- [ ] T039 Run the applicable scenarios in `specs/001-deployment-environments/quickstart.md` for each release. Verify SC-001–SC-003 and collect SC-004/005 pilot evidence using reviewer first-attempt timing, per-environment hold median and p95, and protected production adoption against the cohort's 30-day inventory. Run relevant formatting, lint and test targets from `Makefile` and the supported database migration matrix.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4. US5 starts from the accepted 1.28 core in the 1.29 release. Run the applicable Polish work at each release checkpoint.
- T007 follows T003–T006. Story tests precede the corresponding implementation where possible. Compile-dependent fixtures can be written against the planned interfaces and run when those interfaces exist.
- US1 parallel example — T008 runner contract coverage, T009 admin service and T010 job materialization. T011 consumes T009 and T010, T012 establishes release, and T013 exposes the result.
- US2 parallel example — After T016, implement notification, individual review and batch review together using T017–T019. T020 integrates their shared routes, settings entry and locale.
- US3 parallel example — Implement the typed ref/timer engine and retry eligibility together with T022 and T023. Integrate scheduler and claim before retry entry-point wiring.
- US4 parallel example — T026 coverage, T027 audit filter and T028 verification can proceed on separate files after the prior story checkpoint.
- US5 parallel example — T030 and T031 exercise separate contracts. After T032, T033–T036 implement sharing, callback, emergency and API surfaces on separate files before T037 integrates them.

## Implementation strategy

1. Build Setup, Foundation and US1 for the MVP demo. Verify scope isolation, write-only settings and fail-closed targets.
2. Add reviews, then policy and retry, then audit reconstruction. Validate every story independently and complete all four P1 stories before the 1.28 release.
3. Add US5 and its release validation in 1.29. Use the existing runner protocol for both releases.


## Implementation validation

- This checkout already contains 1.29 migrations through 369. The additive core and extension migrations occupy slots 370 and 371.
- The focused migration test passed on SQLite, PostgreSQL 14, MySQL 8.4, and SQL Server 2019.
- The focused Go checks cover scoped runner payloads, held and refused jobs, review invalidation and retry reuse, grant revocation, callback replay and expiry, emergency release, API permissions, and audit checkpoint integrity.
- The Chromium settings and batch-review journey passed. The build, formatting, Go and frontend lint, template lint, and Swagger validation also passed.
- T039 requires pilot-team observations and a complete 30-day production deployment inventory for SC-004 and SC-005. No pilot evidence was available in this checkout.
