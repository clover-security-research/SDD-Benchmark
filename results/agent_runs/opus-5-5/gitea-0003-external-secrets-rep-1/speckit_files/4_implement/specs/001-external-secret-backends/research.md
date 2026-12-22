# Research: External Secret Backends for Actions

All "NEEDS CLARIFICATION" items from the plan's Technical Context are resolved below. Nobody was available to answer questions, so each decision was made from the spec, the existing code and prior art, and is recorded here for review.

## Prior art

- **GitLab CI** has a native job-level `secrets:` keyword (`vault:`, `aws_secrets_manager:`, `gcp_secret_manager:`, `azure_key_vault:`), keyed by the variable name the job receives. It authenticates with per-job `id_tokens` (JWT) against Vault's JWT auth method, so the backend authorizes and audits each project separately. This is the closest prior art to this feature, and it uses the same identity model as Decision 1 in the spec.
- **GitHub Actions** has no server-side resolution. Instead, actions such as `hashicorp/vault-action` and `aws-actions/configure-aws-credentials` exchange the job's OIDC token inside the job. Gitea already implements the GitHub-compatible OIDC token (`services/actions/oidc.go`, `routers/api/actions/oidc.go`), so customers can configure backend roles with the same claims they use for GitHub.

## R1. Per-job backend identity (FR-012)

- **Decision**: Gitea mints a short-lived Actions OIDC JWT **server-side** for each job that has external references, using the existing `createOIDCClaims`. It adds an `environment` claim. The JWT is exchanged at the backend: Vault `auth/<mount>/login` (JWT auth method), or AWS STS `AssumeRoleWithWebIdentity`. The JWT never reaches the job, so minting it does not need the job's `id-token: write` permission.
- **Rationale**: The existing token already carries `repository_id`, `run_id`, `ref`, `ref_protected`, `event_name`, `workflow_ref` and `job_workflow_ref`, and its `sub` uses immutable owner and repo IDs. Backends verify it against Gitea's JWKS. This needs no stored credential and gives the backend per-repository attribution (SC-005).
- **Additions to the token**: `environment` (the evaluated job `environment` name, omitted when not declared) and `job_id` (the Gitea run-job ID), so that backend audit logs can tell jobs apart. Both claims are also added to the runner-requested token for consistency, and they appear in `claims_supported`.
- **Alternatives considered**: AppRole or static keys per connection (rejected by spec Decision 1); a separate signing key for secrets (rejected: customers would need to trust a second issuer, with no security gain because the issuer and claims are the same).

## R2. Workflow reference syntax (spec Decision 3)

- **Decision**: A Gitea-specific job-level key `external-secrets`, which is a mapping from secret name to reference:

  ```yaml
  external-secrets:
    DB_PASSWORD:
      connection: vault-prod
      path: ${{ format('secret/data/payments/{0}', inputs.service) }}
      key: password
    VAULT_TOKEN:
      connection: vault-prod
      passthrough: true
  ```

  Values are exposed through the existing `secrets` context (`${{ secrets.DB_PASSWORD }}`), so they get the runner's existing secret masking. Within the declaring job, an external name overrides a stored secret with the same name.
- **Rationale**: This follows GitLab's job-level `secrets:` shape. It cannot be named `secrets` because that key already means the caller-job secret mapping (`secrets: inherit`). `path` and `environment` are ordinary scalars evaluated with the job evaluator (`jobparser.newJobEvaluator`) in the `github`/`gitea`, `inputs`, `vars`, `needs`, `matrix` and `strategy` contexts. This follows existing expression rules: whole-value `${{ }}` or `format()`, with no nested `${{ }}`.
- **Where it applies**: Jobs with `runs-on` only. It is added to `stepsJobKeys` in `modules/actions/jobparser/validate.go` and to `jobparser.Job` as `RawExternalSecrets yaml.Node`. It is removed from the payload sent to runners (in `runnerWorkflowPayload`), so runners never see connection names or paths.
- **Alternatives considered**: An `external:` prefix inside `${{ secrets.* }}` (rejected: expressions cannot carry connection, path and key cleanly, and they would be evaluated by the runner); a step-level `uses:` action (rejected: it would need a credential inside the job, which is the passthrough case and not the default).

## R3. Job `environment`

- **Finding**: `validate.go` accepts the `environment` key, but `jobparser.Job` drops it, so Gitea neither stores nor evaluates it today.
- **Decision**: Add `RawEnvironment yaml.Node` to `jobparser.Job` and accept both the string form and the `{name: ...}` form. Evaluate it at job start only for grant matching and the OIDC claim, and remove it from the runner payload, so runner behavior does not change. Per spec Decision 9, docs state that the environment narrows a grant but is not a security boundary.

## R4. When and where resolution happens, and timeout

- **Finding**: `services/actions/task.go:PickTask` claims a job and then calls `buildRunnerTask`, which calls `secret_model.GetSecretsOfTask`. All of this runs inside the runner's `FetchTask` request. act_runner's example config sets `fetch_timeout` to 5s. This comes from memory of act_runner's `config.example.yaml`; the implementation must confirm it. If the request context is cancelled, the claim is released.
- **Decision**: Resolve in `buildRunnerTask`, right after stored secrets are loaded, through a new `services/actions/externalsecret` package (`Resolve(ctx, task) (map[string]string, error)`). The overall budget per job is a fixed **3s**, with references read in parallel after one backend login per connection and job. This fits SC-007 (2s under normal conditions) and act_runner's default fetch timeout.
  - If resolution **fails**, which is a deterministic outcome for this job, the job must fail and must not be retried by another runner. `PickTask` stops the task with `StatusFailure` (`actions_model.StopTask`), writes a job summary that names the failing reference (R10), records audit events, notifies, and returns "no task" to the runner.
  - If the **request context is cancelled** after resolution (the runner went away), the existing release path runs, and any leases or tokens obtained are revoked right away. The next pickup resolves again, which is safe because values are never cached.
- **Alternatives considered**: Resolving before claim and caching encrypted values (rejected by FR-014 and FR-015); a new runner-protocol call to fetch secrets lazily (rejected: it needs runner changes and breaks existing runners); a configurable timeout (rejected for now: no realistic need, and it can be added later).

## R5. Fork pull requests and untrusted triggers (FR-020)

- **Decision**: The check lives in `Resolve`, before any backend contact. If `run.IsForkPullRequest && run.TriggerEvent != pull_request_target`, every reference is **skipped**. There is no backend call and no OIDC JWT is minted. The names are left out of the `secrets` context, exactly as stored secrets are today, and each reference gets a `skip` audit event. The job still runs, and its summary lists the references as "skipped: fork pull request". For `pull_request_target`, a grant must have `AllowPullRequestTarget`; otherwise the reference is denied and the job fails.
- **Rationale**: US6.1 requires that external references behave "the same way stored secrets already do for fork pull requests", and `GetSecretsOfTask` leaves those names out and runs the job. This is not the silent empty substitution that US2.5 forbids, because US2.5 covers a disabled feature or a missing connection on trusted runs. The skip is visible in the summary and in the audit log. `pull_request_target` is stricter than for stored secrets, per spec Decision 5.

## R6. Path normalization and policy matching (FR-010, FR-011)

- **Decision**:
  1. Evaluate the expression.
  2. Reject the path if it contains any character outside `[A-Za-z0-9._\-/+=@]`. This covers `%`, so encoded separators cannot get through, as well as `\`, whitespace and control characters.
  3. Reject a leading or trailing `/`, empty segments, and `.` or `..` segments.
  4. Match the result against grant patterns with `modules/glob` using the `/` separator: `*` matches within one segment and `**` matches across segments.

  Patterns are validated with the same charset when they are saved. Path segments are URL-escaped again when the backend request is built.
- **Grant matching**: A grant applies when all of the following hold:
  - the repository is in the same org as the connection: `repo.OwnerID == connection.OwnerID`, checked at resolution time, so transferred repositories lose access;
  - the grant covers all repositories, or its repository IDs include the repository;
  - the environment list is empty or contains the evaluated environment;
  - `ProtectedRefsOnly` is false or the ref is protected (`ref_protected` from `GenerateGiteaContext`);
  - the trigger rule allows the event;
  - a path pattern matches.

  Passthrough references need a matching grant with `AllowPassthrough`. They have no path and are matched on the other conditions.
- **Alternatives considered**: Regex patterns (rejected: easy to write overly broad rules); prefix-only matching (rejected: cannot express `secret/data/*/db`).

## R7. HashiCorp Vault client

- **Decision**: A small hand-written HTTP client in `services/actions/externalsecret/vault.go` that uses only these endpoints:
  - `POST /v1/auth/{mount}/login` with `{role, jwt}`;
  - `POST /v1/auth/token/renew-self`;
  - `POST /v1/auth/token/revoke-self`;
  - `GET /v1/{path}` to read;
  - `PUT /v1/sys/leases/renew` and `PUT /v1/sys/leases/revoke`;
  - `POST /v1/auth/token/create` (passthrough only);
  - `GET /v1/sys/health` (health check).

  It sends the optional `X-Vault-Namespace` header. A KV v2 response is detected by the presence of both `data.data` and `data.metadata` objects; otherwise `data` is used. `key` is required for Vault, and non-string values are rejected.
- **Rationale**: `github.com/hashicorp/vault/api` brings a large dependency tree for about 7 calls. `docs/guidelines-backend.md` requires justifying every `go.mod` change.
- **Token and lease lifetime** (FR-017, FR-018, SC-006):
  - **Login token TTL**: When the login token's TTL is longer than the job's maximum run time, the resolution fails with a clear configuration error. The job maximum is `[actions] ENDLESS_TASK_TIMEOUT`, measured from task start. Only Gitea holds this token, and Gitea renews it only up to the job deadline, so its lifetime is bounded.
  - **KV-only jobs**: When no leased secret and no passthrough is involved, Gitea revokes the token (`revoke-self`) right after the reads.
  - **Jobs with leases or passthrough**: Gitea renews the token once, straight away, with `increment = deadline - now` (the role's `token_max_ttl` caps it). It keeps the token **in memory only**, keyed by task ID. Leases are children of the token, so no lease can outlive the job deadline.
  - **Lease renewal and revocation**: A sweep (R9) renews leases with `sys/leases/renew`, which Vault's default policy allows. When the job ends, Gitea revokes everything with `revoke-self` on the in-memory token.
  - **After a restart, or on another instance**, the token is not in memory. For still-running jobs, Gitea logs in again with a fresh JWT for the job and renews the leases. For ended jobs, it calls `sys/leases/revoke` for each stored lease ID. That call needs an extra, path-scoped capability in the role policy, which the docs recommend. If the capability is missing, the lease still dies when its parent token expires at the job deadline, which satisfies the "or else expire" branch of SC-006.
  - **Passthrough**: Gitea creates a child token of the login token (`auth/token/create` with `ttl` and `explicit_max_ttl` set to the remaining time to the job deadline). The child dies with its parent, and both are revoked when the job ends. A role that allows passthrough needs `auth/token/create`, which the docs list.
- **Alternatives considered**:
  - Storing the Vault token encrypted in the DB to survive restarts (rejected: SC-008 says no credential in the DB).
  - Using a separate login for passthrough (rejected: the job could renew that token past the job deadline).
  - Requiring `token_explicit_max_ttl` on every role (rejected: too strict for KV-only use).

## R8. AWS Secrets Manager client

- **Decision**: Add the AWS SDK for Go v2 modules `github.com/aws/aws-sdk-go-v2` (`aws`, `credentials`), `service/sts` and `service/secretsmanager`. Do not add `config`, so that no ambient credentials, environment variables or IMDS lookups are used. The client calls:
  - `AssumeRoleWithWebIdentity`, with `RoleSessionName = gitea-<repoID>-<runID>-<jobID>` so CloudTrail can attribute each job, and `DurationSeconds = 900`;
  - `GetSecretValue` with `SecretId = path`, where `key` optionally picks a top-level string field from a JSON `SecretString`.

  All SDK HTTP traffic uses the egress policy transport (R11).
- **Passthrough**: Gitea calls `AssumeRoleWithWebIdentity` with `DurationSeconds = min(ENDLESS_TASK_TIMEOUT, 12h)` and delivers `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN` as masked secrets, prefixed by the reference name. These STS credentials cannot be revoked, so they expire at the job deadline (the SC-006 "expire" branch). If `ENDLESS_TASK_TIMEOUT` is shorter than STS's 15-minute minimum, AWS passthrough is refused with a clear error. No lease row is stored for AWS reads, because they have no lease concept. Passthrough is still audited.
- **Rationale**: SigV4 signing is security-sensitive and easy to get subtly wrong. The SDK is the canonical client. It was not confirmed (the module cache is offline) that minio-go's `pkg/signer`, already in the tree, can sign for services other than S3 and STS. The implementation should check it before adding the SDK; if it can, prefer it and drop the SDK dependency.
- **Alternatives considered**: Hand-written SigV4 (rejected: risk); `aws-sdk-go-v2/config` (rejected: it picks up ambient instance credentials, which would break the per-job identity).

- **Implementation outcome (T060)**: minio-go's `pkg/signer`, already in the tree, has `SignV4WithServiceType`, which signs for any service name. The implementation uses it with the service `secretsmanager` and sends `X-Amz-Content-Sha256` with the payload hash, so the canonical request carries the real hash. STS `AssumeRoleWithWebIdentity` is an unsigned form POST and needs no signer. **No AWS SDK was added to `go.mod`.** The requests are tested against an `httptest` fake only; the signature has not yet been verified against real AWS.
- **CA bundle for AWS**: The optional `ca_cert_pem` is also honored for AWS connections, for endpoint overrides behind a private CA (for example a VPC endpoint proxy or LocalStack). The integration test relies on it.

## R9. Lease records, renewal and revocation sweep

- **Decision**: A new table `action_task_external_secret` with one row per resolved reference per task. It records what the job resolved (FR-023) and, for leased rows, the lease identifiers (FR-018). It never stores values or tokens. A new cron task `actions_external_secret_leases` (default `@every 30s`, `RunAtStart: true`, registered in `services/cron/tasks_actions.go` only when the feature is enabled) does three things:
  - for rows in `active` state whose task has a final status: revoke, then set `revoked`, or `expired` if the deadline has passed;
  - for rows of running tasks whose lease expires within 2 sweep intervals: renew, capped at the deadline;
  - drop in-memory tokens whose task has ended, after revoking them.

  State changes use conditional `UPDATE ... WHERE state = 'active'`, so concurrent instances don't revoke twice.
- **Rationale**: A 30s sweep meets SC-006 (≤1 minute) without hooking every job-status path, and it also covers abandonment and restarts.
- **Alternatives considered**: Revoking in `WorkflowJobStatusUpdate` notifications (rejected as the only mechanism: it is not restart-safe and would duplicate the sweep).

## R10. Job summary and failure message (FR-023, FR-013)

- **Finding**: `services/actions/invalid_workflow.go` already inserts a server-written `ActionRunJobSummary` row, and the job view lists summaries per job.
- **Decision**: After a successful resolution, upsert one summary row for the job attempt with a reserved `StepIndex = -1`. It is a Markdown table of connection, evaluated path and key, plus "passthrough token issued" where that applies. On failure, the same row holds the error, which names the reference and the reason category: `not allowed by policy`, `invalid path`, `backend denied`, `not found`, `backend unreachable`, `timed out`, `connection not found`, `feature disabled` or `unavailable for fork pull requests`. It never includes values or backend response bodies.

## R11. Network policy (FR-006)

- **Decision**: Add `egress.NewSecretBackendPolicy()`, which returns `NewSecurityPolicy("secret-backend")` and so reuses `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, plus `WithLocalNeedsIPAllow()`. Each connection's HTTP client uses `policy.NewHTTPTransport()`, which checks every dial (DNS-rebinding safe). `CheckRedirect` re-checks redirect targets with `CheckHostIPs`, and Gitea refuses cross-host redirects outright. On save, the endpoint is pre-checked with `CheckHostIPs` and rejected with the policy's error message. For AWS, the derived STS and Secrets Manager hosts are checked as well.
- **Rationale**: This gives exactly the behavior in spec US1.3: in the default lax mode, loopback, link-local and private addresses are blocked, and in strict mode the host must be on the allow list. Admins allow private Vault hosts with a CIDR entry in `ALLOWED_HOST_LIST`, as they do for webhooks.

## R12. Health checks (FR-007)

- **Decision**: Health is stored as `health_status` (`unknown|reachable|unreachable|blocked`) and `health_checked_unix`, with no response bodies. It is checked on demand (UI button and API `POST .../health`) and by the cron task `actions_secret_backend_health` (`@every 10m`). For Vault, any HTTP response from `GET /v1/sys/health` counts as reachable. For AWS, any HTTPS response from the regional Secrets Manager endpoint counts.

## R13. Enablement setting (FR-001)

- **Decision**: `[actions] EXTERNAL_SECRETS_ENABLED = false` in `modules/setting/actions.go` and `custom/conf/app.example.ini`. A companion cheat-sheet PR goes to the docs repository, per `docs/development.md`. When the setting is off:
  - the web routes and the navbar entry are absent, and the API routes return 404;
  - cron tasks are not registered;
  - jobs that declare `external-secrets` fail at pickup with `feature disabled`.

## R14. Sensitive connection material (FR-005)

- **Decision**: Both supported auth methods use per-job OIDC federation. No connection stores credential material: Vault needs the mount, role, namespace, audience and optional CA bundle, and AWS needs the region, role ARN and audience. None of these is secret. FR-005 is met because nothing sensitive is stored. If a future auth type needs a secret, it will use `secret_module.EncryptSecret(setting.SecretKey, …)`, as Actions secrets do, and will be write-only in forms and API.
- **CA bundle**: An optional PEM field used to verify a private Vault CA. It is public data, so it can be shown in the edit form and the API.

## R15. Roles per grant

- **Decision**: A connection has a default backend role: the Vault role name or the AWS role ARN. A grant may override it. Backend operators can then create one role per repository, bound by `repository_id` and `ref_protected` claims, or a templated role. The docs recommend binding on `repository_id`, not the repository name, as the stable identity.

## R16. Audit events (FR-022)

- **Decision**: New actions in `models/audit/action.go`:
  - org scope, recorded with `audit.Record` from routers and services:
    - `organization:secret_backend:add|update|remove`;
    - `organization:secret_backend:grant_add|grant_update|grant_remove`;
  - repository scope, recorded with `audit.RecordAs(ctx, user_model.NewActionsUser(), …)` and origin `system`:
    - `actions:external_secret:resolve|deny|fail|skip`;
    - `actions:external_secret:lease_issue|lease_revoke`;
    - `actions:external_secret:passthrough`.

  The metadata includes the run ID, job ID, connection, path, key, reason and lease ID, and never values or tokens.

## R17. Scope cuts (recorded decisions)

- FR-008's optional read-only view for repository admins is **not** built in this release (it is a MAY). Repository admins see the references and their errors in job summaries.
- No per-reference version pinning (FR-016).
- No Azure Key Vault or GCP. The backend type enum is closed and rejects other values (FR-004).
- No push of rotated values into running jobs (FR-019). This is documented.

## Implementation notes (recorded during /speckit-implement)

- **Role on the lease row**: `action_task_external_secret` has an extra `role` column, the backend role the job logged in with. It is an identifier, not a credential. The lease sweep needs it to log in again after a restart, because the matching grant may have changed since.
- **Evaluation context**: `services/actions` evaluates `external-secrets` and `environment`, because the contexts (`inputs`, `needs`, `vars`, `github`) are built there. It passes the evaluated references to `externalsecret.Resolve` together with a token minter, which avoids an import cycle with `services/actions`.
- **Resolution order in `buildRunnerTask`**: Resolution runs last, after the runner payload is built, so that a task that fails to build never takes a lease.
- **OIDC token minting**: `MintJobOIDCToken(ctx, job, audience, environment)` takes the evaluated environment as an extra argument. `MintTaskOIDCToken(ctx, taskID, audience)` wraps it for the sweep.
- **Job summary**: The summary row uses `StepIndex = -1` through a new `UpsertServerJobSummary`, because the runner-facing upsert rejects negative step indexes.
- **API scope**: The API returns 404 through a middleware that checks the setting on each request, rather than through conditional route registration. This keeps it testable without rebuilding routes.
- **Manual Vault scenario (T073)**: Not run, because no Vault binary is available in the implementation environment. The integration test covers the same flows against a fake Vault over TLS.
