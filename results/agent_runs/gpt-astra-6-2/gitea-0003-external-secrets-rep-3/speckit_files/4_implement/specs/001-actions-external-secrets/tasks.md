---
description: "Implementation tasks for external secret backends and rotation for Actions"
---

# Tasks: External secret backends and rotation for Actions

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [pilot guide](quickstart.md). Implementation paths are relative to the repository root. Each field citation uses the record and field labels from the data model.

## Phase 1: Setup

- [X] T001 Review the applicable guides in `docs/development.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/guidelines-refactoring.md` and `docs/testing.md`. Run `make help` and check the existing Actions claim, migration and test entry points identified in the plan.
- [X] T002 Pin official Go v2 STS, Secrets Manager and DynamoDB clients in `go.mod`, run `make tidy` and include the resulting `go.sum`.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Load the default-off switch and configurable 60-second reuse limit in `modules/setting/actions.go`, document both in `custom/conf/app.example.ini` and follow the configuration cheat-sheet workflow in `docs/development.md`.
- [X] T004 [P] Define the provider interface, capability errors and bounded context-aware clients in `services/actions/externalsecret/provider.go` and `services/actions/externalsecret/transport.go`. Use instance egress policy at save and dial, verified TLS and explicit secondary endpoints. Reject redirects, unverifiable proxies, ambient bootstrap sources and unsafe issuance retries. Guard every operation including probes and cleanup on feature enablement and suppress sensitive diagnostics.
- [X] T005 [P] Define registered XORM management records in `models/actions/secret_backend.go`. Implement [data-model.md](data-model.md) fields `Connection.ID`, `Connection.owner organization ID`, `Connection.normalized name`, `Connection.provider`, `Connection.HTTPS endpoint`, `Connection.provider profile`, `Connection.passthrough enabled`, `Connection.revision`, `Connection.enabled/deleting state`, `Connection.health result and checked time`, `Workload binding.Connection`, `Workload binding.caller repository ID`, `Workload binding.environment or explicit none`, `Workload binding.backend principal ID`, `Workload binding.region/account or Vault mount`, `Workload binding.encrypted bootstrap settings`, `Grant.ID`, `Grant.connection`, `Grant.exact canonical path and key`, `Grant.all-repositories flag`, `Grant.selected repository ID rows` and `Grant.optional allowed environment rows`. Apply the record invariants including exact comparison across SQL collations and instance SECRET_KEY protection.
- [X] T006 [P] Implement durable decisions and immutable sanitized events in `models/actions/secret_access.go` per [data-model.md](data-model.md) fields `Trusted workflow and deployment approval.Owner decision`, `Trusted workflow and deployment approval.immutable caller/called source identities and SHAs`, `Trusted workflow and deployment approval.trusted event/ref`, `Trusted workflow and deployment approval.job ID`, `Trusted workflow and deployment approval.run attempt ID`, `Trusted workflow and deployment approval.resolved environment`, `Trusted workflow and deployment approval.actor and time`, `Audit event.Time`, `Audit event.actor or workload`, `Audit event.attempt`, `Audit event.organization/repository/environment`, `Audit event.connection ID`, `Audit event.reference ID and protected metadata`, `Audit event.operation`, `Audit event.result`, `Audit event.cache status`, `Audit event.lease transition` and `Audit event.backend request ID`. Preserve attribution across deletion.
- [X] T007 [P] Implement durable acquisition and rotation records in `models/actions/secret_lease.go` per [data-model.md](data-model.md) fields `Attempt authorization and lease.Organization`, `Attempt authorization and lease.repository`, `Attempt authorization and lease.environment`, `Attempt authorization and lease.run/attempt/job/task IDs`, `Attempt authorization and lease.runner ID`, `Attempt authorization and lease.connection and grant revision`, `Attempt authorization and lease.reference`, `Attempt authorization and lease.provider request correlation ID`, `Attempt authorization and lease.opaque registration ID`, `Attempt authorization and lease.state`, `Attempt authorization and lease.confirmed expiry`, `Attempt authorization and lease.renewal deadline`, `Attempt authorization and lease.cleanup claimant/revision`, `Rotation observation.Connection/resource`, `Rotation observation.provider epoch/version`, `Rotation observation.effective time and source`, `Rotation observation.first current resolution time` and `Rotation observation.last demand time`. Provide conditional transitions and per-epoch uniqueness.
- [X] T008 Migrate the above SQL records additively in `modelmigration/v29/v370.go` and register the next migration in `modelmigration/migrations.go`. Verify schema parity and upgrade of an existing database with `make test-migration`.

## Phase 3: US1 — Connect a backend and grant access (P1)

**Goal and independent test**: An owner configures two repositories with different workload bindings. Compare owner and maintainer access through web and REST, probe time and result, and provider audit identity for an allowed and a backend-denied operation using the fixture workload.

- [ ] T009 [P] [US1] Start `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with owner management contract cases for CRUD, pagination, tenant isolation, revision conflicts, sanitized errors, denied maintainer and nonmember site admin, health-only probes and provider-independent denial. Use deterministic provider doubles and assert call counts.
- [X] T010 [P] [US1] Cover save-time validation and actual dial destinations including DNS changes, redirects and secondary auth/probe endpoints in `services/actions/externalsecret/transport_test.go`.
- [X] T011 [P] [US1] Implement workload-specific Vault AppRole login, safe probe and authoritative latest KV v2 field read with backend correlation in `services/actions/externalsecret/vault.go`. Reject unsupported consistency or identity profiles.
- [X] T012 [P] [US1] Implement explicit AWS workload-role STS sessions and safe probes in `services/actions/externalsecret/aws.go`. For mediated reads require exact ARN, AWSCURRENT and equal active strongly consistent workload/resource generations before and after reading, matching returned version under the writer protocol in research.md. Fail closed on missing evidence and reject dynamic leases and direct tokens.
- [ ] T013 [US1] Implement owner-only management in `services/actions/externalsecret/management.go`: enforce org-scoped lookups, exact grants and bindings, safe endpoint/profile validation, credential retention on patch and allowlisted views. Audit failures and commit each successful mutation with its event, revision change and registration fence. Retain cleanup binding while deletion is pending.
- [X] T014 [P] [US1] Expose all connection/grant methods from contracts/interfaces.md in `routers/api/v1/org/secret_backend.go` and `routers/api/v1/api.go` with safe DTOs in `modules/structs/secret_backend.go`. Enforce token scopes, specified status codes, pagination and Swagger annotations.
- [X] T015 [P] [US1] Wire owner settings navigation, CSRF-protected connection/grant forms and health display through `routers/web/web.go`, `routers/web/org/secret_backend.go`, `templates/org/settings/secret_backends.tmpl` and `options/locale/locale_en-US.json`.
- [X] T016 [P] [US1] Schedule bounded reachability-only probes in `services/cron/tasks_actions.go`. Update only health columns and suspend calls when disabled.

## Phase 4: US2 — Use a secret in a reusable workflow (P1)

**Goal and independent test**: Claim a reviewed reusable deployment as its caller. Only the approved attempt receives the requested masked field. An ungranted sibling or fork rerun causes zero reads or issuance.

- [X] T017 [P] [US2] Exercise structural parsing, nested inputs, approved caller context, full ARNs, duplicate YAML keys and ambiguous components in `modules/actions/jobparser/external_secret_test.go`.
- [ ] T018 [P] [US2] Extend `tests/integration/actions_external_secrets_test.go` with real authenticated claims, stored-secret compatibility, disabled mode, caller/rerun and privileged-trigger denials, missing approval, mixed batches, partial failure, concurrent withdrawal and incompatible runners. Check provider counts, terminal state, dependents and retained canaries.
- [X] T019 [P] [US2] Parse only complete job-env declarations before interpolation in `modules/actions/jobparser/external_secret.go` per contracts/interfaces.md and [data-model.md](data-model.md) fields `Reference.Job YAML env name`, `Reference.operation`, `Reference.literal connection/key` and `Reference.path segments and permitted substitutions`. Preserve queued declarations, reject unsupported positions and keep token issuance disabled pending US4.
- [ ] T020 [US2] Implement live authority checks in `services/actions/externalsecret/authority.go`. Derive caller chain, protected push or authorized dispatch, reviewed immutable code including checkouts, bounded inputs, environment, active task and assigned runner from server records. Deny PR-derived and indeterminate execution. Check current org membership of repository, workload binding and all grant dimensions per tuple.
- [X] T021 [US2] Add audited owner actions for workflow revision and pending attempt/environment approval in `routers/web/org/secret_backend.go`, `routers/web/repo/actions.go`, `templates/org/settings/secret_backends.tmpl` and `templates/repo/actions/view.tmpl`. Hold environment jobs until approved and require a new decision on source or attempt change.
- [ ] T022 [US2] Qualify or extend the external runner and actionslib claim protocol as required by contracts/interfaces.md, pin compatible versions in `go.mod` and refresh `go.sum`. Implement authenticated capability negotiation in `routers/api/actions/runner/runner.go`. Require administrator-controlled qualified runners, masks before diagnostics and suppression of secret-bearing outputs/summaries. Verify with a real client before enabling delivery.
- [ ] T023 [US2] Implement batch resolution in `services/actions/externalsecret/resolve.go`: authorize every final tuple before the first read, prepare acquisition before side effects, use fresh reads, recheck live authority and conditionally activate against current revisions before delivery. Keep provider I/O outside transactions, audit decisions and compensate lost issuance, partial acquisition or failed handoff.
- [ ] T024 [US2] Integrate resolution at claim in `services/actions/task.go`. Rewrite only outbound YAML with collision-free aliases in Task.Secrets, fail permanent errors before steps with safe env-name diagnostics and notify dependents. Bind delivery to the same active attempt and runner.
- [ ] T025 [US2] Show reference aliases, time, outcome and lease state to authorized job viewers in `routers/web/repo/actions.go` and `templates/repo/actions/view.tmpl`. Restrict canonical paths to separately authorized viewers and localize strings in `options/locale/locale_en-US.json`.

## Phase 5: US3 — Honor rotation and end access (P1)

**Goal and independent test**: Rotate or revoke between two resolutions inside the reuse window, then cancel one of two concurrent dynamic jobs. Check freshness, independent registrations, backend release and distinct job records.

- [ ] T026 [P] [US3] Add controlled-clock and barrier cases in `services/actions/externalsecret/lifecycle_test.go` for rotation, policy withdrawal, validity evidence, zero window, late renewal and cleanup races.
- [ ] T027 [P] [US3] Extend `tests/integration/actions_external_secrets_test.go` with concurrent attempts, terminal outcomes, lost heartbeat, partitioned runner, restart, cleanup outage and idle rotation metrics. Assert runner stop by last confirmed expiry and independent backend release.
- [ ] T028 [P] [US3] Implement validated attempt-local reuse in `services/actions/externalsecret/cache.go` per [data-model.md](data-model.md) fields `Reuse entry (memory only).Task`, `Reuse entry (memory only).attempt`, `Reuse entry (memory only).authority`, `Reuse entry (memory only).connection revision`, `Reuse entry (memory only).grant revision`, `Reuse entry (memory only).path`, `Reuse entry (memory only).key`, `Reuse entry (memory only).provider version`, `Reuse entry (memory only).value`, `Reuse entry (memory only).evidence time` and `Reuse entry (memory only).lease and window deadline`. Integrate in `services/actions/externalsecret/resolve.go`, reread or deny without positive evidence and discard on invalidation or end.
- [ ] T029 [P] [US3] Add qualified Vault dynamic issuance, validity, renew and release to `services/actions/externalsecret/vault.go`. Require per-attempt bounded leases, correlation-based recovery and bounded orphan lifetime under lost responses.
- [ ] T030 [US3] Implement revision-checked renewal, single-claimant cleanup and reconciliation in `services/actions/externalsecret/lifecycle.go` and `services/cron/tasks_actions.go`. Fence on terminal state, withdrawal, ownership change, loss of heartbeat or disablement. Retry release with backoff after outages/restarts, compensate late renewals and expire outstanding leases locally while disabled.
- [ ] T031 [US3] Wire authenticated lease heartbeat and terminal updates in `routers/api/actions/runner/runner.go` and `services/actions/task.go`. Confirm deadlines only after active authority and renewal succeed. Qualify the runner's independent stop on partition or expiry and exercise success, failure, cancel and timeout.
- [ ] T032 [US3] Reconcile authoritative metadata-only epoch history including idle rotations in `services/actions/externalsecret/rotation.go`. Expose adopting organizations, resolution volume, validated hit ratio, issued/active leases, pending epochs, last demand and once-per-epoch first-current latency in `modules/metrics/collector.go`. Preserve unknown timing and exclude sensitive or high-cardinality labels.

## Phase 6: US4 — Let a tool authenticate directly (P2)

**Goal and independent test**: Compare explicit token requests with owner opt-in off and on. Use the token at Vault for the granted field, sibling key, raw path and prior version. Repeat after withdrawal and job end.

- [ ] T033 [P] [US4] Cover the authenticated engine callback contract, replay, mismatched token/tuple, stale heartbeat, disablement and unavailable validation in `services/actions/externalsecret/passthrough_test.go`.
- [ ] T034 [P] [US4] Extend `tests/integration/actions_external_secrets_test.go` with explicit extToken claims against a projection-engine fixture, absent opt-in, AWS/stock Vault denial, masking and withdrawal during an active job.
- [ ] T035 [US4] Implement the connection-bound authenticated TLS validation route and live check in `routers/web/web.go` and `services/actions/externalsecret/passthrough.go`. Bind every read to its registration, Vault token identity, caller and exact tuple. Prevent caching/replay and fail closed on every loss of authority.
- [ ] T036 [US4] Enable explicit extToken delivery in `services/actions/externalsecret/resolve.go` and `services/actions/externalsecret/vault.go` only for opted-in qualified engines. Mint one bounded revocable token per requested field through a constrained role, fence registrations on withdrawal/end and reuse US3 cleanup. Verify backend denial of raw KV, siblings, history, list, token management and self-renewal.

## Phase 7: Polish and cross-cutting validation

- [ ] T037 Regenerate and validate API documentation from `routers/api/v1/org/secret_backend.go` with `make generate-swagger` and `make swagger-validate`. Run `make fmt`, `make lint-go`, `make lint-templates`, migration tests and the focused unit and integration suites in `specs/001-actions-external-secrets/quickstart.md`.
- [ ] T038 Execute both provider pilots in `specs/001-actions-external-secrets/quickstart.md` with the qualified runner, operator-owned AWS writer/table and Vault engines. Verify destination authentication, backend attribution, retained-data canary scans, latency and operation counts. Require pilot evidence before enabling each profile.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → final validation. US2 uses US1 bindings. US3 extends US2's fresh-read delivery. US4 relies on the same authority and lease lifecycle. These dependencies apply to completed increments. Each independent test above can run without implementing later stories.

| Phase | Parallel example |
| --- | --- |
| Foundation | T003–T007 touch separate files. Join before T008. |
| US1 | T009–T012 can start together. After T013, REST, settings UI and probes (T014–T016) can proceed together. |
| US2 | T017–T019 can start together. Complete runner qualification before integrating claim delivery. |
| US3 | T026–T029 can proceed together against the existing US2 interfaces. Join before lifecycle integration. |
| US4 | T033 and T034 exercise different boundaries before T035–T036. |

## Implementation strategy

Deliver US1 first as the management MVP. Verify independent backend authorization using the provider fixtures. Add US2 for the first trusted end-to-end deployment with fresh mediated reads. Validate each subsequent increment against its independent test before enabling dynamic leases or direct access. Keep profiles disabled until their external prerequisites pass the pilot.


## Implementation validation

The repository configuration and example for T003 are in the working tree. The companion configuration cheat sheet lives in a separate repository.

T022 runner qualification failed. A local build of `gitea.dev/runner@v1.0.8` sent authenticated Declare fields 1 and 2 (version and labels). It omitted field 3 (capabilities). The published actionslib v1.8.0 task and update messages have no lease-expiry acknowledgment. External-reference claims therefore end before runner handoff. The positive delivery, lease, projection-engine and operator pilot scenarios are outstanding.
