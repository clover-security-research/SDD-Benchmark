# Research: Audit Log & Compliance Streaming

Each item records what the repository already does (verified by reading the files named), the decision, and the alternatives rejected. No open `NEEDS CLARIFICATION` items remain; decisions taken without a stakeholder answer are marked **(assumed)** so the security team can revisit them.

## 1. Where the audit store lives

**Finding**: `models/audit/audit_event.go` defines the `audit_event` table (ID, action, actor and credential, impersonator, scope, origin, message, metadata JSON, IP, timestamp). `services/audit/event.go` writes it through `writeEvent`, which logs and drops errors. `modelmigration/v28/v353.go` created the table. `models/audit/action.go` defines about 172 actions with message templates (a count of `define(` calls, which includes the function declaration itself).

**Decision**: Extend this table and catalog. No second store.

**Rationale**: Spec Assumptions already state this. A second store would duplicate scope, origin and actor logic and the existing UI and export.

**Alternatives considered**: A separate `compliance_event` table. Rejected: two stores would need to be kept consistent for holds, purge and export.

## 2. Fail-closed recording (FR-005, FR-006)

**Finding**: `writeEvent` returns nothing and logs on insert failure. Many call sites are notifier callbacks (`services/audit/notifier.go`) that run after the change is committed (for example `RenameRepository`, `TransferRepository`). Direct call sites exist in routers (`routers/web/repo/setting/deploy_key.go`) and services (`services/repository/delete.go`). `models/db/context.go` provides `WithTx` and `InTransaction`.

**Decision**: When `[audit] COMPLIANCE` is on, the write happens inside the same `db.WithTx` as the change for catalog actions. Failure to insert returns an error that aborts the transaction. Notifier-only actions that cannot be moved into the transaction are listed in the tasks as a known gap to close one by one; the spec's FR-005 is met for every action whose call site is converted. When COMPLIANCE is off, behavior is unchanged (FR-044).
**(assumed)**: The completeness review in the tasks phase decides for each catalog action whether it is converted or documented as non-transactional. A small number of notifier events may be post-commit; this is a risk the security team must accept or ask to be converted.

**Rationale**: A post-commit write cannot make the action fail. A transactional write is the only way to satisfy "the action MUST fail" (FR-005).

**Alternatives considered**: (a) Keep best-effort writes and retry in the background. Rejected: a successful action with no record violates FR-005. (b) Write to a durable outbox in the same transaction and deliver later. Rejected for 1.29: it adds a second store and does not give the failure behavior required. Revisit if the transactional conversion is too large.

## 3. Hash chain (FR-035, FR-036, edge case "validation during writes")

**Finding**: No hash exists on `audit_event`. XORM Gotchas in `docs/guidelines-backend.md`: `ForUpdate` only works on MySQL and PostgreSQL and rejects TEXT in MSSQL; `READ_COMMITTED_SNAPSHOT` is used on MSSQL.

**Decision**: Keep a single chain-head row (last event ID and hash). Each insert, in the same transaction, locks that row (`ForUpdate` where supported; a conditional `UPDATE ... WHERE last_id = ?` retry otherwise), computes `hash = SHA-256(prev_hash || canonical_event_bytes)` and stores it on the event. Validation reads the chain in ID order up to the last committed head and reports the first mismatch or missing ID.

**Rationale**: Linear chain, no forks, computed on every write (FR-035). Validation stops at the committed head, which meets the in-flight edge case.

**Alternatives considered**: Per-row previous-hash lookup without a lock. Rejected: concurrent writers fork the chain. A Merkle tree or external anchor. Rejected: out of scope for detection-only tamper evidence (spec Assumptions).

## 4. Purge keeps the chain valid (US6 scenario 4)

**Decision**: The purge records a summary event that is appended to the chain. The first retained event's `prev_hash` is kept as the chain anchor (stored in the chain-head row as `anchor_hash`), so validation starts from the anchor instead of treating the purged prefix as a gap.

**Rationale**: Without an anchor, validation would report a break at the first retained event after any purge.

## 5. Stream delivery and the 7-day outage (FR-023..FR-025, SC-005)

**Finding**: `modules/queue` provides in-memory and persistent queues (`base_levelqueue.go`, `base_redis.go`). `services/webhook/deliver.go` delivers via the queue with the webhook egress policy. The cron scheduler is `services/cron` with `RegisterTask`. Neither a queue nor the cron task state survives a 7-day outage well: queues are not designed to hold a 7-day backlog of up to 1M events with an ordering guarantee.

**Decision**: A table `audit_stream_delivery` holds one row per destination with `last_event_id` (cursor) and `failing_since`. A cron task (every 30 s, plus a flush when a batch is full) reads events with `id > last_event_id` in ID order, posts a batch, and advances the cursor only on acknowledgement. Backoff is exponential with a cap; the cursor is the only state, so a restart resumes.

**Rationale**: Gives at-least-once delivery with stable ordering (FR-023, FR-024) and an exact 7-day window (`failing_since`, FR-025). Cursor position is queryable for the health view.

**Alternatives considered**: Webhook-style queue of `HookTask` rows. Rejected: per-event rows for 1M events and a duplicated delivery state machine. In-memory batching. Rejected: loses events on restart.

## 6. Syslog transport (FR-020, FR-021)

**Finding**: `modules/log` uses a local syslog writer for log output (`modules/log/color_console_other.go`). No code sends RFC 5424 messages to a remote TLS receiver.

**Decision**: New `modules/syslog` package: builds RFC 5424 messages (PRI, VERSION 1, timestamp, hostname, app name `gitea`, PROCID, MSGID = action, structured data with the event ID, message body as the NDJSON event), and sends them over TLS with framing per RFC 6587 octet counting. Plain TCP and UDP are not implemented.

**Rationale**: FR-020 requires TLS; the existing logger path does not cover remote delivery.

**Alternatives considered**: Pull in a third-party syslog client library. Not chosen by default: it adds a dependency that `docs/guidelines-backend.md` asks to justify and the message format is small. Revisit if the library is already vendored.

## 7. Egress policy for destinations (FR-027)

**Finding**: `modules/egress/policies.go` has `NewWebhookPolicy` and `NewSecurityPolicy`, both driven by `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. The `BLOCKED_HOST_LIST` and `policy.Strict`/`Lax` modes exist in `modules/egress/policy`.

**Decision**: Add `NewAuditStreamPolicy` following `NewSecurityPolicy`'s usage. Checked on save (rejecting addresses that fail `CheckHost`) and before every delivery, as FR-027 requires.

**Rationale**: Spec Assumptions say destinations follow the existing egress policy, the same as webhooks.

## 8. Sensitive-field redaction (FR-008..FR-011)

**Finding**: No redaction exists. `models/audit/audit_event.go` stores `Metadata` as JSON (`EncodeMetadata`); `services/audit/event.go` `metaPairs` builds it from caller-supplied pairs, so the caller already chooses fields. Spec Assumptions: context is declared per action, which is the main mitigation.

**Decision**: Redact by key, case-insensitively, at any depth, in the write path before insert and again before stream send (defence in depth, because the list can change). Default list: `password`, `token`, `secret`, `private_key`, `access_key`, `authorization`. Site admins add entries in `models/system` settings. Removing a default entry emits a change-control event. Only events written after a change use the new list (FR-011).

**Rationale**: Matches FR-008..FR-011 and the spec's "no raw request bodies" rule.

**Alternatives considered**: Redact stored rows retroactively. Rejected: a rewrite would break the chain (spec edge case).

## 9. Scope enforcement (FR-013..FR-015)

**Finding**: `routers/web/shared/audit/audit.go` already takes a `ScopeType`/`ScopeID` from the route, and `routers/web/org/setting/audit.go` serves the org view. `models/audit/scopes.go` defines the scope types. `models/audit/audit_event.go` `ToConds` applies scope independently (a missing ID narrows rather than widens).

**Decision**: The service layer checks the caller's role on every query, export and stream request (`organization.IsOrganizationOwner`, `models/organization/org_user.go`, and site admin status). Requests for another org or instance scope from a non-site-admin return 403 with no rows. No caching of rights (spec Assumptions).

**Rationale**: Refusal instead of silent filtering (FR-014); matches SC-003.

## 10. Query pagination and export (FR-016..FR-018, SC-010, SC-011)

**Finding**: `models/audit/audit_event.go` `ToOrders` orders by `timestamp_unix` then `id` (stable tiebreaker, as `docs/guidelines-backend.md` requires). `services/audit/export.go` `WriteEventsAsJSON` writes NDJSON from a slice; it needs an iterator to avoid loading the full result.

**Decision**: Page queries keep `ORDER BY timestamp_unix, id`. Export iterates rows with XORM `Rows`/`Iterate` in batches and writes each line as it reads. Existing index on `timestamp_unix` plus a composite index on `(scope_type, scope_id, timestamp_unix)` is added in the migration. Page limit default 100, max 1000 (spec Assumptions).

**Rationale**: Bounded memory and the 3 s first-page target over 10M rows depend on the time-range index.

**Alternatives considered**: Offset pagination only. Kept for compatibility with the existing UI, with keyset cursors in the API. (assumed)

## 11. Retention, purge and holds (FR-029..FR-034)

**Finding**: `services/cron/tasks_extended.go` already registers `delete_old_audit_events` with `setting.AuditRetentionPeriod()` (default 30 days, `RETENTION_DAYS`). `models/audit/audit_event.go` `DeleteOldEvents` deletes in one statement with no hold check.

**Decision**: Replace the unconditional delete with a batched purge (fixed batch size) that excludes events covered by an active hold (org, user, or time range, per spec Assumptions). Compliance mode default retention is indefinite (spec Assumptions); the existing `RETENTION_DAYS` default of 30 is not inherited when COMPLIANCE is on. Each run records one summary event (count removed, retention applied, count kept by holds, actor = system, per spec).

**Rationale**: Spec G4 and SC-007 require that no hold-covered event is removed.

## 12. Service accounts (FR-041, FR-042)

**Finding**: No service-account concept exists. `models/user/user.go` has `UserType` values (individual, organization, reserved, bot). Bots are a type, not an admin-flagged attribute.

**Decision**: Add a boolean `is_service_account` column on `user`, set only by site admins, with every change recorded as a change-control event (FR-041). Routine actions by flagged accounts are skipped at write time; catalog (privileged) actions are always recorded (FR-042, spec Assumptions).

**Alternatives considered**: Reuse `UserTypeBot`. Rejected: bots are created by the system and cannot be toggled by admins; the spec requires a site-admin flag.

## 13. Feature gate and configuration (FR-044)

**Finding**: `modules/setting/audit.go` defines `[audit] RECORD_OUTPUT` and `RETENTION_DAYS`. `custom/conf/app.example.ini` lines 566–580 document them. `docs/development.md` requires config changes to be reflected in `app.example.ini` and in the cheat-sheet docs repository.

**Decision**: Add `[audit] COMPLIANCE` (default false). When false, every new code path is skipped and existing behavior is unchanged. Document in `app.example.ini`; the docs-repository companion PR is a follow-up task.

## 14. Change-control events (FR-010, FR-034, FR-038, FR-041)

**Decision**: New catalog actions in `models/audit/action.go` for sensitive-field list change, retention change, hold placed and lifted, chain enabled or disabled, chain validation run, destination changed, service-account flag changed, and purge. Each message template is registered in the same file so `audit.Record` can render it.

## 15. Deferred and out of scope

- Unauthenticated read traffic, APM and a SIEM (spec Out of scope).
- Retroactive redaction or rewriting of stored events (breaks the chain).
- Catalog expansion beyond the security-relevant set (1.30 scope, spec Assumptions); only completeness gaps from the review are added.
