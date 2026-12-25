# Data Model: Audit Log & Compliance Streaming

Source entities: [spec.md](spec.md) "Key Entities". Storage decisions: [research.md](research.md). All changes ship in one migration registered as ID 370 in `modelmigration/v29/` (see `docs/development.md`, "Database migrations"). Existing rows are kept; new columns are nullable or have defaults so existing installs are unaffected while COMPLIANCE is off.

## Audit Event (extends `audit_event`)

Existing columns are unchanged: `id`, `action`, `actor_id`, `actor_name`, `actor_credential`, `impersonator_id`, `impersonator_name`, `scope_id`, `scope_type`, `scope_name`, `origin`, `message`, `metadata`, `ip_address`, `timestamp_unix`.

| Column | Type | Notes |
|---|---|---|
| `chain_hash` | VARCHAR(64), nullable | SHA-256 hex of previous hash plus canonical event bytes. Null when the chain is disabled at write time. |
| `prev_chain_hash` | VARCHAR(64), nullable | Hash of the preceding chained event; used by validation and as the anchor after purge. |

Identity: `id` is the stable unique ID (FR-007). It is used by the stream cursor, the export, and the receiver deduplication key.

Indexes added in the migration:

- `(scope_type, scope_id, timestamp_unix)` for organization and repository queries and holds (see research.md item 10)
- `timestamp_unix` already exists; `id` is the primary key

Validation rules:

- `action` must be a registered catalog action (`models/audit/action.go`)
- `metadata` holds only keys declared for the action; redacted values are stored as `***` (FR-004, FR-008)
- `message` length is capped at 255 runes (existing behavior)
- Rows are never updated or deleted individually (FR-037); only the retention purge deletes, with summary events written after it

## Audit Chain Head (new table `audit_chain_head`)

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | Single row with `id = 1` |
| `last_event_id` | BIGINT | ID of the last chained event |
| `last_hash` | VARCHAR(64) | Hash the next event links to |
| `anchor_event_id` | BIGINT, nullable | First retained event after a purge |
| `anchor_hash` | VARCHAR(64), nullable | Hash of the event before the anchor; validation starts from here |

State: the row is locked inside each write transaction when the chain is enabled. Enabling the chain on an existing install creates the row with `last_event_id = 0` and an empty hash, so the first chained event has `prev_chain_hash` empty.

## Stream Destination (new table `audit_stream_destination`)

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincr | |
| `owner_type` | VARCHAR | `site` or `organization` |
| `owner_id` | BIGINT | 0 for site; organization ID for org destinations (FR-028) |
| `kind` | VARCHAR | `https` or `syslog` |
| `address` | TEXT | Full URL (`https://...`) or `host:port` for syslog. Stored after the egress check. |
| `auth_credential` | TEXT, encrypted | Shared-secret header value or syslog client certificate reference. Never returned in responses or change-control events (FR-022). |
| `enabled` | BOOL | |
| `status` | VARCHAR | `healthy`, `failing`, `disabled`, `unchecked` (set by the probe, FR-026) |
| `last_success_unix` | BIGINT, nullable | Last acknowledged batch |
| `last_probe_unix` | BIGINT, nullable | |
| `created_unix`, `updated_unix` | BIGINT | |

Validation rules:

- `kind = syslog` requires TLS; `http://` URLs and unencrypted syslog are rejected on save (FR-020, spec US2 scenario 4)
- Address must pass `modules/egress` policy on save and before every delivery (FR-027)
- At most one site destination set is managed here; multiple site destinations allowed (FR-019)
- Org destination (`owner_type = organization`): at most one per organization (FR-028)

## Stream Delivery Position (new table `audit_stream_delivery`)

| Column | Type | Notes |
|---|---|---|
| `destination_id` | BIGINT PK | References `audit_stream_destination.id` |
| `last_event_id` | BIGINT | Cursor: last event acknowledged by the receiver |
| `failing_since_unix` | BIGINT, nullable | Set on first failure of a continuous outage; cleared on success |
| `warned_unix` | BIGINT, nullable | When the 7-day site-admin warning was raised (edge case) |
| `consecutive_failures` | INT | Drives exponential backoff |

State transitions for a destination:

```text
unchecked --probe ok--> healthy --delivery fails--> failing (failing_since set)
failing --delivery ok--> healthy (failing_since cleared; cursor advanced)
failing --failing_since older than 7 days--> failing, events kept in audit_event, warning raised
any --admin disables--> disabled (cursor frozen; no delivery)
disabled --admin enables--> healthy after next probe, delivery resumes at cursor
```

Events older than the cursor are never re-sent except on crash-before-acknowledge, which is the at-least-once case (receivers dedupe by `audit_event.id`, FR-024).

## Legal Hold (new table `audit_legal_hold`)

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincr | |
| `kind` | VARCHAR | `organization`, `user`, or `time_range` |
| `target_id` | BIGINT, nullable | Organization or user ID; null for time range |
| `start_unix`, `end_unix` | BIGINT, nullable | Time range bounds; null for org and user holds |
| `placed_by_id` | BIGINT | Site admin |
| `placed_unix` | BIGINT | |
| `lifted_by_id` | BIGINT, nullable | |
| `lifted_unix` | BIGINT, nullable | Active when null |

Coverage (spec Assumptions): an organization hold covers events scoped to that organization or its repositories; a user hold covers events where the user is actor or impersonator; a time-range hold covers events whose timestamp is in range. Several active holds can overlap (FR-031). A hold on a range already partly purged protects only the remaining events (spec edge case).

## Retention Policy (existing store, `models/system` settings)

| Key | Value | Default |
|---|---|---|
| `audit.retention_days` | int; 0 = indefinite | Indefinite when COMPLIANCE is on (spec Assumptions); `[audit] RETENTION_DAYS` otherwise |

A change writes a change-control event with the previous and new value and the actor (FR-034).

## Sensitive-Field List (existing store, `models/system` settings)

| Key | Value |
|---|---|
| `audit.sensitive_fields` | JSON array of lower-case names. Defaults: `password`, `token`, `secret`, `private_key`, `access_key`, `authorization`. |

Changes apply only to events written later (FR-011). Removing a default writes a change-control event (FR-010).

## Service Account Flag (extends `user`)

| Column | Type | Notes |
|---|---|---|
| `is_service_account` | BOOL, default false | Set only by site admins; every change writes a change-control event (FR-041) |

Effect on recording: routine, non-catalog actions by a flagged account are not recorded. Catalog (privileged) actions are always recorded (FR-042).

## Chain Validation Result (not stored)

Returned by the on-demand validation (FR-036) and shown to the admin:

| Field | Meaning |
|---|---|
| `events_checked` | Number of chained events verified up to the committed head |
| `status` | `valid`, `broken`, or `gap` |
| `first_problem_event_id` | ID of the first event where the chain breaks or the gap begins; null when valid |

Validation is read-only; its run is recorded as a change-control event (FR-038).

## Change-Control Events (catalog actions, not a new table)

Recorded through `audit.Record` as ordinary events in `audit_event`: sensitive-field change, retention change, hold placed or lifted, chain enabled or disabled, chain validation run, destination change (credential value redacted), service-account flag change, purge summary (FR-033). Each carries actor and previous and new values in metadata.
