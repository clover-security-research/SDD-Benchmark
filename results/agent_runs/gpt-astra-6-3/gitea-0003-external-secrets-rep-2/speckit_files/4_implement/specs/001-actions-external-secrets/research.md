# Research and decisions

## Trust and timing

**Decision** Follow [GitHub job identity](https://docs.github.com/en/actions/concepts/security/openid-connect) for repository and environment binding and [GitLab external secrets](https://docs.gitlab.com/ci/secrets/) for explicit job selection. Require an instance-approved runner with a new authenticated start exchange, output filtering and cancellation watchdog.

**Rationale** In services/actions/task.go, PickTask claims work before buildRunnerTask constructs runnerWorkflowPayload. Dispatch can precede execution. Rewrite only the outbound copy to private slots. Resolve just before execution outside the claim transaction. Preserve original event trust through reusable calls and reruns.

**Alternatives considered** Fetching during queueing risks stale delivery. Ordinary task assembly errors can requeue work. Unsupported runners and invalid requests need a terminal job result.

## Provider identity

**Decision** Require operator-provisioned scope mappings. For [Vault AppRole](https://developer.hashicorp.com/vault/api-docs/auth/approle), use separate role IDs and encrypted secret IDs per repository and verified environment, with distinct policies and auditable role names. For [AWS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html), use instance workload credentials restricted to assuming configured roles, distinct role ARNs per scope, constrained trust policies, source identity and task session names. Use AWS SDK for Go v2 STS and Secrets Manager clients with explicit region, endpoint and credential source. Use Go HTTP for the small Vault API surface.

**Rationale** Both systems can authorize the scoped principal independently. Require operator verification of role policies and audit attribution before enrollment. Neither a caller-supplied label nor a shared read principal establishes isolation.

**Alternatives considered** Direct STS credentials and ordinary Vault KV tokens can expose entire records and cannot generally guarantee immediate field-level termination. Keep them server-side. Offer direct access only via a compatible provider extension as defined in [runtime](contracts/runtime.md). Native static reads remain available without delegation.

## Freshness and lifecycle

**Decision** Fetch on each delivery with no positive cache. Require authoritative current reads, or a provider-side version and revocation fence for eventually consistent stores. For AWS require a coordinated rotation publisher that blocks deliveries before changes, confirms the new AWSCURRENT version and unblocks only after authorization converges. Reject unmanaged or uncertain transitions. Apply the same barrier to revocations.

**Rationale** A TTL or repeated metadata query alone cannot prove immediate invalidation. Require participating operators to serialize mutations with delivery through the fence. Measure from the publisher's report.

**Alternatives considered** Polling alone leaves a race. Persistent lease tokens violate the storage boundary. Require non-bearer revocation handles usable with independent control authority for durable cleanup.
