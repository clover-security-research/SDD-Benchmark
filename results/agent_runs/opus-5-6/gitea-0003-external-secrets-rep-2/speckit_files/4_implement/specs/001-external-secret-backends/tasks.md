---

description: "Tasks for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan and the repository rules require them. Kept to the fewest that cover the behavior. Write each before the code it covers and see it fail first.

**Organization**: Grouped by user story. AWS Secrets Manager serves several stories and is large enough to ship alone, so it has its own phase before passthrough, as in the plan's delivery order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, no dependency on an unfinished task
- **[Story]**: The user story the task belongs to. Setup, foundational, AWS and polish tasks have none
- `R1` to `R15` refer to sections of [research.md](research.md). `FR-` and `SC-` numbers refer to [spec.md](spec.md)
- "Citing" a field, as in `data-model.md` `ExternalSecretGrant.Paths`, means its rules there apply as written

## Rules for every task

- Read the `docs/` guide for the area first. Follow `AGENTS.md`: current year in new `.go` headers, almost no comments, error prefixes naming the function they are in, only `locale_en-US.json` edited.
- Never put a resolved value, token, credential, request or response header, or response body into an error, log line, event or audit record (FR-007, FR-034).
- Name Go unit tests so that they contain `ExternalSecret`. The commands in [quickstart.md](quickstart.md#automated-checks) select on it.
- Check `setting.Actions.ExternalSecrets` when a request is handled, not when routes are registered, so tests can switch it.

## Decisions made while writing the tasks

No stakeholder was available. These fill gaps in the plan without changing the specification.

| Topic | Decision | Tasks |
|---|---|---|
| Test certificates: R4 names an unexported hook, which `tests/integration` cannot reach | Exported `MockRootCAs`, which panics unless `setting.IsInTesting` | T006 |
| Issuer, audience and subject are shown in settings (US1) but signed in `services/actions` (US5) | The strings are built in `services/externalsecrets/identity.go`. `services/actions` imports them, which keeps the plan's dependency direction | T014, T050 |
| `environment` in a workflow can be a name or a mapping with `name`, and can contain an expression | Both forms are accepted. The name must be literal: one with an expression matches no environment grant and cannot fill a placeholder | T009, T055 |
| Fields for later stories (environment, refs, passthrough role) | Added to API, forms and pages in the story that enforces them, so no setting is accepted without effect | T056, T083 |
| Leases before US7 | A read that returns a lease is refused as `invalid_value`, and the session is revoked, which also ends the lease | T030, T060 |
| Interval of the reachability check | Every 10 minutes | T021 |
| References while the feature is off | Still parsed, so the job fails with the "disabled" message instead of an invalid workflow file (FR-002) | T031, T035 |

---

## Phase 1: Setup

**Purpose**: The setting everything else depends on

- [X] T001 Add `ExternalSecrets bool` with `ini:"EXTERNAL_SECRETS"`, default false, to `Actions` in `modules/setting/actions.go`, and document `;EXTERNAL_SECRETS = false` in the `[actions]` section of `custom/conf/app.example.ini` (FR-001)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, path rules, outbound client and parsed environment, used by all stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T002 [P] Create the connection model in `models/secret/external_connection.go`: struct, `db.RegisterModel`, encoding of the per-type config, find options, get by ID and owner, get by owner and lower name, and an update that raises the version in the same statement. Column types, uniqueness, defaults and allowed values: `data-model.md` `ExternalSecretConnection.UUID`, `ExternalSecretConnection.OwnerID`, `ExternalSecretConnection.Name`, `ExternalSecretConnection.LowerName`, `ExternalSecretConnection.Type`, `ExternalSecretConnection.AuthMethod`, `ExternalSecretConnection.Address`, `ExternalSecretConnection.Config`, `ExternalSecretConnection.Enabled`, `ExternalSecretConnection.Version`, `ExternalSecretConnection.CheckStatus`. The check result must not raise the version
- [X] T003 [P] Create the grant model in `models/secret/external_grant.go`: struct, `db.RegisterModel`, encryption and decryption of the credential with `modules/secret` and `SECRET_KEY`, find by connection, find candidates for a repository, delete by connection and by repository. Query zero values with `builder`, not struct conditions, because `RepoID` 0 and an empty environment have a meaning. Column types and uniqueness: `data-model.md` `ExternalSecretGrant.ConnectionID`, `ExternalSecretGrant.RepoID`, `ExternalSecretGrant.Environment`, `ExternalSecretGrant.LowerEnvironment`, `ExternalSecretGrant.Paths`, `ExternalSecretGrant.Refs`, `ExternalSecretGrant.Role`, `ExternalSecretGrant.Credential`, `ExternalSecretGrant.PassthroughRole`, `ExternalSecretGrant.Version`
- [X] T004 [P] Create the lease and event models in `models/secret/external_lease.go` and `models/secret/external_event.go`: structs, `db.RegisterModel`, encrypted handle, insert, paginated event listing by connection and by run and job (newest first, `id` as tiebreaker). Column types, indexes and allowed values: `data-model.md` `ExternalSecretLease.TaskID`, `ExternalSecretLease.Kind`, `ExternalSecretLease.Handle`, `ExternalSecretLease.ExpiresUnix`, `ExternalSecretLease.NextActionUnix`, and `data-model.md` `ExternalSecretEvent.OwnerID`, `ExternalSecretEvent.ConnectionID`, `ExternalSecretEvent.ConnectionName`, `ExternalSecretEvent.RepoID`, `ExternalSecretEvent.RunID`, `ExternalSecretEvent.JobID`, `ExternalSecretEvent.Environment`, `ExternalSecretEvent.Kind`, `ExternalSecretEvent.Path`, `ExternalSecretEvent.Key`, `ExternalSecretEvent.Outcome`
- [X] T005 Add migration 370 creating the four tables in `modelmigration/v29/v370.go`, with struct copies that match T002 to T004 exactly including indexes, and register it in `modelmigration/migrations.go` (depends on T002, T003, T004)
- [X] T006 [P] Create `modules/externalsecrets/backend.go` with the interfaces and error values of [contracts/backend-client.md](contracts/backend-client.md), an error type carrying only operation and status, and an HTTP client that applies the "Requests" section there: 10-second timeout, 1 MiB body limit, `egress.NewSecurityPolicy("external-secrets")` transport, `CheckHost` before each call, 3xx treated as a failure (R4, FR-012 to FR-014). Add `MockRootCAs(*x509.CertPool) (restore func())` for tests
- [X] T007 [P] Write table tests in `modules/externalsecrets/path_test.go` for allowed path validation, completed path validation and segment-aware matching, including `payments/*` against `payments-admin/x`, `payments` and `payments/`, plus `..`, `%2e`, `?`, `#`, `\`, control characters and over-long paths
- [X] T008 Implement in `modules/externalsecrets/path.go` the "Completed path" and "Match" rules of `data-model.md` `Reference.Path`, and the allowed path rules of `data-model.md` `ExternalSecretGrant.Paths`, as pure functions (FR-016, FR-017, FR-025; depends on T007)
- [X] T009 [P] Keep `environment` in the stored job payload: add the raw node to `Job` and `Clone` in `modules/actions/jobparser/model.go` with a method returning its literal name, and cover both forms and a round trip through `jobparser.ReadWorkflow` in `modules/actions/jobparser/model_test.go` (R6)
- [X] T010 Run `make test-migration` and `go test ./models/secret/ ./modules/externalsecrets/ ./modules/actions/jobparser/`, and fix what fails in `models/secret/`, `modelmigration/v29/v370.go`, `modules/externalsecrets/` and `modules/actions/jobparser/` (depends on T002 to T009)

**Checkpoint**: Foundation ready. Nothing is visible to users yet

---

## Phase 3: User Story 1 - Connect a backend and grant access (Priority: P1)

**Goal**: Org owners manage connections and grants through settings pages and the API, and see whether the backend is reachable. Only Vault is offered until Phase 11.

**Independent Test**: Create a connection and a grant, then confirm that settings are saved, credentials cannot be read back, reachability is shown, and non-owners are refused.

### Tests for User Story 1

- [X] T011 [P] [US1] Create the imitation TLS backend in `tests/integration/external_secrets_backend_test.go`: Vault health, AppRole and JWT login, KV version 2 read, renew and revoke; settable secrets, status codes and delays; a record of every request and of the highest number of simultaneous requests. It installs its certificate with `MockRootCAs` and allows loopback in `setting.Security.AllowedHostList`
- [X] T012 [P] [US1] Write `TestAPIOrgSecretBackends` in `tests/integration/api_org_secret_backends_test.go`: create, list, edit, disable, check and delete a connection and its grants per [contracts/rest-api.md](contracts/rest-api.md); no credential in any response; 422 for a forbidden address and for an address change without `grant_credentials`; refusal of a non-owner member and of a token without the organization scope; 404 for another organization's IDs and while the setting is off
- [X] T013 [P] [US1] Write tests in `services/externalsecrets/grant_test.go` for the grant validation rules, and for removal of grants when a repository is deleted or transferred and when an organization is deleted

### Implementation for User Story 1

- [X] T014 [US1] Create `services/externalsecrets/identity.go` with functions for the issuer, a connection's audience and a grant's subject, exactly as in [contracts/job-identity.md](contracts/job-identity.md)
- [X] T015 [US1] Add audit actions to `models/audit/action.go` for creating, updating, enabling, disabling and deleting a connection, creating, updating and deleting a grant, a refused reference, and an issued passthrough token, with `organization:` prefixes matching the existing entries (FR-049)
- [X] T016 [US1] Implement creating, updating, enabling, disabling and deleting connections in `services/externalsecrets/connection.go`. Validate `data-model.md` `ExternalSecretConnection.Name`, `ExternalSecretConnection.Type`, `ExternalSecretConnection.AuthMethod`, `ExternalSecretConnection.Address` and `ExternalSecretConnection.Config`, and raise `ExternalSecretConnection.Version` as defined there. Narrower for now: only type `vault` is accepted. Call `CheckHostIPs` on save and return a "not allowed" error the UI can translate. For stored credentials, apply an address or config change and the replacement credentials of all grants in one transaction, or refuse it (R13, FR-008). Deleting removes the grants and leaves lease rows. Record audit events after commit (depends on T014, T015)
- [X] T017 [US1] Implement creating, updating and deleting grants in `services/externalsecrets/grant.go` with audit events. Apply the "Validation" list of the grant section to `data-model.md` `ExternalSecretGrant.RepoID`, `ExternalSecretGrant.Paths`, `ExternalSecretGrant.Role` and `ExternalSecretGrant.Credential`, and raise `ExternalSecretGrant.Version` on every change. Reject environment, refs and passthrough role until US6 and US9 add them (FR-015, FR-037; depends on T016)
- [X] T018 [US1] Remove grants when the owner or repository goes away: by repository in `services/repository/delete.go` and in `transferOwnership` in `services/repository/transfer.go`, and connections with their grants in `deleteOrganization` in `services/org/org.go`, each inside the existing transaction and without touching lease rows (FR-019; depends on T017)
- [X] T019 [P] [US1] Implement `Check` for Vault in `modules/externalsecrets/vault.go` per the "Check" rules in [contracts/backend-client.md](contracts/backend-client.md), sending no credentials, with cases for each status in `modules/externalsecrets/vault_test.go`
- [X] T020 [US1] Implement the reachability check in `services/externalsecrets/check.go`: one connection on request, all enabled connections in the periodic run, storing only the values of `data-model.md` `ExternalSecretConnection.CheckStatus` and the time (FR-010; depends on T019)
- [X] T021 [US1] Register `check_external_secret_backends`, every 10 minutes, in `services/cron/tasks_actions.go`, doing nothing while the setting is off, with its `admin.dashboard.` name in `options/locale/locale_en-US.json` (depends on T020)
- [X] T022 [P] [US1] Define connection and grant response, create and edit types in `modules/structs/org_secret_backend.go` per [contracts/rest-api.md](contracts/rest-api.md), with all edit fields optional, and register them in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/org.go`
- [X] T023 [US1] Implement the handlers for all routes except `activity` in `routers/api/v1/org/secret_backend.go`, register them under `/orgs/{org}/actions/secret-backends` in `routers/api/v1/api.go` with `reqToken()`, `reqOrgOwnership()` and a 404 while the setting is off, then run `make generate-swagger` (FR-051; depends on T017, T020, T022)
- [X] T024 [US1] Add the settings pages: handlers in `routers/web/org/setting/secret_backends.go`, forms in `services/forms/org.go`, owner-only routes under `/settings/actions/secret-backends` in `routers/web/web.go`, templates `templates/org/settings/secret_backend_list.tmpl`, `templates/org/settings/secret_backend_edit.tmpl` and `templates/org/settings/secret_backend_grant.tmpl`, a link in `templates/org/settings/navbar.tmpl` shown only while the setting is on, and strings in `options/locale/locale_en-US.json`. Show issuer and audience on the connection and the subject on each grant, ready to copy. Show only whether a credential is set, and ask for every grant's credential again when the address changes (FR-004, FR-009; depends on T017, T020)
- [X] T025 [US1] Show only the fields for the chosen type and authentication method in `web_src/js/features/org-secret-backends.ts`, registered in `web_src/js/index.ts` (depends on T024)
- [X] T026 [US1] Write `tests/e2e/org-secret-backends.test.ts`, one test that adds a connection and a grant through the pages, checks that field visibility follows the authentication method, and checks that the credential is not shown again. Enable `EXTERNAL_SECRETS` and allow loopback in the `app.ini` written by `tools/test-e2e.sh` (depends on T025)

**Checkpoint**: Owners can configure Vault access. Workflows cannot use it yet

---

## Phase 4: User Story 2 - Use an external secret in a workflow (Priority: P1)

**Goal**: A job receives the values of its references at start, masked like stored secrets, or fails before its first step.

**Independent Test**: With one connection and one grant, run a job that uses a reference and confirm it receives the right value, that the value is in `Task.Secrets` and so masked, and that it is found nowhere in Gitea's storage. This story uses a stored credential. Job identity follows in US5.

**⚠️ Do not enable the setting on a shared instance before US3 is complete.** Until then fork pull requests are not refused.

### Tests for User Story 2

- [X] T027 [P] [US2] Write tests in `modules/actions/jobparser/external_secrets_test.go`: rewriting plain, quoted, multi-line, aliased and nested `${{ }}` forms and calls inside larger expressions; encode and decode round trip; collection from a job payload including workflow `env`; specific errors for a non-literal connection or key and a wrong argument count; every allowed and refused position in [contracts/workflow-syntax.md](contracts/workflow-syntax.md); refusal of encoded names in a caller's `secrets:` map. Results must not depend on the setting
- [X] T028 [P] [US2] Add placeholder tests to `modules/externalsecrets/path_test.go`: each accepted placeholder, `gitea.` in place of `github.`, refused contexts, functions and operators, and values that are empty, `.`, `..`, not scalar, or contain `/`, `%2f` or `${{`
- [X] T029 [P] [US2] Write `TestExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with a mock runner, one organization and subtests for: value delivered; `inputs` in the path; path outside the grant with no backend request; missing path and missing key; unknown and ungranted connection giving the same message; reusable workflow with and without `secrets: inherit`, using the calling repository's grants; repository of a user; setting off; failure of one of several references delivering nothing and revoking the session; job without references unchanged. Search all database tables and the log for the value (SC-006). Also cover a slow backend: `FetchTask` returns within its limit without a task, and a later poll delivers the job once

### Implementation for User Story 2

- [X] T030 [P] [US2] Implement AppRole login, `Read`, `Handle` and `Release` in `modules/externalsecrets/vault.go`, with KV version 2 detection and the status mapping of [contracts/backend-client.md](contracts/backend-client.md). Return `ErrInvalidValue` for a response carrying a lease. Extend `modules/externalsecrets/vault_test.go` with one case per mapping row and check that errors never contain the response body or credential
- [X] T031 [US2] Implement the rewrite, decode, collect and position checks in `modules/actions/jobparser/external_secrets.go` with `exprparser.NewExprLexer`, following R1 and the rules of `data-model.md` `Reference.Kind` (`ext` only for now), `Reference.Connection`, `Reference.Path` and `Reference.Key`. Call the rewrite from `resolveYamlAliases` in `modules/actions/jobparser/aliases.go`, the position check from `ValidateWorkflowStatic` in `modules/actions/jobparser/validate.go`, and refuse encoded names in `ParseCallerSecrets` in `modules/actions/jobparser/workflow_call.go` (FR-022, FR-023; depends on T027)
- [X] T032 [US2] Implement placeholder completion in `modules/externalsecrets/path.go`: values come in as maps, are checked against the "Placeholder values" rule of `data-model.md` `Reference.Path`, and are inserted as text in a single pass (FR-024; depends on T028)
- [X] T033 [US2] Implement `services/externalsecrets/resolve.go`. Input: organization, repository, job details, references with completed paths, and a function supplying a login identity. Look up connections by name, choose the repository grant, else the all-repositories grant, and check every path before contacting any backend. Then log in once per connection, read each path once, pick the keys, check the "Value" rule of the data model's Reference section, and release every session before returning. Return all values or none, plus a reason per reference (FR-017, FR-020, FR-021, FR-038, R9; depends on T030, T032)
- [X] T034 [US2] Record one event per reference in `services/externalsecrets/resolve.go`, using the values of `data-model.md` `ExternalSecretEvent.Kind` and `ExternalSecretEvent.Outcome` and marking a repeated path as reused. Record refusals in the audit log with the triggering user as actor (FR-048, FR-049; depends on T033)
- [X] T035 [US2] Create `services/actions/external_secrets.go` with the job side of resolution: detect references in a job payload; stop with `disabled` while the setting is off; require `secrets: inherit` from every caller up the `ParentJobID` chain; build placeholder values from `getInputsForJob`, `actions_model.GetVariablesOfRun`, the job's own matrix values, and the repository name, owner name and declared environment from Gitea's records; call the resolver with a 30-second deadline (FR-026; depends on T009, T031, T034)
- [X] T036 [US2] Add failure handling to `services/actions/external_secrets.go`: write one line per failed reference to the task log in the wording of [contracts/workflow-syntax.md](contracts/workflow-syntax.md#errors) with the path as written, call `StopTask` with `StatusFailure`, archive the log as `stopTasks` in `services/actions/clear_tasks.go` does, then `notifyAndEmitFinishedJobs`. Never call `ReleaseTaskForRunner` for a refused or failed reference (FR-029, R11; depends on T035)
- [X] T037 [US2] Add the pending task store to `services/actions/external_secrets.go` per R2: one in-memory entry per runner, resolution in a goroutine tied to the shutdown context rather than the request, waiting up to 3 seconds, reading the task again before delivery and dropping it if it no longer runs, and after 60 seconds undelivered releasing it with `releaseTaskForRunnerCleanup`. An entry is removed only when handed to a live request. Unit test delivery, cancellation and expiry in `services/actions/external_secrets_test.go` with `testing/synctest` (depends on T036)
- [X] T038 [US2] Change `PickTask` and `TryPickTask` in `services/actions/task.go` to hand a claimed job with references to the pending store and give back the pick slot before waiting. Merge the resolved values into `Task.Secrets` last. Keep the commit status and notifications of a claimed job on both paths, and leave jobs without references on the existing path (FR-003, FR-028; depends on T037)
- [X] T039 [US2] Check for a pending task at the start of `FetchTask` in `routers/api/actions/runner/runner.go`, before the tasks version comparison. While one exists, wait for it, offer no other job, and if it is not ready return no task with the runner's old version (depends on T038)
- [X] T040 [US2] Delete events with their run in `DeleteRun` in `services/actions/cleanup.go` and with their repository in `services/repository/delete.go`, and extend `services/actions/cleanup_test.go` (FR-048; depends on T034)

**Checkpoint**: References work with Vault AppRole credentials

---

## Phase 5: User Story 3 - Keep secrets away from untrusted contributors (Priority: P1)

**Goal**: Runs for fork pull requests, and runs triggered by them, never reach a backend.

**Independent Test**: Open fork pull requests that use references under each pull request trigger, with and without approval, and confirm that no backend is contacted and no value is delivered. Passthrough is covered in US9.

### Tests for User Story 3

- [X] T041 [P] [US3] Add an untrusted-run test to `tests/integration/actions_external_secrets_test.go`: `pull_request` before and after approval and after a re-run, `pull_request_target`, a `workflow_run` run triggered by the fork run, and one more link in that chain. Each fails with the untrusted-run message and the imitation backend records no request. A fork pull request without references still runs (SC-004)
- [X] T042 [P] [US3] Add table tests for the trust check to `services/actions/external_secrets_test.go`, including a chain whose triggering run was deleted and a payload that cannot be read, both untrusted

### Implementation for User Story 3

- [X] T043 [US3] Implement the trust check in `services/actions/external_secrets.go` per R7: `IsForkPullRequest`, then a walk through `GetWorkflowRunEventPayload` that fails closed and is bounded. Run it directly after the setting check and before any placeholder, grant or backend work. Record `untrusted_run` events and audit entries (FR-030; depends on T041, T042)

**Checkpoint**: Safe for repositories that accept fork pull requests

---

## Phase 6: User Story 4 - Rotation and revocation take effect at once (Priority: P1)

**Goal**: Every job start reads current values, and backend trouble ends in a clear failure, never in an old value or an endless queue.

**Independent Test**: Run a job, rotate the secret, immediately start another job, and confirm it gets the new value. Repeat after deleting the secret and after withdrawing backend access.

### Tests for User Story 4

- [X] T044 [P] [US4] Add rotation subtests to `tests/integration/actions_external_secrets_test.go`: new value for the next job and for a re-run; failure after deletion and after withdrawn access; an unreachable backend failing the job without requeuing it; two repositories with the same path causing two separate logins and reads; one read for a path used several times in a job; a removed or narrowed grant refusing a re-run (FR-021, FR-039, FR-040)
- [X] T045 [P] [US4] Write `modules/externalsecrets/retry_test.go` with `testing/synctest`: which results are retried per [contracts/backend-client.md](contracts/backend-client.md#status-mapping), stopping at the deadline, never more than 10 simultaneous requests per connection for 200 callers, and waiting for a slot counting toward the deadline (SC-009)

### Implementation for User Story 4

- [X] T046 [US4] Implement in `modules/externalsecrets/retry.go` the exponential backoff with jitter and the limit of 10 simultaneous requests per connection and process, keyed by connection ID, and use both for login and read in `services/externalsecrets/resolve.go`. Hold a slot only during a request, not during backoff (R10, FR-031, FR-032; depends on T044, T045)

**Checkpoint**: Rotation, revocation and outages behave as specified

---

## Phase 7: User Story 5 - The backend can tell who is reading (Priority: P1)

**Goal**: Each job logs in with its own short-lived signed identity, which no job can obtain for itself.

**Independent Test**: Resolve the same path from two repositories and confirm that the backend records two distinct identities and can permit one while denying the other.

### Tests for User Story 5

- [X] T047 [P] [US5] Write `services/actions/external_secrets_identity_test.go`: claims, subject, audience, lifetime and `purpose` per [contracts/job-identity.md](contracts/job-identity.md), no `environment` claim for a repository grant even if the job declares one, and a signing key different from the existing one
- [X] T048 [P] [US5] Add an identity test to `tests/integration/actions_external_secrets_test.go`: the imitation backend verifies the token against the published keys, permits one repository and denies the other, and a job with `id-token: write` gets 401 from `/api/actions/oidc/token` for a reserved audience in any letter case. Both discovery routes return 404 while the setting is off

### Implementation for User Story 5

- [X] T049 [US5] In `services/actions/oidc.go`, split out the shared claims and the key loading so a second issuer can use them, and refuse an audience starting with the reserved prefix in `CreateOIDCToken`, compared case-insensitively and whether or not the setting is on (FR-036)
- [X] T050 [US5] Create the identity in `services/actions/external_secrets_identity.go`: key file `jwt/actions_external_secrets.pem`, claims and a new token for each login. Pass it to the resolver from `services/actions/external_secrets.go` (FR-035; depends on T047, T049)
- [X] T051 [P] [US5] Serve the discovery document and keys under `/external-secrets` in `routers/api/actions/oidc.go` and `routers/api/actions/actions.go`, sharing code with the existing handlers (depends on T050)
- [X] T052 [US5] Add job identity login to `modules/externalsecrets/vault.go`, and use the grant's role or the connection's default role in `services/externalsecrets/resolve.go` (depends on T048, T050)

**Checkpoint**: All P1 stories work. This is the smallest version worth trying in a pilot

---

## Phase 8: User Story 6 - Restrict production secrets to an environment (Priority: P2)

**Goal**: An environment grant applies only to jobs declaring that environment on a named ref that is protected now.

**Independent Test**: Create an environment grant for `production` on `main`, then run the same job from `main` and from a feature branch.

### Tests for User Story 6

- [X] T053 [P] [US6] Add environment grant cases to `tests/integration/api_org_secret_backends_test.go` and `services/externalsecrets/grant_test.go`: `environment` and `refs` saved and returned with the matching subject, refs required with an environment and refused without, invalid patterns refused, both fields fixed or editable as the contract states
- [X] T054 [P] [US6] Write grant selection tests in `services/externalsecrets/resolve_test.go`: environment over repository over all repositories, no combining of paths, fallback when the conditions do not hold; and an integration subtest in `tests/integration/actions_external_secrets_test.go` for protected `main`, a feature branch, `pull_request` and `pull_request_target` from the same repository, `main` after protection is removed, no declared environment, and an allowed protected tag

### Implementation for User Story 6

- [X] T055 [US6] Select environment grants in `services/externalsecrets/resolve.go` per R6: names compared without case, no pull request events, the run's ref matching a pattern, and `git_model.IsRefProtected` true at that moment. Supply the declared environment, event and ref from `services/actions/external_secrets.go`. Set the event's environment and the identity's `environment` claim and subject only when such a grant applied (FR-018; depends on T054)
- [X] T056 [US6] Accept and validate `data-model.md` `ExternalSecretGrant.Environment` and `ExternalSecretGrant.Refs` in `services/externalsecrets/grant.go`, add both to `modules/structs/org_secret_backend.go`, `routers/api/v1/org/secret_backend.go`, `services/forms/org.go`, `routers/web/org/setting/secret_backends.go`, `templates/org/settings/secret_backend_grant.tmpl` and `options/locale/locale_en-US.json`, and run `make generate-swagger` (depends on T053, T055)

**Checkpoint**: Production paths can be limited to protected refs

---

## Phase 9: User Story 7 - Leased credentials last as long as the job (Priority: P2)

**Goal**: Leases are separate per job, renewed while it runs and released when it ends, even across restarts and outages.

**Independent Test**: Run a job longer than the lease period, confirm the credential keeps working, then end jobs by success, failure, cancellation and runner loss and confirm the backend shows each lease withdrawn.

### Tests for User Story 7

- [X] T057 [P] [US7] Write `services/externalsecrets/lease_test.go` for the state table of [data-model.md](data-model.md#externalsecretlease): one case per condition that ends a lease, `Cancelling` staying active, renewal under half the period, backoff up to 60 seconds, deletion on release or expiry, a second worker not claiming the same row, and everything released while the setting is off
- [X] T058 [P] [US7] Add a lease test to `tests/integration/actions_external_secrets_test.go`, extending the imitation backend with leased paths: two jobs get different leases; the lease ends after success, failure, cancellation, runner loss and an undelivered task; a failed release is retried; a disabled connection or removed grant releases it. Run the sync function directly instead of waiting

### Implementation for User Story 7

- [X] T059 [US7] Add claiming to `models/secret/external_lease.go`: a conditional `UPDATE` on `data-model.md` `ExternalSecretLease.NextActionUnix` that only one worker can win, and queries for due rows (depends on T057)
- [X] T060 [P] [US7] Implement `Renew` for the session and its leases in `modules/externalsecrets/vault.go`, return lease IDs and periods in the handle, and stop refusing leased responses. Extend `modules/externalsecrets/vault_test.go`
- [X] T061 [US7] Save a lease row directly after login and before any read in `services/externalsecrets/resolve.go`, with contents limited by `data-model.md` `ExternalSecretLease.Handle` and `ExternalSecretLease.Kind`. Release and delete it at once if no read returned a lease or any reference failed. In `services/actions/external_secrets.go`, release the leases of an undelivered task before the job returns to the queue. Set the event's leased flag (FR-041, FR-042; depends on T059, T060)
- [X] T062 [US7] Implement the sync in `services/externalsecrets/lease.go` per R8: derive the state of each due row, renew or release it, and record `renew` and `release` events. A failed renewal is recorded and does not stop the job (FR-040, FR-043; depends on T061)
- [X] T063 [US7] Register `sync_external_secret_leases`, every 30 seconds, in `services/cron/tasks_actions.go` whenever Actions is enabled, even with the setting off, with its name in `options/locale/locale_en-US.json` (SC-008; depends on T062)

**Checkpoint**: Dynamic database credentials work for long jobs

---

## Phase 10: User Story 8 - See what was read (Priority: P2)

**Goal**: Owners see a connection's activity, and Actions writers see a job's references and why one was refused. Recording itself was added in T016, T017, T034, T043 and T062.

**Independent Test**: Run jobs that succeed, are refused and fail at the backend, then confirm each appears in the connection's activity and the job summary, without any secret value.

### Tests for User Story 8

- [X] T064 [P] [US8] Add activity cases to `tests/integration/api_org_secret_backends_test.go`: fields per the contract, newest first, `page`, `limit` and `X-Total-Count`, refusal of non-owners, events kept after their connection is deleted, and audit entries for each connection and grant change without credentials
- [X] T065 [P] [US8] Add view cases to `tests/integration/actions_external_secrets_test.go`: the run page data has the references for a writer, and has no such field for a reader or a signed-out visitor of a public repository

### Implementation for User Story 8

- [X] T066 [US8] Add the activity type to `modules/structs/org_secret_backend.go` and `routers/api/v1/swagger/org.go`, and `GET /{id}/activity` to `routers/api/v1/org/secret_backend.go` and `routers/api/v1/api.go`, then run `make generate-swagger` (depends on T064)
- [X] T067 [P] [US8] Add the activity page in `templates/org/settings/secret_backend_activity.tmpl` with handler, route and strings in `routers/web/org/setting/secret_backends.go`, `routers/web/web.go` and `options/locale/locale_en-US.json`, linked from the connection page
- [X] T068 [US8] Return the references of the shown jobs and their outcomes, and failed renewals as warnings, from `routers/web/repo/actions/view.go`, only if the user can write to Actions (FR-043, FR-050; depends on T065)
- [X] T069 [US8] Show the list below the job summaries in `web_src/js/components/RepoActionView.vue`, with types in `web_src/js/modules/gitea-actions.ts`, the default in `web_src/js/components/ActionRunView.ts`, and strings passed through `templates/repo/actions/view_component.tmpl`, `web_src/js/features/repo-actions.ts` and `options/locale/locale_en-US.json` (depends on T068)

**Checkpoint**: Security review and troubleshooting need no database access

---

## Phase 11: AWS Secrets Manager (FR-005)

**Purpose**: The second backend required for 1.29. Applies to US1, US2 and US5, and is needed for AWS passthrough in US9. The plan allows moving it to 1.30, which needs product agreement.

- [X] T070 [P] Move the SigV4 signing from `services/migrations/codecommit.go` to `modules/util/awssigv4/awssigv4.go`, taking service, region, signed headers and an optional session token, with a published AWS test vector in `modules/util/awssigv4/awssigv4_test.go`. CodeCommit requests must stay identical
- [X] T071 [P] Write `modules/externalsecrets/aws_test.go`: the AWS rows of the status mapping decided by error name, JSON and plain string secrets with the `value` key, `SecretBinary`, `sts_address` default and override, and no use of credentials from the host's environment
- [X] T072 Implement `modules/externalsecrets/aws.go` per [contracts/backend-client.md](contracts/backend-client.md): `Check`, `AssumeRoleWithWebIdentity` with the session name from [contracts/job-identity.md](contracts/job-identity.md#aws), signed `GetSecretValue`, and no handle, because AWS sessions cannot be released (depends on T070, T071)
- [X] T073 Accept type `aws_secrets_manager` in `services/externalsecrets/connection.go`, `services/externalsecrets/grant.go`, `services/externalsecrets/check.go` and `services/externalsecrets/resolve.go`, following the AWS settings of `data-model.md` `ExternalSecretConnection.Config` and the AWS keys of `data-model.md` `ExternalSecretGrant.Credential` (depends on T072)
- [X] T074 [P] Offer AWS in `modules/structs/org_secret_backend.go`, `routers/api/v1/org/secret_backend.go`, `services/forms/org.go`, `routers/web/org/setting/secret_backends.go`, `templates/org/settings/secret_backend_edit.tmpl`, `templates/org/settings/secret_backend_grant.tmpl`, `web_src/js/features/org-secret-backends.ts` and `options/locale/locale_en-US.json`, and run `make generate-swagger` (depends on T073)
- [X] T075 [P] Extend `tests/integration/external_secrets_backend_test.go` with STS and Secrets Manager, and add one subtest per authentication method to `tests/integration/actions_external_secrets_test.go` (depends on T073)

**Checkpoint**: Both backends of release 1.29 work

---

## Phase 12: User Story 9 - Let a tool talk to the backend itself (Priority: P3)

**Goal**: With an owner's opt-in on a grant, a job receives a short-lived token for a dedicated backend role.

**Independent Test**: Enable passthrough on one grant, confirm its job gets a token limited to the grant's backend role that stops working after the job, and that a repository without passthrough gets none.

### Tests for User Story 9

- [X] T076 [P] [US9] Add `ext_token` cases to `modules/actions/jobparser/external_secrets_test.go`: one and two arguments, unknown fields, and the same allowed positions as references
- [X] T077 [P] [US9] Add passthrough grant cases to `services/externalsecrets/grant_test.go`: refused for all repositories and for stored credentials, role different from the grant's and connection's own and unique within the connection, and an AWS session policy over 2,048 characters refused. Also check that a later change of the connection's default role or another grant's role cannot create a clash
- [X] T078 [P] [US9] Add a passthrough test to `tests/integration/actions_external_secrets_test.go`: no passthrough role fails before the first step; a fork pull request fails without a backend request; a Vault token is delivered, differs from the resolution session, and is revoked after the job; a batch token living over 15 minutes is refused; all AWS fields come from one 15-minute session

### Implementation for User Story 9

- [X] T079 [US9] Accept `secrets.ext_token(...)` in `modules/actions/jobparser/external_secrets.go` as kind `ext_token` of `data-model.md` `Reference.Kind`, with the field name in `Reference.Key` (depends on T076)
- [X] T080 [P] [US9] Add passthrough logins and `PassthroughFields` to `modules/externalsecrets/vault.go`, refusing batch tokens that live over 15 minutes, and to `modules/externalsecrets/aws.go`, with a 900-second session and a session policy limited to the grant's paths plus `kms:Decrypt` through Secrets Manager (R12, FR-045, FR-047)
- [X] T081 [US9] Issue passthrough tokens in `services/externalsecrets/resolve.go`: one separate login per job and connection with `purpose` set to `passthrough` and the grant's passthrough role, after all grant checks. Save a Vault token as a `passthrough` lease row before using it, and record a `passthrough` event and audit entry (FR-046; depends on T078, T079, T080)
- [X] T082 [US9] Release `passthrough` rows and renew them while the job runs in `services/externalsecrets/lease.go`, extending `services/externalsecrets/lease_test.go` (depends on T081)
- [X] T083 [US9] Accept `data-model.md` `ExternalSecretGrant.PassthroughRole` in `services/externalsecrets/grant.go`, with the matching check for a changed default role in `services/externalsecrets/connection.go`. Add it to `modules/structs/org_secret_backend.go`, `routers/api/v1/org/secret_backend.go`, `services/forms/org.go`, `routers/web/org/setting/secret_backends.go`, `templates/org/settings/secret_backend_grant.tmpl` and `options/locale/locale_en-US.json`. State beside the field that the job can read everything the role permits, not only the grant's paths. Run `make generate-swagger` (FR-044, FR-045; depends on T077, T081)

**Checkpoint**: All user stories work

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T084 [P] Write the user documentation for the separate `gitea.com/gitea/docs` repository (R15): connecting Vault and AWS, least-privilege policies from [contracts/job-identity.md](contracts/job-identity.md), workflow syntax, the limits under Edge Cases in [spec.md](spec.md), lease periods under one minute being unsupported, sharing `jwt/` between instances, and the `EXTERNAL_SECRETS` text copied exactly from `custom/conf/app.example.ini` into the cheat sheet. Open the companion PR with a `WIP:` title only when the user asks for it (FR-052)
- [X] T085 [P] Measure SC-007 and SC-009 with the imitation backend as described in [quickstart.md](quickstart.md#performance), and record the results in the PR description. Do not commit a timing test
- [X] T086 Review every error, log call, event and audit entry in `modules/externalsecrets/`, `services/externalsecrets/` and `services/actions/external_secrets.go` for values, tokens, credentials or response content (FR-007, FR-034, SC-006)
- [X] T087 Run `TestExternalSecrets`, `TestAPIOrgSecretBackends` and the migration tests on PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`
- [X] T088 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates`, `make swagger-check` and the automated checks of [quickstart.md](quickstart.md#automated-checks)
- [X] T089 Work through all manual scenarios and the stored value search in [quickstart.md](quickstart.md) with a real runner and Vault, including the masking of multi-line values (FR-033), and test AWS once against a real account. Report any scenario that could not be run **Result**: not run against a real AWS account, none was available. See [review-handoff.md](review-handoff.md)
- [X] T090 Give the security review the "Deviations from the PRD" table in [spec.md](spec.md), the "Spec Interpretations" table in [plan.md](plan.md) and the decisions at the top of this file

---

## Dependencies & Execution Order

### Phase order

```text
Setup ─> Foundational ─> US1 ─> US2 ─┬─> US3
                                     ├─> US4
                                     ├─> US5 ─> US6
                                     └─> US7 ─> US8
                              US5 ─> AWS
                        US7 + AWS ─> US9
                              all ─> Polish
```

- **US1**: only needs the foundation.
- **US2**: needs the connection and grant services of US1 (T016, T017), not its pages.
- **US3 and US4**: need US2 only, and can be done in either order. US3 must be complete before anyone enables the setting on a shared instance.
- **US5**: needs US2. Job identity connections can be saved after US1 but resolve only from here on.
- **US6**: needs US5, because an environment grant changes the subject and claims.
- **US7**: needs US2.
- **US8**: needs US2. Its renewal warnings need US7.
- **AWS**: needs US1, US2 and US5.
- **US9**: needs US5 and US7. Its AWS parts also need the AWS phase. If AWS moves to 1.30, drop those parts of T077, T078 and T080.

### Within a story

Tests first, then `modules/`, `models/`, `services/`, `routers/`, and pages last.

### Shared files

Tasks in different stories often edit the same file, so [P] applies only within a phase. Agree on an order for:

- `services/externalsecrets/resolve.go`: US2, US4, US5, US6, US7, AWS, US9
- `services/actions/external_secrets.go`: US2, US3, US5, US6, US7
- `modules/externalsecrets/vault.go`: US1, US2, US5, US7, US9
- `tests/integration/actions_external_secrets_test.go`: every story from US2 on
- `options/locale/locale_en-US.json`: every story with pages or cron tasks

---

## Parallel Examples

```text
Foundational  T002, T003, T004, T006, T007 and T009 together, then T005 and T008
US1           T011, T012 and T013 together. T019 and T022 beside T014 to T018
US2           T027, T028 and T029 together. T030 beside T031 and T032
US3           T041 and T042 together
US4           T044 and T045 together
US5           T047 and T048 together. T051 beside T052 once T050 is done
US6           T053 and T054 together
US7           T057 and T058 together. T059 beside T060
US8           T064 and T065 together. T067 beside T066 and T068
AWS           T070 and T071 together. T074 beside T075
US9           T076, T077 and T078 together. T080 beside T079
Polish        T084 and T085 together
```

With several people, once US2 is done: one on US3 and US4, one on US5 and US6, one on US7 and US8.

---

## Implementation Strategy

### MVP

User Story 1 alone lets owners configure access but gives workflows nothing to use. The smallest useful and safe version is **all five P1 stories**, phases 1 to 7:

1. Foundation and US1. Validate that non-owners are refused and credentials are never returned.
2. US2, with the setting on only in development.
3. US3. **Stop and validate** that no fork pull request reaches the backend.
4. US4 and US5. **Stop and validate** with a pilot backend.

### Incremental delivery

Each phase can be merged on its own with the setting off by default. After the MVP: US6, US7, US8, AWS, US9, polish. Announce the feature only after polish.

If the feature freeze on 5 February 2027 comes too close, move AWS and US9 to 1.30 first, as the plan says.

---

## Notes

- Commit after each task or logical group, using Conventional Commits and the `Assisted-by` trailer from `AGENTS.md`.
- Stop at any checkpoint to validate the story on its own.
