# Research: Actions External Secret Backends

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

No human was available to answer questions, so every open choice below is a **DECIDED** entry. Each one names the alternative that was rejected and the risk left for review. Repository facts were checked in the working tree on 2026-12-24.

## Repository facts relied on

- Secrets reach runners through `buildRunnerTask` → `secret_model.GetSecretsOfTask` in `services/actions/task.go`, as `runnerv1.Task.Secrets`. Fork pull requests get only `GITHUB_TOKEN` and `GITEA_TOKEN` (`models/secret/secret.go`, `GetSecretsOfTask`).
- Secret values are encrypted with `secret_module.DecryptSecret(setting.SecretKey, ...)` (`modules/secret/secret.go`).
- Server-side expression evaluation exists in `modules/actions/jobparser/interpeter.go` with `github`, `needs`, `strategy`, `matrix`, `inputs` and `vars` contexts; there is no `secrets` context. The expression parser is the external module `gitea.dev/actionslib` v1.5.2 (`go.mod`). It is **not** in this repository and was **not** available in the local module cache, so its grammar could not be checked.
- Reusable-workflow expansion already receives `inputs` and `vars` (`services/actions/reusable_workflow.go`, `insertCallerChildren`).
- Outbound policy: `modules/egress` with `NewSecurityPolicy(usage)` and `[security] EGRESS_MODE` (`lax` or `strict`) and `ALLOWED_HOST_LIST`.
- Cache: `modules/cache` `StringCache.Put(key, value, ttl)`, where ttl `0` means never expire and a negative ttl removes the key (`modules/cache/string_cache.go`).
- Cron: tasks are registered with `RegisterTaskFatal` in `services/cron/tasks_actions.go`.
- Audit: actions are defined with `define(id, message)` in `models/audit/action.go`; the latest migration is 369 (`modelmigration/migrations.go`).
- Dependencies: no AWS SDK in `go.mod`; `golang.org/x/sync` v0.25.0 is present.

## R1. Where resolution runs

**Decision (DECIDED)**: Resolve all external references inside `buildRunnerTask`, after the job is claimed and before the task is returned.

**Rationale**: This is the only point where Gitea knows the repository, the environment and the claimed job together, and before the runner has started any step. It meets FR-014 and reuses the claim-release path (`releaseTaskForRunnerCleanup`) when resolution fails. FR-011 (policy before any backend call) holds because the policy is checked here, before the backend call.

**Alternatives considered**:
- Resolve at run creation: rejected, because the policy and the value must be checked when the job starts (FR-010), and values must not be stored earlier.
- Let the runner ask Gitea for each value: rejected, because it needs a runner protocol change, and the runner would then hold a channel to Gitea for each reference.

**Risk**: `buildRunnerTask` now performs network I/O while holding the claimed task. Bounded by a per-resolution timeout (R5) and the existing `MaxConcurrentTaskPicks` limit. The timeout value is to be fixed in the implementation.

## R2. The `secrets.ext(...)` form and the external parser

**Decision (DECIDED)**: Rewrite every `secrets.ext(<connection>, <path>, <key>)` call to an opaque reference `secrets.GITEA_EXT_<hex>` before the workflow payload is parsed and stored. Store the connection, path expression and key in a row linked to the run job. Evaluate the path expression with the server interpreter (`NewInterpeter`) at the point its context is known (run creation for `github`, `inputs`, `vars`; job start for `needs`).

**Rationale**: `secrets.ext(...)` is not valid GitHub expression syntax, and the parser and runner that Gitea relies on are external. A rewrite keeps the runner's contract (`Task.Secrets` keyed by name) and lets the existing masking handle the value.

**Alternatives considered**:
- Add an `ext` function to the parser: rejected, because the parser is in `gitea.dev/actionslib`, which needs an upstream release.
- Have the runner resolve references: rejected, because it needs runner changes and gives the runner the backend credentials.

**Risk (must be verified before implementation)**: Two things are unverified. (a) Whether the external parser accepts the rewritten `secrets.GITEA_EXT_*` form in every position the spec allows (`run`, `env`, `with`, `if`). (b) Whether any path expression needs `needs.*` context, which is only known at job start. A spike in `tests/integration` with a sample workflow decides both. If (a) fails, the rewrite has to run before any parse call, which is the plan's design anyway.

## R3. Vault client

**Decision (DECIDED)**: Implement Vault with `net/http` against its HTTP API, with no client library. Login uses AppRole (`POST /v1/auth/approle/login`); reads use KV v2 (`GET /v1/<mount>/data/<path>`) and the dynamic-secret read path for leases; renewal uses `POST /v1/sys/leases/renew`; release uses `PUT /v1/sys/leases/revoke`; passthrough uses `POST /v1/auth/token/create` with an explicit TTL and `POST /v1/auth/token/revoke-self` or `/v1/auth/token/revoke` at job end.

**Rationale**: The required operations are a few JSON calls. Using the HTTP API keeps the dependency set unchanged and makes every call go through the egress-policy dialer.

**Alternatives considered**: `github.com/hashicorp/vault/api`. Rejected because it pulls a large dependency tree for a few calls, and its own transport would bypass the egress dialer unless configured.

## R4. AWS client and the AWS SDK dependency

**Decision (DECIDED)**: Add `github.com/aws/aws-sdk-go-v2` with `service/sts` and `service/secretsmanager`. Auth method "IAM role" means: Gitea assumes the connection's configured role with STS, using a session name of `gitea-<repoID>-<runJobID>` where the backend supports attribution (FR-018). The `GetSecretValue` call uses the assumed credentials and the connection's region. Secret JSON is parsed when a key is given; otherwise the whole `SecretString` is used. AWS passthrough is not offered in 1.29 (see plan Complexity Tracking).

**Rationale**: The SDK is the upstream reference for SigV4. The session name is the only per-call attribution AWS offers, which satisfies FR-018 "where the backend supports it".

**Alternatives considered**: Hand-written SigV4. Rejected: credential-signing code is security-critical and would be maintained in-house. Using Gitea's own ambient credentials without assuming a role: rejected, because FR-017 requires the connection's own identity.

**Risk**: New dependency: needs upstream-version verification and `make tidy` (AGENTS.md and `docs/guidelines-backend.md`). Reviewers must confirm the version reference.

**Attribution per job**: one `AssumeRole` per job per connection; the session credentials are kept only in memory for the job's read.

## R5. Egress policy and transport

**Decision (DECIDED)**: All backend HTTP traffic (Vault, STS, Secrets Manager, health checks) uses an `http.Client` whose dialer is `NewSecurityPolicy("external secret backend").NewDialContext()`, added as a named constructor in `modules/egress/policies.go`. Endpoints must be `https://`; `http://` is refused at save time (spec assumption). Each call has a timeout of 10 s, a maximum response body size of 1 MiB, and no redirects.

**Rationale**: FR-035 requires the instance policy on every call, including health checks. Reusing the existing policy avoids a second egress implementation.

**Alternatives considered**: A separate policy for backends. Rejected: it would drift from the instance policy the spec requires. Allowing `http://` when the policy permits it: rejected for 1.29 as the spec default is HTTPS only; can be added later without schema change.

## R6. Cache design and invalidation

**Decision (DECIDED)**: Cache entries live in `modules/cache` (existing backend: memory, Redis or Memcache). Key: `secretbackend:<backendID>:<generation>:<repoID>:<envName>:<canonicalPath>:<key>`. Value: the secret encrypted with `setting.SecretKey`. TTL: min(`EXTERNAL_SECRETS_CACHE_TTL`, 300 s). A TTL of 0 skips the cache entirely (not `Put` with 0, since 0 means "never expires" in this cache). Concurrent resolutions in one process share a call through `singleflight.Group` keyed by the cache key.

Invalidation: the connection row carries a `Generation` counter. Deleting the connection, changing the usage policy or path rules, or observing a revocation increments it in the same transaction, so all entries for that connection become unreachable at once. Entries with an old generation are not read; they expire by TTL.

**Rationale**: FR-027 requires removing every entry that holds a revoked value, and a key-by-key `Remove` cannot find entries that belong to other repositories. The generation counter makes invalidation one write. Partitioning by repository keeps FR-022.

**Alternatives considered**: In-process memory cache only. Rejected: a revocation seen on one instance would not reach others. Redis key scanning on revocation: rejected, because the cache interface has no pattern delete.

**Limitation (recorded, not engineered around)**: `singleflight` coalesces calls per process, not per cluster. With several Gitea instances, the backend can receive one call per instance per cache window, not one call per window (spec edge case "many jobs at once"). This is accepted for 1.29; an instance-wide lock is not justified for the expected concurrency.

## R7. Leases

**Decision (DECIDED)**: Vault dynamic reads return a lease. Gitea stores the lease in `secret_backend_lease` with the run job ID, the lease ID, the expiry and a release state. A cron task (every 30 s) renews leases whose remaining time is below a third of their TTL, using a conditional update to claim each row, so concurrent cron runs on several instances do not double-renew. Release happens in the task completion path, the cancel path and the cleanup of zombie or abandoned tasks (`services/actions/cancel.go`, `services/actions/cleanup.go`). A failed renewal cancels the job through the existing cancel service with the message "external credential is no longer valid".

**Rationale**: The job runs on the runner, so Gitea must keep the lease alive itself. A cron pass with claimed rows meets FR-023 to FR-025 without a per-job goroutine that would be lost on restart.

**Alternatives considered**: A goroutine per job. Rejected: lost on restart, and it cannot renew after a Gitea restart. Renewal by the runner: rejected, it would give runners the power to extend credentials.

**Risk**: A running job's lease depends on Gitea's cron running. Gitea restart is an acceptable gap: the lease TTL (set by Vault) bounds it. Needs verification that the existing cron tasks run on every instance in a cluster, or on one instance only.

## R8. Health checks

**Decision (DECIDED)**: A cron task runs every 5 minutes (spec FR-006). Vault health is an AppRole login; AWS health is a successful `AssumeRole`. Both record `last_checked_at`, `reachable`, `last_reachable_at` and a short error string with no credential content. A failed health check does not disable the connection (spec edge case).

**Rationale**: Health must show reachability and authentication, since an unreachable or misconfigured identity both fail jobs. Using the same calls as resolution avoids a second probe path.

**Alternatives considered**: `sys/health` for Vault only. Rejected: it shows the server is up, not that this connection's identity can authenticate.

## R9. Canonical paths

**Decision (DECIDED)**: Canonicalize a path with `path.Clean` after trimming leading and trailing `/`. Reject empty paths, paths containing `..` after cleaning, and paths with control characters, before any backend call (spec edge case "empty or malformed path"). Match path rules and cache keys on the canonical string, case-sensitively.

**Rationale**: Both Vault KV paths and Secrets Manager names are case-sensitive, so lowercasing would make two different secrets share a cache entry and a rule. The spec's "case or trailing slash" edge case is met for the trailing slash, not the case.

**Alternatives considered**: Case-insensitive matching as the spec's edge case literally says. Rejected because it can merge distinct secrets; recorded as a deviation for the spec owner (see "Deviations" below).

## R10. Audit and job summary

**Decision (DECIDED)**: New audit actions are defined in `models/audit/action.go` for connection create, update, delete, policy change, passthrough change, and resolution outcome (`served`, `cached`, `refused`, `failed`, `passthrough`). Each carries connection, path, key, outcome, source, acting repository, environment and run; never a value (FR-037, FR-039, SC-008). Each resolved reference is also written to `secret_backend_resolution` so the job summary can list it (FR-038).

**Rationale**: The existing audit service already attributes actor and origin. A separate table for the summary keeps the summary query simple and keeps values out of audit metadata.

**Alternatives considered**: Summary from audit events only. Rejected: the summary would need a join on free-form metadata. Logging resolutions to the job log: rejected, because logs are visible to every reader of the job and the output is runner-produced.

## R11. Feature flag and configuration

**Decision (DECIDED)**: `[actions] EXTERNAL_SECRETS` (bool, default `false`) gates the whole feature: when false, the organization API and UI are not registered and workflows that reference `secrets.ext` fail at start with "external secrets are disabled on this instance". `[actions] EXTERNAL_SECRETS_CACHE_TTL` (seconds, default 60, range 0 to 300) is instance-level. Health interval is fixed at 5 minutes in 1.29.

**Rationale**: FR-036 and the spec's rollout assumption. Instance-level TTL matches the spec's assumption that TTL is not per connection.

**Alternatives considered**: Per-organization feature toggle. Rejected: the spec defines it as an instance control.

## R12. Constitution gates

**Decision (DECIDED)**: `.specify/memory/constitution.md` is the unfilled template and has no principles to check. Gates are taken from `AGENTS.md` and `docs/`, as the plan's Constitution Check table shows. Recorded so a later constitution can override the gates.

## R13. Trust boundaries for forks

**Decision (DECIDED)**: The fork-pull-request check runs before any backend call, reusing the condition in `GetSecretsOfTask` (`IsForkPullRequest` and not `pull_request_target`). Such jobs that reference `secrets.ext` fail at start with "external secrets are unavailable for this trigger" (FR-034). Passthrough requests from those jobs are refused the same way (FR-033).

**Rationale**: Same condition as existing secrets handling, so behaviour stays consistent. `pull_request_target` runs in the base repository's context, so it is treated as trusted in the same way the existing code does.

## R14. Passthrough scope

**Decision (DECIDED)**: Passthrough is available for Vault connections only in 1.29. It is off by default and only the organization owner may enable it (FR-030). The issued child token has TTL = job timeout bound and is revoked at job end. Requesting passthrough on an AWS connection is refused at save time with "passthrough is not available for AWS connections in this release".

**Rationale**: AWS session credentials cannot be revoked by Gitea and have a 900 s minimum (plan Complexity Tracking). Vault child tokens can be revoked and can match the job duration.

## Deviations from the spec for review

1. Spec User Story 3, edge case "path differs only by case": not implemented; paths are case-sensitive (R9). Spec owner to confirm.
2. FR-031 and User Story 6 for AWS: passthrough refused in 1.29 (R14).
3. Spec SC-006 and the "one backend call per partition per cache window" edge case: met per process only (R6).
4. FR-018 for Vault reads: no per-call attribution is possible with AppRole tokens; attribution is the audit event only (R4 notes the AWS session name).

## Verification results (implementation)

- **R2 spike (T016), done.** `gitea.dev/actionslib` v1.5.2 accepts `secrets.GITEA_EXT_<hex>` in step `run`, step `env`, job `env`, step `with` (including reusable `with`) and step `if`. It rejects it in the job-level `if` with "Unrecognized named-value: 'secrets'", which matches GitHub, where `jobs.<id>.if` has no secrets context. Consequence: a job-level `if` that uses `secrets.ext` fails at save with that parser message. Path expressions are evaluated at job start with the job's `github`, `inputs`, `vars` and `needs` contexts, so `needs.*` works.
- **Environment (T039).** `ActionRunJob` has no environment field, and Gitea did not parse the job's `environment:` key. The job model now reads `environment` (a name or a mapping with `name`) from the job payload, and `environment_restricted` grants compare against that name.
- **Cron per instance (T049, R7).** Cron tasks run on every instance; the only lock is process-local (`services/cron/cron.go`). Lease renewal therefore relies on the conditional claim in `ClaimSecretBackendLeaseRenewal`, which lets exactly one instance renew a due lease.
- **Job summary location (T066).** The run view groups `ActionRunJobSummary` rows of markdown type by job (`routers/web/repo/actions/view.go`). External references are written as a summary at step index 0 of their job, so a runner summary for step 0 replaces that table.

## Implementation decisions taken during implementation

1. **References are keyed by run, not by job.** Matrix and reusable-workflow expansion copy payloads into new job rows, so a per-job reference row would have to be copied too. The opaque name is a hash of (connection, path expression, key, passthrough), so it is the same wherever the call appears in one run. `secret_backend_reference` is unique on (`run_id`, `opaque_name`) and has a `passthrough` column. This changes the data model in data-model.md.
2. **The rewrite lives in `modules/actions/jobparser`** (`external_secrets.go`), not in `services/actions`. `Parse` and `ValidateWorkflowStatic` apply it, so every caller that validates or parses a workflow accepts the call. The run and reusable-workflow paths store the references (`saveExternalSecretReferences`).
3. **Passthrough request syntax (T061):** `secrets.ext(<connection>, <path>, <key>, 'passthrough')`. The fourth argument must be the literal `passthrough`.
4. **Passthrough token lifetime** is `[actions] ENDLESS_TASK_TIMEOUT`, not the job's own `timeout-minutes`. The token is revoked at job end, so the lifetime bound only matters if Gitea stops before the job ends. Deviation from FR-031 wording, to be confirmed by the spec owner.
5. **Passthrough revocation is by accessor** (`POST /v1/auth/token/revoke-accessor`), because Gitea does not hold the child token. Deviation from the `revoke-self` wording in T059.
6. **A failed job start** (refused or failed reference, disabled feature, fork trigger) stops the task with `StatusFailure` and writes a job summary, so the job is not picked up again. The claim is released only for internal errors, as before.
7. **Generation bump** also happens when the endpoint or credentials change, not only on policy, path-rule and passthrough changes. A cached value fetched with old credentials must not outlive them.
8. **A dynamic credential is never cached and never shared** between jobs through the single-flight group, because its lease belongs to one job.
9. **Singleflight is per process**, as R6 already records.
10. **AWS base credentials** come from the default AWS credential chain of the Gitea process. The connection's endpoint is the Secrets Manager endpoint; STS uses the SDK's regional endpoint.

## Open verification items

- Quickstart walk (T074) and the test results (T073): see the final report of the implementation run.
