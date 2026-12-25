# Research: External Secret Backends & Rotation

## R1. How a workflow references an external secret
**Decision**: New job-level key `external-secrets:` mapping `ALIAS: {connection, path, key}`; the value is exposed as `${{ secrets.ALIAS }}`. Gitea resolves at task pick and puts it in `runnerv1.Task.Secrets`; the key is stripped from the payload sent to the runner. An alias equal to a stored secret name, `GITHUB_TOKEN`, or `GITEA_TOKEN` fails the job (no silent shadowing, FR-011).
**Rationale**: Runners (act_runner) evaluate `secrets.*` from the task's `Secrets` map, so no runner change; resolution stays server-side where policy and trust are known. Existing code builds secrets in `models/secret.GetSecretsOfTask` and `buildRunnerTask`.
**Alternatives**: Magic secret names like `secrets['vault:conn/path#key']` (needs expression parsing on the server, ambiguous quoting, harder to validate); a step-level `uses:` action (runs after job start, violates FR-013).

## R2. Where and when to resolve; failing before any step
**Decision**: Resolve in `buildRunnerTask` (`services/actions/task.go`), after trust and policy checks. On any failure, the task is stopped as failed with a log line naming the alias/reference only, via the existing task stop path, and no `Task` is returned to the runner, so no step runs.
**Rationale**: It is the single point where secrets go to a runner; reruns create new tasks and so resolve afresh.
**Alternatives**: Resolve at run creation (too early, goes stale, no job identity).

## R3. Trust (fork / untrusted) rule
**Decision**: Deny when `run.IsForkPullRequest` for every trigger, including `pull_request_target`, unless the job's workflow content comes from the base repository (`WorkflowSourceRepoID == run.RepoID` at the base ref) *and* the run is not marked untrusted. Default: `pull_request_target` from base content may resolve; everything else forking is denied. Passthrough tokens are denied for all fork runs, with no exception. Each denial is audited.
**Rationale**: Matches the spec assumption and the existing stored-secret rule in `GetSecretsOfTask`, but stricter: external secrets are higher-value, so the denial never depends on approvals (FR-017).
**Alternatives**: Same rule as stored secrets, which allows all `pull_request_target`; rejected since workflow inputs can be fork-influenced.

## R4. Environments
**Decision**: Environment is the job's `environment:` name (string or `name`), read from the job payload; empty means "no environment". It is used only as a policy label (spec assumption). Verified: `environment` is an accepted job key in `jobparser/validate.go` but `models/actions` has no environment entity or protection.
**Rationale**: No deployment-environment feature exists. Grants may list environment names; a grant with environments only matches jobs declaring one of them.
**Alternatives**: Build environments with protections, which is out of scope.

## R5. Scoped acting identity
**Decision**: Reuse Gitea's Actions OIDC token (`services/actions/oidc.go`, claims repository, repository_owner, run_id, ref, event_name…). Add an `environment` claim. Gitea mints the token server-side for the job, audience per connection. Drivers: **Vault** `jwt` auth (role in the connection; Vault's bound claims, token metadata and audit attribute reads); **AWS** `AssumeRoleWithWebIdentity` (role ARN in the connection; session name carries repo/run, so CloudTrail attributes it). Fallback methods without scoped identity (Vault token/AppRole, AWS static keys) store an encrypted credential, show a settings warning, and Gitea records the acting identity itself (FR-015).
**Rationale**: Faithful identity without per-repo credentials; no secret needed in the connection for the preferred methods. The OIDC issuer must be reachable by the backend; documented.
**Alternatives**: A shared connection token for all reads (violates FR-015); minting Vault child tokens per read (needs broad token-create rights, more privilege).

## R6. Backend client libraries
**Decision**: Vault: `net/http` client built from the egress policy (no SDK; only two or three endpoints: login, KV v1/v2 read, token revoke/lease revoke). AWS: `aws-sdk-go-v2` (`secretsmanager`, `sts`) with an HTTP client from the same policy. `go.mod` has no Vault/AWS SDK today.
**Rationale**: Small Vault surface, avoids a large dependency. SigV4 is not worth hand-rolling.
**Alternatives**: `hashicorp/vault/api` (large tree); hand-rolled SigV4.

## R7. Outbound network policy
**Decision**: Add `egress.NewSecretBackendPolicy()` in `modules/egress/policies.go` modeled on `NewSecurityPolicy` (uses `[security] ALLOWED_HOST_LIST`, local needs IP allow, proxy). Validate on save, and use the policy's dialer/redirect checks for every call (resolve, health, token), so DNS rebinding and redirects are re-checked.
**Rationale**: Reuses the policy used by webhooks/migrations (FR-004).

## R8. Path validation
**Decision**: Substitute only allow-listed contexts (`github.repository`, `github.repository_owner`, `github.event_name`) and `inputs.*` after substitution; then URL-decode once and reject (not normalize-and-accept) any `%`, `\`, `..`, `.` segments, empty segments, control chars, or chars outside `[A-Za-z0-9._\-/]`. Match grants by whole-segment prefix (`a/b` matches `a/b` and `a/b/c`, not `a/bc`). Done in pure Go for table-driven tests. Branch names, PR titles and `github.head_ref` are not allow-listed.
**Rationale**: Fail closed (FR-012, edge cases).

## R9. Cache
**Decision**: In-process `modules/cache`-independent map with TTL, key `(connectionID, credentialVersion, policyVersion, ownerID, repoID, environment, path, key)`; checked only after authorization. Bumping the connection's `Version` on any credential/policy/connection change invalidates it (FR-019/020). Not shared across nodes; each node bounds reads independently. Singleflight collapses concurrent misses per cache key. Dynamic/leased reads bypass it. Expired entries are never a fallback.
**Rationale**: Simple, no persistence; `Version` counter checked in the DB at authorization makes cross-node revocation immediate.
**Alternatives**: Shared cache (`modules/cache`) would persist values to Redis/DB-backed caches, violating FR-019.

## R10. Leases and passthrough tokens
**Decision**: Table `secret_backend_lease` stores job ID, connection, backend lease/accessor ID and expiry (no values). Per-job lease renewed by a goroutine/cron sweep while the job runs and released when the task reaches a terminal state (hook in the existing task-finish path, `StopTask`/`UpdateTaskByState`) and by a cron sweep for orphans. Passthrough: a driver `IssueToken` call limited to granted paths (Vault policy/role; AWS session policy), capped to the job timeout, delivered as a secret named by the alias with `passthrough: true`.
**Rationale**: Survives restarts and multi-node.

## R11. Preventing leaks through outputs
**Decision**: A job that declares `external-secrets:` may not declare `outputs:` (rejected at parse time). Runner masks logs from the `Secrets` map; Gitea cannot see values after hand-off, so it cannot filter outputs.
**Rationale**: Only fail-closed way to meet FR-014 server-side; relax later if the runner can report masked outputs.

## R12. Health check
**Decision**: Cron task in `services/cron` runs a per-driver `Health` call (Vault `sys/health`, AWS STS `GetCallerIdentity`/list with no values); stores status and `LastCheckedUnix`; never affects cache or leases (FR-006).

## R13. Version pinning, instance setting, audit
**Decision**: Reads follow latest (Vault KV latest, AWS `AWSCURRENT`). `[actions] EXTERNAL_SECRETS_ENABLED=false`; UI/API return 404 when off; resolver returns "external secrets are disabled" without contact. Audit uses `models/audit` actions defined with `define(...)` and `services/audit.Record*`; resolution/denial events carry reference metadata only.
