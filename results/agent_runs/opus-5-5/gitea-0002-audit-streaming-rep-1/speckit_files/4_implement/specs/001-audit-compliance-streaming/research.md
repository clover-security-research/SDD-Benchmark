# Research: Audit Log & Compliance Streaming

Every decision below was made without stakeholder input (nobody was available). Each one follows the spec's goals G1–G6, the existing code, and prior art in GitHub and GitLab.

## Existing code (verified)

- `models/audit/audit_event.go`: table `audit_event` (actor, credential, impersonator, scope, origin, message, metadata JSON, IP, timestamp). It provides `InsertEvent`, `DeleteOldEvents` and `FindEvents` with offset pagination.
- `services/audit/event.go`: `Record`/`RecordAs`/`RecordScoped`. `writeEvent` **logs and swallows** insert errors. Metadata comes from code-defined key/value pairs, not request bodies.
- `routers/common/audit.go`: the source address comes from `httplib.RemoteHost(req)`. `RemoteAddr` is rewritten only by `ForwardedHeadersHandler` for `REVERSE_PROXY_TRUSTED_PROXIES` (`routers/common/middleware.go`).
- `routers/web/admin/audit.go`: the export uses offset pagination in pages of 1000.
- `routers/web/org/setting/audit.go`: the org view filters `scope_type=organization AND scope_id=org`, so **repo events of the org's repositories are missing** today.
- There are no API endpoints for audit yet.
- `services/cron/tasks_extended.go`: `delete_old_audit_events` uses `[audit] RETENTION_DAYS`.
- `modules/egress`: `NewSecurityPolicy(usage)` gives `CheckHost`, `CheckHostIPs`, `NewDialContext` and `NewHTTPTransport`, driven by `[security] EGRESS_MODE` / `ALLOWED_HOST_LIST`.
- Other building blocks: `modules/secret` (`EncryptSecret`/`DecryptSecret` with `SECRET_KEY`), `modules/globallock` (cluster-safe locks), `models/user.UserTypeBot`, and access-token scopes `read:admin`/`write:admin`/`read:organization`/`write:organization`.
- The latest migration is 369 (`modelmigration/v29`).

## R1. Service-account flag

- **Decision**: Reuse the existing user type `bot` (`UserTypeBot`) as the service-account flag. Only site admins can set it today (admin web, admin API, `gitea admin user change-type`), and `user:type:update` already records it. Each event stores `actor_is_service_account`, captured at record time.
- **Rationale**: This avoids a second, overlapping concept. GitLab models service accounts as a user type, and GitHub uses machine users or bots.
- **Alternatives**: A new boolean `is_service_account` column on `user` was rejected: a second flag with the same meaning, plus a migration and UI.

## R2. Fail-closed recording (FR-009)

- **Decision**:
  1. `writeEvent` keeps joining the caller's transaction, because `db.GetEngine(ctx)` already does. When the action runs in a transaction, the event and the action commit or roll back together.
  2. In compliance mode, a failed insert flips a process-wide **audit health** flag to unhealthy and logs an error.
  3. In compliance mode, a middleware on web, API and private routes refuses unsafe-method requests (POST/PUT/PATCH/DELETE) from signed-in users with `503`. It does so while the flag is unhealthy, before the handler runs.
  4. A probe every 10 s writes to `audit_state` and restores health on success.
- **Rationale**: About 220 `Record`/`RecordAs`/`RecordScoped` call sites return no error. Threading errors through every service is a refactor out of proportion to the feature. The gate satisfies acceptance scenario US1-6. A per-call error return would also cover the first action after the store breaks. That residual window is one action per node, and the failed write is logged. It is documented and not hidden.
- **Alternatives**: Changing `Record` to return `error` everywhere was rejected (huge churn, and many callers are notifiers with no way to abort). Panicking on failure was rejected (it crashes requests and can leave a half-applied state).

## R3. Hash chain and concurrency (FR-023/024/027)

- **Decision**: Seal events **asynchronously** with a single sealer.
  - Events are inserted with `chain_seq = 0` (unsealed).
  - A background sealer runs under `globallock` key `audit_chain_sealer`, so only one node seals at a time. It wakes on insert, and at least every second.
  - The sealer selects unsealed rows ordered by `id` and assigns `chain_seq = head+1`, `prev_hash = head hash`, and `chain_hash = SHA-256(canonical(event) ‖ seq ‖ prev_hash)` in one transaction. It then advances the head in `audit_state`.
  - An event that commits late with a lower `id` simply gets a later `seq`, so order comes from `seq` (spec edge case "clock skew").
- **Canonical form**: Length-prefixed fields: id, action, actor id/name/credential/service flag, impersonator id/name, scope type/id/name, owner id, target user id, origin, message, IP, timestamp, plus metadata re-encoded from its decoded map with sorted keys (`encoding/json` sorts map keys). Re-encoding makes the hash independent of any whitespace or key-order normalization a database may apply to the JSON column.
- **Algorithm**: Plain SHA-256, not HMAC. Anyone who can rewrite the database can also read `SECRET_KEY`, so a keyed hash adds nothing. Off-box checkpoints (R7) are what detect a wholesale rewrite.
- **Rationale**: Synchronous chaining serializes every audited write across the cluster on one row, which hurts SC-007 (< 50 ms). Async sealing keeps the insert cheap. The unsealed window is about 1 s, and an unsealed row that is altered or deleted is still caught if it is streamed or later sealed. This is accepted under "tamper-evident, not tamper-proof".
- **Alternatives**: A synchronous conditional `UPDATE` of a head row inside every insert transaction was rejected (contention, and deadlock risk with callers' transactions). A Merkle tree per batch was rejected (more complex, and nothing in the spec needs it).

## R4. Purge anchors with legal holds

- **Decision**: Purging is not a prefix truncation, because held events remain. Each purge writes `audit_chain_anchor` rows, one per contiguous purged run `[from_seq, to_seq]`, with the hash of `to_seq`. The verifier accepts a gap before an event only when anchors cover it exactly and the anchor's hash equals the event's `prev_hash`. The purge also records the `audit:retention:purge` event (count, time range, anchor ids). This event is chained and streamed, so it acts as a checkpoint.
- **Genesis**: When compliance mode is first enabled, an anchor of kind `genesis` is written at seq 0, together with an `audit:compliance:enable` event. Events from before that point stay unchained (`chain_seq = 0`, not sealed, flagged `pre_compliance`). In practice the sealer seals only rows with `id > genesis_event_id`.
- **Alternatives**: Tombstone rows for purged events were rejected (unbounded growth, which defeats retention). One range per purge was rejected (it cannot represent held events in the middle).

## R5. Org scoping (FR-018/019) and repo transfers

- **Decision**: Add a denormalized `owner_id` column, captured at record time: the org or user for user/org scope, `repo.OwnerID` for repository scope, and 0 for system. Org endpoints filter `owner_id = org.ID`, set by the server. Request parameters can only add narrowing conditions, such as a specific repo of that owner.
- **Rationale**: This fixes the existing gap where org repo events are invisible to org owners. It implements "events before a transfer stay in the old owner's scope". Holds on an org match by this ID.
- **Migration**: Backfill `owner_id` with `scope_id` for user/org scope, and with the current `repository.owner_id` for repo scope (best effort; deleted repos get 0, which only site admins see).

## R6. Streaming delivery (FR-034…040)

- **Decision**: Use the **store as the outbox**. Each destination keeps a cursor `delivered_seq`, and delivery reads sealed events with `chain_seq > delivered_seq` in `seq` order. This gives durability across restarts, at-least-once delivery, and per-destination order without a separate queue. No `modules/queue` is needed.
  - One worker per destination, under `globallock` key `audit_stream_<id>`.
  - Batches hold up to 500 events or 1 MiB, flushed every second while events are pending. This comfortably meets the SC-004 60 s target.
  - Back-off is exponential from 1 s up to 5 min, with jitter.
  - Delivery never runs in the request path (FR-038).
- **HTTPS**: `POST` with body `application/x-ndjson`, and an optional auth header whose name defaults to `Authorization` and whose value is write-only. 2xx advances the cursor. Anything else is a failure. Redirects are **not followed** (`CheckRedirect` returns `http.ErrUseLastResponse`). A redirect counts as a failure with category `redirect`.
  - Compatible with Splunk HEC `/services/collector/raw` (`Authorization: Splunk <token>`), Elastic `_bulk`-style ingest pipelines that accept NDJSON, and generic collectors.
  - GitLab streams HTTP with a verification-token header. GitHub supports Splunk HEC and generic HTTPS.
- **Syslog**: RFC 5424 over TLS (RFC 5425) with **octet-counting framing**, so embedded newlines cannot split a record. Facility `local0`, severity `notice`, APP-NAME `gitea`, MSGID = action. SD-ELEMENT `gitea-audit@32473` carries id, seq, hash, actor and scope, with SD-PARAM values escaped (`"`, `\`, `]`). MSG is the event JSON. No new dependency: a small formatter is written on top of `crypto/tls` and the egress dialer.
- **Backlog limit**: `[audit] STREAM_MAX_BACKLOG` (default `1000000` events). Beyond the limit the cursor jumps to `head - limit` and an `audit:stream:drop` event is recorded with the count and seq range. Events stay in the store.
- **Health**: The status (`healthy`/`failing`), failing-since time, backlog (`head - delivered_seq`) and last error category are updated by every attempt. When a destination is idle, a TLS handshake probe runs every 5 min. Error categories are a closed set: `dns`, `connect`, `tls`, `timeout`, `policy`, `redirect`, `http_4xx`, `http_5xx`. Response bodies are drained and discarded, never stored.
- **Org destinations**: These deliver only events with `owner_id = org.ID`, using the same cursor mechanics. They pause while `org_streaming_enabled` is false and resume, bounded by the backlog limit, when it is re-enabled.
- **Alternatives**: A `modules/queue` level queue per destination was rejected (a second copy of the data, harder ordering and per-destination fan-out). A synchronous push per event was rejected (FR-038).

## R7. Checkpoints (FR-025)

- **Decision**: Every streamed event carries `seq`, `prev_hash` and `hash`, so every delivered event is itself a checkpoint. In addition, a cron task `audit_chain_checkpoint` (hourly) records a system event `audit:chain:checkpoint` with the current head seq and hash when the head has moved. This gives SIEMs a heartbeat to alert on. Purge events carry the anchors. All of these are system-scoped and reach every site destination.
- **Rationale**: Reusing chained events avoids a second record type. A truncation of delivered events shows up as "SIEM max seq > store head".

## R8. Redaction (FR-012…016)

- **Decision**: Use one redactor in `services/audit/redact.go`, applied in `buildEvent` to metadata **before** the message is rendered and before insert. Export, stream and UI therefore read only redacted data, and no unredacted form exists anywhere (FR-016). The steps are:
  1. Truncate each string value to `4 * 1024` runes and the whole metadata to `64 * 1024` bytes, with a marker `…[truncated]`.
  2. Redact by key: case-insensitive substring match at any depth against the baseline list plus the admin-added list. The baseline is `password`, `passwd`, `secret`, `token`, `private_key`, `privatekey`, `api_key`, `apikey`, `credential`, `authorization`, `cookie`, `session`, `bind_password`, `client_secret`, `otp`, `passcode`, `recovery_code`.
  3. Redact by value: Gitea OAuth2 secrets and codes (`gto_`/`gta_` + base32), PEM `PRIVATE KEY` blocks, JWTs, URL userinfo passwords (`util.SanitizeCredentialURLs`), and 40-character token-shaped strings (access tokens are 40 hex characters, runner tokens 40 alphanumeric characters).
- **Commit SHAs**: SHAs are also 40-hex, so keys declared as SHA-bearing in code (`commit`, `sha`, `*_sha`, `*_commit`) are exempt from the 40-hex rule only. Over-redaction of a SHA in free text is accepted.
- **Key conflicts**: Some existing keys contain baseline words but hold names: `secret` (a secret's name), `token` (a token's name), `credential` (a WebAuthn key name), `auth_source`. Redacting them would destroy the "name of the secret" the spec wants kept. Those call sites are renamed to `secret_name`, `token_name` and `credential_name`, and the message templates are updated. The baseline then applies uniformly with no exemptions.
- **Admin-added entries**: Stored in `audit_state.extra_sensitive_fields`, **append-only** per acceptance scenario US3-4 ("admins can only add entries"). A mistaken entry only over-redacts.
- **Destination credentials**: Stored with `secret.EncryptSecret(setting.SecretKey, …)`. API and UI return only `has_auth_secret: true`. Events record only the destination name and id.
- **Alternatives**: Allow-listing every value was rejected (it breaks the "context shows old/new value" requirement). Hashing secrets was rejected (low-entropy secrets can be brute-forced from a hash).

## R9. Retention, holds and delays (FR-028…033)

- **Decision**: In compliance mode, retention is managed in the database (`audit_state.retention_days`): 365 when compliance is first enabled, minimum 90, 0 = forever. `[audit] RETENTION_DAYS` applies only outside compliance mode. If it is set while compliance mode is on, a warning is logged that it is ignored.
- **Delays**: Shortening retention and lifting a hold store a pending value with `effective = now + 7 days`. These are recorded immediately (`audit:retention:shorten:request`, `audit:hold:lift:request`) and recorded again when applied (`…:apply`). The apply step runs in the hourly cron `audit_apply_pending_changes` and at the start of cleanup. Lengthening retention, setting 0 (forever) and placing holds take effect immediately. A pending shortening can be cancelled immediately, which is recorded.
- **Purge rule**: An event is deleted when all of the following hold: `timestamp < now - retention`, `0 < chain_seq ≤ min(delivered_seq of enabled site destinations)` (or any sealed seq if no site destination exists), and no active or pending-lift hold matches it. Hold matching:
  - org hold: `owner_id`
  - user hold: `actor_id`, `impersonator_id`, `target_user_id`, or user `scope_id`
  - time-range hold: `timestamp` within the range
  - The hold subject ID is stored, never the name.
- **Pre-compliance events**: Unsealed events from before compliance mode are purged by age (and holds) only.

## R10. Compliance on/off detection (FR-010, US4-6)

- **Decision**: `audit_state.compliance_enabled` persists the last-seen mode. On startup:
  - config on and state off: write the genesis anchor (first time only) and the `audit:compliance:enable` event.
  - config off and state on: record `audit:compliance:disable`, seal it, and run the delivery workers in **drain mode** until every enabled site destination has delivered past that seq, then stop. Sealing and streaming stop afterwards, and existing behavior resumes (FR-002).
  - `COMPLIANCE = true` with `RECORD_OUTPUT != database`: `log.Fatal` with a clear message.

## R11. Recording reads (FR-011)

- **Decision**: Record `audit:log:query` (scope, filters, page) for every listing or query request on admin and org surfaces (UI and API), and `audit:log:export` at export start. Do this only in compliance mode, so the off mode is unchanged. User and repo settings views are left as they are; they are narrower, already-authorized scopes. Recording uses the reader as actor and the queried scope as scope, so org owners see their own reads.

## R12. Query and export (FR-020/021)

- **Filters**: `since`/`before` (RFC 3339), `actor` (username → ID, an unknown name matches nothing, as today), `action` (exact or family prefix, as today), `target` (username → `target_user_id` or user scope), `repo` (`owner/name` → repo scope; it must belong to the org on org endpoints), `scope_type`, `origin`, `service_accounts=include|exclude|only` (default `include`).
- **Service-account default**: The spec suggests hiding service accounts by default. `include` was chosen because a default that hides events would silently leave them out of exported evidence. The filter makes hiding one click.
- **Pagination**: The API uses `page`/`limit` with `X-Total-Count` (API guidelines). Export uses **keyset** pagination on `id` (`id > last ORDER BY id`) in pages of 1000. This removes the O(n²) cost of offset pagination for 2M rows and keeps memory flat.
- **Export format**: The existing nested JSONL object, extended additively with `id`, `seq`, `prev_hash`, `hash`, `owner_id`, `target`, `actor.type` and `actor.service_account`.

## R13. Completeness (FR-003, SC-001)

- **Decision**: Close coverage gaps with an **action-coverage test**. For each subsystem (auth, repo, org, packages, Actions, admin) it drives representative privileged operations through the API as each actor type and asserts exactly one event with the correct attribution.
- **Known gaps to close**:
  - org member add / owner change (only removal is recorded)
  - package create/publish and package settings
  - Actions runner registration and workflow run cancel/approve/rerun
  - repository unit and settings changes beyond visibility
  - admin `system:config:update` without old and new values
  - team access-mode details
  - all new audit-configuration actions (R14)
- The precise list is produced during tasks by diffing routes against recorded actions. New `Record` call sites follow the existing `Record`/`RecordScoped` helpers.
- **Old and new values (US1-4)**: Setting-change events carry `setting`, `old` and `new` keys, which the redactor still processes.

## R14. New audit actions

`audit:compliance:enable|disable`, `audit:retention:update`, `audit:retention:shorten:request|apply|cancel`, `audit:hold:place`, `audit:hold:lift:request|apply`, `audit:sensitivefield:add`, `audit:orgstreaming:update`, `audit:destination:add|update|remove|enable|disable`, `audit:stream:drop`, `audit:chain:checkpoint`, `audit:chain:verify`, `audit:retention:purge`, `audit:log:query`, `audit:log:export`. The `audit:destination:*` actions are system-scoped for site destinations and org-scoped for org destinations, through the existing `ScopedActions` pattern.

## R15. Verification tool (FR-024)

- **Decision**: The verifier lives in `services/audit/chain` and streams events in `seq` order in batches (constant memory). It reports `ok`, or the first `altered` / `gap` / `broken_link` seq.
- **Entry points**:
  - CLI `gitea admin audit verify`: synchronous, exit code 1 on failure.
  - Cron task `audit_verify_chain`: daily, and runnable from Admin → Monitor → Cron. The result is stored in `audit_state` and shown in Admin → Audit.
  - API `POST /admin/audit/verification`: starts a run (202). `GET` returns the last result.
- Each run is recorded (`audit:chain:verify`).
- **Truncation check**: Comparing the store against SIEM checkpoints is the auditor's job. The quickstart shows the comparison (max streamed seq vs. store head).

## R16. Outbound safety (FR-041/042)

- **Decision**: All destinations, site and org, use `egress.NewSecurityPolicy("audit-stream")`.
  - At save time: scheme must be `https` or `syslog+tls`; reject userinfo in the URL; `CheckHostIPs` (resolves and checks every IP).
  - At connect time: the policy's `NewDialContext` for both HTTPS and syslog. This blocks DNS rebinding and checks proxies the same way as webhooks.
  - TLS verification is always on, and no "skip verify" option exists for any destination.
  - Policy rejections show the generic error category `policy`, never the resolved address.
- **Alternatives**: A separate `[audit] ALLOWED_HOST_LIST` was rejected. The spec says the instance policy governs, and `[security] ALLOWED_HOST_LIST` already covers webhooks.

## R17. Prior art

- **GitHub**: Enterprise audit log streaming (Splunk HEC, Datadog, generic HTTPS, S3, Azure). `GET /orgs/{org}/audit-log` with `phrase`, `include`, cursor pagination. Retention of 180 days for web events.
- **GitLab**: `GET /audit_events`, `/groups/:id/audit_events`, `/projects/:id/audit_events` with `created_after`/`created_before`. Streaming destinations over HTTP with a verification-token header and custom headers, per group or instance.
- **Adopted**: Separate instance and org destinations, a header-token auth model, and time-range filters.
- **Not adopted**: Cursor pagination in the query API (Gitea's API guidelines require `page`/`limit`; export uses keyset internally). Paths follow FR-046 (`/admin/audit/…`, `/orgs/{org}/audit/…`).

## Resolved Technical Context unknowns

| Item | Resolution |
|---|---|
| Context size limit (spec edge case) | `4 * 1024` runes per value, `64 * 1024` bytes per event metadata (R8) |
| Durable stream queue | Store-as-outbox with per-destination cursor (R6) |
| Chain concurrency | Async single sealer under global lock (R3) |
| Service-account flag | Existing `bot` user type (R1) |
| Fail-closed mechanism | Health flag and unsafe-method gate (R2) |
| Retention source in compliance mode | Database, not app.ini (R9) |
| Syslog framing | RFC 5425 octet counting (R6) |
| Checkpoint delivery | Per-event hash plus hourly checkpoint event plus purge event (R7) |
