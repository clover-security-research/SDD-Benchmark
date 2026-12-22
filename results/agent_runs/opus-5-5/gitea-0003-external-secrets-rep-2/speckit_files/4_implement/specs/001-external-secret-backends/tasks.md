---

description: "Task list for External Secret Backends for Actions"
---

# Tasks: External Secret Backends for Actions

**Input**: Design documents from `specs/001-external-secret-backends/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's Testing section and [quickstart.md](quickstart.md) §1 name the unit tests, integration tests, and migration test, and `AGENTS.md` asks for the fewest, fastest tests covering each behavior. Integration scenarios are added as rows of one table-driven test per file, not as separate files.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Paths are relative to the repository root (Gitea monolith).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US7 from spec.md)

Before writing code, read the `docs/` guides `AGENTS.md` requires: `guidelines-backend.md`, `guidelines-frontend.md` (templates), `testing.md`, `development.md` (config and migrations).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, dependency, and package skeleton

- [X] T001 Add `EXTERNAL_SECRETS` (bool, default false), `EXTERNAL_SECRETS_TIMEOUT` (duration, default 4s), and `EXTERNAL_SECRETS_MAX_CONCURRENT_REQUESTS` (int, default 8) to the `Actions` settings struct and loader in modules/setting/actions.go, per contracts/configuration-and-identity.md
- [X] T002 [P] Document the three options and the two cron sections (`check_external_secret_backends`, `revoke_external_secret_sessions`) in custom/conf/app.example.ini, using the wording from contracts/configuration-and-identity.md
- [X] T003 [P] Add `github.com/aws/aws-sdk-go-v2` with `service/sts` and `service/secretsmanager` to go.mod, then run `make tidy` (research.md R5)
- [X] T004 [P] Create the `services/externalsecret` package with a copyright header for the current year in services/externalsecret/backend.go, defining the `Backend` interface (login, read, renew, revoke, lookup-self, health), the fixed error categories (`refused_policy`, `refused_backend`, `unavailable`, `disabled`, `invalid`, `error`), and the per-connection semaphore sized by `EXTERNAL_SECRETS_MAX_CONCURRENT_REQUESTS` (research.md R12). The package must never import `services/actions`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, workflow parsing, job identity, and the path and grant logic that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T005 [P] Create `ActionSecretBackend` with its typed `Config` JSON structs (Vault and AWS) and lookups by owner and name in models/actions/secret_backend.go, implementing data-model.md `ActionSecretBackend.OwnerID`, `ActionSecretBackend.Name` (stored lower-cased, unique per org), `ActionSecretBackend.Type`, `ActionSecretBackend.Endpoint`, `ActionSecretBackend.Audience` (including the default helper), `ActionSecretBackend.Config`, `ActionSecretBackend.AllowPassthrough`, `ActionSecretBackend.IsDisabled`, `ActionSecretBackend.HealthStatus`, `ActionSecretBackend.HealthReason`, and `ActionSecretBackend.HealthChecked`
- [X] T006 [P] Create `ActionSecretBackendGrant` with list-by-connection and delete-by-connection helpers in models/actions/secret_backend_grant.go, implementing data-model.md `ActionSecretBackendGrant.ConnectionID`, `ActionSecretBackendGrant.OwnerID`, `ActionSecretBackendGrant.RepoScope`, `ActionSecretBackendGrant.RepoIDs`, `ActionSecretBackendGrant.RefCondition`, `ActionSecretBackendGrant.RefPatterns`, `ActionSecretBackendGrant.Environments`, `ActionSecretBackendGrant.PathPatterns`, `ActionSecretBackendGrant.Keys`, and `ActionSecretBackendGrant.AllowPullRequestTarget` as JSON `TEXT` columns where the data model says so
- [X] T007 [P] Create `ActionExternalSecretSession` with create, find-due-for-renewal, find-revoke-requested, mark-revoke-by-task, mark-revoke-by-connection, and delete helpers in models/actions/external_secret_session.go, implementing data-model.md `ActionExternalSecretSession.TaskID`, `ActionExternalSecretSession.ConnectionID`, `ActionExternalSecretSession.Backend`, `ActionExternalSecretSession.EncryptedToken` (encrypted with `setting.SecretKey` via `modules/secret`, never logged or returned), `ActionExternalSecretSession.LeaseIDs`, `ActionExternalSecretSession.ExpiresUnix`, `ActionExternalSecretSession.NextRenewUnix`, `ActionExternalSecretSession.RevokeRequested`, and `ActionExternalSecretSession.RevokeAttempts`
- [X] T008 [P] Create `ActionExternalSecretEvent` with insert, paginated find (by owner/connection, outcome, repo), and delete-by-run/repo/owner helpers in models/actions/external_secret_event.go, implementing data-model.md `ActionExternalSecretEvent.OwnerID`, `ActionExternalSecretEvent.ConnectionID` (0 for unknown names), `ActionExternalSecretEvent.ConnectionName`, `ActionExternalSecretEvent.RunID` (indexed), `ActionExternalSecretEvent.Kind`, `ActionExternalSecretEvent.Path` (truncate to the canonical length), `ActionExternalSecretEvent.Key`, `ActionExternalSecretEvent.RequestedVersion`, `ActionExternalSecretEvent.ResolvedVersion`, `ActionExternalSecretEvent.Outcome`, `ActionExternalSecretEvent.Reason`, and `ActionExternalSecretEvent.LeaseID`
- [X] T009 Register the four models in the `models/actions` `init()` (`db.RegisterModel`) alongside the existing action models, in models/actions/secret_backend.go and siblings (depends on T005–T008)
- [X] T010 Add migration 370 creating the four tables with their indexes in modelmigration/v29/v370.go, register `newMigration(370, "Add external secret backend tables", v29.AddExternalSecretBackendTables)` in modelmigration/migrations.go, and add modelmigration/v29/v370_test.go following v369_test.go (depends on T005–T008)
- [X] T011 [P] Add the six `organization:secret_backend:*` audit actions and their messages from data-model.md "Audit actions" in models/audit/action.go

### Workflow parsing

- [X] T012 Add `Environment yaml.Node` and `ExternalSecrets yaml.Node` to `jobparser.Job` per data-model.md `jobparser.Job.Environment` and `jobparser.Job.ExternalSecrets`, plus `ExternalSecretRef` and `EvaluateExternalSecrets`/`EvaluateEnvironment` using the existing `newJobEvaluator` (as `EvaluateConcurrency` does), limited to the `github`, `inputs`, `vars`, `matrix`, and `needs` contexts, in modules/actions/jobparser/model.go
- [X] T013 Add `external-secrets` to `stepsJobKeys` and structural validation of each entry in modules/actions/jobparser/validate.go, enforcing data-model.md `ExternalSecretRef.connection` (literal), `ExternalSecretRef.path`, `ExternalSecretRef.key` (literal), `ExternalSecretRef.version`, and `ExternalSecretRef.passthrough` (excludes path/key/version); unknown fields are invalid (depends on T012)
- [X] T014 [P] Add `TestParseExternalSecrets` in modules/actions/jobparser/model_test.go covering valid references, passthrough, each structural violation, path expression evaluation with `inputs`/`matrix`, and that `environment:` (string and `{name,url}`) survives re-marshalling

### Job identity

- [X] T015 Add the `environment` (omitted when empty), `fork`, and `job_id` claims to `createOIDCClaims`, and add exported `CreateJobIdentityToken(ctx, job, audience)` that skips the runner-facing `id-token` permission check, in services/actions/oidc.go (research.md R3; `sub` stays unchanged)
- [X] T016 [P] Add `TestCreateOIDCClaims` cases for the three new claims and their presence in `claims_supported` in services/actions/oidc_test.go

### Path and grant logic

- [X] T017 [P] Implement path, key, and version normalization and validation after expansion, plus segment-wise path-pattern matching (`*` one segment, trailing `**` one or more), in services/externalsecret/path.go, per research.md R11 (Vault reserved first segments, AWS `VersionId` format)
- [X] T018 Implement `ActionSecretBackendGrant.Matches(input)` returning a fixed reason code (`no_grant_for_ref`, `environment_not_granted`, `path_not_granted`, `pull_request_target_not_allowed`, …) in models/actions/secret_backend_grant.go, matching per data-model.md `ActionSecretBackendGrant` "Matching" over `RepoScope`/`RepoIDs`, `RefCondition`/`RefPatterns` (compiled with `modules/glob` using `/`), `Environments`, `PathPatterns`, `Keys`, and `AllowPullRequestTarget`; passthrough skips path and key. Take the path matcher as a parameter or keep the matcher in `modules` so models does not import services (depends on T006, T017)
- [X] T019 [P] Add `TestExternalSecretPath` table tests (traversal, `..`, empty segment, `%`, `?`, `#`, `*`, whitespace, control chars, reserved Vault prefixes, max lengths, pattern matching) in services/externalsecret/path_test.go
- [X] T020 [P] Add grant matching table tests (repo scope, protected ref, ref patterns, environment narrowing, keys, `pull_request_target`, passthrough skipping path/key, no grants) in models/actions/secret_backend_grant_test.go

### Egress-bound HTTP client

- [X] T021 Implement the shared HTTP client in services/externalsecret/backend.go: `egress.NewSecurityPolicy("actions-external-secrets").NewHTTPTransport()`, optional per-connection PEM CA pool, `CheckRedirect` returning `http.ErrUseLastResponse`, and mapping of network/status errors to the fixed categories without reading bodies into errors (research.md R9)

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Org owner connects a secret backend and grants usage (Priority: P1) 🎯 MVP

**Goal**: Org owners create, view, edit, disable, and delete connections and grants through UI and API, with egress validation, audit records, and a reachability status.

**Independent Test**: As an org owner, create a connection to a fake backend and add one grant; the connection shows its health status, an audit record is written, a blocked host is rejected, and a non-owner member gets 403/404 for every view and write.

### Tests for User Story 1

- [X] T022 [P] [US1] Write `TestAPIOrgSecretBackends` in tests/integration/api_org_secret_backend_test.go: CRUD of connections and grants, 409 on duplicate name, 422 on HTTP endpoint, blocked host, AWS + passthrough, environments with `any` ref; 403 for a non-owner member; 404 when `EXTERNAL_SECRETS` is off; responses never contain `ca_cert`; audit records written
- [X] T023 [P] [US1] Add `TestExternalSecretHealth` for Vault status-code mapping (200/429/472/473 reachable, 501/503 `backend_unhealthy`) and network error categories in services/externalsecret/health_test.go

### Implementation for User Story 1

- [X] T024 [P] [US1] Define `SecretBackend`, `SecretBackendHealth`, `CreateSecretBackendOption`, `EditSecretBackendOption`, `SecretBackendGrant`, `Create/EditSecretBackendGrantOption`, and `RepoSecretBackend` with swagger comments in modules/structs/secret_backend.go per contracts/rest-api.md (copyright header with the current year)
- [X] T025 [US1] Implement connection create/update/disable/delete with validation in services/externalsecret/connection.go, enforcing data-model.md `ActionSecretBackend` "Validation (on save)" for `ActionSecretBackend.OwnerID`, `ActionSecretBackend.Name`, `ActionSecretBackend.Type`, `ActionSecretBackend.Endpoint` (HTTPS check first, then `CheckHostIPs`, error "the host is not permitted by the instance's outbound network policy"), `ActionSecretBackend.Config` (`role_arn` pattern, PEM `ca_cert`), and `ActionSecretBackend.AllowPassthrough` (rejected for AWS); record `organization:secret_backend:add|update|remove` audit actions with non-secret metadata; delete cascades grants. Session revocation on disable/delete is added in T058
- [X] T026 [US1] Implement grant create/update/delete with validation in services/externalsecret/grant.go, enforcing data-model.md `ActionSecretBackendGrant.RepoScope`, `ActionSecretBackendGrant.RepoIDs` (each repo owned by the org), `ActionSecretBackendGrant.RefCondition`, `ActionSecretBackendGrant.RefPatterns` (full refs, compile with `modules/glob`), `ActionSecretBackendGrant.Environments` (FR-009), `ActionSecretBackendGrant.PathPatterns` (via T017), and `ActionSecretBackendGrant.Keys`; record `organization:secret_backend:grant:*` audit actions
- [X] T027 [P] [US1] Implement the Vault health check (`GET /v1/sys/health?standbyok=true&perfstandbyok=true`) in services/externalsecret/vault.go and the AWS health check (any HTTP response) in services/externalsecret/aws.go
- [X] T028 [US1] Implement on-demand and all-connections health checks that store data-model.md `ActionSecretBackend.HealthStatus`, `ActionSecretBackend.HealthReason`, and `ActionSecretBackend.HealthChecked` in services/externalsecret/health.go (depends on T027)
- [X] T029 [US1] Register cron task `check_external_secret_backends` (`@every 10m`, only when `EXTERNAL_SECRETS` is on) in services/cron/tasks_actions.go (depends on T028)
- [X] T030 [US1] Implement the org API handlers for connections, grants, and health-check with swagger annotations in routers/api/v1/org/secret_backend.go, converting to API types without secret material (contracts/rest-api.md)
- [X] T031 [US1] Register `/orgs/{org}/actions/secret-backends` routes with `reqToken()`, `reqOrgOwnership()`, and the `organization` token scope, only when `EXTERNAL_SECRETS` is on, in routers/api/v1/api.go (depends on T030)
- [X] T032 [P] [US1] Add the form structs for connection and grant editing in services/forms/secret_backend_form.go
- [X] T033 [US1] Implement org settings web handlers (list, new, edit, disable toggle, delete, health-check, grant new/edit/delete) in routers/web/org/setting/secret_backends.go (depends on T025, T026, T028, T032)
- [X] T034 [US1] Register the org settings routes under the org `/settings/actions` group, gated by `EXTERNAL_SECRETS` and `actions.MustEnableActions`, in routers/web/web.go
- [X] T035 [P] [US1] Create templates/org/settings/secret_backends.tmpl (list with type, endpoint, health badge and time, disabled marker), templates/org/settings/secret_backends_edit.tmpl (type-dependent fields, delete modal), and templates/org/settings/secret_backends_grant.tmpl (repo selector via existing search dropdown, ref condition, environments disabled when ref is "any", paths, keys, `pull_request_target` checkbox, protected-refs hint), using Fomantic forms and `tw-*`/`flex-*` helpers per contracts/web-ui.md
- [X] T036 [US1] Add the "Secret backends" entry under Actions in templates/org/settings/navbar.tmpl, shown only when the feature is on
- [X] T037 [P] [US1] Add US1 strings (page titles, field labels, validation errors, health statuses and reason categories, protected-refs hint) to options/locale/locale_en-US.json

**Checkpoint**: Connections and grants can be managed and audited. MVP deliverable.

---

## Phase 4: User Story 2 - Maintainer uses an external secret in a workflow (Priority: P1)

**Goal**: A job's `external-secrets:` references resolve at job start against Vault and arrive as masked `secrets`, or the job fails before any step with a categorized error.

**Independent Test**: With the fake Vault on an `httptest` TLS server, a job on a protected branch referencing a granted path gets the value in `Task.Secrets`, the summary lists connection/path/key/version, no `secret` row is added; an out-of-grant or traversal path fails with 0 backend requests; with the feature off the job fails "disabled".

### Tests for User Story 2

- [X] T038 [P] [US2] Add `TestExternalSecretVault` for login, KV v2/KV v1/dynamic read parsing, pinned versions, and missing key / empty data / destroyed or deleted version handling in services/externalsecret/vault_test.go
- [X] T039 [P] [US2] Create `TestActionsExternalSecrets` in tests/integration/actions_external_secrets_test.go with a fake Vault (`httptest` TLS, request counter), `[security] ALLOWED_HOST_LIST = loopback`, and the existing `mockRunner`; table rows: granted path on protected branch, out-of-grant path, traversal via reusable-workflow input (`../billing`) and out-of-grant input (`billing`), name collision with a stored secret, reusable workflow without `secrets: inherit`, user-owned repository, unknown and disabled connection, rotation between two jobs, timeout → `backend unavailable`, feature off → "disabled"

### Implementation for User Story 2

- [X] T040 [US2] Implement the Vault client login (`POST /v1/auth/{mount}/login`, optional `X-Vault-Namespace`) and read (`GET /v1/{path}[?version=N]`) with KV v2, KV v1, and leased responses in services/externalsecret/vault.go, using data-model.md `ActionSecretBackend.Config` (`auth_mount`, `role`, `namespace`, `ca_cert`); missing key or destroyed/deleted versions never yield an empty value (research.md R4)
- [X] T041 [US2] Implement session creation after a Vault login in services/externalsecret/session.go, setting data-model.md `ActionExternalSecretSession.Backend` (endpoint/namespace/CA snapshot), `ActionExternalSecretSession.EncryptedToken`, `ActionExternalSecretSession.LeaseIDs`, and `ActionExternalSecretSession.ExpiresUnix` (task start plus the smaller of the literal `timeout-minutes` and `ENDLESS_TASK_TIMEOUT`, research.md R7)
- [X] T042 [US2] Implement resolution in services/actions/external_secrets.go: the gate order from contracts/workflow-syntax.md steps 1, 2, and 4 (disabled, user-owned, reusable workflow without `inherit` via the caller walk in `secret_model.getScopedSecretsForJob`), name validation with `services/secrets.ValidateName` and collision checks, path evaluation and normalization, connection lookup in the run repository's org, grant matching, then one login per connection with `CreateJobIdentityToken` and concurrent reads within `EXTERNAL_SECRETS_TIMEOUT` on a context detached from the runner request. Write one event per reference with data-model.md `ActionExternalSecretEvent.Outcome` and `ActionExternalSecretEvent.Reason`. Leave the fork gate (step 3) to T051
- [X] T043 [US2] Write the job summary at step index `-1` with `actions_model.UpsertActionRunJobSummary` (success table / failure message per contracts/workflow-syntax.md), first verifying that `-1` is accepted and sorts first in models/actions/run_job_summary.go and the summary renderer; implement in services/actions/external_secrets.go
- [X] T044 [US2] Call resolution in services/actions/task.go after the claim is committed and outside the `MaxConcurrentTaskPicks` semaphore; merge values into the task's `Secrets`; on failure write the summary, stop the task as `failure` through the existing stop path, and return no task; if the runner request is gone afterwards, mark the job's sessions for revocation before releasing the claim (research.md R2)
- [X] T045 [P] [US2] Add the error category messages and summary strings from contracts/workflow-syntax.md "Error categories" to options/locale/locale_en-US.json

**Checkpoint**: Vault references resolve end to end; US1 + US2 is a usable feature.

---

## Phase 5: User Story 3 - Backend can tell which repository is reading (Priority: P1)

**Goal**: Each backend login uses the job's own identity, with per-connection audience; AWS Secrets Manager works with the same identity; backend refusals are reported without retrying.

**Independent Test**: The fake Vault and fake STS/Secrets Manager record the JWT they receive; assert `repository`, `ref`, `ref_protected`, `environment`, `event_name`, `run_id`, `job_id`, `fork`, and `aud`; a 403 from the backend fails the job with "Access denied by backend" after exactly one login attempt.

### Tests for User Story 3

- [X] T046 [P] [US3] Add `TestExternalSecretAWS` for `AssumeRoleWithWebIdentity` parameters (`RoleSessionName=gitea-r<repoID>-j<jobID>`, `DurationSeconds=900`, unsigned) and `GetSecretValue` handling (JSON object with key, `VersionId`, `SecretBinary`/non-JSON refused as invalid) against an `httptest` server in services/externalsecret/aws_test.go
- [X] T047 [P] [US3] Add rows to `TestActionsExternalSecrets` in tests/integration/actions_external_secrets_test.go: identity claims and audience received by the fake backend (with `environment:` declared), backend 403 → `refused by backend` with one login and no retry, and one AWS reference resolving through the fake STS/Secrets Manager

### Implementation for User Story 3

- [X] T048 [US3] Implement the AWS backend in services/externalsecret/aws.go with `sts` and `secretsmanager` clients built from `Options` with the egress HTTP client (never `config.LoadDefaultConfig`), regional endpoints, and data-model.md `ActionSecretBackend.Config` (`region`, `role_arn`) and `ActionSecretBackend.Endpoint` (AWS default); no session row is created (research.md R5)
- [X] T049 [US3] Wire the evaluated job environment and data-model.md `ActionSecretBackend.Audience` default into `CreateJobIdentityToken` calls, and select the Vault or AWS backend by `ActionSecretBackend.Type`, in services/actions/external_secrets.go; map backend 401/403 to `refused_backend`/`backend_denied` and never retry with another identity

**Checkpoint**: Both backends authenticate as the job; backend audit attributes reads to the repository.

---

## Phase 6: User Story 5 - Fork pull requests get nothing (Priority: P2)

Ordered before US4 per plan.md "Implementation notes" step 4: it completes the gate order that US2 started.

**Goal**: Fork PR runs never reach a backend; `pull_request_target` runs need an explicit grant flag.

**Independent Test**: A fork PR job with a reference and a passthrough request fails with `fork_pull_request` and the fake backend counts 0 requests; a `pull_request_target` job is refused, then allowed after `allow_pull_request_target` is set on the grant.

- [X] T050 [P] [US5] Add rows to `TestActionsExternalSecrets` in tests/integration/actions_external_secrets_test.go: fork PR with reference and with passthrough (0 backend requests, event `refused_policy`/`fork_pull_request`), and `pull_request_target` without then with data-model.md `ActionSecretBackendGrant.AllowPullRequestTarget`
- [X] T051 [US5] Add the fork gate (`run.IsForkPullRequest && TriggerEvent != pull_request_target`) as step 3 of the gate order, before any connection lookup or backend call, in services/actions/external_secrets.go; ensure the `pull_request_target` trigger flag is passed into grant matching (research.md R6)

**Checkpoint**: SC-002 fork scenarios pass.

---

## Phase 7: User Story 4 - Rotation and revocation take effect immediately (Priority: P2)

**Goal**: Vault sessions and leases are renewed while the job runs and revoked within one minute of the job ending for any reason, including connection disable/delete.

**Independent Test**: A job reading a dynamic (leased) secret is cancelled; the fake Vault receives `revoke-self` and the session row is gone. Rotation and pinned-version behavior are already covered by T039.

### Tests for User Story 4

- [X] T052 [P] [US4] Add rows to `TestActionsExternalSecrets` in tests/integration/actions_external_secrets_test.go: dynamic lease then job cancelled → `revoke-self` received and session row deleted; job succeeded → same; connection disabled while running → revocation; pinned version returns that version, destroyed pinned version fails
- [X] T053 [P] [US4] Add session sweep unit tests (renew under 2 minutes remaining never past `ExpiresUnix`, revoke failure keeps row and increments attempts, expired rows dropped without a backend call) in services/externalsecret/session_test.go

### Implementation for User Story 4

- [X] T054 [US4] Implement Vault `renew-self`, `sys/leases/renew`, and `revoke-self` in services/externalsecret/vault.go
- [X] T055 [US4] Implement the renew/revoke sweep and a unique `modules/queue` revoke worker in services/externalsecret/session.go, using data-model.md `ActionExternalSecretSession.NextRenewUnix`, `ActionExternalSecretSession.ExpiresUnix` (renewal never extends past it; rows past it are dropped), `ActionExternalSecretSession.RevokeRequested`, and `ActionExternalSecretSession.RevokeAttempts` (research.md R7)
- [X] T056 [US4] Implement a notifier for `WorkflowJobStatusUpdate` that marks the task's sessions for revocation and enqueues the task ID when the job reaches a done status, and register it at init, in services/externalsecret/notifier.go
- [X] T057 [US4] Register cron task `revoke_external_secret_sessions` (`@every 30s`) that also revokes sessions whose task is stopped or missing, in services/cron/tasks_actions.go
- [X] T058 [US4] On connection disable and delete, mark that connection's sessions per data-model.md `ActionSecretBackend.IsDisabled` "State" and enqueue revocation, in services/externalsecret/connection.go
- [X] T059 [US4] Verify every job-done path (finish, cancel, timeout, `StopZombieTasks`, rerun) reaches `WorkflowJobStatusUpdate` in services/actions; note any path left to the cron backstop rather than adding special cases
  - Verified: runner-reported finish (`routers/api/actions/runner`), force cancel (`cancelRun`), endless and zombie stops (`stopTasks`), cancel-previous, schedule cleanup, concurrency cancellation, and the pre-step resolution failure all notify the job's done status. A non-forced cancel only reaches a done status when the runner reports it. Runner loss is left to `StopZombieTasks` and the `revoke_external_secret_sessions` cron backstop.

**Checkpoint**: SC-005 holds; rotation needs no extra code because nothing is cached.

---

## Phase 8: User Story 6 - Tool needs direct backend access (passthrough) (Priority: P3)

**Goal**: A Vault job can receive its own Vault token as a masked secret when the connection opts in and the token cannot outlive the job.

**Independent Test**: With passthrough off the request is refused `passthrough_disabled`; with it on and `explicit_max_ttl` within the job limit, `Task.Secrets` holds the token and it is revoked at job end; with `explicit_max_ttl` 0 or too long it is refused `token_ttl_exceeds_job`.

- [X] T060 [P] [US6] Add passthrough rows to `TestActionsExternalSecrets` in tests/integration/actions_external_secrets_test.go: disabled connection, enabled with valid TTL (token injected and revoked at job end), `explicit_max_ttl` 0, and longer than the job limit
- [X] T061 [US6] Implement `GET /v1/auth/token/lookup-self` returning `explicit_max_ttl` in services/externalsecret/vault.go
- [X] T062 [US6] Handle passthrough references in services/actions/external_secrets.go: require data-model.md `ActionSecretBackend.AllowPassthrough`, match grants with path/key skipped, check `explicit_max_ttl` > 0 and ≤ the job time limit, inject the session token, and write an event with data-model.md `ActionExternalSecretEvent.Kind` = `passthrough`
- [X] T063 [P] [US6] Show the passthrough checkbox for Vault only with the FR-022 warning in templates/org/settings/secret_backends_edit.tmpl, and add the warning string to options/locale/locale_en-US.json

**Checkpoint**: Passthrough works for Vault and is unreachable for AWS and untrusted runs.

---

## Phase 9: User Story 7 - Security review and observability (Priority: P3)

**Goal**: Org owners can browse resolution events; repo admins see which connections and paths their repository may use; audit records cover every config change.

**Independent Test**: After allowed and refused jobs, the events page and API list each attempt with outcome and reason and no values; a repo admin sees only grants matching their repository; audit log shows connection and grant changes.

- [X] T064 [P] [US7] Extend tests/integration/api_org_secret_backend_test.go with the events endpoint (filters by outcome and repo, no values or tokens) and `GET /repos/{owner}/{repo}/actions/secret-backends` (only matching grants, no endpoint or role, repo admin required)
- [X] T065 [US7] Implement `GET /orgs/{org}/actions/secret-backends/{name}/events` with swagger annotations in routers/api/v1/org/secret_backend.go and register it in routers/api/v1/api.go, exposing data-model.md `ActionExternalSecretEvent` fields per contracts/rest-api.md `ExternalSecretEvent`
- [X] T066 [US7] Implement `GET /repos/{owner}/{repo}/actions/secret-backends` with `reqRepoAdmin()` in routers/api/v1/repo/action.go and register it in routers/api/v1/api.go, returning `RepoSecretBackend` built from grants that match the repository (data-model.md `ActionSecretBackendGrant.RepoScope`, `ActionSecretBackendGrant.RepoIDs`) and `passthrough_available` from `ActionSecretBackend.AllowPassthrough`
- [X] T067 [US7] Add the events page handler with outcome and repository filters and pagination in routers/web/org/setting/secret_backends.go and its route in routers/web/web.go
- [X] T068 [P] [US7] Create templates/org/settings/secret_backends_events.tmpl listing connection, repository, run/job, secret name, path, key, versions, outcome, reason, and lease ID
- [X] T069 [US7] Add the read-only repo settings page handler in routers/web/repo/setting/secret_backends.go, its route under the repo `/settings/actions` group in routers/web/web.go, its template templates/repo/settings/secret_backends.tmpl, and a navbar entry in the repo settings navigation
- [X] T070 [P] [US7] Add event outcome/reason labels and repo page strings to options/locale/locale_en-US.json

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T071 Delete events with their run in `DeleteRun` in services/actions/cleanup.go (research.md R15)
- [X] T072 [P] Delete events, and grants/connections/sessions-revocation where applicable, on repository deletion in services/repository/delete.go and on org deletion in services/org/org.go
- [X] T073 Run `make generate-swagger` to regenerate templates/swagger/v1-*.generated.json
- [X] T074 Run `make fmt`, then `make lint-go lint-templates`, and fix findings at the cause
- [X] T075 Audit every log, error, event, audit, and API path in services/externalsecret/ and services/actions/external_secrets.go for values, tokens, or backend bodies (SC-008)
- [X] T076 Run the quickstart.md §1 automated checks (unit tests, `make test-integration#TestActionsExternalSecrets`, `make test-integration#TestAPIOrgSecretBackends`, `make test-migration`) and confirm each integration test stays near the 2s target

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; its integration test creates connections and grants through models directly, so it does not need US1's UI or API
- **US3 (Phase 5)**: after US2 (extends resolution and the integration test)
- **US5 (Phase 6)**: after US2 (adds a gate to resolution)
- **US4 (Phase 7)**: after US2 (sessions created there); T058 touches US1's connection.go
- **US6 (Phase 8)**: after US2 and US4 (passthrough tokens are revoked as sessions); T063 after T035
- **US7 (Phase 9)**: event API/UI after US2 (events are written there); repo page after US1
- **Polish (Phase 10)**: after the desired stories

### Within Each Story

- Tests first and failing, then backend clients, then services, then routers and templates
- Several stories add rows to tests/integration/actions_external_secrets_test.go and code to services/actions/external_secrets.go; those tasks are sequential across stories

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T005–T008 and T011 together; T014, T016, T019, T020 once their code exists; T015 and T017 alongside the models
- US1: T022, T023, T024, T027, T032, T035, T037 together
- US2: T038, T039, T045 together
- US3: T046, T047 together
- After US2, US3 and US5 can proceed in parallel with US1's UI work

---

## Parallel Example: User Story 1

```bash
Task: "Write TestAPIOrgSecretBackends in tests/integration/api_org_secret_backend_test.go"
Task: "Add TestExternalSecretHealth in services/externalsecret/health_test.go"
Task: "Define API types in modules/structs/secret_backend.go"
Task: "Implement Vault and AWS health checks in services/externalsecret/vault.go and aws.go"
Task: "Create org settings templates in templates/org/settings/secret_backends*.tmpl"
```

## Parallel Example: User Story 2

```bash
Task: "Add TestExternalSecretVault in services/externalsecret/vault_test.go"
Task: "Create TestActionsExternalSecrets in tests/integration/actions_external_secrets_test.go"
Task: "Add error category strings to options/locale/locale_en-US.json"
```

---

## Implementation Strategy

### MVP First

1. Phases 1 and 2
2. Phase 3 (US1): connections and grants are manageable and auditable — validate independently
3. Phase 4 (US2): Vault references resolve — the smallest end-to-end useful release

### Incremental Delivery

1. US1 + US2 → Vault feature usable behind the flag
2. US3 → AWS and verified identity attribution
3. US5 → fork protection proven (must land before the flag is recommended to anyone)
4. US4 → leases revoked within a minute
5. US6 → passthrough
6. US7 → events and repo-admin visibility
7. Polish → cascades, swagger, lint, quickstart

---

## Notes

Decisions taken during task generation (nobody was available to confirm):

- **Tests included**: the plan and quickstart explicitly plan them, so they are not treated as optional.
- **US5 before US4**: both are P2; the plan orders the fork gate first because it completes the resolution gate order.
- **MVP = US1 + US2**: US1 alone is independently testable, but the feature only delivers value once a reference resolves.
- **US2 uses Vault only**; AWS lands in US3, as plan.md "Implementation notes" step 3 orders it.
- **Grant matching location (T018)**: `models` must not import `services`, so the path-pattern matcher is passed in or placed under `modules`; the implementer picks whichever keeps layering intact.
- **No e2e test**: plan.md says the UI is plain forms covered by integration tests.

Decisions taken during implementation (nobody was available to confirm):

- **Backend interface (T004)**: `Backend` has `Login` and `Health`; `Login` returns a `Session` with `Read`, `PassthroughToken` (lookup-self check) and `RecordLeases`. Vault renew/revoke live on the Vault client used by the session sweep, because AWS sessions can't be renewed or revoked.
- **Grant matching (T018)**: the path matcher is passed in `GrantMatchInput.MatchPath`, so `models` doesn't import `services`. When no grant matches, the reason of the grant that got furthest is reported.
- **Job summary at step `-1` (T043)**: the model rejected negative step indexes; it now accepts `-1` (`ExternalSecretsSummaryStepIndex`), which sorts first. The runner endpoint still rejects negative indexes.
- **Resolution outside the pick limiter (T044)**: `TryPickTask` releases its slot once the claim is committed, before resolution. A resolution failure stops the task as failure and sends the runner nothing.
- **Revoke queue and notifier**: they start with Actions and check `EXTERNAL_SECRETS` on each job, so turning the feature on needs no extra startup step. Both cron tasks are only registered while the feature is on.
- **First failure stops resolution**: after a gate failure (disabled, user-owned, fork, not inherited) every reference gets an event; after a per-reference failure only that reference gets one.
- **AWS tests**: `externalsecret.AWSTestOverrides` (STS endpoint and CA) lets tests reach a local fake. Production code never sets it.
- **`RepoSecretBackend` API type**: lists matching `grants` per connection instead of flat fields, because one repository can match several grants with different refs and paths.
- **Grant repositories in the web UI**: a textarea with one repository name per line. The environments field isn't disabled client-side for "Any ref"; the server rejects that combination with a message. This keeps the pages free of new JavaScript.
- **Validation messages**: service validation errors are English strings shared by the API and UI. Labels, hints, outcomes and reasons are in `locale_en-US.json`.
- **Explicit column names**: `repo_ids` and `lease_ids` are named in the xorm tags. The default mapper would produce `repo_i_ds`, and `Cols()` silently ignores unknown names.
- **T074**: `make lint-templates` couldn't install `node_modules` here (corepack couldn't download pnpm). Its two steps were run directly: `node tools/lint-templates-svg.ts` and `uv run djlint` on the changed templates. Both are clean.
- **T076 timings**: `TestAPIOrgSecretBackends` runs in about 0.4s. `TestActionsExternalSecrets` covers 17 scenarios in about 7.5s, about 1s of which is the deliberate timeout scenario.
