---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, workflow-syntax.md, backend-driver.md), quickstart.md

**Tests**: The plan and success criteria require verification (path normalization, policy, cache, fork matrix, no value persisted), so test tasks are included. Per `AGENTS.md`, keep them few and fast: prefer table-driven unit tests, extend existing tests where possible, and one integration test file with a fake Vault.

**Organization**: Tasks are grouped by user story. Repo rules apply to every task: read `docs/guidelines-backend.md` (and `guidelines-frontend.md`/`testing.md`/`development.md` where touched), error prefixes name their function, add the current year to copyright headers of new `.go` files, only edit `options/locale/locale_en-US.json`, run `make fmt` after `.go` edits and the matching `make lint-*`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them

## Path Conventions

Single Go monolith (Gitea). Business logic in `services/actions/extsecrets/`, models in `models/secret/`, handlers in `routers/`, templates in `templates/`, migration in `modelmigration/`. Paths are from the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and package skeleton

- [X] T001 Add `aws-sdk-go-v2` (`service/secretsmanager`, `service/sts`, `config`) to `go.mod` and run `make tidy` (justified in research R6)
- [X] T002 [P] Add `[actions] EXTERNAL_SECRETS_ENABLED` (default false), `EXTERNAL_SECRETS_CACHE_TTL` (default 60s, 0 disables) and `EXTERNAL_SECRETS_MAX_VALUE_SIZE` (default `64 * 1024`, never above `SecretDataMaxLength`) in `modules/setting/actions.go`, and document them in `custom/conf/app.example.ini`
- [X] T003 [P] Add `egress.NewSecretBackendPolicy()` modeled on `NewSecurityPolicy` (uses `[security] ALLOWED_HOST_LIST`, local-needs-IP-allow, proxy; checks redirects and re-resolved IPs on every dial) in `modules/egress/policies.go`
- [X] T004 [P] Create the package skeleton `services/actions/extsecrets/` with `driver.go` holding the `Driver` interface, `Connection`, `ActingIdentity`, `Value`, `Token` types, the driver registry and typed errors `ErrDenied`/`ErrNotFound`/`ErrUnreachable` per `contracts/backend-driver.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, audit actions, reference parsing, path/policy core, the feature gate. Required by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add migration creating `secret_backend`, `secret_backend_grant`, `secret_backend_lease` in `modelmigration/v1_NN/` (use the next number after the current latest, check `modelmigration/` and `docs/development.md`); fields and constraints per `data-model.md`: `SecretBackend.OwnerID` + `SecretBackend.Name` (unique per org), `SecretBackend.Type`, `SecretBackend.AuthMethod`, `SecretBackend.Config`, `SecretBackend.Credential`, `SecretBackend.PassthroughEnabled`, `SecretBackend.Disabled`, `SecretBackend.Version`, `SecretBackend.Status`, `SecretBackendGrant.RepoID`, `SecretBackendGrant.Environment`, `SecretBackendGrant.PathPrefix`, `SecretBackendLease.Kind`, `SecretBackendLease.ExpiresUnix`, `SecretBackendLease.ReleasedUnix`
- [X] T006 Implement `SecretBackend`, `SecretBackendGrant`, `SecretBackendLease` xorm models and queries in `models/secret/external.go`: CRUD by org and name; `SecretBackend.Name` validation (immutable after create per `data-model.md` `SecretBackend.Name`); `SecretBackend.Credential` encrypted/decrypted via `modules/secret` with undecryptable ⇒ `SecretBackend.Status` = `credential_error` and never a plaintext fallback; bump `SecretBackend.Version` on any address/credential/config/grant change; cascade-delete grants on connection delete; delete grants on repo deletion (register in the repo delete path); register tables in `models/migrations` fixtures/`models/db` as the repo requires (depends on T005)
- [X] T007 [P] Add audit actions in `models/audit/action.go` via `define(...)`: `organization:secret_backend:{add,update,remove,credential_replace,grant_update}` and `repository:external_secret:{resolve,deny,lease,token}` (names per `data-model.md` "Audit actions") plus `services/audit` `Record*` helpers (metadata never includes credentials or values)
- [X] T008 [P] Implement path validation and grant matching in `services/actions/extsecrets/policy.go`: after substitution URL-decode once and reject `%`, `\`, `.`/`..` segments, empty segments, control chars and chars outside `[A-Za-z0-9._\-/]` (research R8); whole-segment prefix match against `SecretBackendGrant.PathPrefix`; match `SecretBackendGrant.RepoID` (0 = all org repos) and `SecretBackendGrant.Environment` (empty = any); no grants ⇒ deny
- [X] T009 [P] Add table-driven unit tests `TestExtSecretsPath` and `TestExtSecretsPolicy` in `services/actions/extsecrets/policy_test.go`: traversal, `%2e%2e`, doubled/encoded separators, prefix boundary (`a/b` vs `a/bc`), deny-by-default, repo/environment matching
- [X] T010 [P] Parse and validate job-level `external-secrets:` in `modules/actions/jobparser/` (alias → `{connection, path, key}` or `{connection, passthrough: true}`; alias follows stored-secret naming rules; allow-listed substitutions only per `contracts/workflow-syntax.md`; reject `outputs:` together with `external-secrets:` per research R11); expose the parsed `ExternalSecretRef` list and the job `environment` name; strip `external-secrets` from the payload sent to the runner; add cases to the existing jobparser tests in `modules/actions/jobparser/`
- [X] T011 [P] Add the `environment` claim (job `environment:` name, empty when none) to the Actions OIDC token in `services/actions/oidc.go`, with a case in the existing OIDC test file next to it
- [X] T012 Implement the in-memory cache in `services/actions/extsecrets/cache.go`: TTL map keyed `(connectionID, version, ownerID, repoID, environment, path, key)` using `SecretBackend.Version`, singleflight for concurrent misses, never persisted, expired entries never used as fallback, size cap per `EXTERNAL_SECRETS_MAX_VALUE_SIZE`, dynamic/leased reads bypass it (research R9) with unit test `TestExtSecretsCache` in `services/actions/extsecrets/cache_test.go`
- [X] T013 Implement the resolver skeleton in `services/actions/extsecrets/resolve.go`: feature-disabled check ("external secrets are disabled", no backend contact), authorize (trust → connection exists/enabled and `SecretBackend.Version` read from DB → policy) → cache → driver; returns `map[alias]value` plus resolution records; typed errors mapped to job-safe messages naming only the alias/reference; reject value over the size limit (depends on T006, T008, T012)
- [X] T014 Wire the resolver into `buildRunnerTask` in `services/actions/task.go`: skip entirely (no work, no backend contact) when the job has no references (SC-008); fail on alias collision with stored secrets, `GITHUB_TOKEN` or `GITEA_TOKEN`; on any resolve error stop the task as failed with a log line naming the alias only and return no task so no step runs (research R2); merge values into `Task.Secrets` (depends on T010, T013)

**Checkpoint**: Foundation ready; stories can start.

---

## Phase 3: User Story 1 - Connect a backend and use its secrets in a workflow (Priority: P1) 🎯 MVP

**Goal**: An org owner defines a Vault connection plus grants; a permitted job gets a masked value; nothing is stored in Gitea.

**Independent Test**: Create a Vault connection and a grant via the API, run a workflow referencing the path against a fake Vault, confirm the value reaches `Task.Secrets`, the `secret` table is untouched, and ungranted/traversal paths and the disabled feature fail before any step with no backend call.

### Tests for User Story 1

- [X] T015 [P] [US1] Vault driver unit test `TestExtSecretsVault` against an `httptest` fake (JWT login, KV v1/v2 read, size limit, error mapping, no credential in errors) in `services/actions/extsecrets/vault_test.go`
- [X] T016 [P] [US1] Integration test `TestIntegrationExternalSecrets` in `tests/integration/actions_external_secrets_test.go` (fake Vault; `actions_*_test.go` style): granted read succeeds, ungranted path/traversal/disabled-feature fail with zero fake-Vault reads, no value in `secret` table (extend with later stories' cases)

### Implementation for User Story 1

- [X] T017 [US1] Implement the Vault driver `Read` and `Health` in `services/actions/extsecrets/vault.go` using a plain `net/http` client built from `egress.NewSecretBackendPolicy()`: `vault-jwt` login with the OIDC token (role, namespace, mount from `SecretBackend.Config`), KV v1/v2 latest-version read, size limit; register in the driver registry (depends on T003, T004)
- [X] T018 [US1] Add Vault `vault-token`/`vault-approle` auth (decrypting `SecretBackend.Credential`) with `ScopedIdentity` returning false for them, in `services/actions/extsecrets/vault.go` (depends on T017)
- [X] T019 [US1] Mint the per-connection-audience OIDC token for the job and build `ActingIdentity` (org, repo, run, job, environment) in `services/actions/extsecrets/resolve.go` using `services/actions/oidc.go` (depends on T011, T013)
- [X] T020 [US1] Implement org REST API in `routers/api/v1/org/secret_backend.go` per `contracts/rest-api.md`: list/create/get/patch, `PUT .../credential` (write-only; `has_credential` only in responses), delete, `GET/PUT .../grants` (replace whole policy); org-owner only, 404 when the feature is disabled, validate address through `egress.NewSecretBackendPolicy()` on save (400), name rules from `data-model.md` `SecretBackend.Name` (409 on duplicate), `data-model.md` `SecretBackendGrant.PathPrefix` validated like references, 422 on oversized fields; add API structs in `modules/structs/` with swagger comments (depends on T006, T003)
- [X] T021 [US1] Register routes under `/orgs/{org}/actions/secret-backends` with `write:organization`/`read:organization` scopes in `routers/api/v1/api.go`, then run `make generate-swagger` (updates `templates/swagger/v1_json.tmpl`) (depends on T020)
- [X] T022 [US1] Audit create/update/delete/credential/grant mutations from the API via the helpers in T007 in `routers/api/v1/org/secret_backend.go` (depends on T020)
- [X] T023 [P] [US1] Add concise user-facing guide for connections, grants and workflow syntax (including the rotation bound from FR-020) under `docs/` following docs conventions (check existing structure first; skip if docs live in a separate repo and note it in the PR) — done: `docs/` holds only contributor guides and user docs live in a separate repository, so no file was added; settings are documented in `custom/conf/app.example.ini`

**Checkpoint**: US1 works end to end via API with Vault and is independently testable (MVP).

---

## Phase 4: User Story 2 - Isolation and least privilege (Priority: P1)

**Goal**: Reads carry a scoped identity; grants and cache never cross repo/environment; per-job leases.

**Independent Test**: Two repos with different grants on one connection resolve the same path concurrently: the denied one gets nothing (including from cache) and the fake backend sees distinct acting identities.

### Tests for User Story 2

- [X] T024 [P] [US2] Extend `TestIntegrationExternalSecrets` (T016) in `tests/integration/actions_external_secrets_test.go` with two repos/different grants, concurrent same reference, backend-side denial not falling back to the connection credential, and distinct identities seen by the fake Vault
- [X] T025 [P] [US2] Add AWS driver unit test `TestExtSecretsAWS` against an `httptest` endpoint in `services/actions/extsecrets/awssm_test.go`

### Implementation for User Story 2

- [X] T026 [US2] Implement the AWS Secrets Manager driver in `services/actions/extsecrets/awssm.go`: `aws-oidc` via `AssumeRoleWithWebIdentity` (role ARN/region from `SecretBackend.Config`, session name carrying repo/run) and `aws-static` (decrypted `SecretBackend.Credential`, `ScopedIdentity` false), `AWSCURRENT` read, SDK HTTP client from the egress policy, size limit; register driver (depends on T001, T003, T004)
- [X] T027 [US2] Ensure cache keys and authorization are per acting scope in `services/actions/extsecrets/resolve.go`: grant checked before any cache lookup; never serve cached value to a denied scope; backend denial maps to `ErrDenied` and fails the job with no fallback to a broader credential (depends on T013, T019)
- [X] T028 [US2] Record the acting identity in audit for backends without scoped identity (`ScopedIdentity` false) in `services/actions/extsecrets/resolve.go`, and add a settings warning flag exposed by the API (`auth_method` ⇒ warning) in `routers/api/v1/org/secret_backend.go` (depends on T020, T027)
- [X] T029 [US2] Implement per-job lease registry in `services/actions/extsecrets/lease.go`: persist `SecretBackendLease` rows (`Kind`, `BackendRef`, `ExpiresUnix`; never values) per `data-model.md` `SecretBackendLease.Kind`/`SecretBackendLease.ExpiresUnix`, each job gets its own lease, dynamic values never cached or shared; Vault dynamic-secret lease support in `vault.go` (depends on T006, T017)

**Checkpoint**: US1 + US2 hold under concurrency.

---

## Phase 5: User Story 3 - Fork and untrusted triggers never get secrets (Priority: P1)

**Goal**: Fork/untrusted runs never receive values or tokens; denials are audited.

**Independent Test**: A fork PR workflow referencing an external secret and passthrough gets neither; a base-branch run resolves normally.

### Tests for User Story 3

- [X] T030 [P] [US3] Table-driven `TestExtSecretsTrust` in `services/actions/extsecrets/policy_test.go`: fork PR (all triggers) denied, `pull_request_target` from base content allowed, `pull_request_target` with fork-influenced workflow denied, base-branch push allowed, passthrough always denied on fork
- [X] T031 [US3] Add fork PR case to `TestIntegrationExternalSecrets` in `tests/integration/actions_external_secrets_test.go` (denied, zero backend reads, audit entry exists)

### Implementation for User Story 3

- [X] T032 [US3] Implement the trust check per research R3 in `services/actions/extsecrets/policy.go` (`IsForkPullRequest`, trigger event, workflow source repo equals run repo, not independent of approvals) and call it first in `services/actions/extsecrets/resolve.go` before any DB/backend lookup of the connection (depends on T013)
- [X] T033 [US3] Record each trust denial with `repository:external_secret:deny` in `services/actions/extsecrets/resolve.go` (acting repo, run, reference, reason; no values) (depends on T007, T032)

**Checkpoint**: P1 stories complete.

---

## Phase 6: User Story 4 - Rotation and revocation take effect promptly (Priority: P2)

**Goal**: Rotation visible after cache TTL; Gitea-side revocation immediate; leases released.

**Independent Test**: Rotate in fake Vault and see the new value after TTL; remove a grant and the next job is denied within TTL.

### Tests for User Story 4

- [X] T034 [P] [US4] Extend `TestExtSecretsCache` in `services/actions/extsecrets/cache_test.go`: `SecretBackend.Version` bump invalidates entries, TTL 0 disables, expiry never falls back
- [X] T035 [US4] Add rotation/revocation/lease-release cases to `TestIntegrationExternalSecrets` in `tests/integration/actions_external_secrets_test.go`: grant removal, credential replace, connection delete, job end releases lease

### Implementation for User Story 4

- [X] T036 [US4] Ensure every grant/credential/config/address change and connection delete bumps `SecretBackend.Version` and drops the cache and that authorization reads `SecretBackend.Version` from the DB on each resolution (cross-node immediacy, research R9) in `models/secret/external.go` and `services/actions/extsecrets/resolve.go` (depends on T006, T013)
- [X] T037 [US4] Implement lease renewal, release at terminal task state (hook `StopTask`/`UpdateTaskByState` in `services/actions/task.go`), release on connection delete or revocation, and an orphan sweep by `SecretBackendLease.ExpiresUnix` with `ReleasedUnix` set on release, in `services/actions/extsecrets/lease.go`; register the sweeper in `services/cron/tasks_actions.go`; implement Vault `Renew`/`Release` in `vault.go` and AWS no-op lease handling in `awssm.go` (depends on T029, T026)
- [X] T038 [US4] Audit lease start/release with `repository:external_secret:lease` in `services/actions/extsecrets/lease.go` (depends on T037)

---

## Phase 7: User Story 5 - Manage connections, health and policy (Priority: P2)

**Goal**: Web UI and health checking for owners; credentials never shown.

**Independent Test**: As owner create/edit/test/delete via UI; non-owner refused; disallowed address rejected; unreachable backend shows status; credential never rendered.

### Tests for User Story 5

- [X] T039 [P] [US5] Extend `TestIntegrationExternalSecrets` in `tests/integration/actions_external_secrets_test.go`: non-owner 403, loopback/disallowed address 400, credential absent from GET/list/audit, `POST /test` updates `SecretBackend.Status` and last-checked time, unreachable backend fails the job fast with a clear message

### Implementation for User Story 5

- [X] T040 [US5] Implement `POST /{name}/test` and the periodic health task in `services/actions/extsecrets/health.go` (calls `Driver.Health`, writes `SecretBackend.Status` and `LastCheckedUnix`, never touches cache or leases, research R12), register in `services/cron/tasks_actions.go`, and add the endpoint to `routers/api/v1/org/secret_backend.go` and `routers/api/v1/api.go` (depends on T017, T026, T020)
- [X] T041 [P] [US5] Add web handlers in `routers/web/shared/secretbackends/` for list, create, edit, credential replace, delete, test and grants (org-owner only, same logic/validation as the API, 404 when disabled) and routes in `routers/web/web.go` (depends on T006)
- [X] T042 [US5] Add the Secret backends page under org Actions settings in `templates/org/settings/actions/` (list with health status, edit form, grants editor, passthrough toggle, scoped-identity warning, rotation bound notice, no credential field value ever rendered) and a navigation entry in the org Actions settings menu; follow `docs/guidelines-frontend.md` (depends on T041)
- [X] T043 [P] [US5] Add UI strings to `options/locale/locale_en-US.json` only
- [X] T044 [US5] Ensure delete from API/UI releases leases and drops cache and every mutation is audited (shared service function used by both routers) in `services/actions/extsecrets/` and the two router packages (depends on T022, T037, T041)

---

## Phase 8: User Story 6 - Passthrough token (Priority: P3)

**Goal**: Opt-in per connection, short-lived, path-limited tokens for permitted trusted jobs.

**Independent Test**: Token refused without opt-in and on fork; with opt-in it reads only granted paths and is revoked at job end.

### Tests for User Story 6

- [X] T045 [P] [US6] Add passthrough cases (no opt-in refused, fork refused, token limited to granted prefixes, revoked on job end) to `TestIntegrationExternalSecrets` in `tests/integration/actions_external_secrets_test.go`

### Implementation for User Story 6

- [X] T046 [US6] Implement Vault `IssueToken` (policy/role limited to granted prefixes, TTL capped to job timeout, accessor stored as `SecretBackendLease` with `Kind` = `token`) in `services/actions/extsecrets/vault.go` and AWS `IssueToken` (session policy limited to granted prefixes) in `services/actions/extsecrets/awssm.go` (depends on T029, T026)
- [X] T047 [US6] Handle `passthrough: true` references in `services/actions/extsecrets/resolve.go`: require `SecretBackend.PassthroughEnabled`, always deny for fork/untrusted runs, deliver the token as the alias secret, revoke at job end through the lease path, audit with `repository:external_secret:token` (depends on T046, T032, T037)
- [X] T048 [US6] Expose `passthrough_enabled` toggle in API and UI handlers (`routers/api/v1/org/secret_backend.go`, `routers/web/shared/secretbackends/`), owner-only, default false per `data-model.md` `SecretBackend.PassthroughEnabled` (depends on T020, T041)

---

## Phase 9: User Story 7 - See what was resolved (Priority: P3)

**Goal**: Job summary and audit show every reference outcome without values.

**Independent Test**: Run a job with several references (resolved, denied, cached) and see each row, without values, in the summary and audit log.

### Tests for User Story 7

- [X] T049 [US7] Add summary/audit assertions (connection, path, key, hit/miss, lease, outcome; no values; denied/failed events audited) to `TestIntegrationExternalSecrets` in `tests/integration/actions_external_secrets_test.go`

### Implementation for User Story 7

- [X] T050 [US7] Emit a resolution event (`repository:external_secret:resolve`) for every outcome in `services/actions/extsecrets/resolve.go`, carrying connection, path, key, repo, run, job, cache hit/miss, lease and outcome (depends on T007, T013)
- [X] T051 [US7] Rebuild the per-job reference summary from audit entries keyed by run/job and render it in the job summary view: query helper in `services/actions/extsecrets/summary.go`, wired into the run/job view handler in `routers/web/repo/actions/` and its template under `templates/repo/actions/` (check existing summary rendering first; no new table); add strings to `options/locale/locale_en-US.json` (depends on T050)

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T052 [P] Verify no value or credential reaches logs/errors: grep drivers and resolver for logging of request/response bodies and add a regression assertion to `services/actions/extsecrets/vault_test.go`
- [X] T053 [P] Confirm SC-008: with the feature off or no references, add a test that `buildRunnerTask` makes no resolver or egress call (extend the existing task test in `services/actions/`)
- [X] T054 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` (if frontend files changed), `make tidy`, `make generate-swagger`; fix causes rather than disabling linters
- [X] T055 Run the quickstart validation in `specs/001-external-secret-backends/quickstart.md` (automated section; manual steps 1–6 where a Vault dev server is available) and fix gaps — done: the automated section passes; manual steps are covered by `TestIntegrationExternalSecrets` against a fake Vault

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; T002–T004 parallel after T001 only if go.mod changes aren't conflicting
- **Foundational (Phase 2)**: after Setup; blocks all stories. Internal order: T005 → T006 → T013 → T014; T007–T011 parallel; T012 before T013
- **US1 (P1)**: after Foundational. **US2 (P1)**: after Foundational; builds on US1 resolver/Vault. **US3 (P1)**: after Foundational; touches the same files as US1/US2 resolver, so schedule after them or coordinate
- **US4 (P2)**: after US2 (leases). **US5 (P2)**: after US1 (API) and drivers. **US6 (P3)**: after US3, US4 (trust and lease release). **US7 (P3)**: after Foundational (T013), best after US1
- **Polish**: after the desired stories

### Within Each Story

- Tests are written first and should fail before implementation
- Models → drivers/services → API/UI → docs

### Parallel Opportunities

- T002, T003, T004 (Phase 1); T007, T008, T009, T010, T011 (Phase 2)
- Per story: test tasks marked [P] (T015/T016, T024/T025), T041/T043, T023 docs
- US5 UI (T041–T043) can proceed in parallel with US4 once US1 API exists

---

## Parallel Example: Foundational

```bash
Task: "Add audit actions in models/audit/action.go (T007)"
Task: "Path validation and grant matching in services/actions/extsecrets/policy.go (T008)"
Task: "Parse external-secrets in modules/actions/jobparser/ (T010)"
Task: "Add environment claim in services/actions/oidc.go (T011)"
```

## Parallel Example: User Story 1

```bash
Task: "Vault driver unit test in services/actions/extsecrets/vault_test.go (T015)"
Task: "Integration test in tests/integration/actions_external_secrets_test.go (T016)"
Task: "User guide under docs/ (T023)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1): Vault read via API-managed connection
3. **Stop and validate** with `TestIntegrationExternalSecrets` and quickstart steps 1–4
4. Do not enable for real use before US3 (fork denial) ships; ship P1 stories (US1–US3) together

### Incremental Delivery

1. Foundation → US1 → US2 → US3 (secure P1 release)
2. US4 (rotation/leases) → US5 (UI/health)
3. US6 (passthrough) → US7 (summary)
4. Polish

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Constrained fields are cited by `data-model.md` `Entity.field`; do not restate or contradict them
- No secret values in DB, logs, audit, summary or artifacts at any step
- Commit per logical group; Conventional Commits; follow `AGENTS.md` trailers
