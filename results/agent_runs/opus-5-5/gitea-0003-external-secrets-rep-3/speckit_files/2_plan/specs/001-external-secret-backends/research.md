# Research: External Secret Backends for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-11-26 | **Plan**: [plan.md](plan.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry gives the decision, why, and what else was considered. The "Verified in repo" notes point to code read during planning. "Unverified" marks claims that could not be checked offline and must be confirmed during implementation.

## Existing building blocks (verified in repo)

| Need from spec | What already exists | Where |
|---|---|---|
| Per-job identity (FR-004) | Actions OIDC provider. It signs RS256 JWTs per task with repository, owner, ref, `ref_protected`, event, workflow, `job_workflow_ref` (reusable workflows) and run claims. It also serves discovery and JWKS. | `services/actions/oidc.go`, `routers/api/actions/oidc.go` |
| Inject secrets into a job, masked | `buildRunnerTask` sends a `Secrets` map to the runner. The runner masks every value in that map. Gitea does no masking on the server. | `services/actions/task.go:140`, `models/secret/secret.go:155` |
| Fork rule for stored secrets | `GetSecretsOfTask` withholds stored secrets when `run.IsForkPullRequest && TriggerEvent != pull_request_target`. | `models/secret/secret.go:161` |
| Outbound allow list checked at dial time | `modules/egress/policy` gives Lax/Strict modes, allow/block lists, an IP allow requirement for private ranges, a DNS-aware `NewDialContext`, and proxy handling. Named policies (`NewMigrationPolicy`, `NewWebhookPolicy`) live in `modules/egress/policies.go`. | `modules/egress/` |
| Instance secret key encryption | `secret.EncryptSecret` / `DecryptSecret` with `setting.SecretKey` | `modules/secret/secret.go` |
| Audit log | `audit_model.define(...)` action registry and `audit.Record` / `RecordScoped` helpers. Stored secrets already have `organization:secret:*` actions. | `models/audit/action.go`, `services/audit/` |
| Org Actions settings UI | `/org/{org}/settings/actions/{general,runners,secrets,variables,scoped_workflows}` | `routers/web/web.go:1025`, `routers/web/shared/actions/` |
| Org Actions API | `addActionsRoutes` mounts `/orgs/{org}/actions/{secrets,variables,runners}` with `reqOrgOwnership()` as the manager check | `routers/api/v1/api.go:980`, `1767` |
| Server-side expression evaluation | `jobparser.NewInterpeter` (github, inputs, matrix, strategy, needs, vars) | `modules/actions/jobparser/interpeter.go` |
| Job key validation | `stepsJobKeys` / `callerJobKeys` allow-lists in `validateJobKinds` | `modules/actions/jobparser/validate.go:120` |
| Periodic jobs | `services/cron/tasks_actions.go` (zombie/endless task stop, cleanup) | |
| Job end signal | `notify.WorkflowJobStatusUpdate` and `StopTask` / `UpdateTaskByState` | `services/notify/notifier.go:86`, `models/actions/task.go` |
| Job outputs | Runner `UpdateTask` stores outputs in `action_task_output`. `FindTaskNeeds` passes them to dependent jobs. | `routers/api/actions/runner/runner.go:231` |

Gaps found:

- `jobparser.Job` has no `environment` field. Gitea accepts the key in validation, but it does not model or record environments. `environment` is therefore dropped when the single-job payload is re-marshalled.
- The OIDC claims have no `environment` claim and no fork indicator.
- The constitution (`.specify/memory/constitution.md`) is still the unfilled template. The plan's gates use `AGENTS.md` and the `docs/` guidelines instead (see plan.md).

## R1. Workflow reference syntax

- **Decision**: Add a Gitea job-level key `external-secrets`. It maps a secret name to a reference `{connection, path, key, version}` or to a passthrough request `{connection, passthrough: true}`. Resolved values are added to the job's `secrets` context under that name, so steps use the usual `${{ secrets.NAME }}`. `path`, `key` and `version` may contain `${{ }}` expressions. `connection` and `passthrough` must be literals. Full grammar: [contracts/workflow-syntax.md](contracts/workflow-syntax.md).
- **Rationale**:
  - Prior art: GitLab's job-level `secrets:` keyword with `vault:` / `aws_secrets_manager:` entries maps a variable name to a backend reference, and pairs it with per-job `id_tokens`. GitHub has no native syntax and relies on OIDC plus actions such as `hashicorp/vault-action`.
  - Injecting into the existing `Secrets` map reuses runner masking unchanged (spec dependency), with no runner protocol change.
  - The PRD's nested `${{ }}` inside an expression is invalid (spec Assumptions). Allowing ordinary expressions inside `path` covers the same use.
  - Declaring references at job level, before steps, lets Gitea resolve them all at job start (FR-011) without parsing step scripts.
- **Alternatives considered**:
  - An `external(...)` expression function inside steps. It would need runner changes, and Gitea could not know the references before the job starts.
  - Reusing the job `secrets:` key. GitHub reserves it for reusable-workflow callers (`callerJobKeys`), so it would clash.
  - A step-level action that fetches secrets. That is the GitHub model, but it bypasses Gitea's grants.

## R2. Identity used to read the backend

- **Decision**: For each job and connection, Gitea mints an OIDC JWT with the existing signer. The audience is the connection's normalized endpoint URL. Gitea exchanges the JWT at the backend:
  - Vault: `POST {endpoint}/v1/auth/{mount}/login` with `{role, jwt}`, where `mount` defaults to `jwt`.
  - AWS: `sts:AssumeRoleWithWebIdentity` with the configured role ARN.

  The JWT never goes to the job. Two claims are added for every token: `environment` (GitHub's claim name) and `fork` (`"true"`/`"false"`, a Gitea extension). The token `sub` format is unchanged.
- **Rationale**:
  - The spec decision (Assumptions: identity model) and FR-004/FR-005.
  - Using the endpoint URL as the audience binds a token to one backend. If an owner later points a connection at another host, tokens sent there cannot be replayed against the original backend, because its role's `bound_audiences` no longer match.
  - Changing `sub` for environment jobs, as GitHub does, would break existing trust configurations built on Gitea's current subject. Adding claims is backward compatible.
- **Alternatives considered**:
  - Audience = Gitea-side URL per connection ID. It survives endpoint changes, which is exactly what must not happen.
  - Audience configurable per connection. Not needed for 1.29.
  - AppRole/static keys. Out of scope per spec.

## R3. When and where resolution runs

- **Decision**: Resolve in `PickTask`, after `CreateTaskForRunner` has claimed the job and before `buildRunnerTask` returns the payload.
  - Resolution runs on a context detached from the runner request (`context.WithoutCancel`), bounded by `RESOLVE_TIMEOUT` (default 30s), with `REQUEST_TIMEOUT` (default 10s) per backend call.
  - References resolve concurrently, bounded per connection by a semaphore of `MAX_CONCURRENT_REQUESTS_PER_CONNECTION` (default 8). Like `MAX_CONCURRENT_TASK_PICKS`, this limit is per process.
  - If any reference fails, Gitea writes the failure list to the task log, stops the task with `StatusFailure`, revokes leases already issued, and returns no task to the runner.
  - If resolution succeeds but the runner request was cancelled meanwhile, the existing `releaseTaskForRunnerCleanup` path releases the claim and leases are revoked. The next pick resolves afresh.
- **Rationale**:
  - FR-011 (before any step) and FR-019 (fresh per task, so re-runs and rotation work, because a re-run creates a new task).
  - Values must exist only in memory between the backend and the runner response (FR-018). Resolving at pick time is the only point where the target task is known and the values can go straight into the response.
  - Detaching the context means a slow backend leads to a deterministic job failure instead of an endless claim and release loop.
- **Unverified**: the Gitea runner's default `fetch_timeout` (believed to be 5s). If resolution takes longer than the runner's fetch timeout, the claim is released and retried. The docs should advise raising the runner's `fetch_timeout` above `RESOLVE_TIMEOUT` where backends are slow. Confirm the runner default during implementation.
- **Alternatives considered**:
  - Resolve when the job becomes ready. The values would need storing until a runner picks the job, which FR-018 forbids.
  - A runner-side fetch endpoint. Needs a runner protocol change and a release of the separate runner project, so not for 1.29.

## R4. Grants and path validation

- **Decision**:
  - Grants are rows owned by a connection. A reference is permitted only if all checks pass, in this order:
    1. The connection exists, is enabled, and is owned by the run repository's current owner (this handles transfers).
    2. The run is not a fork PR, or the event is `pull_request_target` and the matching grant has `allow_pull_request_target`.
    3. A single grant matches the repository (all, or by ID), the environment (if the grant lists environments), and the protected ref (if required), and has a prefix covering the evaluated path.
  - Path validation runs on the evaluated path:
    - Split on `/`, with no leading or trailing `/`.
    - Each segment must match `^[A-Za-z0-9_+=@-][A-Za-z0-9._+=@-]*$`, and the segments `.` and `..` are refused. This also refuses `%`, `\`, `*`, `?`, whitespace and control characters.
    - Prefixes are stored normalized as segment lists. Matching compares whole segments.
  - All Gitea-side refusals return one of the fixed messages in [contracts/workflow-syntax.md](contracts/workflow-syntax.md), and never call the backend (FR-015).
- **Rationale**: FR-012 to FR-016. An allow-list character set is simpler and safer than enumerating forbidden encodings. Vault and AWS secret names fit in it, because AWS allows `/_+=.@-`.
- **Alternatives considered**: Storing grants as a JSON blob on the connection. Rejected: it gives no per-grant audit identity and makes partial edits awkward.

## R5. Environment and protected ref

- **Decision**:
  - Add `RawEnvironment yaml.Node` (`environment`, string or `{name, url}`) to `jobparser.Job` so it survives the single-job payload.
  - Evaluate the environment name at resolution time with the same interpreter used for `path`.
  - Protected ref comes from the existing `ref_protected` (`git_model.IsRefProtected`).
  - `require_protected_ref` defaults to `true` whenever a grant lists environments (FR-014). The UI and API allow turning it off explicitly.
- **Rationale**: Gitea has no environment protection rules (spec Assumptions), so the name is only an attribute the workflow author chose. Pairing it with a protected ref is what gives it meaning.
- **Alternatives considered**: Implementing environment protection rules. That is a separate feature.

## R6. Backends and client libraries

- **Decision**:
  - **Vault**: a small hand-written HTTP JSON client in `modules/secretbackend/vault`. It covers JWT login, reads (KV v1, KV v2 with `?version=N`, and dynamic engines returning `lease_id`), `sys/leases/renew`, `auth/token/renew-self` and `auth/token/revoke-self`. Settings: `auth_mount` (default `jwt`), `role`, optional `namespace` (sent as the `X-Vault-Namespace` header).
  - **AWS Secrets Manager**: `github.com/aws/aws-sdk-go-v2` `service/sts` (unsigned `AssumeRoleWithWebIdentity`) and `service/secretsmanager` (`GetSecretValue`, `VersionId` for pins). Both clients use an `http.Client` built from the external-secrets egress policy, with explicit regional endpoints. Settings: `region`, `role_arn`. The endpoint field is derived as `https://secretsmanager.{region}.amazonaws.com`, and the STS host `sts.{region}.amazonaws.com` must also be allow-listed. The UI shows both hosts.
- **Rationale**:
  - Vault's HTTP API needed here is about six endpoints. The official `hashicorp/vault/api` module pulls a large dependency tree for little gain.
  - AWS requests need SigV4 signing and STS response parsing. Hand-rolling them would be a security liability.
  - The go.mod change must be justified in the PR (docs/guidelines-backend.md).
- **Unverified**: `minio-go`'s `pkg/signer`, already a dependency, might sign non-S3 services. The module cache was unavailable offline, so this could not be checked. If it signs arbitrary services with an STS session token, implementation may swap the SDK for it and a small STS client. Decide when coding, preferring the smaller dependency footprint.
- **Alternatives considered**: Azure Key Vault and GCP Secret Manager are deferred to 1.30 per spec. A generic HTTP backend was rejected because it cannot express leases or federation.

## R7. Leases, renewal, revocation (FR-020, FR-024, SC-004)

- **Decision**:
  - **Vault, value resolution**: Gitea logs in, reads, then:
    - If no read returned a `lease_id`, it calls `revoke-self` immediately. No lease row is written.
    - If any read returned a lease, it keeps the per-job Vault token, encrypted with `SECRET_KEY`, in an `action_secret_backend_lease` row with `expires_unix = now + job time limit`. Revoking that token (`revoke-self`) revokes every lease created under it.
  - **Renewal**: the sweeper renews the token (`renew-self`), and the leases recorded under it, when their remaining TTL drops below 2 minutes and the job is still running, never beyond `expires_unix`.
  - **Revocation triggers**:
    1. A new notifier registered from `services/actions` implements `WorkflowJobStatusUpdate`. Today only `services/webhook` implements that hook. On a done status, the notifier enqueues revocation for that task.
    2. A cron sweeper `actions_secret_backend_leases` (`@every 30s`) revokes leases whose task is done or whose `expires_unix` has passed, and retries failed revocations.

    Runner loss is covered because `StopZombieTasks` marks the task done, and the next sweep revokes within 30s.
  - **Job time limit**: the job's `timeout-minutes` (default 360, GitHub's default) capped by `[actions] ENDLESS_TASK_TIMEOUT`, measured from task start.
  - **AWS**: STS credentials cannot be revoked, so no lease row is written. Credentials are requested with `DurationSeconds = min(remaining, 3600)`, and AWS's floor is 900s. Gitea keeps them in memory only for the resolution. Passthrough with AWS is refused when the remaining job time is under 15 minutes, because AWS cannot issue shorter credentials and FR-024 caps validity at the job limit.
- **Rationale**: Token-scoped revocation is the one Vault call guaranteed by the default policy, so revocation never needs extra privileges. A 30s sweep plus an immediate notifier hook meets "within 60 seconds".
- **Alternatives considered**:
  - Per-lease `sys/leases/revoke`. It needs a custom policy grant.
  - Holding tokens in memory. Lost on restart or with multiple nodes, so leases would leak.

## R8. Passthrough (FR-024)

- **Decision**: `{connection, passthrough: true}` is resolved like a reference, without a path. It requires the connection's `passthrough_enabled` flag and a matching grant on repository, environment and ref (path prefixes are ignored).
  - **Vault**: the job receives the Vault token from the JWT login. If the token's `lease_duration` exceeds the remaining job time, Gitea revokes it and fails the reference with "backend token lifetime exceeds the job time limit". The fix is lowering the role's `token_ttl` / `token_max_ttl`. Otherwise a lease row is written and the token is revoked at job end.
  - **AWS**: the secret value is a JSON object with `AccessKeyId`, `SecretAccessKey` and `SessionToken`, for use with `aws configure` or as environment variables. It expires on its own.
- **Rationale**: The token derives from the job's own JWT (spec Assumptions) and is never a stored credential. Enforcing the TTL instead of silently trusting backend configuration keeps FR-024's "no longer than the job's time limit" a hard guarantee.

## R9. Outbound policy (FR-007, SC-006)

- **Decision**: Add `egress.NewExternalSecretsPolicy()`:
  - always `policy.Strict`, so an empty list allows nothing;
  - `WithAllow(setting.Actions.ExternalSecrets.AllowedHostList, "actions.external_secrets.ALLOWED_HOST_LIST")`, same syntax as `migrations.ALLOWED_HOST_LIST`;
  - `WithLocalNeedsIPAllow()`, so a private-range target also needs a CIDR or named-range entry;
  - `WithProxy(proxy.Proxy())`.

  Every backend client uses `policy.NewHTTPTransport()`, so each dial, including dials after redirects, is checked after DNS resolution. Redirects are followed at most 3 times. Health checks, resolution, renewal, revocation and passthrough all share the same client constructor.
- **Rationale**: This reuses the policy engine built for migrations and webhooks. Checking at dial time covers DNS changes and redirects by construction.
- **Alternatives considered**: Validating at save time only. The spec rejects it.

## R10. Outputs that contain a resolved value (FR-021)

- **Decision**:
  - At resolution time, Gitea stores an HMAC-SHA256 fingerprint for each resolved value and each of its lines of 4 or more bytes. The key is derived from `SECRET_KEY` and the task ID. Rows go into `action_secret_backend_fingerprint` with `(task_id, length, digest)`.
  - When the runner reports outputs (`UpdateTask`), Gitea slides a window of each stored length over the output value. On a match, it drops the output, logs a warning, and writes a task log line "output X was dropped because it contains an external secret".
  - Fingerprints are deleted by the lease sweeper 10 minutes after the task is done. Outputs arrive before or with the final state report.
- **Rationale**:
  - Masking is done by the runner, and whether the runner already suppresses such outputs could not be verified offline. A server-side check is needed for a hard guarantee.
  - A keyed fingerprint is not the value, cannot be reversed without `SECRET_KEY` (which already decrypts all stored secrets), and lives only minutes.
  - The cost is bounded: outputs are capped at 1 MiB, and a job has at most a few distinct secret lengths.
- **Alternatives considered**:
  - Keeping values in memory. Fails on restart and multi-node.
  - Checking only for exact equality. Misses outputs that embed the value.
  - Refusing all outputs of jobs with external secrets. Too coarse.

## R11. Visibility: job summary, audit, health

- **Decision**:
  - **Job summary (FR-025)**: an `action_secret_resolution` row per attempted reference: connection name snapshot, path, key, version, kind, outcome, lease flag. The run view JSON gains `externalSecrets` per job, rendered as a table in `ActionRunJobView.vue` above the step list. It is visible to anyone who can view the run. Gitea does not write into the runner-uploaded markdown step summaries.
  - **Audit (FR-026)**: new actions `organization:secretbackend:{create,update,enable,disable,delete}`, `organization:secretbackend:grant:{create,update,delete}`, and `repository:secretbackend:{resolve,refuse,lease:issue,lease:revoke,passthrough}`. Metadata contains names, paths, keys, outcomes and changed field names, never values.
  - **Health (FR-008)**: cron `actions_secret_backend_health` (`@every 10m`) and a "Check now" button. For Vault, `GET /v1/sys/health`; for AWS, a TCP+TLS reach of the STS and Secrets Manager endpoints. Only the status class (`reachable`, `unreachable`, `timeout`, `tls_error`, `denied_by_egress_policy`, `unexpected_status`) and the time are stored. Response bodies are never stored or logged.
- **Rationale**: Resolution records must outlive the task for the summary, and must contain no values. A separate table keeps them out of runner-controlled summaries, which a job could forge.

## R12. Feature switch and where settings live

- **Decision**: `[actions.external_secrets]` section:
  - `ENABLED` (default `false`)
  - `ALLOWED_HOST_LIST` (default empty)
  - `REQUEST_TIMEOUT` (`10s`)
  - `RESOLVE_TIMEOUT` (`30s`)
  - `MAX_CONCURRENT_REQUESTS_PER_CONNECTION` (`8`)

  When disabled:
  - the org settings tab and API routes return 404;
  - cron tasks are no-ops;
  - a job with `external-secrets` fails at pick time with "external secrets are not enabled on this instance".

  Existing data is kept, so re-enabling restores it.
- **Rationale**: FR-001. A subsection follows the existing `[actions.artifacts]` precedent. Documented in `custom/conf/app.example.ini`, with a docs-repo companion PR per docs/development.md.

## R13. Names, storage and package layout

- **Decision**:
  - Models go in `models/actions` (`secret_backend*.go`). They are Actions-scoped, like runners and variables.
  - Backend clients go in `modules/secretbackend` plus `vault` and `awssm` subpackages, behind a small `Backend` interface (Login, Read, Renew, Revoke, Health).
  - Orchestration goes in `services/actions` (`secret_backend_*.go`), because it needs the OIDC signer, the interpreter context and task lifecycle that live there.
  - CRUD services go in `services/actions` as well, reusing the audit helpers.
  - Connection names are lower-cased slugs (`^[a-z0-9][a-z0-9_-]{0,63}$`), unique per org, so names like `org-vault` work.
  - Names under `external-secrets` follow the existing secret-name rules (`services/secrets/validation.go`, upper-cased), so they cannot shadow `GITEA_`/`GITHUB_` tokens.
- **Rationale**: Follows `cmd → routers → services → models → modules` (docs/guidelines-backend.md). A separate service package would import `services/actions` for OIDC and be imported back by it, creating a cycle.

## R14. Testing approach

- **Decision**: per `docs/testing.md` and AGENTS.md (fewest, fastest tests):
  - **Unit tests**: path validation and prefix matching; grant matching table; reference parsing and expression evaluation; egress policy (empty list and private IP); Vault client against `httptest` (login, KV v1/v2, pinned/destroyed version, lease, revoke-self, redirect to a disallowed host); fingerprint scan; settings load.
  - **Integration tests** (`tests/integration`), using the mock runner already used by `actions_oidc_test.go`:
    - an `httptest` fake Vault, allow-listed by `127.0.0.1/32`;
    - US1 happy path, fork refusal, ungranted path, disabled instance, lease revoked on job end and on zombie stop;
    - API CRUD and owner-only checks;
    - output dropping.
  - AWS is covered by unit tests with an `httptest` server via the SDK's `BaseEndpoint`. No live AWS.
  - One e2e test: create a connection and a grant in the org settings UI.
  - A migration test for the new tables.

## Remaining risks

- The runner `fetch_timeout` interaction (R3), to be confirmed against the runner source.
- The SDK footprint vs the minio signer (R6), to be decided at implementation.
- Vault performance standbys may answer reads with a redirect to the active node. Redirects stay inside the allow list, so the active node's host must be listed too. This goes in the docs.
