# Change Events Data Model

This model describes the durable backend records. API representations are in [contracts/change-events.openapi.yaml](contracts/change-events.openapi.yaml), and the source provisioning representation is in [contracts/source-provisioning.schema.json](contracts/source-provisioning.schema.json).

## Entities

### Change source

An organization-owned integration configuration. Source credentials are referenced through Grafana's encrypted secrets service and are never returned by list or read operations.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Stable, unique source identifier. |
| `orgId` | integer | Owning organization; required and immutable. |
| `name` | string | Required, non-empty, unique within the owning organization. |
| `sourceType` | enum | `github`, `gitlab`, `argocd`, or `generic`; controls setup guidance and sample payloads, not accepted parser formats. |
| `defaultLabels` | map of string to string | Applied to every event; matching delivery keys override source defaults. |
| `dashboardUIDs` | string array | Optional references used to enable the Changes annotation by default. These do not restrict event visibility. |
| `folderUIDs` | string array | Optional references used to enable the Changes annotation by default. These do not restrict event visibility. |
| `destinationOrgIDs` | integer array | Includes the owning organization implicitly; additional destinations must be selectable by the caller or provisioned by a server administrator. |
| `quietEnabled` | boolean | Defaults to `false`. |
| `quietWindow` | duration | Defaults to 15 minutes; must be positive and no greater than two hours. |
| `enabled` | boolean | If false, new deliveries are rejected as unavailable. |
| `lifecycleState` | enum | `active`, `disabled`, `deleted`, or `purged`. `deleted` is recoverable and continues delivery processing. |
| `stateBeforeDelete` | enum | Preserves enabled/disabled state for restoration. |
| `deletedAt`, `purgeAt` | timestamp | Set on soft-delete; purge no sooner than 30 days later under the default configuration. |
| `deliveryTokenHash` | bytes | Hash of the random source-specific URL token, used for lookup; never expose the URL in logs. |
| `signingSecretRef`, `enrichmentCredentialRef` | string | References to encrypted secret values. Rotation maintains current and previous signing secret refs until the overlap expires. |
| `credentialVersion`, `previousCredentialExpiresAt` | integer, timestamp | Credential generation and optional 24-hour overlap deadline. |
| `createdBy`, `updatedBy`, timestamps | identity, timestamps | Lifecycle attribution and concurrency/audit support. |

### Change event

One authenticated, supported, normalized delivery. It is canonical across destination organizations; visibility is represented by destination mappings rather than duplicate event rows.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Stable ID used by event-detail links and quiet-period references. |
| `sourceUID`, `sourceOrgID` | string, integer | Originating source and owning organization. |
| `format` | enum | `github`, `gitlab`, `argocd`, or `generic`; determined from authenticated request headers/body. |
| `kind` | enum | `deploy_started`, `deploy_finished`, `deploy_failed`, `rollback`, `configuration_change`, `feature_flag_change`, or `custom_change`. |
| `eventTime`, `receivedAt` | timestamp | Provider occurrence time and Grafana receipt time. Both are retained for delay measurement and display. |
| `message` | string | Human-readable summary; may be empty only if a supported provider adapter supplies another useful title. |
| `deploymentID` | nullable string | Correlation key for deployment lifecycle events; absence prevents start/finish correlation. |
| `labels` | map of string to string | Merged source defaults and delivery labels. No service label means applicable to all services covered by the source. |
| `links` | array of URI objects | Repository, commit, deployment, release, and pull/merge request links when present. |
| `commits` | array of commit references | Commit ID/URL plus enrichment status and any provider-returned title, author, diff size, and pull/merge request context. |
| `author` | nullable object | Delivery author identity when available. |
| `enrichmentStatus`, `enrichmentError` | enum, nullable string | `pending`, `complete`, `partial`, `unavailable`, or `disabled`; user-facing error detail must not include credentials. |
| `providerDeliveryID` | nullable string | Provider or generic event identity used for source-scoped idempotency. |
| `rawBody` | bytes/text | Exact authenticated request body retained for event detail and replay guidance; bounded by the 1 MiB intake limit and event retention. Never write to logs or metrics. |
| `payloadDigest` | bytes | Digest for short-window duplicate detection when the provider lacks an identifier. |

### Event destination

Join from one canonical `ChangeEvent` to an organization allowed to read it.

| Field | Type | Rules |
|---|---|---|
| `eventUID` | string | References a canonical event. |
| `orgID` | integer | Owning organization or configured additional destination. |
| `sourceUID` | string | Denormalized for source-scoped filtering and cleanup. |
| `createdAt` | timestamp | Destination visibility begins after the event transaction commits. |

The destination row is unique on (`eventUID`, `orgID`). Event queries must constrain this mapping to the caller's active organization and still apply annotation-read authorization. Destination organizations persist independently of the creator's current memberships.

### Delivery receipt

Tracks deduplication for retried provider requests without retaining a second event payload.

| Field | Type | Rules |
|---|---|---|
| `sourceUID` | string | Source scope. |
| `deliveryKey` | string | Provider delivery ID, signed generic event ID, derived Argo event ID, or short-lived digest fallback. |
| `eventUID` | nullable string | Event created for this authenticated supported delivery; unsupported recognized deliveries have no event. |
| `receivedAt`, `expiresAt` | timestamp | Support bounded retry deduplication and retention cleanup. |

Unique constraint: (`sourceUID`, `deliveryKey`). A duplicate request is acknowledged consistently with the original accepted request and never creates another event or quiet period.

### Deployment quiet period

Durable desired state for the alert silences generated by one source/deployment pair.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Stable ID for the logical quiet period. |
| `sourceUID`, `deploymentID` | string, nullable string | Source and optional deployment correlation key; when no deployment ID exists, use the opening event UID so the configured quiet window expires without later correlation. |
| `startEventUID`, `lastStartEventUID` | string | Originating and most recent extension events. |
| `startsAt`, `endsAt` | timestamp | Extension moves `endsAt` from the new event time by the configured source window, capped at two hours. Finish/failure sets the end to processing time. |
| `state` | enum | `pending`, `open`, `closed`, or `error`; reconciler retries pending/error destinations. |

### Quiet-period destination

Records the per-organization Alertmanager side effect for one quiet period.

| Field | Type | Rules |
|---|---|---|
| `quietPeriodUID`, `orgID` | string, integer | Unique pair; one result per destination organization. |
| `silenceID` | nullable string | Alerting silence ID returned by the existing silence store. |
| `desiredState`, `appliedState` | enum | Reconciliation compares desired and applied state and retries failures idempotently. |
| `lastError`, `updatedAt` | nullable string, timestamp | Operational state; redact secrets and limit detail. |

The silence matchers use the event's merged user-defined labels. Store source/deployment identity and event link in the silence metadata/comment used by the quiet-period management view.

### Source audit entry

Append-only record of source lifecycle changes.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Unique audit entry. |
| `sourceUID`, `orgID` | string, integer | Source and owning organization. |
| `action` | enum | `created`, `updated`, `disabled`, `deleted`, `restored`, or `credential_rotated`. |
| `actorID`, `actorUID` | nullable identity fields | Authenticated user or provisioning identity. |
| `occurredAt` | timestamp | Server-side time. |
| `changeSummary` | JSON object | Non-secret changed field names and credential version only; never include secret values, delivery URL tokens, or full event payloads. |

## Relationships

- One source owns many events, delivery receipts, quiet periods, and audit entries.
- One event has one canonical source and one or more event-destination rows.
- One event may open or extend one deployment quiet period; an event without a deployment ID opens a one-shot period for the configured source window. Each quiet period has one per-organization quiet-period destination for every organization receiving quiet behavior.
- A deleted source remains queryable and accepts deliveries until `purgeAt`; permanent source purge removes source configuration, credentials, receipts, and linked operational state according to retention policy, while normal event cleanup follows annotation retention.

## State transitions

```text
active <-> disabled
active/disabled -> deleted (verified deliveries continue for recovery window)
deleted -> prior enabled/disabled state (restore)
deleted -> purged (after retention deadline)

quiet period: pending -> open -> closed
                           \-> error -> open/closed after reconciliation
```

Credential rotation creates a new current credential and marks the former credential valid until its 24-hour expiry. After expiry the former credential is removed. Source disablement takes effect before webhook parsing or event creation.

## Validation and invariants

- Enforce per-organization source limits and per-source delivery rate limits transactionally/atomically; configured source limit zero means unlimited.
- Keep source names unique within an owning organization; enforce valid source type, non-empty labels, known event kind, positive event timestamps within provider-specific tolerance, configured quiet-window bounds, and destination authorization.
- A caller can list source settings only with source-read permission. Credentials never appear in source read/list output and are revealed once only at creation or rotation.
- Event reads require annotation-read access for the active organization and an event-destination mapping to that organization. The canonical event's owning organization is not sufficient to expose it to other organizations.
- Preserve original hand-created annotation rows and definitions. Change event annotation projections are read-only and cannot be edited or mass-deleted through the legacy annotation API.
- Raw bodies, secret values, and delivery URL tokens are excluded from logs, metric labels, and audit summaries.
