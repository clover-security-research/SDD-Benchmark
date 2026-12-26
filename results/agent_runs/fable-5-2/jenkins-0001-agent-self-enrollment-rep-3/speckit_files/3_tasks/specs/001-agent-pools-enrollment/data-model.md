# Data Model: Agent Pools & Self-Enrollment

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Java package: `jenkins.agents.pools`. Persistence is XStream via `XmlFile` (research R12). "Who may write" refers to the checks in research R4: **admin** = `checkAdminister()`, **maintainer** = `checkMaintain()`, **reader** = `checkRead()`.

## Storage layout

```text
$JENKINS_HOME/
├── jenkins.agents.pools.AgentPools.xml     # instance-wide settings (protected labels)
├── agent-pools/<pool>/config.xml           # AgentPool settings
├── agent-pools/<pool>/state.xml            # tokens + members
├── agent-pools/<pool>/activity.xml         # Activity history (≤ 5,000 entries)
└── nodes/<agent>/config.xml                # unchanged: ordinary DumbSlave, no pool data
```

## AgentPools (instance-wide singleton)

| Field | Type | Rules | Who may write |
|-------|------|-------|---------------|
| `protectedLabels` | sorted set of label | each a valid label (below) | admin |
| `pools` | map name → `AgentPool` | loaded from `agent-pools/*/` | admin (create/delete) |

In-memory only: token index `hash → (pool, tokenId)`; in-flight name reservations (case-insensitive name → reservation); counter of unauthorised requests naming unknown pools.

## AgentPool

| Field | Type | Default | Rules | Who may write |
|-------|------|---------|-------|---------------|
| `name` | string | — | `[a-z0-9][a-z0-9-]{0,62}`; unique; immutable | admin, at creation only |
| `description` | string | empty | ≤ 1,000 chars; plain text | maintainer |
| `labels` | set of label | empty | valid labels; none may be an ungranted protected label, another node's name, or a built-in node label | maintainer |
| `executorsPerAgent` | int | 1 | 1 ≤ n ≤ `maxExecutorsPerAgent` | maintainer |
| `maxExecutorsPerAgent` | int | 16 | 1 ≤ n ≤ 256 | maintainer |
| `remoteFs` | string | `/home/jenkins/agent` | non-empty, ≤ 512 chars | maintainer |
| `remoteFsWindows` | string | `C:\jenkins\agent` | used when the recognised `os` is `windows` | maintainer |
| `retentionMinutes` | int | 10 | ≥ 1 | maintainer |
| `acceptedReportedLabels` | list of pattern | empty | exact label or glob with `*` only; ≤ 64 entries | maintainer |
| `hook` | `AdmissionHook` or null | null | see below | maintainer |
| `agentCeiling` | int | — (required) | ≥ 1 | **admin** |
| `maintainers` | list of `Maintainer` | empty | see below | **admin** |
| `grantedProtectedLabels` | set of label | empty | subset of `AgentPools.protectedLabels` | **admin** |
| `createdBy` | user id | — | set at creation; default tokens are attributed to this user, flagged system-issued | system |

Derived (not stored): online count, member count, pending slots, executor utilisation ring (1,440 one-minute samples, in memory).

**Lifecycle**: `ACTIVE` → `DELETING` (set under the pool lock; in-flight enrollments fail at commit) → removed (members' nodes disconnected and removed, tokens dropped from the index, directory deleted).

## Maintainer

| Field | Type | Rules |
|-------|------|-------|
| `type` | `USER` \| `GROUP` | — |
| `name` | string | non-empty; `USER` may not be `anonymous`; compared with the security realm's `IdStrategy` |

Being a maintainer grants nothing without `Jenkins.READ`.

## AdmissionHook

| Field | Type | Rules |
|-------|------|-------|
| `url` | string | `http`/`https`, no user-info, host present; must pass `HookDestinationPolicy` at save (research R10) |
| `sharedSecret` | `hudson.util.Secret` or null | write-only: never rendered or exported; empty submission keeps the stored value |
| `whenUnreachable` | `REFUSE` (default) \| `ALLOW` | — |

## EnrollmentToken

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | internal identifier (used in URLs for revoke; not a credential) |
| `hash` | hex SHA-256 of the value | lookup key; unique instance-wide |
| `prefix` | first 6 chars of the value | display and CLI `revoke` matching |
| `note` | string | ≤ 200 chars; plain text |
| `createdBy` | user id | kept after the user is removed or loses maintainership |
| `systemIssued` | boolean | true for default tokens |
| `createdAt` | instant | — |
| `expiresAt` | instant | `createdAt` + one of 1 h / 24 h / 7 d; always set; never > 7 d |
| `maxUses` | int | 1 ≤ n ≤ pool ceiling at creation (default 1; default token: unlimited-up-to-ceiling, i.e. bounded only by the ceiling check) |
| `uses` | int | committed enrollments |
| `revokedAt` / `revokedBy` | instant / user id, nullable | — |
| `defaultToken` | `NONE` \| `CURRENT` \| `PREVIOUS` | at most one `CURRENT` per pool |
| `value` | `Secret`, nullable | present **only** when `defaultToken != NONE` |

In memory only: `pendingUses` (reservations, research R8).

**State (derived)**: `REVOKED` if `revokedAt` set; else `EXPIRED` if now ≥ `expiresAt`; else `USED_UP` if `uses ≥ maxUses`; else `ACTIVE`.

**Transitions**

```text
(create) ─▶ ACTIVE ─┬─ time passes ───────────▶ EXPIRED
                    ├─ revoke ────────────────▶ REVOKED
                    └─ uses reaches maxUses ──▶ USED_UP

default token:  CURRENT ─ rotation (≤ 1 day to expiry) ─▶ PREVIOUS (still valid until its own expiry)
                CURRENT ─ revoked ─▶ REVOKED, and a new CURRENT is created immediately
```

Expired/revoked/used-up tokens are kept for display for 30 days after expiry, then pruned by the periodic work (members keep `tokenNote`/`tokenCreatedBy` copies so traceability survives pruning).

## PoolMember (membership of one agent — stored in the pool's `state.xml`, never on the node)

| Field | Type | Rules |
|-------|------|-------|
| `nodeName` | string | key; follows node renames via `NodeListener` |
| `tokenId` | UUID | token used at the latest enrollment |
| `tokenNote`, `tokenCreatedBy` | string | copied at enrollment (SC-007) |
| `enrolledAt` | instant | latest enrollment |
| `firstEnrolledAt` | instant | first enrollment into this pool |
| `sourceAddress` | string | informational |
| `reported` | `ReportedFacts` | last reported `hostname`, `os`, `arch`, `java`, `facts` (bounded, plain text) |
| `secretNonce` | 16 random bytes (hex) | new on creation and on pool move; kept on same-pool re-enrollment (research R6) |
| `keep` | boolean | default false; maintainer may toggle |
| `offlineSince` | instant, nullable | maintained by a `ComputerListener`; null while online; `enrolledAt` is used if the agent never connected |
| `firstBuildAt` | instant, nullable | for the enrollment-to-first-build measurement |

**Invariants**

- A node name is a member of at most one pool.
- `count(members) + pendingSlots ≤ agentCeiling` for every enrollment that adds a member; lowering the ceiling never removes members.
- A member always refers to an existing node; node deletion removes the member; start-up reconciliation drops orphans and never adopts nodes.
- The node for a member is a `DumbSlave` with `JNLPLauncher` (WebSocket), `Mode.EXCLUSIVE`, `RetentionStrategy.Always`.

## EnrollmentRequest (transient)

See [contracts/enrollment-api.md](./contracts/enrollment-api.md) for the wire format and limits. Resolved in memory to: `resolvedName`, `classification` (`NEW` / `RETURNING` / `MOVE_FROM(pool)` / `CONFLICT`), `recognisedOs`, `recognisedArch`, `candidateLabels`, `requestedExecutors`.

## Label

A string of 1–64 characters with no whitespace, control characters, quotes or label-expression operators (`! & | < > ( )`), and not starting with `-`. Compared case-sensitively.

**Computed agent labels** (every enrollment, replacing the previous set):

```text
poolLabels
 ∪ recognised(os) ∪ recognised(arch)
 ∪ { l ∈ reported ∪ unrecognised(os, arch) ∪ hookLabels : l matches acceptedReportedLabels }
 − { protected labels not in grantedProtectedLabels }
 − { names of other nodes, built-in node name and labels }
```

Every label removed or not accepted is listed, with its reason, in the enrollment's Activity entry.

## ActivityEntry

| Field | Type | Notes |
|-------|------|-------|
| `at` | instant | — |
| `type` | enum | `ENROLLED`, `RE_ENROLLED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `UNAUTHORISED_SUMMARY`, `HOOK_CALL`, `HOOK_BYPASSED`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `DEFAULT_TOKEN_ROTATED`, `AGENT_REMOVED`, `AGENT_DISCONNECTED`, `AGENT_KEEP_CHANGED`, `SETTINGS_CHANGED`, `PROTECTED_LABEL_SWEEP` |
| `actor` | user id or `system` or `enrollment` | — |
| `agent` | string, nullable | — |
| `tokenPrefix`, `tokenNote`, `tokenCreatedBy` | strings, nullable | never the token value |
| `sourceAddress` | string, nullable | — |
| `reason` | short code + message, nullable | refusal/removal reasons |
| `details` | flat map of bounded strings | reported facts, labels left off (with reason), executor reduction, changed setting names, hook status and duration, count/first/last for summaries |
| `restrictedBody` | string ≤ 2 KB, nullable | start of a failed hook response; **readable by maintainers/admins only** |

Bounded to the newest 5,000 entries per pool. `UNAUTHORISED_SUMMARY` is one rolling entry per 5-minute window, updated in place.

## PoolMetrics (in memory)

Enrollments per minute; refusals by reason code; hook duration histogram; member/online counts; enrollment-to-first-build durations. Exposed on Overview and in the remote API ([contracts/remote-api.md](./contracts/remote-api.md)).
