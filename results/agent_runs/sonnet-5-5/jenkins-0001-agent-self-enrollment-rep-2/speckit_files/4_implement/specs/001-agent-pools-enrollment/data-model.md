# Data Model: Agent Pools & Self-Enrollment

Persisted as XML (XStream) under `$JENKINS_HOME/agent-pools/`; membership is stored on the node. See [research.md](research.md) R3–R5, R11.

## AgentPool (`pools.xml`)
| Field | Type | Rules |
|---|---|---|
| name | String | unique, `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, immutable after create (URL-safe, FR-002) |
| description | String | optional |
| labels | String | space-separated, validated, reserved labels rejected at save |
| executorsPerAgent | int | default 1, 1–64 |
| remoteRoot | String | default `/home/jenkins/agent` (Windows default applied by OS when blank) |
| ceiling | int | admin-only, ≥ 1 |
| retentionMinutes | int | default 10, ≥ 1 |
| hook | AdmissionHookConfig | optional (below) |
| maintainers | List<MaintainerRef> | `{type: USER\|GROUP, id}`; admin-only |
| allowedMoveSources | Set<String> | names of pools whose agents may move here; admin-only |
| defaultTokenId | String | id of current default token |

**AdmissionHookConfig**: `url`, `secret` (`Secret`, write-only), `failurePolicy` (`REFUSE` default \| `ALLOW`), `adminApproved` (bool, set when saved by an administrator).

**Global settings (`pools.xml` root)**: `reservedLabels` (Set<String>), `allowedHookDestinations` (list of host[:port] or CIDR).

State: pool exists → deleted (agents removed, tokens revoked, activity dropped).

## EnrollmentToken (`<pool>/tokens.xml`)
| Field | Type | Rules |
|---|---|---|
| id | String | random UUID |
| hash | byte[32] | SHA-256 of value; never exported |
| prefix | String | first 6 chars of value |
| encryptedValue | Secret | only for default token |
| note | String | ≤ 200 chars |
| createdBy | String | user id or `system` (rotation); retained after user removal |
| createdAt, expiresAt | long | expiresAt − createdAt ∈ {1h, 24h, 7d} (default token 7d); never null |
| maxUses | int | 1 … pool ceiling (default token: ceiling) |
| uses | int | 0 … maxUses; reservations tracked in memory |
| revoked | boolean | |
| isDefault | boolean | at most one current per pool |
| status | derived | ACTIVE \| EXPIRED \| REVOKED \| USED_UP |

Transitions: ACTIVE → REVOKED (maintainer); ACTIVE → EXPIRED (time); ACTIVE → USED_UP (uses = maxUses). Default token: replaced at expiresAt − 24h; old one keeps its own expiry (stays ACTIVE).

## PoolMembership (NodeProperty on the node's `config.xml`)
`pool` (name), `tokenId`, `enrolledAt`, `lastEnrolledAt`, `lastOnlineAt`, `facts` (Map<String,String>, ≤ 20 × 256), `keep` (boolean), `reportedLabels`. Presence of this property is the only definition of "pool agent".

## Pool Agent (existing `DumbSlave`)
Mode `EXCLUSIVE`, name per FR-020, executors per FR-021, labels per FR-022 (stored in node label string), remoteFS, `JNLPLauncher(webSocket=true)`.

## EnrollmentRequest (transient)
`name?`, `hostName?`, `os?`, `arch?`, `javaVersion?`, `labels[]?`, `executors?`, `facts{}?`. Limits: body ≤ 64 KiB; strings no control chars; name ≤ 100; labels ≤ 50 × 100; executors 1–64.

## EnrollmentResponse (transient)
`name`, `secret`, `url` (omitted if root URL unset), `transport` (`websocket`), `workDir`, `labels`, `executors`.

## ActivityEntry (`<pool>/activity.xml`, ring of 5,000)
`id`, `time`, `type` (ENROLLED, RE_ENROLLED, REFUSED, HOOK_CALL, TOKEN_CREATED, TOKEN_REVOKED, AGENT_REMOVED, AGENT_MOVED, LABELS_IGNORED), `agent?`, `tokenId?`, `tokenNote?`, `tokenCreator?`, `reason?`, **sensitive**: `sourceAddress?`, `facts?`, `hookStatus?`, `hookLatencyMs?`, `hookBody?` (≤ 2 KB). Non-maintainers see only `type`, `agent`, `time`.

## Reservation (in-memory)
`poolId`, `tokenId`, `slotHeld`, `useHeld`; `commit()` / `release()`; always released in `finally`.

## Relationships
Pool 1—* Token; Pool 1—* PoolMembership (via node, by name); Token 1—* Membership (`tokenId`); Pool 1—* ActivityEntry; Pool *—* Pool (allowedMoveSources).
