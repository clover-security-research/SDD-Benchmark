# Tasks: Deployment Environments & Approval Gates

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks work that can overlap within the indicated batch. Write contract checks before implementation and use the independent checks as phase exit criteria. Field citations use the literal record and field labels from the data model, including spaces.

## Phase 1: Setup

- [ ] T001 Run make help and check the installed toolchain against go.mod and package.json. Read docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/testing.md, docs/development.md and docs/guidelines-refactoring.md before editing.
- [ ] T002 Prepare the isolated runner, roles, team and synthetic canaries from specs/001-deployment-environments/quickstart.md with custom/conf/app.ini initially unset for environments.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Register scope and policy models with composite keys in models/actions/environment.go per data-model.md `Environment.ID`, `Environment.scope kind`, `Environment.owner ID`, `Environment.trimmed display name`, `Environment.normalized lowercase name`, `Environment.optional HTTP(S) link`, `Environment.generation`, `Environment.wait seconds`, `Environment.required count`, `Environment.created`, `Environment.updated` `Ref rule.Environment ID`, `Ref rule.branch or tag`, `Ref rule.exact or glob`, `Ref rule.pattern` `Reviewer.environment`, `Reviewer.principal kind`, `Reviewer.user/team ID`.
- [ ] T004 [P] Register indexed proposal and vote models in models/actions/deployment.go per data-model.md `Deployment.job row ID`, `Deployment.repository`, `Deployment.run`, `Deployment.RunAttemptID`, `Deployment.attempt number`, `Deployment.AttemptJobID`, `Deployment.environment ID`, `Deployment.generation`, `Deployment.requested name`, `Deployment.workflow path`, `Deployment.revision`, `Deployment.source repository`, `Deployment.typed ref`, `Deployment.commit SHA`, `Deployment.original actor`, `Deployment.retry actor`, `Deployment.proposed author IDs`, `Deployment.baseline SHA`, `Deployment.policy snapshot`, `Deployment.state`, `Deployment.version`, `Deployment.entered`, `Deployment.due`, `Deployment.exited`, `Deployment.start`, `Deployment.end`, `Deployment.reason`, `Deployment.task ID` `Decision.deployment ID`, `Decision.sequence`, `Decision.gate`, `Decision.principal type`, `Decision.ID`, `Decision.verdict`, `Decision.reason`, `Decision.time`, `Decision.policy generation`, `Decision.current vote`.
- [ ] T005 [P] Register isolated value tables in models/actions/environment_value.go per data-model.md `Secret / variable.environment`, `Secret / variable.canonical Actions key`, `Secret / variable.ciphertext`, `Secret / variable.text`.
- [ ] T006 [P] Register retained event metadata and stream heads in models/audit/environment.go per data-model.md `Audit evidence.existing audit event`, `Audit evidence.immutable scope snapshots`, `Audit evidence.stream sequence`, `Audit evidence.previous digest`, `Audit evidence.digest of canonical event fields`.
- [ ] T007 Persist declaration and legacy classification in models/actions/run_job.go per data-model.md `ActionRunJob.classification`, `ActionRunJob.resolved declaration`. Append awaiting_approval in models/actions/status.go preserving numeric values.
- [ ] T008 Register additive version-local schema copies and indexes in modelmigration/v29/v370.go and modelmigration/migrations.go. Test upgrades with queued jobs in modelmigration/v29/v370_test.go. Use the next free migration ID if occupied, preserving existing numbering.
- [ ] T009 Implement transactional actions:environment events in services/audit/event.go and models/audit/environment.go with serialized stream updates, canonical digests, safe snapshots, inapplicable fields and propagated insert errors. Preserve existing callers.
- [ ] T010 Implement conditional version transitions in services/actions/deployment.go with db.WithTx, fresh conflict reads, active attempt and generation checks, atomic status, votes and evidence, immutable terminal outcomes and rollback on evidence failure.

**Checkpoint** — Verify upgrades and rollback before integrating any job path.

## Phase 3: User Story 1 — Keep production credentials separate (P1, MVP)

**Goal** — Release only the authorized job’s inputs for FR-001–005.
**Independent test** — Run staging, production and ordinary siblings with overlapping keys. Verify isolation and masking, then confirm disabled, unknown and approved fork targets receive no task.

### Tests

- [ ] T011 [P] [US1] Cover admin REST CRUD, generation conflicts, hidden disabled routes, key visibility and error redaction from contracts/interfaces.md in tests/integration/api_actions_environments_test.go.
- [ ] T012 [P] [US1] Add TestActionsDeploymentEnvironments in tests/integration/actions_deployment_environments_test.go for the independent check, matrix and reusable jobs, malformed declarations, legacy queue, policy changes, failed assembly and audit rollback.

### Implementation

- [ ] T013 [P] [US1] Add default-off ENVIRONMENTS in modules/setting/actions.go and custom/conf/app.example.ini.
- [ ] T014 [P] [US1] Capture original scalar and mapping declarations before normalization in services/actions/run.go and resolve concrete matrix names and display URLs once in services/actions/environment_declaration.go. Reject invalid or ambiguous legacy declarations after inspecting stored YAML.
- [ ] T015 [US1] Implement admin CRUD and atomic generation checks in services/actions/environment.go with normalized names, URL and key validation, existing secret encryption, write-only replacement, deletion, key-only audit and invalidation of held and ready work.
- [ ] T016 [US1] Wire scoped environment and value endpoints in routers/api/v1/api.go and routers/api/v1/repo/action_environment.go with modules/structs/action_environment.go DTOs, token checks, ETag, If-Match, pagination and contract errors.
- [ ] T017 [US1] Add CSRF-protected management and navigation in routers/web/web.go, routers/web/repo/setting/environments.go and templates/repo/settings/environments.tmpl with disabled hiding, secret names and variable editing. Localize in options/locale/locale_en-US.json.
- [ ] T018 [US1] Record requests before evaluation in services/actions/deployment.go. Bind server provenance, revision and actors, verify PR head and reusable origin, Actions and secret eligibility, reject unresolved or disabled targets and record explicit unrestricted authorization. Keep token permissions unchanged.
- [ ] T019 [US1] Evaluate after needs, conditions and expansion in services/actions/run.go, services/actions/job_emitter.go, services/actions/approve.go, services/actions/rerun.go and services/actions/reusable_workflow.go. Skip parents and known ordinary jobs. Block unsupported gates until implemented.
- [ ] T020 [US1] Pass service validation into the conditional runner claim in models/actions/task.go and services/actions/task.go. Recheck enablement, work, identity, generation and trust, commit authorization with encrypted task inputs and discard failed assembly snapshots before revalidation.
- [ ] T021 [US1] Overlay only task-local Secrets and Vars in services/actions/task.go with target precedence. Verify runner masking, suppress debug disclosure and redact before UpdateLog persistence in routers/api/actions/runner/runner.go through final log ingestion.

## Phase 4: User Story 2 — Review an exact deployment (P1)

**Goal** — Bind independent review and retries to exact attempts for FR-006 and FR-009–013.
**Independent test** — Select two runs with overlapping team and individual reviewers. Count one vote each, release one by quorum, reject the other and redeploy with empty votes.

### Tests

- [ ] T022 [P] [US2] Test pending filters, visibility before totals, decision errors, wrong paths, duplicate and stale versions and excluded actors in tests/integration/api_actions_deployments_test.go.
- [ ] T023 [P] [US2] Test comparison states, explicit bulk selection excluding arrivals, individual results and successful redeploy in tests/e2e/actions-deployment-environments.test.ts.
- [ ] T024 [P] [US2] Race final approval, rejection and two claims and simulate membership loss, cancellation and supersession in tests/integration/actions_deployment_review_test.go. Assert one outcome and at most one task.

### Implementation

- [ ] T025 [US2] Validate reviewer sets, team ownership and quorum in services/actions/environment.go. Expose atomic replacement and unreachable counts in routers/api/v1/repo/action_environment.go and templates/repo/settings/environments.tmpl.
- [ ] T026 [US2] Freeze repository and target success baseline, derive proposed authors including first deployment per research.md and distinguish absent and unavailable comparisons in services/actions/deployment_compare.go. Block independent decisions on uncertain attribution.
- [ ] T027 [US2] Implement hold entry, distinct current human votes, rejection and revocation in services/actions/deployment_review.go. Recheck designation, write and run access and actor exclusions at decision and claim, record lost eligibility, require fresh votes and return to hold on quorum loss.
- [ ] T028 [US2] Reconcile on decisions and periodic membership scans in services/cron/tasks_actions.go and services/actions/deployment.go. Notify eligible reviewers once per entry after commit with run links and resume through concurrency and max-parallel limits.
- [ ] T029 [US2] Propagate held status across siblings, attempts, icons, pending commit status and API conversion in models/actions/run_job_list.go, models/actions/status.go, services/actions/run.go and routers/web/repo/actions/view.go. Preserve independent execution and polling.
- [ ] T030 [US2] Bind fresh proposals only to reexecuted jobs in services/actions/rerun.go and routers/web/repo/actions/view.go with existing retry authorization, original and retry actors, success redeploy and stale work invalidation.
- [ ] T031 [US2] Implement shared review projection and versioned decision service in services/actions/deployment_review.go and expose pending, run detail and decisions per contract in routers/api/v1/api.go, routers/api/v1/repo/action_deployment.go and modules/structs/action_deployment.go.
- [ ] T032 [US2] Add review details before action, counts, elapsed time, gates, reasons and retry controls in web_src/js/components/RepoActionView.vue and routers/web/repo/actions/view.go. Test polling and comparison rendering in web_src/js/components/ActionRunView.test.ts.
- [ ] T033 [US2] Add paginated environment review and CSRF-protected bulk approval of checked IDs and versions with per-item results in routers/web/web.go, routers/web/repo/actions/deployments.go and templates/repo/actions/deployments.tmpl. Localize review controls in options/locale/locale_en-US.json.

## Phase 5: User Story 3 — Enforce release windows and permitted sources (P1)

**Goal** — Apply source policy before review and overlap gates for FR-007–008.
**Independent test** — Deny a same-name tag and unmatched branch before notification. Restart during a ten-minute hold and verify release at the later of quorum and expiry in both orders.

### Tests

- [ ] T034 [P] [US3] Cover typed prefix stripping, case, literal metacharacters and slash boundaries in services/actions/environment_ref_test.go.
- [ ] T035 [P] [US3] Exercise REST rule replacement, invalid waits, restart, both gate orders and cancellation with a controlled clock in tests/integration/actions_deployment_wait_test.go.

### Implementation

- [ ] T036 [US3] Promote doublestar/v4 in go.mod, run make tidy and implement validated full-name matching in services/actions/environment_ref.go per research.md. Enforce resolved sources before notification and again at claim in services/actions/deployment.go.
- [ ] T037 [US3] Save ref sets and wait policy atomically via services/actions/environment.go, routers/api/v1/repo/action_environment.go and templates/repo/settings/environments.tmpl with localized validation in options/locale/locale_en-US.json.
- [ ] T038 [US3] Persist entry and due times once, evaluate all gates concurrently and audit results in services/actions/deployment.go. Scan indexed due batches every minute in services/cron/tasks_actions.go and refresh remaining gates without early release.

## Phase 6: User Story 4 — Reconstruct a release (P1)

**Goal** — Verify complete durable evidence for FR-014–015.
**Independent test** — Delete a target after rejection and later success. Reconstruct both from filtered events alone and distinguish intact, altered and truncated exports.

### Tests

- [ ] T039 [P] [US4] Test scoped filter, export and verification access, deletion retention and missing manifests in tests/integration/actions_environment_audit_test.go.
- [ ] T040 [P] [US4] Exercise changed, missing, reordered, unexpected and tail events in services/audit/environment_test.go.

### Implementation

- [ ] T041 [US4] Record hold exits, cancellation, timeout, supersession, actual starts and terminal outcomes before cleanup in services/actions/deployment.go, services/actions/task.go and services/cron/tasks_actions.go. Check every event against the data-model.md evidence inventory including denial and unrestricted starts.
- [ ] T042 [US4] Persist independent export manifests in models/audit/environment_manifest.go and register modelmigration/v29/v371.go in modelmigration/migrations.go per data-model.md `manifest.scope`, `manifest.filters`, `manifest.cutoff`, `manifest.ordered event IDs`, `manifest.SHA-256 digests`. Keep manifests and evidence outside routine pruning.
- [ ] T043 [US4] Implement committed-record verification against retained membership in services/audit/environment.go and expose authorized filter, sequence, manifest reference and verification with affected IDs in routers/web/shared/audit/audit.go and routers/web/web.go.
- [ ] T044 [US4] Complete 1.28 Swagger registration in routers/api/v1/swagger/action_environment.go, run make generate-swagger and validate templates/swagger/v1-openapi3.generated.json against contracts/interfaces.md. Run quickstart.md checks 1–4 and automated checks before the 22 January 2027 freeze.

## Phase 7: User Story 5 — Coordinate shared releases and incidents (P2, 1.29)

**Goal** — Extend protection across repositories with accountable exceptions for FR-016–020.
**Independent test** — Grant two repositories a target. Decide requests separately, revoke a pending grant and confirm an independent override affects only its selected hold and repository history.

### Tests

- [ ] T045 [P] [US5] Test organization management, foreign grants, transfers, local conflicts and history visibility in tests/integration/api_actions_shared_environments_test.go.
- [ ] T046 [P] [US5] Test HTTPS payload, blocked redirects, retries, timeout, credential rotation, mismatched binding, expiry and replay in tests/integration/api_actions_deployment_requests_test.go.
- [ ] T047 [P] [US5] Test override confirmation, independence, reason, rejection races, mandatory checks and audit failure in tests/integration/api_actions_deployment_override_test.go.

### Implementation

- [ ] T048 [US5] Register grant, policy and request storage in models/actions/environment_service.go and modelmigration/v29/v372.go via modelmigration/migrations.go per data-model.md `1.29 grants and service.organization environment`, `1.29 grants and service.owned repo`, `1.29 grants and service.Service ID`, `1.29 grants and service.endpoint`, `1.29 grants and service.credential reference`, `1.29 grants and service.version`, `1.29 grants and service.opaque ID`, `1.29 grants and service.deployment`, `1.29 grants and service.service version`, `1.29 grants and service.expiry`, `1.29 grants and service.delivery state`, `1.29 grants and service.retry time`, `1.29 grants and service.final verdict`, `1.29 grants and service.reason`, `1.29 grants and service.enumerated bypasses`.
- [ ] T049 [US5] Resolve local and inherited candidates together in services/actions/environment.go and services/actions/deployment.go. Reject shadows, block ambiguity, reconcile transfers and revocations, recheck grants at claim and partition votes and baselines by repository.
- [ ] T050 [US5] Mirror admin management with owned repository grants and write-only service credentials in routers/api/v1/org/action_environment.go, routers/api/v1/api.go, routers/web/org/setting/environments.go, routers/web/web.go and templates/org/settings/environments.tmpl. Show inherited policy read-only in templates/repo/settings/environments.tmpl.
- [ ] T051 [US5] Dispatch after commit from services/actions/deployment_delivery.go and services/cron/tasks_actions.go with bounded same-ID retries, webhook egress checks each time, no redirects and contract-only payload. Audit delivery and display unanswered or failed requests as outstanding in web_src/js/components/RepoActionView.vue.
- [ ] T052 [US5] Authenticate TLS callbacks and bind current service credentials to the outstanding request and exact work in routers/api/v1/api.go, routers/api/v1/actions/deployment_request.go and services/actions/deployment.go. Serialize gate-only approval, final rejection, idempotent replay and stale conflicts. Audit refusals safely.
- [ ] T053 [US5] Add confirmed override with bypass preview and incident reason in web_src/js/components/RepoActionView.vue, routers/web/repo/actions/view.go and routers/api/v1/repo/action_deployment.go. Serialize independent site-admin checks, preserved decisions and audited bypasses in services/actions/deployment.go before immediate scheduling with mandatory revalidation.
- [ ] T054 [US5] Implement newest-first filtered history with visibility before pagination, approvers, exceptions and outcomes in models/actions/deployment.go and routers/api/v1/repo/action_deployment.go. Register 1.29 DTOs and Swagger in modules/structs/action_deployment.go and routers/api/v1/swagger/action_environment.go. Localize in options/locale/locale_en-US.json.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T055 [P] Document rollout, scheduler drain, consistent settings, retry requirements and separate evidence backups in custom/conf/app.example.ini and prepare the companion cheat-sheet update described in specs/001-deployment-environments/plan.md.
- [ ] T056 [P] Run make fmt, make generate-swagger and changed-area lint targets from specs/001-deployment-environments/quickstart.md. Check generated templates/swagger/v1-swagger.generated.json against both release contracts.
- [ ] T057 Run the full specs/001-deployment-environments/quickstart.md suite including supported database upgrades per docs/testing.md. Record SC-001–005 pilot results including isolation, evidence completeness, protected share, separate exceptions, median and p95 holds including cancellations and timed auditor reconstruction.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → 1.28 acceptance → US5 → polish.

US2 uses US1 claims and targets. US3 uses US2 hold reconciliation. US4 validates all prior event producers. US5 extends the verified transition and evidence paths. This is integration order. Isolated checks can use fixtures. Serialize shared service, route, migration and locale edits. Migration filenames are proposed for this checkout. Allocate consecutive free IDs on each delivery branch and use its active version package.

## Parallel examples by story

| Story | Concurrent work after prerequisites |
|---|---|
| US1 | T011 and T012 cover different surfaces. Then pair T013 with T014. |
| US2 | T022, T023 and T024 split REST, browser and race coverage. |
| US3 | T034 and T035 split matcher and scheduling checks. |
| US4 | T039 and T040 split access and integrity checks. |
| US5 | T045, T046 and T047 split grants, callbacks and overrides. |

## Implementation Strategy

Use T001–T021 as an isolated MVP with unrestricted repository targets. Keep the feature off by default. Demonstrate each subsequent story against its independent test before integrating the next. Apply formatting, lint, Swagger regeneration after API changes and relevant quickstart checks at each increment. Require US1–US4 for 1.28. Add US5 separately in 1.29.

