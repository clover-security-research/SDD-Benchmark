# Research and planning decisions

The checkout supplies the integration points below. The proposed behavior resolves the choices left open by [the specification](spec.md).

## Authority and accountability

**Decision.** Represent the group with a dedicated direct membership relation managed only by owner endpoints. Require active human membership at every operation. Use an explicit route flag in `zerver/lib/rest.py` for compliance bearer credentials. Append compliance events to RealmAuditLog with immutable, sanitized context.

**Rationale.** `zerver/models/groups.py` defines roles used by ordinary permission settings. An independent group cannot inherit members, appear in mentions or grant unrelated rights. Ordinary API keys, session inventory and billing consumers need no new token semantics. AuditLogEventType in `zerver/models/realm_audit_logs.py` provides an organization event namespace.

**Alternatives considered.** A configurable named group exposes multiple mutation paths in `zerver/actions/user_groups.py`. Reusing an API key permits unrelated operations. A job-only history disappears on deletion.

## Participation and preservation

**Decision.** Persist actual send-time participant IDs alongside delivery in `zerver/actions/message_send.py`. Backfill from sender, DM participants and historical subscription intervals reconciled against delivery data. Mark ambiguous intervals and known losses. Begin preservation immediately with a realm-scoped transaction barrier and copy before mutation. Backfill held evidence in batches.

**Rationale.** create_user_messages can omit idle users and history access can add rows later. Archive transactions in `zerver/lib/retention.py` can group unrelated messages. Account removal in `zerver/actions/users.py` can destroy identifying records before a worker runs.

**Alternatives considered.** Current subscribers overcollect. Freezing whole archive transactions delays unrelated cleanup. A background copy alone races deletion. Never infer uncertain recipients from current access.

## Collection and review

**Decision.** Stage one PostgreSQL repeatable-read view on a single connection. Protect referenced files before taking the view. Package only immutable staged rows using the shard conventions in `zerver/lib/export.py`. Extend do_import_realm in `zerver/lib/import_realm.py` with an isolated review mode.

**Rationale.** Independent batch readers can see different edits. The ordinary export described in `docs/production/export-and-import.md` has a different scope and consent model. The normal importer can initialize a live organization.

**Alternatives considered.** A send-time cutoff misses later edits. Parallel snapshot sharing requires coordinated connection lifetimes. Limit transaction duration to database staging and measure vacuum impact before expanding rollout.

## Delivery and increments

**Decision.** Use the high-latency worker pattern, durable database leases and a periodic management command. Compare stable source IDs and canonical record digests against the last confirmed inventory. Include removed IDs as tombstones. Use OutgoingSession for HTTPS and boto3 with equivalent enforced proxy policy for S3.

**Rationale.** `zerver/worker/deferred_work_high_latency.py` already dispatches large exports. `zerver/lib/outgoing_http.py` supplies proxy and timeout defaults for requests only. Snapshot comparisons detect reaction removals and changes to old messages without depending on edit timestamps.

**Alternatives considered.** Broker-only timers lose cancellation state. Timestamp cursors miss deletions. Full comparisons cost a scan per run but avoid a second permanent content journal. Increments represent net changes with available history. Without a hold, report intervening losses wherever known. A callback acknowledgement proves notification only.

## Storage and lifecycle

**Decision.** Use private local or configured object storage with authenticated encryption via the repository's cryptography dependency, independent deployment-managed wrapping keys and per-bundle data keys. Use the same pattern for confidential staging and separate keys for destination secrets and held evidence.

**Rationale.** Customer delivery may be entirely on premises. Independent keys allow bundle removal without losing held records. Authenticate chunk order and length before release and retain key versions through rotation.

**Alternatives considered.** Ordinary public upload links cannot enforce revocation. A cloud-only key or storage service excludes self-hosted deployments. Require configured keys and egress policy before enabling the corresponding operations.
