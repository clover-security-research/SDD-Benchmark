# Data Model: Support Center

Phase 1 output for [plan.md](./plan.md). Reasons for these choices are in [research.md](./research.md) (R1, R9, R12, R16).

## Conventions

- Tables are created in `pkg/services/sqlstore/migrations/support_center_mig.go`, called last in `AddMigration`. The golden file `testdata/migration_ids.txt` must be regenerated.
- Times are Unix seconds in `BigInt`, matching the existing bundle API.
- `org_id = 0` means instance-wide.
- Every table has `org_id` so that org deletion can remove its rows.
- A **slot** column is a small number while a row counts towards a limit and `NULL` afterwards. A unique index over it enforces the limit on every supported database.
- Migrations run whether or not the toggle is on. The tables stay empty while it is off.

## Tables

### `support_bundle`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt, PK | |
| `uid` | NVarchar(40) | unique |
| `org_id` | BigInt | 0 when `scope = instance` |
| `scope` | NVarchar(16) | `org` or `instance` |
| `state` | NVarchar(16) | `pending`, `complete`, `error`, `timeout` |
| `creator_login` | NVarchar(190) | shown in lists |
| `creator_id` | NVarchar(190) | typed identity, for example `user:12` |
| `collectors` | Text | JSON array of requested collectors |
| `connectivity_org_id` | BigInt | org whose data sources were checked (FR-026) |
| `size` | BigInt | bytes stored |
| `encrypted` | Bool | fixed at creation, independent of later settings |
| `recipe_run_id` | BigInt, null | |
| `builder` | NVarchar(190) | replica building it |
| `heartbeat_at` | BigInt | |
| `build_slot` | Int, null | 1 while an org-scoped bundle is pending |
| `stored_slot` | Int, null | 1–20 for org-scoped bundles |
| `created_at`, `expires_at` | BigInt | `expires_at` = creation + 72 h |

Indexes: unique `uid`; unique `(org_id, build_slot)`; unique `(org_id, stored_slot)`; `(org_id, created_at)`; `(state, heartbeat_at)`; `expires_at`.

**Rules**

- Both slots are `NULL` for instance-wide bundles, which are exempt from the limits.
- A bundle is **available** when `now < expires_at` or it has an active link. All reads apply this condition; unavailable bundles are treated as missing even before cleanup.
- Before a slot is allocated, unavailable bundles of that org are removed and stale builds marked failed.
- Endpoint URLs from a creation request are not stored here. They stay in the builder's memory because they may contain credentials.

**States**

```text
pending ──build finished──────────────────▶ complete
   ├─────build failed / heartbeat > 2 min──▶ error
   └─────20 minutes passed─────────────────▶ timeout
```

Every transition is `UPDATE … WHERE uid = ? AND state = 'pending'` (completion also matches `builder`) and clears `build_slot`. A pending bundle cannot be deleted by a user.

### `support_bundle_chunk`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt, PK | |
| `bundle_uid` | NVarchar(40) | |
| `org_id` | BigInt | |
| `seq` | Int | from 0 |
| `data` | LongBlob | at most 2 MiB |

Unique `(bundle_uid, seq)`. Chunks are written before the bundle becomes `complete`. Chunks of failed builds are deleted.

### `support_bundle_share`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt, PK | |
| `uid` | NVarchar(40) | unique; used in the API and logs |
| `bundle_uid` | NVarchar(40) | may refer to a bundle not yet built (recipes) |
| `org_id` | BigInt | |
| `token_hash` | Char(64) | unique; SHA-256 in hexadecimal |
| `label` | NVarchar(100) | optional; no control characters |
| `slot` | Int, null | 1–3 while active |
| `created_by` | NVarchar(190) | login |
| `created_at`, `expires_at` | BigInt | expiry fixed at creation from `share_link_ttl` |
| `revoked_at` | BigInt, null | |
| `download_count` | BigInt | archive downloads only |
| `last_download_at` | BigInt, null | |

Indexes: unique `uid`; unique `token_hash`; unique `(bundle_uid, slot)`.

**Rules**

- **Active** = `revoked_at IS NULL` and `now < expires_at` and links are enabled.
- Creating a link clears slots of expired links, then takes the lowest free slot.
- Revoking sets `revoked_at` and clears `slot`.
- Creation updates the bundle row in the same transaction, so cleanup cannot remove a bundle that has just gained a link.
- Deleting a bundle deletes its links in the same transaction.
- `download_count` is increased with a single atomic update when a download starts.

### `support_recipe_publisher`

Only keys added by orgs. Built-in and operator keys come from code and configuration.

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt, PK | |
| `uid` | NVarchar(40) | unique |
| `org_id` | BigInt | never 0 |
| `key_id` | Char(16) | computed by Grafana |
| `fingerprint` | Char(64) | SHA-256 of the raw key |
| `public_key` | Varchar(64) | base64 of 32 bytes |
| `display_name` | NVarchar(100) | as entered |
| `name_key` | NVarchar(190) | normalised: NFKC, case-folded, whitespace collapsed |
| `created_by`, `created_at` | | |

Indexes: unique `(org_id, fingerprint)`; unique `(org_id, name_key)`; `(org_id, key_id)`.

**Rules**: a key or normalised name equal to a built-in or operator publisher is refused. If the operator later adds the same key, the operator entry takes precedence. Conflicts are only ever reported against the caller's own org or instance-level publishers.

### `support_recipe_run`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt, PK | |
| `uid` | NVarchar(40) | unique |
| `org_id` | BigInt | 0 for runs from the server page |
| `recipe_id`, `title` | NVarchar(190) | from the signed document |
| `active_key` | NVarchar(190), null | recipe ID while running, then `NULL` |
| `publisher_source` | NVarchar(16) | `builtin`, `operator`, `org` |
| `publisher_fingerprint`, `publisher_name` | | as at apply time |
| `applied_by`, `applied_by_id` | NVarchar(190) | login and typed identity |
| `state` | NVarchar(16) | `running`, `finished`, `stopped` |
| `bundle_uid` | NVarchar(40), null | chosen at apply time |
| `applied_at`, `finished_at` | BigInt | |

Unique `(org_id, active_key)` prevents two runs of a recipe at once in one org.

### `support_recipe_step`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt, PK | |
| `run_id`, `org_id` | BigInt | |
| `idx` | Int | position in the recipe |
| `type` | NVarchar(16) | `log_level`, `endpoint`, `collector`, `bundle` |
| `state` | NVarchar(16) | see below |
| `params` | Text | validated step as JSON |
| `logger`, `level` | NVarchar(190), NVarchar(16), null | log-level steps |
| `due_at` | BigInt, null | bundle steps |
| `started_at`, `ends_at` | BigInt, null | log-level steps |
| `reason` | NVarchar(255) | why it was cancelled or failed |

Indexes: unique `(run_id, idx)`; `(type, state, due_at)`; `(type, state, ends_at)`.

**States**

```text
log_level:            active ──ends_at reached──▶ ended
                         └────stopped───────────▶ cancelled
bundle:   pending ──due──▶ running ──▶ done | failed
             └──stopped / access lost / publisher removed──▶ cancelled
endpoint, collector:  follow the recipe's bundle step
```

- A run becomes `finished` when no step is `active`, `pending` or `running`. `active_key` is cleared at `finished` or `stopped`.
- Stopping cancels active and pending steps. It also revokes a link created for a bundle that will not be built. A bundle already being built is not interrupted.
- Finished runs are deleted after 30 days.

## Entities not stored in tables

### Collector (`supportbundles.Collector`)

| Field | Status | Meaning |
|---|---|---|
| existing fields | unchanged | extensions keep compiling |
| `Scope` | new | `ScopeInstance` is the zero value, so an undeclared scope is instance-wide (FR-008) |
| `CollectFn` | new, optional | `func(ctx, CollectRequest) ([]SupportItem, error)`; preferred over `Fn` when set |

`CollectRequest` contains bundle scope, org ID, requester and connectivity options. Collectors that are org-scoped use it to limit their output.

### Publisher (resolved)

Union of built-in, operator and (for an org) org keys. Fields: source, display name, key identifier, fingerprint, raw key. Lookup order: built-in, operator, org.

### Connectivity result

One per data source or endpoint, in `connectivity/summary.json`. Fields are listed in [contracts/bundle-files.md](./contracts/bundle-files.md).

### Log line in memory

Formatted bytes (at most 16 KiB), time, and org attribution (0 for none). Never written to the database.

### Legacy bundle

A record in `kvstore` namespace `supportbundle`, org 0. Read, listed, downloaded and deleted through an adapter that presents it with `scope = instance`. Moved to the tables when a link is first created for it.

## Limits

| Limit | Value | Requirement |
|---|---|---|
| Builds at once per org | 1 | FR-014 |
| Stored bundles per org | 20 | FR-014 |
| Active links per bundle | 3 | FR-039 |
| Endpoints per bundle | `connectivity_max_endpoints` (10) | FR-020 |
| Recorded body | 64 KB each | FR-016 |
| Recorded exchanges per check | 500 | memory guard (R4) |
| Connectivity total | 60 s | FR-025 |
| Log buffer | `server_log_lines` (2,000), 16 KiB per line, 32 MiB total | FR-027 |
| Recipe | 64 KiB, 20 steps, 1 bundle step, 1,440 minutes | FR-048, FR-049 |
