# Data Model

## audit_event (extended, existing table)
New columns (nullable/defaulted, migration 370):
- `actor_type` (varchar): user, service_account, token, runner, system, cli
- `scope_org_id` (int64, indexed): owning org for org/repo-scoped events (lets org queries use one index and survive org rename/delete)
- `chain_seq` (int64, unique when set), `chain_hash` (char 64), `prev_hash` is implicit (previous seq)
Existing: action, actor_id/name, actor_credential (type:id only, never value), impersonator, scope, origin, message, metadata (JSON, redacted), ip_address, timestamp_unix.
Rules: insert-only; message/metadata/context redacted before insert; old/new changes in `metadata.changes[field]={old,new}`.

## user (existing)
- `is_service_account` bool default false. Flag changes recorded (`user.service_account.set/unset`).

## audit_stream_destination
id, owner_type (site|org), owner_org_id (0 for site; unique for org), format (ndjson_https|syslog_tls), url, credential_enc (secret, write-only), headers (non-secret), enabled, health_status (unknown|healthy|failing), health_checked_unix, last_error (redacted), last_sent_seq, created/updated_unix, created_by.
Validation: scheme https or tls; passes egress policy on save; one per org; disabled when org deleted.

## audit_stream_outbox
seq (pk autoincr), destination_id (index), event_id, attempts, next_attempt_unix. Rows deleted once delivered; cap per destination (overflow ⇒ drop oldest + record `audit.stream.overflow` event with count).

## audit_legal_hold
id, scope_type (org|user|time_range), org_id, user_id, from_unix, to_unix (0 = open-ended), reason, created_by, created_unix, lifted_by, lifted_unix. Active = lifted_unix=0. Hold always beats retention.

## audit_chain_checkpoint
id, kind (start|purge), through_seq, through_hash, created_unix. Verification begins after the latest checkpoint.

## system_setting keys
`audit.retention_days`, `audit.sensitive_fields_extra` (JSON array). Built-in minimum list is code-defined and unioned at use, so cannot be removed.

## State transitions
- Destination health: unknown → healthy ⇄ failing (probe/delivery result).
- Hold: active → lifted (no reactivation; create new).
- Chain: off → on (start checkpoint) ; purge ⇒ purge checkpoint.
