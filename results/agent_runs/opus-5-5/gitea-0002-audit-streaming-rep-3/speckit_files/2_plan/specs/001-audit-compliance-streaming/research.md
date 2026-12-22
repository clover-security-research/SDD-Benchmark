# Research: Audit Log & Compliance Streaming

All decisions below were taken without stakeholder input (none available). Each one records what was chosen, why, and what was rejected. They resolve every open point in the Technical Context of [plan.md](plan.md).

## Baseline (verified in the checkout)

- `models/audit/audit_event.go`: table `audit_event` (ID, Action, Actor*, ActorCredential, Impersonator*, Scope{Type,ID,Name}, Origin, Message VARCHAR(255), Metadata LONGTEXT JSON, IPAddress, TimestampUnix). Created by migration 353 (`modelmigration/v28/v353.go`). The latest migration is 369 (`modelmigration/v29/v369.go`).
- `services/audit/event.go`: `Record`/`RecordAs`/`RecordScoped` are best-effort and return nothing. The insert uses the caller's `ctx`, so it already joins a surrounding `db.WithTx`. The message is rendered from metadata and truncated to 255 runes.
- `services/audit/refs.go`: a repository scope stores only the repo ID and name. The owning org at event time is **not** stored, so today the org page (`routers/web/org/setting/audit.go`) lists only `scope_type=organization` events.
- `modules/setting/audit.go`: `[audit] RECORD_OUTPUT` (disabled|database) and `RETENTION_DAYS` (default 30). `services/cron/tasks_extended.go` registers `delete_old_audit_events`, which deletes by timestamp only.
- Export exists only for site admins (`routers/web/admin/audit.go`, NDJSON paged by 1000). There is no audit REST API.
- Source IP is `httplib.RemoteHost(req)`. Forwarded headers are rewritten only by `ForwardedHeadersHandler` for `[security] REVERSE_PROXY_TRUSTED_PROXIES` (`routers/common/middleware.go`), so trusted-proxy handling already exists.
- Outbound policy: `modules/egress` builds a `policy.Policy` from `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. `Policy.NewDialContext()` checks the **resolved address on every dial**, which covers redirects and DNS rebinding (the webhook sender uses it the same way).
- Secrets at rest: `modules/secret.EncryptSecret(setting.SecretKey, …)` is used for webhook and OAuth2 secrets.
- `models/system/notice.go` `CreateNotice` is the existing way to alert site admins.
- `github.com/google/uuid` is only an indirect dependency, and there is no RFC 5424 syslog library in `go.mod`.

## Prior art

- **GitHub Enterprise** audit log streaming: one stream per enterprise (Splunk HEC, Datadog, S3, Azure, GCS) with health checks and a "stream paused" state. Events carry `_document_id` for dedup. The audit log API takes `phrase` filters and cursor pagination. Org owners can query their org's audit log but cannot stream it; streaming is enterprise-only.
- **GitLab** audit event streaming: instance-level and top-level-group-level HTTP destinations with a verification-token header (`X-Gitlab-Event-Streaming-Token`) and optional custom headers. Group destinations receive only that group's events. Events carry a stable `id`. Delivery is best-effort with no durable backlog, which is the gap this feature closes.
- Both products: (a) org-level visibility is a subset of instance visibility, (b) events carry a stable ID for dedup, (c) destination secrets are write-only. We follow all three. We also add durable backlog, TLS syslog and tamper-evidence, which neither offers natively.

## Decisions

### R1. Fail-closed recording (FR-014)

- **Decision**: Add `audit.RecordTx(ctx, …) error`. It inserts the event in the caller's transaction and returns the error. Privileged catalog actions (each action gets a `Privileged` flag in `models/audit/action.go`) are recorded with `RecordTx` inside the same `db.WithTx` as the change, so a failed insert rolls the change back. Actions whose effect is outside the database (git ref updates, file-system operations) record **before** the effect and abort if recording fails. As a safety net, `routers/common.AuditWriteGuard` makes the web and API stacks answer mutating requests (POST/PUT/PATCH/DELETE) with 503 in compliance mode after a failed audit insert, until a write probe succeeds again. `Record` keeps its best-effort behaviour outside compliance mode.
- **Rationale**: The audit store is the same database as the data. "Store unavailable while the change succeeds" realistically means a failure local to the `audit_event` table (lock timeout, constraint, size), and in-transaction recording handles exactly that. Changing every one of the ~226 `Record` call sites at once is unnecessary: only catalog actions marked privileged need the guarantee.
- **Alternatives**: (a) Make `Record` return an error everywhere: large churn for non-privileged sites and noisy `errcheck`. (b) Write-ahead intent plus completion events: two records per action, which conflicts with "exactly one record" (SC-001). (c) Guard middleware alone: does not stop a change already committed in the same request.

### R2. Hash chain and sequence assignment under concurrency (FR-060, edge cases "concurrent writes", "clock changes")

- **Decision**: Requests insert events with `seq = 0` (unchained). A single **chainer** assigns `seq`, `prev_hash` and `hash` in `id` order right after commit. Each request that records an event signals the chainer (non-blocking), and a 1 s ticker catches anything missed. Serialization across goroutines and nodes uses the one-row `audit_chain_state` table and a conditional `UPDATE … WHERE last_seq = ?` in the same transaction that updates the event rows. This follows the backend guideline: conditional updates instead of `ForUpdate`, which MSSQL lacks. `hash = SHA-256(canonical_json(redacted event content) ‖ seq ‖ prev_hash)`, hex-encoded.
- **Rationale**: Computing the chain inside each request's transaction would serialize every privileged action on one lock and hold it for the whole transaction, which conflicts with SC-009 (≤ 10 % latency). With the async chainer, chaining is O(1) per event and never forks, because only one chainer wins each conditional update. Ordering comes from `seq`, not wall-clock time.
- **Residual risk**: An event can be modified in the database between commit and chaining (normally under a second). A database-level attacker can recompute the chain anyway, so the real protection is external anchoring (R3).
- **Alternatives**: A per-insert global DB lock (latency, and MSSQL lacks `ForUpdate`). Ordering by autoincrement ID alone (not commit order across transactions).

### R3. External anchoring (FR-062, US3 #3)

- **Decision**: A cron task `audit_chain_checkpoint` (default `@every 1h`, from `[audit] CHECKPOINT_INTERVAL`) records a `system:audit:checkpoint` event. Its metadata holds `{seq, hash}` of the chain head, and it is chained like any other event. Every retention purge also records one. Checkpoint events go to **every** destination, including org destinations, and appear in **every** export regardless of filters, so auditors always hold an external anchor. Verification accepts `--checkpoint <seq>:<hash>` (CLI, UI and API).
- **Rationale**: An anchor that leaves the database is the only defence against a full chain recomputation. A checkpoint reveals only a sequence number and a hash, so sending it to org destinations leaks nothing beyond the instance's event volume.
- **Alternatives**: An RFC 3161 timestamp authority (new external dependency, out of PRD scope). Signing with an instance key (a host-level attacker can read the key).

### R4. Purge with holds keeps the chain verifiable (FR-064, "purge vs. chain")

- **Decision**: Every event stores both `prev_hash` and `hash`, so a remaining event can be verified on its own (`hash` recomputes) and linked to its predecessor when that predecessor still exists. Purge deletes in batches. For each batch it records a `system:audit:purge` event whose metadata lists the purged contiguous ranges `[{from, to, last_hash}]`, at most 500 ranges per event. If a batch has more ranges, it records more purge events. Verification treats a missing `seq` as legitimate only when a purge event covers it, and then checks that the next remaining event's `prev_hash` equals that range's `last_hash`.
- **Rationale**: Holds keep scattered events, so purges leave holes. Recording `last_hash` per range lets the chain continue across holes, and a forged purge event would itself break the chain or the external checkpoints.
- **Alternatives**: Purge only a contiguous prefix (a single long-lived hold would stop all purging). Re-anchoring the chain after purge (rewrites history).

### R5. Durable streaming backlog (FR-044, FR-045)

- **Decision**: `audit_event` itself is the durable buffer. Each destination row stores `delivered_seq`. A worker per enabled destination (`services/audit/stream`) reads `seq > delivered_seq` (and the destination's scope filter) in batches of `[audit] STREAM_BATCH_SIZE` (default 500), sends them, and advances `delivered_seq` with a conditional update. On failure it backs off exponentially (1 s → 5 min cap) with jitter and records `failing_since` and `last_error` (internal). When `head_seq - delivered_seq` exceeds `[audit] STREAM_BACKLOG_CAP` (default 1,000,000), the worker records a `system:audit:stream_gap` event `{destination, from_seq, to_seq}`, raises an admin notice, and advances the cursor to `head_seq - cap`. Skipped events stay in the store and remain exportable. Workers are independent goroutines under `graceful`, so one slow destination never delays another or the recording path.
- **Rationale**: Restarts are harmless because the cursor is persisted. No duplicate storage, and no queue tuning in `modules/queue`. At-least-once delivery comes from advancing the cursor only after a 2xx response or a syslog write that flushed without error.
- **Multi-node note**: Two Gitea nodes may each run a worker for the same destination. The conditional cursor update keeps progress monotonic, and receivers deduplicate by `id`. No leasing is added, because duplicates are allowed by contract (FR-044).
- **Alternatives**: `modules/queue` per destination (a second copy of every event, and ordering is not guaranteed). An in-memory buffer (lost on restart).

### R6. Transports and formats (FR-042, FR-050, FR-051)

- **HTTPS**: `POST` with body `application/x-ndjson`, one event per line, `json.Marshal` of the export shape. JSON encoding escapes control characters and newlines, so a value can never split a line. Optional auth: either a bearer token (`Authorization: Bearer …`) or a custom header name plus value (Splunk HEC uses `Authorization: Splunk <token>`). The other option is a client certificate (PEM certificate and key). `http://` is refused at save time. Redirects are followed at most 3 times, every hop goes through the egress dialer, and a redirect to a non-HTTPS URL is refused.
- **Syslog over TLS**: RFC 5424 messages with octet-counting framing (RFC 5425 §4.3 / RFC 6587 §3.4.1), facility `local0` (16), severity `notice`, `APP-NAME=gitea`, `MSGID=<action>`. Structured data uses `[gitea@32473 id="…" seq="…" actor="…" …]`, with `"`, `\` and `]` escaped as RFC 5424 §6.3.3 requires. Control characters in SD params are replaced with `\uXXXX`. MSG is the event's NDJSON object. Octet framing is length-prefixed, so a newline in a value cannot forge a frame. Implemented in-tree (~150 lines) instead of adding a dependency. Go's `log/syslog` speaks neither RFC 5424 nor TLS.
- **TLS**: Minimum TLS 1.2, system roots plus an optional site-admin-supplied CA bundle. `InsecureSkipVerify` is never set. Org destinations cannot supply a CA bundle, so they cannot weaken verification (FR-042).
- **Alternatives**: UDP or TCP syslog without TLS (forbidden by FR-042). Vendor-specific sinks for Splunk HEC or Elastic bulk (HTTPS NDJSON plus a custom header covers both. Vendor sinks can come later).

### R7. Outbound policy for destinations (FR-046, SC-007)

- **Decision**: Use a new `egress.NewAuditStreamPolicy()` that mirrors `NewSecurityPolicy("audit-stream")`: `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, `WithLocalNeedsIPAllow`. HTTP uses `policy.NewHTTPTransport()`, and syslog dials through `policy.NewDialContext()`. Save-time validation calls `policy.CheckHostIPs(url)` to reject early, and connect-time checks give the actual protection. **Site** destinations use the same policy, so an admin who needs an internal SIEM adds it to `ALLOWED_HOST_LIST` the same way webhooks require.
- **Rationale**: The spec says "no new policy mechanism". This dialer checks the resolved address on every connection, which defeats DNS rebinding and redirect tricks.
- **Alternative**: A separate `[audit] ALLOWED_HOST_LIST` (rejected: new policy surface).

### R8. Health reporting confidentiality (FR-047, US4 #5)

- **Decision**: Errors are classified into `healthy | unreachable | tls_error | rejected | timeout`. Org admins see only the category, `failing_since`, backlog size and last success. Site admins also see a sanitized `last_error` (passed through `util.SanitizeCredentialURLs`, truncated to 255 characters) and never the response body. Response bodies are read with a limit of 0 and then discarded. A probe is an empty batch for HTTPS (HTTP `POST` with an empty body) or a TLS handshake for syslog, every `[audit] HEALTH_PROBE_INTERVAL` (default 5m), and only for destinations with no recent delivery.
- **Alternative**: Showing raw errors to org admins (they leak internal network topology, which is the SSRF oracle in the PRD's threat model).

### R9. Redaction (FR-020–FR-025, FR-052)

- **Decision**: `services/audit/redact.go` runs one pass over the metadata tree before the message is rendered, the event is hashed, stored or streamed:
  1. **Name-based**: Keys matching the built-in baseline plus admin-added entries are replaced with `***` at any depth, including objects inside arrays. Matching is case-insensitive and also matches when the entry is a `_`/`-`/`.`-delimited token of the key (`auth_token`, `client-secret`, `config.authorization`). Delimiter-token matching is required so that `config.auth_header` and `webhook_secret` are caught without having to list every compound name.
  2. **Location- and format-based** on every string value: URL userinfo (`util.SanitizeCredentialURLs`), URL query parameters whose names match the list (`?token=`, `?access_token=`), `Authorization`-style values (`^(Bearer|Basic|token|Splunk)\s+\S+`), and PEM or OpenSSH private-key blocks (`-----BEGIN [A-Z ]*PRIVATE KEY-----`).
  3. **Truncation** comes after redaction: string values over 4 KiB are cut to 4 KiB plus `…[truncated]`, and the whole metadata JSON is capped at 64 KiB. Redaction runs first, so truncation cannot expose a secret that redaction would have caught.
- **Not done**: Gitea access tokens and runner tokens are 40 hex characters, which looks the same as a git SHA-1. Format-matching them would wipe commit IDs from context. They are covered by the rule that call sites never put secret values in metadata (FR-013/FR-020) and by name-based matching. This is commented in code as the reason.
- Core attributes are struct columns, not metadata, so redaction cannot reach them. Adding a list entry that names a core attribute (`id, seq, actor, impersonator, action, target, scope, origin, time, timestamp, ip, ip_address`) is refused (FR-024).

### R10. Org slice at event time (FR-015, FR-030, US2 #3–4)

- **Decision**: Add `scope_owner_id` (owner of the repository at event time, otherwise 0) and `scope_former_owner_id` (only set by `repository:transfer:finish`). The org slice is `(scope_type='organization' AND scope_id=:org) OR (scope_type='repository' AND (scope_owner_id=:org OR scope_former_owner_id=:org))`. IDs never reuse after deletion, so a new org with a reused name gets a new ID and sees nothing.
- **Migration**: Existing rows keep `scope_owner_id = 0`. Ownership at event time is unknowable for history, and backfilling with the current owner would leak events after transfers. Site admins and repo admins still see these rows.
- **Alternative**: A join through the current `repository.owner_id` (moves events when repos move, which violates FR-015).

### R11. Target (FR-010) and user holds (FR-071)

- **Decision**: Add `target_type`, `target_id` and `target_name`. Call sites may pass a target explicitly. When none is given, the target defaults to the scope (`target = scope`), which is correct for the existing catalog: the affected entity is the scope. For user-targeted actions in system scope (admin edits user), the target is the user. `target_id` is indexed together with `target_type`, so a user hold (`actor_id = U OR impersonator_id = U OR (target_type='user' AND target_id=U)`) is an indexed query.

### R12. Actor type and service accounts (FR-010, FR-082)

- **Decision**: Add the `actor_type` column, derived from `ActorCredential` (`access-token:` → `access_token`, `oauth2-grant:` → `oauth2_grant`, `deploy-key:` → `deploy_key`, `gitea-actions:` → `actions_task`, CLI or cron with no user → `system`, otherwise `user`). The service-account flag is stored in a new table `audit_service_account` (user_id PK, flagged_by, created_unix), not in `user`. It is an audit label and has no effect on authentication. At record time a cached lookup sets `actor_is_service_account`. Self-flagging is refused in the service layer.
- **Alternative**: Reuse `UserTypeBot` (changes login semantics and is visible everywhere).

### R13. Event ID for dedup

- **Decision**: Use the existing autoincrement `id` as the unique event ID in every output (`"id"`), together with `seq`. Both are stable for the lifetime of the row.
- **Alternative**: Add a UUID column (adds a dependency and storage for no gain within one instance; restoring from a backup is out of scope).

### R14. Where settings live

- **Static (app.ini `[audit]`)**: `COMPLIANCE` (bool, default false), `CHECKPOINT_INTERVAL` (1h), `STREAM_BATCH_SIZE` (500), `STREAM_BACKLOG_CAP` (1,000,000), `HEALTH_PROBE_INTERVAL` (5m). In compliance mode `RETENTION_DAYS` only seeds the database policy on first start (at least the 90-day floor, otherwise 365).
- **Dynamic (DB, admin UI/API, change-controlled)**: retention days with a pending-change grace period, admin-added sensitive fields, org-destinations enabled, holds, destinations and service-account flags. These are stored in audit tables, not in `system_setting`, because they need old and new values, grace-period bookkeeping and their own audit actions.
- **Config-change recording (FR-016)**: `audit_setting.config_snapshot` holds a JSON copy of the audit-relevant app.ini values. At startup, after recording is initialised, any difference produces a `system:audit:config` event with old and new values, and the snapshot is updated. If `COMPLIANCE=true` and `RECORD_OUTPUT=disabled`, startup fails with a `log.Fatal` configuration error (FR-002).
- **Streaming after compliance is turned off**: Destination workers run whenever recording is on and an enabled destination exists. Destinations can only be created in compliance mode, so with compliance off and none configured, behaviour is unchanged (FR-001). This is how the "compliance disabled" event still reaches the SIEM (US6 #4).

### R15. Retention, holds and grace period (FR-070–FR-074)

- **Decision**: `audit_setting` stores `retention_days`, `previous_retention_days` and `retention_grace_until`. While `now < grace_until` the effective retention is `max(current, previous)`. A hold stays active until `lifted_unix + 7d`. The cron task `delete_old_audit_events` becomes compliance-aware and deletes a candidate only if it is (a) older than the effective retention, (b) not covered by any active hold, (c) at or below `min(delivered_seq)` of every enabled **instance** destination, or inside a recorded stream gap, (d) not a hold place or lift event whose hold still covers events, and (e) chained (`seq > 0`). The API and UI refuse retention below 90 days. Outside compliance mode the current behaviour stays (`RETENTION_DAYS`, 0 = forever).
- **Hold matching**: Org holds use the org slice (R10). User holds use actor, impersonator or target (R11). Time-range holds use `timestamp_unix BETWEEN`. Combined holds AND their criteria.

### R16. Read and export auditing, authorization re-check (FR-033–FR-035)

- **Decision**: API list calls and exports (web and API) record `system:audit:read` and `system:audit:export` for site-wide reads, and `organization:audit:read` and `organization:audit:export` (org scope) for org reads, with `{filters, count}`. Web list page views are not recorded (spec assumption). The org-ownership check runs per request through the existing `reqOrgOwnership()` and `OrgAssignment{RequireOwner}`. During a streamed export it also runs before every 1,000-event page (`organization_model.IsOrganizationOwner`), so a revoked owner's in-flight export stops.
- **Export at scale (SC-008)**: Use keyset pagination on `(seq, id)` instead of `OFFSET`. The current `Page` loop is O(n²) on large tables.

### R17. Scope parameter semantics (FR-032)

- **Decision**: In the admin API, `scope` is one of `instance` (all events), `organization:<id>`, `user:<id>` or `repository:<id>`. Unknown or malformed values return 422. In the org API the path fixes the org slice, and the only accepted narrowing is `repo=<name>`, which matches events whose repository scope had this org as owner (or former owner) at event time. An `org`/`scope` parameter naming anything else returns 403. Missing or empty narrowing returns the org slice. The web views ignore the scope parameter outside the admin page.

### R18. Testing approach

- Unit tests (`services/audit`, `models/audit`) cover redaction tables, the canonical hash, chain verification across tamper cases, purge ranges, the syslog encoder (injection corpus), the org-slice condition and hold matching.
- Integration tests (`tests/integration/audit_compliance_test.go`, `api_audit_test.go`) cover the scope matrix (SC-003), fail-closed behaviour, HTTPS delivery to an `httptest.NewTLSServer` receiver with retry after downtime, egress refusal, and the export count.
- The SC-002 secret corpus is a table-driven unit test over redaction plus one integration pass that greps the store.
- One e2e test (`tests/e2e/audit-destination.test.ts`) covers adding a destination and viewing its status, the only interactive UI.
- Following repository guidance, long-duration SCs (SC-005, SC-006 at 24 h, SC-008 at 1 M) are validated with shortened parameters in tests and documented as manual or benchmark checks in quickstart.md.
