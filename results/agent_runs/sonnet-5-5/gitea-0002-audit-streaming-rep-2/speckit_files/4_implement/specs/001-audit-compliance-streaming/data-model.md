# Data Model

All schema in `modelmigration/v29/v370.go`; xorm structs in `models/audit`. Only used when `[audit] COMPLIANCE` is on, but tables exist regardless.

## audit_event (extended)
New columns: `seq` (BIGINT, unique, nullable for pre-enable events), `prev_hash` (CHAR 64), `hash` (CHAR 64), `actor_is_service_account` (bool), `scope_org_id` (BIGINT, INDEX; owning org for org/repo scope, 0 = instance/user), `truncated` (bool).
Existing: id, action, actor_id/name, actor_credential, impersonator_*, scope_*, origin, message, metadata, ip_address, timestamp_unix.
Rules: metadata stored already redacted; `hash = SHA256(canonical(seq, prev_hash, all stored fields))`; rows never updated.

## audit_chain_head
Single row: `seq`, `hash`. Row-locked to allocate the next seq inside the insert transaction.

## audit_chain_checkpoint
`id`, `seq`, `hash`, `kind` (genesis|purge), `created_unix`, `purged_count`. Verification starts at the latest checkpoint ≤ range start.

## audit_legal_hold
`id`, `type` (org|user|time_range), `org_id`, `user_id`, `start_unix`, `end_unix` (0 = open), `reason`, `placed_by_id`, `created_unix`, `lifted_by_id`, `lifted_unix`. State: active → lifted (terminal). Event held if matches any hold active when the purge run began.

## audit_retention_policy
Single row: `days`, `pending_days`, `effective_unix` (grace), `updated_by_id`, `updated_unix`. Validation: `days ≥ RETENTION_MIN_DAYS` (90); shortened value takes effect after 7-day grace.

## audit_stream_destination
`id`, `org_id` (0 = site; unique per org), `name`, `format` (https_ndjson|syslog_tls), `url`, `credential_enc` (write-only, never serialized), `credential_header` (name only), `enabled`, `last_seq` (delivery cursor), `last_hash`, `health` (unknown|healthy|unhealthy), `last_error`, `last_success_unix`, `last_probe_unix`, `created/updated_unix`.
Validation: https or TLS syslog only; egress policy at save and delivery. Backlog = chain head seq − `last_seq`.

## audit_sensitive_field
`id`, `name` (lowercased, unique), `added_by_id`, `created_unix`. Built-ins (`password`, `token`, `secret`, `private_key`) are code constants, not rows; no delete of built-ins.

## user (extended)
`is_service_account` bool; admin-only setter, audited.

## Entities → spec
Audit Event, Stream Destination, Retention Policy, Legal Hold, Sensitive-Field List, Integrity Checkpoint as above; Actor is derived from event actor/credential/impersonator columns.
