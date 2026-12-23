# Data Model: Audit Log and Compliance Streaming

This design extends the existing `audit_event` table and adds audit-specific configuration and delivery records. The database remains the source of truth for accepted events, delivery state, retention decisions, and integrity evidence.

## Audit Event

Existing entity: `models/audit.Event` (`audit_event`).

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 | Existing primary key; public stable event identifier and delivery deduplication key. |
| `Action` | action string | Existing action code. |
| `ActorID`, `ActorName` | ID and snapshot | Existing denormalized actor. |
| `ActorType` | enum/string | Add explicit user, service, system, and unknown classification; unresolved actor is `unknown`, not an omitted actor. |
| `ActorCredential` | string | Existing credential reference; must be redacted if it contains a configured sensitive value. |
| `ImpersonatorID`, `ImpersonatorName` | optional ID and snapshot | Existing administrator acting as the actor. |
| `ScopeType`, `ScopeID`, `ScopeName` | enum, ID, snapshot | Existing affected instance, organization, repository, or user scope. Query authorization always supplies the permitted scope server-side. |
| `TargetType`, `TargetID`, `TargetName` | string, optional ID, snapshot | New first-class target fields to support target filtering without non-portable JSON queries. |
| `Origin` | enum/string | Existing UI, API, CLI, or system origin. |
| `Message` | string | Existing short human-readable summary; do not store secrets. |
| `Metadata` | JSON object | Existing relevant, recursively redacted context and affected fields. |
| `IPAddress` | string | Existing request source address. |
| `TimestampUnix` | UTC timestamp | Existing event time; retain stable `timestamp, ID` ordering for paging. |

**Validation and behavior**:

- Insert the required event before the mutation reports success. Use the same DB transaction as the mutation where available; propagate persistence errors from covered operations.
- Apply configured sensitive-field rules recursively and case-insensitively before serializing metadata or the event. Store only the redacted representation.
- Unknown actors have `ActorType=unknown` and an explicit display value, with zero actor ID allowed.
- Add target fields to filtering and serialization; retain existing event fields for compatibility.
- Instance-wide scope uses the existing system scope representation. Organization query paths always add the authorized organization ID to the database condition.

## Stream Destination

New entity stored in the Gitea database. One destination belongs either to the instance or to one organization.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 | Primary key. |
| `ScopeType`, `ScopeID` | enum and ID | Instance or organization scope; organization zero/other-scope IDs are rejected. |
| `Name` | string | Administrator-visible label. |
| `Kind` | enum | `https` or `syslog_tls`. |
| `Endpoint` | URL or host/port | HTTPS URL or TLS syslog receiver. Reject non-TLS schemes/transports. |
| `CredentialsEncrypted` | text | Encrypted via Gitea's existing secret helper. Never returned from API or rendered back to the browser. |
| `ClientCertificateEncrypted` | text, optional | Encrypted client certificate/private key when mutual TLS is configured. |
| `Enabled` | bool | Disabled destinations preserve config but receive no new events. |
| `CreatedBy`, `UpdatedBy` | user IDs | Actor for configuration changes; also recorded as audit events. |
| `CreatedUnix`, `UpdatedUnix` | timestamps | Configuration history. |
| `LastHealthAt`, `LastHealthStatus`, `LastHealthError` | timestamp/status/string | Most recent periodic probe result; error text is sanitized. |

**Validation and behavior**:

- Site administrators manage instance destinations; an organization owner manages only that organization's destination.
- Enforce HTTPS or TLS syslog, certificate verification, instance network policy, DNS/IP validation at connect time, bounded timeouts, and response-size limits.
- If an event belongs to an organization with a destination, create delivery work for both that destination and the instance destination when configured.
- Store credentials encrypted and do not include them in audit metadata, delivery diagnostics, responses, or logs.

## Delivery Outbox Record

New entity with one row per event and destination. It is created transactionally with the event/destination snapshot so restarts cannot lose delivery work.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 | Primary key. |
| `EventID` | int64 | Foreign/reference key to stable `AuditEvent.ID`. |
| `DestinationID` | int64 | Destination for this delivery. |
| `PayloadJSON` | JSON text | Redacted event snapshot captured when the outbox row is created; retained while pending so retries can continue after event-detail retention, then cleared on successful delivery. |
| `Status` | enum | Pending, delivered, or blocked by invalid configuration/network policy. Retryable failures remain pending with failure details. |
| `AttemptCount` | int | Number of attempted sends. |
| `NextAttemptUnix` | timestamp | Capped exponential-backoff schedule. |
| `LastAttemptUnix` | timestamp | Last send attempt. |
| `DeliveredUnix` | timestamp | Set on successful 2xx HTTPS response or accepted TLS syslog write. |
| `LastError` | string | Sanitized status/error; never includes credentials or payload data. |

**Validation and behavior**:

- Unique constraint on `(EventID, DestinationID)` prevents duplicate enqueue records.
- Retry delivery at least once; receiving systems use `EventID` to deduplicate. Do not drop pending rows solely because the retry count is high.
- Send batches as NDJSON lines for HTTPS; update each row consistently with the batch result. Each TLS syslog message maps to one event.
- Preserve pending delivery work when event details reach retention age. Retention can purge event details while the redacted outbox snapshot remains available for retry; clear that snapshot when delivery succeeds.
- Destination deletion must not erase delivery evidence. Stop new routing and preserve statuses for already-created work.

## Retention Policy

One site-wide singleton/configuration record with `RetentionDays`, `UpdatedBy`, and `UpdatedUnix`. Initial retention is 365 days; zero means no automatic expiry. Existing `[audit] RETENTION_DAYS` initializes the stored policy when no UI-managed value exists, and the administrator can change the policy through site management. The existing daily cron task performs cleanup.

## Legal Hold

New entity independent of event rows.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 | Primary key. |
| `ScopeType` | enum | Organization, user, or time range. |
| `ScopeID` | int64 | Organization/user ID; zero for a time-range-only hold. |
| `StartUnix`, `EndUnix` | timestamps | Optional inclusive UTC range; end is exclusive for stable interval semantics. |
| `Reason` | string | Required operator explanation; redact secrets and limit length. |
| `Active` | bool | Lifting a hold changes state and retains the row. |
| `CreatedBy`, `CreatedUnix`, `LiftedBy`, `LiftedUnix` | actor/time | Holds and lifts are auditable changes. |

**Validation and behavior**:

- A hold must specify a valid organization, user, or non-empty time interval.
- Any active hold matching an event exempts it from purge, including when multiple holds overlap.
- Test hold applicability and deletion in the same transaction used by cleanup to avoid a hold/purge race.
- Lifting a hold does not immediately purge data; expired events become eligible on the next scheduled cleanup.

## Sensitive-Field Rule

New site-scoped rule records with normalized, case-insensitive field name, active state, creator, and timestamps. Seed common credential names when compliance logging is enabled. A rule update is recorded as an audit event. A rule applies recursively to objects and arrays in metadata and to matching names in fields passed to exporters or stream serializers.

## Service-Account Classification

New records keyed by user ID with active state, classification actor, and timestamp. Mark/unmark operations generate audit events. Routine, non-security-impacting activity by a classified account follows the published exclusion policy. Access, configuration, visibility, secret, retained-data, and classification changes remain auditable. A service actor with no user row is not silently discarded.

## Integrity Evidence and Check Result

### Integrity evidence

New append-only sequence containing `Sequence`, `RecordType` (`event` or `retention_purge`), optional `EventID` and event timestamp, optional purge range/count and digest of the ordered event IDs, `PreviousHash`, `RecordHash`, and `CreatedUnix`. The canonical redacted event or purge marker is hashed together with the previous hash. Keep event evidence and purge markers after event details are purged.

- Allocate sequence and persist evidence serially in a DB transaction; enforce a unique sequence.
- Append a purge marker before deleting eligible event details.
- Validation checks sequence continuity and chain hashes; it recomputes event hashes while details exist and requires a matching purge marker for expired details. It reports the affected sequence/event/time range.
- The retained hash chain detects alteration when the evidence chain is intact. It does not protect against an operator who can rewrite both event and evidence tables; off-host signed checkpoints are outside this release.

### Integrity check result

New result record with check ID, requesting admin, start/completion timestamps, status, checked sequence range, and structured findings. The on-demand API returns this record and the management UI renders findings. Findings identify unexplained alterations/gaps separately from recorded retention purges.
