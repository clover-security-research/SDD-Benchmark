# Data Model: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-enrollment` | **Research**: [research.md](research.md)

Entities are taken from the spec's *Key Entities* section. Storage is described in research.md R1–R2.

## AgentPool

Persisted in `$JENKINS_HOME/agent-pools/<name>/config.xml`.

| Field | Type | Rules |
|---|---|---|
| `name` | string | Required. URL-safe: `[a-z0-9][a-z0-9-]{0,62}`. Unique. Immutable after creation. |
| `description` | string | Optional, max 1,000 characters. |
| `labels` | set of label atoms | Parsed from a space-separated string. Each label passes R13. May be empty. |
| `executorsPerAgent` | int | Default 1. Range 1–64 (R19). |
| `remoteDirectory` | string | Default `/home/jenkins/agent` (Linux) or `C:\jenkins\agent` (Windows), per A-18. Chosen by the enrolling agent's OS when not set. |
| `agentCeiling` | int | Required, ≥ 1. Admin-only to change (FR-003). |
| `retentionMinutes` | int | Default 10. Range 1–10,080 (one week). |
| `admissionHook` | `AdmissionHook` or null | See below. |
| `maintainers` | set of strings | Users and groups. Admin-only to change (FR-003). |
| `defaultTokenId` | UUID | The current default token. Always refers to a non-revoked token. |
| `tokens` | list of `EnrollmentToken` | Includes revoked and expired tokens until they are pruned by the retention rule below. |

**Validation**: name is immutable; ceiling may not be lowered below the number of current agents (FR-019 would otherwise be violated at once). Deleting a pool follows the sequence in the Pool deletion section below.

## AdmissionHook

Embedded in `AgentPool`.

| Field | Type | Rules |
|---|---|---|
| `url` | URL | HTTP or HTTPS, required when present. |
| `sharedSecret` | `hudson.util.Secret` | Optional. Write-only in the UI (FR-032): never displayed after save. |
| `refuseWhenUnreachable` | boolean | Default `true` (FR-036, A-12). |

## EnrollmentToken

Embedded in `AgentPool.tokens`.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Stable identifier. Used in the CLI and data interface. |
| `displayPrefix` | string | First 6 characters of the token value (FR-008). |
| `digest` | hex string | SHA-256 of the token value (R5). The value itself is never stored. |
| `note` | string | Optional, max 200 characters. Sent to the hook (A-10). |
| `creator` | string | User id of the creator, or `system` for the default token. |
| `createdAt` | instant | |
| `expiresAt` | instant | `createdAt` + 1h, 24h or 7d (FR-007). Always set (FR-009). |
| `maxUses` | int | 1 up to the pool's `agentCeiling` (FR-007). |
| `useCount` | int | Incremented per first enrollment or cross-pool move (A-6). Never exceeds `maxUses` (SC-007). |
| `revoked` | boolean | Set once; cannot be unset (FR-011). |
| `isDefault` | boolean | True for the pool's default token. |

**Lookup**: an in-memory index from `digest` to token, rebuilt when the pool loads.

**Pruning**: a token that is expired and has no remaining agents enrolled with it may be dropped from `tokens` after 30 days. It is always kept in the activity log.

## PoolAgentProperty

A `NodeProperty` on a `DumbSlave` (research.md R2).

| Field | Type | Rules |
|---|---|---|
| `poolName` | string | Name of the owning pool. |
| `tokenId` | UUID | Token that enrolled this agent (or last moved it). |
| `hostname` | string or null | Stored when the request supplies one. Used as machine identity (R17). |
| `sourceAddress` | string | Address of the last enrolling request. Used in R18. |
| `facts` | map of string to string | Free-form facts from the request, excluding secret-like keys (see contract). |
| `reportedLabels` | set of strings | Labels the machine reported, kept for the next refresh. |
| `hookLabels` | set of strings | Labels from the last admission hook answer. |
| `enrolledAt` | instant | Time of the last successful enrollment. |
| `offlineSince` | instant or null | Set on offline, cleared on online (R10). |
| `keep` | boolean | Default false. Exempts the agent from retention (FR-040). |
| `firstBuildAt` | instant or null | Used for the time-to-first-build metric (FR-047). |

**Derived**: the node's label string is the union of `labels`, `reportedLabels`, `hookLabels`, and the OS and architecture labels (FR-027).

## Agent identity and state

```text
            enroll (new name)                 offline
  (none) ───────────────────────▶ ENROLLED ─────────────▶ OFFLINE(since t)
                                    ▲  │                     │  ▲
           re-enroll (same machine) │  │ connect             │  │ connect
                                    └──┘                     │  │
                                       ◀─────────────────────┘  │
                                                                │
   OFFLINE(since t) and not keep and t + retention < now ───▶ REMOVED
   Maintainer remove / pool delete / token-scoped remove ───▶ REMOVED
   enroll with token of other pool (same name) ───▶ ENROLLED (pool moved, both logs written)
```

Rules:
- An `ENROLLED` or connected agent cannot be enrolled by another machine (FR-025).
- A `REMOVED` agent's name is free again.
- Moving between pools does not change the node's history, workspaces or statistics.

## ActivityEntry

Persisted in `activity.xml` for the pool. Capped at the last 5,000 entries (FR-045, A-19).

| Field | Type | Rules |
|---|---|---|
| `time` | instant | |
| `type` | enum | `ENROLLED`, `REFUSED`, `HOOK_CALL`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `AGENT_REMOVED`, `POOL_MOVE_IN`, `POOL_MOVE_OUT`, `DEFAULT_TOKEN_ROTATED`, `SETTINGS_CHANGED`. |
| `actor` | string | User id, `system`, or the enrolling agent name. |
| `agent` | string or null | |
| `tokenNote` | string or null | Note only, never the value (FR-046). |
| `sourceAddress` | string or null | |
| `reason` | enum or string | For `REFUSED`: `unauthorized`, `forbidden`, `conflict`, `service_unavailable`, `invalid_request`. |
| `details` | map of string to string | Hook status code and latency; for non-2xx or unparseable hook answers, `bodyPreview` holds the first 2 KB. |

**Redaction**: The write path rejects any value that equals a token value or a connection secret held in memory. This is defence in depth on top of not having those values in the input at all (SC-008).

## EnrollmentRequest (transient, not persisted)

Body of `POST /agent-enroll/{pool}` (contract: [contracts/enrollment-endpoint.md](contracts/enrollment-endpoint.md)).

| Field | Rules |
|---|---|
| `name` | Optional. Normalised per FR-021. |
| `hostname` | Optional. Normalised the same way when used as a name. |
| `os`, `arch`, `javaVersion` | Strings. Used as labels for OS and architecture (FR-027). |
| `labels` | Optional list. Each passes R13 or the request is refused (FR-028). |
| `executors` | Optional integer, 1–64 (R19). |
| `facts` | Optional object. Free-form, string values only. |

## EnrollmentResult (transient)

| Field | Meaning |
|---|---|
| `agentName` | Final node name. |
| `secret` | Connection secret, returned only to the enrolling machine (FR-022). |
| `jenkinsUrl` | Root URL from the instance configuration (FR-055). |
| `webSocket` | `true` (R4). |
| `workDir` | Remote working directory. |
| `outcome` | `CREATED`, `RETURNED`, or `MOVED`. |

## AdmissionDecision (transient)

| Field | Meaning |
|---|---|
| `allow` | Boolean from the hook. |
| `reason` | Optional string, returned to the caller on deny. |
| `labels` | Optional list, validated per R13 before use. |
| `source` | `HOOK`, `NO_HOOK`, or `UNREACHABLE_ALLOWED`. |

## Pool deletion sequence

1. Set the pool to `deleting`, so no new enrollment starts (FR-006).
2. Revoke all tokens and record `TOKEN_REVOKED` for each.
3. Interrupt running builds on the pool's agents.
4. Disconnect and remove each agent.
5. Delete the pool directory and remove the pool from the index.
