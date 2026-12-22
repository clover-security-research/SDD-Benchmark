---
description: "Implementation tasks for Actions external secret backends and rotation"
---

# Tasks for Actions external secret backends and rotation

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [validation quickstart](quickstart.md).

**Format** — Sequential task IDs, with `[P]` for work that can run concurrently after its prerequisites and `[USn]` for the implementing story.

## Phase 1 — Setup

- [ ] T001 Confirm build and test targets with `make help` in `Makefile` and review `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md`, and `docs/testing.md` before implementation. Use the GitHub and GitLab precedents recorded in `specs/001-actions-external-secrets/research.md`.
- [ ] T002 [P] Add disabled-by-default `[actions] EXTERNAL_SECRETS` to `modules/setting/actions.go` and `custom/conf/app.example.ini`.
- [ ] T003 [P] Add the AWS SDK v2 STS and Secrets Manager dependencies in `go.mod` and regenerate `go.sum` with `make tidy`.

## Phase 2 — Foundations

- [ ] T004 [P] Implement the shared direct TLS provider transport in `modules/egress/external_secrets.go` with bounded calls, instance policy checks on destination and dialed addresses, and redirects, ambient proxies and implicit credential or metadata discovery disabled.
- [ ] T005 [P] Implement organization-scoped connection and grant persistence, transactional revision changes, write-only encryption using the instance key, and cascading grant deletion in `models/actions/external_secret.go`. Apply `data-model.md` to Connection.ID, Connection.organization ID, Connection.name, Connection.provider, Connection.endpoint, Connection.provider configuration, Connection.encrypted bootstrap credential where applicable, Connection.enabled, Connection.passthrough enabled, Connection.revision, Connection.reachability result/time, Grant.ID, Grant.connection ID, Grant.repository selector, Grant.optional environment names and Grant.exact canonical resource identifiers.
- [ ] T006 [P] Implement protected environment policy and per-attempt decision persistence in `models/actions/external_secret_environment.go`. Apply `data-model.md` to Protected environment.Repository ID, Protected environment.normalized name, Protected environment.allowed protected refs, Protected environment.policy revision, Environment decision.Job attempt, Environment decision.environment, Environment decision.policy revision, Environment decision.ref/commit, Environment decision.state, Environment decision.approver and Environment decision.time.
- [ ] T007 [P] Implement sanitized audit and attempt summary persistence and non-secret lease reconciliation markers in `models/actions/external_secret_records.go`. Apply `data-model.md` to Declaration and resolved reference.sanitized authorized reference, Workload identity and lease.non-secret reconciliation markers, Audit event.Actor or service, Audit event.timestamp, Audit event.action, Audit event.org, Audit event.repo, Audit event.environment, Audit event.job attempt, Audit event.connection, Audit event.authorized path, Audit event.reuse status, Audit event.lease state and Audit event.sanitized reason. Retain sanitized history after connection deletion.
- [ ] T008 Register the new models and append a versioned schema migration in `models/actions/external_secret.go` and `modelmigration/migrations.go`. Verify schema initialization and upgrade with the existing migration harness in `modelmigration/v29/main_test.go`.

## Phase 3 — US1 · Connect a backend and use a secret (P1)

**Goal** — Owners can manage both launch backends and a reusable-workflow job can use an explicitly requested field.

**Independent test** — Create and probe both backends, grant one repository one path, and run a reusable job using an input-selected field. Verify owner-only management, masking, authorized summaries, default-off compatibility and blocked destinations.

- [ ] T009 [P] [US1] Add organization web/API contract and egress integration tests in `tests/integration/actions_external_secret_management_test.go` for owner scope, CRUD/status codes, write-only credentials, revision-safe health and blocked endpoints, including controlled DNS and redirects.
- [ ] T010 [P] [US1] Add workflow and authenticated runner contract coverage in `tests/integration/actions_external_secret_workflow_test.go` and `modules/actions/jobparser/jobparser_test.go` for the disabled switch, stored secrets, reusable inputs, invalid declarations, alias collisions, complete payload or sanitized failure, masking and authorized summary visibility.
- [ ] T011 [US1] Implement shared owner management validation and atomic audited mutations in `services/actions/external_secret_management.go`. Validate endpoints before persisting and preserve existing credentials on omitted PATCH input. Implement transport-only probes in `services/cron/tasks_actions.go` and discard results from superseded revisions.
- [ ] T012 [P] [US1] Implement paginated organization connection and grant management routes and DTOs in `routers/api/v1/org/action.go`, `routers/api/v1/api.go` and `modules/structs/action_external_secret.go`, enforcing owner access, write scopes, response statuses and credential omission from the interface contract.
- [ ] T013 [P] [US1] Implement organization Actions settings and scoped audit navigation in `routers/web/org/setting_external_secrets.go`, `routers/web/web.go`, `templates/org/settings/actions_external_secrets.tmpl`, and `options/locale/locale_en-US.json`, including existing CSRF protection, health and grant editing.
- [ ] T014 [P] [US1] Extend `modules/actions/jobparser/model.go`, `modules/actions/jobparser/validate.go`, and `services/actions/reusable_workflow.go` to preserve executable-leaf declarations and evaluate only the allowed scalar context at preparation. Apply `data-model.md` to Declaration and resolved reference.Per-job alias, Declaration and resolved reference.connection name, Declaration and resolved reference.path expression, Declaration and resolved reference.field key and Declaration and resolved reference.implicit latest selector. Canonicalize once for grant and provider use.
- [ ] T015 [P] [US1] Implement Vault KV v2 and dedicated scope-bound JWT authentication in `services/actions/external_secret_vault.go` and `services/actions/oidc.go`. Use separate issuer/key and audience, backend role scope bindings and the explicit no-environment identity. Read only the requested string field through the shared transport.
- [ ] T016 [P] [US1] Implement AWS regional scoped STS role sessions and JSON Secrets Manager AWSCURRENT reads in `services/actions/external_secret_aws.go`. Require backend trust and tag enforcement, server-derived source identity, explicit credentials, exact canonical ARNs and path-constrained session policy.
- [ ] T017 [US1] Implement the baseline current-ownership and exact-grant authorization for trusted jobs in `services/actions/external_secret_authorize.go`, covering all references before any provider call. Deny privileged untrusted-fork cases and unresolved named environments in this increment. Apply `data-model.md` to Workload identity and lease.Organization, Workload identity and lease.caller repo, Workload identity and lease.environment or explicit absence, Workload identity and lease.job and claim IDs and Workload identity and lease.connection revision.
- [ ] T018 [US1] Integrate resolution into claimed task preparation in `services/actions/task.go` and `routers/api/actions/runner/runner.go`. Recheck ownership, eligibility, claim and policy revisions at a serialized delivery decision, fail preparation atomically, strip server-only declarations and use authenticated `Task.Secrets` with masking. Handle disconnected and superseded claims without replaying a payload. Record sanitized outcomes.
- [ ] T019 [US1] Render sanitized resolved references for authorized run viewers in `routers/web/repo/actions/view.go` and `templates/repo/actions/external_secret_references.tmpl`.

## Phase 4 — US2 · Enforce repository and environment boundaries (P1)

**Goal** — Both current Gitea grants and independently enforced backend policies govern reads, including protected environments.

**Independent test** — Compare decisions and backend audit scope across two repositories and environments, including a warmed cache once US3 is available. Exercise fork approvals, reruns and reusable workflows.

- [ ] T020 [P] [US2] Add environment contract and authorization tests in `tests/integration/actions_external_secret_scope_test.go` for overlapping and disjoint grants, backend denial, protected refs, approver separation, stale attempts and policies, caller scope, fork variants, repository transfer and grant-edit delivery races.
- [ ] T021 [US2] Implement environment protection in `services/actions/external_secret_environment.go` and `services/actions/rerun.go`, establishing eligibility from the leaf job's caller repo, actual environment and protected ref/commit, and invalidating decisions across policy edits and reruns.
- [ ] T022 [US2] Add owner-managed repository Actions environment settings and owner approval in the run job view using `routers/web/repo/actions/external_secret_environment.go`, `routers/web/web.go`, `templates/repo/settings/actions_external_secret_environments.tmpl`, `templates/repo/actions/external_secret_environment_approval.tmpl` and `options/locale/locale_en-US.json`.
- [ ] T023 [US2] Connect approved environment decisions to grant matching, provider identity and delivery revalidation in `services/actions/external_secret_authorize.go` and `services/actions/task.go`. Coordinate policy edits and repository transfers with the delivery decision, bind the actor's backend scope to server state, and rerun the boundary matrix across both providers.

## Phase 5 — US3 · Use rotated and leased credentials (P1)

**Goal** — Later jobs get current authorized static values, and jobs with dynamic credentials receive isolated, renewable leases.

**Independent test** — Rotate or revoke a warm static value and exercise issuance, cancellation, renewal and release across two concurrent jobs.

- [ ] T024 [P] [US3] Add provider contract tests for warm cache rotation, deleted or recreated Vault keys, revoked ACL/token, cross-scope cache isolation, backend outage, fresh AWS reads and the 20-job read-count target in `services/actions/external_secret_cache_test.go`.
- [ ] T025 [P] [US3] Add lease lifecycle contract tests in `tests/integration/actions_external_secret_lease_test.go` for job isolation, completion, cancellation, timeout, lost validity, rollback, restart and release retry with bounded expiration.
- [ ] T026 [US3] Implement bounded in-memory reuse in `services/actions/external_secret_cache.go` and `services/actions/external_secret_vault.go` for qualified Vault profiles only. Check live scoped read capability and authoritative current version, lineage and deletion/destruction metadata before reuse. Read fresh on insufficient freshness proof where authorized and fail closed on denied or failed reads. Apply `data-model.md` to Static cache.Org, Static cache.connection and revision, Static cache.caller repo, Static cache.environment, Static cache.canonical path, Static cache.field, Static cache.latest selector, Static cache.provider freshness marker, Static cache.value and Static cache.deadline.
- [ ] T027 [US3] Implement Vault dynamic issuance, bounded TTL, renew and synchronous revoke in `services/actions/external_secret_vault.go`, and isolate lease state and credentials per claim in `services/actions/external_secret_lease.go`. Apply `data-model.md` to Workload identity and lease.expiry and renewal state, Workload identity and lease.Credential and Workload identity and lease.provider handle.
- [ ] T028 [US3] Wire rollback, termination, renewal and recovery into `services/actions/task.go`, `services/actions/cancel.go`, `routers/api/actions/runner/runner.go` and `services/cron/tasks_actions.go`. Revalidate authorization before renewal, stop delivery and cancel on unconfirmed validity, audit and retry failed release while live, and cancel affected attempts after process loss using only non-secret markers.

## Phase 6 — US4 · Use a backend-aware tool (P2)

**Goal** — Eligible jobs on certified runners can use a short-lived Vault credential with exact read-only permissions.

**Independent test** — Read one permitted path and fail on an ungranted path, then verify the credential is unusable after termination. Verify issuance fails with passthrough disabled or insufficient runner enforcement.

- [ ] T029 [P] [US4] Add passthrough contract and runner integration cases in `tests/integration/actions_external_secret_passthrough_test.go` for exact permissions, capability/policy mismatches, disabled and AWS connections, reserved names, untrusted jobs, masking and revocation.
- [ ] T030 [P] [US4] Implement explicit job-level passthrough parsing and reserved-name checks in `modules/actions/jobparser/model.go` and `modules/actions/jobparser/validate.go`.
- [ ] T031 [P] [US4] Implement administrator-certified runner pool and policy matching and pre-assignment capability gating in `routers/api/actions/runner/runner.go` and `modules/setting/actions.go`. Require the managed runner's job egress enforcement and temporary credential binding/masking support from the runner contract.
- [ ] T032 [US4] Issue Vault-only job-bound service tokens with exact read-only grants and bounded TTL in `services/actions/external_secret_vault.go` and `services/actions/external_secret_lease.go`. Fail issuance when token scope, release, lifetime or runner egress requirements are unmet. Bind masked `VAULT_TOKEN` and validated `VAULT_ADDR` to the admitted job only in `services/actions/task.go`, using the same rollback and termination lifecycle.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T033 [P] Register bounded-cardinality measures for adoption, resolution counts, cache hits, lease usage and provider-version creation to first successful delivery in `modules/metrics/collector.go` and `services/actions/external_secret_metrics.go`. Exercise metric and audit sanitization in `tests/integration/actions_external_secret_records_test.go`.
- [ ] T034 [P] Complete operator setup and troubleshooting instructions in `specs/001-actions-external-secrets/quickstart.md` for trust prerequisites, grants, environment approval, managed runners and failure reasons.
- [ ] T035 Run `make fmt`, `make generate-swagger`, `make swagger-validate`, `make lint-go` and `make lint-templates` using `Makefile`. Run targeted package and integration tests plus migration validation. Execute the runner, isolated AWS and Vault, audit, rotation, 30-second lease release and timed onboarding scenarios in `specs/001-actions-external-secrets/quickstart.md` and record release evidence against SC-001–SC-006 there.

## Dependencies and execution order

Setup → foundations → US1 → US2 → US3 → US4 → release verification. US2 completes environment eligibility used by cache and renewal. US4 reuses US3's lease lifecycle. Test tasks can be authored before the corresponding implementation. T035 follows all stories and polish tasks.

- **US1** — Author T009 and T010 concurrently. After T011, build T012 and T013 concurrently. T014–T016 can proceed independently of management UI/API. Join parser, providers and authorization at T018.
- **US2** — Author T020 while implementing T021. Complete T022 after the environment service and join the enforcement paths at T023.
- **US3** — Author T024 and T025 concurrently. Sequence T026 and T027 because both change the Vault adapter, then integrate lifecycle at T028.
- **US4** — Run T029–T031 concurrently after US3, then join parser and runner capability work at T032.

## Implementation strategy

Use US1 as the internal MVP, with explicit exact grants, backend-scoped access, fork denial and no named-environment delivery before US2. Use fresh static reads until US3 and gate passthrough until US4. Keep the instance switch off by default and verify all three P1 stories before launch qualification. Use the certified managed runner deployment for US4 and a compatible real runner to verify masking for US1.
