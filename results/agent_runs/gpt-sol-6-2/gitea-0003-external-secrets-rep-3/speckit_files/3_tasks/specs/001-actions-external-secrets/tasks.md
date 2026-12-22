---
description: "Implementation tasks for Actions external secrets"
---

# Tasks — External Secret Backends & Rotation for Actions

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — Tasks name repository-relative paths. [P] marks independent work on separate files once the stated prerequisites are complete. [USn] maps work to the specification. Write the planned automated checks before the corresponding implementation and confirm the expected failures.

## Phase 1 — Setup

- [ ] T001 Review the repository implementation gates in `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md`, and `docs/testing.md`. Confirm the gitea.dev/actionslib v1.5.2 parser and protocol pin and the corresponding runner release coordinates in `go.mod` and capture the pinned protocol and runner versions for the implementation.
- [ ] T002 Add the disabled-by-default instance flag and explicit HTTPS allowlist in `modules/setting/actions.go` and `custom/conf/app.example.ini`. Keep existing stored-secret behavior available.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Implement organization-scoped connections and grants in `models/actions/external_secret.go`. Apply the canonical definitions of `Connection.ID`, `Connection.org ID`, `Connection.normalized name`, `Connection.provider`, `Connection.endpoints/region`, `Connection.auth mode`, `Connection.encrypted auth settings`, `Connection.passthrough toggle`, `Connection.revision`, `Connection.health status`, and `Connection.checked time` in [data-model.md](data-model.md). Apply the same source to `Usage grant.ID`, `Usage grant.org ID through connection`, `Usage grant.connection ID`, `Usage grant.canonical path`, `Usage grant.repository scope`, and `Usage grant.optional verified environment selector`. Make connection and grant deletion atomic.
- [ ] T004 [P] Implement server-owned environments and approval persistence in `models/actions/external_secret_environment.go`. Apply the definitions of `Environment and approval.Repo ID`, `Environment and approval.environment ID`, `Environment and approval.unique normalized name within repo`, and `Environment and approval.authorized reviewer policy` in [data-model.md](data-model.md). Apply its `Environment and approval.pending approval record` definition to the run attempt, job ID, environment ID, policy revision, and approving actor.
- [ ] T005 [P] Build the provider transport in `services/actions/externalsecrets/transport.go` using `modules/egress/` for HTTPS endpoint validation and current request, DNS, and dial enforcement, including pooled connections. Reject redirects, verify TLS, bound timeouts, concurrency and response sizes, and map failures to fixed categories. Route authentication, reads, probes and cleanup through this transport.
- [ ] T006 [P] Define canonical operation, provider capability, verified identity, value and lease result interfaces in `services/actions/externalsecrets/provider.go`. Share exact Vault API path and full AWS ARN validation between authorization and provider calls. Enforce the workflow contract's rejection of ambiguous paths and encodings.
- [ ] T007 Register the connection, grant, environment and approval schema migrations in `modelmigration/migrations.go` after T003–T004 and verify the migration follows XORM conventions for supported databases.

## Phase 3 — US1: Use a backend secret in a trusted job (P1)

**Goal** — An owner configures a backend and a trusted job receives only its selected, masked value.

**Independent test** — Run a reusable workflow with two inputs and exact grants. Verify separate stored and external namespaces, backend attribution, and blocked management or destinations.

- [ ] T008 [P] [US1] Add organization API contract and workflow acceptance coverage in `tests/integration/actions_external_secrets_test.go` for opt-in, owner and token scope, cross-org IDs, statuses, write-only auth, both providers, and distinct values selected by reusable inputs and same-name stored secrets.
- [ ] T009 [P] [US1] Add local HTTPS provider contract checks in `services/actions/externalsecrets/provider_test.go` for scoped Vault and AWS reads, selected key extraction, rejected endpoints and redirects, policy changes on reused connections, and sanitized provider failures.
- [ ] T010 [P] [US1] Add workflow declaration round-trip checks in `modules/actions/jobparser/roundtrip_test.go` and runner contract checks in `routers/api/actions/runner/runner_test.go` for capability gating, authenticated task delivery and payload separation.
- [ ] T011 [P] [US1] Implement Vault JWT authentication and latest KV v2 reads in `services/actions/externalsecrets/vault.go` with verified repository and environment claims, exact operation scope, and selected-key delivery.
- [ ] T012 [P] [US1] Implement AWS Secrets Manager reads in `services/actions/externalsecrets/aws.go` and pin SDK v2 dependencies in `go.mod`. Use explicit regional Secrets Manager and STS endpoints and credential sources, verified repo/environment session tags, an exact-ARN session policy, AWSCURRENT and JSON string selection. Document and verify the scoped KMS authorization in the pilot.
- [ ] T013 [P] [US1] Implement shared owner management validation and secret encryption in `services/actions/external_secret_management.go` using `modules/secret/`. Validate endpoints and scopes on mutation, preserve omitted auth settings on patch, require replacement settings on provider/auth-mode changes, and construct credential-free responses.
- [ ] T014 [P] [US1] Preserve explicit declarations and caller provenance through parsing, reusable expansion and reruns in `modules/actions/jobparser/model.go`, `modules/actions/jobparser/validate.go`, and `services/actions/reusable_workflow.go`. Apply [data-model.md](data-model.md) to `External request.Job declaration alias`, `External request.connection name`, `External request.path expression and key for a value`, and `External request.connection and path list for passthrough`. Defer passthrough enablement to US4.
- [ ] T015 [P] [US1] Add repo-admin environment management and designated reviewer approval in `routers/web/repo/setting/actions.go`, `routers/web/repo/actions/external_secret_approval.go`, `templates/repo/settings/actions_environments.tmpl`, `templates/repo/actions/view_component.tmpl`, and `routers/web/web.go`. Tie approvals to the blocked job attempt and current protection policy.
- [ ] T016 [US1] Implement complete preflight in `services/actions/external_secret_resolution.go` after T011–T015. Expand only path fields from allowed job-start contexts, verify eligible trigger and caller repository, require verified approval for named environments, authorize every exact canonical target against grants and provider capability before any backend call, stage results in memory, and recheck policy before delivery.
- [ ] T017 [US1] Implement owner management endpoints in `routers/api/v1/org/external_secrets.go` and `routers/api/v1/api.go` using T013 and the [organization API contract](contracts/interfaces.md#organization-api). Implement list/create/read/update/delete and grant operations with pagination, owner and token scope checks, disabled and foreign-ID masking, validation and duplicate conflict handling.
- [ ] T018 [US1] Add owner connection and grant views and forms in `routers/web/org/external_secrets.go`, `routers/web/web.go`, `services/forms/external_secrets.go`, `templates/org/settings/actions_secret_backends.tmpl`, `templates/org/settings/navbar.tmpl`, and `options/locale/locale_en-US.json` using T013.
- [ ] T019 [US1] Add claim-to-delivery handling in `services/actions/task.go` and `routers/api/actions/runner/runner.go` after T016. Keep provider calls outside the claim transaction, prevent older runners from claiming these jobs, bind delivery to the current assigned attempt, and route failure through normal terminal notifications and downstream scheduling without sending partial values.
- [ ] T020 [US1] Coordinate the pinned runner/protocol changes via `go.mod` and `go.sum`. Implement registration and heartbeat capability, separate authenticated delivery and the `external_secrets` context in the corresponding upstream runner/protocol sources. Mask before env evaluation and steps, redact logs and outputs before submission, and keep external values out of serialized workflow definitions and persistent outputs. Treat an upstream release or compatible pin as a delivery prerequisite.

## Phase 4 — US2: Enforce repository, environment, and trigger boundaries (P1)

**Goal** — Authorization follows the executing job and is evaluated independently for each attempt.

**Independent test** — Against one backend, compare approved and denied jobs, including concurrent attempts, reusable calls and fork reruns. Check zero provider reads or issuance for Gitea-denied jobs and zero delivery on a partial failure.

- [ ] T021 [P] [US2] Cover caller identity, rerun provenance, denied expanded paths, repo ownership, missing or stale approval, provider denial, partial failure, and concurrent attempt isolation in `tests/integration/actions_external_secrets_boundaries_test.go`.
- [ ] T022 [P] [US2] Add deterministic policy revision and invalidated-claim test cases in `services/actions/external_secret_resolution_test.go` for a repository transfer, grant change, or changed environment protection between preflight and delivery.
- [ ] T023 [US2] Verify and close any authorization race exposed by T021–T022 in `services/actions/external_secret_resolution.go`, `services/actions/task.go`, and `models/actions/external_secret_environment.go`. Condition delivery on the current claim and policy revisions and require fresh approval and resolution on a new attempt.

## Phase 5 — US3: Pick up rotation and manage leases (P1)

**Goal** — Fresh reads honor effective backend changes and renewable Vault credentials stay bound to a job attempt.

**Independent test** — Rotate and revoke within 60 seconds and resolve again. Exercise renewal, cancellation, release and local stop when renewal traffic is unavailable.

- [ ] T024 [P] [US3] Exercise effective rotation and revocation, selected dynamic output, renewal, confirmed revocation, expiry, cleanup retries and simulated restart using a controllable clock in `services/actions/externalsecrets/lifecycle_test.go`.
- [ ] T025 [P] [US3] Cover authenticated and stale deadline updates, lost control traffic, release after cancellation or partial resolution, and claim supersession in `tests/integration/actions_external_secrets_leases_test.go` and the pinned runner's deadline tests.
- [ ] T026 [US3] Add attempt-bound lease persistence and migration in `models/actions/external_secret_lease.go` and `modelmigration/migrations.go`. Apply [data-model.md](data-model.md) to `Job lease.Internal ID`, `Job lease.connection revision and job/task attempt IDs`, `Job lease.kind`, `Job lease.encrypted cleanup handle and minimal encrypted cleanup authority`, `Job lease.expiry`, `Job lease.renewal schedule`, and `Job lease.status`. Preserve encrypted cleanup authority across connection deletion and purge it after release or expiry.
- [ ] T027 [US3] Implement supported dynamic Vault reads, renew and release in `services/actions/externalsecrets/vault.go`. Require usable lease metadata and honor the hard maximum. Confirm fresh provider reads on all static resolutions and fail closed on unverifiable responses in `services/actions/externalsecrets/aws.go` and `services/actions/external_secret_resolution.go`.
- [ ] T028 [US3] Persist each acquired lease before further provider calls in `services/actions/external_secret_resolution.go` and `services/actions/task.go`. Queue known leases for release on partial failure, abandonment, supersession, success, failure or cancellation, and rely on bounded provider TTL for interrupted issuance.
- [ ] T029 [US3] Schedule claim-safe renewal, revocation cancellation, restart reconciliation and bounded release retries through `services/actions/external_secret_lifecycle.go` and `services/cron/tasks_actions.go`. Enforce current egress policy for cleanup, keep the last confirmed deadline on renewal failure, and make terminal state immune to stale updates.
- [ ] T030 [US3] Deliver the conservative earliest deadline and sequenced, authenticated task-bound updates in `routers/api/actions/runner/runner.go` and the protocol and runner versions pinned by `go.mod`. Enforce local stop across the whole execution despite lost control traffic and ignore updates after terminal state.

## Phase 6 — US4: Give a trusted tool temporary backend access (P2)

**Goal** — Explicitly opted-in Vault connections can supply narrowly scoped, short-lived native access.

**Independent test** — Read an allowed path, retry with an ungranted path or write, then disable opt-in and try the request on Vault and AWS. Check masking and release on job termination.

- [ ] T031 [P] [US4] Add Vault scope and capability contract checks in `services/actions/externalsecrets/passthrough_test.go` for read-only exact paths, verified identity, TTL and revocation.
- [ ] T032 [P] [US4] Cover opt-in, disabled and unsupported providers, fork denial before issuance, masked delivery and termination release in `tests/integration/actions_external_secrets_passthrough_test.go`.
- [ ] T033 [US4] Implement Vault passthrough in `services/actions/externalsecrets/vault.go` using a provisioned service-token role attested to enforce the requested exact read scope, acting identity and bounded lifetime. Return a releasable lease and fixed denial when enforcement cannot be established.
- [ ] T034 [US4] Enable passthrough preflight and delivery in `services/actions/external_secret_resolution.go` and `services/actions/external_secret_management.go`. Require opt-in, validate each requested path and deny AWS or unsupported Vault configuration before issuance. Reuse US3 persistence, masking, deadlines and release.

## Phase 7 — US5: Review backend activity (P2)

**Goal** — Owners can review health and audit events, and authorized job viewers can see successful references.

**Independent test** — Compare a successful, denied and unreachable run with audit and job summaries, then verify a scheduled probe updates reachability and timestamp without a secret read.

- [ ] T035 [P] [US5] Cover the paginated and filterable audit API, health revision races, summary permissions, aggregate metrics and persisted secret exclusion in `tests/integration/actions_external_secrets_observability_test.go`.
- [ ] T036 [US5] Implement append-only sanitized audit and delivery-committed reference summaries in `models/actions/external_secret_audit.go` with migration registration in `modelmigration/migrations.go`. Apply [data-model.md](data-model.md) to `Audit event.Time`, `Audit event.org ID`, `Audit event.actor or job attempt ID`, `Audit event.connection identity`, `Audit event.safe canonical path when available`, `Audit event.operation`, `Audit event.fixed result`, `Audit event.reuse status`, and `Audit event.lease state`.
- [ ] T037 [P] [US5] Implement scheduled status-only Vault health and AWS identity probes in `services/actions/external_secret_health.go` and `services/cron/tasks_actions.go` after US3. Use the current transport policy and conditional writes for the probed revision and check time.
- [ ] T038 [US5] Wire owner connection and grant mutations, resolution outcomes and lease transitions to fixed audit categories in `services/actions/external_secret_management.go`, `services/actions/external_secret_resolution.go`, `services/actions/task.go`, and `services/actions/external_secret_lifecycle.go` after T036.
- [ ] T039 [US5] Expose owner-only audit and health in `routers/api/v1/org/external_secrets.go`, `routers/api/v1/api.go`, `routers/web/org/external_secrets.go`, and `templates/org/settings/actions_secret_backends.tmpl` after T036–T038. Add paginated audit filters for connection and attempt. Render committed alias, connection and safe target under existing job-view authorization in `routers/web/repo/actions/view.go` and `templates/repo/actions/view_component.tmpl`. Add locale strings in `options/locale/locale_en-US.json`.
- [ ] T040 [US5] Export bounded-cardinality organization adoption, resolution, reuse hit/miss and lease metrics in `modules/metrics/collector.go` and its Actions metric hooks after T038. Measure rotation-to-effect latency in the controlled checks in `specs/001-actions-external-secrets/quickstart.md`.

## Phase 8 — Polish and release verification

- [ ] T041 Add concise administrator enablement, provider trust, KMS, compatible runner, and freshness guidance in `docs/actions-external-secrets.md` and the configuration notes in `custom/conf/app.example.ini`. Include the AWS regional visibility boundary and disposable-provider setup.
- [ ] T042 Run focused tests in `services/actions/`, `routers/api/actions/runner/`, `modules/actions/jobparser/`, `modules/egress/`, and `tests/integration/`. Run `make fmt`, `make tidy`, `make generate-swagger`, `make lint-go`, and `make lint-templates` for the relevant changes. Review the settings, approval and job views in `templates/`.
- [ ] T043 Run and record the acceptance checks in `specs/001-actions-external-secrets/quickstart.md` using disposable real providers and a compatible runner. Verify all five measurable outcomes, including at least 90% unassisted pilot completion, provider attribution, effective rotation, expiry and cleanup, and zero persisted test credentials or blocked-destination requests.

## Dependencies and parallel execution

```text
Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Release verification
```

US1 contains the shared authorization and approval path. US2 verifies the boundary matrix against that path. US3 extends the established handoff, US4 depends on its lease lifecycle, and US5 integrates audit across all of those paths. Run tests before editing the corresponding implementation. Where tasks share a file, follow ID order or use the explicit prerequisites below.

| Phase | Parallel example |
| --- | --- |
| Foundation | T003–T006 after T002, then register migrations in T007. |
| US1 | T008–T010 cover distinct interfaces. Once those checks exist, T011–T015 can proceed on separate files. |
| US2 | T021 and T022 can proceed together before the shared policy and handoff edits in T023. |
| US3 | T024 and T025 can proceed together. Complete T026–T027 before lifecycle integration. T028 precedes T029 and T030. |
| US4 | T031 and T032 can proceed together before T033–T034. |
| US5 | After T035, T036 and T037 can proceed together. T038 needs the audit model. T039 and T040 touch separate files after their prerequisites. |

## Implementation strategy

Validate US1 with both static providers, verified approvals, full preflight, and the compatible runner as the functional MVP. Apply US2's boundary matrix before widening pilot access. Add US3 lease handling, US4 Vault passthrough, then US5 observability. Complete all release checks before treating the pilot as ready.
