# Data Model: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All types are in the package `jenkins.agents.pools`. They are persisted with `XmlFile` + `Jenkins.XSTREAM2` under `$JENKINS_HOME/agent-pools/<pool>/`. Unless noted, each type is `@Restricted(NoExternalUse.class)`. Fields marked *transient* are runtime-only.

```text
AgentPoolsConfiguration (1, instance)        AgentPoolSet (1, instance)
  approvedDestinations[]                       pools: name → AgentPool
                                                     │ 1
                                                     ▼ *
                                               AgentPool ──── AdmissionHook (0..1)
                                                │ 1   │ 1   │ 1
                               ┌────────────────┘     │     └──────────────┐
                               ▼ *                    ▼ *                  ▼ ≤5000
                         EnrollmentToken        PoolMembership ──► Node  ActivityEntry
                         (tokens.xml)           (agents.xml)    (by name, nodes/<name>/config.xml)

EnrollmentRequest ──(EnrollmentService)──► AdmissionDecision ──► EnrollmentResult | EnrollmentError
```

---

## AgentPool

The configuration file is `agent-pools/<name>/config.xml`. The class is `@ExportedBean` and implements `ModelObject`, `AccessControlled` and `Saveable`. It is served by Stapler at `/agent-pools/<name>/`.

| Field | Type | Default | Who may change | Validation |
|---|---|---|---|---|
| `name` | String | — | admin, at creation only (immutable) | `^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$`, unique (R-24) |
| `description` | String | `""` | maintainer | ≤ 4 KB, escaped on display |
| `labels` | String (space-separated) | `""` | maintainer | each label valid (R-12) **and** matches `allowedLabels` |
| `executorsPerAgent` | int | 1 | maintainer | 1 ≤ n ≤ `maxExecutors` |
| `maxExecutors` | int | 16 | admin | 1 ≤ n ≤ 256 and ≥ `executorsPerAgent` |
| `remoteRoot` | String | `/home/jenkins/agent` | maintainer | non-empty, ≤ 255 chars |
| `ceiling` | int | — (required) | admin | 0 ≤ n ≤ 10,000. 0 means no new enrollments |
| `allowedLabels` | List\<String\> | `[]` | admin | each is a label name, optionally with `*` |
| `retentionMinutes` | int | 10 | maintainer | 1 ≤ n ≤ 10,080 |
| `hook` | `AdmissionHook` | null | maintainer | see AdmissionHook |
| `promotionTargets` | List\<String\> | `[]` | admin | names of existing pools ≠ self |
| `maintainerUsers` | List\<String\> | `[]` | admin | user ids (not required to exist yet) |
| `maintainerGroups` | List\<String\> | `[]` | admin | group names |
| *transient* `reservedSlots` | int | 0 | system | guarded by `slotsLock` |
| *transient* `closed` | boolean | false | system | set when deletion starts |
| *transient* `tokens` | `TokenStore` | | | |
| *transient* `members` | `MembershipStore` | | | |
| *transient* `activity` | `ActivityLog` | | | |
| *transient* `load` | `PoolLoadStatistics` | | | |

The Windows remote root (`C:\jenkins\agent`) is applied per enrollment when `os=windows` and `remoteRoot` is still the default (R-02).

**Derived values, exported to the API**: `agentCount`, `onlineCount`, `busyExecutors`, `totalExecutors`, and `url`.

**Rules**

- A non-admin save that changes `ceiling`, `maxExecutors`, `allowedLabels`, `promotionTargets`, `maintainerUsers` or `maintainerGroups` is rejected with 403 (FR-003, US2-2).
- After any change to `allowedLabels` or `labels`, `labels ⊆ allowedLabels` must still hold. If an admin narrows `allowedLabels` below the current pool labels, the save is rejected with a message.
- Lowering the ceiling below `agentCount` is allowed. Existing agents stay, and new enrollments get `409 pool_full` until the count drops.
- Saving `labels`, `executorsPerAgent` or `remoteRoot` updates every member node (FR-007, R-12).

**Lifecycle**: `ACTIVE`, then `CLOSED` (transient, during deletion), then removed. There is no persisted state field.

---

## AdmissionHook

This is embedded in `AgentPool`.

| Field | Type | Default | Validation |
|---|---|---|---|
| `url` | String | — | `http`/`https`. Passes `DestinationPolicy` on save and test (R-10) |
| `sharedSecret` | `hudson.util.Secret` | null | allowed only if the url is `https`. Never rendered back: the form shows "unchanged" placeholder semantics |
| `onUnreachable` | enum `REFUSE` \| `ALLOW` | `REFUSE` | — |

---

## AgentPoolsConfiguration (instance-level)

This is a `GlobalConfiguration` in the *Security* category. Only admins can change it.

| Field | Type | Default | Validation |
|---|---|---|---|
| `approvedDestinations` | List\<String\> | `[]` | each is `host`, `*.domain` or `host:port`. No scheme, path or IP ranges |

If the list is empty, no pool can save a hook. The pool form explains this.

---

## EnrollmentToken

These are stored in `agent-pools/<pool>/tokens.xml` as a list.

| Field | Type | Notes |
|---|---|---|
| `id` | String (UUID) | stable internal id, referenced by `PoolMembership.tokenId` and Activity |
| `hash` | String | SHA-256 hex of the token value. The lookup key |
| `prefix` | String (6) | first 6 characters of the value, shown in the UI, CLI and API |
| `note` | String | ≤ 200 chars, escaped |
| `creator` | String | user id of the creator. `SYSTEM` for the default tokens |
| `createdAt` | long (epoch ms) | |
| `expiresAt` | long | `createdAt` + TTL ∈ {1 h, 24 h, 7 d} |
| `maxUses` | int | 1 ≤ n ≤ pool ceiling at creation. `-1` (no cumulative cap) **only** for default tokens (R-06) |
| `used` | int | confirmed enrollments |
| `revoked` | boolean | |
| `revokedAt`, `revokedBy` | long, String | |
| `isDefault` | boolean | true for the current default token only |
| `defaultValue` | `Secret` | set only while `isDefault`. Cleared on rotation or revocation |
| *transient* `inFlight` | int | reservations in progress. Not persisted, because they are lost safely on restart |

**Derived status**: `REVOKED` if `revoked`. Else `EXPIRED` if `now ≥ expiresAt`. Else `USED_UP` if `maxUses ≥ 0 && used ≥ maxUses`. Otherwise `ACTIVE`. Derived flag `creatorNoLongerMaintainer` (R-13).

**State transitions**

```text
          create
            │
            ▼
         ACTIVE ──reserve/confirm (used==maxUses)──► USED_UP
            │  └──────── time ≥ expiresAt ─────────► EXPIRED
            │
            └── revoke (maintainer/admin, pool deletion) ──► REVOKED
Default token: ACTIVE(isDefault) ──rotation──► ACTIVE(!isDefault, value cleared) ──► EXPIRED
```

**Reservation invariant**: `used + inFlight ≤ maxUses`, checked and changed inside `synchronized (token)` (R-08).

**Retention of records**: expired and revoked tokens are kept for 30 days for traceability (SC-006), then pruned by `DefaultTokenRotationWork`. Activity entries keep the note and prefix independently, so they stay traceable after pruning.

---

## PoolMembership

These are stored in `agent-pools/<pool>/agents.xml`, as a map from node name to record. They are the **sole source of truth** for "is a pool agent" (R-03).

| Field | Type | Notes |
|---|---|---|
| `nodeName` | String | normalised name (R-07) |
| `tokenId` | String | token used for the latest enrollment |
| `tokenPrefix`, `tokenNote`, `tokenCreator` | String | copied at enrollment for display and traceability |
| `firstEnrolledAt` | long | |
| `lastEnrolledAt` | long | |
| `sourceAddress` | String | remote address of the latest enrollment |
| `facts` | Map\<String,String\> | latest reported facts (≤ 50, each value ≤ 1 KB). Includes `os`, `arch`, `java`, `hostname`, and `image` if sent |
| `reportedLabels` | List\<String\> | as accepted (after filtering) |
| `hookLabels` | List\<String\> | as accepted (after filtering) |
| `keep` | boolean | maintainer-set. Exempts the agent from retention |
| `lastBuild` | String | `fullDisplayName` + URL of the latest build started on the agent |
| `firstBuildSeen` | boolean | for the time-to-first-build metric |
| *transient* `offlineSince` | Long | retention bookkeeping (R-14) |

**Relationships**: the node `Jenkins.get().getNode(nodeName)` must exist. If it does not, the record is dropped (NodeListener and startup reconciliation). A node belongs to at most one pool: `AgentPoolSet` also keeps an index from node name to pool, maintained alongside the stores.

**Transitions**

```text
(none) ──enroll(create)──► MEMBER ──enroll(reuse, offline)──► MEMBER (refreshed)
MEMBER(pool X) ──enroll into Y, offline, X.promotionTargets∋Y──► MEMBER(pool Y)
MEMBER ──retention | remove | remove-by-token | pool deletion | node deleted/renamed──► (none)
```

---

## ActivityEntry

These are stored in `agent-pools/<pool>/activity.xml` as a ring buffer of at most 5,000 entries (FR-037).

| Field | Type | Notes |
|---|---|---|
| `timestamp` | long | |
| `type` | enum | `ENROLLED`, `RE_ENROLLED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `LABELS_DROPPED`, `HOOK_CALLED`, `HOOK_BYPASSED`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `TOKEN_ROTATED`, `AGENT_REMOVED`, `AGENT_KEEP_CHANGED`, `SOURCE_BLOCKED`, `POOL_SETTINGS_CHANGED` |
| `actor` | String | user id for human actions. `SYSTEM` for rotation and retention. `null` for machine actions |
| `agent` | String | node name, if any |
| `tokenPrefix`, `tokenNote`, `tokenCreator` | String | for enrollment-related entries (SC-006) |
| `sourceAddress` | String | for enrollment and refusal entries |
| `reason` | String | error code (FR-024) and/or human message, e.g. hook reason (≤ 1 KB) |
| `details` | Map\<String,String\> | e.g. dropped labels, facts, other pool for moves, hook status/latency |
| `hookExcerpt` | String | ≤ 2 KB. **Visible to maintainers and admins only** |

---

## EnrollmentRequest (transient, untrusted)

This is parsed from the JSON body of the request. See [contracts/enrollment-api.md](./contracts/enrollment-api.md) for the wire format.

| Field | Type | Validation (400 `invalid_request` on failure) |
|---|---|---|
| `name` | String? | ≤ 255 chars. Normalised later |
| `hostname` | String? | ≤ 255 chars |
| `os` | String? | ≤ 255 chars. Becomes a label candidate if it is a valid label |
| `arch` | String? | ≤ 255 chars. Becomes a label candidate if it is a valid label |
| `java` | String? | ≤ 255 chars. Stored as a fact |
| `labels` | String[]? | ≤ 50 items, each a valid single label (R-12) |
| `executors` | int? | integer, 1 ≤ n ≤ pool `maxExecutors` |
| `facts` | Map\<String,String\>? | ≤ 50 entries. Keys `^[A-Za-z0-9._-]{1,64}$`. Values are strings ≤ 1 KB |

The whole body must be at most 64 KB, valid JSON, and a single object. Unknown top-level keys are ignored.

## AdmissionDecision (transient)

This is the parsed hook response. See [contracts/admission-hook.md](./contracts/admission-hook.md).

| Field | Type | Rule |
|---|---|---|
| `allow` | boolean | required. If it is missing or not a boolean, the hook call counts as failed |
| `reason` | String? | ≤ 1 KB |
| `labels` | String[]? | ≤ 50. Each one is filtered through the allowed labels |

## EnrollmentResult / EnrollmentError (transient)

These are the wire types of the enrollment endpoint. The field list and the error codes are in [contracts/enrollment-api.md](./contracts/enrollment-api.md).

---

## Node (existing type, configured by enrollment)

`hudson.slaves.DumbSlave` is set up as follows:

| Property | Value |
|---|---|
| `name` | resolved name |
| `nodeDescription` | `Pool agent of <pool>` (informational only) |
| `remoteFS` | pool `remoteRoot`, or `C:\jenkins\agent` for Windows with the default root |
| `numExecutors` | FR-023 |
| `mode` | `EXCLUSIVE` |
| `labelString` | FR-022 computation |
| `launcher` | `JNLPLauncher` with `webSocket=true` and work dir enabled |
| `retentionStrategy` | `RetentionStrategy.Always` (pool retention is applied by `PoolRetentionWork`) |
| `nodeProperties` | empty, or kept from the previous node on reuse. Membership is **not** stored here |
