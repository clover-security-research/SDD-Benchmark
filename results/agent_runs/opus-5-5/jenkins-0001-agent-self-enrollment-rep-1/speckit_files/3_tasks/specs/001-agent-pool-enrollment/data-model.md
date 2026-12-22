# Data Model: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

All entities are Java classes in package `jenkins.agents.pools` (module `core`), persisted with XStream
`XmlFile` under `$JENKINS_HOME/agent-pools/` unless stated otherwise (see [research.md](./research.md) R13).
"Admin" = holder of `Jenkins.ADMINISTER`; "Maintainer" = listed in the pool's maintainers; "Reader" = `Jenkins.READ`.

---

## 1. AgentPoolsConfiguration (global)

`GlobalConfiguration`, file `agent-pools/agent-pools.xml`. Admin-only (configured under *Manage Jenkins → Security*,
section "Agent pools").

| Field | Type | Rules |
|---|---|---|
| `permittedHookHosts` | `List<String>` | Each entry `host`, `host:port` or `*.domain[:port]`; lower-cased, IDN→ASCII; no scheme/path; IP literals allowed only if not loopback/link-local/unspecified. |

## 2. AgentPool

File `agent-pools/<name>/config.xml`. Implements `Saveable`, `AccessControlled`, `ModelObject`, `@ExportedBean`.

| Field | Type | Default | Who may change | Validation |
|---|---|---|---|---|
| `name` | `String` | — | Admin (create only; rename = admin) | `^[a-z0-9][a-z0-9_-]{0,63}$`, unique (FR-003) |
| `description` | `String` | `""` | Maintainer, Admin | ≤ 1,000 chars, plain text |
| `labels` | `String` (space-separated atoms) | `""` | Maintainer, Admin | each atom valid `LabelAtom` (no operators/whitespace), each matches `permittedLabelPatterns` (FR-006) |
| `executorsPerAgent` | `int` | `1` | Maintainer, Admin | 1–100 |
| `remoteRoot` | `String` | `null` → `/home/jenkins/agent`, `C:\jenkins\agent` when os=`windows` | Maintainer, Admin | absolute path, ≤ 256 chars |
| `ceiling` | `int` | required | Admin | 1–10,000 |
| `permittedLabelPatterns` | `List<String>` (glob `*`,`?`) | initial `labels` | Admin | each ≤ 64 chars, non-empty |
| `allowedMoveDestinations` | `List<String>` pool names | `[]` | Maintainer, Admin | existing pool names, not self |
| `retentionMinutes` | `int` | `10` | Maintainer, Admin | 1–10,080 |
| `hookUrl` | `String` | `null` | Maintainer, Admin | `HookUrlGuard` (R10) on save |
| `hookSecret` | `hudson.util.Secret` | `null` | Maintainer, Admin | write-only; never exported or rendered (FR-036) |
| `hookUnreachablePolicy` | enum `REFUSE`/`ALLOW` | `REFUSE` | Maintainer, Admin | — |
| `maintainerUsers` | `List<String>` | `[]` | Admin | user IDs |
| `maintainerGroups` | `List<String>` | `[]` | Admin | group names |

Transient (not persisted): `EnrollmentGate gate`, `AgentPoolStatistics statistics`, `AgentPoolLoadStatistics load`,
`EnrollmentTokenStore tokens` (own file), `ActivityLog activity` (own file).

Derived: `members()` = nodes whose `AgentPoolMembership.pool == name`; `onlineCount()`; `memberCount()`.

**Lifecycle / state**

```text
(none) --admin create--> ACTIVE --admin delete (confirm)--> DELETED
                         ACTIVE --settings save--> ACTIVE (Activity: settings_changed, actor, changed field names)
```
On create: default token generated (§3), Activity `pool_created`.
On delete (FR-009): all tokens revoked; pool removed from map (enrollment → 401); every member node removed via
`Nodes.removeNode` (running builds aborted as for any node removal); pool directory moved to
`agent-pools/.deleted/<name>-<epochMillis>/` (Activity kept for admins); any other pool's `allowedMoveDestinations`
entry pointing to it is dropped.

**Config change application** (FR-010): ceiling, retention, hook, permissions: immediate (read on each request).
Labels/executors/remote root: applied to agents at their next enrollment.

## 3. EnrollmentToken

Held by `EnrollmentTokenStore` (file `agent-pools/<pool>/tokens.xml`).

| Field | Type | Notes |
|---|---|---|
| `id` | `String` (UUID) | internal reference for UI/CLI actions |
| `hash` | `String` hex SHA-256 | of full token value (R5) |
| `prefix` | `String` | first 6 chars after `jpe_` (display + CLI revoke) |
| `note` | `String` | ≤ 128 chars, plain text |
| `creator` | `String` | user ID, or `SYSTEM` for automatic default tokens |
| `created` | `Instant` | |
| `expires` | `Instant` | `created + {1h, 24h, 7d}`; never > 7 d (FR-012) |
| `maxUses` | `Integer` | 1..ceiling; `null` = unlimited (default tokens only, still bounded by ceiling) |
| `usesCommitted` | `int` | persisted |
| `usesReserved` | `int` | transient, guarded by the pool's `EnrollmentGate` |
| `revoked` | `Instant` (nullable) + `revokedBy` | |
| `isDefault` | `boolean` | at most one *current* default per pool |
| `encryptedValue` | `Secret` | only while this token is the current default; cleared when it stops being current |

**Validity**: `!revoked && now < expires && (maxUses == null || usesCommitted + usesReserved < maxUses)`.
"used up" (409 `token_used_up`) is distinguished from invalid (401) only after hash match.

**State transitions**

```text
ACTIVE --enroll success--> ACTIVE (usesCommitted++) | USED_UP when usesCommitted == maxUses
ACTIVE --revoke (UI/CLI)--> REVOKED   (if isDefault & current: new default created immediately)
ACTIVE --time >= expires--> EXPIRED
CURRENT_DEFAULT --rotation (expires-now < 24h)--> PREVIOUS_DEFAULT (still ACTIVE until expiry; encryptedValue cleared)
```
Expired/revoked tokens are kept for listing 7 days after expiry, then purged by `DefaultTokenRotationWork`.

## 4. AgentPoolMembership (NodeProperty on the agent)

`AgentPoolMembership extends NodeProperty<Node>`; persisted inside the node's `nodes/<name>/config.xml`.
Its descriptor is not offered in the node configuration UI (`isApplicable` false for manual add) and the property cannot
be added via `config.xml` POST by non-admins (node config already requires Computer/Configure; admins could, which is
accepted).

| Field | Type | Notes |
|---|---|---|
| `pool` | `String` | pool name |
| `tokenId` | `String` | token last used (for *Remove agents enrolled with this token*) |
| `tokenNote` | `String` | copied for display after token purge |
| `enrolledAt` | `Instant` | last enrollment time |
| `firstEnrolledAt` | `Instant` | |
| `facts` | `Map<String,String>` | ≤ 32 entries, last reported; `image` shown in Agents tab |
| `reportedOs`, `reportedArch`, `java` | `String` | raw, display only |
| `machineLabels` | `List<String>` | applied labels contributed by the machine |
| `hookLabels` | `List<String>` | applied labels contributed by the hook |
| `keep` | `boolean` | exempt from retention |
| `firstBuildRecorded` | `boolean` | for time-to-first-build metric |

## 5. EnrollmentRequest (transient, parsed from body)

| Field | Type | Limits (FR-030) |
|---|---|---|
| `name`, `hostname` | `String` | ≤ 255 chars before normalization |
| `os`, `arch`, `java` | `String` | ≤ 64 chars |
| `labels` | `List<String>` | ≤ 64 items, each ≤ 64 chars |
| `executors` | `Integer` | 1–100 |
| `facts` | `Map<String,String>` | ≤ 32; key ≤ 64, value ≤ 256 |
Body ≤ 64 KiB, `Content-Type: application/json`. Unknown fields ignored. Violations → 400 `invalid_request`.

## 6. Reservation (transient)

Created by `EnrollmentGate.reserve(token, candidateName, kind)` where `kind ∈ {NEW, RETURNING, MOVE}`; holds a token use,
a ceiling slot for `NEW`/`MOVE`, and the global name lock. `AutoCloseable`: `commit()` converts reserved → committed;
`close()` without commit releases everything. See [research.md](./research.md) R4.

## 7. HookDecision (transient)

`allow: boolean`, `reason: String (≤ 512)`, `labels: List<String> (≤ 64)`, plus diagnostics `status`, `latencyMillis`,
`bodyExcerpt (≤ 2 KiB)`, `outcome ∈ {ALLOWED, REFUSED, UNREACHABLE, UNPARSEABLE, BLOCKED_URL}`.

## 8. ActivityEntry

Held by `ActivityLog` (ring buffer, max 5,000, file `agent-pools/<pool>/activity.xml`).

| Field | Type | Visibility |
|---|---|---|
| `timestamp` | `Instant` | Reader |
| `type` | enum `ENROLLED, RE_ENROLLED, MOVED_IN, MOVED_OUT, REFUSED, HOOK_CALL, TOKEN_CREATED, TOKEN_ROTATED, TOKEN_REVOKED, AGENT_REMOVED, AGENT_DISCONNECTED, KEEP_CHANGED, SETTINGS_CHANGED, POOL_CREATED` | Reader |
| `actor` | `String` user ID, `retention`, `rotation`, or `token:<note>` | Reader |
| `agent` | `String` | Reader |
| `tokenNote`, `tokenCreator` | `String` | Reader |
| `sourceAddress` | `String` | Reader (spec assumption) |
| `facts` | `Map<String,String>` | Reader |
| `droppedLabels` | `List<String>` | Reader |
| `reason` | `RefusalReason` code + message | Reader |
| `hookStatus`, `hookLatencyMillis` | `Integer`, `Long` | Reader |
| `hookBodyExcerpt` | `String ≤ 2 KiB` | **Maintainer/Admin only** (FR-038) |
| `details` | `String` (e.g. changed field names, move source/destination) | Reader |
There is no field capable of holding a token value or secret (FR-042).

`RefusalReason`: `invalid_token` (401), `invalid_request` (400), `hook_refused` (403), `pool_full`, `token_used_up`,
`name_conflict`, `name_in_use` (409), `throttled` (429), `hook_unreachable` (503), `root_url_not_configured` (503).

## 9. IssuedAgentNames (global)

File `agent-pools/issued-agent-names.xml`: map `sha256(name) → {firstIssued, lastIssued, pool}`; entries older than
365 days purged. Feeds `ReusedEnrollmentNameMonitor` (`AdministrativeMonitor`) — see research R2.

## 10. AgentPoolStatistics (transient, per pool)

Counters: `enrollmentsTotal`, `refusalsByReason: Map<RefusalReason,Long>`, `throttledTotal`; time series
(`MultiStageTimeSeries`): `enrollments`, `hookLatency`; `timeToFirstBuild` last-N samples + median; `agentsOnline`,
`agentsTotal` gauges; `AgentPoolLoadStatistics` for 24 h executor utilization. Reset on restart (documented).

## Relationships

```text
AgentPoolsConfiguration 1 ──── * permittedHookHosts
AgentPool 1 ── * EnrollmentToken
AgentPool 1 ── * ActivityEntry (≤ 5000)
AgentPool 1 ── * Node (via AgentPoolMembership.pool)
AgentPool * ── * AgentPool (allowedMoveDestinations, directed: source lists destination)
AgentPoolMembership * ── 1 EnrollmentToken (tokenId, may dangle after purge)
```
