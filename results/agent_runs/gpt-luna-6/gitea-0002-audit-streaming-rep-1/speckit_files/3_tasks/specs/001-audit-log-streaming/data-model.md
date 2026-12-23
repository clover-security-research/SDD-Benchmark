# Data Model: Audit Log and Compliance Streaming

The feature extends the existing `audit_event` model in `models/audit`. Existing actor, scope, origin, message, IP address, timestamp, and metadata fields remain compatible. Event payloads are redacted before persistence and are immutable through normal application paths.

## Audit event

An attributable record of a privileged action or another action selected by audit policy.

| Field | Meaning and validation |
| --- | --- |
| `id` | Stable, unique event identity. Assigned once and included unchanged in API results, exports, and every delivery attempt. |
| `timestamp` | UTC event time. Indexed for time filtering and retention. |
| `action` | Stable action-catalogue key; must be registered for privileged-action events. |
| `outcome` | `success`, `denied`, or `failed`; required for covered privileged attempts. |
| `actor` | Snapshot of actor type, database ID where available, and display name at event time. Include credential class/ID when known, never credential material. |
| `impersonator` | Optional snapshot of the administrator acting for the actor. |
| `target` | Snapshot of the affected entity type, ID where available, and display name at event time. |
| `scope` | Tenant boundary, either instance or organization; organization events carry the organization ID. Read authorization uses this field, not target metadata. |
| `origin` | Existing origin classification such as UI, API, CLI, or system. |
| `source_address` | Client source address when available; empty for non-request work. |
| `context` | Structured action context, including relevant request parameters and affected fields. Sensitive names are recursively replaced with `***` using case-insensitive matching before storage. |
| `previous_hash`, `event_hash` | Link to the previous event and digest of the canonical redacted event representation. Used by integrity validation. |

### Relationships and state

- An event belongs to one audit scope and can have a distinct target.
- An event has zero or more delivery rows, at most one for each destination selected when the event was recorded.
- Event IDs and payloads do not change during retry or delivery to another destination.
- Records older than the active retention age may be deleted only when no active legal hold matches. Integrity checkpoints are retained when event payloads are purged.
- Query order is deterministic by `(timestamp, id)`; exports capture a maximum event ID before reading pages.

## Stream destination

A trusted receiver owned either by the site or one organization.

| Field | Meaning and validation |
| --- | --- |
| `id` | Stable database identity. |
| `scope_type`, `scope_id` | `instance` with no organization ID, or `organization` with its organization ID. |
| `format` | `ndjson_https` or `rfc5424_tls_syslog`. |
| `endpoint` | HTTPS URL or TLS syslog host/port. Enforce secure scheme, destination validation, and instance egress policy. |
| `authentication` | Optional encrypted credential/configuration. Never returned to API/UI after save or included in errors. |
| `active` | Whether events should be routed to the destination. |
| `owner_id`, timestamps | Administrator who created/updated the receiver and change times. |
| `health_status`, `last_success_at`, `last_failure_at`, `last_error` | Operational status visible only to the administrator responsible for this destination. `last_error` must exclude secrets. |

## Delivery outbox row

Durable per-event/per-destination work item used to retry delivery after temporary failures and process restarts.

| Field | Meaning and validation |
| --- | --- |
| `id` | Queue item identity. |
| `event_id`, `destination_id` | References an event and destination; unique as a pair. |
| `status` | `pending`, `delivered`, or `failed` (retryable failure remains pending with a scheduled time). |
| `attempt_count`, `next_attempt_at`, `last_attempt_at` | Bounded exponential retry state. |
| `delivered_at` | Set only after receiver acceptance. |
| `last_error` | Sanitized diagnostic, never including authorization values or unredacted payload data. |

The outbox row is created with the event routing decision. Site destinations receive every event; an organization destination receives only events whose scope is that organization. A receiver can see duplicates after ambiguous failures and deduplicates by `event_id`.

## Audit policy

Site-wide policy held in persisted audit settings; the operator opt-in remains `[audit].RECORD_OUTPUT`.

- **Retention age**: defaults to 365 days; zero means keep records indefinitely, matching the existing audit retention setting semantics. Cleanup runs through the existing cron framework.
- **Sensitive field names**: case-insensitive names applied recursively to maps and arrays. Defaults cover common password, token, secret, and private-key fields. The replacement is `***`.
- **Integrity enabled**: true by default while audit recording is enabled. Disabling requires a site administrator and creates an audit event.
- **Service-account designation**: per-user status managed by a site administrator. Routine non-privileged actions are omitted; privileged actions and designation changes are retained.

## Legal hold

A site-administered exemption from age-based cleanup.

| Field | Meaning and validation |
| --- | --- |
| `id` | Stable hold identity. |
| `organization_id` | Optional organization criterion. |
| `user_id` | Optional user criterion; matches an event whose actor or target is that user. |
| `from`, `until` | Optional UTC half-open time interval `[from, until)`; if both are present, `from` must precede `until`. |
| `created_by`, `created_at` | Site administrator and creation time. |
| `lifted_by`, `lifted_at` | Optional site administrator and time that the hold was lifted. |

All criteria specified on one hold must match an event. Any active matching hold exempts the event. Lifting a hold does not immediately delete records; expired unheld rows become eligible during the next cleanup run.

## Integrity checkpoint and check result

- **Checkpoint**: The last covered event ID, chain head digest, and checkpoint timestamp. Checkpoints remain after retention removes old event payloads so the remaining chain can be checked against previously recorded state.
- **Check result**: Check time, requesting site administrator, status, first mismatched/missing sequence ID when found, and a concise error category. The latest failure remains visible until a later valid check or an administrator resolves the issue.

## Validation invariants

- Store actor/target/scope names as event-time snapshots; do not resolve historical labels from live user or repository rows when rendering an event.
- Redaction occurs before storing the event or generating any derived stream payload. The same redacted event representation is used by the UI, API, NDJSON export, and stream transports.
- Site readers can query all scopes. Organization readers can query only their organization; handlers and model query construction enforce the scope predicate on every list and export path.
- Organization destinations cannot be attached to another organization, and cannot receive unrelated events.
- Destination configuration accepts only secure supported protocols and passes Gitea's egress policy. Credentials are encrypted at rest.
- Active hold matching exempts an event independently of retention age; no hold or organization-management operation is exposed to organization administrators.
