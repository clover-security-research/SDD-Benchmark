# Data Model: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-enrollment` | **Date**: 2026-12-25

Entities come from the spec's *Key Entities*; fields, rules and storage follow [research.md](./research.md).
"Admin" means a user with Administer; "maintainer" means a maintainer of that pool or an admin.

## Storage layout

```text
$JENKINS_HOME/agent-pools/<pool>/
├── config.xml      # AgentPool settings
├── state.xml       # tokens + member registry
├── activity.log    # one JSON object per line, newest last
└── stats.xml       # hourly counters (7 days)
```

Node configuration stays where core keeps it (`$JENKINS_HOME/nodes/<agent>/config.xml`) and carries a display
copy of the membership.

---

## AgentPool (settings — `config.xml`)

| Field | Type | Set by | Rules |
|---|---|---|---|
| `name` | string | admin, at creation only | `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`; unique (case-insensitive); immutable (FR-003) |
| `description` | string | maintainer | plain text, ≤ 1,000 chars |
| `labels` | set of label names | maintainer | each well-formed and within `permittedLabels` (FR-006) |
| `executorsPerAgent` | int | maintainer | ≥ 1; default 1; ≤ `maxExecutorsPerAgent` |
| `maxExecutorsPerAgent` | int | maintainer | ≥ `executorsPerAgent`; default = `executorsPerAgent` |
| `remoteRoot` | string | maintainer | empty = default by reported OS (FR-032) |
| `retentionMinutes` | int | maintainer | ≥ 1; default 10 |
| `hook.url` | string, optional | maintainer | absolute `http`/`https`, no user-info, origin within `permittedHookDestinations` (FR-041) |
| `hook.secret` | `Secret`, optional | maintainer | write-only; rejected if `hook.url` is not `https` (FR-043) |
| `hook.onUnreachable` | `REFUSE` \| `ALLOW` | maintainer | default `REFUSE` |
| `allowedMoveTargets` | set of pool names | maintainer | existing pools other than itself; default empty |
| `ceiling` | int | **admin** | ≥ 1 |
| `maintainerUsers` | set of user ids | **admin** | |
| `maintainerGroups` | set of group names | **admin** | |
| `permittedLabels` | list of patterns | **admin** | each a well-formed label, optionally ending in `*`; bare `*` rejected |
| `permittedHookDestinations` | list of origins | **admin** | `scheme://host[:port]`, scheme `http`/`https`, no wildcards |

Rules across fields:

- A save by a non-admin that differs in any **admin** field is rejected as a whole (FR-004); the admin fields
  are not merely ignored.
- Narrowing `permittedLabels` so that current `labels` fall outside it is rejected with the offending labels
  named; narrowing `permittedHookDestinations` below the saved `hook.url` is allowed and the hook then fails
  closed until fixed (checked before every call).
- Every settings save appends a `SETTINGS_CHANGED` Activity entry naming the user and the changed field names
  (never secret values).

Lifecycle: *created* (admin; default token issued) → *active* → *deleted* (admin, confirmed; members
disconnected and removed, tokens discarded, directory removed).

## EnrollmentToken (`state.xml`)

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | internal reference; never the secret |
| `prefix` | string(6) | first 6 characters of the value; display and CLI matching only |
| `hash` | hex SHA-256 | of the full 48-character value; the value itself is not stored |
| `note` | string | plain text, ≤ 200 chars |
| `createdBy` | user id | creator (FR-018) |
| `rotatedAutomatically` | boolean | true for default tokens issued by rotation |
| `createdAt` / `expiresAt` | instant | `expiresAt − createdAt` ∈ {1 h, 24 h, 7 d}; default 24 h (FR-011, FR-012) |
| `maxUses` | int, optional | 1 … pool `ceiling` at creation; absent only for default tokens |
| `uses` | int | incremented only by a committed enrollment |
| `reserved` | int, transient | in-flight reservations; not persisted |
| `revokedAt` / `revokedBy` | instant / user id, optional | |
| `defaultToken` | boolean | at most one current default per pool |
| `value` | `Secret`, optional | present **only** while this is the pool's current default token (FR-014) |

Derived status: `ACTIVE`, `EXHAUSTED` (`uses ≥ maxUses`), `EXPIRED`, `REVOKED`.
Usable ⇔ not revoked ∧ now < `expiresAt` ∧ (`maxUses` absent ∨ `uses + reserved < maxUses`).

Transitions:

```text
ACTIVE ──use──▶ ACTIVE … ──last use──▶ EXHAUSTED
ACTIVE ──time──▶ EXPIRED
ACTIVE/EXHAUSTED ──revoke──▶ REVOKED          (members stay connected)
default ACTIVE ──(1 day before expiry)──▶ replaced as default; keeps working until EXPIRED; `value` cleared
default ACTIVE ──revoke──▶ REVOKED + new default created at once
any state ──30 days after expiry/revocation, no member refers to it──▶ purged
```

## PoolMember (authoritative registry — `state.xml`)

| Field | Type | Rules |
|---|---|---|
| `agentName` | string | key; equals the node name |
| `tokenId` | UUID | token of the last enrollment |
| `tokenNote`, `tokenCreator` | string | copies, so they survive token purge |
| `enrolledAt` | instant | last enrollment |
| `firstEnrolledAt` | instant | first enrollment in this pool |
| `firstBuildAt` | instant, optional | set once by the executor listener |
| `keep` | boolean | maintainer-set; exempts from retention |
| `offlineSince` | instant, transient | maintained by the periodic task |

A node is a member of pool P ⇔ P's registry has an entry for its name **and** a node of that name exists.
Count toward the ceiling = registry entries + in-flight reservations for new or incoming agents.

Transitions: *(none)* → member (new enrollment) → member (re-enrollment; refreshed) → member of another pool
(move; entry removed here, added there) or *(none)* (removed by maintainer, retention, token-scoped removal,
pool deletion, or node deleted or renamed elsewhere).

## Pool Agent (core `DumbSlave`, core storage)

| Aspect | Value |
|---|---|
| Launcher | inbound (`JNLPLauncher`), WebSocket when supported |
| Usage mode | exclusive — only jobs whose label expression matches (FR-010) |
| Labels | recomputed on each enrollment (FR-030) |
| Executors | `clamp(requested ?? executorsPerAgent, 1, maxExecutorsPerAgent)` (FR-031) |
| Remote root | pool `remoteRoot`, or OS default |
| Retention strategy | always on (cleanup is done by the pool task) |
| `AgentPoolMembershipProperty` | display copy: pool, token id, token note, enrollment time, last reported facts (FR-036) |

## EnrollmentRequest (transient, untrusted)

| Field | Type | Limits |
|---|---|---|
| `name` | string, optional | ≤ 255 chars before normalisation |
| `hostname` | string, optional | ≤ 255 |
| `os`, `arch`, `javaVersion` | string, optional | ≤ 64 each |
| `labels` | array of string, optional | ≤ 32 items, ≤ 64 chars each |
| `executors` | integer, optional | 1 … 10,000 accepted; then clamped |
| `facts` | object of string → string, optional | ≤ 32 entries; key ≤ 64, value ≤ 256 |

Whole body ≤ 16 KB. Wrong types, unknown top-level shapes or exceeded limits → bad request. Control characters
are removed from all strings on parsing.

## HookDecision (transient, untrusted)

| Field | Type | Rules |
|---|---|---|
| `allow` | boolean | required |
| `reason` | string, optional | first 500 chars kept |
| `labels` | array of string, optional | handled like reported labels |

## ActivityEntry (`activity.log`)

| Field | Visible to | Notes |
|---|---|---|
| `time`, `type`, `outcome` | read | `type` ∈ `ENROLLED`, `REENROLLED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `UNAUTHORISED_SUMMARY`, `HOOK_CALL`, `TOKEN_CREATED`, `TOKEN_ROTATED`, `TOKEN_REVOKED`, `AGENT_REMOVED`, `AGENT_DISCONNECTED`, `KEEP_CHANGED`, `SETTINGS_CHANGED`, `POOL_CREATED` |
| `agent` | read | |
| `tokenNote`, `tokenCreator` | read | never the token value or hash |
| `actor` | read | user for user-driven events |
| `reasonCode` | read | machine code of a refusal |
| `sourceAddress` | maintainer | |
| `facts` | maintainer | as reported |
| `labelsApplied`, `labelsIgnored`, `executorsRequested`, `executorsGranted` | maintainer | |
| `hookUrl`, `hookStatus`, `hookDurationMs`, `hookExcerpt` | maintainer | excerpt ≤ 2 KB, only when the answer was not a well-formed success |
| `count`, `firstTime`, `lastTime` | read | for `UNAUTHORISED_SUMMARY` |
| `detail` | maintainer | changed field names, hook refusal reason, move source/target |

At most 5,000 entries per pool; oldest dropped first. Unauthorised attempts occupy one rolling entry per
10-minute window.

## PoolStatistics (`stats.xml` + memory)

- Hourly buckets, 7 days: enrollments, refusals by reason code, hook calls by latency bucket
  (<100 ms, <1 s, <5 s, ≥5 s, failed), sum and count of enrollment-to-first-build seconds.
- In memory, 24 hours of one-minute samples: agents online, executors busy, executors total.

## Relationships

```text
AgentPool 1 ── * EnrollmentToken        (a token belongs to exactly one pool)
AgentPool 1 ── * PoolMember ── 1 Node   (by name)
AgentPool 1 ── * ActivityEntry
AgentPool 1 ── 1 PoolStatistics
AgentPool * ── * AgentPool              (allowedMoveTargets, directed: source consents)
PoolMember * ── 1 EnrollmentToken       (last enrollment; may outlive the token record via copies)
```
