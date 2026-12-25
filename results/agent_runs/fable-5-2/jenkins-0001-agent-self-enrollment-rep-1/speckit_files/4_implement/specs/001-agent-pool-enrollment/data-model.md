# Data Model: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All types live in `jenkins.agents.pools` (core). Persistence is under `$JENKINS_HOME/agent-pools/<pool>/`
(research R11). "Admin" = Overall/Administer; "maintainer" = listed on the pool (research R10).

## AgentPool (`config.xml`)

| Field | Type | Rules | Who may change |
|---|---|---|---|
| `name` | String | `[a-z][a-z0-9-]{0,63}`, unique, immutable (FR-004) | admin, at creation only |
| `description` | String | ≤ 1,000 chars | maintainer |
| `labels` | Set<String> | each a valid label (R7); every label must match `permittedLabels` (FR-006) | maintainer |
| `executorsPerAgent` | int | 1..`maxExecutorsPerAgent`, default 1 | maintainer |
| `maxExecutorsPerAgent` | int | 1..256, default 16 | maintainer |
| `remoteFs` | String | default `/home/jenkins/agent`; R7 character rules | maintainer |
| `remoteFsWindows` | String | default `C:\jenkins\agent`; used when the request's `os` is `windows` | maintainer |
| `retentionMinutes` | int | ≥ 1, default 10 | maintainer |
| `hook.url` | String, optional | `http`/`https`, no user-info, host in `permittedHookHosts` (FR-048, FR-049) | maintainer |
| `hook.secret` | `Secret`, optional | only when `hook.url` is `https`; write-only in the UI/API (FR-045) | maintainer |
| `hook.onUnreachable` | enum `REFUSE` \| `ALLOW` | default `REFUSE` | maintainer |
| `moveTargets` | Set<String> | names of existing pools other than itself; default empty (FR-033) | maintainer |
| `ceiling` | int | ≥ 1 | **admin only** (FR-005) |
| `maintainers` | Set<String> | user ids and group names; `anonymous` refused | **admin only** |
| `permittedLabels` | List<String> | exact labels, `prefix*`, or the single entry `*` (any label); default = the labels given at creation (FR-007) | **admin only** |
| `permittedHookHosts` | List<String> | `host` or `host:port`; default empty | **admin only** |

Invariants

- `labels ⊆ permitted(permittedLabels)` at all times. Narrowing `permittedLabels` so that a current pool
  label falls outside is refused until the label is removed in the same submission.
- Changing `labels` or `permittedLabels` recomputes the labels of every agent of the pool before the save
  returns (FR-008, SC-008).
- Changing `hook.url` clears `hook.secret` unless a new secret is submitted with it.
- Deleting a pool: mark deleted under the registry lock → all tokens unusable → every member node is
  disconnected and removed → directory deleted. Other pools' `moveTargets` entries naming it are removed.

## EnrollmentToken (`tokens.xml`)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | internal identifier; referenced by memberships and Activity |
| `hash` | String | SHA-256 hex of the value; the only stored form for non-default tokens (FR-014) |
| `prefix` | String | first 6 characters of the value |
| `note` | String | ≤ 200 chars |
| `creator` | String | user id, or `system` for automatic default tokens (FR-018) |
| `created`, `expires` | Instant | `expires − created ∈ {1h, 24h, 7d}`; never null (FR-012) |
| `maxUses` | Integer, nullable | 1..`ceiling` at creation; null only for default tokens (FR-017) |
| `uses` | int | successful enrollments (FR-041) |
| `revoked`, `revokedBy` | Instant, String; nullable | |
| `defaultToken` | boolean | |
| `retainedValue` | `Secret`, nullable | only on the **current** default token; erased when superseded (R6) |

Derived state: `REVOKED` if `revoked != null`; else `EXPIRED` if `now ≥ expires`; else `ACTIVE`.

Transient (not persisted): `pendingUses`, in-flight reservations (R5).

Transitions

```text
            create                       now ≥ expires
  (none) ──────────► ACTIVE ─────────────────────────────► EXPIRED ──(30 days)──► pruned
                        │  revoke                               
                        └───────────────────────────────────► REVOKED ──(30 days)──► pruned
```

Rules

- Accepted for enrollment only when `ACTIVE` and, if `maxUses != null`, `uses + pendingUses < maxUses`.
- Exactly one token per pool has `defaultToken && retainedValue != null`. Revoking it, or it coming within
  24 h of expiry, issues a replacement in the same locked section.
- `uses` only ever increases, by exactly 1, in the commit step of a successful enrollment.

## PoolMembership (`agents.xml`)

Authoritative record that a node is an agent of this pool (research R4). Key: `agentName`.

| Field | Type | Notes |
|---|---|---|
| `agentName` | String | normalised name (R7); equals the node's name |
| `secretSalt` | 128-bit random, hex | generated at creation and on move; input to the connection secret (R3) |
| `tokenId`, `tokenPrefix`, `tokenNote`, `tokenCreator` | | snapshot of the token of the **last** enrollment (FR-031, SC-006) |
| `firstEnrolled`, `lastEnrolled` | Instant | |
| `enrollments` | int | number of enrollments under this membership (duplicate-hostname diagnosis) |
| `reportedLabels`, `os`, `arch`, `hookLabels` | | raw inputs of the last enrollment, kept for recomputation |
| `java`, `hostname`, `facts` | | last reported values; `facts.image` feeds the Agents tab |
| `executors` | int | value applied to the node |
| `keep` | boolean | exempt from retention (FR-057) |
| `offlineSince` | Instant, nullable | maintained by a `ComputerListener` (R13) |
| `firstBuildAfterEnrollment` | Instant, nullable | for the enrollment-to-first-build metric |

Rules

- A name appears in at most one pool's memberships.
- Created, refreshed, moved or deleted only by: enrollment commit, pool agent removal (UI/CLI/retention/
  remove-by-token), pool deletion, and the consistency listener when the node itself is deleted or replaced
  outside the pool (FR-042).
- Pool agent count for the ceiling = number of memberships + pending new-name reservations.

## PoolAgent (node, `nodes/<name>/config.xml`)

`PoolAgent extends Slave`; computer `PoolAgentComputer extends SlaveComputer`.

| Property | Value |
|---|---|
| name | membership `agentName` |
| launcher | `JNLPLauncher`, `webSocket = true` |
| mode | `EXCLUSIVE` (FR-037) |
| retention strategy | `Always` (removal is done by pool maintenance, R13) |
| remote FS | pool `remoteFs` / `remoteFsWindows` |
| executors | membership `executors` |
| label string | `clamp(pool.labels ∪ reportedLabels ∪ {os, arch} ∪ hookLabels, pool.permittedLabels)` (FR-035) |
| description | "Agent of pool <name>" (generated) |

The node carries no membership data of its own. Configuration through the node's own pages, `config.xml`
POST and `update-node` is refused.

## Name classification (computed in the reserve and commit steps)

| Resolved name is… | Result |
|---|---|
| invalid after normalisation (from `name`) | 400 `invalid_request` |
| invalid after normalisation (from `hostname`) | fall back to `<pool>-<8 hex>` |
| free, and not a foreign label in use (R8) | **NEW**: needs a free slot under the ceiling |
| free, but a label in use that the pool may not offer | 409 `name_unavailable` |
| a member of this pool | **RETURNING**: no ceiling check (FR-026) |
| a member of pool A, and A lists this pool in `moveTargets` | **MOVE**: needs a free slot here; new `secretSalt` |
| a member of pool A otherwise | 409 `name_unavailable` |
| any other node, or a reserved name | 409 `name_unavailable` |

## EnrollmentRequest (transient, untrusted)

`name?`, `hostname?`, `os?`, `arch?`, `java?`, `labels?: string[]`, `executors?: int`,
`facts?: {string: string}`. Validation limits in research R7. Never persisted as received; validated values
are copied into the membership and the Activity entry.

## HookDecision (transient)

`ALLOW(labels)`, `DENY(reason)`, `UNREACHABLE(statusCode?, excerpt?)`; plus `latencyMillis`.

## ActivityEntry (`activity.jsonl`)

| Field | Notes |
|---|---|
| `time` | Instant |
| `type` | `ENROLLED`, `REFUSED`, `UNACCEPTED_TOKENS` (aggregate with `count`), `HOOK_CALL`, `HOOK_TEST`, `TOKEN_CREATED`, `TOKEN_ROTATED`, `TOKEN_REVOKED`, `AGENT_DISCONNECTED`, `AGENT_REMOVED`, `AGENT_KEEP_CHANGED`, `AGENT_MOVED_IN`, `AGENT_MOVED_OUT`, `SETTINGS_CHANGED`, `POOL_CREATED` |
| `actor` | user id, `system`, `retention`, or `enrollment` |
| `agent`, `tokenPrefix`, `tokenNote`, `tokenCreator` | when applicable |
| `reason` | refusal reason code, or hook reason text |
| `droppedLabels`, `facts` | on `ENROLLED` |
| `otherPool` | on moves |
| `changedSettings` | setting names only; never secret values |
| `sourceAddress` | **restricted** (maintainers/admins only) |
| `hookStatus`, `hookLatencyMillis` | on hook calls |
| `hookExcerpt` | ≤ 2 KiB, only for answers that are not a well-formed 200; **restricted** |

Rules: capped at the most recent 5,000 per pool; never contains a token value, the hook secret or an agent
secret (FR-019); all strings stored as data and rendered escaped (FR-047).

## PoolMetrics (in memory)

`enrollmentsPerMinute[60]`, `refusals{reason → count}`, hook latency (`count`, `mean`, `max`, `p95` of the
last 500), `agents`, `online`, `enrollmentToFirstBuildMillis` (last 100; median), `utilization[1440]`
(busy/total executors per minute).

## Visibility by caller (applies identically to pages and remote API)

| Data | No Overall/Read | Overall/Read | Maintainer | Admin |
|---|---|---|---|---|
| Pool list; name, description, labels, online/ceiling, utilization, metrics | – | ✔ | ✔ | ✔ |
| Agents tab data | – | ✔ | ✔ | ✔ |
| Bootstrap snippets | – | ✔ with `<ENROLLMENT_TOKEN>` placeholder | ✔ with default token | ✔ with default token |
| Activity entries | – | ✔ without `sourceAddress`, `hookExcerpt` | ✔ | ✔ |
| Tokens (any field) | – | – | ✔ (never a value, except creation response) | ✔ |
| Settings incl. hook URL, permitted lists, maintainers, move targets | – | – | ✔ (admin fields read-only) | ✔ |
| Hook shared secret | – | – | – (write-only) | – (write-only) |
