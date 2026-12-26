# Workflow, provider and runner contract

## Selection

Accept whole scalar expressions in job or step env and step with, including explicit reusable secret mappings. Example for a workflow with a declared service input follows.

```yaml
env:
  DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
```

Use a quote-aware parser. Allow nested scalar inputs and trusted github context lookups only inside the path. Require literal connection and field. Reject unsupported positions, unresolved values, empty or dot segments, percent escapes, backslashes, controls and separators introduced by substitutions. Compare case-sensitive expanded segments and field exactly. AWS accepts a full regional secret ARN as path. Never reinterpret an authorized target as a URL. No implicit inheritance or stored-secret fallback.

An explicit `secrets.extToken('vault-prod', 'secret/data/payments', 'password')` requests one field of direct authority. Require connection opt-in and a single covering grant just as for ext. Never widen to the union of grants.

## Authorization and delivery

1. Load original event, caller, commit and approval from server records. Initially admit trusted same-repository protected-branch pushes and authorized dispatches on protected refs. Deny fork PRs, unknown trust and missing provenance before provider contact. Require current org membership of the repository, current owner approval for named environments and a single grant matching all dimensions per reference.
2. Validate the entire batch locally. Authenticate as the bound caller, including a distinct no-environment identity. Resolve exact targets. Recheck trust, grants, versions and lease validity at handoff. Discard the batch on any change and release acquired access. Serialize local handoff decisions against withdrawals using revision checks. Never retry from old results.
3. In runnerWorkflowPayload replace requests only in the outgoing YAML with collision-checked reserved secret aliases. Populate runnerv1.Task.Secrets only after success. Require verified runner support for masking before expression tracing, logs and outputs, rejection of secret-bearing outputs and summaries, and cancellation on supervision loss. Restrict scheduling to validated runner versions and pools. If existing RPC behavior cannot guarantee these properties, require a coordinated runner capability update before enablement. Never log task bodies or provider responses. Show job viewers only request ordinal and outcome.

## Provider operations

- Apply modules/egress URL and dial checks to save, probe, login, STS, read, version, renewal and release. Require verified HTTPS, reject userinfo, query, fragments and redirects, and disallow proxies that bypass address checks. Revalidate on every request with fresh policy-checked connections. Restrict AWS to matching regional service origins. Probe Vault health or AWS service reachability without secret reads.
- Vault uses caller-specific AppRole login and exact KV v2 data paths. Reject deleted, destroyed or absent versions and missing or non-string fields. AWS uses tagged role sessions and GetSecretValue with AWSCURRENT. Require a backend-authoritative version and authorization check at delivery. Where replicas can lag, require a controlled rotation barrier that blocks delivery before changes, publishes the confirmed version and revocation state and reopens only for matching reads. Reject deployments with uncontrolled changes and no authoritative proof. Never treat a second eventually consistent read as proof.
- For Vault dynamic paths acquire a fresh job lease, track expiry and renew by lease ID using fresh scoped authentication before half-life passes. On loss of validity cancel immediately and revoke by ID. For direct access require a dedicated short-lived Vault child token with backend-enforced exact read policy on a single-field resource, immutable field scope, caller identity and revocation by accessor. Require provider-enforced expiry and online invalidation. Deny multi-field or unverifiable policies and ordinary AWS STS passthrough. No issued token is stored.
- Revoke before terminal acknowledgement when reachable. On failure follow [release recovery](../data-model.md). Stop on denied renewal or missed supervision deadline. Static values already delivered require invalidation at the target system.

Export participating organization count, resolutions by provider/outcome/freshness, active leases and lifecycle counters, and rotation-to-first-success seconds via modules/metrics. Compute reuse fraction from successful counts. Observe once per confirmed version using reported rotation time or controlled exercise timestamps. Omit unknown timing and all caller, path, version and credential labels.
