# Data Model: Agent Pools & Self-Enrollment

Types are in `jenkins.agents.pools`. Decisions (R*n*) are in [research.md](research.md).

## Storage

```text
$JENKINS_HOME/
├── agent-pools/<pool>/
│   ├── config.xml        # AgentPool
│   ├── tokens.xml        # EnrollmentToken list
│   └── activity/*.jsonl  # ActivityEntry segments
├── nodes/<agent>/config.xml                          # PoolAgent, including PoolMembership
└── jenkins.agents.pools.ApprovedHookHosts.xml
```

Instants are stored as epoch milliseconds.

## AgentPool

| Field | Type | Rules |
|---|---|---|
| `name` | String | `[A-Za-z0-9][A-Za-z0-9_-]{0,62}`; unique ignoring case; fixed. Reserved: `api`, `checkname`, `configure`, `create`, `index`, `new`, `search`, `windows-service-wrapper` |
| `description` | String | Admin; plain text |
| `ceiling` | int | Admin; required, ≥ 1 |
| `maintainers` | List of `{type: USER\|GROUP, sid}` | Admin; not anonymous |
| `permittedLabels` | List of patterns | Admin; `*` alone gives a warning |
| `maxExecutors` | int | Admin; ≥ 1, default 16 |
| `labels` | List of labels | Maintainer, each permitted; an administrator's additions extend `permittedLabels` |
| `executors` | int | Maintainer; 1 to `maxExecutors`, default 1 |
| `remoteRootUnix`, `remoteRootWindows` | String | Maintainer; absolute path, restricted characters (R21). The spec's one field, with one value per OS family |
| `retentionMinutes` | int | Maintainer; ≥ 1, default 10 |
| `hookUrl` | String | Maintainer; `http`/`https`, no user info |
| `hookSecret` | `Secret` | Maintainer; write-only |
| `hookFailOpen` | boolean | Maintainer; default false |
| `moveDestinations` | Set of pool names | Maintainer of this (source) pool |

- A submission that changes any administrator field without Overall/Administer is refused as a whole.
- Lowering `maxExecutors` below `executors` lowers `executors` too.
- Narrowing `permittedLabels` removes newly forbidden labels from `labels`, then recomputes all agents.
- Deleting a pool also removes it from other pools' `moveDestinations`.

**States**: `ACTIVE` → `DELETING` (enrollment gives 401, tokens revoked, agents removed one at a time) → gone. A pool found in `DELETING` at startup finishes deletion.

## EnrollmentToken

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Internal reference; shown as the identifier |
| `prefix` | String(6) | Unique among the pool's stored tokens |
| `hash` | hex SHA-256 | Of the full value |
| `value` | `Secret` or null | Only while it is the current default |
| `note` | String | ≤ 200 characters, plain text |
| `creator` | user id or `automatic` | |
| `createdAt`, `expiresAt` | long | `expiresAt − createdAt` is 1 h, 24 h or 7 d |
| `maxUses` | int or null | 1 to ceiling at creation; null only for default tokens |
| `uses` | int | Saved before the node is written. May be higher on disk while enrollments are in progress (R5) |
| `kind` | `NAMED`, `DEFAULT`, `PREVIOUS_DEFAULT` | One `DEFAULT` per active pool |
| `revokedAt`, `revokedBy` | long, String | |

```text
        create                         rotate (1 day before expiry)
  ──► ACTIVE ──────────► DEFAULT only: PREVIOUS_DEFAULT (still valid, value deleted)
        │ uses = maxUses ─► USED_UP   (409)
        │ expiresAt ──────► EXPIRED   (401)
        └ revoke ─────────► REVOKED   (401; a revoked DEFAULT is replaced at once)
```

A record is purged 30 days after expiry or revocation, once no agent refers to it.

## PoolAgent and PoolMembership

`PoolAgent` is a `Slave` with `mode=EXCLUSIVE`, a WebSocket `JNLPLauncher`, and `membership`:

| Field | Type | Notes |
|---|---|---|
| `poolName` | String | |
| `enrollmentId` | 128-bit random hex | New on every enrollment; determines the secret (R4) |
| `tokenId`, `tokenNote`, `tokenCreator` | String | Copied, so they outlive the token record |
| `enrolledAt`, `sourceAddress` | long, String | |
| `os`, `arch`, `java`, `facts` | String, Map | Untrusted text |
| `reportedLabels`, `hookLabels` | List | Raw values, for recomputing |
| `droppedLabels` | List of `{label, source, reason}` | Recomputed; reason is `not_permitted` or `invalid` |
| `keep` | boolean | Preserved on return, cleared on move |

**Effective labels** = pool labels ∪ recognized OS and architecture ∪ permitted valid reported labels ∪ permitted valid hook labels.

**In memory on `PoolComputer`**: accepted `enrollmentId`, `disconnectedAt`, whether the first build was seen.

```text
 (none) ─enroll─► OFFLINE ─connect─► ONLINE
                   ▲  │ ▲              │
   return / move ──┘  │ └─disconnect───┘
                      └─retention, unless keep─► removed
 ONLINE or OFFLINE ─maintainer, admin or pool deletion─► removed
```

"Offline" always means no channel (R15).

## Name decision

First match wins, on the final normalized name.

| Existing owner of the name | Result |
|---|---|
| None, but equals a label in R11 | 403 `name_not_allowed` |
| None | Create |
| Node that is not a pool agent | 403 `name_not_allowed` |
| Agent of another pool that does not permit the move | 403 `name_not_allowed` |
| Agent of this pool, or of one that permits the move, but name equals a label of another node | 403 `name_not_allowed` |
| Same, and online | 409 `agent_online` |
| Same pool, offline | Return |
| Other pool, offline | Move (needs a place in the new pool) |

Return and move keep the agent's existing name spelling, description, node properties, logs and temporary offline cause.

## Reservation (in memory)

`{poolName, tokenId, normalizedName, needsPlace}`, from reserve until commit or failure. Invariants, checked under the ledger lock:

- `|members ∪ reserved new names| ≤ ceiling`, except where the ceiling was lowered later;
- `uses + reserved uses ≤ maxUses`.

## ActivityEntry

| Field | Notes |
|---|---|
| `id`, `time`, `lastTime`, `count` | `count` > 1 for combined refusals |
| `type` | `ENROLLED`, `RETURNED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `HOOK_CALL`, `TOKEN_CREATED`, `TOKEN_ROTATED`, `TOKEN_REVOKED`, `AGENT_REMOVED`, `AGENT_KEEP_CHANGED`, `AGENT_DISCONNECTED`, `SETTINGS_CHANGED` |
| `actor` | User id, `automatic` or machine address |
| `agent`, `sourceAddress`, `facts` | Facts cut to 4 KB |
| `tokenId`, `tokenNote`, `tokenCreator` | |
| `code`, `message` | For refusals |
| `droppedLabels` | Maintainers only |
| `hookStatus`, `hookMillis`, `hookBody` | Body ≤ 2 KB, failed or unreadable answers only, maintainers only |
| `changedFields` | Names and values; secrets appear only as "changed" |

## ApprovedHookHosts

Set of exact host names or IP literals, compared ignoring case. Overall/Administer only.
