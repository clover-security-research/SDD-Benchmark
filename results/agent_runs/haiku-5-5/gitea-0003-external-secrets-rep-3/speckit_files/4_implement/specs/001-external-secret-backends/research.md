# Research: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-12-24

Each decision lists the repository evidence it rests on. Items marked **unverified** could not be confirmed here and must be checked during implementation.

## R-01 Prior art

- **Decision**: No upstream Gitea design was adopted as-is. Designs for comparison are GitHub Actions OIDC with HashiCorp `vault-action`, and GitLab CI secrets with Vault and the GitLab Secrets Manager design.
- **Rationale**: The GitHub model needs the runner to hold an OIDC identity that Vault trusts. The Gitea forum thread on Vault integration says Gitea cannot act as an OIDC provider, so that model is not available here. Our connection-identity model (FR-013) avoids the need for an OIDC provider by using credentials stored on the connection. GitLab's CI `secrets:` keyword shows the reference shape (connection, path, key) we adopt in `contracts/workflow-syntax.md`.
- **Evidence**: `gh` is not installed. The GitHub REST API was read directly on 2026-12-24 (`api.github.com/repos/go-gitea/gitea`).
  - https://github.com/go-gitea/gitea/pull/22142 is a PR, not an issue. Title "Secrets storage with SecretKey encrypted", merged 2022-12-20. It is the prior art for storing Actions secrets encrypted with `SecretKey`, which R-11 reuses.
  - https://github.com/go-gitea/gitea/issues/28190 is open (opened 2023-11-24), titled "External Secrets Integration for Gitea Actions". It asks for Vault retrieval and a per-job way to name secrets, which is this feature. Comments from 2025 say it is waiting on an OIDC provider.
  - Related OIDC work, closed without merge: https://github.com/go-gitea/gitea/pull/25664, https://github.com/go-gitea/gitea/pull/33945, and the issue https://github.com/go-gitea/gitea/issues/26383. This supports the decision not to use the OIDC model.
  - Open related PR: https://github.com/go-gitea/gitea/pull/27725 (instance-level secrets). It is not a Vault design.
  - Not found: any upstream PR that adds a Vault or external secret backend to Actions.
- **Alternatives considered**: Copy GitHub's OIDC flow (rejected: needs an OIDC provider Gitea lacks). Store secrets in Gitea and sync them from the backend (rejected: FR-012 forbids persistent storage of resolved values).

## R-02 Resolution point and failure path

- **Decision**: Resolve references in `buildRunnerTask` (`services/actions/task.go`), directly after `secret_model.GetSecretsOfTask`. On error, fail the job; do not requeue it.
- **Rationale**: `buildRunnerTask` already gathers secrets, vars, needs and context for the runner payload, and the spec requires resolution before the first step (FR-010). The existing error branch at `services/actions/task.go` calls `releaseTaskForRunnerCleanup`, which returns the job to the waiting queue. That is the wrong outcome for FR-014 and for permanent errors such as a missing path, so resolution errors need a distinct branch that marks the job failed.
- **Evidence**: `services/actions/task.go` (`buildRunnerTask`, the `releaseTaskForRunnerCleanup` call in the pick-up path). **Unverified**: the exact helper that marks a claimed job as failed without steps. Look for the existing path used when a workflow payload is invalid, and reuse it.
- **Alternatives considered**: Resolve in the runner (rejected: the runner would hold backend credentials, which FR-013 and FR-018 do not allow). Resolve at queue time in `CreateTaskForRunner` (rejected: it runs inside the claim transaction, and a backend call there would hold it open).

## R-03 Secret handover to the runner and masking

- **Decision**: Put resolved values into the existing `Secrets` map of `runnerv1.Task`. The runner already masks values in that map.
- **Rationale**: `buildRunnerTask` already sets `Secrets: secrets`, so the masking path in the runner is reused, and no protocol change is needed (FR-011).
- **Evidence**: `services/actions/task.go:175` (`Secrets: secrets`), `models/secret/secret.go` `GetSecretsOfTask`. **Unverified**: that the runner masks every value in that map and not only `secrets:` references. Confirm in the runner code before relying on it.
- **Alternatives considered**: Pass values as a new task field (rejected: runner protocol change for no benefit).

## R-04 Vault client

- **Decision**: Implement the Vault driver with the Go standard library HTTP client, using Vault's HTTP API (KV v2 read, `sys/leases/renew`, `sys/leases/revoke`, token create for passthrough), through the egress policy transport.
- **Rationale**: Only a few endpoints are needed. This avoids adding a large dependency and keeps the egress transport in control, as FR-033 requires.
- **Evidence**: `modules/egress/policies.go` already builds transports from policies (`NewMigrationPolicy`, `NewGitPolicy`), and `services/webhook/deliver.go:277` uses `egress.NewWebhookPolicy().NewHTTPTransport()`. **Unverified**: whether `go.mod` already pins a Vault client. It was not checked, so confirm with `grep vault go.mod`.
- **Alternatives considered**: `github.com/hashicorp/vault/api` (rejected: large dependency tree, and its own HTTP client would bypass the egress policy unless wired in carefully).

## R-05 Egress policy for backend calls

- **Decision**: Add `NewSecretBackendPolicy()` in `modules/egress/policies.go`, with a `[secret_backend]` section using `EGRESS_MODE` and `ALLOWED_HOST_LIST`, the same pattern as `[migrations]`. Validate addresses against this policy at save time (FR-004) and again at call time (FR-033).
- **Rationale**: FR-004 and FR-033 need one policy that both the save check and the call check use. The migrations and webhook policies already show this pattern.
- **Evidence**: `modules/setting/migrations.go` (`EgressMode`, `AllowedHostList`, `checkHostList`), `modules/egress/policies.go` (`newMigrationPolicy`, `policy.WithAllow(...)`).
- **Alternatives considered**: Reuse `[security] ALLOWED_HOST_LIST` (rejected: it is shared with webhooks and would couple two admin decisions).

## R-06 Cache

- **Decision**: Use `modules/cache` `StringCache` with key `secretbackend:<connection-id>:<path>:<key>`, TTL 60 s. Invalidate by deleting keys for the connection on edit, disable, delete or policy change (FR-021). The key never contains a value.
- **Rationale**: The cache already supports per-key TTL and delete, so no new cache store is needed. A cache keyed by connection ID means edits are invalidated with a fixed set of keys. Note that invalidation needs the list of keys for a connection. Track the set of cached paths per connection, or use a prefix scan if the backend supports it. **Unverified**: whether Redis and memory backends both implement a prefix scan. If not, keep a per-connection index key.
- **Evidence**: `modules/cache/string_cache.go` interface: `Put(key, value string, ttl int64)` (TTL in seconds, negative removes), `Delete(key)`, `PutJSON`, `GetJSON`.
- **Alternatives considered**: Per-job cache (rejected: FR-019 needs sharing across jobs within the window). Caching in the DB (rejected: a value would then be persisted, which FR-012 forbids; an encrypted-at-rest cache would be a different threat model and is not needed).

## R-07 Cache window configuration

- **Decision**: The 60-second window is a fixed instance setting (`[secret_backend] CACHE_TTL`, default 60) and is not configurable per connection, as the spec Assumptions state.
- **Rationale**: The spec fixes this policy, and a per-connection setting would multiply the revocation exposure window.
- **Evidence**: `spec.md` Assumptions (cache window). Settings sections are read in `modules/setting/*.go`.

## R-08 Leases and release at job end

- **Decision**: Record the lease ID in the per-job resolution record. Release leases from the task completion path in `services/actions` for success, failure and cancel. Renew only when the job is running. On renewal failure, write an audit event and mark the reference unusable for new resolutions (FR-024).
- **Rationale**: Completion is one place for all terminal states, so release is not missed on cancel.
- **Evidence**: `services/actions/task.go` task finish handling. **Unverified**: the exact function that handles all terminal states, including cancel from the UI. Find it before implementing and confirm it is reached on cancel.
- **Alternatives considered**: Rely on lease TTL only (rejected: credentials stay valid after the job ends, which FR-023 forbids).

## R-09 Usage policy evaluation

- **Decision**: Evaluate in one pure function in `modules/secretbackend/policy.go`, called before any backend call (FR-016). The inputs are the connection policy, the job's repository ID and the job's `environment:` value (already accepted by the job parser).
- **Rationale**: A pure function is unit-testable, and "no backend call on denial" is easy to assert.
- **Evidence**: `modules/actions/jobparser/validate.go` (`stepsJobKeys` includes `environment`). The job-level `environment` key is already validated; the value must be read from the parsed job. **Unverified**: the field name on the parsed job struct. Check `modules/actions/jobparser` before implementing.
- **Alternatives considered**: Check policy at save time only (rejected: FR-017 needs policy changes to apply to new jobs).

## R-10 Fork pull requests

- **Decision**: In `GetSecretsOfTask`, the fork-PR early return already withholds stored secrets. Add a check in the resolution path: if the run is a fork PR and not `pull_request_target`, a job with external references fails before any step runs. No backend call and no passthrough token.
- **Rationale**: The spec requires failure, not silent omission (spec Assumptions, Fork pull requests).
- **Evidence**: `models/secret/secret.go` `GetSecretsOfTask` (`task.Job.Run.IsForkPullRequest` check, and the exception for `pull_request_target`). Decide explicitly whether `pull_request_target` may resolve; FR-018 forbids fork PRs without restricting the event, so **the plan refuses external references for every fork-PR run, including `pull_request_target`**. This is stricter than stored secrets and matches the spec's failure rule. Record this as a decision for review.

## R-11 Encryption of connection credentials

- **Decision**: Store connection credentials with `secret_module.EncryptSecret(setting.SecretKey, ...)`, the same helper used for stored Actions secrets. Credentials are never returned by any API or page (FR-005).
- **Rationale**: Reuses an existing, reviewed encryption path and key.
- **Evidence**: `modules/secret/secret.go:58` (`EncryptSecret`), `:69` (`DecryptSecret`), `models/secret/secret.go` (`GetSecretsOfTask` decrypts with `setting.SecretKey`), `modules/setting/security.go:147` (`SecretKey`).

## R-12 Audit

- **Decision**: New audit actions defined with `define()` in `models/audit/action.go` (for example `secret_backend:create`, `secret_backend:update`, `secret_backend:delete`, `secret_backend:policy`, `secret_backend:resolve`, `secret_backend:lease`). Record through `services/audit.Record` / `RecordAs`. Metadata contains no values.
- **Rationale**: Matches the existing audit model and the FR-031 and FR-032 fields.
- **Evidence**: `models/audit/action.go` (`define`, duplicate-name panic), `services/audit/event.go:114` (`Record`), `:120` (`RecordAs`), `models/audit/audit_event.go` (`ActorCredential` already records `gitea-actions:<task id>`, which covers resolution events made by jobs).

## R-13 Job summary

- **Decision**: Persist one resolution record per (task, reference) with connection, path, key and cache outcome, and no value. The job summary reads these records.
- **Rationale**: The summary must not depend on audit retention (spec Assumptions).
- **Evidence**: `models/actions/run_job_summary.go` exists and is the natural read point. **Unverified**: how the summary view is rendered from it. Check `templates/` and `ActionRunJobView.vue` before implementing.

## R-14 Feature flag and settings

- **Decision**: `[secret_backend] ENABLED` defaults to false, as a product-level setting (spec Assumptions, Instance enablement). When disabled, API routes and pages are not registered for the feature, and jobs with `external-secrets` fail before any step with a message that names the feature.
- **Rationale**: FR-007 and the instance-level rollout in the spec.
- **Evidence**: `modules/setting/actions.go` has `Actions.Enabled` as a precedent for an instance-level feature setting.

## R-15 Health checks

- **Decision**: Register a periodic task in `services/cron` (`tasks_actions.go` or a new `tasks_secret_backend.go`) that calls the provider's `Health` and records status and last successful check time (FR-006).
- **Rationale**: The cron registration pattern already exists for Actions tasks.
- **Evidence**: `services/cron/tasks_actions.go` exists. **Unverified**: the registration call signature. Check `services/cron/cron.go` before implementing.

## R-16 Frontend and templates

- **Decision**: Build the settings pages with Go templates under `templates/org/settings/`, following the existing org Actions secrets and variables pages. Add TS/Vue only if the form needs client behavior.
- **Rationale**: The existing org Actions settings use templates (`routers/web/web.go` routes for variables and secrets are template-backed). Keep parity.
- **Evidence**: `routers/web/web.go:480-483` (variables routes), `:698-699` (org secrets and variables routes). Frontend rules in `docs/guidelines-frontend.md` apply, including `tw-*` utilities.

## R-17 API

- **Decision**: Expose connections under `/orgs/{org}/actions/secret-backends` in `routers/api/v1/api.go`, mirroring `/orgs/{org}/actions/secrets` (`routers/api/v1/api.go:988`). Owner-only, the same `reqManagerCheck` as secrets (FR-029). Run `make generate-swagger` after changes.
- **Rationale**: Route shape, auth check and swagger generation already exist for secrets.
- **Evidence**: `routers/api/v1/api.go:984-990` (`/actions/secrets` group with `reqManagerCheck`), `AGENTS.md` (`make generate-swagger` after API changes).

## Open items for implementation

- Confirm the upstream issue content for R-01 before merge.
- Confirm runner masking for the whole `Secrets` map (R-03).
- Confirm the job-failure helper for R-02, the parsed `environment` field for R-09, and the cron registration call for R-15.
- Confirm `vault` is not already in `go.mod` (R-04).

## Resolved open items (T001)

- **R-01 upstream**: not checked here (`gh` is not installed and no network lookup was done). Still to be confirmed before merge (T069).
- **R-02 failure helper**: no helper marks a claimed job failed without steps. The helper is `actions_model.StopTask(ctx, taskID, actions_model.StatusFailure)` in `models/actions/task.go`, which sets the task, its job and its steps to the given status. Its existing caller is `services/actions/clear_tasks.go:164`. `buildRunnerTask` errors still go to `releaseTaskForRunnerCleanup` in `PickTask`, so resolution errors are returned as a typed error and `PickTask` calls `StopTask` for them instead.
- **R-03 masking**: `Secrets` in `runnerv1.Task` is handed to the runner by `services/actions/task.go:175`. Whether the runner masks every entry is in the runner repository (`gitea.dev/actionslib`), not in this tree, so it is **unverified here**.
- **R-09 environment field**: the job-level `environment:` key is not a field on `actionslib` `model.Job` (v1.5.2 has only `Env` and `Environment()` for `env:`). Read it from the raw job YAML of the workflow payload, or from the job's parsed YAML node, not from a struct field.
- **R-15 cron registration**: `RegisterTaskFatal(name, &BaseConfig{Enabled, RunAtStart, Schedule}, func(ctx, *user_model.User, *BaseConfig) error)` in `services/cron/tasks.go:221`, called from `initActionsTasks` in `services/cron/tasks_actions.go:14`.
- **R-04 vault**: `vault` is not in `go.mod` (checked with `grep -i vault go.mod`).
- **T010 migrations**: no `modelmigration/` entry. `SecretBackendConnection` and `SecretBackendResolution` are new tables registered with `db.RegisterModel`, and `docs/development.md` requires a migration only for a breaking change to an existing persisted struct.
