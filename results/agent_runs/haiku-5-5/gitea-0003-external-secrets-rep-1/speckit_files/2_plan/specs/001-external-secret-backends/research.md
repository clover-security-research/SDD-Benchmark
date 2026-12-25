# Research: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Every decision below was checked against this repository (`go-gitea/gitea` fork, Go 1.27, `gitea.dev/actionslib` v1.5.2) unless marked otherwise. No human was available to answer questions, so each open choice was decided here and is listed again in `plan.md` under "Decisions made without human input".

## Verified facts that shape the design

| Fact | Evidence |
| :--- | :--- |
| The expression parser rejects `secrets.ext('c','p','k')`. It fails with `Unexpected symbol: '('`. Function calls are only supported as top-level names. | Probe test against `gitea.dev/actionslib@v1.5.2` `pkg/exprparser` (`Evaluate` returned `Unexpected symbol: '('`). Probe file removed afterwards. |
| `secrets` is a plain map in the expression engine (`env.Secrets`). | `exprparser/interpreter.go:251` |
| The server-side interpreter runs with `Secrets: nil`, so `secrets.*` cannot be evaluated on the server today. | `modules/actions/jobparser/interpeter.go:50` |
| Stored secrets are decrypted and put into `runnerv1.Task.Secrets` when a task is built. The runner receives them in the task and evaluates `${{ secrets.X }}` itself. | `services/actions/task.go:146-175`, `models/secret/secret.go:155-190` |
| Task building happens inside `PickTask`. If `buildRunnerTask` fails, the claim is released with `releaseTaskForRunnerCleanup`, so the job goes back to the queue. | `services/actions/task.go:62-110` |
| Fork detection already exists per task (`ActionTask.IsForkPullRequest`) and is used for token permissions. | `models/actions/task.go:44`, `models/actions/token_permissions.go:51-54` |
| Encryption helpers exist and use `setting.SecretKey`. | `modules/secret/secret.go:58-69`, `models/secret/secret.go:79` |
| Egress policy is an existing package with named constructors (`NewWebhookPolicy`, `NewMigrationPolicy`, `NewSecurityPolicy`) and HTTP transports that enforce it. | `modules/egress/policy/policy.go`, `services/webhook/deliver.go:277` |
| Cron tasks are registered with `RegisterTaskFatal` (for example `stop_zombie_tasks`). | `services/cron/tasks_actions.go:27-70` |
| Audit events are defined in `models/audit/action.go` with `define(id, message)` and recorded through `services/audit`. | `models/audit/action.go`, `services/audit/event.go:114-132` |
| `golang-lru/v2` (with its `expirable` subpackage) and `golang.org/x/sync` are already direct dependencies. | `go.mod:54`, `go.mod:93`; `go list github.com/hashicorp/golang-lru/v2/expirable` succeeds |
| There is no Vault or AWS SDK in `go.mod`. | `go.mod` grep for `aws`/`vault` |
| The latest migration id is 369; the next is 370. | `modelmigration/migrations.go` |
| `modules/cache` is backed by memcache/redis when configured, so it is not process-local. | `modules/cache/cache_memcache.go`, `cache_redis.go` |
| `buildRunnerTask` runs while the task is claimed, so every reference is resolved at claim time, before the runner gets the task. | `services/actions/task.go:100-180` |
| `handleInvalidWorkflows` / `insertInvalidWorkflowRun` is an existing path that fails a run with a message without running any step. | `services/actions/invalid_workflow.go:20-60` |

## Prior art

- **Tracking issues.** Issue #28190 and #22142 (named in the spec) could not be fetched. `gh` is not installed here, and a web search returned nothing for #28190. #22142 appears to be the PR that added Gitea's own encrypted Actions secret store (merged May 2023). The spec's own description of these issues is the only source for their intent.
- **HashiCorp Vault from CI.** HashiCorp recommends the JWT/OIDC auth method with per-job OIDC identity tokens for GitHub Actions, not AppRole. Source: [HashiCorp Well-Architected Framework, GitHub Actions secrets](https://developer.hashicorp.com/well-architected-framework/secure-systems/secure-applications/ci-cd-secrets/github-actions) and [validated pattern](https://developer.hashicorp.com/validated-patterns/vault/retrieve-vault-secrets-from-github-actions). The spec fixes AppRole (FR-003). That choice is kept, and OIDC is listed as a future option under risks.
- **AWS Secrets Manager from CI.** The AWS pattern is an IAM role assumed through the CI identity provider, then `GetSecretValue`. AWS also notes that once loaded, a secret is visible to every step in the job, which matches FR-011's job-scoped injection. Source: [AWS Secrets Manager, GitHub jobs](https://docs.aws.amazon.com/secretsmanager/latest/userguide/retrieving-secrets_github.html).
- **GitLab.** GitLab has an open request to support AWS Secrets Manager alongside Vault ([gitlab-org/gitlab#29047](https://gitlab.com/gitlab-org/gitlab/-/issues/29047)). No design was adopted that this plan relies on.

## Decision 1: how `secrets.ext(...)` is handled

- **Decision**: The server rewrites each external reference before the workflow payload reaches the runner. Each reference is replaced by `${{ secrets['<generated-name>'] }}`, which the existing parser accepts. The resolved value is added to `Task.Secrets` under the generated name. The runner is not changed.
- **Rationale**: The parser has no method-call syntax, so `secrets.ext(...)` cannot reach the runner. Rewriting keeps the runner, the job-level `secrets:` masking, and the existing runner protocol unchanged. Values travel exactly the way stored secrets already do, so runner-side log masking applies without new code (the runner masks the values in `Task.Secrets`).
- **Alternatives considered**:
  - *Extend `gitea.dev/actionslib` with an `ext` function.* Cleaner syntax, but it needs an upstream release and a runner that understands the same syntax, and a runner that does not would fail the job. Rejected for 1.29; can be revisited.
  - *Resolve at workflow parse time.* Rejected: references depend on per-job inputs, matrix, and needs (FR-009), and values must not be stored (FR-011).
- **Open detail (for tasks)**: argument extraction. Each `secrets.ext(` call is located and its three arguments are split at top-level commas, respecting GitHub-style `''` string escaping. Each argument is then evaluated with the server interpreter (github, needs, strategy, matrix, inputs, vars contexts are all available there). `secrets` is not available there, which is fine because references cannot depend on stored secrets.

## Decision 2: when and how resolution happens

- **Decision**: Resolve in `buildRunnerTask`, before the task is returned to the runner. Any resolution failure (denied, not found, unreachable, invalid path, lease failure at start) fails the job through the same kind of path used by `invalid_workflow.go`. The job is not returned to the queue.
- **Rationale**: Returning the claim on failure would requeue a permanently failing job forever (`services/actions/task.go:110`). FR-010 requires the job to fail before any step runs.
- **Alternatives considered**: Retry inside `PickTask`. Rejected because a backend outage would retry on every poll.
- **Open detail**: how the failure message is shown on the run page. The invalid-workflow path is the reference. Confirm during tasks.

## Decision 3: caching across Gitea nodes

- **Decision**: A process-local `expirable.LRU` (golang-lru v2, TTL from `[actions]` config, default 60s). The cache key includes the connection's `generation` (a DB counter that increases on every save), the repository id, the environment, the path, and the key. Enabled state and the usage policy are read from the database on every resolution, before the cache is consulted. Singleflight (`golang.org/x/sync/singleflight`) collapses concurrent reads for one key.
- **Rationale**: Gitea can run several web nodes against one database. A purge on one node cannot reach the others, so a version in the key plus a policy check on every resolution makes a saved change take effect on every node at the next job start. Singleflight gives SC-007 (at most one backend read per cache window).
- **Alternatives considered**:
  - *`modules/cache`.* Rejected: it can be backed by memcache or redis, and FR-023 requires memory only.
  - *Cross-node purge message.* Rejected for 1.29: it needs a new messaging channel. Values held in other nodes' memory become unreachable and age out by TTL. This matches the spec's "removed at the time of save" only on the saving node, so it is recorded as an assumption for security review (see plan risks).

## Decision 4: backend clients

- **Vault**: HTTP JSON client using `net/http`, with no Vault SDK. Calls: `POST /v1/auth/approle/login`, `GET /v1/<mount>/data/<path>` (KV v2, latest version), and `POST /v1/sys/leases/renew` and `PUT /v1/sys/leases/revoke` for leases. Passthrough issues a Vault client token, revoked at job end with the token's own revoke call.
- **AWS**: Secrets Manager `GetSecretValue`, authenticated by an IAM role (`sts:AssumeRole`) using the instance's base credentials. Request signing needs SigV4.
  - *Decision*: use `github.com/aws/aws-sdk-go-v2` (`config`, `sts`, `secretsmanager`). This is a new dependency. `docs/guidelines-backend.md` requires justification in the PR and verification of the upstream commit.
  - *Alternative*: hand-written SigV4. Rejected: it is security-sensitive code with no benefit.
- **Egress**: every backend call, including save-time checks, goes through a new `egress` policy constructor (for example `NewSecretBackendPolicy`), following `NewWebhookPolicy`. This meets FR-005.

## Decision 5: passthrough scope in 1.29

- **Decision**: Passthrough is available for Vault connections only. AWS passthrough is refused with a clear message.
- **Rationale**: FR-030 requires a token that expires no later than the job's end. AWS `AssumeRole` sets a minimum session duration of 900 seconds, and Gitea cannot revoke STS credentials. A short job could therefore keep credentials past its end, which violates FR-030. Vault tokens can be revoked by Gitea at job end.
- **Open detail**: this narrows US7 and needs owner and security approval. Recorded as a decision for review.

## Decision 6: leases

- **Decision**: Lease IDs are stored encrypted in an `action_secret_backend_lease` table, linked to the task. A cron task renews leases at a fixed fraction of their TTL. Leases are released when the task reaches a final state. A sweep releases leases of finished or abandoned tasks. A renewal failure cancels the job through the existing cancel path (`services/actions/cancel.go`).
- **Rationale**: Lease IDs are not secret values, but they can renew or revoke a lease, so they are encrypted like other stored credentials. A DB-backed cron survives web restarts better than goroutines per job.
- **Alternatives considered**: a goroutine per leased job. Rejected: lost on restart and hard to bound.

## Decision 7: health checks

- **Decision**: `services/cron` task with a 5-minute default interval, configurable in `[actions]`. A failed check only updates status and timestamp (FR-006).

## Decision 8: management surface and feature switch

- **Decision**:
  - Web: an organization settings page under the existing Actions settings, shown only when the feature is on.
  - API: JSON endpoints under `/orgs/{org}/actions/secret-backends`, owner-only, documented with swagger per `docs/guidelines-backend.md`.
  - Switch: `[actions] EXTERNAL_SECRETS_ENABLED`, default `false`, documented in `custom/conf/app.example.ini` and in the config cheat-sheet companion PR per `docs/development.md`.
- **Rationale**: follows the existing organization Actions secrets and variables pattern (`routers/web/web.go`, `routers/api/v1/api.go`).

## Decision 9: audit

- **Decision**: New actions in `models/audit/action.go` for connection changes, passthrough changes, denials, resolutions (with cache hit or miss), and lease issuance. Values are never recorded.
- **Risk**: resolution events can be numerous. Recording them is required by FR-032 and SC-010. Volume must be measured during implementation.

## Decision 10: reserved names

- **Decision**: Generated names for external references use a form that `services/secrets/validation.go` cannot produce for stored secrets. Confirm the rule during tasks. If a clash is possible, stored secret creation rejects the prefix.
- **Rationale**: a clash would silently shadow a stored secret in `Task.Secrets`.

## Unresolved items handed to security review

1. Cross-node purge timing (Decision 3).
2. Running jobs keep their values after a disable (spec assumption; FR-024/SC-003 wording).
3. Vault AppRole versus JWT/OIDC (Decision 4 and prior art).
4. Passthrough is Vault-only in 1.29 (Decision 5).
5. Volume and content of resolution audit events (Decision 9).
