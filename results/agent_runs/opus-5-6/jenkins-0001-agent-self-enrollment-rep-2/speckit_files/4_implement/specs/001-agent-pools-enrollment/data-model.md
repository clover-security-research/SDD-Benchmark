# Data Model: Agent Pools & Self-Enrollment

## Files

```text
$JENKINS_HOME/agent-pools/<pool>/
├── config.xml          # AgentPool
├── tokens.xml          # TokenStore
├── agents/<node>.xml   # PoolMember, one per agent
├── activity.log        # ActivityEntry, one JSON object per line
└── utilization.xml     # 24 h of 5-minute buckets
```

XML uses `XmlFile` (atomic write). Files hold secrets only as `Secret` (encrypted) or a hash. The directory name is the pool name in lower case.

## AgentPool

| Field | Set by | Rules |
|---|---|---|
| `name` | Admin, at creation | `[A-Za-z0-9][A-Za-z0-9-]{0,62}`; unique ignoring case; not a reserved URL word (`api`, `new`, `create`, …) or Windows device name; immutable |
| `ceiling` | Admin | 1–10,000 |
| `maintainers` | Admin | List of PoolMaintainer |
| `permittedLabels` | Admin | Labels or patterns with `*`; default empty |
| `permittedNames` | Admin | Patterns with `*`; empty means no restriction |
| `permittedHookDestinations` | Admin | Exact `scheme://host[:port]`; default empty |
| `permittedMoveTargets` | Admin | Pool names; default empty |
| `createdBy`, `createdAt` | System | |
| `description` | Maintainer | Plain text, ≤ 1,000 characters |
| `labels` | Maintainer | Valid labels, each permitted; ≤ 50 |
| `executors` | Maintainer | 1–100, default 1 |
| `remoteFS` | Maintainer | Empty means the OS default; no quotes or control characters |
| `retentionMinutes` | Maintainer | 1–43,200, default 10 |
| `hookUrl` | Maintainer | Empty, or `http(s)` URL on a permitted destination |
| `hookSecret` | Maintainer | `Secret`; no control characters; write-only |
| `hookUnreachable` | Maintainer | `REFUSE` (default) or `ALLOW` |
| `state` | System | `ACTIVE` or `DELETING` |

A maintainer's submission that changes an administrator field is refused whole, naming the field. Removing a hook destination the current URL uses leaves the URL, but calls count as unreachable (blocked).

**States**: `ACTIVE → DELETING → (directory removed)`. `DELETING` is saved first; it revokes tokens, refuses enrollment, and is resumed after a restart.

## PoolMaintainer

`type` (`USER` or `GROUP`) and `sid`. Never `anonymous`. Shown and submitted with its type.

## EnrollmentToken

| Field | Notes |
|---|---|
| `id` | UUID; referenced by members and Activity; safe to show |
| `prefix` | First 6 characters, unique among the pool's stored tokens |
| `hash` | SHA-256 of the value |
| `value` | `Secret`; default tokens only; erased on revocation or expiry |
| `note` | ≤ 200 characters |
| `createdBy` | User ID of the responsible person |
| `rotated` | True when created by automatic rotation; `createdBy` is then inherited |
| `createdAt`, `expiresAt` | 1 h, 24 h or 7 d apart. Validity also checks `createdAt + 7 d`, so an edited file cannot extend it |
| `maxUses` | 1–ceiling; absent for the default token |
| `uses` | Includes claims in progress |
| `revokedAt`, `revokedBy` | |
| `isDefault` | True for exactly one token per active pool |

**States**: `VALID → EXHAUSTED | REVOKED | EXPIRED`. `EXHAUSTED` returns to `VALID` if a claim is released. The others are final.

- **Rotation**: when the default token has ≤ 1 day left, create a new default in the same save; the old one stays valid until expiry.
- **Revoking the default**: revoke and replace in one save; the revoking person becomes `createdBy`.
- **Limit**: 100 valid tokens per pool.
- **Purge**: 30 days after expiry, once no member refers to it.

## PoolMember

| Field | Notes |
|---|---|
| `nodeName` | Existing spelling; unique across all pools ignoring case |
| `tokenId`, `tokenNote`, `tokenCreator` | Latest enrollment |
| `enrolledAt` | Latest enrollment |
| `keep` | Default false; survives re-enrollment, cleared by a move |
| `machineLabels`, `hookLabels`, `platformLabels` | Accepted labels only |
| `facts` | Latest facts, plus `os`, `arch`, `java`, `hostname` |
| `firstBuildRecorded` | For metrics |

Node labels = `pool.labels ∪ machineLabels ∪ hookLabels ∪ platformLabels`, filtered by the current permitted labels.

**Write order**: member file, then node. A member with no node is discarded at reconciliation, so a crash never leaves an untracked agent.

**Lifecycle**

| Event | Result |
|---|---|
| New enrollment | Created, uses one slot |
| Same pool, disconnected | Updated, no new slot |
| Permitted move | Created in the target (uses a slot) and removed from the source under both locks |
| Node deleted by any route, retention, removal, pool deletion | Removed |
| Node renamed | Follows the node |

## Enrollment claim (memory only)

`requestId`, `pool`, `tokenId`, `foldedName`, `needsSlot`, `state`.

`CLAIMED → COMMITTING → DONE`, or `CLAIMED → RELEASED` on refusal, error or timeout. The change out of `CLAIMED` is atomic. Release gives back the name, the use and the slot exactly once.

## ActivityEntry

| Field | Visible to Overall/Read |
|---|---|
| `time`, `type`, `actor`, `agent`, `tokenNote`, `tokenPrefix`, `tokenCreator`, `reason`, `ignoredLabels`, `facts`, `count`, `otherPool`, `changedFields` | Yes |
| `sourceIp` | No |
| `hook`: `status`, `latencyMs`, `error`, `bodyStart` (≤ 2 KB, failed or invalid answers only) | No |

Types: `ENROLLED`, `RETURNED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `HOOK_CALLED`, `TOKEN_CREATED`, `TOKEN_ROTATED`, `TOKEN_REVOKED`, `SETTINGS_CHANGED`, `AGENT_DISCONNECTED`, `AGENT_REMOVED`, `KEEP_CHANGED`.

Settings entries list changed field names; the hook secret and hook URL appear only as "changed". Because hook reasons may hold internal detail, a hook refusal's text goes in the machine's response and in `hook.error`; `reason` for others is just `hook_refused`. The hook secret is redacted from `bodyStart` if echoed.

## Request limits

| Item | Limit | If exceeded |
|---|---|---|
| Body | 64 KB | 413 |
| Machine labels | 50 | 400 |
| Hook labels | 50 | Answer invalid |
| Label length | 100 | Label ignored |
| `name`, `hostname` before normalising | 255 | 400 |
| `os`, `arch`, `java` | 100 | 400 |
| Facts | 50 entries; key 64; string, number or boolean value, 1,024 | 400 |
| Hook reason | 500 | Truncated; control characters removed |

## Platform labels

Matched ignoring case, applied in lower case.

- `os`: `linux`, `windows`, `macos`, `darwin`, `freebsd`, `openbsd`, `netbsd`, `solaris`, `aix`
- `arch`: `amd64`, `x86_64`, `x86`, `i386`, `i686`, `arm64`, `aarch64`, `arm`, `armv7l`, `ppc64le`, `s390x`, `riscv64`

Any other value must match the permitted labels, or it is ignored and reported.
