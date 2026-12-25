# Tasks: External Secrets and Rotation for Actions

**Inputs** [Plan](plan.md), [specification](spec.md), [research](research.md), [management](contracts/management.md), [runtime](contracts/runtime.md), [data model](data-model.md) and [validation guide](quickstart.md).

Paths are repository-relative. New filenames are proposed. [P] indicates independent work within the groups below. Field citations use the record and field wording from the data model. Use synthetic canaries throughout.

## Phase 1: Setup

- [X] T001 Run `make help`, read the applicable AGENTS.md guides and verify the disposable SQLite, TLS fixture, runner and sandbox prerequisites in specs/001-actions-external-secrets/quickstart.md against the prior art and enrollment decisions in specs/001-actions-external-secrets/research.md.
- [ ] T002 Add AWS SDK Go v2 STS and Secrets Manager dependencies to ./go.mod, run `make tidy` and review go.sum. Verify compatibility with the pinned Go toolchain.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Load the default-off Actions switch in modules/setting/actions.go, document it in custom/conf/app.example.ini and check absent and explicit values in modules/setting/actions_test.go.
- [X] T004 [P] Implement shared scoped XORM records, indexes and retained history in models/actions/external_audit.go per data-model.md `Audit event.ID`, `Audit event.UTC time`, `Audit event.org`, `Audit event.actor or system`, `Audit event.repo`, `Audit event.environment`, `Audit event.run/attempt/job/task`, `Audit event.connection ID`, `Audit event.opaque reference ordinal`, `Audit event.decision`, `Audit event.safe reason`, `Audit event.reuse`, `Audit event.lifecycle` and `Audit event.correlation ID`.
- [ ] T005 Implement shared safe outcome mapping and durable decision recording in services/actions/externalsecrets/audit.go. Exclude bodies and credentials from diagnostics and require recorded success before delivery.
- [ ] T006 Implement the switch-aware, deadline-bound transport in services/actions/externalsecrets/transport.go using modules/egress.NewSecurityPolicy on every dial including DNS, credential sources, STS and cleanup. Reject redirects, proxy bypass and endpoint fallback. Keep network waits outside transactions.

**Checkpoint** All adapters can use the same outbound and audit controls. Register shared tables with the first migration below.

## Phase 3: US1 — Connect a secret manager (P1, MVP)

**Goal** Owners manage exact grants and inspect reachability through both channels.
**Independent test** With the switch off, local workflows succeed without outbound traffic. Enable it and compare owner, maintainer and foreign organization operations against unchanged stored grants and safe responses.

### Acceptance coverage

- [ ] T007 [P] [US1] Cover contracts/management.md routes, status codes, revision conflicts, nested scope, credential replacement, disabled local workflows and no-read probes in tests/integration/actions_external_secrets_test.go using TestActionsExternalSecrets.
- [ ] T008 [P] [US1] Exercise owner navigation, blank auth replacement, grant editing, health and maintainer denial in tests/e2e/actions-external-secrets.test.ts.
- [ ] T009 [P] [US1] Exercise forbidden save targets, changed DNS, redirects and stale probe results in services/actions/externalsecrets/health_test.go.

### Implementation

- [ ] T010 [P] [US1] Implement scoped connection persistence in models/actions/external_connection.go per data-model.md `Connection.ID`, `Connection.org ID`, `Connection.name`, `Connection.provider`, `Connection.HTTPS origin`, `Connection.region`, `Connection.passthrough flag`, `Connection.revision`, `Connection.tombstone`, `Connection.last check time` and `Connection.reachability`.
- [ ] T011 [P] [US1] Implement binding uniqueness and atomic replacement in models/actions/external_binding.go per data-model.md `Identity binding.connection`, `Identity binding.repo ID`, `Identity binding.verified environment ID`, `Identity binding.provider role identifier` and `Identity binding.encrypted authentication bundle`. Use modules/secret with setting.SecretKey.
- [ ] T012 [P] [US1] Implement grant joins and membership validation in models/actions/external_grant.go per data-model.md `Grant.ID`, `Grant.connection ID`, `Grant.path`, `Grant.key`, `Grant.all-current-repos flag`, `Grant.repositories` (grant/repo rows) and `Grant.environments` (grant/environment rows).
- [ ] T013 [US1] Register additive management and audit schema in modelmigration/migrations.go and modelmigration/v29/external_secrets.go. Verify upgrades preserve local secrets in modelmigration/v29/external_secrets_test.go.
- [ ] T014 [US1] Implement owner checks, scoped CRUD, policy enrollment checks, DNS-label and regional origin validation, write-only auth updates, revision checks, health resets, deletion and audited grant mutations in services/actions/externalsecrets/management.go following contracts/management.md.
- [ ] T015 [P] [US1] Implement guarded manual and periodic Vault health and AWS reachability probes with revision checks in services/actions/externalsecrets/health.go and schedule through services/cron/tasks_actions.go.
- [ ] T016 [US1] Implement all management routes including filtered audit pagination in routers/api/v1/api.go and routers/api/v1/org/secret_backends.go with organization token scopes, explicit safe DTOs in modules/structs/secret_backend.go and Swagger annotations.
- [ ] T017 [US1] Wire owner-only web routes and CSRF protection in routers/web/web.go and routers/web/org/secret_backends.go. Add gated navigation, localized forms, health, grants and audit filters in templates/org/settings/navbar.tmpl, templates/org/settings/secret_backends.tmpl and options/locale/locale_en-US.json.

## Phase 4: US2 — Run a reusable workflow safely (P1)

**Goal** Deliver only authorized fields at trusted startup.
**Independent test** Compare billing and neighboring inputs on both providers. Verify backend identity, masked output and zero steps on failure. Approved fork reruns through callers must obtain no credentials.

### Acceptance coverage

- [ ] T018 [P] [US2] Cover runtime grammar, unsupported positions, pins, substitutions, canonical round trips and slot collisions in services/actions/externalsecrets/reference_test.go.
- [ ] T019 [P] [US2] Exercise incompatible runners, disabled requests, forged assignments, replay, acknowledgement timeout and partial batch failure in routers/api/actions/runner/runner_test.go.
- [ ] T020 [P] [US2] Extend tests/integration/actions_external_secrets_test.go with both provider identities, mixed grants, missing environment proof, queued transfer, fork target events, reusable reruns, missing fields, outages and split-write masking from quickstart.md.

### Implementation

- [ ] T021 [US2] Implement lineage persistence and migration in models/actions/external_origin.go, modelmigration/v29/external_origin.go and modelmigration/migrations.go per data-model.md `Origin.run and caller job IDs`, `Origin.original repo and owner IDs`, `Origin.event`, `Origin.source repo`, `Origin.immutable ref SHA`, `Origin.trust verdict` and `Origin.deployment approval evidence`.
- [ ] T022 [US2] Capture verified ingestion evidence and preserve every caller and attempt in services/actions/run.go, services/actions/reusable_workflow.go and services/actions/rerun.go. Treat legacy runs lacking evidence as local-only.
- [ ] T023 [US2] Parse YAML v4 scalars before generic evaluation in services/actions/workflow.go and services/actions/externalsecrets/reference.go. Apply contracts/runtime.md single-pass startup expansion and provider canonicalization per data-model.md `Reference.slot`, `Reference.expression`, `Reference.evaluated scope`, `Reference.path`, `Reference.key`, `Reference.version` and `Reference.mode`.
- [ ] T024 [US2] Validate the entire batch before authentication in services/actions/externalsecrets/authorize.go. Walk ParentJobID, verify code, deployment, current ownership and attempt, then require one complete live grant and matching binding per field. Reject unknown trust and forks regardless of approval.
- [ ] T025 [P] [US2] Implement guarded scoped AppRole login and current KV v2 metadata and string-field reads in services/actions/externalsecrets/vault.go. Reject invalid versions and discard unused fields.
- [ ] T026 [P] [US2] Implement restricted workload AssumeRole with source identity and task session attribution in services/actions/externalsecrets/aws.go. Require explicit endpoints, region, exact account/name and confirmed AWSCURRENT version before selecting a string field.
- [ ] T027 [US2] Coordinate upstream external-secrets-v1 Connect and runner support per specs/001-actions-external-secrets/contracts/runtime.md, pin compatible releases in ./go.mod and tidy go.sum. Require isolated enrollment, pre-evaluation masks, cross-chunk filtering, output and artifact suppression, acknowledgement and cancellation watchdog. Keep unsupported capabilities closed.
- [ ] T028 [US2] Reserve collision-free slots only in outbound runnerWorkflowPayload in services/actions/task.go. Authenticate TLS StartExternalSecrets in routers/api/actions/runner/runner.go against enrollment, assignment, attempt and single-use challenge. Fail unsupported or invalid jobs terminally without requeue.
- [ ] T029 [US2] Implement fresh in-memory batch resolution in services/actions/externalsecrets/resolve.go with no reuse or fallback. Recheck scope, versions and authority under an ordered delivery barrier, audit then return one non-cacheable map through routers/api/actions/runner/runner.go. Abort and release on failure or missing acknowledgement. Deny delivery without US3 coordination and cleanup support.
- [ ] T030 [US2] Store viewer-safe outcomes in models/actions/external_summary.go with migration in modelmigration/v29/external_summary.go and modelmigration/migrations.go per data-model.md `Job-viewer projection.slot`, `Job-viewer projection.connection label` and `Job-viewer projection.outcome`. Render separately from runner content with existing viewer permissions in routers/api/actions/job_summary.go.

## Phase 5: US3 — Honor rotation and end access (P1)

**Goal** Serialize mutations with delivery and terminate invalid authority.
**Independent test** Rotate and revoke within 60 seconds, deny renewal and cancel one of two jobs. Verify fresh delivery or safe failure, independent release and recovery after restart.

### Acceptance coverage

- [ ] T031 [P] [US3] Exercise stale publisher generations, multi-node ownership loss, mutation races and missing acknowledgement in services/actions/externalsecrets/coordinator_test.go.
- [ ] T032 [P] [US3] Exercise interrupted issuance, renewal denial, independent cancellation, failed release, expiry, restart and disabled operation in services/actions/externalsecrets/lease_test.go.
- [ ] T033 [P] [US3] Extend tests/integration/actions_external_secrets_test.go with quickstart.md rotation, revocation, transfer, replacement and 100 concurrent attempts across four scopes. Reconcile provider attribution and releases per attempt.

### Implementation

- [ ] T034 [P] [US3] Implement durable fences in models/actions/external_resource.go per data-model.md `Resource state.connection`, `Resource state.opaque resource ID`, `Resource state.grant path`, `Resource state.generation`, `Resource state.blocked flag`, `Resource state.confirmed version`, `Resource state.rotation report` and `Resource state.first delivery times`.
- [ ] T035 [P] [US3] Implement indexed cleanup records in models/actions/external_lease.go per data-model.md `Lease.operation ID`, `Lease.task`, `Lease.attempt`, `Lease.binding revision`, `Lease.grant`, `Lease.resource generation`, `Lease.provider non-bearer handle`, `Lease.kind`, `Lease.expiry`, `Lease.state`, `Lease.next retry` and `Lease.retry count`.
- [ ] T036 [US3] Register both lifecycle tables and indexes in modelmigration/v29/external_lifecycle.go and modelmigration/migrations.go and verify upgrade and tombstone retention in modelmigration/v29/external_lifecycle_test.go.
- [ ] T037 [US3] Implement single active fenced ownership per connection in services/actions/externalsecrets/coordinator.go and connect services/actions/externalsecrets/resolve.go. Acquire in ID order through bounded acknowledgement and abort on uncertainty.
- [ ] T038 [US3] Wire per-connection mutual TLS BeginChange and ConfirmCurrent endpoints in routers/api/actions/external_publisher.go and routers/web/web.go. Drain handoffs before mutation, block until authoritative convergence, reject stale evidence and retain revocation blocks including AWS transitions.
- [ ] T039 [US3] Implement per-attempt reservation, idempotent issuance lookup, half-life reauthorization, release and bounded backoff reconciliation in services/actions/externalsecrets/lease.go. Integrate provider-specific lifecycle support in services/actions/externalsecrets/vault.go and services/actions/externalsecrets/aws.go and roll back failed batches in services/actions/externalsecrets/resolve.go.
- [ ] T040 [US3] Route changes, deletion, transfer and publisher invalidation through the barrier in services/actions/externalsecrets/management.go, services/repository/transfer.go and services/actions/externalsecrets/coordinator.go. Stop affected jobs, retain cleanup-only bindings and audit transitions.
- [ ] T041 [US3] Connect runner terminal states, cancellation, heartbeat loss and renewal failure to watchdog stop and cleanup in routers/api/actions/runner/runner.go and services/actions/task.go. Schedule orphan reconciliation and retries in services/cron/tasks_actions.go. On disablement stop locally, suppress calls and require independent provider withdrawal or expiry.

## Phase 6: US4 — Use a backend-aware tool (P2)

**Goal** Permit narrowly delegated tool access with traceable termination.
**Independent test** Compare opt-out, unsupported native providers and a conforming extension. Verify field isolation and loss of access after disconnect or completion, then compare owner and viewer records.

### Acceptance coverage

- [ ] T042 [P] [US4] Exercise Issue, Check, Renew and Revoke against a controlled extension in services/actions/externalsecrets/passthrough_test.go including wrong audience, field, generation and disconnected use.
- [ ] T043 [P] [US4] Verify opt-in and explicit request combinations, fork denial, unsupported runners, masking and owner-only lifecycle visibility in tests/integration/actions_external_secrets_test.go.

### Implementation

- [ ] T044 [US4] Gate explicit passthrough in services/actions/externalsecrets/authorize.go on owner opt-in, trusted isolated egress and enforceable extension capabilities. Deny broad native tokens.
- [ ] T045 [US4] Implement the guarded extension client in services/actions/externalsecrets/passthrough.go with online validation on every use and short-lived task, audience, field and generation binding.
- [ ] T046 [US4] Integrate masked capability handoff, renewal, immediate withdrawal and safe audit and summary outcomes in services/actions/externalsecrets/resolve.go, services/actions/externalsecrets/lease.go and routers/api/actions/runner/runner.go.

## Phase 7: Polish and cross-cutting concerns

- [ ] T047 [P] Expose aggregate adopting organizations, outcomes and reuse counts, active leases, lifecycle counters and once-per-generation rotation latency in modules/metrics/collector.go and services/actions/externalsecrets/metrics.go. Verify successful-delivery reuse denominator and label privacy in modules/metrics/collector_test.go.
- [ ] T048 [P] Document enrollment, policy verification, workflow syntax, publisher coordination, static credential invalidation and drain-before-disable in custom/conf/app.example.ini and prepare the companion configuration cheat sheet change per specs/001-actions-external-secrets/plan.md.
- [ ] T049 Run `make fmt`, `make tidy`, `make generate-swagger`, applicable Go, template and JS lint targets and the build. Review go.mod and templates/swagger/v1-swagger.generated.json and templates/swagger/v1-openapi3.generated.json, then run migration, service, runner, integration and tests/e2e/actions-external-secrets.test.ts checks.
- [ ] T050 Execute specs/001-actions-external-secrets/quickstart.md with compatible runners and isolated real providers. Scan SQL, queues, traces, logs and summaries for canaries, reconcile every decision and metric, and require SC-001–006 including four of five correct pilot diagnoses before rollout.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → final validation.

US1 can ship as management only. US2 uses controlled coordinator and lease fixtures for its independent startup checks. Production reads require US3 and verified runner and provider interoperability. US3 exercises ordinary reads independently of US4. US4 reuses all three earlier stories. Write acceptance cases before implementation and run them again at each checkpoint.

## Parallel examples

- Foundation work T003 and T004 can proceed together.
- US1 can split T007–T009 by suite, then T010–T012 by record. After T014, probe work T015 can overlap REST work T016.
- US2 can split T018–T020 by suite and T025–T026 by provider after T024.
- US3 can split T031–T033 by suite and T034–T035 by record before T036.
- US4 can run T042 and T043 together before T044.
- T047 and T048 can proceed together before final checks.

## Implementation strategy

Validate the management MVP first. Add trusted startup against fixtures, then demonstrate coordinated rotation and cleanup on both providers before enabling ordinary reads. Enable delegation separately only for verified extensions. Keep the switch off where rollout prerequisites remain unmet.
