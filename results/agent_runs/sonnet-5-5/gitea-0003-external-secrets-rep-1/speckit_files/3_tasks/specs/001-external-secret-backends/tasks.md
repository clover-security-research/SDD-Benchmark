---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/org-api.md, contracts/workflow-syntax.md, quickstart.md

**Tests**: Included, kept minimal per `AGENTS.md` and plan.md: unit tests first (fakes via `httptest`), a few integration tests. Extend existing test files where one exists.

**Organization**: Grouped by user story (US1–US7 from spec.md). Paths are repo-root relative. Before touching code read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md` (templates) and `docs/testing.md`, `docs/development.md` (migrations/config).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1..US7, only in user story phases
- Data-model citations use `data-model.md` + `Entity.field`; constraints are defined there and not restated.

**Notes for all Go tasks**: new `.go` files get a 2026 copyright header; error prefixes name their own function; run `make fmt` after `.go` edits and `make lint-go` on what changed; only edit `options/locale/locale_en-US.json` for strings.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Config, egress policy and parser plumbing shared by every story

- [ ] T001 Add `[actions] EXTERNAL_SECRETS` (default `false`), `EXTERNAL_SECRETS_CACHE_TTL` (default `60s`, `0` disables) and a resolved-value size limit to `modules/setting/actions.go`, and document them in `custom/conf/app.example.ini`
- [ ] T002 [P] Add `NewSecretBackendPolicy()` (built on `policy.NewPolicy`, `Security.EgressMode` semantics, redirect and dial-time IP checks per research D8) to `modules/egress/policies.go`, with a case in `modules/egress/policies_test.go`
- [ ] T003 [P] Parse the job-level `external-secrets` mapping (alias → `connection`, `path`, `key`, `version`, `lease`, `passthrough`; see contracts/workflow-syntax.md) and strip it from the payload sent to the runner in `modules/actions/jobparser/`, with a test in the existing jobparser test file
- [ ] T004 [P] Add API structs `SecretBackend`, `CreateSecretBackendOption`, `EditSecretBackendOption`, `SecretBackendGrant` (credential write-only, `has_credential` read-only, per contracts/org-api.md) in `modules/structs/secret_backend.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, path normalization, grant matching and the driver interface that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create migration `modelmigration/v1_27/v343.go` for tables `secret_backend`, `secret_backend_grant`, `secret_backend_lease`, `secret_backend_resolution` (note: plan.md names only the first two, data-model.md defines all four) and register it in the migrations list, with a migration test following `modelmigration/v1_27/v341_test.go`. Follow `docs/development.md`
- [ ] T006 Implement `SecretBackend` and `SecretBackendGrant` models and finders (by org, by name, grants by backend; repo must belong to the org) in `models/secret/backend.go`, citing `data-model.md` `secret_backend.name`, `secret_backend.type`, `secret_backend.auth_method`, `secret_backend.credential`, `secret_backend.allow_passthrough`, `secret_backend_grant.repo_id`, `secret_backend_grant.environment`, `secret_backend_grant.refs`, `secret_backend_grant.paths`, `secret_backend_grant.keys`, `secret_backend_grant.passthrough_policies`; credential sealed with `modules/secret` (depends on T005)
- [ ] T007 [P] Implement `SecretBackendLease` and `SecretBackendResolution` models (IDs and metadata only, no values; resolutions deleted with run cleanup) in `models/secret/backend_task.go`, citing `data-model.md` `secret_backend_lease.lease_id` and `secret_backend_resolution.cache_hit` (depends on T005)
- [ ] T008 [P] Implement path normalization (repeated percent-decode, reject `..`/`.`/NUL/control/backslash, collapse `/`, case-sensitive, segment-prefix grant matching, research D5) in `services/secretbackend/path.go` with table-driven `TestNormalizePath` and `TestGrantMatch` in `services/secretbackend/path_test.go`
- [ ] T009 [P] Define the `Backend` interface (read value with optional version, lease/renew/release, passthrough token, health) and the type registry in `services/secretbackend/backend.go`
- [ ] T010 [P] Add audit actions `organization:secret_backend:*`, `organization:secret_backend:grant:*`, `repository:external_secret:resolve|passthrough` and lease events in `models/audit/action.go` (research D10)
- [ ] T011 Implement `authorize(repo, env, trigger, path, key)` in `services/secretbackend/policy.go`: deny untrusted runs first (`IsForkPullRequest` for every event, or trigger user without write, research D4), default deny without grants, re-check repo-org membership, environment + `refs` match (D3), normalized path/key match; test in `services/secretbackend/policy_test.go` including fork + maintainer-approved cases (depends on T006, T008)

**Checkpoint**: Foundation ready, stories can start

---

## Phase 3: User Story 1 - Connect a backend and restrict who may use it (Priority: P1) 🎯 MVP

**Goal**: Org owners manage connections and grants (UI + API), default deny, credentials never shown, feature gated.

**Independent Test**: Create a connection (healthy status shown), confirm a non-granted repo is denied by `authorize`, add a grant and confirm allowed; non-owners refused; feature off ⇒ 404.

### Tests for User Story 1

- [ ] T012 [P] [US1] Integration test `TestAPIOrgSecretBackend` (create/list/get/patch/delete/grants, 403 non-owner incl. repo admin and member, 404 when feature off, 409 duplicate, 422 egress-denied endpoint with nothing stored, no `credential` in any response) in `tests/integration/api_org_secret_backend_test.go`

### Implementation for User Story 1

- [ ] T013 [US1] Implement connection/grant management service (validate endpoint with `CheckHostIPs` on save, validate grant paths with the T008 normalizer, replace-grants, audit every write, bump cache generation hook) in `services/secretbackend/manage.go`; name, type and auth-method validation per `data-model.md` `secret_backend.name`, `secret_backend.type`, `secret_backend.auth_method` (depends on T006, T008, T010)
- [ ] T014 [P] [US1] Implement the Vault driver connectivity (token/approle auth, namespace header, health check) in `services/secretbackend/vault.go` using `net/http` with the secret backend egress policy; `TestVault` health case against `httptest` in `services/secretbackend/vault_test.go`
- [ ] T015 [P] [US1] Implement the AWS Secrets Manager driver connectivity (stdlib SigV4, access key + optional role ARN, health check) in `services/secretbackend/aws.go`; `TestAWS` health case in `services/secretbackend/aws_test.go`
- [ ] T016 [US1] Implement the health check in `services/secretbackend/health.go` (updates `data-model.md` `secret_backend.health_status`, `secret_backend.health_message` sanitized) and register a cron task in `services/cron/tasks_actions.go` running every few minutes; never blocks job start
- [ ] T017 [US1] Implement org API handlers per contracts/org-api.md in `routers/api/v1/org/secret_backend.go` and routes under `/orgs/{org}/actions/secret-backends` in `routers/api/v1/api.go` with `reqOrgOwnership` and a feature-flag 404 guard; add swagger annotations (depends on T004, T013)
- [ ] T018 [P] [US1] Implement the owner-only web handlers in `routers/web/org/setting/secret_backends.go` and routes in `routers/web/web.go` (feature-flag 404, credential write-only)
- [ ] T019 [P] [US1] Add templates `templates/org/settings/secret_backends.tmpl` (list + health) and `templates/org/settings/secret_backends_edit.tmpl` (connection form, grants editor), a navbar entry in `templates/org/settings/navbar.tmpl`, and strings in `options/locale/locale_en-US.json`
- [ ] T020 [US1] Run `make generate-swagger`, `make lint-go`, `make lint-templates`, and `go test` T012 plus `./services/secretbackend/`

**Checkpoint**: US1 independently functional (connections and policy; no workflow resolution yet)

---

## Phase 4: User Story 2 - Reference an external secret in a workflow (Priority: P1)

**Goal**: Jobs resolve granted references at job start into masked secrets, never persisted.

**Independent Test**: Run a job referencing a granted path: step sees the value, log masked, no DB/artifact trace; ungranted/traversal/unreachable cases fail before steps.

### Tests for User Story 2

- [ ] T021 [P] [US2] Unit tests `TestVault` (KV v1/v2 read, pinned version, error mapping without values) and `TestAWS` (GetSecretValue, version stage, JSON key extraction) in `services/secretbackend/vault_test.go` and `services/secretbackend/aws_test.go`
- [ ] T022 [P] [US2] Integration test `TestExternalSecretsTaskAssembly` (granted ref lands in task `Secrets` under the alias and `external-secrets` key absent from payload; ungranted/expanded-traversal path fails before any backend call; backend error fails naming the reference without value; feature off leaves behavior unchanged) in `tests/integration/actions_external_secrets_test.go`

### Implementation for User Story 2

- [ ] T023 [P] [US2] Implement static value read in `services/secretbackend/vault.go` (KV v1/v2, optional version, key extraction) and `services/secretbackend/aws.go` (GetSecretValue, version id/stage, key extraction), enforcing the size limit from T001
- [ ] T024 [US2] Implement `${{ }}` path expansion over `github`, `inputs`, `vars` then normalization, in `services/secretbackend/resolve.go`; the normalized path is what is authorized and sent (depends on T008)
- [ ] T025 [US2] Implement job-start resolution `Resolve(ctx, task/run, refs)` in `services/secretbackend/resolve.go`: authorize first, then read, return alias→value, record `secret_backend_resolution` rows and audit `resolve` events (no values), error naming reference and cause; skip entirely when feature off (depends on T007, T011, T023, T024)
- [ ] T026 [US2] Call the resolver from `buildRunnerTask` in `services/actions/task.go`, merge results into `Secrets` (overriding a stored secret of the same alias), strip the key from the payload, and on failure stop the task as failed with the message; resolve outside the pick transaction (depends on T003, T025)
- [ ] T027 [US2] Pass the calling run's repository and environment for reusable-workflow jobs (verify jobs are parsed per job so the caller's repo is used, FR-012) and cover with a case in T022

**Checkpoint**: US1 + US2 deliver the MVP: granted secrets flow into jobs

---

## Phase 5: User Story 3 - Untrusted triggers never get backend access (Priority: P1)

**Goal**: Fork and low-privilege runs never resolve or receive passthrough, with zero backend calls.

**Independent Test**: Fork PR (and maintainer-approved fork PR, and `pull_request_target`) referencing a granted path and passthrough: no value, no token, no backend call.

### Tests for User Story 3

- [ ] T028 [US3] Integration test `TestExternalSecretsForkRunExcluded` (fork, approved fork, `pull_request_target`, trigger user without write → job fails with clear message and the fake backend receives zero requests; trusted same-repo protected-branch run resolves) in `tests/integration/actions_external_secrets_test.go`
- [ ] T029 [P] [US3] Unit test for environment-restricted grants (ref must match `refs`, default protected branches; renamed/deleted environment ⇒ no match) in `services/secretbackend/policy_test.go`

### Implementation for User Story 3

- [ ] T030 [US3] Ensure `Resolve` calls the untrusted-run check before any lookup or HTTP and returns a clear "not available for this trigger" error for fork runs (reference present ⇒ job fails) in `services/secretbackend/resolve.go` and `services/secretbackend/policy.go` (depends on T025)
- [ ] T031 [US3] Implement environment + `refs` enforcement (default to the repository's protected branches) in `services/secretbackend/policy.go`; UI/API grant `refs` default handling in `services/secretbackend/manage.go`

**Checkpoint**: P1 stories complete

---

## Phase 6: User Story 4 - Rotation and revocation take effect promptly (Priority: P2)

**Goal**: Scoped in-memory cache with TTL, single-flight and immediate invalidation.

**Independent Test**: Resolve, rotate, wait past TTL, resolve ⇒ new value; edit/delete/disable/narrow ⇒ nothing served from cache; ungranted repo never served from cache.

### Tests for User Story 4

- [ ] T032 [P] [US4] `TestCache` in `services/secretbackend/cache_test.go`: TTL expiry, zero TTL disables, key scoping by repo/env/version/separator-variant paths, generation bump invalidates, 50 concurrent gets ⇒ 1 backend read (SC-007), pinned version stable

### Implementation for User Story 4

- [ ] T033 [US4] Implement the in-memory cache in `services/secretbackend/cache.go`: key `(connID, normalizedPath, key, version, repoID, envName)`, values AES-GCM sealed with a random per-process key, TTL from T001, single-flight, per-connection generation counter (research D6)
- [ ] T034 [US4] Wire the cache into `Resolve` in `services/secretbackend/resolve.go` so authorization always precedes lookup; never cache leased or passthrough values (depends on T033)
- [ ] T035 [US4] Bump the generation and drop leases on connection delete, disable, credential edit, grant narrowing and backend-reported revocation in `services/secretbackend/manage.go`; test in `services/secretbackend/policy_test.go` or `cache_test.go`
- [ ] T036 [US4] Extend `TestAPIOrgSecretBackend` in `tests/integration/api_org_secret_backend_test.go` to check that deleting a connection makes the next resolution fail

---

## Phase 7: User Story 5 - Leased and dynamic credentials (Priority: P2)

**Goal**: Per-job leases, renewed during the job, released on any terminal state and after restart.

**Independent Test**: Job with `lease: true`: lease created, renewed past 2/3 TTL, released on success, failure, cancel and timeout; orphan lease released by sweep.

### Tests for User Story 5

- [ ] T037 [P] [US5] `TestLease` in `services/secretbackend/lease_test.go` against `httptest` Vault: lease obtained per job and not shared, renewal at ~2/3 TTL, refusal stops renewal and flags the job, release on end, orphan sweep releases leases whose task is done/missing

### Implementation for User Story 5

- [ ] T038 [US5] Implement Vault lease read/renew/revoke (`sys/leases/*`) in `services/secretbackend/vault.go`
- [ ] T039 [US5] Implement lease bookkeeping, renewer goroutine and release in `services/secretbackend/lease.go` using `secret_backend_lease` rows (IDs only), plus `lease: true` handling (no caching) in `services/secretbackend/resolve.go` (depends on T007, T025, T038)
- [ ] T040 [US5] Release leases where tasks reach a terminal state (stop/cancel/complete/timeout) in `services/actions/task.go` and the task stop path, and start the renewer at pick (depends on T039)
- [ ] T041 [US5] Add the orphan lease sweep cron (`@every 1m`, SC-008) in `services/cron/tasks_actions.go`, also releasing leases when the feature is switched off (depends on T039)

---

## Phase 8: User Story 6 - Passthrough token (Priority: P3)

**Goal**: Opt-in, scoped, short-lived Vault child tokens for trusted jobs; never the connection credential.

**Independent Test**: Granted trusted job gets a token reading only granted paths; refused on fork runs and when connection has not opted in; revoked at job end.

### Tests for User Story 6

- [ ] T042 [P] [US6] `TestPassthrough` in `services/secretbackend/resolve_test.go`: refused when `allow_passthrough` is false and for untrusted runs, token created with the grant's `passthrough_policies` and short TTL, revoked at job end, connection credential never in the result

### Implementation for User Story 6

- [ ] T043 [US6] Implement child token creation (`auth/token/create`, grant `passthrough_policies`, short TTL) and revocation in `services/secretbackend/vault.go`; AWS returns "unsupported" (research D9)
- [ ] T044 [US6] Handle `passthrough: true` entries in `services/secretbackend/resolve.go` (reject `path`/`key` on such entries, require `data-model.md` `secret_backend.allow_passthrough` and the grant's `data-model.md` `secret_backend_grant.passthrough_policies`, apply untrusted-run and environment checks, audit `passthrough`), and revoke the token alongside lease release in `services/secretbackend/lease.go` (depends on T039, T043)

---

## Phase 9: User Story 7 - Audit and job summary (Priority: P3)

**Goal**: Attributable resolutions in the audit log, job summary and backend-side identity.

**Independent Test**: Two repos read through one connection: summaries and audit entries distinguish them; Vault `jwt` login carries repo/environment; no values anywhere.

### Tests for User Story 7

- [ ] T045 [P] [US7] Unit tests in `services/secretbackend/vault_test.go` (jwt login sends a per-job OIDC token with repo/environment claims) and `services/secretbackend/aws_test.go` (AssumeRole session name and tags carry repo/environment)

### Implementation for User Story 7

- [ ] T046 [P] [US7] Vault `jwt` auth using the per-job OIDC token from `services/actions/oidc.go` in `services/secretbackend/vault.go` (FR-016)
- [ ] T047 [P] [US7] AWS per-resolution `AssumeRole` with `RoleSessionName` and session tags for repo/environment in `services/secretbackend/aws.go` (FR-016)
- [ ] T048 [US7] Show the job's resolved references (connection, path, key, cache hit/miss, lease, passthrough; no values) from `secret_backend_resolution` in the run/job summary: handler in `routers/web/repo/actions/view.go`, template in `templates/repo/actions/`, strings in `options/locale/locale_en-US.json`, visible only to users who can view the run
- [ ] T049 [US7] Ensure audit events for resolution, passthrough, lease events and health-state changes carry actor, repo, environment, job, connection, path, key and cache status and never values, in `services/secretbackend/resolve.go`, `services/secretbackend/lease.go`, `services/secretbackend/health.go`; assert in `TestExternalSecretsTaskAssembly`

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T050 [P] Add a user-facing docs note for org owners and workflow authors (trust model for fork runs, environment limitation from research D3, backend-side attribution setup, multi-node cache limit) in the docs site repo notes under `docs/` only if the repo hosts them; otherwise ensure `custom/conf/app.example.ini` comments cover the settings
- [ ] T051 Verify SC-011 with the setting off: existing actions integration tests pass unchanged (`make test-sqlite#TestActions...` subset) and routes return 404
- [ ] T052 Run `make fmt`, `make lint-go`, `make lint-templates`, and `make generate-swagger` (no `make tidy`, there is no `go.mod` change); confirm no resolved value or credential appears in logs or audit metadata
- [ ] T053 Run the quickstart.md automated commands and the manual checklist where a local Vault dev server is available

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) blocks all stories
- US1 (3) and US2 (4) are both P1; US2 needs US1's manage service only for creating test fixtures (tests can seed models directly), so US2 can start after Phase 2
- US3 (5) builds on US2's `Resolve` (T025)
- US4 (6) builds on US2 `Resolve`; US5 (7) builds on US2 and US4's invalidation hooks; US6 (8) builds on US5's lease/release; US7 (9) builds on US2
- Polish (10) after all desired stories

### Within Each Story

Tests first (expect failure), models → services → handlers/templates; same-file tasks (`vault.go`, `aws.go`, `resolve.go`, `policy.go`, `manage.go`, `task.go`) run sequentially in ID order.

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T007, T008, T009, T010 after T005
- US1: T014 ‖ T015, T018 ‖ T019
- US2: T021 ‖ T022 ‖ T023
- US7: T046 ‖ T047
- Different stories can run in parallel by different developers once their dependencies above are met, minding the shared files

### Parallel Example: User Story 1

```text
Task: "Vault driver connectivity in services/secretbackend/vault.go"
Task: "AWS driver connectivity in services/secretbackend/aws.go"
Task: "Owner-only web handlers in routers/web/org/setting/secret_backends.go"
Task: "Templates in templates/org/settings/secret_backends*.tmpl"
```

## Implementation Strategy

### MVP First

1. Phases 1–2
2. US1 (connections + grants) and US2 (resolution) together form the usable core
3. US3 (fork exclusion) is P1 and MUST land before enabling the feature for anyone: do not ship US2 without it
4. Validate with quickstart.md, then add US4 → US5 → US6 → US7 incrementally

### Notes

- Never log, audit, or return values or credentials; tests should assert this
- Commit per task or logical group using Conventional Commits
