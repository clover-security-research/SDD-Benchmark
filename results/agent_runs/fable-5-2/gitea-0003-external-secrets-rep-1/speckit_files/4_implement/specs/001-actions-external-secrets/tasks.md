---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-actions-external-secrets/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names the test files and quickstart.md validates each story through them. Per `AGENTS.md` they are the fewest that cover the behavior: unit tests with `httptest` fakes where logic is isolated, and two integration test files that each story extends.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root and follow the layering in plan.md "Project Structure": `modules/` (no database), `models/`, `services/`, `routers/`, `templates/`, `tests/integration/`.

References used below: `R<n>` is a decision in research.md; `data-model.md Entity.Field` is the canonical definition of a field and its constraints; contracts are in `contracts/`.

Rules for every task (from `AGENTS.md`): read the `docs/` guides for the areas touched before coding; new `.go` files carry a 2026 copyright header; run `make fmt` after `.go` edits and lint what changed; error prefixes name the function they are in; almost no comments.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and settings every later phase needs

- [X] T001 Add `github.com/aws/aws-sdk-go-v2` with its `credentials`, `service/sts` and `service/secretsmanager` modules to `go.mod` (R17), then run `make tidy`
- [X] T002 [P] Add `EXTERNAL_SECRETS_ENABLED` (default `false`) and `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` (default `4s`) to the Actions settings in `modules/setting/actions.go` and document both under `[actions]` in `custom/conf/app.example.ini`, with the meanings given in contracts/rest-api.md "Configuration"

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the provider boundary, the egress-controlled client and the path rules that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Create the connection model and its lookups (by ID, by owner and name, list by owner) in `models/secret/backend_connection.go`, with fields and indexes per data-model.md SecretBackendConnection.OwnerID, SecretBackendConnection.Name, SecretBackendConnection.Type, SecretBackendConnection.Address, SecretBackendConnection.Config, SecretBackendConnection.Credential, SecretBackendConnection.CheckStatus and SecretBackendConnection.CheckedUnix; encrypt and decrypt the credential through `modules/secret` the way `models/secret/secret.go` does for stored secrets
- [X] T004 [P] Create the grant models in `models/secret/backend_grant.go` per data-model.md SecretBackendGrant.ConnectionID, SecretBackendGrant.AllRepos, SecretBackendGrant.Paths, SecretBackendGrantRepo.GrantID, SecretBackendGrantRepo.RepoID and SecretBackendGrantRepo.ConnectionID, with insert, update, delete, list by connection, and the allowed-prefix query defined in the SecretBackendGrantRepo rules of data-model.md (union over grants, only when the repository's owner is the connection's owner)
- [X] T005 [P] Create the lease model in `models/secret/backend_lease.go` per data-model.md SecretBackendLease.ConnectionID, SecretBackendLease.RepoID, SecretBackendLease.RunID, SecretBackendLease.JobID, SecretBackendLease.Accessor, SecretBackendLease.LeaseIDs and SecretBackendLease.ExpiresUnix, with insert, delete, and lookups by job, by connection, and by connection and repository
- [X] T006 [P] Create the event model in `models/secret/backend_event.go` per data-model.md SecretBackendEvent.OwnerID, SecretBackendEvent.RepoID, SecretBackendEvent.RunID, SecretBackendEvent.RunAttemptID, SecretBackendEvent.JobID, SecretBackendEvent.ConnectionID, SecretBackendEvent.ConnectionName, SecretBackendEvent.SecretName, SecretBackendEvent.Path, SecretBackendEvent.Key, SecretBackendEvent.Outcome and SecretBackendEvent.Leased, with the outcome constants of the data-model.md "Outcomes" table, a batch insert, and a paginated find filtered by owner, repository, connection name and outcome
- [X] T007 Add migration 370 creating the five tables of data-model.md in `modelmigration/v29/v370.go` with a test in `modelmigration/v29/v370_test.go`, and register it in `modelmigration/migrations.go` (depends on T003–T006 for the final column set)
- [X] T008 [P] Define the provider boundary in `modules/secretbackend/backend.go`: the provider interface (check, validate for save, open a repository identity, read a path, close or revoke), the repository identity value (repository ID and name, owner ID, run ID, identity token), and typed errors that map one-to-one to the backend outcomes of data-model.md SecretBackendEvent.Outcome and to data-model.md SecretBackendConnection.CheckStatus; errors never carry response bodies (FR-007)
- [X] T009 [P] Implement the shared HTTP client in `modules/secretbackend/httpclient.go` per R7: built from `egress.NewSecurityPolicy("secret-backend")`, redirects not followed, per-call timeout, a save-time pre-screen with `CheckHostIPs`, the address rule (`http`/`https`, no user info, query or fragment), and a distinct error for policy rejections
- [X] T010 [P] Implement path validation and whole-segment prefix matching in `modules/secretbackend/path.go` per R8, with a table test in `modules/secretbackend/path_test.go` covering `..`, `.`, empty segments, `%`-encoded separators, backslashes, wildcards and a prefix that matches only part of a segment (FR-009)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Connect a secret backend and grant it to repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates, views, changes and deletes connections and grants in the settings pages and the API, sees reachability, and can never read the credential back

**Independent Test**: Create a connection against a fake backend, grant one repository one path prefix, and confirm the connection is listed with its reachability status, the credential is absent from every response, and a non-owner is refused

### Implementation for User Story 1

- [X] T011 [P] [US1] Implement the Vault connection check (`GET sys/health`, AppRole login with the options of data-model.md SecretBackendConnection.Config) in `modules/secretbackend/vault.go`, returning a status of data-model.md SecretBackendConnection.CheckStatus, with a fake-server test in `modules/secretbackend/vault_test.go`
- [X] T012 [P] [US1] Implement the AWS connection check (`sts:GetCallerIdentity` through the T009 client, `sts_address` as a custom endpoint, options of data-model.md SecretBackendConnection.Config) in `modules/secretbackend/aws.go`, with a fake-server test in `modules/secretbackend/aws_test.go`
- [X] T013 [P] [US1] Add the API structs `SecretBackend`, `CreateSecretBackendOption`, `EditSecretBackendOption`, `SecretBackendGrant`, `CreateSecretBackendGrantOption` and `EditSecretBackendGrantOption` in `modules/structs/secret_backend.go` per contracts/rest-api.md (`credential_set` instead of the credential) and register them in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/action.go`
- [X] T014 [US1] Implement connection management in `services/secrets/backend.go`: create, edit and delete with the name rule of data-model.md SecretBackendConnection.Name, the fixed type of data-model.md SecretBackendConnection.Type (R18), the address rule and egress pre-check of T009, the provider check of T011/T012 on every save with its result stored in data-model.md SecretBackendConnection.CheckStatus, and the rule that changing the address or `sts_address` requires the credential in the same request (FR-004); each failure returns a typed error matching a row of the contracts/rest-api.md "Validation" table (depends on T003, T008, T009, T011, T012)
- [X] T015 [US1] Implement grant management in `services/secrets/backend.go`: create, edit and delete with prefixes validated per data-model.md SecretBackendGrant.Paths through T010, exactly one of data-model.md SecretBackendGrant.AllRepos or a non-empty repository list, and the ownership rule of data-model.md SecretBackendGrantRepo.RepoID with one message for a missing and a foreign repository (depends on T004, T010, T014)
- [X] T016 [P] [US1] Implement the health check over all connections in `services/secrets/backend_check.go` (R19) and register it as cron task `check_secret_backends` (every 10 minutes, only when the feature is enabled) in `services/cron/tasks_actions.go`, with its locale name in `options/locale/locale_en-US.json`
- [X] T017 [US1] Implement the nine connection and grant handlers with swagger annotations in `routers/api/v1/org/secret_backend.go` and register them under `/orgs/{org}/actions` in `routers/api/v1/api.go` with `reqOrgOwnership` and the organization token scope, only when `EXTERNAL_SECRETS_ENABLED` is on, per contracts/rest-api.md; then run `make generate-swagger` (depends on T013–T015)
- [X] T018 [US1] Implement the list and add/edit pages (connection fields, write-only credential with a "set" indicator, grants with all or selected repositories and path prefixes) in `routers/web/org/setting/secret_backends.go`, `templates/org/settings/secret_backends.tmpl` and `templates/org/settings/secret_backends_edit.tmpl`, with routes under `/org/{org}/settings/actions/secret-backends` in `routers/web/web.go` registered only when the feature is on, per contracts/rest-api.md "Settings pages" (depends on T014, T015)
- [X] T019 [US1] Add the "Secret backends" entry to the Actions section of `templates/org/settings/navbar.tmpl`, shown only when the feature is on, and all page and error strings to `options/locale/locale_en-US.json`; the egress rejection string names `[security] ALLOWED_HOST_LIST` and nothing about the target (US1 scenario 2)
- [X] T020 [P] [US1] Delete a repository's grant rows on repository deletion in `services/repository/delete.go` and on transfer to another owner in `services/repository/transfer.go` (data-model.md SecretBackendGrantRepo rules)
- [X] T021 [P] [US1] Delete an organization's connections through the T014 delete function when the organization is deleted in `services/org/org.go`
- [X] T022 [US1] Add `TestAPIActionsSecretBackends` in `tests/integration/api_actions_secret_backends_test.go` with a fake Vault on loopback: create, list, edit and delete as owner; refusal for a non-owner member; credential absent from every response; address change without credential refused; forbidden address refused with the policy message; 404 with the feature off (quickstart.md row US1)

**Checkpoint**: Connections and grants can be managed and demoed; no job can use them yet

---

## Phase 4: User Story 2 - Use an external secret in a workflow (Priority: P1)

**Goal**: A job declares `external-secrets`, Gitea authorizes and reads the values when the runner fetches the job, delivers them in the task's secret map, and fails the job before any step when anything cannot be resolved

**Independent Test**: With a connection granted to a repository for a path, run a workflow referencing a secret under it; the mock runner receives the value in its secrets, the job summary lists the reference, and the value is in no table

### Implementation for User Story 2

- [X] T023 [P] [US2] Add the `external-secrets` node to `Job` in `modules/actions/jobparser/model.go`, allow the key on step jobs only and add the parse-time checks of contracts/workflow-syntax.md "Behaviour" (shape, name rules, no expressions in `connection` or `key`, only the listed contexts in `path`) in `modules/actions/jobparser/validate.go`
- [X] T024 [US2] Implement reference parsing and path evaluation with the job's server-side contexts in `modules/actions/jobparser/external_secrets.go`, with a test in `modules/actions/jobparser/external_secrets_test.go` covering a path built from `inputs` and each parse-time violation (depends on T023)
- [X] T025 [P] [US2] Implement Vault resolution in `modules/secretbackend/vault.go`: JWT login with the identity token and the connection's role, `GET <path>` once per distinct path, key extraction per R16, `revoke-self` when no read returned a lease, and mapping of responses to the outcomes of data-model.md SecretBackendEvent.Outcome with bodies discarded; extend `modules/secretbackend/vault_test.go`
- [X] T026 [P] [US2] Implement AWS resolution in `modules/secretbackend/aws.go`: `AssumeRole` with the session tags, session name, 900-second duration and session policy of contracts/backend-requirements.md, `GetSecretValue` for the current version, extraction per R16 with an optional key, and the same outcome mapping; extend `modules/secretbackend/aws_test.go`
- [X] T027 [P] [US2] Expose signing of an identity token for a given job and audience, with the existing claims and key, in `services/actions/oidc.go` (R4)
- [X] T028 [US2] Implement authorization in `services/actions/external_secrets.go`: checks 1, 4, 5 and 6 of contracts/workflow-syntax.md in order (feature enabled; name collision with a stored secret available to the job; evaluated path well-formed through T010; connection looked up only among those of the run repository's owner, then the path against the T004 allowed prefixes), all before any backend call, with `not_available` as the single outcome for ungranted, foreign and missing connections and `not_attempted` for references behind a denial (FR-014, FR-016; depends on T004, T010, T024)
- [X] T029 [US2] Implement reading in `services/actions/external_secrets.go`: per connection open one repository identity (T027 token for Vault), read each distinct path once and in parallel under the `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` deadline, keep values in local variables only, and close the identity afterwards (plan.md "Resolution at job start" steps 5 and 6 without leases; depends on T025–T028)
- [X] T030 [US2] Record one event per reference with the fields of data-model.md SecretBackendEvent.ConnectionID, SecretBackendEvent.Path and SecretBackendEvent.Outcome, and write the job summary of contracts/workflow-syntax.md "Job summary" and "Messages" to `action_run_job_summary`, in `services/actions/external_secrets.go`; neither contains a value or backend output (FR-017, FR-029; depends on T006, T029)
- [X] T031 [US2] Hook resolution into `services/actions/task.go` after the job is claimed and the task-pick limiter slot is released: remove the `external-secrets` key from the payload sent to runners, merge resolved values into the task's secret map on success, and on failure undo the claim and set the job to failed without a task in one transaction (R2, R3); a job without the key takes the existing path unchanged (FR-033; depends on T030)
- [X] T032 [US2] Add `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with fake Vault, STS and Secrets Manager servers on loopback and the existing mock runner: the job receives the value; a path built from an input is checked after filling in; `..`, empty and encoded segments fail with no backend request; ungranted, foreign and missing connections give one identical message; an unreachable backend and a missing key fail the job with no task; only the fetched job's references are resolved; the summary lists references and no value; a job mixing a stored secret and a reference gets both (quickstart.md row US2)

**Checkpoint**: A granted repository can use external secrets end to end

---

## Phase 5: User Story 3 - Untrusted runs get nothing (Priority: P1)

**Goal**: Fork pull request runs, forks and called workflows without `secrets: inherit` never cause a backend call

**Independent Test**: A fork pull request run whose workflow declares a granted reference fails before any step, the fake backend receives no request, and a denial event exists

### Implementation for User Story 3

- [X] T033 [US3] Extract the "secrets withheld from this run" condition of `GetSecretsOfTask` into one exported predicate in `models/secret/secret.go` and use it there, leaving stored-secret behavior unchanged (R9)
- [X] T034 [US3] Add check 2 of contracts/workflow-syntax.md to the gate in `services/actions/external_secrets.go` using the T033 predicate: every reference of the job gets outcome `untrusted_run`, no backend call is made, and the job fails with the fork pull request message (FR-019; depends on T033)
- [X] T035 [US3] Add check 3 of contracts/workflow-syntax.md to the gate in `services/actions/external_secrets.go`: a job of a called workflow resolves only when every caller up the chain used `secrets: inherit`, otherwise outcome `not_passed`; identity and grants stay those of the run's repository (R10, FR-018)
- [X] T036 [US3] Extend `tests/integration/actions_external_secrets_test.go`: a fork pull request run fails with no backend request and an `untrusted_run` event; a `pull_request_target` run with a contributor-controlled path segment is held to the granted prefixes; a fork outside the organization gets `not_available`; a called workflow resolves with `secrets: inherit` and gets `not_passed` without it (quickstart.md row US3)

**Checkpoint**: All P1 stories work; untrusted runs are closed off

---

## Phase 6: User Story 4 - Rotated and revoked secrets take effect immediately (Priority: P2)

**Goal**: Every job reads afresh, leased credentials are per job, renewed while it runs and revoked when it ends, when its grant is removed or its connection deleted

**Independent Test**: Two consecutive jobs see a value changed in between; a deleted value fails the second job; a leased read stores a lease that is revoked when the job ends and when its grant is removed

### Implementation for User Story 4

- [X] T037 [US4] Extend `modules/secretbackend/vault.go` to report the token accessor, token TTL and lease IDs of leased reads, and to renew (`auth/token/renew-accessor`, `sys/leases/renew`) and revoke (`auth/token/revoke-accessor`) by accessor as the AppRole, per contracts/backend-requirements.md "Calls"; extend `modules/secretbackend/vault_test.go`
- [X] T038 [US4] In `services/actions/external_secrets.go`, when any read of a job returned a lease, keep the job's Vault token and insert the lease row with data-model.md SecretBackendLease.JobID, SecretBackendLease.Accessor, SecretBackendLease.LeaseIDs and SecretBackendLease.ExpiresUnix before the values are returned, and set data-model.md SecretBackendEvent.Leased on the affected events (R11; depends on T037)
- [X] T039 [US4] Implement lease renewal and revocation in `services/secrets/backend_lease.go`: renew all rows of jobs that are not done and advance data-model.md SecretBackendLease.ExpiresUnix, revoke and delete rows of done jobs, delete rows whose expiry passed after revocation failed, and a notifier on job status changes that revokes when a job ends, registered in `services/actions/init.go` (data-model.md SecretBackendLease state transitions; depends on T037)
- [X] T040 [US4] Register cron task `renew_secret_backend_leases` (every minute, only when the feature is enabled) calling T039 in `services/cron/tasks_actions.go`, with its locale name in `options/locale/locale_en-US.json`
- [X] T041 [US4] Revoke leases in `services/secrets/backend.go`: on connection deletion revoke its active leases before deleting grants and lease rows, and on removing a grant or a repository from a grant revoke the leases of affected repositories that the remaining grants no longer cover (FR-024, data-model.md SecretBackendGrantRepo rules; depends on T039)
- [X] T042 [US4] In `services/actions/task.go`, revoke what resolution issued when the task is released undelivered or resolution fails after a login (plan.md "Resolution at job start", last paragraph; depends on T038, T039)
- [X] T043 [US4] Extend `tests/integration/actions_external_secrets_test.go`: two consecutive jobs in the same and in a second granted repository see a value changed in between; a deleted value fails the next job; a leased read stores a lease row, the fake Vault receives `revoke-accessor` when the job ends and when its grant is removed; a removed grant denies the next job (quickstart.md row US4)

**Checkpoint**: Rotation, revocation and lease lifetimes hold

---

## Phase 7: User Story 5 - The backend can tell which repository is reading (Priority: P2)

**Goal**: A connection that cannot give the backend a per-repository identity cannot be saved, and the backend's own refusal fails the job

**Independent Test**: The fake Vault receives a login whose token names the job's repository; the fake STS receives the repository tags; a backend 403 fails the job although the grant covers the path; a role without a repository-specific identity is refused on save

### Implementation for User Story 5

- [X] T044 [P] [US5] Implement Vault save validation in `modules/secretbackend/vault.go` per R6: read `auth/<jwt_mount>/role/<jwt_role>` as the AppRole and require `role_type`, `user_claim`, the owner bound claim, a bound audience, a service token type and a TTL or period of 1 to 300 seconds, accepting both field spellings named in research.md "Open items"; each failure names the unmet requirement; extend `modules/secretbackend/vault_test.go`
- [X] T045 [P] [US5] Implement AWS save validation in `modules/secretbackend/aws.go` per R6: a probe `AssumeRole` with session tags whose result is discarded; extend `modules/secretbackend/aws_test.go`
- [X] T046 [US5] Run the T044/T045 validation on every connection save in `services/secrets/backend.go`, rejecting with the "cannot give the backend a per-repository identity" row of contracts/rest-api.md "Validation" and storing `misconfigured` in data-model.md SecretBackendConnection.CheckStatus when the health check finds it later, with the message strings in `options/locale/locale_en-US.json`
- [X] T047 [US5] Extend `tests/integration/actions_external_secrets_test.go` and `tests/integration/api_actions_secret_backends_test.go`: the fake Vault's login carries a token whose `repository_id` and audience match the job and connection; the fake STS receives the tags and session name of contracts/backend-requirements.md; two granted repositories are distinguishable; a backend 403 yields `backend_denied` although the grant covers the path; saving a Vault role without the owner bound claim or with a TTL above 300 seconds is refused (quickstart.md row US5)

**Checkpoint**: Per-repository identity is enforced at save time and at read time

---

## Phase 8: User Story 6 - Let a tool talk to the backend directly (Priority: P3)

**Goal**: 1.29 delivers the refusal only (R13): passthrough cannot be enabled on either backend type and no job can request a backend token

**Independent Test**: Setting `passthrough_enabled: true` on a Vault and on an AWS connection is refused with the explanation; every response shows `passthrough_enabled: false`

### Implementation for User Story 6

- [X] T048 [US6] Reject `passthrough_enabled: true` on create and edit for both types in `services/secrets/backend.go` with the last row of contracts/rest-api.md "Validation", and return `passthrough_enabled: false` in `routers/api/v1/org/secret_backend.go`; no column is stored because the value cannot be true
- [X] T049 [P] [US6] Show the passthrough switch disabled with the reason on the edit page in `templates/org/settings/secret_backends_edit.tmpl`, with the string in `options/locale/locale_en-US.json`
- [X] T050 [US6] Extend `tests/integration/api_actions_secret_backends_test.go`: enabling passthrough is refused for both types (quickstart.md row US6)

**Checkpoint**: Passthrough is visibly unavailable and fails closed

---

## Phase 9: User Story 7 - Review what was resolved (Priority: P3)

**Goal**: Organization owners review resolution events in the settings and the API, and connection and grant changes appear in the audit log

**Independent Test**: After a successful resolution, a denied one and a grant change, each appears with who, what and when, and with no value or credential

### Implementation for User Story 7

- [X] T051 [P] [US7] Define the six audit actions of contracts/rest-api.md "Audit actions" in `models/audit/action.go`, following the existing `organization:secret:*` entries
- [X] T052 [US7] Record the T051 actions for connection and grant create, change and delete in `services/secrets/backend.go`, grant entries carrying repositories and path prefixes as metadata and no entry carrying the credential (FR-030; depends on T051)
- [X] T053 [P] [US7] Add the `SecretBackendEvent` API struct to `modules/structs/secret_backend.go` and its swagger response to `routers/api/v1/swagger/action.go`, per contracts/rest-api.md
- [X] T054 [US7] Implement `GET /orgs/{org}/actions/secret-backend-events` with the `repo`, `connection` and `outcome` filters and pagination in `routers/api/v1/org/secret_backend.go`, register it in `routers/api/v1/api.go` with the same guards as T017, then run `make generate-swagger` (depends on T053)
- [X] T055 [US7] Implement the events page with the same filters in `routers/web/org/setting/secret_backends.go` and `templates/org/settings/secret_backends_events.tmpl`, with its route in `routers/web/web.go`, a link from the list page and strings in `options/locale/locale_en-US.json`, per contracts/rest-api.md "Settings pages"
- [X] T056 [P] [US7] Delete a run's events with the run in `services/actions/cleanup.go` (R14, data-model.md SecretBackendEvent.RunID)
- [X] T057 [US7] Extend `tests/integration/actions_external_secrets_test.go` and `tests/integration/api_actions_secret_backends_test.go`: the events API returns a `resolved` and a denied event with repository, run, job, connection, path, key and outcome, refuses a non-owner, and hides events of another organization; audit entries exist for a connection and a grant change and contain no credential (quickstart.md row US7)

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories

- [X] T058 Add a secrecy assertion to `tests/integration/actions_external_secrets_test.go`: after resolving a known value with a known connection credential, neither string occurs in any row of the five new tables, in `action_run_job_summary`, or in the captured log (SC-010, FR-003, FR-017)
- [X] T059 Run `make fmt`, `make lint-go`, `make lint-templates` and `make test-migration`, confirm `templates/swagger/v1_json.tmpl` matches `make generate-swagger`, and confirm each integration test stays under 2 seconds
- [X] T060 Run the automated checks and the manual Vault run of `specs/001-actions-external-secrets/quickstart.md` and fix what they reveal
- [X] T061 Prepare the pull request description per `AGENTS.md`: justify the AWS SDK dependency (R17), flag the three review decisions (R9, R12, R13), and state that a companion docs change is needed for the two settings and for the backend setup of `specs/001-actions-external-secrets/contracts/backend-requirements.md`, including that the AWS access key must have no Secrets Manager permission (R6)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; its integration test (T032) creates connections and grants through the US1 service (T014, T015)
- **US3 (Phase 5)**: Depends on US2 (extends its gate)
- **US4 (Phase 6)**: Depends on US2 (resolution) and US1 (grant and connection deletion)
- **US5 (Phase 7)**: Depends on US1 (save path); its read-time assertions depend on US2
- **US6 (Phase 8)**: Depends on US1
- **US7 (Phase 9)**: Depends on US1 (audit) and US2 (events are written there)
- **Polish (Phase 10)**: Depends on all stories being complete

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─→ US2 ─┬─→ US3
                            │        ├─→ US4
                            │        └─→ US7
                            ├─→ US5 (read-time checks need US2)
                            └─→ US6
```

US1 is the only story with no dependency on another story. The others build on it because a reference cannot be resolved without a connection and a grant.

### Within Each User Story

- Provider functions in `modules/secretbackend` before the services that call them
- Services before routes and templates
- The story's integration test last; it must pass before the checkpoint

### Parallel Opportunities

- Phase 1: T002 alongside T001
- Phase 2: T003–T006 and T008–T010 together; T007 after the models
- US1: T011, T012, T013 together; T016, T020, T021 alongside the handlers once T014 exists
- US2: T023, T025, T026, T027 together
- US5: T044 and T045 together
- US7: T051, T053, T056 together
- After US2: US3, US4 and US7 touch `services/actions/external_secrets.go` and the same test file, so they parallelize across developers only with coordination; US5 and US6 parallelize freely with them

---

## Parallel Example: User Story 1

```bash
# Provider checks and API structs together:
Task: "Implement the Vault connection check in modules/secretbackend/vault.go"
Task: "Implement the AWS connection check in modules/secretbackend/aws.go"
Task: "Add the API structs in modules/structs/secret_backend.go"
```

## Parallel Example: User Story 2

```bash
# Parser, both providers and token signing together:
Task: "Add the external-secrets node in modules/actions/jobparser/model.go and validate.go"
Task: "Implement Vault resolution in modules/secretbackend/vault.go"
Task: "Implement AWS resolution in modules/secretbackend/aws.go"
Task: "Expose identity token signing in services/actions/oidc.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `make test-integration#TestAPIActionsSecretBackends`
5. Demo connection and grant management; nothing can be resolved yet

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → connections and grants (MVP demo)
3. US2 → external secrets work in a granted repository
4. US3 → untrusted runs closed off
5. US5 → per-repository identity enforced at save time
6. US4 → leases and revocation
7. US6, US7 → passthrough refusal, review and audit

`EXTERNAL_SECRETS_ENABLED` stays off by default throughout. The feature must not be enabled on a shared instance before US3 and US5 are complete: until then a fork pull request is not gated and a Vault role without repository binding can be saved. US5 is therefore taken before US4 although both are P2.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify each story's integration test passes at its checkpoint
- Commit after each task or logical group, with Conventional Commit messages

### Decisions made while generating tasks

Nobody was available for clarification; these were decided here and are open to review.

- **Tests are included**, because plan.md names the test files and quickstart.md validates each story through them. They are written with the implementation rather than test-first, and kept to two integration files plus unit tests next to isolated logic.
- **No passthrough column.** data-model.md has no passthrough field on SecretBackendConnection while contracts/rest-api.md returns `passthrough_enabled`. Because enabling is always refused (R13), the API returns a constant `false` and nothing is stored (T048).
- **Events are written in US2, reviewed in US7.** Recording belongs to resolution (FR-028) and US3 asserts a denial event; only the review surfaces and the audit entries are deferred to US7.
- **Per-repository identity is split.** Reads under a repository identity are part of US2, since no other read path exists; US5 adds the save-time validation of R6 and the proofs.
- **Value reuse (FR-021) has no task**, per R12. US4 proves freshness by test only.
- **Fakes for Vault, STS and Secrets Manager** in the integration tests are local `httptest` servers defined in `tests/integration/actions_external_secrets_test.go`; no shared fake package is added.
- **User documentation** for the settings and backend setup lives outside this repository (plan.md gate "companion docs PR"), so it is a pull request note (T061), not a file task.
- `.specify/memory/constitution.md` is the unfilled template, so it imposed no constraints; `AGENTS.md` and `docs/` were used instead, as in plan.md.

### Decisions made while implementing

Nobody was available for clarification; these were decided during `/speckit-implement` and are open to review.

- **Lease uniqueness is per connection and job**, not per job as in data-model.md: a job may read leased values from two connections. A row left from an earlier pick of the job is replaced.
- **The lease notifier is always registered**, also with the feature disabled, so leases handed out before a restart with the feature off are still revoked. The two cron tasks and the routes stay behind `EXTERNAL_SECRETS_ENABLED`.
- **Task assignment is split** into claiming (inside the pick limiter) and delivering (outside), so a slow backend cannot stall assignment for the instance.
- **Events of a failed job**: references that were read before another reference failed are recorded as `resolved`; the job summary says they were read but not delivered.
- **The health check also runs the save-time validation** (T046), although the call table of contracts/backend-requirements.md lists the role read and the AssumeRole probe for save only.
- **Ending a job's Vault token** (`revoke-self`) happens in the background, so it cannot delay the runner's response.
- **Grant edits revoke leases** of a repository when any prefix it had is no longer covered.
- **AWS `address`** is the Secrets Manager endpoint URL; `sts_address` is optional. The add page takes the type as `?type=`.
- **API**: grant `repositories` are returned as `owner/name` and accepted as names of the organization's repositories; enum values are described in text because the OpenAPI 3 conversion rejected inline enums.
- **Tests (T032, T036, T043, T058)**: the integration tests use a fake Vault only; STS and Secrets Manager are covered by the fake in `modules/secretbackend/aws_test.go`, not end to end. Fork pull requests and `pull_request_target` are simulated by setting the run's flags instead of opening a pull request from a fork; a fork outside the organization is covered by the same `not_available` path as a foreign connection. The secrecy assertion scans the tables and the job summary, not the server log.
- **T059**: `make fmt`, `make lint-go`, `make lint-templates`, `make generate-swagger` and `make swagger-validate` pass; the v370 migration test was run with `go test ./modelmigration/v29/` (this checkout has no `test-migration` target). The two integration tests take longer than 2 seconds each (about 5 and 35 seconds of test time on a loaded machine), mostly repository and workflow setup; the 2-second target is not met.
- **T060**: the automated checks pass. The full manual run of quickstart.md (Gitea, a registered runner and Vault) was not performed. Instead the Vault provider was run once against a real `hashicorp/vault` dev server set up as in contracts/backend-requirements.md: check, role validation, JWT login, KV v2 read, denial, missing path, `revoke-self`, `renew-accessor` and `revoke-accessor` behaved as implemented. Nothing was run against real AWS.
- **T061** (pull request note, nothing was committed or pushed): the AWS SDK modules (`aws-sdk-go-v2`, `credentials`, `service/sts`, `service/secretsmanager`) are added because SigV4, STS and Secrets Manager have no implementation in the tree (R17); reviewers should decide on R9, R12 and R13; a companion docs change is needed for `EXTERNAL_SECRETS_ENABLED`, `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` and the backend setup, including that the AWS access key must have no Secrets Manager permission (R6).
