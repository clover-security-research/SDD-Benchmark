---
description: "Implementation tasks for external Actions secrets in Gitea 1.29"
---

# Tasks: External Secret Backends & Rotation for Actions

Use [the specification](spec.md), [implementation plan](plan.md), [provider decisions](research.md), [data model](data-model.md), and the [management](contracts/management.md) and [runtime](contracts/runtime.md) contracts. Paths are relative to the Gitea root unless identified as companion work. A [P] task can run alongside the listed peer once its prerequisites are complete.

## Phase 1 — Setup

- [ ] T001 Select maintained Vault and AWS SDK v2 clients for the provider operations in research.md, reconcile dependencies in `go.mod` and `go.sum` with make tidy, and identify the actionslib and runner versions needed for the runtime contract.
- [X] T002 Implement both instance settings in `modules/setting/actions.go` and document them in `custom/conf/app.example.ini`. Default external secrets off and reuse to 60s, allow zero TTL, reject negative TTL, and require Actions itself to be enabled.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Register the XORM policy records and composite uniqueness constraints in `models/actions/external_secret_policy.go`. Implement the following fields and relationships as defined in [data-model.md](data-model.md): `Connection.ID`, `Connection.organization ID`, `Connection.normalized name`, `Connection.provider`, `Connection.HTTPS endpoint`, `Connection.public profile parameters`, `Connection.authentication method`, `Connection.encrypted credential`, `Connection.passthrough flag`, `Connection.policy revision`, `Connection.created/updated times`, `Grant.ID`, `Grant.connection ID`, `Grant.exact canonical provider path`, `Grant.exact key`, `Grant.repository scope`, `Grant.revision`, `Grant repository.Grant ID`, `Grant repository.repository ID`, `Grant environment.Grant ID`, `Grant environment.exact environment name`, `Health.Connection ID`, `Health.probed revision`, `Health.last checked time`, `Health.reachability category`.
- [ ] T004 [P] Register the mandatory journals and indexes in `models/actions/external_secret_events.go` and `models/actions/external_secret_cleanup.go`. Implement [data-model.md](data-model.md), “Lease and release” (internal ID, task/job/attempt, connection generation, reference, state, expiry, next retry, retry count, encrypted revocation-only handle) and “Events and measurements” (all configuration, resolution and rotation fields). Keep cleanup handles inaccessible to event queries and preserve historical identities after deletion.
- [ ] T005 [P] Build a cancellation- and timeout-aware checked client in `services/actions/externalsecrets/transport.go` using modules/egress policy. Validate the HTTPS origin at save and each operation, dial the checked address with original TLS name, reject redirects and unsafe proxies/reused connections, and constrain SDK discovery, retries and identity/freshness calls to checked destinations.
- [ ] T006 Add and register the additive schema in `modelmigration/v29/v370.go` and `modelmigration/migrations.go` after T003–T004. Create empty tables and indexes on all four SQL engines, preserving native secrets and existing runs.

## Phase 3 — US1: Run a workflow with a granted secret (P1, MVP)

**Goal and independent test.** Run one trusted reusable workflow for two permitted service inputs. Verify masking, zero secret calls or steps for an ungranted input, and distinct backend principals when the second repository is denied.

- [ ] T007 [P] [US1] Add management contract cases in `tests/integration/api_actions_secret_backends_test.go` for owner membership, scopes, disabled routes, redaction, nested ownership, grant replacement, ETags and error statuses.
- [ ] T008 [P] [US1] Add parser cases in `modules/actions/jobparser/external_secrets_test.go` for supported scalar locations, quoted arguments, nested interpolation, unsafe substitutions, reusable/matrix expansion and native secrets.
- [ ] T009 [P] [US1] Establish TestActionsExternalSecrets in `tests/integration/actions_external_secrets_test.go` with controlled providers, call counters, clock and real dispatch/RPC boundaries. Exercise the independent test on both adapters, unknown/fork provenance, batch failure, missing environment, stale assignment, feature disabled and incompatible runner. Inspect setup logs, outputs, summaries and stored job records for marker leakage.
- [ ] T010 [US1] Implement shared transactional owner CRUD in `services/actions/externalsecrets/management.go` per management.md. Check org.IsOwnedBy, validate public profiles and exact grant tuples, enforce revision preconditions, encrypt write-only credentials with SECRET_KEY, re-enroll changed endpoints, and write configuration events atomically. Handle org/repo deletion or transfer without broadening scope, retire generations and fence in-flight delivery/authority on withdrawal.
- [ ] T011 [P] [US1] Implement management DTOs, Swagger declarations and paginated scoped routes in `modules/structs/action_secret_backend.go`, `routers/api/v1/org/action_secret_backend.go` and `routers/api/v1/api.go` using T010 and the exact methods, revisions, redacted fields and status codes in management.md.
- [ ] T012 [P] [US1] Implement owner-only connection and grant forms, inspection and navigation via `routers/web/org/action_secret_backend.go`, `routers/web/web.go`, `templates/org/settings/secret_backends.tmpl`, `templates/org/settings/navbar.tmpl` and `options/locale/locale_en-US.json`. Use CSRF, revision checks and T010, hide disabled routes and keep auth inputs write-only.
- [ ] T013 [US1] Parse and preserve external reference descriptors in `modules/actions/jobparser/jobparser.go`, `modules/actions/jobparser/workflow_call.go` and `modules/actions/jobparser/external_secrets.go`. Implement [data-model.md](data-model.md), “Job attempt” descriptor fields (call type, connection name, literal key, path expression). Recognize both calls before normal evaluation, reject unsupported forms/locations and defer token delivery until US3.
- [ ] T014 [US1] Implement the admission principal and whole-batch grant check in `services/actions/externalsecrets/admission.go`. Bind all runtime identity fields in [data-model.md](data-model.md), “Job attempt”, to committed server state. Verify executable provenance, fork origin and every reusable caller restriction even after approval/rerun. Resolve scalar or mapped environment and typed inputs/matrix once, validate each segment, then match exact provider path/key, current owner/repo and environment in Go before any provider operation.
- [ ] T015 [P] [US1] Implement scoped AppRole bootstrap and KV v2 masked reads in `services/actions/externalsecrets/vault.go` following research.md. Use fixed repository/environment role policies, attempt attribution and authoritative primary routing on every read. Project only the requested string field and deny unavailable versions and ACL failures.
- [ ] T016 [P] [US1] Implement KMS-backed masked reads in `services/actions/externalsecrets/aws.go` following research.md. Use explicit regional endpoints, service-to-bootstrap-to-workload role assumption and attempt-specific tagged sessions. Require the governed DynamoDB freshness profile, strongly consistent resource and authority fences around full-ARN VersionId plus AWSCURRENT reads, bounded retries and exact JSON string projection. Deny unstable or unenrolled profiles.
- [ ] T017 [US1] Integrate protected-delivery capability registration, declaration and assignment in `models/actions/runner.go` and `routers/api/actions/runner/runner.go`. Coordinate companion runner/actionslib support per runtime.md and pin interoperable versions in `go.mod`. Require pre-log multiline/chunk masking and suppression of protected outputs/summaries through upload drain before advertising capability.
- [ ] T018 [US1] Integrate admission and fresh scoped reads after claim commit in `services/actions/task.go`. Recheck active task and committed revisions at handoff, rewrite only the ephemeral payload using collision-free Task.Secrets aliases, and discard partial batches. Record sanitized outcomes, terminate denied attempts once, reclaim lost responses and isolate replacement attempts. Keep ordinary jobs on their existing path and admit only currently supported modes.
- [ ] T019 [US1] Gate durable log, output and summary ingestion for participating tasks in `routers/api/actions/runner/runner.go` and `routers/api/actions/job_summary.go` per runtime.md, including task-token bypasses. Verify T007–T009 with protected delivery enabled.

## Phase 4 — US2: Rotate or withdraw access between reads (P1)

**Goal and independent test.** Rotate or revoke between resolutions inside TTL. Verify the first subsequent resolution sees a committed replacement or fails closed on uncertainty. Cancel one of two concurrent dynamic jobs and verify the other lease stays live.

- [ ] T020 [P] [US2] Add deterministic freshness and lease trials in `tests/integration/actions_external_secrets_lifecycle_test.go`, registered under TestActionsExternalSecrets. Cover inside/outside TTL, concurrent withdrawal across servers, revocation, partial acquisition, all terminal paths, failed release/restart, disabled mode and disconnected runner cutoff.
- [ ] T021 [P] [US2] Implement attempt-local reuse in `services/actions/externalsecrets/cache.go` per [data-model.md](data-model.md), “Job attempt” (resolved value, scoped read credential, cache insertion time, authoritative version and expiry). Recheck current grant, backend ACL and authoritative validity on every lookup, read afresh or fail when proof is absent, force fresh reads after expiry and clear memory on attempt loss.
- [ ] T022 [US2] Add Vault dynamic acquisition, renewal and revoke operations in `services/actions/externalsecrets/vault.go` and conditional journal transitions in `services/actions/externalsecrets/leases.go`. Commit recoverable intent before issuance, then commit handle and deadline before handoff. Require bounded expiry, attempt-specific correlation and separate leases even for concurrent identical jobs.
- [ ] T023 [US2] Bind renewal acknowledgements to the live task and runner in `routers/api/actions/runner/runner.go`. Recheck grant and active state around provider renewal, fence racing cancellation, and integrate the companion protocol/runner watchdog via `go.mod`. Require a monotonic safety margin, termination of processes/containers before expiry even offline and rejection of late acknowledgements before enabling leased delivery.
- [ ] T024 [US2] Connect lookup, terminal transitions, policy withdrawal, lost assignment and partial failure in `services/actions/task.go` and `services/actions/externalsecrets/management.go` to the cache and journal. Claim cleanup transactionally across instances in `services/cron/tasks_actions.go`, retry idempotent release with bounded backoff until expiry, resume after restart, suspend calls while disabled and clear handles on confirmed release or expiry. Expose pending counts even after deletion.

## Phase 5 — US3: Use backend-aware tools in a trusted job (P2)

**Goal and independent test.** Use a trusted job token for one granted field. Check adjacent fields, writes, ended or withdrawn jobs, fork reruns and disabled passthrough are denied.

- [ ] T025 [P] [US3] Add direct-access contract cases in `tests/integration/actions_external_secrets_direct_test.go` under TestActionsExternalSecrets, including wrong client certificate, callback outage, backend ACL denial, grant withdrawal during pending cleanup, unsupported providers and zero issuance for fork or disabled requests.
- [ ] T026 [P] [US3] Implement per-use mTLS authorization in `routers/api/actions/external_secrets.go` and register POST /api/actions/external-secrets/authorize in `routers/api/actions/actions.go`. Resolve the opaque binding from committed state and check certificate generation, expiry, live attempt, opt-in, current grant and exact field. Return empty 204 only for one authorized operation.
- [ ] T027 [US3] Wire extToken to `services/actions/externalsecrets/direct.go` and `services/actions/externalsecrets/vault.go`. Require the enrolled online-checking field endpoint and independent workload ACL, bind one read-only field and expiring token to the task through the cleanup journal, mask delivery, and fence use immediately at withdrawal or job end. Reject stock KV and AWS STS before issuance.

## Phase 6 — US4: Diagnose a failed deployment (P2)

**Goal and independent test.** Using only authorized summaries, audit and timestamped health, distinguish denied, unreachable and successful jobs without revealing credential material.

- [ ] T028 [P] [US4] Add diagnostic acceptance cases in `tests/integration/actions_external_secrets_diagnostics_test.go` under TestActionsExternalSecrets. Check reviewer/owner access, stale probes, three outcomes, required events with general audit disabled, label cardinality and once-only rotation latency across instances.
- [ ] T029 [P] [US4] Schedule credential-free, policy-checked reachability probes in `services/cron/tasks_actions.go`, persist only matching-generation results and display category/time in `templates/org/settings/secret_backends.tmpl` and the owner API. Distinguish policy denial from network failure and count an HTTP authorization response as reachability.
- [ ] T030 [US4] Project safe mutation events to enabled org audit and expose required value-free history via authorized views in `models/actions/external_secret_events.go`, `routers/web/repo/actions/view.go` and `templates/repo/actions/view_component.tmpl`. Show job-specific references and outcomes, omit unsafe raw inputs and provider errors, and retain historical context after deletion.
- [ ] T031 [US4] Implement aggregate measurements in `modules/metrics/collector.go` and atomic first-delivery generation markers in `models/actions/external_secret_events.go`. Count participating orgs, decisions, eligible hits/misses and lease lifecycle/outstanding work. Compute hit ratio excluding pre-lookup denials and latency once per known rotation from provider time to first successful delivery, using bounded labels.

## Phase 7 — Polish and release validation

- [ ] T032 Document configuration, owner enrollment, workflow syntax, capability limits and provider prerequisites from `specs/001-actions-external-secrets/quickstart.md` in the companion Gitea documentation, including both settings in the configuration cheat sheet.
- [ ] T033 Regenerate and validate `templates/swagger/v1-swagger.generated.json` with make generate-swagger and make swagger-validate. Run make fmt and applicable Go/template/frontend lint, migration tests across the supported databases, and confirm make test-integration#TestActionsExternalSecrets actually executes every story suite in `tests/integration/actions_external_secrets_test.go`.
- [ ] T034 Execute `specs/001-actions-external-secrets/quickstart.md` with compatible runner and both live pilot providers. Verify SC-001–SC-005, including changed DNS/redirect zero-contact trials for every operation, backend attribution, governed rotation, field-level direct access and disconnected watchdog cutoff. Record provider/runner versions and value-free acceptance evidence before enabling supported modes.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3. US4 health and static-read diagnostics can start after US1. Complete US4 lifecycle and rotation measurements after US2, then validate direct-mode outcomes after US3. Polish and pilot sign-off follow all stories.

| Story | Parallel example | Join point |
| --- | --- | --- |
| US1 | T007–T009 cover separate boundaries. After T010, T011 and T012 share a service contract. T015 and T016 implement separate provider adapters. | Integrate both adapters, admission and capable runner in T018–T019. |
| US2 | T020 authors the lifecycle scenarios while T021 implements isolated lookup state. | Run the scenarios after T022–T024 and companion watchdog integration. |
| US3 | T025 specifies callback and issuance behavior while T026 implements callback verification. | T027 connects issuance to the callback and lifecycle. |
| US4 | T028 defines reviewer trials while T029 implements health probes. | Verify with recorded events and metrics after T030–T031. |

## Implementation strategy

Deliver Phases 1–3 first as a masked, fresh-read MVP on qualified Vault and AWS profiles. Verify the US1 checkpoint with an interoperable runner before admitting external-secret jobs. Add reuse and leased execution with US2, then direct credentials with US3. Ship each mode only after its provider and runner enforce the corresponding runtime contract. Complete reviewer diagnostics and validate all four stories against the pilot guide for release 1.29.
