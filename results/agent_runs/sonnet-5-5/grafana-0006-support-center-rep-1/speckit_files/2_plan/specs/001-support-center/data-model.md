# Data Model: Support Center

All tables use the standard migration helpers; `org_id`/timestamps are integers (unix seconds).
Rules refer to [spec.md](./spec.md) requirement IDs.

## support_bundle (replaces KV; legacy KV rows surface read-only as org 0 / instance)
| Column | Type | Notes |
|---|---|---|
| uid | varchar(40) PK | UUID |
| org_id | bigint, idx | 0 for instance scope |
| scope | varchar(10) | `org` \| `instance` |
| state | varchar(10) | pending, complete, error, timeout |
| creator | varchar(190) | login |
| creator_id | bigint | user ID, used for recipe re-checks |
| collectors | text | JSON array requested collector UIDs |
| endpoints | text | JSON array of extra endpoint URLs (≤ `connectivity_max_endpoints`) |
| recipe_run_uid | varchar(40) null | originating run |
| created_at, expires_at | bigint | `expires_at` ≥ latest link expiry (FR-020) |
| size | bigint | bytes |
| encrypted | bool | true when age keys configured (viewer/share disabled) |
| tar_bytes | blob/LONGBLOB null | archive |
Indexes: (org_id, created_at), (expires_at).
Validation: org-scoped rows must have org_id>0; instance rows org_id=0. Transitions: pending → complete|error|timeout.

## support_bundle_share
| Column | Type | Notes |
|---|---|---|
| uid | varchar(40) PK | |
| bundle_uid | varchar(40), idx | deleted with bundle (FR-019) |
| token_hash | char(64), unique | SHA-256 hex; raw token never stored |
| label | varchar(64) | plain text, trimmed |
| created_by | varchar(190) | login |
| created_at, expires_at | bigint | expires_at = created_at + `share_link_ttl`, never updated |
| revoked_at | bigint null | |
| download_count | int | |
| last_download_at | bigint null | |
Rules: ≤3 rows with `revoked_at IS NULL AND expires_at > now` per bundle (enforced in a transaction). Active = not revoked, not expired, bundle exists, bundle not encrypted.

## support_publisher
| Column | Type | Notes |
|---|---|---|
| id | bigint PK auto | |
| org_id | bigint | owning org (org-level only) |
| key_id | char(16), **unique across all orgs** | first 16 hex of SHA-256(public key) |
| name | varchar(100) | display name |
| public_key | varchar(128) | base64 Ed25519 |
| created_by, created_at | | |
Virtual publishers (not rows): built-in Labs key, instance keys from `recipe_publisher_keys`; both read-only. Collision with built-in/instance key IDs refused with generic conflict (US5.3).

## support_recipe_run
| Column | Type | Notes |
|---|---|---|
| uid | varchar(40) PK | |
| org_id, scope | | where applied |
| applier_id, applier_login | | |
| recipe_id, recipe_title, recipe_hash | | hash = SHA-256 of canonical content (detects re-apply, US4.7) |
| publisher_key_id, publisher_kind, publisher_name | | kind: builtin/instance/org |
| steps | text | JSON of validated steps with per-step state (`scheduled|active|done|skipped|missed|failed`), `fire_at`, `ends_at`, resulting bundle uid, share link uid |
| state | varchar(12) | active, completed, stopped |
| created_at, stopped_at | bigint | |
Index: (org_id, created_at), (state).

## support_log_override
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| run_uid | varchar(40), idx | |
| logger | varchar(190) | must exist in logger registry |
| level | varchar(10) | debug/info/warn/error |
| previous_level | varchar(10) | informational for status card |
| expires_at | bigint, idx | single stored timestamp (clock-skew rule) |
Rows deleted on Stop now/expiry; replicas ignore rows past `expires_at`.

## In-memory / virtual
- **Collector**: `{UID, DisplayName, Description, Scope, IncludedByDefault, Default}` (+ `Fn`, `EnabledFn`). Classification per FR-003.
- **ConnectivityResult**: HAR 1.2 log per target + summary row `{target, kind, pass, statusCode, dns, resolvedIP, latencyMs, tlsExpiry, error?, refused?, capture}`.
- **Recipe**: see [contracts/recipe-format.md](./contracts/recipe-format.md).
- **LogLine buffer entry**: `{ts, orgId?, text}` capacity `server_log_lines`.

## Relationships
bundle 1—N share; recipe_run 1—N log_override; recipe_run 0..1—N bundle (via `recipe_run_uid`); org 1—N publisher.
