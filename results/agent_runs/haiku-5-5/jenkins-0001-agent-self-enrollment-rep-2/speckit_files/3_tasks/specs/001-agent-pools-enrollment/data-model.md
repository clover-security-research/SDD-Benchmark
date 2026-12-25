# Data Model: Agent Pools & Self-Enrollment

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities follow the spec's Key Entities. Storage is described in research R-3. Names are Java type names in `jenkins.agents.pools` unless marked otherwise.

## AgentPool

Persisted at `$JENKINS_HOME/agent-pools/<name>/config.xml`.

| Field | Type | Rules | Source |
|---|---|---|---|
| `name` | string | URL-safe, unique, immutable after creation | FR-001 |
| `description` | string | free text | FR-001 |
| `labels` | set of string | valid node label syntax | FR-001, FR-022 |
| `executorsPerAgent` | int | default 1, ≥ 1 | FR-001, FR-023 |
| `remoteRoot` | string | default `/home/jenkins/agent`; Windows default `C:\jenkins\agent` | FR-001 |
| `agentCeiling` | int | ≥ 1; admin-only edit | FR-001, FR-002 |
| `retentionMinutes` | int | default 10, ≥ 0 | FR-001, FR-035 |
| `hookUrl` | string, optional | http or https | FR-001, FR-030 |
| `hookSecret` | `Secret`, optional | sent as a header | FR-001, FR-030 |
| `hookUnreachablePolicy` | enum `REFUSE` (default) or `ALLOW` | | FR-031, User Story 5 |
| `reservedLabels` | set of string | default empty | FR-029 |
| `maintainers` | set of users and groups | admin-only edit | FR-001, FR-002 |
| `defaultTokenId` | string | the current default token | FR-012 |

**Derived (not stored)**: `onlineCount`, `agentCount`, `utilization24h`. `agentCount` counts nodes with a `PoolAgentProperty` naming this pool (research R-3).

**State**: `active` (created) → `deleted` (removed, with cascades in FR-005).

**Concurrency**: one `ReentrantLock` per instance (research R-4). The token index is a copy-on-write snapshot.

## EnrollmentToken

Stored inside the pool's `config.xml` under `tokens` (or a sibling file; the choice is an implementation detail, but must hold no plaintext value).

| Field | Type | Rules | Source |
|---|---|---|---|
| `id` | string | random, internal, unique within the pool | |
| `note` | string | free text, shown everywhere | FR-007 |
| `sha256` | hex string (64 chars) | `SHA-256(token value)`; never the value | FR-009, NFR-004 |
| `prefix` | string (6 chars) | first six characters of the value, for display and for revocation by prefix | FR-009, Edge Cases |
| `creator` | user id | recorded at creation | US2, FR-036 |
| `createdAt` | instant | controller time | FR-009 |
| `expiresAt` | instant, or null | null only for CLI `--ttl 0`; 1 h / 24 h / 7 d otherwise | FR-007, FR-008 |
| `maxUses` | int | 1 ≤ maxUses ≤ agentCeiling, or unlimited only for the default token (limited by the ceiling) | FR-007, FR-012 |
| `uses` | int | incremented once per successful enrollment, including re-enrollments | FR-025 |
| `revokedAt` | instant, or null | set once; blocks all later enrollment | FR-010 |
| `isDefault` | bool | true for the pool's default token | FR-012 |

**Validation**:
- Token value: 32 random bytes, URL-safe base64, fixed prefix (research R-5).
- `maxUses` must not exceed `agentCeiling` at creation (FR-007).
- Revocation by prefix is refused when more than one token of the pool matches (Edge Cases).

**Status (derived)**: `revoked` if `revokedAt` set; `expired` if `expiresAt` passed; `used-up` if `uses ≥ maxUses`; otherwise `active`. Status drives FR-017 order: wrong pool and revoked and expired and uses are checked in that order at enrollment.

**State transitions**: `active` → `revoked` (terminal). `active` → `expired` (by time). `active` → `used-up` (by use count). Agents enrolled with a token are unaffected by any of these (FR-010).

**Default token rotation** (FR-012): a new default token is created one day before the current one expires. The previous default stays valid until its own `expiresAt`.

## PoolAgentProperty

`NodeProperty` attached to an ordinary agent (`DumbSlave`). Stored in the node's XML under `$JENKINS_HOME/nodes/`.

| Field | Type | Rules | Source |
|---|---|---|---|
| `poolName` | string | the owning pool | FR-021 |
| `tokenId` | string | token used for the latest enrollment | Pool Agent attributes |
| `tokenNote` | string | copied for display | FR-034 |
| `enrolledAt` | instant | latest enrollment time | FR-034 |
| `keep` | bool | default false | FR-035 |
| `facts` | map of string to string | reported facts, e.g. `cloud`, `instanceType`, `image` | FR-016 |
| `connectionSecret` | `Secret` | 256-bit random, replaced on each enrollment | FR-024, R-2 |
| `reportedLabels` | set of string | last report, kept to show the diff on re-enrollment | FR-022 |

**Invariants**:
- A node with `PoolAgentProperty` is a pool agent; no other node carries this property (FR-020).
- The node's labels equal `pool.labels ∪ reportedLabels∖reservedLabels ∪ hookLabels ∪ {os, arch}` (FR-022). This is recomputed on every enrollment.
- `keep` is cleared on removal of the node.

## EnrollmentRequest

Machine-to-controller JSON body (not persisted; see `contracts/enrollment-http.md`).

| Field | Type | Required | Rules |
|---|---|---|---|
| `name` | string | no | requested agent name; normalised (FR-018) |
| `hostname` | string | no | fallback name |
| `os` | string | yes | `linux`, `windows`, `macos` or other; used for remote root default |
| `arch` | string | yes | e.g. `amd64`, `arm64` |
| `javaVersion` | string | yes | recorded in facts |
| `labels` | array of string | no | self-reported; reserved labels rejected and logged |
| `executors` | int | no | positive; otherwise pool default |
| `facts` | object of string to string | no | free form |

## AdmissionHookRequest and AdmissionHookResponse

Outbound and inbound JSON for the hook. Contract in `contracts/admission-hook.md`. Not persisted, except that the status, headers and a bounded body are copied to an Activity entry.

## ActivityEntry

One JSON object per line in `$JENKINS_HOME/agent-pools/<pool>/activity.log`. Capped at 5,000 entries (FR-036).

| Field | Type | Notes |
|---|---|---|
| `at` | instant | controller time |
| `kind` | enum | `ENROLLED`, `REFUSED`, `HOOK_CALLED`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `AGENT_REMOVED`, `POOL_MOVE`, `RESERVED_LABEL_ATTEMPT`, `DEFAULT_TOKEN_ROTATED`, `POOL_DELETED` |
| `agent` | string, optional | resolved name; `requestedName` included when normalisation changed it (Edge Cases) |
| `tokenNote` | string, optional | |
| `tokenCreator` | string, optional | visible only to maintainers and administrators (FR-041) |
| `sourceAddress` | string, optional | visible only to maintainers and administrators (FR-041) |
| `facts` | object, optional | reported facts |
| `reason` | string, optional | refusal reason |
| `hookStatus` | int, optional | HTTP status of hook call |
| `hookLatencyMs` | int, optional | |
| `hookBody` | string, optional | first 2 KB, only for non-2xx or unparseable answers (FR-037); visible only to maintainers and administrators (FR-041) |
| `movedFrom` / `movedTo` | string, optional | `POOL_MOVE` only |

**Masking rule** (NFR-004): no entry contains a token value, a connection secret or a hook secret. Only the six-character prefix may appear.

## Relationships

- AgentPool 1 — * EnrollmentToken (per pool; revocation scope).
- AgentPool 1 — * ActivityEntry (per pool).
- AgentPool 1 — * Node with PoolAgentProperty (via `poolName`; the node itself is an ordinary `DumbSlave`).
- EnrollmentToken 1 — * PoolAgentProperty (by `tokenId`; the latest enrollment only, so agents enrolled earlier keep working after revocation, FR-010).
- AdmissionHook is an external service configured on AgentPool; it has no stored state.

## Lifecycle: enrollment (summary)

1. Token lookup by SHA-256 (no lock). Unknown, wrong pool, revoked, expired or used up → refusal (401/409) with a rate-limit count for unknown tokens.
2. Pre-check ceiling (no lock). Full → 409.
3. Hook call (no lock), if configured. Refuse → 403; unreachable → 503 or allow per policy.
4. Commit under the pool lock: re-validate token and ceiling; resolve name; create or update or move node; set `PoolAgentProperty` with a new secret; increment `uses`; append Activity. Re-check failure → 409 (hook still recorded).
