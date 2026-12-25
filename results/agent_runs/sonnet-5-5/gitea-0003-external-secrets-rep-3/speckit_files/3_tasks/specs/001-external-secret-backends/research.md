# Research: External Secret Backends & Rotation for Actions

No `NEEDS CLARIFICATION` items remain. Decisions below were made without human input and are open to review. Prior art (GitHub, GitLab) was not fetched in this step; the design follows known behavior: GitHub OIDC-to-Vault and GitLab `secrets:vault` both resolve at job start and give no secrets to fork pipelines.

## R1. Where resolution hooks in
- **Decision**: Resolve in `buildRunnerTask` (`services/actions/task.go`), merged into the `Secrets` map next to `secret_model.GetSecretsOfTask`.
- **Rationale**: That is the only place secrets reach runners, runners already mask the `Secrets` map, and a failure there already releases the claim (`releaseTaskForRunnerCleanup`).
- **Alternatives**: Resolve on the runner (would ship backend credentials to runners, violates FR-005); resolve at run creation (values would sit in the DB, violates FR-009).

## R2. Workflow reference syntax
- **Decision**: A job-level `external-secrets:` map (`alias: {connection, path, key}`) that Gitea reads from the job's stored payload (`ActionRunJob.WorkflowPayload`). Each alias is delivered as `secrets.<ALIAS>`, so steps use `${{ secrets.ALIAS }}` and runner masking works unchanged. A `${{ secrets.X:y }}`-style inline syntax was rejected because runner expression parsing breaks on `:`. See [contracts/workflow-syntax.md](contracts/workflow-syntax.md).
- **Rationale**: Gitea reads the payload itself, runners see only the resolved alias; inputs in paths are already expanded in the stored payload for reusable workflows, which makes "path includes inputs" free. Expansion happens before the scope check (FR-012).
- **Alternatives**: Custom expression function (needs runner changes); one reference per secret in repo settings (loses per-run input paths).
- **Risk**: Unknown job keys must be tolerated by `jobparser`; verify during implementation and strip the key from the runner payload in `runnerWorkflowPayload`.

## R3. Failing a job before any step runs
- **Decision**: If resolution fails, mark the claimed task failed with a log line naming the reference and reason code (no data) instead of releasing it to the queue.
- **Rationale**: Releasing would loop forever on a permanent refusal. FR-008 needs the job to fail before steps.
- **Alternatives**: Return error to the runner (retries, job stuck).

## R4. Environments
- **Finding**: Gitea Actions has no environments or environment protection rules (`jobparser` ignores `environment:`).
- **Decision**: An "environment" is the job's `environment:` name, read from the payload. An environment-restricted grant additionally requires the run's ref to be covered by a branch protection rule, which is Gitea's nearest existing protection. A grant without an environment applies to any job in the repository.
- **Rationale**: A self-declared name alone would let anyone with push access satisfy an environment grant; tying it to protected refs keeps FR-014 meaningful.
- **Flag for review**: If product wants real environments, that is a separate feature. This limit is stated in the user docs.

## R5. Untrusted triggers
- **Decision**: Refuse when `run.IsForkPullRequest` or the trigger actor lacks write permission on the repo, including `pull_request_target` (stricter than built-in secrets, which allow it).
- **Rationale**: FR-024 says refuse for any untrusted trigger and FR-025 forbids opt-ins; `pull_request_target` runs workflow code the PR author influences through checkout steps. The check is in the resolver, not the workflow file. Passthrough token requests use the same gate.
- **Alternatives**: Mirror `GetSecretsOfTask` exactly; rejected as weaker than the spec.

## R6. Cache, leases and invalidation
- **Decision**: In-memory per process. Cache key = (connection ID, connection generation, repo ID, environment, path, key). Every hit re-runs the grant check against the DB-loaded grants. Invalidation: bump `secret_backend.generation` in the same transaction as any policy, credential or delete change; entries with an older generation are dropped on lookup, and the local process also purges eagerly. Repo/org deletion deletes grants and bumps generation.
- **Rationale**: Works across nodes without a pub/sub system; Gitea already runs multi-node.
- **Leases**: Tracked per task ID in memory, released on task finish/cancel/fail, plus a periodic sweeper that releases leases whose task is no longer running (covers crashes of the Gitea node holding them, bounded by the lease TTL).
- **Alternatives**: Redis-based shared cache (new infra); no cache (violates FR-020).

## R7. Per-scope backend identity (FR-018)
- **Vault**: Gitea logs in with AppRole, then creates a short-lived child token via `auth/token/create` with `meta` set to repository and environment, TTL equal to the lease, and policies named by the connection's configured role. Vault's audit log shows the metadata and Vault policies can template on it. Reads use that child token. The same child token is the passthrough token.
- **AWS**: `sts:AssumeRole` with `RoleSessionName` = `gitea-<owner>-<repo>`, session tags repository and environment, and an inline session policy restricting `secretsmanager:GetSecretValue` to the granted path prefixes. CloudTrail shows the session.
- **Rationale**: Gives each read a distinguishable identity the backend can authorize and audit, without a new auth method for the backend.
- **Alternatives**: Gitea OIDC tokens to Vault JWT auth (strong, but spec fixes AppRole/IAM role for 1.29); one shared token (rejected by FR-018).

## R8. Egress policy
- **Decision**: New `egress.NewSecretBackendPolicy()` built like `NewSecurityPolicy`, used for the HTTP transport of both backends, so dialing and proxy checks apply to every call including redirects and DNS at call time. Save-time validation uses `CheckHost`. Redirects are not followed for backend calls.
- **Rationale**: Reuses the instance policy exactly (FR-003, FR-004).

## R9. Value handling
- **Decision**: Reject empty, non-UTF-8, over 64 KiB, or multi-line values with a reason code. Multi-line is rejected (not split) because runners mask line by line.
- **Rationale**: FR-033; avoids defeating masking. Derived/encoded forms are not masked by any runner and are documented as a limitation, not engineered around.

## R10. Reachability checks
- **Decision**: A cron task every `HEALTH_CHECK_INTERVAL` (default 5m) probes each enabled connection once, with exponential backoff to 1h after consecutive failures, error text reduced to a fixed reason code.
- **Rationale**: FR-006, avoids AppRole lockout.

## R11. Feature flag
- **Decision**: `[actions.external_secrets] ENABLED=false`. When false the routes and nav entry are absent, the cron is not registered, and the resolver fails references with a clear message without any network call.

## R12. Audit
- **Decision**: Add actions to `models/audit/action.go` for connection add/update/remove, grant change, passthrough toggle (org scope) and `resolve` events, recorded through `services/audit`. Metadata holds connection, path, key, repo, job, cache hit/miss, lease ID, outcome; never values. The audit message column is 255 chars, so long paths are truncated in the message but kept in metadata.
- Job summary lines are appended through the existing `ActionRunJobSummary` mechanism by Gitea itself.
