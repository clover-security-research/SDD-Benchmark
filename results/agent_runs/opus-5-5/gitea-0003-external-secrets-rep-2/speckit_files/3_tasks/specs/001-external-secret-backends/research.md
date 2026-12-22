# Research: External Secret Backends for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-11-26 | **Plan**: [plan.md](plan.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry records the decision, why it was made, and what else was considered. Facts about the existing code were checked in this checkout (base commit `23836eb610`).

## R1. Workflow reference syntax

**Decision**: Add a job-level key `external-secrets:`. It maps a secret name to one reference, written as a YAML mapping:

```yaml
jobs:
  deploy:
    external-secrets:
      DB_PASSWORD:
        connection: vault-prod
        path: secret/data/${{ inputs.service }}/db
        key: password
        version: 3            # optional, omit to follow the latest
      VAULT_TOKEN:
        connection: vault-prod
        passthrough: true
    steps:
      - run: ./migrate
        env:
          PGPASSWORD: ${{ secrets.DB_PASSWORD }}
```

Resolved values are added to the job's `secrets` map, so steps read them as `${{ secrets.NAME }}`.

- If a name collides with any secret already visible to the job (stored org or repo secrets, names mapped in by a reusable-workflow caller, `GITHUB_TOKEN`, or `GITEA_TOKEN`), the job fails as an *invalid reference*. Neither value silently shadows the other.
- Only `path` (and `version`) may contain `${{ }}` expressions. They are evaluated on the server with the `github`, `inputs`, `vars`, `matrix`, and `needs` contexts.

**Rationale**:

- The runner (`gitea.dev/actionslib`, an external module) already masks everything in `Task.Secrets` and exposes it as the `secrets` context. Using that channel gives masking, including multi-line values, with no runner change (FR-015).
- A declaration keeps the reference out of step expressions. The PRD's nested `${{ }}` example is not valid, and the server cannot see expressions that the runner evaluates later.
- Each declaration is one reference that the parser reads statically, as the spec requires.
- The same shape as GitLab's job-level `secrets:` keyword (`NAME: {vault: {path, field, engine}}`) makes the feature familiar. That GitLab shape was checked against docs.gitlab.com.

**Alternatives considered**:

- An expression function such as `${{ external('vault-prod', 'path', 'key') }}`. The runner evaluates step expressions and knows nothing about backends, so this would need a runner protocol change.
- A new `external` expression context. This also needs runner support, and it loses masking unless the runner adds it.
- A short string form like GitLab's `path/field@engine`. Connection names, version IDs, and AWS secret names can contain characters that make a one-string form ambiguous. A mapping is unambiguous. A short form can be added later.

## R2. Where and when resolution happens

**Decision**: References are resolved in `services/actions` while the task is assigned to a runner, between the claim (`actions_model.CreateTaskForRunner`) and the `FetchTask` response (`buildRunnerTask`). Two changes are needed:

1. **Resolve outside the pick limiter.** `TryPickTask` holds the `MaxConcurrentTaskPicks` semaphore around `PickTask`. Resolution must run after the claim is committed and the semaphore is released, so a slow backend cannot starve task assignment for every runner.
2. **Fail the claimed task when resolution fails.** Today a failure in `buildRunnerTask` releases the claim, and the job would loop forever. Instead, a resolution failure:
   - writes the error job summary (R10),
   - stops the task as `failure` through the existing stop path, so dependent jobs and notifications run as usual,
   - returns no task to the runner.

   No step runs (FR-014).

The whole resolution is bounded by `[actions] EXTERNAL_SECRETS_TIMEOUT`, default `4s`.

- References within a job resolve concurrently.
- There is one backend login per connection per job.
- The resolution runs on a context detached from the runner's request, so a disconnect cannot leave half-acquired leases behind.
- If the runner's request is gone afterwards, the existing release path runs, and the job's sessions are revoked (R7) before the claim is released.

**Rationale**:

- FR-013 requires resolution when each job starts, under current policy. Task assignment is the only point where the job, task, and runner are fixed and no step has run yet.
- Runners poll `FetchTask` with their own request timeout. The commonly used runner default `fetch_timeout` is 5s; this was not verified against the external runner module, which is unavailable offline. A 4s default stays under that and meets SC-006 (up to 10 references within 5s).
- The setting is documented as "must be lower than the runners' fetch timeout".

**Alternatives considered**:

- Resolve when the run is created, or ahead of pickup and keep the values. That breaks G3/G4, because values would be stored between resolution and job start, and it violates FR-015 (no values at rest).
- Have the runner resolve the references. That needs a runner protocol change, and the runner would need backend credentials or network access to the backend. The spec places resolution in Gitea.

## R3. Job identity

**Decision**: Reuse the existing Actions OIDC issuer (`services/actions/oidc.go`: `createOIDCClaims`, `OIDCSigningKey`, issuer `<ROOT_URL>api/actions/oidc`).

- Add an exported `CreateJobIdentityToken(ctx, job, audience)` that mints a token for a job without the runner-facing `id-token` permission check. That check gates tokens handed to the job, while this token never leaves the server.
- The token lives 5 minutes, the existing lifetime, and is used only for the login.

Add three claims. They also benefit existing `id-token: write` users, and they are additive:

| Claim | Value | Why |
|---|---|---|
| `environment` | evaluated `jobs.<id>.environment` name, omitted if none | GitHub-compatible name. FR-004 requires the environment in the identity. |
| `fork` | `"true"`/`"false"` (`run.IsForkPullRequest`) | FR-004. Always `"false"` for resolution, because forks never resolve (R6), but backends can bind on it as a second guard. |
| `job_id` | the run job's ID | FR-004 requires run/job. The existing claims only identify the run. |

The `sub` format is unchanged. GitHub switches `sub` to `…:environment:<name>` when an environment is set, but that would silently change `sub` for existing users who declare `environment:`. Backends can bind on the separate `environment` claim instead.

The audience is configured per connection:

- Vault defaults to the connection endpoint URL, which is GitLab's documented convention.
- AWS defaults to `sts.amazonaws.com`, the AWS convention for web identity.

**Prerequisite**: `jobparser.Job` has no `environment` field today. The key passes validation (`stepsJobKeys`) but is dropped when the payload is re-marshalled. Add `Environment yaml.Node` to `jobparser.Job` so the key survives, and evaluate its name server-side with the existing `newJobEvaluator`, as `EvaluateConcurrency` does.

**Alternatives considered**:

- A separate issuer or signing key for secret resolution. That doubles the trust setup for backend admins for no security gain, because the audience already separates uses.
- Shared static credentials such as AppRole or access keys. Rejected by the spec (deviation 1).

## R4. Vault client

**Decision**: Use a small client in `services/externalsecret` built on `net/http` and JSON, not `github.com/hashicorp/vault/api`. The calls are:

| Purpose | Call |
|---|---|
| Login | `POST /v1/auth/<mount>/login` `{role, jwt}`. Mount defaults to `jwt`. Optional `X-Vault-Namespace`. |
| Read | `GET /v1/<path>`, adding `?version=N` when pinned. KV v2 responses (`data.data` plus `data.metadata.version`) and generic responses (`data`, plus `lease_id`/`lease_duration`/`renewable` for dynamic secrets) are both handled. |
| Renew | `PUT /v1/auth/token/renew-self`, `PUT /v1/sys/leases/renew`. Both are allowed by Vault's built-in `default` policy. |
| Revoke | `PUT /v1/auth/token/revoke-self`. Revoking the token revokes every lease it created. |
| Passthrough check | `GET /v1/auth/token/lookup-self` to read `explicit_max_ttl` (R8). |
| Health | `GET /v1/sys/health?standbyok=true&perfstandbyok=true`, which is unauthenticated. |

The client also follows these rules:

- Structured values require `key`, and only that field is injected.
- A missing key, an empty data map, or a destroyed or deleted KV v2 version (`metadata.destroyed` or `deletion_time` set) fails as *refused by backend* or *invalid reference*. It is never treated as an empty value (FR-019, edge case "never runs with a missing or empty value").
- An optional PEM CA bundle per connection supports private CAs, which are common for self-hosted Vault.

**Rationale**:

- The REST surface needed is about seven endpoints.
- `vault/api` pulls a large dependency tree and its own HTTP client defaults, such as `VAULT_*` environment variables and retries. We must not inherit those. In particular, ambient `VAULT_TOKEN` must never be used.

**Alternatives considered**: `vault/api`, rejected for the reasons above.

## R5. AWS Secrets Manager client

**Decision**: Use `github.com/aws/aws-sdk-go-v2` service clients `service/sts` and `service/secretsmanager`. They are constructed directly from `Options` with an explicit `HTTPClient`. Never use `config.LoadDefaultConfig`, so the Gitea host's own AWS credentials, profile, or instance role can never be picked up.

| Step | Call |
|---|---|
| Login | `sts:AssumeRoleWithWebIdentity` against the regional STS endpoint. The request is unsigned. It sends `RoleArn` from the connection, `WebIdentityToken` (the job token), `RoleSessionName = gitea-r<repoID>-j<jobID>` (64 characters or fewer, shown in CloudTrail), and `DurationSeconds = 900` (the AWS minimum). |
| Read | `secretsmanager:GetSecretValue` with `SecretId = path`, and `VersionId = version` when pinned, otherwise the `AWSCURRENT` default. |

- `SecretString` must be a JSON object, and `key` selects one field.
- `SecretBinary` and non-JSON strings are refused as *invalid reference*, because the spec requires a key for structured values and AWS has no unstructured key.
- Secret names are used, not ARNs. The region comes from the connection.
- The connection endpoint is optional. It defaults to `https://secretsmanager.<region>.amazonaws.com`.
- **Leases**: none. STS sessions cannot be revoked individually, so Gitea keeps them server-side only, lets them expire after 15 minutes, and never stores them.
- **Passthrough**: not offered for AWS (R8).

**Rationale**:

- SigV4 signing is security-sensitive and should not be hand-written.
- `minio-go` (already a dependency) only exposes S3- and STS-scoped signers.
- The SDK service clients are the maintained implementation and accept a custom HTTP client. That is how the egress policy is enforced (R9).

The new modules must be justified in the PR description per `guidelines-backend.md#dependencies`.

**Alternatives considered**:

- Hand-written SigV4: risky.
- `minio-go` signer: service type is fixed to `s3`/`sts`.

## R6. Untrusted triggers

**Decision**: Refuse before any backend call in two cases:

- `run.IsForkPullRequest && TriggerEvent != pull_request_target` is always refused. This mirrors `secret_model.GetSecretsOfTask` and also covers passthrough.
- `pull_request_target` is refused unless the matching grant sets `allow_pull_request_target`. When it is allowed, the existing context already uses the base repository and base ref.

Pull request refs (`refs/pull/N/merge`) are never "protected" (`git_model.IsRefProtected` returns false for them), so protected-ref grants never match same-repository PR runs either.

Each refusal is still recorded as an event with outcome `refused_policy` (SC-002 requires proof that no request reached the backend).

## R7. Leases, renewal, and revocation

**Decision**:

- Persist one **session** row per (task, connection) that logged in to Vault. AWS has nothing to revoke, so it has no session row.
- The row holds:
  - the Vault client token, encrypted with `SECRET_KEY` through `modules/secret`, the same as stored secrets,
  - the non-secret lease IDs,
  - a snapshot of the connection's endpoint, namespace, and CA, so revocation still works after the connection is edited or deleted,
  - the hard expiry: task start plus the job time limit.

When the job ends, these paths revoke the session:

1. **Immediately**: a notifier for `WorkflowJobStatusUpdate` (implemented in `services/externalsecret`) pushes the task ID to a unique queue (`modules/queue`, cluster-safe) when the job reaches a done status. The worker calls `revoke-self` and deletes the row.
2. **Backstop**: the cron task `revoke_external_secret_sessions` runs `@every 30s`. It revokes rows whose task is stopped or missing, and drops rows whose expiry has passed, because a token past its expiry cannot be used anyway. This covers runner loss, which is detected by `StopZombieTasks`, timeouts, crashes, and lost queue items. It meets SC-005 (revocation within 1 minute).
3. **Renewal**: the same cron renews tokens and leases whose remaining TTL is under 2 minutes. The increment never extends past the hard expiry.

Revocation failures keep the row and retry on each sweep until the expiry, as FR-018 requires. When a connection is disabled or deleted, its sessions are revoked right away through the queue.

**Job time limit** is the smaller of:

- the job's literal `timeout-minutes` (non-literal expressions are ignored),
- `[actions] ENDLESS_TASK_TIMEOUT` (default 3h).

No new setting is added (spec assumption).

**Rationale**:

- In-memory goroutines would lose leases on restart and do not work across HA nodes.
- Vault needs the issuing token to revoke its leases, because the default policy lacks `sys/leases/revoke`. Storing it encrypted, scoped to the job's lifetime, and deleted on revocation is the minimum needed to meet G4/FR-018.
- This token is a backend session credential, not a resolved secret value, so FR-015 still holds.

**Alternatives considered**:

- Relying on TTL expiry alone. This fails FR-018 ("revoke right away").
- Revoking through a privileged Gitea identity. That reintroduces the shared credential rejected by deviation 1.

## R8. Passthrough

**Decision**:

- Vault only.
- The passthrough value is the job's own Vault client token from R4, which has the same identity, policies, and session (FR-021).
- The connection flag defaults to off.
- Before handing out the token, Gitea calls `lookup-self` and refuses with *refused by backend* unless `explicit_max_ttl` is set and is no greater than the job time limit. That guarantees the token cannot outlive the job, even if the job renews it itself. The quickstart tells Vault admins to set `token_explicit_max_ttl` on the role.
- At job end the token is revoked like any session.
- AWS connections reject the passthrough flag at save time. STS credentials cannot be revoked, so FR-021 ("revoked when the job ends") cannot be met. AWS jobs that need direct access can already use `permissions: id-token: write` and assume a role themselves.

## R9. Outbound policy

**Decision**: Use `egress.NewSecurityPolicy("actions-external-secrets")` from `modules/egress`.

- This is the same `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` that OAuth2 avatar fetching uses, honouring `[proxy]`. The spec says "the instance's outbound network policy".
- **On save**, `policy.CheckHostIPs(url)` runs. An HTTPS-only check comes first, and the error says the host is not permitted.
- **On every call**, `policy.NewHTTPTransport()` checks the resolved address at dial time, which defeats DNS rebinding. The HTTP client sets `CheckRedirect` to return `http.ErrUseLastResponse`, so redirects are never followed.
- Backend errors are mapped to fixed categories. Response bodies are never logged, stored, or shown.

**Alternatives considered**: A new `[actions] EXTERNAL_SECRETS_ALLOWED_HOST_LIST`. Admins already manage the security policy for exactly this kind of server-side request, and another list would be redundant.

## R10. Job summary and error reporting

**Decision**:

- **Success**: write a markdown summary with `actions_model.UpsertActionRunJobSummary` at a reserved step index `-1`. It lists name, connection, path, key, and the version used (FR-024).
- **Failure**: write the summary at the same index and fail the task. The message names one category: *not permitted by Gitea policy*, *refused by backend*, *backend unavailable*, *external secrets are disabled on this instance*, or *invalid reference* (FR-014). It also gives the reference name and, for policy refusals, the reason, such as fork PR, out-of-grant path, traversal, no grant for the ref or environment, or a user-owned repository.

The existing `upsertJobErrorSummary` uses step index 0, which is a real step once a job runs. Implementation must confirm that summaries render sorted by step index and that `-1` is accepted.

## R11. Path and key validation; grant matching

**Decision**: Validate after expansion:

- Path segments are `/`-separated and match `[A-Za-z0-9_.@+=-]+`. Path length is at most 512.
- The path is rejected if it has a leading or trailing `/`, an empty segment, a `.` or `..` segment, `%`, `?`, `#`, `*`, whitespace, or control characters.
- For Vault, the first segment must not be `sys`, `auth`, `identity`, or `cubbyhole`.
- Keys match `[A-Za-z0-9_.-]+`, with at most 128 characters.
- Versions are a positive integer for Vault, or a `VersionId` matching `[A-Za-z0-9-]{32,64}` for AWS.

Anything that fails is reported as *invalid reference* (traversal and similar cases).

Grant path patterns are matched segment by segment:

- `*` matches exactly one segment.
- `**` is allowed only as the last segment and matches one or more segments.
- Key restrictions are an optional exact list.
- Ref patterns are full refs (`refs/heads/release/*`, `refs/tags/v*`) compiled with `modules/glob` with `/` as the separator, the same library that branch protection uses.

A reference is permitted if **any** enabled grant of the connection matches every condition:

- repository,
- ref,
- environment (when the grant lists environments),
- path,
- key,
- the trigger rule.

**Note on "protected refs"**: `git_model.IsRefProtected` is true whenever a branch or tag protection rule matches, even one that lets every writer push. The UI and docs say that a protected-ref grant is only as strong as the push restrictions on that rule.

## R12. Concurrency limit

**Decision**:

- Each connection has an in-process semaphore, sized by `[actions] EXTERNAL_SECRETS_MAX_CONCURRENT_REQUESTS` (default 8). It works per process, like `MAX_CONCURRENT_TASK_PICKS`.
- A request waits for a slot within the resolution timeout, then fails as *backend unavailable*.
- Nothing is cached (FR-017, FR-020).

## R13. Reusable workflows

**Decision**:

- Jobs inside a called workflow may declare `external-secrets`. Resolution always uses the **calling run's** repository (`task.Job.Run.RepoID`), its grants, and its org's connections, never the workflow source repository.
- Resolution runs only when every caller in the chain passes `secrets: inherit`. An explicit `secrets:` mapping or no `secrets:` key refuses resolution as *not permitted by Gitea policy*. This reuses the existing caller walk in `secret_model.getScopedSecretsForJob`.
- **Rationale**: without the opt-in, any third-party reusable workflow could read every path the caller is granted. Stored secrets already need `secrets: inherit` or an explicit mapping. Explicit mappings name stored secrets the caller can see, and an external declaration lives in the callee, so only `inherit` expresses consent.
- **Alternative considered**: allowing callee declarations without an opt-in. Rejected for the reason above.

## R14. Health checks

**Decision**:

- Checks run in a cron task `check_external_secret_backends` (`@every 10m`) and on demand (a button or the API).
- The result is stored on the connection:
  - status: `reachable` or `unreachable`,
  - reason category: `dns`, `connect`, `tls`, `timeout`, `blocked_by_policy`, `unexpected_response`, or `backend_unhealthy`,
  - the check time.
- **Vault**: an HTTP status of 200, 429, 472, or 473 from `sys/health` means reachable. 501 or 503 means `backend_unhealthy`.
- **AWS**: any HTTP response from the endpoint means reachable.
- Response content is never kept.

## R15. Storage of grant lists, and retention

**Decision**:

- Repository IDs, ref patterns, environments, path patterns, and keys are stored as JSON columns on the grant. Grants per connection are few, and matching happens in Go. Stale repository IDs after a repository is deleted are harmless, because IDs are never reused.
- Resolution events are deleted with their run (`services/actions/cleanup.go:DeleteRun`, under the existing `RUN_RETENTION_DAYS`) and with their repository or org.
- Audit records follow the audit log's existing retention.

## R16. Secret material in connection configuration (FR-005)

**Decision**: Neither 1.29 backend needs stored secret material. Vault JWT auth and AWS web identity both use only the job token. So the connection model has **no** secret field in 1.29.

- The only encrypted data is the per-job session token (R7).
- FR-005 is met: nothing secret is ever shown or returned.
- A field for future backends that need one (Azure client secret) is deferred to 1.30. AGENTS.md says not to add code for theoretical cases.

## R17. Prior art

- **GitLab** (docs.gitlab.com, checked): the job-level `secrets:` keyword takes `NAME: {vault: …}`. Its `id_tokens:` has a per-token `aud`. The `file` option defaults to `true`. Gitea has no file-type secrets in the runner protocol, so values are injected as plain masked secrets.
- **GitHub**: has no native external-secret keyword. Jobs use OIDC (`permissions: id-token: write`) and actions such as `hashicorp/vault-action`, with an `environment` claim. Gitea already implements the GitHub-compatible issuer.
- **Neither** caches values across jobs. Both bind backend policy to repository, ref, and environment claims. This matches the spec.
