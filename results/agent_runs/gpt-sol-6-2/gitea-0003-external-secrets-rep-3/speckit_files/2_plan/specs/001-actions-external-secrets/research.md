# Research — Actions external secrets

## Workflow and trusted identity

**Decision** — Declare requests on executable jobs. Evaluate only the path against existing server-side job-start contexts. Use immutable executing repository ID and a server-verified environment ID for provider identity. Reusable workflows retain caller authorization and original trigger provenance on rerun. Add repository environment records and attempt-bound approval to the existing blocked-job flow. Require approval for named environments used by this feature, and deny unresolved names.

**Rationale** — Gitea parses single jobs in `modules/actions/jobparser`, expands reusable jobs in `services/actions/reusable_workflow.go`, and already tracks fork provenance. The checkout accepts an environment field but has no verified deployment-environment approval facility. GitLab demonstrates explicit provider references and bound claims. GitHub distinguishes caller repository and environment identity from reusable workflow identity. [GitLab Vault integration](https://docs.gitlab.com/ci/secrets/hashicorp_vault/) · [GitHub OIDC claims](https://docs.github.com/en/actions/reference/security/oidc)

**Alternatives considered** — Reuse a YAML environment string as identity, use the called workflow's repository, or extend the stored-secret namespace. These would undermine authorization or source selection.

## Provider capabilities and freshness

**Decision** — Use Vault JWT auth with claim-bound exact-scope policies, KV v2 latest reads, and supported dynamic engines. Use revocable service tokens for Vault passthrough. For AWS use SDK v2 with explicit regional Secrets Manager and STS endpoints, identity-tagged AssumeRole sessions and per-read exact-ARN session policy. Require IAM trust, backend IAM conditions on verified repository and environment tags, and scoped KMS permission for customer-managed keys. AWS supports static reads in this pilot.

**Rationale** — Vault service tokens and native leases support renewal and release. Vault roles and policies must bind subject, audience and paths, and passthrough requires a provisioned role attested to be read-only and no broader than the requested set. AWS can authorize and audit scoped sessions, but generic STS credentials lack reliable per-job release and have a 15-minute minimum. [Vault JWT auth](https://developer.hashicorp.com/vault/docs/auth/jwt) · [Vault leases](https://developer.hashicorp.com/vault/docs/concepts/lease) · [AWS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html) · [AWS session controls](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_control-access.html)

**Alternatives considered** — A connection-wide reader bypasses acting-identity enforcement. AWS passthrough is denied. Skip caching and read the latest provider-authorized version on every resolution. AWS documents eventual consistency. Pilot exercises measure effective change at the configured regional provider, and AWS deployments needing guaranteed freshness from the instant a rotation write commits require an authoritative version/revocation signal before being eligible for that guarantee. Provider ambiguity or an unverifiable response fails closed. [AWS GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html) · [AWS consistency guidance](https://docs.aws.amazon.com/secretsmanager/latest/userguide/troubleshoot.html)

## Transport and execution lifetime

**Decision** — Reuse strict `modules/egress` host/DNS/dial checks with the instance security rules and an explicit secret-backend allowlist. Use direct HTTPS, reject redirects, and route all provider calls through this client. Gate external jobs on an upgraded runner that masks before steps and enforces a local stop deadline. Keep values in memory and persist encrypted cleanup handles with bounded expiry.

**Rationale** — Existing egress policy provides dial protection. An explicit request check covers pooled connections and revised rules. Runner-side expiry enforcement is necessary when the server or control channel is unavailable. Existing task status and capability negotiation are integration points.

**Alternatives considered** — Ambient SDK credential discovery can introduce unchecked destinations. Cron alone cannot enforce a lease deadline. Memory-only handles lose early release and retry after a server restart.
