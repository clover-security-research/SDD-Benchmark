# Data Model: Audit Log & Compliance Streaming

Models live in `models/audit`, except the `user` column. Schema changes are additive, in two migrations under `modelmigration/v29` (370 and 371 at the time of writing; use the next free numbers).

## `audit_event` (extended)

Existing columns keep their name, type and meaning. New columns are empty while compliance mode is off.

| Column | Type | Notes |
|---|---|---|
| `uuid` | varchar(36), index | Stable public identifier |
| `actor_type` | varchar(20), index | `user`, `service_account`, `actions`, `deploy_key`, `system`, `unknown` |
| `owner_org_id` | int64, index with `seq` | Owning organization at event time, 0 if none |
| `related_org_id` | int64, index with `seq` | Second organization of a completed transfer |
| `target_type`, `target_id` | index together | Defaults to the scope |
| `target_name` | varchar(255) | Name at event time |
| `seq` | int64, index | Position in the chain, 0 while pending |
| `record_mac` | varchar(64) | Covers all immutable columns above and the existing ones except `id` |
| `chain_mac` | varchar(64) | Links to the previous event |
| `predates_integrity` | bool | Recorded before protection applied |
| `intake_invalid` | bool | `record_mac` missing or wrong, or duplicate UUID, when sequenced |

Rules:

- Only `seq`, `chain_mac`, `predates_integrity` and `intake_invalid` change after insertion, once, by the sequencer. The activation pass is the only other writer.
- Deleting users, organizations or repositories never touches this table.
- Rows are deleted only by the cleanup.
- Additional indexes on `(actor_id, seq)` and `(timestamp_unix, seq)` support filtered paging.

```text
inserted (seq = 0) ──sequencer, ~1 s──▶ chained (seq > 0) ──cleanup──▶ removed, covered by a purge range
```

Queries, exports, streams and pages show chained events only, so order never changes after an event is visible.

## `audit_chain_state`

One row, `id = 1`. Updating it is the lock shared by the sequencer, cleanup, and hold and retention changes.

| Column | Notes |
|---|---|
| `chain_id` | UUID created on first activation |
| `key_fingerprint` | Detects a changed key |
| `head_seq`, `head_mac` | Last chained event |
| `state_mac` | Authenticates the head, the last checkpoint and `policy_mac` |
| `policy_mac` | Keyed digest of all retention and hold rows |
| `last_checkpoint_seq`, `last_checkpoint_unix` | Hourly checkpoint |
| `compliance_active` | Detects switching on and off between starts |
| `activation_cursor` | Resumes an interrupted activation |

## `audit_purge_range`

| Column | Notes |
|---|---|
| `from_seq`, `to_seq` | Contiguous removed range, `from_seq` indexed |
| `prev_mac`, `last_mac` | Chain value before the range and at its end |
| `oldest_unix`, `newest_unix` | Time range removed |
| `run_uuid`, `reported` | Groups ranges into one cleanup event |
| `mac` | Authenticates the row |

## `audit_intent`

| Column | Notes |
|---|---|
| `uuid` | Becomes the event's UUID |
| `match_key` | Hash of repository, ref, old and new commit ID for pushes, indexed |
| `event` | The redacted event as JSON |
| `expires_unix` | One hour after creation, indexed |

```text
created ──success──▶ event written, row deleted (one transaction)
        ──action failed──▶ row deleted
        ──expired──▶ event with outcome "unknown", row deleted
```

## `audit_stream`

| Column | Notes |
|---|---|
| `uuid` | Public identifier |
| `owner_org_id` | 0 for the instance, indexed |
| `name` | 1 to 100 characters, unique per owner |
| `type` | `https` or `syslog_tls` |
| `url` | `https://…`, or `syslog+tls://host:port` |
| `header_name`, `header_value_encrypted` | HTTPS only |
| `client_cert_encrypted`, `client_key_encrypted` | Both set or neither |
| `status` | `enabled`, `disabled`, `draining` |
| `cursor_seq` | Last delivered event |
| `drain_event_uuid`, `drain_until_unix` | Draining rows only |
| `last_success_unix`, `last_probe_unix`, `next_attempt_unix` | |
| `failing_since_unix`, `failure_count`, `notified_unix` | Reset on success |
| `last_error_category`, `last_error_detail` | Detail is for site admins only |
| `undelivered_removed` | Events lost to retention |

Validation:

- At most 5 destinations per owner, not counting draining rows.
- URL: no user info or fragment; no query for syslog. Syslog must name a port.
- Header name: a valid token; not `Host`, `Content-Type`, `Content-Length`, `Transfer-Encoding`, `Connection` or another hop-by-hop header. Header value: no control characters.
- A changed scheme, host or port requires all stored credentials to be entered again or removed.
- A new destination starts at the current head. Re-enabling, and a changed address, continue from `cursor_seq`.

```text
enabled ⇄ disabled          any change, disable or delete also creates:
   │                        draining ──event sent, or 10 minutes──▶ deleted
   └──delete──▶ deleted
```

Health shown to managers is derived: `healthy`, `retrying` (failing under 1 hour), `failing` (1 hour or more), `disabled`, `unknown` (nothing sent yet). Backlog is the number of matching events after the cursor, counted up to 10,000.

## `audit_retention_change`

Append-only, apart from cancelling.

| Column | Notes |
|---|---|
| `days` | 0 keeps events forever, otherwise at least the configured minimum |
| `created_by_id`, `created_by_name`, `created_unix` | |
| `effective_unix` | Now when lengthening, now plus 7 days when shortening |
| `cancelled_by_id`, `cancelled_unix` | Only before `effective_unix` |

The current age is the uncancelled row with the latest `effective_unix` that is not in the future, by `id` for ties, and never below the configured minimum. A new change cancels a pending one. Lengthening is judged against the current age, not the pending one.

## `audit_legal_hold`

| Column | Notes |
|---|---|
| `uuid` | Public identifier |
| `org_id`, `org_name`, `user_id`, `user_name` | 0 and empty when not restricted |
| `from_unix`, `until_unix` | 0 when open |
| `reason` | Required, up to 1,000 characters, site admins only |
| `placed_by_id`, `placed_by_name`, `placed_unix` | |
| `lift_by_id`, `lift_by_name`, `lift_requested_unix`, `lift_effective_unix` | Cleared when the lift is cancelled |

At least one of organization, user or time bound is required. The parts combine with AND. An event is covered when:

- the organization is its `owner_org_id` or `related_org_id`, **and**
- the user is its actor, impersonator, target or scope, **and**
- its time is within the bounds.

```text
active ──lift──▶ lift pending (still covers events) ──7 days──▶ lifted
   ▲──────cancel────────┘
```

Holds of a deleted organization or user stay in force.

## `audit_redaction_field`

`owner_org_id` (0 for the instance), `name` as entered, `normalized_name`; unique on owner and normalized name. Names are 2 to 100 characters. Built-in entries are constants and are not rows.

## `audit_verification`

| Column | Notes |
|---|---|
| `uuid`, `requested_by_id`, `created_unix`, `finished_unix` | |
| `from_seq`, `to_seq` | Range requested |
| `checkpoint_seq`, `checkpoint_mac` | Optional external checkpoint |
| `status` | `queued`, `running`, `passed`, `failed`, `error` |
| `verified_count`, `removed_count`, `unprotected_count` | |
| `failure_seq`, `failure_kind` | First inconsistency |
| `checkpoint_result` | `matched`, `mismatched`, `missing`, `not_checkable` |

`failure_kind` is one of `edited`, `missing`, `inserted`, `reordered`, `truncated`, `invalid_purge_range`, `invalid_state`. A job left running by a restart is started again.

## `audit_daily_stat`

`day` (UTC), `metric` and `value`, unique on day and metric. Metrics: `events`, `delivered`, `delivery_failed`, `queries`, `events_past_retention_held`, `events_held`.

## `user` (extended)

`is_service_account bool NOT NULL DEFAULT false`. Set only by site admins. It has no effect on permissions, sign-in or recording.
