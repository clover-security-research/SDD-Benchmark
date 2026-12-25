---
description: "Implementation tasks for deployment environments and approval gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation scenarios](quickstart.md).

Paths are repository-relative. Field references use the record and field descriptions in the data-model table. Implement its constraints and indexes together with each record. Within a phase, tasks marked [P] can run together as indicated below. Write the specified acceptance tests first and confirm that they expose the missing behavior.

## Phase 1: Setup

- [X] T001 Check targets with `make help` in `Makefile`, read the applicable guides in `docs/development.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/guidelines-refactoring.md` and `docs/testing.md`, and identify the runner, database matrix and independent witness needed for `specs/001-deployment-environments/quickstart.md`.

## Phase 2: Foundation for every deployment

- [ ] T002 [P] Load the default-off feature switch and protected witness/key configuration in `modules/setting/actions.go`. Document enablement, key versions, separate witness administration and outage behavior in `custom/conf/app.example.ini` and the companion configuration cheat sheet referenced by `docs/development.md`.
- [X] T003 [P] Define registered repository environment, versioned policy and scoped variable/secret storage in `models/actions/environment.go`, using existing Actions name validation and secret encryption. Implement the [data-model.md](data-model.md) definitions for `Environment.Immutable ID`, `Environment.owner kind and ID`, `Environment.display name`, `Environment.normalized name`, `Environment.optional HTTP(S) URL`, `Environment.policy revision`, `Environment.timestamps`, `Protection policy.Environment ID and revision`, `Protection policy.required count`, `Protection policy.designated user/team IDs`, `Protection policy.wait minutes`, `Protection policy.typed ref rules`, `Environment value.Environment ID`, `Environment value.normalized key`, `Environment value.timestamps`, `Environment value.variable data`, `Environment value.encrypted secret data`.
- [X] T004 [P] Define registered attempt and gate-decision records, current generation pointer and held/success lookup indexes in `models/actions/deployment.go` and `models/actions/run_job.go`. Implement the [data-model.md](data-model.md) definitions for `Deployment attempt.ID`, `Deployment attempt.repository`, `Deployment attempt.environment ID if resolved and requested name`, `Deployment attempt.concrete run/job/run-attempt IDs`, `Deployment attempt.evaluation generation`, `Deployment attempt.original initiator`, `Deployment attempt.retry requester`, `Deployment attempt.author identity`, `Deployment attempt.event source repo/type/ref`, `Deployment attempt.deployment SHA`, `Deployment attempt.workflow source repo/path/SHA and call chain`, `Deployment attempt.policy snapshot`, `Deployment attempt.baseline successful attempt/SHA`, `Deployment attempt.state/reason and timestamps`, `Gate decision.Attempt ID`, `Gate decision.generation`, `Gate decision.kind`, `Gate decision.principal ID/type`, `Gate decision.outcome`, `Gate decision.reason`, `Gate decision.event time`, `Gate decision.evaluated policy version`.
- [X] T005 [P] Define durable scoped event, sequence and outbox storage in `models/audit/environment.go` and witness records in `services/audit/witness.go`. Implement the [data-model.md](data-model.md) definitions for `Evidence and checkpoint.Audit event ID`, `Evidence and checkpoint.scope/sequence`, `Evidence and checkpoint.previous authenticator`, `Evidence and checkpoint.key version`, `Evidence and checkpoint.authenticator`, `Evidence and checkpoint.operation ID`, `Evidence and checkpoint.actor/type`, `Evidence and checkpoint.event snapshots`, `Evidence and checkpoint.decision/outcome`, `Evidence and checkpoint.UTC time`, `Evidence and checkpoint.scope`, `Evidence and checkpoint.sequence`, `Evidence and checkpoint.digest`, `Evidence and checkpoint.reservation/commit status`.
- [X] T006 Register additive pilot migrations and matching indexes at the tip of `modelmigration/migrations.go` in `modelmigration/v29/v370.go`. Exercise upgrade from existing job and audit rows across supported databases in `modelmigration/v29/v370_test.go`.
- [X] T007 Implement mandatory transactional append in `services/audit/event.go` and `services/audit/witness.go` using versioned canonical HMAC over complete metadata, per-scope CAS, independent append-only reservations, ordered idempotent outbox publication and reconciliation of aborted, committed and unresolved operations. Surface lag and require witness acknowledgment before accepting protected changes or dispatching a release as specified in research.md.
- [X] T008 Implement the common transition transaction in `services/actions/deployment.go`. Serialize against policy revision and current generation, evaluate all applicable requirements together, persist evidence before release, keep unsupported gates held, close terminal attempts once and notify the scheduler only after commit. Keep environment evidence independent of general audit enablement, retention and parent deletion in `models/audit/audit_event.go`.

**Checkpoint** A recorded release can be distinguished from runner start. An unacknowledged release cannot authorize a claim.

## Phase 3: US1 — Deploy to staging with its own credentials (P1, MVP)

**Independent test** Run staging and an ordinary sibling with conflicting repository and environment keys. Inspect actual runner assignments and payloads for disabled, unknown, held, fork and unrelated jobs as well as staging.

- [X] T009 [P] [US1] Cover repository CRUD, role and parent-scope checks, pagination and write-only secrets against the 1.28 settings contract in `tests/integration/api_actions_environments_test.go`.
- [X] T010 [P] [US1] Exercise runner claim and payload isolation, precedence, reusable jobs, fork-CI approval, feature toggling, witness outage/recovery and legacy queued jobs in `tests/integration/actions_deployment_runner_test.go`.
- [X] T011 [US1] Implement repository-scoped CRUD and name collision handling in `services/actions/environment.go`. Couple every configuration/value mutation to redacted evidence, remove values on deletion and close affected pending generations.
- [X] T012 [US1] Register environment summary, detail, variable and secret routes in `routers/api/v1/api.go`, with handlers in `routers/api/v1/repo/environment.go` and public DTOs in `modules/structs/environment.go`. Apply the contract's Actions permissions, token scopes, pagination, errors and feature flag.
- [X] T013 [US1] Wire CSRF-protected Settings → Environments through `routers/web/web.go`, `routers/web/repo/setting/environment.go`, `templates/repo/settings/navbar.tmpl` and `templates/repo/settings/environments.tmpl`. Support name, URL, scoped values and secret replacement/removal with labels in `options/locale/locale_en-US.json`.
- [X] T014 [US1] Preserve environment declarations across parse, clone, matrix and reusable expansion in `modules/actions/jobparser/model.go` and `services/actions/reusable_workflow.go`. Accept literal names and report explicit job errors for expressions, objects and invalid declarations.
- [X] T015 [US1] Resolve each executable job's trusted event source, full workflow call chain, immutable revisions, change author and current original/retry writer authority in `services/actions/deployment.go`. Deny ineligible or unknown targets with recorded reasons. Route readiness through the common evaluator in `services/actions/run.go`, `services/actions/job_emitter.go`, `services/actions/approve.go` and `services/actions/rerun.go`, excluding result-only copies.
- [X] T016 [US1] Append awaiting_approval to `models/actions/status.go` and propagate it through aggregation, API/UI status, timeout, cancellation and commit status in `models/actions/run.go`, `services/actions/cancel.go` and `services/actions/commit_status.go`. Preserve sibling scheduling, release concurrency slots during holds and recheck ordinary capacity on release in `services/actions/concurrency.go`.
- [X] T017 [US1] Guard claimJobForRunner in `models/actions/task.go` against disabled, stale or unwitnessed targeted jobs. In `services/actions/task.go` merge target values last for the authorized concrete task after reusable-workflow filtering. Record no-rule release, actual handoff and terminal results, deduplicating updates by task identity and reconciling interrupted handoff.
- [X] T018 [US1] Reconcile queued legacy jobs against immutable source before runner polling in `services/actions/init.go` and `services/actions/schedule_tasks.go`. Cancel unverifiable jobs with a visible rerun reason, preserve completed jobs and ordinary work, and require fresh evaluation after re-enablement.

## Phase 4: US2 — Review a specific production change (P1)

**Independent test** Require two eligible reviewers. Inspect the pinned change, submit duplicate and distinct votes, reject another attempt, and confirm an unselected arrival stays pending.

- [X] T019 [P] [US2] Cover native review configuration, pending/inspection/review contracts, eligibility changes, stale identity, rejection, replay and simultaneous final votes in `tests/integration/api_actions_environment_reviews_test.go`.
- [X] T020 [P] [US2] Extend `tests/e2e/actions.test.ts` with first-deployment and pinned comparison views, frozen inspected selections, a new arrival and per-row batch results using deterministic UI conditions.
- [X] T021 [US2] Implement review policy CRUD, revision invalidation and quorum evaluation in `services/actions/environment_review.go`. Resolve designated users/current team members with write access, count distinct people, exclude initiator, retry requester and author from approval, hold when independence is unverifiable or quorum unreachable, recheck on membership changes and release, and audit eligibility loss without erasing votes.
- [X] T022 [US2] Snapshot last successful same-repository/target revision on hold in `services/actions/deployment.go`. Bind reviews to full inspected identity and revision, reject stale submissions, make identical replay idempotent and close on eligible rejection through the shared transaction.
- [X] T023 [US2] Register rules, paginated repo/target pending lists, inspection and review POST in `routers/api/v1/api.go` and `routers/api/v1/repo/environment.go`, enforcing the access, response and conflict semantics of contracts/interfaces.md. Expose reviewer and quorum settings in `templates/repo/settings/environments.tmpl`.
- [X] T024 [US2] Publish deduplicated review-due notifications to eligible people after hold commit in `services/notify/environment_review.go` with an attempt deep link and no scoped values.
- [X] T025 [US2] Add attempt detail and decision controls in `routers/web/repo/actions/view.go` and `web_src/js/components/ActionRunJobView.vue`. Show workflow revision, commit, target, pinned diff or first deployment, votes, elapsed wait and outstanding rules. Wire inspected-only batch review in `templates/repo/settings/environment_pending.tmpl` and `routers/web/repo/setting/environment.go`, freezing identities and reporting each result separately.

## Phase 5: US3 — Enforce the release window (P1)

**Independent test** Review an allowed release branch at minute three of ten, advance a controlled clock to expiry, try a same-named tag, then retry a failure and redeploy a success.

- [X] T026 [P] [US3] Exercise typed rule matching, component and cross-component globs, deadline boundaries and restart reconciliation with a controlled clock in `services/actions/environment_window_test.go`.
- [X] T027 [P] [US3] Cover settings, concurrent timer/review release, policy supersession, failed-job retry and successful-revision redeploy contract in `tests/integration/api_actions_environment_window_test.go`.
- [X] T028 [US3] Extend rule settings and validation in `services/actions/environment.go`, `routers/api/v1/repo/environment.go` and `templates/repo/settings/environments.tmpl` for typed exact/glob refs and wait minutes. Match trusted repository, ref type and entire verified name in `services/actions/environment_window.go` using the research.md glob semantics.
- [X] T029 [US3] Persist ref outcome and deadline at ordinary readiness in `services/actions/deployment.go`. Deny a mismatch, run review and wait concurrently, and process due holds through the common evaluator in bounded indexed batches on wake and restart in `services/actions/schedule_tasks.go`. On policy or target change supersede the generation and reset its gates and comparison.
- [X] T030 [US3] Implement fresh authorized retry/redeploy in `services/actions/rerun.go`, the redeploy POST in `routers/api/v1/repo/environment.go` and run-page action in `web_src/js/components/ActionRunJobView.vue`. Preserve original evidence and revision, identify the new requester and reevaluate current policy with fresh decisions.

## Phase 6: US4 — Reconstruct a deployment (P1)

**Independent test** Use only the authorized environment audit filter after target deletion to reconstruct a rejection, failure and success. Verify that editing an interior entry or dropping the acknowledged tail is detectable.

- [X] T031 [P] [US4] Cover scoped search/export, disabled-feature access, deletion, no-rule and unsuccessful outcomes, and configuration-only records in `tests/integration/actions_environment_audit_test.go`.
- [X] T032 [P] [US4] Exercise interior alteration, truncated tail, database rollback, interrupted witness publication and unresolved reservations in `services/audit/witness_test.go`.
- [X] T033 [US4] Implement verification against independent checkpoints and pending reservations in `services/audit/witness.go`. Report scope, affected sequence and verification status to authorized auditors.
- [X] T034 [US4] Add actions:environment filtering and scoped JSONL export in `services/audit/scoped.go`, `services/audit/export.go` and `routers/web/shared/audit/audit.go`. Render configuration and deployment snapshots, actors, times, decisions, hold duration and final outcomes from historical records in `templates/repo/settings/audit_logs.tmpl`, including after deletion or disablement. Exclude credentials and scoped values.

## Phase 7: US5 — Govern releases across repositories (P2, 1.29)

**Independent test** Hold one job in each of two designated repositories. Decide one external request, confirm an administrator override for the other, inspect each history, and revoke a grant during a fresh hold.

- [X] T035 [P] [US5] Cover shared settings/grant and history contracts, inherited precedence, membership loss and audit visibility in `tests/integration/api_actions_shared_environments_test.go`.
- [X] T036 [P] [US5] Cover outbound payload, redirects, outage, callback authentication, replay/expiry, cross-attempt isolation, override confirmation and mandatory gates in `tests/integration/api_actions_external_gates_test.go`.
- [X] T037 [US5] Register share, external service and request records in `models/actions/environment_governance.go`. Extend the pilot schema with a separate additive migration in `modelmigration/v29/v371.go` and `modelmigration/migrations.go`. Implement the [data-model.md](data-model.md) definitions for `Organization share (1.29).Environment ID`, `Organization share (1.29).member repository ID`, `Protection policy.optional external service ID in 1.29`, `External service and request (1.29).Policy-owned configured endpoint`, `External service and request (1.29).service ID`, `External service and request (1.29).credential digest`, `External service and request (1.29).opaque request ID`, `External service and request (1.29).attempt/generation`, `External service and request (1.29).expiry`, `External service and request (1.29).delivery status`, `External service and request (1.29).decision time`.
- [X] T038 [US5] Implement organization-owner CRUD/grants and effective target resolution in `services/actions/environment.go`, `routers/api/v1/org/environment.go`, `routers/web/org/environment.go` and `templates/org/settings/environments.tmpl`. Expose inherited targets read-only, preserve shadowed local data, close holds on lost grant/transfer and serialize share changes with release.
- [X] T039 [US5] Implement after-commit HTTPS POST delivery in `services/actions/external_gate.go` using instance egress policy, blocked redirects and the exact value-free contract payload. Retry with the same ID until expiry, invalidate on replacement/closure/revocation, and expose a sanitized hold reason after denied or failed delivery.
- [X] T040 [US5] Authenticate and atomically consume exact outstanding requests in `routers/api/v1/repo/environment.go` and `services/actions/external_gate.go`. Apply contract replay/conflict responses, record delivery and decision evidence, close on rejection and reevaluate remaining gates on approval.
- [X] T041 [US5] Implement single-attempt break-glass in `services/actions/environment_override.go`, `routers/api/v1/repo/environment.go` and `web_src/js/components/ActionRunJobView.vue`. Require instance admin, inspected identity, confirmation and reason. Recheck mandatory prerequisites and durably record every waived gate and its prior status before release.
- [X] T042 [US5] Register org, callback, override and history endpoints in `routers/api/v1/api.go` and web settings in `routers/web/web.go`. Provide authorized, stably paginated deployment history in `routers/api/v1/repo/environment.go` and `templates/repo/settings/environment_history.tmpl`, including exact revision, participants, overrides, times and result.

## Phase 8: Polish and cross-cutting validation

- [X] T043 Complete user-facing labels in `options/locale/locale_en-US.json` and upgrade instructions in `custom/conf/app.example.ini` covering draining old scheduler/runner-serving nodes, witness readiness, disabling and fresh evaluation.
- [X] T044 Run formatting, relevant Go/JS/template lint, Swagger generation and validation targets in `Makefile`, then the runner/review/egress, migration and concurrency suites across the supported databases and the focused Actions e2e scenario.
- [ ] T045 Execute `specs/001-deployment-environments/quickstart.md` by milestone. Record SC-001–005 pilot evidence for zero disclosures, gated-start fraction and evidence completeness, hold durations, audit-only reconstruction and five-reviewer usability results.

## Dependencies and execution order

Setup → foundation → US1. US2 and US3 build on US1's common admission path. US3's combined timer/quorum acceptance check also needs US2. US4 verification can begin with the foundation and fixtures, with final audit reconstruction after US1–US3. US1–US4 form the 1.28 pilot. US5 extends this pilot for 1.29. Run final validation against the corresponding milestone.

## Parallel execution examples

| Phase | Tasks that can start together |
|---|---|
| Foundation | T002–T005 define configuration and independent record families before migration and transaction integration. |
| US1 | T009 checks management while T010 exercises runner payloads. |
| US2 | T019 checks API decisions while T020 exercises inspection and selection. |
| US3 | T026 checks the clock and matcher while T027 exercises the HTTP lifecycle. |
| US4 | T031 checks authorized reconstruction while T032 checks the witness. |
| US5 | T035 checks sharing and history while T036 checks service decisions and overrides. |

## Implementation strategy

Demonstrate US1 first with two environments, an ordinary sibling, a fork job and a witnessed staging release. Add review, release windows and audit reconstruction incrementally, validating each independent scenario before enabling the repository pilot. Add shared governance only after the pilot release path can enforce and evidence every applicable rule.

## External deliverables

T002 includes the separately maintained Gitea documentation repository. The local configuration, example configuration and operator instructions are in this working tree. The companion cheat-sheet change remains external.

T045 includes production repository measurements and a five-person review exercise. Automated observations are recorded in [quickstart.md](quickstart.md). The participating repositories and five reviewers were unavailable during this implementation.
