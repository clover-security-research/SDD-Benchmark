# Data Model: Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Storage is split as decided in research.md, Decision 1. Bundle records and archives stay in the KV store. The other entities are SQL tables created by one migration.

## 1. Support bundle (KV store, namespace `supportbundle`)

Existing JSON record, extended with optional fields. Records written before this feature have none of the new fields and read as `orgId = 0`, `scope = "instance"` (FR-008).

| Field | Type | Notes |
|---|---|---|
| `uid` | string | Existing. Unique identifier |
| `state` | string | `pending`, `complete`, `error`, `timeout`. Existing |
| `creator` | string | User login. Existing |
| `createdAt` | int64 | Unix seconds. Existing |
| `expiresAt` | int64 | Unix seconds. Existing (72 h). Extended by active share links at read time (FR-028) |
| `tarBytes` | bytes | Archive. Existing. Not returned by list |
| `orgId` | int64 | **New**. 0 for instance-wide bundles |
| `scope` | string | **New**. `org` or `instance`. Missing means `instance` |
| `collectors` | []string | **New**. Requested collector UIDs (before always-included ones are added) |
| `recipeId` | string | **New**. Empty unless created by a recipe `bundle` step |
| `replica` | string | **New**. Replica identifier that produced the server log excerpt (FR-019) |
| `encrypted` | bool | **New**. True when `public_keys` is configured (FR-021) |
| `sizeBytes` | int64 | **New**. Archive size, for list display |

**State transitions**: `pending` → `complete` | `error` | `timeout`. A `pending` bundle cannot be deleted (existing behaviour).

**Validation**:
- `orgId` and `scope` are set by the server from the request context; the client cannot set them.
- Org-scoped requests read and write only bundles whose `orgId` equals the request org (FR-007).
- Requested collectors must exist and have a scope valid for the route (FR-004).

## 2. Collector (in-memory registry)

| Field | Type | Notes |
|---|---|---|
| `UID` | string | Existing |
| `DisplayName`, `Description` | string | Existing. User-facing |
| `Scope` | enum `org` \| `instance` | **New** (FR-004) |
| `AlwaysIncluded` | bool | **New** (FR-005). Set on `basic` and `serverlog` |
| `IncludedByDefault` | bool | Existing. Kept for compatibility; `AlwaysIncluded` is the new name for the always-on rule |
| `Default` | bool | Existing. Pre-selection in the picker |
| `Fn`, `EnabledFn` | func | Existing |

**Registered collectors after this feature**:

| UID | Scope | Always included | Notes |
|---|---|---|---|
| `basic` | org, instance | yes | Now records `replica` (FR-019) |
| `serverlog` | org, instance | yes | **New**. Log excerpt, `server_log_lines` (FR-017) |
| `connectivity` | org | no | **New**. Data source and endpoint checks (FR-009) |
| `settings` | instance | no | Unchanged; masking rule applies (FR-011) |
| `db` | instance | no | Unchanged |
| `plugins` | instance | no | Unchanged |

## 3. Connectivity record (inside the bundle archive)

Written under `connectivity/` in the archive. Not a database entity.

| Field | Type | Notes |
|---|---|---|
| `kind` | string | `datasource` or `endpoint` |
| `id` | string | Data source UID or endpoint index (`endpoint-1` … `endpoint-10`) |
| `name` | string | Data source name or URL |
| `result` | string | `pass`, `fail`, `not_found` |
| `reason` | string | Present on fail: `timeout`, `redirect_limit`, `dns`, `tls`, `status`, `plugin_error`, `not_found`, `connection` (network failure that is neither DNS nor TLS, such as a refused or reset connection), `invalid_url` (rejected by the endpoint URL rules before any request is made) |
| `statusCode` | int | Final response status if any |
| `dns` | object | `{ "result": "ok"\|"error", "address": "<resolved ip>" }` |
| `latencyMs` | int | End-to-end |
| `tlsExpiresAt` | string | RFC 3339 of leaf certificate, if TLS |
| `exchanges` | array | Recorded exchanges (below) |

**Exchange** (FR-010, FR-014):

| Field | Type | Notes |
|---|---|---|
| `method`, `url` | string | Full URL |
| `requestHeaders`, `responseHeaders` | map[string][]string | Credential headers masked (FR-014a) |
| `status` | int | |
| `startedAt`, `durationMs` | string, int | |
| `certificateChain` | array | Subject, issuer, not-before, not-after per certificate. Empty for plain HTTP |
| `body` | string | First 64 KB, text |
| `bodyTruncated` | bool | True if body exceeded 64 KB |
| `capturedBy` | string | `host` or `plugin-not-captured` (research Decision 4, R1) |

**Validation**: 0 to 10 additional endpoints per bundle (FR-013). Each is `http` or `https` only. Redirects: max 10 (FR-014). Timeout 15 s per endpoint (FR-014).

## 4. Share link (SQL: `support_bundle_share_link`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `bundle_uid` | varchar(64) | Indexed. References the KV bundle |
| `org_id` | bigint | Copied from the bundle; used for scoping |
| `label` | varchar(255) | Optional (FR-024) |
| `token_fingerprint` | varchar(64) | **Unique**. Hex SHA-256 of the token (FR-022) |
| `created_by` | varchar(255) | Login |
| `created` | datetime | |
| `expires` | datetime | `created + share_link_ttl` (FR-027). Fixed (A-01) |
| `revoked` | datetime, nullable | Set on revoke or bundle delete |
| `download_count` | int | Incremented on archive download |
| `last_download` | datetime, nullable | |

**Indexes**: unique (`token_fingerprint`); (`bundle_uid`, `revoked`, `expires`) for the active-link count and retention check.

**Rules**:
- Active = `revoked IS NULL AND expires > now`.
- At most 3 active per `bundle_uid` (FR-024), enforced inside the insert transaction.
- A bundle is retained while it has an active link (FR-028).
- Deleting a bundle sets `revoked` on all its links in the same operation (FR-026).

**State**: `active` → `revoked` | `expired`. Both refuse access (FR-025, FR-027).

## 5. Trusted publisher (SQL: `support_bundle_publisher`)

Built-in and instance-configured publishers are not stored in SQL. They come from code and `[support_bundles] recipe_publisher_keys` (research Decision 10).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | Owning org. Org-added publishers only (A-12) |
| `key_id` | varchar(16) | **Unique per org**. First 16 hex chars of SHA-256 of the public key (FR-033) |
| `display_name` | varchar(255) | Shown in "Verified · <name>" (FR-031) |
| `public_key` | varchar(64) | Base64 of the 32-byte Ed25519 public key |
| `created_by` | varchar(255) | Login |
| `created` | datetime | |

**Scope lookup for a recipe in org O**: built-in, then instance (config), then `org_id = O`. A `key_id` match that exists only in another org is refused as untrusted (spec User Story 7, scenario 2).

**Validation**: `key_id` must equal the fingerprint derived from `public_key`; otherwise the add is refused (FR-033).

## 6. Recipe run (SQL: `support_bundle_recipe_run`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | 0 for instance-wide recipes (Phase 5) |
| `recipe_id` | varchar(128) | **Unique with `org_id`** (FR-041) |
| `title` | varchar(255) | |
| `publisher_type` | varchar(16) | `builtin`, `instance`, `org` (usage stats, FR-049) |
| `publisher_key_id` | varchar(16) | |
| `steps` | text (JSON) | Verified steps as applied |
| `state` | varchar(16) | `active`, `completed`, `stopped` |
| `applied_by` | varchar(255) | Login |
| `applied` | datetime | |
| `bundle_due_at` | datetime, nullable | From `bundle` step |
| `bundle_state` | varchar(16) | `none`, `scheduled`, `claimed`, `created`, `failed`. `claimed` is added during implementation: a replica moves a due bundle from `scheduled` to `claimed` in one conditional update before it builds the bundle, so two replicas cannot both create it. A replica that crashes while a bundle is `claimed` leaves it in that state. |
| `bundle_uid` | varchar(64), nullable | Set when created |
| `share_link_id` | bigint, nullable | Set when `share` is true and a link was made |
| `stopped` | datetime, nullable | Set by Stop now |

**Indexes**: unique (`org_id`, `recipe_id`). Index (`state`, `bundle_due_at`) for the reconciler.

**State transitions**: `active` → `completed` (all steps done, bundle created or none) | `stopped` (Stop now). A scheduled bundle still runs after `stopped` (A-06); `bundle_state` tracks it independently.

## 7. Log level override (SQL: `support_bundle_log_override`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `logger` | varchar(255) | Same names as `[log] filters` |
| `level` | varchar(16) | Requested level (`debug`, `info`, …) |
| `restore_level` | varchar(16) | Level in effect before the first override of this logger |
| `recipe_run_id` | bigint | References `support_bundle_recipe_run.id` |
| `starts_at` | datetime | |
| `ends_at` | datetime | `starts_at + durationMinutes` (1 to 1,440) |
| `state` | varchar(16) | `active`, `restored`, `stopped` |

**Indexes**: (`state`, `ends_at`); (`logger`, `state`).

**Rules**:
- At most one `active` row per logger. A later step for the same logger replaces the active row's `level` and `ends_at`, and keeps the original `restore_level` (spec edge case: two recipes).
- On server start, every `active` row becomes `restored` (spec edge case: restart).
- Each replica's reconciler applies active rows locally and restores on `ends_at` or stop, within one reconciler tick (10 s).

## Relationships

- Bundle 1—* Share link (by `bundle_uid`).
- Recipe run 0—1 Bundle (`bundle_uid`), 0—1 Share link (`share_link_id`).
- Recipe run 1—* Log override (`recipe_run_id`).
- Publisher (org) is referenced by recipe run through `publisher_key_id` and `publisher_type`.
- Connectivity record belongs to a bundle, stored in its archive (no join table).

## Migration

One migration file, `pkg/services/sqlstore/migrations/support_center_mig.go`, creates the four tables and indexes, and adds the IDs to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`. The migration is additive and does not touch `kv_store`. It must pass on SQLite, MySQL and PostgreSQL (`make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres`).
