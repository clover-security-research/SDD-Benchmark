# Tasks: External Secret Backends and Rotation for Actions

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [management](contracts/management.md), [execution](contracts/execution.md) and [validation](quickstart.md).

Paths start at the repository root. [P] marks independent work within the groups below. Use synthetic data throughout. Keep production delivery disabled until runner and provider capabilities and cleanup have been verified.

## Phase 1: Setup

- [X] T001 Run make help and check Go 1.27.4, Git LFS and SQLite against go.mod and docs/build-setup.md. Read the applicable backend, frontend, testing, development and refactoring guides in docs/ before edits and review prior art in specs/001-actions-external-secrets/research.md.
- [X] T002 [P] Add AWS SDK v2 STS and Secrets Manager dependencies in go.mod and run make tidy to update go.sum.
- [ ] T003 [P] Prepare deterministic provider doubles with a fake clock, DNS changes, request ledger and controllable versions and leases in services/actions/externalsecrets/fakes_test.go.

## Phase 2: Foundational prerequisites

- [X] T004 [P] Register the default-off switch and nonnegative maximum age from the management contract in modules/setting/actions.go and custom/conf/app.example.ini. Preserve zero and gate new operations separately from cleanup.
- [X] T005 [P] Add the Actions policy in modules/egress/policies.go and a shared HTTPS transport in services/actions/externalsecrets/transport.go. Apply execution contract URL, regional origin and resolved-address checks on every operation with fresh connections, no redirects or proxy bypass.
- [X] T006 [P] Implement append-only sanitized event storage and indexes in models/actions/external_audit.go per [data-model.md](data-model.md) (`Audit event.ID`, `Audit event.UTC time`, `Audit event.actor`, `Audit event.org`, `Audit event.repo`, `Audit event.job/task`, `Audit event.environment`, `Audit event.connection`, `Audit event.grant`, `Audit event.approved reference label`, `Audit event.operation`, `Audit event.safe reason`, `Audit event.outcome`, `Audit event.fresh/reused`, `Audit event.lease action`, `Audit event.changed non-sensitive fields`). Support transactional writes and ordinal-only preauthorization denials.
- [ ] T007 Define provider interfaces for bounded probes, caller authentication, reads, validity proof and temporary authority in services/actions/externalsecrets/provider.go. Require the checked transport, safe failure codes and explicit denial of unsupported capabilities.

**Checkpoint** All stories use the same policy, provider boundary and audit writer.

## Phase 3: User Story 1 - Connect a backend and grant limited access (P1, MVP)

**Goal** Owners manage scoped connections through either interface.
**Independent test** With defaults verify ordinary jobs and no external traffic. Enable setup, inspect health without reads, edit a grant and confirm a maintainer cannot change it. Change DNS and redirect to prohibited destinations and verify zero contacts.

### Tests

- [ ] T008 [P] [US1] Add TestActionsExternalSecrets management cases in tests/integration/actions_external_secrets_test.go covering contracts/management.md CRUD responses, ownership, scopes, nested IDs, stale edits, encryption, redaction and audit rollback.
- [ ] T009 [P] [US1] Cover disabled navigation, owner forms, CSRF, health and maintainer denial in tests/e2e/actions-external-secrets.test.e2e.ts.
- [ ] T010 [P] [US1] Exercise both providers, unsafe URLs, redirects, changed DNS, probe races and absence of credential forwarding or secret reads in services/actions/externalsecrets/health_test.go.

### Implementation

- [ ] T011 [US1] Implement XORM registration, uniqueness, encrypted caller bindings via modules/secret and setting.SecretKey, revision retention and grant sets in models/actions/external_backend.go per [data-model.md](data-model.md) (`Connection.ID`, `Connection.org ID`, `Connection.normalized name`, `Connection.provider`, `Connection.HTTPS origin`, `Connection.region`, `Connection.encrypted auth configuration`, `Connection.passthrough flag`, `Connection.revision`, `Connection.status`, `Connection.checked time`, `Connection.deleted time`) and [data-model.md](data-model.md) (`Grant.ID`, `Grant.connection ID`, `Grant.all-current flag`, `Grant.selected repo IDs`, `Grant.optional environment names`, `Grant.exact path and field`, `Grant.revision`).
- [X] T012 [US1] Register additive connection, grant and audit schema in modelmigration/migrations.go and modelmigration/v29/v370.go with upgrade and index coverage in modelmigration/v29/v370_test.go.
- [ ] T013 [US1] Implement shared owner CRUD in services/actions/externalsecrets/management.go with parent checks, live repository validation, compatible auth, checked endpoints, write-only retention and replacement rules, revision conflicts and atomic change events. Keep delegation inert until US4.
- [X] T014 [P] [US1] Implement manual and periodic bounded Vault and AWS reachability probes with revision-checked status updates in services/actions/externalsecrets/health.go and start and stop workers in services/actions/init.go.
- [X] T015 [P] [US1] Register owner-scoped connection, check and grant routes in routers/api/v1/api.go and implement annotated handlers with safe DTOs and contract errors in routers/api/v1/org/secret_backends.go.
- [X] T016 [P] [US1] Wire owner and Actions guards, CSRF forms and hidden disabled navigation in routers/web/web.go, routers/web/org/secret_backends.go, templates/org/settings/navbar.tmpl and templates/org/settings/secret_backends.tmpl with options/locale/locale_en-US.json.

## Phase 4: User Story 2 - Run a workflow with only its requested secrets (P1)

**Goal** Deliver an authorized static batch only to the consuming job.
**Independent test** Run two callers through one reusable workflow with separate verifier receipts and backend identities. Repeat with a fork rerun, missing approval, invalid input, sibling path, wrong field, transfer and remote denial. Expect no unauthorized reads or started steps on failure.

### Tests

- [ ] T017 [P] [US2] Cover execution contract scalar positions, quoting, substitution boundaries, ambiguous paths, aliases, explicit mappings and no fallback in services/actions/externalsecrets/parser_test.go.
- [ ] T018 [P] [US2] Exercise protected origins, concurrent callers, approval POST conflicts, retries, denied batches, terminal notifications and ordinary jobs in tests/integration/actions_external_dispatch_test.go under the TestActionsExternalSecrets prefix.
- [ ] T019 [P] [US2] Verify distinct absent and named identities, negative backend policies, exact requests, missing fields, version proof and provider failures in services/actions/externalsecrets/provider_test.go.
- [ ] T020 [P] [US2] Test unverified runner rejection, lost fetch, masking before tracing and rejection of secret-bearing output, logs and summaries in routers/api/actions/runner/external_secrets_test.go with the isolated runner exercise in specs/001-actions-external-secrets/quickstart.md.

### Implementation

- [ ] T021 [US2] Persist provenance and approval in models/actions/external_authority.go per [data-model.md](data-model.md) (`Job authority.Job ID`, `Job authority.original run and event`, `Job authority.caller repo and org IDs`, `Job authority.source repo ID`, `Job authority.commit`, `Job authority.actor`, `Job authority.requested environment`, `Job authority.approving owner and approval time`). Register modelmigration/v29/v371.go in modelmigration/migrations.go and cover legacy jobs in modelmigration/v29/v371_test.go.
- [ ] T022 [US2] Carry immutable caller facts through services/actions/run.go, services/actions/reusable_workflow.go and services/actions/rerun.go. Reset approval on retry and hold named external jobs before scheduling in services/actions/job_emitter.go.
- [ ] T023 [US2] Add owner approval for the pending caller job with commit and environment comparison and scheduling on success in routers/api/v1/api.go, routers/api/v1/org/secret_backends.go, routers/web/web.go, routers/web/org/secret_backends.go and templates/org/settings/secret_backends.tmpl. Localize in options/locale/locale_en-US.json.
- [ ] T024 [US2] Compile symbolic requests before ordinary evaluation in services/actions/externalsecrets/parser.go and propagate only explicit reusable mappings in services/actions/reusable_workflow.go. Bind at consumption per [data-model.md](data-model.md) (`Request.Task ID`, `Request.job ID`, `Request.attempt`, `Request.connection and grant IDs and revisions`, `Request.environment`, `Request.path`, `Request.field`, `Request.mode`, `Request.alias`, `Request.observed version`) and execution contract Selection. Reject extToken until US4.
- [ ] T025 [P] [US2] Implement live trust, protected ref, original event, owner approval, membership and single exact grant checks for the entire batch in services/actions/externalsecrets/authorize.go. Reject unknown provenance and fork origins before authentication.
- [ ] T026 [P] [US2] Implement distinct caller AppRole login and exact latest live KV v2 string selection in services/actions/externalsecrets/vault.go. Require verified role policies for each binding.
- [ ] T027 [P] [US2] Implement instance-sourced regional STS AssumeRole with required caller tags and task session name, verified IAM conditions and full ARN AWSCURRENT JSON field selection in services/actions/externalsecrets/aws.go.
- [ ] T028 [US2] Assemble fresh static reads in services/actions/externalsecrets/resolve.go under the fetch deadline. Cancel on failure, require authoritative proof, recheck policy and versions at handoff, serialize against withdrawals and commit every decision before release. Deny lagging sources without US3 safeguards.
- [ ] T029 [US2] Restrict external scheduling to verified runner versions and pools in services/actions/task.go and guard UpdateTask and UpdateLog persistence in routers/api/actions/runner/runner.go. Require pre-trace masking, output rejection and stop on supervision loss. Block unsupported runners pending coordinated capability updates.
- [ ] T030 [US2] Integrate after claim in services/actions/task.go. Rewrite only outgoing runnerWorkflowPayload with collision-free aliases, populate Task.Secrets atomically, discard lost results and fail denied tasks with status and dependent updates. Bypass providers for ordinary jobs and never log payloads.

## Phase 5: User Story 3 - Honor rotation and end temporary access (P1)

**Goal** Enforce current validity and end each attempt’s temporary authority independently.
**Independent test** Rotate and revoke within one minute at default and zero maximum age. Verify fresh delivery or safe failure. Renew two leases, cancel one and deny renewal on the other. Check release by closure or bounded expiry during outage.

### Tests

- [ ] T031 [P] [US3] Exercise rotation during assembly, replica lag, revocation, expiry, outage and zero reuse in services/actions/externalsecrets/freshness_test.go.
- [ ] T032 [P] [US3] Cover independent jobs, partial acquisition, lost fetch, withdrawal versus renewal, cancellation, runner loss, disable, restart and outage recovery in tests/integration/actions_external_access_test.go under the TestActionsExternalSecrets prefix.

### Implementation

- [ ] T033 [US3] Implement access rows, conditional transitions and worker claims in models/actions/external_access.go per [data-model.md](data-model.md) (`Access.ID`, `Access.task and job IDs`, `Access.repo and org IDs`, `Access.environment`, `Access.connection and grant revisions`, `Access.mode`, `Access.state`, `Access.encrypted revocation handle`, `Access.expiry`, `Access.next action`, `Access.worker claim deadline`, `Access.revision`). Register modelmigration/v29/v372.go in modelmigration/migrations.go with upgrade tests in modelmigration/v29/v372_test.go.
- [ ] T034 [P] [US3] Implement authoritative freshness checks or a controlled barrier blocking before changes and reopening on confirmed matching versions in services/actions/externalsecrets/freshness.go. Integrate in services/actions/externalsecrets/resolve.go for every delivery and retry. Reject uncontrolled lag and retain no result cache.
- [ ] T035 [P] [US3] Add per-attempt dynamic Vault acquisition, fresh scoped renewal before half-life and revocation by ID in services/actions/externalsecrets/vault.go. Require bounded expiry and non-bearer recovery.
- [ ] T036 [US3] Create pending rows before acquisition and activate conditionally at handoff in services/actions/externalsecrets/resolve.go. Implement idempotent release, encrypted handle clearing, safe events and bounded retry through expiry in services/actions/externalsecrets/leases.go including partial batches and lost responses.
- [ ] T037 [US3] Start reconciliation before dispatch in services/actions/init.go and implement claimed renewal and recovery in services/actions/externalsecrets/reconcile.go. Recheck authority, cancel on missed deadlines or invalidity, recover interrupted acquisitions without redelivery and drain on disable or rollback.
- [ ] T038 [US3] Atomically invalidate affected access and schedule cancellation on edits, deletion, grant withdrawal and transfer in models/actions/external_access.go, services/actions/externalsecrets/management.go and services/repository/transfer.go. Prevent renewal races and purge retired configuration after release.
- [ ] T039 [US3] Wire release before terminal acknowledgement on success, failure, cancellation and runner loss in routers/api/actions/runner/runner.go, services/actions/cancel.go and services/actions/task.go. Record unreachable releases for reconciliation.

## Phase 6: User Story 4 - Authorize tools and review access (P2)

**Goal** Allow separately authorized direct reads and expose safe evidence.
**Independent test** Compare read-only, opted-in and unsupported requests. Verify sibling denial and cancellation at Vault. Reconcile edits and outcomes as owner, then verify job viewers see only ordinals and outcomes.

### Tests

- [ ] T040 [P] [US4] Test explicit opt-in, fork denial, field isolation, unsupported AWS and Vault policies, cancellation and revocation in services/actions/externalsecrets/token_test.go.
- [ ] T041 [P] [US4] Test audit filters, pagination, owner-only access, safe job display and retained-data scans in tests/integration/actions_external_audit_test.go under the TestActionsExternalSecrets prefix.
- [ ] T042 [P] [US4] Verify aggregate labels, successful reuse denominator and once-per-version timing with missing timestamp cases in modules/metrics/external_secrets_test.go.

### Implementation

- [ ] T043 [US4] Enable explicit extToken parsing in services/actions/externalsecrets/parser.go and require current owner opt-in and one covering grant through services/actions/externalsecrets/authorize.go. Apply identical trust and batch checks.
- [ ] T044 [US4] Issue only verified short-lived single-field Vault child tokens with caller policy, online invalidation and accessor revocation in services/actions/externalsecrets/vault.go. Bind to masked delivery and US3 cleanup in services/actions/externalsecrets/resolve.go and deny all unsupported delegation.
- [X] T045 [P] [US4] Add owner-only paginated audit queries by job, connection and time in models/actions/external_audit.go and annotated GET /audit in routers/api/v1/api.go and routers/api/v1/org/secret_backends.go.
- [ ] T046 [P] [US4] Export organization count, outcome and freshness counts, active leases, lifecycle counters and first effective rotation latency in modules/metrics/collector.go and modules/metrics/external_secrets.go. Instrument services/actions/externalsecrets/resolve.go and services/actions/externalsecrets/leases.go per the execution contract.
- [ ] T047 [US4] Add owner history to routers/web/org/secret_backends.go and templates/org/settings/secret_backends.tmpl and separate viewer-safe outcomes from runner summaries in routers/web/repo/actions/view.go and templates/repo/actions/view.tmpl. Localize in options/locale/locale_en-US.json.

## Phase 7: Polish and cross-cutting concerns

- [X] T048 Prepare companion configuration cheat sheet text per docs/development.md for custom/conf/app.example.ini covering defaults, deployment prerequisites, rotation limits and cleanup across rollback.
- [ ] T049 Run make fmt after Go edits, make generate-swagger after API changes, make lint-go lint-templates, make lint-js and make build. Run package, integration and browser commands in specs/001-actions-external-secrets/quickstart.md and migration tests on SQLite, MySQL, PostgreSQL and MSSQL per docs/testing.md.
- [ ] T050 Execute specs/001-actions-external-secrets/quickstart.md with isolated providers and verified runners. Record sanitized SC-001–005 evidence for 100 paired runs, 20 rotation and revocation trials per provider within one second, lease closure, zero leaks and repeat deployments by at least two of three pilots. Report unmet rollout gates explicitly.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US1 provides grants, US2 supplies trusted dispatch, US3 supervises authority and US4 reuses that lifecycle. Write each phase’s tests first and verify its independent test before advancing. Run unmarked work in order. Regenerate Swagger and format at each applicable increment.

## Parallel examples

- Setup and foundation — T002 with T003 after T001, then T004–T006 together.
- US1 — T008–T010 together, then T014–T016 after T013 using the agreed probe interface.
- US2 — T017–T020 together, then T025–T027 after T024.
- US3 — T031 with T032, then T034 with T035 after T033.
- US4 — T040–T042 together, then T045 with T046 after T044.

## Implementation Strategy

Deliver US1 as the management MVP. Validate static delivery with isolated authoritative providers in US2. Complete rotation, withdrawal and recovery before enabling live jobs. Add constrained tool access and review in US4. Gate rollout on the final evidence.
