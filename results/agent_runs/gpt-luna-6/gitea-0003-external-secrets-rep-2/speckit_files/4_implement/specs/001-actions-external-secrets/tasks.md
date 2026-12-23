---
description: "Task list for Actions External Secrets"
---

# Tasks: Actions External Secrets

**Input**: Design documents from `/specs/001-actions-external-secrets/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request test-first or test implementation tasks. Each story below has an independent acceptance criterion.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated against its stated independent criterion.

## Phase 1: Setup

**Purpose**: Add feature configuration and the provider SDK dependency used by the implementation.

- [X] T001 Add `[actions]` external-secrets enablement and cache TTL settings, defaulting to disabled and 60 seconds, in `modules/setting/actions.go`
- [X] T002 [P] Add AWS SDK for Go v2 Secrets Manager and STS dependencies in `go.mod`

---

## Phase 2: Foundational

**Purpose**: Add durable metadata and provider boundaries required before story implementation.

- [X] T003 [P] Add XORM connection, usage-policy, and per-job lease models and register their tables in `models/actions/external_secrets.go`; add schema migration `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`. Apply `specs/001-actions-external-secrets/data-model.md` constraints for `BackendConnection.ID`, `BackendConnection.OwnerID`, `BackendConnection.Name`, `BackendConnection.Provider`, `BackendConnection.Endpoint`, `BackendConnection.AuthMethod`, `BackendConnection.AuthDataEncrypted`, `BackendConnection.PassthroughEnabled`, `BackendConnection.HealthStatus`, `BackendConnection.HealthCheckedAt`, `BackendConnection.CreatedUnix`, `BackendConnection.UpdatedUnix`, `UsagePolicy.ConnectionID`, `UsagePolicy.RepositoryMode`, `UsagePolicy.RepositoryIDs`, `UsagePolicy.EnvironmentMode`, `UsagePolicy.EnvironmentNames`, `UsagePolicy.UpdatedUnix`, `JobLease.ID`, `JobLease.RunJobID`, `JobLease.ConnectionID`, `JobLease.ProviderLeaseIDEncrypted`, `JobLease.ExpiresUnix`, `JobLease.Renewable`, `JobLease.State`, and `JobLease.UpdatedUnix`
- [X] T004 [P] Implement Vault and AWS Secrets Manager provider adapters with all HTTP traffic using the instance egress-policy transport in `modules/actions/secretprovider/client.go`, `modules/actions/secretprovider/vault.go`, and `modules/actions/secretprovider/aws.go`

**Checkpoint**: Configuration, persistence, and provider boundaries are ready for story work.

---

## Phase 3: User Story 1 - Configure a trusted secret backend (Priority: P1)

**Goal**: Let organization owners create, inspect, update, validate, scope, and remove supported backend connections.

**Independent Test**: Configure a test connection restricted to one repository and environment; verify an owner can view its health and the shared authorization check denies an unlisted repository or environment before provider access.

### Implementation for User Story 1

- [X] T005 [US1] Implement connection and policy management services, the reusable repository/environment authorization check, endpoint/auth validation, encrypted credential storage, owner authorization, and redacted change/denial audit events in `services/actions/external_secrets_management.go` and `services/actions/external_secrets_policy.go`
- [X] T006 [P] [US1] Add owner-only organization API request/response types and CRUD/test handlers, with redacted responses and Swagger definitions, in `modules/structs/action.go`, `routers/api/v1/org/action.go`, and `routers/api/v1/swagger/action.go`
- [X] T007 [P] [US1] Add organization Actions settings pages and handlers for connection CRUD, health inspection, repository/environment policy, and the owner-controlled passthrough setting in `routers/web/org/setting.go` and `templates/org/settings/actions_secret_backends.tmpl`
- [X] T008 [P] [US1] Register periodic provider health checks and update owner-visible health state using the existing cron patterns in `services/cron/cron.go` and `services/actions/external_secrets_management.go`

**Checkpoint**: An owner can manage and scope a healthy connection; non-owners cannot change it.

---

## Phase 4: User Story 2 - Resolve an external secret in an Actions job (Priority: P1)

**Goal**: Resolve a workflow reference at job start and deliver its current value only to the authorized job as a masked secret.

**Independent Test**: Run a permitted workflow reference and verify the runner receives the masked value without persistence; run it from a disallowed repository or fork pull request and verify resolution is denied without provider access.

### Implementation for User Story 2

- [X] T009 [US2] Parse and validate `jobs.<job_id>.external-secrets` declarations, aliases, required connection/path/key fields, reserved-name collisions, unsupported expressions, explicit versions, and the one-passthrough-per-job rule in `modules/actions/jobparser/external_secrets.go`. Apply `specs/001-actions-external-secrets/data-model.md` constraints for `WorkflowSecretReference.Alias`, `WorkflowSecretReference.ConnectionName`, `WorkflowSecretReference.Path`, `WorkflowSecretReference.Key`, `WorkflowSecretReference.Version`, and `PassthroughRequest.Connection`
- [X] T010 [US2] Evaluate supported `github`, `inputs`, `matrix`, `needs`, and `vars` path expressions for the concrete runner job, including reusable-workflow input values, in `services/actions/external_secrets_expression.go`
- [X] T011 [US2] Apply request-time instance enablement and fork denial, invoke the shared repository/environment authorization check before provider or cache access, and return safe fail-closed errors in `services/actions/external_secrets.go`
- [X] T012 [US2] Merge only the authorized job's resolved values into the runner `Task.Secrets` payload, register values with the existing log masker, and keep them out of persistent secret/task/job storage in `services/actions/task.go`. Apply `specs/001-actions-external-secrets/data-model.md` constraints for `ResolvedSecret.Alias` and `ResolvedSecret.Value`

**Checkpoint**: Eligible jobs receive only their requested masked values; disabled, fork, and unauthorized requests fail closed.

---

## Phase 5: User Story 3 - Keep jobs aligned with rotation and lease lifetime (Priority: P2)

**Goal**: Ensure new resolutions follow provider rotation, cache entries expire or invalidate safely, and dynamic leases match job lifetime.

**Independent Test**: Resolve a value, rotate it or let the cache expire, and verify the next job gets the current value or fails closed; verify a dynamic lease renews only while its job is active and is released when it ends.

### Implementation for User Story 3

- [X] T013 [P] [US3] Add a bounded in-memory cache for successful non-leased values keyed by connection, evaluated path, and key; enforce the configured maximum TTL, recheck policy on hits, and evict on connection or policy changes in `services/actions/external_secrets_cache.go`
- [X] T014 [P] [US3] Implement latest-value reads, response key extraction, dynamic lease capture, and repository/environment attribution for Vault and AWS provider requests in `modules/actions/secretprovider/vault.go` and `modules/actions/secretprovider/aws.go`
- [X] T015 [US3] Implement per-job lease renewal, completion/cancellation release or supported revocation, failure handling without stale fallback, and abandoned-lease cleanup in `services/actions/external_secrets_lease.go` and `services/cron/cron.go`. Apply `specs/001-actions-external-secrets/data-model.md` constraints for `JobLease.RunJobID`, `JobLease.ProviderLeaseIDEncrypted`, `JobLease.ExpiresUnix`, `JobLease.Renewable`, and `JobLease.State`
- [X] T016 [US3] Record safe resolution/cache/lease outcomes and add a values-free reference list to the Actions job summary in `services/audit/actions.go` and `services/actions/task.go`. Apply `specs/001-actions-external-secrets/data-model.md` definitions for `ResolutionEvent.Organization`, `ResolutionEvent.Connection`, `ResolutionEvent.Repository`, `ResolutionEvent.Environment`, `ResolutionEvent.Job`, `ResolutionEvent.ReferencePath`, `ResolutionEvent.ReferenceKey`, `ResolutionEvent.Provider`, `ResolutionEvent.CacheResult`, `ResolutionEvent.LeaseAction`, and `ResolutionEvent.Outcome`

**Checkpoint**: Cache expiry and known invalidation never serve stale values; active leases remain job-scoped and are cleaned up.

---

## Phase 6: User Story 4 - Use a backend token directly when authorized (Priority: P3)

**Goal**: Allow an owner-enabled job to receive a short-lived backend credential constrained to its connection policy and job scope.

**Independent Test**: Enable passthrough for a test connection and verify an authorized job receives only its scoped short-lived credential; verify a disallowed repository, disabled setting, or fork pull request receives none.

### Implementation for User Story 4

- [X] T017 [US4] Mint Vault child tokens or AWS STS sessions for passthrough jobs with repository/environment attribution and connection-approved scope in `modules/actions/secretprovider/vault.go` and `modules/actions/secretprovider/aws.go`
- [X] T018 [US4] Deliver passthrough credentials only through the requesting job's standard secret payload, persist only encrypted lease/session handles, and connect them to the lease lifecycle in `services/actions/external_secrets.go`, `services/actions/external_secrets_lease.go`, and `services/actions/task.go`

**Checkpoint**: Passthrough remains opt-in, policy-checked, short-lived, and isolated to one job.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Document the new configuration in the user-facing configuration references.

- [X] T019 Document the external-secrets settings in `custom/conf/app.example.ini` and prepare the companion documentation-repository update by copying the option text into the affected version of `https://docs.gitea.com/administration/config-cheat-sheet`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on Setup; model/migration work and provider adapter boundaries block story implementation.
- **User Story 1 (Phase 3)**: Depends on Foundational; it provides the owner-managed connections and policies required for job use.
- **User Story 2 (Phase 4)**: Depends on User Story 1 connection/policy services and Foundational provider adapters.
- **User Story 3 (Phase 5)**: Depends on User Story 2 resolution and task delivery.
- **User Story 4 (Phase 6)**: Depends on User Stories 1 and 2, and reuses User Story 3 lease metadata/lifecycle.
- **Polish (Phase 7)**: Can run after configuration names/defaults are finalized in T001.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational; no story dependency.
- **User Story 2 (P1)**: Requires User Story 1 connection and policy management.
- **User Story 3 (P2)**: Requires User Story 2 resolution and task delivery.
- **User Story 4 (P3)**: Requires User Story 1 passthrough setting, User Story 2 policy-checked job delivery, and User Story 3 lease lifecycle.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- After T005, the API work in T006 and settings UI work in T007 can proceed in parallel.
- In User Story 3, T013 cache work can proceed in parallel with T014 provider latest-read work after User Story 2 is complete.
- User Story 1 T008 health-check scheduling can proceed alongside T006 and T007 once T005 is available.

## Parallel Example: User Story 1

```text
After T005:
Task: T006 organization API and Swagger handlers
Task: T007 organization settings UI and handlers
Task: T008 periodic connection health checks
```

## Parallel Example: User Story 2

The workflow parser, expression evaluator, authorization/resolution service, and task assembly share data contracts and run in dependency order: T009 → T010 → T011 → T012. There is no safe within-story parallel group.

## Parallel Example: User Story 3

```text
After User Story 2 is complete:
Task: T013 bounded non-leased value cache
Task: T014 provider latest-value reads and dynamic lease capture
```

## Parallel Example: User Story 4

Passthrough adapter issuance must precede task-payload integration: T017 → T018. There is no safe within-story parallel group.

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete User Story 1 so owners can configure and scope a provider connection.
3. Complete User Story 2 so an eligible job can resolve and receive a masked value.
4. Validate User Story 2 against its independent criterion; this is the first usable MVP.

### Incremental Delivery

1. Add User Story 3 to support rotation, bounded caching, and lease lifecycle.
2. Add User Story 4 to support explicitly enabled passthrough credentials.
3. Complete the configuration reference update.

## Notes

- Every implementation task includes its target file path.
- `[P]` marks work that can proceed independently in different files after the stated prerequisite.
- Tests are not separate tasks because the feature specification does not explicitly request test tasks.
