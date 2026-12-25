# Tasks: Deployment Environments & Approval Gates

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [interfaces](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths are repository-relative. [P] marks independent work within a group. Field citations use the record and field labels in [data-model.md](data-model.md).

## Phase 1: Setup

- [X] T001 Run `make help`, check the plan toolchain in `go.mod`, install frozen frontend dependencies and read the applicable development, backend, frontend, refactoring and testing guides under `docs/` before implementation.
- [X] T002 [P] Trace literal and mapping declarations through actionslib normalization in `services/actions/run.go` and `services/actions/job_emitter.go`, identifying where to retain original YAML and caller provenance per research.md.
- [X] T003 [P] Locate the next migration slots in `modelmigration/migrations.go` and inventory audit retention and transactional insertion paths in `models/audit/audit_event.go` and `services/audit/event.go`.

## Phase 2: Foundational prerequisites for 1.28

- [X] T004 [P] Add default-off ENVIRONMENTS, ENVIRONMENT_AUDIT_KEY_FILE and ENVIRONMENT_AUDIT_CHECKPOINT_DIR in `modules/setting/actions.go` and `custom/conf/app.example.ini`. Validate enabled startup dependencies and document shared node configuration and independent backups.
- [X] T005 [P] Register target and reservation models with transactional ownership and deletion handling in `models/actions/environment.go`. See data-model.md: `Environment.ID`, `Environment.owner kind`, `Environment.owner ID`, `Environment.trimmed name`, `Environment.normalized lowercase name`, `Environment.display URL`, `Environment.generation`, `Environment.deleted time`. See data-model.md: `Repository binding.repository ID`, `Repository binding.normalized name`, `Repository binding.environment ID`.
- [X] T006 [P] Register repository policy and value models with indexes in `models/actions/environment_policy.go`. See data-model.md: `Policy.Environment ID`, `Policy.generation`, `Policy.wait seconds`, `Policy.review enabled`, `Policy.minimum`, `Policy.typed branch/tag patterns`, `Policy.user/team designations`. See data-model.md: `Scoped value.Environment ID`, `Scoped value.kind`, `Scoped value.Actions-normalized key`, `Scoped value.encrypted secret`, `Scoped value.variable text`.
- [X] T007 [P] Register execution snapshots, interval tracking, indexed reconciliation and conditional transitions in `models/actions/deployment.go`. See data-model.md: `Deployment attempt.ID`, `Deployment attempt.repository`, `Deployment attempt.run`, `Deployment attempt.ActionRunAttempt`, `Deployment attempt.executing ActionRunJob ID`, `Deployment attempt.matrix identity`, `Deployment attempt.workflow path`, `Deployment attempt.workflow revision`, `Deployment attempt.caller provenance`, `Deployment attempt.full ref`, `Deployment attempt.SHA`, `Deployment attempt.requester`, `Deployment attempt.initiator`, `Deployment attempt.retry actor`, `Deployment attempt.target ID`, `Deployment attempt.target name`, `Deployment attempt.target generation`, `Deployment attempt.rules snapshot`, `Deployment attempt.baseline SHA`, `Deployment attempt.excluded author IDs`, `Deployment attempt.state`, `Deployment attempt.version`, `Deployment attempt.creation time`, `Deployment attempt.hold time`, `Deployment attempt.due time`, `Deployment attempt.clearance time`, `Deployment attempt.start time`, `Deployment attempt.end time`, `Deployment attempt.task ID`, `Deployment attempt.result`, `Deployment attempt.reason`, `Deployment attempt.requested name`, `Deployment attempt.next check`.
- [X] T008 [P] Register decision, invalidation and distinct waiver storage in `models/actions/deployment_decision.go`. See data-model.md: `Gate decision.Attempt ID`, `Gate decision.gate`, `Gate decision.actor kind`, `Gate decision.actor ID`, `Gate decision.outcome`, `Gate decision.reason`, `Gate decision.time`, `Gate decision.validity`, `Gate decision.invalidation time`.
- [X] T009 [P] Register audit companions, stream heads and publication outbox in `models/audit/environment.go`, define the action family in `models/audit/action.go` and exempt it from pruning in `models/audit/audit_event.go`. See data-model.md: `Evidence.audit_event`, `Evidence.action family`, `Evidence.typed metadata`, `Evidence.actor snapshot`, `Evidence.scope snapshot`, `Evidence.event ID`, `Evidence.stream ID`, `Evidence.sequence`, `Evidence.previous MAC`, `Evidence.key ID`, `Evidence.MAC`, `Evidence.versioned head`, `Evidence.durable checkpoint outbox`.
- [X] T010 Add job declaration and provenance metadata in `models/actions/run_job.go` and register additive 1.28 migrations for T005–T009 and job metadata in `modelmigration/migrations.go`. Cover ordinary and declared queued jobs on upgrade in `modelmigration/migrations_test.go` across all four planned databases.
- [X] T011 Implement mandatory transactional event insertion in `services/audit/event.go` and canonical HMAC-SHA256 chaining in `services/audit/environment.go`. Serialize heads with domain writes, use FR-013 snapshots and explicit nulls, exclude sensitive inputs and propagate failures.
- [X] T012 Implement ordered durable checkpoint publication, exclusive creation, sync, idempotent retry, key rotation and genesis verification in `services/audit/environment_checkpoint.go`. Reconcile restored heads before enabling dispatch and block authorization on lag, gaps or conflicts while allowing safety stops.
- [X] T013 Add shared generation/version guards and transactional evidence calls in `services/actions/deployment.go`. Reload conflicts, make terminal states final, require acknowledged authorization before release and defer queue signals until commit.

**Checkpoint** — Migrations preserve ordinary jobs and failed evidence writes cannot authorize execution.

## Phase 3: User Story 1 — Separate staging and production (P1, MVP)

**Goal** — Manage repository targets and isolate trusted executions.
**Independent test** — Run staging, production and ordinary siblings with overlapping keys. Check masking and defaults, then verify disabled, typo and approved fork cases never dispatch declared jobs.

### Tests

- [X] T014 [P] [US1] Cover settings and REST CRUD, generations, value redaction, hidden resources, token scopes and admin versus writer access from contracts/interfaces.md in `tests/integration/actions_environment_test.go`.
- [ ] T015 [P] [US1] Exercise SC-002 with controlled runner claims, matrix siblings, reusable callers, malformed declarations, fork approval, blocked and cancelled jobs and failed task construction in `tests/integration/actions_environment_runner_test.go`.

### Implementation

- [X] T016 [US1] Implement admin CRUD, atomic reservations, edit generation checks, scoped value removal and cancellation of affected unclaimed jobs in `services/actions/environment.go`. Audit every mutation and retain historical identity.
- [X] T017 [US1] Reuse Actions key checks and encryption in `models/secret/secret.go` and `services/actions/environment_value.go` for name-only secret lists, replacement, removal and readable variable CRUD.
- [X] T018 [P] [US1] Implement target and value REST routes in `routers/api/v1/api.go`, `routers/api/v1/repo/environment.go` and `modules/structs/environment.go` with contract projections, pagination, current permissions, generation checks and error codes.
- [X] T019 [P] [US1] Wire hidden-when-disabled Settings navigation and CSRF-protected admin forms in `routers/web/web.go`, `routers/web/repo/setting/environment.go` and `templates/repo/settings/environments.tmpl`. Add English strings in `options/locale/locale_en-US.json`.
- [X] T020 [US1] Capture literal scalar and mapping names before normalization in `services/actions/run.go` and `services/actions/job_emitter.go`. Preserve matrix and reusable provenance, inspect legacy queued declarations before claim and visibly fail expressions, invalid forms and decorated call sites.
- [X] T021 [US1] Create one attempt at actual readiness in `services/actions/deployment.go`. Resolve a single authorized binding against stored event facts, apply ordinary secret eligibility and deny unknown or fork origins including pull_request_target. Audit failures before contact, clear unrestricted jobs and keep unresolved gates blocked.
- [X] T022 [US1] Route initial, dependency, matrix, workflow approval, promotion and retry readiness through T021 in `services/actions/run.go`, `services/actions/job_emitter.go`, `services/actions/approve.go`, `services/actions/concurrency.go` and `services/actions/rerun.go` before publishing waiting or runner versions. Skip copied results and preserve scheduler constraints.
- [X] T023 [US1] Filter `models/actions/run_job_queue.go` and guard CreateTaskForRunner in `models/actions/task.go` with a service recheck inside the claim transaction. Require enabled state, valid trust, generation, clearance and a single task binding.
- [X] T024 [US1] Overlay matching scoped maps after ordinary filtering in buildRunnerTask in `services/actions/task.go`. Preserve token keys, masking and caller restrictions, keep run contexts and YAML clean, unwind failed claims and audit actual start, loss, cancellation and completion.
- [X] T025 [US1] Order cancellation against claim in `services/actions/cancel.go` and reconcile disabled or stale unclaimed attempts before resumption in `services/actions/init.go`. Preserve normal cancellation for claimed jobs.

## Phase 4: User Story 2 — Review a release (P1)

**Goal** — Enforce source, wait and independent review together.
**Independent test** — Require release/* branches, two people and 600 seconds. Deny the matching tag. Approve at minute three, restart and verify seven minutes remain before one successful claim. Repeat with rejection and a fresh retry.

### Tests

- [ ] T026 [P] [US2] Cover typed patterns, attribution, duplicate memberships, impossible quorum, permission loss, concurrent votes and elapsed intervals with a fake clock in `services/actions/deployment_review_test.go`.
- [ ] T027 [P] [US2] Exercise rules, pending, review and decision contracts, stale revisions, retries, cancellation races and single dispatch in `tests/integration/actions_deployment_review_test.go`.
- [ ] T028 [P] [US2] Cover run evidence, unavailable comparisons, remaining conditions, notifications and confirmed mixed-result batches in `tests/e2e/actions-environment.test.ts` and hold rendering in `web_src/js/components/ActionRunView.test.ts`.

### Implementation

- [X] T029 [US2] Implement repository rule validation and replacement in `services/actions/environment_policy.go`. Match full typed refs using path.Match against immutable source before contact and at release and claim. Cancel stale work on edits.
- [X] T030 [US2] Snapshot last successful repository/target revision and Git comparison in `services/actions/deployment_changes.go`. Inspect reachable history on first release, resolve authors, co-authors and PR author, disclose absent or failed comparisons and block review on unreliable attribution.
- [X] T031 [US2] Append awaiting_approval without renumbering in `models/actions/status.go`, extend unfinished queries and run aggregation in `models/actions/run_job_list.go` and `models/actions/run.go`, and keep checks pending in `services/actions/commit_status.go` while siblings progress.
- [X] T032 [US2] Implement hold entry, concurrent absolute wait and review, immutable proposal revision, unique votes, immediate rejection and permanent invalidation in `services/actions/deployment_review.go`. Recheck active human designation, team, write access and initiator, retry and author exclusions at decision, clearance and claim. Audit each gate and shortfall.
- [X] T033 [US2] Persist deduplicated recipient work in `models/actions/deployment_notification.go`, register its migration in `modelmigration/migrations.go` and deliver eligible review links after commit in `services/actions/deployment_notification.go`.
- [X] T034 [US2] Integrate immediate evaluation and indexed bounded startup and 15-second reconciliation in `services/actions/init.go` and `services/actions/deployment.go`. Resume through scheduler constraints after checkpoint acknowledgement, reopen lost eligibility with original deadline and sum separate hold intervals.
- [X] T035 [US2] Enforce run permissions for cancellation and repeats of successes or failures in `services/actions/cancel.go` and `services/actions/rerun.go`. Preserve original revisions and prior outcomes, require fresh gates and current permissions for each new execution.
- [X] T036 [P] [US2] Add rules GET/PUT, pending list, review detail and individual decisions in `routers/api/v1/api.go`, `routers/api/v1/repo/environment.go` and `modules/structs/environment.go`. Apply contract visibility, revision binding, authenticated actors and per-decision errors.
- [X] T037 [P] [US2] Extend `routers/web/repo/actions/view.go`, `web_src/js/components/RepoActionView.vue` and `web_src/js/components/ActionStatusIcon.vue` with live elapsed and remaining gates, authorized comparison evidence, approve/reject and permitted cancel/retry controls.
- [X] T038 [US2] Add rule editors and a reviewer-accessible environment list with per-selection evidence, explicit confirmation, CSRF protection and independent row results in `routers/web/web.go`, `routers/web/repo/actions/environment.go`, `templates/repo/settings/environments.tmpl` and `templates/repo/actions/environment.tmpl`. Localize both views in `options/locale/locale_en-US.json`.

## Phase 5: User Story 3 — Reconstruct a deployment (P1)

**Goal** — Provide independently verifiable audit and operating measures.
**Independent test** — Reconstruct rejected and successful attempts after target deletion using audit alone. Detect changed, missing and truncated records against original checkpoints.

### Tests

- [X] T039 [P] [US3] Exercise scoped audit filters, deletion, cleanup, event completeness, redaction and failed authorization writes in `tests/integration/actions_environment_audit_test.go`.
- [X] T040 [P] [US3] Check verifier exit status and scope/sequence diagnostics for intact, altered, missing, truncated, pending and restored streams in `cmd/actions_environment_test.go`.

### Implementation

- [X] T041 [P] [US3] Expose chronological actions:environment filtering with existing auditor scope checks and immutable deleted-target snapshots in `models/audit/audit_event.go` and `templates/repo/settings/audit_logs.tmpl`.
- [X] T042 [P] [US3] Register gitea actions verify-environment-audit in `cmd/actions.go` and report the failing stream and sequence, returning zero only on complete verification in `cmd/actions_environment.go`.
- [X] T043 [US3] Project FR-018 measures in `services/audit/environment_metrics.go` and expose them to authorized operators via `cmd/actions_environment.go`. Group by stable production IDs, classify starts, reconcile gate evidence and separate total held time and clearance latency from runner delay.
- [ ] T044 [US3] Run the repository pilot and SC-001–005 checks in `specs/001-deployment-environments/quickstart.md` before 1.28 rollout. Record measured ratios, isolation failures, 100 waits, 20 timed reconstructions, discrepancy detection and five reviewer outcomes. Keep 1.29 routes absent.

## Phase 6: User Story 4 — Coordinate shared releases (P2, 1.29)

**Goal** — Share policy with selected repositories and support external decisions, emergency waivers and history.
**Independent test** — Grant two repositories and exclude a third. Approve one request, replay it, leave another silent and waive only that hold. Verify history, rejection finality and denied foreign reads.

### Tests

- [X] T045 [P] [US4] Cover grant conflicts, revocation, organization transfers, forbidden edits and scoped history in `tests/integration/actions_environment_shared_test.go`.
- [ ] T046 [P] [US4] Exercise controlled HTTPS delivery, redirect restrictions, retries, authenticated callback statuses, stale or mismatched decisions and silence in `tests/integration/actions_environment_external_test.go`.
- [ ] T047 [P] [US4] Exercise instance-admin confirmation, mandatory reason, changed gates, concurrent rejection and separate waiver evidence in `tests/integration/actions_environment_override_test.go`.

### Implementation

- [X] T048 [US4] Add external service configuration and request persistence in `models/actions/environment_external.go` and register 1.29 migrations in `modelmigration/migrations.go`. See data-model.md: `Policy.external service ID`, `External request (1.29).request ID`, `External request (1.29).attempt`, `External request (1.29).service`, `External request (1.29).configuration revision`, `External request (1.29).delivery state`, `External request (1.29).last sanitized error`, `External request (1.29).next retry`, `External request (1.29).consumed time`.
- [X] T049 [US4] Implement atomic selected-repository grants, rename collision handling and revocation cancellation in `services/actions/environment.go`. Check current organization membership at every use, prevent local shadowing, shared edits and value enumeration, and audit grants and revocations.
- [X] T050 [P] [US4] Wire organization admin settings and read-only inheritance in `routers/web/web.go`, `routers/web/org/environment.go`, `templates/org/settings/environments.tmpl` and `templates/repo/settings/environments.tmpl`. Include service selection and approved URL configuration.
- [X] T051 [P] [US4] Implement concurrent external requests and bounded backoff in `services/actions/environment_external.go` and `services/actions/init.go`. Send only contract fields, enforce webhook outbound policy at connection and every redirect, refuse cross-origin forwarding, audit sanitized errors and revoke obsolete requests.
- [X] T052 [US4] Register POST /api/v1/actions/environment-decisions/{request_id} in `routers/api/v1/api.go` and `routers/api/v1/actions/environment.go`. Verify contract HMAC, timestamp and service binding, atomically consume current requests, audit invalid responses and apply only the matching gate or terminal rejection.
- [X] T053 [US4] Implement interactive instance-admin confirmation in `routers/web/repo/actions/environment.go` and `services/actions/deployment_review.go`. Match attempt version and outstanding set, require incident reason, checkpoint distinct waivers before normal release and preserve source, trust and terminal checks.
- [X] T054 [US4] Add paginated GET /deployments in `routers/api/v1/api.go`, `routers/api/v1/repo/environment.go` and `modules/structs/environment.go` with repository access checks, restricted review details and full contract history.
- [X] T055 [US4] Show delivery errors, remaining gates, override confirmation and waiver-aware history in `web_src/js/components/RepoActionView.vue` and `templates/repo/actions/environment.tmpl`. Add English text for shared settings and release views in `options/locale/locale_en-US.json`.

## Phase 7: Polish & cross-cutting concerns

Apply these checks to each milestone before shipping, including before T044 for 1.28.

- [X] T056 Prepare matching configuration cheat sheet text from `custom/conf/app.example.ini` covering disablement, key retention, shared checkpoint recovery and first-release reviewer exclusions.
- [X] T057 Run make fmt after Go changes, make tidy if `go.mod` changes, make generate-swagger after API changes and applicable make lint-go, lint-js, lint-css and lint-templates targets from `Makefile`. Inspect generated routes against `specs/001-deployment-environments/contracts/interfaces.md`.
- [ ] T058 Run the build, focused tests and migration, integration, frontend and e2e suites from `specs/001-deployment-environments/quickstart.md`. Verify the applicable milestone pilot, including denied cross-repository reads, callbacks and waiver isolation for 1.29.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → 1.28 acceptance → US4 → 1.29 acceptance. T004–T009 can proceed together. T010–T013 block story integration. Within stories write the listed tests first, then implement in order except for parallel groups. Run T056–T058 at each release boundary.

## Parallel examples

- US1 pairs T014 with T015, then T018 with T019 after T017.
- US2 runs T026–T028 together, then T036 with T037 after T035.
- US3 pairs T039 with T040 and T041 with T042. Verifier work can start after T012, with end-to-end acceptance after US2.
- US4 runs T045–T047 together and pairs T050 with T051 after T049.

## Implementation strategy

Demonstrate US1 in isolation with the feature off by default. Add US2 controls and US3 verification before enabling the 1.28 pilot for the 22 January 2027 freeze. Require the quickstart thresholds before rollout. Deliver US4 separately on the same execution and evidence lifecycle.
