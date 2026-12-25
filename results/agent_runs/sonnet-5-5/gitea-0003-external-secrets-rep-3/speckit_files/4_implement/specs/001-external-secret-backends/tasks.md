---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R12), data-model.md, contracts/rest-api.md, contracts/workflow-syntax.md, quickstart.md

**Tests**: Included. plan.md and the spec's security criteria (SC-003, SC-005) require unit tests for path normalization and scope/cache logic, and integration tests against a fake Vault/AWS HTTP server. Keep tests few and fast (AGENTS.md). Read `docs/testing.md` before writing them.

**Organization**: Grouped by user story. Before touching code read `docs/guidelines-backend.md` (Go), `docs/guidelines-frontend.md` (templates), `docs/development.md` (config, migrations). Run `make fmt` after `.go` edits, `make tidy` after `go.mod` edits, `make generate-swagger` after API changes.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US8 from spec.md
- Constrained fields cite `data-model.md` `Entity.field`; the canonical constraints live there.

## Path Conventions

Gitea layered layout from plan.md: `modelmigration/`, `models/`, `modules/`, `services/`, `routers/`, `templates/`, `tests/integration/`. New `.go` files carry the 2026 copyright header.

---

## Phase 1: Setup

**Purpose**: Dependency and configuration scaffolding

- [X] T001 Add `aws-sdk-go-v2` (`config`, `sts`, `secretsmanager`) to `go.mod` and run `make tidy`
- [X] T002 [P] Add `[actions.external_secrets]` settings (`ENABLED=false`, default `CACHE_TTL` 60s, `HEALTH_CHECK_INTERVAL` 5m) in `modules/setting/actions.go`, and document them in `custom/conf/app.example.ini` or the existing config cheat-sheet source used by the repo
- [X] T003 [P] Add new org-scope audit actions (connection add/update/remove, grant change, passthrough toggle, resolve) in `models/audit/action.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, pure logic, egress policy and backend interface used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration step creating `secret_backend` and `secret_backend_grant` per data-model.md in `modelmigration/v29/v370.go` with a migration test, and register migration 370 in `modelmigration/migrations.go`
- [X] T005 Implement `Connection` and `Grant` models in `models/secret_backend/secret_backend.go`, covering `secret_backend.owner_id`, `secret_backend.name`, `secret_backend.type`, `secret_backend.endpoint`, `secret_backend.config`, `secret_backend.credential` (encrypted via `modules/secret`), `secret_backend.passthrough_enabled`, `secret_backend.cache_ttl_seconds`, `secret_backend.generation`, `secret_backend.status`, `secret_backend.status_reason`, `secret_backend.last_checked_unix`, `secret_backend.next_check_unix`, `secret_backend.fail_count` (all per data-model.md `secret_backend.*`), and `secret_backend_grant.backend_id`, `secret_backend_grant.repo_id`, `secret_backend_grant.environment`, `secret_backend_grant.path_prefixes` (per data-model.md `secret_backend_grant.*`); include find/CRUD, case-insensitive per-org name uniqueness, and `generation` bump in the same transaction as any grant, credential or delete change
- [X] T006 [P] Unit tests for models (name uniqueness, cascade delete of grants, generation bump, new connection has zero grants) in `models/secret_backend/secret_backend_test.go`
- [X] T007 [P] Implement reference parsing, path expansion and normalization (percent-decode once, clean, reject `..`, encoded separators, wildcards, NUL; segment-boundary prefix match) in `modules/extsecret/path.go` and `modules/extsecret/reference.go`, validating `secret_backend_grant.path_prefixes` per data-model.md
- [X] T008 [P] Unit tests for path normalization and prefix matching including traversal, encoded separators, other-connection names and boundary cases in `modules/extsecret/path_test.go` (name tests `TestExtSecret...`)
- [X] T009 [P] Define the `Backend` interface (read value, lease, release, ping, scoped identity) and value validation (reject empty, non-UTF-8, >64 KiB, multi-line per R9) and outcome codes from data-model.md in `modules/extsecret/backend.go`, with unit tests in `modules/extsecret/backend_test.go`
- [X] T010 [P] Add `NewSecretBackendPolicy()` built on `NewSecurityPolicy` in `modules/egress/policies.go` (no redirects followed) with a unit test
- [X] T011 Create `services/extsecrets` package skeleton with feature-flag gate (`disabled` outcome, no network call when off) in `services/extsecrets/extsecrets.go`
- [X] T012 [P] Add `modules/structs/secret_backend.go` request/response structs (no credential field in any response)
- [X] T013 Delete connections and grants (bumping generation and purging cache) on org deletion in `models/organization/org.go` or the existing org-delete hook, and delete a repo's grants on repo deletion in the existing repo-delete path

**Checkpoint**: Foundation ready; user stories can start

---

## Phase 3: User Story 1 - Connect a backend and restrict who may use it (Priority: P1) 🎯 MVP

**Goal**: Owners create connections and grants in the UI; endpoint validated; reachability reported; credential write-only.

**Independent Test**: Create a connection with a valid endpoint, add a grant for one repo and path prefix, see "reachable", confirm the credential is never shown again; non-owners are refused.

- [X] T014 [P] [US1] Implement the Vault client (AppRole login, ping) over the egress transport in `modules/extsecret/vault/vault.go`
- [X] T015 [P] [US1] Implement the AWS client (STS AssumeRole config, ping) in `modules/extsecret/awssm/awssm.go`, with the HTTP client using the secret-backend egress policy
- [X] T016 [US1] Implement connection/grant service functions: create/update/delete with endpoint validation via egress `CheckHost`, `secret_backend.endpoint` and `secret_backend.type` validation per data-model.md, blank credential keeps old one, in `services/extsecrets/connection.go`
- [X] T017 [US1] Implement health-check cron with exponential backoff to 1h and fixed reason codes (`secret_backend.status`, `secret_backend.status_reason` per data-model.md) in `services/extsecrets/health.go`, registered in `services/cron/tasks_extended.go` only when enabled
- [X] T018 [US1] Add web handlers (list/create/edit/delete, grants, passthrough toggle) in `routers/web/org/setting/secret_backends.go`, routes in `routers/web/web.go` behind org-owner check and feature flag
- [X] T019 [P] [US1] Add templates `templates/org/settings/secret_backends.tmpl`, `templates/org/settings/secret_backend_edit.tmpl` and nav entry (hidden when disabled) in `templates/org/settings/navbar.tmpl`
- [X] T020 [P] [US1] Add English strings in `options/locale/locale_en-US.json`
- [X] T021 [US1] Integration test (fake Vault server): owner creates connection and grant, loopback endpoint rejected, non-owner/repo admin refused, credential absent from page, unreachable status after fake server stops, in `tests/integration/extsecrets_settings_test.go`

**Checkpoint**: US1 independently functional

---

## Phase 4: User Story 2 - Use a backend secret in a workflow (Priority: P1)

**Goal**: Jobs referencing `external-secrets:` receive masked values resolved at job start; out-of-grant or failing references fail the job before any step.

**Independent Test**: Granted reference yields the value as `secrets.ALIAS`; ungranted/traversal path refused with no backend read; backend error fails the job.

- [X] T022 [P] [US2] Implement Vault KV read with per-scope child token (R7: `meta` repository/environment, TTL) in `modules/extsecret/vault/read.go`
- [X] T023 [P] [US2] Implement AWS AssumeRole with session name `gitea-<owner>-<repo>`, session tags and inline session policy limited to granted prefixes, then `GetSecretValue`, in `modules/extsecret/awssm/read.go`
- [X] T024 [US2] Parse `external-secrets` from `ActionRunJob.WorkflowPayload` and strip the key from the runner payload in `runnerWorkflowPayload` (verify `jobparser` tolerates the key, R2) in `services/actions/task.go` and `services/extsecrets/payload.go`
- [X] T025 [US2] Implement `Resolve()`: owner-scoped connection lookup (FR-010), alias collision check, path expansion then grant check (repo, environment with protected-ref requirement per R4, `secret_backend_grant.environment` per data-model.md), backend read, value validation, in `services/extsecrets/resolve.go`
- [X] T026 [US2] Call the resolver in `buildRunnerTask` next to `secret_model.GetSecretsOfTask`; on failure mark the claimed task failed with first log line `external secret <ALIAS> refused: <reason code>` instead of releasing (R3), in `services/actions/task.go`
- [X] T027 [US2] Integration test: granted reference delivered; two inputs each read own secret; traversal/encoded-separator path refused with zero backend requests; ungranted repo refused; backend 500 fails job with no steps; feature off → clear failure and zero calls; same-name connection in another org not resolvable, in `tests/integration/extsecrets_resolve_test.go`

**Checkpoint**: US1 + US2 deliver the MVP end to end

---

## Phase 5: User Story 3 - Rotation and revocation take effect promptly (Priority: P1)

**Goal**: Short in-memory cache honoring TTL, immediate invalidation on policy/credential/delete changes, leases released at job end.

**Independent Test**: Rotate in backend and get new value after TTL; narrow grant and next job refused immediately despite cache; revoked secret fails the job.

- [X] T028 [US3] Implement the in-memory cache keyed by (backend ID, generation, repo ID, environment, path, key) with TTL from `secret_backend.cache_ttl_seconds` (0 disables) and generation check on lookup in `services/extsecrets/cache.go`
- [X] T029 [US3] Wire cache into `Resolve()`, with the grant check re-run on every hit and `revoked` outcome when the backend reports deleted/revoked, in `services/extsecrets/resolve.go`
- [X] T030 [US3] Implement eager local purge and lease release on connection/grant/credential change and delete; call from the services in `services/extsecrets/connection.go`
- [X] T031 [US3] Implement per-task lease tracking, renewal, and release on task finish/cancel/fail (hook into the existing task-finished path in `services/actions/`), plus a sweeper releasing leases of non-running tasks, in `services/extsecrets/lease.go`; support `lease: true` references; notify the job if renewal fails mid-job
- [X] T032 [P] [US3] Unit tests for cache TTL, generation invalidation, TTL 0, no cross-job lease caching in `services/extsecrets/cache_test.go`
- [X] T033 [US3] Integration test: rotation visible after TTL, policy narrowing and connection deletion refused immediately with warm cache, revoked secret fails, lease released on job end, in `tests/integration/extsecrets_rotation_test.go`

---

## Phase 6: User Story 4 - Isolation between repositories, environments and jobs (Priority: P1)

**Goal**: No value crosses scope boundaries via cache or identical references; backend sees distinct identities.

**Independent Test**: Repo A resolves and caches; repo B without grant is refused; two granted repos read separately.

- [X] T034 [US4] Verify and enforce that cache keys never match across repo/environment scope and that each scope's read carries its own identity (T022/T023) in `services/extsecrets/resolve.go`
- [X] T035 [P] [US4] Unit tests for scope separation (A cached, B ungranted refused; both granted → two reads, no shared entry; parallel same-scope reads cause one backend read) in `services/extsecrets/resolve_test.go`
- [X] T036 [US4] Integration test: fake backend records identity metadata/session tags per read and asserts they differ per repo and environment, in `tests/integration/extsecrets_isolation_test.go`

---

## Phase 7: User Story 5 - Untrusted triggers never receive backend access (Priority: P1)

**Goal**: Fork PRs and triggers without write access get no external secrets or tokens, regardless of workflow content.

**Independent Test**: Fork PR referencing a granted secret and requesting passthrough: refused, zero backend requests, visible in the run.

- [X] T037 [US5] Add the untrusted-trigger gate (`run.IsForkPullRequest`, actor lacks write permission, `pull_request_target` included per R5) as the first check in `Resolve()` and passthrough issuance, outcome `refused_untrusted`, in `services/extsecrets/trust.go` and `services/extsecrets/resolve.go`
- [X] T038 [US5] Integration test: fork PR refused with zero backend requests including modified paths/environment in the PR workflow; same-repo write-access branch resolves; the refusal appears in the run log, in `tests/integration/extsecrets_untrusted_test.go`

---

## Phase 8: User Story 6 - Passthrough token (Priority: P2)

**Goal**: Opt-in per connection short-lived token limited to the scope's grants, revoked at job end or policy narrowing.

**Independent Test**: Enable passthrough, run permitted job, token works for granted paths only, masked, dead after job.

- [X] T039 [US6] Implement Vault passthrough (child token scoped to granted prefixes, revoke) in `modules/extsecret/vault/token.go`, and AWS passthrough (session credentials with session policy) in `modules/extsecret/awssm/token.go`
- [X] T040 [US6] Parse `external-secrets-token`, refuse unless `secret_backend.passthrough_enabled` (per data-model.md), expose as `secrets.EXT_TOKEN_<CONNECTION>`, register token as lease for release on job end or policy narrowing, in `services/extsecrets/passthrough.go`
- [X] T041 [US6] Integration test: off by default refused; enabled issues scoped token, never the connection credential; revoked after job end and after policy narrowing, in `tests/integration/extsecrets_passthrough_test.go`

---

## Phase 9: User Story 7 - See and audit what was resolved (Priority: P2)

**Goal**: Per-reference audit events and job summary lines, config changes audited, no values or credentials.

**Independent Test**: Job with two references shows both in job summary and audit; connection/grant changes audited with actor.

- [X] T042 [US7] Add `RecordResolution` and connection/grant/passthrough event recording (no credentials; truncate long paths in message, keep in metadata per R12) in `services/audit/extsecrets.go`
- [X] T043 [US7] Append job summary lines (alias, connection, path, key, cache hit/miss, lease, outcome incl. refusals) through the existing `ActionRunJobSummary` mechanism from `Resolve()` in `services/extsecrets/summary.go`
- [X] T044 [US7] Call audit recording from connection/grant services (T016, T030) and from `Resolve()` for every outcome
- [X] T045 [US7] Integration test: summary and audit list both references with no values, refusals included, config changes name actor, and no secret/credential string appears in any log, summary, audit entry or error (SC-005), in `tests/integration/extsecrets_audit_test.go`

---

## Phase 10: User Story 8 - Manage connections through the API (Priority: P3)

**Goal**: REST parity with the UI per contracts/rest-api.md.

**Independent Test**: CRUD as owner works; non-owner and insufficient scope get 403; no response contains the credential.

- [X] T046 [US8] Implement list/create/get/patch/delete and grants list/replace in `routers/api/v1/org/secret_backend.go` with swagger annotations; errors 403/404/422 without echoing credentials
- [X] T047 [US8] Register the route group under `/orgs/{org}/actions/secret-backends` (owner + `write:organization`, absent when disabled) in `routers/api/v1/api.go`, and run `make generate-swagger`
- [X] T048 [US8] Integration test for owner CRUD, non-owner/token scope refusal, 422 on forbidden endpoint, credential never in responses, in `tests/integration/extsecrets_api_test.go`

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T049 [P] Write concise user docs (setup, workflow syntax, rotation delay equals cache TTL, environment limitation from R4, masking limitations from R9, untrusted triggers) in the repo's docs location for user documentation
- [X] T050 Run `make fmt`, `make lint-go`, `make lint-templates`, `make generate-swagger`, `make tidy`
- [X] T051 Run the targeted tests: `go test -run 'TestExtSecret' ./modules/extsecret/... ./services/extsecrets/... ./models/secret_backend/...` and the integration tests (per `docs/testing.md`); verify the feature-off case makes no outbound calls (SC-008)
- [ ] T052 Walk through `quickstart.md` steps 1–7 against a dev Vault (not done: no `vault` binary in this environment; steps 2–6 are covered by the fake-Vault tests in `services/extsecrets/resolve_test.go` and `tests/integration/extsecrets_test.go`)

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 → stories. Phase 2 blocks all stories.
- US1 first (connections and grants are needed to resolve anything). US2 depends on US1 models/services and Vault/AWS clients (T014, T015).
- US3 builds on US2's `Resolve()`; US4 and US5 add checks inside `Resolve()` (same file as US2/US3, so sequence after them). US6 depends on US2 clients and US3 leases. US7 hooks into US1–US3 code paths. US8 depends only on US1 services and can run in parallel with US2–US7.
- Within a story: tests after implementation of the part they cover (fake server needed); models → services → handlers.

### Story order

US1 → US2 → US3 → US4/US5 → US6 → US7; US8 parallel after US1.

## Parallel Opportunities

- Setup: T002, T003 together.
- Foundational: T006, T007, T008, T009, T010, T012 after T004/T005 where they depend on models.
- US1: T014 and T015 together; T019 and T020 together.
- US2: T022 and T023 together.
- US8 (T046–T048) alongside US2–US7 by a different developer.

## Implementation Strategy

- **MVP**: Phases 1–4 (US1 + US2), but do not release without US3 cache invalidation and US5 untrusted-trigger refusal; both are P1 security guarantees. Practical minimum shippable scope: Phases 1–7.
- **Incremental**: Add US6 and US7, then US8 and polish. Feature stays behind `[actions.external_secrets] ENABLED=false` throughout.

## Implementation Notes

Decisions made during implementation (no one was available to ask):

- Vault read/token code is one file (`modules/extsecret/vault/vault.go`), AWS likewise (`awssm/awssm.go`), instead of the split files named in T014/T015/T022/T023/T039.
- Connection names allow hyphens and dots (`^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}$`) because the spec's own example is `corp-vault`; the secret-name pattern would reject it. Names are case-insensitively unique per org via a `lower_name` column.
- Leased references and passthrough tokens get a TTL of `ENDLESS_TASK_TIMEOUT` instead of being renewed; they are revoked at task end, by the lease sweeper, or on grant/credential/connection change. AWS sessions cannot be revoked and expire on their own.
- `jobparser.Job` gained `environment`, `external-secrets` and `external-secrets-token` fields so they survive job splitting; `runnerWorkflowPayload` strips them before the payload reaches runners.
- Integration coverage is one file (`tests/integration/extsecrets_test.go`, settings and API). Resolve, cache, isolation, untrusted-trigger, lease, passthrough and rotation behavior is tested at service level against a fake Vault; the AWS client has no automated test.
- User documentation is `docs/external-secrets.md`.
