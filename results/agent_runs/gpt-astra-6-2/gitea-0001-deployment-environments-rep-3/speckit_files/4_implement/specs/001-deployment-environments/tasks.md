---
description: "Implementation tasks for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [acceptance guide](quickstart.md).

Paths are relative to the repository root. Each story starts with its acceptance checks. Write the indicated checks first and observe the missing behavior before implementing it. Tasks marked `[P]` can run together in the groups listed below.

## Phase 1: Setup

- [X] T001 Inspect the runner, upgrade and integration harnesses against specs/001-deployment-environments/quickstart.md, list targets with `make help`, and prepare a disposable repository, test identities, runner, controlled clock and independently writable test journal for the scenarios.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Load the default-off switch in modules/setting/actions.go and document it and the witness storage settings in custom/conf/app.example.ini following docs/development.md.
- [X] T003 [P] Preserve the literal declaration through parsing, expansion and reserialization in modules/actions/jobparser/model.go and modules/actions/jobparser/jobparser.go. Distinguish omission from empty, mapping and expression forms and retain a diagnostic for unsupported declarations.
- [X] T004 [P] Register portable target, active-name, value and revision tables in models/actions/environment.go. Use existing secret encryption and Actions key validation. [data-model.md](data-model.md) defines `Environment.ID`, `Environment.owner type`, `Environment.owner ID`, `Environment.display name`, `Environment.normalized name`, `Environment.display URL`, `Environment.active state`, `Environment.policy revision`. [data-model.md](data-model.md) defines `Environment value.environment ID`, `Environment value.kind`, `Environment value.normalized Actions name`, `Environment value.secret ciphertext`. [data-model.md](data-model.md) defines `Protection policy.environment ID`, `Protection policy.revision`, `Protection policy.review-enabled flag`, `Protection policy.required distinct count`, `Protection policy.typed user/team IDs`, `Protection policy.wait duration`, `Protection policy.typed branch/tag exact or glob rules`.
- [X] T005 [P] Register immutable deployment identity, transition versions, baseline/history and deadline indexes in models/actions/deployment.go. Append the held status in models/actions/status.go, preserving all existing persisted codes. [data-model.md](data-model.md) defines `Deployment attempt.ID`, `Deployment attempt.repository`, `Deployment attempt.run`, `Deployment attempt.run attempt`, `Deployment attempt.concrete run-job row`, `Deployment attempt.logical job and matrix identity`, `Deployment attempt.parent deployment ID`, `Deployment attempt.task claim ID`, `Deployment attempt.declared name`, `Deployment attempt.resolved environment ID`, `Deployment attempt.owner snapshot`, `Deployment attempt.policy revision`, `Deployment attempt.workflow source/path/revision and caller chain`, `Deployment attempt.trusted ref type/name and source repository`, `Deployment attempt.commit`, `Deployment attempt.canonical inputs identity`, `Deployment attempt.initiator/retry requester/change author IDs`, `Deployment attempt.baseline SHA`, `Deployment attempt.status`, `Deployment attempt.reason`, `Deployment attempt.held/released/started/finished times`, `Deployment attempt.optimistic version`.
- [X] T006 [P] Register durable staged evidence and receipt records in models/audit/environment.go with stable snapshots and retention independent of ordinary audit pruning. Implement the event fields for all FR-009 event kinds. [data-model.md](data-model.md) defines `Audit event and receipt.sequence`, `Audit event and receipt.timestamp`, `Audit event and receipt.actor ID/name/type`, `Audit event and receipt.owner and affected repository snapshots`, `Audit event and receipt.target ID/name`, `Audit event and receipt.run/job/attempt IDs`, `Audit event and receipt.ref`, `Audit event and receipt.commit`, `Audit event and receipt.rule/revision`, `Audit event and receipt.reason/outcome`, `Audit event and receipt.source approvals`, `Audit event and receipt.time in hold`, `Audit event and receipt.value kind/name`, `Audit event and receipt.stream identity`, `Audit event and receipt.canonical payload digests`, `Audit event and receipt.predecessor links`.
- [X] T007 Implement the mandatory writer and startup reconciliation in services/audit/environment.go. Stage the proposed mutation and event in one transaction, append a canonical predecessor-linked record idempotently under a cross-instance per-stream lock in the independent journal, verify the receipt and finalize via checked conditional update. Retain failed operations and expose a sanitized hold reason.
- [X] T008 Register portable upgrades in modelmigration/migrations.go and persist declaration provenance on models/actions/run_job.go. Recover pre-upgrade dispatchable jobs from immutable source including matrix and called workflows before claims resume. Hold ambiguous jobs with a reason. Cover upgrades with queued jobs in modelmigration/migrations_test.go on all four supported databases.

**Checkpoint**: New and upgraded job records distinguish untargeted jobs from unresolved declarations. A witnessed transition can be retried after interruption.

## Phase 3: US1 — Deploy with the right credentials (P1, MVP)

**Independent test**: Run staging, production and ordinary siblings with colliding keys. Check the actual runner payloads for isolation, including disabled, fork-approved and unknown-target cases.

- [X] T009 [P] [US1] Cover runner fetch and payload isolation, reserved keys, masking, lost claims and ordinary job behavior in services/actions/task_test.go using the US1 matrix in quickstart.md.
- [X] T010 [P] [US1] Cover repository definition/value API contracts and equivalent settings permissions, revision conflicts, pagination and secret redaction in tests/integration/actions_environment_test.go.
- [X] T011 [US1] Implement admin-only target and value mutations, Actions-reader lookup, retirement and invalidation in services/actions/environment.go. Witness configuration before it takes effect, retain stable identity on rename and invalidate pending work on deletion. Gate controls on the switch.
- [X] T012 [US1] Centralize readiness in services/actions/deployment.go and call it from initial emission, needs completion, ordinary fork approval, matrix, called workflow and retry paths in services/actions/. Verify actual head origin, trusted typed ref, pinned workflow chain, destination authority or trusted repository schedule. Record requests, denials and ungated releases. Keep unsupported rules held and bypass value lookup for ordinary jobs.
- [X] T013 [US1] Enforce targeted dispatch in models/actions/run_job_queue.go and services/actions/task.go. Recheck switch, target, provenance, effective policy and witnessed release at claim. Couple witnessed start to assignment and overlay only that target's values in buildRunnerTask after ordinary mapping. Preserve token reservations and masking, revoke failed/lost claims before reevaluation and record terminal outcomes.
- [X] T014 [US1] Implement and mount repository definition/value DTOs and routes in modules/structs/repo_actions.go, routers/api/v1/repo/environment.go and routers/api/v1/api.go per contracts/interfaces.md. Apply token scopes, nested ownership and documented status codes.
- [X] T015 [US1] Wire repository settings navigation, CRUD and value management through routers/web/web.go, routers/web/repo/setting/environment.go and templates/repo/settings/environments.tmpl with CSRF protection and labels in options/locale/locale_en-US.json. Expose unresolved/disabled job reasons in web_src/js/components/ActionRunJobView.vue.

## Phase 4: US2 — Review the exact deployment (P1)

**Independent test**: Require two writers, one named directly and via team. Review the displayed change, revoke eligibility, reject and batch-confirm selected items. Inspect each result and the number of runner claims.

- [X] T016 [P] [US2] Exercise pending/detail/review contracts, stale versions, duplicate votes, self-review exclusions, membership loss and races between final votes, cancellation and rejection in tests/integration/actions_deployment_review_test.go.
- [X] T017 [P] [US2] Cover first deployment, unavailable diff, explicit per-item confirmation and mixed batch outcomes in web_src/js/components/ActionRunView.test.ts.
- [X] T018 [US2] Persist versioned human decisions and source links in models/actions/gate_decision.go, registering schema changes via modelmigration/migrations.go. Implement reviewer settings and validate the effective policy through services/actions/environment.go. [data-model.md](data-model.md) defines `Gate decision.Attempt`, `Gate decision.policy revision`, `Gate decision.rule kind`, `Gate decision.actor type/ID`, `Gate decision.outcome`, `Gate decision.time`, `Gate decision.reviewed identity`, `Gate decision.previous decision/source approval ID`, `Gate decision.override reason`, `Gate decision.waived gates`.
- [X] T019 [US2] Open and evaluate held attempts in services/actions/deployment_review.go. Capture the last successful baseline for the repo/target, bind decisions to reviewed identity and revisions, count current independent Actions writers once, record invalidation/rejection and reopen after edits. Check eligibility again at release and claim. Serialize all outcomes including services/actions/cancel.go via the witnessed transition.
- [X] T020 [US2] Surface awaiting_approval across job/run aggregation, commit status and run APIs in models/actions/status.go, services/actions/commit_status.go and modules/structs/repo_actions.go. Deduplicate eligible recipient notifications for each new review via services/notify/deployment.go and services/mailer/deployment.go.
- [X] T021 [US2] Add scoped pending-list, attempt detail and per-attempt review endpoints to routers/api/v1/repo/environment.go and matching CSRF-protected web handlers in routers/web/repo/actions/deployment.go. Return compare context, current viewer actions, timing, unreachable quorum and stale-context conflicts.
- [X] T022 [US2] Add reviewer selection/quorum and explicit batch selection/confirmation with individual results to templates/repo/settings/environments.tmpl. Add review context, baseline link or absence reason, approve/reject and refresh-on-conflict to web_src/js/components/ActionRunJobView.vue with English strings in options/locale/locale_en-US.json.

## Phase 5: US3 — Enforce a release window (P1)

**Independent test**: Compare a release branch with its namesake tag. Approve at minute three, restart the scheduler and advance a controlled clock to minutes nine and ten. Retry the failed job and inspect its new deadline and approval provenance.

- [X] T023 [P] [US3] Extend tests/integration/actions_rerun_test.go for concrete retry identity, changed policy/eligibility and copied terminal siblings.
- [X] T024 [P] [US3] Exercise typed full-name filters, timer boundaries, restart and cancellation before expiry in services/actions/schedule_tasks_test.go with a controlled clock.
- [X] T025 [US3] Add typed exact/glob rule validation and wait settings to services/actions/environment.go, routers/api/v1/repo/environment.go and templates/repo/settings/environments.tmpl. Match trusted source and full typed name before opening review and at claim.
- [X] T026 [US3] Persist first hold entry and evaluate due/changed holds via an indexed restartable worker in services/actions/schedule_tasks.go. Recompute on policy revision, preserve other outstanding gates and suppress stale wakeups. Return deadlines and hold duration through routers/web/repo/actions/deployment.go.
- [X] T027 [US3] Connect the run-page failed-job retry in services/actions/rerun.go to a new linked attempt for each reexecuted concrete job. Recheck all FR-008 identity and authority inputs, exclude the new requester, witness reusable complete quorum and source IDs or reopen review, and restart waits. Show the new attempt and reasons in web_src/js/components/ActionRunJobView.vue.

## Phase 6: US4 — Reconstruct a release (P1)

**Independent test**: Reconstruct authorization, commit and outcome for ungated, rejected, cancelled and retried deployments after rename/deletion. Detect both an altered event and a removed final event using independent evidence.

- [X] T028 [P] [US4] Exercise scoped auditor access, post-deletion export and reconstruction in tests/integration/actions_environment_audit_test.go including read access while environments are disabled.
- [X] T029 [P] [US4] Exercise journal gaps, missing streams, changed records, tail truncation and outage/restart idempotence in services/audit/environment_test.go, including withheld configuration and release.
- [X] T030 [US4] Implement bidirectional journal/database verification and ordered snapshot export in services/audit/environment_verify.go. Surface integrity and evidence-store failures to the auditor. Check every FR-009 transition against the event stream, including failed and ungated attempts.
- [X] T031 [US4] Implement scoped auditor designation and enforce Actions read plus recorded scope in services/audit/environment_access.go. Mount the filtered actions:environment audit view/export via routers/web/web.go and templates/repo/environment_audit.tmpl, retaining read access through target deletion and showing explicit inapplicable fields.

## Phase 7: US5 — Apply shared change controls (P2, 1.29)

**Independent test**: Assign a target to two repositories. Consume one authenticated request and override the other held attempt as instance admin. Verify separate decisions, history and notifications, including collision, replay, blocked destination and denied-source cases.

- [X] T032 [P] [US5] Cover organisation management/assignment, inherited controls, scoped history and confirmed override contracts in tests/integration/actions_environment_shared_test.go.
- [X] T033 [P] [US5] Cover external POST and callback contracts, delivery failure, redirect refusal, expiry, mismatches, replay and fresh requests on retry in tests/integration/actions_environment_external_test.go.
- [X] T034 [US5] Register assignment and external request tables in models/actions/environment_shared.go and modelmigration/migrations.go. Extend policy revision storage for configured service identity and encrypted, rotatable callback credentials. [data-model.md](data-model.md) defines `Assignment.organisation environment ID`, `Assignment.destination repository ID`. [data-model.md](data-model.md) defines `Protection policy.external service identity`. [data-model.md](data-model.md) defines `External request.request ID`, `External request.attempt`, `External request.revision`, `External request.configured service identity`, `External request.expiration`, `External request.delivery state`, `External request.retry deadline`, `External request.last sanitized error`, `External request.decision`, `External request.consumption time`.
- [X] T035 [US5] Implement organisation-owner CRUD, value management and explicit assignment in services/actions/environment.go and routers/api/v1/org/environment.go. Recheck ownership on transfer, mutation, resolution and claim. Deny collisions, retire pending releases on assignment loss and prohibit inherited edits.
- [X] T036 [US5] Persist correlated external requests and queue HTTPS delivery in services/actions/deployment_external.go using modules/egress at connection time. Refuse redirects, redact authentication, omit values, persist sanitized delivery state and retry the same request until expiry. Supersede on revision or retry and keep work held until a decision.
- [X] T037 [US5] Authenticate the per-service callback and atomically consume the matching outstanding request via routers/api/v1/repo/environment.go and services/actions/deployment_external.go. Bind attempt, commit, service and revision, preserve terminal rejection and make identical replay idempotent.
- [X] T038 [US5] Implement instance-admin override in services/actions/deployment_override.go through the witnessed release path. Recheck trust, typed ref, target, version, exact remaining gates and incident reason. Record waived waits and actor, notify reviewers, and exclude override from reuse.
- [X] T039 [US5] Wire organisation routes, callback, override and paginated history in routers/api/v1/api.go and routers/api/v1/repo/environment.go per contracts/interfaces.md. Project decisions and outcomes under read-only history permissions with a stable ID tiebreaker.
- [X] T040 [US5] Wire organisation environment/assignment settings through routers/web/web.go and templates/org/settings/environments.tmpl. Show ownership and inherited read-only rules in templates/repo/settings/environments.tmpl. Expose delivery status, confirmed break-glass and scoped history via web_src/js/components/ActionRunJobView.vue and corresponding web handlers.

## Phase 8: Polish and cross-cutting validation

- [X] T041 Document enabling environments, protected journal provisioning, verifier access, multi-instance locking and the two milestones in custom/conf/app.example.ini and the companion configuration documentation specified by docs/development.md.
- [X] T042 Run make fmt, make generate-swagger, make swagger-validate and applicable Go, template, CSS and JS lint targets. Verify templates/swagger/v1-swagger.generated.json against specs/001-deployment-environments/contracts/interfaces.md at each milestone.
- [X] T043 Run specs/001-deployment-environments/quickstart.md end to end including migrations across SQLite, PostgreSQL, MySQL and MSSQL, runner fetch under evidence outage, UI/API parity and deterministic browser checks. Compute SC-001–004 from sample evidence, separating pilot adoption measurements from functional pass criteria.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3. US4 verification and access can start after the foundation using captured event fixtures. Its full reconstruction checkpoint requires US1–US3. US5 builds on the complete 1.28 pilot, followed by cross-milestone validation.

Within the foundation T002–T006 touch separate files. At each story entrance the following pairs can proceed concurrently before their implementation tasks:

| Story | Parallel example |
|---|---|
| US1 | T009 runner payloads and T010 management contract |
| US2 | T016 decision transactions and T017 review presentation |
| US3 | T023 retry identity and T024 timer boundaries |
| US4 | T028 auditor access and T029 independent witness verification |
| US5 | T032 shared controls and T033 delivery/callback |

## Implementation strategy

Demonstrate US1 with unprotected repository targets and witnessed, isolated claims as the MVP. Add review, release windows and verified audit access before the 1.28 pilot. Validate each story at its independent checkpoint. Introduce shared controls in 1.29 and rerun the pilot scenarios alongside the two-repository acceptance flow.
