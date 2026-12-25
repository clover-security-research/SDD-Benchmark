# Data Model: Agent Pools & Self-Enrollment

Storage is XML (XStream) under `$JENKINS_HOME/agent-pools/`, except `PoolMembership`, which lives in the node's own `config.xml`. Types below are logical. Field names follow the Java classes planned in `plan.md`.

## AgentPool  (`agent-pools/<name>.xml`)

| Field | Type | Rules |
|---|---|---|
| name | String | Immutable. Regex `[a-z0-9][a-z0-9-]{0,62}`. Unique. Not a reserved path word (`new`, `api`, `configure`, `enroll`, `create`, `delete`, `cli`, …). |
| description | String | Optional. |
| labels | String | Space-separated. Each valid per R7. Reserved labels need an allowance. |
| executorsPerAgent | int | Default 1. 1..executorCap. |
| executorCap | int | Default 8. Administrator-only. ≥ 1. |
| remoteRoot | String | Default `/home/jenkins/agent`. Windows default `C:\jenkins\agent`, chosen when the reported OS contains "windows". |
| ceiling | int | ≥ 0. Administrator-only. Counts all pool agents, online or offline. |
| retentionMinutes | int | Default 10. ≥ 1. |
| hook | AdmissionHook? | Optional. |
| maintainers | List<String> | User IDs and group names, in separate lists `maintainerUsers` and `maintainerGroups`. Administrator-only. |
| acceptedMoveSources | Set<String> | Pool names. Administrator-only. |
| allowedReservedLabels | Set<String> | Subset of the instance's reserved labels. Administrator-only. |
| tokens | List<EnrollmentToken> | Includes revoked and expired tokens until pruned (expired and fully used tokens are pruned 30 days after expiry). |
| createdAt, createdBy | | Audit. |

**Transient**: `reservedSlots`, in-flight name set, utilisation samples, agent-count cache.

**Lifecycle**: created (default token generated) → edited → deleted (agents removed, tokens dropped, file and activity file deleted).

## EnrollmentToken

| Field | Type | Rules |
|---|---|---|
| id | UUID | Internal reference (stored on agents). |
| hash | String | SHA-256 hex of the value. The only stored form, except the default token. |
| prefix | String | First 6 characters of the random part. |
| defaultTokenValue | Secret? | Only for the default token (FR-007). |
| note | String | ≤ 200 characters. |
| creatorId, creatorName | String | Name snapshot survives user deletion. |
| createdAt, expiresAt | Instant | `expiresAt - createdAt` ∈ {1 h, 24 h, 7 d}. Never null and never above 7 d. |
| maxUses | int | 1..pool ceiling at creation. For the default token: the ceiling at use time (a null means "ceiling only"). |
| uses | int | Committed uses. ≤ maxUses always. Transient `reservedUses`. |
| revoked, revokedAt, revokedBy | | A revoked token is never usable. |
| isDefault | boolean | At most 2 valid default tokens per pool. |

**State**: `valid` → `expired` (time) | `used-up` (uses = max) | `revoked` (maintainer or pool deletion). All are terminal. Only `valid` accepts enrollment.

## PoolMembership  (NodeProperty on the agent node)

| Field | Type | Notes |
|---|---|---|
| pool | String | Current pool. |
| tokenId | UUID | Token used for the latest enrollment. |
| tokenNote | String | Snapshot for the Agents tab. |
| enrolledAt | Instant | Latest (re-)enrollment. Basis for the never-connected grace. |
| facts | Map<String,String> | Reported facts (≤ 32 entries, values ≤ 256 characters). `image` is shown in the Agents tab. |
| reportedLabels | String | Applied labels from the last enrollment (for display). |
| keep | boolean | Exempt from retention. Set only by a maintainer. |

The node's `Node.Mode` is `EXCLUSIVE`, and its launcher is `JNLPLauncher(webSocket=true)`. The remote FS root is the pool's `remoteRoot`. The labels are the computed ones.

**Membership rule**: a node is a "pool agent" iff it has this property. The built-in node and manually created agents never have it. Enrollment never adds it to an existing node without it (409).

## EnrollmentRequest

`name?`, `hostname?`, `os?`, `arch?`, `java?`, `labels?` (space-separated string or array), `executors?` (int), `facts?` (map). Unknown fields are ignored. Limits are in `contracts/enrollment-api.md`.

## EnrollmentResult

`name`, `secret`, `url`, `webSocket` (always `true`), `workDir`. The secret is the node's `JnlpAgentReceiver` secret (`SlaveComputer.getJnlpMac`).

## AdmissionHook

`url` (http/https), `secret` (`Secret`, optional), `onUnreachable` (`REFUSE` default | `ALLOW`). The timeout is fixed at 10 s and the redirect limit is fixed at 3.

## ActivityEntry  (`agent-pools/<name>-activity.xml`, ring of 5,000)

| Field | Notes |
|---|---|
| time | Instant. |
| type | `ENROLLED`, `REENROLLED`, `MOVED`, `REFUSED`, `HOOK_CALL`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `AGENT_REMOVED`, `LABEL_OMITTED`, `EXECUTORS_CLAMPED`, `SETTINGS_CHANGED`. |
| summary | Public text visible to Read users (no addresses or facts). |
| detail | Map with `sourceAddress`, `facts`, `hookStatus`, `hookLatencyMs`, `hookBodyExcerpt` (≤ 2 KB), `tokenNote`, `tokenCreator`. Visible only to maintainers and administrators. |

Never stored: token values, hook shared secrets, `Authorization` headers.

## Global settings  (`AgentPoolsConfiguration`, in `$JENKINS_HOME`)

- `reservedLabels`: Set<String> (administrator-defined, instance-wide).
- `allowedHookDestinations`: List<String> of host names or CIDRs.
- `defaultExecutorCap`: int, default 8. It is copied into new pools.

## Relationships

```
AgentPool 1 ── * EnrollmentToken
AgentPool 1 ── * ActivityEntry
AgentPool 1 ── 0..1 AdmissionHook
AgentPool 1 ── * Node (via PoolMembership.pool)
EnrollmentToken 1 ── * Node (PoolMembership.tokenId)
AgentPool * ── * AgentPool (acceptedMoveSources)
```

## Validation summary
- Name normalisation (FR-014): replace characters outside `[A-Za-z0-9._-]` with `-`. Refuse an empty result or the built-in node name (`""`, `(master)`, `Built-In Node`).
- Executors: integer ≥ 1. The cap is applied by clamping.
- Labels: R7. Counts and lengths are capped.
- Token creation: expiry ∈ {1h, 24h, 7d}. maxUses ∈ [1, ceiling].
