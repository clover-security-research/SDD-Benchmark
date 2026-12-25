---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan has a test strategy and requires a test for each security invariant. Unit tests belong to the task that adds the logic. Integration and e2e tests have their own tasks.

**Organization**: Tasks are grouped by user story. Stories 1, 2 and 3 must be released together.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with the other [P] tasks next to it (different files, no dependency on unfinished tasks)
- **[Story]**: the user story from spec.md
- "R1" to "R14" are decisions in [research.md](research.md). "Invariant 1" to "7" are the [security invariants](plan.md#security-invariants) in plan.md
- A field written as `table.column` after "data-model.md" follows the type, limits and validation defined there

## Conventions for every task

- Before the first Go, template, TypeScript or test change, read the matching guide: `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`.
- Run `make fmt` after `.go` edits and the matching linter (`make lint-go`, `lint-js`, `lint-css`, `lint-templates`) before a task is done. New `.go` files carry a 2026 copyright header, or the current year if later.
- `go.mod` must not change (R10).
- Text for users goes in `options/locale/locale_en-US.json` only. Tasks that touch that file, `services/actions/external_secret.go` or `services/actions/task.go` are not parallel with each other.
- Errors, logs, traces, queue items and audit events never contain a value, credential, session token or backend response text (invariant 4).

---

## Phase 1: Setup

**Purpose**: Configuration and the shared signing helper

- [X] T001 [P] Add `ExternalSecrets bool` (`EXTERNAL_SECRETS`, default false) and `ExternalSecretsTimeout` (`EXTERNAL_SECRETS_TIMEOUT`, default 4s) to `modules/setting/actions.go`, rejecting a timeout that is not positive. Document both in `custom/conf/app.example.ini` with the text from plan.md "Configuration", and extend `modules/setting/actions_test.go`
- [X] T002 [P] Move the SigV4 signing out of `callAPI` in `services/migrations/codecommit.go` into a new `modules/auth/awssig/awssig.go`. It takes the request, body, region, service, access key, secret key, optional session token (`X-Amz-Security-Token`) and time. Make `codecommit.go` use it with unchanged behavior. Test it in `modules/auth/awssig/awssig_test.go` against published AWS test vectors, and run `TestCodeCommitDownloadRepo`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, workflow syntax, path rules and run trust. Nothing is visible to users yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T003 Add migration 370 in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`. It creates the six tables in data-model.md and adds `action_run.external_secret_trust` (data-model.md) using `SyncWithOptions` with the `IgnoreDrop...` options. Test in `modelmigration/v29/v370_test.go` that the tables and indexes exist and that existing runs get `0`
- [X] T004 [P] Create the `Backend` model and its queries (get by ID and owner, get by owner and name, paginated list with `id` as tiebreaker, insert, update with explicit columns, delete) in `models/secretbackend/backend.go`, registered with `db.RegisterModel`. Columns per data-model.md: `secret_backend.uid`, `secret_backend.owner_id`, `secret_backend.name`, `secret_backend.lower_name`, `secret_backend.type`, `secret_backend.endpoint`, `secret_backend.auth_method`, `secret_backend.config`, `secret_backend.credential`, `secret_backend.is_enabled`, `secret_backend.allow_passthrough`, `secret_backend.health_status`, `secret_backend.health_checked_unix`, `secret_backend.created_unix`, `secret_backend.updated_unix`. Encrypt and decrypt the credential with `modules/secret` and `setting.SecretKey`
- [X] T005 [P] Create the `Grant` and `GrantRepo` models and queries (list by backend with repositories, insert and replace with repositories in one transaction, delete, remove by repository) in `models/secretbackend/grant.go`. Columns per data-model.md: `secret_backend_grant.backend_id`, `secret_backend_grant.environment_id`, `secret_backend_grant.all_repos`, `secret_backend_grant.paths`, `secret_backend_grant.role`, `secret_backend_grant_repo.grant_id`, `secret_backend_grant_repo.repo_id`
- [X] T006 [P] Create the `Environment` model and queries (list and get by backend, insert, update, delete, is it used by a grant) in `models/secretbackend/environment.go`. Columns per data-model.md: `secret_backend_environment.backend_id`, `secret_backend_environment.name`, `secret_backend_environment.branches`, `secret_backend_environment.tags`, `secret_backend_environment.require_protected`
- [X] T007 [P] Create the `Lease` model struct and its state and kind constants in `models/secretbackend/lease.go`. Columns per data-model.md: `secret_backend_lease.backend_id`, `secret_backend_lease.grant_id`, `secret_backend_lease.task_id`, `secret_backend_lease.repo_id`, `secret_backend_lease.paths`, `secret_backend_lease.kind`, `secret_backend_lease.target`, `secret_backend_lease.handle`, `secret_backend_lease.state`, `secret_backend_lease.expires_unix`, `secret_backend_lease.next_action_unix`, `secret_backend_lease.attempts`. Queries follow in T053
- [X] T008 [P] Create the `Resolution` model, outcome constants, bulk insert and list-by-run query in `models/secretbackend/resolution.go`. Columns per data-model.md: `secret_backend_resolution.repo_id`, `secret_backend_resolution.run_id`, `secret_backend_resolution.job_id`, `secret_backend_resolution.task_id`, `secret_backend_resolution.backend_name`, `secret_backend_resolution.path`, `secret_backend_resolution.secret_key`, `secret_backend_resolution.outcome`, `secret_backend_resolution.reason`, `secret_backend_resolution.created_unix`
- [X] T009 Add `models/secretbackend/main_test.go` and tests for name uniqueness ignoring case, lists scoped to one owner, and replacing and removing grant repositories in `models/secretbackend/backend_test.go` and `models/secretbackend/grant_test.go` (depends on T004, T005)

### Syntax, paths and trust

- [X] T010 [P] Define the closed set of reasons in data-model.md "Reasons", their outcome (`denied` or `failed`) and an error type carrying only a reason in `modules/secretbackend/reason.go`
- [X] T011 [P] Implement the [path rules](contracts/workflow-syntax.md#path-rules) in `modules/secretbackend/path.go`: check one substituted part, check a final path, validate a grant pattern (exact or final `/*`, plus the Vault prefixes rejected in data-model.md for `secret_backend_grant.paths`), and match a path to a pattern. Reject, never clean. Cover traversal, encoded separators, wildcards, control characters, the length limit and `a/b/*` not matching `a/b` or `a/bc` in `modules/secretbackend/path_test.go`
- [X] T012 Find and normalize references in `modules/actions/jobparser/external_secret.go`, called from `resolveYamlAliases` in `modules/actions/jobparser/aliases.go` (R1). Locate calls with `exprparser.NewExprLexer` token offsets, and rewrite `secrets.ext(...)` and `secrets.ext_token(...)` to the index form. Accept the already normalized form, since stored payloads are parsed again. Leave scalars without a reference untouched. Make the workflow invalid for wrong argument counts, non-literal connection or key, a forbidden context in the path, or a disallowed place, per [workflow-syntax.md](contracts/workflow-syntax.md)
- [X] T013 Test T012 in `modules/actions/jobparser/external_secret_test.go`: every allowed and rejected place, references inside larger expressions, a nested `${{ }}`, case rules, the round trip through `SingleWorkflow.Marshal` and `ParseRawSingleWorkflow`, and byte-identical output for the existing testdata without references (FR-013)
- [X] T014 Add to `modules/actions/jobparser/external_secret.go`: list a job's references with their location (`steps[2].env.DB_PASSWORD`), evaluate a path with the contexts allowed by R2, and replace each reference by `secrets.GITEA_EXT_<n>` including references in the workflow-level `env`. Check each part and then the joined path with `modules/secretbackend/path.go` (invariant 2). Test two input values giving two paths, `../other-team`, empty values including `github.token`, and `db-${{ inputs.region }}` in `modules/actions/jobparser/external_secret_test.go` (depends on T012, T011)
- [X] T015 Accept a reference as a value in `ParseCallerSecrets` in `modules/actions/jobparser/workflow_call.go`. Store the normalized reference text instead of a secret name, without upper-casing it, because paths and keys are case-sensitive. Reject `ext_token` there. Extend `TestParseCallerSecrets` in `modules/actions/jobparser/workflow_call_test.go` (depends on T012)
- [X] T016 Add `ExternalSecretTrust` to `ActionRun` in `models/actions/run.go` (data-model.md `action_run.external_secret_trust`, set at insert and never updated). Compute it in new `services/actions/external_secret_trust.go` with rules 1, 2, 4 and 6 of R5, and set it where runs are built in `services/actions/notifier_helper.go`, `services/actions/workflow.go` and `services/actions/schedule_tasks.go`. Until T041, `workflow_run` runs and dispatches with a job token stay `0`, which is denied. Table test in `services/actions/external_secret_trust_test.go` (depends on T003)

**Checkpoint**: Workflows with references parse, runs carry a verdict, and all other workflows behave as before

---

## Phase 3: User Story 1 - Use a backend secret in a workflow (Priority: P1) 🎯 MVP

**Goal**: An org owner connects Vault or AWS Secrets Manager and grants a repository a path. A trusted job in that repository receives the current value, masked, with nothing stored in Gitea.

**Independent Test**: Connect a fake Vault, grant one repository one path, and run a workflow using it. The task contains the value, an ungranted path fails the job before any step without a backend request, and the value is not in the database or logs. Manual check: quickstart scenarios 1 to 4.

### Backend clients

- [X] T017 [US1] Create recording fake HTTPS servers for Vault, AWS STS and Secrets Manager in `modules/secretbackend/backendtest/fake.go`, used by unit and integration tests. They keep every request, expose their CA as PEM, and can change or delete a value, revoke access, delay, redirect and return errors containing a marker text
- [X] T018 [US1] Define `Backend`, `Session`, `Identity` and `Secret` from [backends.md](contracts/backends.md#go-interface-modulessecretbackend) (`Check` and `LeasedSession` come later) and the shared HTTP client in `modules/secretbackend/backend.go`: `egress.NewSecurityPolicy("secret-backend").NewHTTPTransport()`, optional CA, `https` only, no redirects, limited response size, and errors mapped to reasons (R11). Test that an address refused by the egress policy, a redirect, an untrusted certificate and a timeout give the right reason and never the marker text in `modules/secretbackend/backend_test.go` (depends on T017)
- [X] T019 [P] [US1] Implement the Vault client in `modules/secretbackend/vault.go`: sign in with `jwt`, read, detect KV version 2, close with `revoke-self`, optional namespace. For now, a response with a `lease_id` is refused as `lease_unsupported`. Test in `modules/secretbackend/vault_test.go` that the path sent is byte for byte the path given (depends on T018)
- [X] T020 [P] [US1] Implement the AWS client in `modules/secretbackend/aws.go`: `web_identity` and `access_key` sign-in, `GetSecretValue`, JSON object keys, session name and external ID as in backends.md, using `modules/auth/awssig`. Test in `modules/secretbackend/aws_test.go`, including that `AWS_*` environment variables, credential files and the metadata service are never used (invariant 5) (depends on T018, T002)

### Management and authorization

- [X] T021 [P] [US1] Add audit actions for creating, updating and deleting connections and grants and for allowed and denied references in `models/audit/action.go`. Resolution events use the repository scope and name the job, connection and path (FR-040)
- [X] T022 [US1] Implement create, edit, enable, disable and delete of connections in `services/secretbackend/manage.go`, with audit events. Validate data-model.md `secret_backend.owner_id`, `secret_backend.name`, `secret_backend.type`, `secret_backend.endpoint`, `secret_backend.auth_method`, `secret_backend.config` and `secret_backend.credential`, including clearing and re-entry of the credential. Deletion removes environments and grants in the same transaction and keeps lease rows. Refuse `allow_passthrough` until T067. Test in `services/secretbackend/manage_test.go`
- [X] T023 [US1] Implement create, edit and delete of grants in `services/secretbackend/grant.go`, with audit events. Validate data-model.md `secret_backend_grant.all_repos`, `secret_backend_grant.paths`, `secret_backend_grant.role` and `secret_backend_grant_repo.repo_id`. Refuse an environment until T047. Test in `services/secretbackend/grant_test.go` (depends on T022)
- [X] T024 [US1] Implement authorization in `services/secretbackend/authorize.go`: from repository, connection name and final path to a connection and one grant, or a reason. Require the same owner for repository and connection, deny by default, and choose between grants as in data-model.md. Use only the database. Test in `services/secretbackend/authorize_test.go`, including no grants, a renamed repository, and a repository that changed owner while its `grant_repo` row remained (depends on T023)
- [X] T025 [US1] Remove rows, never leases: `grant_repo` and resolution rows in `services/repository/delete.go`, `grant_repo` rows in `transferOwnership` in `services/repository/transfer.go`, connections with environments and grants in `services/org/org.go`, and resolution rows in `DeleteRun` in `services/actions/cleanup.go` (FR-017). Extend the existing tests of these functions

### Job start

- [X] T026 [US1] Sign the [identity statement](contracts/backends.md#identity-statement) in `services/actions/external_secret_identity.go` with `OIDCSigningKey`, taking the environment as a parameter. Build the claims separately from `createOIDCClaims`, which opens a Git repository for workflow claims that are not needed here. Test audience, subject, stable IDs and an empty `environment` in `services/actions/external_secret_identity_test.go`
- [X] T027 [US1] Split claiming from delivery in `services/actions/task.go`: `TryPickTask` holds the slot only until the job is claimed and its payload built, then releases it before external references are resolved. Keep the order of the "job started" notifications and the release of the claim when the runner is gone. No behavior change for jobs without references. Extend `services/actions/task_test.go`
- [X] T028 [US1] Make the caller chain walk in `models/secret/secret.go` skip mapped references, and collect them in `services/actions/external_secret.go`: refuse direct references with `not_inherited` unless every caller uses `secrets: inherit`, evaluate a mapped path with the caller's contexts, pass renamed mappings down nested callers, and resolve only mappings the job uses, or all of them if that cannot be determined, as in workflow-syntax.md. Extend `TestGetScopedSecretsForJob` in `models/secret/secret_test.go` and test in `services/actions/external_secret_test.go` (depends on T014, T015)
- [X] T029 [US1] Implement the "Job start" flow of plan.md in `services/actions/external_secret.go` and call it from `services/actions/task.go`. Check all references (feature on, run trusted, inheritance, path, connection, grant) before the first request. Then sign in once per grant, read in parallel with one read per path, and stay within `EXTERNAL_SECRETS_TIMEOUT`, detached from the runner's request. Refuse values above `SecretDataMaxLength`. Close every session, confirm that the job is still active, then replace references and add the values to the task's secrets. Deny `ext_token` with `passthrough_unavailable` until T068 (depends on T019, T020, T024, T026, T027, T028)
- [X] T030 [US1] Handle failure in `services/actions/external_secret.go`: `StopTask(StatusFailure)`, the message from workflow-syntax.md "Failure" in the job summary and the log (move the log to storage as `stopTasks` in `services/actions/clear_tasks.go` does), then the usual finished-job notifications. Return `throttled` so the runner polls again. A runner that disconnected during resolution also fails the job, and never puts it back in the queue (depends on T029)
- [X] T031 [US1] Write one resolution row and one audit event per reference, for success and failure, from `services/actions/external_secret.go`. Follow data-model.md `secret_backend_resolution.path`, `secret_backend_resolution.secret_key`, `secret_backend_resolution.outcome` and `secret_backend_resolution.reason`. Never write the value (depends on T030, T021)

### API

- [X] T032 [P] [US1] Add the connection and grant structs and options of [api.md](contracts/api.md) in `modules/structs/secret_backend.go`, and register them in `routers/api/v1/swagger/org.go` and `routers/api/v1/swagger/options.go`
- [X] T033 [US1] Implement list, create, get, edit and delete for connections and grants in `routers/api/v1/org/secret_backend.go`, and add the routes next to the organization's `addActionsRoutes` call in `routers/api/v1/api.go` with `reqToken()` and `reqOrgOwnership()`, answering `404` when the feature is off. Follow api.md for status codes, pagination and `has_credential`. Run `make generate-swagger` (depends on T032, T023)
- [X] T034 [US1] Test in `tests/integration/api_org_secret_backend_test.go` (`TestAPIOrgSecretBackends`): owner and site admin allowed, member, other user and job token refused, another organization's IDs giving `404`, credentials never returned, `409` and `422` cases, pagination, and the feature being off (depends on T033)

### Web

- [X] T035 [US1] Add the list and edit pages: forms in `services/forms/secret_backend_form.go`, handlers in `routers/web/org/setting/secret_backends.go`, routes in the organization's `/actions` group in `routers/web/web.go` (`404` when the feature is off), templates `templates/org/settings/secret_backends.tmpl` and `templates/org/settings/secret_backend_edit.tmpl`, a "Secret backends" entry in `templates/org/settings/navbar.tmpl`, and strings in `options/locale/locale_en-US.json`. The edit page shows the issuer, audience and subject to configure in the backend, manages grants, warns that "all repositories" includes later ones, and never fills in the credential (depends on T023)
- [X] T036 [US1] Add the references block to the run view, only for users with write access to Actions (FR-039): response fields filled in `routers/web/repo/actions/view.go`, types in `web_src/js/modules/gitea-actions.ts`, defaults in `web_src/js/components/ActionRunView.ts`, rendering next to the job summaries in `web_src/js/components/RepoActionView.vue`, locale attributes in `templates/repo/actions/view_component.tmpl` and `web_src/js/features/repo-actions.ts`, strings in `options/locale/locale_en-US.json`, and sample data in `routers/web/devtest/mock_actions.go` (depends on T031)

### Story tests

- [X] T037 [US1] Add `TestActionsExternalSecrets` in `tests/integration/actions_external_secret_test.go` with the fake backend and the existing `mockRunner`. Cover: value delivered under `GITEA_EXT_<n>`; ungranted path failing with no request; mixed granted and ungranted references causing no reads; reusable workflow with inherited, mapped and missing secrets; run view paths visible to writers and hidden from readers; runner polling again after a failure (depends on T031, T036)
- [X] T038 [US1] Extend `tests/integration/actions_external_secret_test.go`: with `MaxConcurrentTaskPicks` at 1 and a backend held open on a channel, an unrelated job is assigned meanwhile (FR-025), and the waiting job then fails with `timeout` and is not queued again (depends on T037)
- [X] T039 [US1] Extend `tests/integration/actions_external_secret_test.go`: after a success and a failure, search all database tables and captured logs for the value, the connection credential, the session token and the backend marker text, and find none in clear (invariant 4, SC-009) (depends on T037)
- [X] T040 [US1] Add one e2e pass that creates a connection and a grant in `tests/e2e/secret-backends.test.ts`, enabling the feature in the e2e server configuration in `tools/test-e2e.sh` (depends on T035)

**Checkpoint**: Story 1 works. Do not release it before Phases 4 and 5 are done

---

## Phase 4: User Story 2 - Keep secrets away from untrusted contributors (Priority: P1)

**Goal**: No run a fork contributor can influence obtains a value, token or credential, whichever event started it.

**Independent Test**: Trigger every event a fork contributor can cause and confirm that the fake backend recorded no request. Manual check: quickstart scenarios 5 and 15.

The denial of runs not marked trusted is already part of T029. This phase completes the verdict and closes the other ways to the backend.

- [X] T041 [US2] Add rules 3 and 5 of R5 to `services/actions/external_secret_trust.go`: `workflow_run` copies the verdict of the run that triggered it, and an event caused with a job token copies the verdict of that job's run (`GetActionsUserTaskID`). A missing or unknown source gives untrusted. Extend `services/actions/external_secret_trust_test.go` with a chain of two `workflow_run` runs, a deleted source run, and a dispatch from an untrusted job
- [X] T042 [P] [US2] Refuse any requested audience starting with `gitea-secret-backend:` in `CreateOIDCToken` in `services/actions/oidc.go` (R4, invariant 3), and test it in `tests/integration/actions_oidc_test.go`
- [X] T043 [US2] Add `TestActionsExternalSecretsUntrusted` in `tests/integration/actions_external_secret_test.go`. For a fork pull request and an AGit pull request, cover `pull_request`, `pull_request_target`, comment, review and label events, and a `workflow_run` started by them. Add an issue opened by a user without write access. Assert `untrusted_run` and no backend request each time, and again after approval and after a re-run by a maintainer. Assert that a same-repository pull request by a writer resolves (depends on T041, T037)

**Checkpoint**: Invariants 1 and 3 are tested

---

## Phase 5: User Story 3 - Rotation and revocation take effect at once (Priority: P1)

**Goal**: The next job to resolve a reference sees every rotation, revocation and grant change.

**Independent Test**: Resolve, rotate, and resolve again at once to get the new value. Repeat with backend revocation and grant removal, which must both fail. Manual check: quickstart scenarios 6 and 7.

There is no value cache (R7), so this story needs no feature code beyond T029. It needs proof, and a fix in `services/actions/external_secret.go` if a test fails.

- [X] T044 [US3] Add `TestActionsExternalSecretsRotation` in `tests/integration/actions_external_secret_test.go`: new value right after rotation; failure right after the backend deletes the value, revokes access or stops answering; a second repository on the same path authorized and signed in separately; denial of a job queued before its grant was removed, its connection disabled or its repository transferred; full re-evaluation on a re-run (depends on T037)

**Checkpoint**: Stories 1, 2 and 3 can be released together

---

## Phase 6: User Story 4 - Restrict production secrets to an environment (Priority: P2)

**Goal**: A grant can be limited to an environment, and only allowed branches or tags can use it.

**Independent Test**: The same job declaring the same environment resolves on `main` and is denied on a feature branch. Manual check: quickstart scenario 8.

- [X] T045 [US4] Keep `environment` on `Job` in `modules/actions/jobparser/model.go`, including in `Clone`, and evaluate its string and `name` forms with the path contexts in `modules/actions/jobparser/external_secret.go`. Remove it from the runner payload in `runnerWorkflowPayload` in `services/actions/task.go` (R12). Test the stored round trip in `modules/actions/jobparser/roundtrip_test.go` and the unchanged payload in `TestRunnerWorkflowPayload` in `services/actions/task_test.go`
- [X] T046 [P] [US4] Implement create, edit and delete of environment rules with audit events in `services/secretbackend/environment.go`, adding the actions to `models/audit/action.go`. Validate data-model.md `secret_backend_environment.name`, `secret_backend_environment.branches` and `secret_backend_environment.tags`, and refuse to delete a rule in use. Test in `services/secretbackend/environment_test.go`
- [X] T047 [US4] Accept an environment on grants in `services/secretbackend/grant.go` (data-model.md `secret_backend_grant.environment_id`, which must belong to the same connection) (depends on T046)
- [X] T048 [US4] Apply environment rules in `services/secretbackend/authorize.go` and pass the verified environment to the identity statement from `services/actions/external_secret.go`. Match the run's recorded `Ref`, not the `github.ref` context, so that no pull request run ever qualifies, and check data-model.md `secret_backend_environment.require_protected` with `git_model.IsRefProtected` at job start. Give `environment_not_allowed` when only limited grants match. Table test in `services/secretbackend/authorize_test.go` (depends on T045, T047)
- [X] T049 [US4] Add the environment endpoints and the grant's `environment` field: `modules/structs/secret_backend.go`, `routers/api/v1/org/secret_backend.go`, `routers/api/v1/api.go`, `routers/api/v1/swagger/org.go` and `routers/api/v1/swagger/options.go`. Run `make generate-swagger` and extend `tests/integration/api_org_secret_backend_test.go` (depends on T047)
- [X] T050 [US4] Add environment rules and the grant's environment choice to `templates/org/settings/secret_backend_edit.tmpl`, `routers/web/org/setting/secret_backends.go`, `services/forms/secret_backend_form.go`, `routers/web/web.go` and `options/locale/locale_en-US.json` (depends on T047)
- [X] T051 [US4] Add `TestActionsExternalSecretsEnvironment` in `tests/integration/actions_external_secret_test.go`: `main` allowed; feature branch, no environment, and same-repository pull request denied; the environment in the statement the fake backend received (depends on T048)

**Checkpoint**: Story 4 works on top of the P1 stories

---

## Phase 7: User Story 5 - Use leased credentials (Priority: P2)

**Goal**: A job gets its own dynamic credential, renewed while it runs and released when it ends for any reason, also across a restart.

**Independent Test**: A job that outlives the first lease period keeps a valid credential, and the backend shows it revoked after the job ends. Manual check: quickstart scenarios 9 and 10.

- [X] T052 [US5] Add `LeasedSession` with `Handle` and `Renew`, and reopening a session from a stored handle, in `modules/secretbackend/backend.go` and `modules/secretbackend/vault.go`. Accept a lease only from a renewable service token with at least 3 minutes on both session and lease. Extend `modules/secretbackend/backendtest/fake.go` and `modules/secretbackend/vault_test.go`
- [X] T053 [P] [US5] Add lease queries to `models/secretbackend/lease.go`: insert with the handle encrypted, find due rows, claim a row with a conditional `UPDATE`, renew, mark as releasing, retry, delete. Follow data-model.md `secret_backend_lease.handle`, `secret_backend_lease.state`, `secret_backend_lease.next_action_unix`, `secret_backend_lease.expires_unix` and `secret_backend_lease.attempts`. Test in `models/secretbackend/lease_test.go` that only one of two claims wins, and test the retry delays
- [X] T054 [US5] Implement renewal and release in `services/secretbackend/lease.go`. Release when the task is finished or missing, the connection is disabled or deleted, no current grant covers data-model.md `secret_backend_lease.paths` for the repository, or the feature is off. Connect with data-model.md `secret_backend_lease.target`, never with the connection's current settings. Add lease audit actions in `models/audit/action.go`. Test in `services/secretbackend/lease_test.go` (depends on T052, T053)
- [X] T055 [US5] Release promptly: a unique queue carrying lease IDs only and a notifier on finished jobs in `services/secretbackend/notifier.go`, with an `Init` in `services/secretbackend/init.go` called from `routers/init.go`. Follow `services/actions/job_emitter.go` (depends on T054)
- [X] T056 [US5] Register `sync_secret_backend_leases` every minute in `services/cron/tasks_actions.go`, also when `EXTERNAL_SECRETS` is off, with its name in `options/locale/locale_en-US.json` (depends on T054)
- [X] T057 [US5] Deliver leased credentials in `services/actions/external_secret.go`: never share a dynamic read between jobs, store the lease before its value is delivered (invariant 6), release it if any other reference fails, the job is no longer active or the runner is gone, and record the outcome `leased`. Remove the refusal added in T019 (depends on T054)
- [X] T058 [US5] Add `TestActionsExternalSecretsLease` in `tests/integration/actions_external_secret_test.go`. Call the cron function directly and move `next_action_unix` instead of waiting. Cover separate credentials for two jobs, renewal, release after success, failure, cancellation and a lost runner, retry after a failed release, release after grant removal and with the feature off, and rows surviving deletion of the run and repository (depends on T057, T055, T056)

**Checkpoint**: Story 5 works. AWS connections are unaffected

---

## Phase 8: User Story 6 - Operate and audit connections (Priority: P2)

**Goal**: Owners see the health of connections and can shut one down in an incident. Resolutions and changes can be reviewed.

**Independent Test**: Make the backend unreachable, check the reported health, disable the connection, and check that jobs fail, leases are released and events are recorded. Manual check: quickstart scenarios 11, 12 and 16.

The run view block and resolution audit events (acceptance scenarios 3 and 4) are delivered with Story 1, because the plan ships them together.

- [X] T059 [US6] Add `Check` to the `Backend` interface in `modules/secretbackend/backend.go` and implement it for both types in `modules/secretbackend/vault.go` and `modules/secretbackend/aws.go` as in backends.md. Extend `modules/secretbackend/vault_test.go` and `modules/secretbackend/aws_test.go`
- [X] T060 [US6] Implement health checks in `services/secretbackend/health.go`, storing data-model.md `secret_backend.health_status` and `secret_backend.health_checked_unix` without touching other columns, with a time limit per connection. Register `check_secret_backends` every 5 minutes for enabled connections in `services/cron/tasks_actions.go`, only when the feature is on, with its name in `options/locale/locale_en-US.json`. Test in `services/secretbackend/health_test.go` (depends on T059)
- [X] T061 [US6] Add `POST /{id}/check` in `routers/api/v1/org/secret_backend.go` and `routers/api/v1/api.go`, run `make generate-swagger`, and extend `tests/integration/api_org_secret_backend_test.go` (depends on T060)
- [X] T062 [US6] Show health, time and reason, and add "Check now", in `templates/org/settings/secret_backends.tmpl`, `templates/org/settings/secret_backend_edit.tmpl`, `routers/web/org/setting/secret_backends.go`, `routers/web/web.go` and `options/locale/locale_en-US.json` (depends on T060)
- [X] T063 [US6] Queue the release of a connection's leases at once when it is disabled or deleted, in `services/secretbackend/manage.go`, when its organization is deleted, in `services/org/org.go`, and when a grant is edited or removed, in `services/secretbackend/grant.go`. Push to the queue only after the transaction has committed. Extend `services/secretbackend/manage_test.go` (depends on T055)
- [X] T064 [P] [US6] Add gauges for enabled connections, resolutions by outcome, active leases and failing releases to `modules/metrics/collector.go`, with grouped count queries in `models/activities/statistic.go` and no paths or repository names as labels (R14, FR-043). There is no cache hit gauge (R7)
- [X] T065 [US6] Extend `tests/integration/actions_external_secret_test.go`: disabling a connection fails the next job and releases an outstanding lease, and with audit recording on, the connection, grant, allowed and denied events exist without any sentinel value (depends on T063)

**Checkpoint**: The feature can be operated in production

---

## Phase 9: User Story 7 - Let a tool talk to the backend directly (Priority: P3)

**Goal**: A job can request a short-lived Vault token limited to its granted paths, if the owner enabled this.

**Independent Test**: The token reads a granted path, is refused elsewhere, and stops working when the job ends. Manual check: quickstart scenarios 13 and 14.

- [X] T066 [US7] Implement `PassthroughToken` in `modules/secretbackend/vault.go`: a 15-minute child token, its permissions read as the child, and the [passthrough check](contracts/backends.md#hashicorp-vault). Anything unexpected is a refusal (invariant 7). Extend `modules/secretbackend/backendtest/fake.go`, and table test root, `sudo`, `+` rules, extra paths, extra capabilities, `deny`, the `default` policy and a malformed response in `modules/secretbackend/vault_test.go`
- [X] T067 [P] [US7] Allow data-model.md `secret_backend.allow_passthrough` for Vault only in `services/secretbackend/manage.go`, and expose it in `routers/api/v1/org/secret_backend.go`, `services/forms/secret_backend_form.go`, `templates/org/settings/secret_backend_edit.tmpl` and `options/locale/locale_en-US.json`. Turning it off releases existing passthrough leases. Extend `services/secretbackend/manage_test.go`
- [X] T068 [US7] Resolve `ext_token` in `services/secretbackend/authorize.go` and `services/actions/external_secret.go`: collect the job's usable grants on the connection, refuse if they need several roles, store the parent session as a lease of kind `passthrough` before delivery, never store the token itself, and record the outcome `passthrough` with an audit event. Remove the refusal added in T029 (depends on T066, T067, T057)
- [X] T069 [US7] Add `TestActionsExternalSecretsPassthrough` in `tests/integration/actions_external_secret_test.go`: not enabled, untrusted run and too broad a policy denied, token delivered as a task secret, and parent revoked when the job ends (depends on T068)

**Checkpoint**: All stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T070 [P] Write the user documentation in `specs/001-external-secret-backends/user-docs.md`, as the text for the companion PR in `gitea/docs` that `docs/development.md` requires: setup for Vault and both AWS methods with complete role and trust policy examples, required `aud` and `sub` checks, grants, environment rules, `ALLOWED_HOST_LIST` for private backends, `EXTERNAL_SECRETS_TIMEOUT` with the runner's `fetch_timeout`, leases, passthrough limits (R9), the untrusted run rules, and the limits in FR-044. Leave opening that PR to a human
- [X] T071 Check that each of the seven invariants in plan.md has a test that fails when the protection is removed, by breaking each one temporarily. Add missing tests to the test files named above and note the results in `specs/001-external-secret-backends/quickstart.md`
- [X] T072 Measure the time added to job start with 10 references against the fake backend with a realistic delay, compare with SC-006, and fix `services/actions/external_secret.go` if requests are not parallel. Do not commit a timing test
- [X] T073 Run the "Automated checks" in `specs/001-external-secret-backends/quickstart.md`, `make swagger-check` and all linters, and run `TestActionsExternalSecrets`, `TestAPIOrgSecretBackends` and the migration test on PostgreSQL, MySQL and MSSQL as well as SQLite
- [X] T074 Run the 16 manual scenarios in `specs/001-external-secret-backends/quickstart.md` with a real Vault and runner, and correct the document where it is wrong. Report scenarios that could not be run
- [X] T075 Take before and after screenshots of the settings pages (`templates/org/settings/secret_backends.tmpl`, `templates/org/settings/secret_backend_edit.tmpl`) and the run view (`web_src/js/components/RepoActionView.vue`) as `AGENTS.md` asks, for the PR description. Do not commit them

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 → US2 ─┐
                        ├──→ US3 ─┴→ first release (P1)
                        ├──→ US4
                        └──→ US5 → US6 (release on disable), US7
                             everything → Polish
```

- **US1** needs only the Foundational phase. It carries the job start flow that all other stories extend.
- **US2 and US3** depend on US1 and not on each other. They block the first release.
- **US4** depends on US1. It can be built before, after or beside US5.
- **US5** depends on US1.
- **US6**: health checks (T059 to T062) and T064 need only US1. T063 and T065 need US5.
- **US7** needs US5, because a passthrough token is released as a lease.

### Within the phases

- T003 comes first in the Foundational phase. The model files can then be written in parallel. T012 → T013, T014 and T015.
- In US1, clients, management and the T027 → T029 path can progress side by side, and meet in T029.
- Most integration tests share `tests/integration/actions_external_secret_test.go`, so they are written one after another.

### Requirements delivered outside their story's phase

| Requirement | Where |
|---|---|
| FR-007, release part | T054 within a minute, T063 at once |
| FR-027, FR-028 | No cache (R7), proven by T044 |
| FR-039, FR-040 | T031, T036, with US1 |

## Parallel Examples

```text
# Setup
T001 settings          T002 SigV4 helper

# Foundational, after T003
T004, T005, T006, T007, T008 models
T010 reasons           T011 path rules

# User Story 1, after T018
T019 Vault client        T020 AWS client        T021 audit actions        T032 API structs

# User Story 2
T041 remaining trust rules        T042 reserved audience

# User Story 3
One task. It can run beside T041 and T042

# User Story 4
T045 parser          T046 rule management

# User Story 5
T052 Vault leases  T053 lease queries

# User Story 6
T059 health clients      T064 metrics

# User Story 7
T066 token and permission check        T067 connection switch
```

## Implementation Strategy

### MVP first

1. Finish Setup and Foundational.
2. Finish User Story 1 and validate it alone with a trusted run. This is the MVP for demonstration.
3. Finish User Stories 2 and 3 before any release, because the spec makes them release conditions. This is the minimum for the 5 February 2027 freeze.

### Incremental delivery

Each later story is a separate PR on top: US4, US5, US6, US7. The schema is complete from the start, so none of them needs a migration. Until a story is delivered, its feature is refused with a clear reason rather than ignored: environments on grants (T023), leases (T019) and passthrough (T022, T029).

`EXTERNAL_SECRETS` stays off by default. Polish is finished before pilots turn it on.

## Notes

Decisions made while generating these tasks:

- **Fail closed between stories**: the trust verdict is split between T016 and T041. Before T041, the cases it covers are denied, not allowed.
- **Run view and audit events in US1**: plan.md ships them with the P1 stories, although they are acceptance scenarios of US6.
- **Files added to the plan's list**: `modules/secretbackend/backendtest/fake.go`, `modules/secretbackend/reason.go`, `services/secretbackend/init.go`, `routers/init.go`, `models/activities/statistic.go`, `routers/web/devtest/mock_actions.go` and the frontend files in T036. The code needs them there.
- **T038 as a unit test**: the limit on task picks is fixed at its first use in a process, so the integration tests cannot change it. `TestTryPickTaskSlowBackend` in `services/actions/external_secret_test.go` covers the task by leaving one free slot.
- **Documentation draft**: user documentation lives in another repository, so T070 prepares the text here.
- The points for Product and the security reviewer in research.md are still open. The one with the most effect on tasks is R5 rule 6 (T016). A rejection of R7 would add a cache to US3.
