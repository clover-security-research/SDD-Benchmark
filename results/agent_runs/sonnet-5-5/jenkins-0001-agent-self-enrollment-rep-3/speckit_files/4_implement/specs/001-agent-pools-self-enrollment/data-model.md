# Data Model: Agent Pools & Self-Enrollment

Persisted with `XmlFile`/XStream under `$JENKINS_HOME`. Types are in `jenkins.agents.pools`.

## AgentPool
| Field | Type | Rules |
|---|---|---|
| name | String | URL-safe (`[A-Za-z0-9._-]+`), unique, immutable, not blank |
| description | String | optional |
| labels | String | space-separated; each valid; none protected for maintainer edits |
| executorsPerAgent | int | 1..256, default 1 |
| remoteRoot | String | default `/home/jenkins/agent`; Windows default `C:\jenkins\agent` |
| ceiling | int | ≥ 1, administrator-only |
| retentionMinutes | int | ≥ 1, default 10 |
| hookUrl | String | optional http(s) URL; destination guard applies |
| hookSecret | Secret | optional; never rendered |
| hookOnUnreachable | enum REFUSE (default) / ALLOW | |
| maintainers | List<Maintainer> | `{id, isGroup}`; administrator-only |
| tokens | List<EnrollmentToken> | |
| defaultTokenId | String | exactly one current default |

Relationships: owns many tokens; has many pool agents (nodes with `PoolAgentProperty` of this pool); owns one ActivityLog.

## EnrollmentToken
| Field | Type | Rules |
|---|---|---|
| id | String | random id, stable reference |
| hash | String | SHA-256 of the value |
| prefix | String | first 6 characters |
| encryptedValue | Secret | only for the default token |
| note | String | optional |
| creator | String | user id, or `system` for defaults |
| created, expires | long | expires − created ≤ 7 days; always set |
| maxUses | int | 1..pool ceiling (default token: ceiling) |
| uses | int | ≤ maxUses; pending reservations counted during enrollment |
| revoked | boolean | |

State: `active → (expired | revoked | exhausted)`; no transition back. Default token rotates 1 day before expiry (a new default is created, the old one is kept until it expires).

## PoolAgentProperty (NodeProperty on a DumbSlave)
`pool`, `tokenId`, `enrolledAt`, `facts` (bounded map), `keep` (boolean). Node usage mode is `EXCLUSIVE` (FR-005). The presence of this property is what defines a "pool agent"; other nodes are never modified (FR-016).

## ActivityEntry
`time`, `type` (ENROLLED, REFUSED, HOOK_CALL, TOKEN_CREATED, TOKEN_REVOKED, AGENT_REMOVED, POOL_MOVE, LABEL_DROPPED), `agent`, `tokenNote`, `tokenCreator`, `sourceIp`, `facts`, `reason`, `hookStatus`, `hookLatencyMs`, `hookBody` (≤ 2 KB), `count` (aggregated refusals). Ring of the last 5,000 per pool, persisted.

## Enrollment Request / Response
Request: `name?, hostname?, os?, arch?, java?, labels? (string or array), executors?, facts? (object, size-bounded)`. Response: `name, secret, url, webSocket, workDir`. Field-level detail is in [contracts/enrollment-api.md](contracts/enrollment-api.md).

## Enrollment flow state (in memory)
`Reservation {pool, tokenId, resolvedName, returning}` held between reserve and commit (research R4); released on failure or completion.
