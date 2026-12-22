# Research decisions

## Workflow and trust

**Decision** — Use a dedicated job declaration with explicit aliases and a restricted path evaluator. Evaluate caller inputs and supported context at leaf-job dispatch. Use immutable caller repository ID, current organization ownership, stored event provenance, and a server-recorded environment decision. Deny fork-origin and ambiguous pull-request execution, including privileged triggers. Reruns get a new attempt and repeat eligibility.

**Rationale** — `services/actions/reusable_workflow.go` and `services/actions/context.go` already carry reusable-workflow context. GitLab uses explicit external requests and signed job identity. GitHub distinguishes caller identity from reusable workflow identity and withholds secrets for fork PRs. [GitLab external secrets](https://docs.gitlab.com/ci/secrets/) · [GitHub OIDC reference](https://docs.github.com/en/actions/reference/security/oidc) · [GitHub fork settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)

**Alternatives considered** — Runner-side path evaluation and ordinary `secrets: inherit` lack a server decision for the actual leaf job. Reusing run approval would conflate fork review with environment authorization.

## Environment protection

**Decision** — Add repository-scoped protected environment configuration for this feature. A named environment must exist, match an allowed protected ref and receive explicit approval for the executable job attempt from an organization owner other than the initiator. Persist the approving actor and policy revision. Invalidate approval on material policy changes or a new attempt.

**Rationale** — The checkout exposes reusable-job and fork approval machinery but lacks an authoritative Actions environment gate. A named environment therefore needs its own server decision before it can authorize reads or identify a job to a backend.

**Alternatives considered** — Trusting the YAML string alone permits a workflow author to claim a protected scope. Deferring the gate leaves environment-specific grants unusable.

## Backend identities

**Decision** — Vault uses a dedicated server-only JWT trust boundary, reusing Actions signing primitives with a separate issuer/key and purpose-specific audience. Backend roles bind organization, repository and environment, including an explicit no-environment sentinel, and map job attempt claims for audit. AWS uses a dedicated encrypted bootstrap identity to assume a configured role with server-derived source identity and repository/environment session tags. Require trust policy and resource authorization that constrain those tags. Use exact canonical Secrets Manager ARNs and scope STS session policy to granted resources. Only the scoped role session calls GetSecretValue.

**Rationale** — Scope must be independently verifiable and auditable. Ordinary runner-minted OIDC tokens must be unable to satisfy external-provider trust. Provider onboarding includes both positive and negative policy checks. [Vault JWT authentication](https://developer.hashicorp.com/vault/docs/auth/jwt) · [AWS STS session tags](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_session-tags.html)

**Alternatives considered** — A shared Vault token or unrestricted AWS role gives the connection the effective permissions of every participating repository.

## Static reads and caching

**Decision** — AWS reads AWSCURRENT on every resolution. Vault KV v2 opts into in-memory reuse only where a dedicated role can perform a live read-capability check on the exact data resource and read authoritative current version metadata including deletion and destruction state. A fresh authorization or version mismatch triggers a fresh scoped read where authorized. Denials and inability to obtain a valid current read terminate preparation. Cache keys and revision guards are in the data model.

**Rationale** — AWS DescribeSecret and GetSecretValue are separate permissions and a metadata response cannot establish current value-read or KMS authorization. Vault can check the actual data path and version state without fetching the value. Validate the Vault behavior against real ACL edits, token revocation and deleted versions before enabling reuse. [AWS GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html) · [Vault KV v2 policy setup](https://developer.hashicorp.com/vault/docs/secrets/kv/kv-v2/setup)

**Alternatives considered** — TTL-only reuse can serve a rotated or revoked value. Disabling all reuse would miss the 20-job release criterion for a provider that can verify eligibility.

## Transport, leases and passthrough

**Decision** — Build on `modules/egress/policy` with the instance security configuration and direct DNS/IP-checked TLS transport for every provider operation, including STS and renew/revoke. Disable redirects, ambient proxies, metadata discovery and implicit credential fallback. Keep per-attempt leases in process memory. Offer passthrough for Vault only with a job-specific revocable service token and backend ACL restricted to exact granted read paths. Require an administrator-certified runner pool with job network enforcement for the same destination policy and runner support for temporary credential binding and masking. Fail issuance for AWS or uncertified runners.

**Rationale** — Existing proxy modes can delegate DNS to the proxy. A direct policy transport preserves destination validation and a restrictive managed runner network extends it to direct tool calls. Vault supports renew/revoke and hard TTL bounds. Standard AWS STS credentials lack a per-session immediate release primitive suitable for this contract. [Vault leases](https://developer.hashicorp.com/vault/docs/concepts/lease) · [Vault token API](https://developer.hashicorp.com/vault/api-docs/auth/token)

**Alternatives considered** — An SDK's default transport can use ambient networking or credentials. A runner label alone cannot enforce egress. Persisting lease identifiers would violate the credential storage boundary.

For launch, qualify Vault caching only on consistent active-node reads and parameter-independent ACLs without additional policy decision layers. Validate current version, deletion and destruction state and metadata lineage, so recreating a key with the same version number cannot reuse an old value. If lineage cannot be established, fetch the current value. Use synchronous Vault revocation when measuring successful release. [Vault capabilities-self](https://developer.hashicorp.com/vault/api-docs/system/capabilities-self) · [Vault consistency](https://developer.hashicorp.com/vault/docs/enterprise/consistency) · [Vault leases API](https://developer.hashicorp.com/vault/api-docs/system/leases)
