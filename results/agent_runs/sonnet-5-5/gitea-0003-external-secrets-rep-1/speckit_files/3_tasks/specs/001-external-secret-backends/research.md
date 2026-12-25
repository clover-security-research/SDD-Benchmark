# Research: External Secret Backends & Rotation

Prior art: GitHub Actions has no native external secret store (OIDC to cloud plus vendor actions such as `hashicorp/vault-action`); GitLab CI has `secrets:` with `vault`/`gcp_secret_manager`/`azure_key_vault` resolved by the runner using the job's ID token. Both lean on short-lived per-job OIDC identity. Gitea already ships a per-job OIDC signing key (`services/actions/oidc.go`), used here for Vault attribution. Unlike GitLab, resolution happens server-side so grants can be enforced centrally, as the spec requires.

## D1: Where resolution happens
- **Decision**: Server-side in `buildRunnerTask` (`services/actions/task.go`), next to `GetSecretsOfTask`; values are added to `runnerv1.Task.Secrets` under the workflow alias.
- **Rationale**: The runner already masks everything in `Secrets` (multi-line, per line), which satisfies FR-014/SC-005 with no runner change; central enforcement; nothing written to the DB. Failures return an error before steps run (FR-015). `buildRunnerTask` is read-only and runs after the claim, so a failure releases the claim via the existing cleanup path; the job is then marked failed with a message (see D9).
- **Alternatives**: runner-side resolution (cannot enforce grants, needs runner changes); resolution at run creation (values would outlive the pick and violate "at job start").

## D2: Reference syntax
- **Decision**: Job-level `external-secrets` mapping of alias → `{connection, path, key, version?, lease?, passthrough?}` ([contracts/workflow-syntax.md](contracts/workflow-syntax.md)). `path` supports `${{ }}` over `github`, `inputs`, `vars`, evaluated by Gitea. Values are read as `${{ secrets.ALIAS }}`. Gitea strips the key from the payload sent to the runner.
- **Rationale**: Reuses the secrets context and masking; unknown keys never reach older runners; reusable-workflow jobs are parsed per job so the caller's repository is the run's repository (FR-012).
- **Alternatives**: `${{ secrets.vault://... }}` inline (hard to parse, can't carry version/lease options); top-level key (jobs differ in grants/environment).

## D3: Environments
- **Decision**: Gitea has no environment model or protections. The job's `environment:` name (GitHub-compatible string) is the environment identity. Because a pusher chooses that name, an environment-restricted grant additionally requires the run's ref to match the grant's `refs` patterns (default: the repository's protected branches). Required reviewers and wait timers are not provided and are documented as unavailable.
- **Rationale**: FR-020 cannot be met literally without building environments; ref restriction is the closest enforceable protection and is "branch limits" from the spec's own example. Flagged for the human reviewer as a spec deviation.
- **Alternatives**: build full environments (out of proportion); trust the name alone (bypassable by anyone with push access).

## D4: Untrusted runs
- **Decision**: Deny when `run.IsForkPullRequest` for every event (including `pull_request_target` and maintainer-approved runs), or when the trigger user lacks write on the repo (`perm` check on `TriggerUserID`; schedule/dispatch use the existing actor semantics). Checked first, before any lookup or backend call.
- **Rationale**: FR-018/019. Stricter than stored secrets, which allow `pull_request_target`; documented.

## D5: Path normalization and grant matching
- **Decision**: Percent-decode repeatedly until stable (reject remaining `%`, NUL, control chars, backslashes), reject any `..`/`.` segment instead of resolving it, collapse repeated `/`, trim leading/trailing `/`, compare case-sensitively. Grants match exactly or by segment prefix (`a/b` covers `a/b` and `a/b/c`, not `a/bc`). The normalized form is what is sent to the backend and what keys the cache.
- **Rationale**: FR-010; rejecting instead of resolving removes traversal ambiguity; segment prefix avoids `bc` prefix bug. Same function validates grant patterns on save.

## D6: Cache
- **Decision**: In-process map with key `(connID, normalizedPath, key, version, repoID, envName)`, values sealed with AES-GCM using a random per-process key (never persisted), TTL from `[actions] EXTERNAL_SECRETS_CACHE_TTL` (default `60s`, `0` disables), single-flight per key, generation counter per connection bumped on delete/disable/credential edit/policy narrowing/revocation to invalidate at once. Authorization runs before every lookup (FR-024). Leased/dynamic values are never cached. Multi-node deployments each hold their own cache and generation; cross-node invalidation within the TTL is a documented limit (the TTL bounds staleness).
- **Alternatives**: shared Redis cache (persisted secret material, new dependency).

## D7: Backends
- **Decision**: Vault KV v1/v2 (`token` or `approle`, plus `jwt` login using a per-job Gitea OIDC token for per-repo/env attribution, namespace header supported) and AWS Secrets Manager (access key + optional role; per-resolution `AssumeRole` with `RoleSessionName`/session tags of repo and environment for CloudTrail attribution; SigV4 implemented with stdlib). Drivers sit behind a `Backend` interface selected by a `Type` string.
- **Rationale**: matches spec Assumptions; no new Go module; FR-016 attribution satisfied via Vault `jwt` and AWS session tags; `token`/`approle` auth documents the limit.
- **Alternatives**: `aws-sdk-go-v2` / `vault/api` (large dependency trees for a handful of calls).

## D8: Network policy
- **Decision**: Add `egress.NewSecretBackendPolicy()` built on `policy.NewPolicy` with `Security.EgressMode` semantics (like `NewSecurityPolicy`), used by one shared `http.Client` per call with `CheckRedirect` re-validating, and the policy's dial-time IP check (covers resolved addresses). Save-time validation uses `CheckHostIPs`.
- **Rationale**: FR-003/004, SC-009. Reuse over new rules.

## D9: Leases, passthrough, lifecycle
- **Decision**: Dynamic references (`lease: true`, Vault dynamic engines) obtain a lease at resolution and record `(taskID, connID, leaseID)` in a small `secret_backend_lease` table (IDs only, no values) so release survives restart. A renewer goroutine started at pick renews at ~2/3 TTL until the task is done or the backend refuses. Release is called where tasks reach a terminal state (`StopTask`/report completion) and by a cron sweep (`@every 1m`) that releases leases whose task is done or missing (SC-008). Passthrough (Vault only) creates a child token with `auth/token/create` using the grant's `passthrough_policies` (a subset of the connection's policies by Vault's own rules), short TTL, revoked at job end; the connection credential is never sent to the job. If resolution fails, the task is stopped as failed with a message naming the reference.
- **Rationale**: FR-021, 028–031.

## D10: Config, audit, API, docs
- **Decision**: `[actions] EXTERNAL_SECRETS=false`; when off routes return 404 and resolution is skipped, leaving existing behavior untouched. New `audit_model` actions (`organization:secret_backend:*`, `...:grant:*`, `repository:external_secret:resolve|passthrough`, lease events) go through `services/audit`; metadata never includes values. The job summary reads per-task reference records (no values) from `secret_backend_resolution` (see data-model.md); the same facts go to the audit log. Org API under `/orgs/{org}/actions/secret-backends` guarded by `reqOrgOwnership`. User docs go in the docs site repo; this repo gets `custom/conf/app.example.ini` entries and swagger.
