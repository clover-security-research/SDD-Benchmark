# Job and provider contract

## Workflow surface

Use a whole job or step environment value, for example

```yaml
env:
  DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
```

Parse YAML scalar nodes and quoted arguments before ordinary expression handling. Accept exactly three quoted strings, plus optional fourth literal `'passthrough'` for an explicit tool request. Reject pins, arbitrary evaluation, embedded calls and unsupported locations. Substitute only whole path segments from scalar inputs, matrix fields or server-derived github.repository_owner and github.event_name once. Require nonempty ASCII letters, digits, underscore, dot or hyphen per segment and key, excluding dot and double dot. Reject percent escapes, backslashes, empty segments and nested expansion. Require canonical round-trip through provider serialization. Use Vault KV v2 mount/data/path or AWS exact secret name in the bound account and region. Reject partial ARN interpretation. Select one top-level string field.

## Startup exchange

1. Preserve immutable source evidence at ingestion. Walk the original event and every caller, including ParentJobID. Require trusted same-repo code at verified revisions, current owner matching original org and current attempt/task. Deny fork PRs including target events executing fork code, unknown source, unverified called code and stale approvals. Approval never upgrades origin. Bind deployment to server-approved repo, revision and environment. Where deployment verification is unavailable, reject environment claims. Never trust job variables for scope.
2. Require operator-enrolled isolated runners advertising external-secrets-v1. Replace references with collision-free secret slots only in runnerWorkflowPayload. Unsupported jobs fail terminally. Immediately before steps, the runner calls proposed Connect StartExternalSecrets with task ID, attempt ID and single-use challenge over TLS using assigned runner authentication. Verify assignment and running eligibility server-side. Accept no runner-selected paths. Disabled, stale or replayed requests fail before provider contact.
3. Validate the entire batch against live membership and one complete grant per reference before authentication. Require matching identity bindings even for all-repo grants. Authenticate as in [research](../research.md). Read latest Vault data and metadata or AWS AWSCURRENT with version ID. Reject missing, deleted, expired or uncertain results. Discard unrelated fields. Stage only requested values in memory.
4. Serialize final handoff with mutations across nodes using a single active coordinator per connection with fenced ownership. Acquire multiple connections in ID order. Recheck live scope, revisions, provider validity and versions under the delivery barrier. Abort on lost ownership or uncertainty. Return one non-cacheable slot map after recording the decision. Require runner acknowledgement before lifting the barrier, with bounded timeout and fail-closed cancellation. No partial response on resolution failure.
5. Install masks before evaluation and filter across log chunk boundaries before upload. Suppress sensitive outputs, summaries, artifacts containing runtime material and debug payloads. Reject unsafe runner output channels. Persist only filtered logs and safe reference labels. Return slot plus policy denied, invalid reference, unavailable or freshness unconfirmed. Map unauthorized and absent resources to the same denial. Discard provider bodies.

## Control plane

Require authenticated operator publisher operations BeginChange(resource ID, generation, reported time) and ConfirmCurrent(resource ID, generation, version, authorized state) on the coordination service. Restrict publisher identity per connection via mutual TLS. BeginChange drains handoffs and blocks new ones before upstream mutation, invalidates leases and stops affected jobs. ConfirmCurrent requires matching generation and authoritative evidence. Revoked resources stay blocked. Reject stale events and fail closed on coordination loss. Gitea never writes upstream secrets.

Request independent leases when supported. Renew at half remaining lifetime after full checks. Stop on denial, missed heartbeat, loss of coordination or failed renewal. Hook completion, failure, cancellation and runner loss into [cleanup](../data-model.md). Runner watchdog kills work on lost authorization. While disabled suppress all calls, stop jobs locally and require provider-side expiry or withdrawal of authority on control-channel loss. Drain before planned disablement.

Passthrough requires opt-in plus provider support for Issue, Check, Renew and Revoke scoped to one task, audience, exact path/key and generation. Require online validation on every use, isolated runner egress enforcing the same destination policy and immediate invalidation on disconnect. Return a masked short-lived field capability only. Deny native broad tokens. Test successful issuance with a conforming provider extension and denial without it.

Expose aggregate active organization count, resolution counters by outcome and reuse, active lease gauge, lifecycle counters and rotation-to-first-confirmed-delivery histogram through modules/metrics. Compute reuse fraction over successful deliveries. Record latency once per generation. No resource, actor or job labels.
