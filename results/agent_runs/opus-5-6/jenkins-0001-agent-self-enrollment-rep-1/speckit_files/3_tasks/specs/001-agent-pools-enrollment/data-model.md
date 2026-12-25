# Data Model: Agent Pools & Self-Enrollment

Decisions are explained in [research.md](research.md). All types are in `jenkins.agents.pools` unless stated.

```text
AgentPool 1 ── * EnrollmentToken        (exactly one current default)
AgentPool 1 ── * PoolMembership 1 ── 1 Slave
AgentPool 1 ── * ActivityEntry
AgentPool 1 ── 0..1 AdmissionHook ── must match ── ApprovedDestination (instance-wide)
AgentPool * ── * AgentPool              (permitted move targets)
```

## AgentPool

File: `$JENKINS_HOME/agent-pools/<name>/config.xml`

| Field | Type | Rules | Who may change |
|---|---|---|---|
| `id` | UUID | Generated; memberships refer to it, so a recreated pool never adopts old agents | Nobody |
| `name` | String | `[A-Za-z0-9][A-Za-z0-9_-]{0,62}`; unique ignoring case; not reserved (`api`, `new`, `create`, `search`) | Nobody |
| `description` | String | Shown as plain text | Maintainer |
| `labels` | Set | Single atoms, each matching `allowedLabels` | Maintainer |
| `executors` | int | 1–128, default 1 | Maintainer |
| `remoteRoot` | String | Absolute Unix or Windows path, no control characters or quotes. Unset = `/home/jenkins/agent` or `C:\jenkins\agent` by reported OS | Maintainer |
| `ceiling` | int | ≥ 1 | Administrator |
| `allowedLabels` | List | Not empty; exact names or `*` patterns | Administrator |
| `retentionMinutes` | int | ≥ 1, default 10 | Maintainer |
| `hook` | AdmissionHook | Optional | Maintainer |
| `moveTargets` | Set of pool ids | Existing pools, not itself; cleaned when a target is deleted | Maintainer |
| `maintainers` | List of `{type: USER\|GROUP, sid}` | Not `anonymous` | Administrator |
| `createdBy` | String | | Nobody |
| `deleting` | boolean | Lets a deletion interrupted by a crash finish at startup | System |

An allowed-label change that would exclude one of the pool's own labels is rejected until that label is removed; both can be changed in one administrator submission.

**Deletion**: set `deleting` → revoke tokens → wait for commits in progress (write lock) → disconnect and remove agents → delete directory.

## AdmissionHook

| Field | Rules |
|---|---|
| `url` | `http` or `https`, no user info, destination approved |
| `secret` | `hudson.util.Secret`; never returned; cleared unless re-entered when scheme, host or port changes |
| `onUnavailable` | `REFUSE` (default) or `ALLOW` |

## ApprovedDestination

Instance-wide `GlobalConfiguration`, Administer only, empty by default. Scheme, lower-case host and explicit port (default port filled in). No wildcards. A literal IP address approves exactly that address.

## EnrollmentToken

File: `$JENKINS_HOME/agent-pools/<name>/tokens.xml`

| Field | Rules |
|---|---|
| `id` | UUID, used in links and Activity |
| `hash` | SHA-256 of the full value |
| `prefix` | First 6 characters |
| `value` | `Secret`; default token only |
| `note` | ≤ 255 characters |
| `createdBy`, `createdAt` | For automatic rotation: the previous responsible person, flagged as automatic |
| `expiresAt` | `createdAt` + 1 h, 24 h or 7 d |
| `maxUses` | 1 to ceiling (default 1); none for a default token |
| `uses` | Persisted before the response is sent |
| `revokedAt`, `revokedBy` | |
| `isDefault` | True for the one shown on Bootstrap |

Uses set aside for enrollments in progress exist only in memory.

```text
ACTIVE ──(uses = maxUses)──> USED UP
ACTIVE / USED UP ──(time)──> EXPIRED      ──(30 days, unreferenced)──> deleted
ACTIVE / USED UP ──(revoke)──> REVOKED    ──(30 days, unreferenced)──> deleted
```

Used up answers 409. Expired and revoked answer 401, and win over used up.

**Default token**: created with the pool; replaced one day before expiry, the previous one staying `ACTIVE` with `isDefault=false`; replaced at once when revoked.

## PoolMembership

File: `$JENKINS_HOME/nodes/<agent>/agent-pool.xml`. Held by the `hudson.model.Slave` instance, immutable, replaced as a whole.

| Field | Notes |
|---|---|
| `poolId`, `poolName` | |
| `enrollmentId` | UUID, new at each enrollment; identifies which secret a channel used |
| `secret` | `Secret` of 64 hex characters, new at each enrollment |
| `tokenId`, `tokenNote`, `tokenPrefix`, `tokenCreator` | Snapshot of the *last* enrollment; drives "remove agents enrolled with this token" |
| `sourceAddress`, `enrolledAt` | |
| `os`, `arch`, `java`, `facts` | As reported |
| `reportedLabels`, `hookLabels` | Before filtering |
| `keep` | Set by a maintainer; kept on return, cleared on a move |
| `firstBuildAt`, `lastBuildId` | From executor events; written at most once a minute |

**Validation at enrollment**: ≤ 100 labels, ≤ 50 facts, ≤ 255 characters per name, label, fact key and fact value; executors 1–128; body ≤ 64 KB.

## Pool agent lifecycle

```text
(none) ──enroll──> ENROLLED ──connect──> CONNECTED ──channel lost──> DISCONNECTED
ENROLLED / DISCONNECTED ──enroll, same pool──────────> ENROLLED (new secret, history kept)
ENROLLED / DISCONNECTED ──enroll, permitted pool─────> ENROLLED in the other pool
ENROLLED / DISCONNECTED ──retention, not kept, idle──> removed
any ──remove / pool deleted / node deleted──> removed (secret dead)
```

These states are derived from the channel, never stored. Any other enrollment for an existing name is a conflict.

## Reservation (memory only)

`{lower-case name, target pool, token, takes a place?, returning node instance?}`. One per name. Released on success, failure or timeout. See research R3.

## ActivityEntry

File: `$JENKINS_HOME/agent-pools/<name>/activity.jsonl`, at most 5,000 entries.

| Field | Visible to |
|---|---|
| `time`, `type`, `agent`, `actor`, `count` | Reader |
| `tokenNote`, `tokenPrefix`, `tokenCreator`, `sourceAddress`, `facts`, `droppedLabels`, `reason`, `hookStatus`, `hookLatencyMs`, `hookBody` (≤ 2 KB), `changes` | Maintainer, administrator |

Types: `ENROLLED`, `RETURNED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `HOOK_CALL`, `HOOK_SKIPPED`, `TOKEN_CREATED`, `TOKEN_ROTATED`, `TOKEN_REVOKED`, `SETTINGS_CHANGED`, `AGENT_REMOVED`, `AGENT_KEPT`, `AGENT_DISCONNECTED`. `changes` names the changed fields and never contains a secret.

`REFUSED` and `HOOK_CALL` entries are condensed and evicted first (research R11). A successful enrollment always has its own entry.

## Recognised OS and architecture labels

Matched ignoring case; still subject to allowed labels.

| Reported | Label |
|---|---|
| `linux`; `windows*`; `darwin`, `mac os x`, `macos`; `freebsd` | `linux`; `windows`; `macos`; `freebsd` |
| `amd64`, `x86_64`, `x64`; `aarch64`, `arm64`; `ppc64le`; `s390x`; `riscv64` | `amd64`; `arm64`; `ppc64le`; `s390x`; `riscv64` |
