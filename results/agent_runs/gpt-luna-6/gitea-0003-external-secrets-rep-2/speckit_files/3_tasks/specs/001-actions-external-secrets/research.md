# Research: Actions External Secrets

## Existing Gitea integration points

**Decision**: Extend the current Actions secret assembly path rather than adding a runner plugin. Keep connection and policy persistence in `models/actions`, resolution and job lifecycle in `services/actions`, and provider protocol code in a small provider package.

**Rationale**: `services/actions/task.go:buildRunnerTask` assembles the runner-facing `runnerv1.Task`; `models/secret.GetSecretsOfTask` retrieves encrypted Gitea-managed secrets, applies fork handling, and scopes values through reusable workflow callers. The existing task payload's `Secrets` field is already the delivery boundary. Management patterns are in `routers/web/org/setting.go`, `templates/org/settings/`, and `routers/api/v1/org/action.go`; audit recording uses `services/audit` and `models/audit/action.go`. New outbound clients can use `modules/egress/policy`, which checks both hostnames and resolved IPs at dial time.

**Alternatives considered**: A runner-side provider plugin would require distributing provider credentials or lookup logic to runners and would bypass Gitea's organization policy checks. Storing resolved values in `models/secret.Secret` or task rows would violate the feature's non-persistence and job-isolation requirements.

## Workflow reference shape

**Decision**: Add a Gitea-specific `jobs.<job_id>.external-secrets` mapping with a `values` alias map and an optional `passthrough` connection. Each value alias declares a connection name, path, and key. Evaluate path expressions at job dispatch using the `github`, `inputs`, `matrix`, `needs`, and `vars` contexts; reject expressions requiring runner-time values or secret values. Reject any explicit version field in this release.

**Rationale**: This makes the feature visible and opt-in in workflow YAML, leaves the standard `secrets` context as the value delivery interface, and avoids colliding with `jobs.<job_id>.secrets`, which is used to pass secrets to reusable workflows. A separate `passthrough` slot can provide a Vault token or AWS session credential tuple using provider-standard secret names. `matrix`, `needs`, and `inputs` allow path selection per concrete job and reusable-workflow input while remaining available during server-side task preparation. Resolve a declaration only for the concrete runner job that contains it; reusable workflow jobs may declare their own references using their input values.

**Alternatives considered**: Putting provider paths in `secrets:` would overlap with existing reusable-workflow forwarding syntax. Resolving arbitrary expressions at runner time would move authorization and backend access beyond Gitea's policy boundary.

## Provider authentication and attribution

**Decision**: Store provider authentication material encrypted at rest. For Vault, use a least-privilege service token to mint a short-lived child token per job with repository and environment metadata; use the child token for the read and lease operations. For AWS, use the AWS SDK for Go v2 with the instance credential chain or encrypted source credentials to assume a configured role per job, passing repository and environment session tags. Require provider-side policy/trust to constrain allowed secret paths. Treat session tags or token metadata as audit attribution, not a replacement for Gitea's connection policy.

**Rationale**: Gitea must validate connection authentication at setup, then associate each backend read with the requesting job. Vault token metadata is written to audit logs when that token is used; AWS session tags are present in CloudTrail and can support ABAC. AWS documents `GetSecretValue` as producing CloudTrail records and returning `AWSCURRENT` when version selectors are omitted. The v2 Go SDK supports the standard credential chain, including workload roles.

**Alternatives considered**: A single shared provider identity would not carry repository/environment attribution for individual reads. Passing long-lived credentials to runners would violate the spec and weaken Gitea's policy boundary. A custom AWS SigV4 implementation would duplicate SDK behavior and increase protocol risk.

## Provider protocol and rotation

**Decision**: Support Vault's read API (including KV v2 latest reads and leased dynamic-secret responses) and AWS Secrets Manager `GetSecretValue` latest reads. Treat the reference path as Vault's provider path or AWS SecretId; the key selects a Vault response field or a field from AWS `SecretString` JSON. Do not send version selectors. Cache only non-leased resolved values in memory for at most the configured 60-second default lifetime; re-check Gitea authorization on every request and evict on connection or policy updates. Never use stale values on provider failure.

**Rationale**: Vault KV v2 has versioned reads and the Vault lease API defines renewal and revocation for dynamic secrets. AWS returns `AWSCURRENT` by default and emits a CloudTrail record for reads. Both documented patterns align with the spec's latest-version behavior. The bounded cache is explicitly permitted by FR-009 and helps avoid repeated backend reads without crossing the authorization boundary.

**Alternatives considered**: Explicit version support is deferred by the spec. Sharing cache entries across jobs as leases or credentials would break job isolation. Subscribing to provider rotation events is not required for the initial release; expiry and Gitea-observed connection/policy changes invalidate cache entries.

## Outbound network enforcement

**Decision**: Route provider validation, read, token/session creation, renewal, and revocation requests through an HTTP transport backed by `modules/egress/policy`. Validate the configured endpoint's scheme and syntax before persisting it, and enforce endpoint policy before any connection attempt.

**Rationale**: Connection endpoints are organization-supplied. Gitea already has an egress policy package that checks host and dial-time IPs, including DNS rebinding protection. Reusing it enforces FR-015 consistently for both setup checks and job-time access.

**Alternatives considered**: A default `http.Client` would not apply the instance's configured policy to the new provider endpoints. A one-time hostname check would not protect against later DNS changes.

## Prior art

- Gitea has an open feature proposal for native Actions external-secret integration: [External Secrets Integration for Gitea Actions](https://github.com/go-gitea/gitea/issues/28190). It establishes the use case but does not prescribe the design here.
- GitLab's [external secrets documentation](https://docs.gitlab.com/ci/secrets/) requires jobs to request values explicitly and masks resolved values in logs; it also calls masking a best-effort protection. Its [Vault](https://docs.gitlab.com/ci/secrets/hashicorp_vault/) and [AWS Secrets Manager](https://docs.gitlab.com/ci/secrets/aws_secrets_manager/) integrations provide close workflow precedents.
- GitHub documents [OIDC with Vault](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-hashicorp-vault) and [OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws) as alternatives for short-lived direct job access. This feature instead uses server-side resolution so Gitea can enforce organization policy before delivery.
- Provider references: [Vault KV v2 API](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2), [Vault lease renewal and revocation](https://developer.hashicorp.com/vault/docs/concepts/lease), [Vault token metadata](https://developer.hashicorp.com/vault/api-docs/auth/token), [AWS GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html), [AWS session tags and CloudTrail](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_session-tags.html), and [AWS SDK for Go v2 configuration](https://docs.aws.amazon.com/sdk-for-go/v2/developer-guide/configure-gosdk.html).
