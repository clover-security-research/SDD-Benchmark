# Research: External Secret Backends & Rotation for Actions

Findings marked **Verified** were checked in this checkout, in `gitea.dev/actionslib` v1.5.2 (the version in `go.mod`), or in the `main` branch of `gitea.com/gitea/runner` on 2026-12-25. AWS statements were checked against the STS, IAM and Secrets Manager reference pages on the same day, but not against a live account.

## R1. Parsing `secrets.ext(...)`

**Decision**: Rewrite references inside `jobparser.resolveYamlAliases`, after `model.ReadWorkflowNode` and before any decoding. Each `secrets.ext('<connection>', '<path>', '<key>')` call inside a `${{ }}` expression becomes `secrets.GITEA_EXT_<HEX>`, where `<HEX>` is the uppercase hex encoding of a JSON array `[kind, connection, path template, key]`. At dispatch, Gitea collects these names from the job payload, resolves them, and adds the values to `Task.Secrets` under the same names.

**Rationale**:

- **Verified**: the expression parser rejects `secrets.ext('v','p','k')` with "Unexpected symbol: '('", and workflow decoding fails, so today such a workflow is an invalid workflow file. `ReadWorkflowNode` itself does not check expressions, so rewriting the returned node is early enough.
- **Verified**: a workflow using `secrets.GITEA_EXT_7B2261` validates, parses and is stored unchanged.
- **Verified**: every server-side workflow reader (`ReadWorkflow`, `Parse`, `ParseRawSingleWorkflow`, `ParseWorkflowCallConfig`, `ValidateWorkflowStatic`) goes through `resolveYamlAliases`.
- **Verified**: `ScanExpression` ignores `}}` inside string literals, so the PRD form with nested `${{ }}` in the path splits correctly. The exported lexer (`exprparser.NewExprLexer`) returns the path as one string token with offsets, which is enough to rewrite without a second grammar.
- The name carries the whole reference, so it survives storage, matrix expansion and re-runs without a side table. It holds the template, never a value.
- Users cannot create stored secrets starting with `GITEA_` (`services/secrets/validation.go`), so names cannot collide. Writing an encoded name by hand is the same as writing the reference and goes through the same checks.
- Runners need no change: they see ordinary secrets.

**Consequences to handle**:

- `ParseCallerSecrets` accepts any `${{ secrets.NAME }}`. It must reject `GITEA_EXT_` names, because mapping individual references is out of scope for 1.29.
- Malformed calls (non-literal connection or key, wrong argument count) need a specific error instead of the generic parser one.
- References are allowed only where a runner evaluates secrets: workflow `env`, and a job's `env`, `defaults`, `container`, `services` and `steps`. `ValidateWorkflowStatic` rejects them anywhere else, including job `outputs`, because outputs are stored in Gitea's database.

**Alternatives considered**: extending the grammar in `actionslib` (separate repository, needs new runners, and the runner still could not resolve); replacing text in the raw YAML (breaks on YAML quoting); a new runner RPC for secrets (excludes existing runners).

## R2. Where resolution runs

**Decision**: Resolve after the job is claimed, outside the task-pick limiter, in a goroutine that is not tied to the runner's request. `FetchTask` waits up to 3 seconds. If resolution finishes, the task is returned in the same response. Otherwise `FetchTask` returns no task and the runner's old tasks version, and the same runner receives the task on a later poll. The finished task is held in process memory for at most 60 seconds, then its leases are released and the job returns to the queue.

**Rationale**:

- **Verified**: the runner's `fetch_timeout` defaults to 5 seconds, and it polls every 2 seconds, backing off to 5. FR-031 allows 30 seconds of retries. Resolving inside the request would hit the timeout, and `PickTask` would then release the claim, so a slow backend would requeue the job forever, which FR-029 forbids.
- **Verified**: `TryPickTask` holds one of `MAX_CONCURRENT_TASK_PICKS` (16) slots during `PickTask`. Waiting there would let one slow backend stop task assignment for the whole instance.
- FR-034 rules out keeping values in the database, cache or disk, so a pending task can live only in memory.

**Rules**:

- While a runner has a pending task it is not offered another job, so its capacity is never exceeded. Its poll waits on the pending task.
- A failed or refused reference stops the task with `StopTask(StatusFailure)`. It never uses `ReleaseTaskForRunner`. Only an *undelivered* task returns to the queue.
- Before delivery, the task is read again. If it is no longer running (cancelled meanwhile), it is discarded and its leases are released.

**Accepted limitations**:

- With several Gitea instances behind a load balancer, a poll may reach an instance that does not hold the pending task. That only happens when resolution takes over 3 seconds. The job is delivered on a later poll or requeued after 60 seconds.
- If the process crashes while a task is pending, the existing zombie cleanup fails the job after `ZOMBIE_TASK_TIMEOUT`.
- An ephemeral runner whose job fails at resolution is used up, because `UpdateTask` removes ephemeral runners when their task ends.

**Alternatives considered**: resolving before the claim (reads secrets for jobs no runner takes); raising the runner timeout (runner configuration is outside Gitea's control); encrypting pending values in the database (violates FR-034).

## R3. Backend clients

**Decision**: Write small HTTP clients in `modules/externalsecrets` for the needed calls. Add no Go dependency.

**Rationale**: Vault needs login, read, renew and revoke. AWS needs `GetSecretValue` and `AssumeRoleWithWebIdentity`. **Verified**: neither SDK is a dependency today, and `services/migrations/codecommit.go` already signs AWS requests with SigV4 in about 15 lines. The signing code moves to a shared `modules/util/awssigv4` helper used by both. Own clients also keep full control over redirects, proxying, error text and egress checks.

**Alternatives considered**: `hashicorp/vault/api` and `aws-sdk-go-v2` (large dependency trees; both bring their own retry, redirect and credential discovery behavior that would have to be disabled. AWS discovery could pick up the Gitea host's own credentials).

## R4. Outbound policy

**Decision**: Every client uses `egress.NewSecurityPolicy("external-secrets").NewHTTPTransport()` with `CheckRedirect` returning `http.ErrUseLastResponse`. Any 3xx is a failure. Saving also calls `CheckHostIPs` to give an early message.

**Rationale**: **Verified**: the policy checks the resolved address in the dialer's `Control` hook, so it covers DNS rebinding and applies on each connection. It reads `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. With an outbound proxy, the target is not checked on dial, which the spec accepts as a dependency. The client still calls `CheckHost` on the target URL before each call, as the webhook policy does, so listed-name rules hold with a proxy too.

Addresses must be `https`, without user info, query or fragment. Private certificate authorities come from the system trust store. There is no option to skip verification. Tests inject a certificate pool through an unexported hook.

## R5. Job identity

**Decision**: Issue tokens under a separate issuer, `<AppURL>api/actions/external-secrets`, with its own signing key, discovery document and JWKS. Reuse the claim builder and key loading from `services/actions/oidc.go`. The audience is `<issuer>/<connection UUID>`. `CreateOIDCToken` refuses any audience that starts with that issuer. See [contracts/job-identity.md](contracts/job-identity.md).

**Rationale**: **Verified**: a job with `id-token: write` can ask `/api/actions/oidc/token` for any audience, so today an audience alone would not separate the two (FR-036). Vault's `bound_issuer` is optional, so the issuer alone is not enough either. Together: a backend that trusts only the new issuer cannot accept job tokens at all, and one misconfigured to trust the old issuer still cannot be sent a matching audience.

The subject uses IDs only (`repository_owner_id:<id>:repository_id:<id>:...`). For OIDC providers it does not list by name, IAM documents only `sub`, `aud`, `oaud`, `amr` and `email` as condition keys, so the subject must carry repository and environment. CloudTrail records the subject, which gives AWS the per-job identity SC-005 needs. STS limits it to 255 characters, so environment names are limited to 100. IDs keep policies valid after a rename and stop a recreated repository from matching (FR-019).

**Alternatives considered**: reserving an audience under the existing issuer (depends on correct backend configuration only); a random connection secret in the claims (visible in backend logs).

## R6. Which grant applies

**Decision**: For one job and connection exactly one grant applies: the environment grant if its conditions hold, else the repository grant, else the all-repositories grant. All of the job's references to that connection use that grant's paths, role and credential. Uniqueness on (connection, repository, environment) makes this deterministic.

**Environment conditions**: the declared `environment` name matches (case-insensitive), the run's event is not a pull request event, the run's ref matches an allowed pattern, and `git_model.IsRefProtected` is true now.

**Findings**:

- **Verified**: `jobparser.Job` has no `environment` field, so the stored payload loses it. The field must be added to `Job` and `Clone`. Jobs queued before the upgrade have no environment and are refused environment grants.
- **Verified**: `runRefs` reports the *base* branch for `pull_request_target`. Checking ref protection alone would therefore let a pull request pass as `main`, so the event check is required (User Story 6, scenario 2).
- Allowed refs are `refs/heads/...` or `refs/tags/...` patterns using the same glob syntax as branch protection, because exact names are impractical for tags.

## R7. Untrusted runs

**Decision**: A run is untrusted if `run.IsForkPullRequest` is true, or it is a `workflow_run` run whose chain of triggering runs contains such a run. The chain is walked through `GetWorkflowRunEventPayload` at job start. A run that cannot be loaded makes the result untrusted.

**Rationale**: **Verified**: `IsForkPullRequest` is set for every event carrying a pull request, including `pull_request_target`, reviews and comments, and is true for AGit and unknown flows. Approval changes only `need_approval` and `approved_by`. A `workflow_run` run has no pull request, so its own flag is false. Gitea already limits these chains to five levels. Walking avoids a new column on `action_run`, and failing closed covers deleted runs.

The check runs first, before placeholders, grants or backends.

## R8. Leases

**Decision**: Store one lease row per backend session that has to be released, and derive everything else from current state. A cron task, `sync_external_secret_leases`, runs every 30 seconds. For each row it:

1. releases it if the task is missing or finished, the connection is missing or disabled, the grant is missing, the grant or connection version differs from the stored one, or the repository left the organization;
2. otherwise renews it when less than half its period remains.

**Rationale**: Jobs end in many places (`UpdateTaskByState`, `StopTask`, cancellation, zombie cleanup, run deletion). Deriving state needs no hook in any of them, survives restarts, and covers revocation (FR-040). A 30-second interval meets SC-008. Rows are claimed with a conditional `UPDATE` on `next_action_unix`, so several instances do not repeat work.

**Vault**: Gitea logs in once per job and connection. Every lease created with that token is its child, so `auth/token/revoke-self` releases them all. **Verified**: Vault's default policy allows `auth/token/renew-self`, `auth/token/revoke-self` and `sys/leases/renew`, so no extra backend policy is needed. The row is written right after login, before any read, so a crash cannot leave an unknown session with leases. If no read returned a lease, the session is revoked as soon as resolution ends.

**AWS**: no leases. Session credentials cannot be withdrawn and are held only in memory during resolution.

The task runs whenever Actions is enabled, even if `EXTERNAL_SECRETS` is off, so outstanding leases are still released. It then releases every row.

**Limits**: a lease period under one minute cannot be reliably renewed and is documented as unsupported.

## R9. One read per path

**Decision**: Group a job's references by (connection, completed path) and read each path once. Several keys come from the same response.

**Rationale**: FR-039 requires one read per reference within a job. Grouping by path rather than by reference matters for leased credentials: `username` and `password` must come from the same lease.

## R10. Limits and retries

**Decision**: One 30-second deadline covers a job's whole resolution, including waiting for a request slot. Each request has a 10-second timeout. Network errors, HTTP 429 and 5xx, and AWS throttling are retried with exponential backoff and jitter. Egress denials, 3xx and other 4xx are not. Each connection allows 10 simultaneous requests per Gitea process.

**Rationale**: The per-process limit matches `MAX_CONCURRENT_TASK_PICKS`, which is documented as per instance. A cluster-wide limit would need shared state on the hot path. For SC-009, 200 jobs with about 3 calls each at 50 ms need roughly 3 seconds of slot time.

## R11. Reporting failures

**Decision**: Write the error to the task log, then finish the task. The log names the connection, the path **as written in the workflow** (placeholders not completed), the key and the reason. The completed path appears only in the job's external secrets list, which requires write access to Actions, and in the organization's activity.

**Rationale**: FR-029 wants the error to name the reference. FR-050 hides the reference list from visitors, and logs of public repositories are public. The as-written form names the reference without revealing input or variable values.

## R12. Passthrough

**Decision**: Request with `secrets.ext_token('<connection>')` for Vault, or `secrets.ext_token('<connection>', '<field>')` with `access_key_id`, `secret_access_key` or `session_token` for AWS. Passthrough is available only on connections using job identity.

**Rationale**:

- The PRD's request syntax is not in the spec, so this follows the reference form and shares its parsing, masking and delivery.
- FR-045 needs a role dedicated to the grant, and FR-046 forbids handing over anything derived from Gitea's own credential. With job identity both are natural.
- AWS: 900 seconds is the minimum session duration, which matches the 15-minute limit in FR-047. A session policy limits the credentials to the grant's paths, as FR-045 requires. It must fit the 2,048-character policy limit, checked on save. It also allows `kms:Decrypt` through Secrets Manager, which secrets under a customer-managed key need. AWS can still reject it as `PackedPolicyTooLarge`, which fails the job as denied.
- Vault: a login token cannot be narrowed further, so the interface states that the job can read everything the role permits. Batch tokens cannot be revoked and are refused if their lifetime exceeds 15 minutes.

**Stored token**: withdrawing a Vault token after a restart requires the token itself (revoking by accessor needs a privileged policy). It is stored encrypted in the lease row and deleted on release. It is a withdrawal handle under FR-042, not a resolved secret value.

## R13. Stored credentials

**Decision**: Credentials are stored on the grant, not the connection. A connection using stored credentials cannot have an all-repositories grant. Changing its address, namespace, region or STS address requires new credentials for every grant that has one, in the same request. Backend type and authentication method cannot be changed after creation.

**Rationale**: FR-037 requires one credential per repository or environment, so "the connection's credential" in User Story 1 means its grants' credentials. Requiring them again on an address change stops an owner session from sending existing credentials to another host (FR-008). A fixed type satisfies FR-008 for type changes, since roles, paths and credentials have no meaning under another type.

## R14. Prior art

- GitHub Actions has no backend references. Workflows use OIDC with a vendor action, so the job itself holds backend access. This feature's identity follows GitHub's claim names.
- GitLab CI has `secrets:` with `vault`, `aws_secrets_manager` and others, resolved by the *runner* using an ID token. Gitea resolves on the server because path grants must be enforced before the backend is contacted and existing runners must work.

Checked on 2026-12-25 against https://docs.github.com/en/actions/concepts/security/openid-connect, https://docs.gitlab.com/ci/secrets/id_token_authentication/ and https://docs.gitlab.com/ci/secrets/aws_secrets_manager/.

## R15. Documentation

User documentation lives in the separate `gitea.com/gitea/docs` repository, as does the configuration cheat sheet (`docs/development.md`). FR-052 therefore needs a companion PR there. The policy examples in [contracts/job-identity.md](contracts/job-identity.md) are its source.
