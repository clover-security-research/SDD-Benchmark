---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but plan.md lists the unit and integration tests as part of the deliverable (Technical Context, Constitution Check, Project Structure) and quickstart.md runs them. Test tasks therefore follow the implementation in each story and are kept to the few files plan.md names.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Gitea monolith; all paths are relative to the repository root and follow the layout in plan.md ("Source Code").
- D*n* refers to a decision in research.md. Field citations are written `Entity.field` and refer to the entity of that name in data-model.md.
- Repository rules in `AGENTS.md` apply to every task (copyright year on new `.go` files, `make fmt` after Go edits, only `locale_en-US.json` for strings, error prefixes name their function).

## Decisions taken while generating tasks

Nobody was available for questions; these were decided here.

| Topic | Decision |
|-------|----------|
| Tests | Included, after implementation, because plan.md specifies them. Not test-first |
| Full check order in US1 | The ordered checks of research.md D7 are one function and are built complete in US1 (T022), including the fork-trigger check, so that no intermediate state resolves secrets for an untrusted or unauthorized job. US2 and US3 add what is specific to them (dynamic paths, lifecycle cleanup) and prove the guarantees with adversarial tests |
| Job view list | The public "External secrets" list is built in US1 because US1 acceptance scenario 5 needs the reference and reason category to be shown. US6 adds the owner-only detail line |
| AWS backend | Placed at the end of US1 (FR-005 requires it in the first release); the US1 checkpoint can be validated with Vault before it |
| Version pinning | Placed in US4 with its acceptance scenario 5 |
| Constitution | `.specify/memory/constitution.md` is the unfilled template; no gates derive from it |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration switch and required reading

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` before touching code, as `AGENTS.md` requires
- [X] T002 Add `EXTERNAL_SECRETS_ENABLED` (default false) and `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` (default 4s) to `modules/setting/actions.go` and document both in `custom/conf/app.example.ini` exactly as in contracts/settings.md, including the note about `[security] ALLOWED_HOST_LIST`; confirm the runner's default `fetch_timeout` (research.md open item, D6) and adjust the default if it is not 5s

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models and model-free logic every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create migration 370 in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`, creating the four tables of data-model.md with their indexes and unique constraints: `Backend connection.owner_id` with `Backend connection.lower_name`, `Path grant.backend_id` with `Path grant.repo_id` and `Path grant.path_prefix`, `Lease.backend_id`, `Lease.task_id`, `Lease.expires_unix`, `Resolution record.owner_id`, `Resolution record.repo_id` with `Resolution record.run_id`, `Resolution record.job_id`, `Resolution record.created_unix` (all per data-model.md)
- [X] T004 [P] Create the connection model and its typed config in `models/secret/backend.go` per data-model.md: `Backend connection.name`, `Backend connection.lower_name`, `Backend connection.type`, `Backend connection.endpoint`, `Backend connection.audience`, `Backend connection.config`, `Backend connection.credential`, `Backend connection.is_disabled`, `Backend connection.passthrough_enabled`, `Backend connection.repo_access`, `Backend connection.health_status`, `Backend connection.health_reason`, `Backend connection.health_checked_unix`; include lookup by owner and lower name, list with pagination, and credential encryption through `modules/secret` with `setting.SecretKey`
- [X] T005 [P] Create the grant model in `models/secret/backend_grant.go` per data-model.md: `Path grant.backend_id`, `Path grant.repo_id`, `Path grant.path_prefix`; include replace-all-for-connection in one transaction, find by connection and repository, and delete by connection and by repository
- [X] T006 [P] Create the resolution record model in `models/secret/resolution.go` per data-model.md: `Resolution record.backend_id`, `Resolution record.connection_name`, `Resolution record.path`, `Resolution record.version_requested`, `Resolution record.version_resolved`, `Resolution record.kind`, `Resolution record.outcome`, `Resolution record.reason`, `Resolution record.detail`; include insert, find by job, and delete by run
- [X] T007 [P] Implement path validation and grant matching (D3) in `modules/secretbackend/path.go`, used for both the final reference path (data-model.md `Secret reference.path`) and grant prefixes (data-model.md `Path grant.path_prefix`), with table tests in `modules/secretbackend/path_test.go` covering `..`, `.`, empty segments, leading/trailing `/`, `%`, `\`, `*`, `?`, whitespace, control characters, the length limit, exact-path versus subtree grants and case sensitivity
- [X] T008 [P] Define the `Backend` interface, the error categories that map to the reason list in contracts/workflow-syntax.md, and the HTTP client factory (D11: egress policy transport `actions-secret-backend`, `https` only, redirects not followed, size-limited bodies, optional per-connection CA from data-model.md `Backend connection.config`) in `modules/secretbackend/backend.go`, with a test in `modules/secretbackend/backend_test.go` that a redirect is not followed and a non-`https` endpoint is rejected
- [X] T009 [P] Parse and structurally validate the `external-secrets` job key (D1, contracts/workflow-syntax.md) in `modules/actions/jobparser/external_secrets.go`, add `RawExternalSecrets` to `modules/actions/jobparser/model.go` and accept the key only on jobs with steps in `modules/actions/jobparser/validate.go`, enforcing data-model.md `Secret reference.name`, `Secret reference.connection`, `Secret reference.path`, `Secret reference.key`, `Secret reference.version` and `Secret reference.passthrough`; add cases to the existing jobparser tests in `modules/actions/jobparser/`
- [X] T010 [P] Extract the trusted-trigger predicate used by `GetSecretsOfTask` into one exported function in `models/secret/secret.go` and use it there, without changing stored-secret behavior (D7 step 2)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Use a backend secret in a workflow without copying it (Priority: P1) 🎯 MVP

**Goal**: An organization owner connects Vault and grants a repository a path prefix; a job referencing a secret under it receives the current value as a masked secret, and Gitea stores no copy. Unresolvable references fail the job before any step.

**Independent Test**: With a TLS fake backend, create a connection, grant one repository one prefix, let a runner fetch a job that references a secret under it, and confirm the task's secrets contain the value, no table or log contains it, and an unresolvable reference stops the task as failed with a reason category.

### Implementation for User Story 1

- [X] T011 [P] [US1] Implement the Vault client in `modules/secretbackend/vault.go`: JWT login on the connection's mount and role (D4), KV v2 read of the latest version with key selection and generic read for other mounts (D5), revoke-self of the job token, and `sys/health`; map responses to the error categories of T008 and never return response bodies in errors; test against an `httptest` TLS server in `modules/secretbackend/vault_test.go`
- [X] T012 [US1] Implement connection create, get, list, edit, enable/disable and delete in `services/secrets/backend.go`, applying the validation rules of data-model.md for `Backend connection.name`, `Backend connection.type`, `Backend connection.endpoint` (including the save-time `CheckHostIPs` check of D11), `Backend connection.config` and `Backend connection.credential` (write-only; omitted keeps, empty removes, per contracts/rest-api.md); a new connection starts with data-model.md `Backend connection.repo_access` at its default; delete removes the connection's grants; unit tests in `services/secrets/backend_test.go`
- [X] T013 [US1] Add atomic policy replacement and policy read to `services/secrets/backend.go` following the `SecretBackendPolicy` rules in contracts/rest-api.md and the rules of data-model.md for `Backend connection.repo_access`, `Path grant.repo_id` and `Path grant.path_prefix` (validated with T007)
- [X] T014 [US1] Implement the health check run on save in `services/secrets/backend_health.go` (D12), storing only data-model.md `Backend connection.health_status`, `Backend connection.health_reason` and `Backend connection.health_checked_unix` and discarding response bodies
- [X] T015 [P] [US1] Define `SecretBackend`, `CreateSecretBackendOption`, `EditSecretBackendOption` and `SecretBackendPolicy` in `modules/structs/secret_backend.go` per contracts/rest-api.md (no credential field in any response type)
- [X] T016 [US1] Implement the seven API operations of contracts/rest-api.md in `routers/api/v1/org/action_secret_backend.go` with swagger comments, register the routes in `routers/api/v1/api.go` behind the feature setting (404 when off), `reqToken()`, `reqOrgOwnership()` and the organization token scope, register options and responses in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/action.go`, then run `make generate-swagger` to update `templates/swagger/v1_json.tmpl`
- [X] T017 [P] [US1] Add the connection and policy forms to `services/forms/org.go`
- [X] T018 [US1] Implement the web settings handlers of contracts/settings.md in `routers/web/shared/secrets/backends.go` and register the `/org/{org}/settings/actions/secret-backends` routes in `routers/web/web.go`, owner-only and 404 when the feature is off; failed saves show only the message categories listed in contracts/settings.md
- [X] T019 [US1] Create `templates/shared/secrets/backend_list.tmpl` and `templates/shared/secrets/backend_edit.tmpl` (list columns and form behavior per contracts/settings.md; credential field always empty with a stored/not-stored placeholder), add the "Secret backends" entry to `templates/org/settings/navbar.tmpl` shown only when the feature is enabled, and add the strings to `options/locale/locale_en-US.json`
- [X] T020 [US1] Add a function to `services/actions/oidc.go` that mints a job identity token for a given audience with the existing signer and claims, a 5-minute expiry, and without the `id-token` permission check (D4; claims per "What the backend sees" in contracts/workflow-syntax.md)
- [X] T021 [US1] Implement `resolveExternalSecrets` in `services/actions/external_secrets.go` following the "Job start flow" in plan.md and the complete check order of D7 for references with literal paths: feature enabled, trusted trigger (T010), reference and path valid (T007), connection by lower name within `run.Repo.OwnerID` only and enabled, usage policy permits `run.RepoID`, final path within the grant, and only then one login per connection as the job (T020) and concurrent reads deduplicated by connection, path and version (D8), all under one deadline from `EXTERNAL_SECRETS_RESOLVE_TIMEOUT`; revoke the job's backend token after the reads; steps 4 and 5 return the identical `connection_unavailable`; write one resolution row per reference using only the values allowed by data-model.md for `Resolution record.kind`, `Resolution record.outcome`, `Resolution record.reason` and `Resolution record.detail`; never log or store a value or token
- [X] T022 [US1] Wire resolution into `services/actions/task.go`: release the task-pick semaphore after the claim and before payload assembly (D6), call T021 from `buildRunnerTask`, merge resolved values into `Task.Secrets` (shadowing a stored secret of the same name for this job only), strip `external-secrets` from the payload in `runnerWorkflowPayload`, and when any reference is not resolved release what was issued, stop the task as failed with no value delivered and return no task to the runner
- [X] T023 [P] [US1] Delete resolution records together with their run in `services/actions/cleanup.go` (and wherever runs are deleted from there), per data-model.md "Resolution record"
- [X] T024 [US1] Return the job's resolution records (secret name, connection, path, key, version, outcome, public reason; never a value or the detail text) from `routers/web/repo/actions/view.go` and render them as the "External secrets" list in `web_src/js/components/ActionRunJobView.vue` per "Job view" in contracts/workflow-syntax.md, with strings in `options/locale/locale_en-US.json`
- [X] T025 [US1] Implement the AWS Secrets Manager client in `modules/secretbackend/aws.go` (D5: unsigned `AssumeRoleWithWebIdentity` with the session name from contracts/workflow-syntax.md, SigV4-signed `GetSecretValue` on the T008 client, optional key into a JSON `SecretString`, endpoint derivation from the region per data-model.md `Backend connection.endpoint`, reachability check for T014), adding `github.com/aws/aws-sdk-go-v2` to `go.mod` for its signer only and running `make tidy`; verify the session-tag claim format (research.md open item, D4) and if it cannot be confirmed ship session-name attribution only and note it in `specs/001-external-secret-backends/research.md`; test against an `httptest` TLS server in `modules/secretbackend/aws_test.go`

### Tests for User Story 1

- [X] T026 [P] [US1] Add `TestAPIOrgSecretBackends` in `tests/integration/api_org_secret_backend_test.go`: 404 with the feature off, CRUD and policy as owner, 403 for a non-owner and for a token without the organization scope, 409 on a duplicate name differing only in case, 422 for a non-`https` endpoint and for an endpoint blocked by the outbound policy, and no response containing the credential
- [X] T027 [US1] Add `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with a TLS `httptest` fake Vault (address in `[security] ALLOWED_HOST_LIST`, its certificate as the connection CA, as described in quickstart.md): a runner fetch delivers the value in the task's secrets and the payload has no `external-secrets` key; the value appears in no resolution row; an unknown connection, a missing key, an unreachable backend and a disabled feature each stop the task as failed with the expected reason and deliver nothing

**Checkpoint**: User Story 1 is functional and testable on its own with Vault; T025 adds the second backend

---

## Phase 4: User Story 2 - A job can read only what its repository was granted (Priority: P1)

**Goal**: No workflow, however its path is built and wherever its reusable workflow is defined, reads outside the executing repository's grant or through another owner's connection; the backend sees each repository as a distinct principal.

**Independent Test**: Grant repository A `apps/a/` and repository B `apps/b/` on one connection. From A, try `apps/b/...` directly, through a workflow input, and through `apps/a/../b/...`; all are refused before any backend request, and A's allowed read reaches the fake backend with A's identity claims.

### Implementation for User Story 2

- [X] T028 [US2] Add single server-side evaluation of `${{ }}` in data-model.md `Secret reference.path` to `services/actions/external_secrets.go` (D2), using the evaluator and contexts already built in `services/actions/context.go` (`github`/`gitea`, `inputs`, `vars`, `matrix`, `strategy`, `needs`); a reference to any other context fails with `unresolvable_at_job_start`; the result is plain text, is never evaluated again, and is validated and grant-checked only after substitution
- [X] T029 [P] [US2] Delete a repository's grant rows when it is transferred in `services/repository/transfer.go` and when it is deleted in `services/repository/delete.go` (D15, data-model.md "Path grant" rules)
- [X] T030 [P] [US2] Delete an organization's connections and their grants when the organization is deleted in `services/org/org.go` (D15)
- [X] T031 [US2] Reject, in the policy replacement of `services/secrets/backend.go`, any repository that does not belong to the connection's organization, per the rule for data-model.md `Path grant.repo_id`

### Tests for User Story 2

- [X] T032 [US2] Add a table test in `services/actions/external_secrets_test.go` for the authorization order, asserting the reason and that the fake backend received zero requests for: a path outside the grant, a dynamic path whose input contains `..`, `%2f`, `//`, `*`, a line break or `${{ }}` text, a path depending on `steps` or `secrets`, a connection name that exists only in another organization, a user-owned repository, a repository not in the policy (same reason as an unknown connection), `repo_access` none, and a renamed connection
- [X] T033 [US2] Extend `tests/integration/actions_external_secrets_test.go`: a workflow in repository A calling a reusable workflow defined in repository B is authorized by A's grant; the fake backend receives a login token whose `sub`, `repository_id` and `aud` identify the executing repository and the connection's audience; a backend-side deny returns `backend_denied` although Gitea's grant allows the path; and after repository B's grant is removed, B's next job is refused although A just resolved the same reference

**Checkpoint**: User Stories 1 and 2 hold together; SC-002 cases are covered by tests

---

## Phase 5: User Story 3 - Fork pull requests never obtain backend secrets or credentials (Priority: P1)

**Goal**: Jobs triggered by a pull request from a fork cause no backend call and receive no value, lease or token, approved or not; `pull_request_target` runs resolve normally under the base repository's grant.

**Independent Test**: Trigger a run flagged as a fork pull request whose job references an external secret and asks for passthrough; the fake backend records no request, the task fails with `untrusted_trigger`, and a resolution record exists.

### Implementation for User Story 3

- [X] T034 [US3] In `services/actions/external_secrets.go`, make the trusted-trigger check (T010) the first check after the feature setting for every reference kind including passthrough, so that no connection lookup, token minting or backend call can precede it, and record each refused reference with reason `untrusted_trigger`

### Tests for User Story 3

- [X] T035 [US3] Extend `tests/integration/actions_external_secrets_test.go`: a fork pull request run, before and after maintainer approval, fails with `untrusted_trigger` and the fake backend receives zero requests; a `pull_request_target` run resolves a granted path and is refused with `path_not_granted` when a contributor-controlled value (head branch name in the path) points outside the grant

**Checkpoint**: All P1 stories complete — this is the smallest set that may be enabled on a real instance

---

## Phase 6: User Story 4 - Rotated and revoked secrets take effect immediately (Priority: P2)

**Goal**: Every job reads afresh; pinned versions fail once disabled or destroyed; leased credentials belong to one task, are renewed only while it runs and are released when it ends for any reason.

**Independent Test**: Resolve a secret, change it in the fake backend, fetch a second job and confirm it gets the new value; delete it and confirm the next job fails with `not_found`. For a leased path, confirm one lease row per task, renewal while running, revocation at the backend within one sweep after the job ends, and no renewal after the backend rejects one.

### Implementation for User Story 4

- [X] T036 [US4] Pass data-model.md `Secret reference.version` to the backend in `modules/secretbackend/vault.go` (KV v2 `?version=N`; refused with `invalid_reference` on mounts that are not KV v2; deleted or destroyed versions map to `not_found`) and `modules/secretbackend/aws.go` (version ID), and record data-model.md `Resolution record.version_requested` and `Resolution record.version_resolved` in `services/actions/external_secrets.go`; extend `modules/secretbackend/vault_test.go`
- [X] T037 [P] [US4] Create the lease model in `models/secret/lease.go` per data-model.md: `Lease.task_id`, `Lease.kind`, `Lease.accessor`, `Lease.lease_ids`, `Lease.expires_unix`, `Lease.status`, with queries for rows by task, by connection and due for renewal, and the state transitions of data-model.md "Lease" (a row is never reassigned to another task and never renewed once `revoked` or `release_failed`)
- [X] T038 [US4] Extend `modules/secretbackend/vault.go` with lease metadata on reads (lease ID, duration, token accessor), AppRole login with the management credential, `auth/token/renew-accessor`, `sys/leases/renew` and `auth/token/revoke-accessor` (D9), with tests in `modules/secretbackend/vault_test.go`
- [X] T039 [US4] Implement lease tracking in `services/actions/external_secret_leases.go` (D9): when a read returns a lease, keep the job token alive and insert one row for the task instead of revoking the token; fail with `lease_unsupported` when the connection has no management credential; renew rows of running tasks; release rows of finished tasks by accessor; mark a row revoked and record it when the backend rejects a renewal; record `released` and `revoked` outcomes as resolution rows; call it from step 8 of `services/actions/external_secrets.go`, and release anything issued when resolution fails or the runner's request is cancelled
- [X] T040 [US4] Release a task's leases as soon as its job reaches a final status by handling the job status change in the Actions notifier `services/actions/notifier.go`, calling T039
- [X] T041 [US4] Register the lease sweep (`@every 30s`, only when the feature is enabled) in `services/cron/tasks_actions.go`, calling T039 to renew, release finished or lost tasks, and retry `release_failed` rows until released or expired
- [X] T042 [US4] Release a connection's outstanding leases when it is disabled or deleted (D15, spec edge case), before its row and credential are removed; `services/actions` already imports `services/secrets`, so trigger the release from the callers in `routers/web/shared/secrets/backends.go` and `routers/api/v1/org/action_secret_backend.go` or from the sweep in `services/actions/external_secret_leases.go` rather than importing `services/actions` into `services/secrets`; also release an organization's leases in the deletion path of T030

### Tests for User Story 4

- [X] T043 [P] [US4] Add `services/actions/external_secret_leases_test.go` against a fake Vault: one row per task and none shared between two tasks reading the same path; renewal only while the task runs; release on success, failure, cancellation and a task with a lost runner; a rejected renewal stops renewals and is recorded; a failed revoke becomes `release_failed` and is retried
- [X] T044 [US4] Extend `tests/integration/actions_external_secrets_test.go`: after the fake backend's value changes, the next task and a re-run both receive the new value; after it is deleted the next task fails with `not_found`; a pinned version keeps resolving until destroyed

**Checkpoint**: Rotation, revocation and leases verified; SC-004 and SC-005 covered

---

## Phase 7: User Story 5 - Tools that talk to the backend directly (passthrough) (Priority: P3)

**Goal**: Where an owner enabled it on a Vault connection, a job may receive a short-lived Vault token limited to its own grant, revoked when the job ends; never the stored credential.

**Independent Test**: With passthrough off the request fails with `passthrough_unavailable`. With it on and a fake backend reporting an ACL inside the grant, the task receives a token and a passthrough lease row exists; with an ACL wider than the grant the token is revoked and the task fails with `passthrough_scope_too_broad`.

### Implementation for User Story 5

- [X] T045 [US5] Verify the availability and response shape of Vault's `sys/internal/ui/resultant-acl` against Vault documentation or a test instance (research.md open item, D10) and record the result in `specs/001-external-secret-backends/research.md`; if it cannot be relied on, apply the documented fallback: keep T046 so passthrough cannot be enabled for any connection, and skip T047 and T048
- [X] T046 [US5] Enforce the rule of data-model.md `Backend connection.passthrough_enabled` in `services/secrets/backend.go` (422 through the API per contracts/rest-api.md; clearing the credential or role also clears the flag), and add the passthrough checkbox to `templates/shared/secrets/backend_edit.tmpl`, disabled with an explanation when the connection cannot support it, with strings in `options/locale/locale_en-US.json`
- [X] T047 [US5] Add login with the connection's passthrough role and a read of the token's resultant ACL to `modules/secretbackend/vault.go`, returning the set of non-system paths the token can access, with tests in `modules/secretbackend/vault_test.go`
- [X] T048 [US5] Implement passthrough issuance in `services/actions/external_secrets.go` (D10) for references with data-model.md `Secret reference.passthrough`: same checks as value resolution up to the usage policy, `passthrough_unavailable` when the connection has it off, deliver the token only if every path it can access lies within the job's grant (T007), otherwise revoke it and fail with `passthrough_scope_too_broad`; track it through T039 as a row with data-model.md `Lease.kind` passthrough, record it with data-model.md `Resolution record.kind` passthrough, and deliver it in `Task.Secrets`

### Tests for User Story 5

- [X] T049 [US5] Extend `services/actions/external_secrets_test.go` and `tests/integration/api_org_secret_backend_test.go`: disabled passthrough is refused; an in-grant token is delivered and revoked by accessor when the task ends; a too-broad token is revoked and not delivered; a fork pull request gets no token and causes no backend request; enabling passthrough on an `aws` connection or without credential and role returns 422; the delivered token is never the stored credential

**Checkpoint**: Passthrough works within its bounds or is provably unavailable

---

## Phase 8: User Story 6 - See what was resolved and what changed (Priority: P3)

**Goal**: Owners can review who changed a connection or policy and which resolutions were refused; owners see a detail line in the job view; connection health is kept current; operators get counts.

**Independent Test**: Run a job with one resolved and one refused reference and replace a connection's policy; the organization audit log shows the policy change and the refusal with actor, target and reason and no credential; the job view shows the detail line to an owner only; `/metrics` shows the new gauges.

### Implementation for User Story 6

- [X] T050 [P] [US6] Declare the `organization:secretbackend:*` actions listed in data-model.md "Audit actions" in `models/audit/action.go`
- [X] T051 [US6] Record add, update, enable, disable, remove and policy update events with the acting user through `services/audit` from `services/secrets/backend.go`, with the metadata described in contracts/settings.md "Audit log" (changed field names only; the credential appears only as a field name)
- [X] T052 [US6] Record `organization:secretbackend:resolve:refuse` for each refused reference from `services/actions/external_secrets.go` with repository, run, job, connection name, requested path and reason
- [X] T053 [US6] Return data-model.md `Resolution record.detail` from `routers/web/repo/actions/view.go` only to owners of the repository's organization and show it as a detail line in `web_src/js/components/ActionRunJobView.vue`
- [X] T054 [US6] Add a check of all enabled connections to `services/secrets/backend_health.go` and register it as a cron task (`@every 10m`, only when the feature is enabled) in `services/cron/tasks_actions.go` (D12)
- [X] T055 [P] [US6] Add the four gauges of contracts/settings.md "Metrics" to `modules/metrics/collector.go`, fed from database counts

### Tests for User Story 6

- [X] T056 [US6] Extend `tests/integration/api_org_secret_backend_test.go` and `tests/integration/actions_external_secrets_test.go`: connection and policy changes and a refused resolution produce audit events with the expected actor and metadata and without the credential; the job view response lists each reference with outcome and no value, and includes the detail only for an organization owner

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories

- [X] T057 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make swagger-check` and fix what they report in the files changed by this feature (for example `services/actions/external_secrets.go`)
- [X] T058 Run the "Automated checks" block of `specs/001-external-secret-backends/quickstart.md`, including `make test-migration`, and fix failures
- [X] T059 Inspect for secret material (SC-007): confirm in `tests/integration/actions_external_secrets_test.go` that after a resolved job neither the value, the job's backend token nor the connection credential appears in any of the four new tables, the audit events, the job view response or the captured server log
- [ ] T060 Walk through the manual Vault scenario of `specs/001-external-secret-backends/quickstart.md` (rows 1–18) against a dev Vault, and section 6 if an AWS account is available; record any row that could not be run
  - Not completed: no registered runner and no AWS account were available, so rows 1–18 and section 6 were not walked through with a running Gitea. The Vault client was exercised by hand against a Vault 2.2.3 dev server instead; what was confirmed and what remains is recorded under "Manual walkthrough (T060)" in `specs/001-external-secret-backends/research.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**, **US3 (Phase 5)**: Depend on US1 (they extend and test `services/actions/external_secrets.go`); independent of each other
- **US4 (Phase 6)**: Depends on US1; T042 also touches the organization deletion path of T030
- **US5 (Phase 7)**: Depends on US1 and on the lease tracking of US4 (T037–T041)
- **US6 (Phase 8)**: Depends on US1; independent of US2–US5
- **Polish (Phase 9)**: Depends on all stories that are being delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─→ US2
                            ├─→ US3
                            ├─→ US4 ──→ US5
                            └─→ US6
```

### Within Each User Story

- Models before services, services before routers and templates
- In US1: T011 and T020 before T021; T012 before T013, T014, T016, T018; T015 before T016; T017 before T018; T018 before T019; T021 before T022 and T024; T025 after T021
- In US4: T037 and T038 before T039; T039 before T040, T041, T042
- In US5: T045 first; T047 before T048
- Test tasks last in each story

### Parallel Opportunities

- Foundational: T004–T010 touch different files and can all run in parallel after T003
- US1: T011, T015, T017 and T023 in parallel; the connection management chain (T012–T019) and the resolution chain (T020–T022, T024) can be worked on by two people; T026 in parallel with T027
- US2: T029 and T030 in parallel with T028
- US4: T037 in parallel with T036/T038; T043 in parallel with T044
- US6: T050 and T055 in parallel with the rest
- After US1, US2, US3, US4 and US6 can proceed in parallel, with care in `services/actions/external_secrets.go` and `tests/integration/actions_external_secrets_test.go`, which several stories extend

---

## Parallel Example: User Story 1

```bash
# After Foundational, start together:
Task: "T011 Implement the Vault client in modules/secretbackend/vault.go"
Task: "T015 Define API structs in modules/structs/secret_backend.go"
Task: "T017 Add connection and policy forms to services/forms/org.go"
Task: "T012 Implement connection management in services/secrets/backend.go"

# Two chains in parallel once T011 and T012 are done:
Chain A: T013 → T014 → T016 → T018 → T019   (management: service, API, web)
Chain B: T020 → T021 → T022 → T024          (job-time resolution and job view)
```

## Parallel Example: Foundational

```bash
Task: "T004 models/secret/backend.go"
Task: "T005 models/secret/backend_grant.go"
Task: "T006 models/secret/resolution.go"
Task: "T007 modules/secretbackend/path.go"
Task: "T008 modules/secretbackend/backend.go"
Task: "T009 modules/actions/jobparser/external_secrets.go"
Task: "T010 models/secret/secret.go trusted-trigger predicate"
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 and validate it with T026 and T027
4. Complete Phases 4 and 5 (US2, US3) before enabling the feature anywhere real: the spec ranks all three P1, and US2 and US3 carry the tests that prove the isolation and fork guarantees the checks in T021 are meant to give
5. **STOP and VALIDATE**: quickstart.md rows 1–12

### Incremental Delivery

1. Setup + Foundational → schema and pure logic in place, feature still off by default
2. US1 → a secret can be used from Vault, then AWS
3. US2 + US3 → dynamic paths, lifecycle cleanup, adversarial coverage; first releasable increment
4. US4 → version pinning and leases
5. US5 → passthrough (or its documented unavailability)
6. US6 → audit, health schedule, owner detail, metrics
7. Polish

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. US1 split into the management chain and the resolution chain
3. Then one person each on US2+US3, US4 (followed by US5) and US6

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Environment restrictions (FR-012, spec US2 scenario 8) have no tasks: research.md D14 defers them until Gitea can establish a job's environment
- No cross-job cache, retained-value setting or reuse metric is built (D8); none of the tasks should add one
- Three third-party details are verified inside T002, T025 and T045, each with the fallback given in research.md
- Commit after each task or logical group, using Conventional Commits as `AGENTS.md` requires
