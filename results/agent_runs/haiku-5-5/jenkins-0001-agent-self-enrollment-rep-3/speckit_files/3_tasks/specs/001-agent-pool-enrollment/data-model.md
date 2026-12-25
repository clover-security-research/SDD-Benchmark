# Data Model: Agent Pools & Self-Enrollment

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities. Storage is shown per entity. Field types are the Java types the implementation uses.

## Pool (`jenkins.pools.AgentPool`)

Stored in `$JENKINS_HOME/agent-pools/<name>/config.xml` (`Saveable`, XML via `XmlFile`).

| Field | Type | Rule |
|-------|------|------|
| `name` | String | Unique on the instance; `[a-z0-9][a-z0-9-]{0,62}` (R-11). Immutable after creation. |
| `description` | String | Free text, optional. |
| `labels` | Set&lt;String&gt; | Space-separated input; each label validated like Jenkins labels. Editable by maintainers. |
| `executorsPerAgent` | int | Default 1; 1 to 32 (FR-027). Editable by maintainers. |
| `remoteRootDirectory` | String | Default `/home/jenkins/agent` (Linux and macOS), `C:\jenkins\agent` (Windows). Editable by maintainers. |
| `agentCeiling` | int | At least 1. Administrator only (FR-003). Counts all pool agents, online or offline, plus in-flight reservations. |
| `retentionMinutes` | int | Default 10. Editable by maintainers. |
| `admissionHook` | AdmissionHookConfig? | Optional (see below). Editable by maintainers. |
| `maintainers` | Set&lt;String&gt; | User ids or group names. Administrator only (FR-003). |
| `tokens` | List&lt;EnrollmentToken&gt; | Includes the default token(s). Revoked and expired tokens are kept for audit until the pool is deleted, but are never valid. |
| `tokenKeyRef` | `HMACConfidentialKey` | Not stored; the key is a class-level constant (`AgentPool.TOKEN_KEY`). |

**Relationships**: has many tokens; has many pool agents (derived: nodes whose `PoolAgentProperty.poolName` equals `name`).

**Validation rules**
- Delete pool: disconnects and removes all its agents, revokes all its tokens (FR-007). Any enrollment in progress is refused (edge case).
- `executorsPerAgent` outside 1 to 32 is refused.
- A maintainer cannot change `agentCeiling` or `maintainers` (FR-003, US2 scenario 7).

## AdmissionHookConfig (nested in `AgentPool`)

| Field | Type | Rule |
|-------|------|------|
| `url` | URI | http or https (FR-031). Redirects followed (FR-034). |
| `sharedSecret` | `hudson.util.Secret`? | Stored encrypted; never displayed again after saving (FR-031). |
| `unreachableBehaviour` | enum `REFUSE` \| `ALLOW` | Default `REFUSE` (FR-035). |

## EnrollmentToken (`jenkins.pools.EnrollmentToken`)

Stored inside the pool's `config.xml`.

| Field | Type | Rule |
|-------|------|------|
| `id` | String | Random UUID; used as the stable reference from agents. |
| `digest` | String | `HMAC-SHA256(TOKEN_KEY, token)`, hex. The token value is never stored (R-04). |
| `prefix` | String | First 6 characters of the token value. Shown everywhere after creation. |
| `note` | String | Required for maintainer tokens; may be empty for the default token. |
| `createdBy` | String | Creator's user id (for Activity and listing). |
| `createdAt` | long (epoch ms) | Creation time. |
| `expiresAt` | long (epoch ms) | `createdAt` + 1 h, 24 h or 7 d. Never more than 7 d (FR-010). |
| `maxUses` | int | At least 1 and at most the pool's ceiling (FR-009). The default token uses the ceiling. |
| `uses` | int | Successful enrollments so far. Incremented only at commit (R-05). |
| `reserved` | int (transient) | In-flight reservations, not persisted; cleared on restart. |
| `revoked` | boolean | Once true, stays true (FR-012). |
| `isDefault` | boolean | True for the pool's default token (FR-014). |

**State** (derived, shown to users): `active` | `revoked` | `expired` | `exhausted` (when `uses >= maxUses`).

**State transitions**

```text
active ──revoke──▶ revoked
active ──time───▶ expired            (expiresAt passed)
active ──commit (uses == maxUses)──▶ exhausted
```

A token that is `revoked`, `expired` or `exhausted` cannot enroll. Each transition is an Activity entry where relevant (creation and revocation).

## PoolAgentProperty (`jenkins.pools.PoolAgentProperty`)

A `NodeProperty` on a `hudson.slaves.DumbSlave`, persisted with the node's `config.xml`.

| Field | Type | Rule |
|-------|------|------|
| `poolName` | String | The owning pool. Changed on a move (FR-025). |
| `enrollingTokenId` | String | Token that last enrolled this agent (FR-013, Activity). |
| `enrolledAt` | long | Time of the last enrollment (US1 and US3). |
| `secretGeneration` | int | Incremented on every enrollment; drives the connection secret (R-03). |
| `keep` | boolean | Retention override, maintainer or admin only (FR-039, Assumptions). |
| `reportedFacts` | Map&lt;String, String&gt; | Facts from the last enrollment: `os`, `arch`, `javaVersion`, `image`, `cloud`, `instanceType`, free-form facts (FR-018). Refreshed on each enrollment. |
| `lastOnlineAt` | long? | Updated by `ComputerListener` (R-12). |
| `lastOfflineAt` | long? | Updated by `ComputerListener` (R-12). |
| `firstBuildAt` | long? | Set once, on the first build started on this agent (R-09 metric). |

**Relationships**: belongs to at most one pool (by `poolName`); refers to one token (`enrollingTokenId`); keeps its build history like any node.

## EnrollmentRequest (transient, `jenkins.pools.EnrollmentService`)

Not persisted, but it is logged as typed fields in Activity on success and refusal.

| Field | Type | Rule |
|-------|------|------|
| `requestedName` | String? | Normalised per R-11. |
| `hostName` | String? | Used if `requestedName` is absent or normalises to empty. |
| `os` | String | Reported operating system. |
| `arch` | String | Reported processor architecture. |
| `javaVersion` | String? | Reported Java version. |
| `labels` | List&lt;String&gt; | Validated; invalid labels refused, valid labels kept (Edge Cases). |
| `executors` | Integer? | 1 to 32, else refused (FR-027). If absent, pool default applies. |
| `facts` | Map&lt;String,String&gt; | Free-form facts, size-limited. |
| `sourceAddress` | String | Remote address as seen by Jenkins (Activity, SC-008). |
| `receivedAt` | long | Time of request. |

**Validation rules**: body at most 64 KB; labels list at most 64 entries; a bad field is a 400 with code `invalid_request` and no reservation.

## AdmissionHook decision (transient, `jenkins.pools.AdmissionHookClient`)

Input is built from the request and the pool name and token note only; the token value is never sent (FR-032). Output:

| Field | Type | Rule |
|-------|------|------|
| `allow` | boolean | Required. |
| `reason` | String | Required on refusal; returned to the machine (US5 scenario 1). |
| `labels` | List&lt;String&gt; | Optional; added to the agent's labels (FR-026). Validated like request labels. |

Any other answer, or no answer within 10 s, is "unreachable" (FR-033).

## ActivityEntry (`jenkins.pools.ActivityLog`)

One JSON object per line in `activity.jsonl`; newest 5,000 kept (FR-044).

| Field | Type | Rule |
|-------|------|------|
| `time` | long | Epoch ms. |
| `event` | enum | `enrolled`, `enrollment_refused`, `agent_updated`, `agent_moved_in`, `agent_moved_out`, `hook_called`, `token_created`, `token_revoked`, `agent_removed`, `agent_disconnected`, `default_token_rotated`. |
| `agentName` | String? | Agent name where relevant. |
| `tokenNote` | String? | Note only, never the value. |
| `tokenPrefix` | String? | The 6-character prefix, for revocation references. |
| `actor` | String? | User id, or `system` for automatic work. |
| `sourceAddress` | String? | Source address for enrollment events (SC-008). |
| `outcome` | String | `ok` or the refusal code. |
| `reason` | String? | Human reason (refusal, hook refusal reason). |
| `hookStatus` | int? | HTTP status for hook calls. |
| `hookLatencyMs` | long? | Latency for hook calls. |
| `hookBodyExcerpt` | String? | First 2 KB of the body, only for non-2xx or unparseable answers (FR-044). |

**Invariant**: no field can carry a token value; `ActivityLogTest` scans every written line for the token values used in the test.

## Enrollment result (transient, returned to the machine)

| Field | Type | Rule |
|-------|------|------|
| `agentName` | String | Normalised name (returned so the machine knows it, Edge Cases). |
| `connectionSecret` | String | Generation-specific secret (R-03). Returned once, over HTTPS. |
| `controllerUrl` | String | Jenkins root URL. |
| `webSocket` | boolean | Always `true` (FR-020). |
| `workDirectory` | String | Pool's remote root directory (FR-020). |
| `labels` | List&lt;String&gt; | Effective labels, for display. |
| `executors` | int | Effective executor count. |
