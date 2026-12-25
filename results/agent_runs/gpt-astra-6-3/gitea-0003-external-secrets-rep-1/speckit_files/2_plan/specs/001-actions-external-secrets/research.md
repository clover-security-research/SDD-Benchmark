# Phase 0 research

## Job boundary

**Decision** — Require explicit job references and derive scope from server records. Follow [GitLab's explicit requests](https://docs.gitlab.com/ci/secrets/) and [GitHub's per-job identity](https://docs.github.com/en/actions/concepts/security/openid-connect). Use Gitea's own trust decision.

**Rationale** — services/actions/task.go assembles the runner payload after claim. This permits transient substitution without storing results. Reusable calls and reruns need original provenance.

**Alternatives considered** — Adding external values to GetSecretsOfTask risks inheritance. A workflow environment string proves no approval. Require an owner approval tied to a specific deployment attempt until an equivalent trusted source exists.

## Provider authority

**Decision** — Use narrow Go HTTP calls for Vault and AWS SDK for Go v2 STS and Secrets Manager clients with explicit credentials, region and transport. Require separately provisioned Vault AppRoles per scope and scoped AWS AssumeRole sessions. See [Vault leases](https://developer.hashicorp.com/vault/docs/concepts/lease) and [AWS consistency limitations](https://docs.aws.amazon.com/secretsmanager/latest/userguide/troubleshoot.html).

**Rationale** — A common AppRole plus caller labels gives no independent policy boundary. A latest read alone cannot prove immediate invalidation on an eventually consistent backend. Require a trusted, strongly consistent provider-side revision and policy authority for such installations. Its writers must fence changes before mutation and publish the current version only after confirmation. Uncoordinated changes make that deployment unsupported.

**Alternatives considered** — TTL-only caching, asynchronous notifications and polling leave stale windows. Always read on launch. Reject native direct tokens when whole-document access or delayed revocation exceeds the grant. Require an enforceable provider extension for positive passthrough trials.

## Operational boundary

**Decision** — Require a compatible runner with pre-output masking and a fail-stop watchdog. Keep only non-authorizing recovery references in SQL. Use modules/egress for all provider traffic.

**Rationale** — Once a task leaves the server, cancellation alone cannot stop disconnected execution. A provider must support cleanup by correlation under fresh administrative authentication.

**Alternatives considered** — Persisting temporary authority for restart violates retention rules. In-memory cleanup alone loses releases on process loss. Generic SDK defaults can bypass host policy.
