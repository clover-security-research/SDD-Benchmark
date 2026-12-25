---
description: "Implementation tasks for external secret backends and rotation for Actions"
---

# Tasks: External secret backends and rotation for Actions

**Input**: [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [management](contracts/management.md), [workflow](contracts/workflow.md) and [provider](contracts/provider.md) contracts, and [pilot quickstart](quickstart.md).

Paths are repository-relative unless identified as companion work. Field citations use the entity and field names from the data model. A parallel marker applies within the batch identified under execution order. Write the specified acceptance checks first and observe the relevant failure before implementing the behavior.

## Phase 1: Setup

- [ ] T001 Run `make help` and read `docs/development.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/guidelines-refactoring.md` and `docs/testing.md`. Locate the companion runner release and documentation checkout needed for the workflow contract and configuration cheat sheet before qualifying a release.
- [ ] T002 Register the default-off switch and 60-second cache limit in `modules/setting/actions.go` and `custom/conf/app.example.ini`. Support zero TTL and reject negative durations.

## Phase 2: Foundation

- [ ] T003 [P] Define and register organization configuration models in `models/actions/secret_backend.go` following data-model.md (`Connection.ID`, `Connection.organization ID`, `Connection.identifier`, `Connection.provider`, `Connection.endpoint`, `Connection.auth method`, `Connection.encrypted bootstrap configuration`, `Connection.passthrough enabled`, `Connection.policy revision`, `Connection.created/updated times`, `Health observation.Connection ID`, `Health observation.configuration revision`, `Health observation.last check time`, `Health observation.result`, `Grant.ID`, `Grant.connection ID`, `Grant.exact canonical provider resource`, `Grant.nonempty unique key set`, `Grant.repository selector`, `Grant.environment selector`, `Grant.permitted modes`). Include provider-specific region/account and trusted controller bindings.
- [ ] T004 [P] Implement bounded HTTPS endpoint validation and checked transport using `modules/egress/` in `services/actions/externalsecrets/transport.go`. Enforce policy at every dial including SDK retries, reject redirects and unchecked proxies, and gate every outbound operation on enablement.
- [ ] T005 [P] Define adapter operations, deadlines, classified errors, generation binding and default-deny capability checks in `services/actions/externalsecrets/provider.go` per `contracts/provider.md`. Keep provider response bodies and sensitive selectors out of errors.
- [ ] T006 [P] Define allowlisted configuration, reference-decision and lease event writers in `models/audit/external_secrets.go` per data-model.md (Audit event.actor, time, affected scope, attempt and task IDs, safe reference label, mode, decision/reason code, cache result and lease transition). Use static positions for denied unknown references.
- [ ] T007 Implement owner-checked connection, grant and approval service operations in `services/actions/externalsecrets/management.go`. Use organization-scoped lookups, SECRET_KEY encryption, blank replacement semantics and endpoint rebinding. Make grant withdrawal, revision changes and configuration audit atomic. Match every dimension of a tuple in one current grant and verify repository membership at use.
- [ ] T008 Register portable schema changes in `modelmigration/migrations.go` and `modelmigration/v29/v370.go`, including approval, origin, runner capability, delivery ownership, issuance/cleanup and rotation observation storage required below. Follow additive XORM registration and preserve historical ordinary jobs. Verify upgrade from the preceding schema in `modelmigration/v29/v370_test.go`.
- [ ] T009 Build the controlled provider, controllable clock, operation barriers, call recorder and authenticated runner/REST harness for `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go`. Allow story checks to seed connections, grants and approvals through the shared services.

**Checkpoint**: Shared controls and fixtures can exercise policy without contacting a live provider.

## Phase 3: US1 — Deploy with a secret kept in Vault (P1, MVP)

**Independent test**: Seed two service grants and an approved deployment. Invoke one reusable workflow for each service. Verify masked, field-only delivery, distinct backend workload identities and clean retained records. An unapproved job stays held. A locally denied or fork-origin job makes zero provider calls, including on rerun.

- [ ] T010 [P] [US1] Add workflow contract cases for supported scalar positions, nested inputs, malformed calls, unsafe segments and alias collisions in `modules/actions/jobparser/external_secrets_test.go`.
- [ ] T011 [P] [US1] Exercise the independent test through runner assignment in `tests/integration/actions_external_secrets_vault_test.go`, including default-off stored secrets, old runners, missing field, stale claim, partial failure and denial during a paused read.
- [ ] T012 [P] [US1] Implement descriptor extraction before ordinary expression evaluation in `modules/actions/jobparser/external_secrets.go` and `modules/actions/jobparser/jobparser.go` per data-model.md (`Reference.static connection identifier`, `Reference.path expression`, `Reference.requested key`, `Reference.delivery mode`). Recognize both call forms, reserve collision-free aliases case-insensitively and retain only safe positions/templates.
- [ ] T013 [P] [US1] Persist original event evidence in `services/actions/notify.go`, `services/actions/job_emitter.go`, `services/actions/reusable_workflow.go` and `services/actions/rerun.go` per data-model.md (`Origin.original event`, `Origin.acting repository ID`, `Origin.head/source repository`, `Origin.immutable commit`). Preserve head/base IDs, source chain and linked upstream trust. Deny fork PRs, fork pull_request_target and unverifiable historical provenance.
- [ ] T014 [P] [US1] Implement authoritative KV v2 reads in `services/actions/externalsecrets/vault.go` per data-model.md (`Provider identity mapping.Connection`, `Provider identity mapping.acting repository ID`, `Provider identity mapping.distinct environment name or explicit absence`, `Provider identity mapping.backend-controlled workload binding`). Use bootstrap AppRole only to establish the mapped per-attempt workload login, attach safe identity metadata, project the selected string and retain only a non-bearer cleanup locator.
- [ ] T015 [US1] Hold literal named-environment jobs and bind owner approvals in `services/actions/approve.go` and `models/actions/environment_approval.go` per data-model.md (`Environment approval.organization`, `Environment approval.repository`, `Environment approval.original run`, `Environment approval.run attempt`, `Environment approval.job row ID`, `Environment approval.workflow commit`, `Environment approval.exact environment`, `Environment approval.approver ID`, `Environment approval.time`). Recheck eligibility, trust and ordinary scheduling on release. Distinguish absent environment from unverified names.
- [ ] T016 [US1] Record DeclareRequest capabilities in `routers/api/actions/runner/runner.go` and `models/actions/runner.go`. Match external jobs only to external-secrets-v1 runners with cancellation support in `models/actions/run_job_queue.go` and surface the waiting reason in `templates/repo/actions/job_queue.tmpl`.
- [ ] T017 [US1] Implement exclusive post-commit preparation in `services/actions/task.go` and `services/actions/helper.go` per data-model.md (`Delivery.RepoID`, `Delivery.RunID`, `Delivery.RunAttemptID`, `Delivery.ActionRunJob.ID`, `Delivery.TaskID`, `Delivery.workload identity`, `Delivery.grant revision`, `Delivery.reference`, `Delivery.value`, `Delivery.token`, `Delivery.mask set`, `Delivery.cache entry`). Canonicalize job-specific inputs and authorize the whole batch before I/O. Recheck liveness, policy and authority at delivery. Rewrite only the ephemeral payload and deliver via authenticated TLS Task.Secrets. Fence ambiguous polls, release partial acquisitions and propagate sanitized terminal failures without requeue loops.
- [ ] T018 [US1] Implement durable issuance intents and conditional cleanup claims in `models/actions/external_lease.go` and `services/actions/cleanup.go` per data-model.md (`Lease record.local operation ID`, `Lease record.attempt`, `Lease record.connection generation`, `Lease record.purpose`, `Lease record.expiry`, `Lease record.renewal deadline`, `Lease record.state`, `Lease record.provider lease ID or token accessor`). Persist safe locators before delivery, reconcile unknown outcomes by correlation or maximum TTL, retain generation-specific cleanup configuration and suspend calls while disabled.
- [ ] T019 [US1] Qualify companion runner masking against `specs/001-actions-external-secrets/contracts/workflow.md` via `tests/integration/actions_external_secrets_vault_test.go`. Implement runner-side masking before evaluation/upload, drop secret-bearing output keys and values, suppress unsafe summaries, and exclude RPC bodies from traces. Advertise the versioned capability only on a build satisfying the complete contract, for the job types enabled in the pilot; require T032 before admitting required dynamic credentials. Gate dynamic and direct delivery until qualified.

## Phase 4: US2 — Connect a backend and grant access (P1)

**Independent test**: As owner create a connection, replace its credential, check health, grant a path and approve a pending deployment. Repeat management operations as a maintainer. Grant two repositories locally and verify the provider independently denies one.

- [ ] T020 [P] [US2] Cover every management route, status code, token scope, owner web form, cross-org lookup, approval replay and secret-free response from `contracts/management.md` in `tests/integration/actions_external_secrets_management_test.go`. Include site admin without membership and disabled-feature cases.
- [ ] T021 [P] [US2] Exercise save-time and dial-time policy, changed DNS, redirects, blocked probes, stale probe completion and zero blocked connections across adapter operations in `services/actions/externalsecrets/transport_test.go`.
- [ ] T022 [P] [US2] Implement revision-checked background probes in `services/actions/externalsecrets/health.go` and register them in `services/actions/init.go`. Report time and reachability without a data read.
- [ ] T023 [P] [US2] Add write-only input and metadata-only output DTOs in `modules/structs/secret_backend.go`, implement the management contract in `routers/api/v1/org/secret_backend.go` and mount it in `routers/api/v1/api.go`. Require actual ownership and applicable organization token scope, reject public-only tokens and annotate Swagger.
- [ ] T024 [P] [US2] Wire owner-only settings and CSRF-protected mutations in `routers/web/org/setting/secret_backend.go` and `routers/web/web.go`. Implement grants, blank credential replacement, health, owner history and pending approvals in `templates/org/settings/secret_backends.tmpl`, conditional navigation in `templates/org/settings/navbar.tmpl` and English text in `options/locale/locale_en-US.json`.
- [ ] T025 [US2] Verify exact AWS workload access independently of local grants in `services/actions/externalsecrets/aws.go` using explicit AWS SDK v2 STS and Secrets Manager clients, session tags/source identity, full ARN, regional account scope and KMS policy. Add dependencies in `go.mod` and run `make tidy`. Require a current controller permit from T028 before enabling AWS delivery.

## Phase 5: US3 — Rotate or revoke a credential during a run (P1)

**Independent test**: Rotate at 5 and 61 seconds, then revoke immediately after a read. Check the next resolution. Cancel one of two simultaneous leased jobs, retry it and deny renewal to its peer. Verify isolation, timely process termination and eventual release through restart.

- [ ] T026 [P] [US3] Cover authoritative hits, expiry, entitlement changes, rotation/promotion, controller outages and AWS KMS denial in `services/actions/externalsecrets/freshness_test.go` using controlled time.
- [ ] T027 [P] [US3] Exercise the provider renew/release and runner heartbeat contracts in `tests/integration/actions_external_secrets_lease_test.go`. Include concurrent claims, partial issuance, disable/re-enable, policy withdrawal, disconnected runner, cancellation, retry and restart during cleanup.
- [ ] T028 [P] [US3] Implement authenticated change-controller permits in `services/actions/externalsecrets/controller.go` per `contracts/provider.md`. Require coordinated writers for policy, KMS and version changes, drain permits before changes, bind AWS reads to both VersionId and AWSCURRENT, and verify authorization through delivery. Fail closed on uncoordinated deployments.
- [ ] T029 [P] [US3] Implement attempt-private reuse in `services/actions/externalsecrets/cache.go`. Enforce TTL and lease expiry, require fresh proof of exact version and data-read authorization for each hit, otherwise resolve authoritatively or deny. Discard state on attempt termination or ownership loss.
- [ ] T030 [US3] Wire permits, authoritative fallbacks and cache decisions into `services/actions/task.go` and `services/actions/externalsecrets/aws.go`. Release permits on all paths and discard material when the final permit or revision check fails.
- [ ] T031 [US3] Add Vault dynamic issuance, renewal and revocation in `services/actions/externalsecrets/vault.go`. Supervise active authorized attempts in `services/actions/cleanup.go`, link terminal and cancellation transitions in `services/actions/task.go` and `services/actions/cancel.go`, retry releases until confirmation or expiry and terminate on loss of required authority.
- [ ] T032 [US3] Bind UpdateTask deadline responses to the live runner/task in `routers/api/actions/runner/runner.go` and implement the companion runner watchdog per `specs/001-actions-external-secrets/contracts/workflow.md`. Start it before steps, bound extensions by lease and server use window, and stop processes on credential failure or disconnection by the deadline. Verify with the real compatible runner before enabling dynamic delivery.

## Phase 6: US4 — Authorize a tool and review its access (P2)

**Independent test**: Request the same field with direct access disabled and enabled. Verify qualified backend enforcement for that field and immediate denial after termination during a cleanup outage. Compare authorized summaries and audit records for successful and denied attempts.

- [ ] T033 [P] [US4] Cover the qualified endpoint and authenticated introspection contract in `tests/integration/actions_external_secrets_direct_test.go`. Check independent opt-in, read-only grants, sibling fields, wrong audience, disconnect, revoked policy and terminal-state races.
- [ ] T034 [P] [US4] Cover audit visibility, summary provenance, static positions for denied requests and credential-free retained data in `tests/integration/actions_external_secrets_audit_test.go`.
- [ ] T035 [P] [US4] Implement job-bound issuance and authenticated per-read introspection in `services/actions/externalsecrets/direct.go` and `routers/api/actions/external_secret_authority.go`. Mount the service-authenticated route in `routers/api/actions/actions.go`. Intersect request, current grant and backend rights, serialize terminal decisions and restrict responses to active state and exact tuple. Require an operator endpoint enforcing field projection, audience, backend policy and fail-closed job-end checks before minting.
- [ ] T036 [P] [US4] Render authorized server-authored reference summaries using `routers/api/actions/job_summary.go` and the repository Actions view in `routers/web/repo/actions/view.go`. Restrict owner configuration history separately and use only allowlisted audit metadata for both views.
- [ ] T037 [US4] Connect extToken dispatch to scoped issuance, masking, release and lease audit in `services/actions/task.go`. Deny native Vault/STS passthrough and unsupported deployments before minting. Qualify the operator endpoint with the direct-access trial in `specs/001-actions-external-secrets/quickstart.md`.

## Phase 7: Polish and release qualification

- [ ] T038 [P] Implement participating organizations over a stated window, reference and cache decisions, lease counts and rotation lag in `modules/metrics/collector.go` and `models/actions/external_secret_observation.go`. Deduplicate first successful delivery across nodes per connection/resource/version, distinguish baseline and unknown activation timestamps, and keep identifying data out of labels.
- [ ] T039 [P] Document operator configuration, workload bindings, change-controller and direct-access prerequisites using `custom/conf/app.example.ini` and the companion configuration cheat sheet. Include default-off, TTL and runner/provider qualification boundaries.
- [ ] T040 Format and lint touched Go/templates, regenerate and validate Swagger, and run targeted suites, the named integration suite and migrations using `Makefile` and `specs/001-actions-external-secrets/quickstart.md`. Confirm a matching test ran and check supported-database CI.
- [ ] T041 Execute the live Vault and AWS/KMS trials in `specs/001-actions-external-secrets/quickstart.md` with the qualified runner and cooperating services. Record outcomes separately for SC-001 through SC-005 per provider, including canary scans, backend identity, metrics and blocked-destination observations. Record unmet external prerequisites as unqualified and dispose of pilot credentials and resources.

## Dependencies and parallel execution

Setup → foundation → Vault MVP (US1). Owner service controls land in foundation so US1 can seed policy and approvals. US2 management and US1 runtime can then proceed concurrently. US3 integrates with US1 delivery and the US2 AWS adapter. US4 integrates with US1 dispatch and US3 lifecycle. Complete all four before release qualification.

| Phase | Parallel example | Join |
| --- | --- | --- |
| Foundation | T003–T006 use separate files | Complete T007–T009 before story work |
| US1 | T010 and T011 first, then T012–T014 | T015–T019 integrate parser, identity, claim and cleanup |
| US2 | T020 and T021 first, then T022–T024 | T025 supplies the AWS adapter for US3 |
| US3 | T026 and T027 first, then T028 and T029 | T030–T032 integrate delivery and supervision |
| US4 | T033 and T034 first, then T035 and T036 | T037 joins issuance to delivery |
| Polish | T038 and T039 | T040 then T041 |

## Implementation strategy

Validate static Vault KV delivery first with seeded owner configuration and a contract-compatible runner. This MVP uses authoritative reads on every resolution. Qualify the companion runner independently before advertising its capability. Add owner self-service, then qualify AWS freshness and dynamic lease supervision. Enable direct access only for a backend passing the separate job-end enforcement trial. Use each story's independent test as its delivery checkpoint.
