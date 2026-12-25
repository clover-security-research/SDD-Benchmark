# Research: Audit Log & Compliance Streaming

No `NEEDS CLARIFICATION` markers remained in the spec or the Technical Context. The items below resolve the design questions the spec leaves to planning and the repository facts the design depends on. Decisions were made without a reviewer, as the Assumptions section allows; each one is open to change in review.

## Repository baseline (verified)

- `models/audit/audit_event.go`: `Event` table `audit_event` with actor, actor credential (`access-token:<id>` and similar, never the secret), impersonator, scope (type/id/name), origin, message (255), metadata (JSON), IP, timestamp. Written by `services/audit.writeEvent`, gated by `setting.AuditRecordEnabled()`.
- `models/audit/action.go`: 172 actions defined with `define`. Message templates exist for every action (checked by `TestRenderMessage`).
- Scope on the org page: `routers/web/org/setting/audit.go` lists only `ScopeOrganization` events for that org. Repository events in org-owned repositories are not shown today. FR-020 requires them, so the event needs its own organization column.
- Retention: `services/cron/tasks_extended.go` registers `delete_old_audit_events` (daily) when recording is on and retention is positive. `models/audit.DeleteOldEvents` deletes by timestamp with no hold logic.
- Config: `modules/setting/audit.go` has `[audit] RECORD_OUTPUT` (`disabled`/`database`) and `RETENTION_DAYS` (default 30).
- Secrets: `modules/secret` provides `EncryptSecret`/`DecryptSecret` keyed by `setting.SecretKey`.
- Settings storage: `models/system/setting.go` is a key/value table (`system_setting`) with optimistic `Version`.
- Outbound policy: `modules/egress/policies.go` has `NewWebhookPolicy()`, used by `services/webhook/deliver.go`, plus `policy.CheckHost` and `NewDialContext` on `policy.Policy`.
- Background work: `services/cron/tasks.go` (`RegisterTaskFatal`) and `modules/graceful` (`RunWithShutdownContext`, used by the webhook sender).
- Syslog: no RFC 5424 or syslog sender exists outside the log console writer. It has to be written.
- Migrations: latest is `newMigration(369, ...)` in `modelmigration/migrations.go`; new versions go in `modelmigration/v29/` (`v369.go` is the last file there).
- Routes: audit pages are registered in `routers/web/web.go` (user settings line 717, admin line 766-767, org settings line 1037, repo settings line 1254).

## 1. Feature gate (FR-081)

- **Decision**: one `[audit] COMPLIANCE_ENABLED` key, default `false`. Every new behaviour checks it. Retention defaults to 365 days when the key is on and `RETENTION_DAYS` is unset in `app.ini` (detected with `HasKey`), otherwise 30.
- **Rationale**: a single switch matches FR-081 and keeps "off means today's behaviour" testable: integration tests can run both modes. Using the existing `[audit]` section keeps all audit settings together.
- **Alternatives considered**: a `system_setting` toggle (rejected: an admin could turn it on without a config review, and the switch must be visible in config); per-feature switches (rejected: more states to test, and the spec asks for one site-level setting).

## 2. Organization scope stored on each event

- **Decision**: add `organization_id` (indexed) to `audit_event`. It is set at record time: the org ID for an organization-scoped event, and the repository's owner ID when that owner is an organization. Queries filter on this column.
- **Rationale**: FR-020 and the Edge Case on repository transfers need the scope as it was when the event happened. A join to the repository's current owner would rewrite history on transfer.
- **Alternatives considered**: join `repository.owner_id` at query time (rejected: transfers rewrite history and the join cannot filter repository events that have been deleted); add `owner_id` for every scope type (rejected: only organizations need it for scope).
- **Backfill**: existing rows get `organization_id` only where the scope is an organization. Repository events from before the upgrade stay out of org views, because their owner at the time is unknown. This is a visible limitation to document.

## 3. Stream delivery model

- **Decision**: a database outbox. Each destination has a cursor (`last_event_id`) over `audit_event.id`. A worker reads the next ids for its destination, sends a batch, and advances the cursor on success.
- **Rationale**: events are already durable in the database, so restarts and long outages lose nothing and the backlog is simply the gap between cursor and head. It also gives the "first event after a new destination" rule (FR-017) for free: the cursor starts at the current max id.
- **Alternatives considered**: an in-memory `modules/queue` per destination (rejected: lost on restart, which violates the 2-hour outage Story 1 test); the webhook-style `HookTask` table (rejected: one row per event per destination is a write amplification of the audit table, and the webhook model is per-task).

## 4. Late commits and holes in the id sequence

- **Decision**: when the next id is missing, the worker waits up to 30 s for it before treating it as a rolled-back insert and skipping it.
- **Rationale**: on PostgreSQL and MySQL, concurrent transactions can commit out of id order, and a rolled-back insert leaves a permanent hole. Without a wait, the worker either sends a later event first (order violated) or stalls forever (hole never filled).
- **Alternatives considered**: send up to `max(id)` immediately (rejected: skips late commits, which breaks "no gaps"); require a serial id (rejected: not portable across SQLite/MySQL/PostgreSQL/MSSQL); a timestamp watermark (rejected: second resolution makes it no safer). The 30 s value is well above normal transaction length; it is a constant with a comment, not a setting.
- **Risk to validate**: under heavy write load on PostgreSQL a transaction could run longer than 30 s. Quickstart includes a concurrency check; the worst case is a skipped event that is then only visible in the database, which the spec's SC-004 test would catch.

## 5. Failure handling: batch isolation and parking (Edge Cases)

- **Decision**: a batch is retried with exponential backoff (1 s doubling to a 1 h cap). On a permanent rejection (HTTP 4xx other than 408/429, or a syslog protocol error) the batch is split in halves until the bad event is isolated. An isolated event is parked in `audit_stream_parked` with its own retry schedule. The cursor moves on. A parked event that is still failing after 72 h is counted as undeliverable in the destination's counters.
- **Rationale**: the spec's Edge Case says a single rejected event must not stop the stream. Splitting is O(log n) requests per bad event and keeps the common case (one batch) single-request.
- **Alternatives considered**: skip the whole batch (rejected: loses good events); retry the whole batch until 72 h (rejected: one bad event blocks the stream, which the spec forbids); a separate per-event queue (rejected: more moving parts than parking).

## 6. Multi-instance coordination

- **Decision**: a lease column on the destination row (`lease_owner`, `lease_until`), claimed with a conditional `UPDATE` before each batch. A lease lasts 60 s and is renewed while the batch runs.
- **Rationale**: Gitea runs several instances against one database. Without a lease, two instances send the same batch and the receiver sees duplicates. FR-015 allows at-least-once delivery, so a short duplicate window is acceptable, but doubling traffic is not.
- **Alternatives considered**: a single elected instance (rejected: needs a separate election mechanism); no coordination (rejected: duplicates on every restart of a multi-instance deployment).

## 7. Destination types and credentials

- **HTTPS**: `POST` of a JSON array of events, `Content-Type: application/json`, optional credential sent in a configurable header (default `Authorization: Bearer <secret>`). The request has a timeout of 10 s. Batch size is 100 events or 5 s of accumulated events, whichever comes first (spec Assumptions: batching is left to planning).
- **Syslog**: TLS over TCP, one RFC 5424 message per event, octet-counting framing (RFC 5425). Structured data carries the event id so the receiver can deduplicate (FR-015). No credential is sent, since syslog has no standard credential field; the spec allows this.
- **Credential storage**: encrypted with `modules/secret` (`SECRET_KEY`). Shown once: after save, the UI shows "set" and never the value (FR-012).
- **Plain HTTP and plain syslog**: refused on save with a reason (FR-011, Story 1.5).
- **Alternatives considered**: a generic webhook-style payload with a template engine (rejected: the SIEM formats are fixed by the spec); TLS-less syslog option (rejected by FR-011).

## 8. Outbound policy (FR-018)

- **Decision**: `egress.NewWebhookPolicy()` for HTTPS; `policy.CheckHost` on save and `policy.NewDialContext` for every syslog connection; the same policy's transport for HTTPS dials.
- **Rationale**: it is the existing policy for admin-configured outbound destinations, and it re-checks the resolved address on every connection, which covers DNS rebinding.
- **Open point**: the spec calls it "the instance's outbound network policy". If that means `[security]` or `[migrations]` instead, only the constructor changes. Confirm in review.

## 9. Redaction (FR-040 to FR-042)

- **Decision**: `services/audit/redact.go` walks the metadata map recursively (maps and slices) and replaces the value of every key matching the sensitive-field list (case-insensitive exact match) with `***`. It runs in `writeEvent` before the message is rendered, so the message cannot carry the value. The list lives in `models/system` under a single key and is read through a short cache.
- **Rationale**: one place, before both storage and streaming, which is what FR-041 asks for. Running before rendering covers messages built from metadata.
- **Alternatives considered**: redact at the streaming layer only (rejected: stored events would still hold secrets, which the spec forbids); redact by value pattern (rejected: the spec says redaction is by field name, and pattern matching produces false positives).
- **Edge**: secret values inside free text that is not under a listed key are not detected (spec Assumptions). Recorded as a known limitation for the security review.

## 10. Credential identifiers (FR-003)

- **Decision**: no change needed for the storage path. `Event.ActorCredential` already holds identifiers such as `access-token:<id>`. The plan adds a test asserting that no event row contains a token value seeded by the test.

## 11. Hash chain (FR-050 to FR-053)

- **Decision**: when on, each insert runs in one transaction: (1) lock the chain head row `audit_chain_state` (`SELECT ... FOR UPDATE` on MySQL/PostgreSQL, the single-writer behaviour of SQLite, and the row's version check on MSSQL); (2) compute `hash = SHA-256(canonical(event fields) || prev_hash)`; (3) insert the event with `prev_hash` and `hash`; (4) update the head to this hash. The canonical form is `encoding/json` of a fixed struct (field order is fixed, map keys in metadata sort), so the hash is stable across releases.
- **Hash excludes the autoincrement id.** The id is unknown before insert. Order is defined by the chain, and reorders are detected by the link check.
- **Rationale**: the spec explicitly accepts ordering cost on writes when the feature is on.
- **Alternatives considered**: a background sealer that hashes batches later (rejected: a window in which events are unhashed and could be altered unseen, which weakens FR-051); hashing with an HMAC key held outside the database (rejected: adds key management the spec does not ask for, and the stated integrity limit is "not prevention").
- **Enable**: writing the head row and an `audit_chain_enabled` event in one transaction sets the start point, as Assumptions require.

## 12. Validation and purge interaction (FR-052, FR-053)

- **Decision**: validation walks events in id order from the chain start. For each event it recomputes the hash (detects content change) and checks that `prev_hash` equals the previous event's `hash` (detects removal and reordering). A link that points across a purged range recorded in `audit_purge_range` is accepted. The first failing event is reported.
- **Purge**: deletes in batches of 1000 by id, skipping events covered by an active hold. For each deleted contiguous id run it writes one `audit_purge_range` row. Holds are checked in the delete predicate (`NOT EXISTS`), which works on all four databases.
- **Rationale**: a purge removes older rows, so validation must know which gaps are legitimate. The range table keeps that knowledge small (one row per gap, not per event).
- **Alternatives considered**: only ever delete a prefix (rejected: a hold in the middle would block all purging after it, breaking FR-031); keep a hash of each purged event (rejected: storage for every deleted row); recompute the chain after purge (rejected: that is rewriting history, which FR-042 and FR-050 forbid).

## 13. Legal holds (FR-032, FR-033)

- **Decision**: `audit_legal_hold` rows with a kind (`organization`, `user`, `time_range`), the target, optional start/end, and `lifted_unix` (zero while active). An event is covered if any active hold matches it. Placing and lifting are site-admin only, and each change is an audit event (FR-060).
- **Rationale**: overlapping holds are independent rows, so lifting one cannot release another's events (FR-033 and Story 5.3).
- **Alternatives considered**: a single boolean on each event (rejected: holds are placed after the events exist, and updating every covered row is an unbounded write).

## 14. Service accounts (FR-070 to FR-072)

- **Decision**: `audit_service_account` rows (user id, flagged time, excluded counter). Each action is classified as routine or privileged in `models/audit/action.go` by a `routine` marker, defaulting to privileged. When the actor is flagged and the action is routine, the event is not written and the counter is incremented with `UPDATE ... SET count = count + 1` in a single statement. Privileged events are always written.
- **Rationale**: classification at the action level matches the spec's privileged/routine definition. The default-privileged rule means a new action is recorded until someone marks it routine.
- **Alternatives considered**: classify at the user level (rejected: the spec says privileged actions by the same account are always recorded); a column on the `user` table (rejected: a separate table keeps user rows untouched and the counter is isolated).
- **Cost**: a counter update per routine event for flagged accounts only; no cost for other users.

## 15. Query and export scope (FR-020 to FR-023)

- **Decision**: extend `audit_model.EventSearchOptions` with an `OrganizationID` filter. The org page uses it instead of `ScopeOrganization`. Instance scope is a request parameter; an organization admin who asks for it gets 403 on the server, not a hidden form control. The NDJSON export keeps its existing streaming writer (`services/audit/export.go`) and first-page-before-headers pattern, which already meets the 5 s target for the first records.
- **Rationale**: the server-side check is required by FR-023. Reusing the export keeps the 1M-event path unchanged apart from the filter.
- **Alternatives considered**: a new API v1 endpoint (rejected: no API consumer asks for it, and it adds swagger surface; revisit if a client needs it).

## 16. Change-control events (FR-060)

- **Decision**: new actions for stream destination create/update/delete, retention change, hold place/lift, sensitive-field change, tamper enable/disable and validation runs, and service-account flag change. Each is recorded through the existing `audit.Record` path with the site (system) scope or the org scope.
- **Rationale**: uses the existing notifier and action catalog; no new audit mechanism.

## 17. Catalog coverage (FR-002, SC-001)

- **Decision**: the privileged-action catalog is the set of actions marked privileged in `action.go`. A test enumerates it and asserts that each one has a call site that records it (table test that fails if an action defined but never recorded is found outside an explicit allowlist). Coverage is checked with one assertion per entry, not one test per entry.
- **Rationale**: SC-001 needs a 100% check that is cheap to run in CI.

## Summary of open risks for review

1. The 30 s hole wait assumes no transaction runs longer than 30 s. Verify under load on PostgreSQL and MySQL.
2. The outbound policy choice (webhook vs security) is a one-line change but affects who can reach which hosts.
3. Default retention of 365 days raises storage on existing instances once the feature is on.
4. Repository events from before the upgrade are not shown in organization views (no historical owner).
5. Redaction covers only listed field names (spec Assumptions); the security review must confirm the list covers every credential-bearing field.
