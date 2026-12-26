# Phase 0 research

## Caller and workflow

**Decision** — Follow [GitHub job identity](https://docs.github.com/en/actions/concepts/security/openid-connect) for caller attribution and [GitLab explicit requests](https://docs.gitlab.com/ci/secrets/) for selection. Compile requests from YAML nodes before ordinary expression evaluation. Carry symbolic requests through reusable calls and bind them only at the consuming job.

**Rationale** — services/actions/reusable_workflow.go and rerun.go can change the executing workflow or actor. Preserve original caller and event separately. No approved environment was found on ActionRunJob. Require an owner approval bound to the concrete job and commit for named environments, invalidated on retry. Reject unknown origins.

**Alternatives considered** — Trusting workflow text, fork approval or the called repository would let authors choose their own authority.

## Provider identity and capabilities

**Decision** — Use [Vault AppRole](https://developer.hashicorp.com/vault/docs/auth/approle) bindings per repository and environment, including a distinct absent binding. Require distinct operator-provisioned roles with corresponding backend policies. Use AWS SDK for Go v2 STS AssumeRole with instance-managed source credentials, mandatory repository and environment session tags and task session name. Require IAM trust and resource policies conditioning access on these tags. Verify deployment with negative policy tests for each binding. Reject missing or unverifiable bindings.

**Rationale** — A common Vault login cannot establish independent caller policy. [AWS GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html) returns a whole secret. Select only the granted JSON field in memory. Use full ARNs and AWSCURRENT. Vault KV v2 uses the latest live version. Require authoritative reads and a deployment freshness fence where replication can lag, especially AWS. See the provider contract.

**Alternatives considered** — Logging caller names alone provides no enforcement. Generic STS sessions and multi-field Vault tokens cannot promise immediate individual revocation and field isolation. Deny these delegation modes. Use Vault HTTP with Go net/http and AWS service clients with explicit endpoints and transport. Avoid custom signing and SDK discovery of arbitrary destinations.

## Delivery and recovery

**Decision** — Use fresh reads for both adapters. Keep results only during task assembly. Require the runner to mask before output and to stop on lost lease supervision. Store encrypted non-bearer cleanup handles only.

**Rationale** — services/actions/task.go builds the response after claiming a task. Its normal error path can retry. A permanent denial needs explicit task failure. UpdateTask and UpdateLog accept persistent data. Verify runner behavior before enabling delivery.

**Alternatives considered** — A shared cache or TTL alone cannot demonstrate current validity. Memory-only cleanup loses revocation work on restart. Storing issued tokens for recovery violates FR-009.

## Integration choices

**Decision** — Extend modules/egress policy with a dedicated Actions backend policy following existing instance restrictions. Reuse XORM, modules/secret and Prometheus. Use owners as the initial authorized reviewer set.

**Rationale** — policy.NewDialContext checks the resolved destination at connection time. Existing organization guards and SECRET_KEY helpers cover management and storage.

**Alternatives considered** — Save-time DNS checks miss address changes. Shared repository secret routes broaden management rights. No separate reviewer permission is defined in the specification.
