# Data Model: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-self-enrollment` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All classes live in package `jenkins.agentpools` (core). Persistence uses XStream through `hudson.XmlFile` and `hudson.util.AtomicFileWriter`, as in the rest of core. File locations: research R-17.

---

## 1. AgentPoolsConfiguration (instance-wide pool settings)

`@Extension @Symbol("agentPools") public class AgentPoolsConfiguration extends GlobalConfiguration` — file `$JENKINS_HOME/jenkins.agentpools.AgentPoolsConfiguration.xml`. Edited on the Agent Pools page's *Settings* (admin only), JCasC-compatible.

| Field | Type | Default | Validation / rules |
|---|---|---|---|
| `reservedLabels` | `List<String>` (label atoms) | empty | each atom a valid label atom; Overall/Administer to change (FR-008) |
| `allowedHookDestinations` | `List<String>` | empty | each `host`, `host:port`, `*.suffix` or `*.suffix:port`; lower-cased; no scheme/path; Overall/Administer (FR-035) |

Derived (not stored): `protectedLabels()` = `reservedLabels` ∪ labels of all nodes that are not `PoolAgent` (incl. built-in node).

## 2. AgentPool

`public final class AgentPool extends AbstractModelObject implements Saveable, AccessControlled, ModelObjectWithChildren, StaplerProxy` + `@ExportedBean`. File `agent-pools/<name>/config.xml`.

| Field | Type | Default | Who may edit | Validation |
|---|---|---|---|---|
| `name` | `String` | — (immutable) | admin at creation | unique; `^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,63}$` (not starting with `.`, ≤ 64) |
| `description` | `String` | `""` | maintainer | plain text, escaped on display |
| `labels` | `String` (space-separated atoms) | `""` | maintainer | valid atoms; no protected label unless in `permittedProtectedLabels` (FR-030) |
| `executorsPerAgent` | `int` | 1 | maintainer | 1 ≤ n ≤ `maxExecutorsPerMachine` |
| `maxExecutorsPerMachine` | `int` | 8 | maintainer | 1 ≤ n ≤ 64 |
| `remoteRoot` | `String` | `null` ⇒ OS default (R-22) | maintainer | absolute path |
| `ceiling` | `int` | — (required) | **admin** | 1 ≤ n ≤ 10,000 |
| `retentionMinutes` | `int` | 10 | maintainer | 1 ≤ n ≤ 43,200 |
| `hook` | `AdmissionHook` (nullable) | `null` | maintainer (destination rule FR-035) | see §3 |
| `acceptsAgentsFrom` | `List<String>` (pool names) | empty | **admin** | existing pool names, not itself |
| `maintainers` | `List<MaintainerEntry>` | empty | **admin** | `type ∈ {USER, GROUP}`, `id` non-empty |
| `permittedProtectedLabels` | `List<String>` | empty | **admin** | label atoms |

Transient / owned collaborators:

- `TokenStore tokens` (§4), `MemberRegistry members` (§6), `ActivityLog activity` (§8), `UtilizationSeries utilization` (24 h ring buffer, 1,440 samples, not persisted), `volatile boolean deleted`.

Relationships: 1 pool → 0..n tokens; 1 pool → 0..n pool agents (via registry); pool → 0..n source pools (`acceptsAgentsFrom`, by name).

Derived/exported (`@Exported`): `name`, `description`, `labels`, `executorsPerAgent`, `ceiling`, `retentionMinutes`, `onlineCount`, `agentCount`, `utilization` (24 h), `hookConfigured` (boolean), `hookSecretSet` (boolean), `agents` (visibility 2), `bootstrap` (visibility 2), `activity` (visibility 2), `tokens` (visibility 2, `null` unless `hasMaintainerAccess()`).

Operations (each enforces the permission noted):

| Operation | Permission |
|---|---|
| create / delete pool | Overall/Administer |
| edit admin-only fields | Overall/Administer |
| edit other settings, test hook, create/revoke token, disconnect/remove agent, set *Keep* | maintainer or admin (`checkMaintainerAccess()`) |
| read Overview, Agents, Bootstrap (token placeholder), Activity (no hook bodies), API | Overall/Read |

Delete (FR-005): set `deleted = true` under the enrollment lock → revoke all tokens → for each member, `computer.disconnect(...)` and `Nodes.removeNode` → delete pool directory → remove from `AgentPoolSet`. Enrollments in flight fail at commit with 401 (pool gone ⇒ token unknown) and leave no node.

### MaintainerEntry

| Field | Type | Rule |
|---|---|---|
| `type` | `enum {USER, GROUP}` | — |
| `id` | `String` | matched with the security realm's `getUserIdStrategy()` / `getGroupIdStrategy()` |

## 3. AdmissionHook

Embedded in `AgentPool` (`config.xml`).

| Field | Type | Default | Rule |
|---|---|---|---|
| `url` | `String` | — | `http`/`https`; host must match `allowedHookDestinations` when saved by a non-administrator (FR-035) |
| `secret` | `hudson.util.Secret` (nullable) | `null` | stored encrypted; never rendered back — UI shows "set / not set" and an "unchanged" placeholder (FR-038) |
| `onUnreachable` | `enum {REFUSE, ALLOW}` | `REFUSE` | FR-034 |
| `savedByAdministrator` | `boolean` | `false` | set when the URL was last saved by an Overall/Administer user; then the configured origin is allowed even if not on the allow list (FR-035 "administrators may configure any destination"); redirect hops are always checked against the list; reset to `false` whenever a non-administrator changes the URL |

Runtime constants: total timeout 10 s, max 3 redirects, response parse limit 64 KB, display limit 2 KB (FR-036, FR-039).

## 4. EnrollmentToken

Stored in `agent-pools/<pool>/tokens.xml` as `TokenStore { List<EnrollmentToken> tokens; String defaultTokenId; }`.

| Field | Type | Notes |
|---|---|---|
| `id` | `String` (UUID) | stable identifier |
| `prefix` | `String` (6 chars) | first 6 characters of the value, shown in UI, used by `revoke-enrollment-token` |
| `hash` | `String` (hex SHA-256 of value) | for every token |
| `encryptedValue` | `hudson.util.Secret` | **only** for default tokens; `null` otherwise (FR-014, FR-016) |
| `note` | `String` | ≤ 256 chars, plain text |
| `creator` | `String` | user id, or `SYSTEM` for automatic default tokens |
| `createdAt` | `long` (epoch ms) | |
| `expiresAt` | `long` (epoch ms) | `createdAt + {1h, 24h, 7d}`; never > 7 d (FR-013) |
| `maxUses` | `int` | 1 … `pool.ceiling` (default token: ceiling at creation, re-capped to current ceiling at check time) |
| `uses` | `int` | successful enrollments only |
| `revokedAt` | `Long` (nullable) | revoked when non-null |
| `revokedBy` | `String` (nullable) | |
| `isDefault` | `boolean` | |

Transient: `pendingUses` (`int`, reservations in flight, §R-10).

Validation: `uses + pendingUses < effectiveMaxUses` to reserve; lifetime choice must be one of `1h`, `24h`, `7d` (CLI also accepts `1d` = `24h`); anything else ⇒ error listing allowed lifetimes (US-3 #3).

### Token state machine

```text
            create
              │
              ▼
          ┌────────┐  uses == maxUses  ┌──────────┐
          │ ACTIVE ├──────────────────►│ USED_UP  │
          └─┬───┬──┘                   └────┬─────┘
   revoke   │   │ now ≥ expiresAt           │ revoke / expiry
            ▼   ▼                           ▼
     ┌─────────┐ ┌─────────┐          (REVOKED / EXPIRED)
     │ REVOKED │ │ EXPIRED │
     └────┬────┘ └────┬────┘
          └─── purge after 7 days (DefaultTokenRotation) ───► removed from tokens.xml
```

Only `ACTIVE` accepts enrollments. `REVOKED`, `EXPIRED`, unknown and wrong-pool all map to 401 `unauthorized`; `USED_UP` maps to 409 `token_used_up` (only after a successful hash match on the addressed pool).

Default-token rotation: when `default.expiresAt - now < 24h` → create new default (7 d, `maxUses = ceiling`), set `defaultTokenId`, previous default stays `ACTIVE` until its own expiry but loses `encryptedValue` once it is no longer the current default (FR-014 non-recoverability for non-current tokens), Activity `token.rotated`.

## 5. PoolAgent (node type)

`public final class PoolAgent extends hudson.model.Slave` — persisted by core as `$JENKINS_HOME/nodes/<name>/config.xml`.

| Inherited setting | Value |
|---|---|
| `launcher` | `JNLPLauncher` with `webSocket = true`, work dir enabled |
| `mode` | `Node.Mode.EXCLUSIVE` (FR-003) |
| `numExecutors` | requested executors or `pool.executorsPerAgent` (FR-031) |
| `labelString` | composed labels (R-14) |
| `remoteFS` | pool remote root / OS default |
| `retentionStrategy` | `AgentPoolRetentionStrategy` |
| `nodeDescription` | `"Pool agent of <pool>"` |

Own field: `PoolMembership membership` (§6). Descriptor: `isInstantiable() == false`.

## 6. PoolMembership and MemberRegistry

`PoolMembership` (on the node, XStream-persisted with it):

| Field | Type | Notes |
|---|---|---|
| `pool` | `String` | pool name |
| `tokenId` | `String` | token used for the latest enrollment (FR-017 bulk removal uses this) |
| `tokenNote` | `String` | denormalised for the Agents tab |
| `enrolledAt` | `long` | latest enrollment |
| `firstEnrolledAt` | `long` | first enrollment |
| `facts` | `Map<String,String>` | ≤ 50 entries, keys `[A-Za-z0-9_.-]{1,64}`, values ≤ 256 chars, plain text |
| `machineLabels` | `List<String>` | labels reported by the machine (for recomposition on pool label change) |
| `hookLabels` | `List<String>` | labels granted by the hook |
| `os`, `arch`, `javaVersion`, `hostname` | `String` | reported |
| `keep` | `boolean` | *Keep* flag (FR-040/041) |
| `firstBuildRecorded` | `boolean` | metric "enrollment → first build" |
| `offlineSince` | `transient long` | maintained by `ComputerListener` |

`MemberRegistry` (`agent-pools/<pool>/members.xml`): `Set<String> agentNames`. **Authoritative** (R-04). A node is "an agent of pool P" iff `node instanceof PoolAgent && P.members.contains(name) && node.membership.pool.equals(P.name)`.

### Pool agent lifecycle

```text
  enroll (new name)                  enroll (same pool, offline)
 ───────────────►  ENROLLED/OFFLINE ◄──────────────────────────┐
                       │   ▲                                    │
          agent connects│   │ disconnect / machine dies         │
                       ▼   │                                    │
                     ONLINE ┘   enroll while ONLINE ⇒ 409, no change
                       
  OFFLINE ── offline > retention ∧ ¬keep ∧ idle ──► REMOVED (Activity: agent.removed.retention)
  any     ── maintainer remove / token bulk remove / pool delete ──► REMOVED
  OFFLINE ── enroll with token of pool B that accepts A ──► member of B (Activity in A and B: agent.moved)
  OFFLINE ── enroll with token of pool B that does not accept A ──► 409 pool_move_not_permitted
```

## 7. IssuedNamesLedger

`agent-pools/issued-names.xml`: `Map<String name, IssuedName{pool, firstIssuedAt, lastIssuedAt}>`. Written at commit whenever a connection secret is returned. Read by `AgentPoolIssuedNameMonitor` (an `AdministrativeMonitor`) and a `NodeListener` that warns when a non-pool node with a ledger name is created (R-05). Entries are dismissible by administrators.

## 8. ActivityEntry and ActivityLog

`ActivityLog`: newest 5,000 entries in memory (`ArrayDeque`), JSON Lines file `agent-pools/<pool>/activity.log` (append + flush per entry, compacted at 10,000 lines). `@ExportedBean`.

| Field | Type | Visibility |
|---|---|---|
| `timestamp` | `long` | Overall/Read |
| `type` | `enum` (below) | Overall/Read |
| `actor` | `String` (user id, `token:<prefix>` or `SYSTEM`) | Overall/Read |
| `agent` | `String` (nullable) | Overall/Read |
| `tokenNote`, `tokenCreator` | `String` | Overall/Read |
| `sourceAddress` | `String` | Overall/Read |
| `reason` | `String` (error code + message) | Overall/Read |
| `details` | `Map<String,String>` (facts, dropped labels, from/to pool, hook status, hook latency ms) | Overall/Read |
| `hookResponseBody` | `String` (≤ 2 KB, only for non-2xx/unparseable) | **maintainer/admin only** (FR-044) |

Types: `ENROLLED`, `RE_ENROLLED`, `REFUSED`, `HOOK_CALLED`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `TOKEN_ROTATED`, `AGENT_REMOVED`, `AGENT_MOVED_IN`, `AGENT_MOVED_OUT`, `NAME_COLLISION`, `LABELS_DROPPED`, `SETTINGS_CHANGED`, `KEEP_CHANGED`.

Throttled (429) requests are *not* logged per request (to keep brute force from flooding the log); a single `REFUSED/throttled` entry per source per minute is written.

## 9. EnrollmentRequest / EnrollmentResponse (transient)

Wire formats are defined in [contracts/enrollment-api.md](./contracts/enrollment-api.md).

`EnrollmentRequest` validation (FR-033, edge cases): body ≤ 64 KB and valid JSON object; `name`, `hostname`, `os`, `arch`, `javaVersion` strings ≤ 256 chars; `labels` array or space-separated string, ≤ 50 atoms, each a valid atom; `executors` integer 1 … `pool.maxExecutorsPerMachine`; `facts` object ≤ 50 entries; unknown fields ignored. Any violation ⇒ 400, no state change, no token use.

`Reservation` (in-memory, R-10): `{pool, tokenId, name, kind ∈ {NEW, RETURNING, MOVE}, sourcePool?}` held in `EnrollmentService.pendingByName`; increments `pool.pendingNew` (NEW/MOVE) and `token.pendingUses` (all kinds); always released in `finally`.

## 10. AgentPoolMetrics (transient)

Counters/histograms listed in research R-18; no persistence.

## Requirement traceability

| Entity | Requirements |
|---|---|
| AgentPoolsConfiguration | FR-008, FR-030, FR-035 |
| AgentPool | FR-001–FR-006, FR-009, FR-010, FR-029 |
| AdmissionHook | FR-022, FR-034–FR-039 |
| EnrollmentToken / TokenStore | FR-012–FR-017, FR-021 |
| PoolAgent / PoolMembership / MemberRegistry | FR-003, FR-023, FR-026–FR-031, FR-040, FR-041 |
| IssuedNamesLedger | FR-028 (residual-risk mitigation) |
| ActivityLog | FR-044 |
| AgentPoolMetrics | FR-045 |
