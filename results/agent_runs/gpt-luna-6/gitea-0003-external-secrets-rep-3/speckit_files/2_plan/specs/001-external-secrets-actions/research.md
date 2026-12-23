# Research: External Secrets for Actions

## Provider identity and authorization

**Decision**: Use Gitea's Actions OIDC signing key and job claims to mint an internal short-lived token for the active job and provider audience only after Gitea authorizes the connection/repository/environment. Add an environment claim. Vault authenticates the JWT through a configured JWT role; AWS uses `AssumeRoleWithWebIdentity`, with repository/environment session tags. Provider-side role policies bind access to those claims/tags. Keep the internal token out of the runner payload and leave the public `id-token` permission contract unchanged. Configure the AWS SDK with an explicit web-identity credential provider and no ambient credential-chain fallback. Do not store reusable backend credentials or use a shared unscoped identity.

**Rationale**: `services/actions/oidc.go` already issues signed, short-lived job identity tokens with repository, run, workflow, and ref claims; `services/actions/task.go` already has the active job context when composing the runner payload. Vault JWT roles support audience and bound-claim matching, and AWS STS supports temporary credentials from a web identity token. This lets each provider authorize and audit the requesting job identity. Disabling ambient AWS credentials prevents a server's instance role from silently replacing the requested repository-scoped identity.

**Alternatives considered**: A stored Vault token or AWS access key would be reusable and would obscure which repository/environment made the request, conflicting with FR-004 and FR-009. Letting each workflow use its own OIDC token would make Gitea-side resolution and policy checks harder to enforce consistently and would expose backend authentication details to workflow code.

Sources: [Gitea Actions OIDC implementation](../../services/actions/oidc.go), [Vault JWT/OIDC authentication](https://developer.hashicorp.com/vault/docs/auth/jwt), [Vault JWT API and bound claims](https://developer.hashicorp.com/vault/api-docs/auth/jwt), [AWS STS AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html).

## Provider request and lease behavior

**Decision**: Implement a Vault adapter over its HTTP API and an AWS adapter using the AWS SDK for Go v2. Treat each provider response as a single requested value: select the declared key and reject missing or non-scalar values. Track renewable Vault leases returned by dynamic secret engines; AWS Secrets Manager value reads use rotation-aware cache TTL and do not create a lease. AWS passthrough uses expiring STS credentials.

**Rationale**: The providers expose different authentication, value, and lease models. A small internal adapter interface keeps workflow parsing and authorization independent of those differences. Vault's API returns lease metadata separately from the secret data, while AWS Secrets Manager returns a value/version and uses STS for temporary federated credentials.

**Alternatives considered**: A single provider-neutral HTTP implementation would require hand-implementing AWS signing, retries, and token exchange. Treating every provider read as a renewable lease would misrepresent AWS Secrets Manager behavior. Supporting arbitrary response fields or whole documents increases accidental over-fetching and masking risk; the feature asks for a key.

Sources: [Vault KV v2 API](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2), [AWS Secrets Manager GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html), [AWS STS AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html).

## Workflow interface and job boundary

**Decision**: Add a Gitea-specific, job-level `external-secrets` mapping with an Actions secret alias, connection name, provider path, key, and optional `mode: passthrough`. Expand only supported `github` and `inputs` expressions in the path on the server. Parse and validate declarations with `modules/actions/jobparser`, then resolve after the task is claimed and immediately before `Task.Secrets` is assembled.

**Rationale**: Existing `models/secret.GetSecretsOfTask` and `services/actions/task.go:buildRunnerTask` form the boundary where ordinary Actions secrets are assembled for the runner. Extending the existing Actions secret map preserves job scoping and the existing runner's masking behavior. A distinct Gitea key avoids overloading the existing `secrets:` syntax for reusable workflows.

**Alternatives considered**: Resolving during workflow parsing would perform provider reads before job identity and final policy context are available. Reusing top-level `secrets:` conflicts with reusable-workflow call semantics. Fetching all values for a connection or path would violate least-requested-value behavior.

## Product prior art

**Decision**: Use explicit per-job declarations, organization-level connection management, and short-lived provider identity; keep masking as a last line of defense.

**Rationale**: GitLab's job `secrets:` feature resolves only values explicitly requested by the job and supports Vault and AWS. Its documentation also describes values as masked in job logs, while warning that masking is not a security boundary. GitHub's Actions documentation provides repository/organization/environment secret scopes and denies ordinary secrets to fork pull-request workflows; its OIDC support documents short-lived cloud credentials. These patterns match the spec's explicit request and fork isolation requirements.

**Alternatives considered**: Requiring users to copy values into Gitea's existing stored-secret collection defeats the external source-of-truth requirement. Giving every workflow a provider token duplicates provider integration logic and weakens central policy enforcement.

Sources: [GitLab external secrets](https://docs.gitlab.com/ci/secrets/), [GitLab Vault secrets](https://docs.gitlab.com/ci/secrets/hashicorp_vault/), [GitLab AWS Secrets Manager](https://docs.gitlab.com/ci/secrets/aws_secrets_manager/), [GitHub Actions secrets](https://docs.github.com/en/actions/concepts/security/secrets), [GitHub Actions OIDC](https://docs.github.com/en/actions/concepts/security/openid-connect), [GitHub fork workflow restrictions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).

## Cache and invalidation

**Decision**: Use a bounded in-process cache with a 60-second TTL and key entries by connection ID/generation, normalized provider path, and key. Re-check organization, repository, environment, fork-job, and feature-enable authorization before every cache lookup. Increment the connection generation on connection/policy changes and on any known backend invalidation; cache entries with an old generation cannot be reused. If the provider does not notify Gitea of rotation, expiry is the maximum stale-value interval.

**Rationale**: Values stay out of persistent/shared cache storage. A SQL generation value lets separate Gitea processes notice an invalidation without persisting a value or coordinating a process-local cache eviction. The 60-second default matches FR-017 and the assumptions.

**Alternatives considered**: A process-local cache without generation checks cannot promptly invalidate entries across multiple Gitea processes. Persisting plaintext values in SQL/Redis creates another secret store and increases exposure. Skipping the cache contradicts the required cache behavior.

## Egress, endpoint checks, and health schedule

**Decision**: Create provider clients with `modules/egress.NewSecurityPolicy("actions-external-secrets")` and its HTTP transport. Revalidate redirect targets or disable redirects. Require HTTPS for every provider endpoint, including private/local endpoints, because provider tokens travel in these requests. Run a reachability check on save/test and every five minutes. Store only a safe status category and timestamp; do not present endpoint reachability as proof of a successful secret read.

**Rationale**: `modules/egress` enforces the instance `[security] EGRESS_MODE`, host list, proxy, and dial-time IP checks. The feature spec requires instance outbound policy to govern every provider request. Health checks without a job identity cannot prove that a repository/environment role is authorized for every path.

**Alternatives considered**: Using `http.DefaultClient` bypasses Gitea's egress policy. Persisting raw provider error bodies risks recording secrets or credentials. Calling Vault/AWS with an organization-wide credential to test permission would violate job identity requirements.

Sources: [Gitea egress policy](../../modules/egress/policies.go), [Gitea policy transport](../../modules/egress/policy/policy.go).

## Persistence, audit, and UI integration

**Decision**: Add dedicated XORM records for connections, normalized grants, job resolution references, and live leases. Protect any Vault token and lease identifier retained for renewal/release with authenticated encryption using the configured Gitea secret key; do not reuse the existing legacy CFB-based helper for new credential storage. Never store resolved values or reusable provider credentials. Use `services/audit` for connection/policy changes and per-resolution outcomes. Add an owner-only organization settings page/API using existing Actions settings patterns; render the job reference summary from server-owned resolution records.

**Rationale**: Existing stored Actions secrets are encrypted in `models/secret`, but connection metadata and job references have different lifecycles and should not be mixed into that secret collection. Existing audit and job-summary views already provide user-facing review surfaces. Lease records need to survive process restarts so active Vault leases can still be renewed or released.

**Alternatives considered**: Storing connection records in `models/secret` would mix backend configuration with workflow values and make policy/status modeling awkward. Using only runner-uploaded Markdown for job references would let runner content define the supposedly Gitea-managed record. Storing leases only in memory can orphan provider leases after a process restart.

## Resolved planning unknowns

- Initial providers: Vault and AWS Secrets Manager only, per spec.
- Authentication: OIDC/JWT federation scoped to the active job; no reusable connection secret in the initial release.
- Workflow syntax: Gitea-specific job `external-secrets:` map, documented in the contract.
- Default cache: 60 seconds; five-minute reachability check schedule.
- Secret visibility: aliases are added to the task's Actions secrets map only after authorization; fork pull requests are denied before any backend operation.
- Fork behavior: reject external secret declarations for every fork pull-request job, including `pull_request_target`, regardless of the broader stored-secret behavior of that event type.
- Connection test: endpoint reachability only; actual role/path permission is exercised and denied at job resolution time.
- Provider transport: HTTPS endpoints only, through Gitea's egress-policy transport.
- Health schedule: check each active connection every five minutes.
- Passthrough: provider-specific short-lived credentials, exposed only to an authorized non-fork job and scoped by the configured provider role policy.
- Backend invalidation: generation changes invalidate cache immediately; providers without a notification leave the TTL as the maximum staleness interval.
