# Research: Audit Log & Compliance Streaming

All Technical Context unknowns are resolved below. Each entry is based on code that exists in this checkout (paths given) or on prior art in GitHub and GitLab. Nobody was available for clarification, so every choice here is a recorded decision.

## Prior art

- **GitHub Enterprise audit log streaming**: enterprise-level only. Destinations are Splunk HEC, Datadog, S3, Azure, Google Cloud and generic HTTPS. Credentials are write-only. A health check runs every 24 h and an admin banner appears on failure. The audit log API (`GET /enterprises/{e}/audit-log`, `GET /orgs/{org}/audit-log`) is restricted to enterprise/org owners. Tokens need `read:audit_log`, and paging uses `after`/`before` cursors.
- **GitLab audit event streaming**: group-level (top-level group owners) and instance-level destinations. Delivery is HTTP POST of JSON with a per-destination verification token header (`X-Gitlab-Event-Streaming-Token`). Event-type filters are available. The API has `/audit_events` (admin), `/groups/:id/audit_events` (owners) and `/projects/:id/audit_events` (maintainers+), filtered by `created_after`/`created_before`, `entity_type` and `entity_id`.
- **What this means for us**: we follow both in making org-level streaming owner-only and additive to the instance stream, credentials write-only, and in showing health to admins. We go further than both in two places, because the spec requires it: TLS syslog (RFC 5424/5425) alongside HTTPS, and a tamper-evident chain. Neither product ships a database-level hash chain.

## R1. Compliance switch location

- **Decision**: `[audit] COMPLIANCE = false` in `app.ini`. It requires `RECORD_OUTPUT = database`. If compliance is on and the output isn't `database`, startup fails with a fatal config error. Also in `app.ini`: `COMPLIANCE_MIN_RETENTION_DAYS = 90` (the floor, A-08) and `COMPLIANCE_GRACE_DAYS = 7`.
- **Rationale**: Someone with database access must not be able to switch compliance off or lower the floor. Config-file values sit outside the database's trust boundary. This matches how the spec names the switch and the floor ("set in the server configuration file").
- **Recording on/off (FR-035)**: the last applied state is stored in the `audit_chain_head` row. At startup, if the config value differs from that state, the system records `system:audit:compliance:enable` or `…:disable`. On disable, the sealer runs one final pass so the disable event is the last sealed link. On re-enable, the enable event carries a gap marker (A-xx edge case): `unprotected_since`, which is the disable event's time, or "never" on the first enable.
- **Alternatives considered**: a database `system_setting` (`config.Option`) toggled from the admin UI. Rejected: a DB-level attacker could flip it, and the PRD names it as a server setting.

## R2. Tamper-evident chain under concurrency (FR-029, multi-node edge case)

- **Decision**: **Asynchronous sealing.** Events are inserted as today, with an auto-increment `id`, with `seq` left `NULL` (unsealed). A single *sealer* loop on each node takes `globallock.TryLock("audit-sealer")` (`modules/globallock`, which uses redis when the instance is multi-node). It reads unsealed events in `id` order in batches and assigns each one:
  - `seq` (chain position: dense and strictly increasing)
  - `prev_hash`
  - `chain_hash = SHA-256(prev_hash ‖ canonical(event))`

  The writes are guarded:
  - The chain head advances with a conditional `UPDATE audit_chain_head SET seq=?, hash=? WHERE id=1 AND seq=?`.
  - Each event is set with `… WHERE id=? AND seq IS NULL`.

  So two sealers racing can never fork the chain, even if a lock is lost. The sealer is woken by a channel after each insert, with a 2 s poll as a fallback.
- **Canonical form**: a fixed-order JSON array of every stored column except `seq`/`prev_hash`/`chain_hash`, plus `seq`. Using an array rather than an object avoids key-order ambiguity. The `metadata` string is hashed byte-for-byte as stored.
- **Rationale**:
  - Synchronous chaining inside the caller's transaction would serialize every audited action instance-wide on one row. It would also hold that row lock until the action's transaction commits, which breaks SC-008 (≤5% p95) and risks deadlocks.
  - Late commits (a low `id` committing after a higher one) are handled naturally, because chain order is *seal* order, not `id` order.
  - `ForUpdate` is unavailable on SQLite/MSSQL (`docs/guidelines-backend.md`). Conditional updates work on all four databases.
- **Residual risk**: an event can be altered in the database during the ~2 s before it is sealed. This is accepted and documented. An attacker who can write the database in real time can also block the insert entirely, and the integrity guarantee is about after-the-fact tampering.
- **Hash choice**: plain SHA-256, not HMAC with `SECRET_KEY`. Anyone holding an export or a SIEM copy can verify it without a secret. A full rewrite is detected through off-box checkpoints (R6), not through key secrecy. HMAC was rejected because a site admin with host access holds the key anyway, and it would make external verification impossible.

## R3. Stable pagination while events arrive (FR-015)

- **Decision**: In compliance mode, queries list **sealed** events (`seq IS NOT NULL`) ordered by `seq` (desc by default, asc for exports), bounded by a **snapshot** `seq <= S`:
  - The first page fixes `S` to the current chain head and returns it in the `X-Audit-Snapshot` header and the pager links.
  - Later pages pass `snapshot=S`.
  - Sealed rows are immutable and new rows get `seq > S`, so the set is fixed. Normal `page`/`limit` + `X-Total-Count` (Gitea API convention) then produce no duplicates and no gaps.

  Exports iterate internally with keyset `seq > last` up to `S`, so 1,000,000 rows use constant memory (FR-016).
- **Rationale**: Offset paging over `id` shifts when late commits or new rows appear. Cursor-on-`id` leaves gaps for late commits. A seal-order snapshot avoids both and keeps the existing `page`/`limit` contract from `docs/guidelines-backend.md`.
- **Alternatives**: GitHub-style opaque `after`/`before` cursors. These were rejected because they deviate from the Gitea API list convention. The snapshot parameter achieves the same guarantee.
- **Non-compliance mode**: the current `timestamp_unix DESC, id DESC` listing stays unchanged (FR-035).

## R4. Org slice and scope enforcement (FR-011, FR-012, A-05)

- **Decision**: Add `owner_id` (indexed) to `audit_event`, set at record time:
  - org scope → org ID
  - repository scope → `repo.OwnerID` at that moment
  - user scope → user ID
  - system → 0

  Org reads use `owner_id = org.ID AND scope_type IN (organization, repository)`. The server resolves the authorized scope in one function (`services/audit/access.go`), and client filters are AND-ed in afterwards. A `target` filter outside the scope therefore yields an empty result, which looks the same as "no matches" (US2-AS2).
- **Legacy rows**: the migration backfills `owner_id` for organization- and user-scoped rows only. Repository-scoped legacy rows stay `owner_id = 0`, so they're visible to site admins only. Backfilling from the *current* repository owner would leak pre-transfer history to the new owner. Today's org view only shows org-scoped rows anyway, so nothing regresses.
- **Who may read**: site admins see everything. For an org, owners only (`IsOwnedBy` / `reqOrgOwnership()`), checked on every request, so a demoted owner loses access immediately. In compliance mode, the repository settings audit page of an **org-owned** repository is limited to org owners and site admins. FR-012 says no other role reads org audit "through this feature". The user's own settings page keeps showing events scoped to themselves.
- **Tokens (FR-013)**: Site endpoints go under `/api/v1/admin/audit/*`, which are already guarded by `tokenRequiresScopes(AccessTokenScopeCategoryAdmin)` + `reqSiteAdmin()`. Org endpoints go under `/api/v1/orgs/{org}/audit/*` with `tokenRequiresScopes(AccessTokenScopeCategoryOrganization)` + `reqOrgOwnership()`. No new scope category is added. Adding one would change the bitmask encoding of `AccessTokenScope` and every token UI, for no gain over the admin/org split that the spec names.

## R5. Redaction (FR-007 – FR-009, A-02)

- **Decision**: a new `services/audit/redact.go`, applied in `buildEvent` **before** the message is rendered, so the message can never contain a value that was redacted from metadata. It has three layers:
  1. **Declared fields only**: metadata keeps coming from the explicit key/value pairs at each call site (as today). There are no raw request bodies.
  2. **Name-based**: a metadata key at any depth is masked as `***` when its normalized form matches a sensitive entry. Normalization lowercases the key and splits it on `_ - .` and camelCase. A match means the whole key equals the entry, or the key's last words equal it (for example `bind_password`, `clientSecret` and `webhook.secret` all match). `token_name` therefore keeps its value, but `token` and `auth_token` are masked. The built-in list is fixed in code: `password, passwd, token, secret, private_key, api_key, authorization, credential`. Admin additions live in `system_setting` as `audit.sensitive_fields`, and the effective list is the union of the two.
  3. **Format-based**: every string value is scanned, including `message`, `scope_name`, `actor_credential`, impersonator and actor names. The scan masks matching substrings:
     - 40-hex access tokens. No audited field carries a git SHA today. If one is added it needs a declared exemption.
     - `gto_`/`gta_` OAuth2 secrets
     - JWTs (`eyJ…\.…\.…`)
     - PEM and OpenSSH private key blocks
     - `scheme://user:pass@` URL credentials, where only the password is masked
- **Secret-bearing actions** (secret add/update/remove, variable values, token regenerate, 2FA, destination credentials) never receive a value argument at the call site. This is already true for secrets (verified in `routers/api/v1/*/action.go`). The completeness test (SC-002) checks it with seeded values.
- **Oversized values**: after redaction, each string value is truncated to `4 * 1024` runes with a `…[truncated]` suffix, and all metadata to `64 * 1024` bytes. Past that limit, whole values are replaced, largest first, until it fits, and `"_truncated": true` is set. The event is never dropped.
- **Alternatives**: name-list-only matching (PRD) was rejected per A-02. Substring matching (`*token*`) was rejected because it over-redacts identifying fields like `token_name` and `token_scope`, which investigators need.

## R6. Checkpoints (FR-024, FR-028, FR-030)

- **Decision**: a checkpoint is itself an audit event, `system:audit:checkpoint`, with metadata `{checkpoint_seq, checkpoint_hash}` covering the preceding link. The sealer emits one when new events have been sealed and either 1 hour has passed or 10,000 events have been sealed since the last checkpoint.
  - Because it's a system-scoped event, it reaches every instance destination in order through the normal delivery path, and it never reaches org destinations.
  - Purge events (`system:audit:purge`) also carry a checkpoint.
- **Verification** (`services/audit/verify.go`, used by `gitea admin audit verify` and the admin UI). It walks `seq` order and reports the first failure:
  - **altered**: the hash doesn't recompute
  - **reordered or inserted**: `prev_hash` doesn't match the previous row's `chain_hash` while their `seq` values are adjacent
  - **missing**: a `seq` gap that isn't covered by a purge event's `purged_seq_from…purged_seq_to` range and `purged_count`
  - **checkpoint mismatch**: against checkpoint events in the database and, optionally, an NDJSON file of checkpoint events exported from the SIEM (`--checkpoints <file>`)
- **Rationale**: no separate delivery channel or table is needed, and checkpoints are themselves chained and streamed. This satisfies US5-AS4: a self-consistent rewrite won't match checkpoints already held by the SIEM.

## R7. Retention, holds and purge (FR-025 – FR-028, A-07, A-08)

- **Decision**:
  - **Retention** is stored as a JSON `config.Option` (`audit.retention`) in `system_setting`: `{days, pending_days, pending_effective_unix}`. The value in effect for purging is `max(days, pending_days)` until `pending_effective_unix`, then `pending_days`. A lowered value is staged as pending and takes effect after `COMPLIANCE_GRACE_DAYS`. A raised value applies immediately. The value is validated `>= COMPLIANCE_MIN_RETENTION_DAYS`. `0` (forever) is allowed.
  - **Holds** go in a new table, `audit_legal_hold`. Lifting a hold sets `lift_effective_unix = now + grace`. It stays protective until then.
  - **Destination removal** is a soft delete (`removed_unix`). The destination's cursor keeps blocking purge for the grace period.
  - **Purge** is in the existing `delete_old_audit_events` cron (`services/cron/tasks_extended.go`), which in compliance mode calls `audit_service.Purge`. It deletes in batches of 10,000 IDs and only events that meet all of these:
    - sealed
    - older than the effective retention
    - not matched by any protective hold (org: `owner_id`; user: `actor_id`/`impersonator_id`/(`scope_type=user` & `scope_id`); time range: `timestamp_unix` range)
    - `seq <= cursor` of every active or grace-period instance destination
    - for each org destination, either outside that org's slice or `seq <= its cursor`

    That last condition is per org, so a stalled org destination only holds back its own org's events. Afterwards it records one `system:audit:purge` event with the count, the time range, the seq range and the checkpoint.
- **Alternatives**: a single global "min cursor" across all destinations was rejected, because then any org owner's broken endpoint would freeze instance-wide retention. Two-admin approval was rejected per A-07.

## R8. Streaming delivery (FR-018 – FR-023, A-09, A-14)

- **Decision**: the database is the buffer, with no separate queue. Each destination row holds `cursor_seq`. A deliverer loop per node takes `globallock.TryLock("audit-stream-<id>")` for each enabled destination, then:
  - reads sealed events with `seq > cursor_seq` (org destinations: plus `owner_id = org AND scope_type IN (org, repo)`) in batches of up to 500 events or 1 MiB
  - sends them
  - advances the cursor with `UPDATE … WHERE id=? AND cursor_seq=?`, using the last `seq` *scanned*, not just the last one sent, so an org destination skips non-slice ranges

  On failure it retries the same batch with exponential backoff (1 s → max 5 min), and never skips events (spec edge case: partial acceptance). The loop is woken by the sealer, with a 5 s poll as a fallback, which meets the 60 s target.
- **HTTPS**: `POST` with `Content-Type: application/x-ndjson`. The body is one event per line. Optional `Authorization: Bearer <token>` or a custom header name and value. Only 2xx counts as success. The receiver de-duplicates with `Idempotency-Key: <first id>-<last id>`.
- **Syslog**: TCP + TLS, RFC 5424 messages with RFC 5425 octet-counting framing. Optional client certificate. The details are in [contracts/stream-formats.md](contracts/stream-formats.md).
- **Health**: stored on the destination row: `last_success_unix`, `last_error_unix`, `last_error` (sanitized), `failing_since_unix`. Backlog and lag are computed on read: `head_seq - cursor_seq`, and `now - timestamp(first undelivered)`. A cron task `audit_stream_health` (every 10 min) probes idle destinations with a TLS handshake only, with no payload. It creates a `system_model.CreateNotice(NoticeTask, …)` once per failure episode when `failing_since` is more than 1 h ago.
- **Alternatives**: `modules/queue`. This was rejected because a level queue holds a *copy* of events, which risks divergence and duplicates storage. The DB cursor gives ordered, at-least-once delivery that survives outages of any length (A-14).

## R9. Outbound network policy (FR-021, A-10, SC-006)

- **Decision**: reuse `modules/egress`, which already checks every dial with `Dialer.Control` against the resolved IP. That covers DNS rebinding and redirects, because each redirect dials anew. The policies:
  - **Instance destinations**: `egress.NewSecurityPolicy("audit stream")`. That's `[security] EGRESS_MODE` + `ALLOWED_HOST_LIST`, local targets need an IP allow entry, and the operator proxy is honored.
  - **Org destinations**: a new `egress.NewAuditOrgStreamPolicy()`. It must pass the instance security policy **and** a stricter inner policy, where non-public targets need an entry in the new `[audit] ORG_STREAM_ALLOWED_HOST_LIST`. That setting lives in `app.ini` and is empty by default, so it's admin-only. This takes a small addition to `modules/egress/policy`: a `WithBase(*Policy)` option that runs the base policy's `checkAddr` first in `gate`.
  - **Redirects**: HTTP redirects are not followed at all (`CheckRedirect` returns `http.ErrUseLastResponse`), and a 3xx counts as a failure. A SIEM collector has no legitimate reason to redirect, and this removes a whole class of SSRF. All dials still go through the policy.
  - **Syslog**: dials with `policy.NewDialContext()` and then `tls.Client` with `ServerName` set.
- **Error exposure**: org-facing health and test results show only a fixed category: `connection refused by policy`, `connection failed`, `TLS error`, `rejected by receiver (HTTP <status>)` or `timeout`. Response bodies are never read beyond 1 KiB and never stored or shown to org owners. Site admins see the policy error text from `modules/egress`, because they own the network config.
- **TLS only**: the URL scheme must be `https` or `syslog+tls` (for example `syslog+tls://host:6514`). The default verification uses the system roots. There's an optional per-destination CA bundle (PEM, site admin only). `InsecureSkipVerify` is never offered.

## R10. Recording failure (FR-006)

- **Decision**: `writeEvent` stays error-free for callers, which avoids changing ~300 call sites. In compliance mode a failed insert is handled in order:
  1. Retry once on a fresh, non-transactional context, in case the caller's transaction was poisoned.
  2. If that fails, push the already-built event into a persistent level queue, `audit_record_retry` (`modules/queue`, which persists to disk by default). A worker re-inserts it with its original timestamp and `"_recorded_late": true`.
  3. Always log the redacted event JSON at `ERROR` to the operator log.
- **Rationale**: this meets the spec's second branch ("record the failure in a way that still reaches the audit store and the operator log"). Failing the action is impossible in general, because many audited actions have already committed when `Record` runs (for example notifier callbacks).
- **Alternatives**: return `error` from `Record` and fail the request. Rejected: it's a large refactor, and the action has often already happened. Recording the event in the action's own transaction was rejected for the same reason: many call sites aren't transactional.

## R11. Actor kind and service accounts (FR-002, FR-004, A-01)

- **Decision**: add an `actor_kind` column (indexed), derived in `buildEvent`:
  - `cli`: `WithCLIDoer`
  - `system`: system/ghost IDs or the `OriginSystem` doer
  - `actions`: `gitea-actions:` credential or the Actions user
  - `deploy_key`, `access_token`, `oauth2`: from the credential prefix
  - `service_account`: doer `Type == UserTypeBot`
  - `user`: anyone else

  The token kinds take precedence over `service_account`, but a bot using a token still has `actor_type=bot` in JSON, through `actor.kind` + `actor.service_account: true`. **No new user flag**: Gitea's existing bot type *is* the service-account flag (A-01), and changing it is already audited as `user:type:update` (`models/audit/action.go`).
- **Filter**: the UI and API get `actor_kind` plus `service_accounts=include|exclude|only`.

## R12. Action catalogue additions

New actions are defined in `models/audit/action.go`, keeping colon naming (A-13):

| Action | When |
|---|---|
| `system:audit:compliance:enable` / `disable` | startup detects a switch change |
| `system:audit:log:view` / `export`, `organization:audit:log:view` / `export` | reads (FR-014) |
| `system:audit:destination:add` / `update` / `remove`, `organization:audit:destination:add` / `update` / `remove` | config |
| `system:audit:retention:update` | retention change (old/new/effective time) |
| `system:audit:hold:add` / `lift` | holds |
| `system:audit:sensitivefield:update` | list change (old/new) |
| `system:audit:verify` | verification run and result |
| `system:audit:purge` | purge summary + checkpoint |
| `system:audit:checkpoint` | periodic checkpoint |
| `system:audit:destination:failing` | destination failing > 1 h (also a notice) |

## R13. Escaping (FR-032, log-injection edge case)

- **NDJSON**: `modules/json` (`encoding/json`-compatible) escapes all control characters, U+2028/2029 and `<>&`. Every line is a single `Marshal` output followed by `\n`, so no value can produce a raw newline. A unit test feeds CR/LF/NUL and `"}\n{` inputs.
- **Syslog**: header fields (HOSTNAME, APP-NAME, MSGID) are fixed or ASCII-sanitized to `PRINTUSASCII` and length limits. User values go only into SD-PARAM values (escaping `"`, `\`, `]`) and into MSG, which is the event's NDJSON line after a UTF-8 BOM. Octet-counting framing means even a stray LF can't split frames.

## R14. Performance (SC-007, SC-008)

- **Insert path**: one extra indexed column write and in-memory redaction, a few µs, with no added locks. Sealing is off the request path.
- **Query path**: new indexes `(owner_id, seq)`, `(actor_id, seq)` and `UNIQUE(seq)` (`seq` is `NULL` until sealed, so the unique index allows any number of unsealed rows). The existing `timestamp_unix` index stays. The example query "actor X in org Y over 30 days" uses `(owner_id, seq)` with an actor/timestamp filter. That's fine for 10M rows, and covered by an extended `audit_event_benchmark_test.go`.

## R15. Testing approach (from `docs/testing.md`, AGENTS.md)

- **Unit tests**, next to the code:
  - redaction table tests
  - canonical hash and verify (alter/delete/insert/reorder/purge cases on unittest fixtures)
  - syslog/NDJSON encoders with injection inputs
  - egress `WithBase` policy (loopback, private, link-local, `169.254.169.254`, redirect, rebinding through a dial-time check)
  - retention/hold eligibility conditions
  - scope resolution
- **Integration** (`tests/integration/audit_compliance_test.go`, extending `admin_audit_test.go` patterns, each test under 2 s):
  - API scope tests (org A owner, org B, member, token without scope)
  - export NDJSON
  - delivery to an `httptest.NewTLSServer` receiver, including outage and recovery
  - purge with a hold
- **E2E**: one Playwright test for Admin → Audit → Destinations: add, see the masked credential, view health.
