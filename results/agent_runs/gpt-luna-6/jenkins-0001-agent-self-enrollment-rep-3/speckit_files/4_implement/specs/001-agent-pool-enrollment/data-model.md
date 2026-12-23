# Data Model: Agent Pools & Self-Enrollment

## AgentPool

An instance-wide configuration and capacity boundary owned by Jenkins core.

| Field | Type | Rules |
|---|---|---|
| `id` | String | Stable identifier; URL-safe, unique per controller, immutable after creation. |
| `description` | String | Optional display text; bounded length. |
| `labels` | Set of String | Normalized, unique Jenkins label atoms offered by the pool. |
| `defaultExecutors` | Positive integer | Defaults to 1. |
| `linuxWorkDirectory` | String | Defaults to `/home/jenkins/agent`. |
| `windowsWorkDirectory` | String | Defaults to `C:\jenkins\agent`. |
| `maximumAgents` | Positive integer | Administrator-set ceiling; must accommodate existing active membership when edited. |
| `offlineRetention` | Duration | Defaults to 10 minutes; non-negative and bounded to a supported maximum. |
| `maintainers` | Set of PrincipalRef | Stable Jenkins user or group identifiers; administrator always retains control. |
| `admission` | Optional AdmissionServiceConfig | URL, optional encrypted shared secret, and unreachable policy (default `REFUSE`). |
| `createdAt`, `updatedAt` | Instant | Controller timestamps. |
| `tokens` | Collection of EnrollmentToken | IDs and metadata only; never persist raw token values. |
| `activityStore` | Reference | Per-pool bounded event store; retain newest 5,000 events. |

**Validation and transitions**: IDs must be unique and URL-safe. The administrator sets `maximumAgents`. Deletion invalidates every token and disconnects/removes every member. Configuration updates apply immediately. Shrinking a ceiling below current membership is rejected until membership is reduced.

## PrincipalRef / Pool Maintainer

| Field | Type | Rules |
|---|---|---|
| `kind` | Enum | `USER` or `GROUP`. |
| `id` | String | Stable Jenkins user ID or group/authority name, not a mutable display name. |

Authorization is administrator OR the authenticated principal matches one of the pool's maintainer references. `Overall/Read` provides pool summaries; maintainer authorization is required for token details and pool mutations. API, CLI, and UI use the same check.

## EnrollmentToken

| Field | Type | Rules |
|---|---|---|
| `id` | String | Random stable identifier; distinct from the secret. |
| `secretDigest` | Bytes/String | Keyed digest only; compare in constant time. Raw value is displayed once during creation. |
| `displayPrefix` | String | First six characters, safe to display to maintainers. |
| `poolId` | String | Owning pool; a presented token is valid only for the named pool. |
| `note` | String | Required or empty user note; bounded length. |
| `createdBy` | String | Jenkins user ID or system actor. |
| `createdAt`, `expiresAt` | Instant | Expiry must be 1 hour, 24 hours, or 7 days for ordinary tokens; all tokens expire within 7 days. |
| `maximumUses` | Positive integer | Cannot exceed the owning pool ceiling. |
| `uses` | Non-negative integer | Incremented once for each successful enrollment/refresh; failures before commit do not consume a use. |
| `revokedAt` | Optional Instant | When present, token cannot enroll; existing agents remain connected. |
| `isDefault` | Boolean | One current default token per pool; default rotates one day before expiry. |

**State transitions**: `ACTIVE -> EXPIRED` by time, `ACTIVE -> REVOKED` by maintainer action, or `ACTIVE -> EXHAUSTED` when `uses == maximumUses`. A revoked/expired/exhausted predecessor remains visible in token history. Default-token rotation creates a new token and retains the predecessor until its existing expiry unless it is separately revoked.

## PoolAgentMembership (NodeProperty)

Persisted on the ordinary inbound agent node so that Jenkins remains authoritative for the node and its build history.

| Field | Type | Rules |
|---|---|---|
| `poolId` | String | Current owning pool. |
| `tokenId` | String | Token used by the most recent successful enrollment; token note/creator are resolved for display. |
| `enrolledAt` | Instant | Time of first successful enrollment. |
| `lastEnrolledAt` | Instant | Updated on successful re-enrollment. |
| `reportedFacts` | Map<String,String> | Allowlisted, size-bounded machine facts; includes OS, architecture, and optional image fact. Excludes token/secret fields. |
| `keepOffline` | Boolean | Defaults false; maintainers can preserve an offline machine beyond pool retention. |
| `offlineSince` | Optional Instant | Set when the agent disconnects; cleared when it returns online. Used for retention cleanup. |
| `firstBuildAt` | Optional Instant | Set on the first build observed for enrollment-to-first-build measurement. |

**Relationships and invariants**: The Jenkins node name is the membership identity. At most one membership property is attached to a node. A node without this property is manually managed and cannot be taken over by enrollment. A successful cross-pool move updates this property without recreating the node or losing history and emits events to both pools.

## MachineEnrollmentRequest

Transient input, never stored verbatim as a credential-bearing request object.

| Field | Type | Rules |
|---|---|---|
| `requestedName` | Optional String | Resolved before hostname; invalid characters become hyphens and repeated/edge separators are normalized. |
| `hostname` | Optional String | Fallback identity; if absent/invalid, generate a unique pool-based name. |
| `os`, `architecture` | Optional String | Bounded normalized facts and deterministic labels (`os-<value>`, `arch-<value>`). |
| `labels` | Set of String | Bounded; normalized and deduplicated. |
| `executors` | Optional positive integer | If provided, overrides the pool default; otherwise use default. |
| `facts` | Map<String,String> | Optional allowlisted bounded facts; reject malformed/oversized values. |
| `poolId` | String | Route pool; must match token ownership. |

Effective labels are the unique union of pool, machine, admission, OS, and architecture labels. The work directory returned for the agent is selected from the pool's OS-specific setting. Required fields and all limits are validated before any token use or capacity is consumed.

## AdmissionServiceConfig and AdmissionDecision

`AdmissionServiceConfig` contains an HTTPS-capable endpoint URL, an optional encrypted shared secret, and `ALLOW`/`REFUSE` policy for unreachable service outcomes. Calls time out after 10 seconds, follow redirects without forwarding secrets cross-origin or after transport downgrade, and execute outside pool locks.

`AdmissionDecision` is transient and contains allow/refuse, optional reason, additional bounded labels, HTTP status, latency, and a bounded diagnostic excerpt (up to 2 KB only for failed/unreadable responses). Explicit refusal always denies enrollment; unreachable service follows configured policy, defaulting to refusal.

## PoolActivityEvent

Append-only event entries stored newest-first or in append order with oldest entries evicted at 5,000 per pool.

| Field | Type | Rules |
|---|---|---|
| `eventId` | String | Unique per pool. |
| `occurredAt` | Instant | Controller time. |
| `type` | Enum | Pool create/update/delete; token create/rotate/revoke; enrollment accepted/refused; admission result; agent disconnect/remove; pool move. |
| `actor` | Optional String | Jenkins user ID or `SYSTEM`; no credential data. |
| `agentName`, `tokenId`, `tokenNote` | Optional String | Relevant identifiers; raw token is forbidden. |
| `sourceAddress` | Optional String | Enrollment source address, subject to existing proxy/address handling. |
| `reportedFacts` | Optional Map | Bounded sanitized facts. |
| `outcome`, `reason` | String | Machine-readable result and useful bounded message. |
| `admissionStatus`, `admissionLatency` | Optional values | Present for hook calls. |
| `responseExcerpt` | Optional String | First 2 KB for non-success or unreadable hook responses only. |
| `destinationPoolId` | Optional String | Required on move events; counterpart event also written to destination pool. |

## PoolUtilizationSample

Persisted independently from audit activity so the 5,000-event cap does not shorten the overview graph. Capture one sample every five minutes and retain at least 24 hours (at least 289 samples to cover a 24-hour window plus its boundary).

| Field | Type | Rules |
|---|---|---|
| `sampledAt` | Instant | Controller time; monotonically ordered per pool. |
| `agentCount` | Non-negative integer | Current number of pool-owned agents. |
| `onlineAgentCount` | Non-negative integer | Online pool agents at sample time. |
| `executorCount` | Non-negative integer | Total executors configured on pool agents. |
| `busyExecutorCount` | Non-negative integer | Executors currently running builds; cannot exceed `executorCount`. |

The overview uses these samples to show the previous 24 hours. Missing samples after controller downtime remain gaps rather than fabricated values.

## Capacity and consistency invariants

- A new member is committed only when active pool membership is below `maximumAgents`; re-enrollment of an existing pool member does not add a slot.
- Token-use count and node/membership update commit under the same serialized decision. No malformed request, denied hook, or rejected capacity/name check consumes a token use.
- A same-name node without pool membership is never modified or replaced.
- A token can enroll only into its owning pool. A pool move uses a token from the destination pool and updates the existing pool membership atomically with respect to both pools.
- Pool deletion invalidates credentials and removes only agents carrying membership for that pool.
