# Persistent state and invariants

Store controller-owned state beneath `$JENKINS_HOME/agent-pools/`. Use immutable IDs for references, UTC instants for persisted times and an injectable clock. Keep node XML in its ordinary location. Version snapshots and journal records together.

| Record | Fields and rules |
| --- | --- |
| Pool | UUID, unique stable lowercase slug matching `[a-z0-9][a-z0-9_-]{0,62}`, revision, active/deleting state, description, positive integer ceiling, typed user/group IDs, authorized exact labels and node-name patterns, approved inventory destinations, defaults, hook policy, current default token ID. Reserve route names such as api. Compare principals using realm ID strategies. |
| Defaults | Space-separated label atoms, positive integer executors (1), optional absolute remote root, nonnegative offline minutes (10, zero means immediate eligibility). Without override use `/home/jenkins/agent` or `C:\jenkins\agent` for Windows. |
| Token | UUID, pool ID, kind, random 256-bit opaque value represented by keyed digest and six-character prefix, note, issuer, original authorizer, issued/expires, successes, nullable limit, revoked time. Only current default also has a recoverable hudson.util.Secret. Never serialize secrets into public models. |
| Membership | Stable ID, unique Jenkins name, pool ID, revision, return-proof digest, latest token ID and note, enrolled time, peer IP, machine fields and facts, effective label atoms, executors, original root, Keep, offlineSince, first build time and last build reference. Match a persisted hidden node property containing the membership ID before mutation. |
| Grant | Source membership ID and revision, type (replacement or move), destination pool ID, approver, expiry, single-use nonce digest. Issue for one hour, invalidate on successful use, changed membership, withdrawn authority or deletion. |
| Event | Pool sequence, transaction ID, time, type, outcome/reason, actor, node, token ID/note/issuer, peer, bounded facts, other pool, hook status, duration and sanitized diagnostic. Keep newest 5,000 per pool, including denials and lifecycle changes. |
| Measurements | Per-pool minute buckets for 24 hours, successes, refusals by stable code, hook latency histogram, busy and online executor milliseconds, first-build delay histogram. Derive membership and online gauges from current records and computers. |

## Transitions

- Create pool and default together. Manual tokens accept 1h, 24h or 7d and limits 1 through current ceiling. Check expiry at or after expires, exhaustion at successes ≥ limit. Lowering the ceiling preserves issued limits. Rotate unlimited seven-day defaults at expiry minus 24h under pool lock, discard recoverable predecessor value and honor its digest until expiry or revocation. Immediate replacement on current revocation. Reconcile missed rotations on startup and before Bootstrap. Attribute initial issuance to creator, successors to Jenkins with original authorizer.
- Absent → enrolled offline → online → offline. Start offline clock at creation or actual disconnect. Clear on online, preserve through repeated offline notifications and offline refresh. Reconcile on restart using known timestamps, conservatively starting at startup for previously online nodes. Keep suppresses expiry while the clock continues. Removal releases capacity and tombstones the name.
- Verified offline refresh replaces reported fields and proof, retains node, root, history and same-pool Keep. Move atomically changes pool, token and attribution, clears Keep and applies destination policy. Count every member once, including offline and kept nodes. Reject a net addition at or over ceiling.
- Deleting fences enrollment, revokes all tokens and schedules durable, retryable disconnect and removal of every member. Finish deletion only after reconciliation. A recreated slug gets a new ID. Never apply delayed work to a different ID.
