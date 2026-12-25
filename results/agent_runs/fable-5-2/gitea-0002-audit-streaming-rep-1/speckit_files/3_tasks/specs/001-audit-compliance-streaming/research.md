# Phase 0 Research: Audit Log & Compliance Streaming

**Date**: 2026-12-24 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Nobody was available for clarification. Every decision below was made from the spec, the code in this checkout, and public GitHub/GitLab documentation. Items marked **Confirm** are the ones most worth a human look in the security review.

## Codebase findings the design builds on

Verified in this checkout:

- **Audit trail exists** (`models/audit`, `services/audit`, migration 353). One table `audit_event` with action, actor (id/name/credential), impersonator, scope (type/id/name), origin, message, JSON metadata, IP, second-resolution timestamp. ~250 actions are declared with message templates in `models/audit/action.go`. `audit.Record`/`RecordAs`/`RecordScoped` are called from routers, services, the notifier, cron and the CLI.
- **Recording is gated** by `[audit] RECORD_OUTPUT` (`disabled`|`database`), pruning by `[audit] RETENTION_DAYS` (30) through cron task `delete_old_audit_events`, which deletes by timestamp only.
- **Events are inserted in the caller's context** (`db.Insert(ctx, e)`), so an event may be part of the caller's transaction. A failed insert is only logged.
- **A repository event carries no owner**: scope is `repository` + repo ID. The existing org view filters `scope_type = organization AND scope_id = org`, so it does not include events of the org's repositories.
- **Existing views**: admin (`/-/admin/monitor/audit_logs` + `/export`, offset-paged JSONL), org, repo and user settings pages. There is no audit API.
- **Secrets can reach metadata today**: webhook events record `hook.URL` and push-mirror events record `pushMirror.RemoteAddress`; both can embed credentials. Secret and token events already record names only.
- **Source address**: `routers/common.AuditOrigin` stores `httplib.RemoteHost(req)`, and `routers/common/middleware.go` installs `ForwardedHeadersHandler` only for `REVERSE_PROXY_TRUSTED_PROXIES`. FR-007 is already met for actor, time and address.
- **Impersonation** (web session and API `Sudo`) already records actor plus impersonator.
- **Outbound policy**: `modules/egress` builds `policy.Policy` values from `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. `Policy.CheckHostIPs` pre-screens a URL without connecting; `Policy.NewDialContext` and `NewHTTPTransport` check the resolved address in the dialer's `Control` hook at connect time, which defeats DNS rebinding. With an HTTP proxy configured, only the host name is checked and the proxy is responsible for the target (documented in `app.example.ini`).
- **Infrastructure available**: `modules/globallock` (memory or Redis), `modules/secret` (`EncryptSecret` with `SECRET_KEY`), `models/system` settings and app state, `services/cron`, `modules/graceful`, admin notices.
- **API guards**: `reqSiteAdmin()`, `reqOrgOwnership()` (rejects public-only tokens, lets site admins through), `tokenRequiresScopes(category)`.
- **Dynamic config endpoint** (`routers/web/admin/config.go` `ChangeConfig`) writes any accepted key to system settings. Audit policy values must therefore be safe even if written by another path (see R9).
- **Migrations**: latest is 369 in `modelmigration/v29`. Go 1.27, `google/uuid` present as an indirect dependency.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template. Gates are taken from `AGENTS.md` and `docs/` instead (see plan).

## Prior art (GitHub, GitLab)

Checked against public documentation on 2026-12-24:

| Topic | GitHub | GitLab | Taken over |
|---|---|---|---|
| Query API | `GET /orgs/{org}/audit-log`, org owners only, token scope `read:audit_log`, cursor pagination (`after`/`before`), `order`, `per_page` ≤ 100 | `audit_events` endpoints per instance/group | Org owners only; cursor pagination in addition to Gitea's `page`/`limit` |
| Streaming scope | Enterprise level, max two streams | Instance and top-level group | Site (several) and one per organization |
| Delivery | At-least-once, duplicates possible | Duplicates possible, `id` for de-duplication | At-least-once, stable event ID |
| Auth to destination | Per-provider token (e.g. Splunk HEC) | Verification token header, custom headers | `Authorization` header with a selectable scheme |
| Health | Check endpoint button, periodic health check | Destinations can be deactivated | Test action, periodic status, enable/disable |
| Outage | Buffer window, then events dropped | Not documented | Cursor in the store; explicit gap notice instead of silent drop |
| Outbound restrictions | n/a (fixed providers) | None documented | Instance egress policy at connect time (spec G6) |

Neither product documents a hash chain or legal holds on the audit log; those come from the PRD.

## Decisions

### R1. Extend the existing audit trail

- **Decision**: Add columns to `audit_event` and new files to `models/audit`, `services/audit`; do not create a second event store. Compliance behavior is switched by `[audit] COMPLIANCE`.
- **Rationale**: The spec assumes extension. One store keeps one call-site API (`audit.Record`) and one catalogue.
- **Alternatives**: Separate `compliance_event` table fed by the notifier — duplicates data and call sites, two retention paths.

### R2. Compliance switch

- **Decision**: `[audit] COMPLIANCE = false`. When true, `RECORD_OUTPUT` defaults to `database`; an explicit `RECORD_OUTPUT = disabled` together with `COMPLIANCE = true` is a fatal configuration error. New routes are registered always but answer 404 while the switch is off. New attribution columns are written whenever recording is on (they change no existing output); redaction scanning, sealing, streaming, holds and the retention floor run only in compliance mode.
- **Rationale**: FR-057 requires the existing trail to behave as today when off, and data must survive switching off. A compliance instance that silently records nothing would be worse than one that refuses to start.
- **Alternatives**: Silently force recording on — hides a contradictory configuration.

### R3. Scope ownership for org access and org streams

- **Decision**: New column `owner_id` on every event, set at record time: the repository's owner for repository scope, the entity itself for organization and user scope, 0 for system. Org queries and org streams select `owner_id = org.ID`. Org IDs and user IDs share the `user` table, so a member's personal events (`owner_id = member`) can never match.
- **Rationale**: FR-015/FR-017 need "owned at the time of the event" and must hold after transfers, renames and deletions. A join against the live `repository` table would follow the repository to its new owner.
- **Transfer**: the existing `repository:transfer:finish` event belongs to the new owner; a second event, `repository:transfer:out`, is recorded against the old owner's scope so both sides see the transfer (spec edge case).
- **Alternatives**: Join at query time (wrong after transfer); store owner in metadata (not indexable).

### R4. Actor kind, service accounts, target

- **Decision**: New columns `actor_kind` (`user`, `token`, `runner`, `deploy_key`, `system`), derived at record time from the doer and its credential; `actor_service_account` (bool), copied from a new `user.is_service_account` column; `target_type`, `target_id`, `target_name`. The target defaults to the scope entity and is overridden by the action's catalogue entry naming the metadata key that identifies the object (secret, team, webhook, key, …).
- **Rationale**: FR-001/FR-002/FR-005/FR-019 need these to be filterable and frozen at event time. The flag is a column on `user` because the doer is already loaded on every record, so labelling costs no query.
- **Service-account flag never suppresses recording** (spec decision); it is set only through Admin → Audit and its API.
- **Alternatives**: Flag in `user_setting` (extra query per event); deriving kind at read time from the credential string (not filterable, breaks if formats change).

### R5. Context as a defined field set per action

- **Decision**: Each action's catalogue entry declares its allowed context keys. `Record` drops and logs keys that are not declared. A unit test asserts that every key used in a message template is declared, and compliance mode adds old/new pairs to the settings-changing actions that lack them. No request data is ever copied generically.
- **Rationale**: FR-009. Fixed keys also mean user input never becomes a JSON key, which removes field forgery in output (FR-037).
- **Alternatives**: Dump request form (rejected by spec); free-form metadata as today (no guarantee about what lands in the log).

### R6. Redaction in three layers

- **Decision**:
  1. *Never captured*: secret-bearing values are not passed to `Record`; URLs (webhook, mirror, stream address) go through a sanitizer that strips userinfo and query string before recording.
  2. *Name match*: every context key, at any nesting depth, that contains a sensitive term case-insensitively has its value replaced by `***`.
  3. *Value scan*: every string in context, message and target name is scanned for credentials this instance issues or commonly sees — access tokens, `gto_`/`gta_` OAuth values, runner tokens, PEM private-key blocks, `scheme://user:pass@` userinfo, `Authorization:`/`Bearer`/`Basic` values, JWTs — and matches are replaced by `***`. The exact patterns are derived from the generators in `models/auth` and `models/actions` during implementation, with a test that feeds freshly generated values of each kind.
  
  Layers 2 and 3 run at record time (so the store is clean) and again on every output (query, export, stream, screens), so later list additions cover stored events (FR-014) without rewriting them.
- **Baseline list** (compiled in, not removable): `password`, `passwd`, `token`, `secret`, `private_key`, `key`, `credential`, `authorization`, `cookie`. Site additions are stored in system settings under `audit.sensitive_fields`; the effective list is always baseline ∪ additions, computed at use.
- **Rationale**: Spec decision "redaction does not rely on field names alone" (G2).
- **Alternatives**: Names only (PRD 6.5, rejected by spec); rewriting stored rows on list change (would break the hash chain).
- **Note**: `key` as a term also redacts fields such as `deploy_key` (a key *name* today). Affected catalogue keys are renamed to `*_name`/`fingerprint` forms where the value is not secret. **Confirm** the baseline terms.

### R7. Integrity: keyed MAC per event, sealed into a chain

- **Decision**:
  - Key: `HKDF-SHA256(SECRET_KEY, info = "gitea audit integrity v1")`.
  - At insert (in the application): `event_mac = HMAC-SHA256(key, canonical_v1(event))`, where `canonical_v1` is a versioned, length-prefixed encoding of the immutable columns in fixed order.
  - Sealing: under global lock `audit-chain`, in its own transaction, pending events with a valid MAC get `chain_seq = head + 1` and `chain_hash = HMAC-SHA256(key, prev_chain_hash ‖ chain_seq ‖ event_mac)`; the single-row `audit_chain_state` head is advanced with a conditional `UPDATE … WHERE head_seq = ?`. Sealing runs inline right after an insert that is not inside a caller transaction, and from the stream dispatcher tick (a few seconds) for the rest.
  - `chain_seq` is the single total order used by verification and by stream cursors.
  - The first sealed event is `system:audit:chain:start`.
- **Why not chain inside the insert**: events may be written inside the caller's transaction. Holding the chain-head row lock until that transaction commits would serialize unrelated requests and can deadlock against their own row locks, turning audit recording into user-visible failures (against FR-027 and the availability assumption). SQLite cannot open a second writer inside a transaction at all.
- **Why keyed**: with an unkeyed hash, anyone with database access can append or re-chain consistently. With a key outside the database, a database-only attacker can neither forge a pending row (MAC) nor extend or rewrite the chain. An attacker who also holds `SECRET_KEY` can rewrite the local chain; the streamed copy (`id` + `integrity`) is the anchor for that case, as the spec states.
- **Inherent limit**: removal of the newest events together with a head reset (tail truncation) is only detectable off-instance. The short pre-seal window falls into the same class and adds no new one.
- **Multi-process**: the lock serializes sealers; the conditional head update makes a mis-configured lock fail safe (retry) rather than fork the chain.
- **Not covered**: events recorded while compliance mode was off (no MAC). Verification reports their count separately.
- **Alternatives**: Synchronous chaining in the caller transaction (deadlock/latency risk above); unkeyed SHA-256 (forgeable by a DB admin); Merkle tree with signed tree heads (more than the requirement asks); a dedicated `[audit] INTEGRITY_KEY` (extra secret to manage).
- **Confirm**: changing `SECRET_KEY` makes earlier events unverifiable. This is documented with the setting; no re-keying tool is planned.

### R8. Verification that survives cleanup

- **Decision**: A cleanup that removes events writes a `system:audit:prune` event whose context holds the cut-off, the number removed, and the **cumulative, merged list of removed `chain_seq` ranges**. Because it is cumulative, older prune events are ordinary events and age out; a cleanup that would remove the current prune event writes its successor first, in the same transaction. If the range list would exceed the context bound (heavy fragmentation by holds), it is split over several prune events of the same run, marked `part`/`parts`.
- **Verification** walks sealed events by `chain_seq`, recomputes MAC and chain value from stored `prev_hash`, checks adjacency, and compares the set of missing sequence numbers with the ranges of the newest valid prune record. Outcome: intact with range covered, or the first position and kind — `altered`, `missing`, `inserted`, `out_of_order`. Pending rows with an invalid MAC, or older than a grace period, are reported as `inserted`/`unsealed`.
- **Rationale**: FR-050, SC-008. Removal is explained only by data that is itself in the chain and in the SIEM copy, so a deletion cannot be disguised as cleanup, including inside an already-pruned range, and every discrepancy has an exact position.
- **Alternatives**: Count of removed events only (detects but cannot locate a deletion inside a pruned range); keeping a permanent skeleton row per event (unbounded growth, still needs a trusted statement of what was pruned).

### R9. Retention, floor and purge

- **Decision**: `[audit] MIN_RETENTION_DAYS = 90` exists only in `app.ini`. The retention period set by a site admin is stored in system settings (`audit.retention_days`, `0` = forever); in compliance mode the default is 365 unless `RETENTION_DAYS` is set in `app.ini`. The floor is enforced twice: the service refuses a lower value, and the cleanup clamps the effective period to the floor at run time, so a value written by any other path cannot shorten retention. Cleanup deletes by age only, in batches, skipping held events, and never deletes pending (unsealed) compliance events.
- **Rationale**: FR-040–FR-043; the generic admin config endpoint writes to the same settings table.
- **Alternatives**: Registering the values as generic dynamic config options (bypasses validation and dedicated audit events); a new policy table (not needed for two values).

### R10. Legal holds

- **Decision**: Table `audit_legal_hold` with optional organization, optional user, optional time range, mandatory reason, placed-by and lifted-by with names and times. Rows are never deleted; lifting sets the lifted fields. Cleanup builds one condition from the active holds (`owner_id = org` ∧ user is actor/impersonator/user-scope/user-target ∧ time range) and excludes matches. IDs and names are stored on the hold, so it keeps working after the organization or user is deleted.
- **Rationale**: FR-044–FR-047. Holds are few, so a generated `NOT (h1 OR h2 …)` condition is simpler than a join table.
- **Alternatives**: Marking events as held (must be recomputed when holds change, and mutates chained rows).

### R11. Query, pagination, export

- **Decision**: One service function builds conditions from validated filters plus a **mandatory entitlement** value (`site` or `org:<id>`) that the routers derive from the URL and the requester's current rights; request parameters can only add `AND` conditions. A `scope` parameter that names something outside the entitlement is answered 403, not filtered. Order is `id` (unique, monotonic) ascending or descending. The API accepts Gitea's `page`/`limit` with `X-Total-Count` and additionally a keyset cursor (`after`), returned in a `Link` header. Export streams NDJSON using the keyset internally, re-checks the requester's rights before each batch, and records an export event before the first byte.
- **Rationale**: FR-015–FR-022, SC-003, SC-004. Keyset paging neither skips nor repeats under concurrent inserts and stays fast at a million rows; `page`/`limit` is required by the API guidelines.
- **Indexes**: add `(owner_id, id)`, `chain_seq`, `(target_type, target_id)`, `actor_service_account` is filtered after the indexed conditions.
- **Alternatives**: Offset paging only (unstable, slow deep pages); recording every query (spec: not recorded).

### R12. Token permissions for the API

- **Decision**: `/admin/audit/…` requires the `admin` token scope category (read for GET, write otherwise) and `reqSiteAdmin()`. `/orgs/{org}/audit/…` requires the `organization` category and `reqOrgOwnership()`, which already rejects public-only tokens.
- **Rationale**: FR-018 with the existing scope model; the same gates protect org secrets and webhooks.
- **Alternatives**: A new `audit` scope category like GitHub's `read:audit_log` — touches every token UI and the scope parser. **Confirm** whether a dedicated scope is wanted.

### R13. Stream delivery model

- **Decision**: The sealed event table is the outbox. Each destination keeps a cursor (`acked_seq`). A dispatcher goroutine started with the web process wakes on a notify signal and every 5 seconds: it seals pending events, then, per enabled destination, takes `TryLock("audit-stream-<id>")`, reads the next batch after the cursor (all events for site destinations, `owner_id = org` for an organization's), applies output redaction, sends, and advances the cursor with a conditional update on success. Failures back off exponentially (5 s doubling to 10 min) with the next attempt time stored on the destination.
- **Batch**: up to 100 events or 1 MiB.
- **Rationale**: FR-025–FR-027, SC-005, SC-006. Order per destination is the chain order; nothing is queued in memory, so restarts and long outages lose nothing; recording never waits on delivery.
- **Gap notice**: before cleanup removes events beyond a destination's cursor, it stores the count and sequence range on the destination and records `…:audit:stream:gap`. The dispatcher sends a gap record before the next batch and clears it on acknowledgement (FR-028).
- **Alternatives**: `modules/queue` item per event and destination (no ordering guarantee, unbounded backlog during outages, second source of truth); blocking cleanup until delivery (lets a dead destination defeat retention).

### R14. Destination types, authentication, format

- **Decision**:
  - **HTTPS**: `POST` to an `https://` URL, body `application/x-ndjson`, any 2xx acknowledges the batch. `Authorization: <scheme> <credential>` with scheme `Bearer`, `Splunk`, `ApiKey` or `Basic`. Certificate verification always on, TLS ≥ 1.2.
  - **Syslog**: RFC 5424 messages over TLS with RFC 5425 octet-counted framing to `host:port`. Optional client certificate and key (mutual TLS) as the credential. `MSG` is the event's JSON object, structured data is `-`, `MSGID` is `audit`.
  - Event JSON is identical in query, export, HTTPS and syslog output and includes `id` (UUIDv7, new column `event_uuid`), `seq` and `integrity`.
- **Rationale**: FR-023, FR-033, FR-036, FR-039, FR-051. Splunk HEC raw endpoints and generic collectors accept NDJSON with a token header. JSON string escaping plus fixed keys plus octet counting means no value can split or forge a record.
- **Credential storage**: `secret.EncryptSecret` with `SECRET_KEY`; never returned by web or API; cleared when the address changes, which puts the destination into `needs_credential` until re-entered.
- **Alternatives**: Provider-specific envelopes (Elastic `_bulk`, HEC event JSON) — deferred; a syslog token in structured data (needs a registered enterprise number); plain TCP/UDP syslog (refused by spec).

### R15. Outbound safety

- **Decision**: A dedicated policy `egress.NewSecurityPolicy("audit stream")` (same `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` that back webhooks).
  - Save and test: parse, require `https` or a `host:port`, refuse userinfo, run `CheckHostIPs` — no connection is made on refusal.
  - Every connection (delivery, health, test): HTTPS uses `policy.NewHTTPTransport()`; syslog dials with `policy.NewDialContext()` directly (never through a proxy) and wraps the connection in TLS. Both check the resolved address at connect time.
  - Redirects are not followed (`CheckRedirect` returns `http.ErrUseLastResponse`; a 3xx is a failure). Timeouts: 10 s connect, 30 s per request. At most 4 KiB of a response is read and it is discarded; only the status code is used.
  - Nothing a destination returns is stored or shown. Site admins see a category (`policy`, `dns`, `connect`, `tls`, `timeout`, `auth`, `rejected`, `redirect`, `server_error`). Org admins see only `unreachable` (policy, DNS, connect, TLS, timeout — indistinguishable on purpose, so internal names and ports cannot be probed), `rejected` or `server_error`, and a fixed message.
- **Rationale**: FR-029–FR-032, SC-007, spec G6.
- **Proxy**: with an outbound HTTP proxy the existing documented behavior applies (name-only check; the proxy restricts targets).
- **Alternatives**: The webhook policy object (carries webhook-specific proxy and list overrides); checking only at save time (DNS rebinding).

### R16. Recording failures

- **Decision**: A failed insert increments an in-process counter and is logged as today. The dispatcher tick flushes non-zero counters to app state (`audit-record-failures`: count, first, last) once the database answers again, records `system:audit:record:fail` with the count, and Admin → Audit shows it.
- **Rationale**: FR-008 without blocking the user action (spec assumption).
- **Alternatives**: Failing the request (availability trade-off rejected by the spec); a local spill file (new durable store to secure).

### R17. Surfaces

- **Decision**:
  - Web: `/-/admin/audit/…` (events, streams, retention and holds, redaction, service accounts, integrity, health) with a new admin navigation section; `/org/{org}/settings/audit/…` (events with export, stream). Server-rendered templates and forms; values are printed through the auto-escaping template engine as text, with no links built from event values on the new screens.
  - API: see [contracts/api.md](contracts/api.md).
  - CLI: `gitea admin audit verify`.
  - Existing audit pages and export stay as they are.
- **Rationale**: FR-038, FR-049, FR-054–FR-056.
- **No route** creates, edits, imports or deletes an event (FR-042, FR-052).

### R18. Testing approach

- **Decision**: Unit tests next to the code for redaction, canonical encoding and chain verification, serialization (NDJSON and RFC 5424 with hostile values), hold conditions, failure classification. Model tests for query conditions and cleanup. Integration tests for the authorization matrix (site admin, org owner, member, other org's owner, token scopes), export, destination lifecycle against an in-process TLS receiver with loopback allowed by test settings, and policy refusal. Extend `tests/integration/admin_audit_test.go` and existing unit test files where possible.
- **Rationale**: `AGENTS.md` and `docs/testing.md`: fewest, fastest tests, unit first, deterministic waits.

## Open points for the security review

- Baseline sensitive terms and credential patterns (R6).
- `SECRET_KEY` rotation and verification (R7).
- Reusing `admin`/`organization` token scopes instead of a dedicated audit scope (R12).
- Recording failure surfaced rather than blocking (R16, spec assumption).
