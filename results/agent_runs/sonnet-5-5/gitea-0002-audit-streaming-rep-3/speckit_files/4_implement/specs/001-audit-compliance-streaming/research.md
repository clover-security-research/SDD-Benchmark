# Research: Audit Log & Compliance Streaming

No NEEDS CLARIFICATION remained in the spec. These decisions resolve how to build it on the existing code.

## R1. Build on the existing trail
- **Decision**: Extend `audit_event` and `services/audit`; do not add a second store. Flag is `[audit] COMPLIANCE` (default false). `RECORD_OUTPUT` keeps working; `COMPLIANCE = true` forces recording on.
- **Rationale**: Spec assumption; ~all call sites already use `audit.Record*`. Existing rows are kept and the chain starts from an enablement checkpoint (spec edge case).
- **Alternatives**: New parallel table (duplicates callers, rejected).

## R2. URL layout
- **Decision**: Web: `/-/admin/audit` (existing admin prefix) and `/org/{org}/settings/audit`. API: `/api/v1/admin/audit/...` and `/api/v1/orgs/{org}/audit/...`. The spec's `/admin/audit` and `/orgs/{org}/audit` map onto Gitea's `/-/admin` and `/api/v1` prefixes.
- **Rationale**: Gitea convention; existing pages stay at `/-/admin/monitor/audit_logs` when the flag is off.

## R3. Sequence and hash chain
- **Decision**: New `audit_chain_state` single row (`last_seq`, `last_hash`). Insert runs in one transaction: `UPDATE audit_chain_state SET last_seq = last_seq + 1` (takes the row lock on all DBs), read it, compute `hash = SHA-256(canonical(event fields) || prev_hash)`, insert event with `seq`, `prev_hash`, `hash`. Canonical encoding is a fixed-order, length-prefixed field list (not JSON) so it is stable.
- **Rationale**: Strict, gap-free, monotonic sequence independent of timestamps. Cost: audit writes serialize; acceptable for a privileged-action log.
- **Alternatives**: Per-event async chaining (loses strictness on crash); DB sequences (not portable, gaps on rollback).
- **Implementation notes**: `seq` has a plain index instead of a unique one because pre-existing rows all keep `seq = 0`. Every compliance event gets a sequence (streaming and cursors need it); `CHAIN = false` only skips the hashes. The migration is `v29/v370` (356 was already taken). Action names use the repository's colon form (`audit:query`, `service_account:set`).
- **Limit**: An operator with DB write access can rewrite the whole chain; streaming gives an independent copy (spec assumption).

## R4. Validation across purges
- **Decision**: Retention can leave non-contiguous survivors (held events). Each purge writes `audit_checkpoint` rows, one per contiguous purged range: `from_seq`, `to_seq`, `last_hash` (hash of `to_seq`), `first_prev_hash`. Validation walks events by seq, recomputes each hash, and checks `prev_hash` equals the previous event's hash, or the matching checkpoint's `last_hash` across a gap; any other gap is reported as the first broken seq. Enablement writes a checkpoint at the last pre-existing id; pre-existing rows get `seq = 0` and are not chained.
- **Alternatives**: Re-chain after purge (destroys evidence).

## R5. Durable recording (FR-023)
- **Decision**: Recording stays in the request path as one insert. On insert error, the event (already redacted) is pushed to a persistent level queue `audit_retry`, retried in the background, and a system notice plus error log is raised on first failure and on queue overflow. Chain fields are assigned at eventual insert, so order is the insertion order. If the queue push also fails, the action is failed (fail closed) with an error.
- **Implementation limit**: `audit.Record*` has no error return, so a failed insert is queued and noticed but cannot abort the surrounding action; only an event lost by a failing queue push is logged and raised as a system notice.
- **Rationale**: Never silent, never blocks on streaming. **Alternatives**: always fail closed (hurts availability); in-memory only (lost on crash).

## R6. Redaction
- **Decision**: `services/audit/redact.go` walks metadata (maps, slices, nesting) replacing values with `***` by case-insensitive field name (built-ins: password, passwd, token, secret, private_key, key, api_key, authorization, credential, ...) plus admin-added names from `system_setting` `audit.sensitive_fields` (add-only), and by value regexes: Gitea/GitHub/GitLab-style tokens, `-----BEGIN ... PRIVATE KEY-----` blocks, `scheme://user:pass@` URLs, `Authorization:` header values, JWTs. It runs before insert, and again on query, export and stream output (cheap defense in depth for values stored before the list grew). Old/new values for secret-bearing settings are never passed in; callers record only `changed: true`, and secret call sites are reviewed in tasks.
- **Alternatives**: Redact only at read (stores secrets, rejected).

## R7. Sanitization and formats
- **Decision**: After redaction, strip control characters and invalid UTF-8, truncate strings (value 1024 runes, context 16 KiB), then encode with `encoding/json` (escapes newlines) for NDJSON, and RFC 5424 with structured-data param escaping (`"`, `\`, `]`) and the message sent via octet-counting framing over TLS. Existing `message` rendering builds from metadata, so it is sanitized too.

## R8. Service accounts, outcome, durable actor
- **Decision**: Add `user.is_service_account` (bool, admin-only toggle in the user edit page and `PATCH /admin/users/{u}` field, audited as `service_account.set` with old/new). `audit_event` gains `actor_service_account` and `outcome` (`success`/`denied`/`failed`). Existing `ActorID`, `ActorName` and `ActorCredential` (token id) already give durable identity and token authentication already sets the actor to the token's owner with `ActorCredential` naming the token, so both are recorded. Runners are recorded with `ActorCredential = "runner:<id>"` and actor name from the runner.
- **Denied events**: recorded from the permission middleware denial branches (`reqSiteAdmin`, `reqOrgOwnership`, `reqRepoAdmin`, admin web equivalents), not from every 403.
- **Coverage review (implementation)**: authentication, repositories, organizations, packages, Actions and administration already record through `audit.Record*`; the missing piece was failed password sign-in, now `user:authentication:fail:password` (outcome `failed`, attempted identity and IP). Intentionally unaudited: read-only requests other than audit queries/exports, anonymous 401s (no permission was checked), package downloads and git reads. Runner-driven actions are attributed as `runner:<id>` by resolving the Actions task token.

## R9. Org scope
- **Decision**: Add indexed `org_id` to `audit_event`, set on insert from org scopes and from the owner of repository scopes; migration backfills existing rows. Org queries are always `WHERE org_id = <authorized org>`.
- **Rationale**: Deleted orgs' events stay queryable by site admins (`org_id` is a plain number).

## R10. Query and pagination
- **Decision**: Keyset pagination on `seq` (`after` cursor, `limit` max 100, default 50) plus time/actor/action/target filters; legacy `seq = 0` rows sort by id. Indexes: `(org_id, seq)`, `(timestamp_unix)`, `(actor_id)`, `(action)`. Export iterates keyset pages and writes NDJSON to the response.
- **Scope rule**: authorization first (site admin or org admin of the org in the path); the `scope` filter is applied only inside the authorized slice; unauthorized scopes return 403/404 identically.
- **Reads recorded**: `audit.query` and `audit.export` events (filters only, never results).

## R11. Streaming
- **Decision**: `audit_destination` rows (owner instance or org) hold a durable `cursor_seq`. A worker started under `graceful.GetManager()` wakes on new-event notification and every 5 s, per healthy destination reads up to `BATCH_SIZE` events after the cursor (org destinations filtered by `org_id`), sends, then advances the cursor. Failure: exponential backoff (1 s to 5 min), `status = unhealthy`, cursor unchanged, so no loss and at-least-once. A cron task probes health every minute with a HEAD/handshake. Overflow cannot occur because the DB is the buffer.
- **Rationale**: Simple, crash-safe, meets SC-006 (1 hour outage → full catch-up). **Alternatives**: in-memory queue (loses events; spec requires bounded and reported backlog, here the lag is reported in health).
- **HTTPS**: POST NDJSON, `Authorization: Bearer <token>` or custom header; optional mTLS client cert. **Syslog**: TLS only, RFC 5424 octet-counting. Plain HTTP/TCP is rejected.

## R12. Network policy (SSRF)
- **Decision**: Add `egress.NewAuditStreamPolicy()` on `[security] ALLOWED_HOST_LIST` using the same policy engine as webhooks (blocks loopback, link-local, private, metadata unless allowed). Validate at save (`CheckHost` plus scheme) and at every dial through the policy's dialer control (re-resolves, so DNS changes are caught). HTTP client sets `CheckRedirect` to refuse all redirects.
- **Open item for implementation**: confirm that `policy.Policy` exposes a dialer usable for raw TLS syslog; if not, resolve and check addresses with the policy, then dial the checked IP with `ServerName` set.

## R13. Credentials
- **Decision**: Stored with `modules/secret` encryption in `credential_encrypted`; API/UI show only `has_credential: true`; empty value on update keeps the existing one.

## R14. Retention, holds, settings
- **Decision**: Retention days live in `system_setting` (`audit.retention_days`, default 365 under COMPLIANCE; 0 not allowed). `[audit] MIN_RETENTION_DAYS` (default 90) is the safe minimum; shortening needs `confirm=true` and is rejected below the minimum. When COMPLIANCE is off, `RETENTION_DAYS` and the existing cron behave as now. Purge deletes events where `timestamp < cutoff` and no active hold matches (`org_id`, `actor_id`, or time range `[from, to]`), in batches, then writes checkpoints and an `audit.purge` event. Holds are soft-lifted (`lifted_unix`), never deleted. Changes to retention, holds, destinations, sensitive list and service-account flag all audit old and new values (never credentials).
- **Retention for retention-shortening safety**: held events are excluded by the purge query itself, so a shortened retention cannot purge them.

## R15. Chain default
- **Decision**: `[audit] CHAIN = true` default under COMPLIANCE; setting it false is honored, and startup records an `audit.chain.disable` event.

## R16. Flag off
- **Decision**: Every new code path (redaction, chain, outcome events, retry queue, streaming worker, new routes, nav entries, new cron tasks) is gated by `setting.Audit.Compliance`. New tables and columns are created by the migration but stay unused and defaulted. The existing recording and `RETENTION_DAYS` cron behave as today.
