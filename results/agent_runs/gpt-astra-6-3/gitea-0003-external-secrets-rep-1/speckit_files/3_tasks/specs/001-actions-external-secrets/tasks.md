# Tasks: External Secret Backends and Rotation for Actions

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [management](contracts/management.md), [workflow](contracts/workflow.md) and [quickstart](quickstart.md).

Paths start at repository root. [P] identifies independent work within the indicated wave. Story numbers follow spec.md. Each data-model.md field list incorporates the corresponding record's constraints, relationships and indexes. Use the independent checks below as acceptance criteria.

## Phase 1: Setup

- [ ] T001 Review docs/development.md, docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/guidelines-refactoring.md and docs/testing.md against specs/001-actions-external-secrets/research.md and confirm build targets with `make help`.
- [ ] T002 [P] Load the default-off Actions gate and 60s reuse ceiling with zero disabling reuse in modules/setting/actions.go and document both in custom/conf/app.example.ini.
- [ ] T003 [P] Add only needed AWS SDK v2 STS, credentials and Secrets Manager dependencies in go.mod and refresh go.sum with `make tidy`.

## Phase 2: Foundational prerequisites

- [ ] T004 [P] Register XORM configuration records and revision-aware parent-scoped queries in models/actions/secret_backend.go per data-model.md `Connection.ID`, `Connection.org ID`, `Connection.lowercase name`, `Connection.provider`, `Connection.HTTPS endpoint`, `Connection.region`, `Connection.encrypted auth configuration`, `Connection.direct flag`, `Connection.revision`, `Connection.health`, `Connection.checked time`, `Scope binding.Connection`, `Scope binding.repo ID`, `Scope binding.verified environment ID`, `Scope binding.none discriminator`, `Scope binding.encrypted AppRole credentials`, `Scope binding.allowed IAM role`.
- [ ] T005 [P] Register grant and selection tables with atomic replacement in models/actions/secret_grant.go per data-model.md `Grant.ID`, `Grant.connection ID`, `Grant.canonical exact path`, `Grant.key`, `Grant.all-repos flag`, `Grant.direct flag`, `Grant.repo IDs`, `Grant.environment IDs`, `Grant.unrestricted environment flag`.
- [ ] T006 [P] Implement indexed event storage and filtered queries in models/actions/secret_audit.go per data-model.md `Audit.time`, `Audit.actor`, `Audit.org`, `Audit.repo`, `Audit.verified environment`, `Audit.job/task`, `Audit.connection and grant IDs`, `Audit.operation UUID`, `Audit.opaque reference ID`, `Audit.action`, `Audit.outcome`, `Audit.hit/miss/NA`, `Audit.lease state`, `Audit.optional provider rotation time`, `Audit.opaque version correlation`.
- [ ] T007 [P] Implement attempt transitions and due-access claims in models/actions/secret_access.go per data-model.md `Attempt.Task ID`, `Attempt.immutable root event`, `Attempt.caller IDs`, `Attempt.parent job chain`, `Attempt.commit`, `Attempt.requested environment`, `Attempt.matching owner approval`, `Attempt.state`, `Access.operation UUID`, `Access.task`, `Access.connection revision`, `Access.scope ID`, `Access.safe reference ID`, `Access.provider recovery correlation`, `Access.expiry`, `Access.next retry`, `Access.state`, `Access.optimistic lock`.
- [ ] T008 Register additive schema and indexes in modelmigration/v29/v370.go and modelmigration/migrations.go preserving existing Actions rows.
- [ ] T009 [P] Define deadline-bound correlated provider operations from contracts/workflow.md, safe error mapping and opaque audit emission in services/actions/externalsecrets/provider.go and services/actions/externalsecrets/audit.go.
- [ ] T010 [P] Implement HTTPS validation with CheckHostIPs and per-request NewHTTPTransport in services/actions/externalsecrets/transport.go for every destination including login, STS and cleanup. Reject userinfo, redirects, proxy overrides, connection reuse and endpoint discovery.

**Checkpoint** — Upgrade preserves existing jobs. All story work requires this foundation.

## Phase 3: User Story 1 - Grant access to a backend (P1, MVP)

**Goal and independent check** — An owner can configure payments and inspect health and scope through both interfaces. Verify maintainer and nonowner admin denial, credential omission and zero prohibited contacts after redirects or DNS changes.

- [ ] T011 [P] [US1] Implement gated owner checks, parent validation, revision conflicts, binding replacement rules and SECRET_KEY encryption via modules/secret in services/actions/externalsecrets/management.go. Audit mutations and atomically withdraw grants and admission on deletion while retaining restricted cleanup configuration.
- [ ] T012 [P] [US1] Build shared literal segment validation and exact grant selection checks in services/actions/externalsecrets/resource.go and services/actions/externalsecrets/grants.go including organization membership and safe handling of deleted selections.
- [ ] T013 [P] [US1] Implement bounded read-free Vault and AWS checks, manual dispatch and revision-conditional result updates in services/actions/externalsecrets/health.go and periodic scheduling in services/cron/tasks_actions.go.
- [ ] T014 [P] [US1] Separate write inputs from safe connection, grant and audit responses per contracts/management.md in modules/structs/secret_backend.go.
- [ ] T015 [P] [US1] Wire organization-scoped connection and grant CRUD, async check and paginated audit routes in routers/api/v1/api.go and routers/api/v1/org/secret_backend.go with contract status codes, scopes and authorization before lookup.
- [ ] T016 [P] [US1] Add CSRF-protected owner routes and forms for equivalent operations, safe health, grant scope and filtered audit in routers/web/web.go, routers/web/org/secret_backend.go, templates/org/settings/actions.tmpl, templates/org/settings/secret_backends.tmpl and options/locale/locale_en-US.json.

## Phase 4: User Story 2 - Use a secret in a trusted job (P1)

**Goal and independent check** — Run billing and a different input through nested calls on payments and a sibling. Match successful deliveries to provider scope and job. Verify unauthorized environments, transfers, forks and target reruns cause no reads or steps. Backend denial or outage must yield no partial delivery or fallback.

- [ ] T017 [P] [US2] Parse balanced YAML scalar references before evaluation in services/actions/externalsecrets/reference.go. Enforce workflow contract placements, substitutions and segment grammar, preserving unrelated expressions. Implement data-model.md `Reference.Ordinal`, `Reference.alias`, `Reference.mode`, `Reference.parsed path segments`, `Reference.key`, `Reference.connection revision`, `Reference.scope`, `Reference.attempt`, `Reference.provider version`, `Reference.validity bound`.
- [ ] T018 [P] [US2] Capture server event and caller lineage in services/actions/notify.go and services/actions/reusable_workflow.go, preserving origin with fresh attempts and cleared approvals in services/actions/rerun.go.
- [ ] T019 [P] [US2] Implement scope-specific Vault AppRole login, accessor correlation and explicit KV latest and dynamic reads in services/actions/externalsecrets/vault.go using the guarded transport and exact authorized segments.
- [ ] T020 [P] [US2] Implement scoped AssumeRole with operation session name and required tags, explicit credentials and region, and same-account AWSCURRENT reads in services/actions/externalsecrets/aws.go using guarded clients.
- [ ] T021 [US2] Implement shared unambiguous string field extraction and synchronized provider version and policy checks in services/actions/externalsecrets/current.go. Require provable independent scope enforcement, audit correlation and coordinated invalidation. Reject unsupported deployments.
- [ ] T022 [US2] Hold protected environment jobs before dispatch in models/actions/run_job_queue.go and add pending repo, commit and environment review with owner approve/deny in routers/web/org/secret_backend.go, templates/org/settings/secret_backends.tmpl, options/locale/locale_en-US.json, routers/api/v1/api.go and routers/api/v1/org/secret_backend.go.
- [ ] T023 [US2] Authorize the entire set and recheck each operation in services/actions/externalsecrets/policy.go against current gates, repo ownership, trusted ancestors, verified approval, binding, revision and one complete grant. Deny unknown or fork origins and direct mode pending US4.
- [ ] T024 [US2] Reserve correlated access before acquisition, stage fresh reads, audit decisions and misses, release all on failure and destroy buffers in services/actions/externalsecrets/resolve.go. Fence final checks against management changes in services/actions/externalsecrets/management.go and provider mutations through acknowledgement.
- [ ] T025 [US2] Require external-secrets-v1 for protected claims, authenticated runner/task-bound start and deadline heartbeats, replay rejection and stale offer failure in routers/api/actions/runner/runner.go. Suppress body logging in routers/api/actions/runner/interceptor.go. Require compatible pre-upload masking and watchdog support before delivery.
- [ ] T026 [US2] Resolve after claim in services/actions/task.go, rewrite only runnerWorkflowPayload with collision-free Task.Secrets aliases, exclude CallSecrets and persistence, fail terminally without requeue and bypass ordinary jobs.
- [ ] T027 [US2] Restrict job reporting to ordinal and outcome under run permissions in routers/api/actions/job_summary.go and enforce protected output and summary suppression in routers/api/actions/runner/runner.go.

## Phase 5: User Story 3 - Honor rotation and end access (P1)

**Goal and independent check** — Invalidate during pending delivery and within 60s. Require fresh replacement or denial. Cancel one of two dynamic jobs and confirm independent renewal, watchdog stop on failure and eventual cleanup after restart.

- [ ] T028 [P] [US3] Enforce latest-only resolution, TTL and validity bounds and fresh checks on expiry in services/actions/externalsecrets/current.go and services/actions/externalsecrets/resolve.go. Keep both adapters miss-only and reject stale offers on credential, grant, policy or version changes and outages.
- [ ] T029 [P] [US3] Implement provider renewal and idempotent correlated release under fresh authentication in services/actions/externalsecrets/vault.go and services/actions/externalsecrets/aws.go. Refuse authority lacking reliable recovery or revocation.
- [ ] T030 [US3] Coordinate per-attempt renewal before expiry with active-state compare-and-swap, authorization and current version checks in services/actions/externalsecrets/lifecycle.go. Audit transitions and stop deadline extensions immediately on loss of validity.
- [ ] T031 [US3] Connect success, failure, cancellation, timeout, runner loss, withdrawal and disable to fail-stop and durable release in services/actions/task.go, routers/api/actions/runner/runner.go and services/actions/externalsecrets/management.go.
- [ ] T032 [US3] Reconcile uncertain acquisitions and failed releases at startup and periodically across nodes in services/cron/tasks_actions.go and services/actions/externalsecrets/recovery.go. Retry with bounded backoff even while disabled until confirmed release or expiry, then purge retired configuration.

## Phase 6: User Story 4 - Let a tool read directly (P2)

**Goal and independent check** — Omit each opt-in separately and try unsupported key restrictions. Expect no token. With both enabled verify only the approved read works, provider audit identifies the job and termination revokes access.

- [ ] T033 [P] [US4] Enable explicit extToken requests in services/actions/externalsecrets/reference.go and require both connection and matching grant permission in services/actions/externalsecrets/policy.go.
- [ ] T034 [P] [US4] Implement IssueDirect capability checks and short-lived job-specific read issuance in services/actions/externalsecrets/vault.go and services/actions/externalsecrets/aws.go. Reject broader document permissions or delayed revocation.
- [ ] T035 [US4] Route tokens through the same fenced staging, masking, renewal and release path in services/actions/externalsecrets/resolve.go and services/actions/externalsecrets/lifecycle.go with safe issuance and denial events.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T036 [P] Aggregate configured organizations, outcomes, hits over hits plus misses, active leases and rotation-to-first-delivery by opaque resource version in models/actions/secret_audit.go and modules/metrics/collector.go. Report unknown times and empty denominators as unavailable without resource labels.
- [ ] T037 [P] Document provider prerequisites, runner compatibility, static value limitations and multi-node drain before configuration changes in docs/development.md.
- [ ] T038 Regenerate API documentation with `make generate-swagger` from routers/api/v1/org/secret_backend.go, run `make fmt`, relevant Go and template lint targets and `make build` using Makefile.
- [ ] T039 Follow specs/001-actions-external-secrets/quickstart.md and plan.md for migration matrix, SQLite, owner UI, disabled and ordinary job checks, chunk-split masking and retained marker scans. Gate rollout on real runner and provider evidence, 100 invalidations per provider, attribution and SC-001–005 pilot targets. Record unavailable trials as outstanding.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US2 consumes owner grants, US3 needs attempt delivery, and US4 needs revocable lifecycle support. Keep protected execution disabled until lifecycle and compatibility gates pass.

## Parallel examples by story

- US1 — Run T011–T014 together, then T015 and T016.
- US2 — Run T017–T020 together before shared validation and integration.
- US3 — Run T028 alongside T029 before coordinating renewal.
- US4 — Run T033 alongside T034 before integrating issuance.

## Implementation Strategy

Deliver US1 as the management MVP and verify the owner boundary independently. Exercise US2 with disposable fixtures, then complete US3 before enabling protected workloads. Validate US4 separately against an enforcement-capable extension. Finish with the cross-provider release checks.
