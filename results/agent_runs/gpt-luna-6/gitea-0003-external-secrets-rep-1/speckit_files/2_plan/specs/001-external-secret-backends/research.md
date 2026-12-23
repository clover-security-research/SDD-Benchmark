# Research: External Secret Backends for Actions

**Status**: Complete. The source specification and repository context provide enough information to make the planning decisions below without open clarifications.

## Existing Gitea patterns

### Job resolution and workflow syntax

- **Decision**: Parse references from a custom `external-secrets` key on a normal steps job. Resolve them while building the runner task and merge successful values into the existing Actions `Task.Secrets` map. Put those names into the Actions secrets context so normal `${{ secrets.NAME }}` consumers receive them. Do not change the runner protocol.
- **Rationale**: `services/actions/task.go` builds the runner payload and calls `models/secret.GetSecretsOfTask`; that function already assembles owner/repository secrets, enforces fork pull-request suppression for existing secrets, and applies reusable-workflow scoping. The runner protocol already carries a secret map. A separate workflow key avoids conflicting with the current `secrets:` syntax for reusable workflow callers.
- **Alternatives considered**: Add a runner-side provider client or repurpose reusable-workflow `secrets:` syntax. Runner-side access would distribute provider credentials and bypass the server's current grant decision; repurposing `secrets:` conflicts with existing caller mapping and `inherit` semantics.

### Job identity and organization management

- **Decision**: Use the existing Actions OIDC signing key and claim generation to create a short-lived, audience-bound identity token server-side for provider authentication. Extend its claims with the evaluated job environment. Never put this token in the runner payload. Evaluate and record the job's environment name as part of job preparation so repository and environment grants are checked against the actual job. Use organization settings routes and owner authorization for connection and grant CRUD.
- **Rationale**: Gitea already issues 5-minute Actions OIDC JWTs with repository, run, workflow, event, and ref claims through `services/actions/oidc.go`. The org settings routes and templates are established under `routers/web` and `templates/org/settings`. This gives Vault and AWS a job identity without requiring connection-wide long-lived credentials.
- **Alternatives considered**: Persist static provider credentials and use them for all jobs. That makes backend audit attribution and per-job identity weaker, and does not match the spec's short-lived credential assumption. Exposing Gitea's OIDC token to the runner is unnecessary for server-side secret resolution.

### Persistence, encryption, audit, and egress

- **Decision**: Add XORM models and a versioned schema migration for connections, grants, value-free job resolutions, and active lease metadata. Encrypt sensitive provider or lease handles with `modules/secret` and `setting.SecretKey`. Record administrative changes through the existing audit service and show per-job resolution outcomes from value-free resolution records. Build provider HTTP clients with the existing egress policy and check endpoint hosts at save and use time.
- **Rationale**: Existing Actions secrets use XORM, `modules/secret` encryption, and `services/audit`. The egress package already checks host and resolved addresses and supplies a dial-time-checked HTTP transport. Persistence supports policy changes, health status, lease cleanup, and job history across server restarts.
- **Alternatives considered**: Store values in Actions secrets, keep all leases only in memory, or call providers with unrestricted `http.Client`. These approaches conflict with the no-copy requirement, lose cleanup/audit state, or bypass outbound network policy.

## Provider and lifecycle decisions

### Vault

- **Decision**: Use Vault JWT auth with the job's short-lived Gitea OIDC token and a configured Vault auth mount/role. Support latest-version reads (Vault KV v1/v2 and generic read paths) through the Vault API client. Track returned renewable lease IDs encrypted at rest; renew them while the job is active and revoke them at job completion. If renewal fails or revocation is observed, invalidate affected cache entries and cancel the job.
- **Rationale**: Vault's lease contract explicitly provides TTL, renew, and revoke behavior for dynamic credentials; KV storage itself does not issue leases. The configured role and claim constraints let Vault enforce its own authorization in addition to Gitea grants.
- **Alternatives considered**: Treat every Vault secret as leased, or use a broad static Vault token. KV values are not leased, and a broad static token does not provide per-job backend identity.

### AWS Secrets Manager

- **Decision**: Use AWS STS `AssumeRoleWithWebIdentity` with the job's Gitea OIDC token and the configured role ARN/audience. Use the AWS SDK for Go v2 to read the latest `AWSCURRENT` secret version. Treat the selected key as a JSON object field. Restrict the session with a policy for the resolved secret ARN pattern (including Secrets Manager's generated suffix), in addition to checking the configured Gitea path grant. AWS passthrough is unavailable in the first release because STS role sessions cannot be individually released at job completion; Vault passthrough is available only when the configured Vault role issues revocable, path-limited tokens.
- **Rationale**: This uses temporary, job-attributed AWS credentials and AWS's standard IAM policy boundary without persisting access keys. AWS documents that session policies intersect the assumed role's identity policy and that `GetSecretValue` returns `AWSCURRENT` when no version is pinned. The Secrets Manager API exposes JSON/text values but does not provide Vault-style per-value leases; the 60-second cache and next-job read provide freshness for ordinary rotation. [STS session policies](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html), [GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html).
- **Alternatives considered**: Long-lived IAM access keys stored in the connection, AWS KMS-only retrieval, or an all-secrets role shared by every job. Static keys undermine short-lived identity, KMS is not a secrets service, and broad roles weaken path isolation.

### Revocation and cached values

- **Decision**: Implement a provider capability interface for lease renewal, revocation observation, and cancellation of affected active jobs. For Vault, renewal failure and explicit observed lease revocation trigger cancellation. For AWS Secrets Manager static values, no lease-renewal event exists; fetch the latest value after cache expiry and invalidate a cache entry when a later read observes a new version. Do not claim to recall a value already injected into a running process. Keep the cache process-local, job-scoped, authorization-after-current-policy-check, and capped at the specified 60-second default.
- **Rationale**: Provider capabilities differ. HashiCorp documents that KV values have no lease; AWS Secrets Manager returns versioned values rather than a Vault-style renewable lease. Any provider revocation signal Gitea does receive must invalidate cache and stop a job holding a revocable credential, as required by the spec. An already delivered static value cannot be erased from a runner process.
- **Alternatives considered**: Pretend all providers support leases, allow AWS passthrough despite lacking per-session release, or cache resolved values across jobs. These choices claim behavior the provider does not offer or permit a policy/freshness boundary to be bypassed.

**Scope of the revocation requirement**: In this release, active-job cancellation is guaranteed for provider-managed leases or temporary credentials for which the adapter can observe a failed renewal or revocation. Static Vault KV and AWS Secrets Manager values have no per-value lease callback in this design; rotation is visible to later resolutions after the cache lifetime, but an active process holding a static value cannot be notified or have that value recalled. Supporting external push notifications for static-value revocation would require a separate authenticated event contract and is not included in this plan.

### Periodic health and lease checks

- **Decision**: Run connection health checks every five minutes with per-connection jitter, and renew renewable leases when roughly two-thirds of their current TTL has elapsed, with a safety margin before expiry. Owner-triggered tests run immediately and update the same health record.
- **Rationale**: A five-minute interval provides a reasonably current owner-visible reachability result without probing on every page view. Vault documents lease renewal as a consumer responsibility and describes renewal around two-thirds of the lease lifetime as a standard client behavior. [Vault lease lifecycle](https://developer.hashicorp.com/vault/docs/concepts/lease), [Vault Agent renewal behavior](https://developer.hashicorp.com/vault/docs/agent-and-proxy/agent/template).
- **Alternatives considered**: Health checks on every settings visit or every job request add unnecessary provider load; waiting until leases expire risks a job continuing with expired credentials.

### Outbound network policy and disabled-by-default gate

- **Decision**: Add `ACTIONS.EXTERNAL_SECRETS_ENABLED = false` and route all provider connections through a named external-secrets egress policy based on Gitea's existing security egress settings. Validate URL scheme, host, and resolved address at connection create/update/test and again before provider calls. Run periodic health checks using the same policy.
- **Rationale**: The feature spec explicitly requires a default-off instance switch and endpoint controls. Gitea already has policy factories in `modules/egress` and an Actions enablement gate.
- **Alternatives considered**: Reuse the webhook or migration egress policy name, or only validate DNS at save time. A feature-specific policy name makes rejection messages understandable; a dial-time policy is needed because DNS can change after saving.

## Prior art

- **GitHub Actions**: GitHub's OIDC model lets jobs exchange a short-lived Actions token for provider credentials; its Vault guidance uses a third-party action for this exchange. GitHub withholds secrets from ordinary fork `pull_request` workflows and documents the elevated risk of `pull_request_target` when untrusted pull request code is checked out. This supports Gitea doing server-side identity exchange and applying an explicit external-fork denial before provider access. [OIDC with HashiCorp Vault](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-hashicorp-vault), [OIDC reference](https://docs.github.com/en/actions/reference/security/oidc), [securely using `pull_request_target`](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target).
- **GitLab CI/CD**: GitLab has native provider-backed `secrets:` resolution before job scripts execute, uses job ID tokens for Vault and AWS, and marks returned values for log masking. Its docs explicitly describe masking as best-effort rather than an authorization boundary. This supports the pre-runner resolution point and treating masks as defense in depth after grants. [External secrets](https://docs.gitlab.com/ci/secrets/), [Vault secrets](https://docs.gitlab.com/ci/secrets/hashicorp_vault/), [AWS Secrets Manager](https://docs.gitlab.com/ci/secrets/aws_secrets_manager/), [job ID token auth](https://docs.gitlab.com/ci/secrets/id_token_authentication/).
- **Vault leases**: Vault supports lease renew and revoke for dynamic secrets and tokens; static KV values do not have leases. [Lease, renew, and revoke](https://developer.hashicorp.com/vault/docs/concepts/lease).
- **AWS Secrets Manager**: The API supports retrieving versioned secret values; the AWS provider adapter will request the current stage. AWS temporary identity comes from STS web identity and is separate from the lifecycle of the secret value itself. [AWS `GetSecretValue`](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html), [STS `AssumeRoleWithWebIdentity`](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html).

## Resolved planning assumptions

- First-release workflow syntax is a Gitea extension named `external-secrets`; actual authorization runs server-side and the secret name is exposed through the existing Actions `secrets` context.
- Organization connection auth uses job-scoped OIDC roles for Vault and AWS. The connection model may store optional sensitive auth material only in encrypted form; no long-lived static provider key is part of the default configuration.
- Path grants are normalized path prefixes with segment-boundary matching; dynamic expression expansion occurs before grant checking. No glob syntax is accepted in the first release.
- Passthrough is implemented only for Vault roles that can issue revocable, path-limited job tokens. AWS Secrets Manager connections reject passthrough in this release because an STS session cannot be individually released when a job ends.
- Periodic backend health checks run every five minutes with jitter; renewable Vault leases are renewed after approximately two-thirds of their TTL, with a safety margin.
- Ordinary fork pull-request runs from external contributors receive no external values, no leases, and no passthrough credentials, including cases where existing Gitea-managed secret behavior has a separate trust rule.
- FR-021 is implemented for provider-reported revocable leases/credentials; static values have no event channel in this release and are refreshed for subsequent resolutions after the cache lifetime.
- AWS Secrets Manager secret values are static values even when the AWS API call uses temporary credentials; AWS does not use Vault lease operations for the value itself.
