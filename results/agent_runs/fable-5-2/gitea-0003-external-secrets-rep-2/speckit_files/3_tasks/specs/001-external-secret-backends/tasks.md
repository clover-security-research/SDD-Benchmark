---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Technical Context, research D18 and quickstart.md name the tests this feature ships with. They are written alongside the code they cover (not test-first), and kept to the fewest and fastest, as `AGENTS.md` and `docs/testing.md` require.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Paths are relative to the repository root, inside Gitea's existing layers (`modules/`, `models/`, `services/`, `routers/`, `templates/`, `web_src/`, `tests/`), as laid out in plan.md "Project Structure".
- D*n* refers to a decision in [research.md](research.md), FR-*nnn* to a requirement in [spec.md](spec.md).
- Field constraints are defined once in [data-model.md](data-model.md) and cited as `Entity.field`; tasks do not repeat them.

## Rules for every task

- Before the first task, read `AGENTS.md` and the `docs/` guides for each area a task touches: `guidelines-backend.md` (Go), `guidelines-frontend.md` (TS, Vue, templates), `testing.md` (tests), `development.md` (settings, migrations).
- After `.go` edits run `make fmt` and `make lint-go`; after template edits `make lint-templates`; after TS or Vue edits `make lint-js`.
- New `.go` files carry a copyright header with the year 2026.
- User-facing strings go in `options/locale/locale_en-US.json` only.
- Resolved values, backend tokens and passthrough credentials are never written to the database, logs or records (FR-028, SC-007).

## Decisions made while generating these tasks

Nobody was available to answer questions. These were decided here.

- **Tests are included**, because the plan and research D18 define them, although the spec does not ask for test-first development.
- **AWS Secrets Manager has its own phase (Phase 7)** rather than a user story label. FR-004 requires it for 1.29, no user story is specific to it, and the plan's delivery order places it after Story 4.
- **Stories 2 and 3 are separate phases** although the plan delivers them together. The grant check itself is built in Story 2, because resolution must never exist without it (FR-023). Story 3 adds the remaining boundaries and the test for every crossing.
- **All four tables are created in the Foundational phase**, as the plan's delivery order states, because one migration creates them. Queries on them are added in the story that first needs them.
- **Path rule tests live in `modules/secretbackend`**, where plan.md puts `path.go`. quickstart.md lists them under `go test ./models/secret/`, which covers only grant matching; T046 corrects the quickstart table.
- **`environment` is already an accepted job key** in `modules/actions/jobparser/validate.go` (`stepsJobKeys`), so only `external-secrets` is added there. The `Job` struct still lacks the field, as research.md says.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and the outbound policy that everything else is built on. The feature stays off by default.

- [ ] T001 Add `[actions] EXTERNAL_SECRETS_ENABLED` (default false) and `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` (default `4s`) to `modules/setting/actions.go` per research D14, and log a startup warning when the feature is enabled while `[audit] RECORD_OUTPUT` does not record (D13)
- [ ] T002 [P] Document both settings and the `[cron.check_secret_backends]` and `[cron.release_external_secret_leases]` schedules in `custom/conf/app.example.ini` per research D14
- [ ] T003 [P] Add a `secret-backend` policy constructor to `modules/egress/policies.go` built on `egress.NewSecurityPolicy` (D6)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the path rule, workflow parsing and the backend boundary. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 [P] Create the `SecretBackendConnection` XORM model with create, get by owner and name, get by ID, list and update in `models/secret/backend_connection.go`, implementing the column types, unique index and enum values of data-model.md `Connection.owner_id`, `Connection.name`, `Connection.type`, `Connection.address`, `Connection.config`, `Connection.credential`, `Connection.passthrough_enabled`, `Connection.health_status`, `Connection.health_reason`, `Connection.health_checked_unix`; `Connection.credential` is stored only through `secret_module.EncryptSecret`
- [ ] T005 [P] Create the `SecretBackendGrant` XORM model with CRUD and the pure matching rule (repository, environment, final path) in `models/secret/backend_grant.go`, implementing data-model.md `Grant.connection_id`, `Grant.repo_id`, `Grant.environments`, `Grant.path_prefixes` and the "Matching rule" of data-model.md "Grant"; add a table-driven test of the matching rule in `models/secret/backend_grant_test.go` (exact prefix vs trailing `/`, all-repositories grant, case-insensitive environment, no prefix means no match)
- [ ] T006 [P] Create the `SecretBackendResolution` XORM model with insert and the outcome and reason constants in `models/secret/backend_resolution.go`, implementing data-model.md `Resolution record.owner_id`, `Resolution record.repo_id`, `Resolution record.run_id`, `Resolution record.job_id`, `Resolution record.task_id`, `Resolution record.connection_id`, `Resolution record.connection_name`, `Resolution record.secret_name`, `Resolution record.path`, `Resolution record.key`, `Resolution record.version`, `Resolution record.passthrough`, `Resolution record.outcome`, `Resolution record.reason`, `Resolution record.reused`, `Resolution record.leased`, `Resolution record.created_unix` and the "Reasons" table of data-model.md
- [ ] T007 [P] Create the `SecretBackendLease` XORM model with the kind and status constants in `models/secret/backend_lease.go`, implementing data-model.md `Lease.connection_id`, `Lease.owner_id`, `Lease.repo_id`, `Lease.job_id`, `Lease.task_id`, `Lease.kind`, `Lease.accessor`, `Lease.lease_ids`, `Lease.paths`, `Lease.expires_unix`, `Lease.status`
- [ ] T008 Add migration 370 creating the four tables in `modelmigration/v29/v370.go` with a test in `modelmigration/v29/v370_test.go`, and register it in `modelmigration/migrations.go`; the migration declares its own table structs matching T004 to T007 (see `docs/development.md` on migrations)
- [ ] T009 [P] Implement the path and prefix rule of research D9 (final path pattern, no `.` or `..` segment, optional trailing `/` for prefixes only) in `modules/secretbackend/path.go` with a table-driven test in `modules/secretbackend/path_test.go` covering every refused form listed in contracts/workflow-syntax.md "Rules"; use it for data-model.md `Grant.path_prefixes` validation in `models/secret/backend_grant.go`
- [ ] T010 [P] Define the `Backend` and `Session` interfaces, `JobIdentity`, `Value`, `LeaseRef`, `ErrUnsupported` and the typed error with its categories in `modules/secretbackend/backend.go` per contracts/backend-interface.md, with a registry keyed by data-model.md `Connection.type`
- [ ] T011 [P] Implement the backend HTTP client (egress policy from T003, `https` only, optional PEM CA from data-model.md `Connection.config` `ca_cert`, redirects not followed, errors mapped to categories without bodies) in `modules/secretbackend/httpclient.go` with a test in `modules/secretbackend/httpclient_test.go` (D6, FR-009 to FR-011)
- [ ] T012 Add the `environment` (string or `name:` mapping) and `external-secrets` YAML fields to `Job` in `modules/actions/jobparser/model.go` so both survive in the stored job payload, and add `external-secrets` to `stepsJobKeys` in `modules/actions/jobparser/validate.go` (D10, data-model.md "Changes to existing structures")
- [ ] T013 Implement parsing and parse-time validation of the `external-secrets` block and evaluation of `path` and the environment name with the allowed contexts in `modules/actions/jobparser/external_secrets.go` per contracts/workflow-syntax.md (literal fields, reserved names, `passthrough` exclusivity, not on `uses` jobs), with tests in `modules/actions/jobparser/external_secrets_test.go`

**Checkpoint**: Foundation ready. `go test ./models/secret/ ./modules/secretbackend/ ./modules/actions/jobparser/ ./modelmigration/v29/` passes and nothing user-visible has changed.

---

## Phase 3: User Story 1 - Connect a backend and grant access to it (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates a Vault connection, sets its usage policy and sees its health, in the web interface and the API. Non-owners are refused and the credential is never returned.

**Independent Test**: Create a connection against a fake backend, add a grant, and confirm it is saved, shows as healthy, never displays its credential again, is refused to a non-owner, is rejected for a disallowed address, and returns 404 with the feature off (spec Story 1 scenarios 1 to 5; quickstart.md section 3).

### Implementation for User Story 1

- [ ] T014 [P] [US1] Implement the Vault client constructor and `Check` (AppRole login with the stored credential, `X-Vault-Namespace` when set) in `modules/secretbackend/vault/vault.go`, registered for type `vault`, with a test against an `httptest` TLS server in `modules/secretbackend/vault/vault_test.go`; the other interface methods return `ErrUnsupported` until later stories
- [ ] T015 [P] [US1] Add the audit actions `organization:secretbackend:add`, `:update`, `:remove`, `:grant:add`, `:grant:update`, `:grant:remove` to `models/audit/action.go` (FR-046)
- [ ] T016 [P] [US1] Add `SecretBackend`, `CreateSecretBackendOption`, `EditSecretBackendOption`, `SecretBackendGrant`, `CreateSecretBackendGrantOption`, `EditSecretBackendGrantOption` to `modules/structs/secret_backend.go` per contracts/rest-api.md, with no credential field in any response struct
- [ ] T017 [US1] Implement connection create, edit and delete in `services/secretbackend/connection.go`: enforce the "Validation" rules of data-model.md `Connection.name`, `Connection.owner_id`, `Connection.type`, `Connection.address`, `Connection.config`, `Connection.credential` and `Connection.passthrough_enabled` (type must have a registered backend; address pre-checked with `CheckHostIPs`, D6; credential required again per D16), build a `Backend` from a connection (decrypt, HTTP client from T011), and record the audit actions of T015 without the credential; test the credential and address rules in `services/secretbackend/connection_test.go`
- [ ] T018 [US1] Implement grant add, edit and remove in `services/secretbackend/grant.go`, enforcing the "Validation" rules of data-model.md `Grant.repo_id`, `Grant.environments` and `Grant.path_prefixes`, recording audit actions, and deleting a repository's grants from a notifier on `DeleteRepository` and on `TransferRepository` out of the organization (FR-016); register the notifier following the pattern in `services/actions/init.go`
- [ ] T019 [US1] Implement the health check in `services/secretbackend/health.go` (call `Check`, store data-model.md `Connection.health_status`, `Connection.health_reason`, `Connection.health_checked_unix`, never backend content; D15) and register the `check_secret_backends` cron task in `services/cron/tasks_actions.go` only while the feature is enabled (D14)
- [ ] T020 [P] [US1] Add the connection and grant forms to `services/forms/secret_backend.go`
- [ ] T021 [US1] Implement the web handlers for list, new, details, edit, delete, check and grant add, edit, delete in `routers/web/org/setting/secret_backends.go`, and register the routes of contracts/web-ui.md in the organization settings group of `routers/web/web.go` behind a gate that returns 404 while the feature is disabled
- [ ] T022 [P] [US1] Add the Secret backends menu item to `templates/org/settings/navbar.tmpl` and create `templates/org/settings/secret_backends.tmpl` (list with health, passthrough, grant count, "unused" label, audit-not-recording notice) and `templates/org/settings/secret_backend_edit.tmpl` (type-dependent fields, write-only credential inputs, passthrough checkbox, outbound policy message) per contracts/web-ui.md, with strings in `options/locale/locale_en-US.json`
- [ ] T023 [P] [US1] Create `templates/org/settings/secret_backend_view.tmpl` (settings without credential, health and "Check now", setup hints listing issuer, audience and claims from contracts/workflow-syntax.md "Identity presented to the backend", grants table and add-grant form, delete confirmation) per contracts/web-ui.md
- [ ] T024 [US1] Implement the API handlers for connections, `check` and grants in `routers/api/v1/org/secret_backend.go` with swagger comments, register the option and response types under `routers/api/v1/swagger/`, add the routes of contracts/rest-api.md "Connections" and "Grants" to `routers/api/v1/api.go` with `reqOrgOwnership()`, the `organization` token scope and the feature gate, then run `make generate-swagger`

### Tests for User Story 1

- [ ] T025 [P] [US1] Add `TestAPIOrgSecretBackends` in `tests/integration/api_org_secret_backends_test.go` against an `httptest` fake Vault: owner CRUD of a connection and a grant, credential absent from every response, credential required on address change, 403 for a non-owner member, 409 for a duplicate name, 422 naming `security.ALLOWED_HOST_LIST` for a disallowed address, 400 for a grant without a prefix, 404 with the feature disabled
- [ ] T026 [P] [US1] Add one e2e test creating a connection and a grant in the web interface in `tests/e2e/org-secret-backends.test.ts`, using semantic locators

**Checkpoint**: Story 1 works on its own. Connections and grants exist; no job can use them yet.

---

## Phase 4: User Story 2 - Use an external secret in a workflow (Priority: P1)

**Goal**: A granted job that declares `external-secrets` receives the backend's current value through the `secrets` context. Nothing is stored. An unresolvable reference fails the job before any step.

**Independent Test**: With a connection and grant in place, run a workflow through the mock runner against a fake Vault and confirm the task carries the current value, only for the job that declared it, and that no table or log contains it (spec Story 2 scenarios 1 to 5; quickstart.md section 4).

### Implementation for User Story 2

- [ ] T027 [US2] Check the items under research.md "To verify during implementation" that shape this phase (runner fetch timeout against the 4s default, server-side job failure with `actions.WriteLogs` plus `StopTask`, multi-line masking in the runner, coverage of `ActionRun.IsForkPullRequest`) and record each result under that heading in `specs/001-external-secret-backends/research.md`; adjust the default in `modules/setting/actions.go` if the fetch timeout requires it, and report anything that needs a runner change instead of working around it
- [ ] T028 [P] [US2] Implement `Open` (JWT login on the configured mount and role), `Read` (KV v2 `data.data[key]`, otherwise `data[key]`; `not_found` and `key_not_found` categories) and `Close` (`auth/token/revoke-self`) in `modules/secretbackend/vault/vault.go` per research D4 and contracts/backend-interface.md "Backend calls used", extending `modules/secretbackend/vault/vault_test.go` including error sanitizing
- [ ] T029 [P] [US2] Add the `environment` claim to `createOIDCClaims` and a function that signs a 5 minute job identity token for a given audience, independent of the job's `id-token` permission, in `services/actions/oidc.go` (D4)
- [ ] T030 [P] [US2] Add list-by-job and filtered list-by-owner queries for resolution records to `models/secret/backend_resolution.go`
- [ ] T031 [US2] Implement `ResolveForTask` in `services/secretbackend/resolve.go` following plan.md "Resolution flow" steps 1 and 3 to 8: parse the block from the job payload, refuse all with `feature_disabled` when off, look up each connection by name in the organization owning the run's repository (requiring `repo.OwnerID == connection.OwnerID`, FR-015), evaluate and validate the final path (T009, T013), match grants read fresh from the database (T005, FR-017), contact no backend if any reference is refused, then open one session per connection as the job, read in parallel under `EXTERNAL_SECRETS_RESOLVE_TIMEOUT`, map error categories to the reasons of data-model.md `Resolution record.reason`, and write one record per reference for every outcome with data-model.md `Resolution record.path` truncated and no value
- [ ] T032 [US2] Wire resolution into `services/actions/task.go`: narrow the pick limiter in `TryPickTask` to the claiming transaction (`CreateTaskForRunner`), call `ResolveForTask` from `buildRunnerTask` after `GetSecretsOfTask`, merge values into `Task.Secrets` with a declared name taking precedence, remove `external-secrets` from the payload sent to the runner, and on refusal or failure write one log line naming the reference and reason category, fail the task and job with `StopTask` and emit the job-finished notifications; on a cancelled request context release the claim as other assembly errors do (D2), keeping `TestTryPickTaskThrottled` in `services/actions/task_test.go` passing

### Tests for User Story 2

- [ ] T033 [P] [US2] Add unit tests for the order of checks and the records written in `services/secretbackend/resolve_test.go`, using a fake `Backend` that counts calls: resolved, unknown connection, invalid path, feature disabled, backend timeout, and no backend call when any reference of the job is refused
- [ ] T034 [US2] Add `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go`, driving the mock runner of `tests/integration/actions_runner_test.go` against an `httptest` fake Vault (egress allow list and connection CA set as research D18 describes): the task's secrets hold the backend value; a path built from a `workflow_dispatch` input resolves; a second job of the same workflow does not receive it; a missing key fails the job before the runner gets a task, with a log line and no secret content; the value appears in no row of the four new tables

**Checkpoint**: Stories 1 and 2 work. A granted repository can use an external secret.

---

## Phase 5: User Story 3 - Ungranted and untrusted jobs get nothing (Priority: P1)

**Goal**: Every boundary holds: ungranted repositories and paths, manipulated inputs, fork pull requests, called workflows and other organizations are refused or withheld without a backend call, and recorded.

**Independent Test**: Attempt each crossing of spec Story 3 scenarios 1 to 6 and confirm each is refused or withheld, recorded with its reason, and causes no call to the fake backend (quickstart.md section 5).

### Implementation for User Story 3

- [ ] T035 [US3] Add fork pull request withholding to `services/secretbackend/resolve.go` as step 2 of plan.md "Resolution flow": when `ActionRun.IsForkPullRequest` is set, for every event type and regardless of approval, set each declared name to an empty string, write records with outcome `withheld` and reason `fork_pull_request`, and make no backend call and issue no passthrough (FR-031, D2)
- [ ] T036 [US3] Add the called-workflow rule to `services/secretbackend/resolve.go`: authorize as `job.Run.RepoID`, and refuse with `not_passed_to_called_workflow` unless every caller up the `ParentJobID` chain passes `secrets: inherit` (D11, FR-033); reuse the chain walk of `getScopedSecretsForJob` in `models/secret/secret.go`
- [ ] T037 [US3] Map `repo_not_granted`, `environment_not_granted` and `path_not_granted` to the single job-facing category "not granted" in the log line written by `services/actions/task.go`, keeping the exact reason only in the record (FR-024, data-model.md "Reasons"), and add the job-facing reason category strings of contracts/workflow-syntax.md to `options/locale/locale_en-US.json`

### Tests for User Story 3

- [ ] T038 [P] [US3] Extend `services/secretbackend/resolve_test.go` with one table of crossings, each asserting the recorded reason and zero backend calls: repository not in the policy, path outside the granted prefix, environment not granted, input `payments/../billing`, an encoded separator, a wildcard, a connection of the same name in another organization, a called workflow without `secrets: inherit`, a fork pull request including `pull_request_target`
- [ ] T039 [US3] Extend `tests/integration/actions_external_secrets_test.go` with: an ungranted repository's job fails before the runner gets a task and its log line is identical for an existing and a missing path; a fork pull request job receives an empty value and the fake Vault saw no login; two repositories referencing the same connection, path and key back to back, only one granted, the other refused

**Checkpoint**: All P1 stories work. The feature is safe to enable for Vault KV secrets.

---

## Phase 6: User Story 4 - Rotation, revocation and leases are honored (Priority: P2)

**Goal**: Each job reads the backend's current state, version pins are honored, and leased credentials get a per-job lease that is renewed while the job runs and released when it ends or loses its grant.

**Independent Test**: Resolve, rotate in the fake backend, resolve again and get the new value; revoke and get a failed job; run a job with a leased credential and confirm the backend received a revoke after the job ended (spec Story 4 scenarios 1 to 6; quickstart.md sections 6 and 7).

### Implementation for User Story 4

- [ ] T040 [P] [US4] Extend `modules/secretbackend/vault/vault.go`: pass `?version=` for a pinned version, report a response with a non-empty `lease_id` as leased, return a `LeaseRef` (token accessor, lease IDs, expiry) from `Close` instead of revoking when leases were reported, and implement `Renew` (`auth/token/renew-accessor`, `sys/leases/renew`) and `Revoke` (`auth/token/revoke-accessor`, already-gone counts as success) with the stored AppRole (D4, D7); extend `modules/secretbackend/vault/vault_test.go`
- [ ] T041 [P] [US4] Add insert, status update, and find-active by job, by connection, by repository and by path to `models/secret/backend_lease.go`, following the "State transitions" of data-model.md `Lease.status`
- [ ] T042 [US4] Implement lease handling in `services/secretbackend/lease.go`: release (revoke by data-model.md `Lease.accessor`, then mark `released`; a failed revoke leaves the row `active`), renew when less than half the lifetime remains, mark `renew_failed` and stop renewing without requesting a replacement (FR-039), and a notifier on `WorkflowJobStatusUpdate` that releases a job's leases as soon as it is done (FR-038)
- [ ] T043 [US4] Update `services/secretbackend/resolve.go` to pass the pinned version to `Read`, store a lease row of kind `session` with data-model.md `Lease.lease_ids` and `Lease.paths` when `Close` returns a `LeaseRef`, set data-model.md `Resolution record.leased`, and revoke whatever was issued when any reference of the job fails or the request context is cancelled (plan.md "Resolution flow" step 7)
- [ ] T044 [US4] Register the `release_external_secret_leases` cron task in `services/cron/tasks_actions.go` (every minute, only while the feature is enabled): release leases whose job is finished or gone, renew the others (D7, SC-006)
- [ ] T045 [US4] Release affected leases when access is withdrawn (FR-040): on connection delete in `services/secretbackend/connection.go` (revoke before the credential is removed, then delete grants and leases, keep resolution records, per data-model.md "Connection"), on grant removal or narrowing in `services/secretbackend/grant.go` (leases whose data-model.md `Lease.paths` are no longer covered), and in the repository transfer and delete notifier of T018
- [ ] T046 [P] [US4] Correct the "Path rule and grant matching" row of the automated checks table in `specs/001-external-secret-backends/quickstart.md` so the path rule points to `go test ./modules/secretbackend/` and grant matching to `go test ./models/secret/`

### Tests for User Story 4

- [ ] T047 [P] [US4] Add unit tests in `services/secretbackend/lease_test.go` with a fake `Backend`: release on job end for success, failure and cancellation; renewal failure sets `renew_failed` and still revokes at job end; a failed revoke is retried by the cron pass; removing a grant releases only the leases it covered
- [ ] T048 [US4] Extend `tests/integration/actions_external_secrets_test.go`: a second job after the fake Vault rotates the value receives the new one; a job after revocation fails with `backend_denied` and receives no earlier value; `version: 1` still returns the first value; a job with a leased credential creates a lease row and the fake Vault receives `revoke-accessor` when the job finishes and when it is cancelled; a job after its grant is removed is refused

**Checkpoint**: Stories 1 to 4 work for Vault, including dynamic secrets.

---

## Phase 7: AWS Secrets Manager backend (FR-004)

**Purpose**: The second 1.29 backend behind the same interface (research D5). Not tied to one user story: it makes Stories 1 to 4 available for type `aws_secrets_manager`. It has no leases and no passthrough.

- [ ] T049 Add `github.com/aws/aws-sdk-go-v2` with `credentials`, `service/sts` and `service/secretsmanager` to `go.mod` and run `make tidy`; note the justification required by `docs/guidelines-backend.md` for the pull request (D5)
- [ ] T050 Implement the AWS backend in `modules/secretbackend/awssm/awssm.go`, registered for type `aws_secrets_manager`: static credentials provider from the stored access key only (no default chain, instance metadata or environment, FR-006), the HTTP client of T011, `Check` with `sts:GetCallerIdentity`, `Open` with `AssumeRole` using the session name, tags, inline session policy and 900s duration of research D5, `Read` with `GetSecretValue` (`VersionId` when pinned, `key` from the JSON `SecretString`), `Passthrough` returning `ErrUnsupported`, and SDK errors mapped to the categories of contracts/backend-interface.md; test against an `httptest` TLS server in `modules/secretbackend/awssm/awssm_test.go`
- [ ] T051 Accept the AWS type in `services/secretbackend/connection.go` per data-model.md `Connection.type`, `Connection.address` (empty for AWS), `Connection.config` (`region`, `role_arn`) and `Connection.credential` (`access_key_id`, `secret_access_key`), require the credential again when region or role ARN changes (D16), reject data-model.md `Connection.passthrough_enabled` for it with the 422 of contracts/rest-api.md, and fill the list of paths in `JobIdentity` from `services/secretbackend/resolve.go` for the session policy
- [ ] T052 [P] Add the AWS fields and the disabled passthrough checkbox with its explanation to `templates/org/settings/secret_backend_edit.tmpl`, the region and session-tag setup hints to `templates/org/settings/secret_backend_view.tmpl`, the form fields to `services/forms/secret_backend.go` and the `aws` block to `modules/structs/secret_backend.go` and the handlers in `routers/api/v1/org/secret_backend.go`; run `make generate-swagger`
- [ ] T053 Extend `tests/integration/api_org_secret_backends_test.go` with creating an AWS connection (empty address, `passthrough_supported` false, 422 for `passthrough_enabled`)

**Checkpoint**: Both 1.29 backends resolve secrets through the same flow.

---

## Phase 8: User Story 5 - Passthrough for tools that talk to the backend (Priority: P3)

**Goal**: On a Vault connection where an owner enabled passthrough, a granted job receives a short-lived Vault token that reads no more than its grants and is revoked when the job ends.

**Independent Test**: Request passthrough with it disabled (job fails), enabled with a role matching the grant (token delivered, lease row created, revoked at job end), with a role wider than the grant (refused), and from a fork pull request (nothing issued) (spec Story 5 scenarios 1 to 4; quickstart.md section 8).

### Implementation for User Story 5

- [ ] T054 [P] [US5] Implement `Passthrough` in `modules/secretbackend/vault/vault.go` per research D8: a second JWT login with `passthrough_role` (falling back to `role`) from data-model.md `Connection.config`, read `sys/internal/ui/resultant-acl`, accept only if every readable path apart from Vault's default self-service paths falls under an allowed prefix, otherwise revoke the token and fail; anything unexpected in the response fails closed; extend `modules/secretbackend/vault/vault_test.go` with matching, wider, wildcard and malformed ACL responses
- [ ] T055 [US5] Handle `passthrough: true` references in `services/secretbackend/resolve.go`: refuse with `passthrough_disabled` when data-model.md `Connection.passthrough_enabled` is false, `passthrough_unavailable` on `ErrUnsupported`, `passthrough_scope_too_broad` when the scope check fails; pass the prefixes granted to the job's repository and environment; deliver the token as the declared secret name, store a lease row with data-model.md `Lease.kind` `passthrough` so T042 and T044 revoke it at job end, and set data-model.md `Resolution record.passthrough` (FR-041 to FR-044)

### Tests for User Story 5

- [ ] T056 [US5] Extend `services/secretbackend/resolve_test.go` and `tests/integration/actions_external_secrets_test.go`: disabled connection fails the job before the runner gets a task; enabled connection delivers the token and the fake Vault receives `revoke-accessor` when the job ends; a wider role is refused and its token revoked; a fork pull request gets nothing and causes no login

**Checkpoint**: Passthrough works on Vault and stays unavailable elsewhere.

---

## Phase 9: User Story 6 - See what was resolved (Priority: P3)

**Goal**: The job view lists a job's references and outcomes, owners review resolution records in the web interface and API, and administrators see counts. No record contains a value.

**Independent Test**: Run granted and refused jobs and change a policy, then confirm the job view, the Activity page, the API listing, the organization audit log and the admin statistics each show the expected entries without secret material (spec Story 6 scenarios 1 to 3; quickstart.md section 9).

### Implementation for User Story 6

- [ ] T057 [P] [US6] Add the job's resolution records (connection, path, key, version, outcome, job-facing reason category, withheld notice, `renew_failed` flag from its leases) to the job view response in `routers/web/repo/actions/view.go`, visible to whoever may view the job's logs (FR-048)
- [ ] T058 [US6] Render the "External secrets" block from that data in `web_src/js/components/ActionRunJobView.vue` per contracts/web-ui.md "Job view", with strings in `options/locale/locale_en-US.json`
- [ ] T059 [P] [US6] Add the Activity handler to `routers/web/org/setting/secret_backends.go`, its route (`/secret-backends/activity`, registered before `/secret-backends/{id}`) to `routers/web/web.go`, and `templates/org/settings/secret_backends_activity.tmpl` with the columns, filters and audit log link of contracts/web-ui.md "Activity" (FR-047)
- [ ] T060 [P] [US6] Add `SecretBackendResolution` to `modules/structs/secret_backend.go`, the `GET /orgs/{org}/actions/secret-backend-resolutions` handler with the `connection`, `repository` and `outcome` filters to `routers/api/v1/org/secret_backend.go`, its swagger registration under `routers/api/v1/swagger/` and its route in `routers/api/v1/api.go`, per contracts/rest-api.md "Resolution records"; run `make generate-swagger`
- [ ] T061 [P] [US6] Add counters for organizations with a connection, references resolved, values reused and leases issued to `models/activities/statistic.go` and export them in `modules/metrics/collector.go` (FR-049)
- [ ] T062 [P] [US6] Prune resolution records and `released` lease rows older than `[audit] RETENTION_DAYS` in `services/actions/cleanup.go` (D13, data-model.md "Resolution record" and "Lease")

### Tests for User Story 6

- [ ] T063 [US6] Extend `tests/integration/actions_external_secrets_test.go` to assert the job view response lists a resolved and a refused reference without values, and extend `tests/integration/api_org_secret_backends_test.go` to assert the resolutions endpoint returns the refused record with repository, job, connection, path and exact reason for an owner and is refused to a non-owner

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories.

- [ ] T064 [P] Extend `tests/integration/actions_external_secrets_test.go` with the SC-007 check: after a resolved job and a passthrough job, no column of the four new tables, the job's log and the task record contains the secret value, the Vault token or the AppRole secret ID
- [ ] T065 [P] Confirm in `modules/secretbackend/vault/vault.go`, `modules/secretbackend/awssm/awssm.go` and `services/secretbackend/` that no log call at any level includes a value, token or response body (contracts/backend-interface.md "Rules for implementations")
- [ ] T066 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make tidy` and `make generate-swagger` and fix what they report at the cause
- [ ] T067 Run every command in the "Automated checks" table of `specs/001-external-secret-backends/quickstart.md` and confirm each integration test stays under the 2s target and the e2e test under 4s (`docs/testing.md`)
- [ ] T068 Walk through "Manual validation" sections 1 to 10 of `specs/001-external-secret-backends/quickstart.md` against a Vault dev server and a runner where available, including the SC-008 timing for 10 references, and report any section that could not be run
- [ ] T069 Prepare the pull request notes: the `go.mod` justification (T049), the settings needing the documentation companion PR (`docs/development.md`), and the list under research.md "Decisions to confirm" for Product and the security review

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational. Needs a connection and a grant to exist, which its tests create through the models and services of US1 (T017, T018)
- **US3 (Phase 5)**: Depends on US2 (extends `resolve.go` and the integration test)
- **US4 (Phase 6)**: Depends on US2. T045 also touches the US1 services
- **AWS (Phase 7)**: Depends on US1 and US2. Independent of US3, US4
- **US5 (Phase 8)**: Depends on US2 and on the lease handling of US4 (T042, T044)
- **US6 (Phase 9)**: Depends on US2 for records to show. The `renew_failed` flag needs US4
- **Polish (Phase 10)**: Depends on all stories that are being shipped

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 ─┬→ US3
                                  ├→ US4 → US5
                                  ├→ AWS
                                  └→ US6
```

The stories are less independent than the template assumes, because Stories 2 to 6 all act on one resolution flow. Each still ends in a state that can be tested and shipped with the feature flag off by default.

### Within Each User Story

- Models before services, services before handlers, handlers before templates that need their data
- Backend client methods before the service code that calls them
- Tests are written with the code they cover and must pass at the story's checkpoint
- Tasks that edit the same file run in the order listed: `services/secretbackend/resolve.go` (T031, T035, T036, T043, T051, T055), `modules/secretbackend/vault/vault.go` (T014, T028, T040, T054), `tests/integration/actions_external_secrets_test.go` (T034, T039, T048, T056, T063, T064)

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: T004 to T007 together; T009, T010 and T011 together; T012 then T013 in parallel with the models
- US1: T014, T015, T016 and T020 together; T022 and T023 together once T021 fixes the template data; T025 and T026 together
- US2: T028, T029 and T030 together before T031
- US4: T040, T041 and T046 together
- US6: T057, T059, T060, T061 and T062 together
- After US2, the phases US3, US4, AWS and US6 can be staffed in parallel if the listed same-file order is respected

---

## Parallel Example: Foundational

```bash
# The four models:
Task: "Create the SecretBackendConnection XORM model in models/secret/backend_connection.go"
Task: "Create the SecretBackendGrant XORM model and matching rule in models/secret/backend_grant.go"
Task: "Create the SecretBackendResolution XORM model in models/secret/backend_resolution.go"
Task: "Create the SecretBackendLease XORM model in models/secret/backend_lease.go"

# The backend boundary:
Task: "Implement the path and prefix rule in modules/secretbackend/path.go"
Task: "Define the Backend and Session interfaces in modules/secretbackend/backend.go"
Task: "Implement the backend HTTP client in modules/secretbackend/httpclient.go"
```

## Parallel Example: User Story 1

```bash
Task: "Implement the Vault client constructor and Check in modules/secretbackend/vault/vault.go"
Task: "Add the audit actions to models/audit/action.go"
Task: "Add the API structs to modules/structs/secret_backend.go"
Task: "Add the connection and grant forms to services/forms/secret_backend.go"
```

## Parallel Example: User Story 2

```bash
Task: "Implement Open, Read and Close in modules/secretbackend/vault/vault.go"
Task: "Add the environment claim and job identity token to services/actions/oidc.go"
Task: "Add resolution record queries to models/secret/backend_resolution.go"
```

---

## Implementation Strategy

### MVP First

Story 1 alone is the first increment that can be validated (connections, grants, health, owner-only access), but it delivers no secret to any job. The smallest release that is both useful and safe is **Stories 1, 2 and 3 together** (Phases 1 to 5), all P1: the spec states the feature cannot ship without the boundaries of Story 3.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1, then **stop and validate** it on its own
4. Complete Phases 4 and 5: User Stories 2 and 3, then validate with quickstart.md sections 4, 5 and 10
5. The feature can now be enabled for pilots using Vault KV secrets

### Incremental Delivery

1. Setup + Foundational → nothing visible, tree working
2. US1 → connections and policy manageable
3. US2 + US3 → secrets resolve, boundaries hold (P1 complete)
4. US4 → version pins and leases (P2)
5. AWS Secrets Manager → FR-004 met for 1.29
6. US5 → passthrough on Vault
7. US6 → job view, Activity, counters

FR-004 makes step 5 mandatory for the 1.29 release even though it is not a prioritized story.

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. One developer takes US1 while another builds the Vault client (T014, T028) and the OIDC token (T029)
3. After US2: one developer on US3 then US5, one on US4, one on AWS and US6, coordinating on `services/secretbackend/resolve.go`

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story; Phase 7 has none because it serves FR-004 across stories
- Commit after each task or logical group, using Conventional Commits and the trailer required by `AGENTS.md`
- Stop at any checkpoint to validate the story
- Open decisions for Product and the security review are in research.md "Decisions to confirm"; T027 resolves the items under "To verify during implementation"
