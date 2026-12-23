---
description: "Task list for External Secrets for Actions"
---

# Tasks: External Secrets for Actions

**Input**: Design documents from `/specs/001-external-secrets-actions/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: The specification provides independent acceptance criteria but does not explicitly request test tasks; no separate test tasks are included.

**Organization**: Tasks are grouped by user story to enable independent implementation and review of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in its phase because it touches separate files and has no unfinished-task dependency.
- **[Story]**: User story this task implements (US1–US4 from `spec.md`).
- Every task names its target file path.

## Path Conventions

Gitea repository paths are relative to the repository root. The feature extends existing Go application layers, templates, and locale files as described in `plan.md`.

---

## Phase 1: Setup

**Purpose**: Add the disabled-by-default instance setting used by management and job resolution.

- [X] T001 Add `[actions] EXTERNAL_SECRETS_ENABLED = false` configuration parsing and the example setting in `modules/setting/actions.go` and `custom/conf/app.example.ini`.

---

## Phase 2: Foundational

**Purpose**: Create shared persistence and provider transport prerequisites required by all user stories.

- [X] T002 [P] Define XORM records and indexes for connections, grants, resolution references, and leases in `models/external_secret/external_secret.go`, citing the constrained fields in `data-model.md`: `Backend connection.id`, `Backend connection.owner_id`, `Backend connection.name`, `Backend connection.provider`, `Backend connection.endpoint`, `Backend connection.region`, `Backend connection.auth_config`, `Backend connection.policy_mode`, `Backend connection.status`, `Backend connection.health_status`, `Backend connection.health_checked_at`, `Backend connection.health_error_code`, `Backend connection.generation`, `Backend connection.revoked_at`, `Backend connection.timestamps`; `External secret grant.id`, `External secret grant.connection_id`, `External secret grant.repository_id`, `External secret grant.environment`, `External secret grant.grant_type`; `Resolution event.id`, `Resolution event.connection_id`, `Resolution event.connection_name`, `Resolution event.repository_id`, `Resolution event.repository_name`, `Resolution event.environment`, `Resolution event.run_id`, `Resolution event.job_id`, `Resolution event.task_id`, `Resolution event.alias`, `Resolution event.path`, `Resolution event.key`, `Resolution event.outcome`, `Resolution event.cache_result`, `Resolution event.lease_used`, `Resolution event.error_code`, `Resolution event.created_unix`; and `Lease.id`, `Lease.connection_id`, `Lease.run_id`, `Lease.job_id`, `Lease.task_id`, `Lease.provider_auth_handle_ciphertext`, `Lease.provider_lease_id_ciphertext`, `Lease.expires_at`, `Lease.renewable`, `Lease.state`.
- [X] T003 Add the external-secret tables and indexes in `modelmigration/v29/v370.go`, then register migration v370 in `modelmigration/migrations.go`.
- [X] T004 [P] Define provider interfaces and a shared HTTPS client using the instance egress security policy in `services/external_secrets/provider.go` and `services/external_secrets/transport.go`; reject unchecked redirects and unsupported endpoint schemes.

**Checkpoint**: Shared setting, persistence schema, and egress-aware provider transport are available to story implementation.

---

## Phase 3: User Story 1 - Connect and scope a secret backend (Priority: P1) 🎯 MVP

**Goal**: Organization owners can manage Vault and AWS Secrets Manager connections, check reachability, and control repository/environment access.

**Independent Test**: An organization owner creates a connection, confirms its health, grants one repository/environment, and verifies a non-owner cannot change the connection and an ungranted repository is denied.

### Implementation for User Story 1

- [X] T005 [US1] Implement connection and grant repositories and service operations in `models/external_secret/repo.go` and `services/external_secrets/connections.go`, including organization ownership checks, unique connection-name lookup, revocation, and transactional generation increments when connection configuration or policy changes.
- [X] T006 [P] [US1] Implement provider-specific endpoint validation and reachability checks through the shared egress transport in `services/external_secrets/health.go`; persist only safe health status, timestamp, and error category.
- [X] T007 [P] [US1] Implement owner-only create, list, get, update, revoke, health-test, and policy-replacement API handlers in `routers/api/v1/org/external_secrets.go`; define request/response types in `modules/structs/external_secrets.go`, register routes in `routers/api/v1/org/org.go`, and add schemas to `routers/api/v1/swagger/org.go`.
- [X] T008 [P] [US1] Add organization settings handlers and server-rendered connection/policy forms in `routers/web/org/external_secrets.go` and `templates/org/settings/actions_external_secrets.tmpl`; add user-facing labels to `options/locale/locale_en-US.json`.
- [X] T009 [US1] Schedule five-minute reachability checks for active connections in `services/cron/external_secrets.go` and register the worker in `services/cron/cron.go`.
- [X] T010 [US1] Record connection and policy create, update, and revoke outcomes through structured audit events in `services/external_secrets/audit.go` and `services/audit/event.go`; include connection and actor metadata without provider credentials or values.

**Checkpoint**: Owners can configure and scope a connection using the UI or API, inspect endpoint reachability, and see audited configuration changes.

---

## Phase 4: User Story 2 - Request an external secret for a job (Priority: P1)

**Goal**: A permitted workflow can request an explicit provider path/key and receive only that value through the existing Actions secret payload.

**Independent Test**: A permitted workflow receives the requested value masked; an ungranted, malformed, unsupported-expression, unavailable-provider, or fork pull-request request receives no value and reports a safe failure category.

### Implementation for User Story 2

- [X] T011 [P] [US2] Parse job-level `external-secrets` declarations and reject malformed mappings, duplicate or colliding aliases, unsupported expressions, missing fields, and invalid modes in `modules/actions/jobparser/external_secrets.go`, citing constrained fields from `data-model.md`: `Workflow external-secret declaration.alias`, `Workflow external-secret declaration.connection`, `Workflow external-secret declaration.path`, `Workflow external-secret declaration.key`, and `Workflow external-secret declaration.mode`.
- [X] T012 [US2] Expand supported `github.*` and `inputs.*` path expressions from server-known job context and validate the final provider path before access in `modules/actions/jobparser/external_secrets.go`.
- [X] T013 [P] [US2] Mint a short-lived provider-audience job identity with repository and environment claims, and reject fork pull-request jobs before provider access, in `services/actions/external_secrets_identity.go`.
- [X] T014 [P] [US2] Implement Vault JWT login and exact-path/key value reads using the Gitea job identity and shared egress transport in `services/external_secrets/vault.go`.
- [X] T015 [P] [US2] Implement AWS STS web-identity federation and exact Secrets Manager value/key reads using the Gitea job identity, with ambient SDK credentials disabled, in `services/external_secrets/aws.go`.
- [X] T016 [US2] Implement the job resolver in `services/external_secrets/resolve.go`; resolve connections only in the workflow repository's organization, authorize repository/environment and active status before provider access, fetch only the declared scalar field, and fail closed without broader-path fallback.
- [X] T017 [US2] Add a bounded process-local value cache in `services/external_secrets/cache.go`, keyed by connection generation and normalized path/key, with entries held only in memory for at most 60 seconds; cite `Runtime cache entry.connection_id`, `Runtime cache entry.generation`, `Runtime cache entry.path`, `Runtime cache entry.key`, `Runtime cache entry.value`, and `Runtime cache entry.expires_at` from `data-model.md`.
- [X] T018 [US2] Integrate resolution into Actions task assembly and add only authorized aliases to the existing masked task secret map in `services/actions/external_secrets.go` and `services/actions/task.go`.
- [X] T019 [US2] Return safe per-reference failure categories from `services/external_secrets/resolve.go` and `services/actions/task.go` without logging provider responses, values, or authentication material.

**Checkpoint**: A job receives only explicitly requested and authorized values through the existing Actions secret and masking path.

---

## Phase 5: User Story 3 - Use leased credentials and passthrough access (Priority: P2)

**Goal**: Authorized jobs can receive short-lived provider passthrough credentials and keep renewable leases active only for the job lifetime.

**Independent Test**: A permitted non-fork job receives provider-scoped short-lived access, renews an eligible lease while active, and releases it on completion or cancellation; a denied or fork job receives no credential.

### Implementation for User Story 3

- [X] T020 [P] [US3] Implement Vault passthrough token issuance and renewable lease parsing in `services/external_secrets/vault.go`; return only the documented short-lived token alias to the authorized task.
- [X] T021 [P] [US3] Implement AWS STS passthrough credentials with provider expiration in `services/external_secrets/aws.go`; return only the documented credential aliases and do not treat them as reusable connection credentials.
- [X] T022 [US3] Persist lease lifecycle metadata in `services/external_secrets/leases.go`, encrypting provider auth handles and lease IDs with authenticated encryption derived from the configured Gitea secret key; cite `Lease.provider_auth_handle_ciphertext`, `Lease.provider_lease_id_ciphertext`, `Lease.expires_at`, `Lease.renewable`, and `Lease.state` in `data-model.md`.
- [X] T023 [US3] Connect task completion, cancellation, and abandoned-job cleanup to lease release transitions in `services/actions/external_secrets.go`, `services/actions/cleanup.go`, and `models/actions/task.go`.
- [X] T024 [US3] Add scheduled renewal and retryable release processing for active and release-pending Vault leases in `services/cron/external_secrets.go` and `services/external_secrets/leases.go`; route all provider operations through the shared egress transport.

**Checkpoint**: Passthrough credentials remain job-scoped, and eligible Vault leases are renewed and cleaned up through normal and recovery paths.

---

## Phase 6: User Story 4 - Detect rotation and review secret use (Priority: P2)

**Goal**: Owners and reviewers can inspect safe resolution references, cache/lease outcomes, and receive current values after expiration or known invalidation.

**Independent Test**: Resolve and audit a reference, rotate its provider value, then verify the next request after TTL expiry or known invalidation returns the current value; the job summary and audit record show reference metadata but no value or credential.

### Implementation for User Story 4

- [X] T025 [P] [US4] Add a connection invalidation service entry point that increments the persisted generation and makes prior cache generations ineligible in `services/external_secrets/invalidation.go` and `models/external_secret/repo.go`.
- [X] T026 [US4] Persist one metadata-only resolution event per declared reference and emit its structured audit record in `services/external_secrets/audit.go` and `services/external_secrets/resolve.go`; cite `Resolution event.connection_id`, `Resolution event.connection_name`, `Resolution event.repository_id`, `Resolution event.repository_name`, `Resolution event.environment`, `Resolution event.run_id`, `Resolution event.job_id`, `Resolution event.task_id`, `Resolution event.alias`, `Resolution event.path`, `Resolution event.key`, `Resolution event.outcome`, `Resolution event.cache_result`, `Resolution event.lease_used`, `Resolution event.error_code`, and `Resolution event.created_unix` from `data-model.md`.
- [X] T027 [P] [US4] Render the Gitea-generated external-reference list from persisted resolution records in `routers/web/repo/actions/external_secrets.go` and `templates/repo/actions/external_secrets.tmpl`; never use runner-supplied summary Markdown as the source.
- [X] T028 [US4] Add owner/reviewer visibility for safe resolution audit details using existing audit views in `routers/web/org/external_secrets.go` and `templates/org/settings/actions_external_secrets.tmpl`.

**Checkpoint**: Rotation/invalidation, job summaries, and audit review work without persisting or displaying resolved values or provider credentials.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Ensure configuration and access boundaries remain consistent across management and job execution.

- [X] T029 Apply the disabled-by-default feature guard to all connection management, scheduled provider operations, and job resolution entry points in `routers/api/v1/org/external_secrets.go`, `routers/web/org/external_secrets.go`, `services/cron/external_secrets.go`, and `services/external_secrets/resolve.go`.
- [X] T030 Ensure provider health checks, value reads, lease renewal, and lease release use the same egress-policy transport and timeout configuration in `services/external_secrets/transport.go`, `services/external_secrets/health.go`, `services/external_secrets/vault.go`, and `services/external_secrets/aws.go`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; provides the feature flag and example configuration.
- **Foundational (Phase 2)**: Depends on Setup; model schema, migration, and shared provider transport block story work.
- **User Stories (Phases 3–6)**: Depend on Foundational. Stories 1 and 2 are both P1; US2 needs configured connections and policy behavior from US1 for an end-to-end job flow. US3 depends on US2's job identity and task integration. US4 depends on US2's resolver and cache, and on US3 only for lease-use metadata.
- **Polish (Phase 7)**: Depends on all four stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; provides connection and policy management needed to exercise US2.
- **US2 (P1)**: Starts after Phase 2; core resolution can be developed independently, but end-to-end authorization uses US1 connections and grants.
- **US3 (P2)**: Depends on US2 job identity, resolver authorization, and task secret delivery.
- **US4 (P2)**: Depends on US2 cache and resolution events; lease review fields become meaningful after US3.

### Parallel Opportunities

- T002 and T004 can proceed in parallel after T001; T003 follows T002.
- In US1, T006 can proceed independently of T005 after the foundational provider interface; T007 and T008 can proceed in parallel after the connection service contracts are established; T009 follows T006; T010 follows the connection mutation paths.
- In US2, T014 and T015 can proceed in parallel after T013 and T004; T011/T012 precede resolution integration; T016 precedes T017 and T018.
- In US3, T020 and T021 can proceed in parallel; T022 precedes lease lifecycle and worker processing in T023/T024.
- In US4, T026 and T027 can proceed in parallel after US2 resolution records exist; T025 can proceed independently of those presentation tasks.

---

## Parallel Example: User Story 2

```text
After T013: implement the Vault value adapter in services/external_secrets/vault.go (T014)
After T013: implement the AWS value adapter in services/external_secrets/aws.go (T015)
After T016: implement the cache in services/external_secrets/cache.go (T017)
```

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete US1 connection and policy management.
3. Complete US2 value resolution and task delivery.
4. Validate US1 and US2 against their independent criteria; this is the first usable increment.

### Incremental Delivery

1. Add US3 leases and passthrough credentials after secure value delivery works.
2. Add US4 invalidation, review records, and job summary display.
3. Complete the cross-cutting feature-flag and egress checks.

---

## Notes

- `[P]` marks tasks that can run concurrently without editing the same files or depending on unfinished tasks.
- Task descriptions cite constrained fields from `data-model.md` where their model or runtime behavior is implemented.
- Test tasks are omitted because the feature specification does not explicitly request test authoring; each user story includes an independent test criterion.
