# Phase 0 Research: External Secret Backends & Rotation for Actions

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Nobody was available for clarification. Every choice below was made during planning and is recorded here for review. The three marked **Review** narrow what 1.29 delivers compared with what a reader of the spec might expect.

## Findings in the codebase

| Fact | Where |
|---|---|
| Stored secrets are decrypted and put in the `Secrets` map of the task a runner fetches; the runner evaluates `${{ secrets.X }}` and masks every value of that map | `models/secret/secret.go` (`GetSecretsOfTask`), `services/actions/task.go` (`buildRunnerTask`) |
| Stored secrets are withheld when `Run.IsForkPullRequest` and the trigger is not `pull_request_target` | `models/secret/secret.go` |
| A called reusable workflow sees the caller's secrets only through `secrets: inherit` or an explicit name mapping stored in `ActionRunJob.CallSecrets` | `models/secret/secret.go` (`getScopedSecretsForJob`) |
| Gitea is an OIDC issuer for Actions; claims include `repository`, `repository_id`, `repository_owner_id`, `run_id`, `ref`, `job_workflow_ref`; issuer is `<AppURL>api/actions/oidc` | `services/actions/oidc.go`, `routers/api/actions/oidc.go` |
| Outbound calls are governed by `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, enforced on the resolved address of every dial, redirects included | `modules/egress/policies.go` (`NewSecurityPolicy`), `modules/egress/policy/policy.go` |
| Job expressions are evaluated on the server with the `github`/`gitea`, `needs`, `strategy`, `matrix`, `vars` and `inputs` contexts | `modules/actions/jobparser/model.go` (`newJobEvaluator`), `services/actions/concurrency.go` |
| Unknown job keys make a workflow invalid; the job model is defined in this repository | `modules/actions/jobparser/validate.go` (`stepsJobKeys`), `modules/actions/jobparser/model.go` (`Job`) |
| A claimed task whose payload cannot be built is released; task picking is bounded by `MAX_CONCURRENT_TASK_PICKS` | `services/actions/task.go`, `models/actions/task.go` (`ReleaseTaskForRunner`) |
| Server-written markdown job summaries are rendered on the run and job views | `models/actions/run_job_summary.go`, `routers/web/repo/actions/view.go`, `services/actions/invalid_workflow.go` |
| Organization Actions API routes for managing secrets require organization ownership; organization settings pages require an owner | `routers/api/v1/api.go` (`addActionsRoutes`, `reqOrgOwnership`), `routers/web/web.go` (`RequireOwner`) |
| Audit events are defined per action and recorded with `audit.Record`/`RecordScoped` | `models/audit/action.go`, `services/audit` |
| `go.mod` has no AWS SDK and no Vault client | `go.mod` |

External facts checked on 2026-12-24:

- The runner gives up on a task fetch after `fetch_timeout`, default 5s (runner `config.example.yaml`).
- AWS STS `AssumeRole`: `DurationSeconds` minimum is 900; session tags need `sts:TagSession`; an inline session policy yields the intersection with the role's policy; `RoleSessionName` appears in the principal ARN that CloudTrail logs (AWS STS API reference).
- Vault JWT auth: `POST auth/<mount>/login` with `role` and `jwt`; `user_claim` names the identity entity alias; a role is readable at `GET auth/<mount>/role/<name>`; signature keys come from `oidc_discovery_url`, `jwks_url` or `jwt_validation_pubkeys` (Vault API docs).
- Vault token auth: `renew-accessor` and `revoke-accessor` exist; revoking a token revokes "all dynamic secrets generated with it"; a renewal `increment` "may be ignored" (Vault API docs).

## Prior art

- **GitHub** has no native external secret store. A workflow step such as `hashicorp/vault-action` exchanges the job's OIDC token at Vault's JWT auth method, with a role bound to repository claims.
- **GitLab** has a job-level `secrets:` keyword that maps a name to a backend path and field. The job's ID token authenticates through Vault's JWT auth method, and a secret that cannot be fetched fails the job.

Both establish per-project identity with a signed identity token and backend-side bound claims. This plan follows GitLab for the declaration and both for the identity.

## Decisions

### R1. Reference syntax

- **Decision**: A job-level `external-secrets` mapping declares each reference under a secret name; the value is then read as `${{ secrets.NAME }}` anywhere in the job. See [contracts/workflow-syntax.md](contracts/workflow-syntax.md).
- **Rationale**: Runners evaluate `${{ secrets.* }}` from the map Gitea sends, so a declared name works wherever a stored secret does (FR-012), is masked identically (FR-013), and needs no runner change. `connection` and `key` are literal; `path` may contain expressions over the contexts the server already evaluates.
- **Collisions**: A declared name equal to a stored secret available to the job, or to `GITHUB_TOKEN`/`GITEA_TOKEN`, fails the job. Neither silently shadows the other.
- **Alternatives considered**: An expression function such as `${{ external('conn', 'path', 'key') }}` (runners do not know it); the PRD's nested `${{ }}` form (not valid expression syntax); a workflow-level block (FR-013 resolves per job).

### R2. Where and when resolution runs

- **Decision**: In the runner's `FetchTask` request, after the job is claimed and outside the task-pick limiter, with one deadline for the whole job: `[actions] EXTERNAL_SECRETS_RESOLVE_TIMEOUT`, default 4s.
- **Rationale**: Values may live in memory only (FR-017), so the process that reads them must be the one answering the runner. The default stays under the runner's 5s fetch timeout and inside SC-009. Running outside the limiter keeps one organization's slow backend from stalling task assignment for the instance.
- **Batching**: One backend read per distinct path per job serves all keys under it. This is required for leased credentials, where username and password must come from the same lease.
- **Alternatives considered**: Resolving before the claim (a job could be resolved and then never start); a background resolver handing values over through the database or a queue (violates FR-017).

### R3. Failing a job before any step runs

- **Decision**: When resolution fails, the claim is undone and the job is set to failed without a task, in one transaction, with a server-written job summary naming each reference and its outcome. No task reaches a runner.
- **Rationale**: Reuses the existing release path and summary rendering. An ephemeral runner is not consumed by a job that never started.
- **Alternatives considered**: Stopping the created task as failed (consumes ephemeral runners, leaves an empty log); delivering an empty value (rejected by the spec's failure-mode assumption).

### R4. Per-repository identity

- **Decision, Vault**: For each job Gitea signs an identity token with the existing Actions OIDC key and claims, audience set to the connection's audience, and logs in at Vault's JWT auth method with the connection's role. The token is never given to the job and does not need the job's `id-token` permission. Reads use the Vault token that login returns.
- **Decision, AWS**: For each job Gitea calls `sts:AssumeRole` on the connection's role with the connection's access key, with session tags `gitea-repository-id`, `gitea-repository` and `gitea-run-id`, session name `gitea-repo-<id>-run-<id>`, and an inline session policy allowing only `secretsmanager:GetSecretValue`. Reads use the returned session credentials, which stay in Gitea's memory.
- **Rationale**: In both cases the backend decides by repository (Vault bound claims and templated policies, IAM conditions on `aws:PrincipalTag`) and logs the repository (Vault entity alias and metadata, CloudTrail principal ARN and tags). The connection credential never reads a secret (FR-015).
- **Why AWS does not use the identity token**: An IAM OIDC provider must fetch the issuer's keys over the public internet; many Gitea instances are not public. `AssumeRole` with session tags works for every instance.
- **Alternatives considered**: Reading with the connection credential (the PRD's model, rejected by the spec); Vault child tokens created by the connection credential with Gitea-chosen policies (the backend no longer decides); a Vault policy written by Gitea per repository (makes Gitea's credential a Vault policy writer).

### R5. What the connection credential is for

- **Decision, Vault**: An AppRole (`role_id` in the configuration, `secret_id` as the credential). It needs read on the JWT role and update on `auth/token/renew-accessor`, `auth/token/revoke-accessor` and `sys/leases/renew`. Gitea uses it to validate the connection when saved, to check health, and to renew and revoke job tokens by accessor.
- **Decision, AWS**: An IAM access key (`access_key_id` in the configuration, secret access key as the credential) allowed only `sts:AssumeRole` and `sts:TagSession` on the connection's role.
- **Rationale**: Gives FR-001, FR-003 and FR-004 a concrete credential while keeping it out of the read path. Managing job tokens by accessor means no backend token is ever stored by Gitea.
- **Alternatives considered**: No stored credential for Vault (leaves no way to verify the role when saved or to revoke after a restart); storing each job's Vault token encrypted (a live backend token in the database).

### R6. Validation when a connection is saved (US5 scenario 3)

- **Decision, Vault**: The save is rejected unless the AppRole login works and the JWT role has: `role_type` `jwt`; `user_claim` one of `repository_id`, `repository`, `sub`; a bound claim tying `repository_owner_id` to the organization; a bound audience; a service token type; and a token TTL or period between 1 and 300 seconds.
- **Decision, AWS**: The save is rejected unless `sts:GetCallerIdentity` works and a probe `AssumeRole` with session tags succeeds.
- **Rationale**: These are the properties per-repository identity and SC-007 depend on, and each can be checked without reading a secret. The owner bound claim keeps another organization on the same instance from logging in to the same Vault role.
- **Not checkable**: That the AWS access key itself has no Secrets Manager permission. The setup guide states it as a requirement.

### R7. Outbound safety

- **Decision**: One HTTP client for all backend calls, built from `egress.NewSecurityPolicy("secret-backend")`, with redirects not followed and a per-call timeout. The address is also pre-screened with `CheckHostIPs` when saved. Policy rejections are shown as a fixed message naming `[security] ALLOWED_HOST_LIST`; backend response bodies are never logged or shown (FR-007).
- **Rationale**: The policy is enforced on the resolved address at dial time, which covers DNS changes after the save (FR-006). Not following redirects is stricter than re-checking them and keeps the `X-Vault-Token` header from travelling to another host, which Go's redirect handling would not strip.
- **Limit inherited from the instance policy**: With `[proxy]` configured, the proxy is responsible for restricting targets, as for webhooks.
- **Addresses**: `http` and `https` URLs without user info, query or fragment.

### R8. Grants and path matching

- **Decision**: A grant belongs to a connection and holds path prefixes plus either "all repositories" or a list of repositories. A repository's allowed prefixes are the union over its grants. A path is a `/`-separated list of segments, each matching `[A-Za-z0-9_.+=@-]+` and not `.` or `..`; it is allowed when a prefix equals its leading segments. The same validation applies to prefixes when a grant is saved and to the final path at job start, before any backend call.
- **Rationale**: An allow-list of characters rejects `..`, empty segments, `%`-encoded separators, backslashes and wildcards in one rule (FR-009), and covers AWS secret names and Vault API paths.
- **Paths are backend-native**: A Vault path is the API path (`secret/data/app/db` for KV v2); an AWS path is the secret name. Grant prefixes therefore read like the backend's own policies.
- **"All repositories" and forks**: Covers every repository the organization owns, including a fork located in the organization, because the grant is by ownership. A fork elsewhere is not owned by the organization and is never covered (FR-010).
- **Ownership check**: Resolution always requires the run's repository to be owned by the connection's organization, so a transfer ends access even before grant rows are cleaned up.

### R9. Untrusted runs

- **Decision**: The existing stored-secret condition is extracted into one predicate used by both features. For such runs a job that declares `external-secrets` fails before any step with "not available to runs from fork pull requests", a denial event is recorded, and no backend call is made.
- **Rationale**: FR-019 forbids resolution; the spec's failure-mode assumption prefers a failed job over an empty credential.
- **Alternative considered**: Empty values, as stored secrets behave today.

### R10. Reusable workflows

- **Decision**: A job in a called workflow may use `external-secrets` only when every caller up the chain wrote `secrets: inherit`. Identity and grants are those of the run's repository, which is the caller. With an explicit `secrets:` mapping or none, the reference is denied.
- **Rationale**: External references have no name in the caller that a mapping could forward; `inherit` is the existing way to pass everything (FR-018).

### R11. Leased credentials

- **Decision**: Supported for Vault. If any read of a job returns a lease, the job's Vault token is kept: its accessor and lease IDs are stored, a cron task renews both every minute while the job runs, and the token is revoked by accessor when the job ends. Vault then revokes the leases with it. A job without leases has its token revoked as soon as the values are read.
- **Rationale**: The token lives at most 300 seconds without renewal (R6), so leases end within 5 minutes of the job ending even if Gitea or the backend is unreachable (SC-007, FR-023). Each job logs in separately, so no lease is shared (FR-022).
- **Job end**: A notifier on job status changes revokes immediately; the cron task is the backstop for missed notifications and restarts.
- **Grant or connection removal**: Tokens issued under it are revoked by accessor in the same operation (FR-024).
- **AWS**: Secrets Manager issues no leases.

### R12. Value reuse (FR-021) — **Review**

- **Decision**: 1.29 does not reuse values between jobs. No reuse-window setting is added, nothing is held in memory after the response, and resolution events have no "reused" attribute.
- **Rationale**: FR-021 allows reuse only after confirming with the backend that the value is current. On both backends that confirmation (`metadata` read on Vault KV v2, `DescribeSecret` on AWS) costs the same single request as reading the value, and KV v1 and leased secrets cannot be confirmed at all. Reuse would add a store of plaintext secrets for no saved round trip. FR-021 is permissive, so every MUST still holds, and FR-020 holds trivially.
- **Alternative considered**: Implementing the conditional cache as specified.

### R13. Passthrough (US6, FR-025 to FR-027) — **Review**

- **Decision**: 1.29 ships the refusal only. Trying to enable passthrough on a connection is rejected for both backend types with an explanation; there is no workflow syntax to request it, so no job can receive a backend token.
- **Rationale**: FR-026 requires a token that is limited to the repository's granted paths, revocable at job end and short-lived; FR-027 requires refusing backends that cannot do that. Neither first-release backend can:
  - AWS session credentials can be limited by a session policy but cannot be revoked individually and live at least 900 seconds, beyond SC-007's 5 minutes.
  - Vault tokens are revocable and short-lived, but a token's reach is its named policies. Vault cannot narrow a token to an arbitrary list of paths chosen by Gitea.
- **Alternatives considered, for the PRD author**: (a) Gitea writes a Vault policy per repository and mints tokens with it, which makes Gitea's credential a Vault policy writer; (b) Gitea proxies Vault's API with a Gitea-issued token, a new attack surface; (c) Gitea hands out the repository's own Vault token after verifying its named policy text against the grant, which needs a policy parser that fails closed. Each is a design of its own and none is planned here.

### R14. Resolution events, summary and audit

- **Decision**: One row per reference per attempt in a new table, including denials. Events are deleted with their run, which ties them to `RUN_RETENTION_DAYS`. Organization owners review them on a settings page and through the API. The job summary lists resolved references as name, connection, path and key. Connection and grant changes are audit actions.
- **Event ownership**: An event belongs to the owner of the run's repository. A reference to another organization's connection is therefore visible only to the referencing side.

### R15. Messages

- **Decision**: Outcomes are a fixed set (see [data-model.md](data-model.md)). "Not granted", "another organization's connection" and "no such connection" share one outcome and one message (FR-016). A path outside the grant of an otherwise granted connection has its own message. No message contains a value or backend output.

### R16. Value extraction

- **Decision, Vault**: If the response `data` holds exactly a `data` object and a `metadata` object, the key is looked up in `data.data` (KV v2); otherwise in `data`. A non-string value is delivered JSON-encoded.
- **Decision, AWS**: `SecretString` is parsed as a JSON object and the key selects a field. `key` may be omitted for AWS to take the whole string. Binary secrets are not supported.
- **Rationale**: Matches how `hashicorp/vault-action` and AWS's own consumers address fields. A KV v1 secret shaped like a v2 response would fail as "key not found", never return a wrong value.

### R17. Dependencies

- **Decision**: Add `github.com/aws/aws-sdk-go-v2` with its `credentials`, `service/sts` and `service/secretsmanager` modules. Talk to Vault with `net/http` and no client library.
- **Rationale**: Request signing for AWS should not be hand-written; the SDK accepts the egress-controlled HTTP client and a custom endpoint for tests. Vault needs six plain JSON endpoints, and its client library would bring a large dependency tree.

### R18. Connection type is fixed after creation

- **Decision**: A connection's type cannot be changed; changing the address or the STS address requires the credential again (FR-004).
- **Rationale**: A different type shares no option with the old one, so it is a new connection. FR-004's protection, that a stored credential is never sent to a new destination, holds.

### R19. Health checks

- **Decision**: A cron task every 10 minutes, and each save, records a status and time per connection. Vault: `sys/health` plus an AppRole login. AWS: `sts:GetCallerIdentity`. Neither reads a secret (FR-005).

### R20. Rollout

- **Decision**: `[actions] EXTERNAL_SECRETS_ENABLED`, default `false`. While off, the settings pages and API routes return 404, the navigation entry is hidden, and a job declaring `external-secrets` fails with a "feature is disabled" message. Stored secrets are untouched in both states (FR-032, FR-033).

## Open items carried to implementation

None block design. The implementer verifies against a real Vault the exact field names of the JWT role read response (`token_ttl`/`ttl`, `token_period`/`period`) before coding R6.
