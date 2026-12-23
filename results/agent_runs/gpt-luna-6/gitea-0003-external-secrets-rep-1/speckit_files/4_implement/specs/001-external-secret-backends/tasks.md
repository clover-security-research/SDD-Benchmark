---
description: "Task list for External Secret Backends for Actions"
---

# Tasks: External Secret Backends for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Focused tests are included because the specification and quickstart define provider, authorization, fail-closed, rotation, and lease validation scenarios.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they change different files and have no incomplete dependencies.
- **[Story]**: User story label for traceability.
- Each task names its target file or directory.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add shared feature configuration and provider dependencies.

- [X] T001 [P] Add the Vault API client and AWS SDK v2 Secrets Manager/STS dependencies in `go.mod`.
- [X] T002 [P] Add the default-off `ACTIONS.EXTERNAL_SECRETS_ENABLED` setting in `modules/setting/actions.go` and document its default in `custom/conf/app.example.ini`.
- [X] T003 [P] Register the named external-secrets egress policy in `modules/egress/policies.go` for provider calls and connection validation.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistence, migration, and common provider contracts required by the stories.

- [X] T004 [P] Define the backend connection XORM model in `models/actions/external_secret_connection.go`, implementing `Backend connection.ID`, `OwnerID`, `Name`, `Provider`, `Endpoint`, `AuthConfig`, `PassthroughAllowed`, `Enabled`, `HealthStatus`, `HealthCheckedAt`, `CreatedByID`, `UpdatedByID`, `Created`, `Updated`, and `Deleted` from `data-model.md`.
- [X] T005 [P] Define the usage-policy grant XORM model and repository/environment/path matching helpers in `models/actions/external_secret_grant.go`, implementing `Usage policy grant.ID`, `ConnectionID`, `RepoID`, `Environment`, `PathPrefix`, `CreatedByID`, `Created`, and `Updated` from `data-model.md`.
- [X] T006 [P] Define value-free job resolution records in `models/actions/external_secret_resolution.go`, implementing `Job resolution.ID`, `ConnectionID`, `RunID`, `JobID`, `TaskID`, `RepoID`, `Environment`, `PathIdentifier`, `KeyIdentifier`, `Outcome`, `ResolutionSource`, `FailureCategory`, and `Created` from `data-model.md`.
- [X] T007 [P] Define encrypted lease lifecycle records in `models/actions/external_secret_lease.go`, implementing `Lease / passthrough grant.ID`, `ConnectionID`, `RunID`, `JobID`, `TaskID`, `RepoID`, `Environment`, `PathPrefix`, `EncryptedHandle`, `ExpiresAt`, `RenewAt`, `Renewable`, `State`, `Created`, and `Updated` from `data-model.md`.
- [X] T008 Add and register the v29 schema migration in `modelmigration/v29/v370.go` and `modelmigration/migrations.go`, and cover it in `modelmigration/v29/v370_test.go` for the four external-secret models.
- [X] T009 Define provider-neutral connection, secret-read, health, lease, and job-identity contracts in `services/external_secrets/backend.go` for Vault and AWS adapters.

**Checkpoint**: Persistence, the feature gate, egress policy, and provider contracts are ready for story work.

## Phase 3: User Story 1 - Connect and authorize a backend (Priority: P1)

**Goal**: Organization owners can configure supported connections, test health, and control repository/environment/path grants.

**Independent Test**: An organization owner creates and tests a connection, grants a repository and environment access to a path, and confirms an unlisted repository is denied; non-owners cannot administer it and denied endpoints make no provider request.

### Tests for User Story 1

- [X] T010 [P] [US1] Add owner authorization, write-only credential, provider-type, feature-gate, and grant management coverage in `tests/integration/actions_external_secrets_settings_test.go`.
- [X] T011 [P] [US1] Add Vault and AWS connection-health and endpoint-validation tests with HTTP test servers in `services/external_secrets/backend_test.go`.

### Implementation for User Story 1

- [X] T012 [P] [US1] Implement Vault connection validation and health checks in `services/external_secrets/vault.go`, applying the external-secrets egress policy before dialing.
- [X] T013 [P] [US1] Implement AWS Secrets Manager connection validation and health checks in `services/external_secrets/aws.go`, using regional endpoints and the external-secrets egress policy.
- [X] T014 [US1] Implement organization connection and grant operations in `services/external_secrets/connection.go`, encrypting sensitive configuration and enforcing the connection and grant constraints in `data-model.md` (`Backend connection.AuthConfig`, `Backend connection.PassthroughAllowed`, and `Usage policy grant.PathPrefix`).
- [X] T015 [US1] Add owner-authorized external-secret settings routes and handlers in `routers/web/org/setting.go` and `routers/web/org/external_secrets.go`, including create, view, update, test, grant, disable, enable, and delete operations.
- [X] T016 [US1] Add the organization connection and grant forms in `templates/org/settings/actions_external_secrets.tmpl` and link them from `templates/org/settings/navbar.tmpl`.
- [X] T017 [US1] Add English labels and sanitized validation messages for the connection and grant forms in `options/locale/locale_en-US.json`.

**Checkpoint**: Owners can configure Vault and AWS connections and grants, inspect health, and make policy changes that take effect on the next request.

## Phase 4: User Story 2 - Use an external secret in an eligible job (Priority: P1)

**Goal**: An authorized Actions job resolves its declared latest secret value into the existing masked job-secret context before runner steps start.

**Independent Test**: An eligible job receives a known fake-provider value under the requested secret name and the value is masked; an unauthorized, invalid, unavailable, or external-fork job receives no value and fails task preparation before steps run.

### Tests for User Story 2

- [X] T018 [P] [US2] Add DB-backed job resolution coverage for allowed and denied repository/environment/path grants, dynamic paths, fork denial, fail-closed provider errors, secret-context injection, and value-free resolution records in `services/actions/external_secrets_test.go`.
- [X] T019 [P] [US2] Add Vault latest-value and AWS current-version read tests using provider HTTP test servers in `services/external_secrets/providers_test.go`.

### Implementation for User Story 2

- [X] T020 [P] [US2] Parse and validate the `external-secrets` job declaration, resolved-value fields, and required connection/path/key values in `modules/actions/jobparser/external_secrets.go`.
- [X] T021 [US2] Implement job-scoped authorization and resolution in `services/actions/external_secrets.go`, expanding and normalizing paths, checking current grants before provider access, and using job-scoped OIDC identity.
- [X] T022 [US2] Integrate authorized external values into `services/actions/task.go` after stored-secret loading and before the runner payload is returned, preserving fail-closed preparation and existing runner masking behavior.
- [X] T023 [US2] Ensure provider reads in `services/external_secrets/vault.go` and `services/external_secrets/aws.go` select the latest/current version and return sanitized errors without persisting values.

**Checkpoint**: An authorized non-fork job resolves current external values before execution; denied and failed references stop before workflow steps.

## Phase 5: User Story 3 - Keep credentials current and auditable (Priority: P2)

**Goal**: Jobs observe rotation and revocation within the specified freshness boundary, leases are maintained and released, and owners can trace sanitized resolution outcomes.

**Independent Test**: A later job receives a rotated value after cache expiry; resolution history identifies successful/denied requests without values; renewable leases are renewed and released, and renewal failure or observed revocation stops the affected job.

### Tests for User Story 3

- [X] T024 [P] [US3] Add same-job cache freshness, authorization-before-cache, rotation, and revocation coverage in `services/actions/external_secrets_test.go`.
- [X] T025 [P] [US3] Add lease renewal, release, and failure-triggered job cancellation tests in `services/actions/external_secrets_test.go`.
- [X] T026 [P] [US3] Add health scheduling and sanitized history assertions in `services/cron/external_secrets_test.go` and `tests/integration/actions_external_secrets_settings_test.go`.

### Implementation for User Story 3

- [X] T027 [US3] Add the default 60-second cache scoped to job, repository, environment, connection, resolved path, key, and backend identity in `services/actions/external_secrets.go`; authorize every request before cache lookup and invalidate observed rotations or revocations.
- [X] T028 [US3] Implement lease renewal, release, revocation handling, and job cancellation on renewal failure in `services/actions/external_secrets.go` and `services/external_secrets/vault.go`.
- [X] T029 [US3] Add five-minute jittered connection health checks and due-lease maintenance scheduling in `services/cron/external_secrets.go`.
- [X] T030 [US3] Record sanitized connection, policy, resolution, cache, and lease audit outcomes and expose value-free job resolution summaries in `models/audit/action.go`, `models/actions/run_job_summary.go`, and `templates/repo/actions/view.tmpl`.
- [X] T031 [US3] Add the owner-visible sanitized resolution history to `templates/org/settings/actions_external_secrets.tmpl` and its data loading in `routers/web/org/external_secrets.go`.

**Checkpoint**: Rotation, cache limits, renewable lease lifecycle, cancellation, and value-free history are observable and enforceable.

## Phase 6: User Story 4 - Let a job tool access the backend directly (Priority: P3)

**Goal**: Eligible jobs can request a short-lived Vault credential constrained to the job and its granted paths; unsupported AWS passthrough is rejected.

**Independent Test**: A permitted job receives a credential that reads only an allowed path and becomes unusable on expiry or job completion; denied, fork, and AWS passthrough requests receive no credential.

### Tests for User Story 4

- [X] T032 [P] [US4] Add passthrough scope, expiry, completion, fork-denial, and AWS-rejection coverage in `services/actions/external_secrets_test.go` and `services/external_secrets/providers_test.go`.

### Implementation for User Story 4

- [X] T033 [US4] Parse and validate `mode: passthrough` requests in `modules/actions/jobparser/external_secrets.go`, including the required path and omitted key behavior from `contracts/workflow-reference.md`.
- [X] T034 [US4] Issue a short-lived, revocable, path-limited Vault token for eligible jobs and track it as a job lease in `services/external_secrets/vault.go` and `services/actions/external_secrets.go`.
- [X] T035 [US4] Reject AWS passthrough and ineligible/fork passthrough requests before provider access in `services/actions/external_secrets.go` and `services/external_secrets/aws.go`.

**Checkpoint**: Only eligible jobs on supported Vault connections receive scoped passthrough credentials, tracked through expiry or release.

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validate the integrated feature against the implementation quickstart and review security-sensitive outputs.

- [X] T036 Validate the automated and local scenarios in `specs/001-external-secret-backends/quickstart.md` against the completed feature and update the guide if implementation paths or commands differ.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; complete before foundational work.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories.
- **User Stories (Phases 3-6)**: Start after Phase 2. US1 and US2 are both P1 and can proceed in parallel after the shared foundation.
- **Polish (Phase 7)**: Depends on the desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independent connection/policy management increment.
- **US2 (P1)**: Starts after Phase 2; uses the shared provider adapters and grant models, and can proceed alongside US1.
- **US3 (P2)**: Depends on US1 persistence/policy management and US2 job resolution, since it adds caching, job lifecycle management, and resolution history.
- **US4 (P3)**: Depends on US1 connection policy and US2 workflow parsing/job resolution; it extends the reference mode with scoped credentials.

### Parallel Opportunities

- T003 can proceed alongside T001-T002 after the repository setup is understood.
- T004-T007 touch separate model files and can be implemented in parallel; T008 follows all four models.
- T010-T011 can be developed in parallel with each other; T012-T013 are independent provider adapters.
- After Phase 2, US1 and US2 can be implemented in parallel. Within US2, parser work (T020) and integration coverage (T018-T019) can proceed independently of resolver integration.
- US3 tests T024-T026 target independent suites and can proceed in parallel; lifecycle implementation should follow US2 resolution behavior.
- US4 integration coverage can be prepared independently, with implementation following US2 parser and resolution work.

## Parallel Example: User Story 1

```text
Task: T010 owner/grant integration coverage in tests/integration/actions_external_secrets_settings_test.go
Task: T011 provider health and endpoint tests in services/external_secrets/backend_test.go
Task: T012 Vault connection health in services/external_secrets/vault.go
Task: T013 AWS connection health in services/external_secrets/aws.go
```

## Parallel Example: User Story 2

```text
Task: T018 job authorization and fail-closed integration coverage in tests/integration/actions_external_secrets_job_test.go
Task: T019 provider latest-value tests in services/external_secrets/providers_test.go
Task: T020 workflow declaration parsing in modules/actions/jobparser/external_secrets.go
```

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete US1 to deliver owner-managed connections and grants.
3. Validate the US1 independent test. US1 is the configuration and authorization MVP; US1 plus US2 is required for an end-to-end workflow secret MVP.

### Incremental Delivery

1. Add US2 to resolve authorized latest values before job execution.
2. Add US3 for freshness, lease lifecycle, cancellation, and audit history.
3. Add US4 for Vault passthrough credentials.
4. Validate each story against its independent test before moving to the next increment.
