# Tasks: Deployment Environments & Approval Gates

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [contracts](contracts/environments.md) and [quickstart](quickstart.md). Source paths are repository-relative. [P] identifies independent work within the indicated wave. Field references use the record and field wording from the [data model](data-model.md), expanding grouped names such as timestamps by role.

## Phase 1: Setup

Confirm integration points before editing.

- [ ] T001 [P] Run make help and verify go.mod, package.json and quickstart prerequisites against specs/001-deployment-environments/quickstart.md.
- [ ] T002 [P] Read the applicable guides under docs/ listed in AGENTS.md and trace the prior-art decisions in specs/001-deployment-environments/research.md through services/actions/job_emitter.go and models/actions/run_job_queue.go.

## Phase 2: Foundational prerequisites

Block all stories until storage, durable evidence and dispatch interlocks are available. Register each record with XORM using generated IDs and UTC times.

- [ ] T003 [P] Add default-off ENVIRONMENTS and audit readiness checks in modules/setting/actions.go and custom/conf/app.example.ini with external checkpoint destination and key configuration.
- [ ] T004 [P] Implement scoped lookup, uniqueness and deletion snapshots in models/actions/environment.go per [data-model.md](data-model.md) `Environment.ID`, `Environment.scope kind`, `Environment.scope ID`, `Environment.normalized name`, `Environment.display name`, `Environment.URL`, `Environment.policy version`, `Environment.timestamps`, `Environment.deletion marker`.
- [ ] T005 Implement versioned rule storage and validation in models/actions/environment_policy.go per [data-model.md](data-model.md) `Policy.environment ID`, `Policy.revision`, `Policy.wait seconds`, `Policy.reviewer threshold`, `Policy.user IDs`, `Policy.team IDs`, `Policy.branch patterns`, `Policy.tag patterns`, `Policy.service ID`.
- [ ] T006 [P] Implement attempt identity, immutable snapshots and indexed queries in models/actions/deployment.go per [data-model.md](data-model.md) `Deployment.ID`, `Deployment.repository ID`, `Deployment.run ID`, `Deployment.RunAttemptID`, `Deployment.ActionRunJob.ID`, `Deployment.requested name`, `Deployment.resolved ID`, `Deployment.scope`, `Deployment.name`, `Deployment.policy snapshot`, `Deployment.source ref kind`, `Deployment.source ref name`, `Deployment.commit`, `Deployment.workflow path`, `Deployment.source repository/SHA chain`, `Deployment.initiator`, `Deployment.retry actor`, `Deployment.change author`, `Deployment.baseline SHA`.
- [ ] T007 Implement conditional transitions, immutable terminal results and due scans in models/actions/deployment.go per [data-model.md](data-model.md) `Deployment.state`, `Deployment.row version`, `Deployment.requested time`, `Deployment.held time`, `Deployment.due time`, `Deployment.authorized time`, `Deployment.started time`, `Deployment.finished time`, `Deployment.task ID`, `Deployment.outcome`.
- [ ] T008 [P] Register actions:environment and serialize chain head updates with independent identity and policy snapshots in models/audit/environment.go per [data-model.md](data-model.md) `Evidence.audit event ID`, `Evidence.canonical payload`, `Evidence.sequence`, `Evidence.previous digest`, `Evidence.digest`, `Evidence.policy snapshots`, `Evidence.identity snapshots`.
- [ ] T009 Implement required transactional writes and independent refused-operation writes in services/audit/event.go and services/audit/environment.go with FR-016 allowlisted fields, explicit inapplicability and sanitized failures.
- [ ] T010 Sign and append trusted heads outside DB transactions in services/audit/checkpoint.go, reconcile after restart and block authorization on gaps, disabled audit or unavailable storage.
- [ ] T011 Append and register the shared schema and indexes in modelmigration/v29/v370.go and modelmigration/migrations.go preserving existing jobs without bindings.
- [ ] T012 Add a service-supplied transactional claim guard in models/actions/run_job_queue.go and services/actions/task.go that refuses declared jobs without verified current authorization and preserves ordinary scheduling.

## Phase 3: User Story 1 — Isolate deployment credentials (P1, MVP)

Goal — Administer local targets and deliver values only to authorized jobs. Independent check — Run staging, production and ordinary jobs with overlapping keys, rotate one secret and verify isolation and fork denial.

- [ ] T013 [P] [US1] Implement encrypted secret and variable persistence, rotation, metadata listing and deletion in models/actions/environment_value.go and modelmigration/v29/v371.go registered in modelmigration/migrations.go per [data-model.md](data-model.md) `Value.environment ID`, `Value.kind`, `Value.uppercase key`, `Value.updated time`, `Value.ciphertext`, `Value.plaintext variable`.
- [ ] T014 [P] [US1] Preserve scalar and mapping declarations, display URL and original provenance through services/actions/workflow.go, services/actions/reusable_workflow.go and services/actions/matrix.go including queued pre-upgrade reparsing.
- [ ] T015 [US1] Implement admin CRUD, version checks, value validation and audited deletion in services/actions/environment.go using modules/secret, rejecting unsupported rules until implemented.
- [ ] T016 [US1] Resolve concrete targets after needs without scoped values in services/actions/deployment.go, enforce execution and secret permissions, trusted writer, PR head and pinned caller chain per research.md, and record generic inaccessible or malformed denials.
- [ ] T017 [US1] Bind before every waiting transition in services/actions/job_emitter.go, preserve skip, concurrency and matrix limits, freeze disabled attempts and checkpoint ungated passes before release.
- [ ] T018 [US1] Conditionally claim once and revalidate flag, trust, attempt, policy and evidence before handoff in services/actions/task.go, overlay fresh target maps last, retain token limits and masking, suppress secret outputs and fail closed on uncertain delivery.
- [ ] T019 [US1] Record start and completion outcomes in services/actions/task.go and close cancelled attempts in services/actions/cancel.go without requeueing started jobs.
- [ ] T020 [P] [US1] Expose pilot CRUD and value routes from contracts/environments.md in modules/structs/environment.go, routers/api/v1/repo/environment.go and routers/api/v1/api.go with scoped tokens, pagination, If-Match, metadata-only secrets and contract errors.
- [ ] T021 [P] [US1] Wire CSRF-protected Settings → Environments and value forms in routers/web/web.go, routers/web/repo/setting/environment.go and templates/repo/settings/environments.tmpl with options/locale/locale_en-US.json, hiding disabled controls and explaining unsupported jobs.

## Phase 4: User Story 2 — Review the exact release (P1)

Goal — Bind independent votes to reviewed inputs. Independent check — Require two writers, deduplicate team membership, deny self approval, reject another run and confirm a mixed cancelled batch and fresh retry.

- [ ] T022 [P] [US2] Persist votes and superseded evidence in models/actions/deployment_decision.go and modelmigration/v29/v372.go registered in modelmigration/migrations.go per [data-model.md](data-model.md) `Decision.attempt ID`, `Decision.rule`, `Decision.principal type`, `Decision.principal ID`, `Decision.decision`, `Decision.reviewed SHA`, `Decision.baseline`, `Decision.time`, `Decision.validity`, `Decision.invalidation reason`.
- [ ] T023 [P] [US2] Build repository and target scoped last-success Git tree comparisons in services/actions/deployment_diff.go including divergent histories, full first revision and unavailable comparison handling.
- [ ] T024 [US2] Implement reviewer configuration and batched live designation, writer, human and conflict checks in services/actions/deployment_review.go, enforce distinct quorum and expose shortfall.
- [ ] T025 [US2] Enter held once and queue durable deduplicated eligible notifications with scoped links after commit in services/actions/job_emitter.go and services/actions/deployment_notify.go.
- [ ] T026 [US2] Implement immutable review versions, atomic individual decisions, terminal rejection and ordered independent batch transactions in services/actions/deployment_review.go, auditing stale and refused inputs.
- [ ] T027 [US2] Reconcile membership changes and bounded sweeps in services/actions/deployment_reconcile.go and services/actions/schedule_tasks.go, permanently invalidate lost votes, rehold on quorum loss, cancel changed inputs or deletion and wake the emitter.
- [ ] T028 [US2] Recheck votes, baseline and source at claim in services/actions/task.go and implement authorized fresh retry and pinned repeat with original ref checks in services/actions/rerun.go.
- [ ] T029 [P] [US2] Register pending, single and batch review REST contracts with scoped visibility and per-item results in routers/api/v1/api.go, routers/api/v1/repo/deployment.go and modules/structs/deployment.go.
- [ ] T030 [P] [US2] Expose protected review, repeat and batch actions with shared permissions in routers/web/web.go and routers/web/repo/actions/deployment.go, projecting awaiting_approval while any job waits.
- [ ] T031 [US2] Add localized rule settings, restricted review cards, diff, approve/reject, retry/repeat and explicit batch selection, confirmation and results in templates/repo/settings/environments.tmpl, web_src/js/components/ActionRunSummaryView.vue, web_src/js/components/ActionRunJobView.vue and options/locale/locale_en-US.json.

## Phase 5: User Story 3 — Enforce release windows and refs (P1)

Goal — Enforce source restrictions before contact and wait concurrently. Independent check — Deny a matching tag and feature branch silently to reviewers, restart after early approval and release the allowed branch only after ten minutes and quorum.

- [ ] T032 [P] [US3] Implement typed case-sensitive whole-ref doublestar matching and restricted syntax validation in services/actions/deployment_ref.go.
- [ ] T033 [P] [US3] Persist first hold deadline and schedule indexed automatic wakeups across restarts and renewed holds in services/actions/deployment_reconcile.go.
- [ ] T034 [US3] Apply and audit ref checks before notifications and all gate checks at promotion and claim in services/actions/deployment.go, services/actions/job_emitter.go and services/actions/task.go, preserving waits across concurrent votes.
- [ ] T035 [US3] Enable wait and ref configuration in services/actions/environment.go, modules/structs/environment.go and templates/repo/settings/environments.tmpl and show remaining seconds and outstanding rules in web_src/js/components/ActionRunSummaryView.vue and options/locale/locale_en-US.json.

## Phase 6: User Story 4 — Reconstruct a deployment (P1)

Goal — Provide scoped, verifiable evidence. Independent check — Reconstruct successful, denied and retried jobs after deletion with audit access alone and detect edited, missing and truncated exports.

- [ ] T036 [P] [US4] Implement signed retention boundaries in services/audit/checkpoint.go respecting RETENTION_DAYS including unlimited retention and preserving deployment history.
- [ ] T037 [P] [US4] Grant scoped read-only auditor access and filter actions:environment before pagination and export in routers/web/admin/audit.go and templates/admin/audit/list.tmpl.
- [ ] T038 [US4] Verify canonical export continuity against retained predecessor and trusted head in services/audit/environment.go and surface integrity failures without exposing unrelated repository events in routers/web/admin/audit.go.
- [ ] T039 [US4] Trace FR-015 coverage through services/actions/deployment.go, services/actions/deployment_review.go and services/audit/environment.go, completing missing rule, refusal, retry, lifecycle and hold-exit evidence.

## Phase 7: User Story 5 — Share controls and automate decisions (P2)

Goal — Extend protection across repositories with independent service decisions. Independent check — Use two inheriting repositories, approve only one request, replay it, simulate outage then reject the other and check reader isolation.

- [ ] T040 [P] [US5] Resolve live inheritance and conflicts in services/actions/environment.go and services/actions/deployment_reconcile.go, forbid shadowing, cancel on ownership loss and isolate votes and baselines.
- [ ] T041 [P] [US5] Persist durable indexed delivery work and separately encrypted directional keys in models/actions/deployment_delivery.go and modelmigration/v29/v373.go registered in modelmigration/migrations.go per [data-model.md](data-model.md) `Delivery.request ID`, `Delivery.attempt ID`, `Delivery.service`, `Delivery.key version`, `Delivery.state`, `Delivery.retry count`, `Delivery.next delivery`, `Delivery.last sanitized result`, `Delivery.consumed/closed time`.
- [ ] T042 [US5] Add owner-only equivalent management, admin HTTPS service configuration and read-only inherited protections without shared values in routers/api/v1/org/environment.go, routers/api/v1/api.go, routers/web/web.go, routers/web/org/environment.go, templates/org/settings/environments.tmpl and templates/repo/settings/environments.tmpl.
- [ ] T043 [US5] Queue eligible held requests after commit in services/actions/deployment_delivery.go, sign contract JSON, enforce webhook destination and DNS controls each try, refuse redirects, retry transient failures with bounded backoff and audit sanitized status without treating delivery as consent.
- [ ] T044 [US5] Implement deployment-decisions in routers/api/v1/api.go, routers/api/v1/actions/deployment.go and services/actions/deployment_callback.go with contract timestamp and constant-time HMAC verification, exact identity matching, atomic consumption and audited approval or terminal rejection.
- [ ] T045 [US5] Recheck external consent at dispatch and close outstanding requests on hold exit in services/actions/deployment_reconcile.go, services/actions/cancel.go and services/actions/task.go, retaining accepted results only for that attempt.
- [ ] T046 [P] [US5] Expose repository-reader history with contract filters, stable newest-first pagination, gate and outcome details and restricted pending fields in routers/api/v1/repo/deployment.go and modules/structs/deployment.go.
- [ ] T047 [P] [US5] Show unresolved, blocked and failed gates and scoped history in routers/web/repo/actions/deployment.go, templates/repo/actions/deployments.tmpl, web_src/js/components/ActionRunJobView.vue and options/locale/locale_en-US.json.

## Phase 8: User Story 6 — Ship an emergency fix (P2)

Goal — Permit a single accountable exception. Independent check — Deny repository admin, stale confirmation and invalid ref, then confirm one of two holds as instance admin and verify evidence, ignored late votes and untouched second job.

- [ ] T048 [P] [US6] Implement instance-admin-only conditional override of displayed outstanding process checks in services/actions/deployment_override.go and models/actions/deployment_decision.go, preserving evidence and requiring durable checkpoint before release per [data-model.md](data-model.md) `Decision.admin`, `Decision.reason`, `Decision.skipped rule IDs`.
- [ ] T049 [P] [US6] Build localized confirmation showing revision, version, gates and required reason in web_src/js/components/ActionRunJobView.vue and options/locale/locale_en-US.json.
- [ ] T050 [US6] Wire CSRF-protected single-attempt POST in routers/web/web.go and routers/web/repo/actions/deployment.go, require reconfirmation on changes and preserve trust, ref, secret, cancellation and rejection checks through services/actions/task.go.
- [ ] T051 [US6] Expose emergency marker and skipped checks in modules/structs/deployment.go, routers/api/v1/repo/deployment.go and templates/repo/actions/deployments.tmpl.

## Phase 9: Polish & Cross-Cutting Concerns

Apply pilot checks before 1.28 rollout and repeat with extension scenarios for 1.29.

- [ ] T052 [P] Document default-off rollout, audit provisioning and recovery, trusted code, unprotected and shared targets and incident procedures in docs/usage/actions/deployment-environments.md.
- [ ] T053 Run make fmt, make tidy if go.mod changed, make generate-swagger and applicable lint targets from Makefile against the completed adapters.
- [ ] T054 Execute specs/001-deployment-environments/quickstart.md including existing suites, four-backend upgrades, race and failure trials, SC-001–006 measurements and dark-theme UI captures per AGENTS.md.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → pilot checks → US5 → US6 → final checks.

This is the integration order. US3 uses US2's hold lifecycle, but timer-only deployments require no reviewers. US4 can start after foundation and completes coverage after US3. US5 needs pilot evidence and reconciliation. US6 needs external gate closure and history. Within each phase follow numeric order except for the parallel groups below. Serialize migration registration and shared route edits.

## Parallel examples by story

| Story | Independent work |
| --- | --- |
| US1 | T013 storage alongside T014 parsing, then T020 and T021 after T019 |
| US2 | T022 votes alongside T023 comparisons, then T029 and T030 after T028 |
| US3 | T032 matching alongside T033 scheduling |
| US4 | T036 retention alongside T037 access |
| US5 | T040 inheritance alongside T041 delivery storage, then T046 and T047 after T045 |
| US6 | T048 authorization alongside T049 confirmation using the agreed contract |

## Implementation Strategy

Start with T001 and T002 together. Split foundation into configuration, scoped records, attempts and evidence before integrating migrations and the runner guard. Demonstrate US1 with unprotected local targets in an isolated instance. Keep incomplete protections unavailable. Run each independent check after its story and apply T052–T054 to each milestone, with documentation alongside formatting. Require all four P1 stories before enabling the pilot. Add shared decisions and history before enabling emergency release. Keep deferred OIDC and orchestration outside this work.
